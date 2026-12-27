"""Assemble lada2112.blend from the best available part file per system.

Part files: parts/<Group>_L<n>.blend (L0 is parts/L0_rough.blend). Each holds
one collection per system named after common.SYSTEMS. For every system the
file with the highest level that contains that collection wins, so a newer
detailed part replaces the coarse one without touching anything else.

Run:  blender -b --factory-startup --python scripts/assemble.py
Out:  lada2112.blend, renders/assembly.png, prints which level each system uses
"""
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))


def level_of(path):
    m = re.search(r"_L(\d+)\.blend$", os.path.basename(path))
    return int(m.group(1)) if m else 0


files = sorted(glob.glob(os.path.join(ROOT, "parts", "*.blend")), key=level_of)
best = {}
for f in files:
    with bpy.data.libraries.load(f) as (src, _):
        names = list(src.collections)
    for sysname in c.SYSTEMS:
        if sysname in names and level_of(f) >= best.get(sysname, (None, -1))[1]:
            best[sysname] = (f, level_of(f))

c.reset_scene()
car = c.collection("Lada_2112")
for sysname in c.SYSTEMS:
    if sysname not in best:
        print("MISSING", sysname)
        continue
    f, lvl = best[sysname]
    with bpy.data.libraries.load(f, link=False) as (src, dst):
        dst.collections = [sysname]
    col = dst.collections[0]
    car.children.link(col)
    print(f"SYSTEM {sysname}: L{lvl} from {os.path.basename(f)} ({len(col.all_objects)} objects)")

# Two groups building the same part shows up as Name + Name.001 after append.
for obj in bpy.data.objects:
    m = re.match(r"^(.*)\.\d{3}$", obj.name)
    if m and m.group(1) in bpy.data.objects:
        other = bpy.data.objects[m.group(1)]
        print(f"DUPLICATE {m.group(1)}: {other.users_collection[0].name} and {obj.users_collection[0].name}")

c.save(os.path.join(ROOT, "lada2112.blend"))
c.preview(os.path.join(ROOT, "renders", "assembly.png"))

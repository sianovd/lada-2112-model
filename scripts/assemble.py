"""Assemble lada2112.blend from the best available part file per system.

Part files: parts/<Group>_L<n>.blend (L0 is parts/L0_rough.blend). Each holds
one collection per system named after common.SYSTEMS. For every system the
file with the highest level that contains that collection wins, so a newer
detailed part replaces the coarse one without touching anything else.

Add-on files (ADDONS) are layered on top of the winners: their objects replace objects of
the same name, and any names listed in an object's custom property "replaces" (comma
separated), whatever file those came from.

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


ADDONS = ("Bay_L3.blend", "Interior_L3.blend", "Immobiliser_L3.blend", "Internals_L3.blend",
          "Mechanisms_L3.blend")

files = sorted(glob.glob(os.path.join(ROOT, "parts", "*.blend")), key=level_of)
best = {}
for f in files:
    if os.path.basename(f) in ADDONS:
        continue
    with bpy.data.libraries.load(f) as (src, _):
        names = list(src.collections)
    for sysname in c.SYSTEMS:
        if sysname in names and level_of(f) >= best.get(sysname, (None, -1))[1]:
            best[sysname] = (f, level_of(f))

c.reset_scene()
car = c.collection("Lada_2112")
for sysname in c.SYSTEMS:
    if sysname not in best and sysname != "Immobiliser":        # comes only from its add-on
        print("MISSING", sysname)
for f in dict.fromkeys(v[0] for v in best.values()):    # one load per file keeps parents across systems
    names = [n for n in c.SYSTEMS if n in best and best[n][0] == f]
    with bpy.data.libraries.load(f, link=False) as (src, dst):
        dst.collections = list(names)
    for sysname, col in zip(names, dst.collections):
        car.children.link(col)
        print(f"SYSTEM {sysname}: L{best[sysname][1]} from {os.path.basename(f)} ({len(col.all_objects)} objects)")

for addon in ADDONS:
    path = os.path.join(ROOT, "parts", addon)
    if not os.path.exists(path):
        continue
    bpy.context.view_layer.update()                     # world matrices of what is there already
    before = {o.name: o for o in bpy.data.objects}
    with bpy.data.libraries.load(path, link=False) as (src, dst):
        dst.collections = [s for s in c.SYSTEMS if s in src.collections]
        wanted = list(dst.collections)
    count = 0
    for sysname, col in zip(wanted, dst.collections):
        target = next((x for x in car.children if x.name == sysname), None)
        if target is None:
            target = bpy.data.collections.new("tmp")
            car.children.link(target)
        for obj in list(col.all_objects):
            base = re.sub(r"\.\d{3}$", "", obj.name)
            for old in [base] + [n.strip() for n in obj.get("replaces", "").split(",") if n.strip()]:
                if before.get(old):
                    gone = before.pop(old)
                    for child in gone.children:         # what hung on the old part hangs on the new one
                        world = child.matrix_world.copy()
                        child.parent = obj
                        child.matrix_world = world
                    if obj.parent is None and gone.parent:      # the new part turns with what carried the old one
                        world = obj.matrix_world.copy()
                        obj.parent = gone.parent
                        obj.matrix_world = world
                    bpy.data.objects.remove(gone, do_unlink=True)
            target.objects.link(obj)
            obj.name = base
            count += 1
        bpy.data.collections.remove(col)
        target.name = sysname
    print(f"ADDON {addon}: {count} objects in {', '.join(wanted)}")

# Two groups building the same part shows up as Name + Name.001 after append.
for obj in bpy.data.objects:
    m = re.match(r"^(.*)\.\d{3}$", obj.name)
    if m and m.group(1) in bpy.data.objects:
        other = bpy.data.objects[m.group(1)]
        print(f"DUPLICATE {m.group(1)}: {other.users_collection[0].name} and {obj.users_collection[0].name}")

c.save(os.path.join(ROOT, "lada2112.blend"))
c.preview(os.path.join(ROOT, "renders", "assembly.png"))

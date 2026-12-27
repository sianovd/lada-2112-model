"""Measure the model and compare it with reference dimensions.

Reads every reference/*.csv (columns: object;dimension;value_mm;tolerance_mm;source;note)
where `dimension` is one of:
  dx, dy, dz     extent of the object's world bounding box along X / Y / Z
  cx, cy, cz     centre of that box (position; X forward, Y left, Z up, origin
                 on the ground under the front-axle centre)
  xmin..zmax     a box face (e.g. zmin = lowest point above the ground)
`object` is an exact object name, or a name ending with * to match a prefix
(all matches are measured and each gets a row).
`tolerance_mm` is how far the model may differ and still count as matching;
leave it empty to use 5 % of the value (at least 5 mm).

Run:  blender -b lada2112.blend --python scripts/measure.py [-- <out_dir> <reference_glob>]
      e.g. -- measurements/Powertrain_L2 "Powertrain*.csv"  (one group measured apart, so runs do not overwrite each other)
Out:  measurements/model.csv        every object's box (mm) with system/level
      measurements/comparison.csv    one row per reference dimension with the difference
      measurements/SUMMARY.md        per-system summary: how many parts have a
                              reference, how many match, mean |difference|
"""
import csv
import glob
import os
import sys
from collections import defaultdict

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(__file__))
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.join(ROOT, ARGS[0]) if ARGS else os.path.join(ROOT, "measurements")
REF_GLOB = ARGS[1] if len(ARGS) > 1 else "*.csv"
os.makedirs(OUT, exist_ok=True)

dg = bpy.context.evaluated_depsgraph_get()


def bbox(obj):
    # From real vertices: an evaluated curve's bound_box is not its geometry (Blender 5 reports
    # a box metres too large), so the object is converted to its evaluated mesh first.
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    mw = ev.matrix_world
    pts = [mw @ v.co for v in me.vertices] or [mw @ Vector(c) for c in ev.bound_box]
    ev.to_mesh_clear()
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def dims(obj):
    lo, hi = bbox(obj)
    d = hi - lo
    c = (hi + lo) / 2
    return {"dx": d.x, "dy": d.y, "dz": d.z, "cx": c.x, "cy": c.y, "cz": c.z,
            "xmin": lo.x, "xmax": hi.x, "ymin": lo.y, "ymax": hi.y, "zmin": lo.z, "zmax": hi.z}


objs = [o for o in bpy.data.objects if o.type in {"MESH", "CURVE"}]
measured = {o.name: dims(o) for o in objs}

# "@Name" = union box of a whole collection (@Lada_2112 = the whole car, @Body = the body).
for col in bpy.data.collections:
    members = [o for o in col.all_objects if o.type in {"MESH", "CURVE"}]
    if not members:
        continue
    boxes = [bbox(o) for o in members]
    lo = Vector((min(b[0].x for b in boxes), min(b[0].y for b in boxes), min(b[0].z for b in boxes)))
    hi = Vector((max(b[1].x for b in boxes), max(b[1].y for b in boxes), max(b[1].z for b in boxes)))
    d, c = hi - lo, (hi + lo) / 2
    measured["@" + col.name] = {"dx": d.x, "dy": d.y, "dz": d.z, "cx": c.x, "cy": c.y, "cz": c.z,
                                "xmin": lo.x, "xmax": hi.x, "ymin": lo.y, "ymax": hi.y, "zmin": lo.z, "zmax": hi.z}

with open(os.path.join(OUT, "model.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter=";")
    w.writerow(["object", "system", "level", "dx_mm", "dy_mm", "dz_mm", "cx_mm", "cy_mm", "cz_mm", "source"])
    for o in sorted(objs, key=lambda o: (str(o.get("system", "")), o.name)):
        m = measured[o.name]
        w.writerow([o.name, o.get("system", ""), o.get("level", "")]
                   + [round(m[k] * 1000) for k in ("dx", "dy", "dz", "cx", "cy", "cz")]
                   + [o.get("source", "")])

rows = []
for ref_file in sorted(glob.glob(os.path.join(ROOT, "reference", REF_GLOB))):
    with open(ref_file, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            name = (r.get("object") or "").strip()
            if not name or name.startswith("#"):
                continue
            key = r["dimension"].strip()
            ref = float(r["value_mm"].replace(",", "."))
            tol_txt = (r.get("tolerance_mm") or "").strip()
            tol = float(tol_txt.replace(",", ".")) if tol_txt else max(5.0, abs(ref) * 0.05)
            if name.endswith("*"):
                targets = [n for n in measured if n.startswith(name[:-1])]
            else:
                targets = [name] if name in measured else []
            if not targets:
                rows.append({"object": name, "system": "", "dimension": key, "reference_mm": ref,
                             "model_mm": "", "difference_mm": "", "difference_pct": "", "status": "MISSING_IN_MODEL",
                             "source": r.get("source", ""), "file": os.path.basename(ref_file)})
                continue
            for t in targets:
                val = measured[t][key] * 1000
                diff = val - ref
                pct = diff / ref * 100 if ref else 0.0
                sysname = t[1:] if t.startswith("@") else bpy.data.objects[t].get("system", "")
                rows.append({"object": t, "system": sysname, "dimension": key,
                             "reference_mm": round(ref, 1), "model_mm": round(val, 1),
                             "difference_mm": round(diff, 1), "difference_pct": round(pct, 1),
                             "status": "OK" if abs(diff) <= tol else "DEVIATION",
                             "source": r.get("source", ""), "file": os.path.basename(ref_file)})

fields = ["object", "system", "dimension", "reference_mm", "model_mm", "difference_mm", "difference_pct", "status", "source", "file"]
with open(os.path.join(OUT, "comparison.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields, delimiter=";")
    w.writeheader()
    w.writerows(rows)

by_sys = defaultdict(list)
for r in rows:
    by_sys[r["system"] or "(not_found)"].append(r)
parts_per_sys = defaultdict(set)
for o in objs:
    parts_per_sys[o.get("system", "")].add(o.name)

lines = ["# Model measurement against reference", "",
         "Generated by `scripts/measure.py` from `lada2112.blend` and `reference/*.csv`. Difference = model − "
         "reference. OK = within tolerance (default 5 %, min. 5 mm).", "",
         "| System | parts | parts with reference | dimensions | OK | deviation | missing in model | mean "
         "\\|difference\\| % | largest deviation |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
tot = defaultdict(int)
for sysname in sorted(set(parts_per_sys) | set(by_sys)):
    rs = by_sys.get(sysname, [])
    measured_rows = [r for r in rs if r["status"] != "MISSING_IN_MODEL"]
    ok = sum(r["status"] == "OK" for r in rs)
    bad = sum(r["status"] == "DEVIATION" for r in rs)
    miss = sum(r["status"] == "MISSING_IN_MODEL" for r in rs)
    with_ref = len({r["object"] for r in measured_rows})
    mean = (sum(abs(r["difference_pct"]) for r in measured_rows) / len(measured_rows)) if measured_rows else None
    worst = max(measured_rows, key=lambda r: abs(r["difference_pct"]), default=None)
    worst_txt = f"{worst['object']} {worst['dimension']} {worst['difference_pct']:+} %" if worst else "—"
    lines.append(f"| {sysname} | {len(parts_per_sys.get(sysname, ()))} | {with_ref} | {len(rs)} | {ok} | {bad} | {miss} | "
                 f"{'—' if mean is None else f'{mean:.1f}'} | {worst_txt} |")
    for k, v in (("parts", len(parts_per_sys.get(sysname, ()))), ("with_ref", with_ref), ("dims", len(rs)),
                 ("ok", ok), ("bad", bad), ("miss", miss)):
        tot[k] += v
all_measured = [r for r in rows if r["status"] != "MISSING_IN_MODEL"]
mean_all = sum(abs(r["difference_pct"]) for r in all_measured) / len(all_measured) if all_measured else 0
lines.append(f"| **Total** | {tot['parts']} | {tot['with_ref']} | {tot['dims']} | {tot['ok']} | {tot['bad']} | {tot['miss']} | {mean_all:.1f} | |")
lines += ["", "Deviations (sorted from the largest):", "",
          "| Part | dimension | reference mm | model mm | difference mm | difference % | source |", "| --- | --- | --- | --- | --- | --- | --- |"]
for r in sorted([r for r in rows if r["status"] == "DEVIATION"], key=lambda r: -abs(r["difference_pct"])):
    lines.append(f"| {r['object']} | {r['dimension']} | {r['reference_mm']} | {r['model_mm']} | {r['difference_mm']} | {r['difference_pct']} | {r['source']} |")
with open(os.path.join(OUT, "SUMMARY.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"MEASUREMENT {len(objs)} objects, {len(rows)} reference dimensions, OK {tot['ok']}, deviation {tot['bad']}, "
      f"missing {tot['miss']}, mean {mean_all:.1f} %")

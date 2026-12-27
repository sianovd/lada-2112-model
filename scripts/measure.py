"""Measure the model and compare it with reference dimensions.

Reads every reference/*.csv (columns: objekt;rozmer;hodnota_mm;tolerance_mm;zdroj;poznamka)
where `rozmer` is one of:
  dx, dy, dz     extent of the object's world bounding box along X / Y / Z
  cx, cy, cz     centre of that box (position; X forward, Y left, Z up, origin
                 on the ground under the front-axle centre)
  xmin..zmax     a box face (e.g. zmin = lowest point above the ground)
`objekt` is an exact object name, or a name ending with * to match a prefix
(all matches are measured and each gets a row).
`tolerance_mm` is how far the model may differ and still count as matching;
leave it empty to use 5 % of the value (at least 5 mm).

Run:  blender -b lada2112.blend --python scripts/measure.py [-- <out_dir> <reference_glob>]
      e.g. -- mereni/Pohon_L2 "Pohon*.csv"  (one group measured apart, so runs do not overwrite each other)
Out:  mereni/model.csv        every object's box (mm) with system/level
      mereni/porovnani.csv    one row per reference dimension with the difference
      mereni/SOUHRN.md        per-system summary: how many parts have a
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
OUT = os.path.join(ROOT, ARGS[0]) if ARGS else os.path.join(ROOT, "mereni")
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

# "@Name" = union box of a whole collection (@Lada_2112 = the whole car, @Karoserie = the body).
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
    w.writerow(["objekt", "system", "level", "dx_mm", "dy_mm", "dz_mm", "cx_mm", "cy_mm", "cz_mm", "source"])
    for o in sorted(objs, key=lambda o: (str(o.get("system", "")), o.name)):
        m = measured[o.name]
        w.writerow([o.name, o.get("system", ""), o.get("level", "")]
                   + [round(m[k] * 1000) for k in ("dx", "dy", "dz", "cx", "cy", "cz")]
                   + [o.get("source", "")])

rows = []
for ref_file in sorted(glob.glob(os.path.join(ROOT, "reference", REF_GLOB))):
    with open(ref_file, encoding="utf-8") as f:
        for r in csv.DictReader(f, delimiter=";"):
            name = (r.get("objekt") or "").strip()
            if not name or name.startswith("#"):
                continue
            key = r["rozmer"].strip()
            ref = float(r["hodnota_mm"].replace(",", "."))
            tol_txt = (r.get("tolerance_mm") or "").strip()
            tol = float(tol_txt.replace(",", ".")) if tol_txt else max(5.0, abs(ref) * 0.05)
            if name.endswith("*"):
                targets = [n for n in measured if n.startswith(name[:-1])]
            else:
                targets = [name] if name in measured else []
            if not targets:
                rows.append({"objekt": name, "system": "", "rozmer": key, "reference_mm": ref,
                             "model_mm": "", "rozdil_mm": "", "rozdil_pct": "", "stav": "CHYBI_V_MODELU",
                             "zdroj": r.get("zdroj", ""), "soubor": os.path.basename(ref_file)})
                continue
            for t in targets:
                val = measured[t][key] * 1000
                diff = val - ref
                pct = diff / ref * 100 if ref else 0.0
                sysname = t[1:] if t.startswith("@") else bpy.data.objects[t].get("system", "")
                rows.append({"objekt": t, "system": sysname, "rozmer": key,
                             "reference_mm": round(ref, 1), "model_mm": round(val, 1),
                             "rozdil_mm": round(diff, 1), "rozdil_pct": round(pct, 1),
                             "stav": "OK" if abs(diff) <= tol else "ODCHYLKA",
                             "zdroj": r.get("zdroj", ""), "soubor": os.path.basename(ref_file)})

fields = ["objekt", "system", "rozmer", "reference_mm", "model_mm", "rozdil_mm", "rozdil_pct", "stav", "zdroj", "soubor"]
with open(os.path.join(OUT, "porovnani.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields, delimiter=";")
    w.writeheader()
    w.writerows(rows)

by_sys = defaultdict(list)
for r in rows:
    by_sys[r["system"] or "(nenalezeno)"].append(r)
parts_per_sys = defaultdict(set)
for o in objs:
    parts_per_sys[o.get("system", "")].add(o.name)

lines = ["# Měření modelu proti referenci", "",
         "Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. "
         "Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).", "",
         "| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \\|rozdíl\\| % | největší odchylka |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
tot = defaultdict(int)
for sysname in sorted(set(parts_per_sys) | set(by_sys)):
    rs = by_sys.get(sysname, [])
    measured_rows = [r for r in rs if r["stav"] != "CHYBI_V_MODELU"]
    ok = sum(r["stav"] == "OK" for r in rs)
    bad = sum(r["stav"] == "ODCHYLKA" for r in rs)
    miss = sum(r["stav"] == "CHYBI_V_MODELU" for r in rs)
    with_ref = len({r["objekt"] for r in measured_rows})
    mean = (sum(abs(r["rozdil_pct"]) for r in measured_rows) / len(measured_rows)) if measured_rows else None
    worst = max(measured_rows, key=lambda r: abs(r["rozdil_pct"]), default=None)
    worst_txt = f"{worst['objekt']} {worst['rozmer']} {worst['rozdil_pct']:+} %" if worst else "—"
    lines.append(f"| {sysname} | {len(parts_per_sys.get(sysname, ()))} | {with_ref} | {len(rs)} | {ok} | {bad} | {miss} | "
                 f"{'—' if mean is None else f'{mean:.1f}'} | {worst_txt} |")
    for k, v in (("parts", len(parts_per_sys.get(sysname, ()))), ("with_ref", with_ref), ("dims", len(rs)),
                 ("ok", ok), ("bad", bad), ("miss", miss)):
        tot[k] += v
all_measured = [r for r in rows if r["stav"] != "CHYBI_V_MODELU"]
mean_all = sum(abs(r["rozdil_pct"]) for r in all_measured) / len(all_measured) if all_measured else 0
lines.append(f"| **Celkem** | {tot['parts']} | {tot['with_ref']} | {tot['dims']} | {tot['ok']} | {tot['bad']} | {tot['miss']} | {mean_all:.1f} | |")
lines += ["", "Odchylky (seřazeno od největší):", "",
          "| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |", "| --- | --- | --- | --- | --- | --- | --- |"]
for r in sorted([r for r in rows if r["stav"] == "ODCHYLKA"], key=lambda r: -abs(r["rozdil_pct"])):
    lines.append(f"| {r['objekt']} | {r['rozmer']} | {r['reference_mm']} | {r['model_mm']} | {r['rozdil_mm']} | {r['rozdil_pct']} | {r['zdroj']} |")
with open(os.path.join(OUT, "SOUHRN.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"MERENI {len(objs)} objektu, {len(rows)} referencnich rozmeru, OK {tot['ok']}, odchylka {tot['bad']}, chybi {tot['miss']}, prumer {mean_all:.1f} %")

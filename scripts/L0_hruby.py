"""Level 0: the whole car as coarse blocks, one collection per system.

Run:  blender -b --factory-startup --python scripts/L0_hruby.py
Out:  parts/L0_hruby.blend, renders/L0_hruby.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = "L0 odhad z rozmeru 2112 (STAV.md Zdroje)"

c.reset_scene()
cols = {name: c.collection(name) for name in c.SYSTEMS}
mats = {name: c.material(name) for name in c.SYSTEMS}


def extruded_profile(name, pts, half_width, col, mat):
    """Side profile (x, z) extruded symmetrically across Y."""
    bm = bmesh.new()
    left = [bm.verts.new((x, half_width, z)) for x, z in pts]
    right = [bm.verts.new((x, -half_width, z)) for x, z in pts]
    bm.faces.new(left)
    bm.faces.new(list(reversed(right)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((left[i], left[j], right[j], right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return c.mesh_from_bmesh(name, bm, col, mat)


# --- Karoserie: lower body + greenhouse ------------------------------------
fx = c.FRONT_OVERHANG
rx = -(c.WHEELBASE + c.REAR_OVERHANG)
lower = [(fx, 0.22), (fx + 0.02, 0.50), (fx - 0.12, 0.70), (-0.50, 0.92),
         (-3.10, 0.99), (rx + 0.02, 0.95), (rx, 0.45), (rx + 0.06, 0.22)]
body = extruded_profile("Karoserie_spodek", lower, c.WIDTH / 2, cols["Karoserie"], mats["Karoserie"])
cabin = [(-0.50, 0.92), (-1.30, 1.40), (-2.60, c.HEIGHT), (-3.10, 0.99)]
greenhouse = extruded_profile("Karoserie_kabina", cabin, 0.66, cols["Skla"], mats["Skla"])

# wheel arches cut out of the lower body
for i, (x, track) in enumerate(((0.0, c.TRACK_FRONT), (-c.WHEELBASE, c.TRACK_REAR))):
    cutter = c.cylinder(f"_arch{i}", (x, 0, c.WHEEL_RADIUS), c.WHEEL_RADIUS + 0.05,
                        c.WIDTH + 0.2, cols["Karoserie"], axis="Y")
    mod = body.modifiers.new(f"Podbeh{i}", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter)
c.tag(body, "Karoserie", 0, SRC, "jeden blok bez dveri a panelu")
c.tag(greenhouse, "Skla", 0, SRC, "kabina jako jeden pruhledny klin")

# --- Kola -------------------------------------------------------------------
for name, x, track in (("PL", 0.0, c.TRACK_FRONT), ("PP", 0.0, -c.TRACK_FRONT),
                       ("ZL", -c.WHEELBASE, c.TRACK_REAR), ("ZP", -c.WHEELBASE, -c.TRACK_REAR)):
    y = track / 2
    w = c.cylinder(f"Kolo_{name}", (x, y, c.WHEEL_RADIUS), c.WHEEL_RADIUS,
                   c.TYRE_WIDTH, cols["Kola"], mats["Kola"], axis="Y")
    c.tag(w, "Kola", 0, "175/65 R14", "valec, bez disku")
    disc = c.cylinder(f"Brzda_{name}", (x, y - (0.05 if y > 0 else -0.05), c.WHEEL_RADIUS),
                      0.12 if x == 0 else 0.10, 0.03, cols["Brzdy"], mats["Brzdy"], axis="Y")
    c.tag(disc, "Brzdy", 0, SRC, "predni kotouc / zadni buben jako valec")

# --- Motor a prevodovka (pricne, pred prednim naprave) ------------------------
eng = c.box("Motor_blok_hlava", (0.28, -0.12, 0.50), (0.30, 0.46, 0.45),
            cols["Motor"], mats["Motor"], bevel=0.02)
c.tag(eng, "Motor", 0, SRC, "1.5 16V: blok + hlava jako kvadr")
gb = c.box("Prevodovka", (0.22, 0.30, 0.48), (0.30, 0.34, 0.32),
           cols["Spojka_Prevodovka"], mats["Spojka_Prevodovka"], bevel=0.02)
c.tag(gb, "Spojka_Prevodovka", 0, SRC, "spojka + prevodovka vlevo od motoru")

# --- Chlazeni ----------------------------------------------------------------
rad = c.box("Chladic", (0.70, 0.0, 0.48), (0.04, 0.60, 0.38), cols["Chlazeni"], mats["Chlazeni"])
c.tag(rad, "Chlazeni", 0, SRC)

# --- Elektrika ----------------------------------------------------------------
bat = c.box("Baterie", (0.45, 0.52, 0.60), (0.18, 0.24, 0.19),
            cols["Zapalovani_Elektrika"], mats["Zapalovani_Elektrika"])
c.tag(bat, "Zapalovani_Elektrika", 0, SRC, "umisteni vlevo v motorovem prostoru, neovereno")

# --- Palivo ------------------------------------------------------------------
tank = c.box("Palivova_nadrz", (-2.05, 0.0, 0.33), (0.45, 0.85, 0.22),
             cols["Palivo_Sani"], mats["Palivo_Sani"], bevel=0.03)
c.tag(tank, "Palivo_Sani", 0, SRC, "pod zadnimi sedadly, tvar odhad")

# --- Vyfuk -------------------------------------------------------------------
path = [Vector(p) for p in ((0.45, -0.05, 0.45), (0.45, -0.05, 0.22), (0.10, 0.05, 0.20),
                            (-1.20, 0.05, 0.20), (-2.70, 0.25, 0.22), (-3.30, 0.40, 0.25))]
curve = bpy.data.curves.new("Vyfuk", "CURVE")
curve.dimensions = "3D"
curve.bevel_depth = 0.025
spl = curve.splines.new("POLY")
spl.points.add(len(path) - 1)
for p, co in zip(spl.points, path):
    p.co = (*co, 1)
vy = bpy.data.objects.new("Vyfuk_trasa", curve)
cols["Vyfuk"].objects.link(vy)
vy.data.materials.append(mats["Vyfuk"])
c.tag(vy, "Vyfuk", 0, SRC, "trasa jako trubka, bez katalyzatoru a tlumicu")
for nm, x, ln in (("Katalyzator", -0.20, 0.35), ("Rezonator", -1.40, 0.45), ("Koncovy_tlumic", -2.95, 0.45)):
    y = 0.05 if x > -2.5 else 0.30
    t = c.cylinder(nm, (x, y, 0.21), 0.07 if nm != "Koncovy_tlumic" else 0.10, ln,
                   cols["Vyfuk"], mats["Vyfuk"], axis="X")
    c.tag(t, "Vyfuk", 0, SRC)

# --- Napravy -----------------------------------------------------------------
for s in (1, -1):
    st = c.cylinder(f"Tlumic_predni_{'L' if s > 0 else 'P'}", (0.0, s * 0.60, 0.52), 0.05, 0.55,
                    cols["Predni_naprava"], mats["Predni_naprava"], axis="Z")
    c.tag(st, "Predni_naprava", 0, SRC, "McPherson jako valec")
beam = c.box("Zadni_tlumic_pricka", (-2.30, 0.0, 0.28), (0.08, 1.20, 0.08),
             cols["Zadni_naprava"], mats["Zadni_naprava"])
c.tag(beam, "Zadni_naprava", 0, SRC, "torzni pricka, ramena chybi")
steer = c.box("Hreben_rizeni", (-0.10, 0.0, 0.40), (0.06, 0.80, 0.06), cols["Rizeni"], mats["Rizeni"])
c.tag(steer, "Rizeni", 0, SRC, "hrebenove rizeni bez posilovace")

# --- Interier ----------------------------------------------------------------
for nm, x, y in (("Sedadlo_ridic", -1.45, 0.37), ("Sedadlo_spolujezdec", -1.45, -0.37)):
    s = c.box(nm, (x, y, 0.55), (0.50, 0.48, 0.12), cols["Interier"], mats["Interier"])
    back = c.box(nm + "_operadlo", (x - 0.25, y, 0.85), (0.10, 0.48, 0.60), cols["Interier"], mats["Interier"])
    c.tag(s, "Interier", 0, SRC)
    c.tag(back, "Interier", 0, SRC)
rear = c.box("Zadni_lavice", (-2.35, 0.0, 0.55), (0.48, 1.25, 0.12), cols["Interier"], mats["Interier"])
c.tag(rear, "Interier", 0, SRC)
dash = c.box("Palubni_deska", (-0.70, 0.0, 0.85), (0.35, 1.36, 0.22), cols["Interier"], mats["Interier"])
c.tag(dash, "Interier", 0, SRC)

# --- Osvetleni ---------------------------------------------------------------
for s in (1, -1):
    hl = c.box(f"Svetlomet_{'L' if s > 0 else 'P'}", (fx - 0.06, s * 0.58, 0.64), (0.10, 0.38, 0.12),
               cols["Osvetleni"], mats["Osvetleni"])
    c.tag(hl, "Osvetleni", 0, SRC)

c.save(os.path.join(ROOT, "parts", "L0_hruby.blend"))
c.preview(os.path.join(ROOT, "renders", "L0_hruby.png"))
print("L0 OK", len(bpy.data.objects), "objects")

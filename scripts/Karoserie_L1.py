"""Level 1: body, glass, lighting and interior of the VAZ 2112, split into main parts.

Systems built here: Karoserie, Skla, Osvetleni, Interier (collection names from
common.SYSTEMS). Every other system stays with its own group's file.

Run:  blender -b --factory-startup --python scripts/Karoserie_L1.py
Out:  parts/Karoserie_L1.blend, renders/Karoserie_L1*.png

Side profile and all positions are estimates from the overall dimensions in
common.py and the familiar 2112 shape; no drawing was used yet (STAV.md Zdroje,
getoutlines blueprint still not downloaded).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = "L1 odhad z rozmeru 2112 (common.py) a tvaru 2112, bez vykresu"
SIDES = ((1, "L"), (-1, "P"))   # L = +Y (strana ridice), P = -Y

c.reset_scene()
GROUP = ("Karoserie", "Skla", "Osvetleni", "Interier")
cols = {n: c.collection(n) for n in GROUP}
mats = {n: c.material(n) for n in GROUP}

FX = c.FRONT_OVERHANG                       # 0.82  predni konec
RX = -(c.WHEELBASE + c.REAR_OVERHANG)       # -3.35 zadni konec
REAR_AXLE = -c.WHEELBASE
ARCH_R = c.WHEEL_RADIUS + 0.05              # podbeh: kolo + 5 cm vule


def hw(z):
    """Half-width of the greenhouse at height z: tumblehome, narrower towards the roof."""
    return 0.80 - (z - 0.96) * 0.36


# --- bmesh building blocks (several may go into one object) -----------------
def add_plate(bm, pts, t, n=None):
    """Flat n-gon from 3D points, thickened by t along its normal (or along n)."""
    pts = [Vector(p) for p in pts]
    if n is None:
        n = Vector((0, 0, 0))
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            n += Vector(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
    n = Vector(n).normalized() * t
    a = [bm.verts.new(p) for p in pts]
    b = [bm.verts.new(p + n) for p in pts]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[i], a[j], b[j], b[i]))


def add_prism(bm, pts_xz, y0, y1):
    """Side profile (x, z) extruded from y0 to y1."""
    add_plate(bm, [(x, y0, z) for x, z in pts_xz], y1 - y0, (0, 1, 0))


def add_bar(bm, p0, p1, w, t, n):
    """Flat bar from p0 to p1, width w, thickness t, lying across normal n."""
    p0, p1, n = Vector(p0), Vector(p1), Vector(n).normalized()
    s = n.cross(p1 - p0).normalized() * (w / 2)
    add_plate(bm, (p0 - s, p1 - s, p1 + s, p0 + s), t, n)


def add_box(bm, center, size):
    m = Matrix.Translation(center) @ Matrix.Diagonal((*size, 1.0))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def add_rod(bm, p0, p1, r, segments=16):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    m = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r, radius2=r,
                          depth=d.length, matrix=m)


def add_torus(bm, centre, normal, R, r, seg=32, seg2=8):
    q = Vector(normal).to_track_quat("Z", "Y")
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(seg2):
            b = 2 * math.pi * j / seg2
            local = Vector(((R + r * math.cos(b)) * math.cos(a),
                            (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            row.append(bm.verts.new(Vector(centre) + q @ local))
        rows.append(row)
    for i in range(seg):
        for j in range(seg2):
            i2, j2 = (i + 1) % seg, (j + 1) % seg2
            bm.faces.new((rows[i][j], rows[i2][j], rows[i2][j2], rows[i][j2]))


def make(name, bm, system, note="", poruchy=None, source=SRC):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = c.mesh_from_bmesh(name, bm, cols[system], mats[system])
    c.tag(obj, system, 1, source, note)
    if poruchy:
        obj["poruchy"] = poruchy
    return obj


def part(name, system, builder, note="", poruchy=None, source=SRC):
    bm = bmesh.new()
    builder(bm)
    return make(name, bm, system, note, poruchy, source)


def cut_arch(obj, x):
    cutter = c.cylinder("_podbeh", (x, 0, c.WHEEL_RADIUS), ARCH_R, c.WIDTH + 0.4,
                        cols["Karoserie"], axis="Y", segments=48)
    mod = obj.modifiers.new("Podbeh", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter)


def bevelled(obj, width):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = 2
    return obj


def tilted_box(name, system, center, size, tilt_deg, note="", poruchy=None, bevel=0.0):
    """Box rotated about Y around its centre; negative tilt leans the top backwards (-X)."""
    obj = c.box(name, (0, 0, 0), size, cols[system], mats[system], bevel=bevel)
    obj.location = center
    obj.rotation_euler = (0, math.radians(tilt_deg), 0)
    c.tag(obj, system, 1, SRC, note)
    if poruchy:
        obj["poruchy"] = poruchy
    return obj


# =============================================================================
# KAROSERIE
# =============================================================================
# Side-view key points (x, z), all estimates:
#   bonnet 0.74/0.70 -> cowl -0.48/0.925, windscreen -0.52/0.94 -> -1.27/1.385,
#   roof peak 1.435 at x=-2.0, roof end -2.68/1.40, hatch glass to -3.18/1.03,
#   tailgate lower panel down to 0.58, beltline 0.96..1.00, sills 0.19..0.33.

# --- Floor, tunnel, firewall, front side members ----------------------------
STEP_X = -1.74      # schod (heel kick) za prednimi sedadly; za nim zvysena podlaha nad nadrzi
TUN_HW = 0.155      # vnitrni polovicni sirka tunelu
TUN_TOP = 0.38      # vnitrni vyska stropu tunelu


def fw_x(z):
    """X of the sloped firewall at height z: -0.40 at the floor, -0.56 under the windscreen."""
    return -0.40 - 0.16 * (z - 0.21) / 0.69


part("Podlaha_predni", "Karoserie",
     lambda bm: [add_box(bm, ((-0.40 + STEP_X) / 2, s * (TUN_HW + 0.78) / 2, 0.205),
                         (-0.40 - STEP_X, 0.78 - TUN_HW, 0.03)) for s in (1, -1)],
     f"podlaha od paty prepazky (X=-0.40) po schod (X={STEP_X}); uprostred vyrez pro tunel",
     "Rez pod koberci (zatéká dveřmi nebo čelním sklem), prorezlé dno u prahů; mokrý koberec = hledat netěsnost.")
part("Podlaha_zadni_a_kufr", "Karoserie",
     lambda bm: (add_box(bm, ((STEP_X - 2.15) / 2, 0, 0.455), (STEP_X + 2.15, 1.56, 0.03)),
                 # mezi podbehy uzsi, u vezi pruzin jeste uzsi (pruzina prochazi do veze)
                 add_box(bm, (-2.255, 0, 0.455), (0.21, 1.14, 0.03)),
                 add_box(bm, (-2.46, 0, 0.455), (0.20, 0.86, 0.03)),
                 add_box(bm, (-2.705, 0, 0.455), (0.29, 1.14, 0.03)),
                 add_box(bm, (-3.065, 0, 0.455), (0.43, 1.56, 0.03)),
                 # schod: dve casti vedle vyrezu pro vyfuk, pod nimi volno pro lanka rucni brzdy
                 *[add_box(bm, (STEP_X - 0.0075, s * (TUN_HW + 0.78) / 2, 0.355),
                           (0.015, 0.78 - TUN_HW, 0.23)) for s in (1, -1)],
                 add_box(bm, (STEP_X - 0.0075, 0, (TUN_TOP + 0.47) / 2), (0.015, 2 * TUN_HW, 0.47 - TUN_TOP))),
     "zvysena podlaha (spodni strana Z=0.44) nad nadrzi a kufr; schod za prednimi sedadly "
     f"X={STEP_X} s vyrezem pro vyfuk; mezi podbehy uzsi; jamka rezervy chybi; otvor pro plnici hrdlo",
     "Voda v jamce rezervy (netěsné páté dveře nebo zadní světla), rez kolem nádrže.")


def tunnel(bm):
    for s in (1, -1):    # bocni steny
        add_box(bm, ((-0.40 + STEP_X) / 2, s * (TUN_HW + 0.0075), (0.19 + TUN_TOP) / 2),
                (-0.40 - STEP_X, 0.015, TUN_TOP - 0.19))
    add_box(bm, ((-0.40 + STEP_X) / 2, 0, TUN_TOP + 0.0075), (-0.40 - STEP_X, 2 * TUN_HW + 0.03, 0.015))


part("Tunel", "Karoserie", tunnel,
     "stredovy tunel: obraceny U otevreny dolu, vnitrek Y +-0.155, strop Z 0.38; uvnitr vyfuk, "
     "tahlo razeni a tahlo rucni brzdy",
     "Rez a propálení nad katalyzátorem / u závěsů výfuku; uvolněný tepelný štít drnčí.")
part("Stena_motoroveho_prostoru", "Karoserie",
     lambda bm: add_plate(bm, ((fw_x(0.21), 0.74, 0.21), (fw_x(0.21), TUN_HW + 0.015, 0.21),
                               (fw_x(TUN_TOP + 0.015), TUN_HW + 0.015, TUN_TOP + 0.015),
                               (fw_x(TUN_TOP + 0.015), -TUN_HW - 0.015, TUN_TOP + 0.015),
                               (fw_x(0.21), -TUN_HW - 0.015, 0.21), (fw_x(0.21), -0.74, 0.21),
                               (fw_x(0.90), -0.74, 0.90), (fw_x(0.90), 0.74, 0.90)), 0.02),
     "prepazka motor/kabina sikmo X -0.40 (dole) .. -0.56 (nahore), dole vykrojena pro tunel "
     "(katalyzator pod ni); pred ni hreben rizeni a posilovac brzd z Podvozek_L1, za ni pedaly",
     "Netěsné průchodky (kabeláž, lanko spojky) – voda a hluk z motoru v kabině.")
SPAR_NOTE = ("predni podelnik (odhad): na okraji motoroveho prostoru Y 0.45..0.55, prerusen nad osou "
             "poloos; predni cast nese levy silentblok motoru a konzolu vzpery, zadni cast klesa pod podlahu")
for s, sd in SIDES:
    part(f"Podelnik_predni_{sd}", "Karoserie",
         lambda bm, s=s: (add_box(bm, (0.39, s * 0.50, 0.33), (0.58, 0.10, 0.10)),
                          add_prism(bm, [(-0.08, 0.38), (-0.40, 0.27), (-0.85, 0.25), (-0.85, 0.19),
                                         (-0.40, 0.19), (-0.08, 0.28)], *sorted((s * 0.45, s * 0.55)))),
         SPAR_NOTE,
         "Rez a deformace po nárazu; praskliny u uchycení motoru a ramen.")
    part(f"Prah_{sd}", "Karoserie",
         lambda bm, s=s: add_box(bm, (-1.26, s * 0.80, 0.26), (1.72, 0.08, 0.14)),
         "prah mezi podbehy",
         "Nejčastější rez na 2112: prahy rezaví zevnitř, díry u zvedákových bodů; kontrolovat zespodu.")

for s, sd in SIDES:
    part(f"Podbeh_zadni_vnitrni_{sd}", "Karoserie",
         lambda bm, s=s: (add_box(bm, (-2.255, s * 0.58, 0.555), (0.21, 0.02, 0.23)),
                          add_box(bm, (-2.705, s * 0.58, 0.555), (0.29, 0.02, 0.23)),
                          add_box(bm, (-2.50, s * 0.69, 0.655), (0.70, 0.24, 0.03)),
                          # dutá vez nad pruzinou a tlumicem: dve cela, vnitrni stena, strop
                          *[add_box(bm, (x, s * 0.515, 0.6), (0.01, 0.17, 0.32)) for x in (-2.355, -2.565)],
                          add_box(bm, (-2.46, s * 0.425, 0.6), (0.22, 0.01, 0.32)),
                          add_box(bm, (-2.46, s * 0.515, 0.7555), (0.22, 0.18, 0.015))),
         "vnitrni zadni podbeh jako stena + strop nad kolem + duta vez pro pruzinu a tlumic "
         "(horni uchyceni Z=0.75 podle Podvozek_L1); stena az nad podlahou, rameno a trubky pod ni",
         "Rez na spoji vnitřního a vnějšího podběhu; zatéká do kufru.")

# --- Roof and upper side frames (A, B, C, D pillars + roof rail) -------------
roof = [(-1.27, 1.385), (-1.60, 1.42), (-2.00, 1.435), (-2.40, 1.425), (-2.68, 1.40)]
part("Strecha", "Karoserie",
     lambda bm: add_prism(bm, roof + [(x, z - 0.02) for x, z in reversed(roof)], -0.62, 0.62),
     "strecha s mirnym obloukem v podelnem smeru, bez prinemeneho prohnuti v Y")

for s, sd in SIDES:
    def side_frame(bm, s=s):
        n = (0, s, 0)
        y = lambda z: s * hw(z)  # noqa: E731
        add_bar(bm, (-0.50, s * 0.78, 0.93), (-1.27, s * 0.62, 1.385), 0.07, 0.03, n)   # A
        add_bar(bm, (-1.27, s * 0.62, 1.385), (-2.00, s * 0.62, 1.43), 0.05, 0.03, n)   # okap
        add_bar(bm, (-2.00, s * 0.62, 1.43), (-2.68, s * 0.60, 1.40), 0.05, 0.03, n)
        add_bar(bm, (-1.565, y(0.96), 0.96), (-1.565, y(1.42), 1.42), 0.08, 0.03, n)   # B
        add_bar(bm, (-2.37, y(0.99), 0.99), (-2.42, y(1.41), 1.41), 0.06, 0.03, n)     # C
        add_bar(bm, (-3.09, y(1.00), 1.00), (-2.72, y(1.40), 1.40), 0.10, 0.03, n)     # D
    part(f"Ram_bocni_{sd}", "Karoserie", side_frame,
         "sloupky A, B, C, D a okap jako ploche listy; sklon dovnitr (tumblehome)",
         "Rez u paty sloupku A a pod okapem; netěsnost okapu = voda na stropnici.")

# --- Front wings (with arch) and rear quarter panels (with arch) -------------
for s, sd in SIDES:
    wing_pts = [(0.72, 0.52), (0.74, 0.69), (-0.48, 0.92), (-0.51, 0.92), (-0.51, 0.33), (0.45, 0.33), (0.45, 0.52)]

    def wing(bm, s=s, wing_pts=wing_pts):
        y0, y1 = sorted((s * 0.80, s * 0.84))
        add_prism(bm, wing_pts, y0, y1)
        # horni lem blatniku mezi kapotou a bokem
        add_plate(bm, ((0.74, s * 0.73, 0.69), (0.74, s * 0.82, 0.69),
                       (-0.48, s * 0.82, 0.915), (-0.48, s * 0.75, 0.915)), 0.012, (0, 0, 1))
    w = part(f"Blatnik_predni_{sd}", "Karoserie", wing,
             "predni blatnik, sroubovany; vyrez podbehu kolem X=0",
             "Rez na hraně podběhu a u spodního konce za kolem (sbírá vodu a sůl).")
    cut_arch(w, 0.0)

    quarter = [(-2.12, 0.30), (-3.30, 0.30), (-3.32, 0.96), (-3.08, 1.00),
               (-2.37, 0.99), (-2.35, 0.74), (-2.14, 0.62)]
    q = part(f"Bocnice_zadni_{sd}", "Karoserie",
             lambda bm, s=s, quarter=quarter: add_prism(bm, quarter, *sorted((s * 0.79, s * 0.84))),
             "zadni bocnice (privarena) za zadnimi dvermi; vyrez podbehu kolem X=-2.492",
             "Rez zadního podběhu a u spoje s prahem; přes díry teče voda do kufru.")
    cut_arch(q, REAR_AXLE)

# --- Fuel filler (right rear, side P): neck route from Pohon_L1 Plnici_hrdlo ---
FILLER_ROUTE = [(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446),
                (-2.065, -0.696, 0.482), (-2.125, -0.73, 0.525), (-2.191, -0.752, 0.57),
                (-2.263, -0.77, 0.611), (-2.341, -0.783, 0.648), (-2.425, -0.79, 0.68),
                (-2.517, -0.794, 0.709), (-2.619, -0.797, 0.738), (-2.73, -0.799, 0.764),
                (-2.85, -0.80, 0.79), (-2.88, -0.80, 0.795)]   # stredova cara vyhlazene trubky z Pohon_L1, vzorkovano


def cut_with(obj, builder):
    bm = bmesh.new()
    builder(bm)
    me = bpy.data.meshes.new("_rez")
    bm.to_mesh(me)
    bm.free()
    cutter = bpy.data.objects.new("_rez", me)
    cols["Karoserie"].objects.link(cutter)
    mod = obj.modifiers.new("Otvor", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter)


def add_sweep(bm, route, r, seg=16):
    """Closed tube of radius r along a polyline, built from one swept curve (one clean cutter)."""
    cu = bpy.data.curves.new("_sweep", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = seg // 4
    cu.use_fill_caps = True
    spl = cu.splines.new("POLY")
    spl.points.add(len(route) - 1)
    for pt, co in zip(spl.points, route):
        pt.co = (*co, 1)
    ob = bpy.data.objects.new("_sweep", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm.from_mesh(me)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)


for target in ("Podlaha_zadni_a_kufr", "Podbeh_zadni_vnitrni_P", "Bocnice_zadni_P"):
    cut_with(bpy.data.objects[target], lambda bm: add_sweep(bm, FILLER_ROUTE, 0.05))
cut_with(bpy.data.objects["Bocnice_zadni_P"],
         lambda bm: add_box(bm, (-2.86, -0.815, 0.79), (0.12, 0.10, 0.12)))
bpy.data.objects["Podbeh_zadni_vnitrni_P"]["note"] += "; otvor pro plnici hrdlo"
bpy.data.objects["Bocnice_zadni_P"]["note"] += "; otvor dvirek nadrze kolem X=-2.86, Z=0.79"
part("Dvirka_nadrze", "Karoserie",
     lambda bm: add_box(bm, (-2.86, -0.846, 0.79), (0.11, 0.006, 0.11)),
     "dvirka palivove nadrze vpravo vzadu nad vickem (Pohon_L1 Vicko_nadrze)",
     "Zaseklý zámek nebo utržené lanko otevírání dvířek; rez pod dvířky a v misce hrdla.")

# --- Doors: lower panel + window frame (2112 has framed doors) ---------------
DOOR_GLASS = {
    "predni": [(-0.63, 0.97), (-1.52, 0.97), (-1.52, 1.36), (-1.28, 1.36)],
    "zadni": [(-1.61, 0.97), (-2.30, 0.98), (-2.30, 1.38), (-1.61, 1.38)],
}
DOOR_PANEL = {
    "predni": [(-0.52, 0.33), (-1.555, 0.33), (-1.555, 0.97), (-0.56, 0.95)],
    "zadni": [(-1.58, 0.33), (-2.08, 0.33), (-2.12, 0.62), (-2.33, 0.74), (-2.35, 0.98), (-1.58, 0.97)],
}
DOOR_FRAME = {   # (x, z) polyline of the frame above the beltline
    "predni": [(-0.58, 0.95), (-1.26, 1.39), (-1.54, 1.39), (-1.54, 0.97)],
    "zadni": [(-1.59, 0.97), (-1.59, 1.40), (-2.33, 1.40), (-2.33, 0.98)],
}
DOOR_FAULTS = {
    "predni": "Těsnění dveří propouští vodu do kabiny (mokrý koberec), povolené panty – dveře padají, "
              "zámek/táhla kliky, vázne stahování okna (mechanismus s lankem), rez na spodní hraně dveří.",
    "zadni": "Těsnění dveří propouští vodu, rez na spodní hraně, vázne zámek a dětská pojistka, "
             "stahování okna.",
}
for which in ("predni", "zadni"):
    for s, sd in SIDES:
        def door(bm, s=s, which=which):
            add_prism(bm, DOOR_PANEL[which], *sorted((s * 0.79, s * 0.84)))
            fr = DOOR_FRAME[which]
            for (x0, z0), (x1, z1) in zip(fr, fr[1:]):
                add_bar(bm, (x0, s * (hw(z0) + 0.01), z0), (x1, s * (hw(z1) + 0.01), z1),
                        0.03, 0.025, (0, s, 0))
        part(f"Dvere_{which}_{sd}", "Karoserie", door,
             f"{which} dvere: vnejsi panel pod okenni linii + ramecek okna", DOOR_FAULTS[which])

# --- Bonnet, grille, tailgate ------------------------------------------------
part("Kapota", "Karoserie",
     lambda bm: add_plate(bm, ((0.74, 0.72, 0.70), (0.74, -0.72, 0.70),
                               (-0.48, -0.76, 0.925), (-0.48, 0.76, 0.925)), 0.025),
     "kapota jako sikma deska, dlouha a nizka",
     "Utržené lanko zámku kapoty (nejde otevřít), rez na přední hraně od kamínků.")
part("Mrizka_chladice", "Karoserie",
     lambda bm: add_box(bm, (0.755, 0, 0.635), (0.03, 0.56, 0.08)),
     "uzka maska mezi svetlomety")

REAR_GLASS_N = Vector((-0.34, 0, 0.48)).normalized()   # normala zadniho skla (ven, nahoru-dozadu)


def tailgate(bm):
    lower = [(-3.29, 0.58), (-3.345, 0.58), (-3.335, 0.96), (-3.21, 1.03), (-3.18, 1.00), (-3.29, 0.94)]
    add_prism(bm, lower, -0.52, 0.52)
    add_bar(bm, (-2.67, -0.60, 1.415), (-2.67, 0.60, 1.415), 0.05, 0.025, REAR_GLASS_N)
    for s in (1, -1):
        add_bar(bm, (-2.67, s * 0.60, 1.415), (-3.20, s * 0.71, 1.03), 0.05, 0.025, REAR_GLASS_N)


part("Dvere_pate", "Karoserie", tailgate,
     "pate dvere (vyklopne): spodni panel mezi zadnimi svetly + ramecek zadniho skla",
     "Přetržené vodiče ve svazku u pantů pátých dveří (nesvítí osvětlení SPZ, netopí zadní sklo, "
     "nejde zadní stěrač), slabé plynové vzpěry (dveře nedrží nahoře), zámek, rez pod těsněním skla.")
part("Zadni_celo", "Karoserie",
     lambda bm: (add_box(bm, (-3.285, 0, 0.44), (0.03, 1.66, 0.28)),
                 *[add_box(bm, (-3.285, s * 0.68, 0.65), (0.03, 0.32, 0.14)) for s in (1, -1)]),
     "zadni panel pod patymi dvermi a pod svetly")

# --- Bumpers and mirrors -----------------------------------------------------
fb = part("Naraznik_predni", "Karoserie",
          lambda bm: (add_box(bm, (0.75, 0, 0.36), (0.14, 1.62, 0.30)),
                      *[add_box(bm, (0.55, s * 0.80, 0.37), (0.22, 0.05, 0.26)) for s in (1, -1)]),
          "plastovy naraznik se zatocenim na boky, x 0.68..0.82 (chladic hned za nim)",
          "Prasklé úchyty, utržený spodní spoiler (nízký nájezd).")
bevelled(fb, 0.03)
rb = part("Naraznik_zadni", "Karoserie",
          lambda bm: (add_box(bm, (-3.26, 0, 0.38), (0.18, 1.62, 0.32)),
                      *[add_box(bm, (-3.08, s * 0.80, 0.39), (0.22, 0.05, 0.26)) for s in (1, -1)]),
          "plastovy naraznik, x -3.35..-3.17",
          "Prasklé úchyty; za nárazníkem se drží bláto a rezaví zadní čelo.")
bevelled(rb, 0.03)
for s, sd in SIDES:
    part(f"Zrcatko_{sd}", "Karoserie",
         lambda bm, s=s: (add_box(bm, (-0.68, s * 0.92, 1.02), (0.07, 0.16, 0.10)),
                          add_box(bm, (-0.66, s * 0.835, 1.00), (0.05, 0.05, 0.03))),
         "vnejsi zrcatko na predni casti dveri (mimo sirku 1680)",
         "Uvolněný mechanismus nastavení (lanko/páčka zevnitř), prasklé sklíčko.")

# =============================================================================
# SKLA
# =============================================================================
GT = 0.005


def glass(name, pts3d, note, poruchy=None):
    return part(name, "Skla", lambda bm: add_plate(bm, pts3d, GT), note, poruchy)


glass("Sklo_celni",
      ((-0.52, 0.72, 0.945), (-0.52, -0.72, 0.945), (-1.27, -0.60, 1.39), (-1.27, 0.60, 1.39)),
      "celni sklo vlepene, sklon cca 30 st. od vodorovne (odhad)",
      "Prasklina od kamínku se šíří; netěsné lepení = voda na koberci u nohou a rez v rámu skla.")
glass("Sklo_zadni",
      ((-2.68, 0.58, 1.40), (-2.68, -0.58, 1.40), (-3.17, -0.69, 1.05), (-3.17, 0.69, 1.05)),
      "zadni sklo v patych dverich, s vyhrivanim",
      "Nefunguje vyhřívání (přerušené vlákno nebo vodič v pantu pátých dveří).")
for which, pts in DOOR_GLASS.items():
    for s, sd in SIDES:
        glass(f"Sklo_dveri_{which}_{sd}",
              [(x, s * hw(z), z) for x, z in pts],
              f"stahovaci sklo {which}ch dveri, sklon podle tumblehome",
              "Sklo drhne nebo padá – vytahané lanko / vodítka stahovačky.")
for s, sd in SIDES:
    glass(f"Sklo_bocni_zadni_{sd}",
          [(x, s * hw(z), z) for x, z in ((-2.44, 0.99), (-3.00, 1.00), (-2.73, 1.36), (-2.44, 1.37))],
          "pevne bocni okenko za zadnimi dvermi")

# =============================================================================
# OSVETLENI
# =============================================================================
for s, sd in SIDES:
    part(f"Svetlomet_{sd}", "Osvetleni",
         lambda bm, s=s: add_box(bm, (0.69, s * 0.52, 0.62), (0.12, 0.40, 0.12)),
         "blok svetlometu (potkavaci + dalkove), x 0.63..0.75",
         "Zamlžené/zažloutlé sklo, spálená žárovka H4, zkorodovaný konektor; "
         "svítí nízko – viz korektor sklonu.")
    part(f"Korektor_sklonu_{sd}", "Osvetleni",
         lambda bm, s=s: (add_rod(bm, (0.63, s * 0.45, 0.63), (0.595, s * 0.45, 0.63), 0.025),
                          add_rod(bm, (0.63, s * 0.62, 0.60), (0.60, s * 0.62, 0.60), 0.008)),
         "korektor sklonu na zadni strane svetlometu (motorek ovladany kolieckem na palubce) "
         "+ serizovaci sroub; poloha odhad",
         "Světla míří moc nízko: zkontrolovat (1) kolečko korektoru na palubce v poloze 0; "
         "(2) zadřený nebo vadný motorek korektoru – reflektor zůstane dole; (3) seřizovací šrouby. "
         "Zvednutý zadek naklání auto přídí dolů, takže světla míří níž – po úpravě podvozku seřídit na stanici.")
    part(f"Smerovka_predni_{sd}", "Osvetleni",
         lambda bm, s=s: add_box(bm, (0.68, s * 0.755, 0.62), (0.10, 0.07, 0.10)),
         "predni smerovka na vnejsim konci svetlometu (odhad umisteni)",
         "Spálená žárovka nebo zkorodovaná objímka – rychlé blikání ukazatele.")
    part(f"Opakovac_smerovky_{sd}", "Osvetleni",
         lambda bm, s=s: add_box(bm, (0.30, s * 0.845, 0.62), (0.06, 0.01, 0.025)),
         "bocni opakovac na blatniku")
    part(f"Svetlo_zadni_{sd}", "Osvetleni",
         lambda bm, s=s: add_box(bm, (-3.31, s * 0.67, 0.84), (0.06, 0.30, 0.24)),
         "zadni sdruzena svitilna (obrys, brzdove, smerovka, couvaci/mlhovka) na rohu karoserie",
         "Zatéká do svítilny i do kufru (těsnění), propálené kontakty desky s objímkami.")
part("Osvetleni_SPZ", "Osvetleni",
     lambda bm: add_box(bm, (-3.352, 0, 0.80), (0.02, 0.12, 0.025)),
     "osvetleni registracni znacky na patych dverich nad SPZ",
     "Nesvítí: přerušený vodič ve svazku u pantů pátých dveří nebo zkorodovaná objímka.")
part("Ovladac_korektoru", "Osvetleni",
     lambda bm: add_rod(bm, (-1.00, 0.62, 0.86), (-1.02, 0.62, 0.86), 0.015),
     "kolecko korektoru sklonu na palubni desce vlevo dole od volantu (odhad umisteni)",
     "Poloha 0 = nezatížené auto; vyšší čísla světla sklápějí dolů.")

# =============================================================================
# INTERIER
# =============================================================================
SEAT_FAULTS = ("Prasklý rám nebo vytahané pružiny sedáku, zaseklé kolejnice podélného posuvu, "
               "ulomená páčka sklonu opěradla.")
for nm, y in (("ridic", 0.37), ("spolujezdec", -0.37)):
    c.tag(bevelled(c.box(f"Sedadlo_{nm}_sedak", (-1.45, y, 0.47), (0.50, 0.48, 0.12),
                         cols["Interier"], mats["Interier"]), 0.03),
          "Interier", 1, SRC, "sedak na kolejnicich")
    bpy.data.objects[f"Sedadlo_{nm}_sedak"]["poruchy"] = SEAT_FAULTS
    tilted_box(f"Sedadlo_{nm}_operadlo", "Interier", (-1.76, y, 0.82), (0.10, 0.48, 0.60), -18,
               "operadlo sklonene cca 18 st.", bevel=0.03)
    tilted_box(f"Sedadlo_{nm}_oprerka", "Interier", (-1.88, y, 1.20), (0.08, 0.26, 0.17), -12,
               "opierka hlavy", bevel=0.02)
    part(f"Sedadlo_{nm}_kolejnice", "Interier",
         lambda bm, y=y: [add_box(bm, (-1.43, y + d, 0.31), (0.56, 0.03, 0.17)) for d in (-0.18, 0.18)],
         "kolejnice podelneho posuvu se stojany", SEAT_FAULTS)
c.tag(bevelled(c.box("Zadni_lavice_sedak", (-2.01, 0, 0.545), (0.48, 1.12, 0.14),
                     cols["Interier"], mats["Interier"]), 0.03),
      "Interier", 1, SRC, "zadni sedak na zvysene podlaze nad nadrzi, pred vezemi zadnich pruzin; mista na nohy temer nic (odhad rozmeru)")
tilted_box("Zadni_lavice_operadlo", "Interier", (-2.34, 0, 0.88), (0.10, 1.14, 0.56), -20,
           "sklopne opěradlo zadni lavice", "Zámek sklopného opěradla nedrží (chrastí).", bevel=0.03)

part("Palubni_deska", "Interier",
     lambda bm: add_prism(bm, [(-0.50, 0.92), (-0.72, 1.00), (-1.00, 0.97), (-1.02, 0.86),
                               (-0.90, 0.76), (-0.62, 0.79), (-0.54, 0.85)], -0.72, 0.72),
     "palubni deska jako profil pres celou sirku; pod ni volne misto pro pedaly a sloupek",
     "Vrzání a chrastění úchytů; pod ní pojistková skříň a konektory (vlhkost od čelního skla).")
part("Pristrojovy_stit", "Interier",
     lambda bm: (add_box(bm, (-0.95, 0.37, 0.92), (0.05, 0.30, 0.12)),
                 add_plate(bm, ((-0.84, 0.53, 1.00), (-0.84, 0.21, 1.00),
                                (-1.00, 0.21, 0.995), (-1.00, 0.53, 0.995)), 0.012, (0, 0, 1))),
     "pristrojovy stit (otackomer, tachometr, palivo, teplota) se stitkem proti odleskum",
     "Tachometr nejde nebo skáče (snímač rychlosti na převodovce), studené spoje na desce stítu, "
     "kontrolka Check Engine svítí – číst chyby přes OBD.")

# Steering: wheel -> upper column -> universal joint -> intermediate shaft -> pinion on the rack.
WHEEL = Vector((-1.02, 0.37, 0.93))
# Upper universal joint of the Rizeni group's intermediate shaft (Podvozek_L1: Kardan_rizeni_horni);
# the shaft, pinion and rack below it belong to Rizeni.
JOINT = Vector((-0.52, 0.37, 0.64))
COL_DIR = (JOINT - WHEEL).normalized()
part("Volant", "Interier",
     lambda bm: (add_torus(bm, WHEEL, COL_DIR, 0.185, 0.014),
                 add_rod(bm, WHEEL - COL_DIR * 0.02, WHEEL + COL_DIR * 0.05, 0.05),
                 *[add_rod(bm, WHEEL, WHEEL + (COL_DIR.cross(Vector(v)).normalized() * 0.18), 0.01, 8)
                   for v in ((0, 0, 1), (0, 0, -1))]),
     "volant prumer cca 370 mm, kolmy ke sloupku")
part("Sloupek_rizeni", "Interier",
     lambda bm: (add_rod(bm, WHEEL + COL_DIR * 0.05, JOINT, 0.028),
                 add_box(bm, WHEEL + COL_DIR * 0.14, (0.10, 0.12, 0.10))),
     "horni sloupek v trubce s krytem spinacu, sklon cca 35 st.; konci v hornim kardanu "
     "mezihridele (Rizeni, X=-0.52 Z=0.64)",
     "Vůle nebo klepání ve sloupku a kardanu (klepe na nerovnostech), vadný spínač pod volantem "
     "(blinkry, stěrače), opotřebený zámek řízení.")

# Pedal box (left-hand drive: driver at +Y). Left to right as seen by the driver: clutch, brake, accelerator.
part("Pedalovy_blok", "Interier",
     lambda bm: add_box(bm, (-0.58, 0.44, 0.74), (0.10, 0.34, 0.08)),
     "konzola pedalu na prepazce za posilovacem brzd (Podvozek_L1, Y=0.45)")
for nm, y, top, pad, fault in (
        ("Pedal_spojky", 0.58, (-0.60, 0.74), (-0.76, 0.38),
         "Opotřebená plastová pouzdra čepu (pedál vrže, má boční vůli), vytahané nebo přetržené lanko spojky."),
        ("Pedal_brzdy", 0.45, (-0.60, 0.74), (-0.76, 0.38),
         "Spínač brzdových světel u pedálu (nesvítí nebo svítí stále), vrzání čepu."),
        ("Pedal_plynu", 0.27, (-0.58, 0.68), (-0.78, 0.30),
         "Vytahané lanko plynu, zadrhávání; pedál se nevrací.")):
    part(nm, "Interier",
         lambda bm, y=y, top=top, pad=pad: (
             add_bar(bm, (top[0], y, top[1]), (pad[0], y, pad[1]), 0.02, 0.008, (0, 1, 0)),
             add_box(bm, (pad[0] - 0.01, y, pad[1] - 0.02), (0.02, 0.08 if "plynu" not in nm else 0.06, 0.07))),
         "zaveseny pedal z pedaloveho bloku", fault)

part("Paka_rucni_brzdy", "Interier",
     lambda bm: (add_box(bm, (-1.22, 0, 0.405), (0.10, 0.06, 0.03)),
                 add_rod(bm, (-1.20, 0, 0.41), (-1.50, 0, 0.52), 0.014),
                 add_rod(bm, (-1.40, 0, 0.485), (-1.52, 0, 0.528), 0.022)),
     "paka mezi prednimi sedadly na tunelu, cep vpredu (X=-1.20 jako Konzola_paky_rucni v Brzdy), "
     "rukojet vzadu nahore",
     "Vytahaná lanka – páka jde moc vysoko (víc než 4–5 cvaknutí), opotřebená západka, "
     "zarezlá lanka u zadních bubnů; špatně držící ruční brzda na kopci.")
part("Radici_paka", "Interier",
     lambda bm: (add_rod(bm, (-0.865, 0, 0.33), (-1.02, 0, 0.64), 0.008),
                 add_rod(bm, (-1.01, 0, 0.62), (-1.04, 0, 0.68), 0.022),
                 add_rod(bm, (-0.875, 0, 0.39), (-0.90, 0, 0.45), 0.06)),
     "radici paka s hlavici a manzetou na tunelu; pata na X=-0.87, kde konci tahlo razeni "
     "ze Spojka_Prevodovka",
     "Vůle a nepřesné řazení (opotřebené pouzdro kulisy/tahla), drhnoucí zpátečka, roztržená manžeta.")

# OBD: 16-pin socket under the dash to the right of the steering column, on a metal bracket.
part("OBD_drzak", "Interier",
     lambda bm: (add_box(bm, (-0.80, 0.17, 0.755), (0.06, 0.08, 0.004)),
                 add_box(bm, (-0.828, 0.17, 0.72), (0.004, 0.08, 0.07))),
     "plechovy uhelnik pod palubkou vpravo od sloupku (poloha a rozmer odhad)")
part("OBD_zasuvka", "Interier",
     lambda bm: add_box(bm, (-0.842, 0.17, 0.715), (0.022, 0.045, 0.02)),
     "diagnosticka zasuvka OBD, 16 pinu (J1962), u 2112 komunikace po K-Line pres imobilizer",
     "Tester se nepřipojí: spálená pojistka napájení zásuvky (pin 16), K-Line blokovaná "
     "imobilizérem (APS), uvolněné nebo zkorodované piny, chybějící kostra (piny 4/5).")

# =============================================================================
c.save(os.path.join(ROOT, "parts", "Karoserie_L1.blend"))
counts = {n: len(cols[n].objects) for n in GROUP}
print("Karoserie_L1 OK", counts)
c.preview(os.path.join(ROOT, "renders", "Karoserie_L1.png"))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L1_bok.png"), view=(0.0, -1.0, 0.02))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L1_zadek.png"), view=(-1.0, 1.1, 0.5))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L1_spodek.png"), view=(0.35, -0.45, -1.0))
for n in ("Karoserie", "Skla"):
    cols[n].hide_render = True
c.preview(os.path.join(ROOT, "renders", "Karoserie_L1_interier.png"), view=(0.6, -0.8, 1.0))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L1_ridic.png"), view=(-1.0, -0.15, 0.35))


def closeup(path, centre, dist, view):
    """Render like c.preview, but aimed at one region instead of framing everything."""
    scene = bpy.context.scene
    cam = bpy.data.objects.new("CloseCam", bpy.data.cameras.new("CloseCam"))
    scene.collection.objects.link(cam)
    centre = Vector(centre)
    cam.location = centre + Vector(view).normalized() * dist
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


closeup(os.path.join(ROOT, "renders", "Karoserie_L1_pedaly.png"), (-0.72, 0.30, 0.60), 1.5, (-0.25, -1.0, 0.05))

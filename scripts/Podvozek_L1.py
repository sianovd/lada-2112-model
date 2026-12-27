"""Level 1: chassis group - front axle, rear axle, brakes, steering, wheels.

Builds only the collections Predni_naprava, Zadni_naprava, Brzdy, Rizeni, Kola.
Every part is a separate object with system/level/source/note and, where the
part commonly fails, a Czech "poruchy" text for the owner.

Run:  blender -b --factory-startup --python scripts/Podvozek_L1.py
Out:  parts/Podvozek_L1.blend, renders/Podvozek_L1.png, renders/Podvozek_L1_spodek.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Euler, Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))
GROUP = ("Predni_naprava", "Zadni_naprava", "Brzdy", "Rizeni", "Kola")

# --- sources ------------------------------------------------------------------
S_FAM = "odhad podle konstrukce rodiny VAZ 2108-2112 (vazbook.ru 2112, schemata podvozku)"
S_WHEEL = ("175/65 R14; disk 5Jx14 ET35, 4x98, DIA 58,6 = katalogova hodnota "
           "2110-2112, na aute neovereno")
S_BRAKE = "rozmery brzd: katalogove hodnoty 2110-2112 (kotouc 239x20 vetrany, buben 200) - odhad"

# --- key positions (m), see common.py for the coordinate system -----------------
R = c.WHEEL_RADIUS                 # wheel centre height
FY = c.TRACK_FRONT / 2             # front wheel centre |y|
RY = c.TRACK_REAR / 2              # rear wheel centre |y|
RX = -c.WHEELBASE                  # rear axle x
ET = 0.035                         # rim offset: hub face sits 35 mm outboard of rim centre
HUB_F = FY + ET                    # front hub face |y|
HUB_R = RY + ET                    # rear hub face |y|
RACK_X, RACK_Z = -0.240, 0.480     # rack axis, just ahead of the slanted bulkhead (odhad)

c.reset_scene()
cols = {n: c.collection(n) for n in GROUP}
mats = {n: c.material(n) for n in GROUP}
mats["pneu"] = c.material("Kola_pneu", (0.04, 0.04, 0.04, 1.0), roughness=0.8)
mats["disk"] = c.material("Kola_disk", (0.42, 0.43, 0.45, 1.0), metallic=0.6, roughness=0.4)
mats["pruzina"] = c.material("Pruzina", (0.75, 0.80, 0.30, 1.0))
mats["pryz"] = c.material("Pryz", (0.10, 0.10, 0.10, 1.0), roughness=0.9)
mats["potrubi"] = c.material("Brzdove_potrubi", (0.95, 0.55, 0.20, 1.0), metallic=0.5)
mats["lanko"] = c.material("Lanko_rucni", (0.95, 0.85, 0.15, 1.0))

SIDES = ((1, "L"), (-1, "P"))      # +Y = left = driver side


def put(obj, system, source=S_FAM, note="", poruchy=None):
    c.tag(obj, system, 1, source, note)
    if poruchy:
        obj["poruchy"] = poruchy
    return obj


# --- local geometry helpers ------------------------------------------------------
def flat_caps(obj, smooth=True):
    """Smooth the round sides, keep n-gon caps flat so cylinders do not look like domes."""
    for p in obj.data.polygons:
        p.use_smooth = smooth and len(p.vertices) == 4
    return obj


def _finish(name, bm, system, mat, smooth=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = c.mesh_from_bmesh(name, bm, cols[system], mat or mats[system])
    return flat_caps(obj, smooth)


def rod(name, p1, p2, r, system, mat=None, seg=16):
    """Cylinder from point p1 to point p2."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length)
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
    for v in bm.verts:
        v.co = rot @ v.co + (p1 + p2) / 2
    return _finish(name, bm, system, mat)


def obox(name, center, size, system, mat=None, rot=(0, 0, 0)):
    """Box with its own rotation (radians, XYZ euler), vertices in world space."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    m = Euler(rot).to_matrix()
    for v in bm.verts:
        v.co = m @ Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(center)
    obj = _finish(name, bm, system, mat)
    for p in obj.data.polygons:
        p.use_smooth = False
    return obj


def ball(name, center, r, system, mat=None):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
    for v in bm.verts:
        v.co += Vector(center)
    return _finish(name, bm, system, mat)


def lathe(name, profile, cx, cz, side, system, mat=None, seg=48, a0=0.0, a1=2 * math.pi,
          smooth=False):
    """Revolve a closed (radius, |y|) profile around the transverse axis at (cx, cz).

    side = +1 builds at +Y (left), -1 mirrors to the right. A partial angle
    range (a0..a1, measured from +X toward +Z) gives an arc segment, capped.
    """
    full = abs(a1 - a0 - 2 * math.pi) < 1e-6
    steps = seg if full else max(4, int(seg * (a1 - a0) / (2 * math.pi)))
    bm = bmesh.new()
    rings = []
    for i in range(steps + (0 if full else 1)):
        t = a0 + (a1 - a0) * i / steps
        rings.append([bm.verts.new((cx + r * math.cos(t), side * y, cz + r * math.sin(t)))
                      for r, y in profile])
    n = len(profile)
    pairs = len(rings) if full else len(rings) - 1
    for i in range(pairs):
        a, b = rings[i], rings[(i + 1) % len(rings)]
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((a[j], a[k], b[k], b[j]))
    if not full:
        bm.faces.new(rings[0])
        bm.faces.new(list(reversed(rings[-1])))
    return _finish(name, bm, system, mat, smooth)


def tube(name, pts, r, system, mat=None, smooth=True):
    """Curve object with round bevel: brake lines, cables, bars."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    if smooth:
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for bp, co in zip(sp.bezier_points, pts):
            bp.co = co
            bp.handle_left_type = bp.handle_right_type = "AUTO"
    else:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, co in zip(sp.points, pts):
            p.co = (*co, 1)
    obj = bpy.data.objects.new(name, cu)
    cols[system].objects.link(obj)
    obj.data.materials.append(mat or mats[system])
    return obj


def spring(name, p1, p2, mean_r, wire_r, turns, system, mat=None):
    """Coil spring as a helix curve between seat points p1 and p2."""
    p1, p2 = Vector(p1), Vector(p2)
    ax = p2 - p1
    u = ax.orthogonal().normalized()
    w = ax.normalized().cross(u)
    steps = int(turns * 16)
    pts = []
    for i in range(steps + 1):
        f = i / steps
        a = 2 * math.pi * turns * f
        pts.append(tuple(p1 + ax * f + (u * math.cos(a) + w * math.sin(a)) * mean_r))
    return tube(name, pts, wire_r, system, mat or mats["pruzina"], smooth=False)


def axis_point(p1, p2, f):
    p1, p2 = Vector(p1), Vector(p2)
    return tuple(p1 + (p2 - p1) * f)


# =================================================================================
# KOLA
# =================================================================================
TYRE = [(0.180, -0.066), (0.205, -0.084), (0.240, -0.0875), (0.272, -0.083),
        (0.2875, -0.068), (0.2915, -0.045), (0.2915, 0.045), (0.2875, 0.068),
        (0.272, 0.083), (0.240, 0.0875), (0.205, 0.084), (0.180, 0.066)]
RIM_OUT = [(0.186, -0.071), (0.180, -0.066), (0.178, -0.050), (0.163, -0.030),
           (0.163, 0.012), (0.178, 0.030), (0.180, 0.066), (0.186, 0.071)]
RIM = RIM_OUT + [(r - 0.004, d) for r, d in reversed(RIM_OUT)]


def rim(name, x, yc, s):
    """Steel rim: barrel + centre disc with 58.6 bore and 4 bolt holes on PCD 98."""
    barrel = lathe(name + "_rafek", [(r, yc + d) for r, d in RIM],
                   x, R, s, "Kola", mats["disk"])
    disc_y = s * (yc + ET + 0.003)
    disc = c.cylinder(name, (x, disc_y, R), 0.177, 0.006, cols["Kola"], mats["disk"], axis="Y")
    holes = [((x, disc_y, R), 0.0293)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        holes.append(((x + 0.049 * math.cos(a), disc_y, R + 0.049 * math.sin(a)), 0.0070))
    for k in range(4):   # ventilation windows between the bolt holes (shape simplified)
        a = k * math.pi / 2
        holes.append(((x + 0.110 * math.cos(a), disc_y, R + 0.110 * math.sin(a)), 0.020))
    for i, (cen, r) in enumerate(holes):
        cut = c.cylinder(f"_cut{i}", cen, r, 0.05, cols["Kola"], axis="Y", segments=24)
        mod = disc.modifiers.new(f"Otvor{i}", "BOOLEAN")
        mod.object = cut
        mod.operation = "DIFFERENCE"
        bpy.context.view_layer.objects.active = disc
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut)
    bm = bmesh.new()
    bm.from_mesh(disc.data)
    bm.from_mesh(barrel.data)
    bm.to_mesh(disc.data)
    bm.free()
    bpy.data.objects.remove(barrel)
    return flat_caps(disc, smooth=False)


for x, yc, tag in ((0.0, FY, "P"), (RX, RY, "Z")):
    for s, sn in SIDES:
        n = tag + sn
        t = lathe(f"Pneu_{n}", [(r, yc + d) for r, d in TYRE], x, R, s, "Kola", mats["pneu"],
                  smooth=True)
        put(t, "Kola", S_WHEEL, "profil pneu zjednoduseny, bez dezenu",
            "Stáří pneu (DOT na boku) a praskliny boku. Sjetí na vnitřní/vnější hraně = špatná "
            "geometrie (sbíhavost, odklon) nebo vůle v podvozku; vybrané plošky = tlumiče. "
            "Pomalé upouštění = koroze lemu disku nebo ventilek.")
        d = rim(f"Disk_kola_{n}", x, yc, s)
        put(d, "Kola", S_WHEEL, "lisovany ocelovy disk: rafek + stred s otvorem 58,6, 4 otvory "
            "pro kolove srouby na rozteci 98, 4 vetraci otvory (tvar zjednodusen)",
            "Ohnutý disk: vibrace volantu v určité rychlosti. Koroze lemu: pneu upouští. "
            "Zapečené nebo přetažené kolové šrouby (VAZ má šrouby, ne matice) – při defektu "
            "nejdou povolit; povolené šrouby: klepání, kolo se může utrhnout.")


# =================================================================================
# PREDNI NAPRAVA (MacPherson) + RIZENI + PREDNI BRZDY, per side
# =================================================================================
for s, sn in SIDES:
    n = "P" + sn          # front wheel suffix: PL / PP
    # strut axis: bottom clamp on the knuckle -> top mount under the strut tower
    sb = (-0.010, s * 0.620, 0.40)
    st = (-0.040, s * 0.555, 0.78)
    put(rod(f"Tlumic_predni_{n}", sb, axis_point(sb, st, 0.62), 0.025, "Predni_naprava"),
        "Predni_naprava", S_FAM, "teleso tlumice (vlozka v pouzdru stojky)",
        "Vyteklý nebo unavený tlumič: houpání, auto „plave“, ťukání přes nerovnosti, "
        "vybrané plošky na pneu, delší brzdná dráha.")
    put(rod(f"Pistnice_predni_{n}", axis_point(sb, st, 0.62), st, 0.010, "Predni_naprava"),
        "Predni_naprava", S_FAM, "pistnice tlumice s dorazem a prachovkou (zjednoduseno)")
    seat = axis_point(sb, st, 0.30)
    cup = rod(f"Miska_pruziny_predni_{n}", seat, axis_point(sb, st, 0.32), 0.078, "Predni_naprava")
    put(cup, "Predni_naprava", S_FAM, "spodni miska pruziny privarena ke stojce")
    put(spring(f"Pruzina_predni_{n}", axis_point(sb, st, 0.32), axis_point(sb, st, 0.93),
               0.062, 0.0065, 5.5, "Predni_naprava"),
        "Predni_naprava", S_FAM, "vinuta pruzina, prumer a pocet zavitu odhad",
        "Prasklý konec pružiny (často dole u misky): klepání, auto na jedné straně níž. "
        "Sednutá pružina: menší světlá výška, tlumič dorazí na doraz.")
    put(rod(f"Horni_ulozeni_{n}", axis_point(sb, st, 0.96), axis_point(sb, st, 1.04), 0.070,
            "Predni_naprava", mats["pryz"]),
        "Predni_naprava", S_FAM, "horni oporu s lozisekm stojky pod blatnikem (strut tower)",
        "Opotřebovaná pryž horní opory nebo ložisko: klepání nahoře přes nerovnosti, "
        "cvakání či vrzání při točení volantem na místě, volant se nevrací.")

    # knuckle, hub, steering arm, lower ball joint
    put(obox(f"Tehlice_{n}", (-0.005, s * 0.6375, 0.29), (0.10, 0.075, 0.28), "Predni_naprava"),
        "Predni_naprava", S_FAM, "tehlice (otocny cep) jako kvadr; nahore 2 srouby ke stojce "
        "(horni sroub vystredny - nastaveni odklonu, mozna)")
    put(rod(f"Naboj_predni_{n}", (0, s * 0.650, R), (0, s * 0.727, R), 0.035, "Predni_naprava"),
        "Predni_naprava", S_FAM, "naboj s dvouradym loziskem v tehlici; uvnitr drazkovani "
        "poloosy (poloosa patri skupine pohon)",
        "Opotřebené ložisko náboje: hučení rostoucí s rychlostí, mění se v zatáčce, vůle "
        "kola při kývání nahoře/dole. Povolená matice náboje: klepání, zničí ložisko.")
    put(rod(f"Priruba_naboje_{n}", (0, s * 0.727, R), (0, s * 0.735, R), 0.058, "Predni_naprava"),
        "Predni_naprava", S_FAM, "priruba naboje, na ni brzdovy kotouc a kolo")
    put(rod(f"Otocna_paka_{n}", axis_point(sb, st, 0.06), (-0.150, s * 0.600, 0.43), 0.012,
            "Predni_naprava"),
        "Predni_naprava", S_FAM, "otocna paka privarena/prisroubovana ke stojce, miri dozadu; "
        "u rodiny 2108 je paka na stojce, ne na tehlici")
    put(ball(f"Kulovy_cep_{n}", (0.0, s * 0.635, 0.160), 0.024, "Predni_naprava"),
        "Predni_naprava", S_FAM, "spodni kulovy cep spojuje rameno s tehlici",
        "Vytlučený kulový čep: klepání zespodu, vůle kola. Při utržení čepu kolo "
        "vypadne z podběhu – nebezpečné; kontrolovat při každé výměně pneu.")

    # lower control arm, inner bracket, longitudinal brace rod
    inner = (0.010, s * 0.410, 0.235)
    put(rod(f"Spodni_rameno_{n}", (0.0, s * 0.630, 0.160), inner, 0.020, "Predni_naprava"),
        "Predni_naprava", S_FAM, "spodni pricne rameno; vnitrni silentblok + podelna vzpera",
        "Opotřebovaný vnitřní silentblok: klepání, kolo „ujíždí“ při brždění, "
        "nestabilní přímý směr, nerovnoměrné sjetí pneu.")
    put(obox(f"Kronstejn_ramene_{n}", (0.010, s * 0.420, 0.252), (0.07, 0.05, 0.035),
             "Predni_naprava"),
        "Predni_naprava", S_FAM, "drzak vnitrniho uchyceni ramene na podelniku karoserie "
        "(pomocny ram 2108-2112 nema, mozna je pod motorem jen pricka - odhad)")
    put(rod(f"Podelna_vzpera_{n}", (0.0, s * 0.540, 0.172), (0.420, s * 0.420, 0.245), 0.011,
            "Predni_naprava"),
        "Predni_naprava", S_FAM, "podelna vzpera (rastjazka) - drzi rameno v podelnem smeru, "
        "vede dopredu ke kronstejnu na karoserii",
        "Opotřebovaná pryžová pouzdra vzpěry: klepání, cukání volantu při brždění, mění se "
        "záklon rejdového čepu – auto táhne do strany. Záklon se nastavuje podložkami na "
        "vzpěře. Ohnutá vzpěra po nárazu na obrubník.")
    put(obox(f"Kronstejn_vzpery_{n}", (0.440, s * 0.420, 0.252), (0.07, 0.06, 0.035),
             "Predni_naprava"),
        "Predni_naprava", S_FAM, "kronstejn vzpery a stabilizatoru na karoserii, poloha odhad")

    # anti-roll bar link
    put(rod(f"Tycka_stabilizatoru_{n}", (0.050, s * 0.480, 0.245), (0.050, s * 0.480, 0.172),
            0.008, "Predni_naprava"),
        "Predni_naprava", S_FAM, "spojovaci tycka (stojka) stabilizatoru k ramenu; zda je to "
        "tycka nebo primo pryzove uchyceni na rameni - mozna",
        "Vytlučené pryže / čepy tyčky stabilizátoru: drobné klepání na nerovnostech při "
        "malé rychlosti – nejčastější „klepání vpředu“.")

    # --- steering: tie rod and its outer ball joint --------------------------------
    outer = (-0.150, s * 0.600, 0.430)
    put(rod(f"Spojovaci_tyc_{n}", (RACK_X + 0.035, s * 0.030, RACK_Z), axis_point((RACK_X + 0.035, s * 0.030, RACK_Z),
            outer, 0.88), 0.009, "Rizeni"),
        "Rizeni", S_FAM, "rizeni s tycemi uchycenymi uprostred hrebenu (typicke pro 2108-2112), "
        "vnitrni konec prisroubovan pres silentblok",
        "Opotřebovaný vnitřní silentblok nebo povolený šroub uchycení tyče uprostřed hřebenu: "
        "klepání, vůle volantu (možná).")
    put(rod(f"Konec_tyce_{n}", axis_point((RACK_X + 0.035, s * 0.030, RACK_Z), outer, 0.88), outer, 0.012,
            "Rizeni"),
        "Rizeni", S_FAM, "koncovy kulovy cep tyce s matici pro nastaveni sbihavosti",
        "Vytlučený kulový čep konce tyče: klepání, vůle ve volantu, auto „bloudí“; po výměně "
        "nutné seřídit sbíhavost. Roztržená manžeta čepu urychlí opotřebení.")
    put(ball(f"Kulovy_cep_tyce_{n}", outer, 0.016, "Rizeni"), "Rizeni", S_FAM,
        "kulovy cep v otocne pace stojky")

    # --- front brakes ----------------------------------------------------------------
    put(lathe(f"Brzdovy_kotouc_{n}", [(0.0295, HUB_F), (0.068, HUB_F), (0.068, 0.700),
                                       (0.1195, 0.700), (0.1195, 0.680), (0.062, 0.680),
                                       (0.062, HUB_F - 0.005), (0.0295, HUB_F - 0.005)],
              0.0, R, s, "Brzdy"),
        "Brzdy", S_BRAKE, "vetrany kotouc 239 mm, tloustka 20 mm (vetrani uvnitr nevymodelovano)",
        "Kotouč pod minimální tloušťkou nebo házivý: tlukot ve volantu a pedálu při brždění; "
        "rezavý okraj po stání. Měnit vždy v páru.")
    th = math.radians(150)   # caliper behind the axle, slightly up (position: odhad)
    rad = 0.100
    pos = (rad * math.cos(th), s * 0.692, R + rad * math.sin(th))
    rot = (0, -(th + math.pi / 2), 0)
    put(obox(f"Trmen_{n}", pos, (0.100, 0.072, 0.055), "Brzdy", rot=rot),
        "Brzdy", S_BRAKE, "plovouci trmen s jednim pistem; poloha za osou (mozna)",
        "Zapečený píst nebo vodicí čepy plovoucího třmenu: brzda nedobrzďuje nebo "
        "neodbrzďuje, kolo se hřeje, auto táhne do strany, nerovnoměrně sjeté destičky.")
    put(obox(f"Drzak_trmenu_{n}", (rad * math.cos(th), s * 0.650, R + rad * math.sin(th)),
             (0.140, 0.012, 0.040), "Brzdy", rot=rot),
        "Brzdy", S_BRAKE, "drzak trmenu prisroubovany k tehlici, nese vodici cepy")
    for side_y, lbl in ((0.675, "vnitrni"), (0.705, "vnejsi")):
        pp = (0.105 * math.cos(th), s * side_y, R + 0.105 * math.sin(th))
        put(obox(f"Desticka_{lbl}_{n}", pp, (0.085, 0.010, 0.040), "Brzdy", mats["pryz"], rot=rot),
            "Brzdy", S_BRAKE, "brzdova desticka",
            "Sjeté destičky: pískání, skřípání kov na kov, delší brzdná dráha, klesá hladina "
            "brzdové kapaliny. Měnit na obou kolech nápravy.")
    hose_top = (-0.080, s * 0.600, 0.460)
    put(tube(f"Brzdova_hadice_{n}", [hose_top, (-0.110, s * 0.640, 0.400), (pos[0], s * 0.655, pos[2])],
             0.005, "Brzdy", mats["pryz"]),
        "Brzdy", S_FAM, "pruzna brzdova hadice od drzaku na stojce k trmenu",
        "Popraskaná nebo uvnitř nabobtnalá hadice: měkký pedál, únik kapaliny, třmen "
        "neodbrzďuje (kolo se hřeje).")

# anti-roll bar and its body cushions (one piece across)
put(tube("Stabilizator", [(0.050, 0.480, 0.245), (0.300, 0.450, 0.250), (0.440, 0.330, 0.250),
                          (0.460, 0.0, 0.250), (0.440, -0.330, 0.250), (0.300, -0.450, 0.250),
                          (0.050, -0.480, 0.245)], 0.009, "Predni_naprava"),
    "Predni_naprava", S_FAM, "zkrutny stabilizator pred motorem pod chladicem; trasa odhad")
for s, sn in SIDES:
    put(obox(f"Poduska_stabilizatoru_{sn}", (0.455, s * 0.250, 0.255), (0.04, 0.04, 0.035),
             "Predni_naprava", mats["pryz"]),
        "Predni_naprava", S_FAM, "pryzova poduska a trmen stabilizatoru na karoserii",
        "Vydřené pryžové podušky: vrzání a tupé klepání při přejezdu nerovností.")

# --- steering rack, pinion, intermediate shaft ---------------------------------------
put(rod("Hreben_rizeni", (RACK_X, -0.300, RACK_Z), (RACK_X, 0.360, RACK_Z), 0.027, "Rizeni"),
    "Rizeni", S_FAM, "skrin hrebene na prichytkach na stene motoroveho prostoru, bez posilovace",
    "Vůle v hřebenu (opotřebené pouzdro, povolený přítlačný doraz): klepání z volantu na "
    "nerovnostech – doraz se dá dotáhnout. Těžké řízení: málo nahuštěné pneu, zadřený "
    "čep stojky nebo horní ložisko.")
put(rod("Manzeta_hrebene", (RACK_X + 0.025, -0.150, RACK_Z), (RACK_X + 0.025, 0.150, RACK_Z), 0.034,
        "Rizeni", mats["pryz"]),
    "Rizeni", S_FAM, "ochranny mech nad drazkou, kterou vychazi unasec tyci",
    "Roztržený měch: voda a písek do hřebenu, koroze, vůle a klepání.")
put(obox("Unasec_tyci", (RACK_X + 0.040, 0.0, RACK_Z), (0.040, 0.080, 0.040), "Rizeni"),
    "Rizeni", S_FAM, "deska na hrebenu, ke ktere jsou prisroubovany obe tyce")
for yb in (-0.250, 0.280):
    put(obox(f"Prichytka_hrebene_{'L' if yb > 0 else 'P'}", (RACK_X - 0.020, yb, RACK_Z),
             (0.050, 0.040, 0.075), "Rizeni", mats["pryz"]),
        "Rizeni", S_FAM, "trmen s pryzovou podlozkou na stene motoroveho prostoru",
        "Opotřebované pryže uchycení hřebenu: klepání, hřeben se při točení posouvá.")
pin_bot = (RACK_X, 0.330, RACK_Z - 0.030)
pin_top = (RACK_X - 0.050, 0.335, RACK_Z + 0.060)
put(rod("Pastorek_rizeni", pin_bot, pin_top, 0.030, "Rizeni"),
    "Rizeni", S_FAM, "skrin pastorku na levem (ridicovem) konci hrebene")
shaft_top = (-0.520, 0.370, 0.640)
put(rod("Mezihridel_rizeni", pin_top, shaft_top, 0.011, "Rizeni"),
    "Rizeni", S_FAM, "mezihridel s kardanovymi klouby; konci u steny kabiny, sloupek a volant "
    "patri skupine karoserie/interier",
    "Vůle v kardanovém kloubu: klepání a vůle ve volantu, ťukání při točení na místě.")
for p, nm in ((pin_top, "dolni"), (shaft_top, "horni")):
    put(ball(f"Kardan_rizeni_{nm}", p, 0.020, "Rizeni"), "Rizeni", S_FAM, "kardanovy kloub")


# =================================================================================
# ZADNI NAPRAVA (twist beam) + ZADNI BRZDY, per side
# =================================================================================
PIVOT_X = -2.000
BEAM_X = -2.120
for s, sn in SIDES:
    n = "Z" + sn
    piv = (PIVOT_X, s * 0.560, 0.310)
    put(rod(f"Silentblok_ramene_{sn}", (PIVOT_X, s * 0.530, 0.310), (PIVOT_X, s * 0.590, 0.310),
            0.032, "Zadni_naprava", mats["pryz"]),
        "Zadni_naprava", S_FAM, "predni uchyceni ramene (silentblok) v kronstejnu karoserie",
        "Opotřebovaný silentblok ramene: zadek „plave“ a natáčí se, klepání, nerovnoměrně "
        "sjeté zadní pneu.")
    put(obox(f"Kronstejn_ramene_zadni_{sn}", (PIVOT_X + 0.010, s * 0.560, 0.355),
             (0.080, 0.090, 0.050), "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "kronstejn na podlaze/prahu karoserie")
    arm_end = (RX, s * 0.585, R)
    put(rod(f"Rameno_zadni_{sn}", piv, arm_end, 0.028, "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "podelne rameno (cast svarene napravy)",
        "Koroze a praskliny u svaru s příčkou nebo u kronštejnů (vzácné, staré auto).")
    put(obox(f"Priruba_ramene_{sn}", (RX, s * 0.598, R), (0.120, 0.014, 0.120), "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "priruba na konci ramene - ctyrmi srouby drzi cep i stit brzdy")
    put(rod(f"Cep_naboje_{n}", (RX, s * 0.600, R), (RX, s * 0.718, R), 0.016, "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "cep kola; lozisko je nalisovane v bubnu (2108-2112)",
        "Opotřebované ložisko zadního kola (v bubnu): hučení, vůle kola. Povolená matice: "
        "kolo se viklá.")

    # damper with coaxial spring (2108 family: shock inside the spring)
    db = (RX + 0.050, s * 0.530, 0.250)
    dt = (RX + 0.020, s * 0.500, 0.720)
    put(obox(f"Drzak_tlumice_{sn}", (db[0], s * 0.555, db[2]), (0.050, 0.060, 0.040), "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "oko tlumice na rameni")
    put(rod(f"Tlumic_zadni_{sn}", db, axis_point(db, dt, 0.60), 0.022, "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "teleso tlumice uvnitr pruziny",
        "Vyteklý tlumič: zadek se houpe, klepání. Pokud tlumič u zvýšeného zadku pracuje mimo svůj zdvih, může klepat do koncového dorazu (možná).")
    put(rod(f"Pistnice_zadni_{sn}", axis_point(db, dt, 0.60), dt, 0.009, "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "pistnice s dorazem a prachovkou")
    put(rod(f"Miska_pruziny_zadni_{sn}", axis_point(db, dt, 0.26), axis_point(db, dt, 0.28), 0.070,
            "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "spodni miska pruziny na tlumici")
    put(spring(f"Pruzina_zadni_{sn}", axis_point(db, dt, 0.28), axis_point(db, dt, 0.95), 0.056,
               0.0060, 5.0, "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "vinuta pruzina okolo tlumice; v puvodni vysce",
        "Zvýšení zadku: delší/tvrdší pružiny, podložky pod pružinu "
        "nebo distanční vložky. Mění to sklon světlometů (seřídit), seřízení regulátoru "
        "zadních brzd a geometrii zadních kol. Prasklá pružina: klepání, zadek na jedné "
        "straně níž.")
    put(rod(f"Horni_ulozeni_zadni_{sn}", axis_point(db, dt, 0.97), axis_point(db, dt, 1.05), 0.045,
            "Zadni_naprava", mats["pryz"]),
        "Zadni_naprava", S_FAM, "horni pryzove uchyceni v podbehu",
        "Opotřebovaná pryž horního uchycení: klepání vzadu na nerovnostech.")

    # --- rear drum brake -----------------------------------------------------------
    put(lathe(f"Brzdovy_buben_{n}", [(0.030, HUB_R), (0.115, HUB_R), (0.115, 0.630),
                                     (0.107, 0.630), (0.107, HUB_R - 0.010), (0.030, HUB_R - 0.010)],
              RX, R, s, "Brzdy"),
        "Brzdy", S_BRAKE, "buben 200 mm jako skrin; uvnitr lozisko kola, celisti viz zvlast",
        "Vydřený nebo oválný buben: pulzování pedálu, slabá ruční brzda. Zarezlý buben jde "
        "těžko sundat (je potřeba povolit ruční brzdu i lanka).")
    put(rod(f"Stit_brzdy_{n}", (RX, s * 0.618, R), (RX, s * 0.624, R), 0.118, "Brzdy"),
        "Brzdy", S_BRAKE, "stit brzdy prisroubovany s cepem na priruby ramene")
    put(rod(f"Brzdovy_valecek_{n}", (RX - 0.028, s * 0.648, R + 0.080), (RX + 0.028, s * 0.648, R + 0.080),
            0.011, "Brzdy"),
        "Brzdy", S_BRAKE, "kolovy brzdovy valecek nahore na stitu (dva pisty)",
        "Zatuhlé pístky nebo únik kapaliny: kolo nebrzdí nebo nedobrzďuje, vnitřek bubnu a "
        "čelisti mokré a mastné (mastné obložení je pak nutné vyměnit).")
    for a0, a1, lbl in ((math.radians(15), math.radians(165), "predni"),
                        (math.radians(195), math.radians(345), "zadni")):
        # profile radius around the wheel centre; a0..a1 measured from +X toward +Z
        put(lathe(f"Celist_{lbl}_{n}", [(0.090, 0.636), (0.1065, 0.636), (0.1065, 0.674), (0.090, 0.674)],
                  RX, R, s, "Brzdy", mats["pryz"], seg=48, a0=a0, a1=a1),
            "Brzdy", S_BRAKE, "celist s oblozenim (zjednoduseny oblouk); na zadni celisti paka "
            "rucni brzdy, mezi celistmi samostavec - L2",
            "Sjeté nebo mastné obložení, prasklé vratné pružiny, zaseklý samostavěč: slabá "
            "ruční brzda, dlouhý zdvih páky. Po výměně čelistí se musí správně zapojit páčka "
            "ruční brzdy na čelisti a znovu seřídit lanka (matice u vyrovnávače).")

put(obox("Zadni_pricka", (BEAM_X, 0.0, 0.285), (0.080, 1.130, 0.080), "Zadni_naprava",
         rot=(0, math.radians(45), 0)),
    "Zadni_naprava", S_FAM, "pricka profilu V svarena s rameny - polozavisla naprava; "
    "pri propruzeni jedne strany se krouti",
    "Prasklina příčky u svaru (vzácné). Pozor: L0 palivová nádrž (jiná skupina) do příčky "
    "zasahuje – poloha nádrže je odhad.")
put(obox("Kronstejn_regulatoru_na_pricce", (BEAM_X - 0.040, 0.300, 0.235), (0.030, 0.030, 0.040),
         "Zadni_naprava"),
    "Zadni_naprava", S_FAM, "drzak tahla regulatoru tlaku na pricce (poloha mozna)")

# =================================================================================
# BRZDY: hydraulics, regulator, handbrake
# =================================================================================
BOOST_C = (-0.340, 0.420, 0.720)
put(flat_caps(c.cylinder("Posilovac_brzd", BOOST_C, 0.110, 0.120, cols["Brzdy"], mats["Brzdy"],
                         axis="X", segments=48)),
    "Brzdy", S_FAM, "podtlakovy posilovac na stene kabiny na strane ridice, prumer odhad",
    "Netěsná membrána nebo podtlaková hadice: tvrdý pedál, syčení u pedálu; přisávaný "
    "vzduch může rozhodit volnoběh motoru (možná souvisí s chcípáním – stojí za kontrolu "
    "hadice od sání).")
put(rod("Hlavni_brzdovy_valec", (-0.280, 0.420, 0.720), (-0.120, 0.420, 0.720), 0.022, "Brzdy"),
    "Brzdy", S_FAM, "tandemovy hlavni valec - dva okruhy do kriz (PL+ZP, PP+ZL)",
    "Opotřebované manžety: pedál pomalu propadá při držení, kapalina ubývá bez viditelného "
    "úniku (teče do posilovače).")
put(obox("Nadobka_brzdove_kapaliny", (-0.190, 0.420, 0.795), (0.110, 0.075, 0.070), "Brzdy",
         c.material("Nadobka", (0.92, 0.90, 0.80, 1.0))),
    "Brzdy", S_FAM, "nadobka s cidlem hladiny na hlavnim valci",
    "Klesající hladina = sjeté destičky nebo únik. Kapalina navlhá – měnit zhruba po 2 "
    "letech; stará kapalina vaří a koroduje písty.")

# brake lines (diagonal split). Points: master cylinder -> wheel.
LINE_R = 0.003
put(tube("Brzdove_potrubi_PL", [(-0.140, 0.440, 0.700), (-0.150, 0.560, 0.620),
                                (-0.120, 0.600, 0.520), (-0.080, 0.600, 0.460)],
         LINE_R, "Brzdy", mats["potrubi"]),
    "Brzdy", S_FAM, "okruh 1: hlavni valec -> levy predni trmen (pres hadici)")
put(tube("Brzdove_potrubi_PP", [(-0.160, 0.400, 0.700), (-0.280, 0.300, 0.620),
                                (-0.300, 0.000, 0.580), (-0.280, -0.400, 0.580),
                                (-0.120, -0.600, 0.520),
                                (-0.080, -0.600, 0.460)],
         LINE_R, "Brzdy", mats["potrubi"]),
    "Brzdy", S_FAM, "okruh 2: hlavni valec -> pravy predni trmen, pres stenu motoroveho prostoru")
for k, dy in ((1, 0.0), (2, 0.012)):
    put(tube(f"Brzdove_potrubi_zadni_{k}", [(-0.180 - dy, 0.400, 0.700), (-0.250, 0.320 + dy, 0.450),
                                           (-0.230, 0.200 + dy, 0.250), (-0.450, 0.200 + dy, 0.175),
                                           (-1.400, 0.200 + dy, 0.175), (-1.900, 0.260 + dy, 0.185),
                                           (-2.250, 0.300 + dy, 0.290)],
             LINE_R, "Brzdy", mats["potrubi"]),
        "Brzdy", S_FAM, f"okruh {k}: od hlavniho valce pod podlahou k regulatoru; trasa odhad",
        "Koroze ocelového potrubí pod podlahou a u zadní nápravy: únik kapaliny, propadající "
        "pedál. Kontrolovat při každé STK.")

REG = (-2.300, 0.320, 0.300)
put(obox("Regulator_tlaku_zadnich_brzd", REG, (0.060, 0.050, 0.070), "Brzdy"),
    "Brzdy", S_FAM, "regulator tlaku zadnich brzd na karoserii u zadni napravy, ovladan "
    "vyskou karoserie pres pruznou paku a tahlo k pricce; strana (vlevo) mozna",
    "Zarezlý píst nebo páka regulátoru: zadní kola blokují nebo skoro nebrzdí. Regulátor "
    "pouští dozadu víc tlaku, když je zadek naložený a níž. Zvýšený zadek působí jako "
    "prázdné auto – zadní brzdy mohou brzdit slaběji, dokud se regulátor nepřeseřídí "
    "(o kolik, záleží na tom, jak byl zadek zvýšen – možná).")
put(tube("Pruzna_paka_regulatoru", [(REG[0] + 0.020, 0.300, REG[2] - 0.030), (-2.230, 0.300, 0.260),
                                    (BEAM_X - 0.040, 0.300, 0.240)], 0.004, "Brzdy"),
    "Brzdy", S_FAM, "pruzna paka a tahlo od regulatoru k drzaku na pricce",
    "Ohnutá nebo zarezlá páka, chybějící táhlo: regulátor nereaguje na naložení.")
for s, sn in SIDES:
    put(tube(f"Brzdove_potrubi_zadni_{sn}", [(REG[0], 0.320, REG[2] - 0.010), (-2.320, s * 0.500, 0.330),
                                            (-2.420, s * 0.600, 0.380), (RX, s * 0.640, R + 0.080)],
             LINE_R, "Brzdy", mats["potrubi"]),
        "Brzdy", S_FAM, "od regulatoru k zadnimu valecku (vcetne hadice u ramene, zjednoduseno)")

# handbrake: the lever itself belongs to Interier (Karoserie_L1.py, pivot at X -1.20 on the
# tunnel); here only the rod from its pivot down through the tunnel floor, the equaliser
# under the floor beside the exhaust, and the two cables to the drums.
LEV = (-1.200, 0.0, 0.360)
put(tube("Tahlo_rucni_brzdy", [LEV, (-1.200, -0.060, 0.300), (-1.220, -0.065, 0.178),
                               (-1.720, -0.065, 0.178)], 0.005, "Brzdy", mats["lanko"], smooth=False),
    "Brzdy", S_FAM, "tahlo od cepu paky (paka patri Interier) skrz podlahu tunelu dolu a dozadu "
    "k vyrovnavaci pod podlahou (na 2108-2112 je to podle dilu spis tyc nez lanko - mozna)",
    "Zarezlé nebo ohnuté táhlo, utržené oko u páky: páka jde nahoru bez odporu a nebrzdí.")
EQ = (-1.750, -0.065, 0.178)
put(obox("Vyrovnavac_rucni_brzdy", EQ, (0.030, 0.080, 0.020), "Brzdy"),
    "Brzdy", S_FAM, "vyrovnavac se seriznou maticí pod podlahou - tady se lanka seridi",
    "Zarezlá seřizovací matice a závit – ruční nejde seřídit. Po výměně čelistí nebo "
    "bubnů se ruční musí seřídit právě tady.")
for s, sn in SIDES:
    put(tube(f"Lanko_rucni_brzdy_{sn}", [(EQ[0] - 0.015, EQ[1] + s * 0.035, EQ[2]), (-1.900, s * 0.250, 0.185),
                                        (-2.050, s * 0.470, 0.215), (-2.300, s * 0.580, 0.235),
                                        (RX + 0.060, s * 0.622, R - 0.075)], 0.004, "Brzdy",
             mats["lanko"]),
        "Brzdy", S_FAM, "zadni lanko v bovdenu od vyrovnavace podel ramene do stitu bubnu",
        "Zarezlé lanko v bovdenu (typické u starších aut, hlavně u ramene a ve štítu): ruční "
        "nebrzdí, nebo po uvolnění kolo zůstane přibrzděné. Natažené lanko: dlouhý zdvih "
        "páky. Přetržený konec ve štítu.")

# =================================================================================
for o in list(bpy.data.objects):
    if o.name.startswith("_"):
        bpy.data.objects.remove(o)
c.save(os.path.join(ROOT, "parts", "Podvozek_L1.blend"))
counts = {n: len(cols[n].objects) for n in GROUP}
print("Podvozek L1 OK", counts, "celkem", sum(counts.values()))
untagged = [o.name for o in bpy.data.objects if o.type in ("MESH", "CURVE") and "system" not in o]
print("NEOZNACENO", untagged)
c.preview(os.path.join(ROOT, "renders", "Podvozek_L1.png"))
c.preview(os.path.join(ROOT, "renders", "Podvozek_L1_spodek.png"), view=(0.6, -1.0, -0.6))

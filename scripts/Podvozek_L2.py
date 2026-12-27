"""Level 2: chassis group - front axle, rear axle, brakes, steering, wheels.

Same collections and object names as Podvozek_L1.py (assemble.py takes the
highest level per collection, reference/*.csv names objects). Parts that a
catalogue or manual dimension corrected are tagged level=2 with the source;
the rest stay level 1. New in L2: the handbrake mechanism inside each rear
drum (lever on the rear shoe, spacer bar, return and hold-down springs,
shoe anchor, cable end, wheel-cylinder pistons with the self-adjuster) and
the front suspension crossmember.

Sources: reference/Podvozek.csv and stav/Podvozek.md.

Run:  blender -b --factory-startup --python scripts/Podvozek_L2.py
Out:  parts/Podvozek_L2.blend, renders/Podvozek_L2*.png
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
S_WHEEL = ("pneu 175/65 R14; disk 14x5 ET35, 4x98, DIA 58,6, sroub M12x1,25: "
           "https://tirewheelguide.com/sizes/vaz/2112/2002/; rozchod 1410/1380: "
           "https://ru.wikipedia.org/wiki/ВАЗ-2110")
S_DISC = ("Brembo 09.8903.14 (brzdy 14\"): 260 x 20, vyska 41, vetrany, min. 18 - "
          "https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1")
S_PAD = ("Brembo P 41 004: 104 x 62 x 17, trmen Lucas, pist 48 (F 41 004) - "
         "https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1")
S_DRUM = ("buben OE 2108-3502070: vnitrni 200, trecni plocha 50, vnejsi 256, vyska 67,5, max. "
          "201,5 - https://spareto.com/products/ab-s-brake-drum/2442-s, Brembo 14.7079.10")
S_SHOE = ("celisti OE 2108-3502090: 200 x 41 - https://spareto.com/products/ate-brake-shoe-set/"
          "03-0137-0231-2; usporadani (paka na zadni celisti, rozperna planka, horni a dolni "
          "stahovaci pruzina, pridrzne pruziny, samostavec ve valecku): "
          "https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema, "
          "https://www.vazbook.ru/en/15/2115/chassis/brake/zamena-zadnih-tormoznyh-kolodok")
S_HB = ("rucni brzda: paka, serizovaci tahlo, vyrovnavac, dve lanka, paka na celisti, "
        "rozperna planka; zdvih 2-4 zuby - https://www.vazbook.ru/en/10/2110/chassis/brake/"
        "tormoznaya-sistema-ustroystvo-i-opisanie, https://autosecret.net/tuning/vaz-servis/"
        "193-automobil-vaz/vaz-2110-2111-2112/23-2110-2111-2112")
S_CYL = ("kolovy valecek: pist 20,64 - Brembo A 12 107 (https://www.bremboparts.com/europe/en/"
         "catalogue/lada-112-2112-1-5-16v/000011637-1); samostavec = rozrezny krouzek na pistu, "
         "vule 1,25-1,65 mm (https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema)")
S_MC = ("hlavni valec OE 2108-3505010: delka 179, pist 20,6, roztec sroubu 90 - "
        "https://spareto.com/products/ab-s-brake-master-cylinder/1069")
S_REG = ("regulator tlaku vlevo vzadu na kronstejnu karoserie, dvema srouby: "
         "https://autosecret.net/tuning/vaz-servis/193-automobil-vaz/vaz-2110-2111-2112/"
         "23-2110-2111-2112; pruzna paka + nausnice ke kronstejnu ramene zadni napravy: "
         "https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema")
S_FSPR = ("predni pruzina OE 2112-2902712 (16V): volna delka 392, vnejsi prumer 152, drat 13,25 - "
          "https://spareto.com/products/trw-coil-spring/jcs731; pod 325 kgf min. 201 mm - "
          "https://www.zr.ru/content/articles/12506-masterskaja_kontrol_pruzhin_predel_ustalosti/")
S_RSPR = ("zadni pruzina LADA 110/112: volna delka 420, prumer 108, drat 11 - "
          "https://spareto.com/products/kyb-coil-spring/ra5649; pod 325 kgf min. 233 mm (zr.ru)")
S_RSHOCK = ("zadni tlumic OE 2110-2915004: delka 374-590 mm, teleso 35, pistnice 15,8, nahore "
            "cep, dole oko - https://spareto.com/products/monroe-shock-absorber/26529")
S_FSUSP = ("usporadani: stojka s privarenou otocnou pakou, tehlice 2 srouby (horni vystredny = "
           "odklon), horni opora 3 maticemi, stabilizator pres tycky k ramenum: "
           "https://www.vazbook.ru/en/10/2110/chassis/suspension/"
           "perednyaya-podveska-avtomobilya-ustroystvo-i-opisanie")
S_XMEM = ("poperecina predni napravy: drzi predni konce podelnych vzper a spodni tahlo motoru, "
          "4 srouby k podelnikum + 2 predni drzaky: https://www.vazbook.ru/en/10/2110/chassis/"
          "suspension/poperechina-peredney-podveski-snyatie-ustanovka-zamena; tvar a poloha odhad")
S_ARB = "stabilizator 18 mm pro radu 2110-2112: https://www.drive2.ru/o/b/745455415688453154/"
S_TIE = ("spojovaci tyc OE 2110-3414059: delka 430 - https://spareto.com/products/ab-s-tie-rod-axle-"
         "joint/250076; tyce uprostred hrebene pres silentblok, delka nastavitelna zavitovou "
         "vlozkou (sbihavost): https://www.vazbook.ru/en/10/2110/chassis/steering/"
         "rulevoe-upravlenie-ustroystvo-i-opisanie")
S_STEER = ("hreben bez posilovace, 2 pryzove podpery a 2 trmeny na stene motoroveho prostoru; "
           "mezihridel k hrebenu pres pryzovou pruznou spojku, k hornimu hrideli kardanem: "
           "https://www.vazbook.ru/en/10/2110/chassis/steering/rulevoe-upravlenie-ustroystvo-i-"
           "opisanie; 4 otacky volantu, promenny prevod: https://www.zr.ru/content/articles/"
           "10516-s_oblegchenijem/")

# --- key positions (m), see common.py for the coordinate system -----------------
R = c.WHEEL_RADIUS                 # wheel centre height
FY = c.TRACK_FRONT / 2             # front wheel centre |y| (1410/2, sourced)
RY = c.TRACK_REAR / 2              # rear wheel centre |y| (1380/2, wikipedia)
RX = -c.WHEELBASE                  # rear axle x
ET = 0.035                         # rim offset: hub face 35 mm outboard of rim centre
HUB_F = FY + ET                    # front hub face |y| = 0.740
HUB_R = RY + ET                    # rear hub face |y| = 0.725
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
mats["ocel"] = c.material("Ocel_svetla", (0.70, 0.72, 0.75, 1.0), metallic=0.7, roughness=0.35)
mats["pruzinka"] = c.material("Pruzinka_celisti", (0.20, 0.45, 0.95, 1.0))

SIDES = ((1, "L"), (-1, "P"))      # +Y = left = driver side


def put(obj, system, source=S_FAM, note="", poruchy=None, level=1):
    c.tag(obj, system, level, source, note)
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


def plate(name, p1, p2, width, thick, system, mat=None):
    """Flat bar in an XZ plane from p1 to p2 (both (x, y, z), same y): levers, struts."""
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    theta = math.atan2(d.x, d.z)
    return obox(name, tuple((p1 + p2) / 2), (width, thick, d.length), system, mat, rot=(0, theta, 0))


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


def merge(target, others):
    """Join the meshes of `others` into `target` (one object per part, as in the L1 rim)."""
    bm = bmesh.new()
    bm.from_mesh(target.data)
    for o in others:
        me = o.data.copy()
        me.transform(o.matrix_world)
        if me.materials and me.materials[0]:
            mat = me.materials[0]
            if mat.name not in target.data.materials:
                target.data.materials.append(mat)
            idx = list(target.data.materials).index(mat)
            for p in me.polygons:
                p.material_index = idx
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        bpy.data.objects.remove(o)
    bm.to_mesh(target.data)
    bm.free()
    return target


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
    """Steel rim 14x5 ET35: barrel + dished centre with 58.6 bore and 4 holes on PCD 98.

    The flat mounting face sits on the hub; the ring around it bulges outboard so the
    brake caliper fits behind it, then the disc returns to the rim well (shape estimated).
    """
    barrel = lathe(name + "_rafek", [(r, yc + d) for r, d in RIM], x, R, s, "Kola", mats["disk"])
    hub = yc + ET
    # outer surface outward, then inner surface back; sheet 4 mm
    prof = [(0.0293, hub + 0.004), (0.068, hub + 0.004), (0.090, hub + 0.021),
            (0.148, hub + 0.021), (0.176, hub - 0.001), (0.176, hub - 0.005),
            (0.150, hub + 0.017), (0.092, hub + 0.017), (0.070, hub), (0.0293, hub)]
    disc = lathe(name, prof, x, R, s, "Kola", mats["disk"], seg=64)
    holes = [((x, s * (hub + 0.010), R), 0.0293)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        holes.append(((x + 0.049 * math.cos(a), s * (hub + 0.010), R + 0.049 * math.sin(a)), 0.0070))
    for k in range(4):   # ventilation windows between the bolt holes (shape simplified)
        a = k * math.pi / 2
        holes.append(((x + 0.118 * math.cos(a), s * (hub + 0.010), R + 0.118 * math.sin(a)), 0.020))
    for i, (cen, r) in enumerate(holes):
        cut = c.cylinder(f"_cut{i}", cen, r, 0.06, cols["Kola"], axis="Y", segments=24)
        mod = disc.modifiers.new(f"Otvor{i}", "BOOLEAN")
        mod.object = cut
        mod.operation = "DIFFERENCE"
        bpy.context.view_layer.objects.active = disc
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut)
    merge(disc, [barrel])
    return flat_caps(disc, smooth=False)


for x, yc, tg in ((0.0, FY, "P"), (RX, RY, "Z")):
    for s, sn in SIDES:
        n = tg + sn
        t = lathe(f"Pneu_{n}", [(r, yc + d) for r, d in TYRE], x, R, s, "Kola", mats["pneu"],
                  smooth=True)
        put(t, "Kola", S_WHEEL, "profil pneu zjednoduseny, bez dezenu; poloha = polovina rozchodu",
            "Stáří pneu (DOT na boku) a praskliny boku. Sjetí na vnitřní/vnější hraně = špatná "
            "geometrie (sbíhavost, odklon) nebo vůle v podvozku; vybrané plošky = tlumiče. "
            "Pomalé upouštění = koroze lemu disku nebo ventilek. Tlak cca 2,0 bar.", level=2)
        d = rim(f"Disk_kola_{n}", x, yc, s)
        put(d, "Kola", S_WHEEL, "lisovany ocelovy disk 14x5 ET35: rafek + prolisovany stred s "
            "otvorem 58,6, 4 otvory pro kolove srouby M12x1,25 na rozteci 98, 4 vetraci otvory "
            "(tvar prolisu a otvoru odhad)",
            "Ohnutý disk: vibrace volantu v určité rychlosti. Koroze lemu: pneu upouští. "
            "Zapečené nebo přetažené kolové šrouby (VAZ má šrouby, ne matice) – při defektu "
            "nejdou povolit; povolené šrouby: klepání, kolo se může utrhnout.", level=2)


# =================================================================================
# PREDNI NAPRAVA (MacPherson) + RIZENI + PREDNI BRZDY, per side
# =================================================================================
F_SPR_MR = (0.152 - 0.01325) / 2     # front spring mean coil radius (OD 152, wire 13.25)
for s, sn in SIDES:
    n = "P" + sn          # front wheel suffix: PL / PP
    # strut axis: bottom clamp on the knuckle -> top mount under the strut tower.
    # Kingpin inclination kept, caster left out (not sourced), so the spring box is its OD.
    sb = (-0.010, s * 0.595, 0.40)    # inboard enough to clear the tyre's inner sidewall
    st = (-0.010, s * 0.548, 0.845)
    f_seat, f_top = 0.449, 0.933      # spring seats: lower cup z 0.60 (above tyre), top z 0.815
    put(rod(f"Tlumic_predni_{n}", sb, axis_point(sb, st, 0.55), 0.025, "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "pouzdro stojky s vlozkou tlumice (OE vlozky 2110-2905002); "
        "delka stojky neovereno",
        "Vyteklý nebo unavený tlumič: houpání, auto „plave“, ťukání přes nerovnosti, "
        "vybrané plošky na pneu, delší brzdná dráha.")
    put(rod(f"Pistnice_predni_{n}", axis_point(sb, st, 0.55), st, 0.010, "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "pistnice tlumice s dorazem a prachovkou (zjednoduseno)")
    cup = rod(f"Miska_pruziny_predni_{n}", axis_point(sb, st, f_seat - 0.02),
              axis_point(sb, st, f_seat), 0.080, "Predni_naprava")
    put(cup, "Predni_naprava", S_FSUSP, "spodni miska pruziny privarena ke stojce; nad pneu")
    put(spring(f"Pruzina_predni_{n}", axis_point(sb, st, f_seat), axis_point(sb, st, f_top),
               F_SPR_MR, 0.01325 / 2, 4.5, "Predni_naprava"),
        "Predni_naprava", S_FSPR, "vinuta pruzina 2112 (16V) prumer 152, drat 13,25; v aute "
        "stlacena na ~218 mm (odhad z polohy misek; volna 392). Pocet zavitu odhad.",
        "Prasklý konec pružiny (často dole u misky): klepání, auto na jedné straně níž. "
        "Sednutá pružina: menší světlá výška, tlumič dorazí na doraz. 16V mají tužší pružiny "
        "2112 než 8V (2108) – při výměně kupovat 2112.", level=2)
    put(rod(f"Horni_ulozeni_{n}", axis_point(sb, st, 0.95), axis_point(sb, st, 1.03), 0.070,
            "Predni_naprava", mats["pryz"]),
        "Predni_naprava", S_FSUSP, "horni opora s loziskem, ke karoserii 3 maticemi",
        "Opotřebovaná pryž horní opory nebo ložisko: klepání nahoře přes nerovnosti, "
        "cvakání či vrzání při točení volantem na místě, volant se nevrací.")

    # knuckle, hub, steering arm, lower ball joint
    put(obox(f"Tehlice_{n}", (-0.005, s * 0.6535, 0.29), (0.08, 0.043, 0.28), "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "tehlice jako kvadr; nahore 2 srouby ke stojce, horni otvor "
        "ovalny s vystrednym sroubem = nastaveni odklonu; dole kulovy cep; v ni dvourade lozisko",
        "Povolené šrouby těhlice ke stojce: klepání, změna odklonu, auto táhne.")
    put(rod(f"Naboj_predni_{n}", (0, s * 0.650, R), (0, s * (HUB_F - 0.008), R), 0.035,
            "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "naboj nalisovany do dvouradeho kulickoveho loziska v tehlici "
        "(2 pojistne krouzky); uvnitr drazkovani poloosy (poloosa patri skupine Pohon)",
        "Opotřebené ložisko náboje: hučení rostoucí s rychlostí, mění se v zatáčce, vůle "
        "kola při kývání nahoře/dole. Povolená matice náboje: klepání, zničí ložisko.")
    put(rod(f"Priruba_naboje_{n}", (0, s * (HUB_F - 0.008), R), (0, s * HUB_F, R), 0.058,
            "Predni_naprava"),
        "Predni_naprava", "dosedaci plocha = rozchod 1410/2 + ET35 (tirewheelguide, wikipedia)",
        "priruba naboje; mezi ni a kolo se vklada brzdovy kotouc (stredeni 58,5-59)", level=2)
    put(rod(f"Otocna_paka_{n}", axis_point(sb, st, 0.06), (-0.150, s * 0.600, 0.43), 0.012,
            "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "otocna paka privarena ke stojce, miri dozadu")
    put(ball(f"Kulovy_cep_{n}", (0.0, s * 0.635, 0.160), 0.024, "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "spodni kulovy cep spojuje rameno s tehlici",
        "Vytlučený kulový čep: klepání zespodu, vůle kola. Při utržení čepu kolo "
        "vypadne z podběhu – nebezpečné; kontrolovat při každé výměně pneu.")

    # lower control arm, inner bracket, longitudinal brace rod
    inner = (0.010, s * 0.410, 0.235)
    put(rod(f"Spodni_rameno_{n}", (0.0, s * 0.630, 0.160), inner, 0.020, "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "spodni pricne rameno; vnitrni silentblok + podelna vzpera",
        "Opotřebovaný vnitřní silentblok: klepání, kolo „ujíždí“ při brždění, "
        "nestabilní přímý směr, nerovnoměrné sjetí pneu.")
    put(obox(f"Kronstejn_ramene_{n}", (0.010, s * 0.420, 0.252), (0.07, 0.05, 0.035),
             "Predni_naprava"),
        "Predni_naprava", S_FAM, "drzak vnitrniho uchyceni ramene na podelniku karoserie (odhad)")
    put(rod(f"Podelna_vzpera_{n}", (0.0, s * 0.540, 0.172), (0.400, s * 0.420, 0.225), 0.011,
            "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "podelna vzpera (rastjazka): zadni konec silentblokem v rameni, "
        "predni konec pres pryzove podusky v pricce (Poperecina_predni_napravy)",
        "Opotřebovaná pryžová pouzdra vzpěry: klepání, cukání volantu při brždění, mění se "
        "záklon rejdového čepu – auto táhne do strany. Záklon se nastavuje podložkami na "
        "vzpěře (vpředu i vzadu). Ohnutá vzpěra po nárazu na obrubník. Matice vzpěry se "
        "dotahují až na kolech.")
    put(obox(f"Kronstejn_vzpery_{n}", (0.410, s * 0.420, 0.225), (0.05, 0.06, 0.045),
             "Predni_naprava"),
        "Predni_naprava", S_XMEM, "oko pricky, ve kterem je predni konec vzpery s poduskami")

    # anti-roll bar link
    put(rod(f"Tycka_stabilizatoru_{n}", (0.050, s * 0.480, 0.250), (0.050, s * 0.480, 0.172),
            0.008, "Predni_naprava"),
        "Predni_naprava", S_FSUSP, "spojovaci tycka (stojka) stabilizatoru k ramenu - "
        "potvrzeno pro 2110 (vazbook)",
        "Vytlučené pryže / čepy tyčky stabilizátoru: drobné klepání na nerovnostech při "
        "malé rychlosti – nejčastější „klepání vpředu“.")

    # --- steering: tie rod (430 mm) and its outer ball joint with the adjusting insert --------
    t_in = (RACK_X + 0.035, s * 0.030, RACK_Z)
    outer = (-0.150, s * 0.600, 0.430)
    tlen = (Vector(outer) - Vector(t_in)).length
    t_mid = axis_point(t_in, outer, 0.430 / tlen)
    put(rod(f"Spojovaci_tyc_{n}", t_in, t_mid, 0.009, "Rizeni"),
        "Rizeni", S_TIE, "tyc 430 mm, vnitrni oko pres silentblok prisroubovane k unasci uprostred "
        "hrebene",
        "Opotřebovaný vnitřní silentblok nebo povolený šroub uchycení tyče uprostřed hřebenu: "
        "klepání, vůle volantu (možná).", level=2)
    put(rod(f"Konec_tyce_{n}", t_mid, outer, 0.012, "Rizeni"),
        "Rizeni", S_TIE, "zavitova vlozka (sbihavost) + koncovy kulovy cep; delka odhad",
        "Vytlučený kulový čep konce tyče: klepání, vůle ve volantu, auto „bloudí“; po výměně "
        "nutné seřídit sbíhavost. Roztržená manžeta čepu urychlí opotřebení. Zarezlá "
        "závitová vložka – sbíhavost nejde seřídit.")
    put(ball(f"Kulovy_cep_tyce_{n}", outer, 0.016, "Rizeni"), "Rizeni", S_FAM,
        "kulovy cep v otocne pace stojky")

    # --- front brakes: ventilated 260 x 20 disc, height 41 --------------------------------
    dprof = [(0.0295, HUB_F), (0.068, HUB_F), (0.068, HUB_F - 0.021), (0.130, HUB_F - 0.021),
             (0.130, HUB_F - 0.028), (0.075, HUB_F - 0.028), (0.075, HUB_F - 0.034),
             (0.130, HUB_F - 0.034), (0.130, HUB_F - 0.041), (0.062, HUB_F - 0.041),
             (0.062, HUB_F - 0.006), (0.0295, HUB_F - 0.006)]
    disc = lathe(f"Brzdovy_kotouc_{n}", dprof, 0.0, R, s, "Brzdy", seg=64)
    vanes = []
    for k in range(32):            # radial cooling vanes between the two friction plates
        a = 2 * math.pi * k / 32
        rm = 0.103
        vanes.append(obox(f"_vane{k}", (rm * math.cos(a), s * (HUB_F - 0.031), R + rm * math.sin(a)),
                          (0.052, 0.006, 0.004), "Brzdy", rot=(0, -a, 0)))
    merge(disc, vanes)
    put(disc, "Brzdy", S_DISC, "vetrany kotouc 260 x 20 (pro kola R14), vyska 41, stredeni 59; "
        "dve trecni mezikruzi s 32 zebry mezi nimi. Pro R13 by byl 239 x 20 - na aute overit "
        "zmerenim.",
        "Kotouč pod minimální tloušťkou 18 mm (ventilovaný) nebo házivý (max. 0,15 mm): "
        "tlukot ve volantu a pedálu při brždění; rezavý okraj po stání. Měnit vždy v páru. "
        "Pozor: kotouč 260 (R14) a 239 (R13) mají jiný držák třmenu.", level=2)
    th = math.radians(150)   # caliper behind the axle, slightly up (position: odhad)
    rot = (0, -(th + math.pi / 2), 0)
    rc = 0.112
    put(obox(f"Trmen_{n}", (rc * math.cos(th), s * 0.707, R + rc * math.sin(th)),
             (0.110, 0.084, 0.060), "Brzdy", rot=rot),
        "Brzdy", S_PAD, "plovouci trmen Lucas s jednim pistem 48 mm (pist na vnitrni strane); "
        "poloha za osou odhad",
        "Zapečený píst nebo vodicí čepy plovoucího třmenu: brzda nedobrzďuje nebo "
        "neodbrzďuje, kolo se hřeje, auto táhne do strany, nerovnoměrně sjeté destičky. "
        "Roztržená manžeta pístu = rez a zadření.")
    put(obox(f"Drzak_trmenu_{n}", (0.090 * math.cos(th), s * 0.670, R + 0.090 * math.sin(th)),
             (0.140, 0.010, 0.040), "Brzdy", rot=rot),
        "Brzdy", S_PAD, "vodici drzak desticek prisroubovany k tehlici, nese vodici cepy trmenu")
    for side_y, lbl in ((HUB_F - 0.0495, "vnitrni"), (HUB_F - 0.0125, "vnejsi")):
        pp = (0.097 * math.cos(th), s * side_y, R + 0.097 * math.sin(th))
        put(obox(f"Desticka_{lbl}_{n}", pp, (0.104, 0.017, 0.062), "Brzdy", mats["pryz"], rot=rot),
            "Brzdy", S_PAD, "brzdova desticka 104 x 62 x 17 (s nosnou deskou), akusticky "
            "indikator opotrebeni",
            "Sjeté destičky: pískání (indikátor), skřípání kov na kov, delší brzdná dráha, klesá "
            "hladina brzdové kapaliny. Měnit na obou kolech nápravy.", level=2)
    hose_top = (-0.080, s * 0.600, 0.460)
    cal = (rc * math.cos(th), s * 0.665, R + rc * math.sin(th) + 0.03)
    put(tube(f"Brzdova_hadice_{n}", [hose_top, (-0.070, s * 0.625, 0.440), (-0.085, s * 0.640, 0.405),
                                     (-0.120, s * 0.655, 0.385), cal],
             0.005, "Brzdy", mats["pryz"]),
        "Brzdy", "delka hadice 285 mm: Brembo T 41 005 (bremboparts.com, LADA 112 1.5 16V); "
        "trasa odhad", "pruzna brzdova hadice od drzaku na stojce k trmenu",
        "Popraskaná nebo uvnitř nabobtnalá hadice: měkký pedál, únik kapaliny, třmen "
        "neodbrzďuje (kolo se hřeje).")

# front suspension crossmember (exists on 2110: vazbook) - new object in L2
put(obox("Poperecina_predni_napravy", (0.410, 0.0, 0.215), (0.050, 0.900, 0.045), "Predni_naprava"),
    "Predni_naprava", S_XMEM, "pricna vzpera pod predkem: konce drzi predni konce podelnych vzper, "
    "uprostred tahlo motoru; ke karoserii zadnimi drzaky (2x2 srouby do podelniku) a 2 prednimi. "
    "Neni to cely pomocny ram - ramena jsou na karoserii.",
    "Ohnutá příčka po nárazu zespodu: rozhozený záklon, auto táhne. Po výměně nutná "
    "geometrie.")

# anti-roll bar (18 mm) and its body cushions
ARB_Z = 0.250
put(tube("Stabilizator", [(0.050, 0.480, ARB_Z), (0.250, 0.460, ARB_Z), (0.350, 0.330, ARB_Z),
                          (0.370, 0.0, ARB_Z), (0.350, -0.330, ARB_Z), (0.250, -0.460, ARB_Z),
                          (0.050, -0.480, ARB_Z)], 0.009, "Predni_naprava"),
    "Predni_naprava", S_ARB + "; " + S_FSUSP, "zkrutny stabilizator 18 mm pred motorem, za pricnou; "
    "konce tyckami k ramenum, stred v pryzovych poduskach na karoserii; trasa odhad",
    "Prasklý stabilizátor (vzácné): auto se víc naklání. Vydřené podušky a tyčky: klepání.",
    level=2)
for s, sn in SIDES:
    put(obox(f"Poduska_stabilizatoru_{sn}", (0.362, s * 0.250, ARB_Z), (0.040, 0.040, 0.036),
             "Predni_naprava", mats["pryz"]),
        "Predni_naprava", S_FSUSP, "pryzova poduska a trmen stabilizatoru na karoserii",
        "Vydřené pryžové podušky: vrzání a tupé klepání při přejezdu nerovností.")

# --- steering rack, pinion, intermediate shaft ---------------------------------------
put(rod("Hreben_rizeni", (RACK_X, -0.300, RACK_Z), (RACK_X, 0.360, RACK_Z), 0.027, "Rizeni"),
    "Rizeni", S_STEER, "skrin hrebene na 2 pryzovych podperach a 2 trmenech na stene motoroveho "
    "prostoru, bez posilovace; 4 otacky volantu od dorazu k dorazu, promenny prevod",
    "Vůle v hřebenu (opotřebené pouzdro, povolený přítlačný doraz): klepání z volantu na "
    "nerovnostech – doraz se dá dotáhnout. Těžké řízení: málo nahuštěné pneu, zadřený "
    "čep stojky nebo horní ložisko.")
put(rod("Manzeta_hrebene", (RACK_X + 0.025, -0.150, RACK_Z), (RACK_X + 0.025, 0.150, RACK_Z), 0.034,
        "Rizeni", mats["pryz"]),
    "Rizeni", S_FAM, "ochranny mech nad drazkou, kterou vychazi unasec tyci",
    "Roztržený měch: voda a písek do hřebenu, koroze, vůle a klepání.")
put(obox("Unasec_tyci", (RACK_X + 0.040, 0.0, RACK_Z), (0.040, 0.080, 0.040), "Rizeni"),
    "Rizeni", S_TIE, "deska na hrebenu, ke ktere jsou prisroubovany obe tyce")
for yb in (-0.250, 0.280):
    put(obox(f"Prichytka_hrebene_{'L' if yb > 0 else 'P'}", (RACK_X - 0.020, yb, RACK_Z),
             (0.050, 0.040, 0.075), "Rizeni", mats["pryz"]),
        "Rizeni", S_STEER, "trmen s pryzovou podperou na stene motoroveho prostoru",
        "Opotřebované pryže uchycení hřebenu: klepání, hřeben se při točení posouvá.")
pin_bot = (RACK_X, 0.330, RACK_Z - 0.030)
pin_top = (RACK_X - 0.050, 0.335, RACK_Z + 0.060)
put(rod("Pastorek_rizeni", pin_bot, pin_top, 0.030, "Rizeni"),
    "Rizeni", S_FAM, "skrin pastorku na levem (ridicovem) konci hrebene")
shaft_top = (-0.520, 0.370, 0.640)
sdir = (Vector(shaft_top) - Vector(pin_top)).normalized()
cpl_a = Vector(pin_top) + sdir * 0.010
cpl_b = cpl_a + sdir * 0.016
put(rod("Mezihridel_rizeni", tuple(cpl_b), shaft_top, 0.011, "Rizeni"),
    "Rizeni", S_STEER, "mezihridel: dole pryzova pruzna spojka k pastorku, nahore kardan k "
    "hornimu hrideli sloupku (sloupek a volant patri skupine Interier)",
    "Vůle v kardanovém kloubu nebo natržená pružná spojka: klepání a vůle ve volantu, "
    "ťukání při točení na místě.")
put(rod("Kardan_rizeni_dolni", tuple(cpl_a), tuple(cpl_b), 0.026, "Rizeni", mats["pryz"]),
    "Rizeni", S_STEER, "ve skutecnosti pryzova pruzna spojka (ne kardan) mezi mezihridelem a "
    "pastorkem - nazev objektu ponechan kvuli kontinuite",
    "Natržená pryž pružné spojky: vůle a cvakání ve volantu.", level=2)
put(ball("Kardan_rizeni_horni", shaft_top, 0.020, "Rizeni"), "Rizeni", S_STEER,
    "kardanovy kloub mezi mezihridelem a hornim hrideli")


# =================================================================================
# ZADNI NAPRAVA (twist beam) + ZADNI BRZDY s mechanismem rucni brzdy, per side
# =================================================================================
PIVOT_X = -2.000
BEAM_X = -2.120
R_SPR_MR = (0.108 - 0.011) / 2      # rear spring mean coil radius (OD 108, wire 11)
# drum-brake planes (|y|): drum open edge, shoe centre plane, shield
DRUM_OPEN = HUB_R - 0.0675          # 0.6575
SHOE_Y = DRUM_OPEN + 0.025          # centre of the 50 mm friction surface
SHIELD_Y = DRUM_OPEN - 0.008        # outer face of the backing plate
WEB_Y = SHOE_Y                      # shoe web plane
CYL_Y = SHIELD_Y + 0.019            # wheel cylinder axis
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
    arm_end = (RX, s * 0.590, R)       # stays inboard of the tyre, flange bridges to the shield
    put(rod(f"Rameno_zadni_{sn}", piv, arm_end, 0.028, "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "podelne rameno (cast svarene napravy)",
        "Koroze a praskliny u svaru s příčkou nebo u kronštejnů (vzácné, staré auto).")
    put(obox(f"Priruba_ramene_{sn}", (RX, s * (SHIELD_Y - 0.026), R), (0.120, 0.040, 0.120),
             "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "priruba na konci ramene - ctyrmi srouby drzi cep i stit brzdy")
    put(rod(f"Cep_naboje_{n}", (RX, s * (SHIELD_Y - 0.006), R), (RX, s * (HUB_R + 0.008), R), 0.016,
            "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "cep kola; lozisko je nalisovane v bubnu (2108-2112)",
        "Opotřebované ložisko zadního kola (v bubnu): hučení, vůle kola. Povolená matice: "
        "kolo se viklá.")

    # damper with coaxial spring; axis upright in X (lean not sourced) so the spring box = OD
    db = (RX + 0.040, s * 0.530, 0.250)
    dt = (RX + 0.040, s * 0.500, 0.720)
    put(obox(f"Drzak_tlumice_{sn}", (db[0], s * 0.555, db[2]), (0.050, 0.060, 0.040), "Zadni_naprava"),
        "Zadni_naprava", S_RSHOCK, "oko tlumice na rameni")
    put(rod(f"Tlumic_zadni_{sn}", db, axis_point(db, dt, 0.60), 0.0175, "Zadni_naprava"),
        "Zadni_naprava", S_RSHOCK, "teleso tlumice 35 mm uvnitr pruziny; delka oko-cep v modelu "
        "471 mm, katalog 374-590",
        "Vyteklý tlumič: zadek se houpe, klepání. Pokud tlumič u zvýšeného zadku pracuje mimo svůj zdvih (max. 590 mm), může klepat do koncového dorazu "
        "(možná).", level=2)
    put(rod(f"Pistnice_zadni_{sn}", axis_point(db, dt, 0.60), dt, 0.0079, "Zadni_naprava"),
        "Zadni_naprava", S_RSHOCK, "pistnice 15,8 mm s dorazem a prachovkou", level=2)
    put(rod(f"Miska_pruziny_zadni_{sn}", axis_point(db, dt, 0.26), axis_point(db, dt, 0.28), 0.062,
            "Zadni_naprava"),
        "Zadni_naprava", S_FAM, "spodni miska pruziny na tlumici")
    put(spring(f"Pruzina_zadni_{sn}", axis_point(db, dt, 0.28), axis_point(db, dt, 0.95), R_SPR_MR,
               0.011 / 2, 5.0, "Zadni_naprava"),
        "Zadni_naprava", S_RSPR, "vinuta pruzina prumer 108, drat 11, okolo tlumice; v puvodni "
        "vysce",
        "Zvýšení zadku: na 2110–2112 se to dělá podložkami pod pružiny "
        "(+40/55 mm), delšími pružinami (např. z 2111) nebo „domky“. Mění to sklon "
        "světlometů (seřídit), seřízení regulátoru zadních brzd, záklon předních kol a "
        "odklon zadních kol. Prasklá pružina: klepání, zadek na jedné straně níž.", level=2)
    put(rod(f"Horni_ulozeni_zadni_{sn}", axis_point(db, dt, 0.97), axis_point(db, dt, 1.05), 0.045,
            "Zadni_naprava", mats["pryz"]),
        "Zadni_naprava", S_FAM, "horni pryzove uchyceni v podbehu",
        "Opotřebovaná pryž horního uchycení: klepání vzadu na nerovnostech.")

    # --- rear drum brake ---------------------------------------------------------------------
    put(lathe(f"Brzdovy_buben_{n}", [(0.100, DRUM_OPEN), (0.128, DRUM_OPEN), (0.128, DRUM_OPEN + 0.010),
                                     (0.118, DRUM_OPEN + 0.018), (0.118, HUB_R - 0.009),
                                     (0.110, HUB_R), (0.030, HUB_R), (0.030, DRUM_OPEN + 0.050),
                                     (0.100, DRUM_OPEN + 0.050)],
              RX, R, s, "Brzdy", seg=64),
        "Brzdy", S_DRUM, "buben: vnitrni prumer 200 (max. 201,5), trecni plocha 50, vnejsi 256, "
        "vyska 67,5; uvnitr lozisko kola; celisti a mechanismus viz zvlast",
        "Vydřený nad 201,5 mm nebo oválný buben: pulzování pedálu, slabá ruční brzda. Zarezlý "
        "buben jde těžko sundat – nejdřív povolit ruční brzdu a matici na vyrovnávači, "
        "vytlačit pístky samostavěče. Okraj vydřeného bubnu drží buben na čelistech.",
        level=2)
    put(rod(f"Stit_brzdy_{n}", (RX, s * (SHIELD_Y - 0.006), R), (RX, s * SHIELD_Y, R), 0.124, "Brzdy",
            seg=48),
        "Brzdy", S_SHOE, "stit brzdy prisroubovany s cepem na prirubu ramene; nese valecek, "
        "oporu celisti a pruchodku lanka")
    cz = R + 0.080
    put(rod(f"Brzdovy_valecek_{n}", (RX - 0.028, s * CYL_Y, cz), (RX + 0.028, s * CYL_Y, cz),
            0.0135, "Brzdy"),
        "Brzdy", S_CYL, "kolovy valecek nahore na stitu, dva pisty 20,64; v kazdem pistu "
        "rozrezny krouzek samostavece",
        "Zatuhlé pístky nebo únik kapaliny: kolo nebrzdí nebo nedobrzďuje, vnitřek bubnu a "
        "čelisti mokré a mastné (mastné obložení je pak nutné vyměnit). Zarezlý pístek = "
        "samostavěč nefunguje, roste zdvih pedálu i ruční brzdy.", level=2)
    for sx, lbl in ((1, "predni"), (-1, "zadni")):
        put(rod(f"Pistek_valecku_{lbl}_{n}", (RX + sx * 0.028, s * CYL_Y, cz),
                (RX + sx * 0.034, s * CYL_Y, cz), 0.0103, "Brzdy", mats["ocel"]),
            "Brzdy", S_CYL, "pist 20,64 s rozreznym krouzkem samostavece (vule 1,25-1,65 mm); "
            "pri opotrebeni oblozeni se krouzek posune a pist zustane bliz bubnu",
            "Zarezlý pístek se samostavěčem: čelisti se nedostavují, ruční brzda potřebuje "
            "stále víc zubů. Při výměně čelistí se pístky musí zatlačit zpět.", level=2)

    # shoes: front shoe -70..70 deg, rear shoe 110..250 deg (cylinder on top, anchor below)
    for a0, a1, lbl in ((-70, 70, "predni"), (110, 250, "zadni")):
        a0r, a1r = math.radians(a0), math.radians(a1)
        lining = lathe(f"Celist_{lbl}_{n}", [(0.0915, SHOE_Y - 0.0205), (0.0995, SHOE_Y - 0.0205),
                                            (0.0995, SHOE_Y + 0.0205), (0.0915, SHOE_Y + 0.0205)],
                       RX, R, s, "Brzdy", mats["pryz"], seg=64, a0=a0r, a1=a1r)
        web = lathe(f"_web_{lbl}_{n}", [(0.060, WEB_Y - 0.002), (0.0915, WEB_Y - 0.002),
                                        (0.0915, WEB_Y + 0.002), (0.060, WEB_Y + 0.002)],
                    RX, R, s, "Brzdy", mats["ocel"], seg=64, a0=a0r + 0.05, a1=a1r - 0.05)
        merge(lining, [web])
        put(lining, "Brzdy", S_SHOE, "celist 200 x 41: oblozeni (5 mm) na plechove patce a zebru; "
            + ("na zebru zadni celisti je otocne pripevnena packa rucni brzdy" if lbl == "zadni"
               else "do vyrezu zebra se opira rozperna planka"),
            "Sjeté (pod 1,5 mm) nebo mastné obložení, prasklé vratné pružiny: slabá ruční "
            "brzda, dlouhý zdvih páky. Po výměně čelistí se musí správně nasadit páčka ruční "
            "brzdy a rozpěrná planka a znovu seřídit lanka (matice u vyrovnávače, 2–4 zuby).",
            level=2)

    # handbrake mechanism inside the drum (layout: carmanuals.ru 2110, vazbook 2115; sizes odhad)
    y_lev = s * (WEB_Y - 0.006)
    lev_top = (RX - 0.019, y_lev, R + 0.060)
    lev_bot = (RX - 0.040, y_lev, R - 0.057)
    put(plate(f"Packa_rucni_brzdy_{n}", lev_top, lev_bot, 0.016, 0.004, "Brzdy", mats["ocel"]),
        "Brzdy", S_HB, "packa rucni brzdy: nahore otocne na cepu v zebru zadni celisti (zajisteno "
        "zavlackou a podlozkou), dole oko pro konec lanka; pri zatazeni lanka se otoci, tlaci "
        "pres rozpernou planku predni celist a sama tlaci zadni celist k bubnu",
        "Zarezlý čep páčky v žebru čelisti nebo vyhozená závlačka: ruční brzda nebrzdí nebo "
        "neodbrzdí. Páčka nasazená obráceně po výměně čelistí: ruční nefunguje. Tohle je "
        "jedno z prvních míst, kam se podívat, když ruční nedrží.")
    t_bar = (0.060 - 0.045) / (0.060 + 0.057)
    bar_a = (RX + 0.036, y_lev, R + 0.045)
    bar_b = (lev_top[0] + (lev_bot[0] - lev_top[0]) * t_bar, y_lev, R + 0.045)
    put(plate(f"Rozperna_planka_{n}", bar_a, bar_b, 0.012, 0.005, "Brzdy", mats["ocel"]),
        "Brzdy", S_HB, "rozperna planka mezi zebrem predni celisti a packou ruc. brzdy, tesne pod "
        "valeckem; prenasi silu packy na predni celist",
        "Vypadlá, obráceně nasazená nebo zarezlá rozpěrná planka: ruční brzdí jen jedna čelist "
        "nebo vůbec; čelisti mohou drhnout.")
    y_spr = s * (WEB_Y + 0.008)       # springs hook into the webs from the drum side
    put(spring(f"Pruzina_celisti_horni_{n}", (RX + 0.040, y_spr, R + 0.058), (RX - 0.040, y_spr, R + 0.058),
               0.0045, 0.0011, 14, "Brzdy", mats["pruzinka"]),
        "Brzdy", S_SHOE, "horni stahovaci (vratna) pruzina - drzi horni konce celisti u pistku "
        "valecku a vraci je po odbrzdeni",
        "Prasklá nebo vytahaná vratná pružina: čelisti zůstanou u bubnu, kolo se hřeje, "
        "brzda drhne, rychlé opotřebení; nebo klepání v bubnu.")
    put(spring(f"Pruzina_celisti_dolni_{n}", (RX + 0.040, y_spr, R - 0.068), (RX - 0.040, y_spr, R - 0.068),
               0.0045, 0.0011, 14, "Brzdy", mats["pruzinka"]),
        "Brzdy", S_SHOE, "dolni stahovaci pruzina - pritahuje dolni konce celisti k opere",
        "Prasklá dolní pružina: čelist se uvolní, drhne nebo klepe.")
    put(obox(f"Opora_celisti_{n}", (RX, s * (SHIELD_Y + 0.014), R - 0.084), (0.034, 0.028, 0.016), "Brzdy"),
        "Brzdy", S_SHOE, "opora dolnich koncu celisti, prinytovana ke stitu")
    for sx, lbl in ((1, "predni"), (-1, "zadni")):
        hx = RX + sx * 0.072
        put(spring(f"Pridrzna_pruzina_{lbl}_{n}", (hx, s * SHIELD_Y, R), (hx, s * (WEB_Y + 0.004), R),
                   0.006, 0.0010, 5, "Brzdy", mats["pruzinka"]),
            "Brzdy", S_SHOE, "pridrzna (vodici) pruzina s kolikem pres stit - drzi celist u stitu",
            "Chybějící přídržná pružina: čelist se kroutí, drhne, ruční brzdí nerovnoměrně.")
    # cable end: sheath stop in the shield, inner cable up to the lever eye
    entry = (RX - 0.035, s * SHIELD_Y, R - 0.045)
    put(tube(f"Konec_lanka_{n}", [entry, (RX - 0.038, s * (SHIELD_Y + 0.012), R - 0.052), lev_bot],
             0.002, "Brzdy", mats["lanko"], smooth=False),
        "Brzdy", S_HB, "konec lanka uvnitr bubnu: bovden konci ve stitu, ocelove lanko s "
        "hlavickou zaveseno do oka packy; poloha pruchodky stitem odhad",
        "Lanko zarezlé právě tady (v průchodce štítem) je nejčastější příčina, proč ruční "
        "nedrží nebo po uvolnění zůstane kolo přibrzděné. Utržená hlavička lanka: ruční na "
        "tom kole nebrzdí.")

put(obox("Zadni_pricka", (BEAM_X, 0.0, 0.285), (0.080, 1.130, 0.080), "Zadni_naprava",
         rot=(0, math.radians(45), 0)),
    "Zadni_naprava", S_FAM, "pricka profilu V svarena s rameny - polozavisla naprava; "
    "pri propruzeni jedne strany se krouti; nadrz je pred ni",
    "Prasklina příčky u svaru (vzácné).")
ARM_REG_T = 0.53                     # along the left arm, pivot -> wheel
arm_reg = axis_point((PIVOT_X, 0.560, 0.310), (RX, 0.590, R), ARM_REG_T)
put(obox("Kronstejn_regulatoru_na_pricce", (arm_reg[0], arm_reg[1] - 0.010, arm_reg[2] + 0.040),
         (0.030, 0.025, 0.030), "Zadni_naprava"),
    "Zadni_naprava", S_REG, "kronstejn s cepem na LEVEM ramenu zadni napravy, na nem nausnice "
    "pruzne packy regulatoru (nazev objektu z L1, ve skutecnosti na rameni, ne na pricce)",
    "Ohnutý nebo zarezlý kronštejn/náušnice: regulátor nesleduje propružení.", level=2)

# =================================================================================
# BRZDY: hydraulics, regulator, handbrake
# =================================================================================
BOOST_C = (-0.340, 0.420, 0.720)
put(flat_caps(c.cylinder("Posilovac_brzd", BOOST_C, 0.110, 0.120, cols["Brzdy"], mats["Brzdy"],
                         axis="X", segments=48)),
    "Brzdy", S_FAM, "podtlakovy posilovac na stene kabiny na strane ridice, podtlak ze sani pres "
    "zpetny ventil; prumer bez zdroje (odhad)",
    "Netěsná membrána nebo podtlaková hadice: tvrdý pedál, syčení u pedálu; přisávaný "
    "vzduch může rozhodit volnoběh motoru (možná souvisí s chcípáním – stojí za kontrolu "
    "hadice od sání a zpětného ventilu).")
put(rod("Hlavni_brzdovy_valec", (-0.280, 0.420, 0.720), (-0.101, 0.420, 0.720), 0.022, "Brzdy"),
    "Brzdy", S_MC, "tandemovy hlavni valec 179 mm, pist 20,6 - dva okruhy do kriz (PL+ZP, PP+ZL)",
    "Opotřebované manžety: pedál pomalu propadá při držení, kapalina ubývá bez viditelného "
    "úniku (teče do posilovače).", level=2)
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
    "Brzdy", S_FAM, "okruh: hlavni valec -> levy predni trmen (pres hadici)")
put(tube("Brzdove_potrubi_PP", [(-0.160, 0.400, 0.700), (-0.280, 0.300, 0.620),
                                (-0.300, 0.000, 0.580), (-0.280, -0.400, 0.580),
                                (-0.120, -0.600, 0.520),
                                (-0.080, -0.600, 0.460)],
         LINE_R, "Brzdy", mats["potrubi"]),
    "Brzdy", S_FAM, "okruh: hlavni valec -> pravy predni trmen, pres stenu motoroveho prostoru")
REG = (-2.240, 0.400, 0.360)
for k, dy in ((1, 0.0), (2, 0.012)):
    put(tube(f"Brzdove_potrubi_zadni_{k}", [(-0.180 - dy, 0.400, 0.700), (-0.330, 0.240 + dy, 0.620),
                                           (-0.345, 0.200 + dy, 0.400), (-0.340, 0.200 + dy, 0.240),
                                           (-0.370, 0.200 + dy, 0.176), (-0.450, 0.200 + dy, 0.172),
                                           (-1.400, 0.200 + dy, 0.172), (-1.700, 0.220 + dy, 0.174),
                                           (-1.780, 0.235 + dy, 0.192), (-2.000, 0.300 + dy, 0.198),
                                           (-2.120, 0.340 + dy, 0.198), (-2.205, 0.380, 0.260),
                                           (REG[0] + 0.030, REG[1], REG[2])],
             LINE_R, "Brzdy", mats["potrubi"]),
        "Brzdy", S_FAM + "; " + S_REG, f"pripojka {k}: od hlavniho valce pod podlahou k regulatoru "
        "(do regulatoru vedou 2 privodni a 2 vyvodni trubky); trasa odhad",
        "Koroze ocelového potrubí pod podlahou a u zadní nápravy: únik kapaliny, propadající "
        "pedál. Kontrolovat při každé STK.")

put(obox("Regulator_tlaku_zadnich_brzd", REG, (0.060, 0.050, 0.070), "Brzdy"),
    "Brzdy", S_REG, "regulator tlaku zadnich brzd vlevo vzadu pod podlahou na kronstejnu "
    "karoserie (2 srouby); ovladan pruznou packou a nausnici od kronstejnu na levem rameni "
    "zadni napravy; kontrolni otvor se zatkou - unik kapaliny z nej = netesne krouzky. "
    "Strana LEVA overena; presna poloha odhad.",
    "Zarezlý píst nebo páka regulátoru: zadní kola blokují nebo skoro nebrzdí. Regulátor "
    "pouští dozadu víc tlaku, když je zadek naložený a níž. Zvýšený zadek působí jako "
    "prázdné auto – zadní brzdy mohou brzdit slaběji, dokud se regulátor nepřeseřídí. "
    "Kapalina z kontrolního otvoru = vadný regulátor.")
put(tube("Pruzna_paka_regulatoru", [(REG[0] - 0.020, REG[1] + 0.020, REG[2] - 0.030),
                                    (REG[0] - 0.020, 0.500, 0.355),
                                    (arm_reg[0], arm_reg[1] - 0.010, arm_reg[2] + 0.050)], 0.004, "Brzdy"),
    "Brzdy", S_REG, "pruzna packa regulatoru a nausnice ke kronstejnu leveho ramene; tvar odhad",
    "Ohnutá nebo zarezlá páka, chybějící náušnice: regulátor nereaguje na naložení. "
    "Seřízení podle manuálu 2108: mezera 2,0–2,1 mm (vazbook 2108).")
for s, sn in SIDES:
    put(tube(f"Brzdove_potrubi_zadni_{sn}", [(REG[0] - 0.030, REG[1], REG[2] - 0.010),
                                            (-2.320, s * 0.500, 0.340),
                                            (-2.430, s * 0.600, 0.390),
                                            (RX, s * (SHIELD_Y - 0.004), R + 0.080)],
             LINE_R, "Brzdy", mats["potrubi"]),
        "Brzdy", S_FAM + "; zadni hadice 310 mm Brembo T 85 007",
        "od regulatoru k zadnimu valecku (vcetne hadice u ramene, zjednoduseno)")

# handbrake: the lever itself belongs to Interier (Karoserie_L1.py, pivot at X -1.20 on the
# tunnel); here the adjusting rod from its pivot down through the tunnel floor, the
# equaliser under the floor, and the two cables to the drums.
LEV = (-1.200, 0.0, 0.360)
put(tube("Tahlo_rucni_brzdy", [LEV, (-1.200, -0.060, 0.300), (-1.220, -0.065, 0.178),
                               (-1.720, -0.065, 0.178)], 0.005, "Brzdy", mats["lanko"], smooth=False),
    "Brzdy", S_HB, "serizovaci tahlo od paky (paka patri Interier) skrz podlahu tunelu k "
    "vyrovnavaci; na jeho konci serizovaci a pojistna matice",
    "Zarezlé nebo ohnuté táhlo, utržené oko u páky: páka jde nahoru bez odporu a nebrzdí.")
EQ = (-1.750, -0.065, 0.178)
put(obox("Vyrovnavac_rucni_brzdy", EQ, (0.030, 0.080, 0.020), "Brzdy"),
    "Brzdy", S_HB, "vyrovnavac (uravnitel) se serizovaci a pojistnou matici pod podlahou - tady "
    "se ruc. brzda seridi na 2-4 zuby",
    "Zarezlá seřizovací matice a závit – ruční nejde seřídit. Po výměně čelistí nebo "
    "bubnů se ruční musí seřídit právě tady (cíl 2–4 zuby). Víc zubů = natažená lanka nebo "
    "zarezlé samostavěče/páčky v bubnu.")
for s, sn in SIDES:
    put(tube(f"Lanko_rucni_brzdy_{sn}", [(EQ[0] - 0.015, EQ[1] + s * 0.035, EQ[2]), (-1.880, s * 0.230, 0.185),
                                        (-2.010, s * 0.400, 0.190), (-2.080, s * 0.480, 0.205),
                                        (-2.300, s * 0.580, 0.235),
                                        (RX - 0.035, s * (SHIELD_Y - 0.010), R - 0.045)], 0.004, "Brzdy",
             mats["lanko"]),
        "Brzdy", S_HB, "zadni lanko v bovdenu od vyrovnavace podel ramene do stitu bubnu "
        "(2110 ma dve samostatna lanka); delka lanka 2110 bez zdroje",
        "Zarezlé lanko v bovdenu (typické u starších aut, hlavně u ramene a ve štítu): ruční "
        "nebrzdí, nebo po uvolnění kolo zůstane přibrzděné. Natažené lanko: dlouhý zdvih "
        "páky. Přetržený konec ve štítu.")

# =================================================================================
for o in list(bpy.data.objects):
    if o.name.startswith("_"):
        bpy.data.objects.remove(o)
c.save(os.path.join(ROOT, "parts", "Podvozek_L2.blend"))
counts = {n: len(cols[n].objects) for n in GROUP}
print("Podvozek L2 OK", counts, "celkem", sum(counts.values()))
untagged = [o.name for o in bpy.data.objects if o.type in ("MESH", "CURVE") and "system" not in o]
print("NEOZNACENO", untagged)
c.preview(os.path.join(ROOT, "renders", "Podvozek_L2.png"))
c.preview(os.path.join(ROOT, "renders", "Podvozek_L2_spodek.png"), view=(0.6, -1.0, -0.6))

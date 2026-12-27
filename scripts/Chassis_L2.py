"""Level 2: chassis group - front axle, rear axle, brakes, steering, wheels.

Same collections and object names as Chassis_L1.py (assemble.py takes the
highest level per collection, reference/*.csv names objects). Parts that a
catalogue or manual dimension corrected are tagged level=2 with the source;
the rest stay level 1. New in L2: the handbrake mechanism inside each rear
drum (lever on the rear shoe, spacer bar, return and hold-down springs,
shoe anchor, cable end, wheel-cylinder pistons with the self-adjuster) and
the front suspension crossmember.

Sources: reference/Chassis.csv and status/Chassis.md.

Run:  blender -b --factory-startup --python scripts/Chassis_L2.py
Out:  parts/Chassis_L2.blend, renders/Chassis_L2*.png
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
GROUP = ("Front_axle", "Rear_axle", "Brakes", "Steering", "Wheels")

# --- sources ------------------------------------------------------------------
S_FAM = "estimate based on the design of the VAZ 2108-2112 family (vazbook.ru 2112, chassis diagrams)"
S_WHEEL = ("tyre 175/65 R14; wheel 14x5 ET35, 4x98, DIA 58.6, bolt M12x1.25: "
           "https://tirewheelguide.com/sizes/vaz/2112/2002/; track 1410/1380: "
           "https://ru.wikipedia.org/wiki/ВАЗ-2110")
S_DISC = ("Brembo 09.8903.14 (14\" brakes): 260 x 20, height 41, ventilated, min. 18 - "
          "https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1")
S_PAD = ("Brembo P 41 004: 104 x 62 x 17, Lucas caliper, piston 48 (F 41 004) - "
         "https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1")
S_DRUM = ("drum OE 2108-3502070: inner 200, friction surface 50, outer 256, height 67.5, max. 201.5 - "
          "https://spareto.com/products/ab-s-brake-drum/2442-s, Brembo 14.7079.10")
S_SHOE = ("shoes OE 2108-3502090: 200 x 41 - https://spareto.com/products/ate-brake-shoe-set/03-0137-0231-2; "
          "arrangement (lever on the rear shoe, spacer bar, upper and lower return springs, hold-down springs, "
          "self-adjuster in the cylinder): "
          "https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema, "
          "https://www.vazbook.ru/en/15/2115/chassis/brake/zamena-zadnih-tormoznyh-kolodok")
S_HB = ("handbrake: lever, adjusting rod, equaliser, two cables, lever on the shoe, spacer bar; travel 2-4 clicks "
        "- https://www.vazbook.ru/en/10/2110/chassis/brake/tormoznaya-sistema-ustroystvo-i-opisanie, "
        "https://autosecret.net/tuning/vaz-servis/193-automobil-vaz/vaz-2110-2111-2112/23-2110-2111-2112")
S_CYL = ("wheel cylinder: piston 20.64 - Brembo A 12 107 "
         "(https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1); self-adjuster = "
         "split ring on the piston, clearance 1.25-1.65 mm "
         "(https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema)")
S_MC = ("master cylinder OE 2108-3505010: length 179, piston 20.6, bolt spacing 90 - "
        "https://spareto.com/products/ab-s-brake-master-cylinder/1069")
S_REG = ("pressure regulator at the left rear on a body bracket, with two bolts: "
         "https://autosecret.net/tuning/vaz-servis/193-automobil-vaz/vaz-2110-2111-2112/23-2110-2111-2112; spring "
         "lever + shackle to the bracket of the rear axle arm: "
         "https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema")
S_FSPR = ("front spring OE 2112-2902712 (16V): free length 392, outer diameter 152, wire 13.25 - "
          "https://spareto.com/products/trw-coil-spring/jcs731; under 325 kgf min. 201 mm - "
          "https://www.zr.ru/content/articles/12506-masterskaja_kontrol_pruzhin_predel_ustalosti/")
S_RSPR = ("rear spring LADA 110/112: free length 420, diameter 108, wire 11 - "
          "https://spareto.com/products/kyb-coil-spring/ra5649; under 325 kgf min. 233 mm (zr.ru)")
S_RSHOCK = ("rear damper OE 2110-2915004: length 374-590 mm, body 35, piston rod 15.8, pin at the top, eye at the "
            "bottom - https://spareto.com/products/monroe-shock-absorber/26529")
S_FSUSP = ("arrangement: strut with welded steering arm, steering knuckle 2 bolts (upper eccentric = camber), top "
           "mount 3 nuts, anti-roll bar via links to the arms: "
           "https://www.vazbook.ru/en/10/2110/chassis/suspension/perednyaya-podveska-avtomobilya-ustroystvo-i-opisanie")
S_XMEM = ("front axle crossmember: holds the front ends of the longitudinal tie rods and the lower engine stay, 4 "
          "bolts to the longitudinals + 2 front brackets: "
          "https://www.vazbook.ru/en/10/2110/chassis/suspension/poperechina-peredney-podveski-snyatie-ustanovka-zamena; "
          "shape and position estimated")
S_ARB = "anti-roll bar 18 mm for the 2110-2112 range: https://www.drive2.ru/o/b/745455415688453154/"
S_TIE = ("tie rod OE 2110-3414059: length 430 - https://spareto.com/products/ab-s-tie-rod-axle-joint/250076; tie "
         "rods at the middle of the rack via a bushing, length adjustable by a threaded insert (toe): "
         "https://www.vazbook.ru/en/10/2110/chassis/steering/rulevoe-upravlenie-ustroystvo-i-opisanie")
S_STEER = ("rack without power assistance, 2 rubber supports and 2 clamps on the engine bay wall; intermediate "
           "shaft to the rack via a flexible rubber coupling, to the upper shaft via a universal joint: "
           "https://www.vazbook.ru/en/10/2110/chassis/steering/rulevoe-upravlenie-ustroystvo-i-opisanie; 4 turns "
           "of the steering wheel, variable ratio: https://www.zr.ru/content/articles/10516-s_oblegchenijem/")

# --- key positions (m), see common.py for the coordinate system -----------------
R = c.WHEEL_RADIUS                 # wheel centre height
FY = c.TRACK_FRONT / 2             # front wheel centre |y| (1410/2, sourced)
RY = c.TRACK_REAR / 2              # rear wheel centre |y| (1380/2, wikipedia)
RX = -c.WHEELBASE                  # rear axle x
ET = 0.035                         # rim offset: hub face 35 mm outboard of rim centre
HUB_F = FY + ET                    # front hub face |y| = 0.740
HUB_R = RY + ET                    # rear hub face |y| = 0.725
RACK_X, RACK_Z = -0.240, 0.480     # rack axis, just ahead of the slanted bulkhead (estimate)

c.reset_scene()
cols = {n: c.collection(n) for n in GROUP}
mats = {n: c.material(n) for n in GROUP}
mats["tyre"] = c.material("Wheel_tyre", (0.04, 0.04, 0.04, 1.0), roughness=0.8)
mats["rim"] = c.material("Wheel_rim", (0.42, 0.43, 0.45, 1.0), metallic=0.6, roughness=0.4)
mats["spring"] = c.material("Spring", (0.75, 0.80, 0.30, 1.0))
mats["rubber"] = c.material("Rubber", (0.10, 0.10, 0.10, 1.0), roughness=0.9)
mats["piping"] = c.material("Brake_piping", (0.95, 0.55, 0.20, 1.0), metallic=0.5)
mats["cable"] = c.material("Cable_hand", (0.95, 0.85, 0.15, 1.0))
mats["steel"] = c.material("Steel_light", (0.70, 0.72, 0.75, 1.0), metallic=0.7, roughness=0.35)
mats["spring"] = c.material("Spring_brake_shoe", (0.20, 0.45, 0.95, 1.0))

SIDES = ((1, "L"), (-1, "R"))      # +Y = left = driver side


def put(obj, system, source=S_FAM, note="", faults=None, level=1):
    c.tag(obj, system, level, source, note)
    if faults:
        obj["faults"] = faults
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
    return tube(name, pts, wire_r, system, mat or mats["spring"], smooth=False)


def axis_point(p1, p2, f):
    p1, p2 = Vector(p1), Vector(p2)
    return tuple(p1 + (p2 - p1) * f)


# =================================================================================
# WHEELS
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
    barrel = lathe(name + "_rim", [(r, yc + d) for r, d in RIM], x, R, s, "Wheels", mats["rim"])
    hub = yc + ET
    # outer surface outward, then inner surface back; sheet 4 mm
    prof = [(0.0293, hub + 0.004), (0.068, hub + 0.004), (0.090, hub + 0.021),
            (0.148, hub + 0.021), (0.176, hub - 0.001), (0.176, hub - 0.005),
            (0.150, hub + 0.017), (0.092, hub + 0.017), (0.070, hub), (0.0293, hub)]
    disc = lathe(name, prof, x, R, s, "Wheels", mats["rim"], seg=64)
    holes = [((x, s * (hub + 0.010), R), 0.0293)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        holes.append(((x + 0.049 * math.cos(a), s * (hub + 0.010), R + 0.049 * math.sin(a)), 0.0070))
    for k in range(4):   # ventilation windows between the bolt holes (shape simplified)
        a = k * math.pi / 2
        holes.append(((x + 0.118 * math.cos(a), s * (hub + 0.010), R + 0.118 * math.sin(a)), 0.020))
    for i, (cen, r) in enumerate(holes):
        cut = c.cylinder(f"_cut{i}", cen, r, 0.06, cols["Wheels"], axis="Y", segments=24)
        mod = disc.modifiers.new(f"Hole{i}", "BOOLEAN")
        mod.object = cut
        mod.operation = "DIFFERENCE"
        bpy.context.view_layer.objects.active = disc
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cut)
    merge(disc, [barrel])
    return flat_caps(disc, smooth=False)


for x, yc, tg in ((0.0, FY, "F"), (RX, RY, "R")):
    for s, sn in SIDES:
        n = tg + sn
        t = lathe(f"Tyre_{n}", [(r, yc + d) for r, d in TYRE], x, R, s, "Wheels", mats["tyre"],
                  smooth=True)
        put(t, "Wheels", S_WHEEL, "simplified tyre profile, no tread pattern; position = half the track",
            "Tyre age (DOT on the sidewall) and sidewall cracks. Wear on the inner/outer edge = bad geometry "
            "(toe, camber) or play in the chassis; scalloped patches = dampers. Slow deflation = corroded rim "
            "flange or the valve. Pressure approx. 2.0 bar.", level=2)
        d = rim(f"Wheel_rim_{n}", x, yc, s)
        put(d, "Wheels", S_WHEEL, "pressed steel wheel 14x5 ET35: rim + dished centre with 58.6 bore, 4 holes for "
                                "M12x1.25 wheel bolts on a 98 pitch circle, 4 vent holes (shape of the pressing "
                                "and holes estimated)",
            "Bent wheel: steering wheel vibration at a certain speed. Corroded flange: the tyre loses air. Seized "
            "or over-tightened wheel bolts (VAZ uses bolts, not nuts) – they cannot be undone after a puncture; "
            "loose bolts: knocking, the wheel can come off.", level=2)


# =================================================================================
# FRONT AXLE (MacPherson) + STEERING + FRONT BRAKES, per side
# =================================================================================
F_SPR_MR = (0.152 - 0.01325) / 2     # front spring mean coil radius (OD 152, wire 13.25)
for s, sn in SIDES:
    n = "F" + sn          # front wheel suffix: PL / PP
    # strut axis: bottom clamp on the knuckle -> top mount under the strut tower.
    # Kingpin inclination kept, caster left out (not sourced), so the spring box is its OD.
    sb = (-0.010, s * 0.595, 0.40)    # inboard enough to clear the tyre's inner sidewall
    st = (-0.010, s * 0.548, 0.845)
    f_seat, f_top = 0.449, 0.933      # spring seats: lower cup z 0.60 (above tyre), top z 0.815
    put(rod(f"Damper_front_{n}", sb, axis_point(sb, st, 0.55), 0.025, "Front_axle"),
        "Front_axle", S_FSUSP, "strut housing with damper insert (OE inserts 2110-2905002); strut length not "
                                   "verified",
        "Leaking or worn-out damper: bouncing, the car 'floats', knocking over bumps, scalloped patches on the "
        "tyres, longer braking distance.")
    put(rod(f"Piston_rod_front_{n}", axis_point(sb, st, 0.55), st, 0.010, "Front_axle"),
        "Front_axle", S_FSUSP, "damper piston rod with bump stop and dust cover (simplified)")
    cup = rod(f"Cup_spring_front_{n}", axis_point(sb, st, f_seat - 0.02),
              axis_point(sb, st, f_seat), 0.080, "Front_axle")
    put(cup, "Front_axle", S_FSUSP, "lower spring seat welded to the strut; above the tyre")
    put(spring(f"Spring_front_{n}", axis_point(sb, st, f_seat), axis_point(sb, st, f_top),
               F_SPR_MR, 0.01325 / 2, 4.5, "Front_axle"),
        "Front_axle", S_FSPR, "2112 (16V) coil spring diameter 152, wire 13.25; compressed in the car to ~218 "
                                  "mm (estimate from the seat positions; free 392). Number of coils estimated.",
        "Broken spring end (often at the bottom by the seat): knocking, the car sits lower on one side. Sagged "
        "spring: less ground clearance, the damper hits the bump stop. The 16V has stiffer 2112 springs than the "
        "8V (2108) – buy 2112 when replacing.", level=2)
    put(rod(f"Upper_mount_{n}", axis_point(sb, st, 0.95), axis_point(sb, st, 1.03), 0.070,
            "Front_axle", mats["rubber"]),
        "Front_axle", S_FSUSP, "top mount with bearing, to the body with 3 nuts",
        "Worn top mount rubber or bearing: knocking at the top over bumps, clicking or creaking when turning the "
        "steering wheel at a standstill, the wheel does not return.")

    # knuckle, hub, steering arm, lower ball joint
    put(obox(f"Steering_knuckle_{n}", (-0.005, s * 0.6535, 0.29), (0.08, 0.043, 0.28), "Front_axle"),
        "Front_axle", S_FSUSP, "steering knuckle as a cuboid; 2 bolts to the strut at the top, upper hole "
                                   "oval with eccentric bolt = camber adjustment; ball joint at the bottom; "
                                   "double-row bearing inside",
        "Loose steering knuckle to strut bolts: knocking, camber changes, the car pulls.")
    put(rod(f"Hub_front_{n}", (0, s * 0.650, R), (0, s * (HUB_F - 0.008), R), 0.035,
            "Front_axle"),
        "Front_axle", S_FSUSP, "hub pressed into the double-row ball bearing in the steering knuckle (2 "
                                   "circlips); driveshaft splines inside (the driveshaft belongs to the "
                                   "Powertrain group)",
        "Worn wheel bearing: hum rising with speed, changing in bends, wheel play when rocked top/bottom. Loose "
        "hub nut: knocking, destroys the bearing.")
    put(rod(f"Flange_hub_{n}", (0, s * (HUB_F - 0.008), R), (0, s * HUB_F, R), 0.058,
            "Front_axle"),
        "Front_axle", "mounting face = track 1410/2 + ET35 (tirewheelguide, wikipedia)",
        "hub flange; the brake disc goes between it and the wheel (centring 58.5-59)", level=2)
    put(rod(f"Steering_arm_{n}", axis_point(sb, st, 0.06), (-0.150, s * 0.600, 0.43), 0.012,
            "Front_axle"),
        "Front_axle", S_FSUSP, "steering arm welded to the strut, pointing rearwards")
    put(ball(f"Ball_joint_{n}", (0.0, s * 0.635, 0.160), 0.024, "Front_axle"),
        "Front_axle", S_FSUSP, "lower ball joint connects the arm to the steering knuckle",
        "Worn-out ball joint: knocking from below, wheel play. If the joint breaks, the wheel folds out of the "
        "wheel arch – dangerous; check at every tyre change.")

    # lower control arm, inner bracket, longitudinal brace rod
    inner = (0.010, s * 0.410, 0.235)
    put(rod(f"Lower_arm_{n}", (0.0, s * 0.630, 0.160), inner, 0.020, "Front_axle"),
        "Front_axle", S_FSUSP, "lower transverse arm; inner bushing + longitudinal tie rod",
        "Worn inner bushing: knocking, the wheel 'wanders' under braking, unstable straight-line running, uneven "
        "tyre wear.")
    put(obox(f"Mount_arm_{n}", (0.010, s * 0.420, 0.252), (0.07, 0.05, 0.035),
             "Front_axle"),
        "Front_axle", S_FAM, "bracket for the inner arm mounting on the body longitudinal (estimate)")
    put(rod(f"Trailing_strut_{n}", (0.0, s * 0.540, 0.172), (0.400, s * 0.420, 0.225), 0.011,
            "Front_axle"),
        "Front_axle", S_FSUSP, "longitudinal tie rod (rastyazhka): rear end with a bushing in the arm, front "
                                   "end through rubber bushes in the crossmember (Front_axle_crossmember)",
        "Worn rubber bushes of the tie rod: knocking, steering wheel twitching under braking, the caster angle "
        "changes – the car pulls to one side. Caster is adjusted with shims on the tie rod (front and rear). Tie "
        "rod bent after hitting a kerb. Tie rod nuts are only tightened with the car on its wheels.")
    put(obox(f"Mount_strut_{n}", (0.410, s * 0.420, 0.225), (0.05, 0.06, 0.045),
             "Front_axle"),
        "Front_axle", S_XMEM, "crossmember eye holding the front end of the tie rod with its bushes")

    # anti-roll bar link
    put(rod(f"Link_rod_anti_roll_bar_{n}", (0.050, s * 0.480, 0.250), (0.050, s * 0.480, 0.172),
            0.008, "Front_axle"),
        "Front_axle", S_FSUSP, "anti-roll bar link to the arm - confirmed for 2110 (vazbook)",
        "Worn-out rubbers / joints of the anti-roll bar link: light knocking over small bumps at low speed – the "
        "most common 'front-end knock'.")

    # --- steering: tie rod (430 mm) and its outer ball joint with the adjusting insert --------
    t_in = (RACK_X + 0.035, s * 0.030, RACK_Z)
    outer = (-0.150, s * 0.600, 0.430)
    tlen = (Vector(outer) - Vector(t_in)).length
    t_mid = axis_point(t_in, outer, 0.430 / tlen)
    put(rod(f"Tie_rod_{n}", t_in, t_mid, 0.009, "Steering"),
        "Steering", S_TIE, "rod 430 mm, inner eye bolted through a bushing to the carrier at the middle of the rack",
        "Worn inner bushing or loose tie rod bolt at the middle of the rack: knocking, steering wheel play "
        "(possible).", level=2)
    put(rod(f"Rod_end_{n}", t_mid, outer, 0.012, "Steering"),
        "Steering", S_TIE, "threaded insert (toe) + outer tie rod ball joint; length estimated",
        "Worn-out tie rod end ball joint: knocking, steering wheel play, the car 'wanders'; toe must be reset "
        "after replacement. A torn joint boot speeds up wear. Rusted threaded insert – toe cannot be adjusted.")
    put(ball(f"Ball_joint_rod_{n}", outer, 0.016, "Steering"), "Steering", S_FAM,
        "ball joint in the strut steering arm")

    # --- front brakes: ventilated 260 x 20 disc, height 41 --------------------------------
    dprof = [(0.0295, HUB_F), (0.068, HUB_F), (0.068, HUB_F - 0.021), (0.130, HUB_F - 0.021),
             (0.130, HUB_F - 0.028), (0.075, HUB_F - 0.028), (0.075, HUB_F - 0.034),
             (0.130, HUB_F - 0.034), (0.130, HUB_F - 0.041), (0.062, HUB_F - 0.041),
             (0.062, HUB_F - 0.006), (0.0295, HUB_F - 0.006)]
    disc = lathe(f"Brake_disc_{n}", dprof, 0.0, R, s, "Brakes", seg=64)
    vanes = []
    for k in range(32):            # radial cooling vanes between the two friction plates
        a = 2 * math.pi * k / 32
        rm = 0.103
        vanes.append(obox(f"_vane{k}", (rm * math.cos(a), s * (HUB_F - 0.031), R + rm * math.sin(a)),
                          (0.052, 0.006, 0.004), "Brakes", rot=(0, -a, 0)))
    merge(disc, vanes)
    put(disc, "Brakes", S_DISC, "ventilated disc 260 x 20 (for R14 wheels), height 41, centring 59; two friction "
                               "annuli with 32 vanes between them. For R13 it would be 239 x 20 - verify by "
                               "measuring on the car.",
        "Disc below the minimum thickness of 18 mm (ventilated) or with run-out (max. 0.15 mm): judder in the "
        "steering wheel and pedal under braking; rusty edge after standing. Always replace in pairs. Note: the "
        "260 (R14) and 239 (R13) discs use different caliper carriers.", level=2)
    th = math.radians(150)   # caliper behind the axle, slightly up (position: estimate)
    rot = (0, -(th + math.pi / 2), 0)
    rc = 0.112
    put(obox(f"Caliper_{n}", (rc * math.cos(th), s * 0.707, R + rc * math.sin(th)),
             (0.110, 0.084, 0.060), "Brakes", rot=rot),
        "Brakes", S_PAD, "Lucas floating caliper with a single 48 mm piston (piston on the inner side); position "
                        "behind the axle estimated",
        "Seized piston or guide pins of the floating caliper: the brake under-applies or does not release, the "
        "wheel gets hot, the car pulls to one side, unevenly worn pads. Torn piston boot = rust and seizure.")
    put(obox(f"Bracket_caliper_{n}", (0.090 * math.cos(th), s * 0.670, R + 0.090 * math.sin(th)),
             (0.140, 0.010, 0.040), "Brakes", rot=rot),
        "Brakes", S_PAD, "pad guide carrier bolted to the steering knuckle, carries the caliper guide pins")
    for side_y, lbl in ((HUB_F - 0.0495, "inner"), (HUB_F - 0.0125, "outer")):
        pp = (0.097 * math.cos(th), s * side_y, R + 0.097 * math.sin(th))
        put(obox(f"Brake_pad_{lbl}_{n}", pp, (0.104, 0.017, 0.062), "Brakes", mats["rubber"], rot=rot),
            "Brakes", S_PAD, "brake pad 104 x 62 x 17 (including backing plate), acoustic wear indicator",
            "Worn pads: squealing (indicator), metal-on-metal grinding, longer braking distance, brake fluid "
            "level drops. Replace on both wheels of the axle.", level=2)
    hose_top = (-0.080, s * 0.600, 0.460)
    cal = (rc * math.cos(th), s * 0.665, R + rc * math.sin(th) + 0.03)
    put(tube(f"Brake_hose_{n}", [hose_top, (-0.070, s * 0.625, 0.440), (-0.085, s * 0.640, 0.405),
                                     (-0.120, s * 0.655, 0.385), cal],
             0.005, "Brakes", mats["rubber"]),
        "Brakes", "hose length 285 mm: Brembo T 41 005 (bremboparts.com, LADA 112 1.5 16V); route estimated", "flexible brake hose from the bracket on the strut to the caliper",
        "Cracked or internally swollen hose: spongy pedal, fluid leak, caliper does not release (wheel gets hot).")

# front suspension crossmember (exists on 2110: vazbook) - new object in L2
put(obox("Front_axle_crossmember", (0.410, 0.0, 0.215), (0.050, 0.900, 0.045), "Front_axle"),
    "Front_axle", S_XMEM, "crosswise strut under the front end: the ends hold the front ends of the "
                              "longitudinal tie rods, the engine stay in the middle; to the body with rear "
                              "brackets (2x2 bolts into the longitudinal) and 2 front ones. It is not a full "
                              "subframe - the arms are on the body.",
    "Crossmember bent by an impact from below: caster upset, the car pulls. Wheel alignment needed after "
    "replacement.")

# anti-roll bar (18 mm) and its body cushions
ARB_Z = 0.250
put(tube("Anti_roll_bar", [(0.050, 0.480, ARB_Z), (0.250, 0.460, ARB_Z), (0.350, 0.330, ARB_Z),
                          (0.370, 0.0, ARB_Z), (0.350, -0.330, ARB_Z), (0.250, -0.460, ARB_Z),
                          (0.050, -0.480, ARB_Z)], 0.009, "Front_axle"),
    "Front_axle", S_ARB + "; " + S_FSUSP, "18 mm torsion anti-roll bar ahead of the engine, behind the "
                                              "crossmember; ends linked to the arms, middle in rubber bushes on "
                                              "the body; route estimated",
    "Cracked anti-roll bar (rare): the car rolls more. Chafed bushes and links: knocking.",
    level=2)
for s, sn in SIDES:
    put(obox(f"Bush_anti_roll_bar_{sn}", (0.362, s * 0.250, ARB_Z), (0.040, 0.040, 0.036),
             "Front_axle", mats["rubber"]),
        "Front_axle", S_FSUSP, "rubber bush and clamp of the anti-roll bar on the body",
        "Chafed rubber bushes: creaking and dull knocking over bumps.")

# --- steering rack, pinion, intermediate shaft ---------------------------------------
put(rod("Rack_steering", (RACK_X, -0.300, RACK_Z), (RACK_X, 0.360, RACK_Z), 0.027, "Steering"),
    "Steering", S_STEER, "rack housing on 2 rubber supports and 2 clamps on the engine bay wall, without power "
                       "assistance; 4 turns of the steering wheel lock to lock, variable ratio",
    "Play in the rack (worn bush, loosened preload plunger): knocking felt through the steering wheel over bumps "
    "– the plunger can be tightened. Heavy steering: under-inflated tyres, seized strut joint or top bearing.")
put(rod("Boot_seal_rack", (RACK_X + 0.025, -0.150, RACK_Z), (RACK_X + 0.025, 0.150, RACK_Z), 0.034,
        "Steering", mats["rubber"]),
    "Steering", S_FAM, "protective bellows over the slot through which the tie rod carrier comes out",
    "Torn bellows: water and sand in the rack, corrosion, play and knocking.")
put(obox("Carrier_rods", (RACK_X + 0.040, 0.0, RACK_Z), (0.040, 0.080, 0.040), "Steering"),
    "Steering", S_TIE, "plate on the rack to which both tie rods are bolted")
for yb in (-0.250, 0.280):
    put(obox(f"Clip_rack_{'L' if yb > 0 else 'R'}", (RACK_X - 0.020, yb, RACK_Z),
             (0.050, 0.040, 0.075), "Steering", mats["rubber"]),
        "Steering", S_STEER, "clamp with rubber support on the engine bay wall",
        "Worn rack mounting rubbers: knocking, the rack shifts when steering.")
pin_bot = (RACK_X, 0.330, RACK_Z - 0.030)
pin_top = (RACK_X - 0.050, 0.335, RACK_Z + 0.060)
put(rod("Pinion_steering", pin_bot, pin_top, 0.030, "Steering"),
    "Steering", S_FAM, "pinion housing at the left (driver's) end of the rack")
shaft_top = (-0.520, 0.370, 0.640)
sdir = (Vector(shaft_top) - Vector(pin_top)).normalized()
cpl_and = Vector(pin_top) + sdir * 0.010
cpl_b = cpl_and + sdir * 0.016
put(rod("Intermediate_shaft_steering", tuple(cpl_b), shaft_top, 0.011, "Steering"),
    "Steering", S_STEER, "intermediate shaft: flexible rubber coupling to the pinion at the bottom, universal joint "
                       "to the upper column shaft at the top (column and steering wheel belong to the Interior "
                       "group)",
    "Play in the universal joint or torn flexible coupling: knocking and play in the steering wheel, tapping when "
    "steering at a standstill.")
put(rod("Universal_joint_steering_lower", tuple(cpl_and), tuple(cpl_b), 0.026, "Steering", mats["rubber"]),
    "Steering", S_STEER, "actually a flexible rubber coupling (not a universal joint) between the intermediate "
                       "shaft and the pinion - object name kept for continuity",
    "Torn rubber of the flexible coupling: play and clicking in the steering wheel.", level=2)
put(ball("Universal_joint_steering_upper", shaft_top, 0.020, "Steering"), "Steering", S_STEER,
    "universal joint between the intermediate shaft and the upper shaft")


# =================================================================================
# REAR AXLE (twist beam) + REAR BRAKES with handbrake mechanism, per side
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
    n = "R" + sn
    piv = (PIVOT_X, s * 0.560, 0.310)
    put(rod(f"Bushing_arm_{sn}", (PIVOT_X, s * 0.530, 0.310), (PIVOT_X, s * 0.590, 0.310),
            0.032, "Rear_axle", mats["rubber"]),
        "Rear_axle", S_FAM, "front mounting of the arm (bushing) in a body bracket",
        "Worn arm bushing: the rear 'floats' and steers itself, knocking, unevenly worn rear tyres.")
    put(obox(f"Mount_arm_rear_{sn}", (PIVOT_X + 0.010, s * 0.560, 0.355),
             (0.080, 0.090, 0.050), "Rear_axle"),
        "Rear_axle", S_FAM, "bracket on the floor/sill of the body")
    arm_end = (RX, s * 0.590, R)       # stays inboard of the tyre, flange bridges to the shield
    put(rod(f"Arm_rear_{sn}", piv, arm_end, 0.028, "Rear_axle"),
        "Rear_axle", S_FAM, "trailing arm (part of the welded axle)",
        "Corrosion and cracks at the weld with the crossbeam or at the brackets (rare, old car).")
    put(obox(f"Flange_arm_{sn}", (RX, s * (SHIELD_Y - 0.026), R), (0.120, 0.040, 0.120),
             "Rear_axle"),
        "Rear_axle", S_FAM, "flange at the end of the arm - four bolts hold the stub axle and the brake "
                                "backplate")
    put(rod(f"Pin_hub_{n}", (RX, s * (SHIELD_Y - 0.006), R), (RX, s * (HUB_R + 0.008), R), 0.016,
            "Rear_axle"),
        "Rear_axle", S_FAM, "stub axle; the bearing is pressed into the drum (2108-2112)",
        "Worn rear wheel bearing (in the drum): humming, wheel play. Loose nut: the wheel wobbles.")

    # damper with coaxial spring; axis upright in X (lean not sourced) so the spring box = OD
    db = (RX + 0.040, s * 0.530, 0.250)
    dt = (RX + 0.040, s * 0.500, 0.720)
    put(obox(f"Bracket_damper_{sn}", (db[0], s * 0.555, db[2]), (0.050, 0.060, 0.040), "Rear_axle"),
        "Rear_axle", S_RSHOCK, "damper eye on the arm")
    put(rod(f"Damper_rear_{sn}", db, axis_point(db, dt, 0.60), 0.0175, "Rear_axle"),
        "Rear_axle", S_RSHOCK, "35 mm damper body inside the spring; eye-to-pin length 471 mm in the model, "
                                   "catalogue 374-590",
        "Leaking damper: the rear bounces, knocking. If the damper works outside its stroke (max. 590 mm) with a "
        "raised rear, it may knock against the end stop (possible).", level=2)
    put(rod(f"Piston_rod_rear_{sn}", axis_point(db, dt, 0.60), dt, 0.0079, "Rear_axle"),
        "Rear_axle", S_RSHOCK, "piston rod 15.8 mm with bump stop and dust cover", level=2)
    put(rod(f"Cup_spring_rear_{sn}", axis_point(db, dt, 0.26), axis_point(db, dt, 0.28), 0.062,
            "Rear_axle"),
        "Rear_axle", S_FAM, "lower spring seat on the damper")
    put(spring(f"Spring_rear_{sn}", axis_point(db, dt, 0.28), axis_point(db, dt, 0.95), R_SPR_MR,
               0.011 / 2, 5.0, "Rear_axle"),
        "Rear_axle", S_RSPR, "coil spring diameter 108, wire 11, around the damper; at original height",
        "Raising the rear: on the 2110–2112 this is done with packers under the springs (+40/55 mm), longer "
        "springs (e.g. from the 2111) or 'domki' spacers. This changes the headlamp aim (adjust), the rear brake "
        "regulator setting, front wheel caster and rear wheel camber. Broken spring: knocking, the rear sits "
        "lower on one side.", level=2)
    put(rod(f"Upper_mount_rear_{sn}", axis_point(db, dt, 0.97), axis_point(db, dt, 1.05), 0.045,
            "Rear_axle", mats["rubber"]),
        "Rear_axle", S_FAM, "upper rubber mounting in the wheel arch",
        "Worn upper mounting rubber: knocking at the rear over bumps.")

    # --- rear drum brake ---------------------------------------------------------------------
    put(lathe(f"Brake_drum_{n}", [(0.100, DRUM_OPEN), (0.128, DRUM_OPEN), (0.128, DRUM_OPEN + 0.010),
                                     (0.118, DRUM_OPEN + 0.018), (0.118, HUB_R - 0.009),
                                     (0.110, HUB_R), (0.030, HUB_R), (0.030, DRUM_OPEN + 0.050),
                                     (0.100, DRUM_OPEN + 0.050)],
              RX, R, s, "Brakes", seg=64),
        "Brakes", S_DRUM, "drum: inner diameter 200 (max. 201.5), friction surface 50, outer 256, height 67.5; "
                         "wheel bearing inside; shoes and mechanism listed separately",
        "Drum worn beyond 201.5 mm or oval: pedal pulsation, weak handbrake. A rusted-on drum is hard to remove – "
        "first slacken the handbrake and the nut at the equaliser, push out the self-adjuster pistons. The lip of "
        "a worn drum holds the drum on the shoes.",
        level=2)
    put(rod(f"Shield_brake_{n}", (RX, s * (SHIELD_Y - 0.006), R), (RX, s * SHIELD_Y, R), 0.124, "Brakes",
            seg=48),
        "Brakes", S_SHOE, "brake backplate bolted with the stub axle to the arm flange; carries the wheel "
                         "cylinder, shoe anchor and cable grommet")
    cz = R + 0.080
    put(rod(f"Brake_wheel_cylinder_{n}", (RX - 0.028, s * CYL_Y, cz), (RX + 0.028, s * CYL_Y, cz),
            0.0135, "Brakes"),
        "Brakes", S_CYL, "wheel cylinder at the top of the backplate, two 20.64 pistons; a split self-adjuster "
                        "ring in each piston",
        "Stiff pistons or fluid leak: the wheel does not brake or under-brakes, inside of the drum and shoes wet "
        "and greasy (greasy linings must then be replaced). Rusted piston = the self-adjuster does not work, "
        "pedal and handbrake travel increase.", level=2)
    for sx, lbl in ((1, "front"), (-1, "rear")):
        put(rod(f"Piston_wheel_cylinder_{lbl}_{n}", (RX + sx * 0.028, s * CYL_Y, cz),
                (RX + sx * 0.034, s * CYL_Y, cz), 0.0103, "Brakes", mats["steel"]),
            "Brakes", S_CYL, "piston 20.64 with split self-adjuster ring (clearance 1.25-1.65 mm); as the lining "
                            "wears, the ring shifts and the piston stays closer to the drum",
            "Rusted piston with self-adjuster: the shoes do not adjust up, the handbrake needs more and more "
            "clicks. When replacing the shoes, the pistons must be pushed back.", level=2)

    # shoes: front shoe -70..70 deg, rear shoe 110..250 deg (cylinder on top, anchor below)
    for a0, a1, lbl in ((-70, 70, "front"), (110, 250, "rear")):
        a0r, a1r = math.radians(a0), math.radians(a1)
        lining = lathe(f"Brake_shoe_{lbl}_{n}", [(0.0915, SHOE_Y - 0.0205), (0.0995, SHOE_Y - 0.0205),
                                            (0.0995, SHOE_Y + 0.0205), (0.0915, SHOE_Y + 0.0205)],
                       RX, R, s, "Brakes", mats["rubber"], seg=64, a0=a0r, a1=a1r)
        web = lathe(f"_web_{lbl}_{n}", [(0.060, WEB_Y - 0.002), (0.0915, WEB_Y - 0.002),
                                        (0.0915, WEB_Y + 0.002), (0.060, WEB_Y + 0.002)],
                    RX, R, s, "Brakes", mats["steel"], seg=64, a0=a0r + 0.05, a1=a1r - 0.05)
        merge(lining, [web])
        put(lining, "Brakes", S_SHOE, "shoe 200 x 41: lining (5 mm) on a sheet-metal platform and web; "
            + ("the handbrake lever is pivoted on the web of the rear shoe" if lbl == "rear"
               else "the spacer bar rests in the notch of the web"),
            "Worn (below 1.5 mm) or greasy linings, broken return springs: weak handbrake, long lever travel. "
            "After replacing the shoes, the handbrake lever and spacer bar must be fitted correctly and the "
            "cables readjusted (nut at the equaliser, 2–4 clicks).",
            level=2)

    # handbrake mechanism inside the drum (layout: carmanuals.ru 2110, vazbook 2115; sizes estimated)
    y_lev = s * (WEB_Y - 0.006)
    lev_top = (RX - 0.019, y_lev, R + 0.060)
    lev_bot = (RX - 0.040, y_lev, R - 0.057)
    put(plate(f"Lever_handbrake_{n}", lev_top, lev_bot, 0.016, 0.004, "Brakes", mats["steel"]),
        "Brakes", S_HB, "handbrake lever: pivoted at the top on a pin in the web of the rear shoe (secured by a "
                       "split pin and washer), eye for the cable end at the bottom; when the cable is pulled it "
                       "rotates, pushes the front shoe via the spacer bar and itself presses the rear shoe "
                       "against the drum",
        "Rusted lever pin in the shoe web or a lost split pin: the handbrake does not brake or does not release. "
        "Lever fitted the wrong way round after replacing shoes: handbrake does not work. This is one of the "
        "first places to look when the handbrake does not hold.")
    t_bar = (0.060 - 0.045) / (0.060 + 0.057)
    bar_and = (RX + 0.036, y_lev, R + 0.045)
    bar_b = (lev_top[0] + (lev_bot[0] - lev_top[0]) * t_bar, y_lev, R + 0.045)
    put(plate(f"Spreader_plate_{n}", bar_and, bar_b, 0.012, 0.005, "Brakes", mats["steel"]),
        "Brakes", S_HB, "spacer bar between the web of the front shoe and the handbrake lever, just below the "
                       "wheel cylinder; transmits the lever force to the front shoe",
        "Fallen out, reversed or rusted spacer bar: the handbrake applies only one shoe or none; the shoes may "
        "drag.")
    y_spr = s * (WEB_Y + 0.008)       # springs hook into the webs from the drum side
    put(spring(f"Spring_brake_shoe_upper_{n}", (RX + 0.040, y_spr, R + 0.058), (RX - 0.040, y_spr, R + 0.058),
               0.0045, 0.0011, 14, "Brakes", mats["spring"]),
        "Brakes", S_SHOE, "upper return spring - holds the upper ends of the shoes against the wheel cylinder "
                         "pistons and returns them after release",
        "Broken or stretched return spring: the shoes stay against the drum, the wheel gets hot, the brake drags, "
        "rapid wear; or knocking in the drum.")
    put(spring(f"Spring_brake_shoe_lower_{n}", (RX + 0.040, y_spr, R - 0.068), (RX - 0.040, y_spr, R - 0.068),
               0.0045, 0.0011, 14, "Brakes", mats["spring"]),
        "Brakes", S_SHOE, "lower return spring - pulls the lower ends of the shoes to the anchor",
        "Broken lower spring: the shoe comes loose, drags or knocks.")
    put(obox(f"Support_brake_shoe_{n}", (RX, s * (SHIELD_Y + 0.014), R - 0.084), (0.034, 0.028, 0.016), "Brakes"),
        "Brakes", S_SHOE, "anchor for the lower ends of the shoes, riveted to the backplate")
    for sx, lbl in ((1, "front"), (-1, "rear")):
        hx = RX + sx * 0.072
        put(spring(f"Hold_down_spring_{lbl}_{n}", (hx, s * SHIELD_Y, R), (hx, s * (WEB_Y + 0.004), R),
                   0.006, 0.0010, 5, "Brakes", mats["spring"]),
            "Brakes", S_SHOE, "hold-down (guide) spring with a pin through the backplate - holds the shoe against "
                             "the backplate",
            "Missing hold-down spring: the shoe twists, drags, the handbrake brakes unevenly.")
    # cable end: sheath stop in the shield, inner cable up to the lever eye
    entry = (RX - 0.035, s * SHIELD_Y, R - 0.045)
    put(tube(f"End_cable_{n}", [entry, (RX - 0.038, s * (SHIELD_Y + 0.012), R - 0.052), lev_bot],
             0.002, "Brakes", mats["cable"], smooth=False),
        "Brakes", S_HB, "cable end inside the drum: the sheath ends in the backplate, the steel cable with its "
                       "nipple is hooked into the eye of the lever; position of the grommet through the backplate "
                       "estimated",
        "A cable rusted right here (in the backplate grommet) is the most common reason why the handbrake does "
        "not hold or the wheel stays dragging after release. Broken-off cable nipple: the handbrake does not "
        "brake on that wheel.")

put(obox("Rear_beam", (BEAM_X, 0.0, 0.285), (0.080, 1.130, 0.080), "Rear_axle",
         rot=(0, math.radians(45), 0)),
    "Rear_axle", S_FAM, "V-section crossbeam welded to the arms - semi-independent axle; it twists when one "
                            "side deflects; the tank is ahead of it",
    "Crack in the crossbeam at the weld (rare).")
ARM_REG_T = 0.53                     # along the left arm, pivot -> wheel
arm_reg = axis_point((PIVOT_X, 0.560, 0.310), (RX, 0.590, R), ARM_REG_T)
put(obox("Mount_regulator_on_beam", (arm_reg[0], arm_reg[1] - 0.010, arm_reg[2] + 0.040),
         (0.030, 0.025, 0.030), "Rear_axle"),
    "Rear_axle", S_REG, "bracket with pin on the LEFT arm of the rear axle, carrying the shackle of the "
                            "regulator spring lever (object name from L1; actually on the arm, not on the "
                            "crossbeam)",
    "Bent or rusted bracket/shackle: the regulator does not follow suspension travel.", level=2)

# =================================================================================
# BRAKES: hydraulics, regulator, handbrake
# =================================================================================
BOOST_C = (-0.340, 0.420, 0.720)
put(flat_caps(c.cylinder("Brake_booster", BOOST_C, 0.110, 0.120, cols["Brakes"], mats["Brakes"],
                         axis="X", segments=48)),
    "Brakes", S_FAM, "vacuum brake booster on the cabin wall on the driver's side, vacuum from the intake via a "
                    "check valve; diameter without a source (estimate)",
    "Leaking diaphragm or vacuum hose: hard pedal, hissing at the pedal; the air drawn in can upset the engine "
    "idle (possibly related to stalling – the hose from the intake and the check valve are worth checking).")
put(rod("Brake_master_cylinder", (-0.280, 0.420, 0.720), (-0.101, 0.420, 0.720), 0.022, "Brakes"),
    "Brakes", S_MC, "tandem master cylinder 179 mm, piston 20.6 - two diagonally split circuits (FL+RR, FR+RL)",
    "Worn seals: the pedal slowly sinks when held, fluid level drops with no visible leak (it flows into the "
    "booster).", level=2)
put(obox("Reservoir_brake_fluid", (-0.190, 0.420, 0.795), (0.110, 0.075, 0.070), "Brakes",
         c.material("Reservoir", (0.92, 0.90, 0.80, 1.0))),
    "Brakes", S_FAM, "reservoir with level sensor on the master cylinder",
    "Falling level = worn pads or a leak. The fluid absorbs moisture – replace roughly every 2 years; old fluid "
    "boils and corrodes the pistons.")

# brake lines (diagonal split). Points: master cylinder -> wheel.
LINE_R = 0.003
put(tube("Brake_piping_FL", [(-0.140, 0.440, 0.700), (-0.150, 0.560, 0.620),
                                (-0.120, 0.600, 0.520), (-0.080, 0.600, 0.460)],
         LINE_R, "Brakes", mats["piping"]),
    "Brakes", S_FAM, "circuit: master cylinder -> left front caliper (via hose)")
put(tube("Brake_piping_FR", [(-0.160, 0.400, 0.700), (-0.280, 0.300, 0.620),
                                (-0.300, 0.000, 0.580), (-0.280, -0.400, 0.580),
                                (-0.120, -0.600, 0.520),
                                (-0.080, -0.600, 0.460)],
         LINE_R, "Brakes", mats["piping"]),
    "Brakes", S_FAM, "circuit: master cylinder -> right front caliper, across the engine bay wall")
REG = (-2.240, 0.400, 0.360)
for k, dy in ((1, 0.0), (2, 0.012)):
    put(tube(f"Brake_piping_rear_{k}", [(-0.180 - dy, 0.400, 0.700), (-0.330, 0.240 + dy, 0.620),
                                           (-0.345, 0.200 + dy, 0.400), (-0.340, 0.200 + dy, 0.240),
                                           (-0.370, 0.200 + dy, 0.176), (-0.450, 0.200 + dy, 0.172),
                                           (-1.400, 0.200 + dy, 0.172), (-1.700, 0.220 + dy, 0.174),
                                           (-1.780, 0.235 + dy, 0.192), (-2.000, 0.300 + dy, 0.198),
                                           (-2.120, 0.340 + dy, 0.198), (-2.205, 0.380, 0.260),
                                           (REG[0] + 0.030, REG[1], REG[2])],
             LINE_R, "Brakes", mats["piping"]),
        "Brakes", S_FAM + "; " + S_REG, f"connection {k}: from the master cylinder under the floor to the regulator "
                                       "(2 feed and 2 outlet pipes go to the regulator); route estimated",
        "Corrosion of the steel pipes under the floor and at the rear axle: fluid leak, sinking pedal. Check at "
        "every roadworthiness test.")

put(obox("Regulator_pressure_rear_brake", REG, (0.060, 0.050, 0.070), "Brakes"),
    "Brakes", S_REG, "rear brake pressure regulator at the left rear under the floor on a body bracket (2 bolts); "
                    "operated by a spring lever and shackle from the bracket on the left arm of the rear axle; "
                    "inspection hole with plug - fluid leaking from it = leaking seals. LEFT side verified; exact "
                    "position estimated.",
    "Rusted piston or regulator lever: rear wheels lock or barely brake. The regulator lets more pressure to the "
    "rear when the rear is loaded and lower. A raised rear acts like an empty car – the rear brakes may brake "
    "more weakly until the regulator is readjusted. Fluid from the inspection hole = faulty regulator.")
put(tube("Spring_lever_regulator", [(REG[0] - 0.020, REG[1] + 0.020, REG[2] - 0.030),
                                    (REG[0] - 0.020, 0.500, 0.355),
                                    (arm_reg[0], arm_reg[1] - 0.010, arm_reg[2] + 0.050)], 0.004, "Brakes"),
    "Brakes", S_REG, "regulator spring lever and shackle to the bracket of the left arm; shape estimated",
    "Bent or rusted lever, missing shackle: the regulator does not react to load. Adjustment per the 2108 manual: "
    "gap 2.0–2.1 mm (vazbook 2108).")
for s, sn in SIDES:
    put(tube(f"Brake_piping_rear_{sn}", [(REG[0] - 0.030, REG[1], REG[2] - 0.010),
                                            (-2.320, s * 0.500, 0.340),
                                            (-2.430, s * 0.600, 0.390),
                                            (RX, s * (SHIELD_Y - 0.004), R + 0.080)],
             LINE_R, "Brakes", mats["piping"]),
        "Brakes", S_FAM + "; rear hose 310 mm Brembo T 85 007",
        "from the regulator to the rear wheel cylinder (including the hose at the arm, simplified)")

# handbrake: the lever itself belongs to Interior (Body_L1.py, pivot at X -1.20 on the
# tunnel); here the adjusting rod from its pivot down through the tunnel floor, the
# equaliser under the floor, and the two cables to the drums.
LEV = (-1.200, 0.0, 0.360)
put(tube("Link_handbrake", [LEV, (-1.200, -0.060, 0.300), (-1.220, -0.065, 0.178),
                               (-1.720, -0.065, 0.178)], 0.005, "Brakes", mats["cable"], smooth=False),
    "Brakes", S_HB, "adjusting rod from the lever (the lever belongs to Interior) through the tunnel floor to the "
                   "equaliser; adjusting nut and lock nut at its end",
    "Rusted or bent rod, torn-off eye at the lever: the lever goes up without resistance and does not brake.")
EQ = (-1.750, -0.065, 0.178)
put(obox("Equaliser_handbrake", EQ, (0.030, 0.080, 0.020), "Brakes"),
    "Brakes", S_HB, "equaliser with adjusting nut and lock nut under the floor - this is where the handbrake is "
                   "adjusted to 2-4 clicks",
    "Rusted adjusting nut and thread – the handbrake cannot be adjusted. After replacing shoes or drums, the "
    "handbrake must be adjusted right here (target 2–4 clicks). More clicks = stretched cables or rusted "
    "self-adjusters/levers in the drum.")
for s, sn in SIDES:
    put(tube(f"Cable_handbrake_{sn}", [(EQ[0] - 0.015, EQ[1] + s * 0.035, EQ[2]), (-1.880, s * 0.230, 0.185),
                                        (-2.010, s * 0.400, 0.190), (-2.080, s * 0.480, 0.205),
                                        (-2.300, s * 0.580, 0.235),
                                        (RX - 0.035, s * (SHIELD_Y - 0.010), R - 0.045)], 0.004, "Brakes",
             mats["cable"]),
        "Brakes", S_HB, "rear Bowden cable from the equaliser along the arm to the drum backplate (the 2110 has "
                       "two separate cables); 2110 cable length without a source",
        "Rusted cable in its sheath (typical of older cars, mainly at the arm and in the backplate): the "
        "handbrake does not hold, or the wheel stays dragging after release. Stretched cable: long lever travel. "
        "Broken end in the backplate.")

# =================================================================================
for o in list(bpy.data.objects):
    if o.name.startswith("_"):
        bpy.data.objects.remove(o)
c.save(os.path.join(ROOT, "parts", "Chassis_L2.blend"))
counts = {n: len(cols[n].objects) for n in GROUP}
print("Chassis L2 OK", counts, "total", sum(counts.values()))
untagged = [o.name for o in bpy.data.objects if o.type in ("MESH", "CURVE") and "system" not in o]
print("UNTAGGED", untagged)
c.preview(os.path.join(ROOT, "renders", "Chassis_L2.png"))
c.preview(os.path.join(ROOT, "renders", "Chassis_L2_underside.png"), view=(0.6, -1.0, -0.6))

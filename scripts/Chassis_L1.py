"""Level 1: chassis group - front axle, rear axle, brakes, steering, wheels.

Builds only the collections Front_axle, Rear_axle, Brakes, Steering, Wheels.
Every part is a separate object with system/level/source/note and, where the
part commonly fails, a "faults" text for the owner.

Run:  blender -b --factory-startup --python scripts/Chassis_L1.py
Out:  parts/Chassis_L1.blend, renders/Chassis_L1.png, renders/Chassis_L1_underside.png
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
S_WHEEL = ("175/65 R14; wheel 5Jx14 ET35, 4x98, DIA 58.6 = catalogue value for 2110-2112, not verified on the car")
S_BRAKE = "brake dimensions: catalogue values for 2110-2112 (disc 239x20 ventilated, drum 200) - estimate"

# --- key positions (m), see common.py for the coordinate system -----------------
R = c.WHEEL_RADIUS                 # wheel centre height
FY = c.TRACK_FRONT / 2             # front wheel centre |y|
RY = c.TRACK_REAR / 2              # rear wheel centre |y|
RX = -c.WHEELBASE                  # rear axle x
ET = 0.035                         # rim offset: hub face sits 35 mm outboard of rim centre
HUB_F = FY + ET                    # front hub face |y|
HUB_R = RY + ET                    # rear hub face |y|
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

SIDES = ((1, "L"), (-1, "R"))      # +Y = left = driver side


def put(obj, system, source=S_FAM, note="", faults=None):
    c.tag(obj, system, 1, source, note)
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
    """Steel rim: barrel + centre disc with 58.6 bore and 4 bolt holes on PCD 98."""
    barrel = lathe(name + "_rim", [(r, yc + d) for r, d in RIM],
                   x, R, s, "Wheels", mats["rim"])
    disc_y = s * (yc + ET + 0.003)
    disc = c.cylinder(name, (x, disc_y, R), 0.177, 0.006, cols["Wheels"], mats["rim"], axis="Y")
    holes = [((x, disc_y, R), 0.0293)]
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        holes.append(((x + 0.049 * math.cos(a), disc_y, R + 0.049 * math.sin(a)), 0.0070))
    for k in range(4):   # ventilation windows between the bolt holes (shape simplified)
        a = k * math.pi / 2
        holes.append(((x + 0.110 * math.cos(a), disc_y, R + 0.110 * math.sin(a)), 0.020))
    for i, (cen, r) in enumerate(holes):
        cut = c.cylinder(f"_cut{i}", cen, r, 0.05, cols["Wheels"], axis="Y", segments=24)
        mod = disc.modifiers.new(f"Hole{i}", "BOOLEAN")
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


for x, yc, tag in ((0.0, FY, "F"), (RX, RY, "R")):
    for s, sn in SIDES:
        n = tag + sn
        t = lathe(f"Tyre_{n}", [(r, yc + d) for r, d in TYRE], x, R, s, "Wheels", mats["tyre"],
                  smooth=True)
        put(t, "Wheels", S_WHEEL, "simplified tyre profile, no tread pattern",
            "Tyre age (DOT on the sidewall) and sidewall cracks. Wear on the inner/outer edge = bad geometry "
            "(toe, camber) or play in the chassis; scalloped patches = dampers. Slow deflation = corroded rim "
            "flange or the valve.")
        d = rim(f"Wheel_rim_{n}", x, yc, s)
        put(d, "Wheels", S_WHEEL, "pressed steel wheel: rim + centre with 58.6 bore, 4 holes for wheel bolts on a "
                                "98 pitch circle, 4 vent holes (shape simplified)",
            "Bent wheel: steering wheel vibration at a certain speed. Corroded flange: the tyre loses air. Seized "
            "or over-tightened wheel bolts (VAZ uses bolts, not nuts) – they cannot be undone after a puncture; "
            "loose bolts: knocking, the wheel can come off.")


# =================================================================================
# FRONT AXLE (MacPherson) + STEERING + FRONT BRAKES, per side
# =================================================================================
for s, sn in SIDES:
    n = "F" + sn          # front wheel suffix: PL / PP
    # strut axis: bottom clamp on the knuckle -> top mount under the strut tower
    sb = (-0.010, s * 0.620, 0.40)
    st = (-0.040, s * 0.555, 0.78)
    put(rod(f"Damper_front_{n}", sb, axis_point(sb, st, 0.62), 0.025, "Front_axle"),
        "Front_axle", S_FAM, "damper body (insert in the strut housing)",
        "Leaking or worn-out damper: bouncing, the car 'floats', knocking over bumps, scalloped patches on the "
        "tyres, longer braking distance.")
    put(rod(f"Piston_rod_front_{n}", axis_point(sb, st, 0.62), st, 0.010, "Front_axle"),
        "Front_axle", S_FAM, "damper piston rod with bump stop and dust cover (simplified)")
    seat = axis_point(sb, st, 0.30)
    cup = rod(f"Cup_spring_front_{n}", seat, axis_point(sb, st, 0.32), 0.078, "Front_axle")
    put(cup, "Front_axle", S_FAM, "lower spring seat welded to the strut")
    put(spring(f"Spring_front_{n}", axis_point(sb, st, 0.32), axis_point(sb, st, 0.93),
               0.062, 0.0065, 5.5, "Front_axle"),
        "Front_axle", S_FAM, "coil spring, diameter and number of coils estimated",
        "Broken spring end (often at the bottom by the seat): knocking, the car sits lower on one side. Sagged "
        "spring: less ground clearance, the damper hits the bump stop.")
    put(rod(f"Upper_mount_{n}", axis_point(sb, st, 0.96), axis_point(sb, st, 1.04), 0.070,
            "Front_axle", mats["rubber"]),
        "Front_axle", S_FAM, "strut top mount with bearing under the wing (strut tower)",
        "Worn top mount rubber or bearing: knocking at the top over bumps, clicking or creaking when turning the "
        "steering wheel at a standstill, the wheel does not return.")

    # knuckle, hub, steering arm, lower ball joint
    put(obox(f"Steering_knuckle_{n}", (-0.005, s * 0.6375, 0.29), (0.10, 0.075, 0.28), "Front_axle"),
        "Front_axle", S_FAM, "steering knuckle (swivel) as a cuboid; 2 bolts to the strut at the top (upper "
                                 "bolt eccentric - camber adjustment, possible)")
    put(rod(f"Hub_front_{n}", (0, s * 0.650, R), (0, s * 0.727, R), 0.035, "Front_axle"),
        "Front_axle", S_FAM, "hub with double-row bearing in the steering knuckle; driveshaft splines inside "
                                 "(the driveshaft belongs to the Powertrain group)",
        "Worn wheel bearing: hum rising with speed, changing in bends, wheel play when rocked top/bottom. Loose "
        "hub nut: knocking, destroys the bearing.")
    put(rod(f"Flange_hub_{n}", (0, s * 0.727, R), (0, s * 0.735, R), 0.058, "Front_axle"),
        "Front_axle", S_FAM, "hub flange, carries the brake disc and wheel")
    put(rod(f"Steering_arm_{n}", axis_point(sb, st, 0.06), (-0.150, s * 0.600, 0.43), 0.012,
            "Front_axle"),
        "Front_axle", S_FAM, "steering arm welded/bolted to the strut, pointing rearwards; on the 2108 family "
                                 "the arm is on the strut, not on the steering knuckle")
    put(ball(f"Ball_joint_{n}", (0.0, s * 0.635, 0.160), 0.024, "Front_axle"),
        "Front_axle", S_FAM, "lower ball joint connects the arm to the steering knuckle",
        "Worn-out ball joint: knocking from below, wheel play. If the joint breaks, the wheel folds out of the "
        "wheel arch – dangerous; check at every tyre change.")

    # lower control arm, inner bracket, longitudinal brace rod
    inner = (0.010, s * 0.410, 0.235)
    put(rod(f"Lower_arm_{n}", (0.0, s * 0.630, 0.160), inner, 0.020, "Front_axle"),
        "Front_axle", S_FAM, "lower transverse arm; inner bushing + longitudinal tie rod",
        "Worn inner bushing: knocking, the wheel 'wanders' under braking, unstable straight-line running, uneven "
        "tyre wear.")
    put(obox(f"Mount_arm_{n}", (0.010, s * 0.420, 0.252), (0.07, 0.05, 0.035),
             "Front_axle"),
        "Front_axle", S_FAM, "bracket for the inner arm mounting on the body longitudinal (2108-2112 has no "
                                 "subframe, possibly just a crossmember under the engine - estimate)")
    put(rod(f"Trailing_strut_{n}", (0.0, s * 0.540, 0.172), (0.420, s * 0.420, 0.245), 0.011,
            "Front_axle"),
        "Front_axle", S_FAM, "longitudinal tie rod (rastyazhka) - holds the arm fore-and-aft, runs forward to "
                                 "a bracket on the body",
        "Worn rubber bushes of the tie rod: knocking, steering wheel twitching under braking, the caster angle "
        "changes – the car pulls to one side. Caster is adjusted with shims on the tie rod. Tie rod bent after "
        "hitting a kerb.")
    put(obox(f"Mount_strut_{n}", (0.440, s * 0.420, 0.252), (0.07, 0.06, 0.035),
             "Front_axle"),
        "Front_axle", S_FAM, "tie rod and anti-roll bar bracket on the body, position estimated")

    # anti-roll bar link
    put(rod(f"Link_rod_anti_roll_bar_{n}", (0.050, s * 0.480, 0.245), (0.050, s * 0.480, 0.172),
            0.008, "Front_axle"),
        "Front_axle", S_FAM, "anti-roll bar link to the arm; whether it is a link or a direct rubber mounting "
                                 "on the arm - possible",
        "Worn-out rubbers / joints of the anti-roll bar link: light knocking over small bumps at low speed – the "
        "most common 'front-end knock'.")

    # --- steering: tie rod and its outer ball joint --------------------------------
    outer = (-0.150, s * 0.600, 0.430)
    put(rod(f"Tie_rod_{n}", (RACK_X + 0.035, s * 0.030, RACK_Z), axis_point((RACK_X + 0.035, s * 0.030, RACK_Z),
            outer, 0.88), 0.009, "Steering"),
        "Steering", S_FAM, "steering with tie rods attached at the middle of the rack (typical of 2108-2112), inner "
                         "end bolted through a bushing",
        "Worn inner bushing or loose tie rod bolt at the middle of the rack: knocking, steering wheel play "
        "(possible).")
    put(rod(f"Rod_end_{n}", axis_point((RACK_X + 0.035, s * 0.030, RACK_Z), outer, 0.88), outer, 0.012,
            "Steering"),
        "Steering", S_FAM, "outer tie rod ball joint with nut for toe adjustment",
        "Worn-out tie rod end ball joint: knocking, steering wheel play, the car 'wanders'; toe must be reset "
        "after replacement. A torn joint boot speeds up wear.")
    put(ball(f"Ball_joint_rod_{n}", outer, 0.016, "Steering"), "Steering", S_FAM,
        "ball joint in the strut steering arm")

    # --- front brakes ----------------------------------------------------------------
    put(lathe(f"Brake_disc_{n}", [(0.0295, HUB_F), (0.068, HUB_F), (0.068, 0.700),
                                       (0.1195, 0.700), (0.1195, 0.680), (0.062, 0.680),
                                       (0.062, HUB_F - 0.005), (0.0295, HUB_F - 0.005)],
              0.0, R, s, "Brakes"),
        "Brakes", S_BRAKE, "ventilated disc 239 mm, thickness 20 mm (internal ventilation not modelled)",
        "Disc below minimum thickness or with run-out: judder in the steering wheel and pedal under braking; "
        "rusty edge after standing. Always replace in pairs.")
    th = math.radians(150)   # caliper behind the axle, slightly up (position: estimate)
    rad = 0.100
    pos = (rad * math.cos(th), s * 0.692, R + rad * math.sin(th))
    rot = (0, -(th + math.pi / 2), 0)
    put(obox(f"Caliper_{n}", pos, (0.100, 0.072, 0.055), "Brakes", rot=rot),
        "Brakes", S_BRAKE, "single-piston floating caliper; position behind the axle (possible)",
        "Seized piston or guide pins of the floating caliper: the brake under-applies or does not release, the "
        "wheel gets hot, the car pulls to one side, unevenly worn pads.")
    put(obox(f"Bracket_caliper_{n}", (rad * math.cos(th), s * 0.650, R + rad * math.sin(th)),
             (0.140, 0.012, 0.040), "Brakes", rot=rot),
        "Brakes", S_BRAKE, "caliper carrier bolted to the steering knuckle, carries the guide pins")
    for side_y, lbl in ((0.675, "inner"), (0.705, "outer")):
        pp = (0.105 * math.cos(th), s * side_y, R + 0.105 * math.sin(th))
        put(obox(f"Brake_pad_{lbl}_{n}", pp, (0.085, 0.010, 0.040), "Brakes", mats["rubber"], rot=rot),
            "Brakes", S_BRAKE, "brake pad",
            "Worn pads: squealing, metal-on-metal grinding, longer braking distance, brake fluid level drops. "
            "Replace on both wheels of the axle.")
    hose_top = (-0.080, s * 0.600, 0.460)
    put(tube(f"Brake_hose_{n}", [hose_top, (-0.110, s * 0.640, 0.400), (pos[0], s * 0.655, pos[2])],
             0.005, "Brakes", mats["rubber"]),
        "Brakes", S_FAM, "flexible brake hose from the bracket on the strut to the caliper",
        "Cracked or internally swollen hose: spongy pedal, fluid leak, caliper does not release (wheel gets hot).")

# anti-roll bar and its body cushions (one piece across)
put(tube("Anti_roll_bar", [(0.050, 0.480, 0.245), (0.300, 0.450, 0.250), (0.440, 0.330, 0.250),
                          (0.460, 0.0, 0.250), (0.440, -0.330, 0.250), (0.300, -0.450, 0.250),
                          (0.050, -0.480, 0.245)], 0.009, "Front_axle"),
    "Front_axle", S_FAM, "torsion anti-roll bar ahead of the engine below the radiator; route estimated")
for s, sn in SIDES:
    put(obox(f"Bush_anti_roll_bar_{sn}", (0.455, s * 0.250, 0.255), (0.04, 0.04, 0.035),
             "Front_axle", mats["rubber"]),
        "Front_axle", S_FAM, "rubber bush and clamp of the anti-roll bar on the body",
        "Chafed rubber bushes: creaking and dull knocking over bumps.")

# --- steering rack, pinion, intermediate shaft ---------------------------------------
put(rod("Rack_steering", (RACK_X, -0.300, RACK_Z), (RACK_X, 0.360, RACK_Z), 0.027, "Steering"),
    "Steering", S_FAM, "rack housing on clips on the engine bay wall, without power assistance",
    "Play in the rack (worn bush, loosened preload plunger): knocking felt through the steering wheel over bumps "
    "– the plunger can be tightened. Heavy steering: under-inflated tyres, seized strut joint or top bearing.")
put(rod("Boot_seal_rack", (RACK_X + 0.025, -0.150, RACK_Z), (RACK_X + 0.025, 0.150, RACK_Z), 0.034,
        "Steering", mats["rubber"]),
    "Steering", S_FAM, "protective bellows over the slot through which the tie rod carrier comes out",
    "Torn bellows: water and sand in the rack, corrosion, play and knocking.")
put(obox("Carrier_rods", (RACK_X + 0.040, 0.0, RACK_Z), (0.040, 0.080, 0.040), "Steering"),
    "Steering", S_FAM, "plate on the rack to which both tie rods are bolted")
for yb in (-0.250, 0.280):
    put(obox(f"Clip_rack_{'L' if yb > 0 else 'R'}", (RACK_X - 0.020, yb, RACK_Z),
             (0.050, 0.040, 0.075), "Steering", mats["rubber"]),
        "Steering", S_FAM, "clamp with rubber pad on the engine bay wall",
        "Worn rack mounting rubbers: knocking, the rack shifts when steering.")
pin_bot = (RACK_X, 0.330, RACK_Z - 0.030)
pin_top = (RACK_X - 0.050, 0.335, RACK_Z + 0.060)
put(rod("Pinion_steering", pin_bot, pin_top, 0.030, "Steering"),
    "Steering", S_FAM, "pinion housing at the left (driver's) end of the rack")
shaft_top = (-0.520, 0.370, 0.640)
put(rod("Intermediate_shaft_steering", pin_top, shaft_top, 0.011, "Steering"),
    "Steering", S_FAM, "intermediate shaft with universal joints; ends at the cabin wall, column and steering wheel "
                     "belong to the body/interior group",
    "Play in the universal joint: knocking and play in the steering wheel, tapping when steering at a standstill.")
for p, nm in ((pin_top, "lower"), (shaft_top, "upper")):
    put(ball(f"Universal_joint_steering_{nm}", p, 0.020, "Steering"), "Steering", S_FAM, "universal joint")


# =================================================================================
# REAR AXLE (twist beam) + REAR BRAKES, per side
# =================================================================================
PIVOT_X = -2.000
BEAM_X = -2.120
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
    arm_end = (RX, s * 0.585, R)
    put(rod(f"Arm_rear_{sn}", piv, arm_end, 0.028, "Rear_axle"),
        "Rear_axle", S_FAM, "trailing arm (part of the welded axle)",
        "Corrosion and cracks at the weld with the crossbeam or at the brackets (rare, old car).")
    put(obox(f"Flange_arm_{sn}", (RX, s * 0.598, R), (0.120, 0.014, 0.120), "Rear_axle"),
        "Rear_axle", S_FAM, "flange at the end of the arm - four bolts hold the stub axle and the brake "
                                "backplate")
    put(rod(f"Pin_hub_{n}", (RX, s * 0.600, R), (RX, s * 0.718, R), 0.016, "Rear_axle"),
        "Rear_axle", S_FAM, "stub axle; the bearing is pressed into the drum (2108-2112)",
        "Worn rear wheel bearing (in the drum): humming, wheel play. Loose nut: the wheel wobbles.")

    # damper with coaxial spring (2108 family: shock inside the spring)
    db = (RX + 0.050, s * 0.530, 0.250)
    dt = (RX + 0.020, s * 0.500, 0.720)
    put(obox(f"Bracket_damper_{sn}", (db[0], s * 0.555, db[2]), (0.050, 0.060, 0.040), "Rear_axle"),
        "Rear_axle", S_FAM, "damper eye on the arm")
    put(rod(f"Damper_rear_{sn}", db, axis_point(db, dt, 0.60), 0.022, "Rear_axle"),
        "Rear_axle", S_FAM, "damper body inside the spring",
        "Leaking damper: the rear bounces, knocking. If the damper works outside its stroke with a raised rear, "
        "it may knock against the end stop (possible).")
    put(rod(f"Piston_rod_rear_{sn}", axis_point(db, dt, 0.60), dt, 0.009, "Rear_axle"),
        "Rear_axle", S_FAM, "piston rod with bump stop and dust cover")
    put(rod(f"Cup_spring_rear_{sn}", axis_point(db, dt, 0.26), axis_point(db, dt, 0.28), 0.070,
            "Rear_axle"),
        "Rear_axle", S_FAM, "lower spring seat on the damper")
    put(spring(f"Spring_rear_{sn}", axis_point(db, dt, 0.28), axis_point(db, dt, 0.95), 0.056,
               0.0060, 5.0, "Rear_axle"),
        "Rear_axle", S_FAM, "coil spring around the damper; at original height",
        "Raising the rear: longer/stiffer springs, packers under the spring or spacers. This changes the headlamp "
        "aim (adjust), the rear brake regulator setting and the rear wheel geometry. Broken spring: knocking, the "
        "rear sits lower on one side.")
    put(rod(f"Upper_mount_rear_{sn}", axis_point(db, dt, 0.97), axis_point(db, dt, 1.05), 0.045,
            "Rear_axle", mats["rubber"]),
        "Rear_axle", S_FAM, "upper rubber mounting in the wheel arch",
        "Worn upper mounting rubber: knocking at the rear over bumps.")

    # --- rear drum brake -----------------------------------------------------------
    put(lathe(f"Brake_drum_{n}", [(0.030, HUB_R), (0.115, HUB_R), (0.115, 0.630),
                                     (0.107, 0.630), (0.107, HUB_R - 0.010), (0.030, HUB_R - 0.010)],
              RX, R, s, "Brakes"),
        "Brakes", S_BRAKE, "200 mm drum as a housing; wheel bearing inside, shoes listed separately",
        "Scored or oval drum: pedal pulsation, weak handbrake. A rusted-on drum is hard to remove (the handbrake "
        "and cables need to be slackened).")
    put(rod(f"Shield_brake_{n}", (RX, s * 0.618, R), (RX, s * 0.624, R), 0.118, "Brakes"),
        "Brakes", S_BRAKE, "brake backplate bolted together with the stub axle to the arm flange")
    put(rod(f"Brake_wheel_cylinder_{n}", (RX - 0.028, s * 0.648, R + 0.080), (RX + 0.028, s * 0.648, R + 0.080),
            0.011, "Brakes"),
        "Brakes", S_BRAKE, "wheel cylinder at the top of the backplate (two pistons)",
        "Stiff pistons or fluid leak: the wheel does not brake or under-brakes, inside of the drum and shoes wet "
        "and greasy (greasy linings must then be replaced).")
    for a0, a1, lbl in ((math.radians(15), math.radians(165), "front"),
                        (math.radians(195), math.radians(345), "rear")):
        # profile radius around the wheel centre; a0..a1 measured from +X toward +Z
        put(lathe(f"Brake_shoe_{lbl}_{n}", [(0.090, 0.636), (0.1065, 0.636), (0.1065, 0.674), (0.090, 0.674)],
                  RX, R, s, "Brakes", mats["rubber"], seg=48, a0=a0, a1=a1),
            "Brakes", S_BRAKE, "shoe with lining (simplified arc); handbrake lever on the rear shoe, self-adjuster "
                              "between the shoes - L2",
            "Worn or greasy linings, broken return springs, stuck self-adjuster: weak handbrake, long lever "
            "travel. After replacing the shoes, the handbrake lever on the shoe must be connected correctly and "
            "the cables readjusted (nut at the equaliser).")

put(obox("Rear_beam", (BEAM_X, 0.0, 0.285), (0.080, 1.130, 0.080), "Rear_axle",
         rot=(0, math.radians(45), 0)),
    "Rear_axle", S_FAM, "V-section crossbeam welded to the arms - semi-independent axle; it twists when one "
                            "side deflects",
    "Crack in the crossbeam at the weld (rare). Note: the L0 fuel tank (another group) intrudes into the "
    "crossbeam – the tank position is an estimate.")
put(obox("Mount_regulator_on_beam", (BEAM_X - 0.040, 0.300, 0.235), (0.030, 0.030, 0.040),
         "Rear_axle"),
    "Rear_axle", S_FAM, "bracket of the pressure regulator link on the crossbeam (position possible)")

# =================================================================================
# BRAKES: hydraulics, regulator, handbrake
# =================================================================================
BOOST_C = (-0.340, 0.420, 0.720)
put(flat_caps(c.cylinder("Brake_booster", BOOST_C, 0.110, 0.120, cols["Brakes"], mats["Brakes"],
                         axis="X", segments=48)),
    "Brakes", S_FAM, "vacuum brake booster on the cabin wall on the driver's side, diameter estimated",
    "Leaking diaphragm or vacuum hose: hard pedal, hissing at the pedal; the air drawn in can upset the engine "
    "idle (possibly related to stalling – the hose from the intake is worth checking).")
put(rod("Brake_master_cylinder", (-0.280, 0.420, 0.720), (-0.120, 0.420, 0.720), 0.022, "Brakes"),
    "Brakes", S_FAM, "tandem master cylinder - two diagonally split circuits (FL+RR, FR+RL)",
    "Worn seals: the pedal slowly sinks when held, fluid level drops with no visible leak (it flows into the "
    "booster).")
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
    "Brakes", S_FAM, "circuit 1: master cylinder -> left front caliper (via hose)")
put(tube("Brake_piping_FR", [(-0.160, 0.400, 0.700), (-0.280, 0.300, 0.620),
                                (-0.300, 0.000, 0.580), (-0.280, -0.400, 0.580),
                                (-0.120, -0.600, 0.520),
                                (-0.080, -0.600, 0.460)],
         LINE_R, "Brakes", mats["piping"]),
    "Brakes", S_FAM, "circuit 2: master cylinder -> right front caliper, across the engine bay wall")
for k, dy in ((1, 0.0), (2, 0.012)):
    put(tube(f"Brake_piping_rear_{k}", [(-0.180 - dy, 0.400, 0.700), (-0.250, 0.320 + dy, 0.450),
                                           (-0.230, 0.200 + dy, 0.250), (-0.450, 0.200 + dy, 0.175),
                                           (-1.400, 0.200 + dy, 0.175), (-1.900, 0.260 + dy, 0.185),
                                           (-2.250, 0.300 + dy, 0.290)],
             LINE_R, "Brakes", mats["piping"]),
        "Brakes", S_FAM, f"circuit {k}: from the master cylinder under the floor to the regulator; route estimated",
        "Corrosion of the steel pipes under the floor and at the rear axle: fluid leak, sinking pedal. Check at "
        "every roadworthiness test.")

REG = (-2.300, 0.320, 0.300)
put(obox("Regulator_pressure_rear_brake", REG, (0.060, 0.050, 0.070), "Brakes"),
    "Brakes", S_FAM, "rear brake pressure regulator on the body at the rear axle, operated by body height via a "
                    "spring lever and a link to the crossbeam; side (left) possible",
    "Rusted piston or regulator lever: rear wheels lock or barely brake. The regulator lets more pressure to the "
    "rear when the rear is loaded and lower. A raised rear acts like an empty car – the rear brakes may brake "
    "more weakly until the regulator is readjusted (by how much depends on how the rear was raised – possible).")
put(tube("Spring_lever_regulator", [(REG[0] + 0.020, 0.300, REG[2] - 0.030), (-2.230, 0.300, 0.260),
                                    (BEAM_X - 0.040, 0.300, 0.240)], 0.004, "Brakes"),
    "Brakes", S_FAM, "spring lever and link from the regulator to the bracket on the crossbeam",
    "Bent or rusted lever, missing link: the regulator does not react to load.")
for s, sn in SIDES:
    put(tube(f"Brake_piping_rear_{sn}", [(REG[0], 0.320, REG[2] - 0.010), (-2.320, s * 0.500, 0.330),
                                            (-2.420, s * 0.600, 0.380), (RX, s * 0.640, R + 0.080)],
             LINE_R, "Brakes", mats["piping"]),
        "Brakes", S_FAM, "from the regulator to the rear wheel cylinder (including the hose at the arm, "
                        "simplified)")

# handbrake: the lever itself belongs to Interior (Body_L1.py, pivot at X -1.20 on the
# tunnel); here only the rod from its pivot down through the tunnel floor, the equaliser
# under the floor beside the exhaust, and the two cables to the drums.
LEV = (-1.200, 0.0, 0.360)
put(tube("Link_handbrake", [LEV, (-1.200, -0.060, 0.300), (-1.220, -0.065, 0.178),
                               (-1.720, -0.065, 0.178)], 0.005, "Brakes", mats["cable"], smooth=False),
    "Brakes", S_FAM, "rod from the lever pivot (the lever belongs to Interior) through the tunnel floor down and "
                    "back to the equaliser under the floor (on the 2108-2112, judging by the parts, it is a rod "
                    "rather than a cable - possible)",
    "Rusted or bent rod, torn-off eye at the lever: the lever goes up without resistance and does not brake.")
EQ = (-1.750, -0.065, 0.178)
put(obox("Equaliser_handbrake", EQ, (0.030, 0.080, 0.020), "Brakes"),
    "Brakes", S_FAM, "equaliser with adjusting nut under the floor - this is where the cables are adjusted",
    "Rusted adjusting nut and thread – the handbrake cannot be adjusted. After replacing shoes or drums, the "
    "handbrake must be adjusted right here.")
for s, sn in SIDES:
    put(tube(f"Cable_handbrake_{sn}", [(EQ[0] - 0.015, EQ[1] + s * 0.035, EQ[2]), (-1.900, s * 0.250, 0.185),
                                        (-2.050, s * 0.470, 0.215), (-2.300, s * 0.580, 0.235),
                                        (RX + 0.060, s * 0.622, R - 0.075)], 0.004, "Brakes",
             mats["cable"]),
        "Brakes", S_FAM, "rear Bowden cable from the equaliser along the arm to the drum backplate",
        "Rusted cable in its sheath (typical of older cars, mainly at the arm and in the backplate): the "
        "handbrake does not hold, or the wheel stays dragging after release. Stretched cable: long lever travel. "
        "Broken end in the backplate.")

# =================================================================================
for o in list(bpy.data.objects):
    if o.name.startswith("_"):
        bpy.data.objects.remove(o)
c.save(os.path.join(ROOT, "parts", "Chassis_L1.blend"))
counts = {n: len(cols[n].objects) for n in GROUP}
print("Chassis L1 OK", counts, "total", sum(counts.values()))
untagged = [o.name for o in bpy.data.objects if o.type in ("MESH", "CURVE") and "system" not in o]
print("UNTAGGED", untagged)
c.preview(os.path.join(ROOT, "renders", "Chassis_L1.png"))
c.preview(os.path.join(ROOT, "renders", "Chassis_L1_underside.png"), view=(0.6, -1.0, -0.6))

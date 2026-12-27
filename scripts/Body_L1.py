"""Level 1: body, glass, lighting and interior of the VAZ 2112, split into main parts.

Systems built here: Body, Glass, Lighting, Interior (collection names from
common.SYSTEMS). Every other system stays with its own group's file.

Run:  blender -b --factory-startup --python scripts/Body_L1.py
Out:  parts/Body_L1.blend, renders/Body_L1*.png

Side profile and all positions are estimates from the overall dimensions in
common.py and the familiar 2112 shape; no drawing was used yet (STATUS.md Sources,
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
SRC = "L1 estimate from the 2112 dimensions (common.py) and the 2112 shape, without a drawing"
SIDES = ((1, "L"), (-1, "R"))   # L = +Y (driver's side), R = -Y

c.reset_scene()
GROUP = ("Body", "Glass", "Lighting", "Interior")
cols = {n: c.collection(n) for n in GROUP}
mats = {n: c.material(n) for n in GROUP}

FX = c.FRONT_OVERHANG                       # 0.82  front end
RX = -(c.WHEELBASE + c.REAR_OVERHANG)       # -3.35 rear end
REAR_AXLE = -c.WHEELBASE
ARCH_R = c.WHEEL_RADIUS + 0.05              # wheel arch: wheel + 5 cm clearance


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


def make(name, bm, system, note="", faults=None, source=SRC):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = c.mesh_from_bmesh(name, bm, cols[system], mats[system])
    c.tag(obj, system, 1, source, note)
    if faults:
        obj["faults"] = faults
    return obj


def part(name, system, builder, note="", faults=None, source=SRC):
    bm = bmesh.new()
    builder(bm)
    return make(name, bm, system, note, faults, source)


def cut_arch(obj, x):
    cutter = c.cylinder("_wheel_arch", (x, 0, c.WHEEL_RADIUS), ARCH_R, c.WIDTH + 0.4,
                        cols["Body"], axis="Y", segments=48)
    mod = obj.modifiers.new("Wheel_arch", "BOOLEAN")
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


def tilted_box(name, system, center, size, tilt_deg, note="", faults=None, bevel=0.0):
    """Box rotated about Y around its centre; negative tilt leans the top backwards (-X)."""
    obj = c.box(name, (0, 0, 0), size, cols[system], mats[system], bevel=bevel)
    obj.location = center
    obj.rotation_euler = (0, math.radians(tilt_deg), 0)
    c.tag(obj, system, 1, SRC, note)
    if faults:
        obj["faults"] = faults
    return obj


# =============================================================================
# BODY
# =============================================================================
# Side-view key points (x, z), all estimates:
#   bonnet 0.74/0.70 -> cowl -0.48/0.925, windscreen -0.52/0.94 -> -1.27/1.385,
#   roof peak 1.435 at x=-2.0, roof end -2.68/1.40, hatch glass to -3.18/1.03,
#   tailgate lower panel down to 0.58, beltline 0.96..1.00, sills 0.19..0.33.

# --- Floor, tunnel, firewall, front side members ----------------------------
STEP_X = -1.74      # step (heel kick) behind the front seats; behind it the raised floor over the tank
TUN_HW = 0.155      # inner half-width of the tunnel
TUN_TOP = 0.38      # inner height of the tunnel roof


def fw_x(z):
    """X of the sloped firewall at height z: -0.40 at the floor, -0.56 under the windscreen."""
    return -0.40 - 0.16 * (z - 0.21) / 0.69


part("Floor_front", "Body",
     lambda bm: [add_box(bm, ((-0.40 + STEP_X) / 2, s * (TUN_HW + 0.78) / 2, 0.205),
                         (-0.40 - STEP_X, 0.78 - TUN_HW, 0.03)) for s in (1, -1)],
     f"floor from the foot of the bulkhead (X=-0.40) to the step (X={STEP_X}); cut-out for the tunnel in the "
     "middle",
     "Rust under the carpets (water gets in through the doors or windscreen), rusted-through floor near the "
     "sills; wet carpet = look for a leak.")
part("Floor_rear_and_boot", "Body",
     lambda bm: (add_box(bm, ((STEP_X - 2.15) / 2, 0, 0.455), (STEP_X + 2.15, 1.56, 0.03)),
                 # narrower between the wheel arches, narrower still at the spring turrets (the spring passes into the turret)
                 add_box(bm, (-2.255, 0, 0.455), (0.21, 1.14, 0.03)),
                 add_box(bm, (-2.46, 0, 0.455), (0.20, 0.86, 0.03)),
                 add_box(bm, (-2.705, 0, 0.455), (0.29, 1.14, 0.03)),
                 add_box(bm, (-3.065, 0, 0.455), (0.43, 1.56, 0.03)),
                 # step: two parts beside the exhaust cut-out, clearance below them for the handbrake cables
                 *[add_box(bm, (STEP_X - 0.0075, s * (TUN_HW + 0.78) / 2, 0.355),
                           (0.015, 0.78 - TUN_HW, 0.23)) for s in (1, -1)],
                 add_box(bm, (STEP_X - 0.0075, 0, (TUN_TOP + 0.47) / 2), (0.015, 2 * TUN_HW, 0.47 - TUN_TOP))),
     f"raised floor (underside Z=0.44) over the tank and boot; step behind the front seats X={STEP_X} with a "
     "cut-out for the exhaust; narrower between the wheel arches; spare wheel well missing; opening for the "
     "filler neck",
     "Water in the spare wheel well (leaking tailgate or rear lights), rust around the tank.")


def tunnel(bm):
    for s in (1, -1):    # side walls
        add_box(bm, ((-0.40 + STEP_X) / 2, s * (TUN_HW + 0.0075), (0.19 + TUN_TOP) / 2),
                (-0.40 - STEP_X, 0.015, TUN_TOP - 0.19))
    add_box(bm, ((-0.40 + STEP_X) / 2, 0, TUN_TOP + 0.0075), (-0.40 - STEP_X, 2 * TUN_HW + 0.03, 0.015))


part("Tunnel", "Body", tunnel,
     "centre tunnel: inverted U open at the bottom, inside Y +-0.155, roof Z 0.38; inside are the exhaust, gear "
     "linkage rod and handbrake rod",
     "Rust and burn damage above the catalytic converter / near the exhaust hangers; a loose heat shield rattles.")
part("Wall_engine_bay", "Body",
     lambda bm: add_plate(bm, ((fw_x(0.21), 0.74, 0.21), (fw_x(0.21), TUN_HW + 0.015, 0.21),
                               (fw_x(TUN_TOP + 0.015), TUN_HW + 0.015, TUN_TOP + 0.015),
                               (fw_x(TUN_TOP + 0.015), -TUN_HW - 0.015, TUN_TOP + 0.015),
                               (fw_x(0.21), -TUN_HW - 0.015, 0.21), (fw_x(0.21), -0.74, 0.21),
                               (fw_x(0.90), -0.74, 0.90), (fw_x(0.90), 0.74, 0.90)), 0.02),
     "engine/cabin bulkhead sloped X -0.40 (bottom) .. -0.56 (top), cut out at the bottom for the tunnel "
     "(catalytic converter under it); in front of it the steering rack and brake booster from Chassis_L1, behind "
     "it the pedals",
     "Leaking grommets (wiring, clutch cable) – water and engine noise in the cabin.")
SPAR_NOTE = ("front longitudinal member (estimate): at the edge of the engine bay Y 0.45..0.55, interrupted above "
             "the driveshaft axis; the front part carries the left engine bushing and the strut bracket, the rear "
             "part drops under the floor")
for s, sd in SIDES:
    part(f"Side_member_front_{sd}", "Body",
         lambda bm, s=s: (add_box(bm, (0.39, s * 0.50, 0.33), (0.58, 0.10, 0.10)),
                          add_prism(bm, [(-0.08, 0.38), (-0.40, 0.27), (-0.85, 0.25), (-0.85, 0.19),
                                         (-0.40, 0.19), (-0.08, 0.28)], *sorted((s * 0.45, s * 0.55)))),
         SPAR_NOTE,
         "Rust and deformation after an impact; cracks at the engine and suspension arm mountings.")
    part(f"Sill_{sd}", "Body",
         lambda bm, s=s: add_box(bm, (-1.26, s * 0.80, 0.26), (1.72, 0.08, 0.14)),
         "sill between the wheel arches",
         "The most common rust on the 2112: sills rust from inside, holes near the jacking points; check from "
         "below.")

for s, sd in SIDES:
    part(f"Wheel_arch_rear_inner_{sd}", "Body",
         lambda bm, s=s: (add_box(bm, (-2.255, s * 0.58, 0.555), (0.21, 0.02, 0.23)),
                          add_box(bm, (-2.705, s * 0.58, 0.555), (0.29, 0.02, 0.23)),
                          add_box(bm, (-2.50, s * 0.69, 0.655), (0.70, 0.24, 0.03)),
                          # hollow turret above the spring and damper: two end faces, inner wall, roof
                          *[add_box(bm, (x, s * 0.515, 0.6), (0.01, 0.17, 0.32)) for x in (-2.355, -2.565)],
                          add_box(bm, (-2.46, s * 0.425, 0.6), (0.22, 0.01, 0.32)),
                          add_box(bm, (-2.46, s * 0.515, 0.7555), (0.22, 0.18, 0.015))),
         "inner rear wheel arch as a wall + roof above the wheel + hollow turret for the spring and damper (upper "
         "mounting Z=0.75 per Chassis_L1); the wall ends above the floor, the arm and tubes are below it",
         "Rust at the joint of the inner and outer arch; water leaks into the boot.")

# --- Roof and upper side frames (A, B, C, D pillars + roof rail) -------------
roof = [(-1.27, 1.385), (-1.60, 1.42), (-2.00, 1.435), (-2.40, 1.425), (-2.68, 1.40)]
part("Roof", "Body",
     lambda bm: add_prism(bm, roof + [(x, z - 0.02) for x, z in reversed(roof)], -0.62, 0.62),
     "roof with a gentle longitudinal curve, without transverse curvature")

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
    part(f"Frame_side_{sd}", "Body", side_frame,
         "A, B, C, D pillars and drip rail as flat strips; inward lean (tumblehome)",
         "Rust at the foot of the A-pillar and under the drip rail; a leaking drip rail = water on the "
         "headlining.")

# --- Front wings (with arch) and rear quarter panels (with arch) -------------
for s, sd in SIDES:
    wing_pts = [(0.72, 0.52), (0.74, 0.69), (-0.48, 0.92), (-0.51, 0.92), (-0.51, 0.33), (0.45, 0.33), (0.45, 0.52)]

    def wing(bm, s=s, wing_pts=wing_pts):
        y0, y1 = sorted((s * 0.80, s * 0.84))
        add_prism(bm, wing_pts, y0, y1)
        # upper wing flange between the bonnet and the side
        add_plate(bm, ((0.74, s * 0.73, 0.69), (0.74, s * 0.82, 0.69),
                       (-0.48, s * 0.82, 0.915), (-0.48, s * 0.75, 0.915)), 0.012, (0, 0, 1))
    w = part(f"Wing_front_{sd}", "Body", wing,
             "front wing, bolted on; wheel arch cut-out around X=0",
             "Rust at the arch edge and at the lower end behind the wheel (collects water and salt).")
    cut_arch(w, 0.0)

    quarter = [(-2.12, 0.30), (-3.30, 0.30), (-3.32, 0.96), (-3.08, 1.00),
               (-2.37, 0.99), (-2.35, 0.74), (-2.14, 0.62)]
    q = part(f"Side_panel_rear_{sd}", "Body",
             lambda bm, s=s, quarter=quarter: add_prism(bm, quarter, *sorted((s * 0.79, s * 0.84))),
             "rear side panel (welded) behind the rear doors; wheel arch cut-out around X=-2.492",
             "Rust of the rear arch and at the sill joint; water gets into the boot through the holes.")
    cut_arch(q, REAR_AXLE)

# --- Fuel filler (right rear, side P): neck route from Powertrain_L1 Filler_neck ---
FILLER_ROUTE = [(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446),
                (-2.065, -0.696, 0.482), (-2.125, -0.73, 0.525), (-2.191, -0.752, 0.57),
                (-2.263, -0.77, 0.611), (-2.341, -0.783, 0.648), (-2.425, -0.79, 0.68),
                (-2.517, -0.794, 0.709), (-2.619, -0.797, 0.738), (-2.73, -0.799, 0.764),
                (-2.85, -0.80, 0.79), (-2.88, -0.80, 0.795)]   # centreline of the smoothed tube from Powertrain_L1, sampled


def cut_with(obj, builder):
    bm = bmesh.new()
    builder(bm)
    me = bpy.data.meshes.new("_rust")
    bm.to_mesh(me)
    bm.free()
    cutter = bpy.data.objects.new("_rust", me)
    cols["Body"].objects.link(cutter)
    mod = obj.modifiers.new("Hole", "BOOLEAN")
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


for target in ("Floor_rear_and_boot", "Wheel_arch_rear_inner_R", "Side_panel_rear_R"):
    cut_with(bpy.data.objects[target], lambda bm: add_sweep(bm, FILLER_ROUTE, 0.05))
cut_with(bpy.data.objects["Side_panel_rear_R"],
         lambda bm: add_box(bm, (-2.86, -0.815, 0.79), (0.12, 0.10, 0.12)))
bpy.data.objects["Wheel_arch_rear_inner_R"]["note"] += "; opening for the filler neck"
bpy.data.objects["Side_panel_rear_R"]["note"] += "; opening for the fuel flap around X=-2.86, Z=0.79"
part("Flap_tank", "Body",
     lambda bm: add_box(bm, (-2.86, -0.846, 0.79), (0.11, 0.006, 0.11)),
     "fuel filler flap on the right rear above the cap (Powertrain_L1 Cap_tank)",
     "Seized lock or broken flap release cable; rust under the flap and in the filler neck recess.")

# --- Doors: lower panel + window frame (2112 has framed doors) ---------------
DOOR_GLASS = {
    "front": [(-0.63, 0.97), (-1.52, 0.97), (-1.52, 1.36), (-1.28, 1.36)],
    "rear": [(-1.61, 0.97), (-2.30, 0.98), (-2.30, 1.38), (-1.61, 1.38)],
}
DOOR_PANEL = {
    "front": [(-0.52, 0.33), (-1.555, 0.33), (-1.555, 0.97), (-0.56, 0.95)],
    "rear": [(-1.58, 0.33), (-2.08, 0.33), (-2.12, 0.62), (-2.33, 0.74), (-2.35, 0.98), (-1.58, 0.97)],
}
DOOR_FRAME = {   # (x, z) polyline of the frame above the beltline
    "front": [(-0.58, 0.95), (-1.26, 1.39), (-1.54, 1.39), (-1.54, 0.97)],
    "rear": [(-1.59, 0.97), (-1.59, 1.40), (-2.33, 1.40), (-2.33, 0.98)],
}
DOOR_FAULTS = {
    "front": "Door seal lets water into the cabin (wet carpet), loose hinges – doors sag, lock/handle rods, "
              "window winder sticks (cable mechanism), rust on the bottom edge of the door.",
    "rear": "Door seal lets water in, rust on the bottom edge, lock and child lock stick, window winding.",
}
for which in ("front", "rear"):
    for s, sd in SIDES:
        def door(bm, s=s, which=which):
            add_prism(bm, DOOR_PANEL[which], *sorted((s * 0.79, s * 0.84)))
            fr = DOOR_FRAME[which]
            for (x0, z0), (x1, z1) in zip(fr, fr[1:]):
                add_bar(bm, (x0, s * (hw(z0) + 0.01), z0), (x1, s * (hw(z1) + 0.01), z1),
                        0.03, 0.025, (0, s, 0))
        part(f"Door_{which}_{sd}", "Body", door,
             f"{which} door: outer panel below the window line + window frame", DOOR_FAULTS[which])

# --- Bonnet, grille, tailgate ------------------------------------------------
part("Bonnet", "Body",
     lambda bm: add_plate(bm, ((0.74, 0.72, 0.70), (0.74, -0.72, 0.70),
                               (-0.48, -0.76, 0.925), (-0.48, 0.76, 0.925)), 0.025),
     "bonnet as a sloped plate, long and low",
     "Broken bonnet release cable (cannot be opened), rust on the front edge from stone chips.")
part("Grille_radiator", "Body",
     lambda bm: add_box(bm, (0.755, 0, 0.635), (0.03, 0.56, 0.08)),
     "narrow grille between the headlamps")

REAR_GLASS_N = Vector((-0.34, 0, 0.48)).normalized()   # rear window normal (outwards, up-rearwards)


def tailgate(bm):
    lower = [(-3.29, 0.58), (-3.345, 0.58), (-3.335, 0.96), (-3.21, 1.03), (-3.18, 1.00), (-3.29, 0.94)]
    add_prism(bm, lower, -0.52, 0.52)
    add_bar(bm, (-2.67, -0.60, 1.415), (-2.67, 0.60, 1.415), 0.05, 0.025, REAR_GLASS_N)
    for s in (1, -1):
        add_bar(bm, (-2.67, s * 0.60, 1.415), (-3.20, s * 0.71, 1.03), 0.05, 0.025, REAR_GLASS_N)


part("Door_fifth", "Body", tailgate,
     "tailgate (lifting): lower panel between the rear lights + rear window frame",
     "Broken wires in the harness at the tailgate hinges (number plate light out, rear window heater not working, "
     "rear wiper not working), weak gas struts (tailgate does not stay up), lock, rust under the glass seal.")
part("Rear_panel", "Body",
     lambda bm: (add_box(bm, (-3.285, 0, 0.44), (0.03, 1.66, 0.28)),
                 *[add_box(bm, (-3.285, s * 0.68, 0.65), (0.03, 0.32, 0.14)) for s in (1, -1)]),
     "rear panel below the tailgate and below the lights")

# --- Bumpers and mirrors -----------------------------------------------------
fb = part("Bumper_front", "Body",
          lambda bm: (add_box(bm, (0.75, 0, 0.36), (0.14, 1.62, 0.30)),
                      *[add_box(bm, (0.55, s * 0.80, 0.37), (0.22, 0.05, 0.26)) for s in (1, -1)]),
          "plastic bumper wrapping round to the sides, x 0.68..0.82 (radiator just behind it)",
          "Cracked mountings, torn-off lower spoiler (low ground clearance).")
bevelled(fb, 0.03)
rb = part("Bumper_rear", "Body",
          lambda bm: (add_box(bm, (-3.26, 0, 0.38), (0.18, 1.62, 0.32)),
                      *[add_box(bm, (-3.08, s * 0.80, 0.39), (0.22, 0.05, 0.26)) for s in (1, -1)]),
          "plastic bumper, x -3.35..-3.17",
          "Cracked mountings; mud collects behind the bumper and the rear end panel rusts.")
bevelled(rb, 0.03)
for s, sd in SIDES:
    part(f"Mirror_{sd}", "Body",
         lambda bm, s=s: (add_box(bm, (-0.68, s * 0.92, 1.02), (0.07, 0.16, 0.10)),
                          add_box(bm, (-0.66, s * 0.835, 1.00), (0.05, 0.05, 0.03))),
         "door mirror on the front part of the door (outside the 1680 width)",
         "Loose adjustment mechanism (cable/lever from inside), cracked mirror glass.")

# =============================================================================
# GLASS
# =============================================================================
GT = 0.005


def glass(name, pts3d, note, faults=None):
    return part(name, "Glass", lambda bm: add_plate(bm, pts3d, GT), note, faults)


glass("Glass_windscreen",
      ((-0.52, 0.72, 0.945), (-0.52, -0.72, 0.945), (-1.27, -0.60, 1.39), (-1.27, 0.60, 1.39)),
      "bonded windscreen, rake approx. 30 deg from horizontal (estimate)",
      "A crack from a stone chip spreads; leaking bonding = water on the carpet by the feet and rust in the "
      "screen frame.")
glass("Glass_rear",
      ((-2.68, 0.58, 1.40), (-2.68, -0.58, 1.40), (-3.17, -0.69, 1.05), (-3.17, 0.69, 1.05)),
      "rear window in the tailgate, heated",
      "Heating does not work (broken filament or wire at the tailgate hinge).")
for which, pts in DOOR_GLASS.items():
    for s, sd in SIDES:
        glass(f"Glass_door_{which}_{sd}",
              [(x, s * hw(z), z) for x, z in pts],
              f"wind-down glass of the {which} door, rake follows the tumblehome",
              "Glass drags or drops – stretched cable / winder guides.")
for s, sd in SIDES:
    glass(f"Glass_side_rear_{sd}",
          [(x, s * hw(z), z) for x, z in ((-2.44, 0.99), (-3.00, 1.00), (-2.73, 1.36), (-2.44, 1.37))],
          "fixed side window behind the rear doors")

# =============================================================================
# LIGHTING
# =============================================================================
for s, sd in SIDES:
    part(f"Headlamp_{sd}", "Lighting",
         lambda bm, s=s: add_box(bm, (0.69, s * 0.52, 0.62), (0.12, 0.40, 0.12)),
         "headlamp unit (dipped + main beam), x 0.63..0.75",
         "Misted/yellowed lens, blown H4 bulb, corroded connector; beam too low – see the levelling adjuster.")
    part(f"Leveller_tilt_{sd}", "Lighting",
         lambda bm, s=s: (add_rod(bm, (0.63, s * 0.45, 0.63), (0.595, s * 0.45, 0.63), 0.025),
                          add_rod(bm, (0.63, s * 0.62, 0.60), (0.60, s * 0.62, 0.60), 0.008)),
         "levelling adjuster at the back of the headlamp (motor controlled by a thumbwheel on the dashboard) + "
         "adjusting screw; position estimated",
         "Headlamps aim too low: check (1) the adjuster thumbwheel on the dashboard at position 0; (2) a seized "
         "or faulty levelling motor – the reflector stays down; (3) the adjusting screws. A raised rear tilts the "
         "car nose down, so the lights aim lower – after modifying the chassis, have them aligned at a testing "
         "station.")
    part(f"Indicator_front_{sd}", "Lighting",
         lambda bm, s=s: add_box(bm, (0.68, s * 0.755, 0.62), (0.10, 0.07, 0.10)),
         "front indicator at the outer end of the headlamp (estimated placement)",
         "Blown bulb or corroded bulb holder – fast flashing of the indicator.")
    part(f"Side_repeater_indicator_{sd}", "Lighting",
         lambda bm, s=s: add_box(bm, (0.30, s * 0.845, 0.62), (0.06, 0.01, 0.025)),
         "side repeater on the wing")
    part(f"Light_rear_{sd}", "Lighting",
         lambda bm, s=s: add_box(bm, (-3.31, s * 0.67, 0.84), (0.06, 0.30, 0.24)),
         "rear light cluster (tail, brake, indicator, reversing/fog) at the corner of the body",
         "Water gets into the light unit and the boot (seal), burnt contacts on the board with the bulb holders.")
part("Licence_plate_light", "Lighting",
     lambda bm: add_box(bm, (-3.352, 0, 0.80), (0.02, 0.12, 0.025)),
     "number plate light on the tailgate above the plate",
     "Not lit: broken wire in the harness at the tailgate hinges or a corroded bulb holder.")
part("Switch_leveller", "Lighting",
     lambda bm: add_rod(bm, (-1.00, 0.62, 0.86), (-1.02, 0.62, 0.86), 0.015),
     "levelling adjuster thumbwheel on the dashboard, lower left of the steering wheel (estimated placement)",
     "Position 0 = unladen car; higher numbers tilt the lights down.")

# =============================================================================
# INTERIOR
# =============================================================================
SEAT_FAULTS = ("Cracked frame or stretched seat springs, seized fore-aft slide rails, broken backrest angle "
               "lever.")
for nm, y in (("driver", 0.37), ("passenger", -0.37)):
    c.tag(bevelled(c.box(f"Seat_{nm}_cushion", (-1.45, y, 0.47), (0.50, 0.48, 0.12),
                         cols["Interior"], mats["Interior"]), 0.03),
          "Interior", 1, SRC, "seat base on rails")
    bpy.data.objects[f"Seat_{nm}_cushion"]["faults"] = SEAT_FAULTS
    tilted_box(f"Seat_{nm}_backrest", "Interior", (-1.76, y, 0.82), (0.10, 0.48, 0.60), -18,
               "backrest tilted approx. 18 deg", bevel=0.03)
    tilted_box(f"Seat_{nm}_headrest", "Interior", (-1.88, y, 1.20), (0.08, 0.26, 0.17), -12,
               "head restraint", bevel=0.02)
    part(f"Seat_{nm}_rail", "Interior",
         lambda bm, y=y: [add_box(bm, (-1.43, y + d, 0.31), (0.56, 0.03, 0.17)) for d in (-0.18, 0.18)],
         "fore-aft slide rails with stands", SEAT_FAULTS)
c.tag(bevelled(c.box("Rear_bench_cushion", (-2.01, 0, 0.545), (0.48, 1.12, 0.14),
                     cols["Interior"], mats["Interior"]), 0.03),
      "Interior", 1, SRC, "rear seat on the raised floor over the tank, in front of the rear spring turrets; "
                          "almost no legroom (estimated dimensions)")
tilted_box("Rear_bench_backrest", "Interior", (-2.34, 0, 0.88), (0.10, 1.14, 0.56), -20,
           "folding backrest of the rear bench", "The folding backrest lock does not hold (rattles).", bevel=0.03)

part("Dashboard", "Interior",
     lambda bm: add_prism(bm, [(-0.50, 0.92), (-0.72, 1.00), (-1.00, 0.97), (-1.02, 0.86),
                               (-0.90, 0.76), (-0.62, 0.79), (-0.54, 0.85)], -0.72, 0.72),
     "dashboard as a profile across the full width; free space under it for the pedals and column",
     "Creaking and rattling mountings; below it the fuse box and connectors (moisture from the windscreen).")
part("Instrument_cluster", "Interior",
     lambda bm: (add_box(bm, (-0.95, 0.37, 0.92), (0.05, 0.30, 0.12)),
                 add_plate(bm, ((-0.84, 0.53, 1.00), (-0.84, 0.21, 1.00),
                                (-1.00, 0.21, 0.995), (-1.00, 0.53, 0.995)), 0.012, (0, 0, 1))),
     "instrument cluster (rev counter, speedometer, fuel, temperature) with an anti-glare hood",
     "Speedometer dead or jumping (speed sensor on the gearbox), dry solder joints on the cluster board, Check "
     "Engine light on – read the codes via OBD.")

# Steering: wheel -> upper column -> universal joint -> intermediate shaft -> pinion on the rack.
WHEEL = Vector((-1.02, 0.37, 0.93))
# Upper universal joint of the Steering group's intermediate shaft (Chassis_L1: Universal_joint_steering_upper);
# the shaft, pinion and rack below it belong to Steering.
JOINT = Vector((-0.52, 0.37, 0.64))
COL_DIR = (JOINT - WHEEL).normalized()
part("Steering_wheel", "Interior",
     lambda bm: (add_torus(bm, WHEEL, COL_DIR, 0.185, 0.014),
                 add_rod(bm, WHEEL - COL_DIR * 0.02, WHEEL + COL_DIR * 0.05, 0.05),
                 *[add_rod(bm, WHEEL, WHEEL + (COL_DIR.cross(Vector(v)).normalized() * 0.18), 0.01, 8)
                   for v in ((0, 0, 1), (0, 0, -1))]),
     "steering wheel diameter approx. 370 mm, perpendicular to the column")
part("Steering_column", "Interior",
     lambda bm: (add_rod(bm, WHEEL + COL_DIR * 0.05, JOINT, 0.028),
                 add_box(bm, WHEEL + COL_DIR * 0.14, (0.10, 0.12, 0.10))),
     "upper column in a tube with the switch shroud, angle approx. 35 deg; ends at the upper universal joint of "
     "the intermediate shaft (Steering, X=-0.52 Z=0.64)",
     "Play or knocking in the column and universal joint (knocks over bumps), faulty stalk switch under the "
     "steering wheel (indicators, wipers), worn steering lock.")

# Pedal box (left-hand drive: driver at +Y). Left to right as seen by the driver: clutch, brake, accelerator.
part("Pedal_block", "Interior",
     lambda bm: add_box(bm, (-0.58, 0.44, 0.74), (0.10, 0.34, 0.08)),
     "pedal bracket on the bulkhead behind the brake booster (Chassis_L1, Y=0.45)")
for nm, y, top, pad, fault in (
        ("Pedal_clutch", 0.58, (-0.60, 0.74), (-0.76, 0.38),
         "Worn plastic pivot bushes (pedal squeaks, has side play), stretched or broken clutch cable."),
        ("Pedal_brake", 0.45, (-0.60, 0.74), (-0.76, 0.38),
         "Brake light switch at the pedal (lights do not come on or stay on), squeaking pivot."),
        ("Pedal_accelerator", 0.27, (-0.58, 0.68), (-0.78, 0.30),
         "Stretched throttle cable, sticking; pedal does not return.")):
    part(nm, "Interior",
         lambda bm, y=y, top=top, pad=pad: (
             add_bar(bm, (top[0], y, top[1]), (pad[0], y, pad[1]), 0.02, 0.008, (0, 1, 0)),
             add_box(bm, (pad[0] - 0.01, y, pad[1] - 0.02), (0.02, 0.08 if "accelerator" not in nm else 0.06, 0.07))),
         "pendant pedal hanging from the pedal box", fault)

part("Lever_handbrake", "Interior",
     lambda bm: (add_box(bm, (-1.22, 0, 0.405), (0.10, 0.06, 0.03)),
                 add_rod(bm, (-1.20, 0, 0.41), (-1.50, 0, 0.52), 0.014),
                 add_rod(bm, (-1.40, 0, 0.485), (-1.52, 0, 0.528), 0.022)),
     "lever between the front seats on the tunnel, pivot at the front (X=-1.20 as Console_levers_hand in "
     "Brakes), grip at the rear top",
     "Stretched cables – lever travels too high (more than 4–5 clicks), worn ratchet, rusted cables at the rear "
     "drums; handbrake holds poorly on a hill.")
part("Gear_lever", "Interior",
     lambda bm: (add_rod(bm, (-0.865, 0, 0.33), (-1.02, 0, 0.64), 0.008),
                 add_rod(bm, (-1.01, 0, 0.62), (-1.04, 0, 0.68), 0.022),
                 add_rod(bm, (-0.875, 0, 0.39), (-0.90, 0, 0.45), 0.06)),
     "gear lever with knob and gaiter on the tunnel; base at X=-0.87, where the gear linkage rod from "
     "Clutch_Gearbox ends",
     "Play and imprecise shifting (worn linkage/rod bush), grating reverse, torn gaiter.")

# OBD: 16-pin socket under the dash to the right of the steering column, on a metal bracket.
part("OBD_bracket", "Interior",
     lambda bm: (add_box(bm, (-0.80, 0.17, 0.755), (0.06, 0.08, 0.004)),
                 add_box(bm, (-0.828, 0.17, 0.72), (0.004, 0.08, 0.07))),
     "sheet-metal angle bracket under the dashboard to the right of the column (position and size estimated)")
part("OBD_socket", "Interior",
     lambda bm: add_box(bm, (-0.842, 0.17, 0.715), (0.022, 0.045, 0.02)),
     "OBD diagnostic socket, 16 pins (J1962), on the 2112 communication via K-Line through the immobiliser",
     "Tester will not connect: blown fuse of the socket supply (pin 16), K-Line blocked by the immobiliser (APS), "
     "loose or corroded pins, missing ground (pins 4/5).")

# =============================================================================
c.save(os.path.join(ROOT, "parts", "Body_L1.blend"))
counts = {n: len(cols[n].objects) for n in GROUP}
print("Body_L1 OK", counts)
c.preview(os.path.join(ROOT, "renders", "Body_L1.png"))
c.preview(os.path.join(ROOT, "renders", "Body_L1_side.png"), view=(0.0, -1.0, 0.02))
c.preview(os.path.join(ROOT, "renders", "Body_L1_rear.png"), view=(-1.0, 1.1, 0.5))
c.preview(os.path.join(ROOT, "renders", "Body_L1_underside.png"), view=(0.35, -0.45, -1.0))
for n in ("Body", "Glass"):
    cols[n].hide_render = True
c.preview(os.path.join(ROOT, "renders", "Body_L1_interior.png"), view=(0.6, -0.8, 1.0))
c.preview(os.path.join(ROOT, "renders", "Body_L1_driver.png"), view=(-1.0, -0.15, 0.35))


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


closeup(os.path.join(ROOT, "renders", "Body_L1_pedals.png"), (-0.72, 0.30, 0.60), 1.5, (-0.25, -1.0, 0.05))

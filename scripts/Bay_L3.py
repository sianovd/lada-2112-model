"""Engine bay parts bolted to the BODY of the real car (VAZ-21122), level 3, matched to photos.

Add-on file: its objects replace same-named objects of the L2 files in assemble.py; others are
removed through Part.replaces(). Visible parts stand where the photos put them (measured with scripts/photo_cameras.py,
about 1 cm); bay_layout.py only gives what is hidden. Deviations are listed in status/Bay.md.

Run:  blender -b --factory-startup --python scripts/Bay_L3.py [-- check] [-- fast]
      check = print collisions, fast = only the main preview
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import bay_layout as L  # noqa: E402
import common as c  # noqa: E402
import kit as k  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
M = k.M
EST = "L3 estimate: hidden or barely visible in the photos, shape after the usual 2110 family design"
MIX = "L3 photos of the real car (shape, order, colours); hidden parts and exact dimensions estimated"
c.reset_scene()


# --- Local materials with procedural dust (object coordinates = car coordinates) ---------------
def dusty(name, rgba, metallic=0.0, rough=0.5, dust=(0.30, 0.25, 0.19, 1), amount=0.35, scale=18.0, bump=0.0):
    mat = k.add_material(name, rgba, metallic, rough)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc, nz = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = scale, 8
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = 0.42, 0.75
    ramp.color_ramp.elements[0].color = rgba
    ramp.color_ramp.elements[1].color = [a * (1 - amount) + b * amount for a, b in zip(rgba, dust)]
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nt.links.new(nz.outputs[0], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump:
        n2, bp = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeBump")
        n2.inputs["Scale"].default_value = 900
        bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = bump, 0.001
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        nt.links.new(n2.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


PAINT = dusty("bay_paint", (0.245, 0.258, 0.270, 1), 0.40, 0.46, (0.185, 0.155, 0.130, 1), 0.75, 7)
DIRTY = dusty("bay_paint_dirty", (0.175, 0.170, 0.165, 1), 0.25, 0.65, (0.120, 0.090, 0.070, 1), 0.85, 16)


def road_dust(mat, z0=0.82, z1=0.45, amount=0.80, col=(0.115, 0.092, 0.075, 1)):
    """Brown dust that grows towards the ground (world Z), broken up by noise."""
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    src = bsdf.inputs["Base Color"].links[0].from_socket
    ge, sx, mr, no, mu, mx = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeMapRange", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMixRGB"))
    nt.links.new(ge.outputs["Position"], sx.inputs[0])
    nt.links.new(sx.outputs[2], mr.inputs[0])
    mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = z1, z0, amount * 1.8, 0.0
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = 13.0, 6.0
    nt.links.new(ge.outputs["Position"], no.inputs["Vector"])
    mu.operation, mu.use_clamp = "MULTIPLY", True
    nt.links.new(mr.outputs[0], mu.inputs[0])
    nt.links.new(no.outputs[0], mu.inputs[1])
    nt.links.new(mu.outputs[0], mx.inputs[0])
    nt.links.new(src, mx.inputs[1])
    mx.inputs[2].default_value = col
    nt.links.new(mx.outputs[0], bsdf.inputs["Base Color"])


road_dust(PAINT)
AIRBOX = dusty("bay_airbox", (0.024, 0.024, 0.027, 1), 0, 0.5, (0.20, 0.18, 0.17, 1), 0.26, scale=9, bump=0.15)
BLACK = dusty("bay_black", (0.014, 0.014, 0.016, 1), 0, 0.5, amount=0.16, scale=20)
FELT = dusty("bay_felt", (0.010, 0.010, 0.012, 1), 0, 0.95, amount=0.035, scale=12, bump=0.6)
WHITE = dusty("bay_white", (0.415, 0.385, 0.330, 1), 0, 0.45, (0.33, 0.28, 0.215, 1), 0.40, 9)
AMBER = dusty("bay_amber", (0.30, 0.130, 0.055, 1), 0, 0.42, (0.13, 0.050, 0.022, 1), 0.7, 12)
GREEN = dusty("bay_green", (0.055, 0.115, 0.080, 1), 0, 0.38, (0.14, 0.16, 0.13, 1), 0.5, 22)
GREENISH = dusty("bay_greenish", (0.105, 0.135, 0.115, 1), 0, 0.45, (0.19, 0.19, 0.165, 1), 0.6, 22)
RUBBER = dusty("bay_rubber", (0.018, 0.018, 0.019, 1), 0, 0.65, amount=0.13, scale=13)
RUST = dusty("bay_rust", (0.090, 0.055, 0.042, 1), 0.15, 0.8, (0.055, 0.042, 0.035, 1), 0.85, 45)
RUSTCAST = dusty("bay_rustcast", (0.17, 0.115, 0.085, 1), 0.35, 0.7, (0.12, 0.052, 0.026, 1), 0.8, 70)
CANBLACK = dusty("bay_canister", (0.030, 0.029, 0.028, 1), 0, 0.5, (0.26, 0.23, 0.21, 1), 0.80, 9)
TAPEBOX = dusty("bay_box", (0.045, 0.042, 0.041, 1), 0, 0.6, (0.12, 0.105, 0.095, 1), 0.6, 20)
STRAP = dusty("bay_strap", (0.34, 0.30, 0.235, 1), 0, 0.7, (0.22, 0.18, 0.13, 1), 0.7, 40)
PADY = dusty("bay_pad", (0.34, 0.30, 0.215, 1), 0, 0.5, (0.25, 0.21, 0.14, 1), 0.5, 40)
LEAD = dusty("bay_lead", (0.20, 0.185, 0.17, 1), 0.3, 0.65, (0.26, 0.21, 0.15, 1), 0.8, 70)
BRASSO = dusty("bay_brass", (0.26, 0.18, 0.09, 1), 0.5, 0.55, (0.20, 0.16, 0.12, 1), 0.6, 60)
TAPE = dusty("bay_tape", (0.085, 0.075, 0.070, 1), 0, 0.8, (0.18, 0.15, 0.13, 1), 0.6, 40)
WHITEOLD = dusty("bay_white_old", (0.44, 0.41, 0.36, 1), 0, 0.55, (0.22, 0.19, 0.16, 1), 0.6, 30)
CANLID = dusty("bay_canlid", (0.150, 0.133, 0.123, 1), 0, 0.8, (0.075, 0.067, 0.063, 1), 0.7, 14)
LAMPGREY = dusty("bay_lampgrey", (0.52, 0.53, 0.53, 1), 0, 0.55, amount=0.4, scale=14)
BLUE = k.add_material("bay_blue", (0.05, 0.12, 0.60, 1), 0, 0.45)
RED = k.add_material("bay_red", (0.70, 0.02, 0.03, 1), 0, 0.45)
HOLE = k.add_material("bay_hole", (0.004, 0.004, 0.004, 1), 0, 1.0)
ZINC = k.add_material("bay_zinc", (0.50, 0.51, 0.50, 1), 0.8, 0.38)


# --- Shared shape functions --------------------------------------------------------------------
def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def rail_z(x):
    """Ridge of the upper rail; the clamshell bonnet of Body_L3 closes over it."""
    return 0.812 + 0.055 * ss(0.46, -0.02, x) + 0.012 * ss(-0.05, -0.40, x) - 0.024 * ss(0.43, 0.50, x)


WING_TOP = ((-0.40, 0.801), (-0.20, 0.791), (0.0, 0.781), (0.10, 0.775), (0.30, 0.764), (0.45, 0.760), (0.52, 0.758))      # inner flange of Wing_front_*, Body_L3


def gutter_z(x):                                   # lies on the flange of the outer wing
    for (a, za), (c_, zc) in zip(WING_TOP, WING_TOP[1:]):
        if x <= c_:
            break
    return za + (zc - za) * (x - a) / (c_ - a) + 0.0030


def rail_w(x):
    """Width of rail and gutter relative to the full 81 mm: both taper under the bonnet edge at the front."""
    return 1.0 - 0.73 * ss(0.20, 0.50, x)


def lamp_x(y):                                     # Body_L2 xf(): front of the headlamps
    return 0.70 - 0.30 * (abs(y) / 0.838) ** 2


def rr(cx, cy, w, h, z, p=5.0, n=40):
    """Rounded-rectangle section in the XY plane at height z (w along X, h along Y)."""
    return [Vector((cx + a, cy + b, z)) for a, b in k.superellipse(w, h, n, p)]


def msheet(P, f, nu, nv, mat, t=0.0015, skip=None, sharp=35):
    """Like Part.sheet, but quads whose centre satisfies skip(point) are left out (openings)."""
    bm = bmesh.new()
    g = [[bm.verts.new(f(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
    for i in range(nu):
        for j in range(nv):
            q = (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1])
            if skip and skip(sum((v.co for v in q), Vector()) / 4):
                continue
            if len({tuple(round(x, 6) for x in v.co) for v in q}) == 4:
                bm.faces.new(q)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    if t:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=t)
    P.add_bm(bm, mat, True, None, sharp)


def poly_at(pts, v):
    """Point on a polyline at parameter v (0..1), equal share per segment."""
    s = v * (len(pts) - 1)
    i = min(int(s), len(pts) - 2)
    return Vector(pts[i]).lerp(Vector(pts[i + 1]), s - i)


def tie(P, pos, axis, r, tail=(0, 0, 1), length=0.035):
    """Aged cable tie with its loose tail."""
    a = Vector(axis).normalized()
    P.lathe(Vector(pos) - a * 0.0024, a, [(r, 0), (r + 0.0014, 0), (r + 0.0014, 0.0048), (r, 0.0048)], STRAP, 20, True)
    t = Vector(tail)
    t = (t - a * t.dot(a)).normalized()
    s = a.cross(t)
    p = Vector(pos) + t * (r + 0.002)
    P.box(p, (0.007, 0.007, 0.006), STRAP, 0.001)
    q = [p, p + t * length * 0.5 + s * length * 0.15, p + t * length * 0.8 + s * length * 0.5]
    for u, w in zip(q, q[1:]):
        P.extrude([(-0.0006, -0.0022), (0.0006, -0.0022), (0.0006, 0.0022), (-0.0006, 0.0022)],
                  u, w - u, (w - u).length, STRAP, up=s)


# =================================================================================================
# BODY: inner wings, strut towers, front panel, bulkhead insulation, scuttle
# =================================================================================================
TX, TY = -0.010, 0.5485                            # strut axis at the top mount (Chassis_L2)
RAIL_Y = 0.690                                     # inner face of the upper rail
T_FRONT, T_REAR, T_IN, T_OUT = 0.141, 0.113, 0.103, RAIL_Y - TY
STUDS = ((-0.064, 0.510), (0.054, 0.512), (-0.024, 0.623))        # measured on both towers: two inside, one outside


def shelf_z(x):
    """Top of the inner wheel housing (5 cm.. above the tyre), clamped at the front/rear."""
    return max(0.50, 0.2915 + math.sqrt(max(0.0, 0.385 ** 2 - x * x)))


def wall_y(x, s):
    # clear of the tyre at 36 degrees of lock; left: recess for the battery; right: wide shelf with the canister
    front = 0.478 + (0.128 if s > 0 else 0.142) * ss(0.272, 0.325, x)
    y = 0.450
    y += (front - 0.450) * ss(0.122, 0.170, x)
    y += (0.478 - 0.450) * ss(-0.12, -0.17, x) + 0.092 * ss(-0.285, -0.335, x)
    return y


def inner_wing(x, v, s):
    zs, yw, zr, zg = shelf_z(x), wall_y(x, s), rail_z(x), gutter_z(x)
    low = 0.4025 + 0.075 * (ss(-0.32, -0.24, x) - ss(0.02, 0.08, x))      # opening for the steering arm
    slope = 0.03 if s > 0 else 0.045
    pts = [(0.50 if abs(yw - 0.45) > 0.06 else yw, low), (yw - 0.004, low + (0.006 if s > 0 else 0.02)), (yw, zs - 0.045), (yw + 0.006, zs - 0.018),
           (yw + 0.022, zs - 0.004), ((yw + RAIL_Y) / 2, zs + slope * 0.5), (RAIL_Y - 0.012, zs + slope), (RAIL_Y - 0.002, zs + slope + 0.014),
           (RAIL_Y, zr - 0.030)] + [(RAIL_Y + d * rail_w(x), z) for d, z in (
               (0.002, zr - 0.006), (0.009, zr), (0.026, zr - 0.002), (0.033, zr - 0.010), (0.043, zg + 0.005), (0.052, zg), (0.074, zg), (0.079, zg + 0.001), (0.081, zg + 0.003))]
    p = poly_at(pts, v)
    z = p.y
    if 0.24 < v < 0.32 and x > 0.17:                # shallow stiffening waves pressed into the shelf
        z += 0.003 * math.sin((x - 0.17) * 95)
    return Vector((x, s * p.x, z))


for s, sd in ((1, "L"), (-1, "R")):
    P = k.Part(f"Inner_wing_front_{sd}", "Body", source=MIX, note=(
        "inner front wing (wheel housing + side wall) with the upper rail, welded; outside the rail is the water gutter that ends on the bolted flange of the outer wing; carries "
        + ("the washer tank, battery tray and expansion tank" if s > 0 else "the charcoal canister and the type stickers")
        + ". The wheel is on the other side of this sheet; the opening at the bottom is for the tie rod and driveshaft"),
        faults="Rust at the seam to the strut tower and where the sealant has cracked (brown runs in the photos); "
               "battery acid eats the paint below the battery.")
    msheet(P, lambda u, v, s=s: inner_wing(0.500 - 0.898 * u, v, s), 106, 64, PAINT, 0.0014,
           skip=lambda q, s=s: math.hypot(q.x - TX, abs(q.y) - TY) < 0.098 and q.z < 0.80 or (q.x > 0.450 and abs(q.y) > 0.700), sharp=50)
    # seam lips and sealant lines
    for x0, x1 in ((0.168, 0.176), (-0.150, -0.158)):
        P.tube([(x0, s * (wall_y(x0, s) + 0.02), shelf_z(x0) + 0.004), (x0, s * 0.60, shelf_z(x0) + 0.022),
                (x0, s * (RAIL_Y - 0.008), shelf_z(x0) + 0.038)], 0.0035, PAINT, 6, 8)
    P.tube([(x, s * (RAIL_Y - 0.004), shelf_z(x) + (0.045 if s > 0 else 0.06)) for x in (0.43, 0.38, 0.3, 0.2, 0.14)], 0.003, PAINT, 5, 6)
    for x in (0.23, 0.30, -0.20, -0.28):            # plugged drain holes
        yy = (wall_y(x, s) + RAIL_Y) / 2
        P.lathe((x, s * yy, shelf_z(x) + 0.013), (0, 0, 1), [(0.0, 0.006), (0.007, 0.006), (0.010, 0.002), (0.010, 0)], RUBBER, 16)
    if s < 0:                                       # stickers: generic text only
        n = Vector((0.22, 0.16, 1)).normalized()
        x, y = 0.152, -0.600
        ce = Vector((x, y, shelf_z(x) + 0.034))
        up = (-1, 0, 0)
        P.extrude([(-0.026, -0.050), (0.026, -0.050), (0.026, 0.050), (-0.026, 0.050)], ce, n, 0.0008, M.label_white, up=up)
        u = (Vector(up) - n * Vector(up).dot(n)).normalized()
        for t, h, d in (("VAZ 21122", 0.017, 0.016), ("TYPE STICKER", 0.009, 0.0), ("BRAKED TRAILER 800 kg", 0.0068, -0.011),
                        ("UNBRAKED 400 kg", 0.0068, -0.021)):
            P.text(t, ce + n * 0.0008 + u * d, n, up, h, M.wire_black)
    P.done()

    # --- strut tower -----------------------------------------------------------------------------
    P = k.Part(f"Tower_damper_front_{sd}", "Body", source=k.PHOTO, note=(
        "front strut tower: pressed dome welded over the inner wing. Three M8 studs with self-locking nuts hold the top "
        "mount of the strut from below, the round cap in the middle covers the damper rod nut. To take the strut out: "
        "car on stands, undo only these THREE nuts on top - never the centre nut while the spring is not compressed"),
        faults="Cracks and rust round the studs and along the welded seam (brown spots in the photos); a cap that jumps "
               "when the steering is turned means a worn top mount bearing; knocking over bumps = worn rubber.")

    def ring(scale, z, s=s, n=56, lift=0.0):
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            p = 2.5
            m = (abs(ca) ** p + abs(sa) ** p) ** (-1 / p)
            dx = ca * m * (T_FRONT if ca > 0 else T_REAR) * scale
            dy = sa * m * (T_OUT if sa > 0 else T_IN) * (scale if sa < 0 else min(1.0, 0.25 + 0.75 * scale) if scale < 1 else 1.0)
            out.append(Vector((TX + dx, s * (TY + dy), z + lift * dx)))
        return out

    def circ(r, z, s=s, n=56):
        return [Vector((TX + r * math.cos(2 * math.pi * i / n), s * (TY + r * math.sin(2 * math.pi * i / n)), z)) for i in range(n)]
    P.loft([circ(0.046, 0.868), circ(0.046, 0.875), circ(0.0485, 0.8765), circ(0.050, 0.8740), circ(0.075, 0.8740), ring(0.86, 0.8715), ring(0.93, 0.866),
            ring(0.975, 0.855), ring(1.0, 0.838), ring(1.015, 0.80), ring(1.03, 0.755), ring(1.05, 0.728), ring(1.09, 0.717),
            ring(1.16, 0.7135), ring(1.165, 0.7110)], PAINT, cap=False, sharp=60)
    for i in range(14):                             # weld spots along the lower flange, some rusty
        q = ring(1.115, 0.7155)[(i * 4) % 56]
        if abs(q.y) < 0.655:
            P.lathe(q, (0, 0, 1), [(0, 0.0018), (0.0035, 0.0012), (0.0045, 0)], RUST if i % 4 == 1 else PAINT, 10)
    for x, y in STUDS:
        q = Vector((x, s * y, 0.874))
        P.lathe(q, (0, 0, 1), [(0, 0.0015), (0.0105, 0.0015), (0.0105, 0)], M.alu_dirty, 20)
        P.cyl(q, q + Vector((0, 0, 0.0095)), 0.0082, M.alu_dirty, seg=6)
        P.cyl(q, q + Vector((0, 0, 0.014)), 0.0062, M.alu_dirty, seg=14)
        P.cyl(q, q + Vector((0, 0, 0.025)), 0.0039, M.steel_dark, seg=10)
    if s < 0:                                       # aluminium type plate on the front slope of the right tower, no VIN
        n = Vector((1, 0, 0.62)).normalized()
        ce = Vector((TX + T_FRONT * 1.055, -0.565, 0.795))
        n = Vector((1, 0, 0.12)).normalized()
        P.text('VAZ', ce + n * 0.0011 + Vector((0, 0.030, 0.018)), n, (0, 0, 1), 0.007, M.label_white)
        P.extrude([(-0.030, -0.045), (0.030, -0.045), (0.030, 0.045), (-0.030, 0.045)], ce, n, 0.001, M.steel_dark, up=(0, 0, 1))
        for i, w in enumerate((0.055, 0.035, 0.035, 0.035, 0.030)):
            P.box(ce + n * 0.0012 + Vector((0, -0.006, 0.018 - i * 0.009)), (0.0008, w, 0.0035), M.label_white)
        for sy in (-1, 1):
            for sz in (-1, 1):
                P.lathe(ce + n * 0.001 + Vector((0, sy * 0.041, sz * 0.026)), n, [(0, 0.002), (0.002, 0.0015), (0.003, 0)], M.steel, 8)
    P.done()

    P = k.Part(f"Cap_strut_mount_{sd}", "Body", source=k.PHOTO, note="rusty steel and rubber cap over the damper rod nut; lever it off with a screwdriver to reach the nut (only with a spring compressor fitted)",
               faults="Missing cap: water sits on the rod nut and bearing.")
    P.lathe((TX, s * TY, 0.8765), (0, 0, 1), [(0.0, 0.0265), (0.008, 0.0265), (0.010, 0.0295), (0.016, 0.0295), (0.018, 0.0265), (0.0225, 0.0265),
                                             (0.0245, 0.0300), (0.040, 0.0285), (0.0445, 0.025), (0.0460, 0.018), (0.0470, 0.0), (0.0440, 0.0), (0.0430, 0.018), (0.038, 0.0235), (0.0, 0.0235)], RUST, 40)
    P.lathe((TX, s * TY, 0.9030), (0, 0, 1), [(0.0, 0.0040), (0.006, 0.0040), (0.008, 0.001), (0.0225, 0.001), (0.0235, 0.0)], RUBBER, 28)
    P.done()


# --- Front panel -----------------------------------------------------------------------------------
REAR_EDGE = ((0.0, 0.562), (0.390, 0.562), (0.510, 0.533), (0.589, 0.505), (0.644, 0.486), (0.700, 0.474))      # measured
FRONT_EDGE = ((0.0, 0.662), (0.300, 0.660), (0.380, 0.657), (0.450, 0.644), (0.560, 0.620), (0.640, 0.567), (0.672, 0.538), (0.700, 0.520))


def lerp_y(tab, y):
    y = min(abs(y), tab[-1][0])
    for (a, xa), (b, xb) in zip(tab, tab[1:]):
        if y <= b:
            return xa + (xb - xa) * (y - a) / (b - a)


def panel_rear(y):
    return lerp_y(REAR_EDGE, y)


def panel_front(y):
    return lerp_y(FRONT_EDGE, y)


LAMP_BR = (0.380, 0.616)                           # |y| of the two upper headlamp brackets
LAMP_BX = {0.380: 0.641, 0.616: 0.586}             # x of their bolts
LOCK_Y = 0.0                                       # striker of the Body_L3 bonnet


def panel_top(y):
    return 0.788 - 0.004 * ss(0.58, 0.66, abs(y))


def on_panel(x, y, dz=0.0):
    """Point on the upper face of the front panel."""
    xr, xe = panel_rear(y), panel_front(y)
    return panel((y + 0.672) / 1.344, 0.30 + 0.60 * (x - xr - 0.019) / (xe - xr - 0.019)) + Vector((0, 0, dz))


def panel(u, v):
    y = -0.672 + 1.344 * u
    xr, xe = panel_rear(y), panel_front(y)
    w = xe - xr
    if v < 0.30:
        T = panel_top(y)
        g = ss(0.335, 0.366, abs(y))                # the low ledge only where the airbox stands on it
        q = [(xr + 0.002, 0.712 + 0.063 * g), (xr, 0.748), (xr + 0.003, 0.751), (xr + 0.013, 0.752), (xr + 0.016, 0.757), (xr + 0.019, T)]
        q = [q[0]] + [(a, b + g * (T - 0.004 - b)) for a, b in q[1:5]] + [q[5]]
        p = poly_at(q, v / 0.30)
        x, z = p.x, p.y
    elif v < 0.90:
        t = (v - 0.30) / 0.60
        x = xr + 0.019 + (w - 0.019) * t
        z = panel_top(y) + 0.004 * math.sin(math.pi * min(1, t * 1.2)) * 1.0
        z += 0.004 * ss(0.33, 0.42, abs(y)) * (1 - ss(0.0, 0.25, t)) - 0.004 * ss(0.80, 1.0, t)
        d = 0.0
        for b in LAMP_BR:                          # arched recesses round the headlamp brackets, open to the front
            bx = LAMP_BX[b] - 0.004
            r = math.hypot(max(0.0, bx - x) * 1.0, abs(y) - b)
            d = max(d, 1 - ss(0.024, 0.038, r))
        r = math.hypot(max(0.0, 0.672 - x) * 2.2, y - LOCK_Y)
        d = max(d, 1.9 * (1 - ss(0.050, 0.066, r)))
        z -= 0.009 * d
        for yb, wb in ((-0.075, 0.012), (0.105, 0.012), (-0.170, 0.006), (0.225, 0.006)):      # shallow pressings in the middle
            z -= 0.0016 * (1 - ss(wb, wb + 0.012, abs(y - yb))) * ss(0.10, 0.22, t) * (1 - ss(0.60, 0.75, t))
    else:
        t = (v - 0.90) / 0.10
        x = xe + 0.004 * min(1, t * 2)
        z = panel_top(y) - 0.0045 - 0.030 * t
        d = max([1 - ss(0.024, 0.038, abs(abs(y) - b)) for b in LAMP_BR] + [1.9 * (1 - ss(0.050, 0.066, abs(y - LOCK_Y)))])
        z -= 0.009 * d * (1 - t)
    return Vector((x, y, z))


P = k.Part("Front_panel", "Body", source=k.PHOTO, note=(
    "painted upper cross panel over the radiator, welded to the inner wings; the bonnet lands on it. It carries the "
    "bonnet lock, the headlamp brackets, the two lugs of the airbox and the battery earth stud. The panel is closer to "
    "the radiator than it looks: the fan is reached from below or after removing the airbox"),
    faults="Bent panel = front impact (uneven headlamp gaps); rust at the drilled holes and chipped edges.")
msheet(P, panel, 220, 60, PAINT, 0.0014, sharp=40)
for x, y in ((0.636, -0.300), (0.638, -0.158), (0.608, 0.440)):   # factory holes
    P.lathe(on_panel(x, y, 0.0006), (0, 0, 1), [(0, 0.0008), (0.0035, 0.0008), (0.0042, 0)], HOLE, 12)
for x, y in ((0.5690, 0.030), (0.5690, 0.215), (0.5695, -0.050), (0.5690, -0.330)):
    P.lathe((x, y, 0.7520), (0, 0, 1), [(0, 0.0010), (0.0032, 0.0008), (0.0045, 0)], RUST, 10)
for y in (-0.498, 0.498):                          # rubber landing pads of the bonnet
    P.lathe(on_panel(0.591, y), (0, 0, 1), [(0.0, 0.002), (0.006, 0.002), (0.007, 0.006), (0.0195, 0.0072), (0.022, 0.005), (0.023, 0)], PADY, 32)
    P.cyl(on_panel(0.591, y, 0.0020), on_panel(0.591, y, 0.0027), 0.0062, STRAP, seg=6)
QX, QY = 0.6335, 0.2795                            # headlamp levelling sticker
P.extrude([(-0.0205, -0.0415), (0.0205, -0.0415), (0.0205, 0.0415), (-0.0205, 0.0415)], on_panel(QX, QY, 0.0014), (0.06, 0, 1), 0.0010, M.label_white, up=(-1, 0, 0))
PZ = on_panel(QX, QY).z + 0.0032
P.text("1,3 %", (QX, QY + 0.0135, PZ), (0.06, 0, 1), (-1, 0, 0), 0.0240, M.wire_black, 0.0003)
for i in range(4):                                 # dipped-beam symbol
    P.box((QX - 0.0080 + i * 0.0052, QY - 0.0330, PZ), (0.0016, 0.009, 0.0006), M.wire_black)
P.tube([(QX + a, QY + b, PZ) for a, b in ((-0.010, -0.0260), (-0.010, -0.0220), (0, -0.0170), (0.010, -0.0220), (0.010, -0.0260), (-0.010, -0.0260))], 0.0009, M.wire_black, 5, 6)
# lower radiator crossmember
P.box((0.650, 0, 0.283), (0.060, 0.80, 0.028), PAINT, 0.006)
for sy in (-1, 1):
    P.box((0.655, sy * 0.345, 0.455), (0.022, 0.026, 0.330), PAINT, 0.004)
    P.box((0.640, sy * 0.200, 0.712), (0.004, 0.030, 0.140), PAINT, 0.001)
    P.cyl((0.640, sy * 0.200, 0.6445), (0.658, sy * 0.200, 0.6445), 0.009, RUBBER, seg=16)
P.done()

for s, sd in ((1, "L"), (-1, "R")):
    P = k.Part(f"Headlamp_brackets_upper_{sd}", "Lighting", source=k.PHOTO, note=(
        "upper mounting tongues of the headlamp housing, each with one M6 bolt into the front panel. Undo these two and "
        "the lower one to pull the headlamp out forwards"),
        faults="Bolts rust solid (as in the photos): soak them first, the plastic tongue breaks off. A broken tongue lets "
               "the beam shake.")
    for b in LAMP_BR:
        x = LAMP_BX[b]
        tilt = -s * 0.24 * b / 0.5
        out = [(0.020 * math.cos(a), 0.020 * math.sin(a)) for a in [math.pi / 2 + math.pi * i / 12 for i in range(13)]]
        ln, dz, sl = (0.030, 0.0, 0.45) if b < 0.5 else (0.015, -0.0060, 0.90)      # the tongue dips to the lamp under the edge of the bonnet
        wd = 0.022 if b < 0.5 else 0.013
        out += [(ln, -wd), (ln, wd)]
        P.extrude(out, (x, s * b, 0.7885 + dz), (sl, 0, 1), 0.0035, LAMPGREY, up=(1, tilt, 0), bevel=0.0008)
        P.lathe((x, s * b, 0.7915 + dz), (sl * 0.6, 0, 1), [(0, 0.0045), (0.005, 0.0045), (0.0085, 0.002), (0.0115, 0.0008), (0.0125, 0)], RUST, 20)
        P.cyl((x, s * b, 0.7930 + dz), (x + 0.0020, s * b, 0.7980 + dz), 0.0058, RUST, seg=6)
    # light plastic top of the lamp housing between the panel and the lens
    P.sheet(lambda u, v, s=s: Vector((panel_front(0.40 + 0.18 * u) - 0.004 + 0.018 * v, s * (0.40 + 0.18 * u), 0.7730 - 0.010 * v)), 16, 2, LAMPGREY, 0.002)
    x = panel_front(0.48) + 0.008
    P.extrude([(-0.014, -0.026), (0.014, -0.026), (0.014, 0.026), (-0.014, 0.026)], (x, s * 0.48, 0.7775), (0.11, 0, 1), 0.0008, M.label_yellow, up=(-1, -s * 0.3, 0))
    P.text("HCR 12V R", (x - 0.004, s * 0.48, 0.7790), (0.11, 0, 1), (-1, -s * 0.3, 0), 0.008, M.wire_black)
    P.done()

P = k.Part("Bonnet_lock", "Body", source=MIX, note=(
    "bonnet lock with latch, ejector spring and the release lever pulled by the cable from the cabin; hidden under the "
    "front edge, bottom centre in the photo"),
    faults="Dry or rusted latch: the bonnet does not pop up or does not hold. If the cable snaps, reach the lever from "
           "below, through the gap at the radiator. Grease once a year.")
P.box((0.606, LOCK_Y, 0.7900), (0.050, 0.078, 0.003), M.steel_dark, 0.0012)
P.box((0.606, LOCK_Y, 0.763), (0.040, 0.050, 0.052), M.steel_dark, 0.004)
P.lathe((0.606, LOCK_Y + 0.014, 0.7915), (0, 0, 1), [(0.0, 0.004), (0.009, 0.004), (0.012, 0.0055), (0.015, 0.003), (0.016, 0)], M.steel, 24)
P.box((0.606, LOCK_Y - 0.014, 0.7935), (0.030, 0.006, 0.005), M.steel, 0.001)
P.tube([(0.590, LOCK_Y - 0.024, 0.793), (0.586, LOCK_Y - 0.030, 0.795), (0.575, LOCK_Y - 0.036, 0.794)], 0.0022, M.steel_dark, 5, 8)
for sy in (-1, 1):
    P.bolt((0.594, LOCK_Y + sy * 0.030, 0.7915), (0, 0, 1), 0.006, RUST)
P.transform(Matrix.Translation((0.032, 0, -0.024)))
P.done()


# --- Bulkhead insulation --------------------------------------------------------------------------
def felt_x(z):
    return -0.408 - 0.045 * (z - 0.45) / 0.43


SHAFT = Vector((-0.42, 0.355, 0.602))


CLU = Vector((-0.434, 0.4745, 0.6680))            # Cable_clutch passes the felt here


def felt_panel(P, y0, y1, z0, z1, fields, nu, nv=26, skip=None, lift=0.0):
    def f(u, v):
        y, z = y0 + (y1 - y0) * u, z0 + (z1 - z0) * v
        x = felt_x(z) + lift * (1 - ss(y0 + 0.03, y0 + 0.06, y))
        for a0, a1, b0, b1 in fields:              # raised pressed fields
            x += 0.020 * ss(a0, a0 + 0.022, y) * (1 - ss(a1 - 0.022, a1, y)) * ss(b0, b0 + 0.03, z) * (1 - ss(b1 - 0.03, b1, z))
        x += 0.0018 * math.sin(y * 31 + z * 9) * math.sin(z * 23)        # felt never lies flat
        return Vector((x, y, z))
    msheet(P, f, nu, nv, FELT, 0.007, skip)


def part_x(z):
    """Front face of the felt partition in front of the heater chamber (measured at its top edge)."""
    return -0.108 - 0.050 * (0.915 - z) / 0.33


PART_Y = 0.436                                     # half width: it stands between the strut towers
P = k.Part("Insulation_bulkhead", "Body", source=MIX, note=(
    "black felt sound insulation. The big panel right behind the engine is a partition: behind it lies the heater chamber with the brake booster and the real bulkhead. "
    "Pressed fields, push-on washers on studs along the top edge; the gap round the master cylinder shows bare metal. Behind the felt on the "
    "passenger side are the grommets of the ECU harness"),
    faults="Soaks up oil and coolant - smells and can catch fire; loose felt falls on the steering rack. Wet felt below the "
           "scuttle = blocked drain, the water then gets to the ECU inside.")
FIELDS = [(-0.415, -0.205, 0.640, 0.872), (-0.185, -0.010, 0.640, 0.872), (0.010, 0.185, 0.640, 0.872), (0.330, 0.425, 0.640, 0.860)]


def partition(u, v):
    y, z = -PART_Y + 2 * PART_Y * u, 0.585 + (0.920 - 0.585) * v
    x = part_x(z)
    for a0, a1, b0, b1 in FIELDS:
        x += 0.014 * ss(a0, a0 + 0.018, y) * (1 - ss(a1 - 0.018, a1, y)) * ss(b0, b0 + 0.025, z) * (1 - ss(b1 - 0.025, b1, z))
    x += 0.0022 * math.sin(y * 27 + z * 11) * math.sin(z * 25) + 0.0016 * math.sin(y * 61)
    return Vector((x, y, z))


msheet(P, partition, 84, 30, FELT, 0.007, skip=lambda q: math.hypot(q.y - 0.265, q.z - 0.815) < 0.040 or (0.205 < q.y < 0.325 and q.z > 0.835))
for sy in (-1, 1):                                 # returns beside the towers, back to the bulkhead
    msheet(P, lambda u, v, sy=sy: Vector((part_x(0.600 + 0.318 * v) - 0.004 - (0.290 + 0.02 * v) * u, sy * (PART_Y - 0.004 + 0.012 * u), 0.600 + 0.318 * v + 0.0015 * math.sin(u * 20))), 14, 12, FELT, 0.006,
           skip=(lambda q: q.y < 0 and q.z < 0.72 or q.z < 0.645) if sy < 0 else (lambda q: q.z < 0.71))
felt_panel(P, -0.655, -0.450, 0.45, 0.886, [(-0.62, -0.47, 0.52, 0.80)], 20)
felt_panel(P, 0.452, 0.655, 0.45, 0.886, [(0.470, 0.635, 0.54, 0.82)], 44, 52, skip=lambda q: math.hypot(q.y - CLU.y, q.z - CLU.z) < 0.013)
P.lathe(CLU - Vector((0.010, 0, 0.006)), (0.83, -0.15, -0.55), [(0.0055, 0), (0.0055, 0.018), (0.0100, 0.018), (0.0170, 0.009), (0.0170, 0)], RUBBER, 24, True)      # grommet of Cable_clutch
P.sheet(lambda u, v: Vector((-0.150 - 0.004 * v, 0.200 + 0.130 * u, 0.840 + 0.085 * v)), 4, 4, PAINT, 0.0014)      # bare sheet behind the reservoir
for y in (-0.395, -0.250, -0.100, 0.050, 0.212, 0.321, 0.415):
    q = Vector((part_x(0.905) + 0.004, y, 0.908))
    P.lathe(q, (1, 0, 0.1), [(0, 0.004), (0.005, 0.004), (0.009, 0.002), (0.014, 0.0025), (0.0155, 0)], RUST, 18)
    P.cyl(q, q + Vector((0.011, 0, 0.001)), 0.003, RUST, seg=8)
for y in (-0.60, 0.625):
    for z, mt in ((0.852, RUST), (0.51, BLACK)):
        q = Vector((felt_x(z) + 0.006, y, z))
        P.lathe(q, (1, 0, -0.1), [(0, 0.004), (0.005, 0.004), (0.009, 0.002), (0.014, 0.0025), (0.0155, 0)], mt, 18)
P.done()


REAR = ((0.0, -0.200), (0.25, -0.212), (0.45, -0.255), (0.58, -0.318), (0.68, -0.405), (0.70, -0.432))   # rear edge of the bonnet, Body_L3


def bonnet_rear(y):
    y = min(abs(y), 0.6999)
    for (a, xa), (b, xb) in zip(REAR, REAR[1:]):
        if a <= y <= b:
            t = (y - a) / (b - a)
            return xa + (xb - xa) * t
    return REAR[-1][1]


P = k.Part("Brace_scuttle", "Body", source=MIX, note=(
    "scuttle: water channel across the car between the bulkhead and the windscreen, black from the engine side. The wiper motor and "
    "linkage lie in it under the plastic cowl; drains are at both ends"),
    faults="Leaves block the drains: water runs through the heater intake onto the passenger floor - right where the ECU "
           "sits. Check it first when the ECU or its connectors are damp.")


def scuttle(u, v):
    y = -0.692 + 1.384 * u
    xf = bonnet_rear(y) - 0.012
    p = poly_at([(-0.556, 0.899), (-0.500, 0.894), (-0.470, 0.892), (min(-0.440, xf - 0.022), 0.896), (min(-0.40, xf - 0.018), 0.912), (xf - 0.014, 0.930), (xf, 0.936), (xf + 0.003, 0.940)], v)
    return Vector((p.x, y, p.y))


msheet(P, scuttle, 48, 28, FELT, 0.0018, sharp=40)
for sy in (-1, 1):                                 # rubber drain valves
    P.lathe((-0.505, sy * 0.60, 0.8935), (0, 0, -1), [(0.013, -0.004), (0.013, 0.006), (0.010, 0.030), (0.004, 0.042), (0, 0.042)], RUBBER, 16)
P.done()

P = k.Part("Seal_bonnet_rear", "Body", source=k.PHOTO, note="rubber bulb seal under the rear edge of the bonnet; keeps engine fumes out of the heater intake",
           faults="Hardened or torn seal: smell of petrol and exhaust in the cabin with the heater on.")
line = [(bonnet_rear(y) - 0.006, y, 0.9465 - 0.012 * (y / 0.6) ** 2) for y in [-0.655 + 1.31 * i / 24 for i in range(25)]]
P.tube(line, 0.0075, RUBBER, 3, 12)
P.tube([(x + 0.006, y, z - 0.010) for x, y, z in line], 0.0045, RUBBER, 3, 8)
P.done()
P = k.Part("Apron_scuttle_rubber", "Body", source=k.PHOTO, note="broad black rubber sheet with two lips that closes the heater chamber between the felt partition and the rear edge of the bonnet opening; lift it to reach the heater fan "
           "and the wiper linkage", faults="Torn or folded back: the heater sucks in fumes and warm air from the engine; water runs on the felt.")


def apron(u, v):
    y = -0.66 + 1.32 * u
    g = ss(0.430, 0.520, abs(y))
    x0 = (part_x(0.918) + 0.004) * (1 - g) + (bonnet_rear(y) + 0.075) * g
    x1 = bonnet_rear(y) - 0.004
    z0 = 0.922 - 0.020 * g
    pts = [(0.0, z0 - 0.012), (0.0, z0), (0.10, z0 + 0.006), (0.16, z0 + 0.010), (0.20, z0 + 0.006), (0.55, z0 + 0.013), (0.62, z0 + 0.021), (0.68, z0 + 0.015), (1.0, 0.938 - 0.012 * (y / 0.6) ** 2)]
    p = poly_at(pts, v)
    return Vector((x0 + (x1 - x0) * p.x, y, p.y + 0.0012 * math.sin(y * 40)))


msheet(P, apron, 60, 24, RUBBER, 0.003, sharp=60)
P.done()

P = k.Part("Wiper_linkage", "Ignition_Electrics", source=EST, note=(
    "wiper motor with gearbox, crank and two rods to the spindles, in the scuttle under the grille"),
    faults="Worn ball joints of the rods - wipers knock or stop out of phase; water in the motor; spindles seize when dry.")
P.cyl((-0.440, 0.26, 0.930), (-0.440, 0.37, 0.930), 0.024, M.steel_dark, seg=24)
P.box((-0.440, 0.235, 0.928), (0.052, 0.055, 0.036), M.alu_dirty, 0.006)
P.cyl((-0.440, 0.228, 0.944), (-0.440, 0.228, 0.958), 0.007, M.steel, seg=12)
P.box((-0.428, 0.228, 0.960), (0.042, 0.014, 0.004), M.steel, 0.001)
for y in (0.50, -0.055):
    P.tube([(-0.410, 0.228 + (0.004 if y < 0 else -0.004), 0.967), (-0.402, y, 0.967)], 0.0045, M.steel_dark, smooth=False)
    P.cyl((-0.402, y, 0.962), (-0.402, y, 0.972), 0.008, M.steel, seg=12)
    P.box((-0.385, y, 0.973), (0.045, 0.012, 0.004), M.steel_dark, 0.001)
    P.cyl((-0.372, y, 0.950), (-0.366, y, 1.000), 0.008, M.alu_dirty, seg=14)
P.done()


# =================================================================================================
# FUEL / INTAKE: airbox, MAF, bellows, inlet, canister
# =================================================================================================
FLZ = 0.784                                         # joint between box and lid; all positions measured in the photos


def lid_z(x):
    """Flat lid, falling to the front."""
    return 0.8665 - 0.165 * (x - 0.344)


def flat_sec(x0, x1, y0, y1, z, r=0.014):
    return [Vector((x, y, z)) for x, y in k.round_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, 5)]


def lid_sec(x0, x1, y0, y1, dz, r=0.020):
    return [Vector((x, y, lid_z(x) - dz)) for x, y in k.round_poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], r, 6)]


P = k.Part("Air_filter_housing", "Fuel_Intake", source=k.PHOTO, note=(
    "air filter housing: box + lid clamped by 4 screws. To reach the filter: unplug the MAF, slacken the bellows clamp, "
    "undo the 4 screws, lift the lid with the MAF. The whole box lifts off three rubber mounts (two on the front panel) "
    "and opens the way to the thermostat, starter and gearbox. Filter interval 30 000 km is moulded in the lid"),
    faults="Clogged filter = weak engine, high consumption; lid not seated = unfiltered air and a dirty MAF; missing "
           "rubber mounts = rattling; crumbled filter gets into the MAF.")
BX0, BX1, BY0, BY1 = 0.268, 0.534, 0.097, 0.321
P.loft([flat_sec(0.300, 0.505, 0.122, 0.296, 0.655), flat_sec(0.294, 0.511, 0.116, 0.302, 0.659), flat_sec(0.280, 0.524, 0.107, 0.311, FLZ - 0.024), flat_sec(0.278, 0.526, 0.105, 0.313, FLZ - 0.022)], AIRBOX)
P.loft([flat_sec(BX0 + a, BX1 - a, BY0 + a, BY1 - a, FLZ + z, 0.010) for a, z in (
    (0.007, -0.024), (0.003, -0.022), (0.003, -0.006), (0.005, -0.005), (0.005, -0.001), (0.001, 0.0), (0.001, 0.004), (0.002, 0.006))], AIRBOX)
P.loft([flat_sec(0.306, 0.514, 0.108, 0.310, FLZ + 0.004, 0.022)] + [lid_sec(0.312 + a, 0.506 - a * 1.1, 0.104 + a, 0.306 - a, dz, 0.022) for a, dz in (
    (0.002, 0.026), (0.004, 0.012), (0.007, 0.005), (0.012, 0.0012), (0.018, 0.0), (0.040, -0.0004))], AIRBOX, sharp=60)
P.loft([[Vector((x, y, z)) for x, y in k.round_poly([(x0, y0), (0.330, y0), (0.330, y1), (x0, y1)], 0.012, 5)] for x0, y0, y1, z in (        # step at the rear, outside the MAF
    (0.284, 0.206, 0.312, FLZ + 0.004), (0.287, 0.208, 0.309, 0.856), (0.291, 0.212, 0.305, 0.8655), (0.299, 0.220, 0.297, 0.8690))], AIRBOX, sharp=60)


def rib(p0, inward, h=0.036, d=0.026):
    """Gusset between the lid and its flange."""
    i = Vector(inward)
    t = Vector((-i.y, i.x, 0)) * 0.0011
    p0 = Vector(p0)
    tri = [p0, p0 + i * d, p0 + i * d + Vector((0, 0, h))]
    P.loft([[q - t for q in tri], [q + t for q in tri]], AIRBOX)


for i in range(6):
    rib((0.531, 0.152 + i * 0.0230, FLZ + 0.005), (-1, 0, 0), 0.036, 0.026)
for i in range(6):
    x = 0.352 + i * 0.030
    rib((x, 0.0995, FLZ + 0.005), (0, 1, 0), 0.040, 0.012)
    rib((x, 0.3185, FLZ + 0.005), (0, -1, 0), 0.040, 0.012)


def ear(x, y, dx, dy, r=0.015, back=0.034):
    """Screw boss of the lid: rounded tongue with a recessed rusty cross-head screw."""
    a0 = math.atan2(dy, dx)
    out = [(r * math.cos(a0 + math.pi / 2 - math.pi * i / 12), r * math.sin(a0 + math.pi / 2 - math.pi * i / 12)) for i in range(13)]
    u = Vector((dx, dy)).normalized()
    n = Vector((-u.y, u.x))
    out += [tuple(-u * back - n * r * 1.15), tuple(-u * back + n * r * 1.15)]
    P.loft([[Vector((x + a, y + b, z)) for a, b in out] for z in (FLZ - 0.016, FLZ + 0.008)], AIRBOX)
    for q in (n, -n):                               # raised side walls
        a, b = Vector((x, y)) + q * r, Vector((x, y)) + q * r * 1.1 - u * back
        P.loft([[Vector((*(e + q * o), z)) for e, z in ((a, FLZ + 0.006), (b, FLZ + 0.006), (b, FLZ + 0.050), (a + (b - a) * 0.45, FLZ + 0.020))] for o in (-0.0012, 0.0012)], AIRBOX)
    P.lathe((x, y, FLZ + 0.008), (0, 0, 1), [(0, 0.0035), (0.004, 0.003), (0.0078, 0.0012), (0.0080, 0)], RUST, 18)
    P.lathe((x, y, FLZ + 0.008), (0, 0, 1), [(0.0085, 0), (0.0125, 0), (0.0125, 0.0022), (0.0110, 0.0022), (0.0085, 0.0004)], AIRBOX, 24, True)
    for rz in (35, 125):
        P.box((x, y, FLZ + 0.0112), (0.009, 0.0016, 0.0012), M.steel_dark, rot=(0, 0, rz))


ear(0.527, 0.131, 1, 0)
ear(0.524, 0.300, 1, 0)
ear(0.352, 0.090, 0, -1, 0.0125, 0.020)
ear(0.321, 0.333, 0, 1, 0.0125, 0.024)
LUGS = ((0.5545, 0.131), (0.5545, 0.300))
for x, y in LUGS:                                   # lugs of the box standing on the front panel, rubber mounts
    out = [(0.021 * math.cos(math.pi / 2 - math.pi * i / 14), 0.021 * math.sin(math.pi / 2 - math.pi * i / 14)) for i in range(15)] + [(-0.0205, -0.023), (-0.0205, 0.023)]
    hole = [(0.0135 * math.cos(2 * math.pi * i / 20), 0.0135 * math.sin(2 * math.pi * i / 20)) for i in range(20)]
    P.extrude(out, (x, y, 0.7645), (0, 0, 1), 0.006, AIRBOX, up=(1, 0, 0), holes=(hole,))
    P.lathe((x, y, 0.7645), (0, 0, 1), [(0.0185, 0.004), (0.021, 0.004), (0.021, 0.013), (0.0185, 0.013)], AIRBOX, 24, True)
    for q in (-1, 1):                               # webs down to the box
        P.loft([[Vector((x - 0.004, y + q * 0.021 + o, 0.766)), Vector((x - 0.036, y + q * 0.021 + o, 0.735)), Vector((x - 0.044, y + q * 0.021 + o, 0.675)),
                 Vector((x - 0.034, y + q * 0.021 + o, 0.680))] for o in (-0.0013, 0.0013)], AIRBOX)
    P.box((x - 0.0225, y, 0.7450), (0.004, 0.042, 0.044), AIRBOX, 0.001)
    P.lathe((x, y, 0.7560), (0, 0, 1), [(0.0, 0.002), (0.0150, 0.0), (0.0155, 0.006), (0.0125, 0.008), (0.0125, 0.014), (0.0165, 0.016), (0.0170, 0.022), (0.0145, 0.026), (0.010, 0.028), (0.0095, 0.044), (0.0080, 0.049), (0, 0.050)], RUBBER, 24)
# lettering and sticker, all on the sloping lid
ny, up = Vector((0.165, 0, 1)).normalized(), (-1, 0, 0)


def lp(x, y, h=0.0):
    return Vector((x, y, lid_z(x) + 0.0004)) + ny * h


for i, (a, b) in enumerate((("CHANGE FILTER", "REPLACE CLEANER"), ("ELEMENT EVERY", "ELEMENT EVERY"), ("30 000 km", "30 000 km"))):
    P.text(a, lp(0.4350 + i * 0.0085, 0.180), ny, up, 0.0064, AIRBOX, 0.0008)
    P.text(b, lp(0.4350 + i * 0.0085, 0.236), ny, up, 0.0064, AIRBOX, 0.0008)
P.text("2112-1109010-10", lp(0.4190, 0.2080), ny, up, 0.0095, AIRBOX, 0.0008)
P.lathe(lp(0.4040, 0.2080, -0.0004), ny, [(0.0065, 0), (0.0065, 0.0012), (0.0078, 0.0012), (0.0078, 0)], AIRBOX, 24, True)
sx, sy = 0.3685, 0.2105                             # corners measured in the photo
P.extrude([(-0.0255, -0.0690), (0.0255, -0.0690), (0.0255, 0.0690), (-0.0255, 0.0690)], lp(sx, sy), ny, 0.0008, M.wire_black, up=up)
P.text("oil", lp(sx + 0.001, sy - 0.028, 0.0009), ny, up, 0.054, M.label_white, 0.0002)
hexa = [(0.0185, -0.012), (0.0185, 0.009), (0.011, 0.0155), (-0.015, 0.0155), (-0.0195, 0.0035), (-0.015, -0.0155), (0.011, -0.0155)]
P.extrude(hexa, lp(sx, sy + 0.041, 0.0007), ny, 0.0004, M.label_white, up=up)
P.extrude([(0.0165, -0.010), (0.0165, 0.008), (0.011, 0.013), (0.003, 0.013), (0.003, 0.002), (-0.0055, 0.002), (-0.0055, -0.013), (0.010, -0.013)],
          lp(sx, sy + 0.041, 0.0011), ny, 0.0003, BLUE, up=up)
P.extrude([(0.002, 0.013), (-0.013, 0.013), (-0.0165, 0.003), (-0.013, -0.013), (-0.0065, -0.013), (-0.0065, 0.003), (0.002, 0.003)],
          lp(sx, sy + 0.041, 0.0011), ny, 0.0003, RED, up=up)
# neck flange for the MAF at the inner rear corner
MO, MR = Vector((0.2290, 0.1400, 0.8120)), L.MAF_OUTLET[2]          # end of the MAF where the bellows is clamped on
MY, MZ = MO.y, MO.z
P.loft([[Vector((x, MY + a, MZ + dz + b)) for a, b in k.superellipse(w, h, 40, p)] for x, w, h, p, dz in (
    (0.350, 0.078, 0.056, 6, 0.006), (0.326, 0.086, 0.066, 5, 0.004), (0.316, 0.092, 0.076, 5, 0.002), (0.312, 0.104, 0.088, 6, 0), (0.303, 0.104, 0.088, 6, 0))], AIRBOX)
P.replaces("Intake_piping")
P.done()

P = k.Part("Sensor_flow_air", "Ignition_Electrics", source=k.PHOTO, note=(
    "mass air flow sensor (Bosch HFM5 type, hot film) between the airbox and the bellows; two screws and a 5-pin plug: "
    "intake air temperature, +12 V, ground, +5 V reference, signal. Unplugging it is a quick test: the engine then runs on a substitute "
    "value - if it runs better, the sensor is bad"),
    faults="Dirty or aged film: weak pull, stalling after start, high consumption. Signal with ignition on and engine off "
           "should be about 1.0 V; above 1.05 V it is worn. Never touch the film or blow it with compressed air.")
P.lathe((0.134, MY, MZ), (-1, 0, 0), [(0.030, 0.0), (0.050, 0.0), (0.050, 0.006), (0.044, 0.008), (0.0415, 0.012), (0.0415, 0.050), (0.0375, 0.054), (0.0360, 0.060), (0.0360, 0.076), (0.032, 0.076), (0.030, 0.0)], AIRBOX, 44)
P.lathe((0.0725, MY, MZ), (-1, 0, 0), [(0.0362, 0), (0.0375, 0.001), (0.0375, 0.003), (0.0362, 0.004)], AIRBOX, 40, True)
P.box((0.100, MY + 0.044, MZ + 0.022), (0.036, 0.034, 0.030), AIRBOX, 0.003)
P.box((0.100, MY + 0.062, MZ + 0.022), (0.044, 0.010, 0.040), AIRBOX, 0.002)
for i in range(4):
    P.box((0.100 - 0.0135 + i * 0.009, MY + 0.044, MZ + 0.0385), (0.005, 0.022, 0.004), AIRBOX, 0.0008)
for sz in (-1, 1):
    P.lathe((0.100 + sz * 0.017, MY + 0.067, MZ + 0.022 + sz * 0.014), (0, 1, 0), [(0, 0.002), (0.0025, 0.002), (0.0035, 0)], M.steel, 12)
P.box((0.100, MY + 0.084, MZ + 0.022), (0.034, 0.034, 0.022), BLACK, 0.003)
P.box((0.100, MY + 0.084, MZ + 0.0345), (0.016, 0.026, 0.004), BLACK, 0.001)
for i, w in enumerate(("wire_white", "wire_yellow", "wire_green", "wire_pink", "wire_blue")):
    o = (i - 2) * 0.0035
    P.tube([(0.100 + o, MY + 0.100, MZ + 0.022), (0.102 + o * 0.8, MY + 0.109, MZ + 0.023), (0.106 + o * 0.4, MY + 0.120, MZ + 0.018)], 0.0013, getattr(M, w), 5, 6)
P.transform(Matrix.Translation((MO.x - 0.060, 0, 0)))
P.done()

TA = Vector((0.42, -0.907, 0)).normalized()
TI = Vector((0.0560, 0.0060, 0.8580))             # neck of the throttle body in Powertrain_L3 (leaning engine)
P = k.Part("Bellows_air_intake", "Fuel_Intake", source=MIX, note=(
    "big ribbed rubber elbow from the MAF to the throttle body, clamps at both ends; the crankcase and idle-air hoses join "
    "near its end. Air that gets in here has bypassed the MAF"),
    faults="Cracks in the folds (bend it and look inside the pleats) = unmetered air: hunting idle, stalling, lean mixture "
           "code. Loose clamp at the throttle does the same.")
BEL = [Vector((MO.x + 0.012, MY, MZ)), Vector((MO.x - 0.030, MY, MZ + 0.002)), Vector((0.140, MY + 0.002, MZ + 0.010)), Vector((0.080, MY + 0.002, MZ + 0.030)), Vector((0.036, MY - 0.008, MZ + 0.044)),
       Vector((0.0080, 0.1080, 0.8640)), Vector((0.0060, 0.0760, 0.8660)), Vector((0.0240, 0.0480, 0.8640)), TI - TA * 0.022, TI + TA * 0.004]


def bel_r(t):
    return 0.0385 + 0.0085 * ss(0.05, 0.14, t) - 0.0025 * ss(0.62, 0.80, t) - 0.0100 * ss(0.80, 0.97, t)


P.tube(BEL, bel_r, RUBBER, 8, 32)
path = k.spline(BEL, 12)
cum = [0.0]
for a, b in zip(path, path[1:]):
    cum.append(cum[-1] + (b - a).length)


def at(t):
    d = t * cum[-1]
    i = next((j for j in range(len(cum) - 1) if cum[j + 1] >= d), len(cum) - 2)
    return path[i].lerp(path[i + 1], (d - cum[i]) / (cum[i + 1] - cum[i])), (path[min(i + 2, len(path) - 1)] - path[max(i - 1, 0)]).normalized()


for i in range(4):                                  # soft pleats next to the MAF
    q, d = at(0.125 + i * 0.062)
    P.lathe(q - d * 0.0095, d, [(0.043, 0), (0.0500, 0.0025), (0.0545, 0.0065), (0.0545, 0.0125), (0.0500, 0.0165), (0.043, 0.019)], RUBBER, 40)
for i in range(5):                                  # stiffening ribs of the smooth elbow
    t = 0.390 + i * 0.088
    q, d = at(t)
    r = bel_r(t)
    P.lathe(q - d * 0.0013, d, [(r - 0.003, 0), (r + 0.0075, 0), (r + 0.0075, 0.0026), (r - 0.003, 0.0026)], RUBBER, 40, True)
for off in (0.10, -0.95, 1.15, -2.00):              # flat ribs along the elbow; with the hoops they make the net seen in the photos
    secs = []
    for i in range(20):
        t = 0.385 + i * 0.0191
        q, d = at(t)
        n = d.cross(Vector((0, 0, 1))).normalized()
        a = off + 0.06 * math.sin(i * 0.9)
        up_ = (n.cross(d) * math.cos(a) + n * math.sin(a)).normalized()
        sd_ = d.cross(up_).normalized()
        r = bel_r(t)
        secs.append([q + up_ * h + sd_ * w for h, w in ((r - 0.003, -0.0022), (r + 0.0070, -0.0013), (r + 0.0070, 0.0013), (r - 0.003, 0.0022))])
    P.loft(secs, RUBBER, True, 40)
BR = Vector((0.0880, 0.0600, 0.8790))               # branch for the thick crankcase hose of Powertrain_L3
P.tube([(0.0560, 0.1000, 0.8560), (0.0680, 0.0850, 0.8700), (0.0790, 0.0710, 0.8780), BR], 0.0125, RUBBER, 6, 18)
P.lathe((0.0790, 0.0710, 0.8780), (BR - Vector((0.0790, 0.0710, 0.8780))), [(0.0125, 0), (0.0160, 0.001), (0.0160, 0.012), (0.0125, 0.013)], RUBBER, 24)
P.lathe((MO[0] + 0.016, MY, MZ), (-1, 0, 0), [(0.0375, 0), (0.0425, 0), (0.0425, 0.012), (0.0375, 0.012)], RUBBER, 40, True)
P.clamp((MO[0] + 0.009, MY, MZ), (1, 0, 0), 0.0425, M.alu_dirty, 0.009, (0, -0.8, 0.5))
P.clamp(TI - TA * 0.006, TA, 0.0368, M.alu_dirty, 0.009, (0.3, 0, 1))
P.done()

P = k.Part("Intake_inlet", "Fuel_Intake", source=MIX, note=(
    "cold air inlet: plastic elbow and duct from the lower half of the airbox down to the front, behind the left headlamp"),
    faults="Duct fallen off = the engine sucks hot air and, in deep puddles, water (hydraulic lock).")
P.tube([(0.480, 0.285, 0.690), (0.488, 0.318, 0.660), (0.490, 0.350, 0.615), (0.496, 0.378, 0.570), (0.530, 0.384, 0.558), (0.560, 0.386, 0.555)], lambda t: 0.032 + 0.006 * ss(0.8, 1, t), BLACK, 8, 24)
P.clamp((0.489, 0.334, 0.638), (0.02, 0.60, -0.78), 0.0345, BLACK)
P.done()

CX, CY, CZ = 0.358, -0.576, 0.600                   # canister, see status/Bay.md for the shift from bay_layout
P = k.Part("Canister_charcoal", "Fuel_Intake", source=k.PHOTO, note=(
    "charcoal canister of the fuel tank ventilation with the purge valve on its lid. Thick hose from the tank, thin one to "
    "the throttle body. The ECU opens the valve when warm - it clicks quietly at idle"),
    faults="Valve stuck open = unmetered fumes, rough warm idle, hard start after refuelling; cracked hose = petrol smell "
           "and an EVAP code. Test: with the plug off no air may pass through the valve.")
P.lathe((CX, CY, CZ), (0, 0, 1), [(0, 0), (0.066, 0), (0.072, 0.004), (0.074, 0.012), (0.075, 0.140), (0.079, 0.141), (0.079, 0.150), (0.075, 0.151), (0.075, 0.166),
                                  (0.0815, 0.168), (0.0825, 0.172), (0.0825, 0.180), (0.080, 0.184), (0.075, 0.1855), (0.0735, 0.1845)], CANBLACK, 56)
P.lathe((CX, CY, CZ), (0, 0, 1), [(0.0740, 0.1840), (0.0, 0.1848)], CANLID, 56)
top = CZ + 0.1845
VX, VY = CX - 0.005, CY - 0.034
P.lathe((VX, VY, top - 0.001), (0, 0, 1), [(0.030, 0), (0.030, 0.006), (0.0275, 0.009), (0.0275, 0.028), (0.0265, 0.034), (0.024, 0.036), (0.010, 0.0365), (0.0095, 0.034), (0, 0.034)], BLACK, 36)
P.cyl((VX, VY, top + 0.033), (VX, VY, top + 0.0365), 0.0062, BLACK, seg=6)
P.box((CX - 0.002, CY + 0.028, top + 0.0075), (0.0025, 0.070, 0.015), CANBLACK, 0.0006)
for y in (0.010, 0.045):
    P.box((CX - 0.002, CY + y, top + 0.0055), (0.034, 0.0022, 0.011), CANBLACK, 0.0006)
P.cyl((CX - 0.022, CY + 0.006, top), (CX - 0.022, CY + 0.006, top + 0.022), 0.0075, CANBLACK, seg=16)
P.box((CX - 0.024, CY + 0.006, top + 0.024), (0.018, 0.020, 0.010), CANBLACK, 0.002, rot=(0, 0, 20))
P.cyl((CX - 0.016, CY + 0.046, top), (CX - 0.018, CY + 0.046, top + 0.020), 0.0065, CANBLACK, seg=16)
P.cyl((VX - 0.020, VY + 0.002, top + 0.018), (VX - 0.040, VY + 0.004, top + 0.024), 0.0075, BLACK, seg=16)
P.text("MADE IN RUSSIA", (CX + 0.040, CY + 0.004, top), (0, 0, 1), (-1, 0, 0), 0.0075, CANBLACK, 0.0006)
P.text("2112-1164010-01", (CX + 0.053, CY + 0.004, top), (0, 0, 1), (-1, 0, 0), 0.0065, CANBLACK, 0.0006)
P.done()

P = k.Part("Bracket_canister", "Fuel_Intake", source=k.PHOTO, note="steel strap round the canister with two M6 studs to the right rail; undo the two nuts and the canister comes out with the strap",
           faults="Rusted studs snap; loose strap = canister rattles against the timing cover.")
P.lathe((CX, CY, CZ + 0.150), (0, 0, 1), [(0.0752, 0), (0.0775, 0), (0.0775, 0.016), (0.0752, 0.016)], RUST, 48, True)
P.box((CX - 0.010, -0.666, CZ + 0.158), (0.026, 0.044, 0.014), RUST, 0.002)
P.box((CX, -0.6875, CZ + 0.160), (0.096, 0.003, 0.016), PAINT, 0.001)
for dx in (-0.040, 0.040):
    q = Vector((CX + dx, -0.686, CZ + 0.160))
    P.cyl(q, q + Vector((0, 0.004, 0)), 0.0085, M.alu_dirty, seg=18)
    P.cyl(q, q + Vector((0, 0.009, 0)), 0.0062, M.alu_dirty, seg=6)
    P.cyl(q, q + Vector((0, 0.028, 0)), 0.0032, M.steel, seg=10)
P.done()

PH, PR = L.PURGE_HOSE
P = k.Part("Hoses_canister", "Fuel_Intake", source=MIX, note=(
    "thin hose: canister -> throttle body (purge); thick hose: from the fuel tank along the right side of the bulkhead. "
    "They run together past the right strut tower, held by cable ties"), faults="Hardened ends crack right at the clamps; petrol smell in the bay.")
a = Vector((CX - 0.018, CY + 0.046, top + 0.008))
P.tube([a, a + Vector((-0.006, 0.000, 0.030)), (0.3050, -0.5130, 0.8400), (0.2650, -0.5080, 0.8380), (0.2257, -0.5020, 0.8080), (0.1650, -0.4560, 0.7900), (0.1000, -0.4080, 0.7950), (0.0550, -0.3800, 0.7950), PH], PR + 0.001, RUBBER, 8, 14)
b = Vector((VX - 0.028, VY + 0.003, top + 0.0205))
P.tube([b, b + Vector((-0.018, 0.010, 0.012)), (0.2800, -0.5700, 0.8380), (0.2500, -0.5420, 0.8260), (0.2257, -0.5220, 0.8000), (0.1680, -0.4760, 0.7780), (0.1000, -0.4300, 0.7750), (0.0200, -0.4080, 0.7600), (-0.0600, -0.4080, 0.7300), (-0.1050, -0.4150, 0.6700), (-0.1350, -0.4380, 0.5800),
        (-0.230, -0.4650, 0.5650), (-0.340, -0.500, 0.580), (-0.415, -0.520, 0.590)], 0.0095, RUBBER, 8, 16)
P.clamp(a + Vector((0, 0, 0.006)), (0, 0, 1), PR + 0.0005, M.alu_dirty, 0.007, (0.4, 1, 0))
tie(P, (0.2240, -0.5110, 0.8030), (0.6, 0.5, 0.4), 0.0200, (0.8, 0.1, 0.6), 0.050)
tie(P, (0.0850, -0.4110, 0.7840), (1, 0.4, 0), 0.0190, (0, -0.4, 1), 0.050)
P.lathe((-0.408, -0.520, 0.594), (1, 0, 0.6), [(0.0095, 0), (0.018, 0), (0.018, 0.004), (0.012, 0.010), (0.0095, 0.010)], RUBBER, 18, True)
P.done()


# =================================================================================================
# IGNITION / ELECTRICS: battery, looms, rough road sensor
# =================================================================================================
BC, BROT = Vector((0.340, 0.457, 0.592)), 23.3        # from the four lid corners
BL, BW, BH = 0.252, 0.175, 0.186
BM = Matrix.Translation(BC) @ Matrix.Rotation(math.radians(BROT), 4, "Z")


def bw(x, y, z):
    return BM @ Vector((x, y, z))


P = k.Part("Battery", "Ignition_Electrics", source=k.PHOTO, note=(
    "12 V, about 55-60 Ah, 242 x 175 x 190 mm, terminals on the outer (wing) side: MINUS at the front, PLUS at the rear under "
    "the black cover. Before any work on the immobiliser, ECU or airbag take off the MINUS clamp first (10 mm) and put it on last"),
    faults="Below 12.4 V at rest = charge it; below 9.6 V while cranking = worn out, and a weak battery also makes the "
           "immobiliser fail to read the key. White-green crust on the clamps = bad contact.")
P.loft([rr(0, 0, w, h, z, 12, 56) for w, h, z in ((BL - 0.004, BW - 0.004, 0), (BL, BW, 0.004), (BL, BW, 0.010), (BL - 0.012, BW - 0.010, 0.018), (BL - 0.012, BW - 0.010, 0.142),
                                                   (BL - 0.002, BW - 0.002, 0.146), (BL, BW, 0.150), (BL, BW, 0.172), (BL - 0.004, BW - 0.004, 0.176))], BLACK, sharp=30)
# lid as in the photos: big smooth field, label pad beside it, folded handle across, second field at the front; terminals in recesses
for xa, xb, ya, yb, zt in ((-0.118, 0.0140, -0.070, 0.0140, 0.1885), (-0.050, 0.0140, 0.0165, 0.0640, 0.1880), (0.0440, 0.1140, -0.070, 0.0300, 0.1860)):
    P.loft([[Vector((x, y, z)) for x, y in k.round_poly([(xa + i, ya + i), (xb - i, ya + i), (xb - i, yb - i), (xa + i, yb - i)], 0.005, 4)] for i, z in ((0, 0.174), (0.001, zt - 0.002), (0.003, zt))], BLACK, sharp=30)
for ya, xa, xb, zt in ((-0.0440, -0.116, 0.012, 0.1887), (-0.0440, 0.046, 0.112, 0.1862)):          # engraved line of the plug strip
    P.box(((xa + xb) / 2, ya, zt - 0.0003), (xb - xa, 0.0012, 0.0010), M.wire_black)
hb = [(0.0160, -0.076, 0.181), (0.0230, -0.074, 0.1880), (0.0290, -0.060, 0.1890), (0.0290, 0.0, 0.1890), (0.0290, 0.052, 0.1890), (0.0230, 0.069, 0.1880), (0.0130, 0.074, 0.181)]
P.tube(hb, 0.0040, BLACK, 6, 4)                     # handle
P.box((0.0290, -0.004, 0.1880), (0.0150, 0.112, 0.0050), BLACK, 0.002)
P.box((0.0360, -0.004, 0.1790), (0.0100, 0.140, 0.0080), BLACK, 0.002)
P.box((-0.0135, 0.0400, 0.1882), (0.053, 0.040, 0.0006), M.wire_black)
for i in range(3):                                  # warning pictograms: three round, three triangular
    x = -0.0310 + i * 0.0170
    q = (x, 0.0310, 0.1885)
    P.cyl(q, (x, 0.0310, 0.1888), 0.0074, BLUE if i == 1 else M.label_white, seg=20)
    P.box((x, 0.0310, 0.1889), (0.0070, 0.0025, 0.0003), M.label_white if i == 1 else M.wire_black, rot=(0, 0, 40))
    q = (x, 0.0485, 0.1885)
    if i == 1:
        P.cyl(q, (x, 0.0485, 0.1888), 0.0074, BLUE, seg=20)
        P.box((x, 0.0485, 0.1889), (0.0070, 0.0025, 0.0003), M.label_white, rot=(0, 0, -30))
    else:
        P.extrude([(0.0080, 0), (-0.0060, 0.0082), (-0.0060, -0.0082)], q, (0, 0, 1), 0.0003, M.label_white, up=(-1, 0, 0))
        P.box((x + 0.001, 0.0485, 0.1889), (0.0055, 0.0020, 0.0003), M.wire_black)
POSTS = ((-0.096, 0.056), (0.098, 0.052))
for x, y in POSTS:
    P.lathe((x, y, 0.174), (0, 0, 1), [(0.016, 0), (0.016, 0.003), (0.0095, 0.004), (0.0088, 0.021), (0, 0.021)], LEAD, 24)
P.box((0, -BW / 2 - 0.0004 + 0.0052, 0.085), (0.150, 0.0008, 0.090), M.wire_black)
P.text("12V  55Ah", (0.02, -BW / 2 + 0.0042, 0.10), (0, -1, 0), (0, 0, 1), 0.022, M.label_white)
P.text("480A (EN)", (0.02, -BW / 2 + 0.0042, 0.07), (0, -1, 0), (0, 0, 1), 0.013, M.label_white)
P.transform(BM)
P.done()

P = k.Part("Battery_tray", "Ignition_Electrics", source=MIX, note=(
    "steel tray on the left side member, with the hold-down plate gripping the bottom lip of the battery (one M8 bolt, 13 mm)"),
    faults="Acid rust: check the paint under the battery. Loose hold-down = battery moves and shorts on the bonnet.")
out = k.round_poly([(-0.123, -0.082), (0.129, -0.082), (0.129, 0.080), (-0.123, 0.080)], 0.015)
P.loft([[Vector((x, y, z)) for x, y in out] for z in (-0.0045, -0.0008)], PAINT)
P.box((-0.127, 0, 0.004), (0.003, 0.150, 0.016), PAINT, 0.001)
P.box((0.02, -0.0865, 0.008), (0.070, 0.004, 0.026), PAINT, 0.001)
P.bolt((0.02, -0.0886, 0.012), (0, -1, 0), 0.008, RUST)
P.transform(BM)
for x in (0.305, 0.385):
    P.box((x, 0.480, 0.494), (0.030, 0.050, 0.186), PAINT, 0.004)
P.done()


def clamp_terminal(P, x, y, mat):
    P.lathe((x, y, 0.178), (0, 0, 1), [(0.0092, 0), (0.0145, 0), (0.0145, 0.0125), (0.0092, 0.0125)], mat, 24, True)


P = k.Part("Battery_cable_minus", "Ignition_Electrics", source=k.PHOTO, note=(
    "earth: minus clamp (10 mm nut) -> body stud on the front panel, second branch to the gearbox. THE one to disconnect first"),
    faults="Rusty body stud or a cable corroded under the insulation: dim lights, slow cranking, strange sensor values and "
           "immobiliser errors. Voltage drop minus post - engine while cranking must stay below 0.3 V.")
x, y = POSTS[1]
clamp_terminal(P, x, y, LEAD)
P.box((x + 0.020, y - 0.002, 0.184), (0.022, 0.014, 0.010), LEAD, 0.002)
P.box((x - 0.004, y + 0.017, 0.184), (0.012, 0.014, 0.011), BRASSO, 0.002)
P.bolt((x + 0.003, y + 0.019, 0.184), (1, 0, 0), 0.006, BRASSO, stud=0.012)
P.transform(BM)
a = bw(x + 0.024, y - 0.003, 0.184)
STUD = Vector((0.5520, 0.4720, 0.7925))
P.tube([a, (0.4530, 0.5450, 0.7760), (0.4740, 0.5270, 0.7500), (0.4900, 0.4860, 0.7350), (0.4960, 0.4390, 0.7230), (0.4750, 0.4000, 0.7060), (0.4420, 0.3700, 0.6700), (0.4250, 0.3600, 0.5950), (0.3900, 0.3520, 0.5150), (0.330, 0.340, 0.498), (0.250, 0.330, 0.485), (0.190, 0.320, 0.470)], 0.0080, RUBBER, 8, 14)
P.tube([a + Vector((0.004, 0, 0)), (0.4530, 0.5450, 0.7760), (0.4740, 0.5270, 0.7500)], 0.0096, TAPE, 6, 14)
P.tube([(0.4740, 0.5270, 0.7600), (0.4940, 0.4900, 0.7440), (0.5140, 0.4620, 0.7420), (0.5290, 0.4560, 0.7560), (0.5280, 0.4640, 0.7800), (0.5370, 0.4750, 0.7950), STUD + Vector((0, 0, 0.0035))], 0.0040, RUBBER, 8, 12)
P.cyl(STUD, STUD + Vector((0, 0, 0.0025)), 0.010, BRASSO, seg=20)
P.cyl(STUD + Vector((0, 0, 0.002)), STUD + Vector((0, 0, 0.009)), 0.0072, RUSTCAST, seg=6)
P.cyl(STUD, STUD + Vector((0, 0, 0.022)), 0.0040, M.steel, seg=12)
P.box(STUD + Vector((-0.004, 0.014, 0.004)), (0.018, 0.008, 0.009), BLACK, 0.001)
P.done()

P = k.Part("Battery_cable_plus", "Ignition_Electrics", source=k.PHOTO, note=(
    "plus clamp under the hinged black cover: thick cable to the starter and alternator, thinner one into the main harness "
    "and the fuse box. Never let a spanner bridge it to the body"),
    faults="Crust under the cover, insulation chafed on the gearbox = short circuit and fire.")
x, y = POSTS[0]
clamp_terminal(P, x, y, LEAD)
P.box((x - 0.018, y, 0.184), (0.020, 0.014, 0.010), LEAD, 0.002)
P.bolt((x + 0.004, y + 0.016, 0.184), (1, 0, 0), 0.006, BRASSO, stud=0.010)
P.box((x - 0.012, y - 0.001, 0.2030), (0.046, 0.074, 0.018), TAPEBOX, 0.003, rot=(0, -8, 12))
P.box((x - 0.034, y - 0.006, 0.190), (0.006, 0.074, 0.030), TAPEBOX, 0.002, rot=(0, 0, 12))
P.transform(BM)
a = bw(x - 0.034, y - 0.018, 0.186)
P.tube([a + Vector((0.006, 0.002, 0)), a + Vector((-0.014, -0.012, 0)), a + Vector((-0.022, -0.030, -0.004))], 0.0078, TAPE, 6, 14)
P.corrugated([a + Vector((-0.018, -0.024, -0.002)), a + Vector((-0.024, -0.050, -0.010)), (0.150, 0.400, 0.735), (0.138, 0.385, 0.665), (0.110, 0.365, 0.622), (0.080, 0.330, 0.596), (0.055, 0.290, 0.565)], 0.0092, BLACK, 0.0045)
tie(P, (0.1470, 0.396, 0.715), (0.0, 0.4, 0.9), 0.0095, (-0.5, 0, 1))
P.done()

P = k.Part("Main_harness", "Ignition_Electrics", source=MIX, note=(
    "main harness: fuse box -> bulkhead grommet -> along the left side of the bay -> battery, MAF, lamps. In corrugated tubes "
    "with cable ties"), faults="Bulkhead grommet and connectors on the engine side: damp and corrosion, dropouts.")
P.tube([(-0.76, 0.66, 0.66), (-0.62, 0.68, 0.76), (-0.50, 0.655, 0.735), (-0.405, 0.610, 0.695)], 0.012, BLACK, 8, 12)
P.lathe((-0.401, 0.608, 0.694), (0.9, -0.4, -0.35), [(0.012, 0), (0.026, 0), (0.026, 0.005), (0.016, 0.018), (0.012, 0.018)], RUBBER, 22, True)
P.corrugated([(-0.405, 0.610, 0.695), (-0.330, 0.575, 0.668), (-0.240, 0.548, 0.655), (-0.160, 0.462, 0.622), (-0.060, 0.424, 0.612), (0.040, 0.392, 0.655), (0.100, 0.392, 0.680)], 0.0105, BLACK, 0.005)
P.corrugated([(0.100, 0.392, 0.680), (0.160, 0.375, 0.715), (0.215, 0.340, 0.745), (0.2600, 0.3120, 0.7800), (0.2630, 0.3150, 0.8150), (0.2620, 0.3000, 0.8450), (0.2610, 0.2760, 0.8580), (0.2610, 0.2520, 0.8580)], 0.0078, BLACK, 0.004)
P.tube([(0.100, 0.392, 0.680), (0.110, 0.378, 0.668), (0.115, 0.366, 0.650)], 0.011, STRAP, 5, 10)
P.corrugated([(0.040, 0.392, 0.655), (0.140, 0.372, 0.590), (0.240, 0.345, 0.545), (0.330, 0.335, 0.550), (0.425, 0.335, 0.530), (0.470, 0.350, 0.522)], 0.0085, BLACK, 0.005)
for q, d in (((-0.240, 0.548, 0.655), (1, -0.6, 0)), ((-0.060, 0.424, 0.612), (1, -0.3, 0)), ((0.075, 0.3925, 0.6690), (1, 0, 0.4))):
    tie(P, q, d, 0.0110)
P.done()

P = k.Part("Harness_front", "Ignition_Electrics", source=MIX, note=(
    "front harness under the rear edge of the front panel: headlamps, indicators, headlamp levellers, fan, horn"),
    faults="Connectors behind the headlamps corrode: dim or dead lamp, fan not running.")
P.corrugated([(0.470, 0.350, 0.522), (0.500, 0.325, 0.518), (0.552, 0.295, 0.540), (0.580, 0.270, 0.630), (0.575, 0.225, 0.715), (0.575, 0.100, 0.728), (0.575, -0.150, 0.728), (0.572, -0.270, 0.715), (0.555, -0.360, 0.690), (0.530, -0.440, 0.690), (0.510, -0.500, 0.700), (0.480, -0.560, 0.705)], 0.0075, BLACK, 0.005, seg=10)
for q, z in (((0.5390, 0.3900, 0.6560), 0.680), ((0.520, -0.470, 0.694), 0.700)):      # branches to the headlamp plugs
    sy = 1 if q[1] > 0 else -1
    P.tube([q, (0.506, sy * 0.435, z), (0.516, sy * 0.470, 0.700), (0.518, sy * 0.474, 0.708)], 0.005, BLACK, 6, 8)
    P.box((0.520, sy * 0.474, 0.716), (0.020, 0.028, 0.020), BLACK, 0.002)
P.tube([(0.5400, 0.3530, 0.6550), (0.5380, 0.3830, 0.6560), (0.5270, 0.4080, 0.6560), (0.5080, 0.4600, 0.6550), (0.4880, 0.5210, 0.6500), (0.4640, 0.5830, 0.6450)], 0.0130, TAPE, 8, 16)
P.tube([(0.5400, 0.3530, 0.6550), (0.5260, 0.3150, 0.6480), (0.4800, 0.2600, 0.6300), (0.4200, 0.1950, 0.6150), (0.3850, 0.1450, 0.6050), (0.4000, 0.1150, 0.5980), (0.4330, 0.0880, 0.5950), (0.4870, 0.0420, 0.5900), (0.5120, 0.0070, 0.5800), (0.5300, -0.0300, 0.5400)], 0.0130, TAPE, 8, 16)
tie(P, (0.4870, 0.0420, 0.5900), (0.6, -0.7, 0), 0.0135, (-0.4, -0.3, 1), 0.05)
for y in (0.20, -0.02, -0.25):
    tie(P, (0.5755, y, 0.7275), (0, 1, 0), 0.008, (-1, 0, 0.6), 0.028)
P.done()

SX, SY, SZ = 0.0720, 0.4240, 0.7925
P = k.Part("Sensor_rough_road", "Ignition_Electrics", source=k.PHOTO, note=(
    "rough road sensor Bosch 0 273 101 021 (accelerometer) on a bracket at the left strut tower. On a bumpy road it tells the "
    "ECU to ignore crankshaft speed jitter, so that misfire detection does not raise a false alarm. Euro 3 cars only"),
    faults="Broken plug or wire = code for the rough road sensor, no effect on how the car drives. Not related to the immobiliser.")
P.box((SX - 0.002, SY + 0.022, SZ - 0.010), (0.046, 0.054, 0.0025), M.alu_dirty, 0.0008)
P.box((SX - 0.004, SY + 0.048, SZ - 0.024), (0.040, 0.0025, 0.030), M.alu_dirty, 0.0008)
pent = k.round_poly([(0.026, -0.022), (0.026, 0.022), (-0.010, 0.030), (-0.030, 0.010), (-0.030, -0.010), (-0.010, -0.030)], 0.006)
P.extrude(pent, (SX, SY, SZ - 0.0085), (0, 0, 1), 0.008, BLACK, up=(-1, 0, 0), bevel=0.001)
P.box((SX - 0.006, SY, SZ + 0.006), (0.036, 0.040, 0.013), BLACK, 0.002)
P.text("BOSCH", (SX - 0.014, SY - 0.003, SZ + 0.0125), (0, 0, 1), (-1, 0, 0), 0.0085, M.label_white, 0.0002)
P.text("0 273 101 021", (SX - 0.0055, SY, SZ + 0.0125), (0, 0, 1), (-1, 0, 0), 0.0052, M.label_white, 0.0002)
P.box((SX + 0.001, SY, SZ + 0.0127), (0.005, 0.032, 0.0004), M.label_white)
P.text("Made in Spain", (SX + 0.0070, SY, SZ + 0.0125), (0, 0, 1), (-1, 0, 0), 0.0042, M.label_white, 0.0002)
P.bolt((SX + 0.020, SY, SZ - 0.0005), (0, 0, 1), 0.006, BRASSO)
P.box((SX - 0.036, SY - 0.003, SZ + 0.004), (0.026, 0.026, 0.018), BLACK, 0.002)
P.box((SX - 0.038, SY - 0.003, SZ + 0.014), (0.018, 0.012, 0.004), BLACK, 0.001)
P.corrugated([(SX - 0.048, SY - 0.004, SZ + 0.004), (SX - 0.066, SY - 0.016, SZ + 0.002), (SX - 0.062, SY - 0.034, SZ - 0.018), (SX - 0.040, SY - 0.026, SZ - 0.055), (0.0330, 0.4020, 0.7050), (0.0420, 0.3950, 0.6640)], 0.0052, BLACK, 0.004)
P.done()


# =================================================================================================
# COOLING: expansion tank, radiator, fan   +  washer tank (Body)
# =================================================================================================
P = k.Part("Washer_tank", "Body", source=k.PHOTO, note=(
    "windscreen washer tank, yellowed PE, tucked between the left wing and the battery above the wheel housing; pump with plug "
    "sits in the rubber collar at the front, filler cap at the rear. Pulls up and out after the battery is moved"),
    faults="Frozen plain water splits it; pump does not hum = fuse or plug; leaks at the pump collar.")


def tank_sec(x, top, bot, yin_up, yin_lo, yo=0.6805):
    pts = [(yo, bot), (yo, top), (yin_up, top), (yin_up, min(0.722, top - 0.020)), (yin_lo, min(0.704, top - 0.040)), (yin_lo, bot)]
    q = k.round_poly(pts, 0.016, 5)
    return [Vector((x, a, b)) for a, b in q]


secs = [(0.140, 0.838, 0.745, 0.534, 0.606), (0.147, 0.850, 0.735, 0.516, 0.606), (0.166, 0.853, 0.730, 0.508, 0.606), (0.205, 0.848, 0.712, 0.509, 0.606), (0.225, 0.836, 0.700, 0.516, 0.606), (0.245, 0.806, 0.685, 0.546, 0.607), (0.262, 0.792, 0.670, 0.553, 0.608),
        (0.320, 0.783, 0.610, 0.562, 0.610), (0.375, 0.776, 0.570, 0.584, 0.612), (0.395, 0.764, 0.565, 0.590, 0.614), (0.412, 0.746, 0.570, 0.594, 0.616), (0.440, 0.740, 0.590, 0.600, 0.620), (0.448, 0.728, 0.610, 0.610, 0.625)]
P.loft([tank_sec(*q) for q in secs], WHITE, sharp=60)
cx, cy = 0.170, 0.596
P.lathe((cx, cy, 0.8500), (0, 0, 1), [(0.027, 0), (0.027, 0.004), (0.031, 0.004), (0.031, 0.0135), (0.0285, 0.0165), (0.018, 0.0175), (0.016, 0.016), (0, 0.016)], WHITE, 40)
for i in range(36):
    a = 2 * math.pi * i / 36
    P.box((cx + 0.0312 * math.cos(a), cy + 0.0312 * math.sin(a), 0.8585), (0.0022, 0.0022, 0.009), WHITE, rot=(0, 0, math.degrees(a)))
px, py = 0.330, 0.622                              # pump in its rubber collar on the step
P.lathe((px, py, 0.7800), (0, 0, 1), [(0.0275, 0), (0.0275, 0.007), (0.0250, 0.010), (0.0215, 0.010), (0.0205, 0.004), (0.0195, 0.004), (0.0, 0.004)], STRAP, 36)
P.lathe((px, py, 0.7840), (0, 0, 1), [(0.0185, 0), (0.0185, 0.010), (0.0170, 0.012), (0, 0.012)], M.alu_dirty, 30)
P.box((px + 0.004, py + 0.003, 0.8010), (0.032, 0.018, 0.014), BLACK, 0.004, rot=(0, 0, 25))
P.lathe((0.4140, 0.6470, 0.7480), (0, 0, 1), [(0.0170, -0.02), (0.0170, 0.003), (0.0150, 0.006), (0.0135, 0.0060), (0.0125, 0.0040), (0.0, 0.0050)], TAPE, 30)     # grey plug on the low front end
P.loft([[Vector((x, 0.5080 + o, z)) for x, z in k.round_poly([(0.178, 0.742), (0.192, 0.742), (0.192, 0.835), (0.178, 0.835)], 0.006, 4)] for o in (-0.006, 0.012)], WHITE, sharp=30)            # upright rib on the inner side
P.tube([(px + 0.018, py + 0.004, 0.800), (0.3620, 0.6170, 0.8010), (0.3830, 0.5980, 0.7920), (0.4200, 0.5870, 0.7700), (0.4560, 0.5890, 0.7400), (0.4760, 0.6000, 0.7000), (0.4700, 0.6100, 0.6500)], 0.0055, RUBBER, 8, 12)
P.lathe((0.340, 0.6080, 0.660), (0, -1, 0), [(0, 0.004), (0.006, 0.004), (0.010, 0.001), (0.011, -0.003)], STRAP, 18)
P.done()

P = k.Part("Expansion_tank", "Cooling", source=k.PHOTO, note=(
    "coolant expansion tank in the left rear corner behind the strut tower, aged to amber. Black cap = pressure valve (about "
    "1.1 bar), white cap = level sensor. Level between MIN and MAX with a cold engine. Never open hot"),
    faults="Cracks along the seam, sticking cap valve = burst tank or hoses; level falling without a leak = head gasket. "
           "Brown sludge = old coolant.")
ex = [(0.470, 0.806, 0.860, -0.226, -0.128), (0.474, 0.800, 0.868, -0.231, -0.122), (0.486, 0.796, 0.873, -0.234, -0.118), (0.498, 0.784, 0.874, -0.235, -0.117), (0.508, 0.752, 0.874, -0.235, -0.132),
      (0.522, 0.744, 0.874, -0.236, -0.146), (0.560, 0.742, 0.874, -0.240, -0.148), (0.640, 0.742, 0.872, -0.240, -0.142), (0.662, 0.748, 0.867, -0.236, -0.128), (0.676, 0.762, 0.855, -0.228, -0.138)]


def ex_sec(y, z0, z1, x0, x1):
    q = k.round_poly([(x0, z0), (x1, z0), (x1, z1), (x0, z1)], 0.034 if z1 - z0 > 0.085 else 0.026, 7)
    return [Vector((a, y, b)) for a, b in q]


P.loft([ex_sec(*q) for q in ex], AMBER, sharp=60)
P.tube([(-0.1465, y, 0.815) for y in (0.545, 0.58, 0.625)], 0.0022, AMBER, 2, 6)
P.lathe((-0.165, 0.531, 0.8700), (0, 0, 1), [(0.028, 0), (0.028, 0.012), (0.0255, 0.014), (0.0255, 0.017), (0.022, 0.019), (0, 0.019)], WHITE, 36)
P.box((-0.165, 0.528, 0.894), (0.008, 0.024, 0.014), WHITE, 0.001)
P.box((-0.165, 0.501, 0.897), (0.015, 0.036, 0.013), BLACK, 0.002, rot=(0, 0, 4))
P.lathe((-0.175, 0.612, 0.8700), (0, 0, 1), [(0.026, 0), (0.026, 0.004), (0.0315, 0.005), (0.0315, 0.024), (0.029, 0.028), (0.020, 0.029), (0.018, 0.026), (0, 0.026)], BLACK, 36)
for i in range(12):
    a = 2 * math.pi * i / 12
    P.box((-0.175 + 0.032 * math.cos(a), 0.612 + 0.032 * math.sin(a), 0.885), (0.004, 0.007, 0.018), BLACK, 0.001, rot=(0, 0, math.degrees(a)))
P.cyl((-0.150, 0.474, 0.850), (-0.148, 0.456, 0.852), 0.0070, AMBER, seg=16)
P.cyl((-0.224, 0.664, 0.856), (-0.236, 0.672, 0.864), 0.0060, AMBER, seg=16)
P.cyl((-0.200, 0.560, 0.746), (-0.200, 0.558, 0.722), 0.0095, AMBER, seg=16)
P.done()

EH, ER = Vector((-0.0850, 0.3300, 0.6480)), L.EXPANSION_HOSE[1]
P = k.Part("Hoses_expansion_tank", "Cooling", source=MIX, note=(
    "three hoses of the expansion tank: thick one from the bottom to the pump pipe (filling), two thin vent hoses from the "
    "radiator and the heater"), faults="Hard, swollen or cracked ends; white or green traces at the clamps = slow coolant loss; a blocked vent hose = air lock, cold heater.")
P.tube([(-0.200, 0.558, 0.732), (-0.199, 0.552, 0.710), (-0.194, 0.530, 0.685), (-0.176, 0.490, 0.662), (-0.150, 0.455, 0.652), (-0.115, 0.415, 0.650), (-0.094, 0.370, 0.650), EH], ER, RUBBER, 8, 16)
P.clamp((-0.1995, 0.5565, 0.722), (0, 0, 1), ER + 0.0003, M.alu_dirty, 0.008, (0.5, -1, 0))
P.tube([(-0.148, 0.460, 0.8520), (-0.140, 0.444, 0.852), (-0.110, 0.420, 0.840), (-0.088, 0.395, 0.810), (-0.075, 0.360, 0.770), (-0.060, 0.300, 0.720), (-0.040, 0.240, 0.680)], 0.0088, RUBBER, 8, 14)
P.clamp((-0.1450, 0.4520, 0.852), (-0.4, 1, 0), 0.0091, M.alu_dirty, 0.007)
P.tube([(-0.232, 0.670, 0.8610), (-0.250, 0.676, 0.876), (-0.280, 0.676, 0.880), (-0.340, 0.668, 0.862), (-0.375, 0.655, 0.800), (-0.385, 0.640, 0.720)], 0.0080, RUBBER, 8, 14)
tie(P, (-0.0800, 0.3730, 0.7850), (0.4, -0.8, -0.9), 0.0090, (0.6, -1, 0), 0.05)
P.done()

P = k.Part("Radiator", "Cooling", source="core 560 x 340 x 34 mm: catalogue data used in L2 (Nissens listing); tanks and fins estimated, position from L2", note=(
    "aluminium radiator with plastic side tanks (OE 21101301012), hidden low in front. Drain plug at the bottom; upper and "
    "lower hose on the left tank"), faults="Cracked plastic tank at the hose neck, clogged fins; overheating in queues.")
RL, RH = Vector(L.RADIATOR[0]), Vector(L.RADIATOR[1])
P.box((RL + RH) / 2, (0.016, 0.560, 0.325), M.steel_dark)
for i in range(29):
    P.box((0.658, 0, 0.315 + i * 0.01105), (0.030, 0.556, 0.0022), M.alu_dirty)
for i in range(80):
    P.box((0.658, -0.273 + i * 0.0069, 0.470), (0.024, 0.0007, 0.315), M.alu_dirty)
for z in (0.303, 0.637):
    P.box((0.658, 0, z), (0.034, 0.560, 0.006), M.alu_dirty, 0.001)
for sy in (-1, 1):
    P.box((0.654, sy * 0.303, 0.4575), (0.040, 0.044, 0.330), BLACK, 0.007)
    for i in range(9):
        P.box((0.654, sy * 0.303, 0.33 + i * 0.034), (0.043, 0.047, 0.003), BLACK, 0.0008)
for z in (0.603, 0.335):                            # necks, 32 mm; the hoses of Powertrain_L3 end on them
    P.box((0.652, 0.265, z), (0.024, 0.062, 0.042), BLACK, 0.005)
    P.cyl((0.650, 0.2460, z), (0.622, 0.2440, z), 0.0150, BLACK, seg=24)
P.lathe((0.632, -0.303, 0.33), (-1, 0, 0), [(0.008, 0), (0.008, 0.008), (0.012, 0.009), (0.012, 0.015), (0, 0.015)], BLACK, 16)
P.done()

FX, FR = 0.612, 0.142
P = k.Part("Fan_cover", "Cooling", source=EST, note="fan shroud, bolted to the radiator with 4 screws; comes out upwards together with the fan", faults="Broken corners: the fan vibrates and touches.")
ringp = [(0.151 * math.cos(2 * math.pi * i / 48), 0.151 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
P.extrude(k.round_poly([(-0.160, -0.185), (0.160, -0.185), (0.160, 0.185), (-0.160, 0.185)], 0.02), (0.634, 0, 0.470), (-1, 0, 0), 0.003, BLACK, up=(0, 0, 1), holes=(ringp,))
P.lathe((0.634, 0, 0.470), (-1, 0, 0), [(0.151, 0), (0.154, 0), (0.154, 0.044), (0.151, 0.044)], BLACK, 48, True)
for i in range(4):
    a = math.radians(45 + 90 * i)
    P.tube([(0.592, 0.030 * math.cos(a), 0.470 + 0.030 * math.sin(a)), (0.592, 0.152 * math.cos(a), 0.470 + 0.152 * math.sin(a))], 0.0045, BLACK, smooth=False)
P.done()

P = k.Part("Fan", "Cooling", source=EST, note="electric fan behind the radiator, switched by the ECU through a relay at about 100-105 deg C. Test: unplug the coolant sensor with ignition on - the fan must start",
           faults="Does not run (relay, fuse, motor, plug) = overheating in queues. Runs at once with a cold engine = coolant sensor circuit open.")
P.lathe((0.630, 0, 0.470), (-1, 0, 0), [(0, 0), (0.040, 0), (0.046, 0.006), (0.046, 0.026), (0.040, 0.030), (0, 0.030)], BLACK, 32)
P.lathe((0.601, 0, 0.470), (-1, 0, 0), [(0.034, 0), (0.034, 0.030), (0.030, 0.036), (0.010, 0.038), (0, 0.038)], M.steel_dark, 28)
for i in range(8):
    a = 2 * math.pi * i / 8 + 0.12 * (i % 2)
    R = Matrix.Rotation(a, 4, "X")
    P.sheet(lambda u, v, R=R: Vector((0.616, 0, 0.470)) + R @ Vector(((v - 0.5) * 0.026 * (1 - 0.35 * u), (v - 0.5) * (0.040 + 0.035 * u) + 0.018 * u * u, 0.042 + (FR - 0.042) * u)), 5, 3, BLACK, 0.002)
P.done()


# =================================================================================================
# BRAKES
# =================================================================================================
BY = 0.420                                          # built where Chassis_L3 has it, then moved to the measured place
BMV = Vector((0.1110, -0.1550, 0.0980))
BMT = Matrix.Translation(BMV)
P = k.Part("Brake_master_cylinder", "Brakes", source=k.PHOTO, note=(
    "tandem master cylinder on the front of the booster, two diagonal circuits; four pipes (10-11 mm flare nuts). The big zinc "
    "hex at the front is the end plug - do not undo it in the car"),
    faults="Worn seals: the pedal slowly sinks while held, fluid falls without a visible leak (it runs into the booster). "
           "Rusty flare nuts round off: use a flare spanner.")
P.lathe((-0.282, BY, 0.720), (1, 0, 0), [(0, 0), (0.026, 0), (0.026, 0.008), (0.020, 0.012), (0.0195, 0.060), (0.0215, 0.062), (0.0215, 0.075), (0.0195, 0.077), (0.0195, 0.125), (0.0225, 0.128), (0.0225, 0.168), (0.019, 0.171), (0, 0.171)], RUSTCAST, 32)
P.box((-0.277, BY, 0.720), (0.010, 0.100, 0.034), RUSTCAST, 0.004)
for sy in (-1, 1):
    P.bolt((-0.272, BY + sy * 0.041, 0.720), (1, 0, 0), 0.008, M.alu_dirty, stud=0.006)
P.cyl((-0.111, BY, 0.720), (-0.105, BY, 0.720), 0.0215, ZINC, seg=28)
P.cyl((-0.106, BY, 0.720), (-0.090, BY, 0.720), 0.0200, ZINC, seg=6)
P.lathe((-0.091, BY, 0.720), (1, 0, 0), [(0.0168, 0), (0.0150, 0.002), (0, 0.002)], ZINC, 24)
for x, sy in ((-0.178, -1), (-0.178, 1), (-0.111, -1), (-0.111, 1)):    # outlets, in pairs opposite each other as in the photo
    P.cyl((x, BY, 0.722), (x, BY + sy * 0.0260, 0.722), 0.0125, RUSTCAST, seg=20)
    P.cyl((x, BY + sy * 0.0255, 0.722), (x, BY + sy * 0.0340, 0.722), 0.0065, M.alu_dirty, seg=6)
for x in (-0.165, -0.235):
    P.lathe((x, BY, 0.732), (0, 0, 1), [(0.014, 0), (0.014, 0.004), (0.010, 0.006), (0, 0.006)], RUBBER, 20)
P.transform(BMT)
P.done()

P = k.Part("Reservoir_brake_fluid", "Brakes", source=k.PHOTO, note=(
    "brake fluid reservoir (DOT 4), greenish, with level float switch in the cap; plug with two brown-black wires. The clutch "
    "of this car is worked by a cable, so the fluid here is for the brakes only"),
    faults="Falling level = worn pads or a leak. Fluid absorbs water: change every 2 years. Spilled fluid strips paint; the "
           "level lamp also lights with a broken plug wire.")
rx = -0.192
P.loft([rr(rx, BY, w, h, z, p, 44) for w, h, z, p in ((0.098, 0.058, 0.748, 5), (0.106, 0.068, 0.752, 5), (0.112, 0.076, 0.776, 5), (0.113, 0.077, 0.780, 5))], GREEN)
P.loft([rr(rx, BY, w, h, z, p, 44) for w, h, z, p in ((0.119, 0.083, 0.780, 5), (0.119, 0.083, 0.7845, 5), (0.113, 0.077, 0.785, 5), (0.111, 0.075, 0.818, 5), (0.104, 0.068, 0.826, 4.5), (0.07, 0.04, 0.829, 4))], GREENISH, sharp=60)
P.lathe((rx - 0.016, BY, 0.826), (0, 0, 1), [(0.024, 0), (0.024, 0.006), (0.0275, 0.007), (0.0275, 0.022), (0.026, 0.024), (0.026, 0.028), (0.020, 0.030), (0, 0.030)], GREENISH, 36)
for i in range(24):
    a = 2 * math.pi * i / 24
    P.box((rx - 0.016 + 0.0277 * math.cos(a), BY + 0.0277 * math.sin(a), 0.8405), (0.0016, 0.0030, 0.013), GREENISH, rot=(0, 0, math.degrees(a)))
P.lathe((rx - 0.016, BY, 0.855), (0, 0, 1), [(0.0165, 0), (0.0165, 0.006), (0.0135, 0.012), (0.0125, 0.017), (0.0115, 0.018), (0.006, 0.016), (0, 0.016)], BLACK, 28)
P.box((rx + 0.014, BY - 0.004, 0.858), (0.034, 0.017, 0.013), BLACK, 0.003, rot=(0, 24, -8))
P.tube([(rx + 0.028, BY - 0.006, 0.852), (rx + 0.052, BY - 0.012, 0.834), (rx + 0.062, BY - 0.018, 0.800), (rx + 0.064, BY - 0.028, 0.757), (-0.150, BY - 0.040, 0.720), (-0.185, BY - 0.050, 0.700)], 0.0026, BLACK, 8, 8)
P.tube([(rx + 0.027, BY - 0.001, 0.852), (rx + 0.050, BY - 0.007, 0.836), (rx + 0.061, BY - 0.012, 0.802)], 0.0014, M.wire_orange, 8, 6)
P.transform(Matrix.Translation((BMV.x, BMV.y, 0.0790)))
P.done()

# booster, its bracket and the push rod: same shapes as in Chassis_L3, moved behind the measured master cylinder
P = k.Part("Brake_booster", "Brakes", source="L3 family shape; place from the photo of the master cylinder in front of it", note=(
    "vacuum booster 8 inch, two pressed shells with a crimped joint and a check valve in the front shell; hidden behind the felt partition, only the master cylinder looks out"),
    faults="Torn diaphragm or leaking check valve: hard pedal, hissing, high idle. Test: press the pedal 5 times with the engine off, hold it and start the engine - it must sink a little.")
P.lathe((-0.400, BY, 0.720), (1, 0, 0), [(0, 0), (0.060, 0), (0.066, 0.004), (0.098, 0.014), (0.1045, 0.028), (0.1050, 0.058), (0.1100, 0.0605), (0.1100, 0.0680), (0.1050, 0.0705), (0.1000, 0.084), (0.086, 0.100),
                                         (0.046, 0.112), (0.042, 0.119), (0, 0.120)], BLACK, 60)
P.cyl((-0.312, BY - 0.052, 0.776), (-0.296, BY - 0.053, 0.777), 0.0130, RUBBER, seg=24)
P.cyl((-0.297, BY - 0.053, 0.777), (-0.284, BY - 0.054, 0.778), 0.0085, BLACK, seg=20)
P.tube([(-0.286, BY - 0.054, 0.778), (-0.278, BY - 0.056, 0.782), (-0.276, BY - 0.066, 0.792), (-0.276, BY - 0.082, 0.800)], 0.0062, BLACK, 6, 14)
P.transform(BMT)
P.done()
P = k.Part("Bracket_brake_booster", "Brakes", source=EST, note="pressed bracket between the booster and the bulkhead; the push rod passes through it", faults="Loose nuts: the booster moves when braking, long pedal.")
for sy, sz in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
    q = Vector((-0.2900, 0.2650 + sy * 0.036, 0.8180 + sz * 0.036))
    P.loft([[Vector((x, q.y + sy * f + a, q.z + sz * f * 0.4 + b)) for a, b in ((0.012, 0.012), (-0.012, 0.012), (-0.012, -0.012), (0.012, -0.012))] for x, f in ((-0.2900, 0.0), (-0.3500, 0.003), (-0.4350, 0.010))], BLACK, sharp=30)
    P.bolt(q + Vector((-0.001, 0, 0)), (-1, 0, 0), 0.007, M.steel)
P.box((-0.2915, 0.2650, 0.8180), (0.004, 0.104, 0.104), BLACK, 0.001)
P.done()
P = k.Part("Pushrod_brake_pedal", "Brakes", source=EST, note="push rod from the brake pedal through the bulkhead to the booster, with rubber boot and lock nut. The photo puts the master cylinder at y = 0.265 m, so the brake pedal "
           "stands there too, right of the steering column; the rod ends on the pin of Pedal_brake (Interior_L3)",
           faults="Worn clevis pin or bush: click at the start of the pedal travel. Rod set too long: brakes drag and heat up.")
A0, A1 = Vector((-0.2890, 0.2650, 0.8180)), Vector((-0.5480, 0.2650, 0.7300))
P.cyl(A0, A1, 0.0050, M.steel, seg=14)
P.corrugated([A0, A0.lerp(A1, 0.08), A0.lerp(A1, 0.17)], 0.020, RUBBER, 0.010, 0.004, 20)
P.cyl(A0.lerp(A1, 0.93), A1, 0.0075, M.steel, seg=16)
P.done()

PX_ = BMV.x - 0.111, BMV.x - 0.178                   # x of the front and rear outlets
OUTL = {(f, s_): Vector((PX_[f], BY + BMV.y + s_ * 0.034, 0.820)) for f in (0, 1) for s_ in (-1, 1)}
HT = (-0.080, 0.565, 0.463)                         # hose end: HOSE_T of Chassis_L3
CHK = "Rust blisters under the coating, mainly at clips and unions: pipe bursts under hard braking. Use a slotted 10 mm pipe spanner, the nuts round off."


def rear_run(i):
    """Floor run and regulator end as in Chassis_L3."""
    d = 0.012 * (i - 1)
    last = [(-1.795, 0.608, 0.392), (-1.812, 0.608, 0.374), (-1.817, 0.5995, 0.365), (-1.817, 0.5795, 0.365)] if i == 1 else \
        [(-1.800, 0.612, 0.412), (-1.860, 0.604, 0.419), (-1.906, 0.580, 0.414), (-1.922, 0.560, 0.392), (-1.922, 0.555, 0.365), (-1.901, 0.555, 0.365)]
    return [(-0.325, 0.240 + d, 0.560), (-0.342, 0.200 + d, 0.500), (-0.342, 0.200 + d, 0.300), (-0.350, 0.200 + d, 0.215), (-0.390, 0.200 + d, 0.178), (-0.470, 0.200 + d, 0.172), (-1.000, 0.200 + d, 0.172), (-1.500, 0.200 + d, 0.172),
            (-1.570 + d, 0.215 + d, 0.176), (-1.610 + d, 0.270, 0.196), (-1.640 + d, 0.380, 0.222), (-1.665 + d, 0.500, 0.226), (-1.690 + d, 0.560 + d, 0.226), (-1.715 + d, 0.585 + d, 0.223), (-1.757, 0.600 + d, 0.224),
            (-1.777, 0.604 + d, 0.262), (-1.780, 0.606 + d, 0.340)] + last


for nm, key, pts in (
        ("Brake_piping_FL", (1, 1), [(-0.080, 0.340, 0.806), (-0.083, 0.372, 0.800), (-0.078, 0.401, 0.788), (-0.066, 0.424, 0.765), (-0.060, 0.430, 0.735), (-0.095, 0.432, 0.700), (-0.101, 0.440, 0.660), (-0.110, 0.470, 0.590), (-0.120, 0.510, 0.550), (-0.105, 0.535, 0.525), (-0.086, 0.556, 0.505), HT]),
        ("Brake_piping_FR", (0, 1), [(-0.004, 0.318, 0.815), (0.007, 0.329, 0.792), (0.019, 0.335, 0.772), (0.029, 0.370, 0.740), (0.043, 0.392, 0.700), (0.060, 0.414, 0.640), (0.020, 0.425, 0.590), (-0.120, 0.415, 0.565), (-0.300, 0.300, 0.590), (-0.330, 0.150, 0.590), (-0.335, -0.100, 0.585),
                                     (-0.300, -0.350, 0.590), (-0.190, -0.470, 0.585), (-0.105, -0.535, 0.525), (-0.086, -0.556, 0.505), (HT[0], -HT[1], HT[2])]),
        ("Brake_piping_rear_1", (0, -1), [(-0.004, 0.195, 0.820), (-0.010, 0.172, 0.804), (-0.010, 0.178, 0.780), (-0.005, 0.223, 0.770), (0.002, 0.291, 0.764), (0.007, 0.332, 0.758), (0.013, 0.376, 0.748), (0.022, 0.408, 0.728), (0.018, 0.418, 0.690), (0.004, 0.418, 0.600), (-0.100, 0.405, 0.575), (-0.262, 0.330, 0.590)] + rear_run(1)),
        ("Brake_piping_rear_2", (1, -1), [(-0.073, 0.198, 0.804), (-0.060, 0.176, 0.784), (-0.030, 0.186, 0.766), (-0.013, 0.227, 0.758), (0.003, 0.278, 0.752), (0.027, 0.334, 0.740), (0.034, 0.388, 0.730), (0.036, 0.408, 0.712), (0.034, 0.418, 0.680), (0.018, 0.414, 0.596), (-0.035, 0.396, 0.576), (-0.100, 0.408, 0.560), (-0.262, 0.342, 0.577)] + rear_run(2))):
    P = k.Part(nm, "Brakes", source="visible part from the photos of the real car; the rest as in Chassis_L3 (estimated)", note="brake pipe from the master cylinder " + {"FL": "to the front left hose", "FR": "across the bulkhead to the front right hose", "_1": "to the pressure regulator at the rear axle", "_2": "to the pressure regulator at the rear axle"}[nm[-2:]]
               + ", dirty black coated steel with a flare nut at each end", faults=CHK)
    o = OUTL[key]
    P.tube([o - Vector((0, key[1] * 0.006, 0)), o] + pts, 0.0032, RUBBER, 6, 10)
    P.done()

P = k.Part("Hose_loom_gearbox", "Ignition_Electrics", source=MIX, note="thick smooth protective tube that crosses above the gearbox from under the bellows to the left strut tower, held by a flat perforated strap; most likely the cable of the starter and the reversing lamp switch - follow it on the car",
           faults="Chafed where it touches the tower or the gearbox.")
P.tube([(-0.0350, 0.1900, 0.6500), (-0.0630, 0.2450, 0.6600), (-0.1000, 0.3250, 0.6700), (-0.1250, 0.3900, 0.6800), (-0.1550, 0.4600, 0.6920), (-0.1850, 0.4950, 0.7000)], 0.0125, RUBBER, 8, 16)
P.tube([(-0.0390, 0.2590, 0.6400), (-0.0550, 0.3080, 0.6480), (-0.0580, 0.3530, 0.6480), (-0.0500, 0.4000, 0.6300), (-0.0350, 0.4250, 0.5800), (-0.0100, 0.4200, 0.5300)], 0.0095, RUBBER, 8, 14)
P.sheet(lambda u, v: Vector((-0.1159, 0.3674, 0.7907)).lerp(Vector((-0.0736, 0.4289, 0.7449)), u) + Vector((0.0045 * (v - 0.5), 0.0, 0.0100 * (v - 0.5) - 0.012 * math.sin(math.pi * u))), 10, 1, STRAP, 0.0016)
for q in ((-0.1159, 0.3674, 0.7907), (-0.0736, 0.4289, 0.7449)):
    P.lathe(q, (0.5, 0.2, 0.8), [(0.0045, 0), (0.0085, 0), (0.0085, 0.002), (0.0045, 0.002)], STRAP, 16, True)
P.done()

# =================================================================================================
# CABLES, HEATER HOSES
# =================================================================================================
TC, TCR = Vector((0.5480, -0.1500, 0.6950)), 0.0098
P = k.Part("Cable_throttle_front", "Fuel_Intake", source=MIX, note=(
    "sheathed cable (accelerator) that comes over the cam cover, dives under the front panel and returns along the left side to "
    "the pedal. In a thick rubber sleeve where it crosses the engine"), faults="Frayed strands or a dry sheath: heavy pedal, idle does not settle after releasing it.")
P.tube([TC, (0.5580, -0.1200, 0.6820), (0.5600, -0.0500, 0.6740), (0.560, 0.080, 0.672), (0.560, 0.200, 0.672), (0.556, 0.290, 0.680), (0.551, 0.360, 0.684), (0.533, 0.440, 0.684), (0.510, 0.540, 0.676), (0.492, 0.600, 0.655)], TCR, RUBBER, 8, 14)
P.done()

P = k.Part("Cable_bonnet_release", "Body", source=EST, note="bonnet release cable: lock -> under the front panel -> left rail -> bulkhead -> lever under the dashboard on the driver's side",
           faults="Snaps at the lever end or seizes; oil it, a broken one means opening the bonnet from below.")
P.tube([(0.610, LOCK_Y - 0.036, 0.764), (0.598, LOCK_Y - 0.032, 0.742), (0.577, 0.010, 0.702), (0.577, 0.180, 0.700), (0.570, 0.290, 0.704), (0.560, 0.345, 0.704), (0.542, 0.420, 0.704), (0.520, 0.500, 0.700), (0.490, 0.575, 0.690), (0.460, 0.640, 0.725), (0.420, 0.6840, 0.775), (0.10, 0.6860, 0.822),
        (-0.12, 0.6860, 0.855), (-0.34, 0.686, 0.850), (-0.40, 0.680, 0.84), (-0.47, 0.670, 0.80)], 0.0030, BLACK, 7, 8)
P.done()

P = k.Part("Pipe_white_front", "Fuel_Intake", source=MIX, note=(
    "thin white plastic pipe at the right front of the bay, coming up beside the canister and going under the front panel, as in the "
    "photo; most likely the vent of the canister / purge line - follow it on the car to be sure"), faults="Brittle, breaks at the bends.")
P.tube([(0.5520, -0.4300, 0.6600), (0.5380, -0.4280, 0.7000), (0.5180, -0.4270, 0.7400), (0.4970, -0.4230, 0.7600), (0.4960, -0.4020, 0.7560), (0.5070, -0.3530, 0.7380), (0.5300, -0.3080, 0.7270), (0.5520, -0.2700, 0.7150), (0.5700, -0.2300, 0.7000), (0.5800, -0.1800, 0.6900)], 0.0042, WHITEOLD, 8, 10)
P.box((0.5480, -0.4300, 0.6650), (0.016, 0.018, 0.026), BLACK, 0.002)
P.done()

P = k.Part("Hose_brake_booster", "Brakes", source=MIX, note=(
    "vacuum hose: from the hose at the plenum (Hose_booster_plenum_side) to the check valve on the booster; pull the plastic valve out of "
    "the rubber bush, never twist it with pliers"), faults="Crack or loose fit: hissing, hard pedal, high or hunting idle.")
VB = Vector((-0.276, 0.338, 0.800)) + BMV
P.tube([(-0.0700, 0.1000, 0.7700), (-0.0800, 0.1300, 0.7820), (-0.1050, 0.1450, 0.8100), (-0.1350, 0.1500, 0.8500), (-0.1550, 0.1560, 0.8850), VB + Vector((0, -0.012, 0.005)), VB + Vector((0, 0.010, -0.004))], 0.0087, RUBBER, 10, 16)
P.clamp(VB + Vector((0, -0.006, 0.003)), (0, 1, -0.45), 0.0090, M.alu_dirty, 0.007, (0.4, 0, 1))
P.done()

P = k.Part("Heater_hoses_bulkhead", "Cooling", source=EST, note=(
    "heater pipes and hoses where they leave the bulkhead insulation, with rubber grommets; they continue to the thermostat (supply) and the "
    "pump pipe (return) as Hose_heater_supply / Hose_heater_return"), faults="Hose hardened at the clamp leaks onto the insulation - sweet smell, misted windows (or the leak is the heater inside).")
for y in (0.060, 0.120):                            # ends (-0.330, y + 0.040, 0.545): agreed with Powertrain_L3
    P.lathe((felt_x(0.63) + 0.014, y, 0.630), (1, 0, 0), [(0.0105, 0), (0.020, 0), (0.020, 0.004), (0.014, 0.012), (0.0105, 0.012)], RUBBER, 22, True)
    P.tube([(-0.445, y, 0.630), (-0.385, y, 0.632), (-0.345, y + 0.004, 0.632), (-0.312, y + 0.018, 0.612), (-0.308, y + 0.034, 0.578), (-0.330, y + 0.040, 0.545)], 0.0102, RUBBER, 8, 16)
    P.clamp((-0.380, y, 0.630), (1, 0, 0), 0.0105, M.alu_dirty, 0.008, (0, -0.4, 1))
P.done()


# =================================================================================================
# CHECKS, SAVE, RENDERS
# =================================================================================================
own = [o for o in bpy.data.objects if o.type == "MESH"]
print("OWN", len(own), "objects", sum(len(o.data.polygons) for o in own), "faces")
CTX = [("Body_L3.blend" if os.path.exists(os.path.join(k.ROOT, "parts", "Body_L3.blend")) else "Body_L2.blend", ["Body", "Lighting", "Glass"]), ("Chassis_L3.blend" if os.path.exists(os.path.join(k.ROOT, "parts", "Chassis_L3.blend")) else "Chassis_L2.blend", ["Front_axle", "Brakes", "Steering"])]
PT = "Powertrain_L3.blend" if os.path.exists(os.path.join(k.ROOT, "parts", "Powertrain_L3.blend")) else "Powertrain_L2.blend"
CTX.append((PT, ["Engine", "Cooling", "Fuel_Intake", "Ignition_Electrics", "Clutch_Gearbox", "Exhaust"]))
names = {o.name for o in own} | {n.strip() for o in own for n in o.get("replaces", "").split(",")}
k.save("Bay_L3.blend")
for f, sysn in CTX:
    k.load(f, sysn, True)
    print("CONTEXT", f)
bpy.context.view_layer.update()
import re  # noqa: E402
for o in [o for o in bpy.data.objects if o.name.startswith("ctx_")]:
    if re.sub(r"\.\d{3}$", "", o.name[4:]) in names or False:
        bpy.data.objects.remove(o, do_unlink=True)

if "check" in ARGS:
    for n, a, b in k.overlaps():
        print(f"HIT {n:5d} {a} | {b}")
    bon = next((o for o in bpy.data.objects if o.name.startswith("ctx_Bonnet") and "lock" not in o.name), None)
    if bon:
        ev = bon.evaluated_get(bpy.context.evaluated_depsgraph_get())
        inv = ev.matrix_world.inverted()
        for o in own:
            lo = 9
            for v in o.data.vertices:
                hit, p, _, _ = ev.ray_cast(inv @ (o.matrix_world @ v.co), Vector((0, 0, 1)))
                if hit and (p - inv @ v.co).z < lo:
                    lo, at_ = (p - inv @ v.co).z, v.co.copy()
            up_through = sum(1 for v in list(o.data.vertices)[::7] if ev.ray_cast(inv @ v.co, Vector((0, 0, -1)))[0])
            if lo < 0.012 or up_through:
                print(f"BONNET {o.name}: clearance {lo * 1000:.0f} mm, points above {up_through} at {tuple(round(q, 3) for q in at_)}")

HIDE = ("ctx_Bonnet", "ctx_Intake_piping", "ctx_Glass_w", "ctx_Bonnet_stay" , "ctx_Windscreen", "ctx_Roof", "ctx_Wiper", "ctx_Hood")
import photo_cameras as pc  # noqa: E402
v0 = pc.view("181910")
VIEWS = {"": (v0[0], v0[1], v0[2], (1300, 975), v0[3]),
         "_left": ((0.58, 0.30, 1.42), (0.02, 0.40, 0.74), 28, (1100, 825), (-1, 0.05, 0)),
         "_battery": ((0.62, 0.42, 1.35), (0.27, 0.42, 0.74), 28, (1100, 825), (-1, 0, 0)),
         "_right": ((0.66, -0.36, 1.36), (0.30, -0.42, 0.72), 28, (1100, 825), (-1, 0.12, 0)),
         "_own": ((1.35, -0.75, 1.50), (0.08, 0.0, 0.66), 32, (1200, 900), None)}
only = [a for a in ARGS if a.startswith("view=")]
for n, (eye, tgt, lens, size, up) in VIEWS.items():
    if ("fast" in ARGS and n) or (only and ("view=" + (n or "main")) not in only):
        continue
    kw = {"up": up} if up else {}
    if not n:                                       # lit like the photo: flash and dark surroundings
        pc.night()
        bpy.context.scene["flash"] = 0.62
    k.render(f"Bay_L3{n}.png", eye, tgt, lens, size, hide=HIDE + pc.HIDE + (("ctx_",) if n == "_own" else ()), **kw)
    pc.night(False)

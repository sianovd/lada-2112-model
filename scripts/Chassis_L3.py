"""Level 3: chassis group - front axle, rear axle, brakes, steering, wheels as a repair guide.

Loads parts/Chassis_L2.blend and rebuilds its parts with real materials, bolts, bushes, boots and
fittings (kit.py). Object names, positions and catalogue dimensions stay as in L2, new small parts
are added next to them. Exceptions, both read off the photos of the car:
  * wheels: the tyre sidewall reads 175/70 R13, the rims are five-spoke 13-inch alloys;
  * front disc: solid 239 x 12 for 13-inch wheels (switch FRONT_DISC below), inferred, not measured.

Second pass (2026-12-28): shapes corrected after the workshop pictures on vazbook.ru (VB below) - caliper ahead of the
axle, anti-roll bar behind it, cranked tension strut, separate rear hub, pressure regulator ahead of the rear arm, U-channel
equaliser with crossed cables. Movable parts hang on empties (Axis_...), see motions() at the end.

Everything with a left and a right side is built on the LEFT (+Y) and mirrored by pair(); the four
wheels share one mesh each for tyre, rim and bolts (the right side is turned by 180 deg about Z).

Run:  blender -b --factory-startup --python scripts/Chassis_L3.py [-- check render]
Out:  parts/Chassis_L3.blend; "check" prints intersecting pairs, "render" writes renders/Chassis_L3*.png
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as c  # noqa: E402
import kit as k  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FRONT_DISC = "239x12"        # "239x12" solid (13-inch wheels, this car) or "260x20" vented (14-inch brakes)

# disc: radius, thickness, overall height, hat radius, minimum thickness, text, source
DISC = {
    "239x12": (0.1195, 0.012, 0.0425, 0.066, "10.8",
               "ABS 15860 (OE 2108-3501070): 239 x 12 solid, height 42.5, centring 58.5, min. 10.8 - "
               "https://www.winparts.co.uk/brake-system/brake-discs/c632/brake-disc-15860-abs/p102757.html; "
               "21122 = 13-inch wheels and non-ventilated front discs: https://ru.wikipedia.org/wiki/ВАЗ-2112; "
               "tyre size 175/70 R13 read off the photo of the front right wheel"),
    "260x20": (0.130, 0.020, 0.041, 0.068, "18",
               "Brembo 09.8903.14 (14-inch brakes): 260 x 20, height 41, ventilated, min. 18"),
}[FRONT_DISC]
RD, DT, DH, RHAT, DMIN, S_DISC3 = DISC

FAM = "L3 shape: estimate from the common design of the VAZ 2108-2112 family, not measured on the car"
WHEEL_SRC = ("L3 photos of the car (all four wheels): sidewall 175/70 R13, five-spoke alloy with four recessed bolts; "
             "PCD 98, bore 58.6 and M12x1.25 from https://tirewheelguide.com/sizes/vaz/2112/2002/; rim width 5.5J "
             "and depth estimated")

VB = "L3 shape after the workshop pictures on "
VBU = "https://www.vazbook.ru/en/10/2110/chassis/"
VB_SUSP = VB + VBU + "suspension/perednyaya-podveska-avtomobilya-ustroystvo-i-opisanie; sizes and exact position estimated"
VB_CAL = VB + VBU + "brake/peredniy-tormoznoy-mehanizm-ustroystvo-i-opisanie; sizes estimated"
VB_DRUM = VB + VBU + "brake/zadniy-tormoznoy-mehanizm-ustroystvo-i-opisanie; sizes estimated"
VB_REG = VB + VBU + "brake/regulyator-davleniya-v-gidroprivode-zadnih-tormozov-regulirovka; position and sizes estimated"
VB_HB = VB + VBU + "brake/proverka-i-regulirovka-ruchnogo-tormoza; position and sizes estimated"

R = c.WHEEL_RADIUS
FY, RY, RX, ET = c.TRACK_FRONT / 2, c.TRACK_REAR / 2, -c.WHEELBASE, 0.035
HF, HR = FY + ET, RY + ET                  # hub faces |y| 0.740 / 0.725
DI, DO = HF - DH, HF - DH + DT             # inner / outer friction face of the front disc
RACK_X, RACK_Z = -0.240, 0.480
Y = Vector((0, 1, 0))
GROUP = ["Front_axle", "Rear_axle", "Brakes", "Steering", "Wheels"]

c.reset_scene()
k.load("Chassis_L2.blend", GROUP)
OLD = {o.name: {p: o.get(p, "") for p in ("system", "source", "note", "faults")} for o in bpy.data.objects}
DONE = set()

for nm, rgba, met, ro in (
        ("tyre", (0.016, 0.016, 0.017, 1), 0, 0.85), ("tyre_text", (0.05, 0.05, 0.052, 1), 0, 0.7),
        ("alloy_silver", (0.40, 0.40, 0.375, 1), 0.45, 0.48), ("alloy_barrel", (0.16, 0.14, 0.12, 1), 0.3, 0.75),
        ("cap_beige", (0.46, 0.44, 0.35, 1), 0.1, 0.45), ("bolt_rusty", (0.23, 0.12, 0.06, 1), 0.4, 0.75),
        ("drum_red", (0.20, 0.045, 0.028, 1), 0.05, 0.9), ("chassis_black", (0.028, 0.028, 0.03, 1), 0.1, 0.6),
        ("spring_black", (0.045, 0.05, 0.058, 1), 0.1, 0.45), ("zinc", (0.52, 0.45, 0.26, 1), 0.8, 0.4),
        ("cast_iron", (0.10, 0.085, 0.075, 1), 0.4, 0.75), ("disc_face", (0.30, 0.295, 0.285, 1), 0.85, 0.36),
        ("lining", (0.10, 0.075, 0.055, 1), 0, 0.95), ("pu_foam", (0.62, 0.50, 0.22, 1), 0, 0.85),
        ("bush_rubber", (0.022, 0.022, 0.022, 1), 0, 0.8), ("cable_sheath", (0.03, 0.03, 0.032, 1), 0, 0.5),
        ("pipe_steel", (0.20, 0.22, 0.19, 1), 0.6, 0.5), ("booster_black", (0.02, 0.02, 0.022, 1), 0.2, 0.35),
        ("yellow_cap", (0.70, 0.55, 0.08, 1), 0, 0.5)):
    k.add_material(nm, rgba, met, ro)


# --- helpers ----------------------------------------------------------------------------------
def V(*a):
    return Vector(a)


def part(name, system=None, note=None, faults=None, src=FAM, check="", add=""):
    """New part; texts and catalogue source of the L2 part of the same name are kept unless given."""
    o = OLD.get(name, {})
    f = o.get("faults", "") if faults is None else faults
    if check:
        f = (f + " " if f else "") + "How to check: " + check
    s = "; ".join(x for x in (o.get("source", ""), src) if x)
    n = (o.get("note", "") if note is None else note) + (" " + add if add else "")
    DONE.add(name)
    return k.Part(name, o.get("system") or system, 3, s, n, f)


def pair(fmt, build, sfx=("FL", "FR"), **kw):
    """Build the left part with build(P), then add its mirror image as the right one."""
    P = part(fmt.format(sfx[0]), **kw)
    build(P)
    ob = P.done()
    nm = fmt.format(sfx[1])
    DONE.add(nm)
    old = bpy.data.objects.get(nm)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    me = ob.data.copy()
    me.transform(Matrix.Diagonal((1, -1, 1, 1)))
    me.flip_normals()
    me.name = nm
    o2 = bpy.data.objects.new(nm, me)
    ob.users_collection[0].objects.link(o2)
    for p in ("system", "level", "source", "note", "faults"):
        if p in ob:
            o2[p] = ob[p]
    return ob, o2


def ylathe(P, x, z, prof, mat, seg=48, closed=False):
    """Lathe about the transverse axis; profile [(radius, y)]."""
    return P.lathe((x, 0, z), Y, prof, mat, seg, closed)


def helix(p0, p1, r, wire, turns, end=0.8):
    """Coil spring centreline with flattened end coils."""
    p0, p1 = Vector(p0), Vector(p1)
    d = (p1 - p0).normalized()
    p0, p1 = p0 + d * wire, p1 - d * wire
    m = k.frame(d)
    n = int(turns * 22)
    pts = []
    for i in range(n + 1):
        t = turns * i / n
        g = wire * 2.05 * end                    # rise of one end coil part
        L = (p1 - p0).length
        if t < end:
            h = g * t / end
        elif t > turns - end:
            h = L - g * (turns - t) / end
        else:
            h = g + (L - 2 * g) * (t - end) / (turns - 2 * end)
        a = 2 * math.pi * t
        pts.append(p0 + d * h + m @ Vector((r * math.cos(a), r * math.sin(a), 0)))
    return pts


def plate_path(P, pts, w, t, mat, up):
    """Flat bar swept along pts; w across (perpendicular to `up`), t along `up`."""
    pts = [Vector(p) for p in pts]
    secs = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (Vector(up) - d * d.dot(Vector(up))).normalized()
        s = d.cross(u)
        ww = w(i / (len(pts) - 1)) if callable(w) else w
        secs.append([p + s * a * ww / 2 + u * b * t / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return P.loft(secs, mat, sharp=30)


def nut(P, pos, axis, size, mat="zinc", stud=0.006, split_pin=False):
    P.bolt(pos, axis, size, mat, stud=stud)
    if split_pin:
        a = Vector(axis).normalized()
        x = k.frame(a).col[0]
        q = Vector(pos) + a * size * 0.95
        P.tube([q - x * size * 1.1, q + x * size * 1.1, q + x * size * 1.2 + a * size * 0.4], 0.0011, "steel", seg=6)


def fitting(P, end, toward, r=0.0032):
    """Brake pipe union nut (hex) at a pipe end; `toward` points along the pipe away from the end."""
    e, d = Vector(end), Vector(toward).normalized()
    P.cyl(e, e + d * 0.013, 0.0063, "zinc", seg=6)
    P.cyl(e + d * 0.013, e + d * 0.017, 0.0048, "zinc", r2=r, seg=12)


def pipe(P, pts, r=0.003, mat="pipe_steel", ends=(True, True), n=6):
    P.tube(pts, r, mat, n=n, seg=8)
    path = k.spline(pts, n)
    if ends[0]:
        fitting(P, path[0], path[1] - path[0])
    if ends[1]:
        fitting(P, path[-1], path[-2] - path[-1])


# =============================================================================================
# WHEELS (built at the origin: axis Y, outboard = +Y, rim centre plane y = 0)
# =============================================================================================
TYRE_R = (13 * 0.0254 + 2 * 0.70 * 0.175) / 2      # 0.2876: 175/70 R13

def build_tyre(P):
    side = [(0.1655, 0.060), (0.1655, 0.0690), (0.1715, 0.0700), (0.1790, 0.0765), (0.1860, 0.0805), (0.1868, 0.0817),
            (0.1885, 0.0812), (0.200, 0.0850), (0.216, 0.0872), (0.234, 0.0875), (0.250, 0.0855), (0.2570, 0.0835),
            (0.2580, 0.0843), (0.2600, 0.0838), (0.2610, 0.0820), (0.2690, 0.0775), (0.2765, 0.0715)]
    grooves = [(-0.041, 0.0035), (-0.0145, 0.0045), (0.0145, 0.0045), (0.041, 0.0035)]     # centre, half width
    lat = [0.066, 0.0605]
    for gc, gw in reversed(grooves):
        lat += [gc + gw + 0.008, gc + gw, gc + gw - 0.0012, gc - gw + 0.0012, gc - gw, gc - gw - 0.008]
    lat += [-0.0605, -0.066]
    lat = sorted(set(round(v, 5) for v in lat), reverse=True)
    prof = [(r, y, None) for r, y in side]
    for v in lat:
        prof.append((TYRE_R - 0.0045 * abs(v / 0.066) ** 2.6, v, v))
    prof += [(r, -y, None) for r, y in reversed(side)]
    pitches, fr = 70, (0.0, 0.03, 0.17, 0.20, 0.58, 0.61, 0.66, 0.69)
    bm = bmesh.new()
    rings = []
    for p in range(pitches):
        for i, f in enumerate(fr):
            ring = []
            for r, y, v in prof:
                skew = 0.0
                if v is not None:
                    a = abs(v)
                    ing = any(abs(v - gc) < gw - 0.0006 for gc, gw in grooves)
                    skew = 0.35 * (a - 0.02) / 0.05 if a > 0.02 else 0
                    if ing:
                        r -= 0.0072
                    elif a > 0.0440 and i in (1, 2):                      # shoulder slots
                        r -= 0.0055
                    elif 0.018 < a < 0.0440 and i in (1, 2, 5, 6):        # slots and sipes of the middle ribs
                        r -= 0.0045 if i < 3 else 0.003
                    elif a <= 0.018 and i in (5, 6):
                        r -= 0.0025
                elif r > 0.2650 and i in (1, 2):
                    r -= 0.0022                                          # slot runs out over the shoulder
                t = 2 * math.pi * (p + f + skew) / pitches
                ring.append(bm.verts.new((r * math.cos(t), y, r * math.sin(t))))
            rings.append(ring)
    n = len(prof)
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for j in range(n):
            bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
    P.add_bm(bm, "tyre", True, None, 28)
    for word, mid in (("175/70 R13", 122),):                   # raised lettering, only what the photo shows
        h = 0.024
        step = h * 0.86 / 0.240
        for i, ch in enumerate(word):
            if ch == " ":
                continue
            a = math.radians(mid) - (i - (len(word) - 1) / 2) * step
            # seen from outboard (+Y looking to -Y) +X is on the left, so the angle is mirrored
            rad = V(-math.cos(a), 0, math.sin(a))
            P.text(ch, rad * 0.2350 + Y * 0.0873, Y + rad * 0.02, rad, h, "tyre_text", 0.0005)


SPOKE_T = [(0.1580, 0.0205), (0.149, 0.0200), (0.139, 0.0201), (0.128, 0.0207), (0.117, 0.0221), (0.1065, 0.0246),
           (0.0970, 0.0280), (0.0880, 0.0322), (0.0795, 0.0368), (0.0710, 0.0412), (0.0626, 0.0626 * math.tan(math.radians(36)))]
HOLE_A = [math.radians(18 + 90 * i) for i in range(4)]     # one bolt in line with a spoke, as in the photos
SPOKE_A = [math.radians(18 + 72 * i) for i in range(5)]


def build_rim(P):
    prof = [(0.1825, -0.0765), (0.1825, -0.0715), (0.1770, -0.0705), (0.1658, -0.0690), (0.1650, -0.0520),
            (0.1500, -0.0400), (0.1500, -0.0230), (0.1640, -0.0080), (0.1650, 0.0350), (0.1658, 0.0690),
            (0.1770, 0.0705), (0.1822, 0.0715), (0.1828, 0.0750), (0.1818, 0.0785), (0.1790, 0.0792),
            (0.1740, 0.0778), (0.1680, 0.0745), (0.1625, 0.0695), (0.1585, 0.0630), (0.1562, 0.0550), (0.1550, 0.0450),
            (0.1545, 0.0300), (0.1545, -0.0050), (0.1458, -0.0210), (0.1458, -0.0420), (0.1595, -0.0550),
            (0.1605, -0.0650), (0.1700, -0.0700), (0.1770, -0.0765)]
    P.lathe((0, 0, 0), Y, prof, "alloy_silver", 96, True)
    dirty = P._mat("alloy_barrel")
    for f in P.bm.faces:
        ce = f.calc_center_median()
        if ce.y < 0.040:
            f.material_index = dirty

    def front(r, d):
        """Face height above the hub plane at radius r, d = distance from the spoke edge."""
        pts = [(0, 0.0315), (0.030, 0.0315), (0.050, 0.0325), (0.075, 0.0350), (0.105, 0.0355), (0.135, 0.0320),
               (0.150, 0.0285), (0.162, 0.0245)]
        for (a, ha), (b, hb) in zip(pts, pts[1:]):
            if r <= b:
                h = ha + (hb - ha) * (r - a) / (b - a)
                break
        else:
            h = pts[-1][1]
        e = min(d / 0.0085, 1)
        h -= 0.0065 * (1 - math.sqrt(max(0, 1 - (1 - e) ** 2)))
        s = max(0, min(1, (d - 0.0125) / 0.0030))                  # crease running from the hub out to the spoke
        fade = max(0, min(1, (0.150 - r) / 0.03)) * max(0, min(1, (r - 0.030) / 0.012))
        return h + 0.0036 * s * s * (3 - 2 * s) * fade

    side = [Vector((a, b)) for a, b in SPOKE_T]
    rh = 0.027
    mids = []
    for i, p in enumerate(side):
        if i <= 7:
            mids.append(Vector((0.1580 + (rh - 0.1580) * (i / 7) ** 1.15, 0)))
        else:
            a = math.radians(36 * (i - 7) / (len(side) - 1 - 7))
            mids.append(Vector((rh * math.cos(a), rh * math.sin(a))))

    def edge_dist(q):
        best = 1
        for a, b in zip(side, side[1:]):
            t = max(0, min(1, (q - a).dot(b - a) / (b - a).length_squared))
            best = min(best, (q - a - (b - a) * t).length)
        return best
    DS = [0, 0.0006, 0.0017, 0.0034, 0.0058, 0.0085, 0.0108, 0.0125, 0.0135, 0.0145, 0.0155, 0.0170]

    def steps(b, m):
        """Fractions b -> m at which the distance from the spoke edge takes the values DS, then evenly to m."""
        out = []
        for d in DS:
            lo, hi = (out[-1] if out else 0), 1
            for _ in range(24):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if edge_dist(b.lerp(m, mid)) < d else (lo, mid)
            out.append(min(hi, 0.93) if d else 0)
        return out + [out[-1] + (1 - out[-1]) * f for f in (0.33, 0.66, 1)]
    S = [steps(b, m) for b, m in zip(side, mids)]
    NS = len(S[0])
    bm = bmesh.new()

    def back(r):
        return 0.0 if r < 0.060 else min(0.0125, (r - 0.060) * 1.0)
    for a0 in SPOKE_A:
        for sg in (1, -1):
            ca, sa = math.cos(a0), math.sin(a0)

            def put(q, h):
                x, z = q.x * ca - sg * q.y * sa, q.x * sa + sg * q.y * ca
                return bm.verts.new((x, ET + h, z))
            grid_f, grid_b = [], []
            for i, b in enumerate(side):
                rf, rb = [], []
                for s in S[i]:
                    q = b.lerp(mids[i], s)
                    rf.append(put(q, front(q.length, edge_dist(q) if s else 0)))
                    rb.append(put(q, back(q.length)))
                grid_f.append(rf)
                grid_b.append(rb)
            for i in range(len(side) - 1):
                for j in range(NS - 1):
                    for g in (grid_f, grid_b):
                        bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
                bm.faces.new((grid_f[i][0], grid_f[i + 1][0], grid_b[i + 1][0], grid_b[i][0]))
            for j in range(NS - 1):          # spoke tip
                bm.faces.new((grid_f[0][j], grid_f[0][j + 1], grid_b[0][j + 1], grid_b[0][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if len(e.link_faces) == 1], sides=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # bores: hub spigot from behind, four stepped bolt holes
    me = bpy.data.meshes.new("star")
    bm.to_mesh(me)
    bm.free()
    star = bpy.data.objects.new("star", me)
    bpy.context.scene.collection.objects.link(star)
    cuts = [((0, 0), 0.0294, -0.01, 0.0195)] + [
        ((0.049 * math.cos(a), 0.049 * math.sin(a)), r, lo, hi)
        for a in HOLE_A for r, lo, hi in ((0.0125, 0.012, 0.06), (0.0066, -0.01, 0.013))]
    for (x, z), r, lo, hi in cuts:
        cb = bmesh.new()
        bmesh.ops.create_cone(cb, cap_ends=True, segments=28, radius1=r, radius2=r, depth=hi - lo)
        bmesh.ops.transform(cb, matrix=Matrix.Translation((x, ET + (lo + hi) / 2, z)) @ k.frame(Y).to_4x4(), verts=cb.verts)
        cm = bpy.data.meshes.new("cut")
        cb.to_mesh(cm)
        cb.free()
        co = bpy.data.objects.new("cut", cm)
        bpy.context.scene.collection.objects.link(co)
        mo = star.modifiers.new("b", "BOOLEAN")
        mo.object, mo.operation, mo.solver = co, "DIFFERENCE", "EXACT"
        bpy.context.view_layer.objects.active = star
        bpy.ops.object.modifier_apply(modifier=mo.name)
        bpy.data.objects.remove(co)
    bm = bmesh.new()
    bm.from_mesh(star.data)
    bpy.data.objects.remove(star)
    P.add_bm(bm, "alloy_silver", True, None, 42)
    # centre cap 61 mm with a printed ring and the wheel maker's initials
    f = ET + 0.0310
    P.lathe((0, f, 0), Y, [(0.0308, -0.004), (0.0308, 0.0022), (0.0298, 0.0034), (0.0285, 0.0038), (0, 0.0044)],
            "cap_beige", 48)
    for a0, a1 in ((20, 170), (200, 350)):
        pts = [V(-0.0225 * math.cos(math.radians(a)), f + 0.0042, 0.0225 * math.sin(math.radians(a)))
               for a in range(a0, a1 + 1, 10)]
        P.tube(pts, 0.0008, "plastic_black", n=1, seg=6, smooth=False)
    P.text("RC", (0, f + 0.0041, 0.0075), Y, (0, 0, 1), 0.0175, "plastic_black", 0.0004)
    P.box((0, f + 0.0042, -0.0012), (0.036, 0.0008, 0.0012), "plastic_black")
    # snap-in valve in the window opposite the bolt that lines up with a spoke
    a = HOLE_A[0] + math.pi
    e = V(math.cos(a), 0, math.sin(a))
    q = e * 0.1590 + Y * 0.012
    d = (-e * 0.55 + Y).normalized()
    P.cyl(q - e * -0.001, q + d * 0.008, 0.0085, "bush_rubber", r2=0.0055)
    P.cyl(q + d * 0.008, q + d * 0.028, 0.0052, "bush_rubber", r2=0.0040)
    P.cyl(q + d * 0.028, q + d * 0.040, 0.0045, "plastic_black", seg=14)


def build_bolts(P):
    for a in HOLE_A:
        p = V(0.049 * math.cos(a), ET, 0.049 * math.sin(a))
        P.cyl(p - Y * 0.012, p + Y * 0.012, 0.0060, "bolt_rusty", seg=14)
        P.cyl(p + Y * 0.0122, p + Y * 0.0165, 0.0066, "bolt_rusty", r2=0.0112, seg=20)       # 60 deg seat
        P.cyl(p + Y * 0.0165, p + Y * 0.0270, 0.0098, "bolt_rusty", seg=6)
        P.cyl(p + Y * 0.0270, p + Y * 0.0278, 0.0082, "bolt_rusty", r2=0.0060, seg=6)


def standing(ob):
    """Shape key: tyre pulled down to the ground plane (local z = -R), flat contact patch, bulging side walls."""
    ob.shape_key_add(name="Basis")
    key = ob.shape_key_add(name="Standing")
    key.value = 1
    for v, q in zip(ob.data.vertices, key.data):
        x, y, z = v.co
        r = math.hypot(x, z)
        if z < 0 and r > 0.19:
            a = max(0.0, -z / r) ** 6 * min(1.0, (r - 0.19) / (TYRE_R - 0.19))
            q.co = (x, y * (1 + 0.045 * a * (1.0 if r < 0.262 else 0.3)), max(z - a * (R - TYRE_R + 0.0019), -R))


def wheels():
    spec = {
        "Tyre_{}": (build_tyre, "175/70 R13 (read off the sidewall of the front right tyre in the photo; outer "
                    "diameter 575). The hub centres of the model come from 175/65 R14 (291.5 mm above the ground), 4 mm more than "
                    "the free radius of this tyre; a loaded real tyre would even sit about 10 mm lower. Shape key \"Standing\" "
                    "(1 = as shown) stretches the bottom of the tyre down to Z 0 and flattens it there; set it to 0 to get the "
                    "round tyre before turning the wheel. Tread pattern generic, all four tyres share one mesh.",
                    "tread depth at least 1.6 mm by law, replace from 3 mm (4 mm in winter); run a hand across the "
                    "tread both ways - saw-tooth edges mean wrong toe. Check the plate or manual for the pressure."),
        "Wheel_rim_{}": (build_rim, "Five-spoke aftermarket alloy wheel 13 inch, 4x98, bore 58.6, 61 mm centre cap, "
                         "snap-in valve opposite the bolt that lines up with a spoke. The paint in the barrel is "
                         "peeling in the photos.", "spin the raised wheel beside a fixed pointer: run-out over about "
                         "1 mm is felt in the steering wheel. Soapy water on the lip and the valve shows leaks."),
        "Wheel_bolts_{}": (build_bolts, "4 wheel bolts M12x1.25, 17 mm hex, conical seat, deep in the pockets of the "
                           "alloy wheel - a thin-walled socket is needed. Alloy wheels need longer bolts than the "
                           "steel ones: at least 6-7 full turns must engage.",
                           "torque 65-95 Nm crosswise with the car on the ground, again after about 50 km."),
    }
    for fmt, (build, note, chk) in spec.items():
        flt = {"Wheel_rim_{}": "Bent wheel: steering wheel vibration at a certain speed. Corroded bead seat under "
               "peeling paint: slow loss of air. Alloy corrodes onto the hub spigot and the wheel will not come off: "
               "grease the spigot (not the bolts' cones).",
               "Wheel_bolts_{}": "Rusted or over-tightened bolts cannot be undone after a puncture; rounded hex. "
               "Loose bolts: knocking, the wheel can come off."}.get(fmt)
        P = part(fmt.format("FL"), "Wheels", note, flt, WHEEL_SRC, chk)
        if fmt.format("FL") in OLD:
            P.source = WHEEL_SRC
        build(P)
        ob = P.done()
        ob.data.name = fmt.replace("_{}", "_shared")
        if fmt.startswith("Tyre"):
            standing(ob)
        ob.location = (0, FY, R)
        for n, x, y in (("FR", 0, -FY), ("RL", RX, RY), ("RR", RX, -RY)):
            nm = fmt.format(n)
            DONE.add(nm)
            old = bpy.data.objects.get(nm)
            if old:
                bpy.data.objects.remove(old, do_unlink=True)
            o2 = bpy.data.objects.new(nm, ob.data)
            ob.users_collection[0].objects.link(o2)
            o2.location = (x, y, R)
            if y < 0:
                o2.rotation_euler = (0, 0, math.pi)
            for p in ob.keys():
                o2[p] = ob[p]


wheels()

# =============================================================================================
# FRONT CORNER (left side, mirrored)
# =============================================================================================
SB, ST = V(-0.010, 0.595, 0.40), V(-0.010, 0.548, 0.845)
SA = (ST - SB).normalized()


def sp(f, dx=0.0, dy=0.0):
    """Point at fraction f of the strut axis, offset in x / y."""
    return SB + (ST - SB) * f + V(dx, dy, 0)


KB = [(0.375, 0.6345), (0.420, 0.6300)]                 # knuckle clamp bolts: z, y


def b_damper(P):
    P.cyl(sp(-0.10), sp(0.53), 0.0255, "chassis_black", seg=32)
    P.lathe(sp(0.53), SA, [(0.0265, -0.012), (0.0275, -0.010), (0.0275, 0.004), (0.020, 0.008), (0.011, 0.008)],
            "steel_dark", 32)                                       # gland nut
    # pressed clamp bracket: two cheeks either side of the knuckle lug
    for sx in (-1, 1):
        P.extrude(k.round_poly([(0.352, -0.578), (0.352, -0.632), (0.362, -0.650), (0.432, -0.644), (0.448, -0.628),
                                (0.448, -0.574)], 0.006), (-0.010 + sx * 0.0235 - 0.002, 0, 0), (1, 0, 0), 0.004,
                  "chassis_black", bevel=0.0006)
    P.lathe(sp(-0.10), SA, [(0.0258, 0), (0.0285, 0.002), (0.0285, 0.040), (0.0258, 0.044)], "chassis_black", 32)
    P.box((-0.010, 0.612, 0.352), (0.046, 0.040, 0.004), "chassis_black")


pair("Damper_front_{}", b_damper, add="Pressed clamp bracket at the bottom takes the knuckle between two cheeks.",
     check="oily film on the tube below the gland nut = leaking insert. Push the wing down hard and let go: more than "
           "one and a half swings = worn out. Always replace in pairs.")


def b_kbolts(P):
    for i, (z, y) in enumerate(KB):
        a, b = V(-0.0355, y, z), V(0.0155, y, z)
        P.cyl(a, b, 0.0058, "zinc", seg=14)
        P.bolt(b, (1, 0, 0), 0.012, "zinc", head=0.019)
        nut(P, a, (-1, 0, 0), 0.012, stud=0.008)
        if i:                                        # eccentric washer of the upper bolt
            P.cyl(b - V(0.0005, 0, -0.0025), b + V(0.0028, 0, 0.0025), 0.0150, "steel", seg=24)
            P.cyl(a + V(0.0005, 0, 0.0025), a - V(0.0022, 0, -0.0025), 0.0150, "steel", seg=24)


pair("Bolts_knuckle_strut_{}", b_kbolts, system="Front_axle",
     note="2 bolts M12 (19 mm hex) clamp the knuckle in the strut bracket; the UPPER one has an eccentric washer and "
          "sets the camber.",
     faults="Turned eccentric after a repair: the car pulls and wears one tyre shoulder.",
     check="before undoing, mark the eccentric washer against the bracket with paint; wheel alignment after refitting.")


def b_rod(P):
    P.cyl(sp(0.53), sp(1.06), 0.0100, "chrome", seg=24)
    P.cyl(sp(1.06), sp(1.10), 0.0070, "steel", seg=16)


pair("Piston_rod_front_{}", b_rod, note="chromed piston rod 20 mm; threaded end through the top mount bearing",
     faults="Rust pits on the rod cut the seal and the damper leaks.",
     check="lift the boot and look at the chrome; hold the rod with a hex key when undoing the top nut.")


def b_bump(P):
    prof = [(0.0105, 0), (0.017, 0), (0.021, 0.008), (0.018, 0.014), (0.024, 0.022), (0.020, 0.029), (0.027, 0.038),
            (0.027, 0.055), (0.0105, 0.055)]
    P.lathe(sp(0.79), SA, prof, "pu_foam", 28, True)


pair("Bump_stop_front_{}", b_bump, system="Front_axle",
     note="polyurethane bump stop on the piston rod under the top mount",
     faults="Crumbles with age: the suspension hits metal on metal over big bumps and kills the damper and top mount.",
     check="lift the dust boot; yellow crumbs in the spring seat = broken stop.")


def b_boot(P):
    path = [sp(0.62 + 0.30 * i / 8) for i in range(9)]
    P.corrugated(path, 0.0335, "bush_rubber", pitch=0.0125, depth=0.005, seg=24)


pair("Boot_strut_{}", b_boot, system="Front_axle",
     note="dust boot of the piston rod, hangs from the top mount over the bump stop (hide it to see the rod)",
     faults="Torn or fallen boot: sand on the rod, leaking damper soon after.",
     check="turn the wheel to full lock and look between the coils.")


def b_cup(P):
    P.lathe(sp(0.449), SA, [(0.0258, -0.012), (0.040, -0.0075), (0.060, -0.004), (0.076, -0.004), (0.080, 0.004),
                            (0.082, 0.004), (0.0775, -0.0062), (0.060, -0.0065), (0.040, -0.010), (0.0258, -0.016)],
            "chassis_black", 48, True)


pair("Cup_spring_front_{}", b_cup, check="rust through the cup under the last coil is the usual end of an old strut.")


def b_spring(P):
    P.tube(helix(sp(0.449) - SA * 0.004, sp(0.933), (0.152 - 0.01325) / 2, 0.01325 / 2, 5.0), 0.01325 / 2,
           "spring_black", seg=10, smooth=False)


pair("Spring_front_{}", b_spring,
     faults="Broken spring end (usually the lowest coil in the cup): knocking, the car sits lower on one side. Sagged "
            "spring: less ground clearance, the damper hits the bump stop. The 8-valve cars have the softer 2108 "
            "springs (zr.ru); the dimensions modelled here are those of the 2112 (16V) spring. Compare the paint "
            "marks or measure the wire before ordering.",
     check="measure the height of both wheel arches on level ground; turn to full lock and look at the bottom coil. "
           "Never undo the top nut without spring compressors.")


def b_top(P):
    P.lathe(sp(0.95), SA, [(0.034, -0.014), (0.072, -0.012), (0.074, -0.006), (0.050, 0.000), (0.034, 0.002)],
            "chassis_black", 40, True)                                      # upper spring seat
    P.lathe(sp(0.95), SA, [(0.022, 0.000), (0.052, 0.002), (0.066, 0.014), (0.066, 0.020), (0.050, 0.026),
                           (0.030, 0.034), (0.022, 0.034)], "bush_rubber", 40, True)
    P.lathe(sp(0.95), SA, [(0.056, 0.0265), (0.069, 0.0215), (0.070, 0.0175), (0.068, 0.0175), (0.067, 0.0205),
                           (0.055, 0.0245)], "steel_dark", 40, True)
    P.lathe(sp(0.95), SA, [(0.0105, 0.008), (0.0215, 0.008), (0.0215, 0.022), (0.0105, 0.022)], "steel", 32, True)
    for x, y in ((-0.064, 0.510), (0.054, 0.512), (-0.024, 0.623)):          # measured in the engine bay photos (Bay_L3)
        q = sp(0.95) + SA * 0.024
        q = V(x, y, q.z - ((x - q.x) * SA.x + (y - q.y) * SA.y) / SA.z)
        P.cyl(q, q + SA * 0.024, 0.004, "zinc", seg=10)
        nut(P, q + SA * 0.0115, SA, 0.008, stud=0.006)
    q = sp(1.055)
    P.cyl(q, q + SA * 0.003, 0.016, "zinc", seg=24)
    nut(P, q + SA * 0.003, SA, 0.014, stud=0.005)


pair("Upper_mount_{}", b_top, add="Rubber-metal mount with the strut bearing, 3 studs M8 (13 mm nuts) through the "
     "tower, central rod nut on top.",
     check="hand on the mount in the engine bay while a helper turns the steering wheel: a jerk or click = seized "
           "bearing. Rubber standing more than about 10 mm above the tower = worn.")

HC = V(0, 0, R)
BR_R, BR_T = 0.060, 0.048    # caliper bracket bolts: radius, half spacing
TH = math.radians(7)         # caliper AHEAD of the axle, slightly up; local +t points down
E_R, E_T = V(math.cos(TH), 0, math.sin(TH)), V(-math.sin(TH), 0, math.cos(TH))
CAL = Matrix(((E_R.x, -E_T.x, 0, 0), (0, 0, 1, 0), (E_R.z, -E_T.z, 0, R), (0, 0, 0, 1)))    # (radial, tang, y) -> world


def cw(r, t, y):
    return CAL @ V(r, t, y)


def b_knuckle(P):
    ylathe(P, 0, R, [(0.0325, 0.632), (0.041, 0.632), (0.0435, 0.636), (0.0435, 0.670), (0.040, 0.675),
                     (0.0325, 0.675)], "cast_iron", 40, True)
    # upper lug between the bracket cheeks, slightly wider at the root
    P.loft([[V(-0.010 + a * w, yc + b * d, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for z, yc, w, d in ((0.322, 0.654, 0.030, 0.0165), (0.345, 0.650, 0.021, 0.015), (0.362, 0.642, 0.0208, 0.0135),
                                (0.432, 0.633, 0.0208, 0.0125))], "cast_iron", sharp=30)
    # lower lug with the ball joint seat
    P.loft([[V(a * w, yc + b * d, z) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for z, yc, w, d in ((0.262, 0.654, 0.034, 0.016), (0.235, 0.6545, 0.026, 0.012), (0.206, 0.655, 0.030, 0.011),
                                (0.176, 0.656, 0.030, 0.010))], "cast_iron", sharp=30)
    # two ears for the caliper bracket
    for t in (-1, 1):
        a, b = cw(0.034, t * 0.026, 0.656), cw(BR_R, t * BR_T, 0.6535)
        plate_path(P, [a, a.lerp(b, 0.5), b], lambda f: 0.036 - 0.010 * f, 0.013, "cast_iron", (0, 1, 0))
        P.cyl(cw(BR_R, t * BR_T, 0.647), cw(BR_R, t * BR_T, 0.660), 0.0120, "cast_iron", seg=20)


pair("Steering_knuckle_{}", b_knuckle,
     note="cast steering knuckle: bearing housing in the middle, upper lug clamped in the strut bracket, lower lug with "
          "the ball joint, two ears for the caliper bracket",
     check="after a kerb strike compare both sides; the bearing seat must be round and unscored when a bearing is "
           "pressed in.")


def b_bearing(P):
    ylathe(P, 0, R, [(0.0205, 0.634), (0.0245, 0.634), (0.0245, 0.6722), (0.0205, 0.6722)], "steel", 36, True)
    ylathe(P, 0, R, [(0.0250, 0.6345), (0.0282, 0.6340), (0.0282, 0.6725), (0.0250, 0.6720)], "bush_rubber", 36, True)
    ylathe(P, 0, R, [(0.0285, 0.634), (0.0322, 0.634), (0.0322, 0.6722), (0.0285, 0.6722)], "steel", 36, True)


pair("Bearing_hub_front_{}", b_bearing, system="Front_axle",
     note="double-row ball bearing pressed into the knuckle, held by 2 circlips (2108-3103020 family, 34 x 64 x 37)",
     src="nominal size 34 x 64 x 37 of the 2108 front hub bearing from general knowledge, not verified for this car; "
         + FAM,
     faults="Worn: hum rising with speed, louder in bends when the worn side is loaded, later play and a hot hub. A "
            "bearing is destroyed by pressing it out - always fit a new one.",
     check="lift the wheel, hold it at 12 and 6 o'clock and rock it; spin it with a hand on the spring - a rough "
           "bearing is felt through the coil.")


def b_hub(P):
    ylathe(P, 0, R, [(0.0135, 0.634), (0.0200, 0.634), (0.0200, 0.6735), (0.031, 0.6760), (0.036, 0.690),
                     (0.036, 0.7265), (0.030, 0.728), (0.030, 0.720), (0.0135, 0.720)], "cast_iron", 40, True)
    ylathe(P, 0, R, [(0.0, 0.632), (0.0125, 0.632), (0.0125, 0.7415), (0.0, 0.743)], "steel", 24)      # driveshaft stub
    ylathe(P, 0, R, [(0.0128, 0.7205), (0.0195, 0.7205), (0.0195, 0.7235), (0.0128, 0.7235)], "steel", 28, True)
    P.cyl((0, 0.7235, R), (0, 0.7375, R), 0.0173, "zinc", seg=6)
    ylathe(P, 0, R, [(0.0128, 0.7375), (0.0150, 0.7375), (0.0146, 0.7415), (0.0128, 0.7415)], "zinc", 28, True)


pair("Hub_front_{}", b_hub,
     add="Hub nut M20x1.5 with a collar staked into the groove of the driveshaft end.",
     check="hub nut: undo and tighten only with the car on its wheels (about 226-247 Nm), use a new nut and stake the "
           "collar.")


def b_flange(P):
    ylathe(P, 0, R, [(0.0290, 0.724), (0.050, 0.724), (0.060, 0.727), (0.0615, 0.7335), (0.0292, 0.7335),
                     (0.0290, 0.740), (0.0262, 0.7415), (0.0262, 0.724)], "steel", 48, True)
    for a in HOLE_A:
        q = V(0.049 * math.cos(a), 0, R + 0.049 * math.sin(a))
        P.cyl(q + Y * 0.7185, q + Y * 0.7245, 0.0100, "steel", seg=20)
    for a in (HOLE_A[0] + math.radians(45), HOLE_A[2] + math.radians(45)):                 # disc guide pins
        q = V(0.049 * math.cos(a), 0, R + 0.049 * math.sin(a))
        P.cyl(q + Y * 0.733, q + Y * 0.7405, 0.0055, "steel", seg=14)


pair("Flange_hub_{}", b_flange,
     note="hub flange: the disc is held on it by 2 guide pins and clamped by the wheel; 4 threads M12x1.25, spigot "
          "58.5 mm centres disc and wheel",
     faults="Rust or a chip between flange and disc: disc run-out and judder under braking although the disc is new.",
     check="clean the flange to bare metal before fitting a disc; run-out at the disc edge max. 0.15 mm.")


def b_ball(P):
    b = V(0, 0.635, 0.1720)
    P.lathe(b, (0, 0, 1), [(0, -0.013), (0.012, -0.012), (0.0185, -0.006), (0.0195, 0.004), (0.0185, 0.014),
                           (0.012, 0.018), (0, 0.018)], "cast_iron", 32)
    P.lathe(b, (0, 0, -1), [(0.0165, 0.009), (0.0185, 0.0115), (0.0150, 0.0145), (0.0175, 0.0165), (0.0110, 0.0195),
                            (0.0085, 0.0195)], "bush_rubber", 28)
    P.cyl(b - V(0, 0, 0.010), b - V(0, 0, 0.034), 0.0085, "steel", r2=0.0070, seg=20)
    nut(P, b - V(0, 0, 0.0285), (0, 0, -1), 0.010, stud=0.001)
    # bolted flange to the knuckle
    P.box((0, 0.6505, 0.192), (0.054, 0.007, 0.026), "cast_iron", bevel=0.002)
    P.box((0, 0.6435, 0.186), (0.022, 0.012, 0.014), "cast_iron", bevel=0.002)
    for sx in (-0.019, 0.019):
        P.bolt((sx, 0.6470, 0.192), (0, -1, 0), 0.009, "zinc")


pair("Ball_joint_{}", b_ball,
     note="lower ball joint: housing with 2 bolts on the knuckle, tapered pin down through the end of the lower arm, "
          "rubber boot and self-locking nut",
     check="wheel off the ground, pry bar between arm and knuckle: any vertical play = replace. Look at the boot on "
           "every service - a torn boot ruins a new joint within weeks. Break the taper with a puller, not a hammer.")

ARM = [V(0, 0.6340, 0.1505), V(0, 0.606, 0.1515), V(0, 0.572, 0.1620), V(0.001, 0.537, 0.1750), V(0.002, 0.500, 0.1850),
       V(0.004, 0.460, 0.1930), V(0.006, 0.420, 0.1995), V(0.007, 0.388, 0.2045)]
AIN = V(0.008, 0.367, 0.2090)
STR0, STR1 = V(-0.052, 0.5556, 0.1695), V(0.410, 0.417, 0.2255)          # tension strut ends
SD = (STR1 - STR0).normalized()
SEYE = STR0 + SD * 0.055


def b_arm(P):
    W = [0.017, 0.018, 0.022, 0.025, 0.023, 0.021, 0.019, 0.018]
    H = [0.006, 0.0085, 0.011, 0.012, 0.012, 0.012, 0.0115, 0.011]
    secs = []
    for i, p in enumerate(ARM):
        d = (ARM[min(i + 1, len(ARM) - 1)] - ARM[max(i - 1, 0)]).normalized()
        u = (V(0, 0, 1) - d * d.z).normalized()
        s = d.cross(u)
        w, h, f, t = W[i], H[i], 0.006, 0.0032
        secs.append([p + s * a + u * b for a, b in (
            (-w, -h), (-w + f, -h), (-w + f, -t), (w - f, -t), (w - f, -h), (w, -h), (w, h), (w - f, h), (w - f, t),
            (-w + f, t), (-w + f, h), (-w, h))])
    P.loft(secs, "chassis_black", sharp=30)
    P.lathe((0, 0.635, 0.1445), (0, 0, 1), [(0.0085, 0), (0.0185, 0), (0.0195, 0.003), (0.0185, 0.0085), (0.0085, 0.0085)],
            "chassis_black", 32, True)
    P.lathe(AIN - V(0.021, 0, 0), (1, 0, 0), [(0.0185, 0), (0.0240, 0), (0.0240, 0.042), (0.0185, 0.042)],
            "chassis_black", 36, True)
    P.lathe(SEYE - SD * 0.016, SD, [(0.0185, 0), (0.0235, 0), (0.0235, 0.032), (0.0185, 0.032)], "chassis_black", 36, True)
    P.cyl((-0.016, 0.490, 0.1850), (-0.031, 0.490, 0.1810), 0.0115, "chassis_black", seg=20)    # link boss, behind


pair("Lower_arm_{}", b_arm, src=VB_SUSP + "; length ball joint - inner bush about 270 mm (picture suggests 270-300)",
     note="forged lower arm of I-section: ball joint taper outside, eye with bush for the tension strut in the middle, "
          "boss for the anti-roll bar link, rubber-metal bush at the body end",
     check="pry the inner end sideways against the bracket: it may twist in the rubber but not clunk. A bent arm is "
           "seen by laying a straight edge along the rib.")


def b_armbush(P):
    for q, d, L, ro, ri in ((AIN, V(1, 0, 0), 0.050, 0.0186, 0.0085), (SEYE, SD, 0.036, 0.0186, 0.0125)):
        P.lathe(q - d * L / 2, d, [(ri, 0), (ri + 0.0035, 0), (ri + 0.0035, L), (ri, L)], "steel", 28, True)
        P.lathe(q - d * L / 2, d, [(ri + 0.0035, 0.003), (ro, 0.005), (ro + 0.003, 0.0035), (ro + 0.003, 0.004),
                                   (ro, 0.007), (ro, L - 0.007), (ro + 0.003, L - 0.004), (ro, L - 0.005),
                                   (ri + 0.0035, L - 0.003)], "bush_rubber", 28, True)


pair("Bushes_lower_arm_{}", b_armbush, system="Front_axle",
     note="the two rubber-metal bushes of the lower arm: inner (to the body) and the one for the tension strut",
     faults="Cracked or torn rubber: knocking when braking and pulling away, the car wanders, tyre wears on one side.",
     check="cracks that go right round the sleeve = replace. Press in with soapy water; tighten the bolts only with "
           "the car standing on its wheels, otherwise the rubber stays twisted and tears.")


def b_mount(P):
    q = AIN
    for sx in (-1, 1):
        P.extrude(k.round_poly([(-0.024, -0.020), (-0.024, 0.020), (0.026, 0.016), (0.026, -0.016)], 0.008),
                  q + V(sx * 0.0285 - 0.002, 0, 0), (1, 0, 0), 0.004, "chassis_black")
    # pressed carrier from the bush out and up to the side member
    P.loft([[V(x, y, z + b) for x, b in ((x0, -0.002), (x1, -0.002), (x1, 0.002), (x0, 0.002))]
            for y, z, x0, x1 in ((0.340, 0.2365, -0.030, 0.046), (0.392, 0.2365, -0.034, 0.050), (0.440, 0.2380, -0.062, 0.092), (0.452, 0.2380, -0.062, 0.092))],
           "chassis_black", sharp=30)
    for x, h in ((-0.051, 0.284), (0.081, 0.306)):                       # legs either side of the inner driveshaft joint
        P.box((x, 0.4465, (0.236 + h) / 2), (0.022, 0.004, h - 0.236), "chassis_black", bevel=0.0008)
    P.cyl(q - V(0.036, 0, 0), q + V(0.032, 0, 0), 0.0058, "zinc", seg=14)
    P.bolt(q + V(0.0305, 0, 0), (1, 0, 0), 0.012, "zinc")
    nut(P, q - V(0.0305, 0, 0), (-1, 0, 0), 0.012, stud=0.006)
    for sx in (-0.030, 0.030):
        P.bolt((q.x + 0.007 + sx * 2.2, 0.4445, 0.264 if sx < 0 else 0.290), (0, -1, 0), 0.010, "zinc")


pair("Mount_arm_{}", b_mount, src=VB_SUSP, note="bracket bolted to the front side member that takes the inner end of the lower arm, bolt M12",
     faults="Rusted bolt seizes in the steel sleeve of the bush and has to be cut out.",
     check="soak the bolt with penetrating oil the day before; look for cracks and rust where the bracket meets the "
           "side member.")


def b_strut(P):
    P.cyl(STR0, STR0 + SD * 0.080, 0.0080, "steel_dark", seg=20)
    P.cyl(STR1 - SD * 0.040, STR1 + SD * 0.052, 0.0080, "steel_dark", seg=20)
    P.tube([STR0 + SD * 0.075, STR0 + SD * 0.110, STR0.lerp(STR1, 0.42) + V(0, 0.022, -0.006), STR0.lerp(STR1, 0.60) + V(0, 0.022, -0.006),
            STR1 - SD * 0.085, STR1 - SD * 0.036], 0.0118, "chassis_black", n=8, seg=20)                    # cranked tube
    # rear end in the arm: caster shims, washer, nut
    P.lathe(SEYE, SD, [(0.0085, 0.0185), (0.019, 0.0185), (0.019, 0.0215), (0.0085, 0.0215)], "steel", 28, True)
    P.lathe(SEYE, SD, [(0.0085, -0.0215), (0.019, -0.0215), (0.019, -0.0185), (0.0085, -0.0185)], "steel", 28, True)
    nut(P, SEYE - SD * 0.0215, -SD, 0.016, stud=0.012)
    # front end in the crossmember
    nut(P, STR1 + SD * 0.036, SD, 0.016, stud=0.004)


pair("Trailing_strut_{}", b_strut, src=VB_SUSP,
     check="rear nut and front nut 24 mm hex. Count the caster shims at both ends before taking the strut out and put "
           "back the same number.")


def b_mstrut(P):
    P.lathe(STR1 - SD * 0.013, SD, [(0.0215, 0), (0.0270, 0), (0.0270, 0.026), (0.0215, 0.026)], "chassis_black", 36, True)
    for sg in (-1, 1):                                              # two conical bushes and dished washers
        P.lathe(STR1, SD * sg, [(0.0085, 0.000), (0.0212, 0.000), (0.0212, 0.012), (0.0255, 0.0140), (0.0235, 0.0300),
                                (0.0085, 0.0300)], "bush_rubber", 32, True)
        P.lathe(STR1, SD * sg, [(0.0085, 0.0302), (0.0225, 0.0302), (0.0255, 0.0275), (0.0265, 0.0285), (0.0235, 0.0330),
                                (0.0085, 0.0330)], "zinc", 32, True)


pair("Mount_strut_{}", b_mstrut,
     note="eye at the end of the crossmember with the two front rubber bushes of the tension strut and dished washers",
     faults="Crushed or oil-soaked bushes: knock when braking and pulling away, the wheel moves back and forth in the "
            "arch, twitching steering under braking.",
     check="helper brakes and pulls away gently while you watch the wheel against the arch; the strut must not move "
           "visibly in the eye.")

LKX, LKY, LKU, LKL = -0.045, 0.490, 0.2330, 0.1800        # link: x, y, upper and lower eye height


def b_link(P):
    up, lo = V(LKX, LKY, LKU), V(LKX, LKY, LKL)
    for q in (up, lo):
        P.lathe(q - V(0.009, 0, 0), (1, 0, 0), [(0.0125, 0), (0.0160, 0), (0.0160, 0.018), (0.0125, 0.018)], "zinc", 28, True)
        ri = 0.0092 if q is up else 0.0052
        P.lathe(q - V(0.011, 0, 0), (1, 0, 0), [(ri, 0), (0.0123, 0), (0.0123, 0.022), (ri, 0.022)], "bush_rubber", 28, True)
    P.cyl(up - V(0, 0, 0.0155), lo + V(0, 0, 0.0155), 0.0060, "zinc", seg=14)
    P.cyl(lo - V(0.014, 0, 0), lo + V(0.022, 0, 0), 0.005, "zinc", seg=12)
    P.bolt(lo - V(0.0115, 0, 0), (-1, 0, 0), 0.010, "zinc")


pair("Link_rod_anti_roll_bar_{}", b_link, src=VB_SUSP,
     note="link between the anti-roll bar and the lower arm, two rubber-lined eyes; bolted to the back of the arm (17 mm), the "
          "upper eye is pushed onto the end of the bar",
     check="car on its wheels, grab the link and shake it by hand, or drive slowly over a cobbled road: a light rapid "
           "knock from the front. Cheap part - replace first, then look further.")


def b_disc(P):
    y0 = DI
    face, edge = "disc_face", "cast_iron_rust"
    ylathe(P, 0, R, [(0.0296, HF - 0.0066), (0.0296, HF), (RHAT - 0.003, HF), (RHAT, HF - 0.003), (RHAT, DO + 0.002),
                     (RHAT + 0.002, DO - 0.0004), (RHAT + 0.006, DO - 0.0008)], edge, 72)
    ylathe(P, 0, R, [(RHAT - 0.0066, y0), (RHAT - 0.0066, HF - 0.0066), (0.0296, HF - 0.0066)], edge, 72)
    vent = DT > 0.015
    ylathe(P, 0, R, [(RHAT + 0.006, DO - 0.0008), (RHAT + 0.007, DO), (RD - 0.0025, DO)], face, 72)
    ylathe(P, 0, R, [(RD - 0.0025, DO), (RD - 0.001, DO - 0.0012), (RD, DO - 0.002)], edge, 72)
    ylathe(P, 0, R, [(RD, y0 + 0.002), (RD - 0.001, y0 + 0.0012), (RD - 0.0025, y0)], edge, 72)
    ylathe(P, 0, R, [(RD - 0.0025, y0), (RHAT + 0.004, y0)], face, 72)
    ylathe(P, 0, R, [(RHAT + 0.004, y0), (RHAT - 0.0066, y0)], edge, 72)
    if vent:
        ylathe(P, 0, R, [(RD, DO - 0.002), (RD, DO - 0.007), (RHAT + 0.004, DO - 0.007)], edge, 72)
        ylathe(P, 0, R, [(RHAT + 0.004, y0 + 0.007), (RD, y0 + 0.007), (RD, y0 + 0.002)], edge, 72)
        for i in range(32):
            a = 2 * math.pi * i / 32
            e = V(math.cos(a), 0, math.sin(a))
            P.box(HC + e * 0.100 + Y * (y0 + DT / 2), (0.054, 0.0064, 0.005), edge, rot=(0, -math.degrees(a), 0))
    else:
        ylathe(P, 0, R, [(RD, DO - 0.002), (RD, y0 + 0.002)], edge, 72)
    for a in (HOLE_A[0] + math.radians(45), HOLE_A[2] + math.radians(45)):     # heads of the guide pins
        q = V(0.049 * math.cos(a), 0, R + 0.049 * math.sin(a))
        P.cyl(q + Y * (HF - 0.001), q + Y * (HF + 0.0002), 0.0075, "steel", seg=16)


_dn = ("Front brake disc " + ("239 x 12 solid" if RD < 0.125 else "260 x 20 ventilated") + f", height {DH*1000:g}, "
       f"minimum thickness {DMIN} mm. NOT measured on the car: "
       + ("the size is inferred from the 13-inch wheels (175/70 R13) and from the 21122 version, which had "
          "non-ventilated discs. Measure diameter and thickness before ordering; the 2112 manual gives solid "
          "discs only to some early 8V cars, so a vented 239 x 20 (min. 17.8 mm) is quite possible. The caliper bracket differs between solid and vented discs."
          if RD < 0.125 else "belongs to 14-inch brakes and does not suit the 13-inch wheels in the photos."))
pair("Brake_disc_{}", b_disc, note=_dn, src=S_DISC3,
     faults=f"Below {DMIN} mm, deep grooves, blue heat spots or run-out over 0.15 mm: judder in the pedal and steering "
            "wheel. Always replace in pairs together with the pads. The rust on the edge and hat is normal.",
     check="micrometer at 4 places about 10 mm from the edge. The disc sticks to the hub: 2 bolts M8 in the threaded "
           "holes push it off (if the disc has them), otherwise soft hammer from behind.")
for sfx in ("FL", "FR"):
    bpy.data.objects["Brake_disc_" + sfx]["source"] = S_DISC3


Zl, Ul = (0, 0, 1), (1, 0, 0)          # local frame of the caliper: X radial, Y tangential, Z = world y
RO = RD + 0.0005


def b_pad(y0, sg):
    """y0 = friction face, sg = direction from the disc towards the backing plate."""
    def b(P):
        lo = y0 + sg * 0.012
        low = [(math.sqrt((RHAT + 0.0025) ** 2 - t * t), t) for t in (0.040, 0.028, 0.014, 0, -0.014, -0.028, -0.040)]
        out = k.round_poly([(RO - 0.020, -0.052), (RO - 0.008, -0.052), (RO, -0.030), (RO, 0.030),
                            (RO - 0.008, 0.052), (RO - 0.020, 0.052)] + low, 0.004)
        P.extrude(out, (0, 0, min(lo, lo + sg * 0.005)), Zl, 0.005, "steel_dark", up=Ul)
        for t in (-1, 1):                                                   # two halves with a dust groove
            fr = k.round_poly([(RHAT + 0.0045, t * 0.0012), (RO - 0.003, t * 0.0012), (RO - 0.004, t * 0.030),
                               (RO - 0.014, t * 0.045), (RHAT - 0.006, t * 0.040), (RHAT + 0.0015, t * 0.022)], 0.003)
            P.extrude(fr if t > 0 else fr[::-1], (0, 0, min(y0, lo)), Zl, 0.012, "lining", up=Ul)
        if sg < 0:                                                         # squeal indicator / sensor lead
            P.tube([(RO - 0.004, 0.036, lo - 0.003), (RO + 0.003, 0.040, lo + 0.001), (RO + 0.002, 0.041, y0 - 0.0035)],
                   0.0012, "steel", seg=6)
        P.transform(CAL)
    return b


for lbl, y0, sg in (("inner", DI, -1), ("outer", DO, 1)):
    pair("Brake_pad_" + lbl + "_{}", b_pad(y0, sg),
         note="brake pad 104 x 62 x 17 including the backing plate, OE 2108-3501080; the same pad serves solid and "
              "vented discs",
         src="ATE 13.0460-2965.2 / A.B.S. 36576 for OE 2108-3501080: 104 x 62 x 17.3-17.5 "
             "(https://spareto.co.uk/products/remsa-brake-pad-set-disc-brake/0221-00); " + FAM,
         check="friction material below 2 mm = replace all four (1.5 mm is the absolute limit). The inner pad wears faster when the guide pins "
               "are dry, only the inner one wears when the caliper is seized.")


def b_caliper(P):
    """Cast yoke: frame plate inboard, two bands over the disc with ONE long window between them, outer jaw."""
    r1 = RD + 0.003
    P.extrude(k.round_poly([(RD - 0.006, -0.050), (RD + 0.010, -0.044), (RD + 0.0135, 0), (RD + 0.010, 0.044), (RD - 0.006, 0.050)], 0.006),
              (0, 0, DI - 0.0345), Zl, 0.0115, "cast_iron", up=Ul, bevel=0.0015)
    y0, y1 = DI - 0.030, DO + 0.0295
    for t0, t1 in ((-0.047, -0.027), (0.027, 0.047)):
        a0, a1 = t0 / r1, t1 / r1
        out = [((RD + 0.0135) * math.cos(a0 + (a1 - a0) * i / 5), (RD + 0.0135) * math.sin(a0 + (a1 - a0) * i / 5)) for i in range(6)]
        out += [(r1 * math.cos(a1 - (a1 - a0) * i / 5), r1 * math.sin(a1 - (a1 - a0) * i / 5)) for i in range(6)]
        P.extrude(out, (0, 0, y0), Zl, y1 - y0, "cast_iron", up=Ul, bevel=0.0012)
    P.extrude(k.round_poly([(RD - 0.012, -0.047), (RD + 0.0125, -0.045), (RD + 0.0135, 0), (RD + 0.0125, 0.045),
                            (RD - 0.012, 0.047)], 0.006), (0, 0, DO + 0.0178), Zl, 0.0117, "cast_iron", up=Ul, bevel=0.0015)
    for t in (-0.0285, 0.0285):
        P.extrude(k.round_poly([(RD - 0.052, t - 0.012), (RD - 0.005, t - 0.0155), (RD - 0.005, t + 0.0155),
                                (RD - 0.052, t + 0.012)], 0.009), (0, 0, DO + 0.0178), Zl, 0.0117, "cast_iron", up=Ul,
                  bevel=0.0015)
    P.transform(CAL)


pair("Caliper_{}", b_caliper, src=VB_CAL,
     note="cast yoke of the floating caliper with one long window over the pads, bolted to the aluminium working cylinder "
          "(Cylinder_caliper) by 2 bolts; both slide together on two guide pins. The caliper sits AHEAD of the axle "
          "(workshop pictures; in the photos of the car light metal shows in the front window of the right front wheel)",
     check="after a drive compare the temperature of both wheels by hand; push the yoke in and out by hand with the pads "
           "eased - it must move smoothly. Wheel must turn freely right after releasing the pedal.")


def b_cylinder(P):
    rc = RD - 0.033
    P.lathe((rc, 0, 0), Zl, [(0, 0.6220), (0.0215, 0.6220), (0.0290, 0.6280), (0.0300, 0.6340), (0.0300, DI - 0.0225), (0.0242, DI - 0.0225),
                             (0.0242, DI - 0.040), (0, DI - 0.040)], "alu_cast", 40)
    P.extrude(k.round_poly([(rc - 0.012, -0.050), (rc + 0.024, -0.050), (rc + 0.024, 0.050), (rc - 0.012, 0.050)], 0.010), (0, 0, 0.6330), Zl,
              0.0085, "alu_cast", up=Ul, bevel=0.0012)
    for t in (-1, 1):
        # ear with the guide pin bolt and its locking plate; inside it the bolt to the yoke
        P.extrude(k.round_poly([(rc - 0.012, t * 0.040), (rc + 0.013, t * 0.040), (rc + 0.012, t * 0.077), (rc - 0.011, t * 0.077)][::t], 0.009),
                  (0, 0, 0.6275), Zl, 0.008, "alu_cast", up=Ul)
        P.box((rc + 0.004, t * 0.061, 0.6269), (0.017, 0.028, 0.0010), "zinc")
        P.box((rc + 0.0105, t * 0.066, 0.6235), (0.0010, 0.011, 0.0065), "zinc")                  # tab bent up against the hex
        P.bolt((rc, t * 0.066, 0.6264), (0, 0, -1), 0.008, "zinc", washer=False)
        P.cyl((RD - 0.0115, t * 0.0385, 0.6300), (RD - 0.0115, t * 0.0385, DI - 0.034), 0.0085, "alu_cast", seg=20)
        P.bolt((RD - 0.0115, t * 0.0385, 0.6300), (0, 0, -1), 0.008, "zinc")
    q = V(rc + 0.016, -0.026, 0.640)                                            # bleed nipple, at the top (local -t)
    P.cyl(q, q + V(0.013, -0.009, -0.012), 0.0050, "brass", seg=6)
    P.cyl(q + V(0.009, -0.006, -0.0085), q + V(0.017, -0.0115, -0.0155), 0.0052, "bush_rubber", seg=12)
    P.transform(CAL)


pair("Cylinder_caliper_{}", b_cylinder, system="Brakes", src=VB_CAL,
     note="aluminium working cylinder of the caliper with the 48 mm piston; two ears carry the guide pin bolts (13 mm, the pin "
          "is held with 17 mm) secured by locking plates; bleed nipple at the top, brake hose with a banjo bolt behind",
     faults="Fluid round the boot: worn seal. Piston seized by rust under a torn boot: the wheel drags and runs hot, the inner "
            "pad wears first. Bleed nipple breaks off when rusted in.",
     check="pads: bend the tab of the lower locking plate back, undo only the lower guide pin bolt and swing the caliper up. Bend the "
           "tab over again afterwards. Soak the bleed nipple the day before.")


def b_piston(P):
    r = RD - 0.033
    P.lathe((r, 0, 0), Zl, [(0.0, DI - 0.030), (0.0195, DI - 0.030), (0.0195, DI - 0.0172), (0.0240, DI - 0.0172),
                            (0.0240, DI - 0.040), (0, DI - 0.040)], "chrome", 36)
    P.lathe((r, 0, 0), Zl, [(0.0295, DI - 0.0240), (0.0295, DI - 0.0215), (0.0265, DI - 0.0225), (0.0280, DI - 0.0195),
                            (0.0245, DI - 0.0185), (0.0242, DI - 0.0205)], "bush_rubber", 36, True)
    P.transform(CAL)


pair("Piston_caliper_{}", b_piston, system="Brakes", note="caliper piston 48 mm with its dust boot; the square-section "
     "seal in the bore pulls it back after braking", src="piston 48: Brembo F 41 004; " + FAM,
     faults="Torn boot: water, rust, the piston seizes and the wheel runs hot.",
     check="push the piston in with a clamp before fitting new pads (watch the reservoir level). Pits on the chrome = "
           "new piston and seal kit.")


def b_bracket(P):
    r = RD - 0.033
    y0 = 0.6605
    P.extrude(k.round_poly([(0.0455, -0.030), (0.0455, 0.030), (0.048, 0.060), (0.076, 0.060), (0.074, 0.040), (0.0550, 0.026),
                            (0.0550, -0.026), (0.074, -0.040), (0.076, -0.060), (0.048, -0.060)], 0.006), (0, 0, y0), Zl, 0.009, "cast_iron",
              up=Ul, bevel=0.001)
    for t in (-1, 1):
        o = [(0.056, t * 0.050), (RD - 0.006, t * 0.0535), (RD - 0.018, t * 0.0745), (0.056, t * 0.070)][::t]
        P.extrude(k.round_poly(o, 0.005), (0, 0, y0), Zl, 0.010, "cast_iron", up=Ul, bevel=0.001)
        # over the disc edge and the outboard rail
        ri, ro = RD + 0.0020, min(RD + 0.0120, 0.1390)
        o2 = [(math.sqrt(q * q - tt * tt), t * tt) for q, tt in ((ri, 0.0535), (ro, 0.0535), (ro, 0.0745), (ri, 0.0745))][::t]
        P.extrude(o2, (0, 0, y0), Zl, DO + 0.0165 - y0, "cast_iron", up=Ul)
        o3 = [(RD - 0.050, t * 0.0535), (math.sqrt(ro * ro - 0.0535 ** 2), t * 0.0535), (math.sqrt(ro * ro - 0.068 ** 2), t * 0.068),
              (RD - 0.050, t * 0.0625)][::t]
        P.extrude(o3, (0, 0, DO + 0.0045), Zl, 0.012, "cast_iron", up=Ul)
        # guide pin with bellows boot
        P.cyl((r, t * 0.066, 0.6355), (r, t * 0.066, y0 + 0.002), 0.0048, "steel", seg=14)
        P.corrugated([(r, t * 0.066, 0.6365), (r, t * 0.066, 0.648), (r, t * 0.066, y0)], 0.0085, "bush_rubber",
                     pitch=0.0048, depth=0.0022, seg=16)
        P.bolt((BR_R, t * BR_T, 0.647), (0, 0, -1), 0.010, "zinc")                       # to the knuckle ear
    P.transform(CAL)


pair("Bracket_caliper_{}", b_bracket,
     src=VB_CAL, note="fixed cast bracket with the pad guides, 2 bolts (17 mm) to the knuckle, two guide pins under rubber bellows",
     faults="Dry or rusted guide pins: the caliper does not float, the inner pad wears to metal while the outer one is "
            "almost new; knocking of the caliper over cobbles.",
     check="pull the pins out, clean, grease with silicone or brake grease only (mineral grease swells the bellows). "
           "Clean the pad rails to bare metal.")


def b_shield(P):
    a0, a1 = TH + math.radians(42), TH + math.radians(360 - 42)

    def f(u, v):
        a = a0 + (a1 - a0) * u
        r = 0.045 + (RD - 0.001 - 0.045) * v
        y = 0.6775 + (0.006 if 0.25 < v < 0.95 else 0.0) + (0.005 if v > 0.95 else 0)
        return (r * math.cos(a), min(y, DI - 0.005), R + r * math.sin(a))
    P.sheet(f, 64, 14, "steel_dark", 0.0010)
    for a in (250, 150, 62):
        e = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        P.bolt(HC + e * 0.050 + Y * 0.6785, Y, 0.006, "zinc")


pair("Splash_shield_front_{}", b_shield, system="Brakes",
     note="thin splash shield behind the disc, 3 small bolts to the knuckle, open at the caliper; hide it to see the "
          "inner disc face", faults="Bent shield scrapes on the disc: constant metallic hiss that stops when bent back.",
     check="turn the wheel by hand and listen; bend it away with a screwdriver.")

HOSE_T = V(-0.080, 0.565, 0.4590)            # end of the front brake pipes, also HT in Bay_L3.py; clear of the steered tyre
CALIN = cw(RD - 0.033, 0.006, 0.6225)


def b_hose(P):
    q = CALIN
    P.cyl(q + Y * 0.001, q - Y * 0.0115, 0.0085, "zinc", seg=20)
    P.cyl(q - Y * 0.0115, q - Y * 0.018, 0.0075, "zinc", seg=6)
    a = q - Y * 0.0055
    pts = [a, a + V(0.016, -0.004, 0.010), V(0.110, 0.600, 0.350), V(0.092, 0.586, 0.398), V(0.050, 0.560, 0.432), V(0.000, 0.537, 0.443),
           V(-0.055, 0.530, 0.443), HOSE_T - V(0.001, 0.014, 0.009), HOSE_T - V(0, 0, 0.004)]
    P.tube(pts, 0.0052, "rubber", n=8, seg=12)
    P.cyl(a + V(0.007, -0.001, 0.004), a + V(0.017, -0.004, 0.011), 0.0068, "zinc", seg=12)
    P.cyl(HOSE_T - V(0.001, 0.012, 0.009), HOSE_T - V(0, 0, 0.003), 0.0070, "zinc", seg=12)
    P.cyl(HOSE_T - V(0, 0, 0.004), HOSE_T + V(0, 0, 0.004), 0.0090, "zinc", seg=6)
    plate_path(P, [HOSE_T + V(-0.012, 0, 0.0005), HOSE_T + V(0.014, -0.004, 0.0005), HOSE_T + V(0.050, -0.008, 0.0005)], 0.020, 0.002,
               "chassis_black", (0, 0, 1))                       # bracket on the strut
    fitting(P, HOSE_T + V(0, 0, 0.004), (0, 0, 1))


pair("Brake_hose_{}", b_hose, note="flexible brake hose: banjo bolt with 2 copper washers on the caliper, union in a "
     "bracket at the strut; passes in front of the strut because the caliper is ahead of the axle (route estimated)",
     check="helper presses the pedal: the hose must not bulge. Bend it by hand and look for cracks to the fabric. "
           "Wheel stays braked but frees when the bleed nipple is opened = hose closed inside. New copper washers "
           "every time.")


# --- crossmember and anti-roll bar -------------------------------------------------------------
def b_xmem(P):
    pts = [V(0.410, -0.450, 0.2255), V(0.410, -0.385, 0.2255), V(0.414, -0.300, 0.218), V(0.420, -0.150, 0.210),
           V(0.420, 0.0, 0.210)]
    pts = pts + [V(p.x, -p.y, p.z) for p in reversed(pts[:-1])]
    path = k.spline(pts, 5)
    secs = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        u = V(0, 0, 1)
        s = d.cross(u).normalized()
        secs.append([p + s * a + u * b for a, b in k.round_poly([(-0.022, -0.019), (0.022, -0.019), (0.022, 0.019),
                                                                 (-0.022, 0.019)], 0.007, 3)])
    P.loft(secs, "chassis_black")
    for sy in (-1, 1):
        # rear brackets to the side members (2 bolts each) and the front tie brackets
        P.box((0.372, sy * 0.4640, 0.2365), (0.110, 0.046, 0.005), "chassis_black", bevel=0.001)
        for x in (0.335, 0.360):
            P.bolt((x, sy * 0.4700, 0.2340), (0, 0, -1), 0.010, "zinc")
        plate_path(P, [(0.428, sy * 0.320, 0.222), (0.480, sy * 0.330, 0.240), (0.535, sy * 0.345, 0.275)], 0.034, 0.005,
                   "chassis_black", (0, 1, 0))
        P.bolt((0.523, sy * 0.3415, 0.265), (0, -sy, 0), 0.008, "zinc")
    P.box((0.420, 0.10, 0.234), (0.044, 0.050, 0.016), "chassis_black", bevel=0.002)        # lug of the engine stay
    P.bolt((0.420, 0.10, 0.242), (0, 0, 1), 0.010, "zinc")


P = part("Front_axle_crossmember", check="measure from both strut eyes to the same body holes; more than a few mm difference = bent.")
b_xmem(P)
P.done()

P = part("Anti_roll_bar", src=VB_SUSP, note="18 mm anti-roll bar BEHIND the axle: from the links back under the side members to two "
         "rubber cushions on the floor, then across the car under the exhaust; route between those points estimated",
         check="disconnect one link and move the bar by hand - it must turn stiffly in the bushes without a clunk.")
half = [V(LKX + 0.012, LKY, LKU), V(LKX - 0.025, LKY, LKU), V(-0.130, 0.480, 0.2300), V(-0.200, 0.450, 0.2230), V(-0.260, 0.418, 0.2200),
        V(-0.350, 0.362, 0.2195), V(-0.405, 0.318, 0.2190), V(-0.424, 0.272, 0.2185), V(-0.425, 0.228, 0.2170), V(-0.425, 0.185, 0.2020),
        V(-0.425, 0.140, 0.1780), V(-0.425, 0.100, 0.1720), V(-0.425, 0.0, 0.1720)]
P.tube(half + [V(p.x, -p.y, p.z) for p in reversed(half[:-1])], 0.0090, "chassis_black", n=8, seg=16)
P.done()


def b_arbbush(P):
    q = V(-0.4245, 0.2500, 0.2182)
    P.box(q, (0.034, 0.034, 0.030), "bush_rubber", bevel=0.006)
    P.sheet(lambda u, v: (q.x + 0.0185 * math.cos(math.pi * (1 + u)) * min(1, 1.35 * abs(math.cos(math.pi * u)) ** 0.35 + 0.0),
                          q.y - 0.012 + 0.024 * v, q.z - 0.0165 * math.sin(math.pi * u) ** 0.45), 20, 1, "zinc", 0.002)
    for sx in (-1, 1):
        P.box(q + V(sx * 0.027, 0, 0.001), (0.022, 0.024, 0.003), "zinc")
        P.bolt(q + V(sx * 0.029, 0, -0.0005), (0, 0, -1), 0.008, "zinc")
    P.box(q + V(0, 0, 0.0170), (0.078, 0.032, 0.005), "chassis_black", bevel=0.001)


pair("Bush_anti_roll_bar_{}", b_arbbush, sfx=("L", "R"), src=VB_SUSP,
     note="rubber cushion of the anti-roll bar with its steel bracket on the floor behind the front axle, 2 nuts (13 mm); the slit "
          "of the cushion faces forward",
     check="silicone spray on the bushes: if the creak stops for a day, replace them. Dry fit, no mineral grease.")

# =============================================================================================
# STEERING
# =============================================================================================
JO = V(-0.150, 0.592, 0.4520)              # outer ball centre
T_IN = V(RACK_X + 0.050, 0.030, RACK_Z)
TD = (JO - T_IN).normalized()


def b_starm(P):
    pts = [sp(0.06) + V(-0.014, 0, 0.0), V(-0.070, 0.594, 0.4275), V(-0.115, 0.593, 0.4265), V(-0.150, 0.592, 0.4265)]
    plate_path(P, k.spline(pts, 4), lambda f: 0.034 - 0.014 * f, 0.0095, "chassis_black", (0, 0, 1))
    P.lathe((-0.150, 0.592, 0.4205), (0, 0, 1), [(0.0062, 0), (0.0145, 0), (0.0145, 0.0125), (0.0072, 0.0125)], "chassis_black", 28, True)
    P.lathe(sp(0.02), SA, [(0.0256, 0), (0.0290, 0.002), (0.0290, 0.028), (0.0256, 0.030)], "chassis_black", 32)


pair("Steering_arm_{}", b_starm, check="cracks at the weld to the strut tube; a bent arm shows as wrong toe.")


def b_rodball(P):
    P.lathe(JO, (0, 0, 1), [(0, -0.0085), (0.0135, -0.008), (0.0165, -0.003), (0.0165, 0.007), (0.0135, 0.011), (0, 0.012)],
            "cast_iron", 28)
    P.lathe(JO, (0, 0, -1), [(0.0135, 0.0065), (0.0160, 0.0085), (0.0135, 0.0110), (0.0145, 0.0125), (0.0078, 0.0132)],
            "bush_rubber", 28)
    P.cyl(JO - V(0, 0, 0.008), JO - V(0, 0, 0.049), 0.0066, "steel", r2=0.0050, seg=16)
    nut(P, JO - V(0, 0, 0.0316), (0, 0, -1), 0.011, stud=0.003, split_pin=True)


pair("Ball_joint_rod_{}", b_rodball,
     note="outer ball joint of the tie rod: tapered pin down through the steering arm, castle nut with split pin, "
          "rubber boot",
     faults="Worn joint: knock and free play in the steering. Torn boot: the joint is worn within months.",
     check="hand on the joint while a helper rocks the steering wheel: play is felt directly. Always a new split pin; "
           "press the taper out with a puller.")


def b_tie(P):
    a, b = T_IN, T_IN + TD * 0.430
    P.lathe(a - V(0.011, 0, 0), (1, 0, 0), [(0.0125, 0), (0.0175, 0), (0.0175, 0.022), (0.0125, 0.022)], "chassis_black", 28, True)
    P.lathe(a - V(0.012, 0, 0), (1, 0, 0), [(0.0055, 0), (0.0123, 0), (0.0123, 0.024), (0.0055, 0.024)], "bush_rubber", 28, True)
    P.cyl(a + TD * 0.017, b - TD * 0.045, 0.0088, "chassis_black", seg=20)
    P.cyl(b - TD * 0.050, b - TD * 0.018, 0.0125, "chassis_black", seg=20)
    P.cyl(b - TD * 0.018, b, 0.0075, "zinc", seg=16)


pair("Tie_rod_{}", b_tie, check="helper turns the wheel left and right a little: the inner end must not move against "
     "the plate on the rack.")


def b_rodend(P):
    b = T_IN + TD * 0.430
    P.cyl(b - TD * 0.014, b - TD * 0.006, 0.0125, "zinc", seg=6)                   # lock nut
    P.cyl(b - TD * 0.006, b + TD * 0.016, 0.0110, "zinc", seg=6)                   # adjusting sleeve
    P.cyl(b + TD * 0.016, b + TD * 0.024, 0.0125, "zinc", seg=6)
    P.cyl(b + TD * 0.024, JO - TD * 0.013, 0.0098, "cast_iron", seg=20)


pair("Rod_end_{}", b_rodend, note="rod end with the threaded adjusting sleeve and two lock nuts (24 mm): turning the "
     "sleeve sets the toe; length estimated",
     check="before dismantling measure the free thread or count the turns, so that the car can be driven to the "
           "alignment shop.")

P = part("Rack_steering", check="engine off, rock the steering wheel by a few degrees: a dull knock from the bulkhead = rack bush "
         "or preload. Preload nut (17 mm octagon) by 1/24 turn at a time, steering must still return by itself.")
rx = V(RACK_X, 0, RACK_Z)
P.cyl(rx + Y * -0.300, rx + Y * 0.360, 0.0230, "alu_cast", seg=32)
P.cyl(rx + Y * 0.265, rx + Y * 0.372, 0.0285, "alu_cast", seg=32)
P.cyl(rx + Y * -0.312, rx + Y * -0.296, 0.0265, "plastic_black", seg=28)          # end cap
P.cyl(rx + V(0.018, 0.318, -0.010), rx + V(0.046, 0.318, -0.022), 0.0190, "alu_cast", seg=24)      # preload plunger
P.cyl(rx + V(0.046, 0.318, -0.022), rx + V(0.052, 0.318, -0.0245), 0.0150, "zinc", seg=8)
P.done()

P = part("Boot_seal_rack", check="squeeze the folds open and look for cracks; fresh dirt or water inside = replace "
         "at once, the rack rusts within one winter.")
for s in (-1, 1):
    P.corrugated([rx + Y * s * y for y in (0.046, 0.090, 0.130, 0.165)], 0.0370, "bush_rubber", pitch=0.0115, depth=0.0060, seg=28)
    P.clamp(rx + Y * s * 0.170, Y, 0.0245, "steel", 0.007, (1, 0, 0))
P.lathe(rx - Y * 0.047, Y, [(0.0233, 0), (0.0375, 0), (0.0375, 0.094), (0.0233, 0.094)], "bush_rubber", 32, True)
P.done()

P = part("Carrier_rods", note="plate on the rack to which both tie rods are bolted through their rubber bushes; 2 bolts "
         "with a locking plate", faults="Loose bolts: knock and play in the steering.",
         check="bend the tabs of the locking plate over again after tightening.")
P.box(rx + V(0.0395, 0, 0), (0.005, 0.090, 0.030), "chassis_black", bevel=0.001)
P.box(rx + V(0.0650, 0, 0), (0.003, 0.090, 0.026), "zinc", bevel=0.0008)
for y in (-0.030, 0.030):
    P.cyl(rx + V(0.037, y, 0), rx + V(0.068, y, 0), 0.0050, "zinc", seg=12)
    P.bolt(rx + V(0.0665, y, 0), (1, 0, 0), 0.010, "zinc")
P.done()

for nm, yb in (("L", 0.235), ("R", -0.250)):
    P = part("Clip_rack_" + nm, note="rack clamp with rubber support, 2 studs M8 with 13 mm nuts on the bulkhead",
             check="helper turns the steering wheel at a standstill: the housing must not move sideways in the clamps.")
    q = rx + Y * yb
    P.lathe(q - Y * 0.018, Y, [(0.0232, 0), (0.0305, 0), (0.0305, 0.036), (0.0232, 0.036)], "bush_rubber", 32, True)
    arc = [q + V(0.0318 * math.cos(math.radians(a)), 0, 0.0318 * math.sin(math.radians(a))) for a in range(-90, 91, 12)]
    pts = [q + V(-0.034, 0, -0.050), q + V(-0.024, 0, -0.0345)] + arc + [q + V(-0.024, 0, 0.0345), q + V(-0.034, 0, 0.050)]
    secs = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        u = d.cross(Y).normalized()
        secs.append([p + Y * a + u * b for a, b in ((-0.013, -0.0015), (0.013, -0.0015), (0.013, 0.0015), (-0.013, 0.0015))])
    P.loft(secs, "zinc")
    P.box(q + V(-0.040, 0, 0), (0.006, 0.040, 0.120), "chassis_black", bevel=0.001)
    for sz in (-1, 1):
        nut(P, q + V(-0.036, 0, sz * 0.052), (1, 0, 0), 0.008, stud=0.008)
    P.done()

PB, PT = V(RACK_X, 0.330, RACK_Z - 0.030), V(RACK_X - 0.050, 0.335, RACK_Z + 0.060)
PD = (PT - PB).normalized()
P = part("Pinion_steering", faults="Worn pinion bearing or seal: play and oil film at the coupling.",
         check="rubber cap over the pinion end must be in place; water here seizes the bearing.")
P.cyl(PB, PT - PD * 0.022, 0.0240, "alu_cast", seg=28)
P.lathe(PT - PD * 0.024, PD, [(0.028, 0), (0.028, 0.008), (0.021, 0.012), (0.019, 0.018), (0.0085, 0.020)], "bush_rubber", 28)
P.cyl(PT - PD * 0.010, PT + PD * 0.008, 0.0080, "steel", seg=18)
P.done()

SHT = V(-0.520, 0.325, 0.640)                 # upper joint, under the column of Interior_L3 (CY)
SHD = (SHT - PT).normalized()
C0, C1 = PT + SHD * 0.010, PT + SHD * 0.026
P = part("Universal_joint_steering_lower", check="grip the shaft above and below the coupling and twist: no visible "
         "crack may open in the rubber.")
P.lathe((C0 + C1) / 2 - SHD * 0.006, SHD, [(0.009, 0), (0.028, 0), (0.029, 0.003), (0.029, 0.009), (0.028, 0.012), (0.009, 0.012)],
        "bush_rubber", 32, True)
m = k.frame(SHD)
for i in range(4):
    a = math.pi / 2 * i
    q = (C0 + C1) / 2 + m @ V(0.020 * math.cos(a), 0.020 * math.sin(a), 0)
    dd = SHD if i % 2 else -SHD
    P.bolt(q + dd * 0.006, dd, 0.007, "zinc")
    P.cyl(q - dd * 0.009, q + dd * 0.004, 0.0035, "zinc", seg=10)
for sg, off in ((1, 0.0075), (-1, -0.0075)):
    a = 0 if sg < 0 else 1
    u = m @ (V(1, 0, 0) if sg < 0 else V(0, 1, 0))
    q = (C0 + C1) / 2 + SHD * off
    plate_path(P, [q - u * 0.027, q, q + u * 0.027], 0.020, 0.003, "steel_dark", SHD)
P.done()

P = part("Intermediate_shaft_steering", check="look at the shaft while a helper rocks the wheel: both ends must turn "
         "together. Mark its position on the splines before pulling it off, otherwise the steering wheel is crooked.")
P.cyl(C1 + SHD * 0.0005, C1 + SHD * 0.030, 0.0145, "steel_dark", seg=20)
P.cyl(C1 + SHD * 0.030, SHT - SHD * 0.030, 0.0105, "steel_dark", seg=20)
P.cyl(C1 + SHD * 0.075, C1 + SHD * 0.082, 0.0150, "bush_rubber", seg=20)
q = C1 + SHD * 0.018
x = m.col[0]
P.bolt(q + x * 0.013, x, 0.008, "zinc")
P.done()

P = part("Universal_joint_steering_upper", note="universal joint between the intermediate shaft and the shaft of Steering_column (Interior_L3), in the footwell just behind the "
         "bulkhead opening: two yokes, cross with needle bearings, pinch bolt M8 (13 mm)",
         faults="Dry or worn cross: click and play at the centre position, notchy steering.",
         check="reachable from the driver's footwell; hold the lower yoke and rock the wheel. Loose pinch bolt is the "
               "most frequent and cheapest cause.")
UD = (V(-1.020, 0.325, 0.93) - SHT).normalized()           # along the column to the steering wheel of Interior_L3
for d, sg in ((-SHD, 0), (UD, 1)):
    mm = k.frame(d)
    u = mm.col[sg]
    P.cyl(SHT + d * 0.020, SHT + d * 0.042, 0.0150, "steel_dark", seg=24)
    for s in (-1, 1):
        P.box(SHT + u * s * 0.0140 + d * 0.010, (0.001, 0.001, 0.001), "steel_dark")
        plate_path(P, [SHT + u * s * 0.0150 - d * 0.008, SHT + u * s * 0.0150 + d * 0.008, SHT + u * s * 0.0115 + d * 0.026],
                   0.018, 0.004, "steel_dark", u)
        P.cyl(SHT + u * s * 0.0135, SHT + u * s * 0.0178, 0.0062, "steel", seg=16)
    P.cyl(SHT - u * 0.014, SHT + u * 0.014, 0.0045, "steel", seg=14)
P.done()

# =============================================================================================
# REAR AXLE
# =============================================================================================
PIV = V(-2.000, 0.560, 0.310)
OPEN = HR - 0.0675                         # drum open edge 0.6575
SHY = OPEN - 0.008                         # backing plate outer face 0.6495
CYLY = SHY + 0.019
WEBY = OPEN + 0.025
DB, DT_ = V(RX + 0.040, 0.530, 0.250), V(RX + 0.040, 0.500, 0.720)
DA = (DT_ - DB).normalized()


def dp(f):
    return DB + (DT_ - DB) * f


def b_rbush(P):
    a, b = V(PIV.x, 0.530, PIV.z), V(PIV.x, 0.590, PIV.z)
    P.lathe(a, Y, [(0.0075, -0.002), (0.0120, -0.002), (0.0120, 0.062), (0.0075, 0.062)], "steel", 28, True)
    P.lathe(a, Y, [(0.0122, 0), (0.0255, 0.004), (0.0315, 0.002), (0.0315, 0.006), (0.0268, 0.008), (0.0268, 0.052),
                   (0.0315, 0.054), (0.0315, 0.058), (0.0255, 0.056), (0.0122, 0.060)], "bush_rubber", 32, True)
    P.cyl(a - Y * 0.012, b + Y * 0.012, 0.0070, "zinc", seg=14)


pair("Bushing_arm_{}", b_rbush, sfx=("L", "R"),
     check="pry the arm forwards and back at the bracket; cracks round the sleeve or a shifted centre = replace both "
           "sides. Tighten the bolt only on loaded suspension.")


def b_rmount(P):
    for y in (0.5225, 0.5945):
        P.extrude(k.round_poly([(-0.026, -0.022), (-0.026, 0.022), (0.066, 0.044), (0.066, -0.044)], 0.016),
                  (PIV.x, y, PIV.z), Y, 0.003, "chassis_black")
    P.box((PIV.x, 0.560, 0.3775), (0.110, 0.090, 0.004), "chassis_black", bevel=0.001)
    P.bolt((PIV.x, 0.5975, PIV.z), Y, 0.014, "zinc")
    nut(P, (PIV.x, 0.5225, PIV.z), -Y, 0.014, stud=0.006)
    for x in (-0.042, 0.042):
        P.bolt((PIV.x + x, 0.548 if x < 0 else 0.572, 0.3755), (0, 0, -1), 0.010, "zinc")


pair("Mount_arm_rear_{}", b_rmount, sfx=("L", "R"), note="bracket of the rear arm bolted to the floor side member, "
     "through bolt M12 with nut", faults="Rust round the bracket bolts in the floor = structural damage, fails the "
     "roadworthiness test. Bolts often shear off.",
     check="tap the floor round the bracket with a screwdriver handle; a dull soft sound = rust.")


def b_rarm(P):
    P.lathe(V(PIV.x, 0.534, PIV.z), Y, [(0.0270, 0), (0.0330, 0), (0.0330, 0.052), (0.0270, 0.052)], "chassis_black", 36, True)
    pts = [(-2.028, 0.560, 0.309, 0.020, 0.024), (-2.080, 0.561, 0.306, 0.021, 0.026), (-2.180, 0.566, 0.301, 0.021, 0.028),
           (-2.300, 0.574, 0.296, 0.021, 0.028), (-2.420, 0.576, 0.292, 0.021, 0.030), (-2.470, 0.580, 0.2915, 0.022, 0.034),
           (-2.522, 0.584, 0.2915, 0.020, 0.034), (-2.534, 0.586, 0.2915, 0.012, 0.024)]
    P.loft([[V(x, y + w * a, z + h * b) for a, b in k.superellipse(2, 2, 24, 3.2)] for x, y, z, w, h in pts], "chassis_black")


pair("Arm_rear_{}", b_rarm, sfx=("L", "R"), note="trailing arm, tubular of changing section, welded to the twist beam",
     check="wire-brush the welds to the beam and to the damper bracket and look for hairline cracks.")


def b_rflange(P):
    P.extrude(k.round_poly([(-0.050, -0.050), (-0.050, 0.050), (0.050, 0.050), (0.050, -0.050)], 0.014), (RX, SHY - 0.014, R), Y,
              0.008, "chassis_black", bevel=0.001)
    for a in range(4):
        q = V(RX + 0.034 * (1 if a % 2 else -1), 0, R + 0.034 * (1 if a > 1 else -1))
        P.bolt(q + Y * (SHY - 0.014), -Y, 0.010, "zinc")
    for sz in (-1, 1):                                       # gussets arm -> flange
        P.box((RX - 0.002, 0.618, R + sz * 0.026), (0.074, 0.036, 0.006), "chassis_black", bevel=0.001)
    P.cyl((RX, 0.600, R), (RX, SHY - 0.013, R), 0.024, "chassis_black", seg=28)


pair("Flange_arm_{}", b_rflange, sfx=("L", "R"), check="the four bolts M10 hold both the stub axle and the backing "
     "plate; tighten after every bearing job.")


def b_pin(P):
    ylathe(P, RX, R, [(0.0, SHY - 0.008), (0.040, SHY - 0.008), (0.040, SHY + 0.004), (0.022, SHY + 0.008), (0.0150, SHY + 0.016),
                      (0.0150, HR - 0.012), (0.0100, HR - 0.010), (0.0100, HR + 0.007), (0, HR + 0.008)], "steel", 32)
    ylathe(P, RX, R, [(0.0102, HR - 0.0105), (0.0185, HR - 0.0105), (0.0185, HR - 0.0075), (0.0102, HR - 0.0075)], "steel", 28, True)
    P.cyl((RX, HR - 0.0075, R), (RX, HR + 0.0035, R), 0.0173, "zinc", seg=6)
    ylathe(P, RX, R, [(0.0102, HR + 0.0035), (0.0145, HR + 0.0035), (0.0142, HR + 0.0065), (0.0102, HR + 0.0065)], "zinc", 28, True)


pair("Pin_hub_{}", b_pin, sfx=("RL", "RR"), add="Stub axle with thrust washer and staked nut M20.",
     check="play at the raised wheel = bearing. The nut is tightened to about 186-226 Nm and staked; it is not "
           "adjusted like a taper bearing.")


def b_rbear(P):
    ylathe(P, RX, R, [(0.0152, SHY + 0.018), (0.0200, SHY + 0.018), (0.0200, HR - 0.0110), (0.0152, HR - 0.0110)], "steel", 36, True)
    ylathe(P, RX, R, [(0.0203, SHY + 0.0185), (0.0250, SHY + 0.0185), (0.0250, HR - 0.0115), (0.0203, HR - 0.0115)], "bush_rubber", 36, True)
    ylathe(P, RX, R, [(0.0252, SHY + 0.018), (0.0298, SHY + 0.018), (0.0298, HR - 0.0110), (0.0252, HR - 0.0110)], "steel", 36, True)


pair("Bearing_hub_rear_{}", b_rbear, sfx=("RL", "RR"), system="Rear_axle",
     src=VB_DRUM, note="double-row rear hub bearing pressed into the hub (Hub_rear), NOT into the drum; held by a circlip", faults="Hum from the rear that rises with speed "
     "and does not change with engine speed; play at the wheel.",
     check="spin the raised wheel and listen with a screwdriver against the arm. Pressed out = always replaced.")


def b_rhub(P):
    ylathe(P, RX, R, [(0.0300, SHY + 0.013), (0.0365, SHY + 0.013), (0.0365, HR - 0.0175), (0.0400, HR - 0.0150), (0.0620, HR - 0.0150),
                      (0.0625, HR - 0.0145), (0.0625, HR - 0.0075), (0.0620, HR - 0.0070), (0.0330, HR - 0.0070), (0.0292, HR - 0.0065),
                      (0.0290, HR + 0.0040), (0.0270, HR + 0.0040), (0.0270, HR - 0.0095), (0.0300, HR - 0.0100)], "steel", 60, True)
    for a in HOLE_A:                                                     # 4 threads for the wheel bolts
        q = V(RX + 0.049 * math.cos(a), 0, R + 0.049 * math.sin(a))
        P.cyl(q + Y * (HR - 0.0072), q + Y * (HR - 0.0067), 0.0062, "steel_dark", seg=18)
    for a in (HOLE_A[0] + math.radians(45), HOLE_A[2] + math.radians(45)):    # 2 threads for the guide pins of the drum
        q = V(RX + 0.049 * math.cos(a), 0, R + 0.049 * math.sin(a))
        P.cyl(q + Y * (HR - 0.0072), q + Y * (HR - 0.0067), 0.0042, "steel_dark", seg=14)


pair("Hub_rear_{}", b_rhub, sfx=("RL", "RR"), system="Rear_axle", src=VB_DRUM,
     note="rear hub: flange with 4 threads for the wheel bolts and 2 for the guide pins of the drum; the bearing sits inside, the drum "
          "is a separate casting pulled over the flange",
     faults="Rust between hub flange and drum holds the drum fast; a hub that was hammered on runs out of true.",
     check="drum off, turn the hub by hand: it must run silently and without play. Clean the flange to bare metal and grease it thinly "
           "before the drum goes back.")


def b_cap(P):
    ylathe(P, RX, R, [(0.0262, HR - 0.006), (0.0268, HR - 0.006), (0.0268, HR + 0.0042), (0.0285, HR + 0.0046), (0.0275, HR + 0.0110), (0.024, HR + 0.0155),
                      (0, HR + 0.0165)], "zinc", 40)


pair("Hub_cap_rear_{}", b_cap, sfx=("RL", "RR"), system="Rear_axle", note="pressed grease cap over the stub axle nut "
     "(hidden under the wheel's centre cap)", faults="Lost or dented cap: water in the bearing.",
     check="tap it out sideways with a chisel round the rim; fit a new one if it no longer sits tight.")


def b_beam(P):
    # V-section pressing, open side down and to the rear, 5 mm thick, flaring at the arms
    n = 24
    secs = []
    for i in range(n + 1):
        y = -0.552 + 1.104 * i / n
        e = max(0, (abs(y) - 0.42) / 0.136) ** 2
        w, h, lo = 0.044 + 0.022 * e, 0.052, 0.052 - 0.026 * e
        out = [(-w, -lo), (-w * 0.80, -lo * 0.55), (-0.020, h * 0.80), (-0.010, h), (0.010, h), (0.020, h * 0.80), (w * 0.80, -lo * 0.55),
               (w, -lo)]
        inn = [(a * 0.90, b - 0.0065) if abs(a) < 0.03 else (a - math.copysign(0.0055, a), b)
               for a, b in reversed(out)]
        secs.append([V(-2.120 + a, y, 0.288 + b) for a, b in out + inn])
    P.loft(secs, "chassis_black", sharp=25)



P = part("Rear_beam", note="twist beam of V-section, 5 mm steel, open downwards, welded to both trailing arms; it "
         "twists when one side deflects, so it must never be used as a jacking point",
         check="knock out the mud from inside the V and look for rust-through and cracks at both ends.")
b_beam(P)
P.done()


def b_rbr(P):
    for y in (0.5045, 0.5515):
        P.extrude(k.round_poly([(-0.018, -0.018), (-0.018, 0.018), (0.024, 0.026), (0.036, 0.0), (0.024, -0.026)], 0.008),
                  (DB.x, y, DB.z), Y, 0.004, "chassis_black", up=(0, 0, 1))
    P.box((DB.x, 0.540, DB.z + 0.0225), (0.050, 0.070, 0.004), "chassis_black")
    P.cyl((DB.x, 0.498, DB.z), (DB.x, 0.562, DB.z), 0.0058, "zinc", seg=14)
    P.bolt((DB.x, 0.5555, DB.z), Y, 0.012, "zinc")
    nut(P, (DB.x, 0.5045, DB.z), -Y, 0.012, stud=0.006)


pair("Bracket_damper_{}", b_rbr, sfx=("L", "R"), note="two-cheek bracket on the arm for the lower damper eye, bolt M12",
     faults="Seized bolt in the damper eye: heat or cut. A spacer here means the rear has been raised.",
     check="measure the eye position against the arm; look for lifting spacers.")


def b_rdamp(P):
    P.lathe(DB - Y * 0.019, Y, [(0.0125, 0), (0.0185, 0), (0.0185, 0.038), (0.0125, 0.038)], "chassis_black", 28, True)
    P.lathe(DB - Y * 0.021, Y, [(0.0060, 0), (0.0123, 0), (0.0123, 0.042), (0.0060, 0.042)], "bush_rubber", 28, True)
    P.cyl(DB + DA * 0.0175, dp(0.60), 0.0175, "chassis_black", seg=28)
    P.lathe(dp(0.60), DA, [(0.0178, -0.004), (0.0178, 0.003), (0.0120, 0.006), (0.0080, 0.006)], "steel_dark", 28)


pair("Damper_rear_{}", b_rdamp, sfx=("L", "R"), check="oily tube = leaking. Bounce test as at the front; replace in "
     "pairs. Undo the top nut from the boot or cabin side under the trim.")


def b_rrod(P):
    P.cyl(dp(0.60), dp(1.0), 0.0079, "chrome", seg=20)
    P.cyl(dp(1.0), dp(1.06), 0.0050, "zinc", seg=14)
    P.lathe(dp(0.78), DA, [(0.0082, 0), (0.016, 0), (0.0195, 0.010), (0.016, 0.018), (0.0215, 0.028), (0.0215, 0.055), (0.0082, 0.055)],
            "pu_foam", 24, True)


pair("Piston_rod_rear_{}", b_rrod, sfx=("L", "R"), note="chromed piston rod 15.8 mm with polyurethane bump stop",
     faults="Crumbled bump stop: hard knock at the rear with a loaded car.", check="lift the boot, look at the rod and the stop.")


def b_rboot(P):
    P.corrugated([dp(0.66 + 0.28 * i / 6) for i in range(7)], 0.0275, "bush_rubber", pitch=0.0125, depth=0.0045, seg=22)


pair("Boot_damper_rear_{}", b_rboot, sfx=("L", "R"), system="Rear_axle", note="dust boot of the rear damper rod (hide it to "
     "see the rod and the bump stop)", faults="Split boot: dirt on the rod, leaking damper.", check="look between the coils.")


def b_rcup(P):
    P.lathe(dp(0.28), DA, [(0.0178, -0.010), (0.034, -0.006), (0.056, -0.002), (0.060, 0.006), (0.0620, 0.006), (0.0585, -0.0045),
                           (0.034, -0.0085), (0.0178, -0.013)], "chassis_black", 40, True)


pair("Cup_spring_rear_{}", b_rcup, sfx=("L", "R"), check="mud packed in the cup rusts it through together with the spring end; "
     "wash it out.")


def b_rspring(P):
    P.tube(helix(dp(0.28) - DA * 0.002, dp(0.95), (0.108 - 0.011) / 2, 0.0055, 6.5), 0.0055, "spring_black", seg=10, smooth=False)


pair("Spring_rear_{}", b_rspring, sfx=("L", "R"), check="compare arch heights left and right on level ground; look at the first "
     "and last coil for a break.")


def b_rtop(P):
    P.lathe(dp(0.95), DA, [(0.012, -0.001), (0.050, -0.002), (0.056, -0.007), (0.058, -0.005), (0.051, 0.0015), (0.012, 0.0025)],
            "chassis_black", 36, True)
    P.lathe(dp(0.95), DA, [(0.0085, 0.003), (0.045, 0.003), (0.045, 0.010), (0.030, 0.016), (0.022, 0.030), (0.0085, 0.030)],
            "bush_rubber", 32, True)
    P.lathe(dp(0.95), DA, [(0.0055, 0.030), (0.022, 0.030), (0.022, 0.0325), (0.0055, 0.0325)], "zinc", 28, True)
    nut(P, dp(0.95) + DA * 0.0325, DA, 0.010, stud=0.006)


pair("Upper_mount_rear_{}", b_rtop, sfx=("L", "R"), add="Spring seat with rubber cushions, washer and nut on the rod.",
     check="helper bounces the rear while you hold the nut area from the boot; a clunk = worn cushions.")

SHK = V(-2.085, 0.628, 0.3260)
P = part("Mount_regulator_on_beam", src=VB_REG, note="lug with pin on the outer side of the left rear arm; carries the shackle of the regulator's spring lever",
         check="the shackle must swing freely; grease the pin.")
q = V(SHK.x, 0.5600, 0.3060)
P.box((q.x, 0.5905, 0.3060), (0.034, 0.014, 0.030), "chassis_black", bevel=0.001)
P.cyl((q.x, 0.5960, SHK.z - 0.020), (q.x, SHK.y - 0.006, SHK.z - 0.020), 0.0055, "chassis_black", seg=16)
P.done()

# =============================================================================================
# REAR BRAKES
# =============================================================================================


def b_drum(P):
    red = "drum_red"
    ylathe(P, RX, R, [(0.1000, OPEN + 0.050), (0.1000, OPEN)], "disc_face", 72)
    ylathe(P, RX, R, [(0.1000, OPEN), (0.1275, OPEN), (0.1280, OPEN + 0.001), (0.1280, OPEN + 0.009), (0.1270, OPEN + 0.010),
                      (0.1165, OPEN + 0.016), (0.1160, HR - 0.014), (0.1130, HR - 0.0095), (0.1080, HR - 0.0085), (0.0700, HR - 0.0045),
                      (0.0680, HR), (0.0302, HR), (0.0302, HR - 0.0065), (0.0645, HR - 0.0065), (0.0690, HR - 0.0175),
                      (0.1000, OPEN + 0.050)], red, 72)
    for i in range(48):                                    # cooling fins on the outside of the shell
        a = 2 * math.pi * i / 48
        e = V(math.cos(a), 0, math.sin(a))
        P.box(V(RX, 0, R) + e * 0.1185 + Y * (OPEN + 0.0315), (0.0085, 0.036, 0.0030), red, rot=(0, -math.degrees(a), 0))
    for a in HOLE_A:
        q = V(RX + 0.049 * math.cos(a), 0, R + 0.049 * math.sin(a))
        P.cyl(q + Y * (HR - 0.0005), q + Y * (HR + 0.0002), 0.0068, "steel_dark", seg=18)
    for i, a in enumerate((HOLE_A[0] + math.radians(45), HOLE_A[2] + math.radians(45))):
        q = V(RX + 0.049 * math.cos(a), 0, R + 0.049 * math.sin(a))
        P.cyl(q + Y * (HR - 0.001), q + Y * (HR + 0.0002), 0.0080, "bolt_rusty", seg=16)     # guide pin heads
    for a in (0.55, 0.55 + math.pi):                       # threaded holes for pulling the drum
        q = V(RX + 0.088 * math.cos(a), 0, R + 0.088 * math.sin(a))
        P.cyl(q + Y * (HR - 0.0075), q + Y * (HR - 0.0062), 0.0045, "steel_dark", seg=14)


pair("Brake_drum_{}", b_drum, sfx=("RL", "RR"), add="Cast iron, rust-red behind the spokes in the photos, with cooling "
     "fins round the shell. Separate from the hub: held by 2 guide pins (12 mm hex on this family) and the wheel bolts. Hide it (and the wheel) to see the shoes and the handbrake mechanism.",
     check="inner diameter max. 201.5 mm. To pull a stuck drum: release the handbrake, slacken the equaliser, turn two "
           "M8 bolts into the threaded holes evenly.")


def b_back(P):
    y = SHY
    ylathe(P, RX, R, [(0.0410, y - 0.0050), (0.0410, y), (0.0700, y), (0.0740, y - 0.003), (0.0900, y - 0.003), (0.0940, y),
                      (0.1180, y), (0.1200, y + 0.004), (0.1240, y + 0.004), (0.1240, y + 0.002), (0.1215, y + 0.002), (0.1195, y - 0.0018),
                      (0.0930, y - 0.0018), (0.0890, y - 0.0050)], "steel_dark", 60, True)
    for sx in (-1, 1):                                     # inspection hole plug, hold-down pin heads
        P.cyl((RX + sx * 0.072, y - 0.0065, R), (RX + sx * 0.072, y - 0.0045, R), 0.0055, "zinc", seg=16)
    P.cyl((RX + 0.060, y - 0.0065, R - 0.060), (RX + 0.060, y - 0.003, R - 0.060), 0.0090, "bush_rubber", seg=20)
    for x in (-0.012, 0.012):                              # wheel cylinder bolts
        P.bolt((RX + x, y - 0.005, R + 0.066), -Y, 0.006, "zinc")


pair("Shield_brake_{}", b_back, sfx=("RL", "RR"), note="brake backing plate: bolted between the stub axle and the arm flange, "
     "carries the wheel cylinder, shoe anchor, hold-down springs and the cable grommet; rubber plug in the inspection hole",
     faults="Rusted through round the anchor or cylinder: shoes move when braking.",
     check="pull the plug and look at the lining thickness with a torch.")


def b_wcyl(P):
    cz = R + 0.080
    P.cyl((RX - 0.024, CYLY, cz), (RX + 0.024, CYLY, cz), 0.0135, "cast_iron", seg=28)
    P.box((RX, SHY + 0.0045, cz - 0.004), (0.042, 0.009, 0.034), "cast_iron", bevel=0.002)
    for s in (-1, 1):
        P.lathe((RX + s * 0.022, CYLY, cz), (s, 0, 0), [(0.0138, 0), (0.0145, 0.003), (0.0128, 0.006), (0.0106, 0.0075)], "bush_rubber", 24)
    P.cyl((RX + 0.013, SHY, cz + 0.004), (RX + 0.013, SHY - 0.016, cz + 0.004), 0.0040, "brass", seg=6)       # bleed nipple
    P.cyl((RX + 0.013, SHY - 0.013, cz + 0.004), (RX + 0.013, SHY - 0.022, cz + 0.004), 0.0048, "bush_rubber", seg=12)


pair("Brake_wheel_cylinder_{}", b_wcyl, sfx=("RL", "RR"), check="lift the edge of the rubber boot: damp = leaking, replace the "
     "cylinder and the shoes. Bleed order rear right, front left, rear left, front right (diagonal circuits).")

# drum internals: L2 geometry with real materials
KEEP_MAT = {"Rubber": "lining", "Spring_brake_shoe": "spring_black", "Steel_light": "zinc", "Cable_hand": "steel", "Brakes": "steel_dark"}
KEEP = ("Piston_wheel_cylinder_", "Brake_shoe_", "Spring_brake_shoe_", "Support_brake_shoe_",
        "Hold_down_spring_")
KEEP_CHECK = {
    "Brake_shoe_": "lining at least 1.5 mm at the thinnest point; shiny black = glazed or oiled, replace both sides.",
}
LY = WEBY - 0.0045                          # plane of the handbrake lever behind the shoe web
LEV_TOP, LEV_BOT = V(RX - 0.035, LY, R + 0.0535), V(RX - 0.044, LY, R - 0.057)


def b_hblever(P):
    pts = k.spline([LEV_TOP + V(-0.002, 0, 0.006), LEV_TOP, V(RX - 0.0485, LY, R + 0.030), V(RX - 0.0525, LY, R), V(RX - 0.050, LY, R - 0.036),
                    LEV_BOT, LEV_BOT + V(0.004, 0, -0.008)], 5)
    plate_path(P, pts, 0.015, 0.004, "zinc", Y)
    P.cyl(LEV_TOP - Y * 0.004, LEV_TOP + Y * 0.010, 0.0040, "steel", seg=14)                    # pivot pin in the shoe web
    P.cyl(LEV_TOP + Y * 0.0066, LEV_TOP + Y * 0.0078, 0.0075, "steel", seg=18)
    P.tube([LEV_TOP + V(-0.007, 0.0088, 0.001), LEV_TOP + V(0.007, 0.0088, 0.001)], 0.0008, "steel", seg=6, smooth=False)   # split pin


pair("Lever_handbrake_{}", b_hblever, sfx=("RL", "RR"),
     check="move it by hand with the drum off: it must swing freely and fall back.")


def b_spreader(P):
    z = R + 0.0470
    plate_path(P, [V(RX - 0.045, LY, z), V(RX - 0.030, LY, z), V(RX + 0.028, LY, z), V(RX + 0.040, LY, z)], 0.012, 0.0045, "zinc", Y)
    for x in (-0.043, 0.036):                                 # forked ends
        P.box((RX + x, LY + 0.0035, z), (0.012, 0.0025, 0.016), "zinc", bevel=0.0006)


pair("Spreader_plate_{}", b_spreader, sfx=("RL", "RR"),
     check="note which way round it sits before dismantling - take a photo of the assembled side.")


def b_endcable(P):
    a = V(RX - 0.058, SHY - 0.001, R - 0.052)
    P.cyl(a, a + Y * 0.006, 0.0065, "bush_rubber", seg=16)
    P.tube([a + Y * 0.004, a + V(0.004, 0.014, -0.002), LEV_BOT + V(-0.004, 0.0, -0.002), LEV_BOT], 0.0015, "steel", n=5, seg=8)
    P.cyl(LEV_BOT - Y * 0.004, LEV_BOT + Y * 0.004, 0.0042, "steel", seg=14)
    P.tube(helix(a + V(0.002, 0.008, -0.001), LEV_BOT + V(-0.0045, -0.003, -0.002), 0.0042, 0.0006, 7), 0.0006, "spring_black", seg=6, smooth=False)   # return spring


pair("End_cable_{}", b_endcable, sfx=("RL", "RR"), add="A return spring sits on the bare cable between the backing plate and the lever.",
     check="pull the cable by hand at the lever: it must slide in the sheath and return by itself.")

for o in list(bpy.data.objects):
    if o.name.startswith(KEEP):
        for i, s in enumerate(o.data.materials):
            nm = KEEP_MAT.get(s.name.split(".")[0]) if s else None
            if nm:
                o.data.materials[i] = getattr(k.M, nm)
        o["level"] = 3
        o["source"] = o["source"] + "; L3: shape from L2, real materials"
        for p, t in KEEP_CHECK.items():
            if o.name.startswith(p):
                o["faults"] = (o.get("faults", "") + " How to check: " + t).strip()
        DONE.add(o.name)

# =============================================================================================
# HYDRAULICS: booster, master cylinder, regulator, pipes
# =============================================================================================
BY, BZ = 0.420, 0.720
BMV = V(0.111, -0.155, 0.098)            # built at the old place, then moved to the one measured in the photos (same numbers as in Bay_L3)
BMT = k.Matrix.Translation(BMV) if hasattr(k, "Matrix") else __import__("mathutils").Matrix.Translation(BMV)
P = part("Brake_booster", add="Two pressed shells with a crimped joint, vacuum check valve in the front shell, 4 studs on the "
         "mounting bracket, push rod to the brake pedal.",
         check="engine off, press the pedal 5 times, hold it and start the engine: the pedal must sink a little. Hissing or a "
               "hard pedal = diaphragm, hose or check valve.")
P.lathe((-0.400, BY, BZ), (1, 0, 0), [(0, 0), (0.060, 0), (0.066, 0.004), (0.098, 0.014), (0.1045, 0.028), (0.1050, 0.058),
                                      (0.1100, 0.0605), (0.1100, 0.0680), (0.1050, 0.0705), (0.1000, 0.084), (0.086, 0.100),
                                      (0.046, 0.112), (0.042, 0.119), (0, 0.120)], "booster_black", 60)
for i in range(6):                                                    # crimp tabs
    a = math.radians(30 + 60 * i)
    P.box((-0.3365, BY + 0.1075 * math.cos(a), BZ + 0.1075 * math.sin(a)), (0.014, 0.010, 0.018), "booster_black",
          rot=(math.degrees(a), 0, 0), bevel=0.001)
P.cyl((-0.312, BY - 0.052, BZ + 0.056), (-0.296, BY - 0.053, BZ + 0.057), 0.0130, "bush_rubber", seg=24)      # check valve
P.cyl((-0.297, BY - 0.053, BZ + 0.057), (-0.284, BY - 0.054, BZ + 0.058), 0.0085, "plastic_black", seg=20)
P.tube([(-0.286, BY - 0.054, BZ + 0.058), (-0.278, BY - 0.056, BZ + 0.062), (-0.276, BY - 0.066, BZ + 0.072),
        (-0.276, BY - 0.082, BZ + 0.080)], 0.0062, "plastic_black", seg=14)
P.transform(BMT)
P.done()

P = part("Bracket_brake_booster", "Brakes", "pressed bracket between the booster and the bulkhead, 4 nuts M8 on the booster side; "
         "the push rod passes through it", "Loose nuts: the booster moves when braking, long pedal.",
         check="helper presses the pedal hard - the booster must not move against the bulkhead.")
ring = [(0.045, 0.045), (0.045, -0.045), (-0.045, -0.045), (-0.045, 0.045)]
for (a, b), (d, e) in zip(ring, ring[1:] + ring[:1]):
    P.loft([[V(x, BY + yy, BZ + zz) for yy, zz in ((a * f, b * f), (d * f, e * f), (d * (f - 0.05), e * (f - 0.05)), (a * (f - 0.05), b * (f - 0.05)))]
            for x, f in ((-0.4005, 1.0), (-0.440, 1.0), (-0.546, 1.15))], "chassis_black", sharp=30)
for a, b in ((0.036, 0.036), (0.036, -0.036), (-0.036, -0.036), (-0.036, 0.036)):
    nut(P, (-0.4010, BY + a, BZ + b), (-1, 0, 0), 0.008, stud=0.006)
P.transform(BMT)
P.done()

P = part("Pushrod_brake_pedal", "Brakes", "push rod of the booster through the bulkhead, with rubber boot and lock nut; its "
         "pedal end is part of Pedal_brake (Interior); a wrong length changes the pedal free play (3-5 mm with the engine off)",
         "Worn clevis pin or bush: click at the start of the pedal travel. Rod set too long: brakes drag and heat up.",
         check="under the dashboard at the pedal: free play by hand 3-5 mm, brake light on after the first few mm.")
A0, A1 = V(-0.400, BY, BZ) + BMV, V(-0.548, 0.265, 0.730)        # joins the rod of Pedal_brake in Interior_L3
AD = (A1 - A0).normalized()
P.cyl(A0, A1, 0.0050, "zinc", seg=14)
P.corrugated([A0 - V(0.001, 0, 0), A0.lerp(A1, 0.14), A0.lerp(A1, 0.30)], 0.020, "bush_rubber", pitch=0.010, depth=0.004, seg=20)
P.cyl(A1 - AD * 0.030, A1 - AD * 0.022, 0.0085, "zinc", seg=6)
P.cyl(A1 - AD * 0.022, A1 + AD * 0.002, 0.0075, "zinc", seg=16)
P.done()

P = part("Brake_master_cylinder", add="Cast body, 2 nuts to the booster, outlets with pipe unions on the inner side.",
         check="hold the pedal down for a minute: sinking = worn seals or a leak. Look for fluid between the cylinder and the booster.")
P.cyl((-0.2650, BY, BZ), (-0.110, BY, BZ), 0.0175, "alu_cast", seg=28)
P.cyl((-0.110, BY, BZ), (-0.101, BY, BZ), 0.0130, "zinc", seg=6)
P.cyl((-0.2800, BY, BZ), (-0.2650, BY, BZ), 0.0215, "alu_cast", seg=28)
P.extrude(k.round_poly([(-0.024, -0.060), (-0.024, 0.060), (0.024, 0.060), (0.024, -0.060)], 0.020), (-0.2790, BY, BZ), (1, 0, 0), 0.010,
          "alu_cast", bevel=0.001)
for s in (-1, 1):
    nut(P, (-0.269, BY + s * 0.045, BZ), (1, 0, 0), 0.008, stud=0.006)
for x in (-0.230, -0.150):
    P.cyl((x, BY, BZ), (x, BY, BZ + 0.024), 0.0125, "alu_cast", seg=20)
    P.cyl((x, BY, BZ + 0.024), (x, BY, BZ + 0.032), 0.0140, "bush_rubber", seg=20)
for x, s in ((-0.200, -1), (-0.200, 1), (-0.130, -1), (-0.130, 1)):
    P.cyl((x, BY, BZ - 0.002), (x, BY + s * 0.0225, BZ - 0.002), 0.0085, "alu_cast", seg=16)
P.transform(BMT)
P.done()

P = part("Reservoir_brake_fluid", check="level between MIN and MAX with a cold car; dark fluid = overdue change (DOT 4, every 2 years).")
P.box((-0.190, BY, 0.782), (0.110, 0.072, 0.046), "plastic_green", bevel=0.008)
P.box((-0.190, BY, 0.8025), (0.112, 0.075, 0.004), "plastic_green", bevel=0.001)
P.cyl((-0.200, BY, 0.8030), (-0.200, BY, 0.8240), 0.0245, "plastic_black", seg=28)
P.box((-0.200, BY, 0.8270), (0.016, 0.030, 0.008), "plastic_black", bevel=0.002)
P.transform(BMT)
P.done()

MC = {"FL": V(-0.200, BY + 0.0225, BZ - 0.002) + BMV, "FR": V(-0.130, BY + 0.0225, BZ - 0.002) + BMV,
      "r1": V(-0.130, BY - 0.0225, BZ - 0.002) + BMV, "r2": V(-0.200, BY - 0.0225, BZ - 0.002) + BMV}       # routes as in Bay_L3 (photos)
CHECK_PIPE = "wipe the pipe clean and look for blisters under the coating, mainly at the clips and unions; fluid on a union = " \
             "tighten once, then replace. Use a slotted pipe spanner (10 mm), the nuts round off."
HT = HOSE_T + V(0, 0, 0.004)
P = part("Brake_piping_FL", add="Pipe 6 mm (model) with union nuts at both ends.", check=CHECK_PIPE)
pipe(P, [MC["FL"], MC["FL"] + V(0, 0.022, 0), V(-0.083, 0.372, 0.800), V(-0.066, 0.424, 0.765), V(-0.095, 0.432, 0.700), V(-0.110, 0.470, 0.590),
         V(-0.112, 0.505, 0.550), V(-0.092, 0.545, 0.515), HT + V(0, 0, 0.024), HT], ends=(True, False))
P.done()
P = part("Brake_piping_FR", add="Pipe with union nuts at both ends.", check=CHECK_PIPE)
hr = V(HT.x, -HT.y, HT.z)
pipe(P, [MC["FR"], MC["FR"] + V(0, 0.022, 0), V(0.019, 0.340, 0.772), V(0.043, 0.392, 0.700), V(0.060, 0.414, 0.640), V(0.020, 0.425, 0.590), V(-0.120, 0.415, 0.565), V(-0.300, 0.300, 0.590), V(-0.330, 0.150, 0.590), V(-0.335, -0.100, 0.585),
         V(-0.300, -0.350, 0.590), V(-0.190, -0.470, 0.585), V(-0.112, -0.505, 0.550), V(-0.092, -0.545, 0.515), hr + V(0, 0, 0.024), hr], ends=(True, False))
P.done()

# Pressure regulator: cylindrical body lying fore-and-aft between the tank and the sill, ahead of the left arm bracket
REG, RR_ = V(-1.839, 0.555, 0.365), 0.0185
RF, RB_ = REG.x + 0.052, REG.x - 0.052                                         # front and rear end of the body
PORT = {"in1": V(REG.x + 0.022, REG.y + RR_ + 0.006, REG.z), "outL": V(REG.x - 0.006, REG.y + RR_ + 0.006, REG.z),
        "outR": V(REG.x - 0.034, REG.y + RR_ + 0.006, REG.z), "in2": V(RB_ - 0.010, REG.y, REG.z)}
for i, d in ((1, 0.0), (2, 0.012)):
    P = part(f"Brake_piping_rear_{i}", check=CHECK_PIPE, note="brake pipe from the master cylinder along the floor to the pressure regulator "
             "(one of the two diagonal circuits); route estimated")
    st = MC["r1"] if i == 1 else MC["r2"]
    first = [st, st + V(0, -0.022, 0), V(-0.010, 0.176, 0.785), V(0.002, 0.291, 0.764), V(0.013, 0.376, 0.748), V(0.018, 0.418, 0.690), V(0.004, 0.418, 0.600), V(-0.100, 0.405, 0.575), V(-0.262, 0.330, 0.590)] if i == 1 else \
        [st, st + V(0, -0.022, -0.004), V(-0.060, 0.182, 0.776), V(-0.013, 0.227, 0.756), V(0.027, 0.334, 0.740), V(0.036, 0.408, 0.712), V(0.018, 0.414, 0.596), V(-0.100, 0.408, 0.560), V(-0.262, 0.342, 0.577)]
    last = [V(-1.795, 0.608, 0.392), V(-1.812, 0.608, 0.374), PORT["in1"] + V(0, 0.020, 0), PORT["in1"]] if i == 1 else \
        [V(-1.800, 0.612, 0.412), V(-1.860, 0.604, 0.419), V(-1.906, 0.580, 0.414), V(-1.922, 0.560, 0.392), PORT["in2"] - V(0.021, 0, 0), PORT["in2"]]
    pipe(P, first + [V(-0.325, 0.240 + d, 0.560), V(-0.342, 0.200 + d, 0.500), V(-0.342, 0.200 + d, 0.300), V(-0.350, 0.200 + d, 0.215),
                     V(-0.390, 0.200 + d, 0.178), V(-0.470, 0.200 + d, 0.172), V(-1.000, 0.200 + d, 0.172), V(-1.500, 0.200 + d, 0.172),
                     V(-1.570 + d, 0.215 + d, 0.176), V(-1.610 + d, 0.270, 0.196), V(-1.640 + d, 0.380, 0.222), V(-1.665 + d, 0.500, 0.226), V(-1.690 + d, 0.560 + d, 0.226),
                     V(-1.715 + d, 0.585 + d, 0.223), V(-1.757, 0.600 + d, 0.224), V(-1.777, 0.604 + d, 0.262), V(-1.780, 0.606 + d, 0.340)] + last, n=5, ends=(True, True))
    P.done()

P = part("Clips_brake_piping_floor", "Brakes", "double plastic clips that hold both rear brake pipes to the floor",
         "Broken clip: the pipe rubs on the floor and rusts through right there.", check="look for shiny rubbed spots on the pipes.")
for x in (-0.55, -0.85, -1.15, -1.42):
    P.box((x, 0.206, 0.1755), (0.014, 0.030, 0.011), "plastic_black", bevel=0.002)
    P.cyl((x, 0.206, 0.180), (x, 0.206, 0.239), 0.0035, "plastic_black", seg=10)
P.done()

P = part("Regulator_pressure_rear_brake", src=VB_REG, note="rear brake pressure regulator (\"koldun\"): cylindrical cast body lying fore and aft on a "
         "bracket under the floor, left side, ahead of the rear arm. Two pipes in, two out; arrows on the body show the flow. The lever "
         "presses on the piston at its front end: the more the rear sinks, the more pressure the rear brakes get",
         faults="Seized piston (salt, no maintenance): the rear brakes do nothing or lock early. Fluid under the plug of the inspection hole = "
                "worn cuffs, replace the regulator. Wrong gap after new springs or a raised rear.",
         check="helper presses the pedal hard with the car on its wheels: the piston must move about 1-2 mm out against the lever. "
               "No movement = seized. Pull the inspection plug: it must be dry.")
P.lathe((RB_, REG.y, REG.z), (1, 0, 0), [(0, 0), (RR_ - 0.003, 0), (RR_ - 0.001, 0.002), (RR_ - 0.001, 0.020), (RR_, 0.022), (RR_, 0.080), (RR_ - 0.003, 0.084),
                                        (RR_ - 0.003, 0.104), (0, 0.104)], "chassis_black", 36)
P.cyl((RB_ + 0.001, REG.y, REG.z), (RB_ - 0.010, REG.y, REG.z), 0.0121, "zinc", seg=6)                        # end plug, 21 mm hex
P.cyl((RF, REG.y, REG.z), (RF + 0.010, REG.y, REG.z), 0.0060, "steel", seg=16)                                # piston head
P.lathe((RF - 0.001, REG.y, REG.z), (1, 0, 0), [(0.0130, 0), (0.0125, 0.003), (0.0085, 0.005), (0.0062, 0.007)], "bush_rubber", 20)
for q in ("in1", "outL", "outR"):
    P.cyl(PORT[q] - V(0, 0.012, 0), PORT[q], 0.0075, "chassis_black", seg=16)
P.cyl((REG.x + 0.008, REG.y, REG.z - RR_ + 0.002), (REG.x + 0.008, REG.y, REG.z - RR_ - 0.003), 0.0055, "yellow_cap", seg=16)     # inspection plug
for x, a in ((0.012, 1), (-0.020, -1)):                                                                        # flow arrows
    P.box((REG.x + x, REG.y + RR_ * 0.72, REG.z - RR_ * 0.72), (0.010, 0.001, 0.0016), "zinc", rot=(45, 0, 0))
P.done()

P = part("Bracket_regulator", "Brakes", "bracket plate of the pressure regulator, 2 nuts (10 mm) to the floor; the regulator hangs on it by two bolts "
         "(13 mm), the front one in a slot also clamps the adjusting bracket of the lever: slacken it to set the gap",
         "Bracket rusted through or bolt seized in the slot: the gap can no longer be set.", src=VB_REG,
         check="mark the old position with a scriber before slackening the front bolt.")
yb = REG.y - RR_ - 0.0035
P.box((REG.x, yb, REG.z + 0.022), (0.120, 0.004, 0.094), "chassis_black", bevel=0.001)
P.box((REG.x, yb - 0.014, REG.z + 0.070), (0.120, 0.030, 0.004), "chassis_black", bevel=0.001)
for x in (-0.040, 0.040):
    P.bolt((REG.x + x, yb - 0.016, REG.z + 0.068), (0, 0, -1), 0.006, "zinc")
for x in (-0.036, 0.036):
    P.cyl((REG.x + x, yb + 0.002, REG.z + 0.026), (REG.x + x, yb + 0.012, REG.z + 0.026), 0.0085, "chassis_black", seg=20)
    P.box((REG.x + x, yb + 0.012, REG.z + 0.018), (0.020, 0.010, 0.020), "chassis_black", bevel=0.001)
    P.bolt((REG.x + x, yb + 0.012 + (0.0075 if x > 0 else 0.0045), REG.z + 0.026), (0, 1, 0), 0.008, "zinc")
P.done()

GAP = 0.0021                                                                                                  # dimension A
XL = RF + 0.010 + GAP                                                                                         # rear face of the lever plate
P = part("Spring_lever_regulator", src=VB_REG, note="spring lever of the regulator: plate in front of the piston on the adjusting bracket, then the elastic rod back to "
         "the shackle (earring) with its clip on the left rear arm. Gap A between piston and plate 2.0-2.1 mm",
         faults="Broken or unhooked rod, seized shackle: the regulator stays in the \"empty car\" position. Gap A too small: the rear wheels lock before "
                "the front ones; too large: the rear brakes do too little.",
         check="unloaded car on its wheels, press the rear down a few times and let it settle; a 2 mm drill shank must just fit between piston and "
               "plate. Not right: slacken the front bolt and move the bracket. Always after new rear springs or raising the car.")
P.box((XL + 0.002, REG.y, REG.z - 0.004), (0.004, 0.024, 0.044), "zinc", bevel=0.0008)                        # lever plate
P.cyl((XL + 0.002, REG.y - 0.016, REG.z + 0.020), (XL + 0.002, REG.y + 0.016, REG.z + 0.020), 0.0040, "steel", seg=14)       # its pivot
for s in (-1, 1):                                                                                             # adjusting bracket (fork)
    plate_path(P, [(XL + 0.006, REG.y + s * 0.0145, REG.z + 0.020), (XL - 0.018, REG.y + s * 0.0145, REG.z + 0.026), (REG.x + 0.028, REG.y + s * 0.0145, REG.z + 0.030)], 0.016,
               0.0025, "zinc", (0, 1, 0))
P.tube([(XL + 0.007, REG.y - 0.008, REG.z - 0.018), (XL + 0.007, REG.y + 0.012, REG.z - 0.020), (XL + 0.006, REG.y + 0.048, REG.z - 0.026), (XL - 0.004, 0.633, REG.z - 0.034),
        (XL - 0.070, 0.640, REG.z - 0.042), (-1.930, 0.640, 0.322), (-2.040, 0.634, 0.3235), SHK + V(0.004, 0, 0.006), SHK + V(-0.014, 0, 0.006)], 0.0042, "steel_dark", n=8, seg=12)
plate_path(P, [SHK + V(0, 0.0045, 0.013), SHK + V(0, 0.0045, -0.026)], 0.013, 0.0025, "zinc", (0, 1, 0))      # shackle
plate_path(P, [SHK + V(0, -0.0045, 0.013), SHK + V(0, -0.0045, -0.026)], 0.013, 0.0025, "zinc", (0, 1, 0))
P.cyl(SHK + V(0, -0.012, -0.020), SHK + V(0, 0.010, -0.020), 0.0036, "steel", seg=12)
P.tube([SHK + V(0.007, -0.004, 0.0115), SHK + V(-0.007, 0, 0.0125), SHK + V(-0.010, 0.004, 0.004)], 0.0010, "steel", seg=6)      # clip
P.done()

HB = {1: V(-2.150, 0.450, 0.372), -1: V(-2.150, -0.450, 0.372)}         # body end of the rear hoses


def rear_line(s, sn):
    P = part(f"Brake_piping_rear_{sn}", check=CHECK_PIPE, note="steel pipes from the regulator to the hose and from the hose along the arm to "
             "the wheel cylinder (the hose is a separate part, Brake_hose_R" + sn + ")")
    b = HB[s]
    if s > 0:
        o = PORT["outL"]
        pipe(P, [o, o + V(0, 0.020, 0), o + V(-0.004, 0.024, 0.026), V(-1.875, 0.592, 0.4235), V(-1.940, 0.572, 0.4255), V(-2.060, 0.520, 0.4255), V(-2.125, 0.466, 0.4200),
                 b + V(0, 0.002, 0.024), b])
    else:
        o = PORT["outR"]
        pipe(P, [o, o + V(0, 0.020, 0), o + V(-0.006, 0.022, 0.024), V(-1.905, 0.568, 0.4260), V(-1.960, 0.545, 0.4300), V(-2.055, 0.505, 0.4300), V(-2.098, 0.420, 0.4300),
                 V(-2.105, 0.200, 0.4300), V(-2.105, -0.250, 0.4300), V(-2.110, -0.400, 0.4280), b + V(0, 0.006, 0.028), b])
    a = V(-2.205, s * 0.566, 0.3380)
    pipe(P, [a, a + V(-0.020, s * 0.004, 0.0), V(-2.260, s * 0.587, 0.334), V(-2.360, s * 0.590, 0.332), V(-2.420, s * 0.590, 0.350), V(-2.455, s * 0.604, 0.368), V(RX - 0.004, s * 0.622, R + 0.080),
             V(RX - 0.004, s * (SHY - 0.018), R + 0.080), V(RX - 0.004, s * (SHY - 0.004), R + 0.080)])
    P.done()
    P = part(f"Brake_hose_R{sn}", "Brakes", "flexible rear brake hose from the body bracket to the arm, length 310 mm (Brembo T 85 007); route "
             "estimated", "Cracked or swollen hose: leak, spongy pedal, rear brake stays on.", "length: Brembo T 85 007; " + FAM,
             check="bend it by hand, look for cracks near the metal ends; must not touch the arm or the exhaust at full travel.")
    P.tube([b, b + V(0, 0, -0.016), V(-2.153, s * 0.468, 0.348), V(-2.158, s * 0.500, 0.362), V(-2.164, s * 0.535, 0.362), a + V(0.022, s * -0.006, 0.006), a],
           0.0052, "rubber", n=8, seg=12)
    P.cyl(b + V(0, 0, 0.003), b - V(0, 0, 0.018), 0.0072, "zinc", seg=12)
    P.cyl(a, a + V(0.018, -s * 0.005, 0.004), 0.0072, "zinc", seg=12)
    P.box(b + V(0.004, 0, 0.001), (0.036, 0.024, 0.0025), "chassis_black", bevel=0.0008)
    P.box(a + V(0.002, 0.004 * s, -0.008), (0.003, 0.022, 0.030), "chassis_black", bevel=0.0008)
    P.done()


rear_line(1, "L")
rear_line(-1, "R")

# --- handbrake linkage ----------------------------------------------------------------------------
P = part("Link_handbrake", note="pull rod from the pin under the handbrake lever pivot (lever in Interior: grip forward, "
         "pivot at X -1.50) down through the rubber cover in the tunnel to the equaliser; its threaded end takes the adjusting nut and the lock nut (13 mm)", check="with the rear raised pull the lever click by click: both wheels must lock at 2-4 clicks and turn freely "
         "when released.")
HBP = V(-1.500, 0, 0.440)                        # lever pivot in Interior_L3.py
P.tube([HBP - V(0, 0, 0.026), HBP - V(0.010, 0.004, 0.044), (-1.522, -0.018, 0.368), (-1.552, -0.040, 0.298), (-1.580, -0.054, 0.228),
        (-1.606, -0.060, 0.192), (-1.636, -0.060, 0.183)], 0.0045, "zinc", n=6, seg=10)
P.cyl((-1.634, -0.060, 0.183), (-1.700, -0.060, 0.183), 0.0040, "zinc", seg=14)                  # threaded end M8
for i in range(26):
    x = -1.642 - 0.0022 * i
    P.lathe((x, -0.060, 0.183), (-1, 0, 0), [(0.0040, 0), (0.0044, 0.0006), (0.0040, 0.0012)], "zinc", 14)
P.cyl(HBP - V(0, 0.011, 0.026), HBP - V(0, -0.011, 0.026), 0.0045, "steel", seg=14)              # pin under the lever pivot
for y in (-0.0125, 0.0125):                                                                  # lugs of the lever
    P.box(HBP + V(0, y, -0.020), (0.014, 0.002, 0.026), "steel_dark")
P.lathe((-1.516, -0.012, 0.388), (0.22, 0.16, 0.95), [(0.0048, -0.012), (0.012, -0.010), (0.020, 0.000), (0.020, 0.003), (0.0048, 0.004)],
        "bush_rubber", 24, True)                                                              # dust boot in the tunnel
P.done()

P = part("Equaliser_handbrake", src=VB_HB, note="equaliser: pressed U-channel on the threaded end of the pull rod; the end pieces of both cables hook into its slots, "
         "behind it the washer, the adjusting nut and the lock nut (both 13 mm)",
         check="wire-brush the thread and grease it before touching the nuts. Hold the rod, undo the lock nut, tighten the adjusting nut 2-3 turns at a time until the "
               "lever holds at 2-4 clicks, lock again. Both wheels must turn freely with the lever down. Channel askew = one cable is stuck. No thread left = both cables "
               "have stretched, replace them as a pair.")
EQ, HS = V(-1.655, -0.060, 0.183), 0.034                                  # HS: half distance of the cables
P.box(EQ, (0.0030, 0.088, 0.024), "zinc", bevel=0.0008)                   # web of the channel, flanges point forward
for z in (-0.0115, 0.0115):
    for y0, y1 in ((-0.044, -HS - 0.0035), (-HS + 0.0035, HS - 0.0035), (HS + 0.0035, 0.044)):       # slots for the cables
        P.box(EQ + V(0.0085, (y0 + y1) / 2, z), (0.018, y1 - y0, 0.0025), "zinc", bevel=0.0005)
P.cyl(EQ - V(0.0015, 0, 0), EQ - V(0.0035, 0, 0), 0.0095, "steel", seg=22)
nut(P, EQ - V(0.0035, 0, 0), (-1, 0, 0), 0.008, stud=0)
nut(P, EQ - V(0.0110, 0, 0), (-1, 0, 0), 0.008, stud=0)
P.done()

BX = -1.722                                                                # bracket that stops both sheaths
P = part("Bracket_cables_handbrake", "Brakes", "bracket on the floor with two holes that stops the sheaths of both handbrake cables. The cables CROSS here: the cable of the "
         "left wheel goes through the right hole and the other way round",
         "Bent or rusted bracket: the sheaths move instead of the cables, the lever travel grows.", src=VB_HB,
         check="helper pulls the lever: neither the bracket nor the ends of the sheaths may move.")
P.extrude(k.round_poly([(-0.016, -0.056), (-0.016, 0.056), (0.016, 0.056), (0.016, -0.056)], 0.007), (BX - 0.0015, EQ.y, EQ.z), (1, 0, 0), 0.003, "chassis_black",
          up=(0, 0, 1), holes=[[(0.0068 * math.cos(t * math.pi / 8), yy + 0.0068 * math.sin(t * math.pi / 8)) for t in range(16)] for yy in (-HS, HS)])
plate_path(P, [(BX, -0.108, EQ.z + 0.004), (BX, -0.140, EQ.z + 0.022), (BX, -0.180, EQ.z + 0.050), (BX, -0.200, EQ.z + 0.053), (BX, -0.236, EQ.z + 0.053)], 0.030, 0.003,
           "chassis_black", (0, 0, 1))
P.bolt((BX, -0.220, EQ.z + 0.0515), (0, 0, -1), 0.008, "zinc")
P.done()

for s, sn in ((1, "L"), (-1, "R")):
    P = part(f"Cable_handbrake_{sn}", src=VB_HB, note=f"handbrake cable of the {'left' if s > 0 else 'right'} rear wheel; leaves the equaliser on the "
             f"{'right' if s > 0 else 'left'} side and crosses to its own side behind the bracket; held by a bent tab on the floor and one clamp (10 mm nut) on the arm",
             check="release the lever and look at both levers in the drums or pull the bare cable by hand: it must slide back by itself. A cable that sticks "
                   "cannot be saved with oil - replace both. Look for a split sheath at the clamp on the arm and just before the backing plate.")
    yh = EQ.y - s * HS                                                    # crossed: left cable on the right side
    dz = 0.0 if s > 0 else -0.011
    P.cyl(EQ + V(0.0120, -s * HS, -0.007), EQ + V(0.0120, -s * HS, 0.007), 0.0062, "steel", seg=16)          # end piece in the channel
    P.tube([EQ + V(0.0120, -s * HS, 0), EQ + V(-0.012, -s * HS, 0), V(BX - 0.006, yh, EQ.z)], 0.0016, "steel", n=4, seg=8)
    P.cyl((BX + 0.014, yh, EQ.z), (BX - 0.026, yh, EQ.z), 0.0062, "zinc", seg=16)                            # threaded sheath end with circlip/nut
    P.cyl((BX + 0.0015, yh, EQ.z), (BX + 0.0065, yh, EQ.z), 0.0100, "zinc", seg=6)
    P.cyl((BX - 0.0015, yh, EQ.z), (BX - 0.0045, yh, EQ.z), 0.0095, "zinc", seg=20)
    end = V(RX - 0.058, s * (SHY - 0.004), R - 0.052)
    if s > 0:
        mid = [V(-1.775, -0.086, 0.183), V(-1.812, -0.050, 0.184), V(-1.860, 0.040, 0.184), V(-1.925, 0.180, 0.188), V(-2.000, 0.340, 0.192)]
    else:
        mid = [V(-1.775, -0.036, 0.176), V(-1.812, -0.068, 0.171), V(-1.860, -0.140, 0.176), V(-1.925, -0.250, 0.186), V(-2.000, -0.370, 0.191)]
    P.tube([V(BX - 0.024, yh, EQ.z)] + mid + [V(-2.085, s * 0.475, 0.203), V(-2.200, s * 0.525, 0.225),
            V(-2.330, s * 0.560, 0.232), V(-2.450, s * 0.590, 0.222), V(-2.510, s * 0.606, 0.226), end - V(-0.012, s * 0.016, 0.004), end], 0.0046, "cable_sheath", n=8, seg=12)
    P.cyl(end + V(0, -s * 0.014, -0.003), end + V(0, s * 0.003, 0), 0.0070, "zinc", seg=16)
    q = V(-2.330, s * 0.560, 0.232)                                       # clamp on the arm
    P.lathe(q - V(0.007, 0, 0), (1, 0, 0), [(0.0047, 0), (0.0065, 0), (0.0065, 0.014), (0.0047, 0.014)], "zinc", 20, True)
    P.box(q + V(0, 0, 0.0180), (0.014, 0.003, 0.026), "zinc", bevel=0.0006)
    P.box(q + V(0, 0.0, 0.0320), (0.016, 0.020, 0.004), "zinc", bevel=0.0006)
    P.bolt(q + V(0, s * 0.0015, 0.0200), (0, s, 0), 0.006, "zinc")
    P.done()

# =============================================================================================
# MOTIONS: empties on the axes; parenting keeps every world position
# =============================================================================================


def axis_empty(name, system, at, axis, size, opening, note):
    """Empty whose local Z (or Y for axis=None) is the motion axis; rest rotation is hidden in the delta rotation."""
    e = bpy.data.objects.new(name, None)
    k.collection(system).objects.link(e)
    e.empty_display_type, e.empty_display_size = "ARROWS", size
    e.location = at
    if axis is not None:
        e.delta_rotation_euler = k.frame(axis).to_euler()
    c.tag(e, system, 3, "helper of the L3 script", note)
    e["opening"] = opening
    bpy.context.view_layer.update()
    return e


def hang(parent, *names):
    for n in names:
        o = bpy.data.objects[n]
        w = o.matrix_world.copy()
        o.parent = parent
        o.matrix_parent_inverse = parent.matrix_world.inverted()
        bpy.context.view_layer.update()
        assert max(abs(a - b) for u, v in zip(w, o.matrix_world) for a, b in zip(u, v)) < 1e-5, n


def pivot(name, at, opening):
    """Move the origin of an object to its pivot."""
    o = bpy.data.objects[name]
    o.data.transform(Matrix.Translation(-V(*at)))
    o.location = at
    o["opening"] = opening


ROLL = "rotation_euler.y, + = rolls forward, any angle; first set shape key Standing of the tyre mesh to 0 (it belongs to all four tyres)"
WHEEL_PARTS = ("Tyre_", "Wheel_rim_", "Wheel_bolts_")
for sfx, sg in (("FL", 1), ("FR", -1)):
    knee = V(0, sg * 0.635, 0.172)                       # lower ball joint
    top = sp(0.95)
    top.y *= sg
    st = axis_empty("Axis_steer_" + sfx, "Front_axle", knee, top - knee, 0.12,
                    "rotation_euler.z, + = steers to the left, 0 = straight ahead; turn both sides together. Real lock about 36 deg (estimated); the model is clear of the "
                    "side members and arch liners only up to about 13 deg either way. Tie rod, driveshaft and the steel brake pipe do not follow", "steering axis: lower ball joint to the bearing of the upper strut mount; the strut turns with the knuckle")
    wh = axis_empty("Axis_wheel_" + sfx, "Wheels", V(0, sg * FY, R), None, 0.10, ROLL, "hub axis of the front wheel; child of Axis_steer")
    hang(st, "Axis_wheel_" + sfx, *[n + sfx for n in (
        "Steering_knuckle_", "Bolts_knuckle_strut_", "Damper_front_", "Cup_spring_front_", "Spring_front_", "Steering_arm_", "Ball_joint_", "Ball_joint_rod_", "Brake_hose_", "Bearing_hub_front_",
        "Splash_shield_front_", "Bracket_caliper_", "Caliper_", "Cylinder_caliper_", "Piston_caliper_", "Brake_pad_inner_", "Brake_pad_outer_")])
    hang(wh, *[n + sfx for n in WHEEL_PARTS + ("Brake_disc_", "Flange_hub_", "Hub_front_")])
for sfx, sg in (("RL", 1), ("RR", -1)):
    wh = axis_empty("Axis_wheel_" + sfx, "Wheels", V(RX, sg * RY, R), None, 0.10, ROLL, "hub axis of the rear wheel")
    hang(wh, *[n + sfx for n in WHEEL_PARTS + ("Brake_drum_", "Hub_rear_", "Hub_cap_rear_")])
    pivot("Lever_handbrake_" + sfx, (LEV_TOP.x, sg * LEV_TOP.y, LEV_TOP.z), "rotation_euler.y, - = applied (lower end forward), 0 .. -8 deg; estimated")

# =============================================================================================
left = sorted(n for n in OLD if n not in DONE)
print("NOT REBUILT", left)
missing = [o.name for o in bpy.data.objects if o.type in ("MESH", "CURVE") and "system" not in o]
print("UNTAGGED", missing)
bpy.ops.outliner.orphans_purge(do_recursive=True)
k.save("Chassis_L3.blend")
print("Chassis_L3 OK", {g: len(bpy.data.collections[g].objects) for g in GROUP},
      os.path.getsize(os.path.join(k.ROOT, "parts", "Chassis_L3.blend")) // 1024, "kB",
      "faces", sum(len(m.polygons) for m in bpy.data.meshes))

if "check" in ARGS:          # bolted, pressed and threaded joints touch on purpose; look for new unexpected pairs
    for n, a, b in k.overlaps():
        print("PAIR", n, a, b)
    k.load("Body_L3.blend", ["Body"], context=True)
    k.load("Powertrain_L3.blend", c.SYSTEMS, context=True)
    k.load("Bay_L3.blend", [n for n in c.SYSTEMS if n != "Brakes"], context=True)
    k.load("Interior_L3.blend", ["Interior"], context=True)
    bpy.context.view_layer.update()
    for n, a, b in k.overlaps():
        if "ctx_" in a + b:
            print("CTX", n, a, b)
    k.drop_context()

if "render" in ARGS:
    bpy.context.scene.view_settings.exposure = -0.8
    WH, DR = ("Tyre", "Wheel_"), ("Brake_drum", "Hub_cap", "Hub_rear", "Bearing_hub_rear")
    for fn, eye, target, lens, size, kw in (
            ("", (2.6, 3.3, 1.5), (-1.15, 0, 0.36), 45, (1200, 720), {}),
            ("_underside", (-1.25, 0, -2.6), (-1.25, 0, 0.3), 32, (1300, 740), {"up": (0, 1, 0)}),
            ("_wheel", (0.10, 2.2, 0.34), (0, 0.7, R), 68, (800, 800), {}),
            ("_front_corner", (0.62, 1.35, 0.62), (-0.03, 0.6, 0.45), 40, (1000, 1000), {"hide": WH}),
            ("_front_corner_inside", (0.55, -0.25, 0.75), (-0.03, 0.58, 0.42), 38, (1100, 950), {"hide": WH}),
            ("_front_brake", (0.75, 1.05, 0.42), (0.03, 0.66, R), 62, (1000, 850), {"hide": WH}),
            ("_regulator", (-1.50, 0.98, 0.02), (-1.93, 0.55, 0.36), 50, (1000, 800), {"hide": WH}),
            ("_equaliser", (-1.42, -0.42, -0.06), (-1.70, -0.05, 0.20), 50, (1000, 800), {}),
            ("_front_below", (0.9, 0.5, -0.55), (0.1, 0.3, 0.25), 34, (1100, 800), {}),
            ("_rear_corner", (-1.75, 1.45, 0.75), (-2.40, 0.58, 0.38), 40, (1100, 850), {"hide": WH}),
            ("_rear_below", (-1.5, 0.3, -0.6), (-2.25, 0.3, 0.28), 32, (1100, 800), {}),
            ("_handbrake", (-2.2, 1.35, 0.42), (-2.492, 0.66, R), 66, (900, 850), {"hide": WH + DR})):
        k.render("Chassis_L3" + fn + ".png", eye, target, lens, size, **kw)

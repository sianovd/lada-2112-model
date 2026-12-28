"""Level 3: exterior of the VAZ/Lada 2112 shaped to the photos of the real car (opaque painted panels).

Run:  blender -b --factory-startup --python scripts/Body_L3.py [-- --no-render | --views a,b,c]
Out:  parts/Body_L3.blend (Body, Glass, Interior, Lighting), renders/Body_L3*.png

How it is built: ONE mathematical body surface (side, front corner and rear corner in one piece) is
defined first and every panel is an outline cut out of it, so neighbouring panels are always flush and
the shut lines have an even width. Outlines are given in (q, z): q = X along the side, and past the
corners it runs on round the nose / tail as arc length down to the centre line.
Sizes come from the factory drawing (reference/Body.csv), shapes and divisions from the photos.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402
from mathutils.geometry import delaunay_2d_cdt  # noqa: E402

import common as c  # noqa: E402
import kit as k  # noqa: E402
import photo_cameras_exterior as pc  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SRC = ("L3 shape and panel division from photos of the real car (exterior, 2026-12), overall size from the factory "
       "drawing (reference/Body.csv)")
EST = "L3 estimate: usual design of this part, not visible on the photos"
SIDES = ((1, "L"), (-1, "R"))
GAP = 0.0027            # half of a shut line
REAR = -c.WHEELBASE
WZ = c.WHEEL_RADIUS
ARCH_F, ARCH_R = 0.352, 0.322     # inner part of the wheel houses, round the wheel centre

c.reset_scene()
k.load("Body_L2.blend", ["Body", "Glass", "Interior", "Lighting"])
k.add_material("paint", (0.43, 0.468, 0.515, 1), 0.70, 0.30)            # silver with a light blue tone, as on the photos
k.add_material("glass_tint", (0.035, 0.05, 0.05, 0.50), 0.0, 0.04)
k.add_material("gap_dark", (0.016, 0.018, 0.019, 1), 0.0, 0.9)      # soot-dark inner edges of the shut lines
k.add_material("frit", (0.010, 0.010, 0.012, 1), 0.0, 0.12)
k.add_material("bumper_black", (0.030, 0.030, 0.032, 1), 0.0, 0.6)
k.add_material("lens_amber", (0.55, 0.20, 0.10, 0.75), 0.0, 0.10)
k.add_material("lens_clear", (0.80, 0.84, 0.86, 0.26), 0.0, 0.05)
k.add_material("lens_flute", (0.62, 0.65, 0.66, 0.55), 0.0, 0.18)
k.add_material("lens_smoke", (0.045, 0.045, 0.05, 1), 0.0, 0.12)
k.add_material("lens_grey", (0.12, 0.12, 0.125, 1), 0.0, 0.10)
k.add_material("lens_red", (0.33, 0.006, 0.012, 1), 0.0, 0.08)
k.add_material("lens_dark_red", (0.105, 0.003, 0.008, 1), 0.0, 0.06)
k.add_material("badge", (0.50, 0.50, 0.51, 1), 0.7, 0.35)
k.add_material("reflector", (0.72, 0.73, 0.74, 1), 1.0, 0.12)
k.add_material("grey_cap", (0.13, 0.13, 0.135, 1), 0.0, 0.7)
k.add_material("trim_light", (0.36, 0.36, 0.35, 1), 0.0, 0.9)
MIR = Matrix.Diagonal((1, -1, 1, 1))


# =============================================================================
# Curves
# =============================================================================
def crom(t, kn, val):
    """Cubic Hermite through (kn[i], val[i]) with finite-difference slopes; val numbers or Vectors."""
    n = len(kn)
    if t <= kn[0]:
        return val[0] + (val[1] - val[0]) * ((t - kn[0]) / (kn[1] - kn[0]))
    if t >= kn[-1]:
        return val[-1] + (val[-1] - val[-2]) * ((t - kn[-1]) / (kn[-1] - kn[-2]))
    i = next(j for j in range(n - 1) if t <= kn[j + 1])

    def slope(j):
        if j == 0:
            return (val[1] - val[0]) / (kn[1] - kn[0])
        if j == n - 1:
            return (val[-1] - val[-2]) / (kn[-1] - kn[-2])
        a = (val[j] - val[j - 1]) / (kn[j] - kn[j - 1])
        b = (val[j + 1] - val[j]) / (kn[j + 1] - kn[j])
        w = (kn[j] - kn[j - 1]) / (kn[j + 1] - kn[j - 1])
        return a * (1 - w) + b * w
    h = kn[i + 1] - kn[i]
    s = (t - kn[i]) / h
    s2, s3 = s * s, s * s * s
    return (val[i] * (2 * s3 - 3 * s2 + 1) + slope(i) * (h * (s3 - 2 * s2 + s))
            + val[i + 1] * (3 * s2 - 2 * s3) + slope(i + 1) * (h * (s3 - s2)))


def lin(t, pts):
    """Piecewise linear through ascending (t, value)."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (a, va), (b, vb) in zip(pts, pts[1:]):
        if t <= b:
            return va + (vb - va) * (t - a) / (b - a)
    return pts[-1][1]


def sstep(a, b, t):
    t = max(0.0, min(1.0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


# =============================================================================
# Master surface
# =============================================================================
class Tab:
    """Smooth curve through (x, value) points, sampled once every 4 mm for speed."""

    def __init__(self, *pts):
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.a, self.b, self.n = xs[0], xs[-1], max(2, round((xs[-1] - xs[0]) / 0.004))
        self.v = [crom(self.a + (self.b - self.a) * i / self.n, xs, ys) for i in range(self.n + 1)]

    def __call__(self, x):
        t = (max(self.a, min(self.b, x)) - self.a) / (self.b - self.a) * self.n
        i = min(self.n - 1, int(t))
        return self.v[i] + (self.v[i + 1] - self.v[i]) * (t - i)


# Heights and widths of the side measured from the photos (landmarks in photo_cameras_exterior.py).
z_f = Tab((-3.10, 0.8825), (-3.04, 0.882), (-2.42, 0.875), (-1.48, 0.851), (-0.449, 0.814), (0.494, 0.764), (0.80, 0.746))
"""Feature line (crease) = lower edge of the bonnet side, runs on through the doors to the tail lamp."""
z_b = Tab((-3.121, 1.060), (-2.916, 1.051), (-2.457, 1.032), (-2.29, 1.027), (-1.557, 1.005), (-1.43, 1.002), (-0.604, 0.979), (-0.45, 0.975))
"""Belt line (foot of the windows): rises 3 cm per metre towards the rear."""
BLK = Tab((-3.06, 0.467), (-2.16, 0.4425), (-1.48, 0.438), (-0.46, 0.421), (0.33, 0.412))
"""Border between paint and the black lower part of the side."""
_prof = Tab((0.20, 0.758), (0.24, 0.770), (0.33, 0.796), (0.42, 0.808), (0.50, 0.819), (0.58, 0.828), (0.66, 0.833), (0.74, 0.831), (0.80, 0.8235),
            (0.845, 0.8115), (0.912, 0.7915), (0.96, 0.7695), (1.0, 0.7455))
_TZ = (0.42, 0.69, 0.84, 1.0)
_taper = (Tab((-3.06, 0.040), (-2.83, 0.026), (-2.64, 0.016), (-2.3, 0.005), (-1.9, 0), (-1.0, 0), (-0.5, 0), (0, 0.006), (0.3, 0.034), (0.42, 0.040)),
          Tab((-3.06, 0.064), (-2.83, 0.038), (-2.64, 0.024), (-2.3, 0.008), (-1.9, 0.001), (-1.5, 0), (-0.5, 0), (-0.1, 0.002), (0.1, 0.014), (0.3, 0.043), (0.42, 0.062)),
          Tab((-3.04, 0.086), (-2.83, 0.055), (-2.64, 0.039), (-2.42, 0.023), (-1.9, 0.004), (-1.5, 0), (-1.2, 0), (-0.45, 0.004), (-0.1, 0.009), (0.1, 0.027), (0.3, 0.054), (0.42, 0.072)),
          Tab((-3.121, 0.172), (-2.916, 0.095), (-2.7, 0.060), (-2.457, 0.038), (-2.29, 0.026), (-1.9, 0.007), (-1.5, 0), (-1.2, 0), (-0.6, 0.019), (-0.45, 0.026), (0.3, 0.070), (0.42, 0.085)))


_roll = Tab((-3.10, 0.0), (-3.0, 0.014), (-2.8, 0.036), (-2.5, 0.048), (-2.4, 0.046), (-2.2, 0.018), (-2.05, 0.004), (-1.9, 0.0))


def side_y(x, z):
    """Half-width of the body side at (x, z), X -3.1 .. 0.30, from the sill to the roof edge."""
    zb = z_b(x)
    zz = min(z, zb) - zb + 1.0
    y = _prof(zz) - 0.0035 * sstep(-0.0035, 0.0035, z - z_f(x))
    y -= crom(max(0.42, zz), _TZ, [t(x) for t in _taper])
    d = z - zb
    if d > 0:
        y -= 0.46 * d + 0.08 * d * d + 6 * max(0.0, d - 0.37) ** 2
        if x < -1.9:                             # C/D pillar: rolls in towards the rear window
            y -= _roll(x) * min(1.3, d / max(0.05, min(0.36, 1.399 + (x + 2.407) * 0.414 - zb))) ** 2.2
    return y


class Plan:
    """Plan-view corner: control points for several heights, continuing the body side past x0."""

    def __init__(self, x0, dirn, zs, levels, ref):
        self.x0, self.dirn, self.zs, self.levels = x0, dirn, zs, levels
        pts = [Vector((x0, side_y(x0, zs[ref])))] + [Vector(p) for p in levels[ref]]
        self.kn = [0.0]
        for a, b in zip(pts, pts[1:]):
            self.kn.append(self.kn[-1] + (b - a).length)
        self.q_end = x0 + dirn * self.kn[-1]       # q of the centre line

    def at(self, q, z):
        t = (q - self.x0) * self.dirn
        vals = [Vector((self.x0 - self.dirn * 0.1, side_y(self.x0 - self.dirn * 0.1, z))),
                Vector((self.x0, side_y(self.x0, z)))]
        zc = max(self.zs[0], min(self.zs[-1], z)) if self.dirn < 0 else z
        for i in range(len(self.levels[0])):
            vals.append(crom(zc, self.zs, [Vector(lv[i]) for lv in self.levels]))
        kn = [-0.1] + self.kn
        if t > kn[-1]:                              # mirror past the centre line
            p = crom(2 * kn[-1] - t, kn, vals)
            return Vector((p.x, -p.y))
        # flat tangent at the centre line: add the mirrored neighbour
        kn2 = kn + [2 * kn[-1] - kn[-2]]
        vals2 = vals + [Vector((vals[-2].x, -vals[-2].y))]
        return crom(t, kn2, vals2)


FRONT = Plan(0.30, 1, (0.648, 0.745), (
    ((0.42, 0.770), (0.535, 0.738), (0.600, 0.702), (0.655, 0.655), (0.695, 0.600), (0.735, 0.470), (0.762, 0.312), (0.777, 0.16), (0.783, 0.0)),
    ((0.39, 0.758), (0.497, 0.728), (0.556, 0.692), (0.607, 0.645), (0.648, 0.592), (0.682, 0.465), (0.701, 0.312), (0.717, 0.16), (0.724, 0.0))), 1)
TAIL = Plan(-2.90, -1, (0.732, 0.884, 1.060), (
    ((-3.060, 0.764), (-3.113, 0.752), (-3.168, 0.714), (-3.205, 0.648), (-3.226, 0.540), (-3.255, 0.323), (-3.280, 0.0)),
    ((-3.045, 0.722), (-3.100, 0.698), (-3.150, 0.650), (-3.188, 0.585), (-3.210, 0.500), (-3.228, 0.323), (-3.248, 0.0)),
    ((-3.020, 0.607), (-3.082, 0.585), (-3.121, 0.558), (-3.142, 0.520), (-3.156, 0.460), (-3.174, 0.323), (-3.187, 0.0))), 1)
Z_TG = 1.060            # height where the quarter panel, the foot of the D pillar and the tailgate meet


def S(q, z):
    """The body surface, left side (y >= 0)."""
    if q > FRONT.x0:
        p = FRONT.at(q, z)
        return Vector((p.x, p.y, z))
    if q < TAIL.x0 and not (z > Z_TG + 0.001 and q > -3.14):
        p = TAIL.at(q, z)
        return Vector((p.x, p.y, z))
    return Vector((q, side_y(q, z), z))


def q_of_y(surf, q0, q1, y, z):
    """Bisection: q between q0 (large y) and q1 (centre line) where the surface has half-width y."""
    for _ in range(40):
        m = (q0 + q1) / 2
        if surf(m, z).y > y:
            q0 = m
        else:
            q1 = m
    return (q0 + q1) / 2


def qf(y, z=0.70):
    return q_of_y(S, FRONT.x0, FRONT.q_end, y, z)


def qr(y, z=0.80):
    return q_of_y(S, TAIL.x0, TAIL.q_end, y, z)


def tg_edge(z):
    return lin(z, ((0.889, 0.599), (0.973, 0.589), (1.060, 0.571), (1.16, 0.560)))


def outward(p):
    return p - Vector((max(-2.7, min(0.2, p.x)), 0, 0.62))


def nrm(surf, u, v, h=0.0015):
    p = surf(u, v)
    n = (surf(u + h, v) - surf(u - h, v)).cross(surf(u, v + h) - surf(u, v - h))
    n.normalize()
    return n if n.dot(outward(p)) > 0 else -n


def lifted(surf, d):
    return lambda u, v: surf(u, v) + nrm(surf, u, v) * d


# =============================================================================
# Panels: outline in (u, v) -> thick skin with turned-in edges
# =============================================================================
def dense(pts, step, closed=True):
    out = []
    m = len(pts)
    for i in range(m if closed else m - 1):
        a, b = Vector(pts[i]), Vector(pts[(i + 1) % m])
        n = max(1, math.ceil((b - a).length / step))
        out += [a.lerp(b, j / n) for j in range(n)]
    if not closed:
        out.append(Vector(pts[-1]))
    return out


def inside(p, poly):
    r, (x, y) = False, p
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        if (a.y > y) != (b.y > y) and x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x:
            r = not r
    return r


def area(poly):
    return sum(a.x * b.y - b.x * a.y for a, b in zip(poly, poly[1:] + poly[:1])) / 2


def inset(poly, d):
    """Move a dense closed outline inwards by d (negative = outwards)."""
    pts = [Vector(p) for p in poly]
    sgn = 1 if area(pts) > 0 else -1
    out = []
    for i, p in enumerate(pts):
        t1, t2 = p - pts[i - 1], pts[(i + 1) % len(pts)] - p
        if t1.length < 1e-9 or t2.length < 1e-9:
            out.append(p.copy())
            continue
        n1, n2 = Vector((-t1.y, t1.x)).normalized(), Vector((-t2.y, t2.x)).normalized()
        n = n1 + n2
        n = n / max(0.35, n.dot(n1))
        out.append(p + n * d * sgn)
    return out


def skin(P, outline, surf, mat, holes=(), lines=(), step=0.026, edge=0.013, t=0.0022, hem=0.012, hole_hem=0.012,
         mirror=False, matf=None, sharp=30, both=False, hem_mat=None):
    """Panel = outline (u, v) minus holes on surf. lines: extra edges to follow (creases, colour borders).
    mirror: build it on the right side; both: mirrored halves welded along the centre line."""
    outer = dense(outline, edge)
    hl = [dense(h, edge) for h in holes]
    ln = [dense(x, edge, False) for x in lines]
    pts, edges = [], []

    def add(seq, closed):
        n0 = len(pts)
        pts.extend(seq)
        m = len(seq)
        edges.extend((n0 + i, n0 + (i + 1) % m) for i in range(m if closed else m - 1))
    add(outer, True)
    for h in hl:
        add(h, True)
    for x in ln:
        add(x, False)
    fixed = list(pts)
    x0, x1 = min(p.x for p in outer), max(p.x for p in outer)
    y0, y1 = min(p.y for p in outer), max(p.y for p in outer)
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    buckets = {}
    for p in fixed:
        buckets.setdefault((int(p.x // step), int(p.y // step)), []).append(p)
    for i in range(1, nx):
        for j in range(1, ny):
            p = Vector((x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny))
            bx, by = int(p.x // step), int(p.y // step)
            near = any((p - f).length < 0.45 * step for a in (-1, 0, 1) for b in (-1, 0, 1)
                       for f in buckets.get((bx + a, by + b), ()))
            if not near and inside(p, outer) and not any(inside(p, h) for h in hl):
                pts.append(p)
    vs, _, fs, _, _, _ = delaunay_2d_cdt(pts, edges, [], 0, 1e-6)
    faces = []
    for f in fs:
        cen = sum((vs[i] for i in f), Vector((0, 0))) / len(f)
        if len(f) == 3 and abs((vs[f[1]] - vs[f[0]]).cross(vs[f[2]] - vs[f[0]])) < 3e-7:
            continue                                     # needle on a straight edge
        if inside(cen, outer) and not any(inside(cen, h) for h in hl):
            faces.append(f)
    cu = min(outer, key=lambda p: abs(surf(*p).y)).x          # u of the centre line
    bm = bmesh.new()
    tag = bm.faces.layers.int.new("hem")
    top, bot = {}, {}
    for f in faces:
        for i in f:
            if i not in top:
                p, n = surf(*vs[i]), nrm(surf, *vs[i])
                if both and abs(vs[i].x - cu) < 1e-5:
                    p.y = 0.0
                    n = Vector((n.x, 0, n.z)).normalized()
                top[i], bot[i] = bm.verts.new(p), bm.verts.new(p - n * t)
    cnt, hems = {}, []
    for f in faces:
        bm.faces.new([top[i] for i in f])
        bm.faces.new([bot[i] for i in reversed(f)])
        for a, b in zip(f, list(f[1:]) + [f[0]]):
            cnt.setdefault(frozenset((a, b)), []).append((a, b))
    for e in cnt.values():
        if len(e) == 1:
            a, b = e[0]
            m = (vs[a] + vs[b]) / 2
            on_hole = any(min((m - q).length for q in h) < edge for h in hl)
            depth = hole_hem if on_hole else hem
            if both and abs(top[a].co.y) < 1e-6 and abs(top[b].co.y) < 1e-6:
                continue                                 # centre line: welded to the mirrored half
            bm.faces.new((top[b], top[a], bot[a], bot[b]))
            if depth > t:
                q = [bm.verts.new(bot[i].co - (top[i].co - bot[i].co).normalized() * (depth - t)) for i in (a, b)]
                hems.append(bm.faces.new((bot[a], q[0], q[1], bot[b])))
    for f in hems:
        f[tag] = 1
    if both:
        geo = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])["geom"]
        for v in geo:
            if isinstance(v, bmesh.types.BMVert):
                v.co.y = -v.co.y
        bmesh.ops.reverse_faces(bm, faces=[g for g in geo if isinstance(g, bmesh.types.BMFace)])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    if P.bm.faces.layers.int.get("hem") is None:
        P.bm.faces.layers.int.new("hem")
    n0 = len(P.bm.faces)
    # orientation is already right; keep it (recalc would flip the open turned-in edges)
    _merge(P, bm, mat, sharp, MIR if mirror else None)
    P.bm.faces.ensure_lookup_table()
    tag = P.bm.faces.layers.int.get("hem")
    for f in P.bm.faces[n0:]:
        mm = matf(f.calc_center_median()) if matf else None
        if hem_mat and f[tag]:
            mm = hem_mat
        if mm:
            f.material_index = P._mat(mm)
    P.bm.faces.layers.int.remove(tag)
    return P


def _merge(P, bm, mat, sharp, matrix=None):
    idx = P._mat(mat)
    if matrix is not None:
        bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
        if matrix.determinant() < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.normal_update()
    for f in bm.faces:
        f.material_index, f.smooth = idx, True
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(sharp):
            e.smooth = False
    tmp = bpy.data.meshes.new("tmp")
    bm.to_mesh(tmp)
    bm.free()
    P.bm.from_mesh(tmp)
    bpy.data.meshes.remove(tmp)


def loft(P, rows, mat, mirror=False, both=False, sharp=35, closed=False, t=0.0, matf=None):
    """Open grid of 3D points as a sheet (optionally thickened by t inwards)."""
    bm = bmesh.new()
    g = [[bm.verts.new(p) for p in r] for r in rows]
    m = len(g[0])
    for a, b in zip(g, g[1:]):
        for i in range(m if closed else m - 1):
            j = (i + 1) % m
            bm.faces.new((a[i], b[i], b[j], a[j]))
    if both:
        geo = bmesh.ops.duplicate(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:])["geom"]
        for v in geo:
            if isinstance(v, bmesh.types.BMVert):
                v.co.y = -v.co.y
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if t:
        bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=t)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    n0 = len(P.bm.faces)
    _merge(P, bm, mat, sharp, MIR if mirror else None)
    if matf:
        P.bm.faces.ensure_lookup_table()
        for f in P.bm.faces[n0:]:
            mm = matf(f.calc_center_median())
            if mm:
                f.material_index = P._mat(mm)
    return P


def ribbon(P, path, surf, mat, depth, hw, closed=False, mirror=False, off=0.0, step=0.02, crown=0.0):
    """Strip following a (u, v) path at `depth` under the surface, half-width hw, shifted sideways by off."""
    pts = dense(path, step, closed)
    m = len(pts)
    rows = []
    for i, p in enumerate(pts):
        a = pts[i - 1] if (i or closed) else p
        b = pts[(i + 1) % m] if (i < m - 1 or closed) else p
        d = (b - a)
        d = d.normalized() if d.length > 1e-9 else Vector((1, 0))
        n2 = Vector((-d.y, d.x))
        row = []
        for w in ((-1, 0, 1) if crown else (-1, 1)):
            uv = p + n2 * (off + w * hw)
            row.append(surf(*uv) - nrm(surf, *uv) * (depth - (crown if w == 0 else 0)))
        rows.append(row)
    if closed:
        rows.append(rows[0])
    return loft(P, rows, mat, mirror, sharp=60)


def ring(P, outline, surf, mat, w0, w1, lift, mirror=False, thick=0.004, edge=0.012):
    """Frame (rubber/trim) between the outline inset by w0 and by w1, standing `lift` proud of surf."""
    o = dense(outline, edge)
    a, b = inset(o, w0), inset(o, w1)
    rows = []
    for d, pts in ((lift - thick, a), (lift, a), (lift, b), (lift - thick, b)):
        rows.append([surf(*p) + nrm(surf, *p) * d for p in pts])
    rows = [list(x) for x in zip(*rows)]
    rows.append(rows[0])
    return loft(P, rows, mat, mirror, sharp=40)


def arc(cx, cz, r, a0, a1, n=28):
    return [(cx + r * math.cos(a0 + (a1 - a0) * i / n), cz + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]


def arch_f(z_front, z_rear, off=0.0, n=44):
    """Edge of the front wheel arch (x, z) from the bumper side over the top to the rear end; off = outwards."""
    r, zc, p = 0.327 + off, 0.360, 2.35
    out = [(r, z_front)] if z_front < zc else []
    for i in range(n + 1):
        a = math.pi * i / n
        x = r * math.copysign(abs(math.cos(a)) ** (2 / p), math.cos(a))
        z = zc + r * abs(math.sin(a)) ** (2 / p)
        if not (x > 0 and z < z_front - 1e-6) and not (x < 0 and z < z_rear - 1e-6):
            out.append((x, z))
    if z_front >= zc:
        out.insert(0, (arch_x(z_front, off), z_front))
    return out + ([(-r - 0.002, z_rear)] if z_rear < zc else [])


def arch_x(z, off=0.0):
    """Half width of the front arch at height z."""
    r = 0.327 + off
    return r * (1 - (max(0.0, z - 0.360) / r) ** 2.35) ** (1 / 2.35)


def arch_r(z_rear, z_front, off=0.0, n=40):
    """Edge of the rear wheel arch from its rear end over the flat top to the front end."""
    xc, zc, a, b = REAR + 0.004, 0.400, 0.297 + off, 0.185 + off
    return ([(xc - a - 0.002, z_rear)] + [(xc - a * math.cos(math.pi * i / n), zc + b * math.sin(math.pi * i / n)) for i in range(n + 1)]
            + [(xc + a + 0.002, z_front)])


def sample(fn, a, b, n):
    return [fn(a + (b - a) * i / n) for i in range(n + 1)]


def rrect(u, v, w, h, r=0.008, n=4):
    return k.round_poly([(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)], r, n)


def part(name, system="Body", note="", faults="", source=SRC):
    return k.Part(name, system, 3, source, note, faults)


# =============================================================================
# Roof line, screens
# =============================================================================
ROOF = ((-2.405, 1.410), (-2.30, 1.425), (-2.15, 1.440), (-1.90, 1.450), (-1.70, 1.4515), (-1.50, 1.4485), (-1.30, 1.440), (-1.10, 1.422), (-0.968, 1.401))
ROOF_Y = 0.500           # joint of the roof skin with the side frame (drip channel)


def roof_z(x, y=0.0):
    return crom(x, [p[0] for p in ROOF], [p[1] for p in ROOF]) - 0.026 * (y / 0.55) ** 2 - 0.008 * (y / 0.55) ** 6


def ws(u, v, lift=0.0):
    """Windscreen: u 0 bottom .. 1 top, v -1 .. 1 across (left positive)."""
    x = -0.26 + (-0.968 + 0.26) * u
    z = 0.987 + 0.414 * u + 0.012 * math.sin(math.pi * u)
    hw = 0.708 - 0.175 * u
    bow = 0.225 - 0.154 * u
    p = Vector((x - bow * abs(v) ** 2.2, hw * v, z - 0.030 * u * v * v))
    return p + Vector((0.49, 0, 0.87)) * lift


RG_TOP, RG_BOT = (-2.407, 1.399), (-3.110, 1.108)


def rg(u, v, lift=0.0):
    """Rear window: u 0 top .. 1 bottom."""
    x = RG_TOP[0] + (RG_BOT[0] - RG_TOP[0]) * u
    z = RG_TOP[1] + (RG_BOT[1] - RG_TOP[1]) * u + 0.012 * math.sin(math.pi * u)
    hw = 0.483 + 0.088 * u
    return Vector((x + 0.005 * v * v, hw * v, z - (0.018 - 0.004 * u) * v * v)) + Vector((-0.37, 0, 0.93)) * lift


# =============================================================================
# Outlines (side view / unrolled), gaps already taken off
# =============================================================================
f_x = Tab((0.241, -0.525), (0.32, -0.497), (0.35, -0.480), (0.416, -0.459), (0.48, -0.446), (0.56, -0.434), (0.64, -0.431), (0.73, -0.436), (0.814, -0.449),
          (0.85, -0.458), (0.93, -0.481), (0.99, -0.500), (1.03, -0.514))                              # wing/bonnet - front door
b_x = Tab((0.30, -1.486), (0.439, -1.476), (0.59, -1.470), (0.718, -1.474), (0.853, -1.480), (1.0, -1.490), (1.2, -1.519), (1.43, -1.553))  # between the doors
r_x = Tab((0.241, -2.062), (0.32, -2.104), (0.36, -2.125), (0.434, -2.167), (0.50, -2.212), (0.577, -2.265), (0.682, -2.337), (0.763, -2.395), (0.80, -2.412),
          (0.84, -2.420), (0.88, -2.421), (0.97, -2.417), (1.03, -2.414))                              # rear door - quarter panel
DOOR_BOT = 0.326
BF_, BR_ = z_b(-0.50) + 0.003, z_b(-2.419) + 0.003       # belt height at the front and rear edge of the doors


def door_top(x):
    """Upper edge of the door frames, parallel to the roof edge."""
    return roof_z(x, 0.55) - 0.002


def frame_front_x(z):          # upper front edge of the front door, along the A pillar
    return -0.520 - (z - BF_) * 1.430


def frame_rear_x(z):           # upper rear edge of the rear door, along the C pillar
    return -2.4165 + (z - BR_) * 0.775


def door_outline(which, g=GAP):
    if which == "front":
        front = [(f_x(z) - g, z) for z in sample(lambda z: z, DOOR_BOT, BF_ - 0.004, 16)]
        zt = door_top(-1.12) - 2 * g
        front += [(frame_front_x(BF_) - g, BF_), (frame_front_x(zt) - g * 1.6, zt)]
        xs0, xs1 = frame_front_x(zt) - 0.03, b_x(1.40) + g + 0.012
        top = [(x, door_top(x) - 2 * g) for x in sample(lambda x: x, xs0, xs1, 8)]
        back = [(b_x(z) + g, z) for z in (door_top(-1.5) - 0.012, 1.3, 1.2, 1.1, 1.0, 0.93, 0.85, 0.78, 0.718, 0.65, 0.59, 0.5, 0.439, 0.38, DOOR_BOT)]
        return front + top + back
    front = [(b_x(z) - g, z) for z in (DOOR_BOT, 0.38, 0.439, 0.5, 0.59, 0.65, 0.718, 0.78, 0.85, 0.93, 1.0, 1.1, 1.2, 1.3, door_top(-1.6) - 0.012)]
    zt = door_top(-2.10) - 2 * g
    top = [(x, door_top(x) - 2 * g) for x in sample(lambda x: x, b_x(1.40) - g - 0.012, frame_rear_x(zt) + 0.03, 8)]
    back = [(frame_rear_x(zt - 0.004) + g * 1.4, zt - 0.004), (frame_rear_x(BR_) + g, BR_)]
    back += [(r_x(z) + g, z) for z in reversed(sample(lambda z: z, DOOR_BOT, BR_ - 0.004, 22))]
    return front + top + back


def win_top(x):
    return door_top(x) - 0.0365


def win_front():
    z0 = lambda x: z_b(x) + 0.003
    x_top = -0.655 - (win_top(-1.2) - z0(-0.65)) * 1.44
    return k.round_poly([(-0.632, z0(-0.632)), (x_top, win_top(x_top)), (-1.33, win_top(-1.33)), (-1.489, win_top(-1.489)), (-1.431, z0(-1.431)), (-1.0, z0(-1.0))], 0.016)


def win_rear():
    z0 = lambda x: z_b(x) + 0.003
    return k.round_poly([(-1.557, z0(-1.557)), (-1.602, win_top(-1.602)), (-1.85, win_top(-1.85)), (-2.093, win_top(-2.093)), (-2.281, 1.108),
                         (-2.290, z0(-2.290)), (-1.9, z0(-1.9))], 0.016)


Q_TOP = ((-2.925, 1.080), (-2.80, 1.147), (-2.62, 1.226), (-2.45, 1.290), (-2.30, 1.336), (-2.222, 1.356))
WIN_Q = k.round_poly([(-2.457, z_b(-2.457) + 0.003), (-2.212, 1.3575)]
                      + [(x, crom(x, [p[0] for p in Q_TOP], [p[1] for p in Q_TOP])) for x in sample(lambda x: x, -2.26, -2.922, 11)]
                      + [(-2.922, 1.0565), (-2.7, z_b(-2.7) + 0.003)], 0.005)


# =============================================================================
# BODY SIDES
# =============================================================================
HINGE = Vector((-0.515, 0.0, 1.000))


def bonnet_rear_x(y):
    return crom(abs(y), (0.0, 0.25, 0.45, 0.58, 0.66, 0.71, 0.76, 0.808), (-0.200, -0.212, -0.255, -0.330, -0.415, -0.476, -0.486, -0.448))


ZC = ((-0.52, 1.011), (-0.20, 1.001), (-0.05, 0.988), (0.21, 0.950), (0.40, 0.907), (0.52, 0.868), (0.60, 0.836), (0.66, 0.808), (0.715, 0.779))


def zbase(x, y):
    return crom(x, [p[0] for p in ZC], [p[1] for p in ZC]) - 0.028 * (y / 0.75) ** 2


_edge = []                                       # boundary in plan: centre of the nose -> corner -> door gap
N_F, N_S = 26, 26
_qa, _qz = FRONT.q_end, 0.40
for i in range(N_F):
    q = _qa + (_qz - _qa) * i / N_F
    pz = crom(S(q, 0.755).y, (0.0, 0.30, 0.61, 0.72, 0.785), (0.7535, 0.7525, 0.7535, 0.7600, z_f(0.40) + GAP * 1.2))
    _edge.append(S(q, pz))
for i in range(N_S + 1):
    x = _qz + (f_x(0.814) + GAP * 0.6 - _qz) * i / N_S
    _edge.append(S(x, z_f(x) + GAP * 1.2))
_len = [0.0]
for a, b in zip(_edge, _edge[1:]):
    _len.append(_len[-1] + (b - a).length)


def bonnet_grid(drop=0.0, inner=0.0):
    """Rows from the edge to the centre line. drop: offset downwards (inner panel), inner: start this far from the edge."""
    rows = []
    n = len(_edge)
    for i, B in enumerate(_edge):
        f = _len[i] / _len[-1]
        Cx = 0.34 - 0.54 * f ** 1.15
        C = Vector((Cx, 0.0))
        b2 = Vector((B.x, B.y))
        L = (C - b2).length
        R = crom(f, (0, 0.25, 0.45, 0.60, 0.8, 1.0), (0.045, 0.060, 0.150, 0.225, 0.215, 0.120))
        pw = lin(f, ((0, 2.0), (0.6, 2.1), (0.85, 2.5), (1.0, 3.0)))
        kk = sstep(0.55, 1.0, f)
        ds = [R * (1 - math.cos(math.pi / 2 * j / 10)) for j in range(11)]
        ds += [R + (L - R) * j / 13 for j in range(1, 14)]
        row = []
        r = zbase(B.x, B.y) - B.z
        for d in ds:
            d = max(d, inner)
            w = d / L
            y = B.y * (1 - w)
            x = b2.x + (C.x - b2.x) * w
            x += kk * ((bonnet_rear_x(y) - bonnet_rear_x(0)) - (bonnet_rear_x(B.y) - bonnet_rear_x(0)) * (1 - w))
            ss = min(1.0, d / R)
            z = zbase(x, y) - r * (1 - (max(0.0, 1 - (1 - ss) ** pw)) ** (1 / pw))
            if kk > 0 and ss < 1:                # flow into the door surface at the rear gap
                y += kk * (side_y(max(x, -0.6), min(z, 1.0)) - y) * (1 - sstep(0.25, 0.8, ss)) if z < 0.985 else 0
            if kk > 0 and ss < 1:
                x += kk ** 3 * (1 - sstep(0.955, 0.992, z)) * (f_x(min(z, 0.99)) + GAP * 1.2 - x)
            row.append(Vector((x, y, z - drop)))
        rows.append(row)
    return rows


bonnet_last = bonnet_grid()[-1]


def black_low(p):
    if p.z < BLK(p.x):
        return "bumper_black"
    return None


CREASE = (-0.022, -0.010, -0.0035, 0.0035, 0.010, 0.022)


def crease(x0, x1, n=30):
    return [[(x, z_f(x) + d) for x in sample(lambda x: x, x0, x1, n)] for d in CREASE]


L_BOT, L_MID, L_TOP = 0.733, 0.798, 0.882      # tail lamps: bottom edge, border red / smoked, top edge
FLAP = (-2.734, 0.795, 0.196, 0.130)             # fuel flap: centre X, Z, length, height
PIVOT = {"front": (-0.381, side_y(-0.45, 0.64) - 0.010), "rear": (-1.420, side_y(-1.48, 0.64) - 0.010)}      # vertical hinge lines of the doors (X, Y)
HANDLE = {"front": (-1.348, 0.900), "rear": (-2.266, 0.924)}
for s, sd in SIDES:
    mir = s < 0
    # --- front wing: below the feature line only, the bonnet wraps over the shoulder (photo) ---
    P = part(f"Wing_front_{sd}",
             note="bolted front wing: only the part BELOW the feature line, because the bonnet wraps over the shoulder down "
                  "to that line; front edge at the indicator, lower front edge on the bumper, arch lip turned inwards; the "
                  "strip behind the wheel is black below Z 0.42. To take it off: bumper, mud flap and liner first, then the "
                  "bolts under the bonnet edge, at the sill and in the door gap.",
             faults="Rust on the arch lip and at the lower end behind the wheel (mud and salt collect behind the liner).")
    top = [(x, z_f(x) - GAP * 2) for x in sample(lambda x: x, f_x(0.81) + GAP, 0.40, 16)]
    qt, qb = qf(0.735, 0.762), qf(0.746, 0.62)
    q46 = [(q, z_f(S(q, 0.78).x) - GAP * 2) for q in sample(lambda q: q, 0.42, qt, 4)]
    af = arch_f(0.6215, 0.302)
    out = ([(f_x(z) + GAP, z) for z in (0.302, 0.33, 0.36, 0.39, 0.42, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80)] + top + q46
           + [(qt + (qb - qt) * f, (z_f(0.49) - 0.006) * (1 - f) + 0.6215 * f) for f in (0.33, 0.66, 1.0)] + af)
    skin(P, out, S, "paint", lines=[[(x, BLK(x)) for x in sample(lambda x: x, f_x(0.42) + GAP * 2, -0.328, 3)]], matf=black_low, mirror=mir,
         hem=0.014, hem_mat="gap_dark")
    # turned-in arch lip and the flange under the bonnet edge
    ribbon(P, arch_f(0.6215, 0.302, -0.001), S, "paint", 0.012, 0.0016, mirror=mir)
    loft(P, [[S(x, z_f(x) - 0.007) - Vector((0, w, 0.004 if w else 0)) for w in (0.003, 0.02, 0.05)]
             for x in sample(lambda x: x, -0.44, 0.40, 20)], "paint_bay", mir)
    P.done()

    # --- quarter panel ---
    P = part(f"Side_panel_rear_{sd}",
             note="rear side panel (welded): from the rear door gap over the wheel arch and round the corner above the tail lamp "
                  "up to the tailgate gap; feature line and belt line run through; black below Z 0.45"
                  + ("; opening for the fuel flap" if mir else ""),
             faults="Rust on the rear arch lip and at the joint with the sill; water gets into the boot through the holes.")
    q_tg = lambda z: qr(tg_edge(z) + 0.0045, z)
    q_l = -3.046                                  # front edge of the tail lamp and of the bumper side
    ar = arch_r(0.312, 0.302)
    out = ([(r_x(z) - GAP, z) for z in (0.302, 0.32, 0.36, 0.40, 0.434, 0.47, 0.50, 0.54, 0.577, 0.63, 0.682, 0.72, 0.763, 0.80, 0.84, 0.88, 0.92, 0.97, 1.0, BR_ - 0.004)]
           + [(q, z_b(q)) for q in sample(lambda q: q, -2.435, -3.06, 12)]
           + [(q, Z_TG) for q in sample(lambda q: q, -3.08, q_tg(Z_TG), 4)]
           + [(q_tg(z), z) for z in (1.03, 0.99, 0.94, L_TOP + 0.003)]
           + [(q, L_TOP + 0.003) for q in sample(lambda q: q, q_tg(L_TOP + 0.003) + 0.02, q_l, 8)]
           + [(q_l + GAP, 0.74), (q_l + GAP, 0.55), (q_l + GAP, 0.372)] + ar)
    holes = [rrect(*FLAP, 0.020)] if mir else []
    ls = [[(q, z_f(q) + d) for q in sample(lambda q: q, r_x(0.875) - GAP * 2, q_l + GAP * 1.5, 24)] for d in CREASE]
    ls += [[(r_x(0.442) - GAP * 1.5, BLK(-2.17)), (REAR + 0.299, BLK(-2.19))], [(x, BLK(x)) for x in sample(lambda x: x, REAR - 0.291, q_l + GAP * 2, 5)]]
    skin(P, out, S, "paint", holes=holes, lines=ls, matf=black_low, mirror=mir, hem=0.014, step=0.024, hem_mat="gap_dark")
    ribbon(P, ar, S, "paint", 0.012, 0.0016, mirror=mir)
    P.done()

    # --- doors ---
    for which in ("front", "rear"):
        P = part(f"Door_{which}_{sd}",
                 note=f"{which} door: outer skin with window frame in one plane, feature line, recessed handle"
                      + (", lock barrel under it" if which == "front" else "")
                      + ", lower 11 cm black; inner card, sill board and edge walls so that it reads as a real hollow door",
                 faults=("Door seal lets water into the cabin (wet carpet), worn hinges - door sags, lock rods, window winder "
                         "cable, rust along the bottom edge." if which == "front" else
                         "Door seal lets water in, rust along the bottom edge, lock and child lock stick."))
        o = door_outline(which)
        w = win_front() if which == "front" else win_rear()
        hx, hz = HANDLE[which]
        pocket = rrect(hx, hz, 0.132, 0.064, 0.012)
        xa, xb = (f_x(0.814), b_x(0.85)) if which == "front" else (b_x(0.85), r_x(0.875))
        ls = crease(xa - GAP * 3, xb + GAP * 3)
        xa, xb = (f_x(0.42), b_x(0.438)) if which == "front" else (b_x(0.438), r_x(0.442))
        ls.append([(x, BLK(x)) for x in sample(lambda x: x, xa - GAP * 3, xb + GAP * 3, 8)])
        skin(P, o, S, "paint", holes=[w, pocket], lines=ls, matf=black_low, mirror=mir, hem=0.022, hole_hem=0.016, hem_mat="gap_dark")
        # handle: dark pocket, painted flap on its upper two thirds
        pan = [Vector(p) for p in pocket]
        loft(P, [[S(*p) - Vector((0, d, 0)) for p in inset(pan, i) + [inset(pan, i)[0]]]
                 for d, i in ((0.001, 0.0), (0.020, 0.004), (0.022, 0.028))], "bumper_black", mir)
        fl = rrect(hx, hz + 0.0085, 0.126, 0.042, 0.009)
        loft(P, [[S(*p) + Vector((0, d, 0)) for p in inset(fl, i) + [inset(fl, i)[0]]]
                 for d, i in ((-0.018, 0.0), (0.001, 0.0), (0.004, 0.003), (0.005, 0.0195))], "paint", mir)
        if which == "front":
            p = S(-1.383, 0.792)
            P.lathe((p.x, s * p.y, p.z), (0, s, 0.05), [(0.0125, -0.002), (0.0125, 0.002), (0.0105, 0.0035), (0, 0.0035)], "steel")
            P.box((p.x, s * (p.y + 0.0035), p.z), (0.0016, 0.001, 0.009), "rubber")
        # hollow door: inner card, top board, edge walls
        lower = [q for q in o if q[1] <= z_b(q[0]) + 0.0031]
        card = [(q[0], q[1]) for q in inset(dense(lower, 0.03), 0.022)]
        cs = lambda u, v: S(u, v) - Vector((0, 0.070 + 0.012 * sstep(0.62, 0.80, v) + 0.030 * sstep(1.0, 0.86, v) - 0.030, 0))
        cl = lambda z: [min(u for u, v in card if abs(v - z) < 0.05) + 0.02, max(u for u, v in card if abs(v - z) < 0.05) - 0.02]
        skin(P, card, cs, "trim_dash", hem=0, step=0.05, edge=0.03, mirror=mir, lines=[[(u, z) for u in cl(z)] for z in (0.60, 0.86)],
             matf=lambda p: "cloth" if 0.60 < p.z < 0.86 else None)
        loop = [Vector(q) for q in card]
        loop.append(loop[0])
        loft(P, [[S(*q) - Vector((0, d, 0)) for d in (0.004, 0.071)] for q in loop], "paint_bay", mir, matf=lambda p: "rubber" if p.z < 0.42 else None)
        # what you see on the open door: hinges, check strap, latch, armrest, map pocket, window winder, inner opener
        xh, yh = PIVOT[which][0] - 0.055, PIVOT[which][1]
        for z in (0.475, 0.735):
            P.box((xh - 0.020, s * (yh - 0.022), z), (0.034, 0.007, 0.050), "steel_dark", 0.001)
        P.box((xh - 0.030, s * (yh - 0.030), 0.640), (0.080, 0.005, 0.016), "steel_dark", 0.001)
        xl = (b_x(0.72) if which == "front" else r_x(0.72)) + 0.018
        P.box((xl, s * (side_y(xl, 0.72) - 0.040), 0.720), (0.020, 0.034, 0.090), "steel", 0.003)
        P.box((xl - 0.0105, s * (side_y(xl, 0.72) - 0.044), 0.722), (0.002, 0.016, 0.030), "rubber", 0.0)
        cy = lambda x, z: s * cs(x, z).y
        xm = (-1.02, -1.86)[which == "rear"]
        P.box((xm - 0.02, cy(xm, 0.690) - s * 0.022, 0.690), (0.340 if which == "front" else 0.280, 0.052, 0.048), "trim_dash", 0.012)
        P.box((xm + 0.10, cy(xm + 0.10, 0.440) - s * 0.016, 0.455 if which == "front" else 0.535), (0.420 if which == "front" else 0.240, 0.040, 0.110), "trim_dash", 0.010)
        P.box((xm + 0.10, cy(xm + 0.10, 0.440) - s * 0.016, 0.5095 if which == "front" else 0.5895), (0.400 if which == "front" else 0.220, 0.026, 0.003), "rubber")
        xw = xm + (0.16 if which == "front" else 0.10)
        yw_ = cy(xw, 0.770)
        P.cyl((xw, yw_, 0.770), (xw, yw_ - s * 0.018, 0.770), 0.017, "plastic_black", seg=20)
        P.box((xw - 0.045, yw_ - s * 0.020, 0.752), (0.100, 0.007, 0.016), "plastic_black", 0.003, (0, -22, 0))
        P.cyl((xw - 0.088, yw_ - s * 0.020, 0.735), (xw - 0.088, yw_ - s * 0.044, 0.735), 0.0095, "plastic_black", seg=16)
        xo = xm + (0.27 if which == "front" else 0.19)
        P.box((xo, cy(xo, 0.835) - s * 0.004, 0.835), (0.110, 0.010, 0.052), "plastic_black", 0.004)
        P.box((xo - 0.012, cy(xo, 0.835) - s * 0.011, 0.838), (0.070, 0.006, 0.024), "steel_dark", 0.002)
        P.done()

    # --- black window trims (rubber channels, belt mouldings, mirror triangle) ---
    for which, w, x0, x1 in (("front", win_front(), -0.640, -1.436), ("rear", win_rear(), -1.552, -2.294)):
        P = part(f"Trim_window_{which}_{sd}", note="black rubber run channel round the drop glass and belt moulding at its foot; moves with the door"
                 + (", with the black triangle that carries the mirror" if which == "front" else ""),
                 faults="Hardened belt moulding scratches the glass and lets water into the door.")
        ring(P, w, S, "rubber", -0.003, 0.0065, 0.0015, mir, 0.012)
        ribbon(P, [(x, z_b(x) + 0.002) for x in sample(lambda x: x, x0, x1, 12)], S, "rubber", -0.002, 0.007, mirror=mir, crown=0.004)
        if which == "front":
            tri = k.round_poly([(-0.606, 0.980), (-0.790, 1.104), (-0.812, 1.104), (-0.812, 0.986)], 0.006)
            skin(P, tri, lifted(S, 0.004), "plastic_black", hem=0.006, mirror=mir, edge=0.02)
        P.done()
    P = part(f"Seals_window_{sd}", note="black surround of the bonded quarter window in the C/D pillar")
    ring(P, WIN_Q, S, "frit", -0.003, 0.014, 0.0012, mir, 0.006)
    P.done()

    # --- body side frame above the belt: A pillar, cant rail, C/D pillar ---
    P = part(f"Frame_side_{sd}",
             note="body side above the belt in one piece: A pillar beside the windscreen, cant rail over the doors, broad C/D pillar "
                  "with the slanted quarter window; the outer edge is rolled over to the windscreen, the roof channel and the "
                  "tailgate opening; inside it A, B, C and D pillars as closed trimmed sections",
             faults="Rust at the foot of the A pillar and in the roof channel; a leaking channel = water on the headlining.")
    # ridge (side view) and the inner edge it rolls to
    ridge = []
    for u in sample(lambda u: u, 0.0, 0.97, 12):
        e = ws(u, 1.0)
        ridge.append(((e.x - 0.031 - 0.001 * u, max(e.z - 0.012 - 0.006 * u, z_b(e.x) + 0.006 + 0.1 * u)), e + Vector((0.0, 0.004, -0.001))))
    for x in sample(lambda x: x, -1.10, -2.38, 18):
        ridge.append(((x, roof_z(x, 0.55) + 0.0045), Vector((x, ROOF_Y + 0.007, roof_z(x, ROOF_Y + 0.007) - 0.001))))
    for u in sample(lambda u: u, 0.015, 1.0, 14):
        e = rg(u, 1.0)
        ridge.append(((e.x - 0.004, e.z - 0.010 - 0.012 * u), e + Vector((0, 0.007, -0.001))))
    rl = [r[0] for r in ridge]
    zt = door_top(-2.10)
    lower = ([(x, z_b(x) + GAP) for x in sample(lambda x: x, rl[-1][0], -2.435, 10)]
             + [(frame_rear_x(BR_), BR_), (frame_rear_x(1.2), 1.2), (frame_rear_x(zt), zt)]
             + [(x, door_top(x)) for x in sample(lambda x: x, frame_rear_x(zt) + 0.03, -1.17, 14)]
             + [(frame_front_x(door_top(-1.12)), door_top(-1.12)), (frame_front_x(1.2), 1.2), (frame_front_x(BF_ + 0.001), BF_ + 0.001), (-0.503, BF_ + 0.001)])
    skin(P, rl + lower, S, "paint", holes=[WIN_Q], mirror=mir, hem=0.016, step=0.02, edge=0.0105, sharp=50, hem_mat="gap_dark")
    rows = []
    for i, ((x, z), e) in enumerate(ridge):
        a = S(x, z)
        side_t = (S(x, z + 0.004) - S(x, z - 0.004)).normalized()
        L = (e - a).length
        up = side_t * L * 0.5
        b = a + up
        top_t = Vector((0, -1, 0.12)) if x < -1.08 else Vector((0.35, -1, 0.1))
        d = e - top_t.normalized() * L * 0.45
        rows.append([a * (1 - f) ** 3 + b * 3 * f * (1 - f) ** 2 + d * 3 * f * f * (1 - f) + e * f ** 3
                     for f in (0, 0.17, 0.33, 0.5, 0.67, 0.84, 1)] + [e - Vector((0, 0, 0.014))])
    fine = []
    for a, b in zip(rows, rows[1:]):
        fine += [a, [p.lerp(q, 0.5) for p, q in zip(a, b)]]
    fine.append(rows[-1])
    loft(P, fine, "paint", mir, sharp=50)
    # foot of the D pillar, rounded into the top edge of the quarter panel up to the tailgate gap
    topr = rows[-1][:7]
    qq = sample(lambda q: q, rl[-1][0], qr(tg_edge(Z_TG) + GAP, Z_TG), 6)
    foot = []
    for a, q in zip(topr, qq):
        b = S(q, Z_TG) - nrm(S, q, Z_TG - 0.004) * 0.001 + Vector((0, 0, 0.0035))
        up = (S(q, Z_TG - 0.002) - S(q, Z_TG - 0.017)).normalized() * (a - b).length * 0.42
        foot.append([b * (1 - f) ** 2 + (b + up) * 2 * f * (1 - f) + a * f * f for f in sample(lambda f: f, 0, 1, 6)])
    foot.append([p - Vector((0, 0.004, 0.012)) for p in foot[-1]])
    loft(P, foot, "paint", mir, sharp=60)

    # foot of the A pillar: down to the rear corner of the bonnet
    low = []
    for f in sample(lambda f: f, 0, 1, 6):
        y = 0.792 - 0.088 * f
        a, b = next((a, b) for a, b in zip(bonnet_last, bonnet_last[1:]) if b.y <= y <= a.y)
        low.append(a.lerp(b, (a.y - y) / max(1e-9, a.y - b.y)) + Vector((-0.0015, 0, -0.010)))
    pf = [[a * (1 - f) + b * f for f in (0, 0.25, 0.5, 0.75, 1)] + [b - Vector((0, 0, 0.012))]
          for a, b in zip(rows[0][:7], low)]
    pf.insert(0, [p - Vector((0, 0.003, 0.014)) for p in pf[0]])
    loft(P, pf, "paint", mir, sharp=60)

    # pillar sections (closed boxes inside the doors), light trim towards the cabin
    def post(path, wx, wy, mat):
        rows = []
        for i, (x, z, d) in enumerate(path):
            y = side_y(x, z) - d
            rows.append([Vector((x + a * wx / 2, y - b * wy, z)) for a, b in ((1, 0), (-1, 0), (-1, 0.6), (-0.6, 1), (0.6, 1), (1, 0.6))])
        loft(P, rows, mat, mir, closed=True)
    post([(b_x(z), z, 0.078 - 0.052 * sstep(0.95, 1.06, z)) for z in (0.33, 0.50, 0.75, 0.9, 0.96, 1.0, 1.05, 1.12, 1.25, 1.39)], 0.085, 0.036, "trim_light")
    post([(frame_rear_x(z) - 0.035, z, 0.028) for z in (1.03, 1.12, 1.25, 1.38)], 0.075, 0.040, "trim_light")
    post([(r_x(z) - 0.035, z, 0.030) for z in (0.48, 0.60, 0.75, 0.88, 1.02)], 0.060, 0.050, "trim_light")
    post([(ws(u, 1).x - 0.075, ws(u, 1).z - 0.015, 0.032) for u in (0.0, 0.3, 0.6, 0.9)], 0.055, 0.035, "trim_light")
    # front hinge post: slimmer above Z 0.72, where inner wing, scuttle brace, felt and bonnet cable pass
    rows = []
    for z in (0.33, 0.50, 0.68, 0.73, 0.80, 0.86, 0.90, 0.965):
        x0, x1, yo, t = f_x(z) + 0.006, f_x(z) + 0.066, side_y(f_x(z) + 0.036, z) - 0.036, sstep(0.68, 0.73, z)
        x1 += (min(x1, -0.402) - x1) * t
        yi = (yo - 0.092) * (1 - t) + 0.697 * t
        c0, cy = (x1 - x0) * 0.2, (yo - yi) * 0.4
        rows.append([Vector(p) for p in ((x1, yo, z), (x0, yo, z), (x0, yi + cy, z), (x0 + c0, yi, z), (x1 - c0, yi, z), (x1, yi + cy, z))])
    loft(P, rows, "paint_bay", mir, closed=True)
    # D pillar inner trim, cant rail trim
    loft(P, [[Vector((x, side_y(x, z) - 0.024, z)), Vector((x, side_y(x, z) - 0.045, z + 0.018)),
              Vector((x, ROOF_Y - 0.02, roof_z(x, ROOF_Y) - 0.022))]
             for x, z in ((x, door_top(x) - 0.006) for x in sample(lambda x: x, -1.12, -2.40, 14))], "trim_light", mir)
    loft(P, [[Vector((x, side_y(x, z0) - 0.022, z0)), Vector((x, side_y(x, z1) - 0.024, z1)), Vector((x, rg(u, 1).y - 0.012, z1 + 0.004))]
             for u, x, z0, z1 in ((u, rg(u, 1).x, max(z_b(rg(u, 1).x), 1.350 - 0.46 * max(0, -2.30 - rg(u, 1).x)), rg(u, 1).z - 0.024)
                                  for u in sample(lambda u: u, 0.0, 0.97, 12))], "trim_light", mir)
    P.done()

    # --- seals behind the shut lines (also make them dark and closed) ---
    P = part(f"Seals_door_{sd}", note="rubber door seals on the body aperture; they sit behind every shut line, so no light shows through",
             faults="Flattened or torn seal: wind noise, water on the carpet.")
    for which in ("front", "rear"):
        ribbon(P, dense(door_outline(which, -0.002), 0.02), S, "rubber", 0.0235, 0.016, True, mir)
    ribbon(P, [(x, z_b(x)) for x in sample(lambda x: x, -2.44, -3.03, 14)], S, "paint", 0.004, 0.008, mirror=mir)
    ribbon(P, [(q_l, z) for z in sample(lambda z: z, 0.38, 0.73, 8)], S, "rubber", 0.013, 0.012, mirror=mir)
    ribbon(P, [(qt + (qb - qt) * f, 0.762 - 0.142 * f) for f in (0, 0.33, 0.66, 1.0)], S, "rubber", 0.013, 0.012, mirror=mir)
    P.done()

    # --- sill ---
    P = part(f"Sill_{sd}", note="sill as a closed section between the wheel arches: outer skin black, visible lower edge Z 0.30 (photo), spot-welded "
             "flange down to Z 0.268 (jack only here, at the two reinforced points); inner step with the door seal; the cut ends show that it is hollow",
             faults="The most common rust on the 2112: sills rust from inside, holes near the jacking points; check from below.")
    rows = []
    for x in sample(lambda x: x, -0.345, -2.170, 32):
        y = side_y(x, 0.33) - 0.004
        rows.append([Vector((x, y - a, z)) for a, z in ((0.062, 0.268), (0.058, 0.268), (0.052, 0.293), (0.014, 0.300), (0.002, 0.308), (0.0, 0.3195),
                                                        (0.028, 0.3215), (0.032, 0.345), (0.072, 0.345), (0.088, 0.330), (0.090, 0.300), (0.066, 0.290))])
    loft(P, rows, "bumper_black", mir, closed=True, sharp=40, matf=lambda p: "paint_bay" if abs(p.y) < side_y(p.x, 0.33) - 0.068 and p.z > 0.31 else None)
    for x in (-0.346, -2.169):
        P.box((x, s * (side_y(x, 0.33) - 0.050), 0.318), (0.004, 0.080, 0.050), "bumper_black")
    for x in (-0.62, -1.95):                       # reinforced jacking points
        P.box((x, s * (side_y(x, 0.33) - 0.064), 0.280), (0.130, 0.010, 0.030), "steel_dark", 0.002)
        for e in (-0.045, 0.045):
            P.box((x + e, s * (side_y(x, 0.33) - 0.0705), 0.281), (0.008, 0.004, 0.024), "steel_dark", 0.001)
    P.done()

    # --- rear wheel house: barrel closed to the quarter panel ---
    P = part(f"Wheel_house_rear_{sd}", note="outer half of the rear wheel house: barrel between the arch lip and the inner wall, coated black; "
             "closes the arch so that nothing shows through", source=EST,
             faults="Stone chips and rust where the barrel is welded to the quarter panel.")
    rows = []
    oute = arch_r(0.305, 0.305, 0.004, 38)
    for i, a in enumerate(sample(lambda a: a, math.pi + 0.06, -0.06, 40)):
        r = ARCH_R + 0.012
        x, z = REAR + r * math.cos(a), max(WZ + r * math.sin(a), 0.270)
        xo, zo = oute[i]
        rows.append([Vector((x, 0.590 + 0.036 * (1 - sstep(0.36, 0.42, z)), z)), Vector((x, 0.66, z)),
                     Vector((x * 0.7 + xo * 0.3, 0.735, z * 0.7 + zo * 0.3)), Vector((xo, side_y(xo, zo) - 0.011, zo))])
    loft(P, rows, "rubber", mir)
    loft(P, [[Vector((r[0].x, r[0].y, r[0].z)), Vector((r[0].x * 0.35 + REAR * 0.65, 0.590, max(0.36, r[0].z * 0.35 + 0.65 * 0.42)))]
             for r in rows[5:-5]], "rubber", mir)
    loft(P, [[r[0].copy(), Vector((REAR + (r[0].x - REAR) * 0.302 / (ARCH_R + 0.012), r[0].y, WZ + (r[0].z - WZ) * 0.302 / (ARCH_R + 0.012)))] for r in rows[1:-1]], "rubber", mir)
    P.done()

    # --- front arch liner ---
    y_in = lambda x: 0.628 + 0.044 * (1 - sstep(0.115, 0.175, abs(x)))     # steps outwards round the spring seat
    P = part(f"Liner_arch_front_{sd}", note="black splash liner ring between the front arch lip and the inner wing", source=EST,
             faults="Missing or cracked liner lets water and salt behind the wing.")
    rows = []
    oute = arch_f(0.340, 0.305, 0.005, 38)
    for i, a in enumerate(sample(lambda a: a, math.radians(8), math.radians(186), 40)):
        r = ARCH_F + 0.010
        x, z = r * math.cos(a), WZ + r * math.sin(a)
        xo, zo = oute[i]
        yo = side_y(min(0.30, xo), zo) - (0.013 if xo < 0.2 else 0.030)
        rows.append([Vector((x, y_in(x), z)), Vector((x, 0.69, z)), Vector((x * 0.6 + xo * 0.4, 0.745, z * 0.6 + zo * 0.4)), Vector((xo, yo, zo))])
    loft(P, rows, "rubber", mir)
    loft(P, [[Vector((r * math.cos(a), y_in(ARCH_F * math.cos(a)), WZ + r * math.sin(a))) for r in (0.330, ARCH_F + 0.010)]
             for a in sample(lambda a: a, math.radians(8), math.radians(172), 40)], "rubber", mir)
    P.done()

    # --- mirror ---
    P = part(f"Mirror_{sd}", note="exterior mirror, black grained plastic, on the triangle in the front corner of the door window; adjusted by the "
             "lever inside; width across both mirrors 1875 mm (drawing)",
             faults="Loose housing, cracked mirror glass, worn adjusting lever.")
    rows = []
    for y, xc, zc, w, h in ((0.742, -0.735, 1.030, 0.030, 0.050), (0.768, -0.755, 1.036, 0.062, 0.078), (0.790, -0.768, 1.042, 0.090, 0.098),
                            (0.830, -0.776, 1.045, 0.108, 0.109), (0.880, -0.778, 1.046, 0.110, 0.110), (0.912, -0.782, 1.045, 0.100, 0.100),
                            (0.930, -0.790, 1.043, 0.074, 0.076), (0.937, -0.796, 1.042, 0.040, 0.045)):
        sec = []
        for u, v in k.superellipse(w, h, 28, 3.0):
            sec.append(Vector((xc + max(u, -w / 2 + 0.012), y, zc + v * (1 - 0.25 * (u / w + 0.5)))))
        rows.append(sec)
    P.loft([[Vector((p.x, s * p.y, p.z)) for p in r] for r in rows], "plastic_black", sharp=60)
    P.extrude(k.superellipse(0.082, 0.135, 28, 4), (-0.8215, s * 0.856, 1.044), (-1, 0, 0), 0.0016, "chrome")
    P.box((-0.730, s * 0.752, 1.022), (0.055, 0.050, 0.034), "plastic_black", 0.010)
    P.done()

    # --- mud flaps ---
    P = part(f"Mud_flap_front_{sd}", note="rubber mud flap behind the front wheel", faults="Torn mounting screws.")
    loft(P, [[Vector((x, y, z)) for y in (0.665, 0.74, 0.798)] for x, z in ((-0.342, 0.400), (-0.345, 0.30), (-0.352, 0.22), (-0.358, 0.165))],
         "rubber", mir, t=0.005)
    P.done()
    P = part(f"Mud_flap_rear_{sd}", note="rubber mud flap behind the rear wheel", faults="Torn mounting screws.")
    loft(P, [[Vector((x, y, z)) for y in (0.600, 0.70, 0.785)] for x, z in ((-2.797, 0.420), (-2.803, 0.30), (-2.815, 0.21), (-2.822, 0.160))],
         "rubber", mir, t=0.005)
    P.done()

# --- fuel flap (right side) -----------------------------------------------------
P = part("Flap_tank", note="fuel filler flap on the right rear wing, hinged at its front edge, finger dimple at the rear edge; behind it the "
         "pocket with the cap (Powertrain)",
         faults="Seized hinge, rust under the flap and in the filler neck recess.")
skin(P, rrect(FLAP[0], FLAP[1], FLAP[2] - 4 * GAP, FLAP[3] - 4 * GAP, 0.018), S, "paint", mirror=True, hem=0.004, step=0.02)
loft(P, [[S(*p) - Vector((0, d, 0)) for p in o + [o[0]]] for d, o in
         ((0.012, rrect(FLAP[0], FLAP[1], 0.210, 0.144, 0.024)), (0.034, rrect(FLAP[0], FLAP[1], 0.210, 0.144, 0.024)))], "paint_bay", True)
p = S(FLAP[0] - FLAP[2] / 2 + 0.010, FLAP[1])
P.lathe((p.x, -p.y - 0.0004, p.z), (0, -1, 0), [(0.010, 0.0), (0.009, 0.0008), (0, 0.0008)], "paint_bay")
P.done()

# =============================================================================
# BONNET
# =============================================================================
P = part("Bonnet",
         note="Clamshell bonnet: it wraps over the shoulders down to the feature line, so the wings are low and the engine bay is wide open. "
              "TO OPEN IN THE MODEL: rotate this object about its local Y axis by -65 degrees (rotation_euler.y = -1.134 rad); the origin "
              "is on the hinge line at the rear. Parts marked with the property 'moves_with' = Bonnet are its children. "
              "ON THE CAR: pull the release handle under the dashboard on the driver's side, lift the front edge, push the safety hook "
              "under the front edge sideways, raise the bonnet and put the stay rod into the hole in the inner frame.",
         faults="Broken release cable (bonnet cannot be opened), seized safety hook, rust along the front edge from stone chips.")
rows = bonnet_grid()
loft(P, rows, "paint", both=True, sharp=60)
edge_rows = [[r[0], r[0] - Vector((0, 0.0015, 0.0)) * (1 if i > N_F else 0) + (Vector((-0.012, -0.004, 0.0)) if i <= N_F else Vector((0, -0.012, 0)))]
             for i, r in enumerate(rows)]
loft(P, edge_rows, "paint", both=True)
last = rows[-1]
loft(P, [[p, p - Vector((0.0, 0, 0.012))] for p in last], "paint", both=True)
# inner skin and stiffening frame, dusty paint
rin = bonnet_grid(0.0012, 0.004)            # close to the outer skin: room for the lamp brackets and inner wings
loft(P, rin, "paint_bay", both=True, sharp=60)


from mathutils.bvhtree import BVHTree  # noqa: E402

_v = [p for r in rin for p in r]
_m = len(rin[0])
_tree = BVHTree.FromPolygons(_v, [(i * _m + j, (i + 1) * _m + j, (i + 1) * _m + j + 1, i * _m + j + 1)
                                  for i in range(len(rin) - 1) for j in range(_m - 1)])


def under(x, y, d=0.0):
    """Point on the inner side of the bonnet, d below it (flat middle area)."""
    hit = _tree.ray_cast(Vector((x, abs(y) + 1e-5, 0.3)), Vector((0, 0, 1)))[0]
    return Vector((x, y, (hit.z if hit else zbase(x, y) - 0.05) - 0.0005 - d))


def hat(path, w=0.045, h=0.016):
    """Pressed stiffening rib on the inner side."""
    pts = [Vector(p) for p in path]
    rw = []
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)]).normalized()
        n = Vector((-d.y, d.x))
        rw.append([under(*(p + n * o), dd) for o, dd in ((-w / 2 - 0.008, 0), (-w / 2, h), (w / 2, h), (w / 2 + 0.008, 0))])
    loft(P, rw, "paint_bay", sharp=30)


for s in (1, -1):
    hat([(0.50, s * 0.03), (0.30, s * 0.17), (0.08, s * 0.33), (-0.16, s * 0.50)])
    hat([(0.475, s * 0.50), (0.36, s * 0.565), (0.15, s * 0.59), (-0.10, s * 0.595), (-0.23, s * 0.59)])
    hat([(-0.155, s * 0.03), (0.08, s * 0.33)], 0.035, 0.012)
hat([(0.480, -0.50), (0.550, -0.32), (0.572, -0.12), (0.575, 0.0), (0.572, 0.12), (0.550, 0.32), (0.480, 0.50)], 0.05, 0.005)     # shallow: clears the lamp brackets
hat([(-0.205, -0.50), (-0.165, -0.36), (-0.145, -0.18), (-0.135, 0.0), (-0.145, 0.18), (-0.165, 0.36), (-0.205, 0.50)], 0.04, 0.014)
# lock striker with its spring and the safety hook
q0 = under(0.576, 0.0, 0.018)
P.box(q0 - Vector((0, 0, 0.002)), (0.040, 0.080, 0.003), "steel_dark", 0.001)
P.cyl(q0, q0 - Vector((0, 0, 0.048)), 0.0055, "steel")
P.lathe(q0 - Vector((0, 0, 0.048)), (0, 0, -1), [(0.0055, 0), (0.009, 0.002), (0.009, 0.006), (0.004, 0.012), (0, 0.012)], "steel")
P.tube([q0 + Vector((0.012 * math.cos(a), 0.012 * math.sin(a), -0.004 - 0.030 * a / (10 * math.pi)))
        for a in [math.pi / 4 * i for i in range(41)]], 0.0012, "steel_dark", 2, 6)
P.tube([q0 + Vector((-0.022, 0.028, 0)), q0 + Vector((-0.020, 0.028, -0.030)), q0 + Vector((-0.004, 0.028, -0.038)), q0 + Vector((0.004, 0.028, -0.030))],
       0.0028, "steel", 6, 8)
# rubber bump stops on the underside of the front corners
for s in (1, -1):
    P.cyl(under(0.50, s * 0.42, 0.008), under(0.50, s * 0.42, 0.026), 0.010, "rubber")
bonnet = P.done()
bonnet["how_to_open"] = ("Set rotation_euler.y = -65 deg (-1.134 rad); origin = hinge line at the rear, X -0.515, Z 1.000. Closed = 0. "
                         "Tested range 0 .. -70 deg clear of the windscreen, pillars and wings.")
bonnet.data.transform(Matrix.Translation(-HINGE))
bonnet.location = HINGE

for s, sd in SIDES:
    P = part(f"Bonnet_hinge_{sd}", note="bonnet hinge: fixed bracket on the scuttle, curved arm bolted to the bonnet inner frame; in the model the pin "
             "is on the bonnet's rotation axis", source=EST, faults="Bent arm or worn pin: bonnet sits crooked, uneven gap to the wing.")
    y = s * 0.640
    P.box((HINGE.x + 0.022, y + s * 0.014, 0.955), (0.060, 0.003, 0.070), "paint_bay", 0.001)
    P.cyl((HINGE.x, y - s * 0.008, HINGE.z - 0.012), (HINGE.x, y + s * 0.018, HINGE.z - 0.012), 0.005, "steel_dark")
    P.done()
P = part("Bonnet_stay_rod", note="stay rod lying in its clip on the front panel; swings up about its left end and its hook goes into the hole in the "
         "bonnet inner frame", source=EST, faults="Lost plastic clip: the rod rattles or falls out of the hole.")
P.tube([(0.546, 0.456, 0.803), (0.555, 0.430, 0.806), (0.5695, 0.34, 0.806), (0.5695, 0.26, 0.806), (0.566, 0.05, 0.806), (0.566, -0.135, 0.806), (0.566, -0.160, 0.814)],
       0.0035, "steel_dark", 6, 8)
P.box((0.566, -0.10, 0.806), (0.014, 0.012, 0.012), "plastic_black", 0.002)
P.box((0.546, 0.455, 0.803), (0.020, 0.012, 0.014), "plastic_black", 0.002)
P.done()

# =============================================================================
# FRONT END
# =============================================================================
VAL_T, VAL_B = 0.6450, 0.612           # painted strip under the lamps
GR_T, GR_B = 0.7485, 0.6495            # grille panel
LZ0, LZ1 = 0.650, 0.7445               # lamp glasses
P = part("Grille_radiator",
         note="body-coloured panel between the headlamps with one narrow slot, painted ledge below it and dark ribs behind it; chrome boat emblem above; "
              "the panel stands about 15 mm proud of the lamp glasses and leans back with the bonnet; carries the strips under the headlamps",
         faults="Broken clips; paint cracked round the emblem.")
QC = FRONT.q_end
qg = lambda y, z: q_of_y(S, FRONT.x0, QC, y, z)
sl_t, sl_b = 0.6935, 0.6595
slot_dep = 0.034
half = [(qg(y, GR_T), GR_T) for y in (0.10, 0.20, 0.297)] + [(qg(0.300, 0.70), 0.70), (qg(0.304, GR_B), GR_B)] + [(qg(y, GR_B), GR_B) for y in (0.2, 0.1)]
halfslot = [(QC, GR_T)] + half + [(QC, GR_B), (QC, sl_b), (qg(0.14, sl_b), sl_b), (qg(0.256, sl_b), sl_b), (qg(0.264, sl_b + 0.007), sl_b + 0.007),
                                  (qg(0.258, sl_t - 0.007), sl_t - 0.007), (qg(0.250, sl_t), sl_t), (qg(0.14, sl_t), sl_t), (QC, sl_t)]
skin(P, halfslot, S, "paint", both=True, hem=0.022, step=0.02, edge=0.012)
# slot: painted ledge rising to the back, dark opening with ribs above it
ys = sample(lambda y: y, 0.262, 0.0, 12)
loft(P, [[S(qg(y, sl_b), sl_b) - Vector((0.001, 0, 0)), S(qg(y, sl_b), sl_b) + Vector((-0.012, 0, 0.004)), S(qg(y, sl_b), sl_b) + Vector((-slot_dep, 0, 0.012))] for y in ys], "paint", both=True)
loft(P, [[S(qg(y, sl_t), sl_t) - Vector((e, 0, 0)) for e in (0.002, slot_dep)] for y in ys], "plastic_black", both=True)
loft(P, [[S(qg(y, sl_b), sl_b) + Vector((-slot_dep, 0, dz)) for dz in (0.008, 0.036)] for y in ys], "rubber", both=True)
loft(P, [[Vector((S(qg(0.262, sl_b), sl_b).x - e, 0.2625, z)) for e in (0.004, slot_dep)] for z in (sl_b, sl_t)], "paint", both=True)
for i in range(-9, 10):
    y = i * 0.0275
    p = S(qg(abs(y), sl_t), sl_t)
    P.box((p.x - 0.010, y, sl_t - 0.010), (0.016, 0.0026, 0.020), "plastic_black")
# emblem: chrome ring, boat with its sail
eq = S(QC, 0.721)
en = nrm(S, QC, 0.721)
ex, eu = Vector((0, 1, 0)), en.cross(Vector((0, 1, 0))).normalized()
if eu.z < 0:
    eu = -eu


def em(u, v, h):
    return eq + ex * u + eu * v + en * h


oval = [(0.050 * math.cos(a), 0.0215 * math.sin(a)) for a in [2 * math.pi * i / 48 for i in range(49)]]
loft(P, [[em(u * f, v * f, h) for u, v in oval] for f, h in ((1.0, 0.000), (1.0, 0.004), (0.96, 0.0055), (0.88, 0.0050), (0.86, 0.0022))], "chrome", sharp=50)
loft(P, [[em(u * f, v * f, 0.0022) for u, v in oval] for f in (0.87, 0.02)], "badge")
P.tube([em(0.036, -0.0035, 0.004), em(0.020, -0.0105, 0.004), em(-0.004, -0.0115, 0.004), em(-0.026, -0.0085, 0.004), em(-0.036, -0.001, 0.004)], 0.0021, "chrome", 6, 8)
P.tube([em(0.010, 0.013, 0.004), em(0.006, 0.000, 0.004), em(0.001, -0.011, 0.004)], 0.0021, "chrome", 6, 8)
P.tube([em(0.009, 0.013, 0.004), em(-0.010, 0.012, 0.004), em(-0.017, 0.004, 0.004), em(-0.010, -0.004, 0.004), em(0.004, -0.004, 0.004)], 0.0018, "chrome", 6, 8)
# painted strips under the lamps and under the grille (three pieces with seams)
skin(P, [(QC, VAL_T)] + [(qg(y, 0.63), VAL_T) for y in (0.1, 0.2, 0.288)] + [(qg(y, 0.63), VAL_B) for y in (0.288, 0.2, 0.1)] + [(QC, VAL_B)],
     S, "paint", both=True, hem=0.022)
for s, sd in SIDES:
    skin(P, [(qg(y, VAL_T), VAL_T) for y in (0.292, 0.40, 0.50, 0.60, 0.67)] + [(qg(0.705, 0.648), 0.6485), (qg(0.7345, 0.652), 0.6525), (qf(0.7455, VAL_B), VAL_B)]
         + [(qg(y, VAL_B), VAL_B) for y in (0.70, 0.60, 0.50, 0.40, 0.292)], S, "paint", mirror=s < 0, hem=0.022)
    # backing behind the seams at the lamp ends
    ribbon(P, [(qg(0.300, 0.70), 0.655), (qg(0.300, 0.70), 0.745)], S, "rubber", 0.024, 0.012, mirror=s < 0)
P.done()

# --- front bumper ------------------------------------------------------------------
BF = Plan(0.30, 1, (0.4, 0.6), (((0.45, 0.803), (0.60, 0.752), (0.70, 0.687), (0.765, 0.592), (0.797, 0.490), (0.820, 0.350), (0.830, 0.190), (0.832, 0.0)),) * 2, 1)
BR = Plan(-2.90, -1, (0.4, 0.6), (((-3.030, 0.781), (-3.120, 0.772), (-3.200, 0.739), (-3.275, 0.668), (-3.315, 0.550), (-3.334, 0.300), (-3.341, 0.0)),) * 2, 1)


def plan_n(pl, q, z=0.55):
    a, b = pl.at(q - 0.003, z), pl.at(q + 0.003, z)
    n = Vector((b.y - a.y, -(b.x - a.x))).normalized()
    p = pl.at(q, z)
    return p, (n if n.dot(p - Vector((max(-2.7, min(0.2, p.x)), 0))) > 0 else -n)


def bumper(pl, prof, x0, base, dent, side=(0.4, 0.0, 0.2)):
    """Surface (q, v): v = Z on the visible face; beyond z_top / z_bot the skin turns inwards."""
    zt, zb_ = prof[-1][0], prof[0][0]

    def f(q, v):
        z, off = v, crom(max(zb_, min(zt, v)), [p[0] for p in prof], [p[1] for p in prof])
        off *= side[0] + (1 - side[0]) * sstep(side[1], side[2], (q - pl.x0) * pl.dirn)
        if v > zt:
            z, off = zt + 0.004 * (1 - math.exp(-(v - zt) / 0.01)), off - (v - zt)
        if v < zb_:
            z, off = zb_ - 0.004 * (1 - math.exp((v - zb_) / 0.01)), off - (zb_ - v)
        if (q < pl.x0) == (pl.dirn > 0):
            y = base(q) + off
            return Vector((q, y, z))
        p, n = plan_n(pl, q)
        p = p + n * (off + (base(pl.x0) - side_y(pl.x0, 0.55)) * max(0, 1 - abs(q - pl.x0) / 0.15))
        w = Vector((p.x, p.y, z))
        return w + Vector((dent(p.y, z) * -pl.dirn, 0, 0))
    return f


F_BLK = 0.4180                      # paint / black border of the front bumper


def box_dent(hw, z0, z1, depth, e=0.010):
    return lambda y, z: depth * sstep(-e, 0, hw - abs(y)) * sstep(z0 - e, z0, z) * (1 - sstep(z1, z1 + e, z))


F_PROF = ((0.300, -0.062), (0.318, -0.042), (0.340, -0.030), (0.375, -0.019), (0.410, -0.0105), (0.44, -0.0055), (0.475, -0.0005), (0.505, 0.0), (0.535, -0.0025),
          (0.565, -0.010), (0.588, -0.022), (0.603, -0.036), (0.611, -0.050))
fdent = box_dent(0.300, 0.0, 0.540, 0.007, 0.026)
BYF = lambda q: 0.832 - 0.028 * sstep(-0.05, 0.42, q)          # half width of the bumper sides
SF = bumper(BF, F_PROF, 0.30, BYF, fdent)
P = part("Bumper_front",
         note="plastic bumper: painted upper part (Z 0.42-0.61), black lower part that tucks in towards the bottom, with the cooling opening in the middle and "
              "two flat fields beside it; flattened seat for the number plate; blank plate in a holder; tow eye under the left side; nose X 0.83 (drawing). "
              "To take it off: screws in the wheel arches, bolts under the front edge and at the top behind the grille panel",
         faults="Paint chips on the left corner, cracked mountings and torn lower lip (low clearance).")
qe = BF.q_end
ab = arch_x
top = [(ab(0.608) + 0.003, 0.619)] + [(q, 0.619) for q in sample(lambda q: q, 0.30, 0.42, 2)] + [(q, 0.640) for q in sample(lambda q: q, 0.52, qe, 10)]
bot = [(q, 0.285) for q in sample(lambda q: q, qe, 0.40, 10)] + [(ab(0.30) + 0.012, 0.290)]
qo = lambda y: q_of_y(SF, BF.x0, qe, y, 0.38)
SF0 = bumper(BF, F_PROF, 0.30, BYF, lambda y, z: 0.0)
SFB = lambda q, v: SF0(q, v) - plan_n(BF, max(q, 0.301))[1].to_3d() * 0.006
OP_T, OP_B = 0.398, 0.350                                    # cooling opening
qd = [qo(y) for y in (0.278, 0.302)]
skin(P, [(ab(z) + 0.001, z) for z in (F_BLK, 0.46, 0.51, 0.55, 0.584, 0.604)] + top + [(q, F_BLK) for q in sample(lambda q: q, qe, 0.38, 12)], SF, "paint", hem_mat="gap_dark",
     lines=[[(q, F_BLK), (q, 0.562)] for q in qd] + [[(qd[1], z), (qe, z)] for z in (0.541, 0.554, 0.567)], both=True, hem=0.010, step=0.022, edge=0.012, sharp=38)
skin(P, [(ab(z) + 0.001, z) for z in (0.306, 0.36, F_BLK - 0.0015)] + [(q, F_BLK - 0.0015) for q in sample(lambda q: q, 0.38, qe, 12)]
     + [(qe, OP_T)] + [(qo(y), OP_T) for y in (0.12, 0.288)] + [(qo(y), OP_B) for y in (0.276, 0.12)] + [(qe, OP_B)] + bot, SFB, "bumper_black",
     both=True, hem=0.004, step=0.022, edge=0.014, sharp=38)
# cooling opening: dark back, two bars
loft(P, [[SF(qo(y), z) - Vector((0.055, 0, 0)) for z in (OP_B - 0.010, OP_T + 0.010)] for y in sample(lambda y: y, 0.31, 0.0, 8)], "rubber", both=True)
for z in (0.366, 0.382):
    loft(P, [[SF(qo(y), z) - Vector((e, 0, 0)) for e in (0.006, 0.030)] for y in sample(lambda y: y, 0.290, 0.0, 8)], "bumper_black", both=True, t=0.004)
for s in (1, -1):                       # sunk side fields with raised frames
    fld = [(qo(0.318), 0.352), (qo(0.485), 0.352), (qo(0.472), 0.408), (qo(0.318), 0.408)]
    ring(P, fld, SFB, "bumper_black", 0.0, 0.006, 0.0025, s < 0, 0.004, 0.02)
P.tube([(0.730, 0.515, 0.412), (0.780, 0.515, 0.412), (0.798, 0.515, 0.402), (0.798, 0.515, 0.378), (0.781, 0.515, 0.368), (0.758, 0.515, 0.376)], 0.0055, "steel", 6, 10)
# blank plate
px = SF(qe, 0.50).x + 0.005
P.box((px, 0, 0.503), (0.010, 0.530, 0.132), "plastic_black", 0.003)
P.box((px + 0.0055, 0, 0.512), (0.0016, 0.516, 0.106), "label_white", 0.0004)
for y in (0.225, -0.225):
    P.cyl((px + 0.006, y, 0.512), (px + 0.0085, y, 0.512), 0.005, "steel_dark", seg=12)
P.done()

# --- rear bumper -------------------------------------------------------------------
R_TOP = ((0.440, -0.024), (0.470, -0.0155), (0.500, -0.0075), (0.530, -0.002), (0.555, 0.0), (0.605, 0.0), (0.632, -0.002), (0.650, -0.007), (0.672, -0.017), (0.695, -0.034),
         (0.712, -0.052), (0.722, -0.070))
R_PROF = ((0.300, -0.050), (0.330, -0.030), (0.372, -0.017), (0.392, -0.012), (0.402, -0.004), (0.424, -0.002), (0.436, -0.010), (0.442, -0.022), (0.480, -0.0165), (0.55, -0.006), (0.70, -0.006))
rdent = box_dent(0.300, 0.500, 0.650, 0.015, 0.020)
P = part("Bumper_rear",
         note="plastic bumper: painted upper part (Z 0.47-0.72) with the number-plate recess (blank plate), black lower part with a protruding lip that is cut out "
              "above the exhaust; its lower edge rises from the wheel arch to the tail; joins the quarter panel at the front edge of the tail lamp; rearmost point X -3.34 (drawing)",
         faults="Cracked mountings; mud collects behind it and the rear panel rusts. A small dent in the paint above the plate.")
qe = BR.q_end
q_s = q_l - GAP
BYR = lambda q: side_y(q, 0.58) + 0.003
bz = lambda q: lin(-q, ((3.04, 0.466), (3.35, 0.4790)))      # black border
SR = bumper(BR, R_TOP, -2.90, BYR, rdent, (0.0, 0.14, 0.32))
SRB0 = bumper(BR, R_PROF, -2.90, BYR, lambda y, z: 0.0, (0.0, 0.14, 0.32))
SRB = lambda q, v: SRB0(q, v) - plan_n(BR, min(q, -2.901))[1].to_3d() * 0.005
qb = lambda y: q_of_y(SR, BR.x0, qe, y, 0.56)
top = [(q_s, 0.726)] + [(q, 0.742) for q in sample(lambda q: q, q_s - 0.03, qe, 16)]
zlow = lambda q: lin(-q, ((3.04, 0.366), (3.16, 0.386), (3.35, 0.392)))
low = [(q, zlow(q)) for q in sample(lambda q: q, qe, q_s, 18)]
bl = [(q, bz(q)) for q in sample(lambda q: q, qe, q_s, 22)]
ls = [[(qb(0.322), z), (qe, z)] for z in (0.482, 0.500, 0.648, 0.666)] + [[(qb(y), 0.482), (qb(y), 0.666)] for y in (0.300, 0.322)]
skin(P, top + bl + [(q_s, z) for z in (0.50, 0.60, 0.68)], SR, "paint", lines=ls, both=True, hem_mat="gap_dark", hem=0.010, step=0.022, edge=0.012, sharp=38)
skin(P, [(q, z - 0.0015) for q, z in reversed(bl)] + low, SRB, "bumper_black", both=True, hem=0.012, step=0.022, edge=0.012, sharp=38,
     lines=[[(q, z) for q in sample(lambda q: q, qe, -3.12, 16)] for z in (0.402, 0.424, 0.438)])
# recess in the lip above the exhaust tail pipe (left side)
P.box((SRB(qb(0.36), 0.412).x + 0.006, 0.352, 0.408), (0.034, 0.085, 0.040), "rubber", 0.008, (0, 0, -8))
tilt = 9.0
px = SR(qe, 0.575).x - 0.004
P.box((px, 0, 0.571), (0.010, 0.545, 0.138), "plastic_black", 0.003, (0, tilt, 0))
nx = Vector((-math.cos(math.radians(tilt)), 0, math.sin(math.radians(tilt))))
pc_ = Vector((px, 0, 0.571)) + nx * 0.0062 + Vector((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt)))) * 0.011
P.box(pc_, (0.0016, 0.516, 0.106), "label_white", 0.0004, (0, tilt, 0))
for y in (0.225, -0.225):
    P.cyl(pc_ + Vector((0, y, 0)), pc_ + Vector((0, y, 0)) + nx * 0.003, 0.005, "steel_dark", seg=12)
P.done()

P = part("Licence_plate_light", "Lighting", "number plate lamp in the upper edge of the recess above the plate, two bulbs under a clear lens",
         "Not lit: broken wire in the harness at the tailgate hinges or a corroded bulb holder.")
P.box((SR(qe, 0.60).x - 0.006, 0, 0.6530), (0.018, 0.110, 0.010), "plastic_black", 0.002)
P.box((SR(qe, 0.60).x - 0.007, 0, 0.6473), (0.012, 0.090, 0.002), "lens_flute")
P.done()

P = part("Tow_bar", note="retrofitted tow bar: cross tube behind the bumper, neck and 50 mm ball under a plastic cap, socket beside it on a plate; not on the "
         "factory drawing, so the ball stands behind the factory length of the car",
         faults="Surface rust on the neck; corroded pins of the socket are a frequent cause of odd lamp faults.")
P.box((-3.215, 0, 0.330), (0.050, 0.98, 0.050), "steel_dark", 0.004)
for y in (0.46, -0.46):
    P.box((-3.195, y, 0.345), (0.095, 0.008, 0.060), "steel_dark", 0.001)
P.box((-3.262, 0.0, 0.318), (0.052, 0.070, 0.055), "steel_dark", 0.003)
P.tube([(-3.265, 0.0, 0.300), (-3.320, -0.004, 0.283), (-3.372, -0.006, 0.283), (-3.405, -0.006, 0.306), (-3.410, -0.006, 0.352)], 0.0150, "alu_dirty", 8, 16)
P.lathe((-3.410, -0.006, 0.350), (0, 0, 1), [(0.013, 0), (0.030, 0.000), (0.032, 0.006), (0.030, 0.020), (0.029, 0.040), (0.022, 0.056), (0.010, 0.063), (0, 0.064)], "grey_cap")
P.box((-3.285, 0.105, 0.305), (0.006, 0.150, 0.060), "steel_dark", 0.001)
P.lathe((-3.288, 0.115, 0.303), (-1, 0, 0), [(0.030, 0), (0.030, 0.022), (0.034, 0.024), (0.034, 0.034), (0.026, 0.042), (0, 0.044)], "plastic_black")
P.done()

P = part("Rear_panel", source=EST, note="rear panel behind the bumper and under the tailgate opening, with the lock striker plate on its upper edge",
         faults="Rusts behind the bumper; water runs into the boot past the tailgate seal.")
loft(P, [[Vector((S(qr(y, 0.735), 0.735).x + d, y, z)) for d, z in ((0.040, 0.405), (0.026, 0.55), (0.034, 0.712), (0.094, 0.724), (0.096, 0.660))]
         for y in [0.755, 0.735, 0.69, 0.62, 0.5, 0.35, 0.2, 0.0001]], "paint_bay", both=True, t=0.002, matf=lambda p: "bumper_black" if p.z < 0.45 else None)
P.box((-3.215, 0, 0.730), (0.040, 0.060, 0.012), "steel_dark", 0.002)
P.done()

# =============================================================================
# TAILGATE
# =============================================================================
def lip_x(w):
    """X of the spoiler lip at the lateral fraction w."""
    return -3.303 + 0.085 * w ** 3


def tailgate_row(w, n_low=14):
    """Section of the tailgate at the lateral fraction w (0 centre .. 1 edge): bottom edge -> spoiler lip -> foot of the glass."""
    fade = 1 - w ** 7
    out = []
    for z in sample(lambda z: z, L_TOP + 0.004, 1.008, n_low):
        y = w * tg_edge(z)
        p = S(qr(y, z), z) if y > 1e-4 else S(TAIL.q_end, z)
        out.append(Vector((p.x + 0.006 * fade * sstep(0.93, 1.0, z), y, z)))
    base = out[-1]
    lip = Vector((lip_x(w), w * 0.5625, 1.1105 - 0.012 * w ** 3))
    g = rg(1.0, w * 0.985)
    e_ = 1 - math.sqrt(max(0.0, 1 - max(0.0, (w - 0.90) / 0.10) ** 2))
    lip += Vector((0.080, 0, -0.030)) * e_
    yw = w * 0.568
    uc = sstep(0.60, 1.0, w)                    # 1 = no undercut
    pts = [base,
           Vector((base.x * 0.88 + lip.x * 0.12, w * 0.576, 1.035)),
           Vector((base.x * 0.55 + lip.x * 0.45, yw, 1.057 - 0.002 * w)),
           lip + Vector((0.014, 0, -0.040 + 0.012 * w ** 2)),
           lip + Vector((0.003, 0, -0.031 + 0.010 * w ** 2)),
           lip + Vector((-0.001, 0, -0.012)),
           lip + Vector((0.001, 0, 0.000)),
           lip + Vector((0.009, 0, 0.0065)),
           lip + Vector((0.035, 0, 0.0085)),
           Vector(((lip.x + g.x) / 2 + 0.01, w * 0.5625, (1.1185 - 0.012 * w ** 3 + g.z + 0.005) / 2 - 0.024 * e_)),
           Vector((g.x - 0.004, w * 0.5625, g.z + 0.004 - 0.010 * e_)),
           Vector((g.x + 0.018, w * 0.560, g.z + 0.003))]
    for j, f in ((1, 0.30), (2, 0.55), (3, 0.78), (4, 0.88)):
        pts[j] = pts[j].lerp(base.lerp(pts[5], f), 0.85 * uc)
    kn = [0.0]
    for a, b in zip(pts, pts[1:]):
        kn.append(kn[-1] + max(1e-4, (b - a).length))
    pre = [-(pts[0] - out[-2]).length] + kn
    pv = [out[-2]] + pts
    ts = []
    for a, b in zip(kn, kn[1:]):
        ts += [a + (b - a) * j / 3 for j in (1, 2, 3)]
    return out + [crom(t, pre, pv) for t in ts]


P = part("Door_fifth",
         note="tailgate: panel above the lamps, moulded spoiler with the third brake light, painted ears beside the lower window corners, lower part "
              "behind the red garnish, inner trim; hinged at the roof edge (X -2.43), held by two gas struts, opens with the key in the garnish",
         faults="Broken wires in the harness at the hinges (plate light, rear window heater, rear wiper), weak gas struts, lock, rust under the glass "
                "seal and along the lower edge.")
ws_ = [math.sin(math.pi / 2 * i / 24) for i in range(25)]
rows = [tailgate_row(w) for w in ws_]
loft(P, rows, "paint", both=True, sharp=50)
loft(P, [[r[0], r[0] + Vector((0.014, 0, 0.0))] for r in rows], "paint", both=True)
loft(P, [[p, p + Vector((0.050, -0.003, -0.006))] for p in rows[-1]], "paint", both=True)
# lower part behind the garnish
loft(P, [[S(qr(y, z), z) + Vector((0.016, 0, 0)) for z in (L_BOT, 0.78, 0.83, L_TOP + 0.004)] for y in (0.495, 0.45, 0.35, 0.25, 0.12, 0.0001)], "paint_bay", both=True)
loft(P, [[S(qr(0.512), z) + Vector((d, 0, 0)) for d in (0.0, 0.055)] for z in (L_BOT, 0.80, L_TOP + 0.004)], "paint_bay", both=True)
loft(P, [[S(qr(y, L_BOT), L_BOT) + Vector((d, 0, 0)) for d in (0.0, 0.055)] for y in (0.512, 0.45, 0.35, 0.25, 0.12, 0.0001)], "paint_bay", both=True)
# ears: painted strips climbing beside the glass
rw = []
for u in sample(lambda u: u, 1.0, 0.62, 10):
    f = (1.0 - u) / 0.38
    wd = 0.060 * (1 - f) ** 0.9 + 0.012
    y1 = 1.0 + 0.006 / 0.57
    rw.append([rg(u, y1 - (wd / 0.57) * g, h) for g, h in ((0, -0.004), (0, 0.003), (0.12, 0.0055), (0.5, 0.0060), (0.88, 0.0040), (1, -0.003))])
loft(P, rw, "paint", both=True, sharp=50)
# inner trim and side frames of the glass
loft(P, [[Vector((r[2].x + 0.035, r[2].y * 0.94, 0.73)), Vector((r[12].x + 0.045, r[12].y * 0.94, 0.99)), Vector((-3.045, r[12].y * 0.93, 1.080))] for r in rows], "trim_dash", both=True)
loft(P, [[rg(u, v, -0.008), rg(u, v, -0.026), rg(u, v - 0.09, -0.026), rg(u, v - 0.09, -0.008)] for u in sample(lambda u: u, 0.0, 1.0, 10) for v in (0.985,)],
     "trim_dash", both=True)
loft(P, [[rg(0.004, v, -0.008), rg(0.004, v, -0.030), rg(0.075, v, -0.030), rg(0.075, v, -0.008)] for v in sample(lambda v: v, 0.98, 0.0, 10)], "trim_dash", both=True)
# badges
def tg_point(y, z):
    p = S(qr(abs(y), z), z)
    n = nrm(S, qr(abs(y), z), z)
    fade = 1 - (abs(y) / tg_edge(z)) ** 7
    p = Vector((p.x + 0.006 * fade * sstep(0.93, 1.0, z), y, z))
    return p, Vector((n.x, n.y * math.copysign(1, y), n.z))


# lettering as on the car: wide squared letters leaning forward, light faces on one dark outline
GLYPH = {"L": (((0, 1), (0, 0), (1, 0)),), "A": (((0, 0), (0, 1), (1, 1), (1, 0)), ((0, 0.42), (1, 0.42))), "D": (((0, 0), (0, 1), (0.8, 1), (1, 0.75), (1, 0.25), (0.8, 0), (0, 0)),),
         "1": (((0.22, 0.98), (0.55, 1), (0.55, 0)),), "2": (((0, 1), (1, 1), (1, 0.52), (0, 0.48), (0, 0), (1, 0)),), "5": (((1, 1), (0, 1), (0, 0.54), (1, 0.54), (1, 0), (0, 0)),),
         ".": (((0.35, 0), (0.6, 0)),), "i": (((0.3, 0), (0.3, 0.62)), ((0.3, 0.92), (0.3, 1.0)))}


def lettering(txt, y0, y1, z0, h):
    """Letters from Y y0 (left on the car) to y1, foot at z0, height h."""
    adv = {" ": 0.55, ".": 0.55, "i": 0.55, "1": 1.15}
    tot = sum(adv.get(ch, 1.32) for ch in txt)
    unit = (y0 - y1 - 0.25 * h) / tot
    at = 0.0
    for ch in txt:
        for stroke in GLYPH.get(ch, ()):
            pp = [(at + 0.10 + u, v) for u, v in stroke]
            for (ua, va), (ub, vb) in zip(pp, pp[1:]):
                A = Vector((ua * unit + 0.25 * h * va, va * h))
                B = Vector((ub * unit + 0.25 * h * vb, vb * h))
                d = (B - A).normalized()
                nn = Vector((-d.y, d.x))
                for w, lift, mat, tt in ((0.0044, 0.0012, "plastic_black", 0.0010), (0.0022, 0.0024, "badge", 0.0012)):
                    a_, b_ = A - d * w, B + d * w
                    quad = []
                    for c_ in (a_, b_):
                        rr = []
                        for sg in (-1, 1):
                            t_ = c_ + nn * w * sg
                            q, m = tg_point(y0 - t_.x, z0 + t_.y)
                            rr.append(q + m * lift)
                        quad.append(rr)
                    loft(P, quad, mat, t=tt)
        at += adv.get(ch, 1.32)


lettering("LADA 112", 0.526, 0.254, 0.9445, 0.0205)
lettering("1.5 Li", -0.400, -0.538, 0.9445, 0.0205)
P.done()

P = part("Light_brake_third", "Lighting", note="third brake light in the middle of the spoiler lip, red lens in a black housing",
         faults="Dead LEDs or bulbs; the wires go through the tailgate hinge harness.")
rows = []
for y in sample(lambda y: y, -0.104, 0.104, 16):
    x = lip_x(abs(y) / 0.5625) + 0.001
    rows.append([Vector((x + e, y, 1.085 + dz)) for e, dz in ((0.026, -0.0125), (0.0045, -0.0115), (-0.0025, 0.0), (-0.0035, 0.010), (0.020, 0.0115))])
loft(P, rows, "lens_dark_red", sharp=40)
for y in (-0.1055, 0.1055):
    P.box((-3.292, y, 1.085), (0.020, 0.004, 0.026), "plastic_black", 0.0015)
P.done()

# =============================================================================
# ROOF
# =============================================================================
P = part("Roof", note="roof skin, crowned both ways, highest point Z 1.435 at X -1.75; black trims in the channels along both sides; small black washer "
         "jet of the rear window at the rear edge; light headlining under it",
         faults="Rust under the channel trims; a leak here shows as water on the headlining.")


def roof_pt(u, v, d=0.0):
    y = ROOF_Y * v
    xf_ = ws(1.0, 1.0 * abs(v)).x - 0.007
    xr_ = rg(0.0, abs(v)).x + 0.006
    x = xf_ + (xr_ - xf_) * u
    return Vector((x, y, roof_z(x, y) - d))


vv = [math.sin(math.pi / 2 * i / 16) for i in range(17)]
us = sample(lambda u: u, 0, 1, 40)
loft(P, [[roof_pt(u, v) for v in vv] for u in us], "paint", both=True)
loft(P, [[roof_pt(u, 1), roof_pt(u, 1, 0.014)] for u in us], "paint", both=True)
for u in (0, 1):
    loft(P, [[roof_pt(u, v), roof_pt(u, v, 0.014)] for v in vv], "paint", both=True)
loft(P, [[roof_pt(u, v * 0.985, 0.011) for v in vv] for u in us], "trim_light", both=True)
loft(P, [[Vector((p.x, ROOF_Y + a, p.z + h)) for a, h in ((-0.001, -0.004), (0.0005, 0.0012), (0.0035, 0.002), (0.0065, 0.0010), (0.008, -0.004))]
         for p in (roof_pt(u, 1) for u in us)], "rubber", both=True)
P.lathe((-2.386, 0.0, roof_z(-2.386) - 0.001), (-0.15, 0, 1), [(0.011, 0), (0.011, 0.003), (0.006, 0.006), (0.0055, 0.016), (0.003, 0.018), (0, 0.018)], "rubber")
P.done()

# =============================================================================
# COWL
# =============================================================================
P = part("Grille_scuttle", note="black plastic cowl between the bonnet and the windscreen with a row of air slots along its front edge; under it the water channel, "
         "wiper motor and the cabin air intake. To take it off: wiper arms first, then the screws along the edge.",
         faults="Blocked drains under the grille: water runs into the heater and onto the passenger-side carpet. Cracked clips.")


def bon_z(x, y):
    """Height of the bonnet's rear edge at half-width y."""
    row = bonnet_last
    for a, b in zip(row, row[1:]):
        if b.y <= y <= a.y and a.y - b.y > 1e-9:
            return a.z + (b.z - a.z) * (a.y - y) / (a.y - b.y)
    return row[-1].z


rows = []
for y in [0.712 * math.sin(math.pi / 2 * i / 30) for i in range(31)]:
    xe = bonnet_rear_x(y) - 0.006
    v = min(0.995, y / 0.695)
    g = ws(0.092 - 0.045 * v ** 4, v, 0.004)
    ze = bon_z(xe, y) - 0.004
    a = Vector((xe, y, ze))
    rows.append([a + Vector((0.002, 0, -0.022)), a, a.lerp(g, 0.33) + Vector((0, 0, 0.004)), a.lerp(g, 0.70) + Vector((0, 0, 0.004)), g + Vector((0.004, 0, 0.0025)), g + Vector((-0.004, 0, -0.004))])
loft(P, rows, "plastic_black", both=True, sharp=50)
cowl_v = lambda y: min(range(31), key=lambda j: abs(rows[j][1].y - abs(y)))
for i in range(-15, 16):                            # flat ribs with dark slots between them
    for y, w, h, mat in ((i * 0.031, 0.0045, 0.0030, "bumper_black"), (i * 0.031 + 0.0155, 0.0190, 0.0008, "rubber")):
        a, b = rows[cowl_v(y)][1], rows[cowl_v(y)][2]
        pts = [a.lerp(b, t) + Vector((0, 0, h)) for t in ((0.15, 0.80) if w < 0.01 else (0.22, 0.72))]
        loft(P, [[Vector((p.x, y + e, p.z - dz)) for e, dz in ((-w / 2, 0.004), (-w / 2, 0), (w / 2, 0), (w / 2, 0.004))] for p in pts], mat)
P.done()
P = part("Brace_scuttle", source=EST, note="upper bulkhead / water channel from the top of the engine bay wall forward under the cowl grille",
         faults="Blocked water-channel drain: water runs into the heater and onto the passenger-side carpet.")
P.sheet(lambda u, v: Vector((-0.560 + 0.345 * u - (0.215 * abs(2 * v - 1) ** 2.2) * u * 0.9, (2 * v - 1) * 0.70, 0.900 + 0.055 * u)), 6, 24, "paint_bay", 0.002)
P.done()

for nm, y0, yb0, yb1 in (("L", 0.460, 0.550, 0.010), ("R", -0.120, -0.010, -0.560)):
    P = part(f"Wiper_front_{nm}", note="front wiper parked on the foot of the windscreen; arm on a splined spindle in the cowl",
             faults="Seized linkage in the water channel, hardened blade rubber.")
    def wsp(y, u, h):
        return ws(u, y / (0.708 - 0.163 * u), h)
    hub = wsp(y0, 0.075, 0.012)
    P.cyl(hub - Vector((0, 0, 0.02)), hub + Vector((0.004, 0, 0.012)), 0.012, "plastic_black", r2=0.009)
    ym = (yb0 + yb1) / 2
    P.tube([hub + Vector((0.004, 0, 0.012)), wsp(y0 - 0.12, 0.105, 0.030), wsp(y0 - 0.26, 0.135, 0.030), wsp(ym - 0.02, 0.150, 0.026)],
           lambda t: 0.0075 - 0.0035 * t, "plastic_black", 8, 8)
    P.tube([wsp(yb0, 0.118, 0.016), wsp(ym, 0.138, 0.024), wsp(yb1, 0.165, 0.016)], 0.0038, "plastic_black", 10, 6)
    P.tube([wsp(y, 0.118 + 0.047 * f, 0.007) for f, y in ((f, yb0 + (yb1 - yb0) * f) for f in sample(lambda f: f, 0, 1, 10))], 0.0035, "rubber", 2, 6)
    P.done()
P = part("Wiper_rear", note="rear wiper: motor in the tailgate, spindle through the glass, blade parked on the foot of the window",
         faults="Seized spindle, broken wires in the tailgate harness.")
P.cyl(rg(0.90, 0.56, -0.004), rg(0.90, 0.56, 0.022), 0.015, "plastic_black", r2=0.012)
P.tube([rg(0.90, 0.58, 0.018), rg(0.885, 0.42, 0.026), rg(0.855, 0.10, 0.028), rg(0.862, -0.28, 0.026)], lambda t: 0.0095 - 0.005 * t, "plastic_black", 8, 8)
P.tube([rg(0.905, 0.10, 0.013), rg(0.885, -0.30, 0.022), rg(0.930, -0.80, 0.013)], 0.0042, "plastic_black", 10, 6)
P.tube([rg(0.905 + 0.025 * f, 0.10 - 0.90 * f, 0.006) for f in sample(lambda f: f, 0, 1, 10)], 0.0035, "rubber", 2, 6)
P.done()

# =============================================================================
# GLASS
# =============================================================================
P = part("Glass_windscreen", "Glass", "bonded windscreen 1428 x 862, curved, tinted, black printed border; foot under the cowl grille",
         "A crack from a stone chip spreads; leaking bonding = water on the carpet and rust in the screen frame.")
us, vs_ = [0, 0.05, 0.115] + sample(lambda u: u, 0.17, 0.955, 14) + [0.98, 1.0], [-1, -0.985, -0.963] + sample(lambda v: v, -0.90, 0.90, 26) + [0.963, 0.985, 1]


def framed(P, f, us, vs_, t, border):
    for tst, mat in ((True, "frit"), (False, "glass_tint")):
        bm = bmesh.new()
        g = [[bm.verts.new(f(u, v)) for v in vs_] for u in us]
        for i in range(len(us) - 1):
            for j in range(len(vs_) - 1):
                um, vm = (us[i] + us[i + 1]) / 2, (vs_[j] + vs_[j + 1]) / 2
                if border(um, vm) == tst:
                    bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        for v in [v for v in bm.verts if not v.link_faces]:
            bm.verts.remove(v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if sum(fc.normal.z for fc in bm.faces) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        _merge(P, bm, mat, 40)
    return P


framed(P, ws, us, vs_, 0.005, lambda u, v: u < 0.115 or u > 0.955 or abs(v) > 0.963)
P.done()
P = part("Glass_rear", "Glass", "heated rear window bonded to the tailgate, tinted, wide black printed border; thin heating lines",
         "Heating does not work (broken line or wire at the tailgate hinge).")
us = [0, 0.03, 0.05] + sample(lambda u: u, 0.12, 0.93, 12) + [0.965, 1.0]
vs_ = [-1, -0.96, -0.925] + sample(lambda v: v, -0.86, 0.86, 24) + [0.925, 0.96, 1]
framed(P, rg, us, vs_, 0.005, lambda u, v: u < 0.05 or u > 0.965 or abs(v) > 0.925)
for i in range(11):
    u = 0.16 + 0.066 * i
    loft(P, [[rg(u, v, -0.001), rg(u + 0.0022, v, -0.001)] for v in sample(lambda v: v, -0.92, 0.92, 16)], "lead_blue")
P.done()
for s, sd in SIDES:
    for nm, w, note, fl in ((f"Glass_door_front_{sd}", win_front(), "front door drop glass", "Glass drags or drops - stretched cable / winder guides."),
                            (f"Glass_door_rear_{sd}", win_rear(), "rear door drop glass", "Glass drags or drops - stretched cable / winder guides."),
                            (f"Glass_side_rear_{sd}", WIN_Q, "fixed bonded quarter window behind the rear door", "")):
        P = part(nm, "Glass", note + ", tinted, follows the body side", fl)
        d = -0.0005 if "side" in nm else -0.007
        skin(P, [tuple(p) for p in inset(dense(w, 0.03), 0.002)], lifted(S, d), "glass_tint", t=0.0035, hem=0, step=0.06, edge=0.03, mirror=s < 0)
        P.done()

# =============================================================================
# LIGHTING
# =============================================================================
for s, sd in SIDES:
    mir = s < 0
    def qlamp(y, z):
        return qg(y, z)

    def SL(q, z):
        """Surface of the lamp glasses: behind the painted panel at the inner end, flush at the outer end."""
        p = S(q, z)
        return p - Vector((lin(p.y, ((0.31, 0.015), (0.61, 0.004), (0.72, 0.002))), 0, 0))

    def lamp_outline(y0, y1, z0, z1, lean0=0.0, lean1=0.0):
        """Rectangle in y, z on the lamp plane; lean = extra y at the top."""
        a = [(qlamp(y, z0), z0) for y in sample(lambda y: y, y0, y1, 8)]
        b = [(qlamp(y1 + lean1 * f, z0 + (z1 - z0) * f), z0 + (z1 - z0) * f) for f in (0.33, 0.66)]
        d = [(qlamp(y, z1), z1) for y in sample(lambda y: y, y1 + lean1, y0 + lean0, 8)]
        e = [(qlamp(y0 + lean0 * f, z0 + (z1 - z0) * f), z0 + (z1 - z0) * f) for f in (0.66, 0.33)]
        return a + b + d + e
    P = part(f"Headlamp_{sd}", "Lighting",
             "headlamp unit: flat glass lens with two fields - the inner one main beam, the outer one dipped beam (H4/H1 bulbs) - over two "
             "reflector bowls in a chrome housing, black bezel; bulbs are changed from the engine bay under the round cap at the back",
             "Yellowed or misted lens, blown bulb, corroded connector; beam too low - see the levelling adjuster.")
    y0, y1 = 0.313, 0.608
    ol = lamp_outline(y0, y1, LZ0, LZ1)
    ZL = (LZ0 + LZ1) / 2
    skin(P, ol, SL, "lens_clear", mirror=mir, hem=0.0, t=0.003, step=0.03)
    ring(P, ol, SL, "frit", -0.001, 0.0022, 0.0006, mir, 0.020)
    ring(P, ol, SL, "lens_flute", 0.0022, 0.0075, 0.0004, mir, 0.020)
    ribbon(P, [(qlamp(0.442, LZ0), LZ0 + 0.004), (qlamp(0.439, LZ1), LZ1 - 0.004)], SL, "reflector", 0.004, 0.0035, mirror=mir)
    # reflector housing with two bowls
    back = lambda y, z: SL(qlamp(y, z), z) - Vector((0.012, 0, 0))
    bow = ((0.378, 0.062, 0.050), (0.525, 0.078, 0.052))

    def refl(u, v):
        y, z = 0.317 + 0.287 * u, LZ0 + 0.004 + (LZ1 - LZ0 - 0.008) * v
        p = SL(qlamp(y, z), z)
        d = 0.018
        for cy, ry, rz in bow:
            rr = math.hypot((y - cy) / ry, (z - ZL) / rz)
            if rr < 1:
                d = max(d, 0.018 + 0.042 * (1 - rr * rr))
        return Vector((p.x - d, p.y, z))
    loft(P, [[refl(i / 40, j / 20) for j in range(21)] for i in range(41)], "reflector", mir, sharp=70)
    loft(P, [[SL(*p) - Vector((e, 0, 0)) for e in (0.004, 0.020)] for p in dense(ol, 0.02) + [Vector(ol[0])]], "frit", mir)
    for cy, _, _ in bow:
        px = SL(qlamp(cy, ZL), ZL).x
        P.cyl((px - 0.058, s * cy, ZL), (px - 0.028, s * cy, ZL), 0.0075, "lens_clear", seg=14)
        P.lathe((px - 0.040, s * cy, ZL), (1, 0, 0), [(0.013, -0.012), (0.014, 0), (0.0125, 0.008), (0.004, 0.012), (0, 0.012)], "reflector", 20)
    # vertical flutes: over the outer field dense, over the inner one sparse
    for ya, yb, n in ((0.450, 0.600, 30), (0.322, 0.430, 9)):
        for i in range(n):
            y = ya + (yb - ya) * (i + 0.5) / n
            w = (yb - ya) / n * 0.24
            loft(P, [[SL(qlamp(y + a, z), z) - Vector((0.0045, 0, 0)) for a in (-w, w)] for z in sample(lambda z: z, LZ0 + 0.008, LZ1 - 0.008, 4)], "lens_flute", mir)
    # housing behind
    loft(P, [[SL(qlamp(y, ZL), ZL) + Vector((-d, 0, z - ZL)) for d, z in ((0.016, LZ0 + 0.002), (0.030, 0.654), (0.092, 0.660), (0.096, 0.700), (0.094, 0.738), (0.060, 0.744),
                                                                         (0.046, LZ1 - 0.002))] for y in sample(lambda y: y, 0.322, 0.600, 12)], "plastic_black", mir)
    x = SL(qlamp(0.520, ZL), ZL).x - 0.004
    P.lathe((x - 0.092, s * 0.520, 0.704), (-1, 0, 0), [(0.036, 0), (0.036, 0.008), (0.032, 0.011), (0, 0.011)], "rubber")
    P.done()

    P = part(f"Leveller_tilt_{sd}", "Lighting", "headlamp levelling actuator on the back of the lamp housing, beside the round cap: turning the body adjusts the beam by hand, "
             "the switch on the dashboard moves the spindle", "Leaking or stuck actuator: the beam stays low or cannot be adjusted.")
    x = SL(qlamp(0.400, ZL), ZL).x - 0.095
    P.lathe((x + 0.004, s * 0.400, 0.688), (-1, 0, 0), [(0.008, 0), (0.008, 0.008), (0.017, 0.009), (0.017, 0.026), (0.013, 0.029), (0.013, 0.036), (0, 0.036)], "plastic_black", 24)
    P.box((x - 0.016, s * 0.400, 0.667), (0.014, 0.018, 0.014), "plastic_grey" if "plastic_grey" in bpy.data.materials else "plastic_black", 0.002)
    P.done()

    P = part(f"Indicator_front_{sd}", "Lighting", "front indicator with clear fluted lens at the outer end of the headlamp, wraps round the corner to the "
             "wing; orange bulb; held by a spring clip reached from the engine bay",
             "Blown bulb or corroded holder - fast flashing of the indicator.")
    ql = [(qlamp(y, z), z) for y, z in ((0.619, LZ0), (0.65, LZ0), (0.68, LZ0), (0.71, 0.6515), (0.728, 0.6545))]
    ol = ql + [(qf(0.7365, 0.659), 0.659), (qf(0.734, 0.70), 0.70), (qf(0.722, 0.755), 0.7555)]
    ol += [(qlamp(y, z), z) for y, z in ((0.70, 0.7535), (0.67, 0.7505), (0.64, 0.748), (0.6205, 0.7465))]
    skin(P, ol, SL, "lens_clear", mirror=mir, hem=0.0, t=0.003, step=0.02)
    ring(P, ol, SL, "frit", -0.0005, 0.004, 0.0006, mir, 0.012)
    qa, qz = qlamp(0.626, 0.70), qf(0.731, 0.70)
    loft(P, [[SL(qa + (qz - qa) * f, z) - nrm(S, qa + (qz - qa) * f, z) * (0.010 + 0.030 * math.sin(math.pi * f) * math.sin(math.pi * (z - 0.648) / 0.104))
              for z in sample(lambda z: z, LZ0 + 0.006, 0.746, 10)] for f in sample(lambda f: f, 0, 1, 14)], "reflector", mir, sharp=70)
    for i in range(11):
        z = LZ0 + 0.010 + 0.0082 * i
        ribbon(P, [(qa + (qz - qa) * f, z) for f in (0.04, 0.5, 0.96)], SL, "lens_flute", 0.0042, 0.0026, mirror=mir)
    p = SL((qa + qz) / 2, 0.700) - nrm(S, (qa + qz) / 2, 0.700) * 0.022
    P.ball((p.x, s * p.y, p.z), 0.009, "lamp_orange")
    P.done()

    P = part(f"Side_repeater_indicator_{sd}", "Lighting", "side repeater on the wing: clear lens in a chrome frame, orange bulb",
             "Water in the lens, corroded holder.")
    o = rrect(-0.354, 0.739, 0.078, 0.033, 0.006)
    ring(P, o, S, "chrome", 0.0, 0.004, 0.004, mir, 0.005, 0.006)
    skin(P, [tuple(p) for p in inset(o, 0.0035)], lifted(S, 0.0035), "lens_amber", hem=0.003, t=0.001, step=0.01, edge=0.008, mirror=mir)
    ribbon(P, [(-0.345, 0.739), (-0.363, 0.739)], S, "lamp_orange", -0.0015, 0.006, mirror=mir)
    P.done()

    # tail lamp on the body: smoked upper half, red lower half with a clear-cut inner square
    P = part(f"Light_rear_{sd}", "Lighting", "outer tail lamp on the body corner: smoked upper half (indicator), red lower half (tail and brake light, inner square "
             "= reflector); two nuts from inside the boot; the inner lamps are on the tailgate",
             "Water gets into the light unit and the boot (seal), burnt contacts on the bulb-holder board.")
    qi, qo_ = qr(0.5245), q_l - 0.0035
    Lf = lifted(S, 0.004)
    zm = L_MID
    ribs = []
    for z0, z1, mat in ((L_BOT, zm, "lens_red"), (zm, L_TOP, "lens_smoke")):
        skin(P, [(q, z0) for q in sample(lambda q: q, qo_, qi, 20)] + [(q, z1) for q in sample(lambda q: q, qi, qo_, 20)], Lf, mat, mirror=mir, hem=0.012, step=0.02, sharp=40)
    qs = qr(0.590)
    ribbon(P, [(qs, L_BOT + 0.0035), (qs, zm - 0.002)], Lf, "lens_dark_red", -0.0006, 0.0012, mirror=mir)
    ribbon(P, [(q, zm) for q in sample(lambda q: q, qo_ - 0.001, qi + 0.001, 20)], Lf, "frit", -0.0006, 0.0010, mirror=mir)
    for i in range(9):
        z = zm + 0.007 + 0.0085 * i
        ribbon(P, [(q, z) for q in sample(lambda q: q, qr(0.70), qi + 0.006, 8)], Lf, "frit", -0.0006, 0.0011, mirror=mir)
    ring(P, [(qo_, L_BOT)] + [(q, L_BOT) for q in sample(lambda q: q, qo_ - 0.02, qi, 14)] + [(q, L_TOP) for q in sample(lambda q: q, qi, qo_, 14)], Lf, "frit", -0.0008, 0.0022, 0.0012, mir, 0.012)
    P.box((-3.070, s * 0.632, 0.808), (0.09, 0.12, 0.12), "plastic_black", 0.010, (0, 0, s * -33))
    P.done()

    P = part(f"Light_rear_inner_{sd}", "Lighting", "inner lamp on the tailgate: smoked ribbed lens, the outer half reversing light, the inner half red fog light",
             "No light: broken wires in the tailgate hinge harness.")
    qa, qm, qz = qr(0.5115), qr(0.412), qr(0.3265)
    for a, b, mat in ((qa, qm, "lens_smoke"), (qm, qz, "lens_dark_red")):
        skin(P, [(a, L_BOT), (b, L_BOT), (b, L_TOP), (a, L_TOP)], Lf, mat, mirror=mir, hem=0.014, step=0.03)
    q = qa + (qm - qa) * 0.52
    ribbon(P, [(q, L_BOT + 0.010), (q, L_TOP - 0.010)], Lf, "lens_grey", -0.0007, abs(qm - qa) * 0.40, mirror=mir)
    for i in range(10):
        z = L_BOT + 0.007 + 0.0150 * i
        ribbon(P, [(q, z) for q in sample(lambda q: q, qa - 0.002, qz + 0.002, 8)], Lf, "frit", -0.0012, 0.0011, mirror=mir)
    ring(P, [(q, L_BOT) for q in sample(lambda q: q, qa, qz, 6)] + [(q, L_TOP) for q in sample(lambda q: q, qz, qa, 6)], Lf, "frit", -0.0008, 0.0028, 0.0014, mir, 0.010)
    P.done()

P = part("Garnish_tailgate", "Lighting", "red reflective garnish between the inner lamps on the tailgate, with the tailgate lock barrel on its right side; no bulbs behind it",
         "Loose clips rattle; water behind it starts rust on the tailgate.")
Lf = lifted(S, 0.005)
qz = qr(0.3235)
TQ = TAIL.q_end
skin(P, [(q, L_BOT) for q in sample(lambda q: q, qz, TQ, 10)] + [(q, L_TOP) for q in sample(lambda q: q, TQ, qz, 10)], Lf, "lens_red", both=True, hem=0.014, step=0.03,
     matf=lambda p: "lens_dark_red")
p = Lf(qr(0.262), 0.803)
P.lathe((p.x, -p.y, p.z), (-1, 0, 0), [(0.0115, -0.002), (0.0115, 0.002), (0.0095, 0.0035), (0, 0.0035)], "steel")
P.box((p.x - 0.0036, -p.y, p.z), (0.001, 0.0016, 0.009), "rubber")
P.done()
P = part("Seal_tailgate", note="tailgate seal and black backing behind the shut lines of the tailgate and lamps", faults="Flattened seal: exhaust smell and water in the boot.")
for s in (1, -1):
    ribbon(P, [(qr(tg_edge(z), z), z) for z in sample(lambda z: z, L_TOP, Z_TG, 8)], S, "rubber", 0.018, 0.018, mirror=s < 0)
    ribbon(P, [(qr(0.518), L_BOT - 0.005), (qr(0.518), L_TOP + 0.004)], S, "rubber", 0.020, 0.020, mirror=s < 0)
    ribbon(P, [(q, L_TOP + 0.002) for q in sample(lambda q: q, q_l - 0.002, qr(0.518), 14)], S, "rubber", 0.017, 0.014, mirror=s < 0)
    ribbon(P, [(q, L_BOT - 0.006) for q in sample(lambda q: q, q_l - 0.002, TQ, 26)], S, "rubber", 0.022, 0.016, mirror=s < 0)
    ribbon(P, [(q_l - 0.002, L_BOT - 0.008), (q_l - 0.002, L_TOP + 0.004)], S, "rubber", 0.016, 0.014, mirror=s < 0)
loft(P, [[rg(u, 1.0, -0.010) + Vector((0, a, 0)) for a in (-0.012, 0.012 - 0.010 * u)] for u in sample(lambda u: u, 0, 1, 12)], "rubber", both=True)
loft(P, [[rg(0, v, -0.012) + Vector((a, 0, 0)) for a in (-0.012, 0.016)] for v in sample(lambda v: v, 1, 0, 10)], "rubber", both=True)
P.done()

# =============================================================================
# FLOOR, TUNNEL, BULKHEAD, SIDE MEMBERS (pressed sheet; positions agreed with the chassis, exhaust, tank and carpet)
# =============================================================================
def bead(t, w):
    """Cross section of a pressed bead: 1 in the middle, 0 at |t| >= w."""
    return 1 - sstep(0.35 * w, w, abs(t))


def win(x, a, b, e=0.03):
    return sstep(a - e, a, x) * (1 - sstep(b, b + e, x))


def disc(cx, cy, r, n=28):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


Z_FL = 0.2425
Z_RF = 0.4415


def floor_z(x, y):
    a = abs(y)
    b = max(bead(a - yb, 0.026) for yb in (0.255, 0.345, 0.435, 0.565, 0.645))
    b *= max(win(x, -0.90, -0.60), win(x, -1.40, -1.07), win(x, -1.69, -1.54))
    return Z_FL + 0.0085 * b + 0.058 * sstep(0.684, 0.706, a)


P = part("Floor_front", note="front floor from the bulkhead (X -0.41) to the step under the rear seat (X -1.74): pressed sheet with lengthwise beads, two seat cross members "
         "between tunnel and sill, rubber drain plugs, edges turned up and welded to the sills, sealer along the seams underneath", source=EST,
         faults="Rust under the carpet (water comes in through the doors, the windscreen or the heater) and along the seam with the sill; wet carpet = look for the leak, "
                "push a screwdriver into the seam from below.")
FLF = lambda x, y: Vector((x, y, floor_z(x, y)))
for s, sd in SIDES:
    skin(P, [(-0.412, 0.172), (-0.412, 0.708), (-1.740, 0.708), (-1.740, 0.172)], FLF, "paint_bay", holes=[disc(-0.735, 0.600, 0.017, 16), disc(-1.610, 0.600, 0.017, 16)],
         mirror=s < 0, hem=0.0, hole_hem=0.0, step=0.017, edge=0.017, t=0.0014)
    for x in (-0.735, -1.610):
        P.lathe((x, s * 0.600, Z_FL - 0.004), (0, 0, 1), [(0.015, 0), (0.015, 0.003), (0.021, 0.0045), (0.021, 0.0065), (0.012, 0.0075), (0, 0.0075)], "rubber", 18)
    for x in (-1.010, -1.455):                      # seat cross members
        k_ = [(-0.034, 0.0010), (-0.024, 0.0010), (-0.020, 0.0170), (0.020, 0.0170), (0.024, 0.0010), (0.034, 0.0010)]
        loft(P, [[Vector((x + a, s * y, Z_FL + h)) for a, h in k_] for y in sample(lambda y: y, 0.176, 0.690, 4)], "paint_bay", t=0.0014)
    for pp in ([(-0.42, 0.186, Z_FL - 0.0035), (-1.73, 0.186, Z_FL - 0.0035)], [(-0.42, 0.690, Z_FL - 0.001), (-1.73, 0.690, Z_FL - 0.001)]):
        P.tube([(x, s * y, z) for x, y, z in pp], 0.0032, "grey_cap", 2, 6)
P.done()

P = part("Tunnel", note="centre tunnel, open at the bottom: inside Y +-0.155, roof Z 0.38-0.395; under it run the catalyst, the exhaust, the gear rod and the handbrake rod; opening for "
         "the gear lever X -1.005 .. -0.835 and slot for the handbrake rod X -1.63 .. -1.46; cross beads, welded flanges on the floor", source=EST,
         faults="Rust and burnt paint above the catalyst and near the exhaust hangers; a loose heat shield rattles.")
TUN = ((0.0, 0.0, 0.3960), (0.110, 0.110, 0.3955), (0.150, 0.146, 0.3830), (0.190, 0.1655, 0.3480), (0.296, 0.1715, 0.2440), (0.312, 0.187, 0.2440))


def tun(x, v):
    a = abs(v)
    y, z = crom(a, [t[0] for t in TUN], [t[1] for t in TUN]), crom(a, [t[0] for t in TUN], [t[2] for t in TUN])
    b = max(bead(x - xb, 0.022) for xb in (-0.52, -0.64, -0.76, -1.09, -1.20, -1.31, -1.69)) * (1 - sstep(0.19, 0.25, a))
    n = Vector((0, sstep(0.11, 0.19, a), 1 - sstep(0.12, 0.19, a))).normalized()
    p = Vector((x, y, z)) + n * 0.0045 * b
    return Vector((p.x, math.copysign(p.y, v), p.z))


skin(P, [(-0.414, -0.312), (-0.414, 0.312), (-1.740, 0.312), (-1.740, -0.312)], tun, "paint_bay", holes=[rrect(-0.920, 0, 0.170, 0.100, 0.02), rrect(-1.545, -0.020, 0.170, 0.090, 0.02)],
     hem=0.0, hole_hem=0.004, step=0.018, edge=0.018, t=0.0014)
P.done()

W_X = lambda z: -0.413 - (z - 0.24) / 0.657 * 0.157      # plane of the bulkhead
W_HOLES = ((0.325, 0.636, 0.040, "steering intermediate shaft"), (0.264, 0.735, 0.021, "push rod of the brake pedal"), (0.455, 0.738, 0.013, "clutch cable"),
           (0.665, 0.747, 0.023, "main wiring harness"), (0.072, 0.597, 0.017, "heater hose"), (0.142, 0.597, 0.017, "heater hose"))
P = part("Wall_engine_bay", note="bulkhead between the engine bay and the cabin, leaning back from X -0.41 (bottom) to -0.57 (top), one pressing with beads, notch for the tunnel; openings with rubber "
         "grommets: " + ", ".join(f"{n} (Y {y:.2f}, Z {z:.2f})" for y, z, r, n in W_HOLES), source=EST,
         faults="Leaking grommets (wiring harness, clutch cable, heater hoses): water and engine noise in the cabin; rust under the water channel.")


def wall(y, z):
    a = abs(y)
    b = max(bead(z - zb, 0.022) * win(a, 0.0, 0.62) for zb in (0.47, 0.825))
    b = max(b, max(bead(a - yb, 0.022) * win(z, 0.30, 0.42) for yb in (0.27, 0.40, 0.53, 0.65)))
    return Vector((W_X(z) + 0.006 * b, y, z))


skin(P, [(0.702, 0.2395), (0.702, 0.897), (-0.702, 0.897), (-0.702, 0.2395), (-0.174, 0.2395), (-0.170, 0.348), (-0.150, 0.384), (-0.112, 0.398), (0.112, 0.398), (0.150, 0.384),
         (0.170, 0.348), (0.174, 0.2395)], wall, "paint_bay", holes=[disc(y, z, r, 24) for y, z, r, _ in W_HOLES], hem=0.0, hole_hem=0.004, step=0.020, edge=0.016, t=0.0016)
W_N = Vector((0.657, 0, 0.157)).normalized()
for y, z, r, n in W_HOLES[1:]:
    P.lathe(Vector((W_X(z), y, z)) - W_N * 0.006, W_N, [(r * 0.62, -0.004), (r + 0.005, 0), (r + 0.005, 0.003), (r - 0.001, 0.0045), (r - 0.001, 0.0075), (r + 0.004, 0.009), (r + 0.003, 0.012),
                                                       (r * 0.62, 0.018)], "rubber", 24, True)
P.done()
P = part("Grommet_steering", source=EST, note="rubber boot of the steering shaft in the bulkhead: flange with three nuts, bellows round the shaft", faults="Torn or fallen-out boot: engine noise and "
         "water by the pedals.")
gc = Vector((W_X(0.636), 0.325, 0.636))
P.lathe(gc - W_N * 0.004, W_N, [(0.024, -0.004), (0.050, 0), (0.050, 0.004), (0.040, 0.006), (0.036, 0.014), (0.041, 0.019), (0.032, 0.025), (0.036, 0.030), (0.0235, 0.036), (0.021, 0.034)],
        "rubber", 32, True)
P.done()

for s, sd in SIDES:
    P = part(f"Side_member_front_{sd}", source=EST, note="front longitudinal member: closed box section Y 0.45-0.55 along the edge of the engine bay, waisted beside the wheel so that the tyre clears it at full steering lock, arched over the inner drive shaft joint (on the right pushed outwards past the crank pulley), then runs under the front "
             "floor to X -0.88 as a hat section; welding flange on top, drain and access holes in the sides, tow bracket plate at the front",
             faults="Rust from inside behind the front wheel and where it dives under the floor; creases mean an old front impact; cracks at the engine mounting.")
    path = ((0.680, 0.310, 0.398), (0.40, 0.310, 0.400), (0.160, 0.312, 0.400), (0.100, 0.350, 0.400), (0.065, 0.3655, 0.400), (0.0, 0.3655, 0.400), (-0.045, 0.350, 0.396), (-0.100, 0.312, 0.378), (-0.20, 0.262, 0.332), (-0.28, 0.246, 0.292),
            (-0.35, 0.204, 0.252), (-0.40, 0.186, 0.2405),
            (-0.60, 0.185, 0.2400), (-0.80, 0.187, 0.2400), (-0.880, 0.222, 0.2400))
    zs_ = [p[0] for p in reversed(path)]

    fl = lambda x: 0.012 if s > 0 or not 0.04 < x < 0.60 else 0.002

    def msec(x):
        """Inner and outer face: waisted by the steered tyre; on the right also pushed out by the crank pulley, belt and alternator."""
        w = sstep(0.05, 0.12, abs(x)) * (1 - sstep(0.27, 0.345, abs(x)))
        if s > 0:
            return 0.452 - 0.040 * w, 0.548 - 0.088 * w
        g = sstep(0.05, 0.12, x) * (1 - sstep(0.53, 0.60, x))
        wr = w if x < 0 else 0.0
        return 0.452 - 0.040 * wr + 0.0185 * g, 0.548 - 0.088 * wr - (0.060 * w if x > 0 else 0.0)
    rows = []
    for x in sample(lambda x: x, 0.680, -0.880, 90):
        zb, zt = crom(x, zs_, [p[1] for p in reversed(path)]), min(0.400, crom(x, zs_, [p[2] for p in reversed(path)]))
        if x < -0.40:
            zt = 0.2400
        b = min(0.008, (zt - zb) * 0.3)
        w = sstep(0.06, 0.12, abs(x)) * (1 - sstep(0.27, 0.345, abs(x)))      # waist: room for the steered tyre
        yi, yo = msec(x)
        rows.append([Vector((x, s * y, z)) for y, z in ((yi, zb + b), (yi + b, zb), (yo - b, zb), (yo, zb + b), (yo, zt - 0.002), (yo + 0.012 - 0.010 * w, zt - 0.002),
                                                        (yo + 0.012 - 0.010 * w, zt), (yi - fl(x), zt), (yi - fl(x), zt - 0.002), (yi, zt - 0.002))])
    loft(P, rows, "paint_bay", closed=True, sharp=30)
    P.box((0.678, s * 0.5, 0.354), (0.004, 0.096, 0.086), "paint_bay")
    P.box((-0.880, s * 0.5, 0.231), (0.003, 0.094, 0.016), "paint_bay")
    for x, z, r in ((0.60, 0.355, 0.016), (0.48, 0.355, 0.012), (0.38, 0.355, 0.016)):
        for y in (msec(x)[0] - 0.0005, msec(x)[1] + 0.0005):
            P.cyl((x, s * (y - 0.0006), z), (x, s * (y + 0.0006), z), r, "gap_dark", seg=20)
    for x in (-0.50, -0.72):
        P.cyl((x, s * 0.5, 0.1846), (x, s * 0.5, 0.1856), 0.011, "gap_dark", seg=16)
    P.done()

WELL = (-2.872, -0.062, 0.296)
RFX = lambda y: max(-3.232, S(qr(max(0.001, abs(y)), 0.735), 0.735).x + 0.044)


def rear_z(x, y):
    b = max(bead(abs(y) - yb, 0.028) for yb in (0.10, 0.22, 0.34)) * win(x, -2.50, -2.24)
    b = max(b, max(bead(abs(y) - yb, 0.028) for yb in (0.20, 0.45, 0.60)) * win(x, -2.10, -1.80) * (0.0 if y < 0 and abs(y) < 0.45 else 1.0))
    b *= sstep(0.105, 0.150, math.hypot(x + 1.995, y + 0.624))         # flat round the filler neck collar
    return Z_RF + 0.008 * b


P = part("Floor_rear_and_boot", source=EST, note="rear floor in one pressing: step under the rear seat (X -1.74), seat pan over the fuel tank with the round access cover of the fuel pump, boot floor "
         "between the wheel houses with beads, openings under the spring turrets, for the fuel filler neck (rubber collar) and for the spare wheel well, pockets behind the wheels; two hat-section members underneath",
         faults="Water in the boot (tailgate seal, tail lamps): rust round the spare wheel well, in the pockets behind the wheels and at the turrets; rust above the tank strap.")
half = [(-1.742, 0.706), (-2.148, 0.706), (-2.156, 0.579), (-2.822, 0.579), (-2.832, 0.735), (-3.030, 0.735)]
half += [(max(RFX(y), RFX(0.0)), y) for y in (0.69, 0.62, 0.50, 0.35, 0.18)]
out = half + [(x, -y) for x, y in reversed(half)]


def neck_o(d, n=36):
    """Oval opening for the filler neck, which passes the floor at a flat angle; d = offset outwards."""
    return [(-1.9946 + (0.0885 + d) * 0.694 * math.cos(a) - (0.031 + d) * 0.72 * math.sin(a), -0.6240 + (0.0885 + d) * 0.72 * math.cos(a) + (0.031 + d) * 0.694 * math.sin(a))
            for a in (2 * math.pi * i / n for i in range(n))]


loft(P, [[Vector((x, y, Z_RF + h)) for x, y in neck_o(d) + neck_o(d)[:1]] for d, h in ((0.007, -0.0016), (0.006, -0.005), (-0.001, -0.005), (-0.003, 0.0), (-0.001, 0.005), (0.006, 0.005), (0.007, 0.0008))], "rubber", both=True)
skin(P, out, lambda x, y: Vector((x, y, rear_z(x, y))), "paint_bay", holes=[disc(WELL[0], WELL[1], WELL[2], 48), disc(-2.452, 0.503, 0.071), disc(-2.452, -0.503, 0.071), neck_o(0.0)],
     hem=0.0, hole_hem=0.0, step=0.022, edge=0.018, t=0.0014)
skin(P, [(0.706, 0.2435), (0.706, Z_RF), (-0.706, Z_RF), (-0.706, 0.2435), (-0.174, 0.2435), (-0.170, 0.348), (-0.150, 0.384), (-0.112, 0.399), (0.112, 0.399), (0.150, 0.384), (0.170, 0.348),
         (0.174, 0.2435)], lambda y, z: Vector((-1.742 + 0.006 * bead(z - 0.335, 0.03) * win(abs(y), 0.24, 0.64), y, z)), "paint_bay", hem=0.0, step=0.03, edge=0.02, t=0.0014)
P.lathe((-1.860, -0.330, Z_RF + 0.001), (0, 0, 1), [(0.074, 0), (0.074, 0.003), (0.066, 0.0055), (0.040, 0.0055), (0.036, 0.0035), (0, 0.0035)], "steel_dark", 36)
for i in range(6):
    a = i * math.pi / 3 + 0.3
    P.cyl((-1.860 + 0.070 * math.cos(a), -0.330 + 0.070 * math.sin(a), Z_RF + 0.003), (-1.860 + 0.070 * math.cos(a), -0.330 + 0.070 * math.sin(a), Z_RF + 0.0075), 0.0045, "steel", seg=6)
for s in (1, -1):
    prof = ((-0.036, 0.0), (-0.025, 0.0), (-0.021, -0.036), (0.021, -0.036), (0.025, 0.0), (0.036, 0.0))
    loft(P, [[Vector((x, s * (0.396 + a), Z_RF - 0.0025 + h)) for a, h in prof] for x in (-2.16, -2.40, -2.80, -3.16)], "paint_bay", t=0.0014)
P.done()
P = part("Well_spare_wheel", source=EST, note="spare wheel well: pressed bowl in the boot floor with a lip, drain plug and the threaded fixing in the middle",
         faults="Water collects here from the tail lamps and the tailgate seal; look for rust round the drain plug and at the lip.")
WZ_ = 0.345
P.lathe((WELL[0], WELL[1], Z_RF + 0.0015), (0, 0, -1), [(WELL[2] + 0.014, 0), (WELL[2], 0.003), (WELL[2] - 0.006, 0.030), (WELL[2] - 0.010, 0.068), (WELL[2] - 0.026, 0.092), (0.19, 0.0965), (0.18, 0.090),
                                                      (0.05, 0.090), (0.04, 0.086), (0, 0.086)], "paint_bay", 64)
P.cyl((WELL[0], WELL[1], 0.354), (WELL[0], WELL[1], 0.470), 0.005, "steel")
P.cyl((WELL[0] - 0.235, WELL[1], 0.342), (WELL[0] - 0.235, WELL[1], 0.348), 0.016, "rubber")
P.done()
P = part("Spare_wheel", source=EST, note="full-size spare wheel 175/70 R13 on a black steel disc, lying outside up in its well, held by a plastic wing nut; the cover board and boot carpet above it are left out",
         faults="Check its pressure (2.0 bar); seized wing nut.")
R0 = 0.2875
tz = lambda h: h
P.lathe((WELL[0], WELL[1], 0.352), (0, 0, 1), [(0.172, 0.022), (0.205, 0.004), (0.240, 0.0), (0.270, 0.012), (R0 - 0.004, 0.028), (R0, 0.045), (R0, 0.128), (R0 - 0.004, 0.147), (0.270, 0.163), (0.240, 0.175),
                                             (0.205, 0.171), (0.172, 0.153)], "rubber", 64)
for h in (0.060, 0.076, 0.097, 0.113):
    P.lathe((WELL[0], WELL[1], 0.352 + h), (0, 0, 1), [(R0 + 0.0003, -0.002), (R0 + 0.0003, 0.002)], "gap_dark", 64)
P.lathe((WELL[0], WELL[1], 0.352), (0, 0, 1), [(0.180, 0.158), (0.176, 0.160), (0.168, 0.150), (0.158, 0.140), (0.150, 0.110), (0.146, 0.100), (0.120, 0.128), (0.095, 0.134), (0.070, 0.112), (0.032, 0.108),
                                             (0.029, 0.100)], "steel_dark", 64)
for i in range(12):
    a = i * math.pi / 6
    P.cyl((WELL[0] + 0.133 * math.cos(a), WELL[1] + 0.133 * math.sin(a), 0.352 + 0.112), (WELL[0] + 0.133 * math.cos(a), WELL[1] + 0.133 * math.sin(a), 0.352 + 0.1195), 0.011, "gap_dark", seg=12)
for i in range(4):
    a = i * math.pi / 2 + 0.4
    P.cyl((WELL[0] + 0.049 * math.cos(a), WELL[1] + 0.049 * math.sin(a), 0.352 + 0.105), (WELL[0] + 0.049 * math.cos(a), WELL[1] + 0.049 * math.sin(a), 0.352 + 0.1112), 0.0075, "gap_dark", seg=12)
P.lathe((WELL[0], WELL[1], 0.455), (0, 0, 1), [(0.036, 0.0), (0.036, 0.006), (0.014, 0.012), (0.012, 0.024), (0, 0.024)], "plastic_black", 24)
P.box((WELL[0], WELL[1], 0.474), (0.060, 0.012, 0.014), "plastic_black", 0.003)
P.done()
P = part("Jack", source=EST, note="factory jack: folded screw jack with the hook that goes into the sill at the reinforced points, clipped in the pocket behind the left rear wheel, with the wheel brace beside it",
         faults="Dry thread; never work under the car on it, use stands.")
jx, jy, jz = -2.925, 0.665, 0.470
P.box((jx, jy, jz - 0.012), (0.080, 0.070, 0.004), "steel_dark", 0.001)
P.cyl((jx - 0.150, jy, jz + 0.012), (jx + 0.150, jy, jz + 0.012), 0.0065, "steel")
for e in (-1, 1):
    P.box((jx + e * 0.060, jy, jz + 0.004), (0.150, 0.034, 0.014), "steel_dark", 0.003, (0, e * 6, 0))
    P.box((jx + e * 0.060, jy, jz + 0.022), (0.150, 0.028, 0.014), "steel_dark", 0.003, (0, -e * 6, 0))
P.box((jx, jy, jz + 0.036), (0.050, 0.044, 0.010), "steel_dark", 0.002)
P.tube([(jx + 0.090, 0.715, Z_RF + 0.012), (jx - 0.070, 0.715, Z_RF + 0.012), (jx - 0.095, 0.700, Z_RF + 0.012), (jx - 0.105, 0.640, Z_RF + 0.014)], 0.0075, "steel_dark", 5, 10)
P.done()

for s, sd in SIDES:
    P = part(f"Wheel_arch_rear_inner_{sd}", source=EST, note="inner half of the rear wheel house: wall from the boot floor up to the outer half (Wheel_house_rear) and the spring turret with the opening for the "
             "damper rod (X -2.452, Y 0.503, top Z 0.75; nut reached from the boot), welded seam and sealer",
             faults="Rust at the seam with the outer half and round the turret; mud on the ledge inside keeps it wet.")
    r = ARCH_R + 0.012
    a0 = math.asin((Z_RF - WZ) / r)
    rows = []
    for a in sample(lambda a: a, a0, math.pi - a0, 30):
        x, z = REAR + r * math.cos(a), WZ + r * math.sin(a)
        rows.append([Vector((x, s * y, zz)) for y, zz in ((0.632, z + 0.0015), (0.598, z + 0.0015), (0.588, z - 0.005), (0.5815, z - min(0.02, (z - Z_RF) * 0.5)), (0.5800, Z_RF))])
    loft(P, rows, "paint_bay", t=0.0014)
    P.tube([v[1] + Vector((0, 0, 0.001)) for v in rows], 0.003, "grey_cap", 2, 6)
    P.lathe((-2.452, s * 0.503, Z_RF), (0, 0, 1), [(0.086, 0.0), (0.0755, 0.002), (0.0755, 0.285), (0.071, 0.299), (0.062, 0.3065), (0.045, 0.3065), (0.040, 0.304), (0.040, 0.3025), (0.045, 0.305), (0.061, 0.305),
                                                   (0.0695, 0.298), (0.074, 0.285), (0.074, 0.002)], "paint_bay", 40, True)
    P.done()

dirty = k.M.paint_bay
KEEP_L2 = []
for o in bpy.data.collections["Body"].objects:
    if o.type == "MESH" and o.get("level", 0) < 3:
        o.data.materials.clear()
        o.data.materials.append(k.M.rubber if o.name.startswith(("Grommet", "Wheel_arch")) else dirty)
        KEEP_L2.append(o.name)
for o in bpy.data.collections["Lighting"].objects:
    if o.type == "MESH" and o.get("level", 0) < 3:
        o.data.materials.clear()
        o.data.materials.append(k.M.plastic_black)
print("still L2 geometry in Body:", ", ".join(KEEP_L2))
bpy.context.view_layer.update()

# =============================================================================
# WHAT OPENS: hinge = object origin, moving parts are children of the panel
# =============================================================================
def on_hinge(name, pivot, axis, deg, children, how):
    """Move the origin to the hinge line, describe the movement and hang the parts that move along on the panel."""
    o = bpy.data.objects[name]
    if (o.location - pivot).length > 1e-9:
        o.data.transform(Matrix.Translation(o.location - pivot))
        o.location = pivot
    o["opening"] = f"axis={axis} angle={deg:+d}"
    o["opening_axis"] = axis
    o["opening_angle_deg"] = float(deg)
    o["how_to_open"] = f"Set rotation_euler.{axis.lower()} = {deg:+d} deg ({math.radians(deg):+.3f} rad); origin = hinge line; closed = 0. {how}"
    bpy.context.view_layer.update()
    for n in children:
        ch = bpy.data.objects[n]
        ch.parent = o
        ch.matrix_parent_inverse = o.matrix_world.inverted()
        ch["moves_with"] = name


MOVES = {}
for s, sd in SIDES:
    for which, (px_, py_) in PIVOT.items():
        name = f"Door_{which}_{sd}"
        MOVES[name] = (Vector((px_, s * py_, 0.60)), "Z", -s * 65, [f"Glass_door_{which}_{sd}", f"Trim_window_{which}_{sd}"] + ([f"Mirror_{sd}"] if which == "front" else []),
                       "Hinged at its front edge.")
MOVES["Bonnet"] = (HINGE, "Y", -65, [], "Release lever under the dashboard on the left, safety catch behind the front edge, then hook in the stay rod.")
MOVES["Door_fifth"] = (Vector((-2.372, 0.0, 1.406)), "Y", 75, ["Glass_rear", "Wiper_rear", "Light_brake_third", "Light_rear_inner_L", "Light_rear_inner_R", "Garnish_tailgate"],
                       "Opens with the key in the garnish; held by two gas struts (not drawn).")
MOVES["Flap_tank"] = (Vector((FLAP[0] + FLAP[2] / 2 + 0.028, -(side_y(FLAP[0], FLAP[1]) - 0.008), FLAP[1])), "Z", 100, [], "Pull at the dimple in its rear edge.")
for name, (pv, ax, deg, ch, how) in MOVES.items():
    on_hinge(name, pv, ax, deg, ch, how)

# =============================================================================
# Checks
# =============================================================================
if "--check" in ARGS or "--no-render" not in ARGS:
    def tree(o, m):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(m)
        t = BVHTree.FromBMesh(bm)
        bm.free()
        return t
    bpy.context.view_layer.update()
    skipn = ("Seals_door", "Seal_tailgate", "Seals_window")
    for name, (pv, ax, deg, ch, how) in MOVES.items():
        own = [name] + ch
        o = bpy.data.objects[name]
        rad = max((o.matrix_world @ Vector(b) - pv).length for b in o.bound_box) + 0.05
        near = {x.name: tree(x, x.matrix_world) for x in bpy.data.objects
                if x.type == "MESH" and x.name not in own and not x.name.startswith(skipn) and x.users_collection[0].name != "Interior"
                and min((x.matrix_world @ v.co - pv).length for v in list(x.data.vertices)[::7]) < rad}
        for f in (0.0, 0.08, 0.2, 0.4, 0.7, 1.0):
            m = Matrix.Translation(pv) @ Matrix.Rotation(math.radians(deg) * f, 4, ax) @ Matrix.Translation(-pv)
            res = {}
            for n in own:
                t = tree(bpy.data.objects[n], m @ bpy.data.objects[n].matrix_world)
                for q, fx in near.items():
                    h = len(t.overlap(fx))
                    if h:
                        res[f"{n}/{q}"] = h
            print("OPEN", name, round(deg * f), res)


# =============================================================================
k.save(ARGS[ARGS.index("--blend") + 1] if "--blend" in ARGS else "Body_L3.blend")
print("Body_L3 OK", {x: len(bpy.data.collections[x].objects) for x in ("Body", "Glass", "Interior", "Lighting")},
      "faces", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
if "--no-render" in ARGS:
    sys.exit(0)

OUT_COLS = [x for x in bpy.data.collections["Interior"].objects]


def context(path, systems, drop=()):
    if os.path.exists(os.path.join(k.ROOT, "parts", path)):
        k.load(path, systems, context=True)
        for n in drop:
            o = bpy.data.objects.get("ctx_" + n)
            if o:
                bpy.data.objects.remove(o)
        return True


# the neighbouring systems, only for the pictures
for a, b in (("Chassis_L3.blend", "Chassis_L2.blend"), ("Powertrain_L3.blend", "Powertrain_L2.blend")):
    context(a, list(c.SYSTEMS)) or context(b, list(c.SYSTEMS))
if context("Interior_L3.blend", ["Interior"]):
    for o in OUT_COLS:
        o.hide_render = True
if context("Bay_L3.blend", list(c.SYSTEMS), ("Grille_scuttle",)):
    for o in bpy.data.objects:
        if not o.name.startswith("ctx_") and "ctx_" + o.name in bpy.data.objects:
            o.hide_render = True


def render(path, eye, target, lens, size, up=None, floor=True):
    """Overcast-sky render: a bright dome above, grass-dark ground below, soft sun."""
    sc = bpy.context.scene
    ground = [o for o in bpy.data.objects if o.type == "MESH" and max(o.dimensions) > 8]
    for o in ground:
        o.hide_render = eye[2] < 0
    eye, target = Vector(eye), Vector(target)
    cd = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cd)
    sc.collection.objects.link(cam)
    cd.lens, cd.clip_start, cam.location = lens, 0.01, eye
    if up:
        z = (eye - target).normalized()
        y = (Vector(up) - z * Vector(up).dot(z)).normalized()
        cam.rotation_euler = Matrix((y.cross(z), y, z)).transposed().to_euler()
    else:
        cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path if os.path.isabs(path) else os.path.join(k.ROOT, "renders", path)
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


pc.sky()                                        # same light as in the comparisons with the photos
pc.eevee()
VIEWS = {   # eye, target, lens, size: same standpoints as the photos
    "front": ((4.35, 0.0, 1.55), (0.0, 0.0, 0.68), 62, (1000, 830)),
    "front34": ((3.55, 2.20, 1.55), (-0.35, 0.10, 0.62), 42, (1100, 870)),
    "side_left": ((-1.15, 4.25, 1.45), (-1.25, 0, 0.72), 27, (1300, 620)),
    "side_right": ((-1.55, -4.0, 1.50), (-1.25, 0, 0.72), 27, (1300, 620)),
    "rear34_left": ((-4.75, 3.05, 1.65), (-1.75, -0.05, 0.62), 40, (1100, 830)),
    "rear": ((-6.15, 0.0, 1.55), (-2.0, 0.0, 0.66), 60, (1000, 850)),
    "rear34_right": ((-5.35, -2.15, 1.60), (-2.40, 0.0, 0.66), 46, (1100, 870)),
    "nose": ((1.95, 0.95, 1.05), (0.55, 0.28, 0.66), 45, (1100, 800)),
    "tail": ((-4.40, -1.05, 1.25), (-3.1, -0.15, 0.85), 45, (1100, 800)),
    "cant": ((-1.3, 1.9, 1.45), (-1.3, 0.6, 1.36), 45, (1200, 500)),
    "sill": ((-1.0, 2.2, 0.5), (-1.0, 0.8, 0.32), 45, (1200, 500)),
    "apillar": ((0.35, 1.55, 1.45), (-0.50, 0.74, 0.99), 60, (1100, 800)),
    "dpillar": ((-3.9, 1.45, 1.55), (-3.02, 0.60, 1.08), 55, (1100, 800)),
    "archf": ((0.6, 2.2, 0.7), (0.1, 0.8, 0.5), 45, (1100, 800)),
    "door": ((-1.2, 2.6, 1.25), (-1.45, 0.8, 0.85), 45, (1100, 800)),
    "cowl": ((0.55, 1.05, 1.75), (-0.40, 0.25, 1.02), 40, (1100, 800)),
    "top": ((-1.25, 0.01, 7.5), (-1.25, 0, 0), 50, (1300, 620)),
}
NOPUB = ("cant", "sill", "apillar", "dpillar", "archf")
if "--overlaps" in ARGS:
    mine = [o.name for o in bpy.data.objects if not o.name.startswith("ctx_") and not o.hide_render]
    for o in list(bpy.data.objects):
        if not o.name.startswith("ctx_") and o.hide_render:
            bpy.data.objects.remove(o)
    for n, a, b in k.overlaps():
        if a.startswith("ctx_") or b.startswith("ctx_"):
            print("OVER", n, a, b)
if "--hit" in ARGS:
    dg = bpy.context.evaluated_depsgraph_get()
    for spec in ARGS[ARGS.index("--hit") + 1].split(";"):
        nm, u, v = spec.split(",")
        loc, tgt, lens, res = VIEWS[nm][:4]
        fw = (Vector(tgt) - Vector(loc)).normalized()
        rt = fw.cross(Vector((0, 0, 1))).normalized()
        upv = rt.cross(fw)
        d = fw * lens / 36 + rt * (float(u) - 0.5) + upv * (0.5 - float(v)) * res[1] / res[0]
        ok, p, n, _, o, _ = bpy.context.scene.ray_cast(dg, Vector(loc), d.normalized())
        print("HIT", spec, o.name if o else None, [round(x, 3) for x in p])
want = ARGS[ARGS.index("--views") + 1].split(",") if "--views" in ARGS else [v for v in VIEWS if v not in NOPUB] + ["bonnet_open", "all_open", "open_rear", "boot", "underside", "floor"]
out = ARGS[ARGS.index("--out") + 1] if "--out" in ARGS else ""
for v in want:
    if v in VIEWS:
        e, t, le, sz = VIEWS[v]
        render(os.path.join(out, f"Body_L3_{v}.png"), e, t, le, sz, up=(1, 0, 0) if v == "top" else None)
if "bonnet_open" in want:
    b = bpy.data.objects["Bonnet"]
    b.rotation_euler.y = math.radians(-65)
    render(os.path.join(out, "Body_L3_bonnet_open.png"), (2.6, 1.7, 2.0), (-0.02, 0.0, 0.95), 40, (1100, 870))
    b.rotation_euler.y = 0


def swing(prefixes, on=True):
    """Open (or close) every panel whose name starts with one of the prefixes."""
    for o in bpy.data.objects:
        if o.get("opening_axis") and o.name in MOVES and o.name.startswith(prefixes):
            o.rotation_euler["XYZ".index(o["opening_axis"])] = math.radians(o["opening_angle_deg"]) if on else 0.0


OPEN = {"all_open": (("Door", "Bonnet", "Flap"), (3.3, 4.3, 2.2), (-1.0, 0.3, 0.6), 34), "open_rear": (("Door",), (-6.0, 3.0, 2.0), (-1.9, 0.0, 0.75), 36),
        "boot": (("Door_fifth",), (-4.6, 0.6, 2.0), (-2.8, 0.0, 0.6), 35), "underside": ((), (-2.9, 1.6, -3.0), (-1.2, 0.0, 0.3), 30)}
for v, (pre, e, t, le) in OPEN.items():
    if v in want:
        swing(pre) if pre else None
        render(os.path.join(out, f"Body_L3_{v}.png"), e, t, le, (1100, 760))
        swing(pre, False) if pre else None
if "floor" in want:                             # bare floor: cabin parts, roof and panels hidden
    hid = [o for o in bpy.data.objects if not o.hide_render and (o.name.startswith(("Roof", "Glass", "Bonnet", "Door", "Mirror", "Trim_", "ctx_Seat", "ctx_Rear_bench", "ctx_Floor", "ctx_Dash", "ctx_Parcel",
           "ctx_Tunnel", "ctx_Inst", "ctx_Glove", "ctx_Heater_con", "ctx_Steering", "ctx_Main", "ctx_Sun", "ctx_Interior", "ctx_Pedal", "Wiper", "Light_brake", "Garnish", "Light_rear_inner"))
           or o.users_collection[0].name == "ctx_Interior")]
    for o in hid:
        o.hide_render = True
    render(os.path.join(out, "Body_L3_floor.png"), (0.7, 1.3, 3.2), (-1.35, 0.0, 0.3), 32, (1100, 800))
    for o in hid:
        o.hide_render = False

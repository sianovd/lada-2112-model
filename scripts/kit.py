"""Second-generation modelling kit for the L3 scripts (realistic materials, hoses, bolts, renders).

Same coordinates as common.py: metres, X forward, Y left, Z up, origin on the ground under the
front axle centre. common.py stays untouched so that the L0-L2 scripts keep building the same.

Typical use:
    import kit as k
    P = k.Part("Air_filter_housing", "Fuel_Intake", level=3, source=PHOTO, note="...", faults="...")
    P.loft([...], k.M.plastic_black)            # every call adds a mesh piece
    P.bolt((x, y, z), (0, 0, 1), 0.008)
    P.done()                                    # joins pieces into ONE object with custom properties
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHOTO = "L3 photos of the real car (engine bay and exterior, 2026-12), position fitted by eye to the photo"


# --- Materials --------------------------------------------------------------------------------
_DEFS = {  # name: (rgba, metallic, roughness)
    "paint": ((0.42, 0.53, 0.57, 1), 0.55, 0.28),          # light silver-blue-green metallic of the car
    "paint_bay": ((0.40, 0.46, 0.50, 1), 0.35, 0.5),       # same paint, dusty, under the bonnet
    "plastic_black": ((0.018, 0.018, 0.02, 1), 0.0, 0.55),
    "plastic_grey": ((0.10, 0.10, 0.105, 1), 0.0, 0.6),
    "plastic_white": ((0.75, 0.72, 0.62, 1), 0.0, 0.5),    # yellowed translucent PE (washer tank)
    "plastic_amber": ((0.55, 0.22, 0.06, 1), 0.0, 0.45),   # aged expansion tank
    "plastic_green": ((0.16, 0.30, 0.20, 1), 0.0, 0.45),   # brake fluid reservoir
    "rubber": ((0.012, 0.012, 0.012, 1), 0.0, 0.8),
    "felt": ((0.012, 0.012, 0.014, 1), 0.0, 0.95),         # bulkhead insulation
    "alu_cast": ((0.45, 0.45, 0.44, 1), 0.7, 0.5),
    "alu_dirty": ((0.22, 0.21, 0.19, 1), 0.5, 0.65),
    "steel": ((0.50, 0.50, 0.50, 1), 0.9, 0.35),
    "steel_dark": ((0.07, 0.07, 0.07, 1), 0.6, 0.55),
    "cast_iron_rust": ((0.16, 0.075, 0.04, 1), 0.2, 0.85),
    "rust": ((0.28, 0.11, 0.04, 1), 0.1, 0.9),
    "brass": ((0.60, 0.42, 0.14, 1), 0.9, 0.35),
    "copper": ((0.60, 0.25, 0.12, 1), 0.9, 0.35),
    "lead_blue": ((0.16, 0.20, 0.38, 1), 0.0, 0.5),        # HT leads
    "hose_white": ((0.70, 0.67, 0.58, 1), 0.0, 0.6),
    "strap": ((0.55, 0.50, 0.38, 1), 0.0, 0.6),            # aged cable ties
    "label_white": ((0.80, 0.80, 0.78, 1), 0.0, 0.6),
    "label_yellow": ((0.80, 0.62, 0.05, 1), 0.0, 0.6),
    "glass_lamp": ((0.75, 0.80, 0.82, 0.30), 0.0, 0.05),
    "glass": ((0.10, 0.14, 0.14, 0.30), 0.0, 0.05),
    "chrome": ((0.80, 0.80, 0.82, 1), 1.0, 0.1),
    "lamp_red": ((0.45, 0.01, 0.015, 1), 0.0, 0.15),
    "lamp_smoke": ((0.05, 0.05, 0.055, 1), 0.0, 0.15),
    "lamp_orange": ((0.75, 0.22, 0.02, 1), 0.0, 0.2),
    "alloy": ((0.55, 0.54, 0.50, 1), 0.7, 0.4),
    "cloth": ((0.10, 0.10, 0.12, 1), 0.0, 0.95),
    "trim_dash": ((0.045, 0.045, 0.05, 1), 0.0, 0.75),
    "pcb": ((0.02, 0.16, 0.07, 1), 0.0, 0.5),
    "wire_red": ((0.60, 0.02, 0.02, 1), 0.0, 0.5),
    "wire_black": ((0.012, 0.012, 0.012, 1), 0.0, 0.5),
    "wire_yellow": ((0.80, 0.60, 0.02, 1), 0.0, 0.5),
    "wire_blue": ((0.03, 0.10, 0.55, 1), 0.0, 0.5),
    "wire_green": ((0.03, 0.35, 0.08, 1), 0.0, 0.5),
    "wire_white": ((0.80, 0.80, 0.80, 1), 0.0, 0.5),
    "wire_brown": ((0.20, 0.08, 0.03, 1), 0.0, 0.5),
    "wire_pink": ((0.75, 0.25, 0.35, 1), 0.0, 0.5),
    "wire_orange": ((0.85, 0.28, 0.02, 1), 0.0, 0.5),
    "wire_grey": ((0.30, 0.30, 0.30, 1), 0.0, 0.5),
    "wire_violet": ((0.28, 0.06, 0.42, 1), 0.0, 0.5),
}


class _Mats:
    """k.M.rubber etc.: material created on first use and stored in the .blend as 'mat_<name>'."""
    def __getattr__(self, name):
        rgba, metallic, rough = _DEFS[name]
        return c.material("mat_" + name, rgba, metallic, rough)


M = _Mats()


def add_material(name, rgba, metallic=0.0, roughness=0.5):
    """Register an extra material local to a script; afterwards k.M.<name> works."""
    _DEFS[name] = (tuple(rgba), metallic, roughness)
    return getattr(M, name)


# --- Geometry helpers -------------------------------------------------------------------------
def frame(axis, up=(0, 0, 1)):
    """3x3 matrix whose Z column is `axis`; X column as close to `up` as possible."""
    z = Vector(axis).normalized()
    u = Vector(up)
    if abs(z.dot(u.normalized())) > 0.98:
        u = Vector((1, 0, 0))
    x = (u - z * u.dot(z)).normalized()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def spline(pts, n=8):
    """Catmull-Rom curve through pts, n steps per segment."""
    p = [Vector(q) for q in pts]
    if len(p) < 3:
        return p
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        a, b, d, e = p[i - 1], p[i], p[i + 1], p[i + 2]
        for j in range(n):
            t = j / n
            out.append(0.5 * ((2 * b) + (d - a) * t + (2 * a - 5 * b + 4 * d - e) * t * t
                              + (3 * b - a - 3 * d + e) * t ** 3))
    out.append(p[-2])
    return out


def superellipse(w, h, n=32, p=4.0):
    """Closed 2D outline: p=2 ellipse, p=4..8 rounded rectangle."""
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        ca, sa = math.cos(a), math.sin(a)
        out.append((w / 2 * math.copysign(abs(ca) ** (2 / p), ca), h / 2 * math.copysign(abs(sa) ** (2 / p), sa)))
    return out


def round_poly(pts, r, n=5):
    """Round the corners of a closed 2D polygon with radius r (clamped to half the edges)."""
    out = []
    m = len(pts)
    for i in range(m):
        a, b, d = (Vector(pts[(i + j) % m]).to_2d() for j in (-1, 0, 1))
        u, v = (a - b), (d - b)
        cut = min(r, u.length * 0.49, v.length * 0.49)
        s, e = b + u.normalized() * cut, b + v.normalized() * cut
        for j in range(n + 1):
            t = j / n
            q = s * (1 - t) ** 2 + b * 2 * t * (1 - t) + e * t * t
            out.append((q.x, q.y))
    return out


class Part:
    """Collects mesh pieces with their own materials and joins them into one tagged object."""

    def __init__(self, name, system, level=3, source=PHOTO, note="", faults=""):
        self.name, self.system, self.level = name, system, level
        self.source, self.note, self.faults = source, note, faults
        self.bm = bmesh.new()
        self.mats = []

    # -- plumbing
    def _mat(self, mat):
        if isinstance(mat, str):
            mat = getattr(M, mat)
        if mat not in self.mats:
            self.mats.append(mat)
        return self.mats.index(mat)

    def add_bm(self, bm, mat, smooth=False, matrix=None, sharp=35):
        """Merge a bmesh piece in. smooth=True keeps edges over `sharp` degrees crisp."""
        idx = self._mat(mat)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if matrix is not None:
            bmesh.ops.transform(bm, matrix=matrix, verts=bm.verts)
            if matrix.determinant() < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces)
        for f in bm.faces:
            f.material_index, f.smooth = idx, smooth
        if smooth:
            for e in bm.edges:
                if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(sharp):
                    e.smooth = False
        tmp = bpy.data.meshes.new("tmp")
        bm.to_mesh(tmp)
        bm.free()
        self.bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
        return self

    # -- pieces
    def box(self, center, size, mat, bevel=0.0, rot=None, seg=2):
        """rot = (rx, ry, rz) degrees about the box centre."""
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        bmesh.ops.scale(bm, vec=size, verts=bm.verts)
        if bevel:
            bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=seg, profile=0.5, affect="EDGES")
        m = Matrix.Translation(center)
        if rot:
            from mathutils import Euler
            m = m @ Euler([math.radians(a) for a in rot]).to_matrix().to_4x4()
        return self.add_bm(bm, mat, bool(bevel), m, 50)

    def cyl(self, p0, p1, r, mat, r2=None, seg=24, cap=True):
        """Cylinder or cone from p0 to p1."""
        p0, p1 = Vector(p0), Vector(p1)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=cap, segments=seg, radius1=r, radius2=r if r2 is None else r2,
                              depth=(p1 - p0).length)
        m = Matrix.Translation((p0 + p1) / 2) @ frame(p1 - p0).to_4x4()
        return self.add_bm(bm, mat, True, m)

    def ball(self, center, r, mat, scale=(1, 1, 1), seg=20):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=r)
        return self.add_bm(bm, mat, True, Matrix.Translation(center) @ Matrix.Diagonal((*scale, 1)), 80)

    def lathe(self, origin, axis, profile, mat, seg=36, closed=False):
        """Revolve profile [(radius, distance along axis), ...] around axis through origin."""
        bm = bmesh.new()
        rings = []
        for r, h in profile:
            if r < 1e-6:
                rings.append([bm.verts.new((0, 0, h))])
            else:
                rings.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), h))
                              for i in range(seg)])
        pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
        for a, b in pairs:
            for i in range(seg):
                j = (i + 1) % seg
                vs = [a[i % len(a)], a[j % len(a)], b[j % len(b)], b[i % len(b)]]
                vs = list(dict.fromkeys(vs))
                if len(vs) >= 3:
                    bm.faces.new(vs)
        return self.add_bm(bm, mat, True, Matrix.Translation(origin) @ frame(axis).to_4x4(), 30)

    def tube(self, pts, r, mat, n=8, seg=12, smooth=True, cap=True):
        """Hose/pipe/wire through pts. r: number or function of t (0..1) giving the radius."""
        path = spline(pts, n) if smooth else [Vector(p) for p in pts]
        bm = bmesh.new()
        rings, prev = [], None
        for i, p in enumerate(path):
            d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
            x = frame(d).col[0] if prev is None else (prev - d * prev.dot(d)).normalized()
            prev = x.copy()
            y = d.cross(x)
            rr = r(i / (len(path) - 1)) if callable(r) else r
            rings.append([bm.verts.new(p + (x * math.cos(2 * math.pi * k / seg) + y * math.sin(2 * math.pi * k / seg)) * rr)
                          for k in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for k in range(seg):
                bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
        if cap:
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
        return self.add_bm(bm, mat, True, None, 60)

    def corrugated(self, pts, r, mat, pitch=0.004, depth=0.0012, seg=12):
        """Split loom / bellows: a tube with rings every `pitch` metres."""
        path = spline(pts, 16)
        length = sum((b - a).length for a, b in zip(path, path[1:]))
        steps = max(8, int(length / pitch) * 2)
        res, acc, i = [path[0]], 0.0, 0
        for s in range(1, steps + 1):       # resample evenly
            target = length * s / steps
            while i < len(path) - 2 and acc + (path[i + 1] - path[i]).length < target:
                acc += (path[i + 1] - path[i]).length
                i += 1
            seglen = (path[i + 1] - path[i]).length or 1e-9
            res.append(path[i].lerp(path[i + 1], min(1, (target - acc) / seglen)))
        cnt = len(res) - 1
        return self.tube(res, lambda t: r - (depth if round(t * cnt) % 2 else 0), mat, smooth=False, seg=seg)

    def extrude(self, outline, origin, axis, depth, mat, up=(0, 0, 1), bevel=0.0, holes=()):
        """Extrude a 2D outline [(u, v)] along axis; u runs along `up`, v along axis x up."""
        bm = bmesh.new()
        if holes:
            def loop(pts):
                vs = [bm.verts.new((x, y, 0)) for x, y in pts]
                return [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
            edges = loop(outline)
            for h in holes:
                edges += loop(h)
            bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
        else:
            bm.faces.new([bm.verts.new((x, y, 0)) for x, y in outline])
        geo = bmesh.ops.extrude_face_region(bm, geom=list(bm.faces))
        bmesh.ops.translate(bm, vec=(0, 0, depth), verts=[g for g in geo["geom"] if isinstance(g, bmesh.types.BMVert)])
        if bevel:
            es = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > 1.0
                  and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9]
            bmesh.ops.bevel(bm, geom=es, offset=bevel, segments=2, profile=0.5, affect="EDGES")
        return self.add_bm(bm, mat, True, Matrix.Translation(origin) @ frame(axis, up).to_4x4(), 30)

    def loft(self, sections, mat, cap=True, sharp=40):
        """Skin through closed 3D sections with equal point counts."""
        bm = bmesh.new()
        rings = [[bm.verts.new(p) for p in s] for s in sections]
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
        if cap:
            bm.faces.new(rings[0][::-1])
            bm.faces.new(rings[-1])
        return self.add_bm(bm, mat, True, None, sharp)

    def sheet(self, f, nu, nv, mat, t=0.0015, sharp=35):
        """Thick surface f(u, v) -> point, u, v in 0..1; thickness t along the normal (0 = open sheet)."""
        bm = bmesh.new()
        g = [[bm.verts.new(f(i / nu, j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
        for i in range(nu):
            for j in range(nv):
                bm.faces.new((g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]))
        if t:
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.solidify(bm, geom=list(bm.faces), thickness=t)
        return self.add_bm(bm, mat, True, None, sharp)

    # -- hardware
    def bolt(self, pos, axis, size=0.008, mat="steel", head=None, washer=True, stud=0.0):
        """Hex head on a surface at pos looking along axis. size = thread diameter; stud = thread sticking out."""
        a = Vector(axis).normalized()
        pos = Vector(pos)
        af = head or size * 1.7
        if washer:
            self.cyl(pos, pos + a * size * 0.18, af * 0.72, mat, seg=20)
        self.cyl(pos + a * size * 0.15, pos + a * size * 0.85, af / math.sqrt(3), mat, seg=6)
        if stud:
            self.cyl(pos, pos + a * (size * 0.85 + stud), size / 2, mat, seg=10)
        return self

    def clamp(self, center, axis, r, mat="steel", width=0.009, screw_dir=(0, 0, 1)):
        """Worm-drive hose clamp round a hose of radius r."""
        a, ce = Vector(axis).normalized(), Vector(center)
        self.lathe(ce - a * width / 2, a, [(r, 0), (r + 0.0012, 0), (r + 0.0012, width), (r, width)], mat, 28, True)
        u = Vector(screw_dir)
        u = (u - a * u.dot(a)).normalized() if abs(u.normalized().dot(a)) < 0.98 else frame(a).col[0]
        w = a.cross(u)
        self.cyl(ce + u * (r + 0.005) - w * 0.008, ce + u * (r + 0.005) + w * 0.008, 0.0045, mat, seg=10)
        return self

    def text(self, body, center, normal, up, height, mat, depth=0.0004, align="CENTER"):
        """Raised or printed lettering on a surface; normal = out of the surface, up = top of the letters."""
        cu = bpy.data.curves.new("txt", "FONT")
        cu.body, cu.size, cu.extrude = body, height, depth
        cu.align_x, cu.align_y = align, "CENTER"
        ob = bpy.data.objects.new("txt", cu)
        bpy.context.scene.collection.objects.link(ob)
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
        bm = bmesh.new()
        bm.from_mesh(me)
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(me)
        z = Vector(normal).normalized()
        y = (Vector(up) - z * Vector(up).dot(z)).normalized()
        m = Matrix((y.cross(z), y, z)).transposed().to_4x4()
        return self.add_bm(bm, mat, False, Matrix.Translation(center) @ m)

    def transform(self, matrix):
        """Move everything added so far (build a part around the origin, then place it)."""
        bmesh.ops.transform(self.bm, matrix=matrix, verts=self.bm.verts)
        return self

    def mirror_y(self):
        """Add the mirror image (Y -> -Y) of everything so far."""
        geo = bmesh.ops.duplicate(self.bm, geom=self.bm.verts[:] + self.bm.edges[:] + self.bm.faces[:])["geom"]
        vs = [g for g in geo if isinstance(g, bmesh.types.BMVert)]
        for v in vs:
            v.co.y = -v.co.y
        bmesh.ops.reverse_faces(self.bm, faces=[g for g in geo if isinstance(g, bmesh.types.BMFace)])
        return self

    def replaces(self, *names):
        """Names of parts from OTHER files that this part supersedes in the assembly (add-on files only)."""
        self.replaced = ", ".join(names)
        return self

    def done(self):
        old = bpy.data.objects.get(self.name)
        if old:                                 # replaces the coarser part of the same name
            bpy.data.objects.remove(old, do_unlink=True)
        me = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(me)
        self.bm.free()
        for m in self.mats:
            me.materials.append(m)
        ob = bpy.data.objects.new(self.name, me)
        collection(self.system).objects.link(ob)
        c.tag(ob, self.system, self.level, self.source, self.note)
        if self.faults:
            ob["faults"] = self.faults
        if getattr(self, "replaced", ""):
            ob["replaces"] = self.replaced
        return ob


# --- Scene handling ---------------------------------------------------------------------------
def collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def load(path, systems, context=False):
    """Append whole system collections from parts/<path>. context=True: only for collision and preview;
    the objects are renamed 'ctx_...' and must be dropped by drop_context() before saving."""
    with bpy.data.libraries.load(os.path.join(ROOT, "parts", path), link=False) as (src, dst):
        dst.collections = [s for s in systems if s in src.collections]
    for col in dst.collections:
        if context:
            col.name = "ctx_" + col.name
            for o in col.all_objects:
                o.name = "ctx_" + o.name
        bpy.context.scene.collection.children.link(col)


def drop_context():
    for o in [o for o in bpy.data.objects if o.name.startswith("ctx_")]:
        bpy.data.objects.remove(o, do_unlink=True)
    for col in [x for x in bpy.data.collections if x.name.startswith("ctx_")]:
        bpy.data.collections.remove(col)
    bpy.ops.outliner.orphans_purge(do_recursive=True)


def remove(*names):
    for n in names:
        ob = bpy.data.objects.get(n)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)
        else:
            print("remove: no object", n)


def save(filename):
    drop_context()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "parts", filename), compress=True)


def render(path, eye, target, lens=35, size=(1100, 825), roll=0.0, hide=(), show=None, up=None):
    """EEVEE render with a neutral studio light. hide/show: object-name prefixes. up: image-up vector."""
    sc = bpy.context.scene
    try:
        sc.render.engine = "BLENDER_EEVEE"
    except TypeError:
        sc.render.engine = "BLENDER_EEVEE_NEXT"
    sc.view_settings.view_transform = "Standard"
    if sc.world is None:
        sc.world = bpy.data.worlds.new("World")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (0.75, 0.78, 0.82, 1), 0.45
    eye, target = Vector(eye), Vector(target)
    cd = bpy.data.cameras.new("RenderCam")
    cam = bpy.data.objects.new("RenderCam", cd)
    sc.collection.objects.link(cam)
    cd.lens, cd.clip_start = lens, 0.01
    cam.location = eye
    if up is not None:
        z = (eye - target).normalized()
        y = (Vector(up) - z * Vector(up).dot(z)).normalized()
        cam.rotation_euler = Matrix((y.cross(z), y, z)).transposed().to_euler()
    else:
        cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()
    if roll:
        cam.rotation_euler = (cam.rotation_euler.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    lights = []
    d = (eye - target).length
    for off, power, sz in (((-0.5, 0.6, 1.1), 34, 0.8), ((0.6, -0.9, 0.3), 9, 1.5)):
        ld = bpy.data.lights.new("RenderLight", "AREA")
        ld.energy, ld.size = power * d * d, sz * d
        lo = bpy.data.objects.new("RenderLight", ld)
        sc.collection.objects.link(lo)
        lo.location = eye + Vector(off) * d * 0.6
        lo.rotation_euler = (target - lo.location).to_track_quat("-Z", "Y").to_euler()
        lights.append(lo)
    state = {}
    for o in sc.objects:
        if o.type in ("MESH", "CURVE", "FONT"):
            state[o] = o.hide_render
            if any(o.name.startswith(h) for h in hide) or (show and not any(o.name.startswith(h) for h in show)):
                o.hide_render = True
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path if os.path.isabs(path) else os.path.join(ROOT, "renders", path)
    bpy.ops.render.render(write_still=True)
    for o, h in state.items():
        o.hide_render = h
    for o in lights + [cam]:
        bpy.data.objects.remove(o)


def overlaps(prefixes_a=None, ignore=()):
    """Pairs of objects whose surfaces intersect (BVH). prefixes_a limits the first partner."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    data = []
    for o in objs:
        bb = [o.matrix_world @ Vector(b) for b in o.bound_box]
        lo = Vector((min(b[i] for b in bb) for i in range(3)))
        hi = Vector((max(b[i] for b in bb) for i in range(3)))
        data.append((o, lo, hi))
    trees, out = {}, []

    def tree(o):
        if o not in trees:
            bm = bmesh.new()
            bm.from_object(o, dg)
            bm.transform(o.matrix_world)
            trees[o] = BVHTree.FromBMesh(bm)
            bm.free()
        return trees[o]
    for i, (a, la, ha) in enumerate(data):
        for b, lb, hb in data[i + 1:]:
            if prefixes_a and not any(x.name.startswith(p) for p in prefixes_a for x in (a, b)):
                continue
            if a.name.startswith("ctx_") and b.name.startswith("ctx_"):
                continue
            if any({a.name, b.name} == set(p) for p in ignore):
                continue
            if all(la[k] <= hb[k] and lb[k] <= ha[k] for k in range(3)):
                n = len(tree(a).overlap(tree(b)))
                if n:
                    out.append((n, a.name, b.name))
    return sorted(out, reverse=True)

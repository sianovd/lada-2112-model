"""Working insides of brakes, steering, suspension, oil and fuel system, starter, alternator, wipers, heater, horn and washer.

Add-on file like Internals_L3.py -> parts/Mechanisms_L3.blend. Outer parts stay in Chassis_L3 / Bay_L3 / Powertrain_L3 / Interior_L3;
a part is rebuilt here only where it was solid or had a moving piece melted in. Rebuilt parts keep their name, their outer
shape and their place, so assemble.py swaps them (entry "Mechanisms_L3.blend" at the end of ADDONS).

  * every mesh is in car coordinates in its REST shape, every object stands at the identity transform;
  * rest = pedal up, handbrake down, wheels straight ahead, suspension at standing height, starter and motors at 0 degrees;
  * the property "Mechanism" holds the name of the mover, "fixed" = housing, does not move;
  * how each mover moves is written in simulation/MECHANISMS.json (same numbers as the function `fn` of the mover here).

Positive angle = right-hand rotation about the given axis.

Run:  blender -b --factory-startup --python scripts/Mechanisms_L3.py -- [contract] [save] [check] [renders] [group=brakes,...] [out=DIR]
      no option = save + check + renders. lada2112.blend is only read, as the surroundings for the checks.
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as c  # noqa: E402
import kit as k  # noqa: E402

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
WHAT = [a for a in ARGS if "=" not in a] or ["save", "check", "renders"]
ONLY = next((a[6:].split(",") for a in ARGS if a.startswith("group=")), None)
OUT = next((a[4:] for a in ARGS if a.startswith("out=")), None)
VZ = "https://www.vazbook.ru/en/"
EST = "estimate, sized to fit the outer part of the model"
SRC = {
    "master": "layout and 20.64 mm seals: " + VZ + "09/2109/chassis/brake/glavnyy-cilindr-gidroprivoda-tormozov (2108 family); bore 20.64: LPR 6721 for the 2110; lengths " + EST,
    "booster": "layout: " + VZ + "09/2109/chassis/brake/ustroystvo-vakuumnogo-usilitelya (2108 family); sizes " + EST,
    "caliper": "layout, trapezoid seal, piston 48 mm: " + VZ + "09/2109/chassis/brake/tormoznoy-mehanizm-perednego-kolesa and Brembo F 41 004; lengths " + EST,
    "drum": "layout, split ring, clearance 1.25-1.65 mm, shift force 35 kgf: " + VZ + "09/2109/chassis/brake/tormoznoy-mehanizm-zadnego-kolesa and "
            + VZ + "10/2110/chassis/brake/zadniy-tormoznoy-mehanizm-ustroystvo-i-opisanie; lengths " + EST,
    "regulator": "layout, gaps H 1.3-1.7 and K 1.6-2.4 mm: " + VZ + "09/2109/chassis/brake/regulyator-davleniya-tormoznoy-sistemy; sizes " + EST,
    "handbrake": VZ + "10/2110/chassis/brake/proverka-i-regulirovka-ruchnogo-tormoza; sizes " + EST,
    "steering": "layout: " + VZ + "09/2109/chassis/steering/ustroystvo-i-rabota-rulevogo-upravleniya and https://vazbook.ru/en/10/2112/chassis/steering/ustroystvo-rulevogo-upravleniya; "
                "tooth count, travel and sizes " + EST,
    "suspension": "layout: " + VZ + "10/2110/chassis/suspension/perednyaya-podveska-avtomobilya-ustroystvo-i-opisanie; inner sizes and travel " + EST,
    "oilvalve": "order of parts, spring 44.72 mm free and 31.7 mm fitted: " + VZ + "15/2115/power/engine/remont-maslyanogo-nasosa; opens above 4.5 kgf/cm2: "
                + VZ + "09/2108/power/cooling/sistema-smazki-dvigatelya-opisanie-konstrukcii; place " + EST,
    "filter": "full-flow filter, card element: " + VZ + "09/2108/power/cooling/sistema-smazki-dvigatelya-opisanie-konstrukcii; bypass and anti-drain valve: "
              + VZ + "Oka/1111/power/lubrication/ustroystvo-smazochnoy-sistemy; sizes " + EST,
    "fuel": "module with pump, strainer and rheostat sender with float: " + VZ + "15/2114/power/fuel/toplivnyy-modul-dvigatelya-2111-1-5i-zamena-datchika-ukazatelya; sizes " + EST,
    "starter": "parts and their order: " + VZ + "10/2110/electrics/engine/ustroystvo-opisanie-shema-startera (57.3708: permanent magnets, planetary gear, fork, relay with two windings); "
               "9 teeth: catalogue entries for 5702.3708; planetary tooth counts and sizes " + EST,
    "alternator": "parts: https://vazbook.ru/en/15/2115/electrics/engine/remont-generatora; 12 poles and sizes " + EST,
    "wiper": "gear motor, crank on splines, ball-jointed rods, spindles with E-clips: " + VZ + "10/2110/electrics/device/remont-stekloochistitelya-lobovogo-stekla; "
             "place and lengths " + EST + ", spindles under the arms of Body_L3",
    "heater": "layout: under the intake grille on the right, fan, radiator without a tap, flap with micromotor: "
              + VZ + "10/2110/body/heating/opisanie-istemy-ventilyacii-i-otopleniya-salona; shape, sizes and place " + EST,
    "horn": "electromagnetic disc horn as on the 2108 family (" + VZ + "09/21099/electrics/light/zvukovoy-signal); place and sizes " + EST,
    "washer": "no drawing found: " + EST,
}
for nm, rgba, me, ro in (
        ("mech_alu", (0.52, 0.52, 0.50, 1), 0.7, 0.45), ("mech_steel", (0.55, 0.56, 0.58, 1), 0.9, 0.3), ("mech_dark", (0.10, 0.10, 0.11, 1), 0.6, 0.5),
        ("mech_iron", (0.23, 0.22, 0.21, 1), 0.6, 0.6), ("mech_zinc", (0.62, 0.58, 0.42, 1), 0.8, 0.35), ("mech_spring", (0.30, 0.36, 0.45, 1), 0.8, 0.35),
        ("mech_seal", (0.55, 0.10, 0.06, 1), 0.0, 0.6), ("mech_rubber", (0.025, 0.025, 0.025, 1), 0.0, 0.8), ("mech_white", (0.75, 0.73, 0.66, 1), 0.0, 0.5),
        ("mech_card", (0.80, 0.62, 0.22, 1), 0.0, 0.8), ("mech_magnet", (0.13, 0.13, 0.16, 1), 0.3, 0.6), ("mech_foam", (0.45, 0.42, 0.33, 1), 0.0, 0.95),
        ("mech_black", (0.02, 0.02, 0.022, 1), 0.0, 0.55), ("mech_copper", (0.70, 0.30, 0.13, 1), 0.85, 0.3), ("mech_brass", (0.66, 0.48, 0.17, 1), 0.85, 0.3)):
    k.add_material(nm, rgba, me, ro)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
MIR = Matrix.Diagonal((1, -1, 1, 1))
PARTS, MV = [], {}


def V(*a):
    return Vector(a)


def rad(a):
    return math.radians(a)


# =============================================================================================
# surroundings and helpers
# =============================================================================================
def surroundings():
    """The assembled car as it is on disk, renamed ctx_*. Parts that this script made in an earlier run are swapped for the originals."""
    for o in list(bpy.data.objects):                # start-up cube, lamp, camera
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(next((a[5:] for a in ARGS if a.startswith("base=")), os.path.join(k.ROOT, "lada2112.blend")), link=False) as (src, dst):
        dst.collections = [s for s in c.SYSTEMS if s in src.collections]
    for col in dst.collections:
        col.name = "ctx_" + col.name
        for o in col.all_objects:
            o.name = "ctx_" + o.name
        bpy.context.scene.collection.children.link(col)
    for o in bpy.data.objects:                      # an empty of the same file may come along without a collection
        if not o.name.startswith("ctx_"):
            o.name = "ctx_" + o.name
    own = [o for o in bpy.data.objects if o.get("Mechanism")]
    want = {o.name[4:] for o in own}
    for o in own:
        bpy.data.objects.remove(o)
    for f in ("Internals", "Interior", "Bay", "Chassis", "Powertrain", "Body"):          # add-ons first: they win in assemble.py
        if want:
            with bpy.data.libraries.load(os.path.join(k.ROOT, "parts", f + "_L3.blend"), link=False) as (src, dst):
                dst.objects = [n for n in src.objects if n in want]
            for o in dst.objects:
                base = o.name.split(".")[0]
                want.discard(base)
                bpy.context.view_layer.update()
                o.name = "ctx_" + base
                bpy.data.collections["ctx_" + o.get("system", "Engine")].objects.link(o)
    for o in list(bpy.data.objects):                # parents that came along with them
        if not o.name.startswith("ctx_"):
            twin = bpy.data.objects.get("ctx_" + o.name.split(".")[0])
            for ch in list(o.children):
                inv = ch.matrix_parent_inverse.copy()             # setting the parent clears it
                ch.parent = twin
                ch.matrix_parent_inverse = inv
            bpy.data.objects.remove(o)
    bpy.context.view_layer.update()


def CTX_(name):
    return bpy.data.objects["ctx_" + name]


def world_bm(name):
    o = bpy.data.objects["ctx_" + name]
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bm.faces.index_update()
    return bm


def islands(bm):
    seen, out = set(), []
    for v in bm.verts:
        if v in seen:
            continue
        stack, comp = [v], []
        seen.add(v)
        while stack:
            a = stack.pop()
            comp.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b not in seen:
                    seen.add(b)
                    stack.append(b)
        out.append(comp)
    return out


class Part(k.Part):
    def __init__(self, name, system, src, note, faults="", check=""):
        super().__init__(name, system, 3, SRC.get(src, src), note, (faults + (" How to check: " + check if check else "")).strip())

    def keep(self, old, drop, inv=None, only=None, uncap=False):
        """Take over the outer shape of an existing part without the loose pieces for which drop(lo, hi) is true (only=True: just
        those pieces). inv = frame to work in; the caller transforms the whole part back."""
        o = bpy.data.objects["ctx_" + old]
        bm = world_bm(old)
        if inv:
            bm.transform(inv)
        gone = []
        for comp in islands(bm):
            q = [v.co for v in comp]
            lo, hi = (V(*[f(p[i] for p in q) for i in range(3)]) for f in (min, max))
            if bool(drop(lo, hi)) != bool(only):
                gone += comp
        assert gone and len(gone) < len(bm.verts), ("wrong selection", self.name, old, len(gone), len(bm.verts))
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
        if uncap:
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 12], context="FACES_ONLY")
        base = len(self.mats)
        for m in o.data.materials:
            self.mats.append(m)
        for f in bm.faces:
            f.material_index += base
        me = bpy.data.meshes.new("tmp")
        bm.to_mesh(me)
        bm.free()
        self.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        for key in ("note", "faults"):
            if not getattr(self, key):
                setattr(self, key, o.get(key, ""))
        self.source = o.get("source", "") + "; inside: " + self.source
        return self

    def ring(self, p0, axis, ro, ri, h0, h1, mat, seg=28):
        return self.lathe(p0, axis, [(ri, h0), (ro, h0), (ro, h1), (ri, h1)], mat, seg, True)

    def coil(self, p0, p1, r, wire, turns, mat="mech_spring", n=14, seg=6, r1=None):
        """Compression spring: closed end coils, axis p0 -> p1."""
        p0, p1 = V(*p0), V(*p1)
        d = p1 - p0
        L, m = d.length, k.frame(d)
        pts, N = [], int(n * turns)
        for i in range(N + 1):
            t = turns * i / N
            e = 0.75
            z = wire * 1.05 * t if t < e else (L - wire * 1.05 * (turns - t) if t > turns - e else
                                                wire * 1.05 * e + (L - 2 * wire * 1.05 * e) * (t - e) / (turns - 2 * e))
            z = wire / 2 + z * (L - wire) / L
            rr = r + ((r1 - r) * i / N if r1 else 0)
            pts.append(p0 + m @ V(rr * math.cos(2 * math.pi * t), rr * math.sin(2 * math.pi * t), z))
        return self.tube(pts, wire / 2, mat, seg=seg, smooth=False)

    def gear(self, o, axis, up, pts, h0, h1, mat, hole=0.0, seg=18):
        """Extruded outline of a toothed wheel [(angle, radius)], angle 0 = up."""
        out = [(r * math.cos(a), r * math.sin(a)) for a, r in pts]
        holes = [[(hole * math.cos(2 * math.pi * i / seg), hole * math.sin(2 * math.pi * i / seg)) for i in range(seg)]] if hole else ()
        return self.extrude(out, V(*o) + V(*axis).normalized() * h0, axis, h1 - h0, mat, up=up, holes=holes)

    def done(self, mover="fixed", mirror=False):
        if mirror:
            bmesh.ops.transform(self.bm, matrix=MIR, verts=self.bm.verts)
            bmesh.ops.reverse_faces(self.bm, faces=self.bm.faces[:])
        o = super().done()
        o["Mechanism"] = mover
        PARTS.append(o)
        return o


def teeth(z, rp, ra, rf, fill=0.48, tip=0.45, phase=0.0):
    """Simple tooth outline [(angle, radius)]; tooth 0 centred on angle 0."""
    out = []
    p = 2 * math.pi / z
    for i in range(z):
        a = p * (i + phase)
        for f, r in ((-fill * 0.72, rf), (-fill * 0.5, rp), (-fill * 0.5 * tip, ra), (fill * 0.5 * tip, ra), (fill * 0.5, rp), (fill * 0.72, rf)):
            out.append((a + f * p, r))
    return out


def boolean(base, op, other):
    """Exact mesh boolean of two bmeshes; both are used up."""
    obs = []
    for bm in (base, other):
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new("b")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("b", me)
        bpy.context.scene.collection.objects.link(ob)
        obs.append(ob)
    md = obs[0].modifiers.new("b", "BOOLEAN")
    md.operation, md.object, md.solver = op, obs[1], "EXACT"
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(obs[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
    out = bmesh.new()
    out.from_mesh(me)
    for ob in obs:
        d = ob.data
        bpy.data.objects.remove(ob)
        bpy.data.meshes.remove(d)
    bpy.data.meshes.remove(me)
    bmesh.ops.remove_doubles(out, verts=out.verts, dist=1e-6)
    return out


def bcyl(p0, p1, r, seg=32, r2=None):
    p0, p1 = V(*p0), V(*p1)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=(p1 - p0).length)
    bm.transform(Matrix.Translation((p0 + p1) / 2) @ k.frame(p1 - p0).to_4x4())
    return bm


def bbox(center, size):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    bmesh.ops.translate(bm, vec=center, verts=bm.verts)
    return bm


# --- movers ---------------------------------------------------------------------------------------
def rot(p, axis, deg):
    p = V(*p)
    return Matrix.Translation(p) @ Matrix.Rotation(rad(deg), 4, V(*axis).normalized()) @ Matrix.Translation(-p)


def slide(axis, d):
    return Matrix.Translation(V(*axis).normalized() * d)


def between(a, b, a2, b2, stretch=True):
    """Rest segment a-b goes to a2-b2: shift, smallest turn and (stretch) scale along it."""
    a, b, a2, b2 = (V(*q) for q in (a, b, a2, b2))
    u, w = b - a, b2 - a2
    q = u.rotation_difference(w).to_matrix().to_4x4()
    s = Matrix.Scale(w.length / u.length, 4, u.normalized()) if stretch else Matrix()
    return Matrix.Translation(a2) @ q @ s @ Matrix.Translation(-a)


REST = {"brake": 0.0, "wear_in": 0.0, "wear_out": 0.0, "wear_shoe": 0.0, "hand": 0.0, "steer": 0.0, "FL": 0.0, "FR": 0.0, "RL": 0.0, "RR": 0.0, "oil": 0.0, "filter": 0.0,
        "fuel": 0.5, "start": 0.0, "turn": 0.0, "wipe": 0.0, "flap": 0.0, "horn": 0.0, "reg": 0.0}
S = dict(REST)


def r_(v, n=5):
    if isinstance(v, (Vector, tuple, list)):
        return [r_(q, n) for q in v]
    return round(v, n) + 0.0 if isinstance(v, float) else v


def mover(name, group, kind, parts, driver, formula, fn, parent=None, basis="estimate", **data):
    """kind: rotate | slide | stretch (between two points, scaled) | aim (between two points, stiff) | rigid."""
    MV[name] = {"group": group, "type": kind, "parts": parts, "parent": parent, **{q: r_(v) for q, v in data.items()}, "driver": driver, "formula": formula, "basis": basis, "fn": fn}


def pose(name):
    m = MV[name]
    up = pose(m["parent"]) if m["parent"] in MV else Matrix()
    return up @ m["fn"]()


surroundings()
GROUPS = {}


def group(name):
    def deco(f):
        GROUPS[name] = f
        return f
    return deco


# =============================================================================================
# 1 BRAKES
# =============================================================================================
A = V(0, 0.265, 0.818)                                # axis of booster and master cylinder, runs along X
BALL = V(-0.2600, 0.265, 0.818)                       # ball of the push rod in the plunger of the booster valve
PIN0, PEDP = V(-0.548, 0.265, 0.730), V(-0.544, 0.265, 0.760)     # pin of the push rod, pivot of Pedal_brake (Interior_L3)
PEDAL = -12.0                                         # full pedal angle of the model, deg about +Y
RODL = (BALL - PIN0).length
R, FY, HF, HR = 0.2916, 0.705, 0.740, 0.725
DI, DO, RD = HF - 0.0425, HF - 0.0425 + 0.012, 0.1195
RX, RY = -2.492, 0.690
OPEN, SHY = HR - 0.0675, HR - 0.0755
CYLY, WEBY, LY = SHY + 0.019, OPEN + 0.025, OPEN + 0.0205
CZW = R + 0.080
TH = rad(7)
E_R, E_T = V(math.cos(TH), 0, math.sin(TH)), V(-math.sin(TH), 0, math.cos(TH))
CAL = Matrix(((E_R.x, -E_T.x, 0, 0), (0, 0, 1, 0), (E_R.z, -E_T.z, 0, R), (0, 0, 0, 1)))
LEV_TOP = V(RX - 0.035, LY, R + 0.0535)
REG, RR_ = V(-1.839, 0.555, 0.365), 0.0185
RF, RB_ = REG.x + 0.052, REG.x - 0.052
XL = RF + 0.010 + 0.0021
HBP = V(-1.500, 0, 0.440)
EQ, HS, BX = V(-1.655, -0.060, 0.183), 0.034, -1.722
SHK = V(-2.085, 0.628, 0.3260)
ADJ = 0.0014                                          # free travel of the wheel cylinder piston in the split ring


def pin_now():
    return rot(PEDP, Y, PEDAL * S["brake"]) @ PIN0


def x_plunger():
    p = pin_now()
    return p.x + math.sqrt(RODL ** 2 - (BALL.z - p.z) ** 2) - BALL.x


def x_booster():
    return max(0.0, x_plunger() - 0.0007 * min(1, S["brake"] * 4))


def shoe_deg():
    return math.degrees(ADJ * 0.55 * S["brake"] / 0.160)


@group("brakes")
def brakes():
    ax = lambda x: V(x, A.y, A.z)
    # --- master cylinder
    P = Part("Brake_master_cylinder", "Brakes", "master", "", "")
    P.keep("Brake_master_cylinder", lambda lo, hi: lo.y < A.y + 1e-4 and hi.y > A.y - 1e-4 and lo.z < A.z + 0.001 and hi.z > A.z and lo.x < -0.0005)
    cast = P.mats[0]
    P.lathe(ax(-0.171), X, [(0.0104, 0), (0.026, 0), (0.026, 0.008), (0.020, 0.012), (0.0195, 0.060), (0.0215, 0.062), (0.0215, 0.075), (0.0195, 0.077), (0.0195, 0.125),
                            (0.0225, 0.128), (0.0225, 0.168), (0.019, 0.1712), (0.0104, 0.1712)], cast, 32, True)
    ell = k.round_poly([(-0.017, -0.050), (-0.017, 0.050), (0.017, 0.050), (0.017, -0.050)], 0.004, 3)
    P.extrude(ell, ax(-0.171), X, 0.010, cast, up=Z, holes=[[(0.0165 * math.cos(2 * math.pi * i / 28), 0.0165 * math.sin(2 * math.pi * i / 28)) for i in range(28)]])
    for x in (-0.067, 0.000):
        for s in (-1, 1):
            q = V(x, A.y, 0.820)
            P.cyl(q + Y * s * 0.0135, q + Y * s * 0.026, 0.0125, cast, seg=20)
            P.cyl(q + Y * s * 0.0255, q + Y * s * 0.0340, 0.0065, "alu_dirty", seg=6)
    for x in (-0.0540, -0.1240):                       # stop screws from below, their ends sit in the grooves of the pistons
        P.cyl(V(x, A.y, A.z - 0.0085), V(x, A.y, A.z - 0.024), 0.0013, "mech_steel", seg=10)
        P.cyl(V(x, A.y, A.z - 0.0235), V(x, A.y, A.z - 0.0280), 0.0055, "mech_zinc", seg=6)
    P.done()
    P = Part("Piston_master_front", "Brakes", "master", "front, floating piston of the master cylinder: right front and left rear brake. The groove round it takes the stop screw; "
             "the high pressure ring at its front end closes the compensation gap as soon as it moves", "Swollen or worn rings: pedal sinks slowly.", "hold the pedal for a minute, it must not sink.")
    P.lathe(ax(-0.0640), X, [(0, 0), (0.0101, 0), (0.0101, 0.0015), (0.0082, 0.0015), (0.0082, 0.0055), (0.0101, 0.0055), (0.0101, 0.0057), (0.0072, 0.0058), (0.0072, 0.0125), (0.0101, 0.0128),
                             (0.0101, 0.0155), (0.0080, 0.0155), (0.0080, 0.0200), (0.0045, 0.0200), (0.0045, 0.0230), (0, 0.0230)], "mech_alu", 28)
    P.ring(ax(-0.0640), X, 0.01028, 0.0083, 0.0018, 0.0052, "mech_seal", 24)
    P.ring(ax(-0.0640), X, 0.01028, 0.0081, 0.0158, 0.0196, "mech_seal", 24)
    P.ring(ax(-0.0640), X, 0.0092, 0.0046, 0.0201, 0.0211, "mech_steel", 24)
    P.done("master_front")
    P = Part("Piston_master_rear", "Brakes", "master", "rear piston, pushed by the rod of the booster: left front and right rear brake", "Leaking rear ring: fluid runs unseen into the booster.",
             "undo the two nuts and look behind the cylinder: it must be dry.")
    P.lathe(ax(-0.1700), X, [(0, 0.0095), (0.0050, 0.0080), (0.0060, 0), (0.0101, 0), (0.0101, 0.008), (0.0082, 0.008), (0.0082, 0.012), (0.0101, 0.012), (0.0101, 0.0365), (0.0072, 0.0370), (0.0072, 0.0520),
                             (0.0101, 0.0525), (0.0101, 0.0535), (0.0080, 0.0535), (0.0080, 0.0580), (0.0045, 0.0580), (0.0045, 0.0610), (0, 0.0610)], "mech_alu", 28)
    P.ring(ax(-0.1700), X, 0.01028, 0.0083, 0.0083, 0.0117, "mech_seal", 24)
    P.ring(ax(-0.1700), X, 0.01028, 0.0081, 0.0538, 0.0576, "mech_seal", 24)
    P.ring(ax(-0.1700), X, 0.0092, 0.0046, 0.0581, 0.0591, "mech_steel", 24)
    P.done("master_rear")
    P = Part("Spring_master_front", "Brakes", "master", "return spring of the front piston")
    P.coil(ax(-0.0428), ax(-0.0004), 0.0078, 0.0014, 8)
    P.done("master_spring_front")
    P = Part("Spring_master_rear", "Brakes", "master", "return spring between the two pistons")
    P.coil(ax(-0.1108), ax(-0.0642), 0.0078, 0.0014, 8)
    P.done("master_spring_rear")
    # --- booster
    P = Part("Brake_booster", "Brakes", "booster", "", "")
    P.keep("Brake_booster", lambda lo, hi: hi.y - lo.y > 0.15)
    blk = P.mats[0]
    out = [(0.0215, 0), (0.060, 0), (0.066, 0.004), (0.098, 0.014), (0.1045, 0.028), (0.1050, 0.058), (0.1100, 0.0605), (0.1100, 0.0680), (0.1050, 0.0705), (0.1000, 0.084), (0.086, 0.100),
           (0.046, 0.112), (0.042, 0.1185), (0.0268, 0.1185)]
    inn = [(0.0268, 0.1170), (0.0405, 0.1170), (0.0445, 0.1105), (0.0850, 0.0985), (0.0985, 0.083), (0.1035, 0.0700), (0.1035, 0.0672), (0.1035, 0.0610), (0.1035, 0.058), (0.1030, 0.0283),
           (0.0970, 0.0152), (0.0655, 0.0055), (0.0595, 0.0015), (0.0215, 0.0015)]
    P.lathe(ax(-0.289), X, out + inn, blk, 56, True)
    for s in (-1, 1):                                  # two long studs, they also guide the valve body
        q = ax(-0.2875) + Y * s * 0.041
        P.cyl(q, q + X * 0.115, 0.0036, "mech_zinc", seg=12)
    P.done()
    P = Part("Booster_diaphragm", "Brakes", "booster", "rubber diaphragm, clamped in the crimped joint; vacuum in front of it, air behind it when the pedal is pressed. Stretches along X while it rolls forward",
             "Torn: hard pedal, hissing, high idle.", "press the pedal 5 times with the engine off, hold it, start the engine: it must sink a little.")
    P.lathe(ax(-0.2240), X, [(0.1032, 0.0018), (0.1032, -0.0015), (0.1010, -0.0200), (0.0985, -0.0380), (0.0930, -0.0485), (0.0850, -0.0515), (0.0850, -0.0500), (0.0922, -0.0470), (0.0970, -0.0370),
                             (0.0993, -0.0200), (0.1012, -0.0015), (0.1012, 0.0018)], "mech_rubber", 48, True)
    P.done("booster_diaphragm")
    P = Part("Booster_valve_body", "Brakes", "booster", "plastic valve body with the steel diaphragm plate; its tail slides in the seal of the cover. Holds the poppet valve and the rubber buffer that gives the pedal its feel",
             "Leaking seal at the tail: hissing under the dashboard.")
    prof = [(0.0170, 0.0008), (0.0205, 0.0008), (0.0205, 0.0060), (0.0330, 0.0070), (0.0330, 0.0150), (0.0240, 0.0170), (0.0240, 0.0290), (0.0115, 0.0310), (0.0115, 0.0275), (0.0100, 0.0275), (0.0100, 0.0220), (0.0170, 0.0220)]
    P.lathe(ax(-0.289), X, prof, "mech_white", 32, True)
    arc = lambda cy, r, n=14: [(r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    circ = [(0.0845 * math.cos(2 * math.pi * i / 48), 0.0845 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
    P.extrude(circ, ax(-0.2755), X, 0.0012, "mech_steel", up=Z, holes=[arc(0, 0.0335, 32), arc(0.041, 0.0065), arc(-0.041, 0.0065)])
    P.ring(ax(-0.289), X, 0.0112, 0.0055, 0.0277, 0.0308, "mech_rubber", 24)       # buffer
    P.done("booster_body")
    P = Part("Booster_valve_plunger", "Brakes", "booster", "plunger in which the ball of the pedal rod is staked, with the rubber poppet valve behind it. It runs ahead of the valve body by a hair: that opens the air way")
    P.lathe(ax(-0.289), X, [(0, 0.0272), (0.0095, 0.0272), (0.0095, 0.0225), (0.0062, 0.0222)] + [(0.0060, 0.0252), (0.0062, 0.0265), (0, 0.0266)], "mech_steel", 24)
    P.ring(ax(-0.289), X, 0.0160, 0.0105, 0.0190, 0.0212, "mech_rubber", 24)
    P.ring(ax(-0.289), X, 0.0163, 0.0120, 0.0020, 0.0080, "mech_foam", 24)          # air filter
    P.coil(ax(-0.2805), ax(-0.2705), 0.0143, 0.0009, 4)
    P.done("booster_plunger")
    P = Part("Rod_booster_master", "Brakes", "booster", "rod from the booster to the rear piston of the master cylinder; its ball-headed bolt sets the clearance (1.25 minus 0.2 mm)", "Set too long: the brakes drag when hot.")
    P.lathe(ax(-0.2575), X, [(0, 0), (0.0100, 0), (0.0100, 0.0030), (0.0050, 0.0040), (0.0050, 0.0800), (0.0040, 0.0805), (0.0040, 0.0930), (0.0030, 0.0955), (0, 0.0962)], "mech_steel", 20)
    P.done("booster_body")
    P = Part("Spring_booster", "Brakes", "booster", "return spring of the diaphragm")
    P.coil(ax(-0.2735), ax(-0.1735), 0.0285, 0.0032, 5, n=16, r1=0.0345)
    P.done("booster_spring")
    P = Part("Boots_booster_studs", "Brakes", "booster", "rubber bellows that seal the valve body on the two studs")
    for s in (-1, 1):
        q = ax(-0.2740) + Y * s * 0.041
        P.lathe(q, X, [(0.0060, 0), (0.0090, 0)] + [((0.0068 if i % 2 else 0.0098), 0.003 + 0.0045 * i) for i in range(9)] + [(0.0055, 0.0420), (0.0040, 0.0420), (0.0040, 0.0390)]
                + [((0.0056 if i % 2 else 0.0086), 0.003 + 0.0045 * i) for i in range(8, -1, -1)], "mech_rubber", 18, True)
    P.done("booster_boots")
    P = Part("Pushrod_brake_pedal", "Brakes", "booster", "rod from the pin of the brake pedal (Pedal_brake, Interior_L3) to the plunger of the booster",
             "Worn clevis pin or bush: click at the start of the pedal travel. Rod set too long: the brakes drag and heat up.", "free play by hand 3-5 mm.")
    d = (BALL - PIN0).normalized()
    P.cyl(PIN0, BALL, 0.0048, "mech_zinc", seg=14)
    P.ball(BALL, 0.0056, "mech_steel", seg=16)
    P.cyl(PIN0 + d * 0.022, PIN0 + d * 0.030, 0.0085, "mech_zinc", seg=6)
    P.cyl(PIN0 - d * 0.002, PIN0 + d * 0.022, 0.0075, "mech_zinc", seg=16)
    P.done("brake_pushrod")
    P = Part("Boot_booster_tail", "Brakes", "booster", "rubber boot over the push rod at the cover of the booster", "Missing boot: dust in the air filter of the booster.")
    q0, q1 = BALL - d * 0.0315, BALL - d * 0.0800
    P.corrugated([q0, q0.lerp(q1, 0.5), q1], 0.0195, "mech_rubber", 0.008, 0.004, 20)
    P.done("booster_tail_boot")

    # --- front caliper: hollow cylinder, seal, piston as a cup
    rc = RD - 0.033
    for sfx, sg in (("FL", 1), ("FR", -1)):
        P = Part("Cylinder_caliper_" + sfx, "Brakes", "caliper", "", "")
        axis = CAL @ V(rc, 0, 0.65)
        P.keep("Cylinder_caliper_FL", lambda lo, hi: lo.x < axis.x - 0.004 and hi.x > axis.x + 0.004 and lo.z < axis.z - 0.004 and hi.z > axis.z + 0.004 and hi.y - lo.y > 0.002 and hi.z - lo.z > 0.030)
        alu = P.mats[0]
        me = bpy.data.meshes.new("t")
        t = Part("t", "Brakes", "", "")
        t.mats = [alu]
        t.lathe((rc, 0, 0), (0, 0, 1), [(0, 0.6220), (0.0215, 0.6220), (0.0290, 0.6280), (0.0300, 0.6340), (0.0300, DI - 0.0225), (0.0242, DI - 0.0225),
                                                 (0.0242, 0.6718), (0.0262, 0.6716), (0.0262, 0.6682), (0.0242, 0.6680), (0.0242, 0.6330), (0, 0.6330)], alu, 40)
        for s in (-1, 1):
            t.extrude(k.round_poly([(rc - 0.012, s * 0.0285), (rc + 0.024, s * 0.0285), (rc + 0.024, s * 0.050), (rc - 0.012, s * 0.050)][::s], 0.006), (0, 0, 0.6330), (0, 0, 1), 0.0085, alu, up=X, bevel=0.0010)
        t.transform(CAL)
        t.bm.to_mesh(me)
        t.bm.free()
        P.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
        P.done("caliper_slide_" + sfx, mirror=sg < 0)
        P = Part("Seal_piston_caliper_" + sfx, "Brakes", "caliper", "square rubber ring in the groove of the cylinder: it twists when the piston moves out and pulls it back about 0.15 mm afterwards - the only return spring of a disc brake",
                 "Hard or swollen: the pads stay on, the wheel runs hot.", "lift the car, press and release the pedal: the wheel must turn freely at once.")
        P.lathe((rc, 0, 0), (0, 0, 1), [(0.02405, 0.6684), (0.0260, 0.6686), (0.0260, 0.6712), (0.02405, 0.6714)], "mech_seal", 32, True)
        P.transform(CAL)
        P.done("caliper_slide_" + sfx, mirror=sg < 0)
        P = Part("Piston_caliper_" + sfx, "Brakes", "caliper", "hollow steel piston 48 mm; fluid behind it pushes it against the inner pad", "Pits and rust under a torn boot: the piston seizes, the inner pad wears first and the wheel runs hot.",
                 "push the piston back with a clamp before fitting new pads (watch the reservoir level).")
        P.lathe((rc, 0, 0), (0, 0, 1), [(0, 0.6400), (0.0225, 0.6400), (0.0239, 0.6415), (0.0239, DI - 0.0210), (0.0230, DI - 0.0205), (0.0230, DI - 0.0190), (0.0239, DI - 0.0185), (0.0239, DI - 0.0172), (0.0195, DI - 0.0172), (0.0195, 0.6450), (0, 0.6450)],
                "chrome", 36)
        P.transform(CAL)
        P.done("caliper_piston_" + sfx, mirror=sg < 0)
        P = Part("Boot_piston_caliper_" + sfx, "Brakes", "caliper", "dust boot between cylinder and piston, held by a wire ring", "Torn: water gets to the piston.", "turn the wheel to full lock and look behind the disc.")
        P.lathe((rc, 0, 0), (0, 0, 1), [(0.0298, DI - 0.0224), (0.0298, DI - 0.0214), (0.0270, DI - 0.0210), (0.0285, DI - 0.0202), (0.0240, DI - 0.0194), (0.0240, DI - 0.0201), (0.0268, DI - 0.0208), (0.0255, DI - 0.0220)], "mech_rubber", 32, True)
        P.transform(CAL)
        P.done("caliper_boot_" + sfx, mirror=sg < 0)

    # --- rear wheel cylinder
    for sfx, sg in (("RL", 1), ("RR", -1)):
        o = V(RX, CYLY, CZW)
        P = Part("Brake_wheel_cylinder_" + sfx, "Brakes", "drum", "", "")
        P.keep("Brake_wheel_cylinder_RL", lambda lo, hi: abs((lo.y + hi.y) / 2 - CYLY) < 0.003 and hi.x - lo.x > 0.040 and hi.y - lo.y > 0.020 and abs((lo.z + hi.z) / 2 - CZW) < 0.001 or hi.x - lo.x > 0.040 and hi.z - lo.z > 0.030)
        P.lathe(o - X * 0.024, X, [(0.01034, 0), (0.0135, 0), (0.0135, 0.048), (0.01034, 0.048)], "mech_iron", 28, True)
        P.box((RX, SHY + 0.0030, CZW - 0.004), (0.042, 0.0055, 0.034), "mech_iron", bevel=0.0015)
        P.done("arm_" + sfx[1], mirror=sg < 0)
        for lbl, s in (("front", 1), ("rear", -1)):
            u = X * s
            P = Part(f"Piston_wheel_cylinder_{lbl}_{sfx}", "Brakes", "drum", "piston 20.64 mm of the wheel cylinder with its thrust screw, seal and the slotted stop that takes the end of the shoe web. (The web of the model stands 14 mm outside the "
                     "cylinder axis, so the stop is drawn as an offset lug)", "Rusted piston: no self-adjustment, long pedal and handbrake travel.", "lift the edge of the rubber boot: damp = leaking.")
            P.lathe(o, u, [(0, 0.0072), (0.0085, 0.0072), (0.0085, 0.0084), (0.0045, 0.0085), (0.0045, 0.0130), (0.0085, 0.0131), (0.0085, 0.0146), (0.0101, 0.0148), (0.0101, 0.0245), (0.0080, 0.0250), (0.0080, 0.0300), (0, 0.0300)], "mech_steel", 24)
            P.lathe(o, u, [(0.0020, 0.0042), (0.01025, 0.0038), (0.01025, 0.0052), (0.0085, 0.0070), (0.0020, 0.0070)], "mech_seal", 24, True)
            P.ring(o, u, 0.0090, 0.0010, 0.0034, 0.0041, "mech_steel", 20)
            P.box(o + u * 0.0318 + Y * 0.0045, (0.0040, 0.0260, 0.0075), "mech_steel", bevel=0.0006)                    # lug to the plane of the web
            for yy in (WEBY - 0.0038, WEBY + 0.0038):
                P.box(V(o.x, yy, o.z) + u * 0.0350, (0.0034, 0.0026, 0.0070), "mech_steel", bevel=0.0004)
            P.done(f"wheel_piston_{lbl}_{sfx}", mirror=sg < 0)
            P = Part(f"Ring_adjuster_{lbl}_{sfx}", "Brakes", "drum", "split thrust ring, pressed into the bore with a grip of at least 35 kgf. The screw of the piston has 1.25-1.65 mm of play in it; once the lining is worn by more, the piston drags "
                     "the ring outwards for good: the brake has adjusted itself", "Seized ring: long pedal travel, weak handbrake.", "with the drum off the pistons must not be pushed back by hand, only turned in with pliers.")
            n = 26
            g = 0.16
            arcp = lambda r: [(r * math.cos(g + (2 * math.pi - 2 * g) * i / n), r * math.sin(g + (2 * math.pi - 2 * g) * i / n)) for i in range(n + 1)]
            P.extrude(arcp(0.01031) + arcp(0.0056)[::-1], o + u * 0.0098, u, 0.0031, "mech_brass", up=-Z)
            P.done(f"adjuster_ring_{lbl}_{sfx}", mirror=sg < 0)
        P = Part("Spring_wheel_cylinder_" + sfx, "Brakes", "drum", "light spring that keeps both seals pressed on their pistons")
        P.coil(o - X * 0.0034, o + X * 0.0034, 0.0070, 0.0009, 3)
        P.done("wheel_cylinder_spring_" + sfx, mirror=sg < 0)

    # --- pressure regulator and its lever
    P = Part("Regulator_pressure_rear_brake", "Brakes", "regulator", "", "")
    P.keep("Regulator_pressure_rear_brake", lambda lo, hi: lo.y < REG.y - 0.002 and hi.y > REG.y + 0.002 and lo.z < REG.z - 0.002 and hi.z > REG.z + 0.002)
    q = V(RB_, REG.y, REG.z)
    P.lathe(q, X, [(0.0095, 0.004), (0.0060, 0.0040), (0.0060, 0), (RR_ - 0.003, 0), (RR_ - 0.001, 0.002), (RR_ - 0.001, 0.020), (RR_, 0.022), (RR_, 0.080), (RR_ - 0.003, 0.084), (RR_ - 0.003, 0.104), (0.0062, 0.104), (0.0062, 0.092), (0.0095, 0.092)],
            "mech_dark", 32, True)
    P.lathe(q, X, [(0, -0.010), (0.0121, -0.010), (0.0121, -0.0002), (0.0058, -0.0002), (0.0058, 0.0060), (0.0088, 0.0060), (0.0088, 0.0062), (0, 0.0062)], "mech_zinc", 6)
    P.lathe(V(RF - 0.001, REG.y, REG.z), X, [(0.0130, 0.0012), (0.0125, 0.003), (0.0085, 0.005), (0.0063, 0.007), (0.0063, 0.006), (0.0080, 0.004), (0.0110, 0.0012)], "mech_rubber", 20, True)
    P.ring(q, X, 0.0094, 0.0034, 0.0255, 0.0285, "mech_brass", 24)                  # valve seat
    P.ring(q, X, 0.0094, 0.0033, 0.0370, 0.0420, "mech_brass", 24)                  # sleeve of the pusher
    P.ring(q, X, 0.0094, 0.0033, 0.0345, 0.0368, "mech_seal", 24)
    P.ring(q, X, 0.0094, 0.0061, 0.0620, 0.0655, "mech_seal", 24)                   # seal of the piston head
    P.ring(q, X, 0.0094, 0.0061, 0.0850, 0.0918, "mech_brass", 24)                  # piston bushing
    P.ring(q, X, 0.0094, 0.0061, 0.0825, 0.0848, "mech_seal", 24)
    P.coil(q + X * 0.0660, q + X * 0.0822, 0.0078, 0.0011, 5)
    P.done()
    P = Part("Piston_regulator", "Brakes", "regulator", "stepped piston of the pressure regulator. Fluid pushes it out against the lever; when gap K closes, the pressure in the rear brakes rises more slowly than in the front",
             "Seized: the rear brakes do nothing or lock early.", "helper presses the pedal hard with the car on its wheels: the piston must move 1-2 mm out against the lever.")
    P.lathe(q, X, [(0, 0.0480), (0.0040, 0.0480), (0.0040, 0.0510), (0.0080, 0.0520), (0.0080, 0.0600), (0.0058, 0.0603), (0.0058, 0.1140), (0, 0.1140)], "mech_steel", 24)
    P.done("regulator_piston")
    P = Part("Valve_regulator", "Brakes", "regulator", "rubber-metal valve with its pusher: follows the piston and closes the way to the left rear brake after 1.3-1.7 mm (gap H)")
    P.lathe(q, X, [(0, 0.0190), (0.0062, 0.0190), (0.0062, 0.0240), (0.0024, 0.0240), (0.0024, 0.0290), (0.0031, 0.0290), (0.0031, 0.0479), (0, 0.0479)], "mech_steel", 20)
    P.ring(q, X, 0.0064, 0.0025, 0.0230, 0.0241, "mech_seal", 20)
    P.done("regulator_valve")
    P = Part("Spring_valve_regulator", "Brakes", "regulator", "spring of the regulator valve")
    P.coil(q + X * 0.0063, q + X * 0.0189, 0.0050, 0.0009, 5)
    P.done("regulator_valve_spring")
    zinc = lambda lo, hi: lo.x > XL - 0.0005 and hi.x < XL + 0.0045 and hi.z - lo.z > 0.040
    P = Part("Spring_lever_regulator", "Brakes", "regulator", "lever plate in front of the regulator piston (the elastic rod, the fork and the shackle are parts of their own: Rod_lever_regulator, Fork_lever_regulator, Shackle_regulator)", "")
    P.keep("Spring_lever_regulator", zinc, only=True)
    P.done("regulator_lever")
    P = Part("Rod_lever_regulator", "Brakes", "regulator", "elastic rod from the lever plate back to the shackle on the left rear arm: the lower the rear sits, the harder it presses the lever on the piston",
             "Broken or unhooked: the regulator stays in the empty-car position.", "press the rear down a few times: the rod must follow.")
    P.keep("Spring_lever_regulator", lambda lo, hi: hi.x - lo.x > 0.2, only=True)
    P.done("regulator_rod")
    P = Part("Shackle_regulator", "Brakes", "regulator", "shackle (earring) with clip and pin between the elastic rod and the lug on the rear arm", "Rusted pin: the regulator no longer follows the load.", "it must swing freely; grease the pin.")
    P.keep("Spring_lever_regulator", lambda lo, hi: hi.x < SHK.x + 0.03, only=True)
    P.done("regulator_shackle")
    P = Part("Fork_lever_regulator", "Brakes", "regulator", "fork with the pin of the lever, clamped under the front bolt of the regulator; moving it sets gap A")
    P.keep("Spring_lever_regulator", lambda lo, hi: zinc(lo, hi) or hi.x - lo.x > 0.2 or hi.x < SHK.x + 0.03)
    P.done()

    # --- handbrake: rod, equaliser, cable ends
    P = Part("Link_handbrake", "Brakes", "handbrake", "", "")
    lug = lambda lo, hi: hi.x - lo.x < 0.016 and hi.y - lo.y < 0.0025
    boot = lambda lo, hi: 0.034 < hi.x - lo.x < 0.06 and lo.x > -1.55 and hi.z < 0.41 and hi.y - lo.y > 0.03
    P.keep("Link_handbrake", lambda lo, hi: lug(lo, hi) or boot(lo, hi))
    P.done("handbrake_equaliser")
    P = Part("Lugs_handbrake_lever", "Brakes", "handbrake", "two lugs under the pivot of the handbrake lever; the pull rod hangs on a pin between them")
    P.keep("Link_handbrake", lug, only=True)
    P.done("handbrake_lever")
    P = Part("Boot_link_handbrake", "Brakes", "handbrake", "rubber boot where the pull rod goes through the tunnel", "Torn: water and noise in the cabin.")
    P.keep("Link_handbrake", boot, only=True)
    P.done()
    for sn, s in (("L", 1), ("R", -1)):
        end = lambda lo, hi: hi.x > EQ.x + 0.004
        P = Part("Cable_handbrake_" + sn, "Brakes", "handbrake", "", "")
        P.keep("Cable_handbrake_" + sn, end)
        P.done()
        P = Part("Cable_end_handbrake_" + sn, "Brakes", "handbrake", "bare front end of the handbrake cable with its end piece in the equaliser; slides with it", "Frayed strands at the end piece: replace both cables.")
        e = EQ + V(0.0120, -s * HS, 0)
        P.cyl(e - Z * 0.007, e + Z * 0.007, 0.0062, "mech_steel", seg=16)
        P.cyl(e, V(BX - 0.020, e.y, e.z), 0.0016, "mech_steel", seg=8)
        P.done("handbrake_equaliser")

    # --- movers
    G = "brakes"
    mover("brake_pedal", G, "rotate", ["Pedal_brake"], "brake pedal 0..1", "angle = -12 deg * pedal", lambda: rot(PEDP, Y, PEDAL * S["brake"]), pivot=PEDP, axis=Y, range_deg=[PEDAL, 0], basis="pivot and range of Interior_L3 (estimate)", reuse=True)
    mover("brake_pushrod", G, "aim", ["Pushrod_brake_pedal"], "pedal", "rear end a stays on the pin of brake_pedal, front end b slides along X: b.x = a.x + sqrt(L^2 - (b.z - a.z)^2)",
          lambda: between(PIN0, BALL, pin_now(), BALL + X * x_plunger(), False), a=PIN0, b=BALL, length=RODL, range_m=[0, 0.0064])
    mover("booster_plunger", G, "slide", ["Booster_valve_plunger"], "pedal", "x = b.x(pushrod) - b.x(rest)", lambda: slide(X, x_plunger()), axis=X, range_m=[0, 0.0064])
    mover("booster_body", G, "slide", ["Booster_valve_body", "Rod_booster_master"], "pedal and vacuum", "x = max(0, x_plunger - 0.0007 * min(1, 4 * pedal)). Without vacuum the same path, only the foot has to push harder",
          lambda: slide(X, x_booster()), axis=X, range_m=[0, 0.0057])
    mover("booster_diaphragm", G, "stretch", ["Booster_diaphragm"], "booster_body", "scale along X about the clamped rim: s = (0.0515 - x) / 0.0515",
          lambda: between(ax(-0.2240), ax(-0.2755), ax(-0.2240), ax(-0.2755 + x_booster())), a=ax(-0.2240), b=ax(-0.2755), b_moves_with="booster_body")
    mover("booster_spring", G, "stretch", ["Spring_booster"], "booster_body", "front end fixed, rear end moves with the body", lambda: between(ax(-0.1735), ax(-0.2735), ax(-0.1735), ax(-0.2735 + x_booster())),
          a=ax(-0.1735), b=ax(-0.2735), b_moves_with="booster_body")
    mover("booster_boots", G, "stretch", ["Boots_booster_studs"], "booster_body", "front end fixed, rear end moves with the body", lambda: between(ax(-0.2320), ax(-0.2740), ax(-0.2320), ax(-0.2740 + x_booster())),
          a=ax(-0.2320), b=ax(-0.2740), b_moves_with="booster_body")
    mover("booster_tail_boot", G, "stretch", ["Boot_booster_tail"], "pushrod", "front end fixed at the cover, rear end moves with the push rod", lambda: between(q0, q1, q0, pose("brake_pushrod") @ q1), a=q0, b=q1, b_moves_with="brake_pushrod")
    mover("master_rear", G, "slide", ["Piston_master_rear"], "booster_body", "x = x_booster (healthy). Rear circuit burst: it runs on until it touches the front piston, x up to 0.030 (the stop screw of the model only leaves room for the healthy stroke)",
          lambda: slide(X, x_booster()), axis=X, range_m=[0, 0.0057], failure_range_m=[0, 0.030], basis="layout sourced, stroke = pedal of the model")
    mover("master_front", G, "slide", ["Piston_master_front"], "fluid between the pistons", "x = 0.5 * x_master_rear (both circuits take the same amount of fluid). Front circuit burst: x up to 0.030",
          lambda: slide(X, 0.5 * x_booster()), axis=X, range_m=[0, 0.0029], failure_range_m=[0, 0.030])
    mover("master_spring_rear", G, "stretch", ["Spring_master_rear"], "both pistons", "between the pistons", lambda: between(ax(-0.1108), ax(-0.0642), ax(-0.1108 + x_booster()), ax(-0.0642 + 0.5 * x_booster())),
          a=ax(-0.1108), a_moves_with="master_rear", b=ax(-0.0642), b_moves_with="master_front")
    mover("master_spring_front", G, "stretch", ["Spring_master_front"], "front piston", "front end fixed", lambda: between(ax(-0.0004), ax(-0.0428), ax(-0.0004), ax(-0.0428 + 0.5 * x_booster())), a=ax(-0.0004), b=ax(-0.0428), b_moves_with="master_front")
    for sfx, sg in (("FL", 1), ("FR", -1)):
        out = Y * sg
        pa = CAL @ V(rc, 0, DI - 0.0224)
        pb = CAL @ V(rc, 0, DI - 0.0194)
        pa.y, pb.y = pa.y * sg, pb.y * sg
        inn_ = lambda: S["wear_in"]
        ou_ = lambda: S["wear_out"]
        mover("caliper_slide_" + sfx, G, "slide", ["Caliper_" + sfx, "Cylinder_caliper_" + sfx, "Seal_piston_caliper_" + sfx, "Brake_pad_outer_" + sfx], "brake pressure, wear of the outer pad",
              "d = wear_outer, towards the middle of the car. The pads are drawn touching the disc. Released brake: up to 0.00015 m back (too small to see; about 10 times more for show)",
              lambda out=out: slide(-out, ou_()), parent="steer_" + sfx, axis=-out, range_m=[-0.0015, 0.0105], lining_plane_y=sg * DO, lining_note="wear makes the lining thinner: move the vertices of the pad within 0.5 mm of this plane back by the wear, else the pad enters the disc", bracket_stays="Bracket_caliper_" + sfx + ", guide pins")
        mover("caliper_piston_" + sfx, G, "slide", ["Piston_caliper_" + sfx, "Brake_pad_inner_" + sfx], "brake pressure, wear of the inner pad", "d = wear_inner, outwards, measured from the bracket, not from the caliper; released: up to 0.00015 m back",
              lambda out=out: slide(out, inn_()), parent="steer_" + sfx, axis=out, range_m=[-0.0015, 0.0105], lining_plane_y=sg * DI, area_m2=1.8096e-3)
        mover("caliper_boot_" + sfx, G, "stretch", ["Boot_piston_caliper_" + sfx], "caliper_slide and caliper_piston", "a moves with the cylinder, b with the piston",
              lambda out=out, pa=pa, pb=pb: between(pa, pb, pa - out * ou_(), pb + out * inn_()), parent="steer_" + sfx, a=pa, a_moves_with="caliper_slide_" + sfx, b=pb, b_moves_with="caliper_piston_" + sfx)
    for sfx, sg in (("RL", 1), ("RR", -1)):
        o = V(RX, sg * CYLY, CZW)
        for lbl, s in (("front", 1), ("rear", -1)):
            foot = V(RX + s * 0.029, sg * WEBY, R - 0.080)
            mover(f"shoe_{lbl}_{sfx}", G, "rotate", [f"Brake_shoe_{lbl}_{sfx}"], "brake pressure or handbrake, wear", "angle = +-(0.28 deg * pedal + 0.20 deg * handbrake (never more together than 0.28) + wear angle); front shoe +, rear shoe -",
                  lambda s=s, foot=foot: rot(foot, Y, s * (min(shoe_deg() + 0.20 * S["hand"], 0.28) + math.degrees(S["wear_shoe"] / 0.16))), pivot=foot, axis=Y, range_deg=[0, 0.28] if s > 0 else [-0.28, 0], parent="arm_" + sfx[1], reuse=True)
            mover(f"wheel_piston_{lbl}_{sfx}", G, "slide", [f"Piston_wheel_cylinder_{lbl}_{sfx}"], "brake pressure, wear", "d = 0.160 * tan(shoe angle), away from the middle of the cylinder. Handbrake alone: the piston stays, the shoe leaves it",
                  lambda s=s: slide(X * s, 0.160 * math.tan(rad(shoe_deg())) + S["wear_shoe"]), axis=X * s, range_m=[0, 0.0008], area_m2=3.346e-4, parent="arm_" + sfx[1])
            mover(f"adjuster_ring_{lbl}_{sfx}", G, "slide", [f"Ring_adjuster_{lbl}_{sfx}"], "wear only", "stays where it is until the piston has moved 0.0014 m from it, then is dragged along and never comes back: ring = max(ring, d - 0.0014)",
                  lambda s=s: slide(X * s, S["wear_shoe"]), axis=X * s, range_m=[0, 0.006], parent="arm_" + sfx[1], basis="1.25-1.65 mm sourced")
        mover("wheel_cylinder_spring_" + sfx, G, "stretch", ["Spring_wheel_cylinder_" + sfx], "both pistons", "between the pistons",
              lambda o=o: between(o - X * 0.0034, o + X * 0.0034, MV["wheel_piston_rear_" + sfx]["fn"]() @ (o - X * 0.0034), MV["wheel_piston_front_" + sfx]["fn"]() @ (o + X * 0.0034)), a=o - X * 0.0034, a_moves_with="wheel_piston_rear_" + sfx, b=o + X * 0.0034, b_moves_with="wheel_piston_front_" + sfx, parent="arm_" + sfx[1])
        top = V(LEV_TOP.x, sg * LEV_TOP.y, LEV_TOP.z)
        mover("drum_lever_" + sfx, G, "rotate", ["Lever_handbrake_" + sfx], "handbrake", "angle = -8 deg * handbrake, on top of the angle of the rear shoe that carries its pin", lambda top=top: rot(top, Y, -8 * S["hand"]),
              parent="shoe_rear_" + sfx, pivot=top, axis=Y, range_deg=[-8, 0], reuse=True)
        mover("drum_strut_" + sfx, G, "slide", ["Spreader_plate_" + sfx], "handbrake", "d = +X, 0.00046 m * handbrake (pushes the front shoe, the lever pushes the rear one back)", lambda: slide(X, 0.00046 * S["hand"]), axis=X, range_m=[0, 0.00046], parent="arm_" + sfx[1], reuse=True)
    mover("handbrake_lever", G, "rotate", ["Lever_handbrake", "Lugs_handbrake_lever"], "handbrake 0..1", "angle = -26 deg * handbrake (grip up)", lambda: rot(HBP, Y, -26 * S["hand"]), pivot=HBP, axis=Y, range_deg=[-26, 0],
          basis="2-4 clicks sourced, angle estimate", reuse="Lever_handbrake of Interior_L3")
    mover("handbrake_equaliser", G, "slide", ["Equaliser_handbrake", "Link_handbrake", "Cable_end_handbrake_L", "Cable_end_handbrake_R"], "handbrake lever", "d = 0.026 * sin(26 deg * handbrake), forward; this is also the pull of both cables",
          lambda: slide(X, 0.026 * math.sin(rad(26 * S["hand"]))), axis=X, range_m=[0, 0.0114])
    mover("regulator_piston", G, "slide", ["Piston_regulator"], "pressure at the regulator and load on the rear axle", "d = 0 until p > p_open(load), then up to 0.0020; suggested p_open = 2.0 MPa empty .. 6.0 MPa full (estimate)", lambda: slide(X, 0.0020 * S["reg"]), axis=X, range_m=[0, 0.0020],
          basis="K 1.6-2.4 mm sourced")
    mover("regulator_valve", G, "slide", ["Valve_regulator"], "regulator_piston", "d = min(d_piston, 0.0014); at 0.0014 the way to the left rear brake is shut", lambda: slide(X, min(0.0014, 0.0020 * S["reg"])), axis=X, range_m=[0, 0.0014], basis="H 1.3-1.7 mm sourced")
    q = V(RB_, REG.y, REG.z)
    mover("regulator_valve_spring", G, "stretch", ["Spring_valve_regulator"], "regulator_valve", "rear end fixed", lambda q=q: between(q + X * 0.0063, q + X * 0.0189, q + X * 0.0063, q + X * (0.0189 + min(0.0014, 0.0020 * S["reg"]))), a=q + X * 0.0063, b=q + X * 0.0189, b_moves_with="regulator_valve")
    # lever: the elastic rod turns it until the plate meets the piston
    lp = V(XL + 0.002, REG.y, REG.z + 0.020)
    front = V(XL + 0.007, REG.y, REG.z - 0.018)
    eye = SHK + V(0, 0, 0.006)
    lev = lambda: max(-0.8, min(5.0, 90 * S["RL"]))
    mover("regulator_lever", G, "rotate", ["Spring_lever_regulator"], "rear left suspension travel", "angle = clamp(90 deg/m * travel_RL, -0.8, 5.0): + closes gap A (2.1 mm at rest) with load; the piston stops it", lambda: rot(lp, Y, lev()), pivot=lp, axis=Y, range_deg=[-0.8, 5.0])
    mover("regulator_shackle", G, "slide", ["Shackle_regulator"], "rear arm", "its pin hangs on Mount_regulator_on_beam: shift by the movement of the point pin on arm_L", lambda: Matrix.Translation(pose("arm_L") @ (SHK - Z * 0.02) - (SHK - Z * 0.02)), pin=SHK - Z * 0.02, follows="arm_L", axis=Z, range_m=[-0.012, 0.0106])
    mover("regulator_rod", G, "aim", ["Rod_lever_regulator"], "lever and shackle", "front end a moves with the lever, rear end b with the shackle", lambda: between(front, eye, rot(lp, Y, lev()) @ front, pose("regulator_shackle") @ eye, False), a=front, a_moves_with="regulator_lever", b=eye, b_moves_with="regulator_shackle")


# =============================================================================================
# 3 SUSPENSION (before the steering: the wheels hang on it)
# =============================================================================================
SB, ST = V(-0.010, 0.595, 0.40), V(-0.010, 0.548, 0.845)
SA = (ST - SB).normalized()
KNEE, AIN = V(0, 0.635, 0.172), V(0.008, 0.367, 0.209)
STR0, STR1 = V(-0.052, 0.5556, 0.1695), V(0.410, 0.417, 0.2255)
SEYE = STR0 + (STR1 - STR0).normalized() * 0.055
ARBQ, ARBE, LNK = V(-0.4245, 0.25, 0.2182), V(-0.045, 0.490, 0.2330), V(-0.045, 0.490, 0.1800)
PIV = V(-2.000, 0.560, 0.310)
DB, DTT = V(RX + 0.040, 0.530, 0.250), V(RX + 0.040, 0.500, 0.720)
TRAVEL_F, TRAVEL_R = (-0.070, 0.030), (-0.060, 0.020)      # upwards limited by the arches of the model


def sp(f):
    return SB + (ST - SB) * f


def dp(f):
    return DB + (DTT - DB) * f


def flip(v, sg):
    return V(v.x, v.y * sg, v.z)


def arm_front(sfx):
    """Lower arm turned so that the lower ball joint rises by the travel of the wheel."""
    sg = 1 if sfx == "FL" else -1
    p, b = flip(AIN, sg), flip(KNEE, sg)
    rr = math.hypot(b.y - p.y, b.z - p.z)
    a0 = math.asin((b.z - p.z) / rr)
    a1 = math.asin((b.z + S[sfx] - p.z) / rr)
    return p, math.degrees(a1 - a0) * sg


def upright(sfx):
    """Strut, knuckle and wheel: lower ball joint on its arc, axis always through the upper mount, length free."""
    sg = 1 if sfx == "FL" else -1
    top, b = flip(sp(0.95), sg), flip(KNEE, sg)
    p, a = arm_front(sfx)
    b2 = rot(p, X, a) @ b
    q = (b - top).rotation_difference(b2 - top).to_matrix().to_4x4()
    return Matrix.Translation(b2) @ q @ Matrix.Translation(-b)


def arm_rear(sfx):
    return math.degrees(math.asin(max(-0.5, min(0.5, S[sfx] / 0.492))))


@group("suspension")
def suspension():
    for sfx, sg in (("FL", 1), ("FR", -1)):
        P = Part("Damper_front_" + sfx, "Front_axle", "suspension", "", "")
        P.keep("Damper_front_FL", lambda lo, hi: hi.z - lo.z > 0.20)
        blk = P.mats[0]
        L = (sp(0.53) - sp(-0.10)).length
        P.lathe(sp(-0.10), SA, [(0, 0), (0.0255, 0), (0.0255, L), (0.0230, L), (0.0230, 0.004), (0, 0.004)], blk, 32)
        P.lathe(sp(-0.10), SA, [(0.0165, 0.010), (0.0178, 0.010), (0.0178, L - 0.014), (0.0165, L - 0.014)], "mech_steel", 28, True)      # working cylinder
        P.ring(sp(-0.10), SA, 0.0164, 0.0030, 0.0110, 0.0170, "mech_iron", 24)                                                      # foot valve
        P.ring(sp(-0.10), SA, 0.0228, 0.0102, L - 0.0135, L - 0.001, "mech_brass", 28)                                             # rod guide
        P.done("steer_" + sfx, mirror=sg < 0)
        P = Part("Piston_rod_front_" + sfx, "Front_axle", "suspension", "chromed piston rod 20 mm down to the piston with its valves; hangs in the upper mount and does not turn or rise with the wheel", "Rust pits on the rod cut the seal and the damper leaks.",
                 "lift the boot and look at the chrome.")
        P.cyl(sp(0.115), sp(1.06), 0.0100, "chrome", seg=24)
        P.cyl(sp(1.06), sp(1.10), 0.0070, "mech_steel", seg=16)
        P.lathe(sp(0.10), SA, [(0, 0), (0.0060, 0), (0.0060, 0.004), (0.0161, 0.004), (0.0161, 0.016), (0.0120, 0.017), (0.0100, 0.017)], "mech_brass", 24)
        P.done("strut_rod_" + sfx, mirror=sg < 0)
    for sn, sfx, sg in (("L", "RL", 1), ("R", "RR", -1)):
        P = Part("Damper_rear_" + sn, "Rear_axle", "suspension", "", "")
        P.keep("Damper_rear_L", lambda lo, hi: hi.z - lo.z > 0.15)
        blk = P.mats[0]
        a = (DTT - DB).normalized()
        L = (dp(0.60) - DB).length
        P.lathe(DB, a, [(0, 0.0175), (0.0175, 0.0175), (0.0175, L), (0.0158, L), (0.0158, 0.0205), (0, 0.0205)], blk, 28)
        P.lathe(DB, a, [(0.0122, 0.024), (0.0133, 0.024), (0.0133, L - 0.012), (0.0122, L - 0.012)], "mech_steel", 24, True)
        P.ring(DB, a, 0.0156, 0.0081, L - 0.0115, L - 0.001, "mech_brass", 24)
        P.done("damper_rear_" + sfx, mirror=sg < 0)
        P = Part("Piston_rod_rear_" + sn, "Rear_axle", "suspension", "", "")
        P.keep("Piston_rod_rear_L", lambda lo, hi: hi.z - lo.z > 0.15)
        P.cyl(dp(0.225), dp(1.0), 0.0079, "chrome", seg=20)
        P.lathe(dp(0.21), a, [(0, 0), (0.0045, 0), (0.0045, 0.003), (0.0119, 0.003), (0.0119, 0.012), (0.0079, 0.013)], "mech_brass", 20)
        P.done("damper_rod_rear_" + sfx, mirror=sg < 0)

    G = "suspension"
    for sfx, sg in (("FL", 1), ("FR", -1)):
        p, b, top = flip(AIN, sg), flip(KNEE, sg), flip(sp(0.95), sg)
        mover("arm_front_" + sfx, G, "rotate", ["Lower_arm_" + sfx, "Bushes_lower_arm_" + sfx], "wheel travel w (m, + = wheel up)", "ball joint height: z = 0.172 + w; angle = asin((z - 0.209)/r) - asin(-0.037/r), r = 0.2706; sign + on the left, - on the right",
              lambda sfx=sfx: rot(arm_front(sfx)[0], X, arm_front(sfx)[1]), pivot=p, axis=X, ball_joint=b, range_travel_m=TRAVEL_F, reuse=True)
        mover("upright_" + sfx, G, "rigid", ["Axis_steer_" + sfx + " (node with all its children)"], "wheel travel", "ball' = ball joint on arm_front; turn so that the line top->ball becomes top->ball', then shift ball to ball'. The strut gets shorter by itself, "
              "the piston rod stays in the upper mount", lambda sfx=sfx: upright(sfx), ball_joint=b, top=top, range_travel_m=TRAVEL_F, reuse=True)
        mover("strut_rod_" + sfx, G, "aim", ["Piston_rod_front_" + sfx, "Bump_stop_front_" + sfx, "Boot_strut_" + sfx], "upright", "a = top is fixed, points at b on the axis of the strut tube (about 1 degree)",
              lambda sfx=sfx, b=flip(sp(-0.10), sg), top=top: between(top, b, top, pose("steer_" + sfx) @ b, False), a=top, b=flip(sp(-0.10), sg), b_moves_with="steer_" + sfx, not_child_of="Axis_steer")
        s0, s1 = flip(sp(0.449), sg), flip(sp(0.933), sg)
        mover("spring_front_" + sfx, G, "stretch", ["Spring_front_" + sfx], "upright", "upper end fixed, lower end moves with the cup on the strut. In the assembled file it is a child of Axis_steer: take it out", lambda sfx=sfx, s0=s0, s1=s1: between(s1, s0, s1, pose("steer_" + sfx) @ s0),
              a=s1, b=s0, b_moves_with="steer_" + sfx, reuse=True)
        e0, e1 = flip(SEYE, sg), flip(STR1, sg)
        mover("tension_strut_" + sfx, G, "aim", ["Trailing_strut_" + sfx], "arm_front", "front end fixed in the crossmember, rear end follows the eye of the arm", lambda sfx=sfx, e0=e0, e1=e1: between(e1, e0, e1, pose("arm_front_" + sfx) @ e0, False),
              a=e1, b=e0, b_moves_with="arm_front_" + sfx, reuse=True)
        l0, l1 = flip(ARBE, sg), flip(LNK, sg)
        mover("bar_link_" + sfx, G, "aim", ["Link_rod_anti_roll_bar_" + sfx], "bar and arm", "lower eye on the arm, upper eye on the end of the bar", lambda sfx=sfx, l0=l0, l1=l1: between(l1, l0, pose("arm_front_" + sfx) @ l1, pose("arm_front_" + sfx) @ l1 + (l0 - l1), False),
              a=l1, a_moves_with="arm_front_" + sfx, b=l0, reuse=True)
    mover("anti_roll_bar", G, "rotate", ["Anti_roll_bar"], "both front wheels", "angle = -asin(m / 0.380), m = mean rise of the two arm ends (LNK points). With unequal travel the bar twists: the ends differ by asin(difference/0.76) - bend the arms of the bar if you show it",
          lambda: rot(ARBQ, Y, -math.degrees(math.asin(((pose("arm_front_FL") @ LNK).z + (pose("arm_front_FR") @ flip(LNK, -1)).z - 2 * LNK.z) / 2 / 0.380))), pivot=ARBQ, axis=Y, reuse=True)
    for sn, sfx, sg in (("L", "RL", 1), ("R", "RR", -1)):
        p = flip(PIV, sg)
        extra = ["Mount_regulator_on_beam"] if sg > 0 else []
        mover("arm_" + sn, G, "rotate", ["Arm_rear_" + sn, "Flange_arm_" + sn, "Bracket_damper_" + sn, "Pin_hub_" + sfx, "Bearing_hub_rear_" + sfx, "Shield_brake_" + sfx, "Support_brake_shoe_" + sfx, "End_cable_" + sfx, "Axis_wheel_" + sfx + " (with children)"] + ["Brake_wheel_cylinder_" + sfx] + extra,
              "wheel travel w", "angle = asin(w / 0.492): the wheel goes up", lambda sfx=sfx, p=p: rot(p, Y, arm_rear(sfx)), pivot=p, axis=Y, range_travel_m=TRAVEL_R, range_deg=[-7.0, 2.4], reuse=True,
              note="handbrake cable and brake hose bend; the movers of the rear brake have this one as parent")
        d0, d1 = flip(DB, sg), flip(DTT, sg)
        mover("damper_rear_" + sfx, G, "aim", ["Damper_rear_" + sn, "Cup_spring_rear_" + sn], "arm", "lower eye a on the arm, points at the upper mount b", lambda sn=sn, d0=d0, d1=d1: between(d0, d1, pose("arm_" + sn) @ d0, d1, False), a=d0, a_moves_with="arm_" + sn, b=d1)
        mover("damper_rod_rear_" + sfx, G, "aim", ["Piston_rod_rear_" + sn, "Boot_damper_rear_" + sn], "arm", "upper end fixed, points at the lower eye", lambda sn=sn, d0=d0, d1=d1: between(d1, d0, d1, pose("arm_" + sn) @ d0, False), a=d1, b=d0, b_moves_with="arm_" + sn)
        s0, s1 = flip(dp(0.28), sg), flip(dp(0.95), sg)
        mover("spring_rear_" + sfx, G, "stretch", ["Spring_rear_" + sn], "damper_rear", "upper end fixed, lower end moves with the cup on the damper", lambda sfx=sfx, s0=s0, s1=s1: between(s1, s0, s1, pose("damper_rear_" + sfx) @ s0), a=s1, b=s0, b_moves_with="damper_rear_" + sfx, reuse=True)
    mover("rear_beam", G, "rotate", ["Rear_beam"], "both rear wheels", "angle = mean of arm_L and arm_R; the beam twists by the difference", lambda: rot(PIV, Y, (arm_rear("RL") + arm_rear("RR")) / 2), pivot=PIV, axis=Y, reuse=True)


# =============================================================================================
# 2 STEERING
# =============================================================================================
RACK = V(-0.240, 0, 0.480)
RAKX, RAKZ = RACK.x, RACK.z
RACK_T, TURN = 0.0625, 720.0                       # rack travel each way (the room in the model), steering wheel angle each way
ZP = 6
RP = RACK_T / rad(TURN)                            # rolling radius of the pinion
DIST = 0.0146                                      # pinion axis to rack axis
PT = V(-0.290, 0.335, 0.540)                       # lower coupling: same place as in Chassis_L3
_a = math.atan2(PT.z - RACK.z, PT.x - RACK.x) - math.acos(DIST / math.hypot(PT.x - RACK.x, PT.z - RACK.z))
PN = V(math.cos(_a), 0, math.sin(_a))              # from the rack to the pinion: in front of and above it
P0 = V(RACK.x, PT.y, RACK.z) + PN * DIST
PD = (PT - P0).normalized()
SHT = V(-0.520, 0.325, 0.640)
SHD = (SHT - PT).normalized()
WHEEL = V(-1.020, 0.325, 0.930)
UD = (WHEEL - SHT).normalized()
JO, T_IN = V(-0.150, 0.592, 0.4520), V(-0.190, 0.030, 0.480)
YR = k.frame(UD).col[1].copy()
YL = YR.cross(SHD).normalized()      # pins of the cross: in the lower yoke, in the upper yoke


def joint():
    """Angle of the lower yoke for the steering wheel angle S['steer'], and the frame of the cross."""
    w = S["steer"]
    b = (Matrix.Rotation(rad(w), 3, UD) @ YR).normalized()
    a = b.cross(SHD).normalized()
    e2 = SHD.cross(YL)
    ang = math.degrees(math.atan2(a.dot(e2), a.dot(YL)))
    near = [ang + 180 * n for n in range(-6, 7)]
    ang = min(near, key=lambda q: abs(q - w))
    a = Matrix.Rotation(rad(ang), 3, SHD) @ YL
    return ang, a, b


def rack_y():
    return -RP * rad(joint()[0])


def steer_axis(sg):
    return flip(KNEE, sg), (flip(sp(0.95), sg) - flip(KNEE, sg)).normalized()


def wheel_steer(sfx):
    """Steering angle of one wheel: the tie rod keeps its length."""
    sg = 1 if sfx == "FL" else -1
    j, t = flip(JO, sg), flip(T_IN, sg)
    L = (j - t).length
    t = t + Y * rack_y()
    p, ax_ = steer_axis(sg)
    up = upright(sfx)
    f = lambda d: ((up @ rot(p, ax_, d) @ j) - t).length - L
    lo, hi = -40.0, 40.0
    if f(lo) * sg < f(hi) * sg:
        lo, hi = hi, lo
    for _ in range(40):
        m = (lo + hi) / 2
        if f(m) * sg > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


@group("steering")
def steering():
    yy = lambda y: V(RACK.x, y, RACK.z)
    ext, cap = 0.4585, 0.4600
    n2 = -PN                                       # the stop presses from the side opposite the pinion
    y_p = PT.y
    P = Part("Rack_steering", "Steering", "steering", "aluminium housing of the rack-and-pinion gear (the rack itself is Rack_bar_steering, the pinion Pinion_shaft_steering). Slot in front for the bolts of the tie rods, covered by the two bellows. "
             "The tube on the left end takes the toothed end of the rack", "Worn plastic bush or loose stop: knock from the bulkhead over small bumps. Water in the housing: rust, heavy steering.",
             "engine off, rock the steering wheel by a few degrees: a dull knock = rack bush or preload. Turn the preload nut by 1/24 turn at a time, the steering must still return by itself.")
    body = bcyl(yy(-0.300), yy(0.360), 0.0230, 40)
    for q in (bcyl(yy(0.292), yy(0.378), 0.0262, 40), bcyl(yy(0.3775), yy(ext), 0.0178, 32), bcyl(P0 - PD * 0.024, PT - PD * 0.0225, 0.0190, 32), bcyl(yy(y_p) + n2 * 0.010, yy(y_p) + n2 * 0.041, 0.0170, 32)):
        body = boolean(body, "UNION", q)
    hollow = bcyl(yy(-0.3100), yy(0.285), 0.0190, 36)
    for q in (bcyl(yy(0.2800), yy(ext - 0.0025), 0.0134, 32), bcyl(P0 - PD * 0.0215, PT - PD * 0.0100, 0.0125, 28), bcyl(yy(y_p), yy(y_p) + n2 * 0.0500, 0.0135, 28), bbox(yy(0) + X * 0.024, (0.030, 0.216, 0.0135))):
        hollow = boolean(hollow, "UNION", q)
    body = boolean(body, "DIFFERENCE", hollow)
    P.add_bm(body, "mech_alu", True, None, 32)
    P.lathe(yy(-0.312), Y, [(0, 0), (0.0250, 0), (0.0265, 0.002), (0.0265, 0.016), (0.0232, 0.016), (0.0232, 0.0118), (0, 0.0118)], "plastic_black", 28)
    P.lathe(yy(y_p) + n2 * 0.0412, n2, [(0, 0), (0.0165, 0), (0.0165, 0.003), (0.0110, 0.003), (0.0110, 0.007), (0, 0.007)], "mech_zinc", 8)                       # stop nut
    P.done()
    P = Part("Bush_rack_steering", "Steering", "steering", "split plastic bush that carries the free end of the rack, held by three lugs", "Worn: dull knock on cobbles.", "listen at the left end of the rack while a helper rocks the wheel.")
    for y0 in (0.268, -0.150):
        P.ring(yy(y0), Y, 0.0189, 0.0127, 0, 0.016, "mech_white", 28)
    P.done()
    P = Part("Stop_rack_steering", "Steering", "steering", "metal-ceramic stop with its spring: presses the rack against the pinion and takes up the play", "Too loose: knock. Too tight: the wheel does not return by itself.")
    q = yy(y_p)
    P.lathe(q, n2, [(0, 0.0165), (0.0060, 0.0155), (0.0100, 0.0135), (0.0130, 0.0145), (0.0130, 0.0270), (0.0085, 0.0270), (0.0085, 0.0215), (0, 0.0215)], "mech_brass", 26)
    P.coil(q + n2 * 0.0217, q + n2 * 0.0410, 0.0062, 0.0020, 4.5)
    P.ring(q, n2, 0.01345, 0.0128, 0.0200, 0.0220, "mech_seal", 24)
    P.done()
    # --- rack
    P = Part("Rack_bar_steering", "Steering", "steering", f"the rack: round bar 25 mm with teeth on the side of the pinion; both tie rods are bolted to its middle. {RACK_T * 1000:.1f} mm each way", "Worn teeth in the straight-ahead zone: play in the middle that cannot be set without the lock binding.",
             "play in the middle but tight at the lock = replace the rack.")
    rb, hp, pt = 0.0125, DIST - RP, 2 * math.pi * RP / ZP
    yb0, yt0, yb1 = -(0.2965 - RACK_T - 0.001), y_p - RACK_T - 0.010, y_p + RACK_T - 0.0035
    n_ = 18
    def sect(y, h):
        a0 = math.acos(min(0.9999, h / rb))
        out = []
        up, side = PN, Y.cross(PN)
        for i in range(n_ + 1):
            a = a0 + (2 * math.pi - 2 * a0) * i / n_
            out.append(yy(y) + up * rb * math.cos(a) + side * rb * math.sin(a))
        return out
    ad, dd = 0.00145, 0.00185
    secs = [sect(yb0, 0.01249), sect(yt0 - 0.0005, 0.01249)]
    first = math.ceil((yt0 - y_p) / pt - 0.5)
    i = first
    while True:                                    # a gap stands opposite the pinion at rest (y = y_p)
        cy = y_p + (i + 0.5) * pt
        if cy + 0.4 * pt > yb1:
            break
        secs += [sect(cy + f * pt, hp + h) for f, h in ((-0.36, -dd), (-0.12, ad), (0.12, ad), (0.36, -dd))]
        i += 1
    P.loft(secs, "mech_steel", sharp=20)
    for y in (-0.030, 0.030):                      # threads for the bolts of the tie rods
        P.cyl(yy(y) + X * 0.0105, yy(y) + X * 0.0372, 0.0052, "mech_zinc", seg=12)
        P.ring(yy(y), X, 0.0062, 0.00525, 0.0126, 0.0365, "mech_steel", 14)
    P.done("rack")
    # --- pinion
    P = Part("Pinion_steering", "Steering", "steering", "cover of the pinion with its seal and ball bearing. The pinion stands in front of and above the rack (Chassis_L3 had it behind: then the wheels would steer the wrong way)",
             "Worn bearing or seal: play and an oil film at the coupling.", "the rubber cap over the pinion end must be in place; water here seizes the bearing.")
    P.lathe(PT, PD, [(0.0088, -0.0205), (0.0125, -0.0205), (0.0210, -0.0220), (0.0230, -0.0215), (0.0230, -0.0165), (0.0170, -0.0125), (0.0110, -0.0110), (0.0085, -0.0110)], "mech_rubber", 26, True)
    P.ring(PT, PD, 0.0124, 0.0100, -0.0310, -0.0230, "mech_steel", 24)
    for i in range(9):
        a = 2 * math.pi * i / 9
        m3 = k.frame(PD)
        P.ball(PT - PD * 0.027 + m3 @ V(0.0092 * math.cos(a), 0.0092 * math.sin(a), 0), 0.0016, "chrome", seg=8)
    P.ring(P0, PD, 0.0124, 0.0052, -0.0212, -0.0150, "mech_steel", 24)             # roller bearing at the lower end
    P.done()
    P = Part("Pinion_shaft_steering", "Steering", "steering", f"pinion with {ZP} teeth and its shaft up to the rubber coupling", "Worn teeth: notchy steering.")
    P.gear(P0, PD, -PN, teeth(ZP, RP, RP + 0.0014, RP - 0.0018, fill=0.44, tip=0.5), -0.0125, 0.0125, "mech_steel")
    P.cyl(P0 - PD * 0.0210, P0 - PD * 0.0124, 0.0050, "mech_steel", seg=16)
    P.cyl(P0 + PD * 0.0124, PT - PD * 0.0225, 0.0060, "mech_steel", seg=16)
    P.cyl(PT - PD * 0.0320, PT - PD * 0.0225, 0.0083, "mech_steel", seg=18)
    P.cyl(PT - PD * 0.0230, PT + PD * 0.008, 0.0080, "mech_steel", seg=18)
    P.done("pinion")
    # --- bellows
    P = Part("Boot_seal_rack", "Steering", "steering", "rubber sleeve in the middle of the rack cover; moves with the tie rods. The bellows left and right of it are Boot_rack_L and Boot_rack_R", "")
    P.keep("Boot_seal_rack", lambda lo, hi: hi.y > 0.06 or lo.y < -0.06)
    P.done("rack")
    for sn, s in (("L", 1), ("R", -1)):
        P = Part("Boot_rack_" + sn, "Steering", "steering", "rubber bellows of the rack, outer end clamped on the housing", "Torn: water and sand in the rack, it rusts within one winter.", "turn to full lock and look between the folds.")
        P.keep("Boot_seal_rack", lambda lo, hi, s=s: min(lo.y * s, hi.y * s) > 0.04 and hi.y - lo.y > 0.05, only=True, uncap=True)
        P.done("rack_boot_" + sn)
        P = Part("Clamp_boot_rack_" + sn, "Steering", "steering", "clamp of the bellows on the housing")
        P.keep("Boot_seal_rack", lambda lo, hi, s=s: min(lo.y * s, hi.y * s) > 0.10 and (hi.y - lo.y) < 0.03, only=True)
        P.done()
    # --- cross joint and column
    P = Part("Universal_joint_steering_upper", "Steering", "steering", "lower yoke of the universal joint, clamped on the intermediate shaft. Yoke_steering_upper and Cross_steering are the other two pieces", "")
    P2 = Part("Yoke_steering_upper", "Steering", "steering", "upper yoke of the universal joint on the shaft of the steering column, pinch bolt M8 (13 mm)", "Loose pinch bolt: play in the steering, the cheapest cause.", "reach it from the driver's footwell, hold it and rock the wheel.")
    for Q, d, u in ((P, -SHD, YL), (P2, UD, YR)):
        Q.cyl(SHT + d * 0.0200, SHT + d * 0.042, 0.0150, "mech_dark", seg=24)
        w = d.cross(u)
        for s in (-1, 1):
            path = [SHT + u * s * 0.0150 - d * 0.008, SHT + u * s * 0.0150 + d * 0.008, SHT + u * s * 0.0125 + d * 0.0225]
            Q.loft([[p + w * a * wd + u * s * b for a, b in ((-1, -0.0017), (1, -0.0017), (1, 0.0017), (-1, 0.0017))] for p, wd in zip(path, (0.0080, 0.0090, 0.0090))], "mech_dark", sharp=30)
            Q.lathe(SHT + u * s * 0.0133, u * s, [(0.0047, 0), (0.0062, 0), (0.0062, 0.0045), (0, 0.0045), (0, 0.0040), (0.0047, 0.0040)], "mech_steel", 16)
    P.done("intermediate_shaft")
    P2.done("column_shaft")
    P = Part("Cross_steering", "Steering", "steering", "cross of the universal joint with its four pins in needle bearings", "Dry or worn: click and play at the centre position, notchy steering.")
    for u in (YL, YR):
        P.cyl(SHT - u * 0.0168, SHT + u * 0.0168, 0.0045, "mech_steel", seg=14)
    P.box(SHT, (0.012, 0.012, 0.012), "mech_steel", bevel=0.002)
    P.done("cross")
    P = Part("Steering_column", "Interior", "steering", "", "")
    d = -UD
    axis_hit = lambda lo, hi: hi.x - lo.x > 0.05 and hi.z - lo.z > 0.030 and lo.y > WHEEL.y - 0.023 and hi.y < WHEEL.y + 0.023
    P.keep("Steering_column", axis_hit)
    P.ring(WHEEL, d, 0.0220, 0.0200, 0.120, 0.460, "steel_dark", 28)
    for h in (0.1205, 0.450):
        P.ring(WHEEL, d, 0.0199, 0.0118, h, h + 0.009, "mech_steel", 24)
    P.done()
    P = Part("Shaft_steering_column", "Interior", "steering", "upper steering shaft on two bearings inside the column tube, from the steering wheel to the universal joint", "Worn column bearings: the wheel moves up and down.", "pull the wheel up and down with the column locked.")
    P.cyl(WHEEL + d * 0.045, WHEEL + d * ((SHT - WHEEL).length - 0.036), 0.0110, "mech_steel", seg=18)
    P.done("column_shaft")

    G = "steering"
    mover("column_shaft", G, "rotate", ["Shaft_steering_column", "Yoke_steering_upper", "Steering_wheel"], "steering wheel, deg, + = left", "angle = steering wheel angle, -720..720", lambda: rot(SHT, UD, S["steer"]), pivot=SHT, axis=UD, range_deg=[-TURN, TURN],
          basis="4 turns lock to lock (status/Chassis.md)", opposite="right-hand rule about this axis, which points at the driver")
    mover("intermediate_shaft", G, "rotate", ["Universal_joint_steering_upper", "Intermediate_shaft_steering", "Universal_joint_steering_lower"], "column_shaft through the universal joint",
          "b = cross_pin_upper turned by the wheel angle about axis UD; a = normalize(cross(b, SHD)); angle = atan2(dot(a, cross(SHD, cross_pin_lower)), dot(a, cross_pin_lower)), plus the multiple of 180 deg nearest to the wheel angle",
          lambda: rot(SHT, SHD, joint()[0]), pivot=SHT, axis=SHD, cross_pin_lower=YL, cross_pin_upper=YR, UD=UD, SHD=SHD, joint_angle_deg=math.degrees(UD.angle(SHD)))
    def cross_():
        _, a, b = joint()
        m0 = Matrix((YL, YR, YL.cross(YR))).transposed()
        m1 = Matrix((a, b, a.cross(b))).transposed()
        return Matrix.Translation(SHT) @ (m1 @ m0.inverted()).to_4x4() @ Matrix.Translation(-SHT)
    mover("cross", G, "rigid", ["Cross_steering"], "both yokes", "frame [a, b, a x b] of intermediate_shaft about pivot", cross_, pivot=SHT)
    mover("pinion", G, "rotate", ["Pinion_shaft_steering"], "intermediate_shaft", "same angle as intermediate_shaft (the rubber coupling bends)", lambda: rot(P0, PD, joint()[0]), pivot=P0, axis=PD, teeth=ZP)
    mover("rack", G, "slide", ["Rack_bar_steering", "Carrier_rods", "Boot_seal_rack"], "pinion", f"y = -{RP:.6f} m * angle in rad (wheel to the left: rack to the right)", lambda: slide(Y, rack_y()), axis=Y, range_m=[-RACK_T, RACK_T], pitch_radius_m=RP,
          basis="estimate: limited by the room in the model; real travel is larger (about 72 mm each way, not confirmed)")
    for sn, s in (("L", 1), ("R", -1)):
        a, b = yy(s * 0.1665), yy(s * 0.0465)
        mover("rack_boot_" + sn, G, "stretch", ["Boot_rack_" + sn], "rack", "outer end fixed, inner end moves with the rack", lambda a=a, b=b: between(a, b, a, b + Y * rack_y()), a=a, b=b, b_moves_with="rack")
    keep = dict(S)
    table = []
    for w in range(-720, 721, 90):
        S["steer"] = float(w)
        table.append([w, round(rack_y(), 5), round(wheel_steer("FL"), 2), round(wheel_steer("FR"), 2)])
    S.update(keep)
    for sfx, sg in (("FL", 1), ("FR", -1)):
        p, ax_ = steer_axis(sg)
        mover("steer_" + sfx, G, "rotate", ["Axis_steer_" + sfx + " (node with all its children)"], "rack and suspension", "the tie rod keeps its length: solve |JO' - (T_IN + rack)| = L for the angle; at standing height use table_wheel_deg (linear between the points)",
              lambda sfx=sfx, p=p, ax_=ax_: rot(p, ax_, wheel_steer(sfx)), parent="upright_" + sfx, pivot=p, axis=ax_, table_wheel_deg=[[t[0], t[2 if sg > 0 else 3]] for t in table], reuse=True)
        j, t = flip(JO, sg), flip(T_IN, sg)
        mover("tie_rod_" + sfx, G, "aim", ["Tie_rod_" + sfx, "Rod_end_" + sfx], "rack and wheel", "inner end a moves with the rack, outer end b with the steering arm", lambda sfx=sfx, j=j, t=t: between(t, j, t + Y * rack_y(), pose("steer_" + sfx) @ j, False),
              a=t, a_moves_with="rack", b=j, b_moves_with="steer_" + sfx, length=(j - t).length, reuse=True)
    for sn, sfx, i_, o_ in (("left", "FL", V(0.030, 0.444, 0.316), V(0, 0.588, 0.2925)), ("right", "FR", V(0.030, -0.018, 0.316), V(0, -0.588, 0.2925))):
        mover("driveshaft_" + sfx, G, "aim", ["Driveshaft_" + sn], "suspension and steering", "outer joint a moves with the wheel, inner joint b stays (it lets the shaft slide). Turns about its own line with the wheel as well",
              lambda sfx=sfx, i_=i_, o_=o_: between(o_, i_, pose("steer_" + sfx) @ o_, i_, False), a=o_, a_moves_with="steer_" + sfx, b=i_, reuse=True)
        MV["steer_" + sfx]["parts"].append("Outer_joint_" + sn)
    print("STEER", table)


# =============================================================================================
# 4 OIL AND FUEL
# =============================================================================================
CX, CZ = 0.200, 0.380
ENG = Matrix.Translation((CX, -0.0475, CZ)) @ Matrix.Rotation(rad(7.5), 4, "Y") @ Matrix.Translation((-CX, 0, -CZ))
ENGI = ENG.inverted()
ENR = ENG.to_3x3()
OV = V(0.1560, -0.3775, 0.3060)                    # oil relief valve: seat end, runs along +X
OF = V(0.106, -0.06, 0.43)                         # oil filter: base in the engine frame, runs along -X
FM = V(-1.860, -0.330, 0)                          # fuel module
FP = V(-1.860, -0.3710, 0.320)                     # pivot of the float lever
FL_ = 0.100


def float_deg():
    return -math.degrees(math.asin((0.228 + 0.184 * S["fuel"] - FP.z) / FL_))


@group("fluids")
def fluids():
    P = Part("Housing_valve_oil", "Engine", "oilvalve", "boss of the pressure relief valve on the lower edge of the oil pump, with its plug and aluminium ring (1.5 mm)", "Dirt under the valve: oil pressure falls at once, lamp on.",
             "undo the plug, the valve must slide out by its own weight.")
    P.lathe(OV, X, [(0.0045, 0.0), (0.0105, 0.0), (0.0105, 0.0640), (0.0072, 0.0640), (0.0072, 0.0040), (0.0045, 0.0040)], "mech_alu", 26, True)
    P.cyl(OV - X * 0.0100, OV, 0.0062, "mech_alu", r2=0.0075, seg=20, cap=False)
    P.ring(OV, X, 0.0100, 0.0070, 0.0641, 0.0655, "mech_steel", 24)
    P.lathe(OV, X, [(0, 0.0580), (0.0070, 0.0580), (0.0070, 0.0656), (0.0098, 0.0656), (0.0098, 0.0720), (0, 0.0720)], "mech_zinc", 6)
    P.box(OV + V(0.034, 0.0090, 0.0100), (0.050, 0.0120, 0.0110), "mech_alu", bevel=0.002)          # neck to the pump housing
    P.done()
    P = Part("Valve_oil_pressure", "Engine", "oilvalve", "plunger of the relief valve; opens above 4.5 kgf/cm2 and lets oil back to the suction side", "Stuck open: no pressure. Stuck shut: filter swells and leaks when cold.")
    P.lathe(OV, X, [(0, 0.0030), (0.0040, 0.0030), (0.0070, 0.0042), (0.0070, 0.0255), (0.0055, 0.0255), (0.0055, 0.0120), (0, 0.0120)], "mech_steel", 24)
    P.done("oil_valve")
    P = Part("Spring_oil_pressure", "Engine", "oilvalve", "spring of the relief valve: 44.72 mm free, 31.7 mm at 4 kgf", "Tired spring: low pressure at every speed.", "measure the free length, 44.7 mm.")
    P.coil(OV + X * 0.0121, OV + X * 0.0579, 0.0043, 0.0014, 10)
    P.done("oil_valve_spring")

    d = -X
    P = Part("Oil_filter", "Engine", "filter", "", "")
    P.keep("Oil_filter", lambda lo, hi: hi.x - lo.x > 0.06, inv=ENGI)
    w = P.mats[0]
    P.lathe(OF, d, [(0.0330, 0.0), (0.0340, 0), (0.0385, 0.004), (0.0385, 0.066), (0.034, 0.074), (0, 0.074), (0, 0.0732), (0.0336, 0.0732), (0.0378, 0.0656), (0.0378, 0.0046), (0.0335, 0.0010)], w, 36)
    ci = lambda r, n, cu=0, cv=0: [(cu + r * math.cos(2 * math.pi * i / n), cv + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    P.extrude(ci(0.0334, 32), OF + d * 0.0012, d, 0.0028, "mech_steel", holes=[ci(0.0092, 20)] + [ci(0.0032, 8, 0.0205 * math.cos(math.pi * i / 4), 0.0205 * math.sin(math.pi * i / 4)) for i in range(8)])
    P.ring(OF, d, 0.0325, 0.0285, -0.0004, 0.0011, "mech_rubber", 28)
    P.transform(ENG)
    P.done()
    P = Part("Oil_filter_element", "Engine", "filter", "pleated card element on a perforated tube, with the end caps and the rubber anti-drain valve in front of the inlet holes: oil goes from the outside to the middle",
             "Clogged: the bypass valve opens and the oil runs round it unfiltered.", "change it with every oil change, wet the rubber ring with oil, tighten by hand.")
    n = 44
    pts = []
    for i in range(n * 2):
        a = math.pi * i / n
        r = 0.0335 if i % 2 else 0.0215
        pts.append((r * math.cos(a), r * math.sin(a)))
    P.extrude(pts, OF + d * 0.0100, d, 0.0490, "mech_card", holes=[[(0.0205 * math.cos(math.pi * i / n * 2), 0.0205 * math.sin(math.pi * i / n * 2)) for i in range(n)]])
    P.ring(OF, d, 0.0158, 0.0150, 0.0090, 0.0598, "mech_steel", 28)
    P.ring(OF, d, 0.0340, 0.0150, 0.0088, 0.0098, "mech_steel", 32)
    P.ring(OF, d, 0.0340, 0.0060, 0.0600, 0.0612, "mech_steel", 32)
    P.lathe(OF, d, [(0.0135, 0.0088), (0.0145, 0.0050), (0.0265, 0.0050), (0.0275, 0.0062), (0.0155, 0.0064), (0.0148, 0.0087)], "mech_seal", 28, True)
    P.box(OF + d * 0.0450, (0.0010, 0.0290, 0.0060), "mech_steel")
    P.transform(ENG)
    P.done()
    P = Part("Oil_filter_bypass", "Engine", "filter", "bypass valve: opens at a pressure difference of about 1 bar when the card is clogged or the oil is cold and thick", "")
    P.lathe(OF, d, [(0, 0.0570), (0.0050, 0.0570), (0.0080, 0.0585), (0.0080, 0.0598), (0, 0.0598)], "mech_brass", 22)
    P.transform(ENG)
    P.done("oil_filter_bypass")
    P = Part("Spring_oil_filter_bypass", "Engine", "filter", "spring of the bypass valve")
    P.coil(OF + d * 0.0456, OF + d * 0.0569, 0.0056, 0.0011, 4)
    P.transform(ENG)
    P.done("oil_filter_bypass_spring")

    # --- fuel module
    z = lambda h: V(FM.x, FM.y, h)
    P = Part("Fuel_pump", "Fuel_Intake", "fuel", "fuel module in the right half of the tank: flange with two pipes and plug, holder, electric pump in its rubber, strainer, board of the level sender. Moving: Rotor_fuel_pump, Float_fuel_level",
             "Weakening pump or clogged strainer: the engine stalls under load or when hot, then starts again. Corroded connector under the seat or a faulty relay = sudden cut-out.", "switch on the ignition: about 2 s of buzzing under the rear seat; rail pressure 284-325 kPa.")
    P.lathe(z(0.4302), Z, [(0, 0), (0.0440, 0), (0.0440, 0.003), (0.0330, 0.0045), (0, 0.0045)], "mech_black", 32)
    P.ring(z(0), Z, 0.0340, 0.0325, 0.2160, 0.3000, "mech_white", 32)
    P.lathe(z(0.2140), Z, [(0, 0), (0.0338, 0), (0.0338, 0.0020), (0, 0.0020)], "mech_white", 32)
    for a in (40, 160, 280):
        q = V(0.0295 * math.cos(rad(a)), 0.0295 * math.sin(rad(a)), 0)
        P.cyl(z(0.290) + q, z(0.4302) + q, 0.0025, "mech_steel", seg=10)
    P.lathe(z(0), Z, [(0.0045, 0.3500), (0.0100, 0.3500), (0.0190, 0.3440), (0.0190, 0.2360), (0.0060, 0.2360), (0.0060, 0.2368), (0.0181, 0.2368), (0.0181, 0.3436), (0.0098, 0.3490), (0.0045, 0.3490)], "mech_steel", 30, True)
    for hh in (0.255, 0.332):
        P.ring(z(0), Z, 0.0225, 0.0191, hh, hh + 0.010, "mech_rubber", 28)
    for i in range(2):                             # magnets of the pump motor
        a0 = rad(-62 + 180 * i)
        o_ = [(0.0180 * math.cos(a0 + rad(124) * j / 8), 0.0180 * math.sin(a0 + rad(124) * j / 8)) for j in range(9)]
        o_ += [(0.0145 * math.cos(a0 + rad(124) * j / 8), 0.0145 * math.sin(a0 + rad(124) * j / 8)) for j in range(8, -1, -1)]
        P.extrude(o_, z(0.2700), Z, 0.050, "mech_magnet", up=X)
    P.box(z(0.2250) + X * 0.004, (0.046, 0.026, 0.0090), "mech_foam", bevel=0.003)                       # strainer
    P.cyl(z(0.2290), z(0.2362), 0.0058, "mech_white", seg=14)
    P.tube([z(0.349), z(0.366), z(0.385) + X * 0.006, z(0.405) + X * 0.014, z(0.432) + X * 0.014], 0.0042, "mech_black", 5, 10)
    for x in (0.014, -0.014):
        P.cyl(z(0.4340) + X * x, z(0.4460) + X * x, 0.0038, "mech_black", seg=12)
    P.box(z(0.4385) + Y * 0.020, (0.020, 0.010, 0.0090), "mech_black", bevel=0.0015)
    P.box(V(FP.x, FP.y + 0.0045, FP.z), (0.030, 0.0016, 0.042), "mech_brass", bevel=0.0004)              # board of the rheostat
    P.box(V(FP.x, FP.y + 0.0065, FP.z - 0.010), (0.012, 0.0030, 0.080), "mech_white", bevel=0.0005)
    P.done()
    P = Part("Rotor_fuel_pump", "Fuel_Intake", "fuel", "armature of the pump motor with the turbine wheel at the bottom; petrol flows past it and cools it, so never run the tank dry", "Worn wheel or brushes: low rail pressure.")
    P.cyl(z(0.2390), z(0.3440), 0.0020, "mech_steel", seg=10)
    P.gear(z(0), Z, X, teeth(8, 0.0132, 0.0138, 0.0105, 0.8, 0.95), 0.2720, 0.3180, "mech_iron")
    P.ring(z(0), Z, 0.0088, 0.0021, 0.3190, 0.3260, "mech_copper", 20)
    P.gear(z(0), Z, X, teeth(24, 0.0160, 0.0172, 0.0140, 0.4, 0.8), 0.2420, 0.2455, "mech_brass")
    P.done("fuel_pump_rotor")
    P = Part("Float_fuel_level", "Fuel_Intake", "fuel", "float on its wire lever; the slider at the pivot runs over the rheostat and moves the gauge", "Worn track: the needle jumps or shows zero. Sunk float: always empty.")
    fl = FP - Y * FL_
    P.cyl(FP + Y * 0.0036, FP - Y * 0.002, 0.0060, "mech_white", seg=16)
    P.tube([FP - Y * 0.001, FP - Y * 0.030, FP - Y * 0.088], 0.0012, "mech_steel", 2, 8)
    P.box(FP + V(0, 0.0032, 0.010), (0.003, 0.0010, 0.020), "mech_copper")
    P.cyl(fl - X * 0.017, fl + X * 0.017, 0.0110, "mech_black", seg=18)
    P.done("fuel_float")

    G = "fluids"
    mover("oil_valve", G, "slide", ["Valve_oil_pressure"], "oil pressure", "d = 0 up to 4.4 bar (4.5 kgf/cm2), then 0.004 m per bar, never more than 0.012", lambda: slide(X, 0.012 * S["oil"]), axis=X, range_m=[0, 0.012], opens_bar=4.4, basis="pressure sourced, lift estimate")
    mover("oil_valve_spring", G, "stretch", ["Spring_oil_pressure"], "oil_valve", "plug end fixed", lambda: between(OV + X * 0.0579, OV + X * 0.0121, OV + X * 0.0579, OV + X * (0.0121 + 0.012 * S["oil"])), a=OV + X * 0.0579, b=OV + X * 0.0121, b_moves_with="oil_valve")
    di = (ENR @ d).normalized()
    fa, fb = ENG @ (OF + d * 0.0456), ENG @ (OF + d * 0.0569)
    mover("oil_filter_bypass", G, "slide", ["Oil_filter_bypass"], "pressure difference over the element", "d = 0 below 1 bar, 0.003 m per bar above, never more than 0.004 (estimate)", lambda: slide(-di, 0.004 * S["filter"]), axis=-di, range_m=[0, 0.004])
    mover("oil_filter_bypass_spring", G, "stretch", ["Spring_oil_filter_bypass"], "oil_filter_bypass", "inner end fixed", lambda: between(fa, fb, fa, fb - di * 0.004 * S["filter"]), a=fa, b=fb, b_moves_with="oil_filter_bypass")
    mover("fuel_pump_rotor", G, "rotate", ["Rotor_fuel_pump"], "fuel pump relay", "about 6000 rpm while the pump runs (estimate); show it slower", lambda: rot(FM, Z, 360 * S["turn"]), pivot=FM, axis=Z)
    mover("fuel_float", G, "rotate", ["Float_fuel_level"], "fuel level 0..1", "angle = -asin((0.228 + 0.184 * level - 0.320) / 0.100), mesh is drawn at level 0.5", lambda: rot(FP, X, float_deg()), pivot=FP, axis=X, range_deg=[-67, 67], tank_z=[0.21, 0.43])


# =============================================================================================
# 5 ELECTRICS, HEATER
# =============================================================================================
AX, AY, AZ = 0.448, -0.2975, 0.448                 # alternator, engine frame
STA = rad(138)                                     # place of the starter round the crankshaft
RING_R, RING_T = 0.1400, 129                       # flywheel ring gear of the model
PIN_A = 0.0098
SD_ = RING_R + PIN_A - 0.0024
SX, SZ = CX + SD_ * math.cos(STA), CZ + SD_ * math.sin(STA)
SU = V(-0.52, 0, 0.854).normalized()               # from the starter to its relay
SOL = 0.0592
FK, FKY = 0.038, 0.158                             # fork pivot: distance from the starter axis, y
WS, WN = V(-0.440, 0.228, 0), None
WC, WL = 0.024, 0.033                              # crank and lever length
HX0, HX1, HY0, HY1, HZ0, HZ1 = -0.400, -0.170, -0.420, -0.100, 0.600, 0.870
FLP = V(0, -0.2150, 0.735)
HORN = V(0.700, -0.450, 0.470)
WPX, WPY = 0.330, 0.622


def sy(y, u=0.0):
    return V(SX, y, SZ) + SU * u


def fork_deg():
    a0 = math.degrees(math.atan2(0.010, FK))
    return 2 * a0 * S["start"]


def collar():
    a0 = math.atan2(0.010, FK)
    return 0.010 - FK * math.tan(a0 - rad(fork_deg()))


def plunger():
    a0 = math.atan2(0.010, FK)
    q = SOL - FK
    return q * math.tan(a0) - q * math.tan(a0 - rad(fork_deg()))


SPIN = {}


def wiper_setup():
    """Spindles under the arms of Body_L3. The axes are fitted so that the blades stay within about 12 mm of the curved glass over the whole
    sweep (the spring of the real arm takes up the rest)."""
    for sn, h, n in (("L", V(-0.3930, 0.4594, 1.0098), V(0.5747, 0.1736, 0.7997)), ("R", V(-0.3116, -0.1198, 1.0107), V(0.6384, -0.0349, 0.7689))):
        n = n.normalized()
        base = h - n * ((h.z - 0.9535) / n.z)
        mid = V(-n.z, 0, n.x).normalized()
        lp = base + mid * WL
        SPIN[sn] = dict(hub=h, n=n, base=base, mid=mid, rod=(lp - V(WS.x, WS.y, 0.967)).length)


def crank_pin():
    return rot(WS, Z, -360 * S["wipe"]) @ V(WS.x, WS.y - WC, 0.967)


def lever_deg(sn):
    """Angle of a wiper lever from its middle position; negative about n moves the pin to the left of the car."""
    q = SPIN[sn]
    p = crank_pin()
    f = lambda a: (rot(q["base"], q["n"], a) @ (q["base"] + q["mid"] * WL) - p).length - q["rod"]
    lo, hi = -85.0, 85.0
    sg = 1 if f(lo) > 0 else -1
    for _ in range(40):
        m = (lo + hi) / 2
        if f(m) * sg > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def seg_outline(r0, r1, a0, a1, n=6):
    o_ = [(r1 * math.cos(rad(a0 + (a1 - a0) * i / n)), r1 * math.sin(rad(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    return o_ + [(r0 * math.cos(rad(a0 + (a1 - a0) * i / n)), r0 * math.sin(rad(a0 + (a1 - a0) * i / n))) for i in range(n, -1, -1)]


@group("electrics")
def electrics():
    # --- alternator (engine frame)
    a_ = V(AX, AY, AZ)
    P = Part("Alternator", "Engine", "alternator", "", "")
    P.keep("Alternator", lambda lo, hi: abs((lo.x + hi.x) / 2 - AX) < 0.002 and abs((lo.z + hi.z) / 2 - AZ) < 0.002 or hi.y - lo.y > 0.3, inv=ENGI)
    old = P.mats[0]
    P.lathe(a_ - Y * 0.070, Y, [(0.0150, 0), (0.030, 0), (0.052, 0.006), (0.060, 0.014), (0.062, 0.046), (0.0590, 0.046), (0.0572, 0.0155), (0.0505, 0.0090), (0.0290, 0.0030), (0.0150, 0.0030)], old, 40, True)
    P.lathe(a_ + Y * 0.010, Y, [(0.062, 0), (0.061, 0.034), (0.054, 0.044), (0, 0.046), (0, 0.0430), (0.0525, 0.0412), (0.0582, 0.0325), (0.0590, 0)], old, 40)
    P.ring(a_, Y, 0.0605, 0.0468, -0.0235, 0.0095, "mech_iron", 48)                      # stator iron
    for i in range(36):                                                                # winding heads
        a = 2 * math.pi * i / 36
        for y0, y1 in ((-0.0335, -0.0236), (0.0096, 0.0195)):
            P.box(a_ + V(0.0525 * math.cos(a), (y0 + y1) / 2, 0.0525 * math.sin(a)), (0.0085, y1 - y0, 0.0062), "mech_copper", rot=(0, -math.degrees(a), 0))
    P.ring(a_, Y, 0.0149, 0.0083, -0.0695, -0.0580, "mech_steel", 24)                    # front bearing
    P.extrude(seg_outline(0.0250, 0.0480, 40, 300, 18), a_ + Y * 0.0300, Y, 0.0022, "mech_zinc", up=Z)         # rectifier plate
    for i in range(6):
        a = rad(60 + 42 * i)
        P.cyl(a_ + V(0.038 * math.sin(a), 0.0322, 0.038 * math.cos(a)), a_ + V(0.038 * math.sin(a), 0.0370, 0.038 * math.cos(a)), 0.0050, "mech_steel", seg=14)
    P.transform(ENG)
    b_ = ENG @ V(AX - 0.028, AY + 0.0700, AZ + 0.020)                                     # charging cable to the starter relay, same way as before
    P.tube([b_, b_ + V(0.004, 0.020, -0.015), ENG @ V(AX - 0.020, AY + 0.140, AZ - 0.045), V(0.374, 0.070, 0.415), V(0.368, 0.130, 0.430), V(0.330, 0.190, 0.470), V(0.260, 0.235, 0.500), V(0.170, 0.268, 0.520),
            V(0.112, 0.2780, 0.5330), sy(0.2620, SOL) + Y.cross(SU) * 0.0105], 0.0055, "wire_black", 5, 8)
    P.done()
    P = Part("Rotor_alternator", "Engine", "alternator", "rotor: field coil between two claw poles (12 poles) on the shaft with its slip rings and two fan wheels", "Worn slip rings: weak charging, flickering lamp.", "ring to ring a few ohms, ring to shaft no contact.")
    P.cyl(a_ - Y * 0.1120, a_ + Y * 0.0460, 0.0080, "mech_steel", seg=20)
    P.ring(a_, Y, 0.0290, 0.0082, -0.0145, 0.0005, "mech_copper", 32)
    for s, off in ((1, 0), (-1, 30)):
        yb = -0.0070 - s * 0.0150
        P.ring(a_, Y, 0.0330, 0.0082, min(yb, yb + s * 0.0070), max(yb, yb + s * 0.0070), "mech_iron", 36)
        for i in range(6):
            a = 60 * i + off
            secs = []
            for y, hw, r0, r1 in ((yb, 12.0, 0.0320, 0.0420), (yb, 12.0, 0.0320, 0.0452), (yb + s * 0.0070, 11.0, 0.0345, 0.0458), (yb + s * 0.0295, 6.0, 0.0400, 0.0458)):
                secs.append([a_ + V(r * math.sin(rad(b)), y, r * math.cos(rad(b))) for b, r in ((a - hw, r0), (a - hw, r1), (a, r1 + 0.0003), (a + hw, r1), (a + hw, r0))])
            P.loft(secs[1:], "mech_iron", sharp=30)
    for y0, s in ((-0.0275, -1), (0.0135, 1)):
        P.ring(a_, Y, 0.0400, 0.0082, y0, y0 + 0.0014, "mech_steel", 32)
        for i in range(9):
            a = 2 * math.pi * i / 9
            P.box(a_ + V(0.0320 * math.cos(a), y0 + 0.0007 + s * 0.0055, 0.0320 * math.sin(a)), (0.0150, 0.0095, 0.0012), "mech_steel", rot=(0, -math.degrees(a) + 35, 0))
    for y in (0.0355, 0.0420):
        P.ring(a_, Y, 0.0105, 0.0081, y - 0.0023, y + 0.0023, "mech_copper", 24)
    P.transform(ENG)
    P.done("alternator")
    P = Part("Pulley_alternator", "Engine", "alternator", "poly-V pulley of the alternator, nut 39-62 Nm", "Worn grooves: the belt squeals.")
    P.keep("Alternator", lambda lo, hi: abs((lo.x + hi.x) / 2 - AX) < 0.002 and abs((lo.z + hi.z) / 2 - AZ) < 0.002 and hi.y < AY - 0.080 and hi.x - lo.x > 0.012, inv=ENGI, only=True)
    P.transform(ENG)
    P.done("alternator")
    P = Part("Regulator_brushes_alternator", "Engine", "alternator", "voltage regulator and brush holder in one unit; brushes at least 5 mm long outside the holder", "Worn brushes: charge lamp, flat battery - the most frequent fault of this alternator, a cheap repair on the car.",
             "voltage at the battery 13.6-14.6 V with the lights on.")
    for y in (0.0355, 0.0420):
        P.box(a_ + V(0, y, 0.0165), (0.0045, 0.0042, 0.0115), "mech_dark", bevel=0.0002)
        P.coil(a_ + V(0, y, 0.0224), a_ + V(0, y, 0.0296), 0.0014, 0.0005, 5, seg=5)
    P.extrude([(0.0195, -0.0045), (0.0310, -0.0045), (0.0310, 0.0045), (0.0195, 0.0045)], a_ + Y * 0.0350, Y, 0.0008, "mech_black")
    for x in (-0.0040, 0.0040):
        P.box(a_ + V(x, 0.0390, 0.0255), (0.0014, 0.0135, 0.0125), "mech_black")
    P.box(a_ + V(0, 0.0390, 0.0320), (0.0240, 0.0135, 0.0035), "mech_black", bevel=0.0006)
    P.transform(ENG)
    P.done()

    # --- starter, in car coordinates
    d = Y
    u = SU
    P = Part("Starter", "Ignition_Electrics", "starter", "starter on top of the clutch housing: drive housing with nose, motor case, relay. It stands 40 mm further forward and 10 mm lower than in Powertrain_L3: only there its pinion can reach the ring gear of the flywheel "
             "(centre distance ring + pinion). Moving: Armature_starter, Shaft_starter, Drive_starter, Fork_starter, Plunger_starter", "Clicks but does not turn: worn relay contacts, weak battery or bad earth. Whirrs without turning the engine: worn freewheel.",
             "measure the voltage at the lower relay bolt while cranking, at least 9.5 V.")
    al = "mech_alu"
    P.lathe(sy(0), d, [(0.0365, 0.1812), (0.0365, 0.2950), (0.0340, 0.2965), (0.0340, 0.3010), (0.0100, 0.3030), (0, 0.3030), (0, 0.3015), (0.0325, 0.2995), (0.0335, 0.2945), (0.0335, 0.1812)], "steel_dark", 40)
    def two(r0, r1, n=40, at=SOL):                         # outline round starter and relay
        out = []
        for i in range(n):
            a = 2 * math.pi * i / n
            c_, s_ = math.cos(a), math.sin(a)
            p = max(((0, r0), (at, r1)), key=lambda q: q[0] * c_ + q[1])
            out.append((p[0] + p[1] * c_, p[1] * s_))
        return out
    P.extrude(two(0.0360, 0.0245), sy(0.1565), d, 0.0145, al, up=u, holes=[two(0.0330, 0.0215)])
    P.ring(sy(0), d, 0.0362, 0.0300, 0.1710, 0.1812, al, 36)
    P.extrude(two(0.0360, 0.0245), sy(0.1540), d, 0.0025, al, up=u, holes=[two(0.0215, 0.0170, 32, 0.0300)])
    q = math.degrees(math.atan2((V(CX, 0, CZ) - V(SX, 0, SZ)).dot(d.cross(u)), (V(CX, 0, CZ) - V(SX, 0, SZ)).dot(u)))
    P.extrude(seg_outline(0.0185, 0.0205, q + 82, q + 278, 14), sy(0.0560), d, 0.0985, al, up=u)       # open nose, back to the flywheel
    P.lathe(sy(0), d, [(0.0056, 0.0545), (0.0205, 0.0545), (0.0205, 0.0580), (0.0056, 0.0580)], al, 24, True)
    P.ring(sy(0), d, 0.0329, 0.0062, 0.1775, 0.1795, "mech_zinc", 32)                    # support plate of the gear
    s_ = sy(0, SOL)
    P.lathe(s_, d, [(0.0090, 0.1712), (0.0230, 0.1712), (0.0230, 0.2280), (0.0205, 0.2300), (0.0205, 0.2475), (0, 0.2475), (0, 0.2460), (0.0190, 0.2460), (0.0190, 0.2285), (0.0218, 0.2270), (0.0218, 0.1725), (0.0090, 0.1725)], "steel_dark", 32)
    P.ring(s_, d, 0.0212, 0.0100, 0.1735, 0.2170, "mech_copper", 28)                     # pull-in and holding winding
    P.lathe(s_, d, [(0, 0.2110), (0.0082, 0.2110), (0.0082, 0.2175), (0.0212, 0.2175), (0.0212, 0.2205), (0.0030, 0.2205), (0.0030, 0.2115), (0, 0.2115)][:6], "mech_iron", 24, False)
    e3 = d.cross(u)
    for s in (-1, 1):
        q3 = s_ + e3 * s * 0.0105
        P.cyl(q3 + d * 0.2420, q3 + d * 0.2620, 0.0040, "mech_copper", seg=14)
        P.box(q3 + d * 0.2405 - e3 * s * 0.0010, (0.0085, 0.0030, 0.0085), "mech_copper")
        P.cyl(q3 + d * 0.2500, q3 + d * 0.2550, 0.0075, "mech_brass", seg=6)
    t0 = s_ + e3 * 0.0105 + d * 0.2590
    P.tube([t0, t0 + V(0.012, 0.018, 0.008), V(0.115, 0.322, 0.532), V(0.150, 0.355, 0.525)], 0.0065, "wire_black", 8, 10)
    t1 = s_ - e3 * 0.0105 + d * 0.2570
    P.tube([t1, t1 + d * 0.006 - u * 0.006, sy(0.268, 0.0385), sy(0.262, 0.0350)], 0.0030, "mech_copper", 6, 8)
    for i in range(6):                             # magnets
        P.extrude(seg_outline(0.0250, 0.0333, 60 * i - 24, 60 * i + 24, 5), sy(0.2090), d, 0.0560, "mech_magnet", up=u)
    P.gear(sy(0), d, u, [(a, r) for a, r in teeth(47, 0.0223, 0.0214, 0.0232, 0.46, 0.6)], 0.1865, 0.1990, "mech_dark") if False else None
    ringo = [(0.0333 * math.cos(2 * math.pi * i / 48), 0.0333 * math.sin(2 * math.pi * i / 48)) for i in range(48)]
    P.extrude(ringo, sy(0.1870), d, 0.0125, "mech_dark", up=u, holes=[[(r * math.cos(a), r * math.sin(a)) for a, r in teeth(47, 0.0223, 0.0214, 0.0233, 0.5, 0.6)]])
    for i in range(4):                             # brushes with holders
        a = 45 + 90 * i
        m3 = k.frame(d, u)
        p_ = sy(0.2775) + m3 @ V(0.0195 * math.cos(rad(a)), 0.0195 * math.sin(rad(a)), 0)
        t = Part("t", "Engine", "", "")
        t.mats = P.mats
        rot4 = Matrix.Translation(p_) @ (m3 @ Matrix.Rotation(rad(a), 3, "Z")).to_4x4()
        for ce, si, ma in (((0, 0, 0), (0.0120, 0.0070, 0.0110), "mech_dark"), ((0.0045, 0.0045, 0), (0.0090, 0.0010, 0.0130), "mech_brass"), ((0.0045, -0.0045, 0), (0.0090, 0.0010, 0.0130), "mech_brass")):
            bm = bbox(ce, si)
            P.add_bm(bm, ma, False, rot4)
        t.bm.free()
    P.ring(sy(0), d, 0.0332, 0.0145, 0.2850, 0.2862, "mech_zinc", 32)
    P.done()
    P = Part("Housing_clutch", "Clutch_Gearbox", "starter", "", "")                      # the same bell with the hole for the nose of the starter
    o_ = CTX_("Housing_clutch")
    bm = world_bm("Housing_clutch")
    hole = boolean(bcyl(sy(0.1300), sy(0.1650), 0.0212, 32), "UNION", bcyl(sy(0.1440, 0.0260), sy(0.1640, 0.0260), 0.0180, 32))
    hb = BVHTree.FromBMesh(hole)
    for comp in islands(bm):
        fs = {f for v in comp for f in v.link_faces}
        one = bm.copy()
        idx = {f.index for f in fs}
        one.faces.ensure_lookup_table()
        bmesh.ops.delete(one, geom=[f for f in one.faces if f.index not in idx], context="FACES")
        if hb.overlap(BVHTree.FromBMesh(one)):
            one = boolean(one, "DIFFERENCE", hole.copy())
        me = bpy.data.meshes.new("t")
        one.to_mesh(me)
        one.free()
        P.bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    P.mats = list(o_.data.materials)
    P.note, P.faults, P.source = o_["note"] + ". Hole for the nose of the starter added", o_.get("faults", ""), o_.get("source", "")
    P.done()
    P = Part("Armature_starter", "Ignition_Electrics", "starter", "armature with commutator; the sun gear on its front end drives the planetary gear", "Burnt commutator: weak cranking.")
    P.cyl(sy(0.1855), sy(0.2985), 0.0046, "mech_steel", seg=16)
    P.gear(sy(0), d, u, teeth(18, 0.0232, 0.0240, 0.0205, 0.74, 0.95), 0.2120, 0.2620, "mech_iron")
    for i in range(18):
        a = 2 * math.pi * (i + 0.5) / 18
        m3 = k.frame(d, u)
        P.tube([sy(yy_) + m3 @ V(rr * math.cos(a + tw), rr * math.sin(a + tw), 0) for yy_, rr, tw in ((0.2070, 0.0140, 0.30), (0.2115, 0.0215, 0.0), (0.2625, 0.0215, 0.0), (0.2680, 0.0135, -0.30))], 0.0014, "mech_copper", seg=5, smooth=False)
    P.gear(sy(0), d, u, teeth(24, 0.0128, 0.0130, 0.0120, 0.84, 0.98), 0.2685, 0.2850, "mech_copper")
    P.gear(sy(0), d, u, teeth(13, 0.00617, 0.0070, 0.0051, 0.46, 0.5), 0.1870, 0.1995, "mech_steel")
    P.done("starter_armature")
    P = Part("Shaft_starter", "Ignition_Electrics", "starter", "planet carrier and drive shaft with spiral splines", "")
    P.cyl(sy(0.0550), sy(0.1300), 0.0054, "mech_steel", seg=18)
    P.gear(sy(0), d, u, teeth(10, 0.0058, 0.0062, 0.0054, 0.5, 0.8), 0.1300, 0.1700, "mech_steel")
    P.cyl(sy(0.1700), sy(0.1835), 0.0060, "mech_steel", seg=18)
    P.ring(sy(0), d, 0.0195, 0.0030, 0.1815, 0.1845, "mech_steel", 32)
    for i in range(3):
        m3 = k.frame(d, u)
        a = rad(120 * i)
        P.cyl(sy(0.1845) + m3 @ V(0.01425 * math.cos(a), 0.01425 * math.sin(a), 0), sy(0.2000) + m3 @ V(0.01425 * math.cos(a), 0.01425 * math.sin(a), 0), 0.0028, "mech_steel", seg=10)
    P.done("starter_shaft")
    ph = []
    for i in range(3):
        m3 = k.frame(d, u)
        a = 2 * math.pi * i / 3
        pc = m3 @ V(0.01425 * math.cos(a), 0.01425 * math.sin(a), 0)
        ph.append(pc)
        # a gap of the planet looks at the tooth of the sun: sun teeth sit at multiples of 360/13
        off = (a / (2 * math.pi) * 13) % 1.0       # where the line of centres cuts the sun, in teeth
        P = Part(f"Planet_starter_{i + 1}", "Ignition_Electrics", "starter", "planet gear of the starter", "")
        pt_ = teeth(17, 0.00808, 0.0089, 0.0070, 0.46, 0.5)
        turn = a + math.pi + 2 * math.pi / 17 * (0.5 + off)
        P.gear(sy(0) + pc, d, u, [(q_ + turn, r) for q_, r in pt_], 0.1872, 0.1992, "mech_brass", hole=0.0030, seg=12)
        P.done(f"starter_planet_{i + 1}")
    P = Part("Drive_starter", "Ignition_Electrics", "starter", "pinion with 9 teeth, roller freewheel and the collar for the fork; slides on the spiral splines into the ring gear", "Worn freewheel: the starter howls, the engine does not turn.", "the pinion must turn freely by hand one way and lock the other.")
    PG = 0.0840
    P.gear(sy(0), d, u, teeth(9, PIN_A - 0.0008, PIN_A, 0.0072, 0.52, 0.55), PG, PG + 0.0180, "mech_steel", hole=0.0058)
    P.lathe(sy(0), d, [(0.0064, PG + 0.0180), (0.0110, PG + 0.0180), (0.0160, PG + 0.0200), (0.0160, PG + 0.0420), (0.0100, PG + 0.0440), (0.0100, 0.1625), (0.0145, 0.1625), (0.0145, 0.1645), (0.0100, 0.1645), (0.0100, 0.1715), (0.0145, 0.1715), (0.0145, 0.1735), (0.0064, 0.1735)], "mech_steel", 28, True)
    P.done("starter_drive")
    P = Part("Fork_starter", "Ignition_Electrics", "starter", "horseshoe lever: the relay pulls its upper end back, the lower end pushes the pinion forward", "Broken plastic pivot: the relay clicks, the pinion stays out.")
    tilt = math.atan2(0.010, FK)
    m3 = Matrix((u, e3, d)).transposed()           # local: along the lever (outwards), across, starter axis
    loc = lambda a, b, h: sy(FKY, FK) + (Matrix.Rotation(0, 3, "X") @ (m3 @ V(a * math.cos(tilt), b, -a * math.sin(tilt)))) + (d * h)
    for s in (-1, 1):
        path = [(SOL - FK) / math.cos(tilt) * 0 + 0.004, -0.0140, -0.0270, -FK / math.cos(tilt)]
        wid = [0.0040, 0.0060, 0.0162, 0.0165]
        P.loft([[loc(a, s * w + b, h) for b, h in ((-0.0022, -0.0013), (0.0022, -0.0013), (0.0022, 0.0013), (-0.0022, 0.0013))] for a, w in zip(path, wid)], "mech_steel", sharp=30)
        e_ = loc(-FK / math.cos(tilt), s * 0.0165, 0)
        P.cyl(e_ + e3 * s * 0.001, e_ - e3 * s * 0.0052, 0.0024, "mech_steel", seg=12)
    P.loft([[loc(a, b, h) for b, h in ((-w, -0.0013), (w, -0.0013), (w, 0.0013), (-w, 0.0013))] for a, w in ((-0.004, 0.0065), (0.006, 0.0065), ((SOL - FK) / math.cos(tilt) + 0.004, 0.0035))], "mech_steel", sharp=30)
    P.cyl(sy(FKY, FK) - e3 * 0.0105, sy(FKY, FK) + e3 * 0.0105, 0.0032, "mech_black", seg=14)
    P.done("starter_fork")
    P = Part("Plunger_starter", "Ignition_Electrics", "starter", "iron plunger of the relay; its hook takes the fork, its rod pushes the contact plate", "")
    y_h = FKY - (SOL - FK) * math.tan(tilt)
    for s in (-1, 1):
        P.box(s_ + d * (y_h + 0.0055) + e3 * s * 0.0052, (0.0036, 0.0170, 0.0036), "mech_iron")
    P.cyl(s_ + d * (y_h - 0.0030) - e3 * 0.0060, s_ + d * (y_h - 0.0030) + e3 * 0.0060, 0.0016, "mech_iron", seg=10)
    P.lathe(s_, d, [(0, y_h + 0.0110), (0.0084, y_h + 0.0110), (0.0084, 0.1985), (0, 0.1985)], "mech_iron", 24)
    P.done("starter_plunger")
    P = Part("Spring_plunger_starter", "Ignition_Electrics", "starter", "return spring of the relay")
    P.coil(s_ + d * 0.1987, s_ + d * 0.2108, 0.0062, 0.0011, 3)
    P.done("starter_plunger_spring")
    P = Part("Contact_starter", "Ignition_Electrics", "starter", "copper contact plate: bridges the two bolts at the end of the plunger travel and sends more than 400 A to the motor", "Burnt plate: loud click, no cranking.", "bridge the two bolts with a thick cable: if it cranks, the plate is burnt.")
    P.lathe(s_, d, [(0, 0.2245), (0.0024, 0.2245), (0.0024, 0.2330), (0.0040, 0.2330), (0.0040, 0.2345), (0, 0.2345)], "mech_steel", 14)
    P.box(s_ + d * 0.2351, (0.0085, 0.0014, 0.0085), "mech_copper") if False else P.ring(s_, d, 0.0150, 0.0000001, 0.2345, 0.2359, "mech_copper", 24)
    P.done("starter_contact")

    # --- wipers
    par = {sn: lever_deg(sn) for sn in "LR"}
    P = Part("Wiper_linkage", "Ignition_Electrics", "wiper", "wiper gear motor with its bracket and the bushes of both spindles, in the scuttle under the grille. Moving: Crank_wiper, Rod_wiper_L/R, Spindle_wiper_L/R, Armature_wiper, Wheel_wiper",
             "Water in the motor, spindles seize when dry, worn ball joints: the wipers knock or stop out of phase.", "lift the arms off, disconnect the crank and turn the spindles by hand.")
    wa = m0 = V(WS.x - 0.0235, 0.262, 0.9170)
    P.lathe(m0, Y, [(0.0060, 0), (0.0240, 0), (0.0240, 0.1040), (0.0200, 0.1080), (0, 0.1080), (0, 0.1065), (0.0195, 0.1065), (0.0225, 0.1030), (0.0225, 0.0015), (0.0060, 0.0015)], "steel_dark", 32)
    ba = [(-0.030, -0.027), (0.030, -0.027), (0.030, 0.034), (-0.030, 0.034)]
    P.extrude(k.round_poly([(a, b) for a, b in ba], 0.012), V(WS.x, WS.y, 0.9100), Z, 0.0020, "mech_alu", up=X)
    P.extrude(k.round_poly(ba, 0.012), V(WS.x, WS.y, 0.9120), Z, 0.0260, "mech_alu", up=X, holes=[k.round_poly([(-0.0275, -0.0245), (0.0275, -0.0245), (0.0275, 0.0315), (-0.0275, 0.0315)], 0.010)])
    P.extrude(k.round_poly(ba, 0.012), V(WS.x, WS.y, 0.9380), Z, 0.0020, "mech_steel", up=X, holes=[[(0.0072 * math.cos(math.pi * i / 10), 0.0072 * math.sin(math.pi * i / 10)) for i in range(20)]])
    P.ring(WS, Z, 0.0095, 0.0056, 0.9382, 0.9510, "mech_alu", 20)
    for i in range(2):
        a0 = -60 + 180 * i
        P.extrude(seg_outline(0.0170, 0.0223, a0, a0 + 120, 8), m0 + Y * 0.030, Y, 0.048, "mech_magnet", up=X)
    for sn in "LR":
        q = SPIN[sn]
        P.lathe(q["base"], q["n"], [(0.0052, 0.0060), (0.0095, 0.0060), (0.0095, 0.0360), (0.0052, 0.0360)], "mech_alu", 20, True)
        b0 = q["base"] + q["n"] * 0.0200
        b1 = V(WS.x + 0.020, WS.y + (0.030 if sn == "L" else -0.022), 0.9390)
        dirb = (b1 - b0).normalized()
        P.tube([b0 + dirb * 0.0085, b0.lerp(b1, 0.35) + V(0, 0, -0.004), b0.lerp(b1, 0.75) + V(0, 0, -0.004), b1], 0.0050, "steel_dark", 6, 10)
    P.done()
    P = Part("Armature_wiper", "Ignition_Electrics", "wiper", "armature of the wiper motor with the worm")
    P.cyl(wa + Y * -0.0580, wa + Y * 0.1020, 0.0014, "mech_steel", seg=10)
    P.corrugated([wa - Y * 0.0560, wa - Y * 0.0350, wa - Y * 0.0120], 0.0024, "mech_steel", 0.0035, 0.0007, 10)
    P.gear(V(wa.x, 0, wa.z), Y, X, teeth(10, 0.0150, 0.0160, 0.0120, 0.75, 0.95), 0.2920, 0.3400, "mech_iron")
    P.ring(V(wa.x, 0, wa.z), Y, 0.0085, 0.0026, 0.2720, 0.2860, "mech_copper", 20)
    P.done("wiper_armature")
    P = Part("Wheel_wiper", "Ignition_Electrics", "wiper", "plastic worm wheel in the gearbox, turns the crank; a cam on it switches the motor off in the parked position", "Stripped teeth: motor runs, wipers stand still. Dirty park contact: they stop anywhere.")
    P.gear(WS, Z, X, teeth(40, 0.0222, 0.0230, 0.0212, 0.5, 0.5), 0.9135, 0.9205, "mech_white")
    P.cyl(V(WS.x, WS.y, 0.9130), V(WS.x, WS.y, 0.9600), 0.0055, "mech_steel", seg=16)
    P.done("wiper_crank")
    P = Part("Crank_wiper", "Ignition_Electrics", "wiper", "crank on the splined motor shaft, one ball for both rods", "Loose nut: the wipers slip and stop anywhere.", "13 mm nut under the grille.")
    cp = crank_pin()
    P.extrude([(a, b) for a, b in k.round_poly([(-0.008, -0.008), (WC + 0.007, -0.0065), (WC + 0.007, 0.0065), (-0.008, 0.008)], 0.006)], V(WS.x, WS.y, 0.9560), Z, 0.0035, "mech_steel", up=-Y)
    P.cyl(V(WS.x, WS.y, 0.9595), V(WS.x, WS.y, 0.9640), 0.0075, "mech_zinc", seg=6)
    P.cyl(V(cp.x, cp.y, 0.9590), V(cp.x, cp.y, 0.9805), 0.0035, "mech_steel", seg=12)
    P.done("wiper_crank")
    for sn, dz in (("L", 0.0105), ("R", 0.0038)):
        q = SPIN[sn]
        lp = rot(q["base"], q["n"], par[sn]) @ (q["base"] + q["mid"] * WL)
        q["park"], q["pin0"] = par[sn], lp
        P = Part("Rod_wiper_" + sn, "Ignition_Electrics", "wiper", "rod between crank and wiper lever, plastic ball sockets at both ends", "Worn sockets: knock, the blades hit the frame or each other.", "move the arm by hand, there must be no free play.")
        ds = (lp - cp).normalized()
        P.ring(V(cp.x, cp.y, cp.z + dz), Z, 0.0075, 0.0037, -0.0022, 0.0022, "mech_black", 18)
        P.cyl(lp - q["n"] * 0.0035, lp + q["n"] * 0.0035, 0.0078, "mech_black", seg=18)
        P.tube([cp + ds * 0.0072 + Z * dz, cp + ds * 0.02 + Z * dz, lp - ds * 0.0076], 0.0032, "steel_dark", smooth=False, seg=10)
        P.done("wiper_rod_" + sn)
        P = Part("Spindle_wiper_" + sn, "Ignition_Electrics", "wiper", "spindle with its lever; the wiper arm sits on the splines at the top", "Seized in its bush: slow or stopped wipers, burnt motor.", "oil the bushes every autumn.")
        P.cyl(q["base"] - q["n"] * 0.0045, q["base"] + q["n"] * ((q["hub"].z - 0.9535) / q["n"].z + 0.002), 0.0050, "mech_steel", seg=16)
        m3 = k.frame(q["n"], lp - q["base"])
        o_ = k.round_poly([(-0.009, -0.008), (WL + 0.006, -0.005), (WL + 0.006, 0.005), (-0.009, 0.008)], 0.005)
        P.extrude(o_, q["base"] - q["n"] * 0.0078, q["n"], 0.0030, "steel_dark", up=lp - q["base"])
        P.cyl(lp - q["n"] * 0.0050, lp - q["n"] * 0.0036, 0.0045, "mech_steel", seg=12)
        P.done("wiper_spindle_" + sn)

    # --- heater
    cxh, czh = (HX0 + HX1) / 2, (HZ0 + HZ1) / 2
    rr_ = lambda g: k.round_poly([(HZ0 - czh + g, HX0 - cxh + g), (HZ1 - czh - g, HX0 - cxh + g), (HZ1 - czh - g, HX1 - cxh - g), (HZ0 - czh + g, HX1 - cxh - g)], 0.022, 4)
    P = Part("Heater_housing", "Interior", "heater", "heater unit under the air intake grille on the right side, behind the felt partition: blower, flap and radiator in one plastic box, outlet through the bulkhead", "Leaves in the intake: whine of the fan, water on the passenger floor.",
             "take the grille off and look at the filter and the drains.")
    o_ = V(cxh, HY0, czh)
    shell = bmesh.new()
    tmp = Part("t", "Interior", "", "")
    tmp.extrude(rr_(0), o_, Y, HY1 - HY0, "mech_black", up=Z)
    me = bpy.data.meshes.new("t")
    tmp.bm.to_mesh(me)
    tmp.bm.free()
    shell.from_mesh(me)
    tmp = Part("t", "Interior", "", "")
    tmp.extrude(rr_(0.0025), o_ + Y * 0.0025, Y, HY1 - HY0 - 0.005, "mech_black", up=Z)
    inner = bmesh.new()
    me2 = bpy.data.meshes.new("t2")
    tmp.bm.to_mesh(me2)
    tmp.bm.free()
    inner.from_mesh(me2)
    shell = boolean(shell, "DIFFERENCE", inner)
    shell = boolean(shell, "DIFFERENCE", bbox(V(cxh, -0.3830, HZ1), (0.140, 0.052, 0.030)))         # intake above the fan
    shell = boolean(shell, "DIFFERENCE", bbox(V(HX0, -0.1320, 0.690), (0.030, 0.050, 0.130)))       # outlet to the cabin
    P.add_bm(shell, "mech_black", True, None, 30)
    P.ring(V(cxh, -0.3520, czh), Y, 0.0450, 0.0425, -0.0022, 0.0022, "mech_black", 32)
    P.extrude(rr_(0.0028), V(cxh, -0.3500, czh), Y, 0.0025, "mech_black", up=Z, holes=[[(0.0425 * math.cos(2 * math.pi * i / 32), 0.0425 * math.sin(2 * math.pi * i / 32)) for i in range(32)]])       # wall between fan and flap
    P.box(V(cxh, -0.1845, FLP.z), (0.224, 0.0390, 0.0030), "mech_black")                           # shelf above the radiator
    for x0, x1 in ((HX0 - 0.052, HX0 - 0.0002),):
        for z0, z1, y0, y1 in ((0.6230, 0.6250, -0.1590, -0.1050), (0.7550, 0.7570, -0.1590, -0.1050), (0.6250, 0.7550, -0.1590, -0.1570), (0.6250, 0.7550, -0.1070, -0.1050)):
            P.box(V((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), "mech_black")
    P.done()
    P = Part("Filter_cabin", "Interior", "heater", "filter element of the cabin air in front of the fan", "Clogged: little air, misted windows.", "change it every 15 000 km.")
    n = 14
    top_, bot_ = [], []
    for i in range(n * 2 + 1):
        x = cxh - 0.066 + 0.132 * i / (2 * n)
        top_.append((HZ1 + (0.0140 if i % 2 else 0.0010), x))
    pts = [(a, b) for a, b in top_] + [(a - 0.0012, b) for a, b in reversed(top_)]
    P.extrude([(a, b) for a, b in pts], V(0, -0.4070, 0), Y, 0.0480, "mech_card", up=Z) if False else P.sheet(lambda uu, vv: V(cxh - 0.066 + 0.132 * uu, -0.4070 + 0.048 * vv, HZ1 + (0.0140 if round(uu * 2 * n) % 2 else 0.0020)), 2 * n, 1, "mech_card", 0.0008, sharp=10)
    for y in (-0.4085, -0.3575):
        P.box(V(cxh, y, HZ1 + 0.0080), (0.140, 0.0020, 0.0150), "mech_black")
    P.done()
    P = Part("Motor_blower", "Interior", "heater", "fan motor on the right end wall of the heater, four speeds by a resistor", "Fan runs only on the fastest speed: burnt resistor in the air stream.")
    fo = V(cxh, 0, czh)
    P.lathe(fo, Y, [(0, -0.4172), (0.0300, -0.4172), (0.0300, -0.3800), (0.0260, -0.3760), (0, -0.3760)], "steel_dark", 32)
    P.done()
    P = Part("Rotor_blower", "Interior", "heater", "squirrel-cage fan of the heater", "Leaves in it: imbalance and whine.")
    P.lathe(fo, Y, [(0, -0.3735), (0.0350, -0.3735), (0.0690, -0.3690), (0.0690, -0.3675), (0.0350, -0.3718), (0, -0.3718)], "mech_black", 40)
    P.ring(fo, Y, 0.0690, 0.0560, -0.4120, -0.4105, "mech_black", 40)
    for i in range(30):
        a = 2 * math.pi * i / 30
        P.box(fo + V(0.0625 * math.cos(a), -0.3900, 0.0625 * math.sin(a)), (0.0125, 0.0440, 0.0012), "mech_black", rot=(0, -math.degrees(a) + 38, 0))
    P.done("blower")
    P = Part("Heater_core", "Cooling", "heater", "radiator of the heater: hot coolant runs through it all the time, there is no tap", "Leak: sweet smell, misted windows, wet passenger carpet. Clogged: cold heater with a warm engine.", "both hoses must be equally hot after the drive.")
    y0, y1 = -0.2030, -0.1660
    zz0, zz1 = HZ0 + 0.0045, FLP.z - 0.0030
    for x0, x1 in ((HX0 + 0.0040, HX0 + 0.0240), (HX1 - 0.0240, HX1 - 0.0040)):
        P.box(V((x0 + x1) / 2, (y0 + y1) / 2, (zz0 + zz1) / 2), (x1 - x0, y1 - y0, zz1 - zz0), "mech_black", bevel=0.003)
    for i in range(7):
        zt = zz0 + 0.010 + (zz1 - zz0 - 0.020) * i / 6
        for yt in (y0 + 0.010, y1 - 0.010):
            P.cyl(V(HX0 + 0.0235, yt, zt), V(HX1 - 0.0235, yt, zt), 0.0040, "mech_alu", seg=10, cap=False)
    for i in range(34):
        x = HX0 + 0.0290 + (HX1 - HX0 - 0.058) * i / 33
        P.box(V(x, (y0 + y1) / 2, (zz0 + zz1) / 2), (0.0006, y1 - y0 - 0.003, zz1 - zz0 - 0.004), "mech_alu")
    P.done()
    P = Part("Pipes_heater_core", "Cooling", "heater", "two pipes from the heater radiator to the hoses at the bulkhead (Heater_hoses_bulkhead)", "Leaking joint: coolant on the passenger side.")
    for y_e, zc in ((0.0600, 0.6300), (0.1200, 0.7000)):
        P.tube([V(HX0 + 0.012, y1 - 0.004, zc), V(HX0 + 0.012, -0.1300, zc), V(HX0 + 0.004, HY1 + 0.010, zc), V(-0.4180, -0.0300, zc * 0.5 + 0.315), V(-0.4500, y_e - 0.040, 0.6310), V(-0.4520, y_e, 0.6310)], 0.0080, "mech_alu", 6, 12)
    P.done()
    P = Part("Flap_heater", "Interior", "heater", "temperature flap: sends the air through the radiator (hot) or over it (cold)", "Stuck flap or broken gear of its micromotor: always hot or always cold.", "turn the knob from cold to hot with the engine warm and listen for the small motor.")
    P.cyl(V(HX0 + 0.0030, FLP.y, FLP.z), V(HX1 + 0.0120, FLP.y, FLP.z), 0.0035, "mech_black", seg=12)
    P.box(V(cxh, FLP.y, FLP.z - 0.0640), (0.2200, 0.0025, 0.1260), "mech_black")
    P.box(V(cxh, FLP.y, FLP.z - 0.1265), (0.2200, 0.0060, 0.0030), "mech_foam")
    P.done("heater_flap")
    P = Part("Micromotor_heater", "Ignition_Electrics", "heater", "gear motor of the temperature flap with its position sensor", "Hums or does nothing: stripped plastic gears.")
    P.box(V(HX1 + 0.0140, FLP.y, FLP.z + 0.006), (0.0230, 0.0420, 0.0560), "mech_black", bevel=0.003)
    P.cyl(V(HX1 + 0.0140, FLP.y, FLP.z + 0.0330), V(HX1 + 0.0140, FLP.y, FLP.z + 0.0520), 0.0095, "steel_dark", seg=20)
    P.done()

    # --- horn
    P = Part("Horn", "Ignition_Electrics", "horn", "electromagnetic disc horn behind the bumper grille, in front of the radiator panel", "Silent: fuse F7, contact ring under the steering wheel, corroded breaker. Hoarse: turn the screw on its back.", "put 12 V directly on its two tabs.")
    P.lathe(HORN, X, [(0, -0.0260), (0.0180, -0.0260), (0.0300, -0.0220), (0.0440, -0.0040), (0.0480, -0.0010), (0.0480, 0.0000), (0.0435, -0.0010), (0.0290, -0.0205), (0.0175, -0.0245), (0, -0.0245)], "steel_dark", 36)
    P.lathe(HORN, X, [(0.0480, 0.0008), (0.0480, 0.0020), (0.0430, 0.0060), (0.0240, 0.0100), (0.0110, 0.0105), (0.0110, 0.0095), (0.0235, 0.0090), (0.0425, 0.0050), (0.0470, 0.0008)], "steel_dark", 36, True)
    P.ring(HORN, X, 0.0170, 0.0075, -0.0235, -0.0090, "mech_copper", 28)
    P.cyl(HORN - X * 0.0244, HORN - X * 0.0100, 0.0035, "mech_iron", seg=14)
    P.box(HORN + V(-0.012, 0.0220, -0.018), (0.0050, 0.0120, 0.0040), "mech_brass")
    P.box(HORN + V(-0.0290, 0, 0.0220), (0.0025, 0.0180, 0.0620), "mech_zinc")
    P.bolt(HORN - X * 0.0258, -X, 0.006, "mech_zinc", stud=0.004)
    P.done()
    P = Part("Diaphragm_horn", "Ignition_Electrics", "horn", "steel diaphragm with the armature; the breaker switches the coil on and off some 400 times a second")
    P.lathe(HORN, X, [(0, 0.0004), (0.0300, 0.0004), (0.0350, 0.0009), (0.0400, 0.0004), (0.0465, 0.0004), (0.0465, 0.0000), (0.0400, 0.0000), (0.0350, 0.0005), (0.0300, 0.0000), (0, 0)], "mech_steel", 36)
    P.lathe(HORN, X, [(0, -0.0080), (0.0065, -0.0080), (0.0065, -0.0001), (0, -0.0001)], "mech_iron", 20)
    P.done("horn")

    # --- washer pump
    wp = V(WPX, WPY, 0)
    P = Part("Washer_pump", "Ignition_Electrics", "washer", "electric washer pump in the rubber collar of the tank, its body hangs in the water; the plug and the hose are part of Washer_tank", "Does not hum: fuse or plug. Hums without water: hose off, frozen or blocked jets.", "in winter let it run once after filling frost-proof fluid.")
    P.lathe(wp, Z, [(0, 0.7838), (0.0170, 0.7838), (0.0170, 0.7480), (0.0150, 0.7400), (0.0060, 0.7400), (0.0060, 0.7415), (0.0145, 0.7415), (0.0156, 0.7490), (0.0156, 0.7824), (0, 0.7824)], "mech_black", 28)
    for i in range(2):
        P.extrude(seg_outline(0.0122, 0.0154, -55 + 180 * i, 55 + 180 * i, 6), V(WPX, WPY, 0.7600), Z, 0.0180, "mech_magnet", up=X)
    P.done()
    P = Part("Rotor_washer_pump", "Ignition_Electrics", "washer", "armature and impeller of the washer pump")
    P.cyl(V(WPX, WPY, 0.7425), V(WPX, WPY, 0.7815), 0.0010, "mech_steel", seg=8)
    P.gear(wp, Z, X, teeth(6, 0.0105, 0.0115, 0.0075, 0.78, 0.95), 0.7610, 0.7770, "mech_iron")
    for i in range(5):
        a = 2 * math.pi * i / 5
        P.box(V(WPX + 0.0060 * math.cos(a), WPY + 0.0060 * math.sin(a), 0.7470), (0.0110, 0.0012, 0.0060), "mech_white", rot=(0, 0, math.degrees(a) + 20))
    P.done("washer_pump")

    G = "electrics"
    c0 = ENG @ a_
    mover("alternator", G, "rotate", ["Rotor_alternator", "Pulley_alternator"], "crankshaft by the belt", "angle = 1.931 * crank angle, same direction (belt radii of the model 56 / 29 mm)", lambda: rot(c0, Y, 360 * S["turn"]), pivot=c0, axis=Y, ratio=1.931)
    ax_s = sy(0)
    mover("starter_plunger", G, "slide", ["Plunger_starter"], "starter relay 0..1", f"d = tan-law of the fork: 0.0212 * (tan 14.74 - tan(14.74 deg - fork angle)), up to {2 * 0.0212 * 0.010 / FK:.4f} m", lambda: slide(Y, plunger()), axis=Y, range_m=[0, 2 * (SOL - FK) * 0.010 / FK])
    mover("starter_plunger_spring", G, "stretch", ["Spring_plunger_starter"], "starter_plunger", "rear end fixed", lambda: between(s_ + d * 0.2108, s_ + d * 0.1987, s_ + d * 0.2108, s_ + d * (0.1987 + plunger())), a=s_ + d * 0.2108, b=s_ + d * 0.1987, b_moves_with="starter_plunger")
    mover("starter_contact", G, "slide", ["Contact_starter"], "end of the plunger travel", "d = 0.0030 * clamp((relay - 0.75) / 0.25, 0, 1): touches at 1, only then the motor runs", lambda: slide(Y, 0.0030 * max(0, min(1, (S["start"] - 0.75) / 0.25))), axis=Y, range_m=[0, 0.0030])
    fp = sy(FKY, FK)
    mover("starter_fork", G, "rotate", ["Fork_starter"], "starter relay", "angle = 29.49 deg * relay (upper end back, lower end towards the engine)", lambda: rot(fp, e3, fork_sign * fork_deg()), pivot=fp, axis=e3 * fork_sign, range_deg=[0, 29.49])
    mover("starter_drive", G, "slide", ["Drive_starter"], "fork and shaft", "d = -Y, 0.010 - 0.038 * tan(14.74 deg - fork angle), 0.020 m when engaged; also turns with starter_shaft. Engaged: speed = crank * 129 / 9 at most; when the engine is faster the freewheel slips. mesh_phase_deg = spin at which the teeth of the engaged pinion stand between those of the ring gear at crank angle 0",
          lambda: slide(-Y, collar()) @ rot(ax_s, Y, 360 * S["turn"]), axis=-Y, range_m=[0, 0.020], spin_pivot=ax_s, spin_axis=Y, teeth=9, ring_teeth=RING_T, mesh_phase_deg=20)
    mover("starter_shaft", G, "rotate", ["Shaft_starter"], "starter motor", "engine cranking: angle = -(129 / 9) * crank angle", lambda: rot(ax_s, Y, 360 * S["turn"]), pivot=ax_s, axis=Y, basis="9 teeth from catalogues, 129 from the model")
    mover("starter_armature", G, "rotate", ["Armature_starter"], "starter motor", "angle = 4.615 * starter_shaft (planetary gear 13 / 17 / 47, ring fixed)", lambda: rot(ax_s, Y, 360 * S["turn"] * (1 + 47 / 13)), pivot=ax_s, axis=Y, ratio=1 + 47 / 13)
    for i, pc in enumerate(ph):
        pp = sy(0.19) + pc
        mover(f"starter_planet_{i + 1}", G, "rotate", [f"Planet_starter_{i + 1}"], "starter_shaft", "orbits with starter_shaft; on its own pin it turns by -47/17 of the shaft angle", lambda pp=pp: rot(pp, Y, -360 * S["turn"] * 47 / 17), parent="starter_shaft", pivot=pp, axis=Y, ratio=-47 / 17)
    mover("wiper_crank", G, "rotate", ["Crank_wiper", "Wheel_wiper"], "wiper motor", "angle = -360 deg * phase; phase 0 = parked, one turn = one stroke up and down; about 45 and 65 turns per minute (estimate)", lambda: rot(WS, Z, -360 * S["wipe"]), pivot=WS, axis=Z, crank_pin=cp, crank_m=WC)
    mover("wiper_armature", G, "rotate", ["Armature_wiper"], "wiper motor", "angle = 40 * crank angle (estimate); show it slower", lambda: rot(wa, Y, 360 * S["turn"]), pivot=wa, axis=Y, ratio=40)
    tb = {}
    keepw = S["wipe"]
    for sn in "LR":
        tb[sn] = []
        for i in range(25):
            S["wipe"] = i / 24
            tb[sn].append([round(i / 24, 4), round(lever_deg(sn) - SPIN[sn]["park"], 2)])
    S["wipe"] = keepw
    for sn in "LR":
        q = SPIN[sn]
        mover("wiper_spindle_" + sn, G, "rotate", ["Spindle_wiper_" + sn, "Wiper_front_" + sn], "wiper_crank", "four-bar linkage; angle by table_phase_deg (linear between the points), 0 = parked. The blade stays within about 12 mm of the glass", lambda sn=sn, q=q: rot(q["base"], q["n"], lever_deg(sn) - q["park"]), pivot=q["base"], axis=q["n"],
              table_phase_deg=tb[sn], lever_m=WL, rod_m=q["rod"])
        mover("wiper_rod_" + sn, G, "aim", ["Rod_wiper_" + sn], "wiper_crank and wiper_spindle", "a on the crank pin, b on the lever pin", lambda sn=sn, q=q: between(cp, q["pin0"], crank_pin(), pose("wiper_spindle_" + sn) @ q["pin0"], False), a=cp, a_moves_with="wiper_crank", b=q["pin0"], b_moves_with="wiper_spindle_" + sn)
    print("WIPER", {sn: (min(a for _, a in tb[sn]), max(a for _, a in tb[sn])) for sn in "LR"})
    mover("blower", G, "rotate", ["Rotor_blower"], "fan switch", "up to about 3000 rpm at the fastest speed (estimate); show it slower", lambda: rot(V(cxh, 0, czh), Y, 360 * S["turn"]), pivot=V(cxh, -0.39, czh), axis=Y)
    mover("heater_flap", G, "rotate", ["Flap_heater"], "temperature knob 0..1", "angle = -172 deg * heat; 0 = radiator shut (cold), -172 = way over the radiator shut (hot)", lambda: rot(FLP, X, -172 * S["flap"]), pivot=V(cxh, FLP.y, FLP.z), axis=X, range_deg=[-172, 0])
    mover("horn", G, "slide", ["Diaphragm_horn"], "horn button", "d = 0.0003 m * sin(2 pi 400 t); a real picture is a blur, show 0.0008 at 20 Hz", lambda: slide(X, -0.0008 * S["horn"]), axis=-X, range_m=[0, 0.0008])
    mover("washer_pump", G, "rotate", ["Rotor_washer_pump"], "washer stalk", "about 10000 rpm (estimate); show it slower", lambda: rot(wp, Z, 360 * S["turn"]), pivot=wp, axis=Z)


fork_sign = -1.0


def tree_of(obs, m=None):
    bm = bmesh.new()
    for o in obs:
        me = o.data
        n = len(bm.verts)
        bm.from_mesh(me)
        w = (m or Matrix()) @ o.matrix_world
        bm.verts.ensure_lookup_table()
        for v in bm.verts[n:]:
            v.co = w @ v.co
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


wiper_setup()
for g, f in GROUPS.items():
    if not ONLY or g in ONLY or g == "suspension":
        f()
tris = {}
for o in PARTS:
    o.data.calc_loop_triangles()
    tris[o.name] = len(o.data.loop_triangles)
print("PARTS", len(PARTS), "MOVERS", len(MV), "TRIANGLES", sum(tris.values()))
print("HEAVY", sorted(((n, a) for a, n in tris.items()), reverse=True)[:14])


# =============================================================================================
# contract for the simulation
# =============================================================================================
MINE = {o.name for o in PARTS}
CTX = {o.name[4:]: o for o in bpy.data.objects if o.name.startswith("ctx_") and o.type in ("MESH", "EMPTY")}


def below(o):
    for ch in o.children:
        yield ch
        yield from below(ch)


def resolve():
    """Which mover carries which object: {name: mover}; nodes with children are spelled out."""
    who = {}
    for m, q in MV.items():
        for p in q["parts"]:
            if "(" not in p:
                assert p in MINE or p in CTX, ("no such part", m, p)
                assert p not in who, ("two movers", p, who.get(p), m)
                who[p] = m
    for m in [q for q in MV if q.startswith("arm_") and not q.startswith("arm_front")] + ["steer_FL", "steer_FR"]:
        if m not in MV:
            continue
        for p in MV[m]["parts"]:
            if "(" in p:
                for ch in below(CTX[p.split(" ")[0]]):
                    who.setdefault(ch.name[4:], m)
    for o in PARTS:
        mv = o["Mechanism"]
        if mv in ("steer_FL", "steer_FR"):
            who[o.name] = mv
        if ONLY is None and mv != "fixed":
            assert who.get(o.name) == mv, ("mover does not match", o.name, mv, who.get(o.name))
    return who


WHO = resolve()
HOUSINGS = {
    "brakes": ["Brake_booster", "Brake_master_cylinder", "Cylinder_caliper_FL", "Cylinder_caliper_FR", "Caliper_FL", "Caliper_FR", "Brake_drum_RL", "Brake_drum_RR", "Brake_wheel_cylinder_RL", "Brake_wheel_cylinder_RR", "Regulator_pressure_rear_brake"],
    "steering": ["Rack_steering", "Pinion_steering", "Boot_rack_L", "Boot_rack_R", "Steering_column"],
    "suspension": ["Damper_front_FL", "Damper_front_FR", "Boot_strut_FL", "Boot_strut_FR", "Damper_rear_L", "Damper_rear_R", "Boot_damper_rear_L", "Boot_damper_rear_R"],
    "fluids": ["Housing_valve_oil", "Oil_filter", "Oil_filter_element", "Fuel_tank", "Fuel_pump"],
    "electrics": ["Alternator", "Starter", "Housing_clutch", "Wiper_linkage", "Heater_housing", "Horn", "Washer_tank", "Washer_pump"]}


def contract():
    js = {"_about": "Written by scripts/Mechanisms_L3.py contract, do not edit by hand. How the parts of parts/Mechanisms_L3.blend and some parts of the other groups move.",
          "units": "metres, degrees; X forward, Y left, Z up; right-hand rotation about axis; every matrix acts on the car coordinates of the REST pose",
          "types": {"rotate": "turn by the angle about the line pivot + axis", "slide": "shift along axis", "stretch": "rest segment a-b goes to a'-b': shift a to a', smallest turn of the direction, scale only along it by |a'b'| / |ab| (springs, bellows, diaphragm)",
                    "aim": "as stretch without the scale: a goes to a', the part points at b'", "rigid": "see formula"},
          "order": "world = parent mover * own movement; a_moves_with / b_moves_with = the end point follows that mover (with its parents)",
          "reuse": "true: the part is the one of Chassis_L3 / Body_L3 / Interior_L3, only the movement is new",
          "steering_sign": "steering wheel + = left; wheel travel + = wheel up; crank angle as in INTERNALS.json",
          "transparent_for_a_look_inside": {g: [n for n in v if n in MINE or n in CTX] for g, v in HOUSINGS.items()},
          "rest": {q: v for q, v in REST.items()}, "movers": {}}
    for m, q in MV.items():
        d = {a: b for a, b in q.items() if a != "fn" and b not in (None, False)}
        d["parts"] = sorted(n for n, w in WHO.items() if w == m)
        if any("(" in p for p in q["parts"]):
            d["nodes"] = [p.split(" ")[0] for p in q["parts"] if "(" in p]
        js["movers"][m] = d
    js["fixed_parts"] = sorted(o.name for o in PARTS if o["Mechanism"] == "fixed")
    # test values: matrices of a few poses, so that the page can check its own evaluator
    keep_ = dict(S)
    S.update(brake=1.0, hand=0.5, steer=300.0, FL=0.03, FR=-0.02, RL=0.04, RR=-0.03, reg=1.0, oil=0.5, fuel=0.8, start=1.0, wipe=0.3, flap=0.5)
    js["test"] = {"state": {q: v for q, v in S.items() if v}, "tolerance_m": 0.0005,
                  "points": {m: {"from": r_(q0_), "to": r_(pose(m) @ q0_)} for m in MV for q0_ in [centre(next((n for n, w in WHO.items() if w == m), None))] if q0_ is not None}}
    S.update(keep_)
    path = os.path.join(OUT or os.path.join(k.ROOT, "simulation"), "MECHANISMS.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(js, f, indent=1)
        f.write("\n")
    print("CONTRACT", path, os.path.getsize(path))


def obj(n):
    return bpy.data.objects.get(n) if n in MINE else CTX.get(n)


def centre(n):
    o = obj(n) if n else None
    if o is None or o.type != "MESH":
        return None
    q = [o.matrix_world @ V(*b) for b in o.bound_box]
    return sum(q, V(0, 0, 0)) / 8


# =============================================================================================
# checks
# =============================================================================================
def debug():
    """debug=A,B lists where two parts touch at rest or in the state given as q=value."""
    for a in ARGS:
        if a.startswith("debug="):
            S.update(REST)
            for q in ARGS:
                if q.split("=")[0] in S:
                    S[q.split("=")[0]] = float(q.split("=")[1])
            ts = []
            for n in a[6:].split(","):
                bm = bmesh.new()
                bm.from_mesh(obj(n).data)
                bm.transform((pose(WHO[n]) if n in WHO else Matrix()) @ obj(n).matrix_world)
                ts.append((BVHTree.FromBMesh(bm), [(f.calc_center_median(), len(f.verts), f.material_index) for f in bm.faces]))
            for i, j in ts[0][0].overlap(ts[1][0])[:40]:
                print("  ", r_(ts[0][1][i][0], 4), ts[0][1][i][1:], r_(ts[1][1][j][0], 4), ts[1][1][j][1:])


def poses():
    P = [("rest", {})]
    a = lambda g, n, **q: P.append((g + " " + n, q)) if not ONLY or g in ONLY else None
    a("brakes", "half", brake=0.5)
    a("brakes", "full", brake=1.0)
    a("brakes", "worn", brake=1.0, wear_in=0.0085, wear_out=0.0085, wear_shoe=0.0025)
    a("brakes", "hand half", hand=0.5)
    a("brakes", "hand full", hand=1.0)
    a("brakes", "regulator", brake=1.0, reg=1.0, RL=0.02)
    for w in (-720, -400, -45, 45, 400, 720):
        a("steering", str(w), steer=float(w))
    a("suspension", "bump", FL=0.03, FR=0.03, RL=0.02, RR=0.02)
    a("suspension", "half bump", FL=0.015, FR=0.015, RL=0.01, RR=0.01)
    a("suspension", "droop", FL=-0.07, FR=-0.07, RL=-0.06, RR=-0.06)
    a("suspension", "roll and lock", FL=0.03, FR=-0.05, RL=0.02, RR=-0.05, steer=720.0)
    a("suspension", "droop and lock", FL=-0.07, FR=-0.07, steer=-720.0)
    a("fluids", "open, full", oil=1.0, filter=1.0, fuel=1.0, turn=0.03)
    a("fluids", "empty", oil=0.5, filter=0.5, fuel=0.0, turn=0.06)
    for i in range(1, 9):
        a("electrics", f"phase {i}", wipe=i / 8 if i < 8 else 0.94, start=min(1.0, i / 4), flap=min(1.0, i / 5), turn=i / 23, horn=1.0)
    return P


def bb(o, m):
    q = [m @ o.matrix_world @ V(*b) for b in o.bound_box]
    return [min(v[i] for v in q) for i in range(3)], [max(v[i] for v in q) for i in range(3)]


def depth(ta, tb, pairs, va, vb):
    """How deep the crossing faces of a reach into b and the other way round (mm)."""
    out = []
    for t, idx, vv in ((tb, {i for i, _ in pairs}, va), (ta, {j for _, j in pairs}, vb)):
        d = 0
        for i in idx:
            for v in vv(i):
                q = t.find_nearest(v)
                if q[0] is not None and (v - q[0]).dot(q[1]) < 0:
                    d = max(d, q[3])
        out.append(d * 1000)
    return out


def check():
    S.update(REST)
    for m in MV:
        w = pose(m)
        err = max(abs(w[i][j] - (1 if i == j else 0)) for i in range(4) for j in range(4))
        if err > 1e-5:
            print("REST NOT IDENTITY", m, round(err, 6))
    everything = [obj(n) for n in sorted(MINE | set(CTX))]
    everything = [o for o in everything if o.type == "MESH"]
    rest = set()
    trees = {}
    done_ = {}

    def get(o, m, key):
        if key not in trees:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.transform(m @ o.matrix_world)
            t = BVHTree.FromBMesh(bm)
            trees[key] = (t, [[v.co.copy() for v in f.verts] for f in bm.faces])
            bm.free()
        return trees[key]
    for label, st in poses():
        S.update(REST)
        S.update(st)
        mats = {m: pose(m) for m in MV}
        moved = {n for n, m in WHO.items() if max(abs(mats[m][i][j] - (i == j)) for i in range(4) for j in range(4)) > 2e-5}
        for q in [q for q in trees if q[1] is not None]:
            del trees[q]
        boxes = {o.name: bb(o, mats[WHO[n]] if (n := o.name.replace("ctx_", "")) in moved else Matrix()) for o in everything}
        bad = {}
        for i, a in enumerate(everything):
            na = a.name.replace("ctx_", "")
            for b in everything[i + 1:]:
                nb = b.name.replace("ctx_", "")
                if label == "rest" and not (na in MINE or nb in MINE) or label != "rest" and not (na in moved or nb in moved):
                    continue
                if WHO.get(na) == WHO.get(nb) and label != "rest":
                    continue
                (l0, h0), (l1, h1) = boxes[a.name], boxes[b.name]
                if any(l0[j] > h1[j] or l1[j] > h0[j] for j in range(3)):
                    continue
                ka = get(a, mats[WHO[na]] if na in moved else Matrix(), (a.name, label if na in moved else None))
                kb = get(b, mats[WHO[nb]] if nb in moved else Matrix(), (b.name, label if nb in moved else None))
                p = ka[0].overlap(kb[0])
                if p:
                    da, db = depth(ka[0], kb[0], p, lambda i: ka[1][i], lambda i: kb[1][i])
                    old = 0
                    if label == "rest":            # did the solid original touch the same neighbour?
                        oa, ob_ = CTX.get(na, a), CTX.get(nb, b)
                        if (oa, ob_) != (a, b):
                            old = len(get(oa, Matrix(), (oa.name, None))[0].overlap(get(ob_, Matrix(), (ob_.name, None))[0]))
                    at = sum((sum(ka[1][i], V(0, 0, 0)) / len(ka[1][i]) for i, _ in p), V(0, 0, 0)) / len(p)
                    bad[(na, nb)] = (len(p), round(da, 1), round(db, 1), "at", *r_(at, 3), "was" if old and not (na in MINE and nb in MINE) else "")
        if label == "rest":
            rest = dict(bad)
            show = bad
        else:                                          # new contacts, or clearly deeper ones than at rest
            show = {q: v for q, v in bad.items() if q not in rest or min(v[1:3]) > min(rest[q][1:3]) + 0.7}
        print("POSE", label, st, "moved", len(moved), "contacts", len(bad), "shown", len(show))
        for q, v in sorted(show.items(), key=lambda t: -min(t[1][1:3])):
            if min(v[1:3]) >= 0.3 or v[0] > 0 and label != "rest":
                print("   ", *q, *v)
    S.update(REST)


if "contract" in WHAT or "save" in WHAT:
    contract()
debug()
if "check" in WHAT:
    check()


# =============================================================================================
# pictures
# =============================================================================================
def shot(path, state, show, eye, target, lens=60, cut=(), plane=None, size=(640, 560), up=None, fill=True):
    """One frame: parts `show` in the given state, parts `cut` opened by the plane (point, normal; the side of the normal goes)."""
    S.update(REST)
    S.update(state)
    bpy.context.view_layer.update()
    tmp = []
    for n in list(show) + list(cut):
        o = obj(n)
        if o is None:
            print("NO PART", n)
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform((pose(WHO[n]) if n in WHO else Matrix()) @ o.matrix_world)
        if n in cut:
            r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=plane[0], plane_no=plane[1], clear_outer=True)
            if fill:
                bmesh.ops.triangle_fill(bm, use_beauty=True, edges=[e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)])
        me = o.data.copy()
        bm.to_mesh(me)
        bm.free()
        t = bpy.data.objects.new("shot_" + n, me)
        bpy.context.scene.collection.objects.link(t)
        tmp.append(t)
    k.render(path, eye, target, lens, size, show=("shot_",), up=up)
    for t in tmp:
        me = t.data
        bpy.data.objects.remove(t)
        bpy.data.meshes.remove(me)


def carried(*ms):
    return [n for n, w in WHO.items() if w in ms and obj(n).type == "MESH"]


def pictures():
    import numpy as np
    A_ = V(-0.15, 0.265, 0.818)
    bmc = ["Booster_valve_body", "Booster_valve_plunger", "Rod_booster_master", "Spring_booster", "Boots_booster_studs", "Pushrod_brake_pedal", "Pedal_brake", "Piston_master_front", "Piston_master_rear", "Spring_master_front", "Spring_master_rear"]
    boo = dict(show=bmc, cut=["Brake_booster", "Brake_master_cylinder", "Booster_diaphragm", "Boot_booster_tail"], plane=(A_, V(0, -1, 0)), eye=(-0.15, -0.90, 0.95), target=(-0.20, 0.265, 0.80), lens=78)
    wc = V(RX, CYLY, CZW)
    drum = ["Brake_shoe_front_RL", "Brake_shoe_rear_RL", "Lever_handbrake_RL", "Spreader_plate_RL", "Shield_brake_RL", "Brake_wheel_cylinder_RL", "Piston_wheel_cylinder_front_RL", "Piston_wheel_cylinder_rear_RL", "Support_brake_shoe_RL"] + [n for n in CTX if n.startswith("Spring_brake_shoe") and n.endswith("RL")]
    cy = [n for n in MINE if n.endswith("_RL") and ("wheel_cylinder" in n or "adjuster" in n) and n != "Brake_wheel_cylinder_RL"]
    cal = dict(show=["Brake_disc_FL", "Brake_pad_inner_FL", "Brake_pad_outer_FL", "Bracket_caliper_FL"], cut=["Cylinder_caliper_FL", "Caliper_FL", "Piston_caliper_FL", "Seal_piston_caliper_FL", "Boot_piston_caliper_FL"], plane=(CAL @ V(0.0865, 0, 0.65), E_T), eye=CAL @ V(0.10, -0.42, 0.52), target=CAL @ V(0.080, 0, 0.680), lens=80, up=E_R, fill=False)
    reg = dict(show=["Piston_regulator", "Valve_regulator", "Spring_valve_regulator", "Spring_lever_regulator", "Rod_lever_regulator", "Shackle_regulator", "Fork_lever_regulator"], cut=["Regulator_pressure_rear_brake"], plane=(REG, V(0, -1, 0)), eye=(-1.80, 0.18, 0.46), target=(-1.835, 0.555, 0.36), lens=75)
    st = ["Rack_bar_steering", "Carrier_rods", "Pinion_shaft_steering", "Tie_rod_FL", "Tie_rod_FR", "Rod_end_FL", "Rod_end_FR", "Boot_rack_L", "Boot_rack_R", "Boot_seal_rack", "Rack_steering", "Pinion_steering", "Universal_joint_steering_lower", "Intermediate_shaft_steering", "Universal_joint_steering_upper",
          "Yoke_steering_upper", "Cross_steering", "Shaft_steering_column", "Steering_wheel", "Tyre_FL", "Tyre_FR", "Wheel_rim_FL", "Wheel_rim_FR", "Steering_arm_FL", "Steering_arm_FR", "Damper_front_FL", "Damper_front_FR"]
    whole = dict(show=st, eye=(1.9, 0.9, 1.9), target=(-0.25, 0, 0.52), lens=48)
    pin = dict(show=["Rack_bar_steering", "Pinion_shaft_steering", "Carrier_rods", "Universal_joint_steering_lower"], cut=["Rack_steering", "Pinion_steering", "Stop_rack_steering", "Bush_rack_steering"], plane=(V(-0.240, 0.33, 0.480), PN.cross(Y) * -1), eye=V(-0.24, 0.20, 0.48) + PN.cross(Y) * -0.42 + PN * 0.12, target=(-0.235, 0.325, 0.490), lens=62)
    pin["eye"], pin["up"] = V(-0.235, 0.24, 0.49) + (Y.cross(PN)) * 0.42, PN
    pin["plane"] = (V(-0.240, 0.33, 0.480), Y.cross(PN))
    joint_ = dict(show=["Universal_joint_steering_upper", "Yoke_steering_upper", "Cross_steering", "Shaft_steering_column", "Intermediate_shaft_steering"], eye=(-0.42, 0.02, 0.86), target=(-0.52, 0.325, 0.645), lens=75)
    fr = dict(show=["Tyre_FL", "Wheel_rim_FL", "Lower_arm_FL", "Steering_knuckle_FL", "Piston_rod_front_FL", "Bump_stop_front_FL", "Spring_front_FL", "Cup_spring_front_FL", "Upper_mount_FL", "Trailing_strut_FL", "Anti_roll_bar", "Link_rod_anti_roll_bar_FL", "Tie_rod_FL", "Rod_end_FL", "Ball_joint_FL"],
              cut=["Damper_front_FL", "Boot_strut_FL"], plane=(sp(0.3), V(1, 0, 0)), eye=(1.55, 0.05, 0.62), target=(-0.01, 0.50, 0.50), lens=58)
    re = dict(show=["Arm_rear_L", "Rear_beam", "Tyre_RL", "Piston_rod_rear_L", "Spring_rear_L", "Cup_spring_rear_L", "Upper_mount_rear_L", "Flange_arm_L", "Bracket_damper_L"], cut=["Damper_rear_L", "Boot_damper_rear_L"], plane=(dp(0.3), V(0, -1, 0)), eye=(-1.75, -1.05, 0.62), target=(-2.33, 0.53, 0.45), lens=66)
    val = dict(show=["Valve_oil_pressure", "Spring_oil_pressure"], cut=["Housing_valve_oil", "Oil_pump"], plane=(OV, V(0, -1, 0)), eye=(0.24, -0.75, 0.36), target=(0.19, -0.37, 0.325), lens=80)
    d_ = (ENR @ -X).normalized()
    fc = ENG @ (OF + V(-0.037, 0, 0))
    fil = dict(show=["Oil_filter_bypass", "Spring_oil_filter_bypass"], cut=["Oil_filter", "Oil_filter_element"], plane=(fc, V(0, -1, 0)), eye=fc + V(0.10, -0.36, 0.10), target=fc, lens=78)
    fu = dict(show=["Rotor_fuel_pump", "Float_fuel_level"], cut=["Fuel_pump", "Fuel_tank"], plane=(V(-1.860, 0, 0), V(1, 0, 0)), eye=(-0.80, -0.25, 0.50), target=(-1.86, -0.37, 0.325), lens=92, fill=False)
    ss = dict(show=["Armature_starter", "Shaft_starter", "Planet_starter_1", "Planet_starter_2", "Planet_starter_3", "Drive_starter", "Fork_starter", "Plunger_starter", "Spring_plunger_starter", "Contact_starter", "Flywheel"], cut=["Starter"], plane=(sy(0.2), Y.cross(SU)), eye=sy(0.19) + Y.cross(SU) * 0.62 + SU * 0.12, target=sy(0.168, 0.020), lens=78, up=SU, fill=False)
    ac = ENG @ V(AX, AY - 0.030, AZ)
    al = dict(show=["Rotor_alternator", "Pulley_alternator"], cut=["Alternator", "Regulator_brushes_alternator"], plane=(ac, V(1, 0, 0)), eye=ac + V(0.55, -0.30, 0.22), target=ac, lens=78, fill=False)
    wi = dict(show=["Wiper_linkage", "Crank_wiper", "Rod_wiper_L", "Rod_wiper_R", "Spindle_wiper_L", "Spindle_wiper_R", "Wiper_front_L", "Wiper_front_R", "Wheel_wiper", "Glass_windscreen"], eye=(0.75, 0.10, 2.0), target=(-0.48, 0.05, 1.03), lens=50)
    wm = dict(show=["Crank_wiper", "Rod_wiper_L", "Rod_wiper_R", "Wheel_wiper", "Armature_wiper", "Spindle_wiper_L", "Spindle_wiper_R"], cut=["Wiper_linkage"], plane=(V(0, 0, 0.9175), V(0, 0, 1)), eye=(-0.25, 0.28, 1.55), target=(-0.43, 0.25, 0.94), lens=62)
    he = dict(show=["Rotor_blower", "Motor_blower", "Heater_core", "Pipes_heater_core", "Flap_heater", "Filter_cabin", "Micromotor_heater", "Heater_hoses_bulkhead"], cut=["Heater_housing"], plane=(V(-0.200, 0, 0), V(1, 0, 0)), eye=(0.62, -0.10, 1.10), target=(-0.30, -0.24, 0.735), lens=68, fill=False)
    ho = dict(show=["Diaphragm_horn"], cut=["Horn"], plane=(HORN, V(0, -1, 0)), eye=HORN + V(0.12, -0.32, 0.08), target=HORN, lens=80, fill=False)
    wp_ = V(WPX, WPY, 0.762)
    wa_ = dict(show=["Rotor_washer_pump"], cut=["Washer_pump", "Washer_tank"], plane=(wp_, V(0, -1, 0)), eye=wp_ + V(0.08, -0.50, 0.10), target=wp_, lens=75, fill=False)
    P = {"brakes": [(boo, {}), (boo, dict(brake=1.0)), (cal, dict(brake=1.0)), (cal, dict(brake=1.0, wear_in=0.007, wear_out=0.007)),
                    (dict(show=drum, eye=(-2.40, 1.60, 0.36), target=(RX, 0.69, R), lens=105), dict(hand=1.0)),
                    (dict(show=cy, cut=["Brake_wheel_cylinder_RL"], plane=(wc, V(0, 0, 1)), eye=wc + V(0.03, 0.10, 0.26), target=wc, lens=88, up=Y), dict(brake=1.0, wear_shoe=0.002)), (reg, {}), (reg, dict(reg=1.0, RL=0.02))],
         "steering": [(whole, dict(steer=-720.0)), (whole, {}), (whole, dict(steer=720.0)), (pin, {}), (pin, dict(steer=200.0)), (joint_, dict(steer=60.0))],
         "suspension": [(fr, dict(FL=-0.07, FR=-0.07)), (fr, {}), (fr, dict(FL=0.03, FR=0.03)), (re, dict(RL=-0.06, RR=-0.06)), (re, {}), (re, dict(RL=0.02, RR=0.02))],
         "fluids": [(val, {}), (val, dict(oil=1.0)), (fil, dict(filter=1.0)), (fu, dict(fuel=0.05)), (fu, dict(fuel=0.5)), (fu, dict(fuel=1.0))],
         "electrics": [(ss, {}), (ss, dict(start=1.0, turn=0.0444)), (al, {}), (wi, {}), (wi, dict(wipe=0.5)), (wm, dict(wipe=0.25)), (he, {}), (he, dict(flap=1.0)), (ho, {}), (wa_, {})]}
    for g, frames in P.items():
        if ONLY and g not in ONLY:
            continue
        ims = []
        for i, (kw, st_) in enumerate(frames):
            p = os.path.join(bpy.app.tempdir, f"m_{g}_{i}.png")
            kw = dict(kw)
            shot(p, st_, kw.pop("show"), kw.pop("eye"), kw.pop("target"), **kw)
            im = bpy.data.images.load(p)
            ims.append(np.array(im.pixels[:], "f4").reshape(im.size[1], im.size[0], 4))
        nc = {6: 3, 8: 4, 10: 5}[len(ims)]
        a = np.concatenate([np.concatenate(ims[r * nc:(r + 1) * nc], 1) for r in reversed(range(len(ims) // nc))], 0)
        im = bpy.data.images.new("strip", a.shape[1], a.shape[0])
        im.pixels = a.ravel().tolist()
        im.filepath_raw, im.file_format = os.path.join(OUT or os.path.join(k.ROOT, "renders"), f"Mechanisms_L3_{g}.png"), "PNG"
        im.save()
        print("PICTURE", im.filepath_raw)
    S.update(REST)


if "renders" in WHAT:
    pictures()
    for o in bpy.data.objects:
        o.hide_render = False
if "save" in WHAT and not ONLY:
    k.save("Mechanisms_L3.blend")
    print("SAVED %.2f MB" % (os.path.getsize(os.path.join(k.ROOT, "parts", "Mechanisms_L3.blend")) / 1e6))

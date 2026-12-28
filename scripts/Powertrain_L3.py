"""Level 3: powertrain of the real car, a VAZ-21122 with the 8-valve engine VAZ-2111 (1.5 l, MPI, Euro 3).

Starts from Powertrain_L2.blend, throws out what belongs to the 16V engine 2112 and what Bay_L3.py builds,
and models the 8V engine from the photos of the real car. Everything that is visible from above was measured in
the photos (scripts/photo_cameras.py): the engine leans forward by 7.5 degrees about the crankshaft and sits 47 mm
further to the car's right than bay_layout.py says. Parts of the engine are therefore built upright round the crank axis
and moved by FRAME = ENG when they are done; parts between engine and body are built in car coordinates. Tank, fuel
lines under the floor and the exhaust behind the catalytic converter are carried over from L2.

Run:  blender -b --factory-startup --python scripts/Powertrain_L3.py [-- check] [-- views]
      check = print collisions with the chassis, body and bay; views = write the preview renders
Out:  parts/Powertrain_L3.blend, renders/Powertrain_L3*.png

Layout of the 2111: spark plugs on the FRONT face of the head; intake and exhaust both at the REAR (plenum on
top, exhaust manifold under it); timing belt on the car's right (-Y), thermostat, clutch and gearbox on the left.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import bay_layout as L  # noqa: E402
import common as c  # noqa: E402
import kit as k  # noqa: E402

M, PHOTO = k.M, k.PHOTO
SYSTEMS = ["Engine", "Cooling", "Fuel_Intake", "Ignition_Electrics", "Clutch_Gearbox", "Exhaust"]
VB = "https://www.vazbook.ru/en/10/2110/"
VB_CTRL = VB + "power/manage/sistema-upravleniya-dvigatelem-ustroystvo-i-shema"
VB_PHASE = VB + "power/manage/datchik-polozheniya-raspredvala-dprv-snyatie-proverka-zamena"
VB_ENGINE = "https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya"
VB_2111 = VB + "main/tech/dvigatel-2111"
ZR_BLOCK = "https://www.zr.ru/content/articles/11112-vybiraj/"
EST = "estimate from the usual layout of the 8-valve VAZ engine and the gaps left by the neighbouring parts, not on a photo"
PH_EST = PHOTO + "; hidden faces estimated"

k.add_material("grime", (0.035, 0.030, 0.026, 1), 0.3, 0.38)           # oily black head
k.add_material("cover_steel", (0.20, 0.185, 0.165, 1), 0.65, 0.42)     # dirty pressed-steel cam cover
k.add_material("cover_clean", (0.30, 0.285, 0.265, 1), 0.6, 0.45)        # wiped raised centre of the cover
k.add_material("alu_plenum", (0.60, 0.59, 0.58, 1), 0.70, 0.38)
k.add_material("loom", (0.03, 0.03, 0.033, 1), 0.0, 0.6)
k.add_material("label_lime", (0.55, 0.70, 0.12, 1), 0.0, 0.7)
k.add_material("lock_red", (0.55, 0.03, 0.03, 1), 0.0, 0.5)
k.add_material("boot_grey", (0.12, 0.12, 0.13, 1), 0.0, 0.6)
k.add_material("belt", (0.015, 0.015, 0.016, 1), 0.0, 0.7)
k.add_material("friction", (0.10, 0.075, 0.05, 1), 0.0, 0.9)
k.add_material("sleeve_brown", (0.10, 0.04, 0.025, 1), 0.0, 0.6)

k.add_material("oil_black", (0.012, 0.011, 0.010, 1), 0.2, 0.30)         # wet oil on the front of the head
k.add_material("oil_soot", (0.022, 0.020, 0.018, 1), 0.25, 0.42)
k.add_material("brass_old", (0.17, 0.13, 0.085, 1), 0.5, 0.55)
k.add_material("cover_edge", (0.075, 0.066, 0.054, 1), 0.4, 0.45)            # rubbed edge of the cover flange
k.add_material("plastic_dusty", (0.045, 0.042, 0.043, 1), 0.0, 0.62)
k.add_material("alu_dust", (0.34, 0.325, 0.31, 1), 0.25, 0.75)
k.add_material("bracket_grey", (0.25, 0.245, 0.24, 1), 0.5, 0.55)
k.add_material("sleeve_grey", (0.042, 0.042, 0.045, 1), 0.0, 0.6)
k.add_material("braid", (0.040, 0.038, 0.038, 1), 0.0, 0.8)
k.add_material("label_old", (0.66, 0.64, 0.60, 1), 0.0, 0.7)
k.add_material("label_yellow_old", (0.36, 0.27, 0.12, 1), 0.3, 0.6)
k.add_material("iron_brown", (0.095, 0.054, 0.038, 1), 0.15, 0.9)
k.add_material("rust_part", (0.125, 0.078, 0.056, 1), 0.15, 0.85)
k.add_material("rust_pipe", (0.15, 0.080, 0.045, 1), 0.25, 0.8)
k.add_material("alu_old", (0.25, 0.235, 0.21, 1), 0.45, 0.6)
k.add_material("rubber_old", (0.018, 0.018, 0.018, 1), 0.0, 0.7)
k.add_material("plastic_old", (0.022, 0.022, 0.024, 1), 0.0, 0.5)
k.add_material("lead_grey", (0.15, 0.17, 0.25, 1), 0.0, 0.5)
k.add_material("braid_dusty", (0.13, 0.12, 0.112, 1), 0.0, 0.85)
k.add_material("module_dust", (0.24, 0.215, 0.20, 1), 0.0, 0.75)
k.add_material("plug_yellowed", (0.42, 0.33, 0.20, 1), 0.0, 0.6)
k.add_material("cap_grey", (0.17, 0.17, 0.16, 1), 0.15, 0.55)
k.add_material("alu_rail", (0.52, 0.50, 0.47, 1), 0.55, 0.42)
k.add_material("white_old", (0.38, 0.345, 0.295, 1), 0.0, 0.55)
DUST = (0.20, 0.175, 0.150, 1)

# grime, rust and dust: (material, second colour, noise scale, share of the second colour 0..1, dust lying on top 0..1)
DIRT = (("iron_brown", (0.045, 0.035, 0.030, 1), 38, 0.45, 0.5), ("rust_part", (0.060, 0.045, 0.038, 1), 60, 0.45, 0.6), ("rust_pipe", (0.055, 0.045, 0.040, 1), 25, 0.5, 0.2),
        ("grime", (0.085, 0.075, 0.065, 1), 45, 0.30, 0.15), ("cover_steel", (0.085, 0.072, 0.058, 1), 17, 0.50, 0.0), ("cover_clean", (0.165, 0.150, 0.130, 1), 15, 0.46, 0.0), ("braid_dusty", (0.20, 0.185, 0.17, 1), 260, 0.5, 0.2), ("module_dust", (0.34, 0.305, 0.285, 1), 40, 0.5, 0.45), ("cap_grey", (0.27, 0.27, 0.25, 1), 60, 0.45, 0.2), ("alu_rail", (0.45, 0.43, 0.40, 1), 40, 0.35, 0.1), ("white_old", (0.25, 0.21, 0.17, 1), 60, 0.4, 0.0), ("cover_edge", (0.020, 0.018, 0.015, 1), 60, 0.50, 0.0),
        ("alu_plenum", (0.46, 0.45, 0.435, 1), 60, 0.38, 0.12), ("alu_old", (0.155, 0.143, 0.125, 1), 30, 0.45, 0.5), ("alu_dust", (0.20, 0.175, 0.150, 1), 26, 0.42, 0.6),
        ("rubber_old", (0.034, 0.031, 0.029, 1), 40, 0.45, 0.35), ("plastic_old", (0.050, 0.047, 0.043, 1), 30, 0.4, 0.4), ("plastic_dusty", (0.075, 0.068, 0.064, 1), 28, 0.45, 0.5),
        ("oil_soot", (0.060, 0.050, 0.042, 1), 55, 0.40, 0.08), ("brass_old", (0.30, 0.25, 0.18, 1), 90, 0.4, 0.1), ("oil_black", (0.055, 0.048, 0.040, 1), 90, 0.36, 0.05), ("bracket_grey", (0.33, 0.32, 0.30, 1), 40, 0.45, 0.2), ("sleeve_grey", (0.075, 0.071, 0.069, 1), 60, 0.45, 0.2),
        ("loom", (0.055, 0.052, 0.048, 1), 50, 0.4, 0.4), ("lead_grey", (0.10, 0.11, 0.15, 1), 50, 0.35, 0.3), ("boot_grey", (0.17, 0.165, 0.165, 1), 50, 0.45, 0.4), ("braid", (0.075, 0.071, 0.068, 1), 900, 0.5, 0.1),
        ("label_old", (0.42, 0.38, 0.32, 1), 60, 0.35, 0.0))


def dirty():
    """Second colour mixed into the DIRT materials by a noise texture (object coordinates), dust on faces that look up."""
    for name, rgba2, scale, share, dust in DIRT:
        mat = getattr(M, name)
        nt = mat.node_tree
        if any(n.type == "TEX_NOISE" for n in nt.nodes):
            continue
        bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        co, no, ra = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeTexNoise", "ShaderNodeValToRGB"))
        no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, 5.0
        el = ra.color_ramp.elements
        el[0].position, el[0].color = max(0.05, share - 0.10), rgba2
        el[1].position, el[1].color = share + 0.10, tuple(bsdf.inputs["Base Color"].default_value)
        nt.links.new(co.outputs["Object"], no.inputs["Vector"])
        nt.links.new(no.outputs[0], ra.inputs["Fac"])
        out = ra.outputs["Color"]
        if dust:
            ge, sx, n2, mu, mr, mx = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeTexNoise", "ShaderNodeMath", "ShaderNodeMapRange", "ShaderNodeMixRGB"))
            n2.inputs["Scale"].default_value, n2.inputs["Detail"].default_value = 11.0, 6.0
            nt.links.new(co.outputs["Object"], n2.inputs["Vector"])
            nt.links.new(ge.outputs["Normal"], sx.inputs[0])
            mu.operation = "MULTIPLY"
            nt.links.new(sx.outputs[2], mu.inputs[0])
            nt.links.new(n2.outputs[0], mu.inputs[1])
            mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[4].default_value = 0.20, 0.70, dust
            nt.links.new(mu.outputs[0], mr.inputs[0])
            nt.links.new(mr.outputs[0], mx.inputs[0])
            nt.links.new(out, mx.inputs[1])
            mx.inputs[2].default_value = DUST
            out = mx.outputs[0]
        nt.links.new(out, bsdf.inputs["Base Color"])


c.reset_scene()
dirty()
k.load("Powertrain_L2.blend", SYSTEMS)
OLD = {o.name: (o.get("note", ""), o.get("faults", "")) for o in bpy.data.objects}

CX, CZ = L.CRANK[0], L.CRANK[2]
DECK = L.BLOCK_TOP_Z
BL_R, BL_L = -0.306, 0.0965              # block ends (right = timing side), in the upright frame of the engine
CAMX, CAMZ = 0.2005, 0.750               # measured: cap nuts of the cover; agrees with the length of the 111-tooth belt
HTOP = 0.7625                            # joint head / cam cover
PLUG_Y = (-0.2443, -0.1553, -0.0663, 0.0227)
BOLT_Y = (-0.294, -0.207, -0.110, -0.016, 0.076)
EX_Y = (-0.266, -0.133, -0.088, 0.045)   # valves 1, 4, 5, 8 are exhaust, 2, 3, 6, 7 intake (counted from the belt)
IN_Y = (-0.222, -0.177, -0.044, 0.001)

TILT, SHIFT_Y, GB_Y = math.radians(7.5), -0.0475, -0.030      # lean of the engine, shift to the right; gearbox shift
ENG = Matrix.Translation((CX, SHIFT_Y, CZ)) @ Matrix.Rotation(TILT, 4, "Y") @ Matrix.Translation((-CX, 0, -CZ))
THF = ENG @ Matrix.Translation((0, 0.0165, 0))                # thermostat side: the block is longer than bay_layout
GBF = Matrix.Translation((0, GB_Y, 0))
FRAME = ENG                                                   # frame of the parts being built; None = car coordinates


def E(*p):
    """Upright engine coordinates -> car coordinates."""
    return ENG @ Vector(p)


def Ei(*p):
    """Car coordinates -> upright engine coordinates."""
    return ENG.inverted() @ Vector(p)


class FramedPart(k.Part):
    def done(self):
        if FRAME is not None and not getattr(self, "world", False):
            self.transform(FRAME)
        return super().done()


# --- helpers ------------------------------------------------------------------------------------
def part(name, system, source=PH_EST, note=None, faults=None):
    old = OLD.get(name, ("", ""))
    return FramedPart(name, system, 3, source, note if note is not None else old[0], faults if faults is not None else old[1])


def ext_y(P, xz, y0, y1, mat, bevel=0.0, holes=()):
    """Extrude an outline given as (x, z) along Y."""
    P.extrude([(z, x) for x, z in xz], (0, y0, 0), (0, 1, 0), y1 - y0, mat, bevel=bevel,
              holes=[[(z, x) for x, z in h] for h in holes])


def ext_x(P, yz, x0, x1, mat, bevel=0.0, holes=()):
    P.extrude([(z, -y) for y, z in yz], (x0, 0, 0), (1, 0, 0), x1 - x0, mat, bevel=bevel,
              holes=[[(z, -y) for y, z in h] for h in holes])


def ext_z(P, xy, z0, z1, mat, bevel=0.0, holes=()):
    P.extrude(list(xy), (0, 0, z0), (0, 0, 1), z1 - z0, mat, bevel=bevel, holes=holes)


def rrect(cx, cy, w, h, r, n=5):
    return k.round_poly([(cx - w / 2, cy - h / 2), (cx + w / 2, cy - h / 2), (cx + w / 2, cy + h / 2), (cx - w / 2, cy + h / 2)], r, n)


def circle(cx, cy, r, n=32):
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def hull(circles, grow=0.0, n=40):
    """Convex outline round circles [(x, z, r)]."""
    pts = sorted({(round(p[0], 6), round(p[1], 6)) for x, z, r in circles for p in circle(x, z, max(r + grow, 1e-3), n)})

    def half(ps):
        out = []
        for p in ps:
            while len(out) > 1 and ((out[-1][0] - out[-2][0]) * (p[1] - out[-2][1])
                                    - (out[-1][1] - out[-2][1]) * (p[0] - out[-2][0])) <= 0:
                out.pop()
            out.append(p)
        return out[:-1]
    return half(pts) + half(pts[::-1])


def ray(poly, cen, n):
    """Resample a closed convex outline to n points at even angles round cen."""
    out, m = [], len(poly)
    for i in range(n):
        d = (math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n))
        best = None
        for j in range(m):
            ax, ay = poly[j][0] - cen[0], poly[j][1] - cen[1]
            ex, ey = poly[(j + 1) % m][0] - poly[j][0], poly[(j + 1) % m][1] - poly[j][1]
            den = d[0] * ey - d[1] * ex
            if abs(den) < 1e-12:
                continue
            t, s = (ax * ey - ay * ex) / den, (ax * d[1] - ay * d[0]) / den
            if t > 0 and -1e-6 <= s <= 1 + 1e-6 and (best is None or t > best):
                best = t
        out.append((cen[0] + d[0] * best, cen[1] + d[1] * best))
    return out


def hloft(P, secs, cen, mat, n=72, cap=True, sharp=30):
    """Casting along Y: secs = [(y, circles, grow)] -> convex sections."""
    P.loft([[(x, y, z) for x, z in ray(hull(ci, g), cen, n)] for y, ci, g in secs], mat, cap, sharp)


def obox(P, cen, axis, up, size, mat, r=0.003, bevel=0.0):
    """Rounded box centred at cen; size = (along axis, along up, across)."""
    a = Vector(axis).normalized()
    P.extrude(rrect(0, 0, size[1], size[2], r, 3), Vector(cen) - a * size[0] / 2, a, size[0], mat, up=up, bevel=bevel)


def connector(P, pos, axis, up=(0, 0, 1), size=(0.026, 0.018, 0.022), wires=True, tail=0.03):
    """Plastic plug seated at pos, cable leaving along axis."""
    a, u = Vector(axis).normalized(), Vector(up)
    pos = Vector(pos)
    obox(P, pos + a * size[0] / 2, a, up, size, M.plastic_black, 0.003, 0.0012)
    obox(P, pos + a * size[0] * 0.18, a, up, (size[0] * 0.25, size[1] + 0.004, size[2] + 0.004), M.plastic_black, 0.003)
    P.box(pos + a * size[0] * 0.5 + (u - a * u.dot(a)).normalized() * (size[1] / 2 + 0.001), (0.006, 0.006, 0.003), M.plastic_grey)
    if wires:
        e = pos + a * size[0]
        P.corrugated([e, e + a * tail * 0.5, e + a * tail], 0.0042, M.loom, 0.003, 0.0007, 10)


def hose(P, pts, r, mat=None, clamps=(0.02, 0.98), screw=(0, 0, 1), n=8, seg=16, clamp_mat="steel"):
    """Rubber hose with worm clamps near its ends."""
    P.tube(pts, r, mat or M.rubber_old, n, seg)
    path = k.spline(pts, 12)
    for t in clamps:
        i = min(max(int(t * (len(path) - 1)), 1), len(path) - 2)
        P.clamp(path[i], path[i + 1] - path[i - 1], r, clamp_mat, screw_dir=screw)


def tie(P, cen, axis, r, tail=(0, 0, 1), length=0.05):
    """Aged releasable cable tie round something of radius r, loose tail sticking out."""
    a, ce, u = Vector(axis).normalized(), Vector(cen), Vector(tail).normalized()
    P.lathe(ce - a * 0.003, a, [(r, 0), (r + 0.0014, 0), (r + 0.0014, 0.006), (r, 0.006)], M.strap, 24, True)
    s = ce + (u - a * u.dot(a)).normalized() * r
    obox(P, s, u, a, (0.007, 0.009, 0.007), M.strap, 0.001)
    P.tube([s, s + u * length * 0.5 + a * 0.004, s + u * length + a * 0.012], 0.0018, M.strap, 5, 6)


def toothed(cx, cz, r, teeth, h, gap=0, n=4):
    """Outline of a toothed wheel; gap = number of missing teeth."""
    out = []
    for i in range(teeth):
        for f, rr in ((0.0, r), (0.12, r + h), (0.45, r + h), (0.57, r)):
            a = 2 * math.pi * (i + f) / teeth
            rr = r if i >= teeth - gap else rr
            out.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    return out


def rename_drop(*names):
    k.remove(*[n for n in names if bpy.data.objects.get(n)])


# --- parts of the bay agent and of the 16V engine go away ----------------------------------------
rename_drop("Battery", "Air_filter_housing", "Intake_inlet", "Sensor_flow_air", "Intake_piping", "Expansion_tank",
            "Radiator", "Fan", "Fan_cover", "Main_harness", "Dipstick_oil_grip",
            *[f"Spark_plug_well_{i}" for i in range(1, 5)])

# =============================================================================
# ENGINE
# =============================================================================
S = "Engine"
P = part("Cylinder_block", S, f"deck height 194.8 mm: {ZR_BLOCK}; bore 82, pitch 89 mm ({VB_2111}); front face from {PHOTO}; "
         "wall outline estimated",
         "cast-iron block of the 2111 (1.5 l, bore 82, stroke 71 mm); front face rusty as on the car, with freeze plugs, "
         "ribs, the breather flange and the module bracket")
prof = [(0.112, 0.312), (0.302, 0.312), (0.302, 0.405), (0.288, 0.425), (0.286, DECK), (0.116, DECK), (0.114, 0.43), (0.100, 0.405), (0.100, 0.312)]
ext_y(P, k.round_poly(prof, 0.006, 3), BL_R, BL_L, M.iron_brown)
for y in (BL_R + 0.004, BL_L - 0.004):            # end flanges
    ext_y(P, k.round_poly([(0.092, 0.308), (0.310, 0.308), (0.310, 0.42), (0.296, 0.45), (0.294, DECK - 0.001), (0.108, DECK - 0.001),
                           (0.106, 0.45), (0.092, 0.42)], 0.01, 4), y - 0.004, y + 0.004, M.iron_brown)
ext_y(P, k.round_poly([(0.284, 0.482), (0.296, 0.492), (0.296, 0.560), (0.284, 0.572)], 0.006, 3), -0.285, 0.078, M.iron_brown)
for y in (-0.244, -0.155, 0.023):                 # freeze plugs of the water jacket
    P.lathe((0.296, y, 0.528), (1, 0, 0), [(0, -0.004), (0.015, -0.004), (0.017, 0.0015), (0.019, 0.0015), (0.020, 0)], M.rust_part, 28)
for y in (-0.297, -0.200, -0.111, -0.022, 0.085):  # main-bearing bulkhead ribs
    for x, sx in ((0.302, 1), (0.100, -1)):
        P.box((x - sx * 0.004, y, 0.375), (0.012, 0.009, 0.115), M.iron_brown, 0.002)
P.box((0.303, -0.16, 0.452), (0.032, 0.21, 0.010), M.iron_brown, 0.003)
P.text("2111", (0.2965, -0.21, 0.548), (1, 0, 0), (0, 0, 1), 0.013, M.iron_brown, 0.0012)
P.lathe((0.112, -0.06, 0.43), (-1, 0, 0), [(0, 0.008), (0.036, 0.008), (0.040, 0), (0.044, -0.01)], M.iron_brown)
P.done()

P = part("Gasket_head", S, EST, "head gasket between block and head", OLD["Cylinder_head"][1].split("(the 2112")[0])
ext_z(P, rrect(0.201, -0.105, 0.186, 0.400, 0.012), DECK, DECK + 0.0016, M.steel_dark,
      holes=[circle(0.2, y, 0.0415) for y in PLUG_Y])
P.faults = "Blown head gasket: white smoke, coolant loss, oil and water mixed, overheating."
P.done()

HB = DECK + 0.0016
PAL = Vector((0.52, 0, 0.854)).normalized()     # axis of the plugs in the head
P = part("Cylinder_head", S, PH_EST + f"; valve order 1, 4, 5, 8 exhaust from general knowledge of the engine",
         "aluminium 8-valve head (SOHC, one camshaft); spark plugs on the front face, intake and exhaust ports both on the rear "
         "face; ten M12 head bolts, the front row is visible from above as black oily hexagon-socket heads",
         "Blown head gasket (white smoke, coolant loss, overheating). Oil leaking past the cam cover gasket covers the front face "
         "and the plug boots (seen on the photo). The 1.5 l 8V is commonly said not to bend its valves when the timing belt "
         "snaps, unlike the 16V; the engine still dies at once and will not restart.")
prof = [(0.106, HB), (0.294, HB), (0.294, 0.600), (0.303, 0.606), (0.303, 0.620), (0.276, 0.636), (0.262, 0.668), (0.262, 0.697),
        (0.2745, 0.700), (0.2745, 0.7105), (0.262, 0.7125), (0.2595, HTOP), (0.142, HTOP), (0.138, 0.720), (0.106, 0.712)]
ext_y(P, k.round_poly(prof, 0.004, 3), BL_R - 0.004, BL_L + 0.002, M.oil_soot)
for i, y in enumerate(BOLT_Y):                    # columns of the front head bolts, cap-screw heads sunk in a collar
    rusty = i < 2
    m, mb = (M.alu_old, M.rust_part) if rusty else (M.oil_soot, M.oil_black)
    ext_z(P, k.round_poly([(0.258, y - 0.0165), (0.281, y - 0.0165), (0.2965, y - 0.009), (0.2965, y + 0.009), (0.281, y + 0.0165), (0.258, y + 0.0165)], 0.006, 4), 0.600, 0.7085, m, 0.0015)
    P.lathe((0.279, y, 0.7085), (0, 0, 1), [(0.0165, 0), (0.0165, 0.0020), (0.0140, 0.0024), (0.0, 0.0024)], mb, 28)
    P.lathe((0.279, y, 0.7105), (0, 0, 1), [(0.0100, 0), (0.0100, 0.0125), (0.0090, 0.0140), (0.0055, 0.0140), (0.0055, 0.004), (0, 0.004)], mb, 24)
    P.cyl((0.120, y, 0.708), (0.120, y, 0.726), 0.0105, M.steel_dark, seg=6)
for y in PLUG_Y:                                  # deep pockets: cast ring round the plug seat and side webs
    P.lathe((0.268, y, 0.632), PAL, [(0.0125, 0.001), (0.0125, 0.012), (0.0185, 0.012), (0.023, -0.004)], M.alu_old if y < -0.2 else M.oil_soot, 28)
    for sy in (-1, 1):
        P.loft([[Vector((x, y + sy * (0.0285 + o), z)) for x, z in ((0.262, 0.640), (0.300, 0.622), (0.292, 0.664), (0.274, 0.704), (0.262, 0.704))] for o in (-0.0022, 0.0022)], M.alu_old if y < -0.2 else M.oil_soot, True, 30)
for i in range(4):                                # lugs and clips along the oily ledge under the cover flange
    y = (BOLT_Y[i] + BOLT_Y[i + 1]) / 2
    P.box((0.268, y + 0.012, 0.735), (0.012, 0.016, 0.030), M.oil_soot, 0.003)
P.box((0.2700, 0.056, 0.7520), (0.016, 0.018, 0.012), M.oil_soot, 0.002)
for y, z in [(y, 0.612) for y in EX_Y] + [(y, 0.672) for y in IN_Y]:
    P.cyl((0.107, y, z), (0.101, y, z), 0.022, M.alu_old, seg=28)
P.box((0.25, BL_R - 0.001, 0.61), (0.05, 0.008, 0.03), M.alu_old, 0.004)
P.done()

P = part("Head_end_cover", S, note="cast aluminium cover on the left end of the head behind the cam cover (on carburettor engines the "
         "distributor drive sits here); two bolts facing the airbox", faults="Leaking gasket or O-ring: oil runs down over the clutch housing.")
hloft(P, [(0.0985, [(CAMX, 0.748, 0.036), (CAMX, 0.716, 0.034)], 0), (0.1060, [(CAMX, 0.748, 0.036), (CAMX, 0.716, 0.034)], 0), (0.1062, [(CAMX, 0.748, 0.031), (CAMX, 0.716, 0.030)], 0),
          (0.118, [(CAMX, 0.746, 0.029), (CAMX, 0.718, 0.028)], 0), (0.1182, [(CAMX - 0.008, 0.746, 0.018), (CAMX, 0.722, 0.018)], 0), (0.134, [(CAMX - 0.008, 0.746, 0.016), (CAMX, 0.722, 0.016)], 0)],
      (CAMX, 0.732), M.alu_cast)
ext_y(P, rrect(CAMX, 0.7575, 0.086, 0.060, 0.022), 0.1000, 0.1035, M.label_yellow_old, 0.0005)      # brass-coloured gasket edge
for x, z in ((CAMX - 0.026, 0.762), (CAMX + 0.022, 0.700)):
    P.cyl((x, 0.105, z), (x, 0.124, z), 0.0105, M.alu_cast)
    P.bolt((x, 0.124, z), (0, 1, 0), 0.007, stud=0.004)
P.done()

# --- cam cover
P = part("Cam_cover", S, note="pressed-steel cam cover of the 8V engine with a raised centre, held by two cap nuts on rubber washers; "
         "oil filler at the car's left end, two breather necks: thick one at the front (to the breather on the block), "
         "elbow at the rear (to the ribbed intake hose)",
         faults="Leaking cover gasket: oil runs over the front face of the head onto the plug boots and HT leads (the head of this "
         "car is black with oil) = sparks jumping, jerking and stalling, worse in damp. Do not overtighten the two nuts, the sheet bends.")
x0, x1, z0 = 0.1415, 0.2605, HTOP
yr, yl = -0.3145, 0.1035                          # from behind the timing cover to the end cover
zl, zh = 0.7955, 0.8095                           # low ends, raised centre


def cover_sec(y, inset, top, wide=0.0):
    a, b = x0 + inset - wide, x1 - inset + wide
    pts = [(a, z0), (a + 0.002, z0 + (top - z0) * 0.62), (a + 0.013, top - 0.003), (a + 0.030, top), (b - 0.030, top - 0.001),
           (b - 0.013, top - 0.004), (b - 0.002, z0 + (top - z0) * 0.62), (b, z0)]
    pts = k.round_poly(pts, 0.009, 3)
    return [(px, y, max(pz, z0)) for px, pz in pts]


def dome_sec(y, inset, top):
    """Raised centre: flat top falling to the front, sharp shoulders."""
    a, b = x0 + inset, x1 - inset
    pts = [(a, z0), (a, top - 0.012), (a + 0.007, top - 0.001), (a + 0.020, top + 0.0005), (b - 0.034, top - 0.0015), (b - 0.012, top - 0.0155), (b, top - 0.027), (b, z0)]
    return [(px, y, max(pz, z0)) for px, pz in k.round_poly(pts, 0.006, 3)]


P.loft([cover_sec(yr, 0.012, zl - 0.018), cover_sec(yr + 0.003, 0.006, zl - 0.006), cover_sec(yr + 0.010, 0.003, zl),
        cover_sec(-0.200, 0.003, zl), cover_sec(-0.170, 0.003, zl)], M.cover_steel, True, 50)
DOME = (-0.1830, -0.0120)
P.loft([dome_sec(DOME[0] - 0.006, 0.006, zl - 0.002), dome_sec(DOME[0], 0.0045, zl + 0.001), dome_sec(DOME[0] + 0.011, 0.0015, zh - 0.0008), dome_sec(DOME[0] + 0.018, 0.001, zh),
        dome_sec(DOME[1] - 0.018, 0.001, zh), dome_sec(DOME[1] - 0.011, 0.0015, zh - 0.0008), dome_sec(DOME[1], 0.0045, zl + 0.001), dome_sec(DOME[1] + 0.006, 0.006, zl - 0.002)],
       M.cover_clean, True, 30)
P.loft([cover_sec(-0.025, 0.003, zl), cover_sec(0.03, 0.003, zl), cover_sec(yl - 0.010, 0.003, zl), cover_sec(yl - 0.003, 0.006, zl - 0.006),
        cover_sec(yl, 0.012, zl - 0.018)], M.cover_steel, True, 50)
for x, ya, yb in ((x1 - 0.0022, yr + 0.012, yl - 0.012),):      # black oily skirt under the front edge
    P.loft([[Vector((x + dx, y, z)) for dx, z in ((0.0004, z0 + 0.001), (0.0014, z0 + 0.003), (0.0004, z0 + 0.0185), (-0.004, z0 + 0.0215), (-0.004, z0 + 0.001))] for y in (ya, yb)], M.oil_black, True, 40)
ext_z(P, rrect((x0 + x1) / 2, (yr + yl) / 2, x1 - x0 + 0.014, yl - yr + 0.008, 0.016), z0 - 0.0005, z0 + 0.0030, M.cover_edge, 0.0008)
ext_z(P, rrect((x0 + x1) / 2, (yr + yl) / 2, x1 - x0 + 0.010, yl - yr + 0.004, 0.014), z0 - 0.0045, z0 - 0.0004, M.oil_black)
for y in (-0.2975, 0.0785):                       # cap nuts with big washers
    P.lathe((CAMX, y, zl), (0, 0, 1), [(0.0, 0), (0.0195, 0), (0.0205, 0.0015), (0.0190, 0.0045), (0.0110, 0.0085), (0.0, 0.0085)], M.cover_clean, 32)
    P.cyl((CAMX, y, zl + 0.007), (CAMX, y, zl + 0.016), 0.0085, M.cover_clean, seg=6)
    P.ball((CAMX, y, zl + 0.0160), 0.0068, M.cover_clean, (1, 1, 1), 14)
for y in (-0.150, -0.045):                        # small steps pressed at the rear edge of the raised part
    P.box((x0 + 0.010, y, zh - 0.008), (0.018, 0.022, 0.012), M.cover_clean, 0.003)
BNK = Vector((0.243, -0.0350, 0.794))             # front breather neck
P.lathe(BNK, (0.93, 0, 0.36), [(0.0, 0), (0.0165, 0), (0.0165, 0.022), (0.0175, 0.023), (0.0175, 0.026), (0.0150, 0.028), (0.0, 0.028)], M.cover_steel, 28)
P.box((0.1540, -0.0295, zl + 0.004), (0.026, 0.034, 0.014), M.cover_clean, 0.005)
P.done()

P = part("Oil_filler_cap", S, note="star-shaped black plastic oil filler cap, bayonet; oil volume 3.5 l", faults="Milky deposit under the cap: "
         "short trips or coolant in the oil. A missing seal lets false air into the crankcase ventilation (idle speed fluctuates).")
ox, oy = 0.2290, 0.0225
P.cyl((ox, oy, zl - 0.006), (ox, oy, zl + 0.006), 0.027, M.cover_steel)
star = [(ox + (0.0310 + 0.0036 * math.cos(6 * a + 0.4)) * math.cos(a), oy + (0.0310 + 0.0036 * math.cos(6 * a + 0.4)) * math.sin(a))
        for a in [2 * math.pi * i / 96 for i in range(96)]]
ext_z(P, star, zl + 0.004, zl + 0.021, M.cap_grey, 0.0035)
P.lathe((ox, oy, zl + 0.021), (0, 0, 1), [(0.0185, -0.001), (0.0185, 0.0025), (0.0165, 0.0035), (0.0145, 0.001), (0.0125, -0.0015), (0.0, -0.0020)], M.cap_grey, 32)
P.ball((ox, oy, zl + 0.0195), 0.0022, M.cap_grey, seg=10)
P.done()

# --- crankcase ventilation
P = part("Breather_block", S, note="crankcase breather flange (oil separator) on the front face of the block with the dipstick tube next to it",
         faults="Clogged breather: crankcase pressure pushes oil out of every gasket and into the intake.")
P.world = True
BB = Vector((0.3130, -0.1810, 0.5080))
P.box(BB, (0.016, 0.060, 0.056), M.plastic_old, 0.004, (0, 7.5, 0))
P.lathe(BB + Vector((0.004, 0, 0.002)), (0.62, 0.78, -0.08), [(0.0, 0.0), (0.022, 0), (0.022, 0.020), (0.0165, 0.024), (0.0165, 0.052), (0.0, 0.052)], M.plastic_old, 28)
for dy, dz in ((-0.022, 0.018), (0.022, -0.018)):
    P.bolt(BB + Vector((0.009, dy, dz)), (0.99, 0, -0.13), 0.006, M.rust_part)
P.done()
P = part("Hose_breather_front", S, note="thick black crankcase ventilation hose from the front neck of the cam cover forward and down to the "
         "breather on the block", faults="Hardened or cracked hose: oil mist on the front of the engine; when it leaks, unmetered air enters.")
P.world = True
hose(P, [E(BNK.x + 0.012, BNK.y, BNK.z + 0.005), (0.3260, -0.0830, 0.7985), (0.3480, -0.0840, 0.7830), (0.3640, -0.0860, 0.7300), (0.3730, -0.0890, 0.6500), (0.3750, -0.0920, 0.5700), (0.3710, -0.0990, 0.5230),
         (0.3610, -0.1180, 0.5020), (0.3480, -0.1430, 0.5030), (0.3340, -0.1580, 0.5080)], 0.0195, clamps=(0.045, 0.95), screw=(0, -1, 0.3), clamp_mat="rust_part")
P.done()
P = part("Dipstick_oil", S, note="oil dipstick next to the breather, wire-loop handle", faults="Check oil consumption at every refuelling.")
P.world = True
P.tube([(0.300, -0.214, 0.33), (0.318, -0.216, 0.43), (0.331, -0.212, 0.540)], 0.0050, M.rust_part, 6, 10)
P.cyl((0.331, -0.212, 0.536), (0.333, -0.211, 0.560), 0.0085, M.rubber_old)
P.tube([(0.333, -0.211, 0.556), (0.340, -0.206, 0.585), (0.348, -0.197, 0.602), (0.352, -0.190, 0.604), (0.350, -0.189, 0.598), (0.342, -0.200, 0.582), (0.335, -0.209, 0.560)],
       0.0017, M.steel, 8, 8)
P.done()

# --- timing drive
COV = [(CAMX, CAMZ, 0.0755), (0.2440, 0.600, 0.0420), (0.0990, 0.620, 0.0400), (0.118, 0.500, 0.046), (CX, 0.402, 0.052)]
P = part("Cover_timing", S, note="black plastic front timing cover; round top over the camshaft pulley with a wide edge and a thin rim standing off towards the cam cover, "
         "stepped front face with an oval boss and ribs below; held by three bolts. Behind it: belt, camshaft pulley, tensioner, water pump",
         faults="Under the cover: timing belt, tensioner, water pump. Oil or coolant inside soaks the belt. A jumped tooth = wrong timing, "
         "stalling and lack of power. Check the marks when the cover is off.")
yo, yi = -0.3820, -0.3165
cen = (0.19, 0.58)


def cov(y, g, cs=COV):
    return [(x, y, z) for x, z in ray(hull(cs, g), cen, 96)]


P.loft([cov(y, g) for y, g in ((yi, 0.0042), (yi - 0.0026, 0.0042), (yi - 0.0028, 0.0005), (yi - 0.0160, 0.0), (yi - 0.0164, -0.0040), (yo + 0.012, -0.0120), (yo + 0.003, -0.0170), (yo, -0.0230),
                               (yo + 0.003, -0.0240), (yo + 0.014, -0.0145), (yi - 0.012, -0.0035), (yi, 0.0005), (yi, 0.0042))], M.plastic_dusty, False, 32)
P.loft([cov(y, -0.0225) for y in (yo, yo + 0.003)], M.plastic_dusty, True, 35)
FACE = [(CAMX - 0.004, CAMZ - 0.004, 0.052), (0.196, 0.660, 0.044)]       # raised step of the front face
P.loft([[(x, y, z) for x, z in ray(hull(FACE, g), (0.196, 0.71), 72)] for y, g in ((yo + 0.001, 0.004), (yo - 0.008, 0.0), (yo - 0.0125, -0.004), (yo - 0.0130, -0.010))], M.plastic_dusty, True, 30)
P.loft([[(x, y, z) for x, z in ray(hull([(0.178, 0.722, 0.0135), (0.226, 0.708, 0.0135)], g), (0.202, 0.715), 48)] for y, g in ((yo - 0.0125, 0.002), (yo - 0.0190, 0.0), (yo - 0.0205, -0.003), (yo - 0.0175, -0.005), (yo - 0.0170, -0.008))], M.plastic_dusty, True, 30)
for x, zz, hh in ((0.150, 0.590, 0.110), (0.182, 0.585, 0.120), (0.214, 0.585, 0.120), (0.246, 0.600, 0.080)):
    P.box((x, yo - 0.004, zz), (0.0045, 0.011, hh), M.plastic_dusty, 0.001)
P.box((0.196, yo - 0.004, 0.632), (0.112, 0.011, 0.0045), M.plastic_dusty, 0.001)
P.box((0.180, yo - 0.003, 0.535), (0.12, 0.007, 0.004), M.plastic_dusty, 0.001)
for x, z in ((0.2960, 0.690), (0.0560, 0.640), (0.0790, 0.450)):
    P.cyl((x, yi, z), (x, yi - 0.020, z), 0.010, M.plastic_dusty)
    P.bolt((x, yi - 0.020, z), (0, -1, 0), 0.006, M.rust_part)
P.done()
P = part("Cover_timing_rear", S, note="rear timing cover (steel plate) between belt and head/block; carries the phase sensor behind the "
         "camshaft pulley; the ear with the hole behind its top is the rear lifting eye of the engine")
ext_y(P, ray(hull(COV, 0.001), cen, 96), -0.3155, -0.3125, M.plastic_old, holes=[circle(CAMX, CAMZ, 0.024), circle(CX, 0.40, 0.040)])
ext_y(P, k.round_poly([(0.090, 0.700), (0.140, 0.700), (0.140, 0.770), (0.124, 0.812), (0.090, 0.812)], 0.010, 4), -0.3120, -0.3085, M.steel_dark, holes=[circle(0.1060, 0.795, 0.0075, 20)])
P.done()

belt_y = -0.3420
PUMP = (0.118, 0.500)
TENS = (0.0890, 0.620)
P = part("Pulley_camshaft", S, EST, "camshaft pulley (38 teeth), mark on the rim against the rear cover; the pin of the phase sensor sits on "
         "its rear face", "Loose bolt or sheared key: timing jumps, engine dies.")
ext_y(P, toothed(CAMX, CAMZ, 0.0560, 38, 0.0025), belt_y - 0.011, belt_y + 0.011, M.steel, holes=[circle(CAMX + 0.034 * math.cos(a), CAMZ + 0.034 * math.sin(a), 0.012, 20) for a in (0.5, 1.757, 3.013, 4.27, 5.527)])
P.cyl((CAMX, belt_y + 0.012, CAMZ), (CAMX, BL_R, CAMZ), 0.013, M.steel)
P.bolt((CAMX, belt_y - 0.011, CAMZ), (0, -1, 0), 0.011)
P.done()
P = part("Pulley_crankshaft_toothed", S, EST, "toothed belt wheel on the crankshaft (19 teeth) behind the accessory pulley")
ext_y(P, toothed(CX, CZ, 0.0275, 19, 0.0025), belt_y - 0.012, belt_y + 0.012, M.steel_dark)
P.cyl((CX, -0.40, CZ), (CX, BL_R, CZ), 0.014, M.steel)
P.done()
P = part("Tensioner_timing_belt", S, EST, "eccentric tensioner roller on the rear (slack) run of the belt", "Seized or loose roller: rumble, the belt "
         "jumps or runs off. Replace with the belt.")
P.lathe((TENS[0] - 0.001, belt_y - 0.012, TENS[1]), (0, 1, 0), [(0.010, 0), (0.022, 0), (0.022, 0.024), (0.010, 0.024)], M.steel, 36, True)
P.cyl((TENS[0] - 0.001, belt_y - 0.016, TENS[1]), (TENS[0] - 0.001, -0.3125, TENS[1]), 0.010, M.steel_dark)
P.bolt((TENS[0] - 0.001, belt_y - 0.016, TENS[1]), (0, -1, 0), 0.010)
P.done()


def belt_strip(P, circles, y0, y1, t, mat, inner_teeth=0):
    """Closed belt round circles [(x, z, r)] (convex path)."""
    o, i = ray(hull(circles, t), circles[0][:2], 220), ray(hull(circles, 0), circles[0][:2], 220)
    P.loft([[(x, y, z) for x, z in s] for s, y in ((o, y0), (o, y1), (i, y1), (i, y0), (o, y0))], mat, False, 40)


P = part("Timing_belt", S, EST + "; path simplified (the tensioner only touches the belt from outside)", "toothed timing belt crank - water pump - "
         "camshaft (111 teeth on the 8V)", "Snapped or jumped belt: the engine dies immediately. Replace at the interval in the service book, "
         "sooner when it is oily or cracked.")
belt_strip(P, [(CX, CZ, 0.0305), (CAMX, CAMZ, 0.0590), (PUMP[0], PUMP[1], 0.0290)], belt_y - 0.0095, belt_y + 0.0095, 0.004, M.belt)
P.done()

P = part("Pulley_crankshaft", S, PHOTO + "; the pulley itself is hidden, size estimated", "poly-V accessory pulley with the 60-2 toothed disc for the "
         "crankshaft sensor (teeth every 6 degrees, gap of two teeth)")
yp = -0.402
ext_y(P, toothed(CX, CZ, 0.0635, 60, 0.0035, 2), yp + 0.012, yp + 0.017, M.steel_dark, holes=[circle(CX, CZ, 0.018)])
P.lathe((CX, yp - 0.011, CZ), (0, 1, 0), [(0.014, 0.004), (0.030, 0.004), (0.034, 0.009), (0.046, 0.009), (0.050, 0)] + [(0.056 - (0.0025 if i % 2 else 0), 0.001 + i * 0.0021) for i in range(11)]
        + [(0.054, 0.023), (0.014, 0.023)], M.steel_dark, 60, True)
P.bolt((CX, yp - 0.006, CZ), (0, -1, 0), 0.014)
P.done()

# --- alternator, belt, mount
AX, AY, AZ = 0.448, -0.2975, 0.448
P = part("Alternator", S, note="alternator on the front of the block at the car's right, below the engine mount bracket, belt driven from the crank; "
         "80-90 A", faults="Worn brushes or regulator: charge warning light, weak battery. Low voltage can cause unstable idle and ECU errors, "
         "in the worst case the engine cuts out while driving. Sits low at the front: water and road dirt.")
P.lathe((AX, AY - 0.070, AZ), (0, 1, 0), [(0.0, 0), (0.030, 0), (0.052, 0.006), (0.060, 0.014), (0.062, 0.046)], M.alu_old, 48)
P.lathe((AX, AY - 0.024, AZ), (0, 1, 0), [(0.0605, 0), (0.0605, 0.034)], M.steel_dark, 48)
P.lathe((AX, AY + 0.010, AZ), (0, 1, 0), [(0.062, 0), (0.061, 0.034), (0.054, 0.044), (0.0, 0.046)], M.alu_old, 48)
for i in range(16):
    a = 2 * math.pi * i / 16
    for y, r in ((AY - 0.058, 0.0572), (AY + 0.043, 0.0592)):
        if i % 4:
            P.box((AX + r * math.cos(a), y, AZ + r * math.sin(a)), (0.005, 0.016, 0.014), M.plastic_black, 0, (0, -math.degrees(a), 0))
for i in range(4):
    a = math.pi / 4 + i * math.pi / 2
    P.cyl((AX + 0.063 * math.cos(a), AY - 0.055, AZ + 0.063 * math.sin(a)), (AX + 0.063 * math.cos(a), AY + 0.045, AZ + 0.063 * math.sin(a)), 0.0045, M.steel, seg=10)
P.lathe((AX, AY - 0.112, AZ), (0, 1, 0), [(0.008, 0), (0.026, 0)] + [(0.029 - (0.002 if i % 2 else 0), 0.001 + i * 0.0021) for i in range(11)] + [(0.027, 0.023), (0.008, 0.023)], M.steel_dark, 48, True)
P.cyl((AX, AY - 0.112, AZ), (AX, AY - 0.068, AZ), 0.008, M.steel)
P.bolt((AX, AY - 0.112, AZ), (0, -1, 0), 0.010)
P.cyl((AX - 0.050, AY - 0.030, AZ - 0.055), (AX - 0.050, AY + 0.030, AZ - 0.055), 0.011, M.alu_old)
P.cyl((AX - 0.020, AY - 0.055, AZ + 0.068), (AX - 0.020, AY - 0.030, AZ + 0.068), 0.012, M.alu_old)
P.box((AX + 0.03, AY + 0.056, AZ + 0.01), (0.045, 0.018, 0.05), M.plastic_black, 0.005)
P.cyl((AX - 0.028, AY + 0.055, AZ + 0.02), (AX - 0.028, AY + 0.074, AZ + 0.02), 0.005, M.brass)
for y0 in (AY - 0.056, AY + 0.040):                 # slotted adjusting ear on top
    ext_y(P, hull([(AX - 0.045, AZ + 0.050, 0.020), (AX - 0.020, AZ + 0.078, 0.014), (AX + 0.020, AZ + 0.056, 0.016)]), y0 - 0.007, y0 + 0.007, M.alu_old, 0.001)
Q = [Ei(0.346, 0.010, 0.385), Ei(0.374, 0.070, 0.415), Ei(0.368, 0.130, 0.430), Ei(0.330, 0.190, 0.470), Ei(0.260, 0.235, 0.495), Ei(0.170, 0.258, 0.502), Ei(0.116, 0.270, 0.470)]
P.tube([(AX - 0.028, AY + 0.070, AZ + 0.02), (AX - 0.024, AY + 0.090, AZ + 0.005), (AX - 0.02, AY + 0.14, AZ - 0.045), (AX - 0.060, AY + 0.24, AZ - 0.055)] + Q, 0.0055, M.wire_black, 8, 10)
P.done()
P = part("Alternator_belt", S, note="poly-V belt crank - alternator, outside the timing cover", faults="Squeals in the wet (slips), a snapped belt = no charging.")
belt_strip(P, [(CX, CZ, 0.056), (AX, AZ, 0.029)], yp - 0.0100, yp + 0.0100, 0.0035, M.belt)
P.done()

P = part("Bracket_alternator", S, note="rusty pressed-steel bracket under the engine mount bracket, holds the alternator from above with the tensioning "
         "bolt; lower lug on the block", faults="Loose bolts: belt squeals and alternator rattles.")
P.world = True
A0, A1, A2, A3 = Vector((0.386, -0.263, 0.543)), Vector((0.380, -0.352, 0.549)), Vector((0.466, -0.342, 0.487)), Vector((0.480, -0.305, 0.480))
nq = (A3 - A0).cross(A1 - A0).normalized()
nq = nq if nq.z > 0 else -nq
P.loft([[q + nq * o for q in (A0, A1, A2, A3)] for o in (0.0, 0.004)], M.rust_part, True, 30)
for p, q, d in ((A0, A3, 0.060), (A1, A2, 0.075)):        # folded sides
    t = Vector((0, 0.004, 0))
    P.loft([[p + t * o, q + t * o, q + t * o + Vector((-0.012, 0, -0.030)), p + t * o + Vector((-0.030, 0, -d))] for o in (-0.5, 0.5)], M.rust_part, True, 30)
P.box((0.362, -0.306, 0.5410), (0.052, 0.094, 0.005), M.rust_part, 0.0015, (0, 6, 0))
for y in (-0.279, -0.332):
    P.bolt((0.4010, y, 0.5410), nq, 0.008, M.rust_part)
P.box((0.326, -0.306, 0.500), (0.012, 0.094, 0.085), M.rust_part, 0.002, (0, 7.5, 0))
top = E(AX - 0.020, 0, AZ + 0.074)
P.cyl((top.x, -0.408, top.z), (top.x, -0.300, top.z), 0.0055, M.steel, seg=10)
P.bolt((top.x, -0.300, top.z), (0, 1, 0), 0.010, M.rust_part)
P.bolt((top.x, -0.408, top.z), (0, -1, 0), 0.010, M.rust_part)
lo = E(AX - 0.050, 0, AZ - 0.055)
for y in (-0.316, -0.390):
    ext_y(P, hull([(0.318, 0.340, 0.013), (lo.x, lo.z, 0.013)]), y, y + 0.010, M.iron_brown)
P.bolt((lo.x, -0.306, lo.z), (0, 1, 0), 0.010, M.rust_part)
P.done()

mx, my, mz = L.RIGHT_MOUNT
P = part("Mount_engine_right", S, note="right engine mount: round rubber-metal cushion on the right side member and the cast aluminium bracket that runs "
         "in front of the timing cover to the front face of the block",
         faults="Torn or knocked-out rubber: knocks when pulling away, vibration at idle. Engine movement strains wiring and connectors. The bracket must "
         "come off to change the timing belt - support the engine from below first.")
P.world = True
mx, my, mz = 0.3640, -0.4480, 0.6060               # seat of the big bolt, measured in the photos
P.lathe((mx, my, mz - 0.096), (0, 0, 1), [(0.0, 0), (0.050, 0), (0.054, 0.006), (0.055, 0.016), (0.049, 0.030), (0.047, 0.044)], M.rubber_old, 40)
P.lathe((mx, my, mz - 0.058), (0, 0, 1), [(0.0530, 0), (0.0535, 0.008), (0.048, 0.015), (0.034, 0.020), (0.028, 0.027), (0.0, 0.027)], M.rust_part, 48)
ext_z(P, k.round_poly([(mx - 0.055, my - 0.030), (mx + 0.045, my - 0.040), (mx + 0.078, my - 0.012), (mx + 0.078, my + 0.040), (mx + 0.052, my + 0.058),
                       (mx - 0.045, my + 0.045)], 0.012, 4), mz - 0.103, mz - 0.096, M.rust_part)
for x0_, x1_, y0_, y1_ in ((-0.050, 0.074, 0.040, 0.046), (0.068, 0.074, -0.020, 0.046)):      # folded edges down to the side member
    P.box((mx + (x0_ + x1_) / 2, my + (y0_ + y1_) / 2, mz - 0.128), (x1_ - x0_, y1_ - y0_, 0.055), M.rust_part, 0.002)
for dx, dy in ((0.062, 0.022), (-0.042, 0.032)):
    P.bolt((mx + dx, my + dy, mz - 0.096), (0, 0, 1), 0.009, M.rust_part)
arm = [(mx - 0.004, my, 0.020), (0.3560, -0.4050, 0.022), (0.3500, -0.3450, 0.027), (0.3500, -0.2660, 0.034)]
secs = []
for i, p in enumerate(k.spline([(a[0], a[1], 0) for a in arm], 6)):
    t = i / 18
    w, h = 0.021 + 0.013 * t, 0.026 + 0.020 * max(0, t - 0.2)
    j = min(int(t * 3), 2)
    d = (Vector(arm[j + 1][:2]) - Vector(arm[j][:2])).normalized()
    nrm = Vector((-d.y, d.x))
    z1 = mz - 0.003 - 0.026 * t
    secs.append([(p.x + nrm.x * u, p.y + nrm.y * u, z1 - h / 2 + v + 0.10 * nrm.x * u) for u, v in k.superellipse(2 * w, h, 28, 7)])
P.loft(secs, M.alu_dust, True, 45)
P.cyl((mx, my, mz - 0.032), (mx, my, mz), 0.027, M.alu_dust, seg=32)
P.bolt((mx, my, mz), (0, 0, 1), 0.012, M.alu_dust, head=0.024)
P.box((0.3210, -0.285, 0.558), (0.034, 0.075, 0.060), M.alu_dust, 0.005)
P.box((0.3420, -0.388, 0.602), (0.030, 0.010, 0.012), M.alu_dust, 0.003, (0, 0, -8))
P.box((0.3420, -0.328, 0.5985), (0.034, 0.008, 0.008), M.alu_dust, 0.002)
P.box((0.3720, -0.335, 0.5850), (0.008, 0.120, 0.010), M.alu_dust, 0.002, (0, 0, 2))
for y, z in ((-0.300, 0.545), (-0.258, 0.572), (-0.258, 0.545)):
    P.bolt((0.3385, y, z), (1, 0, 0), 0.010, M.rust_part)
P.done()

# --- lower engine
P = part("Oil_sump", S, EST, "pressed-steel sump with a flange all round, drain plug at the rear; oil 3.5 l; lowest part of the engine")
ext_z(P, rrect(0.201, -0.110, 0.214, 0.376, 0.012), 0.308, 0.312, M.steel_dark, 0.001)
secs = []
for z, hx, ya, yb in ((0.309, 0.092, -0.290, 0.070), (0.290, 0.090, -0.288, 0.068), (0.282, 0.088, -0.284, 0.066), (0.270, 0.086, -0.200, 0.064), (0.240, 0.082, -0.165, 0.058), (0.236, 0.078, -0.160, 0.054)):
    secs.append([(x, y, z) for x, y in rrect(0.201, (ya + yb) / 2, 2 * hx, yb - ya, 0.020, 6)])
P.loft(secs, M.steel_dark, True, 35)
P.lathe((0.121, -0.05, 0.254), (-1, 0, 0), [(0.014, -0.004), (0.014, 0.003), (0.0, 0.003)], M.steel, 24)
P.bolt((0.118, -0.05, 0.254), (-1, 0, 0), 0.012)
for y in (-0.28, -0.21, -0.14, -0.07, 0.0, 0.055):
    for x in (0.099, 0.303):
        P.cyl((x, y, 0.303), (x, y, 0.308), 0.006, M.steel, seg=6)
P.done()
P = part("Oil_pump", S, EST, "oil pump housing round the crankshaft nose with the boss for the crankshaft sensor; suction pipe goes into the sump",
         "Low oil pressure: oil lamp. Worn front seal: oil on the timing belt.")
hloft(P, [(-0.3042, [(CX, CZ, 0.050), (0.155, 0.35, 0.035), (0.245, 0.35, 0.035)], 0), (-0.3085, [(CX, CZ, 0.050), (0.155, 0.35, 0.035), (0.245, 0.35, 0.035)], 0), (-0.318, [(CX, CZ, 0.034)], 0)], (CX, 0.37), M.alu_old)
P.cyl((0.275, -0.300, 0.385), (0.275, -0.360, 0.385), 0.012, M.alu_old)
P.box((0.262, -0.355, 0.385), (0.040, 0.012, 0.024), M.alu_old, 0.003)
P.done()
P = part("Oil_filter", S, f"{VB_ENGINE}: filter on the bulkhead side of the block; exact position estimated")
P.lathe((0.106, -0.06, 0.43), (-1, 0, 0), [(0.0, 0), (0.034, 0), (0.0385, 0.004), (0.0385, 0.066), (0.034, 0.074), (0.0, 0.074)], M.label_white, 40)
P.lathe((0.106, -0.06, 0.43), (-1, 0, 0), [(0.0388, 0.018), (0.0388, 0.040)], M.lock_red, 40)
for i in range(14):
    a = 2 * math.pi * i / 14
    P.box((0.040, -0.06 + 0.036 * math.cos(a), 0.43 + 0.036 * math.sin(a)), (0.012, 0.004, 0.004), M.label_white)
P.done()
P = part("Sensor_oil_pressure", S, EST, "oil pressure switch on the rear of the head's left end, one wire", "Leaking or faulty switch: oil lamp on although pressure is fine.")
P.cyl((0.106, 0.084, 0.655), (0.092, 0.084, 0.655), 0.011, M.steel, seg=6)
P.cyl((0.092, 0.084, 0.655), (0.078, 0.084, 0.655), 0.010, M.plastic_black)
P.cyl((0.078, 0.084, 0.655), (0.072, 0.084, 0.655), 0.003, M.brass)
P.done()

FRAME = GBF
P = part("Flywheel", S, EST, "flywheel with the starter ring gear (129 teeth)", "Worn ring gear (starter rattles). On this engine the crankshaft sensor reads "
         "the pulley, not the flywheel.")
ext_y(P, toothed(CX, CZ, 0.1375, 129, 0.0030), 0.096, 0.107, M.steel_dark, holes=[circle(CX, CZ, 0.128, 64)])
P.lathe((CX, 0.084, CZ), (0, 1, 0), [(0.020, 0), (0.050, 0), (0.055, 0.010), (0.129, 0.012), (0.129, 0.025), (0.066, 0.025), (0.062, 0.014), (0.020, 0.014)], M.iron_brown, 64, True)
for i in range(6):
    a = i * math.pi / 3
    P.bolt((CX + 0.032 * math.cos(a), 0.098, CZ + 0.032 * math.sin(a)), (0, 1, 0), 0.007, washer=False)
P.done()

# --- left and rear mounts
FRAME = None
P = part("Mount_engine_left", S, EST, "left mount: bracket on the end of the gearbox, rubber cushion on the left side member under the battery",
         OLD["Mount_engine_left"][1])
P.lathe((0.055, 0.475, 0.402), (0, 0, 1), [(0, 0), (0.038, 0), (0.040, 0.010), (0.034, 0.026), (0.032, 0.040), (0, 0.040)], M.rubber_old, 36)
P.box((0.055, 0.475, 0.399), (0.100, 0.080, 0.006), M.steel_dark, 0.002)
P.box((0.055, 0.4350, 0.447), (0.046, 0.126, 0.010), M.alu_old, 0.003)
ext_y(P, k.round_poly([(0.034, 0.452), (0.076, 0.452), (0.150, 0.385), (0.150, 0.345), (0.110, 0.345), (0.034, 0.415)], 0.01, 4), 0.3915, 0.4025, M.alu_old, 0.001)
P.bolt((0.055, 0.475, 0.452), (0, 0, 1), 0.012)
for x, z in ((0.135, 0.368), (0.112, 0.365), (0.066, 0.420)):
    P.bolt((x, 0.4025, z), (0, 1, 0), 0.009)
P.done()
FRAME = GBF
P = part("Mount_engine_rear", S, EST, "rear mount of the 8V engine: bracket on the gearbox/clutch housing at the bottom rear, cushion bolted to the floor "
         "(the 16V has tie rods instead)", OLD["Mount_engine_rear"][1])
P.lathe((-0.085, 0.205, 0.262), (0, 1, 0), [(0.010, 0), (0.030, 0), (0.030, 0.05), (0.010, 0.05)], M.rubber_old, 36, True)
P.lathe((-0.085, 0.203, 0.262), (0, 1, 0), [(0.030, 0), (0.034, 0), (0.034, 0.054), (0.030, 0.054)], M.steel_dark, 36, True)
P.cyl((-0.085, 0.192, 0.262), (-0.085, 0.268, 0.262), 0.006, M.steel)
P.bolt((-0.085, 0.268, 0.262), (0, 1, 0), 0.011)
P.bolt((-0.085, 0.192, 0.262), (0, -1, 0), 0.011)
P.box((-0.142, 0.230, 0.262), (0.054, 0.05, 0.010), M.steel_dark, 0.002)
P.box((-0.170, 0.230, 0.280), (0.006, 0.09, 0.050), M.steel_dark, 0.002)
for y in (0.196, 0.264):
    ext_y(P, k.round_poly([(-0.100, 0.248), (-0.070, 0.248), (-0.030, 0.275), (-0.030, 0.315), (-0.060, 0.300), (-0.100, 0.276)], 0.008, 3), y - 0.003, y + 0.003, M.alu_old)
P.done()

# =============================================================================
# COOLING
# =============================================================================
S = "Cooling"
FRAME = THF
P = part("Temperature_housing_thermostat", S, PHOTO + "; only the hose ends are visible, body shape estimated",
         "thermostat housing hanging on the outlet at the left end of the head, under the airbox; carries the coolant sensor and all the hoses",
         "Stuck open: the engine does not warm up and the ECU keeps enriching the mixture. Stuck closed: overheating.")
P.box((0.200, 0.087, 0.603), (0.058, 0.009, 0.058), M.alu_cast, 0.003)
for x in (0.177, 0.223):
    P.bolt((x, 0.091, 0.624), (0, 1, 0), 0.007)
P.tube([(0.200, 0.088, 0.602), (0.200, 0.106, 0.594), (0.200, 0.124, 0.583)], 0.0185, M.alu_cast, 6, 24)
P.lathe((0.200, 0.132, 0.540), (0, 0, 1), [(0, 0), (0.024, 0), (0.030, 0.008), (0.030, 0.020), (0.035, 0.022), (0.035, 0.028), (0.030, 0.030), (0.028, 0.050), (0.020, 0.058), (0, 0.060)],
        M.alu_cast, 40)
P.cyl((0.216, 0.128, 0.577), (0.262, 0.120, 0.577), 0.0155, M.alu_cast)      # to the radiator top
P.cyl((0.210, 0.147, 0.556), (0.252, 0.172, 0.556), 0.0155, M.alu_cast)      # from the radiator bottom
P.cyl((0.190, 0.122, 0.562), (0.140, 0.110, 0.565), 0.0150, M.alu_cast)      # to the pump pipe
P.cyl((0.182, 0.140, 0.578), (0.150, 0.152, 0.576), 0.0085, M.alu_cast)      # heater
P.cyl((0.196, 0.152, 0.568), (0.190, 0.178, 0.573), 0.0065, M.alu_cast)      # expansion tank
P.done()


def cool(name, pts, r, note, faults="Cracked hose or loose clamp: coolant leak, steam from under the bonnet.", clamps=(0.03, 0.97), src=PH_EST, **kw):
    P = part(name, S, src, note, faults)
    P.world = True
    hose(P, pts, r, clamps=clamps, **kw)
    P.done()


def T(*p):
    """Thermostat coordinates -> car coordinates."""
    return THF @ Vector(p)


RT, RB = L.RAD_TOP_HOSE[0], L.RAD_BOTTOM_HOSE[0]
cool("Hose_upper", [T(0.246, 0.123, 0.577), (0.297, 0.1040, 0.590), (0.337, 0.1290, 0.590), (0.390, 0.1560, 0.574), (0.450, 0.1750, 0.562), (0.500, 0.1880, 0.570), RT], 0.018,
     "thick hose from the thermostat forward and down between the head and the airbox, then to the upper radiator neck; neck 32 mm")
cool("Hose_lower", [T(0.236, 0.162, 0.556), T(0.275, 0.184, 0.554), (0.360, 0.182, 0.520), (0.430, 0.205, 0.445), (0.510, 0.225, 0.370), RB], 0.018,
     "lower radiator neck back to the thermostat, tied to the upper hose with a cable tie on the real car")
FRAME = ENG
P = part("Pipe_to_pump", S, EST, "steel inlet pipe thermostat - water pump behind the block, clamped to it", "Rusted through where it touches the block; "
         "leak at the rear of the engine.")
P.tube([(0.104, 0.116, 0.565), (0.084, 0.076, 0.556), (0.086, 0.015, 0.522), (0.086, -0.04, 0.512), (0.086, -0.20, 0.510), (0.092, -0.262, 0.503), (0.104, -0.285, 0.500)], 0.0125, M.steel_dark, 8, 16)
hose(P, [(0.154, 0.1295, 0.564), (0.126, 0.124, 0.566), (0.090, 0.095, 0.561)], 0.0165, clamps=(0.15, 0.85))
P.box((0.100, -0.12, 0.524), (0.030, 0.014, 0.003), M.steel_dark)
P.done()
P = part("Water_pump", S, f"{VB_ENGINE}: in the block on the bulkhead side, driven by the timing belt; exact position estimated")
P.lathe((PUMP[0], BL_R, PUMP[1]), (0, -1, 0), [(0.0, 0), (0.036, 0), (0.036, 0.007), (0.022, 0.009), (0.019, 0.030), (0, 0.030)], M.alu_cast, 36)
ext_y(P, toothed(PUMP[0], PUMP[1], 0.0260, 20, 0.0025), belt_y - 0.012, belt_y + 0.012, M.steel)
P.cyl((PUMP[0], -0.355, PUMP[1]), (PUMP[0], -0.33, PUMP[1]), 0.008, M.steel)
for a in (0.5, 2.6, 4.7):
    P.bolt((PUMP[0] + 0.029 * math.cos(a), BL_R - 0.007, PUMP[1] + 0.029 * math.sin(a)), (0, -1, 0), 0.005)
P.done()
cool("Hose_heater_supply", [T(0.158, 0.149, 0.5745), T(0.120, 0.162, 0.582), (0.050, 0.165, 0.605), (-0.080, 0.185, 0.600), (-0.200, 0.180, 0.560), (-0.285, 0.174, 0.535), (-0.325, 0.166, 0.524), (-0.330, 0.160, 0.545)], 0.0105,
     "coolant hose thermostat - cabin heater, through the bulkhead (the bay file builds the bulkhead end; route estimated)")
cool("Hose_heater_return", [(-0.330, 0.100, 0.545), (-0.325, 0.106, 0.524), (-0.285, 0.112, 0.535), (-0.200, 0.120, 0.555), (-0.080, 0.130, 0.580), (0.030, 0.100, 0.575), E(0.060, 0.090, 0.556), E(0.080, 0.050, 0.540)], 0.0105,
     "coolant hose cabin heater - pump inlet pipe (the bay file builds the bulkhead end; route estimated)")
EH = Vector((-0.0850, 0.3300, 0.6480))
cool("Hose_expansion", [T(0.191, 0.174, 0.5725), T(0.172, 0.205, 0.578), (0.110, 0.240, 0.595), (0.030, 0.276, 0.612), (-0.030, 0.292, 0.612), (-0.066, 0.312, 0.630), EH], 0.0095,
     "hose from the thermostat to the expansion tank; the bay file continues it from this end to the tank", clamps=(0.04,))

# =============================================================================
# FUEL AND INTAKE
# =============================================================================
S = "Fuel_Intake"
PX, PZ = 0.036, 0.782                          # measured with the cable bracket and the throttle quadrant
FRAME = ENG
P = part("Intake_resonator", S, note="cast aluminium plenum (receiver) of the 2111 behind the cam cover, throttle body at its left end, four runners from "
         "the lower rear edge; on top at the rear, from the left: torn white vacuum hose, plugged white stub, blind boss, big "
         "brake booster nipple", faults="Leaking gasket, torn vacuum hose or a loose stub on the nipples = unmetered air: lean mixture, "
         "fluctuating idle, engine lamp on, stalling. Check all nipples here first (see Hose_vacuum_torn).")


def plen(y, w, h, zc=PZ, p=2.7, xc=PX):
    return [(xc + a, y, zc + b) for a, b in k.superellipse(w, h, 48, p)]


P.loft([plen(-0.296, 0.070, 0.060), plen(-0.294, 0.090, 0.082), plen(-0.287, 0.098, 0.092), plen(-0.277, 0.100, 0.094), plen(-0.2765, 0.108, 0.100),
        plen(-0.271, 0.108, 0.100), plen(-0.2705, 0.100, 0.094), plen(-0.150, 0.104, 0.098), plen(-0.096, 0.106, 0.102)], M.alu_plenum, True, 40)
TBC, TBA = Vector((0.0780, -0.0420, 0.8580)), Vector((-0.42, 0.907, 0)).normalized()      # throttle spindle x bore and bore direction, triangulated from two photos (car coordinates)
TBU = Vector((TBA.y, -TBA.x, 0))                 # along the spindle, to the front


def swell(t):
    """Section of the casting between the cylinder (t = 0) and the turned flange of the throttle body (t = 1)."""
    c0, c1 = E(PX, -0.096, PZ), TBC - TBA * 0.0345
    s = t * t * (3 - 2 * t)
    ce = c0.lerp(c1, t) + Vector((0, 0, 0.004 * math.sin(math.pi * t)))
    ux = Vector((1, 0, 0)).lerp(TBU, s).normalized()
    w, h, p = 0.106 - 0.012 * s, 0.102 - 0.010 * s, 2.7 + 1.6 * s
    return [Ei(*(ce + ux * a + Vector((0, 0, b)))) for a, b in k.superellipse(w, h, 48, p)]


P.loft([swell(i / 8) for i in range(9)], M.alu_plenum, True, 50)
P.lathe(Ei(0.0560, -0.1150, 0.8480), (-0.25, 0.1, 0.95), [(0.020, -0.012), (0.0165, 0.002), (0.013, 0.007), (0, 0.009)], M.alu_plenum, 24)     # blind boss on the shoulder
P.tube([(PX + 0.047, -0.291, PZ - 0.024), (PX + 0.048, -0.150, PZ - 0.025), (PX + 0.049, -0.096, PZ - 0.025), (PX + 0.045, -0.060, PZ - 0.022)], 0.0085, M.alu_plenum, 8, 14)       # seam rib along the front
for y in (-0.284, -0.236, -0.090):
    P.cyl((PX + 0.051, y, PZ - 0.034), (PX + 0.051, y, PZ - 0.012), 0.0095, M.alu_plenum)
    P.bolt((PX + 0.051, y, PZ - 0.012), (0, 0, 1), 0.006)
for y in (-0.258, -0.215, -0.170, -0.128):        # cast webs from the runners over the top
    P.loft([[Vector((x, y + o, z)) for x, z in ((PX - 0.030, PZ + 0.036), (PX + 0.004, PZ + 0.0505), (PX + 0.030, PZ + 0.0440), (PX + 0.030, PZ + 0.035), (PX - 0.030, PZ + 0.028))] for o in (-0.004, 0.004)], M.alu_plenum, True, 30)
ND = Vector((-0.94, 0, 0.34)).normalized()      # the nipples point back to the bulkhead (fitted to photos 181910 and 181945)
NT, NP, NB = -0.1230, -0.1650, -0.2060            # torn hose, plugged stub, blind boss
NIP = {y: Vector((PX - 0.0480, y, PZ + 0.0360)) for y in (NT, NP, NB)}
for y, b in NIP.items():                          # small nipple bosses
    P.lathe(b, ND, [(0.0135, -0.018), (0.0110, 0.004), (0.0090, 0.014), (0.0075, 0.018), (0.0, 0.019)], M.alu_plenum, 24)
    if y > NB:
        P.cyl(b + ND * 0.014, b + ND * 0.030, 0.0032, M.steel_dark, seg=12)
BN = Vector((PX - 0.0420, -0.2510, PZ + 0.0340))
P.lathe(BN, ND, [(0.0235, -0.030), (0.0200, 0.006), (0.0185, 0.020), (0.0165, 0.024), (0.0135, 0.026), (0.0135, 0.045), (0.0, 0.045)], M.alu_plenum, 28)
for y in (-0.1600, -0.1020):                      # pads of the cable bracket
    P.cyl((PX + 0.030, y, PZ + 0.010), (PX + 0.044, y, PZ + 0.0465), 0.0115, M.alu_plenum)
P.done()
for i, (yh, yp2) in enumerate(zip(IN_Y, (-0.240, -0.180, -0.095, -0.038)), 1):
    P = part(f"Intake_runner_{i}", S, note=f"intake runner of cylinder {i}: from the lower rear of the plenum round and forward into the rear face of the "
             "head", faults="Leaking gasket at the head: unmetered air, misfire of one cylinder at idle.")
    P.tube([(PX - 0.010, yp2, 0.756), (PX - 0.038, yp2, 0.746), (PX - 0.054, yp2, 0.722), (PX - 0.044, (yh + yp2) / 2, 0.694), (PX - 0.010, yh, 0.677), (0.062, yh, 0.672), (0.094, yh, 0.672)],
           lambda t: 0.0265 - 0.006 * t, M.alu_plenum, 8, 24)
    ext_x(P, k.round_poly([(yh - 0.0215, 0.648), (yh + 0.0215, 0.648), (yh + 0.0215, 0.697), (yh - 0.0215, 0.697)], 0.008, 4), 0.092, 0.101, M.alu_plenum, 0.001)
    P.bolt((0.092, yh, 0.6950), (-1, 0, 0), 0.007)
    P.cyl((0.072, yh, 0.684), (0.084, yh, 0.706), 0.0125, M.alu_plenum)      # injector seat
    P.done()

TI = L.THROTTLE_INLET[0]
TBX, TBZ = PX, PZ + 0.014                       # built 12 mm too far left, moved by TBS
TBS = Matrix.Translation(TBC) @ Matrix((TBU, TBA, (0, 0, 1))).transposed().to_4x4() @ Matrix.Translation((-TBX, -0.054, -TBZ))      # own coordinates -> car
TBY = 0.1070                                     # end of the neck; the bellows of Bay_L3 is clamped here
P = part("Throttle_body", S, note="throttle body on the left end of the plenum, bore along Y; cable quadrant at the front, position sensor and idle valve at the "
         "rear, coolant passes through a heating block; vacuum/purge nipples", faults="Carbon on the plate and in the idle passage: idle fluctuates and drops, "
         "the engine stalls when coasting up to a junction. Cleaning helps. Leaking heater hoses here drip onto the engine.")
P.world = True
ext_y(P, k.round_poly([(TBX - 0.044, TBZ - 0.042), (TBX + 0.044, TBZ - 0.042), (TBX + 0.044, TBZ + 0.042), (TBX - 0.044, TBZ + 0.042)], 0.014, 4), 0.020, 0.031, M.alu_dust, 0.0015)
P.lathe((TBX, 0.031, TBZ), (0, 1, 0), [(0.036, 0), (0.036, 0.034), (0.0335, 0.038), (L.THROTTLE_INLET[2] - 0.001, 0.042), (L.THROTTLE_INLET[2] - 0.001, 0.080), (L.THROTTLE_INLET[2] + 0.0005, 0.082),
                                      (0.027, 0.084), (0.026, 0.030)], M.alu_dust, 48)
P.lathe((TBX, 0.053, TBZ), (0, 1, 0), [(0.0, 0), (0.0262, 0), (0.0262, 0.002), (0, 0.002)], M.brass, 40)
P.cyl((TBX - 0.046, 0.054, TBZ), (TBX + 0.062, 0.054, TBZ), 0.005, M.steel, seg=14)
P.cyl((TBX + 0.030, 0.054, TBZ), (TBX + 0.044, 0.054, TBZ), 0.014, M.alu_dust)
P.cyl((TBX - 0.044, 0.054, TBZ), (TBX - 0.030, 0.054, TBZ), 0.014, M.alu_dust)
P.box((TBX - 0.008, 0.046, TBZ + 0.037), (0.050, 0.030, 0.018), M.alu_dust, 0.004)     # heating block with two necks
P.cyl((TBX - 0.022, 0.044, TBZ + 0.040), (TBX - 0.050, 0.046, TBZ + 0.050), 0.0065, M.steel)
P.cyl((TBX + 0.012, 0.052, TBZ + 0.040), (TBX + 0.026, 0.074, TBZ + 0.048), 0.0065, M.steel)
for sx, sz in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
    P.bolt((TBX + sx * 0.035, 0.031, TBZ + sz * 0.033), (0, 1, 0), 0.006)
P.cyl((TBX - 0.030, 0.027, TBZ - 0.026), (TBX - 0.052, 0.026, TBZ - 0.032), 0.0045, M.steel)
# quadrant, return spring
QX = TBX + 0.056
fan = [(0.0430 * math.cos(math.radians(a)), 0.0430 * math.sin(math.radians(a))) for a in range(5, 126, 8)] + [(0.0155 * math.cos(math.radians(a)), 0.0155 * math.sin(math.radians(a))) for a in range(150, 341, 19)]
for dx, sc in ((-0.0045, 1.0), (-0.0020, 0.93), (0.0025, 1.0)):       # black sector with a groove for the cable
    ext_x(P, [(0.054 + a * sc, TBZ + b * sc) for a, b in fan], QX + dx, QX + dx + (0.0025 if sc == 1 else 0.0045), M.plastic_dusty)
P.cyl((QX, 0.082, TBZ + 0.004), (QX + 0.008, 0.082, TBZ + 0.004), 0.0040, M.steel)
P.tube([(QX - 0.013 + 0.009 * i / 60, 0.054 + 0.0125 * math.cos(i * 0.62), TBZ + 0.0125 * math.sin(i * 0.62)) for i in range(61)], 0.0011, M.steel, 1, 6)
P.bolt((QX + 0.003, 0.054, TBZ), (1, 0, 0), 0.009)
P.box((TBX + 0.030, 0.034, TBZ - 0.050), (0.030, 0.030, 0.020), M.alu_dust, 0.004)     # cast lugs under the front corner
P.cyl((TBX + 0.036, 0.040, TBZ - 0.052), (TBX + 0.056, 0.044, TBZ - 0.056), 0.008, M.alu_dust)
P.cyl((TBX - 0.004, 0.050, TBZ + 0.040), (TBX - 0.010, 0.064, TBZ + 0.066), 0.0045, M.steel)      # nipple of the small breather hose
P.transform(TBS)
P.done()

P = part("Sensor_position_throttle_body", "Ignition_Electrics", note="throttle position sensor (potentiometer) on the rear end of the throttle spindle, two screws, "
         "3-pin connector")
P.world = True
P.lathe((TBX - 0.044, 0.054, TBZ), (-1, 0, 0), [(0, 0), (0.020, 0), (0.020, 0.012), (0.017, 0.015), (0, 0.015)], M.plastic_black, 32)
P.box((TBX - 0.050, 0.054, TBZ), (0.006, 0.050, 0.014), M.plastic_black, 0.002)
connector(P, (TBX - 0.056, 0.054, TBZ + 0.004), (-0.9, 0.25, 0.05), (0, 0, 1), (0.024, 0.016, 0.020), True, 0.016)
P.transform(TBS)
P.done()
P = part("Regulator_idle", "Ignition_Electrics", note="idle stepper motor on the throttle body below the position sensor (rear side), 4-pin connector, two screws")
P.world = True
P.lathe((TBX - 0.034, 0.055, TBZ - 0.032), (-1, 0, 0), [(0, 0), (0.017, 0), (0.017, 0.008), (0.0145, 0.010), (0.0145, 0.026), (0.010, 0.034), (0, 0.036)], M.steel_dark, 32)
P.box((TBX - 0.037, 0.055, TBZ - 0.032), (0.005, 0.042, 0.016), M.steel_dark, 0.002)
connector(P, (TBX - 0.054, 0.055, TBZ - 0.045), (-0.35, 0.25, -0.9), (1, 0, 0), (0.022, 0.015, 0.020))
P.transform(TBS)
P.done()

# --- cable bracket and throttle cable
P = part("Bracket_throttle_cable", S, note="triangular sheet bracket, two bolts on top of the plenum; the cable sheath is held in its front corner with two "
         "adjusting nuts")
zb = PZ + 0.047
ext_z(P, k.round_poly([(PX + 0.028, -0.178), (PX + 0.028, -0.084), (PX + 0.150, -0.078), (PX + 0.150, -0.106), (PX + 0.120, -0.118), (PX + 0.075, -0.176)], 0.007, 3), zb, zb + 0.0025, M.bracket_grey,
      holes=[circle(PX + 0.062, -0.131, 0.006, 16)])
P.box((PX + 0.090, -0.0815, zb - 0.008), (0.120, 0.0025, 0.018), M.bracket_grey, 0, (0, 0, 2.8))
for y in (-0.1600, -0.1020):
    P.bolt((PX + 0.044, y, zb + 0.0025), (0, 0, 1), 0.008)
P.done()
P = part("Cable_throttle", S, note="throttle cable: bare wire from the quadrant to the bracket, brown rubber cap, threaded sheath end with two nuts, then black "
         "sheath in a sleeve forward over the cam cover; the bay file continues it from the front end",
         faults="Frayed wire or sticking sheath: revs hang; no play = idle too high. Must have slight slack when released.")
P.world = True
cb = E(PX + 0.147, -0.0920, zb + 0.013)
q = TBS @ Vector((QX - 0.001, 0.054 - 0.0150, TBZ + 0.0385))
dv = (cb - q).normalized()
P.tube([q, cb], 0.0011, M.steel, 1, 6, False)
P.lathe(cb - dv * 0.034, dv, [(0.0015, 0), (0.006, 0.004), (0.0075, 0.012), (0.0055, 0.020)], M.sleeve_brown, 18)
P.cyl(cb - dv * 0.016, cb + dv * 0.030, 0.0045, M.steel)
for t in range(14):
    P.lathe(cb - dv * (0.015 - t * 0.0030), dv, [(0.0044, 0), (0.0053, 0.0015), (0.0044, 0.003)], M.steel, 14)
for t in (-0.004, 0.006):
    P.cyl(cb + dv * t, cb + dv * (t + 0.005), 0.0085, M.steel, seg=6)
TC = Vector((0.5480, -0.1500, 0.6950))            # below the front panel; Bay_L3 continues it
SLV = Vector((0.3460, -0.1945, 0.8420))           # upper end of the wide sleeve, measured
P.tube([cb + dv * 0.026, (0.3020, -0.1680, 0.8380), SLV, (0.3620, -0.2020, 0.8330)], 0.0040, M.rubber_old, 10, 12)
P.tube([SLV, (0.3700, -0.2060, 0.8290), (0.4150, -0.2190, 0.7990), (0.4470, -0.2240, 0.7680), (0.4820, -0.2130, 0.7320), (0.5150, -0.1850, 0.7100), TC], 0.0098, M.sleeve_grey, 10, 16)
P.lathe(SLV, (SLV - Vector((0.3700, -0.2060, 0.8290))), [(0.0098, -0.004), (0.0108, 0), (0.0100, 0.0015), (0.0045, 0.0015), (0.0040, 0)], M.sleeve_grey, 18)
P.done()

# --- vacuum, purge and breather hoses
RG = Ei(0.0860, 0.0400, 0.7450)               # pressure regulator, axis up
P = part("Hose_vacuum_torn", S, PHOTO + "; its far end is hidden, taken to run to the fuel pressure regulator",
         "white vacuum hose from the left small nipple of the plenum round the back of the throttle body to the fuel pressure regulator. ON THE REAL CAR IT IS "
         "TORN right at the nipple: the ragged end only leans on the metal pipe",
         "REAL FINDING ON THIS CAR: the hose is torn at the plenum nipple (photo). Consequences: unmetered air = lean mixture, fluctuating idle, engine lamp; and "
         "the regulator loses its vacuum = fuel pressure too high at idle. A credible contributor to the stalling. Fix: cut the torn end off or "
         "fit a new petrol-resistant hose of the same bore and clear the fault memory afterwards.")
n0 = NIP[NT]
s0 = n0 + ND * 0.027 + Vector((-0.002, 0.004, 0.003))
RGW = Vector((0.0860, 0.0400, 0.7450))            # regulator, triangulated (car coordinates)
path = [s0, Ei(-0.0060, -0.1660, 0.8590), Ei(-0.0360, -0.1480, 0.8590), Ei(-0.0530, -0.1160, 0.8580), Ei(-0.0480, -0.0840, 0.8550), Ei(-0.0260, -0.0660, 0.8480), Ei(-0.0060, -0.0550, 0.8350), Ei(0.0040, -0.0250, 0.8150), Ei(0.0250, 0.0100, 0.8050), Ei(0.0600, 0.0250, 0.8050), Ei(*(RGW + Vector((0, 0, 0.034))))]
_old = [s0, n0 + ND * 0.040 + Vector((-0.006, 0.010, 0.0)), n0 + ND * 0.052 + Vector((-0.016, 0.036, 0.0)), (PX - 0.050, -0.055, PZ + 0.080), (PX - 0.078, -0.010, PZ + 0.040), (PX - 0.080, 0.040, PZ - 0.005), (PX - 0.040, 0.085, 0.748),
        (PX + 0.010, 0.100, 0.738), (PX + 0.044, 0.090, 0.760), (0.086, 0.072, 0.780), RG + Vector((0, 0, 0.038))]
P.tube(path, 0.0048, M.white_old, 10, 14)
d0 = (Vector(path[1]) - Vector(path[0])).normalized()
f0 = k.frame(d0)
for i, (a, ln) in enumerate(((0.2, 0.007), (1.5, 0.004), (2.6, 0.009), (3.9, 0.005), (5.2, 0.008))):      # ragged tongues of the tear
    r = f0 @ Vector((math.cos(a), math.sin(a), 0)) * 0.0040
    P.cyl(s0 + r + d0 * 0.001, s0 + r * 1.5 - d0 * ln, 0.0019, M.white_old, r2=0.0004, seg=6)
P.lathe(s0 - d0 * 0.0004, d0, [(0.0030, 0), (0.0046, 0)], M.steel_dark, 14)
P.done()
P = part("Hose_vacuum_plugged", S, note="short white hose stub with a plug in the second small nipple of the plenum",
         faults="When the plug falls out the engine sucks unmetered air. Check that it sits tight.")
n1 = NIP[NP]
P.tube([n1 + ND * 0.022, n1 + ND * 0.040, n1 + ND * 0.062 + Vector((-0.004, 0, 0.0))], 0.0048, M.white_old, 6, 14)
P.cyl(n1 + ND * 0.060 + Vector((-0.004, 0, 0)), n1 + ND * 0.068 + Vector((-0.004, 0, 0)), 0.0042, M.plastic_grey)
P.done()
P = part("Hose_booster_plenum_side", S, note="braided vacuum hose with clamp from the big rear nipple of the plenum along the bulkhead; continues as Hose_brake_booster (bay file) with the non-return valve",
         faults="Leak: hard brake pedal and unmetered air (hissing, high idle). Pinch the hose at idle: if the idle settles, the leak is here.")
b0 = BN + ND * 0.028
bp = [b0, BN + ND * 0.052, Ei(-0.0200, -0.3150, 0.8470), Ei(-0.0580, -0.3270, 0.8330), Ei(-0.0850, -0.3370, 0.7980), Ei(-0.0910, -0.3390, 0.7550), Ei(-0.0900, -0.3000, 0.7150), Ei(-0.0880, -0.2000, 0.7130), Ei(-0.0850, -0.1000, 0.7100), Ei(-0.0880, 0.0100, 0.7150), Ei(-0.0700, 0.1000, 0.7700)]
P.tube(bp, lambda t: 0.0145 - 0.0058 * max(0.0, t - 0.35) / 0.65, M.braid_dusty, 10, 18)
P.clamp(BN + ND * 0.040, ND, 0.0147, "bracket_grey", 0.010, (-0.5, 0.8, 0))
P.done()
PU = L.PURGE_HOSE[0]
P = part("Hose_purge", S, note="purge hose from the charcoal canister valve behind the plenum to the throttle body; the bay file builds the part between the canister and the "
         "right-hand end", faults="Cracked hose: unmetered air and petrol smell; purge valve stuck open: rough idle when hot.")
hose(P, [Ei(*PU), Ei(-0.0100, -0.3700, 0.7700), Ei(-0.0350, -0.3300, 0.7650), Ei(-0.0400, -0.2600, 0.7550), Ei(-0.0420, -0.1500, 0.7500), Ei(-0.0420, -0.0600, 0.7550), Ei(0.0100, -0.0300, 0.8150), Ei(*(TBS @ Vector((TBX - 0.052, 0.026, TBZ - 0.032))))], L.PURGE_HOSE[1], clamps=(0.97,), n=10)
P.done()
P = part("Hose_breather_rear", S, note="thick crankcase ventilation hose from the rear elbow of the cam cover to the branch of the ribbed intake hose (large branch), clamps at both ends",
         faults="Cracked hose or loose clamp = unmetered air behind the air flow sensor and oil mist.")
P.world = True
P.tube([E(0.1530, -0.0295, zl + 0.002), E(0.1500, -0.0290, zl + 0.018), E(0.1470, -0.0240, zl + 0.027), E(0.1455, -0.0050, zl + 0.029)], 0.0135, M.rubber_old, 8, 18)     # moulded elbow on the cover
RBE = Vector((0.0880, 0.0600, 0.8790))            # branch of the bellows, see Bay_L3
hose(P, [E(0.1460, -0.0120, zl + 0.029), E(0.1440, 0.0220, zl + 0.030), (0.1850, 0.0200, 0.8330), (0.1650, 0.0480, 0.8420), (0.1300, 0.0620, 0.8560), (0.1020, 0.0620, 0.8700), RBE], 0.0145, clamps=(0.20, 0.90), n=10, clamp_mat="rust_part")
P.done()
P = part("Hose_breather_small", S, note="thin crankcase ventilation hose (small branch) from the rear elbow of the cam cover in an arc over the plenum to the throttle body nipple",
         faults="Blocked by oil sludge: crankcase pressure at idle. Cracked: unmetered air.")
P.world = True
P.cyl(E(0.1560, -0.0520, zl - 0.006), E(0.1380, -0.0520, zl - 0.002), 0.0050, M.steel_dark)
hose(P, [E(0.1420, -0.0520, zl - 0.003), (0.1740, -0.0980, 0.8150), (0.1720, -0.0960, 0.8350), (0.1700, -0.0900, 0.8600), (0.1590, -0.0800, 0.8800), (0.1430, -0.0620, 0.9000), (0.1160, -0.0410, 0.9120), (0.0850, -0.0200, 0.9180), (0.0640, -0.0060, 0.9200), (0.0560, -0.0100, 0.9210), (0.0620, -0.0240, 0.9190), TBS @ Vector((TBX - 0.009, 0.061, TBZ + 0.061))], 0.0075,
     clamps=(), n=10)
P.done()
P = part("Hose_throttle_heating_1", "Cooling", note="coolant hose from the heating block of the throttle body to the heater hose, behind the intake hose",
         faults="Leak here drips on the engine; coolant smell. An air bubble makes the idle valve stick in frost.")
P.world = True
P.cyl(TBS @ Vector((TBX - 0.010, 0.012, TBZ + 0.034)), (0.0640, -0.0860, 0.9130), 0.0070, M.steel)
hose(P, [(0.0660, -0.0920, 0.9080), (0.0580, -0.0820, 0.9180), (0.0470, -0.0610, 0.9250), (0.0370, -0.0350, 0.9270), (0.0230, -0.0070, 0.9230), (0.0050, 0.0250, 0.9180), (-0.0350, 0.0650, 0.9050), (-0.0620, 0.1000, 0.8700), (-0.0680, 0.1350, 0.7900), (-0.0700, 0.1600, 0.7000), (-0.0750, 0.1780, 0.6150)], 0.0100, clamps=(0.04, 0.97))
P.done()
P = part("Hose_throttle_heating_2", "Cooling", note="coolant hose from the throttle body heating block down to the pump inlet pipe", faults="Leak: coolant loss without a visible puddle.")
P.world = True
P.cyl(TBS @ Vector((TBX + 0.012, 0.040, TBZ + 0.034)), (0.1290, -0.0250, 0.9110), 0.0070, M.steel)
hose(P, [(0.1260, -0.0340, 0.9080), (0.1290, -0.0200, 0.9120), (0.1240, 0.0000, 0.9150), (0.1210, 0.0180, 0.9080), (0.1180, 0.0340, 0.8850), (0.1130, 0.0440, 0.8550), (0.1080, 0.0480, 0.8100), (0.0900, 0.0650, 0.7200), E(0.0400, 0.095, 0.600), E(0.062, 0.088, 0.562)], 0.0100, clamps=(0.045, 0.97))
P.done()

# --- fuel rail
RX, RZ = 0.098, 0.735
P = part("Fuel_rail", S, note="aluminium fuel rail between the plenum and the cam cover, 4 injectors under it, pressure regulator and both fuel hoses at the car's left end",
         faults="Leaking joints = petrol smell. Low pressure (pump, filter, regulator) = stalling under load. Depressurise before undoing.")
ext_y(P, rrect(RX, RZ, 0.024, 0.024, 0.004, 3), -0.262, 0.092, M.alu_rail, 0.001)
for y in (-0.205, -0.020):
    P.box((RX + 0.012, y, RZ - 0.004), (0.026, 0.022, 0.006), M.alu_rail, 0.002)
    P.bolt((RX + 0.018, y, RZ - 0.001), (0, 0, 1), 0.006)
P.cyl((RX, -0.262, RZ), (RX, -0.274, RZ), 0.008, M.plastic_black)
P.cyl((RX, 0.092, RZ), (RX, 0.110, RZ), 0.010, M.steel, seg=6)
P.cyl((RX, 0.108, RZ), (RX, 0.122, RZ), 0.0062, M.steel)
P.done()
for i, y in enumerate(IN_Y, 1):
    P = part(f"Injector_{i}", S, note=f"injector of cylinder {i}, between the rail and the runner, 2-pin connector pointing up to the cam cover",
             faults="Clogged or dripping injector; corroded connector = misfire of the cylinder and warning lamp.")
    a, b = Vector((0.084, y, 0.708)), Vector((RX, y, RZ - 0.008))
    d = (b - a).normalized()
    P.cyl(a - d * 0.006, a + d * 0.008, 0.0065, M.brass)
    P.cyl(a + d * 0.002, b, 0.0095, M.plastic_black)
    connector(P, a + d * 0.014 + Vector((0.010, 0, 0)), (0.55, 0, 0.84), (0, 1, 0), (0.024, 0.015, 0.016), True, 0.014)
    P.done()
P = part("Regulator_pressure_fuel", S, note="diaphragm fuel pressure regulator on the left end of the rail; vacuum pipe on top (torn white hose, see Hose_vacuum_torn), "
         "return line at the bottom; about 3 bar at the rail")
P.box(((RG.x + RX) / 2, RG.y, RG.z + 0.002), (abs(RX - RG.x) + 0.020, 0.034, 0.012), M.alu_plenum, 0.002)
P.lathe(RG + Vector((-0.002, 0, 0.010)), (0, 0, 1), [(0.0, -0.034), (0.013, -0.034), (0.013, 0.0), (0.0175, 0.002), (0.0175, 0.006), (0.0145, 0.008), (0.0145, 0.018), (0.010, 0.022), (0, 0.022)], M.alu_dust, 32)
P.cyl(RG + Vector((-0.002, 0, 0.030)), RG + Vector((0, 0, 0.044)), 0.003, M.steel)
P.cyl(RG + Vector((-0.002, 0, -0.022)), RG + Vector((-0.012, 0.030, -0.034)), 0.0055, M.steel)
P.done()

FE = [(0.0600, 0.3450, 0.7050), (0.0350, 0.3500, 0.6950)]    # unions seen between the airbox and the left tower
P = part("Hose_fuel_supply", S, note="braided fuel hose (3 bar) from the steel pipe at the left of the bulkhead to the end of the rail",
         faults="Cracked or sweating hose: petrol smell, fire risk; date of manufacture is printed on it.")
P.world = True
P.tube([E(RX, 0.120, RZ), E(RX, 0.150, RZ - 0.002), (0.1000, 0.1640, 0.7250), (0.0560, 0.1700, 0.7280), (0.0420, 0.2200, 0.7230), (0.0440, 0.2850, 0.7150), FE[0]], 0.0062, M.braid, 12, 14)
P.cyl(FE[0], (0.0640, 0.3680, 0.7010), 0.0088, M.brass_old, seg=6)
P.cyl((0.0560, 0.3230, 0.7090), FE[0], 0.0076, M.brass_old, seg=20)
P.done()
P = part("Hose_fuel_return", S, note="braided return hose from the pressure regulator to the steel pipe at the left of the bulkhead", faults="Pinched return: rail pressure too high, rich mixture.")
P.world = True
P.tube([E(*(RG + Vector((-0.012, 0.028, -0.033)))), E(0.060, 0.128, 0.682), (0.0560, 0.1500, 0.7000), (0.0360, 0.2200, 0.7180), (0.0150, 0.2700, 0.7190), (0.0100, 0.3150, 0.7120), FE[1]], 0.0062, M.braid, 12, 14)
P.cyl(FE[1], (0.0380, 0.3740, 0.6900), 0.0082, M.brass_old, seg=6)
P.done()
FRAME = None
UNDER = [(-1.86, -0.45, 0.434), (-1.80, -0.53, 0.40), (-1.80, -0.53, 0.20), (-1.74, -0.50, 0.175), (-1.62, -0.40, 0.175), (-0.80, -0.40, 0.175), (-0.37, -0.40, 0.175)]
P = part("Fuel_line", S, EST + "; under the floor as in L2, front end moved to the car's left where the hoses end on the photo",
         "supply pipe from the pump flange along the floor, up in front of the bulkhead and across to the left, then Hose_fuel_supply")
P.tube([(-1.86, -0.33, 0.434)] + UNDER + [(-0.330, -0.40, 0.300), (-0.318, -0.40, 0.482), (-0.318, 0.222, 0.482), (-0.310, 0.280, 0.540), (-0.200, 0.395, 0.580), (-0.080, 0.428, 0.620), (0.035, 0.418, 0.680), (0.0620, 0.390, 0.6985), (0.0640, 0.366, 0.7010)], 0.004, M.steel_dark, 1, 10, False)
P.done()
P = part("Fuel_return_line", S, EST, "return pipe from the regulator to the tank, next to the supply pipe", "Rusted pipe under the floor.")
o = Vector((0, 0.014, 0))
P.tube([(-1.876, -0.36, 0.434), (-1.876, -0.436, 0.434)] + [Vector(p) + o for p in UNDER[1:]] + [(-0.330, -0.386, 0.300), (-0.318, -0.386, 0.468), (-0.318, 0.198, 0.468), (-0.325, 0.280, 0.550), (-0.200, 0.405, 0.596), (-0.080, 0.430, 0.634), (0.015, 0.420, 0.675), (0.0360, 0.396, 0.6880), (0.0380, 0.372, 0.6900)], 0.004, M.steel_dark, 1, 10, False)
P.done()

# =============================================================================
# IGNITION AND ELECTRICS
# =============================================================================
S = "Ignition_Electrics"
FRAME = ENG
PA = PAL                                         # measured: with the lean of the engine the boots point up and forward
for i, y in enumerate(PLUG_Y, 1):
    P = part(f"Spark_plug_{i}", S, note=f"spark plug of cylinder {i} (1 = timing belt side) on the front face of the head, M14x1.25, hexagon 21 mm, gap 1.0-1.1 mm; hidden in "
             "the boot of the HT lead", faults="Fouled plug, wrong gap or oil on the insulator: misfire, engine lamp. Easy to reach on the 8V - start here.")
    b = Vector((0.2680, y, 0.6300))
    P.lathe(b, PA, [(0.0, -0.022), (0.006, -0.022), (0.0068, -0.020), (0.0068, 0), (0.010, 0.001), (0.010, 0.004)], M.steel, 24)
    P.cyl(b + PA * 0.004, b + PA * 0.013, 0.0121, M.steel, seg=6)
    P.lathe(b + PA * 0.013, PA, [(0.0095, 0), (0.0080, 0.004), (0.0052, 0.006), (0.0050, 0.022), (0.0030, 0.023), (0.0030, 0.030), (0, 0.030)], M.label_white, 20)
    P.done()

mxx, myy, mzz = 0.352, 0.046, L.IGNITION_MODULE[2] - 0.008
P = part("Module_ignition", S, note="ignition module (4 HT outlets, two on each side) on a bracket at the front left of the block, 3 bolts; outlets 1-4 and 2-3 share a coil",
         source=PH_EST, faults=OLD["Module_ignition"][1] + " On this car it sits low at the front left where spray from the road reaches it.")
P.box((mxx, myy, mzz), (0.072, 0.078, 0.046), M.module_dust, 0.005)
P.box((mxx, myy, mzz + 0.026), (0.058, 0.060, 0.010), M.module_dust, 0.003)
for j in range(5):
    P.box((mxx - 0.024 + 0.012 * j, myy, mzz + 0.033), (0.003, 0.054, 0.006), M.module_dust, 0.001)
OUT = {}
for (sy, dx), cyl in zip(((-1, 0.020), (-1, -0.012), (1, 0.020), (1, -0.012)), (4, 1, 3, 2)):
    p = Vector((mxx + dx, myy + sy * 0.039, mzz + 0.006))
    P.cyl(p, p + Vector((0, sy * 0.018, 0)), 0.0095, M.module_dust)
    OUT[cyl] = (p + Vector((0, sy * 0.010, 0)), sy)
P.box(Ei(0.366, -0.012, 0.541), (0.024, 0.020, 0.018), M.module_dust, 0.003)
obox(P, Ei(0.366, 0.002, 0.543), (0, 1, 0), (0, 0, 1), (0.020, 0.018, 0.024), M.plug_yellowed, 0.003, 0.001)      # yellowed plug of the loom
P.text("2112-3705010", (mxx + 0.0362, myy, mzz), (1, 0, 0), (0, 0, 1), 0.007, M.label_white, 0.0003)
P.done()
P = part("Bracket_ignition_module", S, note="black cast bracket on the front left corner of the block; carries the module, two long horizontal bolts point to the airbox")
P.box((0.302, 0.046, 0.500), (0.028, 0.066, 0.090), M.steel_dark, 0.004)
for z in (0.560, 0.522):
    hi = z > 0.54                                  # both lugs measured in photo 181910
    a, b_ = (Ei(0.333, 0.012, 0.554), Ei(0.333, 0.076, 0.554)) if hi else (Ei(0.341, 0.004, 0.505), Ei(0.341, 0.089, 0.505))
    P.cyl(a, b_, 0.0125 if hi else 0.0142, M.steel_dark)
    P.bolt(b_, (0, 1, 0), 0.010)
    P.box((a + b_) / 2 - Vector((0.010, 0.014, 0.003)), (0.018, 0.040, 0.016), M.steel_dark, 0.004)
for y in (0.022, 0.070):
    P.box((0.322, y, 0.470), (0.020, 0.012, 0.016), M.steel_dark, 0.002)
P.done()

HOLD = Vector((0.3770, -0.1580, 0.7290))            # comb along the head front, then a second one above the module (car coordinates)
HOLD2 = Vector((0.4080, -0.0300, 0.5700))
PAW = (ENG.to_3x3() @ PA).normalized()
ROUTE = {1: [(0.3790, -0.2800, 0.7060), (0.3805, -0.2200, 0.7110), (0.3770, -0.1600, 0.7140), (0.3640, -0.1210, 0.6900), (0.3500, -0.0880, 0.6620), (0.3620, -0.0560, 0.6500), (0.3920, -0.0400, 0.6200)],
         2: [(0.3735, -0.1900, 0.7350), (0.3770, -0.1580, 0.7360), (0.3620, -0.1200, 0.7120), (0.3480, -0.0880, 0.6830), (0.3600, -0.0520, 0.6680), (0.3980, -0.0340, 0.6250)],
         3: [(0.3600, -0.1050, 0.7000), (0.3470, -0.0860, 0.6730), (0.3580, -0.0530, 0.6590), (0.3940, -0.0370, 0.6220)],
         4: [(0.3740, -0.0190, 0.6880), (0.3870, -0.0170, 0.6400)]}
for i, y in enumerate(PLUG_Y, 1):
    P = part(f"HT_lead_{i}", S, note=f"HT lead module - spark plug {i}, grey-blue, long grey boot on the plug")
    P.world = True
    b = E(0.2680, y, 0.6300) + PAW * 0.014
    e = b + PAW * 0.092
    P.lathe(b, PAW, [(0.0125, 0), (0.0132, 0.004), (0.0120, 0.010), (0.0108, 0.066), (0.0125, 0.070), (0.0125, 0.082), (0.0095, 0.090), (0.0, 0.092)], M.boot_grey if i == 4 else M.plastic_dusty, 24)
    P.ball(e - PAW * 0.010, 0.0122, M.boot_grey if i == 4 else M.plastic_dusty, seg=16)
    o, sy = OUT[i]
    o, ax = E(*o), Vector((0, sy, 0))
    P.lathe(o - ax * 0.002, ax, [(0.0125, 0), (0.0125, 0.012), (0.0095, 0.022), (0.0065, 0.036), (0, 0.036)], M.plastic_dusty, 22)
    k2 = HOLD2 + Vector((0.0, 0.0105 * (i - 2.5), 0.0045 * (i - 2.5)))
    pts = [e - PAW * 0.012] + ([e + PAW * 0.004 + Vector((0.002, 0.010 if i < 4 else 0, 0))] if i != 3 else []) + [Vector(q) for q in ROUTE[i]] + [k2]
    if sy < 0:
        pts += [k2 + Vector((0.004, -0.006, -0.045)), o + Vector((0.012, -0.050, 0.016)), o + ax * 0.043, o + ax * 0.032]
    else:
        pts += [k2 + Vector((0.006, 0.014, -0.045)), o + Vector((0.016, 0.054, 0.022)), o + ax * 0.043, o + ax * 0.032]
    P.tube(pts, 0.0042, M.lead_grey, 10, 12)
    P.done()
P = part("Holder_HT_leads", S, note="two plastic combs that keep the HT leads apart: one along the front of the head, one above the ignition module",
         faults="When the leads lie on each other or on the head, the spark finds its way out in the wet.")
P.world = True
P.box(HOLD + Vector((-0.001, 0, 0.000)), (0.013, 0.008, 0.040), M.boot_grey, 0.002)
P.box(HOLD + Vector((-0.001, 0, 0.0115)), (0.015, 0.010, 0.003), M.boot_grey, 0.001)
P.box(HOLD2 + Vector((0, 0, 0)), (0.012, 0.060, 0.012), M.boot_grey, 0.002, (24, 0, 0))
P.tube([HOLD2 + Vector((-0.002, 0.026, 0.010)), HOLD2 + Vector((-0.020, 0.034, 0.000)), E(0.320, 0.052, 0.558)], 0.003, M.boot_grey, 6, 8)
P.done()

P = part("Sensor_crankshaft", S, f"{VB_CTRL}: in a boss of the block, reads the teeth of the pulley; angle estimated", "inductive crankshaft sensor in the boss of the oil pump housing, "
         "about 1 mm above the 60-2 disc, 2-pin connector")
cy = yp + 0.0145
P.cyl((CX + 0.0685, cy, 0.385), (0.300, cy, 0.385), 0.0085, M.plastic_black)
P.box((0.290, cy + 0.010, 0.385), (0.007, 0.034, 0.016), M.plastic_black, 0.002)
P.bolt((0.2935, cy + 0.021, 0.385), (1, 0, 0), 0.006)
P.done()
P = part("Wire_crankshaft_sensor", S, EST, "cable of the crankshaft sensor with its connector clipped near the alternator bracket", "Chafed cable or oily connector: the engine cuts out without "
         "warning, the rev counter drops to zero.")
P.tube([(0.300, cy, 0.385), (0.314, cy + 0.004, 0.375), (0.320, -0.350, 0.340), (0.322, -0.240, 0.332), (0.324, -0.212, 0.440), (0.326, -0.205, 0.470)], 0.0032, M.wire_black, 10, 10)
connector(P, (0.326, -0.205, 0.470), (0, 0.4, 0.9), (1, 0, 0), (0.028, 0.017, 0.020))
P.done()
P = part("Sensor_camshaft", S, f"8V: in the rear timing cover behind the camshaft pulley - {VB_PHASE}, {VB_CTRL}; whether this 1.5 8V has it is NOT verified (the 1.5 has paired "
         "injection, a phase sensor came for sure with the 1.6 21114)", "Hall phase sensor in the rear timing cover behind the camshaft pulley; possible on a Euro 3 car, look behind the cover")
P.cyl((CAMX - 0.040, -0.311, CAMZ - 0.012), (CAMX - 0.040, -0.329, CAMZ - 0.012), 0.0085, M.plastic_black)
P.box((CAMX - 0.052, -0.3185, CAMZ - 0.012), (0.040, 0.005, 0.016), M.plastic_black, 0.002)
P.bolt((CAMX - 0.064, -0.321, CAMZ - 0.012), (0, -1, 0), 0.006)
P.done()
FRAME = THF
P = part("Sensor_temperature_coolant_fluid", S, f"{VB_CTRL}: on the thermostat housing; exact position estimated", "coolant temperature sensor of the ECU (two wires) in the thermostat housing")
P.cyl((0.184, 0.101, 0.596), (0.170, 0.101, 0.597), 0.0090, M.brass, seg=6)
connector(P, (0.170, 0.101, 0.597), (-1, 0, 0.05), (0, 0, 1), (0.024, 0.015, 0.017), True, 0.012)
P.done()
FRAME = ENG
P = part("Sensor_temperature_gauge", S, PHOTO, "single-wire temperature sender for the gauge, left end of the head just under the cam cover flange", "Gauge shows nothing or full scale; the ECU does not "
         "use this sensor.")
P.cyl((0.252, 0.0965, 0.740), (0.252, 0.110, 0.740), 0.0095, M.steel_dark, seg=6)
P.cyl((0.252, 0.110, 0.740), (0.252, 0.124, 0.740), 0.0065, M.steel_dark)
P.cyl((0.252, 0.124, 0.740), (0.252, 0.130, 0.740), 0.003, M.brass)
P.done()
P = part("Sensor_knock", S, f"{PHOTO}; front wall of the block also per {VB_CTRL}", "knock sensor on the front face of the block between cylinders 2 and 3, just above and beside the breather, wire clip on its "
         "connector")
P.lathe((0.297, -0.090, 0.552), (1, 0, 0), [(0.006, 0), (0.0135, 0), (0.0135, 0.014), (0.006, 0.014)], M.plastic_black, 28, True)
P.bolt((0.311, -0.090, 0.552), (1, 0, 0), 0.008, stud=0.006)
connector(P, (0.304, -0.078, 0.552), (0.1, 1, 0.05), (1, 0, 0), (0.026, 0.015, 0.018), True, 0.012)
P.done()
FRAME = None
P = part("Lambda_probe", S, EST + f"; one sensor before the catalytic converter: {VB_CTRL}", "control oxygen sensor in the upper part of the front pipe behind the engine, cable up to the bulkhead side",
         OLD["Lambda_probe"][1].replace("Low under the car - connector and cable get water from the wheel.", "Hot place behind the engine: cable insulation goes brittle."))
LB, LD = Vector((-0.062, -0.190, 0.372)), Vector((-0.75, -0.45, 0.45)).normalized()
P.cyl(LB + LD * 0.034, LB + LD * 0.046, 0.0125, M.steel, seg=6)
P.lathe(LB + LD * 0.022, LD, [(0.0, 0), (0.009, 0), (0.009, 0.012), (0.0085, 0.024), (0.0085, 0.058), (0.006, 0.064), (0.0, 0.066)], M.steel, 24)
P.tube([LB + LD * 0.086, LB + LD * 0.110, (-0.1150, -0.2550, 0.5200), (-0.1000, -0.2650, 0.6200), (-0.0850, -0.2350, 0.7000)], 0.0035, M.wire_black, 10, 10)
P.done()

P = part("Connector_injector_harness", S, note="black multi-pin connector of the injector harness lying behind the plenum, tied to the brake booster hose; yellow-green sticker, red lock",
         faults="Corroded or half-open connector: injectors drop out together, the engine dies while driving and restarts after wriggling. Undo, dry, spray contacts, press the red lock home.")
P.world = True
CI = Vector((0.0480, -0.1050, 0.0050))            # behind the plenum, photo 181945


def cj(x, y, z):
    return Vector((x, y, z)) + CI


ca = (0.25, 1, 0.05)
obox(P, cj(-0.128, -0.075, 0.795), ca, (0, 0, 1), (0.062, 0.028, 0.034), M.plastic_black, 0.004, 0.0015)
obox(P, cj(-0.136, -0.112, 0.7935), ca, (0, 0, 1), (0.016, 0.031, 0.037), M.plastic_black, 0.004, 0.001)
obox(P, cj(-0.121, -0.044, 0.7965), ca, (0, 0, 1), (0.006, 0.030, 0.030), M.lock_red, 0.003)
obox(P, cj(-0.128, -0.075, 0.8105), (0, 0, 1), (0.25, 1, 0), (0.003, 0.036, 0.022), M.boot_grey, 0.002)
for dx in (-0.005, 0.005):
    obox(P, cj(-0.128 + dx, -0.075, 0.8125), (0, 0, 1), (0.25, 1, 0), (0.0015, 0.024, 0.003), M.plastic_black, 0.001)
obox(P, cj(-0.1430, -0.072, 0.8110), (-0.75, 0.19, 0.63), (0, 0, 1), (0.0040, 0.018, 0.034), M.label_lime, 0.003)
P.corrugated([cj(-0.123, -0.042, 0.796), (-0.0900, -0.1300, 0.7950), (-0.1080, -0.1500, 0.7820), (-0.1130, -0.2000, 0.7750), (-0.1120, -0.2580, 0.7800), (-0.1000, -0.3080, 0.8060), (-0.0720, -0.3380, 0.8430), (-0.0420, -0.3480, 0.8450), (-0.0240, -0.3450, 0.8200), (-0.0100, -0.3480, 0.7950),
              (0.0200, -0.3500, 0.7780), (0.0550, -0.3480, 0.7680), E(0.072, -0.300, 0.748), E(0.080, -0.262, 0.752)], 0.0070, M.loom, 0.0042, 0.0012, 12)
P.corrugated([cj(-0.119, -0.040, 0.797), (-0.0600, -0.1000, 0.7900), (-0.0550, -0.0500, 0.7700), (-0.0650, 0.0100, 0.7500), (-0.0950, 0.0550, 0.7450), (-0.1200, 0.0500, 0.7600)], 0.0070, M.loom, 0.0042, 0.0012, 12)
for o, w in ((-0.004, "wire_pink"), (0.0, "wire_yellow"), (0.004, "wire_green")):        # bare wires at the end of the loom
    P.tube([(-0.0950, -0.3140, 0.8200 + o), (-0.0700, -0.3340 + o, 0.8520 + o * 0.3), (-0.0420, -0.3400 + o, 0.8540 + o * 0.3), (-0.0230, -0.3400 + o, 0.8280)], 0.0013, getattr(M, w), 5, 6)
tie(P, (-0.0600, -0.3260, 0.8310), (0.85, 0.20, 0.45), 0.0190, (-0.2, 0.7, 0.5), 0.05)
tie(P, (-0.0660, -0.3230, 0.8260), (0.85, 0.20, 0.45), 0.0190, (-0.6, 0.6, 0.5), 0.06)
P.done()
P = part("Harness_label_3724", S, PHOTO, "thick loom with the white part-number label (3724...) between the fuel rail and the cam cover; its corrugated branch ends in the plug at the left end of the head",
         "The loom lies on the hot cam cover; look for brittle tubes and chafed wires when sensors drop out together.")
P.world = True
P.tube([E(0.110, -0.110, 0.772), (0.1700, -0.1150, 0.7930), (0.1760, -0.0830, 0.7950), (0.1820, -0.0530, 0.7950), (0.1900, -0.0350, 0.7960)], 0.0105, M.loom, 8, 16)
P.tube([(0.1757, -0.0900, 0.7950), (0.1765, -0.0800, 0.7951), (0.1806, -0.0600, 0.7951), (0.1816, -0.0550, 0.7951)], 0.0110, M.label_old, 6, 18, True, False)
P.text("-3724036", (0.1790, -0.0720, 0.8062), (0.1, 0, 1), (-1, 0.25, 0), 0.0075, M.wire_black, 0.0002)
P.corrugated([(0.1890, -0.0380, 0.7960), (0.1960, -0.0200, 0.7950), (0.2020, 0.0100, 0.7950), (0.2150, 0.0420, 0.7950), (0.2230, 0.0620, 0.7980)], 0.0082, M.loom, 0.0042, 0.0012, 12)
obox(P, (0.2300, 0.0760, 0.7950), (0.35, 0.9, 0), (0, 0, 1), (0.034, 0.024, 0.026), M.plastic_old, 0.004, 0.0015)
for o, w in ((-0.003, "wire_white"), (0.0, "wire_red"), (0.003, "wire_brown")):
    P.tube([(0.2350 + o, 0.0880, 0.7980), (0.2430 + o, 0.0980, 0.8030), (0.2560 + o, 0.1040, 0.7950), (0.2700 + o, 0.1040, 0.7750)], 0.0015, getattr(M, w), 6, 6)
P.corrugated([(0.2650, 0.1040, 0.7820), (0.2850, 0.1050, 0.7500), (0.3050, 0.1060, 0.7050), (0.3250, 0.1040, 0.6400), (0.3420, 0.0980, 0.5900), E(0.340, 0.110, 0.548)], 0.0075, M.loom, 0.0042, 0.0012, 12)
P.done()
FRAME = ENG
P = part("Harness_injectors", S, note="corrugated loom along the fuel rail with branches to the four injectors and on to the thermostat, temperature sensors and ignition module at the left end",
         faults="Chafed on the rail bracket or hardened by heat: misfires or sudden cut-outs that come and go.")
P.corrugated([(0.080, -0.262, 0.752), (0.076, -0.20, 0.754), (0.076, -0.10, 0.754), (0.080, 0.02, 0.757), (0.105, 0.070, 0.757), (0.113, 0.104, 0.722), (0.110, 0.116, 0.660), (0.125, 0.113, 0.600), (0.160, 0.1105, 0.575), (0.200, 0.1105, 0.557),
              (0.250, 0.1105, 0.548), (0.300, 0.128, 0.547), Ei(0.3560, 0.1180, 0.5450), Ei(0.3800, 0.0780, 0.5420), Ei(0.3820, 0.0400, 0.5430), Ei(0.3700, 0.0110, 0.5440)], 0.0060, M.loom, 0.0040, 0.0011, 12)
for x, y, z in ((0.0760, -0.13, 0.754), (0.080, 0.02, 0.757)):
    tie(P, (x, y, z), (0, 1, 0), 0.0062, (0.2, 0.1, 1), 0.022)
P.done()

FRAME = GBF
P = part("Starter", S, PHOTO + "; the rear end shows behind the airbox above the gearbox; exact axis estimated",
         "starter on top of the clutch housing on the bulkhead side, body over the gearbox; reached from above with the airbox off")
SX, SZ = 0.052, 0.487
P.lathe((SX, 0.180, SZ), (0, 1, 0), [(0, 0), (0.036, 0), (0.036, 0.030), (0.033, 0.032)], M.alu_cast, 40)
P.lathe((SX, 0.211, SZ), (0, 1, 0), [(0, 0), (0.0365, 0), (0.0365, 0.085), (0.034, 0.087), (0.034, 0.116), (0.028, 0.121), (0, 0.121)], M.steel_dark, 40)
P.lathe((SX - 0.012, 0.202, SZ + 0.058), (0, 1, 0), [(0, 0), (0.023, 0), (0.023, 0.052), (0.020, 0.056), (0, 0.056)], M.steel_dark, 32)
P.box((SX - 0.006, 0.198, SZ + 0.032), (0.05, 0.034, 0.055), M.alu_cast, 0.006)
for dx in (-0.010, 0.010):
    P.cyl((SX - 0.012 + dx, 0.256, SZ + 0.060), (SX - 0.012 + dx, 0.274, SZ + 0.060), 0.004, M.copper)
    P.cyl((SX - 0.012 + dx, 0.262, SZ + 0.060), (SX - 0.012 + dx, 0.267, SZ + 0.060), 0.0075, M.brass, seg=6)
P.tube([(SX - 0.002, 0.270, SZ + 0.060), (SX + 0.02, 0.29, SZ + 0.070), (SX + 0.075, 0.330, SZ + 0.050), (0.150, 0.385, 0.525)], 0.0065, M.wire_black, 10, 12)
for a in (0.6, 2.5):
    P.cyl((SX + 0.030 * math.cos(a), 0.330, SZ + 0.030 * math.sin(a)), (SX + 0.030 * math.cos(a), 0.336, SZ + 0.030 * math.sin(a)), 0.006, M.steel, seg=6)
P.done()

# =============================================================================
# CLUTCH AND GEARBOX
# =============================================================================
S = "Clutch_Gearbox"
DX, DZ = 0.030, 0.315                            # differential axis (from L2, driveshafts)
bell0 = [(CX, CZ, 0.150), (SX + 0.02, SZ - 0.01, 0.040), (DX + 0.030, DZ, 0.068), (0.302, 0.338, 0.080)]      # the last circle: the bulge at the front seen in photo 181910
bell1 = [(CX, CZ, 0.120), (SX + 0.01, SZ - 0.004, 0.040), (DX + 0.01, DZ, 0.072), (0.302, 0.338, 0.078)]
P = part("Housing_clutch", S, note="cast aluminium clutch housing (bell) with radial ribs, bolted to the block; it also holds the engine side of the differential; starter on its upper rear corner")
hloft(P, [(0.1725, bell1, -0.012), (0.158, bell1, -0.004), (0.125, bell0, -0.007), (0.0815, bell0, -0.006), (0.0812, bell0, 0.006), (0.093, bell0, 0.006), (0.0932, bell0, 0.0), (0.125, bell0, -0.002), (0.160, bell1, 0.004), (0.176, bell1, 0.0), (0.1762, bell1, 0.007), (0.186, bell1, 0.007)], (0.17, 0.385), M.alu_dust, 96)
for i in range(18):
    a = 2 * math.pi * i / 18 + 0.1
    if 2.3 < a < 4.3:
        continue
    P.box((CX + 0.150 * math.cos(a), 0.125, CZ + 0.150 * math.sin(a)), (0.014, 0.066, 0.0045), M.alu_dust, 0.001, (0, -math.degrees(a), 0))
for a in (0.35, 1.15, 1.9, 5.5, 4.75):
    x, z = CX + 0.156 * math.cos(a), CZ + 0.156 * math.sin(a)
    P.cyl((x, 0.0818, z), (x, 0.104, z), 0.0125, M.alu_dust)
    P.bolt((x, 0.104, z), (0, 1, 0), 0.011)
P.lathe((DX, 0.128, DZ), (0, -1, 0), [(0.052, 0), (0.048, 0.030), (0.040, 0.046), (0.022, 0.048)], M.alu_dust, 36)
P.done()
P = part("Plate_clutch_housing", S, EST, "thin steel plate between the block and the clutch housing, closes the bell towards the engine; two dowels", "Bent or missing plate: mud and water get at the flywheel and the friction plate.")
ext_y(P, ray(hull(bell0, 0.005), (0.17, 0.385), 96), 0.0786, 0.0806, M.steel_dark, holes=[circle(CX, CZ, 0.060, 40)])
P.done()
P = part("Friction_disc_clutch", S, bpy.data.objects["Friction_disc_clutch"]["source"])
P.lathe((CX, 0.1095, CZ), (0, 1, 0), [(0.0675, 0), (0.100, 0), (0.100, 0.0032), (0.0675, 0.0032)], M.friction, 60, True)
P.lathe((CX, 0.1138, CZ), (0, 1, 0), [(0.0675, 0), (0.100, 0), (0.100, 0.0032), (0.0675, 0.0032)], M.friction, 60, True)
P.lathe((CX, 0.1125, CZ), (0, 1, 0), [(0.013, -0.006), (0.0185, -0.006), (0.0185, 0), (0.0995, 0), (0.0995, 0.0014), (0.020, 0.0014), (0.020, 0.012), (0.013, 0.012)], M.steel, 60, True)
for i in range(6):
    a = i * math.pi / 3
    d = Vector((-math.sin(a), 0, math.cos(a)))
    q0 = Vector((CX + 0.043 * math.cos(a), 0.1132, CZ + 0.043 * math.sin(a)))
    P.cyl(q0 - d * 0.013, q0 + d * 0.013, 0.0055, M.steel, seg=12)
P.done()
P = part("Pressure_plate_clutch", S, EST, "clutch cover with diaphragm spring, six bolts on the flywheel", "Weak diaphragm spring: clutch slips; worn finger tips: judder, heavy pedal. Replace with the disc and bearing.")
P.lathe((CX, 0.1172, CZ), (0, 1, 0), [(0.066, 0), (0.101, 0), (0.101, 0.010), (0.066, 0.010)], M.iron_brown, 60, True)
P.lathe((CX, 0.1095, CZ), (0, 1, 0), [(0.104, 0), (0.122, 0), (0.122, 0.002), (0.106, 0.002), (0.102, 0.020), (0.072, 0.026), (0.070, 0.024), (0.100, 0.018)], M.steel_dark, 60, True)
for i in range(18):
    a = 2 * math.pi * i / 18
    r0, r1 = 0.078, 0.022
    P.box((CX + 0.050 * math.cos(a), 0.1355, CZ + 0.050 * math.sin(a)), (r0 - r1, 0.0022, 0.0068), M.steel, 0, (0, -math.degrees(a), 0))
P.done()
P = part("Release_bearing_clutch", S, EST, "release bearing on its guide sleeve, pushed by the fork", "Howls when the pedal is pressed: worn bearing.")
P.lathe((CX, 0.139, CZ), (0, 1, 0), [(0.016, 0), (0.030, 0), (0.032, 0.004), (0.032, 0.015), (0.022, 0.017), (0.020, 0.030), (0.016, 0.030)], M.steel, 40, True)
P.done()

gear = [(CX, CZ, 0.072), (0.125, 0.330, 0.072), (DX, DZ, 0.086)]
gear2 = [(CX, CZ, 0.066), (0.125, 0.330, 0.066), (0.058, 0.320, 0.046)]
P = part("Housing_gearbox", S, PH_EST, "aluminium housing of the 5-speed gearbox with ribs, end cover, breather, filler and drain plug; gear oil about 3.3 l")
hloft(P, [(0.1865, bell1, 0.007), (0.196, bell1, 0.007), (0.1962, gear, 0.010), (0.250, gear, 0.004), (0.335, gear, 0.0), (0.350, gear2, 0.0), (0.395, gear2, -0.003), (0.3952, gear2, 0.004), (0.404, gear2, 0.004)], (0.13, 0.35), M.alu_dust, 96)
hloft(P, [(0.4045, gear2[:2], 0.002), (0.412, gear2[:2], 0.002), (0.418, gear2[:2], -0.012), (0.421, gear2[:2], -0.024)], (0.165, 0.355), M.steel_dark, 72)
for y in (0.215, 0.240, 0.265, 0.290, 0.315):
    hloft(P, [(y, gear, 0.010), (y + 0.004, gear, 0.010)], (0.13, 0.35), M.alu_dust, 96)
for x, z, y in ((0.262, 0.425, 0.196), (0.215, 0.463, 0.196), (0.140, 0.455, 0.196), (0.275, 0.350, 0.196), (0.170, 0.262, 0.196), (0.02, 0.231, 0.196)):
    P.cyl((x, 0.187, z), (x, y + 0.012, z), 0.0105, M.alu_dust)
    P.bolt((x, y + 0.012, z), (0, 1, 0), 0.008)
for a in range(8):
    p2 = ray(hull(gear2[:2], -0.004), (0.165, 0.355), 8)[a]
    P.bolt((p2[0], 0.412, p2[1]), (0, 1, 0), 0.006)
P.lathe((DX, 0.330, DZ), (0, 1, 0), [(0.070, 0), (0.058, 0.030), (0.041, 0.056), (0.040, 0.095), (0.022, 0.097)], M.alu_dust, 40)
P.cyl((0.165, 0.30, 0.452), (0.165, 0.30, 0.470), 0.008, M.steel)
P.cyl((0.165, 0.30, 0.468), (0.165, 0.30, 0.480), 0.011, M.plastic_black)
P.lathe((0.19, 0.27, 0.300), (0.3, 0, -1), [(0, 0.013), (0.013, 0.013), (0.013, 0), (0, 0)], M.steel, 6)
P.lathe((0.05, 0.27, 0.224), (0, 0, -1), [(0, 0.012), (0.012, 0.012), (0.012, 0), (0, 0)], M.steel, 6)
P.done()
P = part("Differential", S, OLD["Differential"][1] or EST, "final drive wheel and differential cage inside the housing, lower rear part; its casing carries the speed sensor drive")
P.source = EST
P.lathe((DX, 0.205, DZ), (0, 1, 0), [(0.020, 0), (0.081, 0), (0.081, 0.030), (0.045, 0.032), (0.045, 0.075), (0.020, 0.095)], M.steel, 60, True)
P.done()
P = part("Sensor_speed", "Ignition_Electrics", f"on the gearbox over the differential: {VB_CTRL}; position on the casing estimated", "vehicle speed sensor on top of the differential housing with its connector")
P.cyl((-0.005, 0.315, 0.392), (-0.012, 0.315, 0.416), 0.014, M.alu_cast)
P.cyl((-0.012, 0.315, 0.416), (-0.018, 0.315, 0.440), 0.0145, M.plastic_black)
connector(P, (-0.018, 0.315, 0.438), (-0.2, 0.3, 1), (1, 0, 0), (0.024, 0.018, 0.022))
P.done()
P = part("Switch_reverse", "Ignition_Electrics", EST, "reversing lamp switch screwed into the gearbox, two wires", "Reversing lamps dead: check the plug and this switch first.")
P.cyl((0.243, 0.330, 0.330), (0.256, 0.330, 0.322), 0.011, M.steel, seg=6)
P.cyl((0.256, 0.330, 0.322), (0.272, 0.330, 0.312), 0.009, M.plastic_black)
P.tube([(0.271, 0.330, 0.3125), (0.290, 0.335, 0.310), (0.304, 0.330, 0.390), (0.306, 0.250, 0.475), (0.316, 0.150, 0.520), (0.308, 0.112, 0.543)], 0.003, M.wire_black, 10, 8)
P.done()

FX, FY = 0.122, 0.232
P = part("Release_fork_clutch", S, PHOTO + "; the lever tip shows behind the airbox, the rest estimated", "clutch release fork: shaft goes down into the bell, lever on top pulled by the cable",
         "Worn bush of the fork shaft; play, creaking pedal.")
P.cyl((FX + 0.02, 0.158, 0.425), (FX + 0.02, 0.158, 0.545), 0.009, M.steel_dark)
P.cyl((FX + 0.02, 0.158, 0.500), (FX + 0.02, 0.158, 0.522), 0.015, M.plastic_black)
P.tube([(FX + 0.02, 0.158, 0.540), (FX + 0.005, 0.190, 0.546), (FX - 0.005, FY + 0.005, 0.548)], lambda t: 0.0095 - 0.003 * t, M.steel_dark, 6, 12)
P.box((FX - 0.005, FY + 0.010, 0.548), (0.022, 0.014, 0.012), M.steel_dark, 0.003)
P.done()
P = part("Cable_clutch", S, PH_EST, "clutch cable: threaded end with adjusting nut on the fork lever, sheath held in a bracket on the gearbox, past the brake booster through the bulkhead to the pedal; "
         "adjusted by hand at the lower end")
tp = Vector((FX - 0.005, FY + 0.012, 0.548))
br = Vector((0.074, 0.352, 0.572))
dv = (br - tp).normalized()
YPC = 0.455 - GB_Y                                   # pin of Pedal_clutch at Y 0.455; the whole gearbox group is moved by GB_Y afterwards
P.cyl(tp - dv * 0.020, tp + dv * 0.030, 0.0035, M.steel)
P.cyl(tp - dv * 0.014, tp - dv * 0.007, 0.0075, M.steel, seg=6)
P.cyl(tp - dv * 0.020, tp - dv * 0.0145, 0.0075, M.steel, seg=6)
P.tube([tp + dv * 0.02, br], 0.0015, M.steel, 1, 6, False)
P.extrude(rrect(0, 0, 0.030, 0.034, 0.006), br - dv * 0.003, dv, 0.005, M.steel_dark)
P.tube([br + Vector((0, 0, -0.012)), br + Vector((0.004, 0.002, -0.080)), (0.088, 0.352, 0.400)], 0.007, M.steel_dark, 6, 10)
P.cyl(br - dv * 0.012, br + dv * 0.024, 0.0065, M.steel)
for t in (-0.010, 0.004):
    P.cyl(br + dv * t, br + dv * (t + 0.006), 0.0105, M.steel, seg=6)
P.tube([br + dv * 0.02, (0.045, 0.392, 0.585), (-0.030, 0.415, 0.600), (-0.110, 0.440, 0.598), (-0.150, 0.468, 0.598), (-0.200, 0.502, 0.598), (-0.260, 0.515, 0.602), (-0.340, 0.512, 0.622), (-0.410, 0.500, 0.652), (-0.480, YPC, 0.695), (-0.525, YPC, 0.733)], 0.005, M.rubber_old, 10, 12)
P.tube([(-0.522, YPC, 0.730), (-0.560, YPC, 0.760), (-0.588, YPC, 0.781)], 0.0015, M.steel, 4, 6)
P.cyl((-0.588, YPC - 0.009, 0.781), (-0.588, YPC + 0.009, 0.781), 0.0060, M.steel, seg=16)      # eye on the pin of Pedal_clutch (Interior_L3)
P.done()


def boot(P, x, z, y0, y1, r0, r1, n=6):
    """Rubber CV boot from the joint (r0 at y0) to the shaft (r1 at y1)."""
    s = 1 if y1 > y0 else -1
    ln = abs(y1 - y0)
    prof = [(r0, 0)]
    for i in range(n):
        t = (i + 0.5) / n
        r = r0 + (r1 - r0) * t
        prof += [(r + 0.004, ln * (0.08 + 0.84 * i / n + 0.045)), (r - 0.004, ln * (0.08 + 0.84 * (i + 1) / n))]
    prof += [(r1, ln)]
    P.lathe((x, y0, z), (0, s, 0), prof, M.rubber_old, 36)
    P.clamp((x, y0 + s * 0.003, z), (0, 1, 0), r0, "steel", 0.007)
    P.clamp((x, y1 - s * 0.003, z), (0, 1, 0), r1, "steel", 0.006)


FRAME = None
for side, y_in, y_out in (("left", 0.428 + GB_Y, 0.63), ("right", 0.078 + GB_Y, -0.63)):
    s = 1 if y_out > 0 else -1
    P = part(f"Inner_joint_{side}", S, EST, f"inner CV joint {side} with rubber boot, splined into the differential", "Torn boot: grease flies out, the joint wears. Vibration when accelerating.")
    P.lathe((DX, y_in, DZ), (0, s, 0), [(0, 0), (0.022, 0), (0.022, 0.004), (0.040, 0.010), (0.042, 0.018), (0.042, 0.046), (0.036, 0.050), (0, 0.050)], M.steel_dark, 40)
    ye = y_in + s * 0.050
    boot(P, DX - 0.002, DZ - 0.002, ye - s * 0.002, ye + s * (0.040 if s > 0 else 0.080), 0.037, 0.0145, 4 if s > 0 else 6)
    P.done()
    P = part(f"Driveshaft_{side}", S, EST, f"driveshaft {side}; the right one is longer and runs behind the sump")
    a, b = Vector((DX, y_in + s * 0.045, DZ)), Vector((0.0, y_out - s * 0.030, 0.291))
    P.cyl(a, b, 0.012, M.steel_dark)
    if s < 0:
        m1, m2 = a.lerp(b, 0.45), a.lerp(b, 0.60)
        P.cyl(m1, m2, 0.0155, M.rubber_old)
    P.done()
    P = part(f"Outer_joint_{side}", S, EST, f"outer CV joint {side} at the wheel with rubber boot")
    P.lathe((0.0, y_out, 0.29), (0, -s, 0), [(0, 0), (0.030, 0), (0.043, 0.006), (0.045, 0.014), (0.045, 0.034), (0.040, 0.038), (0, 0.038)], M.steel_dark, 40)
    boot(P, 0.001, 0.2905, y_out - s * 0.037, y_out - s * (0.082 if s > 0 else 0.115), 0.040, 0.0145, 4 if s > 0 else 6)
    P.done()

# =============================================================================
# EXHAUST
# =============================================================================
S = "Exhaust"
COL = Vector((-0.045, -0.162, 0.470))           # car coordinates
COLE = Ei(*COL)
FRAME = ENG
P = part("Exhaust_manifold", S, PHOTO + "; only its position (rear, under the intake) follows from the photo, shape estimated", "cast-iron 4-1 exhaust manifold at the REAR of the head under the intake runners, towards the "
         "bulkhead", "Cracked manifold or blown gasket: ticking when cold, false air ahead of the oxygen sensor = wrong mixture and engine lamp. Radiates heat on the hoses and wires behind the engine.")
for y in EX_Y:
    P.tube([(0.098, y, 0.612), (0.060, y, 0.608), (0.012, y + (COLE.y - y) * 0.15, 0.580), (-0.034, y + (COLE.y - y) * 0.55, 0.520), COLE + Vector((0, (y - COLE.y) * 0.12, 0.012))], lambda t: 0.0185 + 0.002 * t, M.iron_brown, 8, 20)
    ext_x(P, k.round_poly([(y - 0.0215, 0.589), (y + 0.0215, 0.589), (y + 0.0215, 0.635), (y - 0.0215, 0.635)], 0.008, 4), 0.091, 0.101, M.iron_brown, 0.001)
    P.bolt((0.091, y - 0.013, 0.594), (-1, 0, 0), 0.007, M.rust_part)
P.done()
FRAME = None
P = part("Shield_exhaust_manifold", S, EST, "sheet heat shield between the exhaust manifold and the starter/steering side", "Rattles when its bolts rust off.")
P.sheet(lambda u, v: (-0.085 - 0.020 * math.sin(math.pi * v), -0.265 + 0.21 * u, 0.440 + 0.115 * v), 10, 8, M.steel_dark, 0.0012)
P.done()
P = part("Manifold_outlet", S, EST, "collector neck of the manifold, pointing down behind the engine", "")
P.lathe(COL + Vector((0, 0, 0.022)), (0, 0, -1), [(0.0, 0), (0.030, 0.002), (0.034, 0.016), (0.031, 0.040), (0.030, 0.056)], M.iron_brown, 36)
P.done()
P = part("Flange_manifold", S, EST, "flange manifold / front pipe, four studs with self-locking nuts, metal-asbestos gasket", "Blown gasket: chugging noise on acceleration, false air ahead of the oxygen sensor.")
fz = COL.z - 0.034
for z, m in ((fz, M.iron_brown), (fz - 0.011, M.rust_part)):
    ext_z(P, rrect(COL.x, COL.y, 0.088, 0.088, 0.014), z - 0.009, z, m, 0.001)
ext_z(P, rrect(COL.x, COL.y, 0.082, 0.082, 0.014), fz - 0.011, fz - 0.009, M.steel)
for sx in (-1, 1):
    for sy in (-1, 1):
        P.bolt((COL.x + sx * 0.033, COL.y + sy * 0.033, fz - 0.020), (0, 0, -1), 0.008, M.rust_part, stud=0.008)
P.done()
P = part("Front_pipe_Y_pipe", S, EST, "front pipe of the 8V: from the manifold flange straight down behind the engine and the right driveshaft, then rearwards to the catalytic converter through an articulated joint "
         "with a graphite ring and two springs")
P.tube([(COL.x, COL.y, fz - 0.018), (-0.050, -0.160, 0.380), (-0.055, -0.154, 0.320), (-0.068, -0.122, 0.272), (-0.110, -0.040, 0.252), (-0.160, 0.015, 0.250), (-0.215, 0.030, 0.250)], 0.0255, M.rust_pipe, 10, 28)
P.done()
P = part("Lambda_bung", S, EST, "boss for the control oxygen sensor in the upper part of the front pipe", "")
P.cyl(LB - LD * 0.004, LB + LD * 0.034, 0.0135, M.rust_pipe)
P.done()
P = part("Catalyst", S, EST, "catalytic converter under the floor behind the engine (Euro 3) with ribbed shell and heat shield above it")
P.loft([[(x, 0.030 + a, 0.250 + b) for a, b in k.superellipse(w, h, 40, 2.6)] for x, w, h in
        ((-0.232, 0.052, 0.052), (-0.250, 0.056, 0.056), (-0.300, 0.150, 0.105), (-0.330, 0.160, 0.112), (-0.332, 0.168, 0.120), (-0.342, 0.168, 0.120), (-0.344, 0.160, 0.112),
         (-0.556, 0.160, 0.112), (-0.558, 0.168, 0.120), (-0.568, 0.168, 0.120), (-0.570, 0.160, 0.112), (-0.600, 0.150, 0.105), (-0.640, 0.056, 0.056), (-0.655, 0.050, 0.050))], M.rust_pipe, True, 30)
P.sheet(lambda u, v: (-0.31 - 0.28 * u, 0.030 + 0.098 * math.cos(math.pi * v), 0.262 + 0.064 * math.sin(math.pi * v) ** 0.6), 8, 16, M.steel, 0.0010)
P.done()
P = part("Flange_catalyst_front", S, EST, "articulated joint front pipe / catalytic converter: spherical graphite ring, two bolts with springs")
for x in (-0.213, -0.226):
    ext_x(P, hull([(-0.012, 0.250, 0.016), (0.072, 0.250, 0.016), (0.030, 0.250, 0.036)]), x - 0.004, x + 0.004, M.rust_pipe, 0.001)
for y in (-0.012, 0.072):
    P.cyl((-0.250, y, 0.250), (-0.185, y, 0.250), 0.004, M.steel)
    P.tube([(-0.209 + 0.022 * i / 60, y + 0.0075 * math.cos(i * 0.63), 0.250 + 0.0075 * math.sin(i * 0.63)) for i in range(61)], 0.0013, M.steel, 1, 6)
    P.bolt((-0.186, y, 0.250), (1, 0, 0), 0.008)
P.done()
P = part("Flange_catalyst_rear", S, EST, "flange behind the catalytic converter, three bolts")
for x in (-0.656, -0.666):
    P.lathe((x - 0.004, 0.030, 0.250), (1, 0, 0), [(0.020, 0), (0.046, 0), (0.046, 0.008), (0.020, 0.008)], M.rust_pipe, 36, True)
for a in (0.5, 2.6, 4.7):
    P.bolt((-0.652, 0.030 + 0.036 * math.cos(a), 0.250 + 0.036 * math.sin(a)), (1, 0, 0), 0.008, M.rust_pipe)
P.done()
P = part("Resonator", S, EST, "auxiliary silencer (resonator) with folded end caps")
P.lathe((-1.205, 0.050, 0.250), (-1, 0, 0), [(0.0225, 0), (0.0235, 0.018), (0.052, 0.030), (0.060, 0.032), (0.0615, 0.040), (0.058, 0.042), (0.058, 0.388), (0.0615, 0.390), (0.060, 0.398), (0.052, 0.400), (0.0235, 0.412), (0.0225, 0.430)], M.rust_pipe, 48)
P.done()
P = part("Rear_silencer", S, EST + "; side confirmed by the tailpipe on the photo", "rear silencer at the car's left rear, oval shell with folded ends")
P.loft([[(x, 0.350 + a, 0.280 + b) for a, b in k.superellipse(w, h, 48, 2.5)] for x, w, h in
        ((-2.725, 0.050, 0.050), (-2.730, 0.205, 0.165), (-2.733, 0.222, 0.180), (-2.742, 0.222, 0.180), (-2.744, 0.212, 0.170), (-2.850, 0.212, 0.170), (-2.852, 0.218, 0.176), (-2.862, 0.218, 0.176),
         (-2.864, 0.212, 0.170), (-3.000, 0.212, 0.170), (-3.002, 0.218, 0.176), (-3.012, 0.218, 0.176), (-3.014, 0.212, 0.170), (-3.116, 0.212, 0.170), (-3.118, 0.222, 0.180), (-3.127, 0.222, 0.180),
         (-3.130, 0.205, 0.165), (-3.134, 0.050, 0.050))], M.rust_pipe, True, 30)
P.done()
P = part("Tailpipe", S, PHOTO, "tailpipe at the car's left rear, about 0.42 m from the centre line, slightly drooping, ends just under the rear bumper", "")
P.tube([(-3.128, 0.385, 0.262), (-3.190, 0.405, 0.255), (-3.250, 0.418, 0.232), (-3.335, 0.420, 0.196)], 0.0215, M.rust_pipe, 8, 24, True, False)
P.tube([(-3.335, 0.420, 0.196), (-3.250, 0.418, 0.232)], 0.0195, M.steel_dark, 1, 24, False)
P.done()
for n, x, y, z in (("Hanger_front", -0.75, 0.03, 0.32), ("Hanger_resonator", -1.65, 0.05, 0.32), ("Hanger_silencer_front", -2.80, 0.35, 0.40), ("Hanger_silencer_rear", -3.10, 0.35, 0.40)):
    P = part(n, S, EST)
    P.extrude(k.round_poly([(-0.024, -0.014), (0.024, -0.014), (0.024, 0.014), (-0.024, 0.014)], 0.012, 6), (x - 0.008, y, z), (1, 0, 0), 0.016, M.rubber_old, bevel=0.002)
    for dz in (0.014, -0.014):
        P.cyl((x - 0.020, y, z + dz), (x + 0.020, y, z + dz), 0.0045, M.steel_dark, seg=12)
    pr = {"Hanger_front": 0.272, "Hanger_resonator": 0.268}.get(n, 0.360)
    P.tube([(x + 0.018, y, z - 0.014), (x + 0.018, y, pr)], 0.0045, M.steel_dark, 1, 10, False)
    P.done()

# --- carried-over parts: realistic materials instead of the system colours ---------------------------
FRAME = None
for nm in ("Filler_neck", "Cap_tank"):
    src = bpy.data.objects[nm]
    n0, f0 = OLD[nm]
    P = part(nm, "Fuel_Intake", EST, n0.split("; the last")[0] + ("" if nm == "Cap_tank" else "; ends behind the flap of Body_L3 (route estimated)"), f0)
    if nm == "Filler_neck":
        P.tube([(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446), (-2.065, -0.676, 0.482), (-2.125, -0.695, 0.525), (-2.191, -0.708, 0.570), (-2.263, -0.717, 0.611),
                (-2.341, -0.715, 0.648), (-2.425, -0.713, 0.680), (-2.517, -0.712, 0.709), (-2.610, -0.706, 0.740), (-2.690, -0.690, 0.775), (-2.728, -0.700, 0.792), (-2.734, -0.735, 0.795)], 0.022, M.rubber, 6, 20)
    else:
        P.lathe((-2.734, -0.734, 0.795), (0, -1, 0), [(0, 0), (0.033, 0), (0.035, 0.003), (0.035, 0.012), (0.032, 0.015), (0, 0.015)], M.plastic_black, 40)
        P.box((-2.734, -0.7530, 0.795), (0.052, 0.012, 0.010), M.plastic_black, 0.003)
    P.done()
LOOK = {"Fuel_tank": "steel_dark", "Fuel_pump": "plastic_black", "Fuel_filter": "steel", "Fuse_housing": "plastic_grey", "Link_shift": "steel_dark",
        "Middle_pipe_front": "rust_pipe", "Middle_pipe_rear": "rust_pipe", "Resonator_weld": "steel", "Lambda_probe_after_catalyst": "steel"}
for n, m in LOOK.items():
    ob = bpy.data.objects[n]
    ob.data.materials.clear()
    ob.data.materials.append(getattr(M, m))
for ob in bpy.data.objects:                       # texts carried over from L2 that speak about the 16V
    for key in ("note", "faults", "source"):
        if ob.get(key) and ob.get("level", 0) < 3:
            ob[key] = ob[key].replace("(2112)", "").replace("on the 2112 ", "")
KEEP_L2 = {"Control_unit_ECU", "Immobiliser_APS", "Connector_immobiliser", "Relay_control_system", "Wire_K_Line", "Harness_control_unit"}

bpy.context.view_layer.update()
new = [o for o in bpy.data.objects if o.get("level") == 3]
print("L3 objects", len(new), "all", len(bpy.data.objects), "verts", sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH"))
print("L2 left:", [o.name for o in bpy.data.objects if o.get("level", 0) < 3])
if "check" in sys.argv:
    for f, cols in ((next(f for f in ("Chassis_L3.blend", "Chassis_L2.blend") if os.path.exists(os.path.join(k.ROOT, "parts", f))), ["Front_axle", "Rear_axle", "Steering", "Brakes"]), ("Bay_L3.blend", SYSTEMS + ["Body", "Brakes", "Immobiliser"]), (next(f for f in ("Body_L3.blend", "Body_L2.blend") if os.path.exists(os.path.join(k.ROOT, "parts", f))), ["Body"])):
        if os.path.exists(os.path.join(k.ROOT, "parts", f)):
            k.load(f, cols, context=True)
    bpy.context.view_layer.update()
    for n, a, b in k.overlaps():
        print("OVL", n, a, "|", b)
sys.stdout.flush()
if "save" in sys.argv or "views" not in sys.argv:
    k.save("Powertrain_L3.blend")
OUT_DIR = next((a[4:] for a in sys.argv if a.startswith("out=")), None)
import photo_cameras as pc  # noqa: E402
VIEWS = {"": pc.view("181910"),
         "_right": ((0.75, -0.95, 1.35), (0.24, -0.24, 0.62), 40, (-0.75, 0.35, 0.4)),
         "_front": ((1.35, -0.45, 0.80), (0.22, -0.12, 0.56), 45, None),
         "_plenum": ((-0.42, -0.42, 1.25), (0.08, -0.12, 0.78), 40, None),
         "_rear": ((-1.05, -0.55, 0.45), (0.10, -0.02, 0.52), 40, None),
         "_left": ((0.45, 1.25, 1.05), (0.10, 0.14, 0.52), 42, None),
         "_underside": ((0.75, -0.80, -0.55), (0.05, 0.02, 0.38), 38, None)}
if "views" in sys.argv:
    k.drop_context()
    only = next((a[5:].split(",") for a in sys.argv if a.startswith("only=")), None)
    for nm, (eye, tgt, lens, up) in VIEWS.items():
        if only and (nm or "main") not in only:
            continue
        k.render(os.path.join(OUT_DIR, f"PT{nm}.png") if OUT_DIR else f"Powertrain_L3{nm}.png", eye, tgt, lens, (1000, 750), up=up, hide=tuple(KEEP_L2))      # L2 leftovers, replaced by Immobiliser_L3

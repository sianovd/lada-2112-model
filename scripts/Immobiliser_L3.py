"""Level 3 immobiliser, ECU, relay block, diagnostic socket and the wiring between them (add-on, see assemble.py).

Facts (pin numbers, order of parts, fasteners) come from reference/immobiliser.md; marks such as [T] or [V-IP]
below are the sources listed there. Positions and sizes are estimates fitted to the workshop pictures of the
2110 family (vazbook.ru 1602, 1607, 1608, 2601-2603) and into the console space of Interior_L3. NOTHING here has been
measured on the real car.

The K-line is drawn in one magenta colour, the bridge in bright green, whatever the real wire colours are.

Run:  blender -b --factory-startup --python scripts/Immobiliser_L3.py [-- --no-check]
Out:  parts/Immobiliser_L3.blend; prints collisions. The labelled pictures come from Immobiliser_steps.py.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as c  # noqa: E402
import kit as k  # noqa: E402

V = Vector
S = "Immobiliser"
REF = "L3 reference/immobiliser.md"
FIT = "; position and size estimated from workshop pictures of the 2110 family, not verified on the car"

c.reset_scene()


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def glow(name, rgb, strength):
    m = k.add_material(name, (*rgb, 1), 0, 0.45)
    bsdf(m).inputs["Emission Color"].default_value = (*rgb, 1)
    bsdf(m).inputs["Emission Strength"].default_value = strength
    return m


glow("kline", (1.0, 0.0, 0.38), 0.45)            # K-line, ECU 55 -> 18 | 9 -> OBD 7
glow("bridge", (0.25, 1.0, 0.02), 0.40)          # the repair bridge 9-18
glow("mark_white", (0.90, 0.90, 0.88), 0.35)
glow("led_red", (1.0, 0.03, 0.02), 1.5)
k.add_material("zinc_yellow", (0.62, 0.50, 0.20, 1), 0.75, 0.38)
k.add_material("console", (0.075, 0.080, 0.086, 1), 0, 0.75)
k.add_material("console_dark", (0.030, 0.031, 0.034, 1), 0, 0.8)
k.add_material("plug_black", (0.030, 0.030, 0.034, 1), 0, 0.42)
k.add_material("cavity", (0.004, 0.004, 0.004, 1), 0, 0.9)
k.add_material("carpet_grey", (0.050, 0.050, 0.054, 1), 0, 0.98)
k.add_material("key_red", (0.70, 0.02, 0.015, 1), 0, 0.35)
k.add_material("fuse_75", (0.38, 0.07, 0.03, 1), 0, 0.25)
k.add_material("fuse_15", (0.03, 0.22, 0.70, 1), 0, 0.25)
k.add_material("tin", (0.72, 0.72, 0.70, 1), 0.9, 0.3)
k.add_material("chip", (0.015, 0.015, 0.017, 1), 0, 0.4)
k.add_material("chip_mark", (0.95, 0.55, 0.02, 1), 0, 0.4)
k.add_material("tape", (0.020, 0.020, 0.023, 1), 0, 0.55)
k.add_material("cream", (0.70, 0.66, 0.52, 1), 0, 0.5)


def part(name, note, faults="", source=REF + FIT):
    return k.Part(name, S, 3, source, note, faults)


def hw(z):
    """Outer half-width of the console at height z: narrow under the centre stack, wide at the tunnel."""
    pts = [(0.385, 0.175), (0.700, 0.147), (0.800, 0.141)]
    for (za, a), (zb, b) in zip(pts, pts[1:]):
        if z <= zb:
            return a + (b - a) * (z - za) / (zb - za)
    return pts[-1][1]


def rear_x(z):
    """X of the rear panel of the console (faces the gear lever, whose boot frame ends at X -0.818)."""
    return -0.810 if z < 0.47 else -0.810 - 0.130 * (z - 0.47) / 0.33


def rect(u, v, w, h, r=0.002, n=3):
    return k.round_poly([(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)], r, n)


def ring(x, z, r=0.0028, n=12):
    return [(x + r * math.cos(2 * math.pi * i / n), z + r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def side_normal(s):
    return V((0, s, (0.175 - 0.147) / 0.315)).normalized()


def side_plate(P, s, xz, thick, mat, holes=(), out=0.0, bevel=0.0):
    """Plate in the sloping side plane of the console; s = +1 left, -1 right. xz = outline [(x, z)], out = offset."""
    n = side_normal(s)
    up = (V((0, 0, 1)) - n * n.z).normalized()
    o = V((0, s * hw(0.550), 0.550)) + n * out
    conv = lambda pts: [((z - 0.550) / up.z, s * x) for x, z in pts]
    P.extrude(conv(xz), o, n, thick, mat, up, bevel, [conv(h) for h in holes])


def side_pt(s, x, z, out=0.0):
    return V((x, s * hw(z), z)) + side_normal(s) * out


# =================================================================================================
# CONSOLE: side trims with their screws, frame, carpet, heater, brackets
# =================================================================================================
SLOTS = [k.round_poly([(-0.755 + 0.004 * i, 0.437 - 0.011 * i), (-0.690 + 0.001 * i, 0.437 - 0.011 * i),
                       (-0.690 + 0.001 * i, 0.4325 - 0.011 * i), (-0.755 + 0.004 * i, 0.4325 - 0.011 * i)], 0.002, 2)
         for i in range(4)]
RIGHT_SCREWS = {1: (-0.876, 0.655), 2: (-0.828, 0.500), 3: (-0.594, 0.680)}
LEFT_SCREWS = {1: (-0.876, 0.655), 2: (-0.828, 0.500)}
EDGE = [(rear_x(0.698) + 0.004, 0.698), (rear_x(0.47) + 0.004, 0.470), (-0.806, 0.388)]

for s, nm, screws, front in ((-1, "right", RIGHT_SCREWS, [(-0.655, 0.388), (-0.615, 0.470), (-0.590, 0.580), (-0.578, 0.660), (-0.580, 0.698)]),
                             (1, "left", LEFT_SCREWS, [(-0.600, 0.388), (-0.560, 0.480), (-0.548, 0.600), (-0.548, 0.698)])):
    fasten = ("held by 3 screws: two in the rear edge by the gear lever, one at the upper front corner under the dash ledge "
              "(slotted in the manual, may be Phillips)" if s < 0 else
              "held by 2 Phillips screws in the rear edge; the front hooks onto the bracket, so slide the trim BACKWARDS to free it")
    P = part(f"Console_side_{nm}", f"{nm} side trim of the centre console; {fasten} [V-IP]. "
             + ("Take this one off first: ECU, immobiliser and relays are behind it." if s < 0 else
                "Only needs to come off for access from the driver's side."),
             "Brittle plastic, torn-out screw holes. Hidden wiring right behind it: do not use long screws.")
    side_plate(P, s, k.round_poly(EDGE + front, 0.006, 3), 0.0028, "console", SLOTS + [ring(x, z) for x, z in screws.values()])
    # raised border along the rear edge, where the screws sit
    side_plate(P, s, k.round_poly([(-0.8955, 0.692), (-0.8895, 0.692), (-0.8000, 0.470), (-0.8000, 0.392), (-0.8050, 0.392), (-0.8050, 0.472)], 0.001, 2),
               0.0015, "console", (), 0.0024)
    if s > 0:
        for z in (0.60, 0.66):                       # front hooks
            P.box(side_pt(s, -0.539, z), (0.018, 0.0025, 0.012), "console", 0.0005)
    P.done()
    for i, (x, z) in screws.items():
        n = side_normal(s)
        q = side_pt(s, x, z, 0.0042 if i < 3 else 0.0030)
        P = part(f"Screw_console_{nm}_{i}", f"screw {i} of {len(screws)} of the {nm} console trim, self-tapping, about 4 mm (size estimated)",
                 "Often missing or replaced by a different screw.")
        P.lathe(q, n, [(0.0052, 0), (0.0050, 0.0010), (0.0036, 0.0021), (0, 0.0025)], "steel", 24)
        P.cyl(q, q - n * 0.013, 0.0019, "steel", seg=10)
        fr = k.frame(n)
        for ax in (0, 1):
            d, w = fr.col[ax], fr.col[1 - ax]
            P.loft([[q + n * h + d * a + w * b for a, b in ((-0.0032, -0.0004), (0.0032, -0.0004), (0.0032, 0.0004), (-0.0032, 0.0004))]
                    for h in (0.0014, 0.00262)], "cavity")
        P.done()

P = part("Console_frame", "fixed rear part of the centre console under the centre stack: radio niche, open pocket, ashtray, cigarette lighter. The side trims screw into "
         "its edges. The slotted cheeks above the trims stay on the car. Layout of the niches estimated",
         "Loose screws let the console creak.")


def strip(z0, z1, y0, y1, t=0.003, mat="console"):
    """Piece of the leaning rear panel between two heights; y given as value or 'L'/'R' for the console edge."""
    e = lambda y, z: y if not isinstance(y, str) else (hw(z) - 0.001) * (1 if y == "L" else -1)
    zs = [z0] + ([0.47] if z0 < 0.47 < z1 else []) + [z1]
    P.loft([[V((rear_x(z) + a, e(y, z), z)) for a, y in ((0, y0), (0, y1), (t, y1), (t, y0))] for z in zs], mat, sharp=20)


NICHE, POCKET = (0.722, 0.776, 0.091), (0.600, 0.690, 0.100)      # z from, z to, half-width
strip(0.403, 0.600, "R", "L")
for z0, z1, w in (NICHE, POCKET):
    strip(z0, z1, "R", -w)
    strip(z0, z1, w, "L")
strip(0.690, 0.722, "R", "L")
strip(0.776, 0.798, "R", "L")
for z0, z1, w, depth in ((*NICHE, 0.100), (*POCKET, 0.036)):      # boxes behind the two openings
    xa, xb = rear_x(z0), rear_x(z1)
    xd = xa + depth
    for ya, yb in ((-w - 0.0015, -w), (w, w + 0.0015)):
        P.loft([[V((xa, y, z0)), V((xd, y, z0)), V((xd, y, z1)), V((xb, y, z1))] for y in (ya, yb)], "console_dark", sharp=20)
    P.box(((xa + xd) / 2, 0, z0 - 0.0008), (xd - xa, 2 * w, 0.0015), "console_dark")
    P.box(((xb + xd) / 2, 0, z1 + 0.0008), (xd - xb, 2 * w, 0.0015), "console_dark")
    P.box((xd, 0, (z0 + z1) / 2), (0.0015, 2 * w + 0.003, z1 - z0 + 0.003), "console_dark")
for s in (1, -1):                                   # screw flanges
    P.loft([[V((rear_x(z) + a, s * (hw(z) - b), z)) for a, b in ((0.003, 0.0025), (0.030, 0.0025), (0.030, 0.0045), (0.003, 0.0045))]
            for z in (0.420, 0.47, 0.698)], "console_dark", sharp=20)
    # slotted cheek above the trim (wires leave on the left in front of it)
    x1 = -0.600 if s < 0 else -0.710
    holes = [k.round_poly([(0.028 + 0.0085 * i, s * -0.865), (0.028 + 0.0085 * i, s * -0.735), (0.0315 + 0.0085 * i, s * -0.735),
                           (0.0315 + 0.0085 * i, s * -0.865)], 0.0015, 2) for i in range(6)]
    P.extrude([(0.0, s * (rear_x(0.70) + 0.004)), (0.0, s * x1), (0.097, s * x1), (0.097, s * (rear_x(0.797) + 0.004))],
              (0, s * 0.1385, 0.701), (0, s, 0), 0.0025, "console", (0, 0, 1), 0, holes)
# ashtray (left) and cigarette lighter (right) under the pocket
tilt = -math.degrees(math.atan2(0.130, 0.33))
xm = rear_x(0.562)
P.box((xm - 0.001, 0.050, 0.562), (0.0060, 0.1000, 0.0400), "plastic_black", 0.0015, rot=(0, tilt, 0))
P.box((xm - 0.0055, 0.050, 0.5735), (0.0050, 0.0300, 0.0050), "plastic_grey", 0.0010, rot=(0, tilt, 0))
nl = V((-0.33, 0, -0.130)).normalized()
P.lathe(V((xm, -0.045, 0.562)) - nl * 0.022, nl, [(0.0105, 0), (0.0105, 0.0230), (0.0145, 0.0230), (0.0145, 0.0255), (0.0105, 0.0265), (0.0100, 0.0330), (0.0085, 0.0345), (0, 0.0345)], "plastic_black", 28)
P.done()
P = part("Radio_blank", "blanking lid of the radio niche (DIN opening 182 x 53 mm). Which radio, if any, the car has is not known; with a radio fitted its plugs hang behind here",
         "Home-made radio wiring spliced into the harness near the immobiliser.")
P.box((rear_x(0.749) + 0.0015, 0, 0.749), (0.0030, 0.1790, 0.0560), "plastic_black", 0.0010, rot=(0, tilt, 0))
P.done()

P = part("Carpet_edge", "edge of the carpet on the tunnel under the console; lift it to look for wetness and for connectors lying below",
         "Wet or stained carpet here = heater or windscreen leak onto the ECU and the relay block.")
P.sheet(lambda u, v: V((-0.803 + 0.268 * u, -0.168 + 0.336 * v, 0.3985)), 8, 8, "carpet_grey", 0.0025)
for s in (1, -1):
    P.tube([(-0.803, s * 0.1675, 0.3995), (-0.70, s * 0.1675, 0.3995), (-0.535, s * 0.1675, 0.3995)], 0.0035, "carpet_grey", 2, 8)
P.done()

P = part("Heater_unit_lower", "lower part of the heater housing with the foot outlets, simplified outline (behind the ECU, seen from the cabin)",
         "Heater core or its hose joints leak: sweet smell, misted screen, wet carpet. That the drips reach the ECU, relays and the "
         "immobiliser plug is an INFERENCE from the position, not a documented fact for this car.")
P.loft([[V((x, y, z)) for x, y in ((-0.548 - 0.02 * t, 0.004), (-0.548 - 0.02 * t, 0.122), (-0.612, 0.122), (-0.622, 0.105), (-0.622, 0.022), (-0.612, 0.004))]
        for t, z in ((0, 0.600), (0.5, 0.700), (1.0, 0.790))], "plastic_grey", sharp=25)
P.box((-0.590, 0.063, 0.604), (0.060, 0.106, 0.016), "plastic_grey", 0.002)
P.box((-0.594, 0.063, 0.690), (0.060, 0.122, 0.004), "plastic_black")
P.done()
P = part("Duct_rear_footwell", "air duct from the heater to the rear footwell; its open rectangular mouth is visible beside the relay block when the "
         "right trim is off (as in vazbook picture 2602)", "Loose joint blows warm damp air onto the connectors.")
rc = lambda c0, a, b, w, h: [V(c0) + V(a) * u + V(b) * v for u, v in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
P.loft([rc((-0.590, 0.070, 0.597), (0, 1, 0), (1, 0, 0), 0.050, 0.040), rc((-0.592, 0.070, 0.500), (0, 1, 0), (1, 0, 0), 0.050, 0.040),
        rc((-0.612, 0.070, 0.440), (0, 1, 0), (0.75, 0, 0.66), 0.050, 0.044), rc((-0.660, 0.070, 0.4255), (0, 1, 0), (0, 0, 1), 0.050, 0.040),
        rc((-0.771, 0.070, 0.4255), (0, 1, 0), (0, 0, 1), 0.050, 0.040)], "plastic_black", sharp=30)
P.loft([rc((-0.785, 0.095, 0.4255), (1, 0, 0), (0, 0, 1), 0.030, 0.040), rc((-0.785, -0.146, 0.4255), (1, 0, 0), (0, 0, 1), 0.030, 0.040)], "plastic_black", sharp=30)
P.box((-0.785, -0.1463, 0.4255), (0.026, 0.001, 0.036), "cavity")
P.done()

P = part("Heater_hoses_leak_zone", "coolant pipes of the heater core at the bulkhead, about above the ECU. Position indicative only: this shows WHERE TO LOOK for "
         "coolant, not the exact hose route",
         "LEAK HAZARD (inference): drips run down towards the ECU plug, the immobiliser plug and the relays. Look for white or green deposits.")
for y in (0.030, 0.062):
    P.tube([(-0.470, y, 0.735), (-0.500, y, 0.735), (-0.560, y, 0.735)], 0.0085, "rubber", 4, 14)
P.done()

for s, nm in ((1, "left"), (-1, "right")):
    P = part(f"Console_bracket_{nm}", f"{nm} steel bracket between dash and tunnel; the dash is held to it by a 10 mm nut [V-IP]")
    P.box((-0.665, s * 0.1335, 0.756), (0.022, 0.0020, 0.082), "zinc_yellow", 0.0005)
    P.box((-0.665, s * 0.1265, 0.7155), (0.022, 0.016, 0.0020), "zinc_yellow", 0.0005)
    if s < 0:
        P.bolt((-0.665, s * 0.1345, 0.745), (0, s, 0), 0.0035, "steel", 0.007)
    P.done()

P = part("Ground_point_console", "ground point on the left console bracket: a 10 mm nut clamps the ring terminals of three ground wires [V-IP]. That the immobiliser "
         "and ECU grounds end here is an INFERENCE; on the diagram the ground point is only called G2",
         "Loose or corroded nut: random faults of immobiliser, ECU and tester. Clean to bare metal, tighten.")
GP = V((-0.665, 0.1310, 0.745))
for i, a in enumerate((200, 235, 270)):
    d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
    y = GP.y - 0.0012 * i
    P.lathe((GP.x, y - 0.0009, GP.z), (0, 1, 0), [(0.0032, 0), (0.0055, 0), (0.0055, 0.0009), (0.0032, 0.0009)], "tin", 20, True)
    P.cyl(V((GP.x, y - 0.0005, GP.z)) + d * 0.005, V((GP.x, y - 0.0005, GP.z)) + d * 0.014, 0.0016, "tin", seg=10)
P.bolt((GP.x, GP.y - 0.0036, GP.z), (0, -1, 0), 0.006, "steel", 0.010, stud=0.004)
for a in (235, 270):
    d = V((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
    q = V((GP.x, GP.y - 0.0020, GP.z))
    P.tube([q + d * 0.013, q + d * 0.022 + V((0, -0.006, 0)), q + d * 0.036 + V((0, -0.022, -0.004))], 0.0011, "wire_brown", 6, 8)
P.done()

# =================================================================================================
# ECU with its bracket, plug and lock
# =================================================================================================
EX0, EX1, EY0, EY1, EZ0 = -0.797, -0.622, -0.112, 0.028, 0.497      # case without flanges
EXC, EYC = (EX0 + EX1) / 2, (EY0 + EY1) / 2
STUDS = [(-0.757, 0.4745), (-0.663, 0.4745)]

P = part("Bracket_ECU_steel", "yellow zinc-plated steel bracket on the tunnel: two studs for the ECU tray, relay block hangs below (vazbook pictures 2601, 2602)",
         "Rust from a leaking heater.")
P.box((-0.710, -0.062, 0.4895), (0.200, 0.124, 0.0020), "zinc_yellow", 0.0005)
P.box((-0.710, -0.1245, 0.4770), (0.200, 0.0020, 0.0270), "zinc_yellow", 0.0005)
P.box((-0.614, -0.030, 0.4450), (0.0020, 0.030, 0.0890), "zinc_yellow", 0.0004)
P.box((-0.604, -0.030, 0.4025), (0.022, 0.030, 0.0020), "zinc_yellow", 0.0004)
P.bolt((-0.602, -0.030, 0.4035), (0, 0, 1), 0.006)
P.box((-0.757, 0.0, 0.4675), (0.0020, 0.030, 0.043), "zinc_yellow", 0.0004)
for x, z in STUDS:
    P.cyl((x, -0.1245, z), (x, -0.1425, z), 0.0030, "steel", seg=14)
P.done()

for i, (x, z) in enumerate(STUDS, 1):
    P = part(f"Nut_ECU_{i}", "nut of the ECU tray, 10 mm spanner [V-ECU]. Loosen it, do not lose it; then push the ECU forward so that the slots of the tray leave the studs")
    P.lathe((x, -0.1310, z), (0, -1, 0), [(0.0032, 0), (0.0078, 0), (0.0078, 0.0010), (0.0032, 0.0010)], "steel", 24, True)
    P.extrude(ring(0, 0, 0.010 / math.sqrt(3), 6), (x, -0.1320, z), (0, -1, 0), 0.0050, "steel", (0, 0, 1), 0, [ring(0, 0, 0.0031)])
    P.done()

P = part("Bracket_ECU_plastic", "black plastic tray under the ECU, 4 bolts M6 (10 mm) hold the ECU on it; two slotted ears slip over the studs of the steel bracket [V-ECU]",
         "Broken ears: the ECU rattles.")
P.box((-0.7095, -0.045, 0.4930), (0.199, 0.150, 0.0030), "plastic_black", 0.0008)
for s in (-1, 1):
    for y in (-0.060, 0.022):
        P.box((EXC + s * 0.1000, y, 0.4985), (0.0030, 0.014, 0.011), "plastic_black", 0.0005)
for x, z in STUDS:                                   # ear with a slot open towards the rear of the car
    pts = [(-0.0145, 0.0195), (-0.0145, 0.0035), (0.0000, 0.0035), (0.0025, 0.0025), (0.0036, 0.0), (0.0025, -0.0025), (0.0, -0.0035), (-0.0145, -0.0035),
           (-0.0145, -0.0090), (0.0145, -0.0090), (0.0185, 0.0195)]
    P.extrude([(v, -u) for u, v in pts], (x, -0.1280, z), (0, -1, 0), 0.0030, "plastic_black", (0, 0, 1))
P.box((-0.7095, -0.1240, 0.4930), (0.130, 0.0120, 0.0028), "plastic_black", 0.0006)
P.done()

P = part("Control_unit_ECU", "engine control unit Bosch MP7.0H (expected VAZ number 2111-1411020-50, 1.5 l 8V, Euro 3): cast tray with a pressed lid. The label text here "
         "is a placeholder: read and photograph the real one. It never needs to come out just for diagnostics",
         "Coolant or water in the plug, oxidised pins. Not a cause of 'no communication' until the K-line through the immobiliser plug, power and ground "
         "have been checked. Battery off before the plug is pulled.")
CASE = lambda w, w2, z: [V((EXC + x * w, EYC + y * w2, z)) for x, y in k.superellipse(0.175, 0.140, 40, 14)]
P.loft([CASE(*q) for q in ((0.965, 0.955, EZ0), (0.975, 0.97, EZ0 + 0.002), (0.985, 0.985, EZ0 + 0.018))], "alu_cast", sharp=30)     # closed bottom half
wall_o, wall_i = [(0.985, 0.985, EZ0 + 0.018), (0.985, 0.985, EZ0 + 0.026), (1.02, 1.025, EZ0 + 0.027), (1.02, 1.025, EZ0 + 0.0305)], [(0.94, 0.93, EZ0 + 0.0305), (0.94, 0.93, EZ0 + 0.018)]
P.loft([CASE(*q) for q in wall_o + wall_i], "alu_cast", cap=False, sharp=30)                                                          # open rim
P.extrude(rect(0, 0, 0.0285, 0.1230, 0.002), (EXC, EY0 + 0.004, 0.5160), (0, -1, 0), 0.0180, "plug_black", (0, 0, 1), 0, [rect(0, 0, 0.0235, 0.1180, 0.0015)])
P.box((EXC, EY0 + 0.0025, 0.5160), (0.119, 0.003, 0.025), "plug_black")
for s in (-1, 1):                                    # mounting flanges on the short sides
    P.box((EXC + s * 0.0920, EYC, EZ0 + 0.0035), (0.011, 0.112, 0.004), "alu_cast", 0.0008)
P.done()


def ecu_pin(i):
    """(x, z) of contact i in the 55-pin plug. Pin 1 is at the cable end, confirmed by a photo of the same plug type [PR]."""
    row, idx, off = (0, i - 1, 0) if i <= 19 else (1, i - 20, 0.5) if i <= 37 else (2, i - 38, 0.5)
    return EXC - 0.045 + 0.005 * (idx + off), 0.5160 + 0.0065 * (1 - row)


ECU_MARK = {55: "kline", 18: "wire_red", 27: "wire_orange", 36: "wire_white", 3: "wire_green", 15: "wire_yellow", 19: "wire_brown", 14: "wire_brown", 24: "wire_brown"}
ECU_FUNC = {55: "K-line", 18: "+12 V permanent", 27: "+12 V ignition", 36: "main relay control", 3: "fuel pump relay control", 15: "check engine lamp",
            19: "electronics ground", 14: "power ground", 24: "power ground"}
P = part("ECU_header_pins", "55 contact blades of the ECU in 3 rows (1-19, 20-37, 38-55)", "Bent or green (corroded) blades.")
for i in range(1, 56):
    x, z = ecu_pin(i)
    P.box((x, EY0 - 0.0040, z), (0.0016, 0.0120, 0.0008), "kline" if i == 55 else "tin")
P.done()

P = part("ECU_lid", "pressed lid of the ECU with the label, screws round the rim. Opening it is workshop work (only for an EEPROM clean-up of a taught ECU)")
P.loft([CASE(*q) for q in ((1.02, 1.025, EZ0 + 0.0306), (1.02, 1.025, EZ0 + 0.0330), (0.965, 0.955, EZ0 + 0.0335), (0.90, 0.88, EZ0 + 0.0385), (0.895, 0.875, EZ0 + 0.0395))], "alu_cast", sharp=20)
for x in (-0.082, 0.0, 0.082):
    for y in (-0.0650, 0.0650):
        P.lathe((EXC + x, EYC + y, EZ0 + 0.0330), (0, 0, 1), [(0.0034, 0), (0.0032, 0.0015), (0, 0.0022)], "steel", 14)
for i in range(4):
    P.box((EXC + 0.055, EYC - 0.036 + 0.024 * i, EZ0 + 0.0400), (0.040, 0.006, 0.0020), "alu_cast", 0.0008)
lz = EZ0 + 0.0397
P.box((EXC - 0.022, EYC, lz), (0.088, 0.066, 0.0006), "label_white")
for t, y, h in (("BOSCH  MP7.0H", 0.022, 0.0085), ("READ THIS LABEL", 0.007, 0.0092), ("2111-1411020-?? / 0 261 20? ???", -0.007, 0.0050), ("photograph it before you order anything", -0.018, 0.0040)):
    P.text(t, (EXC - 0.022, EYC + y, lz + 0.0004), (0, 0, 1), (0, 1, 0), h, "chip", 0.0002)
P.done()

for i, (sx, y) in enumerate(((-1, -0.090), (-1, 0.0), (1, -0.090), (1, 0.0)), 1):
    P = part(f"Bolt_ECU_tray_{i}", "bolt between ECU and plastic tray, 10 mm [V-ECU]")
    P.bolt((EXC + sx * 0.0920, y, EZ0 + 0.0056), (0, 0, 1), 0.0050, "steel", 0.0085)
    P.done()

# --- ECU plug -------------------------------------------------------------------------------------
py = EY0 - 0.0040                                    # mating face
P = part("Connector_ECU_55", "55-pin harness plug of the ECU with its hood. K-line = pin 55 (marked). Pins of interest: "
         + ", ".join(f"{i} {t}" for i, t in ECU_FUNC.items()) + ". Pin 1 is at the cable end, confirmed by a photo of the same plug type [PR]",
         "Coolant or water in the plug, pushed-back terminals. Pull it only with the battery disconnected.")
holes = [rect(z - 0.5160, -(x - EXC), 0.0030, 0.0026, 0.0003, 1) for x, z in map(ecu_pin, range(1, 56))]
P.extrude(rect(0, 0, 0.0228, 0.1172, 0.0015), (EXC, py, 0.5160), (0, -1, 0), 0.0150, "plug_black", (0, 0, 1), 0, holes)
P.box((EXC, py - 0.0110, 0.5160), (0.1160, 0.0010, 0.0220), "cavity")
for i in range(1, 56):
    x, z = ecu_pin(i)
    if i in ECU_MARK:
        P.extrude(rect(0, 0, 0.0048, 0.0044, 0.0005, 1), (x, py + 0.00005, z), (0, 1, 0), 0.0005, ECU_MARK[i], (0, 0, 1), 0, [rect(0, 0, 0.0030, 0.0026, 0.0003, 1)])
for i in (1, 19, 38, 55):
    x, z = ecu_pin(i)
    P.text(str(i), (x + (0.0052 if i in (19, 55) else -0.0052), py + 0.0001, z), (0, 1, 0), (0, 0, 1), 0.0040, "mark_white", 0.0003)
hood = lambda y, w, h: [V((EXC + a, y, 0.5160 + b)) for a, b in k.superellipse(w, h, 36, 8)]
P.loft([hood(py - 0.0148, 0.1172, 0.0228), hood(py - 0.0200, 0.1200, 0.0245), hood(py - 0.0310, 0.1190, 0.0240), hood(py - 0.0370, 0.1130, 0.0190), hood(py - 0.0380, 0.1080, 0.0150)], "plug_black", sharp=30)
for x in (-0.030, 0.0, 0.030):
    P.box((EXC + x, py - 0.0380, 0.5160), (0.020, 0.0010, 0.012), "plug_black", 0.0004)
P.lathe((EXC - 0.0580, py - 0.0265, 0.5170), (-1, 0, 0), [(0.0085, 0), (0.0105, 0.002), (0.0105, 0.006), (0.0098, 0.007), (0.0105, 0.009), (0.0105, 0.012), (0.0095, 0.014), (0.0095, 0.022)], "rubber", 24)
x55, z55 = ecu_pin(55)
P.lathe((x55, py - 0.0376, 0.5160), (0, -1, 0), [(0.0052, 0), (0.0052, 0.0012), (0, 0.0012)], "kline", 24)
P.text("55", (x55, py - 0.0389, 0.5160), (0, -1, 0), (0, 0, 1), 0.0060, "mark_white", 0.0003)
P.done()
P = part("Lock_ECU_plug", "lock of the ECU plug: press the spring clip at the cable end, swing that end out, then unhook the other end. Type typical for 55-pin Bosch plugs, "
         "not verified on this car", "Broken clip: the plug works loose, random stalling.")
P.box((EXC - 0.0625, py - 0.0070, 0.5160), (0.0014, 0.0160, 0.0130), "steel", 0.0005)
P.box((EXC - 0.0650, py - 0.0155, 0.5160), (0.0064, 0.0025, 0.0130), "steel", 0.0005)
P.box((EXC + 0.0625, py - 0.0070, 0.5160), (0.0014, 0.0160, 0.0130), "steel", 0.0005)
P.done()

# --- inside the ECU ---------------------------------------------------------------------------------
P = part("ECU_board", "circuit board inside the ECU, simplified from the picture of an opened MP7.0 [MP]", "Dry joints, corrosion after a leak.", REF + " [MP]; layout simplified")
P.box((EXC, EYC + 0.004, EZ0 + 0.0195), (0.156, 0.112, 0.0016), "pcb")
bz = EZ0 + 0.0203
for x, y, w, d, t in ((0.022, 0.034, 0.028, 0.028, "CPU"), (-0.012, 0.036, 0.016, 0.022, "FLASH"), (-0.012, 0.006, 0.013, 0.013, ""), (0.010, 0.000, 0.015, 0.015, ""), (-0.030, 0.000, 0.012, 0.016, ""),
                      (0.006, -0.020, 0.015, 0.015, ""), (-0.030, -0.022, 0.010, 0.010, "")):
    P.box((EXC + x, EYC + y, bz + 0.0016), (w, d, 0.0026), "chip", 0.0003)
    P.box((EXC + x, EYC + y, bz + 0.0004), (w + 0.003, d - 0.002, 0.0004), "tin")
    P.box((EXC + x, EYC + y, bz + 0.0004), (w - 0.002, d + 0.003, 0.0004), "tin")
    if t:
        P.text(t, (EXC + x, EYC + y, bz + 0.0030), (0, 0, 1), (0, 1, 0), 0.0042, "mark_white", 0.0001)
for i in range(5):
    P.box((EXC - 0.064, EYC + 0.040 - 0.017 * i, bz + 0.004), (0.010, 0.012, 0.008), "steel", 0.0006)
for s in (-1, 1):
    P.box((EXC + s * 0.0745, EYC, bz + 0.0040), (0.003, 0.100, 0.008), "alu_cast")
P.box((EXC, EY0 + 0.018, bz + 0.0035), (0.112, 0.012, 0.007), "cream", 0.0006)
for i in range(18):
    P.box((EXC - 0.048 + 0.0056 * i, EY0 + 0.027, bz + 0.0030), (0.0022, 0.008, 0.0010), "tin")
P.done()


def soic(P, ce, long_dir, up, mat="chip_mark", size=(0.0050, 0.0040, 0.0016)):
    """8-pin SMD chip; ce on the board, long_dir along its pin rows, up away from the board."""
    ce, l, u = V(ce), V(long_dir).normalized(), V(up).normalized()
    w = u.cross(l)
    f = lambda a, b, h: ce + l * a + w * b + u * h
    P.loft([[f(a * size[0] / 2, b * size[1] / 2, h) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for h in (0.0002, size[2])], mat)
    for i in range(4):
        for s in (-1, 1):
            q = (i - 1.5) * 0.00127
            P.loft([[f(q + a * 0.0002, s * (size[1] / 2 + b), h) for a, b in ((-1, 0), (1, 0), (1, 0.0010), (-1, 0.0010))] for h in (0.0001, 0.0005)], "tin")


P = part("ECU_EEPROM_24C02", "8-pin EEPROM 24C02 that holds the taught immobiliser code in the ECU. Position TYPICAL / UNVERIFIED (from one opened MP7.0; other chips "
         "24C04, B58253 are listed too). Shown orange so that it can be found", "Only of interest if the ECU is taught and the engine is blocked. Back up the original content first.",
         REF + " [MP], single source")
soic(P, (EXC - 0.040, EYC + 0.043, bz), (0, 1, 0), (0, 0, 1))
P.done()

# =================================================================================================
# IMMOBILISER UNIT, its board, plug, wires and the bridge
# =================================================================================================
UX0, UX1, UY0, UY1, UZ0, UZ1 = -0.700, -0.625, -0.135, -0.100, 0.568, 0.683
UC = V(((UX0 + UX1) / 2, (UY0 + UY1) / 2, (UZ0 + UZ1) / 2))
# plug frame: x = from pin 10 towards pin 1, y = latch side, z = out of the wire side. Origin = centre of the mating face.
PLUG = Matrix.Translation((-0.7025, UC.y, UC.z)) @ Matrix(((0, 0, -1), (0, -1, 0), (-1, 0, 0))).to_4x4()
PITCH, ROW_LATCH, ROW_OTHER = 0.0035, 0.0010, -0.0050


def cav(i):
    """Local (x, y) of cavity i. From the WIRE side with the latch up: 10..1 left to right, below 20..11 (photo [D1])."""
    return ((5.5 - i) * PITCH, ROW_LATCH) if i <= 10 else ((15.5 - i) * PITCH, ROW_OTHER)


def plug_pt(i, z):
    return PLUG @ V((*cav(i), z))


P = part("Immobiliser_APS", "control unit of the APS-4 immobiliser, black box standing upright above the ECU [CV]; which way its plug points is ASSUMED. It joins pins 9 and 18 of its plug: "
         "without it (and without a bridge) the diagnostic line is cut. The real part number (21102-3840010-01 or 2115-3840010-03) is moulded on the narrow side; the large lettering here is only for orientation",
         "Unplugged or faulty unit: the tester gets no answer although the engine runs (untaught ECU). LED 5 flashes per second = internal fault, 1 per second for 20 s = no link "
         "with the ECU. Never plug an old unit back in just to try it: a taught unit can lock the ECU.").replaces("Connector_immobiliser", "Wire_K_Line")
c2 = lambda w, h, r: rect(0, 0, h, w, r)            # (z, x) outline
P.extrude(c2(0.075, 0.115, 0.003), (UC.x, UY1 - 0.003, UC.z), (0, -1, 0), 0.0300, "plastic_black", (0, 0, 1), 0, [c2(0.071, 0.111, 0.002)])
P.extrude(c2(0.075, 0.115, 0.003), (UC.x, UY0 + 0.0022, UC.z), (0, -1, 0), 0.0022, "plastic_black", (0, 0, 1), 0.0010)
for s in (1, -1):                                   # mounting ears
    P.extrude(k.round_poly([(0, -0.012), (0.0145, -0.012), (0.0145, 0.012), (0, 0.012)], 0.006, 4), (UC.x, UY1 - 0.001, UC.z + s * 0.0570), (0, -1, 0), 0.0035, "plastic_black",
              (0, 0, s), 0, [ring(0.0080, 0, 0.0028)])
P.text("APS-4", (UC.x + 0.004, UY0 - 0.0001, UC.z + 0.010), (0, -1, 0), (0, 0, 1), 0.0170, "mark_white", 0.0003)
P.text("immobiliser unit", (UC.x + 0.004, UY0 - 0.0001, UC.z - 0.006), (0, -1, 0), (0, 0, 1), 0.0062, "mark_white", 0.0003)
for t, dy in (("21102-3840010-01", 0.007), ("APS-4  12V", -0.006)):
    P.text(t, (UX1 + 0.0001, UC.y + dy, UC.z), (1, 0, 0), (0, 1, 0), 0.0085, "plastic_grey", 0.0005)
P.extrude(rect(0, 0, 0.0495, 0.0310, 0.002), (UX0 + 0.001, UC.y, UC.z), (-1, 0, 0), 0.0130, "plug_black", (0, 0, 1), 0,
          [rect(0, 0, 0.0457, 0.0272, 0.0012)])
P.done()

P = part("Immobiliser_header_pins", "20 pins of the unit's socket; 9 and 18 are joined INSIDE the unit when it works", "Oxidised pins, cracked solder joints on the board (inference).")
for i in range(1, 21):
    P.cyl(plug_pt(i, -0.0140), plug_pt(i, 0.0085), 0.0005, "kline" if i in (9, 18) else "tin", seg=8)
P.done()
P = part("Immobiliser_back_cover", "rear cover of the APS-4 case; the board sits on it")
P.extrude(c2(0.0750, 0.115, 0.003), (UC.x, UY1 - 0.0028, UC.z), (0, 1, 0), 0.0028, "plastic_black", (0, 0, 1))
P.done()

for i, s in ((1, 1), (2, -1)):
    P = part(f"Nut_immobiliser_{i}", "nut of the immobiliser unit, 8 mm socket [V-N] (stated for the Niva, NOT confirmed for the 2110)")
    P.bolt((UC.x, UY1 - 0.0046, UC.z + s * 0.0650), (0, -1, 0), 0.005, "steel", 0.008, stud=0.004)
    P.done()
P = part("Bracket_immobiliser", "steel plate with two studs that carries the immobiliser (shape assumed)")
P.box((UC.x, UY1 + 0.0010, UC.z), (0.040, 0.0016, 0.150), "zinc_yellow", 0.0005)
P.box((UC.x, UY1 + 0.0110, UC.z + 0.0745), (0.030, 0.0200, 0.0016), "zinc_yellow", 0.0004)
P.box((UC.x, UY1 + 0.0205, UC.z + 0.1200), (0.030, 0.0016, 0.0920), "zinc_yellow", 0.0004)
for s in (1, -1):
    P.cyl((UC.x, UY1 + 0.001, UC.z + s * 0.065), (UC.x, UY1 - 0.0040, UC.z + s * 0.065), 0.0024, "steel", seg=12)
P.done()

# --- board of the unit
BY = UC.y + 0.0085                                   # component side faces the passenger
P = part("APS4_board", "circuit board of the APS-4: green, header in the middle of a long side, 2 screws beside it [DA]. Component positions simplified",
         "Cracked solder joints of the 20-pin header, dried-out capacitors (inference).", REF + " [DA] [CV]; layout simplified")
P.extrude([(-0.0540, -0.0345), (-0.0540, 0.0305), (-0.050, 0.0345), (0.050, 0.0345), (0.0540, 0.0305), (0.0540, -0.0345)], (UC.x, BY, UC.z), (0, 1, 0), 0.0015, "pcb", (0, 0, 1))
P.box((UX0 + 0.008, BY - 0.0085, UC.z), (0.010, 0.016, 0.044), "plug_black", 0.0008)
for s in (-1, 1):
    P.lathe((UX0 + 0.007, BY, UC.z + s * 0.031), (0, -1, 0), [(0.0035, 0), (0.0033, 0.0015), (0, 0.0021)], "steel", 16)
for x, z, r, h in ((0.026, 0.040, 0.0040, 0.011), (0.026, 0.028, 0.0032, 0.009), (0.012, -0.044, 0.0032, 0.009)):
    P.cyl((UC.x + x, BY, UC.z + z), (UC.x + x, BY - h, UC.z + z), r, "wire_blue", seg=18)
for i in range(10):
    P.box((UC.x - 0.012 + 0.007 * (i % 5), BY - 0.0006, UC.z + (0.034 if i < 5 else -0.036)), (0.0030, 0.0012, 0.0015), "cream" if i % 2 else "chip")
for s in (-1, 1):
    P.box((UC.x + 0.028, BY - 0.004, UC.z + s * 0.012 - 0.022), (0.010, 0.008, 0.005), "chip", 0.0004)
P.done()
P = part("APS4_MCU", "microcontroller PIC16C65B [CV]", "", REF + " [CV], single source")
P.box((UC.x + 0.004, BY - 0.0032, UC.z + 0.002), (0.0140, 0.0040, 0.0500), "chip", 0.0004)
for s in (-1, 1):
    for i in range(20):
        P.box((UC.x + 0.004 + s * 0.0078, BY - 0.0018, UC.z + 0.002 - 0.02413 + 0.00254 * i), (0.0012, 0.0034, 0.0010), "tin")
P.text("PIC16C65B", (UC.x + 0.004, BY - 0.0053, UC.z + 0.002), (0, -1, 0), (1, 0, 0), 0.0046, "mark_white", 0.0001)
P.done()
P = part("APS4_EEPROM_24C04", "EEPROM 24C04 (24C02 also seen) with the key codes and the password of the unit [DA] [D1]; shown orange so that it can be found",
         "Codes lost after a flat battery or a tester plugged in with ignition on: the keys must be taught again.", REF + " [DA] [D1]; position on the board not verified")
soic(P, (UC.x + 0.004, BY, UC.z - 0.031), (0, 0, 1), (0, -1, 0))
P.done()
P = part("APS4_K_line_driver", "K-line driver: the place where the unit joins pin 9 and pin 18", "Burnt by voltage put on the diagnostic line.", REF + " [CV]; position on the board not verified")
soic(P, (UX0 + 0.019, BY, UC.z - 0.012), (0, 0, 1), (0, -1, 0), "kline", (0.0088, 0.0040, 0.0016))
P.done()
P = part("APS4_buzzer", "buzzer inside the unit: short beep = key read, 1 s beep = key learned [T]", "", REF + " [T] [CV]; position not verified")
P.lathe((UC.x + 0.023, BY, UC.z + 0.012), (0, -1, 0), [(0.0060, 0), (0.0060, 0.0080), (0.0015, 0.0080), (0.0015, 0.0072), (0, 0.0072)], "plastic_black", 24)
P.done()
P = part("APS4_coil_circuit", "drive circuit of the reading coil in the dash indicator (pins 1 and 11): transistor, resonance capacitors", "Keys not read: test the coil first, a few ohms between 1 and 11.",
         REF + " [T]; parts and position simplified")
P.box((UX0 + 0.018, BY - 0.0032, UC.z - 0.030), (0.0100, 0.0060, 0.0050), "chip_mark", 0.0006)
P.box((UX0 + 0.018, BY - 0.0032, UC.z - 0.039), (0.0100, 0.0060, 0.0050), "chip_mark", 0.0006)
P.box((UX0 + 0.031, BY - 0.0022, UC.z - 0.039), (0.0065, 0.0040, 0.0045), "chip", 0.0004)
P.done()

# --- harness plug --------------------------------------------------------------------------------------
USED = (1, 6, 9, 10, 11, 16, 18, 19, 20)
P = part("Connector_immobiliser_plug", "20-position harness plug of the immobiliser, 2 rows of 10, 9 positions used. Row at the latch = 1-10, other row = 11-20 [T] [D1]. Seen from the WIRE side "
         "with the latch up: 10 ... 1 from left to right, 20 ... 11 below. Seen from the CONTACT side everything is mirrored. The bridge 9-18 belongs here. The drawn numbers are only an aid: no photo of a real plug shows them",
         "Plug hanging loose with no bridge = K-line open = no diagnostics. Green or white deposits = coolant or water.")
OUT = k.round_poly([(-0.0225, -0.0135), (0.0225, -0.0135), (0.0225, 0.0105), (0.0195, 0.0135), (-0.0195, 0.0135), (-0.0225, 0.0105)], 0.001, 2)
yx = lambda pts: [(y, -x) for x, y in pts]           # kit.extrude: first coordinate runs along up (= y here)
P.extrude(yx(OUT), (0, 0, 0), (0, 0, 1), 0.0260, "plug_black", (0, 1, 0), 0, [yx(rect(*cav(i), 0.0025, 0.0033, 0.0003, 1)) for i in range(1, 21)])
P.box((0, -0.002, 0.0130), (0.0370, 0.0120, 0.0010), "cavity")
for i in USED:                                       # crimped female terminal in the used cavities
    x, y = cav(i)
    m = "kline" if i in (9, 18) else "tin"
    P.extrude(yx(rect(x, y, 0.0021, 0.0028, 0.0002, 1)), (0, 0, 0.0008), (0, 0, 1), 0.0100, m, (0, 1, 0), 0, [yx(rect(x, y, 0.0013, 0.0017, 0.0002, 1))])
    P.cyl((x, y, 0.0140), (x, y, 0.0262), 0.0008, m, seg=8)
P.box((0, 0.0118, 0.0135), (0.0150, 0.0022, 0.0230), "plastic_grey", 0.0005)         # latch arm
P.box((0, 0.0136, 0.0215), (0.0150, 0.0032, 0.0050), "plastic_grey", 0.0007)         # thumb pad
for s in (-1, 1):
    P.box((s * 0.0165, 0.0125, 0.0190), (0.0080, 0.0045, 0.0130), "plug_black", 0.0006)
for i in (1, 10, 11, 20):                            # numbers on both faces: only an aid, no photo of a real plug shows them
    x, y = cav(i)
    dy = 0.0044 if i <= 10 else -0.0044
    P.text(str(i), (x, y + dy, -0.0001), (0, 0, -1), (0, 1, 0), 0.0036, "mark_white", 0.0002)
    P.text(str(i), (x, y + dy, 0.0261), (0, 0, 1), (0, 1, 0), 0.0036, "mark_white", 0.0002)
for i in (9, 18):
    x, y = cav(i)
    for z, d in ((0.0, -1), (0.0260, 1)):
        P.extrude([(a, b * d) for a, b in yx(rect(x, y, 0.0034, 0.0046, 0.0004, 1))], (0, 0, z), (0, 0, d), 0.0003, "kline", (0, 1, 0), 0,
                  [[(a, b * d) for a, b in yx(rect(x, y, 0.0025, 0.0034, 0.0003, 1))]])
P.transform(PLUG)
P.done()

# --- the bridge ----------------------------------------------------------------------------------------
P = part("Bridge_9_18", "THE BRIDGE: short insulated wire with two MALE crimp terminals that fit the contacts of the UNPLUGGED harness plug, positions 9 and 18. Replaces the connection the immobiliser unit "
         "normally makes. Hidden here (normal state: unit plugged in); shown in immobiliser_repair.blend",
         "Wrong pins because of a mirrored drawing: go by position from the latch, then prove 9 to OBD 7 (about 0 ohm) before fitting it. 6 (+12 V) and 16 (ground) are opposite each other: never bridge them.")
A, B = V((*cav(9), -0.012)), V((*cav(18), -0.012))
for q in (A, B):
    P.box((q.x, q.y, -0.0005), (0.0012, 0.0010, 0.0160), "tin")
    P.box((q.x, q.y, -0.0105), (0.0024, 0.0024, 0.0055), "tin", 0.0004)
mid = (A + B) / 2
P.tube([A, A + V((0, 0, -0.006)), A + V((0.001, 0.004, -0.018)), mid + V((0.002, 0.0, -0.030)), B + V((0.001, -0.004, -0.018)), B + V((0, 0, -0.006)), B], 0.00125, "bridge", 10, 12)
P.transform(PLUG)
bridge = P.done()
bridge.hide_render = bridge.hide_viewport = True


# --- wires ---------------------------------------------------------------------------------------------
def wire(name, pts, mat, note, faults="", stripe=None, r=0.00115, n=8, extra=None):
    P = part(name, note, faults)
    P.tube(pts, r, mat, n, 10)
    if stripe:
        P.tube([V(p) + V((0, -0.55 * r, 0.62 * r)) for p in pts], r * 0.42, stripe, n, 6)
    if extra:
        extra(P)
    return P.done()


def leave(i):
    """First points of wire i behind the plug: straight out, then gathered into the loose bundle."""
    x, y = cav(i)
    return [plug_pt(i, 0.0225), plug_pt(i, 0.034), PLUG @ V((x * 0.55, y * 0.8 - 0.001, 0.062))]


OBD = V((-0.862, 0.186, 0.757))                      # centre of the socket face


def obd_pin(i):
    """J1962 seen from the front, turned a quarter clockwise: its wide row (1-8) on the right, pin 1 at the top."""
    return OBD + V((0, -0.0030 if i <= 8 else 0.0030, 0.0140 - 0.0040 * ((i - 1) % 8)))


IND = V((-0.912, 0.170, 0.838))                      # dash indicator, right of the column
LOCK = V((-0.905, 0.266, 0.862))                     # right side of the column cowl
FBOX = V((-0.835, 0.585, 0.752))


def gate(dy, dz):
    """Common way of the wires over the ECU to the driver's side, through the gap in front of the left cheek."""
    return [V((-0.788, -0.062 + dy, 0.688 + dz)), V((-0.755, 0.030 + dy, 0.700 + dz)), V((-0.700, 0.100 + dy, 0.728 + dz)), V((-0.690, 0.160 + dy, 0.768 + dz))]


wire("Wire_immo_09_K_to_OBD", leave(9) + gate(0.0, 0.0) + [V((-0.760, 0.185, 0.775)), V((-0.815, obd_pin(7).y, 0.755)), obd_pin(7) + V((0.0205, 0, 0))],
     "kline", "K-LINE part 2: immobiliser plug pin 9 -> OBD socket pin 7. Real colour yellow/black; drawn magenta to be followed at a glance",
     "Check: about 0 ohm from plug 9 to OBD 7 (battery off).", r=0.0017)
wire("Wire_immo_18_K_to_ECU", leave(18) + [V((-0.788, -0.122, 0.606)), V((-0.803, -0.138, 0.565)), V((-0.797, -0.1445, 0.542)), V((-0.780, -0.1445, 0.5285))],
     "kline", "K-LINE part 1: ECU plug pin 55 -> immobiliser plug pin 18. Real colour yellow/red on the Euro-3 diagram of a sister model, orange/light blue on the Euro-2 one: go by the pin number. "
     "Drawn magenta to be followed at a glance. It enters the hood of the ECU plug together with the harness",
     "Open: LED flashes 1 per second for 20 s. Check: about 0 ohm from plug 18 to ECU plug 55 (battery off).", r=0.0017)
wire("Wire_immo_06_plus12", leave(6) + gate(0.004, 0.006) + [V((-0.700, 0.270, 0.796)), V((-0.705, 0.420, 0.803)), V((-0.755, 0.530, 0.800)), FBOX + V((0.022, -0.055, 0.020))],
     "wire_red", "permanent +12 V for the immobiliser, pin 6 (fuse box). Stays LIVE when the plug hangs loose: insulate", "0 V: blown fuse, dead LED.")
wire("Wire_immo_10_door_switch", leave(10) + gate(0.0075, 0.010) + [V((-0.690, 0.270, 0.804)), V((-0.690, 0.420, 0.812)), V((-0.690, 0.620, 0.800)), V((-0.690, 0.672, 0.680)), V((-0.690, 0.672, 0.590))],
     "wire_green", "interior light line, pin 10 -> driver's door light switch; the unit delays the light by 12 s. Bypassing the unit loses the delay",
     "12 V with the door shut, 0 V open.", "wire_black",
     extra=lambda P: (P.box((-0.690, 0.672, 0.581), (0.010, 0.008, 0.018), "plastic_white", 0.0008), P.cyl((-0.690, 0.672, 0.572), (-0.690, 0.672, 0.566), 0.002, "tin", seg=10)))
wire("Wire_immo_16_ground", leave(16) + [V((-0.782, -0.040, 0.676)), V((-0.738, 0.050, 0.704)), V((-0.702, 0.112, 0.724)), GP + V((-0.0135, -0.0010, -0.0050))],
     "wire_brown", "ground of the immobiliser, pin 16. That it ends at this console nut is an INFERENCE", "Bad ground: the unit works by chance.")
for i, dy, dz, m, dy2, dz2, note, f in ((1, -0.004, 0.006, "wire_blue", 0.0035, 0.003, "reading coil +, pin 1 -> dash indicator", "Coil between 1 and 11: a few ohms."),
                                        (11, -0.0075, 0.009, "wire_white", 0.0035, -0.003, "reading coil -, pin 11 -> dash indicator", ""),
                                        (19, -0.0040, 0.012, "wire_black", -0.0035, 0.0, "LED of the dash indicator, pin 19", "")):
    wire(f"Wire_immo_{i:02d}_" + {1: "coil_plus", 11: "coil_minus", 19: "LED"}[i], leave(i) + gate(dy, dz) + [V((-0.740, 0.180 + dy / 2, 0.798 + dz / 2)), V((-0.820, 0.172 + dy2, 0.832 + dz2)), IND + V((0.054, dy2, dz2))],
         m, note, f)
wire("Wire_immo_20_ignition", leave(20) + gate(0.0, 0.015) + [V((-0.715, 0.235, 0.810)), V((-0.775, 0.248, 0.824)), LOCK + V((0.040, 0.004, -0.012))],
     "wire_pink", "ignition signal (terminal 15), pin 20; the same circuit feeds ECU pin 27", "0 V with ignition on: fuse or ignition switch contacts.", "wire_black")

P = part("Tie_immobiliser_wires", "cable tie round the immobiliser wires")
P.lathe(PLUG @ V((0, -0.0025, 0.0605)), (-1, 0, 0), [(0.0115, 0), (0.0125, 0), (0.0125, 0.0024), (0.0115, 0.0024)], "strap", 28, True)
P.done()

P = part("Harness_control_unit", "engine harness from the ECU plug over the console to the bulkhead grommet; ends just in front of the bulkhead, the engine-bay part belongs to the powertrain",
         "Chafed at the grommet, water running along the harness into the ECU plug.")
TR = [(EXC - 0.0770, py - 0.0265, 0.5170), (-0.803, -0.139, 0.5200), (-0.8130, -0.118, 0.545), (-0.8150, -0.078, 0.590), (-0.790, -0.052, 0.632), (-0.710, -0.052, 0.652), (-0.620, -0.054, 0.664),
      (-0.540, -0.060, 0.670), (-0.470, -0.060, 0.670), (-0.440, -0.060, 0.668)]
P.tube(TR[:9], 0.0088, "tape", 10, 16)
path = k.spline(TR[:9], 10)
for t in (0.16, 0.34, 0.52, 0.70, 0.88):
    j = int(t * (len(path) - 1))
    P.lathe(path[j], path[j + 1] - path[j], [(0.0089, 0), (0.0093, 0.0004), (0.0093, 0.014), (0.0089, 0.0144)], "tape", 18)
P.corrugated(TR[7:], 0.0098, "rubber")
P.done()
P = part("Grommet_ECU_harness", "rubber grommet of the ECU harness in the bulkhead; which side of the car it is on is estimated", "Hard or displaced: rain water gets in along the wires.")
gx = -0.40 - 0.16 * (0.670 - 0.21) / 0.69
P.lathe((gx - 0.026, -0.060, 0.670), (1, 0, 0), [(0.0100, -0.012), (0.0125, -0.010), (0.0190, 0.0), (0.0260, 0.004), (0.0260, 0.009), (0.0190, 0.010), (0.0190, 0.030), (0.0230, 0.032), (0.0150, 0.042), (0.0100, 0.046)], "rubber", 30)
P.done()

# =================================================================================================
# RELAY AND FUSE BLOCK
# =================================================================================================
RZ, RY = 0.4330, -0.1180
P = part("Relay_control_system", "carrier of the engine management relays and fuses under the ECU. Order from the rear of the car to the front: main relay, F1, fan relay, F2, fuel pump relay, F3 [VR]",
         "Corroded sockets after a leak: sudden stalling, no start, ECU without power (then no diagnostics either).")
P.box((-0.6910, RY + 0.0145, RZ), (0.1360, 0.0260, 0.0400), "plastic_black", 0.0015)
for x in (-0.745, -0.632):
    P.box((x, RY + 0.018, 0.4700), (0.012, 0.0025, 0.0360), "plastic_black", 0.0004)
P.box((-0.6910, RY + 0.0010, RZ + 0.0195), (0.1360, 0.0060, 0.0025), "plastic_black", 0.0005)
P.box((-0.6910, RY + 0.0010, RZ - 0.0195), (0.1360, 0.0060, 0.0025), "plastic_black", 0.0005)
P.done()
RELAYS = {"Relay_main": (-0.7420, "MAIN", "main relay: feeds the ECU and injection, switched by ECU pin 36", "Dead: engine does not start, no check engine lamp, no diagnostics."),
          "Relay_fan": (-0.6980, "FAN", "relay of the radiator fan, switched by ECU pin 46", "Fan does not run or never stops."),
          "Relay_fuel_pump": (-0.6540, "PUMP", "fuel pump relay, switched by ECU pin 3; clicks for a moment at ignition-on", "Dead: pump silent at ignition-on, no start.")}
for nm, (x, t, note, f) in RELAYS.items():
    P = part(nm, note + "; black cube with contacts 30, 85, 86, 87. Position in the block [VR], single source", f)
    P.box((x, RY - 0.0155, RZ), (0.0280, 0.0250, 0.0280), "plastic_black", 0.0012)
    P.box((x, RY - 0.0020, RZ), (0.0260, 0.0030, 0.0260), "plastic_grey", 0.0004)
    P.text(t, (x, RY - 0.0281, RZ + 0.0040), (0, -1, 0), (0, 0, 1), 0.0085, "mark_white", 0.0002)
    P.text("relay", (x, RY - 0.0281, RZ - 0.0060), (0, -1, 0), (0, 0, 1), 0.0062, "mark_white", 0.0002)
    for dx, dz in ((0, 0.008), (0, -0.008), (-0.008, 0), (0.008, 0)):
        P.box((x + dx, RY + 0.0012, RZ + dz), (0.0062 if dz else 0.0008, 0.0030, 0.0008 if dz else 0.0062), "brass")
    P.done()
FUSES = {"Fuse_F1_engine": (-0.7200, "7.5", "fuse_75", "F1: engine management circuits, 7.5 A"), "Fuse_F2_ECU": (-0.6760, "7.5", "fuse_75", "F2: ECU supply (pin 18), 7.5 A"),
         "Fuse_F3_fuel_pump": (-0.6320, "15", "fuse_15", "F3: fuel pump circuit, 15 A")}
for nm, (x, t, m, note) in FUSES.items():
    P = part(nm, note + " [VR]; another source gives 3 x 15 A, so follow what is fitted or the car's manual and never go higher", "Blown: look for the short first. F2 blown = ECU dead = no diagnostics.")
    P.box((x, RY - 0.0060, RZ), (0.0060, 0.0110, 0.0190), m, 0.0008)
    P.box((x, RY - 0.0125, RZ), (0.0052, 0.0030, 0.0150), m, 0.0006)
    for dz in (-0.0055, 0.0055):
        P.box((x, RY + 0.0015, RZ + dz), (0.0008, 0.0050, 0.0050), "tin")
    P.text(t, (x, RY - 0.01405, RZ), (0, -1, 0), (1, 0, 0), 0.0055, "mark_white", 0.0002)
    P.done()
P = part("Harness_relay_block", "wires from the relay block to the engine harness and the ECU plug; colours only indicative", "Overheated terminals behind the main or pump relay.")
for i, (x, m) in enumerate(((-0.742, "wire_red"), (-0.728, "wire_pink"), (-0.712, "wire_white"), (-0.698, "wire_green"), (-0.684, "wire_grey"), (-0.668, "wire_red"), (-0.654, "wire_green"), (-0.636, "wire_grey"))):
    a = 2 * math.pi * i / 8
    o = V((0, 0.0042 * math.cos(a), 0.0042 * math.sin(a)))
    P.tube([V((x, RY + 0.027, RZ + 0.006)), V((x, RY + 0.034, RZ + 0.012)), V((x - 0.012, RY + 0.033, RZ + 0.0215)) + o * 0.8, V((-0.768, RY + 0.020, RZ + 0.0222)) + o * 0.8,
            V((-0.7860, RY - 0.016, RZ + 0.0240)) + o * 0.8, V((-0.7940, RY - 0.0235, RZ + 0.052)) + o * 0.9, V((-0.8010, RY - 0.0215, RZ + 0.082)) + o * 0.6], 0.00115, m, 8, 8)
P.done()

# =================================================================================================
# DIAGNOSTIC SOCKET (J1962) ON ITS METAL BRACKET
# =================================================================================================
P = part("OBD_socket", "16-pin diagnostic socket (J1962 shape, seen on this car on a metal bracket) low to the right of the steering column. 7 = K-line, 16 = +12 V, 4 and 5 = ground, 11 = fuel pump test lead "
         "(non-standard, never apply voltage). Drawn upright as the sources describe; go by the pin numbers in the socket",
         "Dead tester: no +12 V at 16 or bad ground at 4/5. Tester alive but no answer: K-line open at the immobiliser plug.")
# frame of the socket: OU = to the right for someone looking at the face with the wide row up, OV = up (wide row), ON = to the viewer
OU, OV, ON = V((0, 0, -1)), V((0, -1, 0)), V((-1, 0, 0))
sgn = 1 if (V(k.frame(ON, OV).col[1]) + OU).length < 1e-3 else -1
ob = lambda pts: [(v, -u * sgn) for u, v in pts]
D = lambda w, h, sl, r: k.round_poly([(-w / 2, h / 2), (w / 2, h / 2), (w / 2 - sl, -h / 2), (-w / 2 + sl, -h / 2)], r, 3)
P.extrude(ob(D(0.0410, 0.0175, 0.0035, 0.002)), OBD - ON * 0.0200, ON, 0.0200, "plug_black", OV, 0, [ob(D(0.0370, 0.0135, 0.0030, 0.0015))])
P.extrude(ob(D(0.0371, 0.0136, 0.0030, 0.0015)), OBD - ON * 0.0200, ON, 0.0040, "plug_black", OV)
P.extrude(ob(rect(0, 0, 0.0310, 0.0028, 0.0005)), OBD - ON * 0.0200, ON, 0.0170, "plug_black", OV)      # tongue between the rows
for s in (-1, 1):
    P.box(OBD - ON * 0.0085 + OU * s * 0.0225, (0.0030, 0.0120, 0.0060), "plug_black", 0.0006)
OBD_MARK = {4: "wire_brown", 5: "wire_brown", 7: "kline", 11: "wire_green", 15: "wire_yellow", 16: "wire_red"}
for i in range(1, 17):
    q = obd_pin(i)
    if i in OBD_MARK:
        P.box(q + V((0.0100, 0, 0)), (0.0140, 0.0010, 0.0022), "kline" if i == 7 else "tin")
        P.box(q + V((0.0155, 0, 0)), (0.0010, 0.0024, 0.0034), OBD_MARK[i])
    else:
        P.box(q + V((0.0158, 0, 0)), (0.0006, 0.0012, 0.0024), "cavity")
P.done()
P = part("OBD_bracket", "metal holder of the diagnostic socket, 1 Phillips screw [V-IP]", "Loose: the reader plug makes bad contact.")
P.extrude(ob(rect(0, 0, 0.0620, 0.0300, 0.002)), OBD - ON * 0.0110, ON, 0.0014, "zinc_yellow", OV, 0, [ob(D(0.0414, 0.0179, 0.0035, 0.002))])
P.box((OBD.x + 0.0230, OBD.y, OBD.z + 0.0322), (0.0280, 0.0260, 0.0014), "zinc_yellow", 0.0004)
P.box((OBD.x + 0.0370, OBD.y, OBD.z + 0.0385), (0.0014, 0.0260, 0.0140), "zinc_yellow", 0.0004)
P.lathe((OBD.x + 0.0220, OBD.y, OBD.z + 0.0315), (0, 0, -1), [(0.0040, 0), (0.0038, 0.0014), (0, 0.0022)], "steel", 16)
for i, dv in ((1, 0.0118), (8, 0.0118), (9, -0.0118), (16, -0.0118)):                                       # painted numbers on the holder
    q = OBD - ON * 0.0095 + OV * dv + OU * (-0.0140 + 0.0040 * ((i - 1) % 8))
    P.text(str(i), q, ON, (0, 0, 1), 0.0050, "mark_white", 0.0002)
P.done()
P = part("Harness_OBD_other", "other wires of the diagnostic socket: 16 (+12 V) red, 4 and 5 (ground) brown, 15 (L-line) yellow, 11 (pump test lead) green; routes and colours indicative",
         "Without +12 V at 16 the reader does not light up.")
for i, m, off in ((16, "wire_red", 0.006), (4, "wire_brown", 0.0), (5, "wire_brown", 0.003), (15, "wire_yellow", 0.009), (11, "wire_green", 0.012)):
    q = obd_pin(i) + V((0.0205, 0, 0))
    P.tube([q, q + V((0.014, 0, 0)), V((-0.790, 0.196 + off * 0.5, 0.772 + off * 0.3)), V((-0.735, 0.206 + off * 0.4, 0.782 + off * 0.5)), V((-0.700, 0.218 + off * 0.3, 0.784 + off * 0.8))], 0.0011, m, 8, 8)
P.done()

# =================================================================================================
# DASH INDICATOR, KEYS, IGNITION LOCK, FUSE BOX
# =================================================================================================
P = part("Immobiliser_indicator", "status indicator on the dash: red LED plus the reading coil for the keys in one round part; hold the key tag to it, max. 10 mm [T]. Its place on the dash is NOT verified, "
         "drawn right of the steering column", "Steady light = unit not activated; 1 flash per 2.5 s = armed; 5 per s = unit faulty; dark = no supply or disarmed. Dead after the unit was unplugged is normal.")
P.lathe(IND, (-1, 0, 0), [(0.0135, 0.0), (0.0140, 0.0010), (0.0140, 0.0060), (0.0125, 0.0078), (0, 0.0082)], "plastic_black", 40)
P.cyl(IND, IND + V((0.0240, 0, 0)), 0.0060, "plastic_black", seg=20)
P.lathe(IND + V((-0.0076, 0, 0.0075)), (-1, 0, 0), [(0.0022, 0), (0.0021, 0.0010), (0, 0.0018)], "led_red", 18)
P.extrude(k.round_poly([(-0.0030, -0.0065), (0.0030, -0.0065), (0.0030, 0.0030), (-0.0030, 0.0030)], 0.0020, 3), IND + V((-0.0080, 0, -0.0035)), (-1, 0, 0), 0.0004, "mark_white", (0, 1, 0), 0,
          [k.round_poly([(-0.0024, -0.0059), (0.0024, -0.0059), (0.0024, 0.0024), (-0.0024, 0.0024)], 0.0016, 3)])
for y, m in ((0.0035, "wire_green"), (-0.0035, "plastic_black")):
    P.box(IND + V((0.0480, y, 0.0)), (0.0140, 0.0060, 0.0110), m, 0.0006)
    P.tube([IND + V((0.0230, y * 0.6, 0)), IND + V((0.0330, y * 1.2, 0.002)), IND + V((0.0420, y, 0))], 0.0012, "wire_black", 5, 8)
P.done()


def tag_key(name, origin, axis, up, mat, note, faults, cut=False):
    """Key tag of the APS-4: flat rounded bar with a loop. axis = from the loop to the tip, up = top face."""
    P = part(name, note, faults)
    body = k.round_poly([(-0.020, -0.0090), (0.020, -0.0090), (0.024, -0.004), (0.024, 0.004), (0.020, 0.0090), (-0.020, 0.0090)], 0.005, 4)
    win = [k.round_poly([(-0.009, -0.0045), (0.009, -0.0045), (0.009, 0.0045), (-0.009, 0.0045)], 0.001, 2)] if cut else []
    P.extrude(body, (0, 0, 0), (0, 0, 1), 0.0022, mat, (1, 0, 0))
    P.extrude(body, (0, 0, 0.0022), (0, 0, 1), 0.0050, mat, (1, 0, 0), 0 if cut else 0.0008, win)
    P.lathe((-0.0265, 0, 0.0035), (0, 0, 1), [(0.0050, -0.0015), (0.0080, -0.0015), (0.0080, 0.0015), (0.0050, 0.0015)], mat, 28, True)
    if cut:
        P.box((0, 0, 0.0040), (0.0120, 0.0060, 0.0030), "chip", 0.0004)
        P.text("chip", (0, 0, 0.0056), (0, 0, 1), (0, 1, 0), 0.0036, "mark_white", 0.0001)
    else:
        P.text("LADA", (0.004, 0, 0.0072), (0, 0, 1), (0, 1, 0), 0.0065, "plastic_grey", 0.0003)
    x, z = V(axis).normalized(), V(up)
    z = (z - x * z.dot(x)).normalized()
    P.transform(Matrix.Translation(origin) @ Matrix((x, z.cross(x), z)).transposed().to_4x4())
    return P.done()


tag_key("Key_teaching_red", (-0.845, 0.045, 0.6010), (0.25, 1, 0), (0, 0, 1), "key_red",
        "RED teaching key: only used to teach the ECU, unit and black keys. Drawn with a window cut into it to show the passive transponder chip (no battery). Placed in the console pocket for illustration",
        "Lost red key: the system cannot be re-taught; then only a clean ECU + bridge remains.", True)

P = part("Ignition_lock", "ignition lock on the right of the steering column with key; feeds terminal 15 (immobiliser pin 20, ECU pin 27). Position approximate",
         "Worn contacts: ignition drops out while driving.")
d = V((-0.95, -0.28, 0.0)).normalized()          # clear of the dimmer knob
side = d.cross(V((0, 0, 1)))
P.cyl(LOCK - d * 0.022, LOCK + d * 0.014, 0.0145, "plastic_black", seg=30)
P.lathe(LOCK + d * 0.0135, d, [(0.0150, 0), (0.0150, 0.0020), (0.0120, 0.0030), (0, 0.0030)], "chrome", 30)
P.box(LOCK - d * 0.022 + V((0.015, 0.0, -0.006)), (0.034, 0.018, 0.018), "plastic_white", 0.001)
P.loft([[LOCK + d * h + V((0, 0, a)) + side * b for a, b in ((-0.0040, -0.0010), (0.0040, -0.0010), (0.0040, 0.0010), (-0.0040, 0.0010))] for h in (0.010, 0.026)], "steel")
P.extrude(k.superellipse(0.026, 0.023, 28, 3), LOCK + d * 0.036 - side * 0.0030, side, 0.0060, "plastic_black", (0, 0, 1), 0, [ring(-0.0070, 0.0, 0.0030)])
KR = LOCK + d * 0.036 + V((0, 0, -0.0165))
P.tube([KR + side * 0.0095 * math.sin(2 * math.pi * i / 24) + V((0, 0, 0.0095 * math.cos(2 * math.pi * i / 24))) for i in range(25)], 0.0006, "steel", 1, 8, False)
P.done()
tag_key("Key_working_black", KR + V((0, 0, -0.0410)) - side * 0.0035, (0, 0, -1), side, "plastic_black",
        "black working key tag with a passive transponder (no battery); hold it to the indicator, max. 10 mm. The door key itself has no chip on the APS-4",
        "Dead transponder: try the second black key.")

P = part("Fuse_housing", "main relay and fuse box in the niche left of the steering column (20 fuses, relays); separate from the engine management block under the ECU. Layout simplified",
         "Check here: fuse of the immobiliser/interior light supply, OBD pin 16. Water from the windscreen corrodes the sockets.")
P.box(FBOX, (0.0440, 0.1500, 0.0900), "plastic_black", 0.003)
P.box(FBOX + V((-0.0230, 0, 0)), (0.0040, 0.1440, 0.0840), "plastic_grey", 0.001)
for r in range(2):
    for i in range(10):
        q = FBOX + V((-0.0275, 0.0630 - 0.0140 * i, -0.0110 - 0.0210 * r))
        P.box(q, (0.0090, 0.0048, 0.0150), ("fuse_15", "wire_red", "fuse_75")[(i * 7 + r) % 3], 0.0006)
for i in range(4):
    q = FBOX + V((-0.0370, 0.0540 - 0.0360 * i, 0.0230))
    P.box(q, (0.0240, 0.0270, 0.0270), "plastic_black", 0.001)
    P.text(f"K{i + 1}", q + V((-0.0121, 0, 0)), (-1, 0, 0), (0, 0, 1), 0.0070, "mark_white", 0.0002)
P.text("F1-F10", FBOX + V((-0.0252, 0, 0.0030)), (-1, 0, 0), (0, 0, 1), 0.0046, "mark_white", 0.0002)
P.text("F11-F20", FBOX + V((-0.0252, 0, -0.0212)), (-1, 0, 0), (0, 0, 1), 0.0034, "mark_white", 0.0002)
P.done()
P = part("Fuse_box_lid", "lid of the main fuse box below the driver's dash panel, with a finger grip; opens downwards", "Broken catches.")
P.box((-0.899, 0.585, 0.752), (0.0030, 0.1600, 0.0940), "console", 0.0010)
P.box((-0.903, 0.585, 0.782), (0.0070, 0.0400, 0.0100), "console", 0.0020)
P.done()

# --- finish -----------------------------------------------------------------------------------------------
objs = [o for o in bpy.data.objects if o.get("system") == S]
for o in objs:                                       # origin into the middle of each part: easier to grab and to animate
    ce = sum((V(b) for b in o.bound_box), V((0, 0, 0))) / 8
    o.data.transform(Matrix.Translation(-ce))
    o.location = ce
bpy.context.view_layer.update()

if "--no-check" not in sys.argv:
    k.load("Body_L2.blend", ["Body"], context=True)
    if os.path.exists(os.path.join(k.ROOT, "parts", "Interior_L3.blend")):
        k.load("Interior_L3.blend", ["Interior"], context=True)
    bpy.context.view_layer.update()
    for n, a, b in k.overlaps():
        print("OVERLAP", n, a, b)
k.save("Immobiliser_L3.blend")
print("Immobiliser_L3 OK", len(objs), "objects,", sum(len(o.data.polygons) for o in objs), "faces")

"""Level 3 interior of the VAZ 2112 (add-on, see assemble.py): dashboard, instruments, wheel, pedals, seats, trim.

Layout: numbered pictures of the 2110-family interior with the early dashboard (vazbook.ru 0144-0147.webp:
controls, tunnel cover, heater panel, instrument cluster). There are NO photos taken inside the real car. Second pass
(2026-12-28): head restraints, seat colour, mirror, belt tongue and the height of the dash top and instrument hood follow
what is visible through its windows; everything else is unverified. Left to Immobiliser_L3.py: the console below the dash (X -1.05..-0.55,
|Y| < 0.20, Z < 0.80) and all in it, fuse box, OBD socket, ignition lock, immobiliser sensor/LED.

Run:  blender -b --factory-startup --python scripts/Interior_L3.py [-- --no-render | -- view ...]
Out:  parts/Interior_L3.blend, renders/Interior_L3*.png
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

V = Vector
SRC = "L3 typical 2110-family interior, not verified on the car"
SRC_LAYOUT = SRC + " (layout from the vazbook.ru pictures 0144-0147, sizes estimated)"
SRC_WIN = ("L3 seen through the windows of the real car (exterior photos, overlaid with the fitted cameras of photo_cameras_exterior.py), "
           "about +-30 mm; details typical for the family")
SRC_DRAW = SRC + "; position from the factory drawing (L2)"

c.reset_scene()


# --- Materials ----------------------------------------------------------------------------------
def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def glow(name, rgb, strength=1.2):
    m = k.add_material(name, (*rgb, 1), 0, 0.4)
    bsdf(m).inputs["Emission Color"].default_value = (*rgb, 1)
    bsdf(m).inputs["Emission Strength"].default_value = strength
    return m


def noisy(name, dark, light, scale, lo, hi, rough=0.95, stretch=(1, 1, 1)):
    """Cloth/carpet: two colours mixed by a noise texture."""
    m = k.add_material(name, (*[(a + b) / 2 for a, b in zip(dark, light)], 1), 0, rough)
    nt = m.node_tree
    tex, co = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeTexCoord")
    mp, rmp = nt.nodes.new("ShaderNodeMapping"), nt.nodes.new("ShaderNodeValToRGB")
    mp.inputs["Scale"].default_value = stretch
    tex.inputs["Scale"].default_value = scale
    rmp.color_ramp.elements[0].position, rmp.color_ramp.elements[1].position = lo, hi
    rmp.color_ramp.elements[0].color, rmp.color_ramp.elements[1].color = (*dark, 1), (*light, 1)
    nt.links.new(co.outputs["Object"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Fac"] if "Fac" in tex.outputs else tex.outputs[0], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf(m).inputs["Base Color"])
    return m


noisy("seat_insert", (0.085, 0.087, 0.092), (0.125, 0.128, 0.134), 260, 0.4, 0.6, stretch=(1, 0.4, 0.6))      # plain mid grey
noisy("seat_plain", (0.085, 0.086, 0.090), (0.110, 0.111, 0.116), 400, 0.4, 0.6)
noisy("carpet", (0.018, 0.018, 0.020), (0.05, 0.05, 0.054), 500, 0.4, 0.6)
noisy("dash", (0.058, 0.060, 0.064), (0.078, 0.080, 0.085), 500, 0.4, 0.6, 0.7)
k.add_material("dash_dark", (0.012, 0.012, 0.013, 1), 0, 0.6)
k.add_material("dash_mid", (0.075, 0.076, 0.082, 1), 0, 0.65)
k.add_material("face", (0.010, 0.010, 0.011, 1), 0, 0.5)
k.add_material("visor_cloth", (0.42, 0.42, 0.40, 1), 0, 0.9)
k.add_material("mirror", (0.85, 0.87, 0.90, 1), 1, 0.03)
k.add_material("lamp_diffuser", (0.80, 0.80, 0.76, 1), 0, 0.3)
k.add_material("belt", (0.02, 0.02, 0.022, 1), 0, 0.7)
k.add_material("buckle_red", (0.60, 0.02, 0.02, 1), 0, 0.4)
glow("mark", (0.85, 0.86, 0.82), 0.35)
glow("needle", (0.90, 0.10, 0.05), 0.5)
glow("mark_red", (0.70, 0.03, 0.03), 0.4)
glow("mark_blue", (0.05, 0.25, 0.80), 0.4)
glow("mark_green", (0.05, 0.55, 0.12), 0.4)
glow("mark_amber", (0.80, 0.42, 0.02), 0.5)
glow("check_on", (1.0, 0.50, 0.02), 2.5)
glow("lcd", (0.20, 0.50, 0.12), 0.4)


def part(name, note, faults="", source=SRC_LAYOUT):
    return k.Part(name, "Interior", 3, source, note, faults)


def pivot(ob, at, opening, axis=None):
    """Origin on the pivot; with axis = local Z along it (kept in the delta rotation, so rotation_euler is 0 at rest)."""
    m = Matrix.Translation(at)
    if axis is not None:
        ob.delta_rotation_euler = k.frame(axis).to_euler()
        m = m @ ob.delta_rotation_euler.to_matrix().to_4x4()
    ob.data.transform(m.inverted())
    ob.location = at
    ob["opening"] = opening


ZDASH, ZHOOD = 0.80, 0.902                  # below these heights nothing is lowered


def lower(P, z0, f):
    """Squeeze everything above z0: the dash top and the hood sit lower in the photos than the old estimate."""
    for v in P.bm.verts:
        if v.co.z > z0:
            v.co.z = z0 + (v.co.z - z0) * f


class Face:
    """Flat panel frame: at(u, v, h) = u to the driver's right (-Y), v up along the panel, h out of it."""

    def __init__(self, origin, normal):
        self.o, self.n = V(origin), V(normal).normalized()
        self.r = V((0, -1, 0))
        self.up = self.n.cross(self.r).normalized()
        self.r = self.up.cross(self.n).normalized()

    def at(self, u, v, h=0.0):
        return self.o + self.r * u + self.up * v + self.n * h

    def ext(self, P, pts, h, depth, mat, bevel=0.0, holes=()):
        """Extrude an outline [(u, v)] from height h by depth."""
        fr = k.frame(self.n, self.up)       # kit: first coordinate runs along up, second along n x up (= -r)
        conv = lambda q: [(v, -u * (1 if (fr.col[1] - self.r).length > 1 else -1)) for u, v in q]
        P.extrude(conv(pts), self.at(0, 0, h), self.n, depth, mat, self.up, bevel, [conv(q) for q in holes])

    def rect(self, P, u, v, w, hh, h, depth, mat, r=0.004, bevel=0.0):
        self.ext(P, rr(u, v, w, hh, r), h, depth, mat, bevel)

    def text(self, P, s, u, v, size, mat, h=0.0003, align="CENTER"):
        P.text(s, self.at(u, v, h), self.n, self.up, size, mat, 0.0002, align)


def rr(u, v, w, h, r=0.004, n=3):
    return k.round_poly([(u - w / 2, v - h / 2), (u + w / 2, v - h / 2), (u + w / 2, v + h / 2), (u - w / 2, v + h / 2)], r, n)


def vent(P, F, u, v, w, h, slats=5):
    """Square dashboard nozzle: frame, dark duct, horizontal vanes and the vertical adjusting tab."""
    F.ext(P, rr(u, v, w, h, 0.007), -0.002, 0.009, "dash_dark", 0.0015, [rr(u, v, w - 0.012, h - 0.012, 0.004)])
    F.rect(P, u, v, w - 0.010, h - 0.010, -0.002, 0.0015, "face")
    for i in range(slats):
        q = v - h / 2 + 0.006 + (h - 0.012) * (i + 0.5) / slats
        F.rect(P, u, q, w - 0.013, 0.0035, 0.0, 0.0055, "dash_mid", 0.001)
    F.rect(P, u, v, 0.005, 0.014, 0.004, 0.006, "dash_mid", 0.001)


def key(P, F, u, v, s=0.026, icon=None, mat="mark"):
    """Square push button with the round finger dish of the 2110."""
    F.rect(P, u, v, s, s, -0.001, 0.006, "dash_dark", 0.003, 0.001)
    P.lathe(F.at(u, v, 0.005), F.n, [(s * 0.36, 0.0), (s * 0.34, 0.0008), (s * 0.2, 0.0002), (0, 0.0001)], "dash_mid", 20)
    if icon:
        F.text(P, icon, u, v, s * 0.36, mat, 0.0062)


# =================================================================================================
# DASHBOARD
# =================================================================================================
CY = 0.325                                  # centre line of wheel, column and instruments: through the windscreen in the photos they stand
                                            # 40-50 mm nearer to the middle than the seat (Y 0.37); the booster is measured at Y 0.265
DASH_OUT = [(-0.590, 1.010), (-0.640, 1.036), (-0.720, 1.050), (-0.800, 1.050), (-0.855, 1.036), (-0.892, 1.008),
            (-0.908, 0.970), (-0.908, 0.925), (-0.900, 0.892), (-0.884, 0.876)]
DASH_CUT = [(-0.590, 1.010), (-0.640, 1.036), (-0.700, 1.050), (-0.735, 1.052), (-0.755, 1.045), (-0.762, 1.020),
            (-0.762, 0.980), (-0.762, 0.940), (-0.762, 0.910), (-0.760, 0.895)]
DASH_MID = [(max(x, -0.868), z) for x, z in DASH_OUT]   # beside the hood flanks, so that their buttons stay free


def dash_section(y, prof, t=0.004):
    e = max(0.0, (abs(y) - 0.56) / 0.15)
    back, drop = 0.045 * e ** 2, 0.020 * e ** 2
    out = [V((x + back * min(1, max(0, (-0.66 - x) / 0.15)), y, z - drop * (z - 0.88) / 0.17)) for x, z in prof]
    inn = []
    for i, p in enumerate(out):
        d = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized()
        inn.append(p - V((d.z, 0, -d.x)) * t)
    return out + inn[::-1]


P = part("Dashboard", "upper dashboard moulding (early 2110 type, before the 2006 facelift panel) with the windscreen demister "
         "outlet, the centre stack above Z 0.80, side vents and lower driver panels. Held by nuts on the inner brackets, "
         "two 10 mm nuts under the door-window outlets and screws at the console; comes out through the door opening "
         "after the wheel, the column cowls and stalks are off",
         "Creaks and rattles (hard plastic, loose lower screws); moisture from the windscreen runs onto the connectors "
         "and the fuse box below; warped top pad near the windscreen.")
for ys, prof in (([-0.666, -0.660, -0.65, -0.62, -0.56, -0.4, -0.2, 0.0, 0.115, 0.130], DASH_OUT),
                 ([0.130, 0.142, 0.155], DASH_MID),
                 ([0.155, 0.26, 0.39, 0.495], DASH_CUT),
                 ([0.495, 0.530, 0.563], DASH_MID),
                 ([0.563, 0.58, 0.61, 0.65, 0.660, 0.666], DASH_OUT)):
    P.loft([dash_section(y, prof) for y in ys], "dash", sharp=50)
# windscreen demister outlet
for y0, y1 in ((-0.52, -0.02), (0.02, 0.52)):
    P.sheet(lambda u, v: V((-0.622 - 0.030 * u, y0 + (y1 - y0) * v, 1.0305 + 0.0125 * u)), 1, 1, "dash_dark", 0.002)
    for i in range(26):
        y = y0 + (y1 - y0) * (i + 0.5) / 26
        P.box((-0.637, y, 1.0385), (0.030, 0.0025, 0.003), "dash_mid", rot=(0, 22, 0))
# door-window outlets on the top corners
for s in (1, -1):
    P.box((-0.70, s * 0.642, 1.0405), (0.070, 0.030, 0.004), "dash_dark", 0.0015, rot=(s * -6, 0, 0))
    for i in range(6):
        P.box((-0.675 - 0.010 * i, s * 0.642, 1.0435), (0.002, 0.026, 0.003), "dash_mid", rot=(s * -6, 0, 0))

# side vents
for s in (1, -1):
    F = Face((-0.901, s * 0.640, 0.945), (-1, 0, 0.0))
    F.ext(P, rr(0, 0, 0.098, 0.106, 0.012), -0.030, 0.034, "dash", 0.002, [rr(0, 0, 0.082, 0.092, 0.007)])
    vent(P, Face((-0.904, s * 0.640, 0.945), (-1, 0, 0)), 0, 0, 0.082, 0.092, 6)

# centre stack: leaning face, everything on it above Z 0.80
ST = Face((-0.945, 0, 0.803), (-0.235, 0, 0.052))
top = ST.at(0, 0.240)
prof = [(-0.945, 0.803), (top.x, top.z), (top.x + 0.012, top.z + 0.012), (top.x + 0.05, 1.056), (-0.74, 1.056), (-0.74, 1.04),
        (-0.84, 1.03), (-0.88, 0.803)]
P.loft([[V((x + (0.004 if abs(y) > 0.134 else 0), y, z)) for x, z in prof] for y in (-0.138, -0.134, 0.134, 0.138)], "dash", sharp=35)
for u in (-0.062, 0.062):
    vent(P, ST, u, 0.196, 0.116, 0.074, 6)
lower(P, ZDASH, 0.80)
P.done()

P = part("Heater_controls", "air distribution slider (left = face vents, middle = windscreen, right = feet), temperature knob (16-28 C, "
         "automatic control unit) and 4-speed fan knob; four button positions beside it, the upper right one is the hazard switch",
         "Automatic temperature control stuck hot or cold: heater flap gear motor, cabin temperature sensor in the roof "
         "lamp or this control unit; fan only on speed 4 = burnt fan resistor; dead bulbs behind the scale.")
ST.rect(P, 0, 0.137, 0.250, 0.032, -0.001, 0.004, "dash_dark", 0.005, 0.001)
ST.rect(P, 0, 0.131, 0.190, 0.005, 0.003, 0.0006, "face", 0.002)
for i in range(29):
    if i not in (0, 1, 13, 14, 15, 27, 28):
        ST.rect(P, -0.084 + 0.006 * i, 0.144, 0.0015, 0.008, 0.003, 0.0004, "mark", 0.0003)
for u, s in ((-0.084, "FACE"), (0.0, "SCREEN"), (0.084, "FEET")):
    ST.text(P, s, u, 0.144, 0.0055, "mark", 0.0034)
ST.rect(P, -0.070, 0.133, 0.015, 0.020, 0.003, 0.014, "dash_dark", 0.004, 0.002)
ST.rect(P, 0, 0.089, 0.182, 0.060, -0.001, 0.005, "dash_dark", 0.003, 0.001)
for u, labels in ((-0.043, ("16", "18", "20", "22", "24", "26", "28")), (0.043, ("0", "1", "2", "3", "4"))):
    hh = 0.0040
    n = len(labels)
    for i, s in enumerate(labels):
        a = math.radians(200 - 220 * i / (n - 1)) if n > 5 else math.radians(160 - 140 * i / (n - 1))
        ST.text(P, s, u + 0.0275 * math.cos(a), 0.087 + 0.0275 * math.sin(a), 0.0062, "mark", hh + 0.0004)
    for i in range(24):
        a = math.radians(205 - 230 * i / 23)
        m = "mark_blue" if i < 7 else "mark" if i < 16 else "mark_red"
        if n == 5:
            m = "mark_blue" if 4 < i < 19 else "mark"
        ST.rect(P, u + 0.0213 * math.cos(a), 0.087 + 0.0213 * math.sin(a), 0.0026, 0.0014, hh, 0.0004, m, 0.0003)
    P.lathe(ST.at(u, 0.087, hh), ST.n, [(0.0195, 0), (0.0195, 0.004), (0.0175, 0.006), (0.0165, 0.007), (0, 0.007)], "dash_mid", 40)
    a = math.radians(205 if n > 5 else 150)
    d = V((math.cos(a), math.sin(a)))
    q = V((-d.y, d.x))
    ends = [d * 0.019 + q * 0.004, d * -0.019 + q * 0.005, d * -0.019 - q * 0.005, d * 0.019 - q * 0.004]
    ST.ext(P, k.round_poly([(u + e.x, 0.087 + e.y) for e in ends], 0.003, 3), hh + 0.006, 0.013, "dash_dark", 0.0015)
    e = [d * 0.018 + q * 0.0008, d * 0.007 + q * 0.0008, d * 0.007 - q * 0.0008, d * 0.018 - q * 0.0008]
    ST.ext(P, [(u + t.x, 0.087 + t.y) for t in e], hh + 0.019, 0.0004, "mark")
for u in (-0.1105, 0.1105):
    for v in (0.0745, 0.1035):
        if not (u > 0 and v > 0.09):
            key(P, ST, u, v)
lower(P, ZDASH, 0.80)
P.done()

P = part("Hazard_switch", "hazard warning button, upper right of the heater panel; works with the ignition off too",
         "Burnt contacts in the hazard switch also kill the normal indicators (their supply goes through it).")
key(P, ST, 0.1105, 0.1035)
ST.ext(P, [(0.1035, 0.0985), (0.1175, 0.0985), (0.1105, 0.1105)], 0.0056, 0.0006, "mark_red",
       holes=[[(0.1062, 0.1000), (0.1148, 0.1000), (0.1105, 0.1075)]])
lower(P, ZDASH, 0.80)
P.done()

P = part("Onboard_monitor", "indicator unit of the on-board control system: car outline (open door) and lamps for oil level, washer fluid, "
         "coolant level, brake/side lamps, pad wear, driver's belt; runs a self-test for 4 s after ignition on",
         "False warnings from the level sensors in the expansion and washer tanks or from door switches; check the sensor "
         "plug before the unit. The unit is only a warning display, the engine runs without it.")
ST.rect(P, -0.064, 0.030, 0.121, 0.050, -0.001, 0.005, "dash_dark", 0.003, 0.001)
ST.ext(P, k.round_poly([(-0.075, 0.011), (-0.053, 0.011), (-0.053, 0.049), (-0.075, 0.049)], 0.008, 5), 0.004, 0.0004, "mark",
       holes=[k.round_poly([(-0.074, 0.012), (-0.054, 0.012), (-0.054, 0.048), (-0.074, 0.048)], 0.0072, 5)])
ST.ext(P, rr(-0.064, 0.029, 0.016, 0.017, 0.004), 0.004, 0.0004, "mark", holes=[rr(-0.064, 0.029, 0.0142, 0.0152, 0.0035)])
for s in (1, -1):
    for v in (0.022, 0.033):
        a, b = V((-0.064 + s * 0.012, v)), V((-0.064 + s * 0.021, v - 0.006))
        ST.ext(P, [a, b, b + V((0, 0.0011)), a + V((0, 0.0011))], 0.004, 0.0004, "mark_red")
for u, v, s, m in ((-0.103, 0.044, "OIL", "mark_amber"), (-0.103, 0.030, "WASH", "mark_amber"), (-0.103, 0.016, "TEMP", "mark_amber"),
                   (-0.025, 0.044, "LAMP", "mark_amber"), (-0.025, 0.030, "PADS", "mark_amber"), (-0.025, 0.016, "BELT", "mark_red")):
    ST.text(P, s, u, v, 0.0062, m, 0.0044)
lower(P, ZDASH, 0.80)
P.done()

P = part("Clock", "analogue clock with the setting button on its right (some cars have a trip computer here)",
         "Stops when its fuse or the dry solder joints fail.")
ST.rect(P, 0.064, 0.030, 0.121, 0.050, -0.001, 0.005, "dash_dark", 0.003, 0.001)
ST.rect(P, 0.052, 0.030, 0.064, 0.044, 0.004, 0.0005, "face", 0.002)
for i in range(12):
    a = math.radians(30 * i)
    if i % 3:
        ST.rect(P, 0.052 + 0.018 * math.cos(a), 0.030 + 0.018 * math.sin(a), 0.002, 0.002, 0.0045, 0.0003, "mark", 0.0003)
for s, a in (("12", 90), ("3", 0), ("6", -90), ("9", 180)):
    ST.text(P, s, 0.052 + 0.0175 * math.cos(math.radians(a)), 0.030 + 0.0175 * math.sin(math.radians(a)), 0.0065, "mark", 0.0048)
for a, ln in ((25, 0.017), (-150, 0.011)):
    d = V((math.cos(math.radians(a)), math.sin(math.radians(a))))
    q = V((-d.y, d.x)) * 0.0007
    o = V((0.052, 0.030))
    ST.ext(P, [o + q, o + d * ln + q, o + d * ln - q, o - q], 0.005, 0.0005, "needle")
P.cyl(ST.at(0.052, 0.030, 0.0045), ST.at(0.052, 0.030, 0.0065), 0.0025, "dash_mid")
P.cyl(ST.at(0.107, 0.030, 0.004), ST.at(0.107, 0.030, 0.007), 0.0045, "dash_mid")
lower(P, ZDASH, 0.80)
P.done()

# --- Instrument hood and its switches ---
def arch(wb, ws, zb, zs, zt, r=0.03, right=(1, 1)):
    """Trapezoid arch outline in (y, z) about the driver's centre line."""
    pts = [(-wb, zb), (wb, zb), (wb * 0.985, zb + 0.35 * (zs - zb)), (ws, zs), (ws * 0.55, zt), (-ws * 0.55, zt), (-ws, zs),
           (-wb * 0.985, zb + 0.35 * (zs - zb))]
    pts = [(a if a > 0 else a * (right[0] if z < zb + 0.5 * (zs - zb) else right[1]), z) for a, z in pts]      # the centre stack limits the right flank
    return [(CY + a, b) for a, b in k.round_poly(pts, r, 5)]


HO = arch(0.234, 0.168, 0.892, 1.014, 1.031, right=(0.79, 0.88))
HI = arch(0.180, 0.118, 0.902, 0.998, 1.013, 0.02, (0.875, 0.95))


def hood_x(z, x_low, x_top):
    return x_low + (x_top - x_low) * (z - 0.90) / 0.19


P = part("Instrument_hood", "anti-glare hood over the instruments; its right flank carries the rear fog lamp and heated rear window "
         "buttons with their lamps, the left flank the exterior light switch and a blank (or the front fog lamp switch)",
         "Light switch contacts burn (headlamp current without extra relays): dim or flickering side lamps.")
rings = [[V((hood_x(z, xa, xb), y, z)) for y, z in ol] for ol, xa, xb in
         ((HO, -0.700, -0.700), (HO, -0.850, -0.862), (HO, -0.880, -0.897), (HI, -0.878, -0.895), (HI, -0.845, -0.86), (HI, -0.785, -0.765))]
P.loft(rings, "dash", cap=False, sharp=42)
P.extrude([(z, -y) for y, z in HI], (-0.752, 0, 0), (1, 0, 0), 0.002, "dash_dark", (0, 0, 1))              # dark back wall behind the cluster
for s in (1, -1):
    for v, icon in ((0.914, None), (0.942, None), (0.968, None)) if s < 0 else ((0.918, None), (0.948, None)):
        half = 0.207 - 0.62 * max(0, v - 0.935) if s > 0 else 0.1715 - 0.55 * max(0, v - 0.935)
        F = Face((hood_x(v, -0.8805, -0.8975), CY + s * half, v), (-0.996, 0, 0.09))
        key(P, F, 0, 0, 0.024 if s > 0 else 0.019 if v < 0.96 else 0.017)
        if s < 0:
            P.cyl(F.at(-0.009, 0.010, 0.004), F.at(-0.009, 0.010, 0.0062), 0.0018, "mark_amber" if v > 0.92 else "mark_green", seg=10)
P.done()

# --- Instrument cluster: positions in pixels of the vazbook picture 0147 ---
CL = Face((-0.800, CY, 0.951), (-0.968, 0, 0.25))
S = 0.00046


def px(x, y):
    return (x - 370) * S, (225 - y) * S


P = part("Instrument_cluster", "instrument cluster: coolant temperature, rev counter, speedometer (sensor on the gearbox), fuel gauge, LCD "
         "odometer and warning lamps; two plugs on the back, white X1 and red X2. Bottom row left: airbag (blank), oil "
         "pressure, handbrake, battery; middle: hazard, engine; right: main beam, brake fluid, side lamps, fuel reserve",
         "Speedometer dead or jumping: speed sensor on the gearbox or its plug. All needles drop at once: dry solder joints "
         "or the ground on X1. Coolant gauge reads low: its own single-wire sensor in the head, not the ECU's sensor.")
bez = k.round_poly([px(48, 312), px(692, 312), px(668, 215), px(560, 118), px(180, 118), px(72, 215)], 0.012, 5)
CL.ext(P, bez, -0.040, 0.0400, "plastic_black")
CL.ext(P, k.round_poly([px(58, 305), px(682, 305), px(658, 218), px(556, 125), px(184, 125), px(82, 218)], 0.011, 5), 0.0, 0.0006, "face")


def dial(cx, cy, r, a0, a1, n, major, labels, red=None, needle=None, hub=0.0065, ts=0.0088, rl=1.22):
    u0, v0 = px(cx, cy)
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        d, q = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
        big = i % major == 0
        w, l0 = (0.0006, r * 0.84) if big else (0.00035, r * 0.90)
        m = "mark_red" if red and red[0] <= i <= red[1] else "mark"
        o = V((u0, v0))
        CL.ext(P, [o + d * r + q * w, o + d * l0 + q * w, o + d * l0 - q * w, o + d * r - q * w], 0.0006, 0.0003, m)
        if big and labels and labels[i // major]:
            CL.text(P, labels[i // major], u0 + d.x * r * rl, v0 + d.y * r * rl, ts, "mark", 0.0009)
    if red:                                  # red arc
        for i in range(red[0] * 3, red[1] * 3):
            a = [math.radians(a0 + (a1 - a0) * (i + j) / (3 * n)) for j in (0, 1)]
            CL.ext(P, [(u0 + t * math.cos(b), v0 + t * math.sin(b)) for b, t in ((a[0], r), (a[0], r * 0.86), (a[1], r * 0.86), (a[1], r))],
                   0.0006, 0.0003, "mark_red")
    a = math.radians(needle if needle is not None else a0)
    d, q = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
    o = V((u0, v0))
    CL.ext(P, [o - d * r * 0.1 + q * 0.0012, o - d * r * 0.1 - q * 0.0012, o + d * r * 0.88 - q * 0.0004, o + d * r * 0.88 + q * 0.0004],
           0.0032, 0.0008, "needle")
    P.lathe(CL.at(u0, v0, 0.0006), CL.n, [(hub, 0), (hub, 0.004), (hub * 0.8, 0.005), (0, 0.005)], "dash_mid", 24)


dial(267, 222, 0.0330, 210, -30, 16, 2, [str(i) for i in range(0, 90, 10)], (12, 16))
dial(453, 222, 0.0330, 210, -30, 20, 2, [str(i) for i in range(0, 220, 20)], None, None, 0.0065, 0.0074)
dial(140, 228, 0.0200, 195, 105, 4, 2, ["50", "90", "130"], (3, 4), None, 0.005, 0.0065, 1.38)
dial(582, 228, 0.0200, 75, -15, 4, 2, ["1", "1/2", "0"], (4, 4), -15, 0.005, 0.0065, 1.33)
CL.text(P, "x100 rpm", *px(267, 190), 0.0050, "mark", 0.0008)
CL.text(P, "km/h", *px(453, 190), 0.0055, "mark", 0.0008)
u, v = px(453, 272)
CL.rect(P, u, v, 0.034, 0.018, 0.0006, 0.0006, "lcd", 0.001)
CL.text(P, "------\n   ---", u, v, 0.0068, "face", 0.0013)
u, v = px(527, 283)
P.cyl(CL.at(u, v, 0.0), CL.at(u, v, 0.008), 0.0028, "plastic_black", seg=16)
for x, s in ((345, -1), (375, 1)):           # indicator arrows
    u, v = px(x, 143)
    CL.ext(P, [(u + s * a, v + b) for a, b in ((0.006, 0), (0, 0.006), (0, 0.0025), (-0.005, 0.0025), (-0.005, -0.0025), (0, -0.0025), (0, -0.006))],
           0.0006, 0.0004, "mark_green")
u, v = px(359, 262)
CL.ext(P, [(u - 0.0058, v - 0.0042), (u + 0.0058, v - 0.0042), (u, v + 0.0058)], 0.0006, 0.0004, "mark_red",
       holes=[[(u - 0.0032, v - 0.0026), (u + 0.0032, v - 0.0026), (u, v + 0.0028)]])


def ring_icon(x, y, txt, m, r=0.0042):
    a, b = px(x, y)
    circ = [(a + r * math.cos(t * math.pi / 8), b + r * math.sin(t * math.pi / 8)) for t in range(16)]
    CL.ext(P, circ, 0.0006, 0.0004, m, holes=[[(a + (q[0] - a) * 0.8, b + (q[1] - b) * 0.8) for q in circ]])
    CL.text(P, txt, a, b, 0.0062, m, 0.0009)


ring_icon(147, 288, "P", "mark_red")
ring_icon(612, 288, "!", "mark_red")
ring_icon(75, 288, "", "mark_amber", 0.003)
u, v = px(180, 288)                          # battery
CL.ext(P, [(u - .0055, v - .0035), (u + .0055, v - .0035), (u + .0055, v + .0028), (u + .0038, v + .0028), (u + .0038, v + .004), (u + .002, v + .004),
           (u + .002, v + .0028), (u - .002, v + .0028), (u - .002, v + .004), (u - .0038, v + .004), (u - .0038, v + .0028), (u - .0055, v + .0028)],
       0.0006, 0.0004, "mark_red", holes=[[(u - .0046, v - .0026), (u + .0046, v - .0026), (u + .0046, v + .0019), (u - .0046, v + .0019)]])
CL.text(P, "- +", u, v - 0.0003, 0.0055, "mark_red", 0.0009)
u, v = px(112, 288)                          # oil can
CL.ext(P, [(u - .006, v + .001), (u - .003, v + .001), (u - .003, v - .003), (u + .003, v - .003), (u + .0065, v + .0025), (u + .0055, v + .003),
           (u + .0025, v + .0008), (u + .0005, v + .0008), (u + .0005, v + .003), (u - .001, v + .003), (u - .001, v + .0018), (u - .006, v + .0022)],
       0.0006, 0.0004, "mark_red")
for x, m in ((577, "mark_blue"), (648, "mark_green")):      # main beam, side lamps
    u, v = px(x, 288)
    CL.ext(P, [(u + .001, v - .0035), (u + .001, v + .0035), (u + .0035, v + .0025), (u + .005, v), (u + .0035, v - .0025)], 0.0006, 0.0004, m)
    for i in range(4):
        CL.rect(P, u - 0.0025, v - 0.003 + 0.002 * i, 0.005, 0.0007, 0.0006, 0.0004, m, 0.0002)
u, v = px(645, 256)                          # fuel reserve
CL.rect(P, u, v, 0.0050, 0.0075, 0.0006, 0.0004, "mark_amber", 0.0008)
CL.rect(P, u, v + 0.0018, 0.0032, 0.0022, 0.0010, 0.0002, "face", 0.0003)
P.done()

P = part("Lamp_check_engine", "engine management lamp (amber, bottom middle of the cluster). Shown lit here so that it is easy to find. "
         "It must light with the ignition on and go out shortly after start; it is driven by the ECU, not by the immobiliser",
         "Lit while driving: a stored fault code, read it with a tester. Does not light at all with the ignition on: burnt "
         "bulb, or the ECU has no supply or ground (main relay, its fuses) - a useful first clue when the engine does not start.")
u, v = px(359, 289)
eng = [(-.0065, -.002), (-.005, -.002), (-.005, -.0035), (.001, -.0035), (.003, -.0045), (.005, -.0045), (.005, -.002), (.0065, -.002),
       (.0065, .002), (.005, .002), (.004, .0035), (.001, .0035), (.001, .0045), (.003, .0045), (.003, .0055), (-.003, .0055), (-.003, .0045),
       (-.001, .0045), (-.001, .0035), (-.004, .0035), (-.005, .002), (-.0065, .002)]
CL.ext(P, [(u + a, v + b) for a, b in eng], 0.0006, 0.0006, "check_on",
       holes=[[(u + a, v + b) for a, b in ((-.0038, -.0024), (.0012, -.0024), (.0036, -.0032), (.0036, .001), (.0030, .0022), (-.0034, .0022), (-.0038, .001))]])
P.done()

# --- Lower driver panels (above the fuse box and beside the column) ---
P = part("Dash_panel_driver", "lower driver panels either side of the column: headlamp levelling knob on the left, "
         "instrument light dimmer on the right. The fuse and relay box sits below the left one, its lid opens downwards",
         "Hydraulic headlamp levelling leaks and the beam stays low; the knob is pulled off, below it a 21 mm nut.")
KN = Face((-0.894, 0.546, 0.8555), (-0.975, 0, -0.22))
KR = Face((-0.894, 0.2025, 0.8555), (-0.975, 0, -0.22))
KN.rect(P, 0, 0, 0.298, 0.104, -0.004, 0.004, "dash", 0.010, 0.0015)
P.box((-0.846, CY, 0.887), (0.004, 0.190, 0.050), "dash")
KR.rect(P, 0.0, 0, 0.119, 0.104, -0.004, 0.004, "dash", 0.010, 0.0015)
P.lathe(KN.at(0.016, 0, 0), KN.n, [(0.024, 0), (0.024, 0.004), (0.020, 0.005), (0.019, 0.016), (0.017, 0.018), (0, 0.018)], "dash_dark", 28)
KN.rect(P, 0.016, 0.010, 0.002, 0.012, 0.018, 0.0004, "mark", 0.0005)
for i, a in enumerate((130, 90, 50, 10)):
    KN.text(P, str(i), 0.016 + 0.031 * math.cos(math.radians(a)), 0.031 * math.sin(math.radians(a)), 0.007, "mark", 0.0003)
P.lathe(KR.at(-0.034, 0.012, 0), KR.n, [(0.013, 0), (0.013, 0.003), (0.009, 0.004), (0.008, 0.015), (0.006, 0.017), (0, 0.017)], "dash_dark", 24)
P.done()

# --- Passenger side: shelf edge and glovebox ---
P = part("Dash_panel_passenger", "passenger side below the top pad: shelf ledge above the glovebox and the outer end panel; the right "
         "inner dash bracket screw is reached through the glovebox opening",
         "Lower screws torn out of the plastic after earlier work behind the dash.")
P.loft([[V((x, y, z)) for x, z in ((-0.884, 0.878), (-0.915, 0.872), (-0.920, 0.862), (-0.912, 0.852), (-0.880, 0.852), (-0.700, 0.862), (-0.700, 0.870))]
        for y in (-0.700, -0.150)], "dash", sharp=35)
F = Face((-0.900, -0.642, 0.772), (-0.985, 0, -0.17))
F.rect(P, 0, 0, 0.100, 0.156, -0.004, 0.004, "dash", 0.010, 0.0015)
F = Face((-0.900, -0.178, 0.826), (-0.985, 0, -0.17))
F.rect(P, 0, 0, 0.055, 0.048, -0.004, 0.004, "dash", 0.006, 0.0015)
P.done()

GB = Face((-0.900, -0.398, 0.772), (-0.985, 0, -0.17))
P = part("Glovebox_lid", "glovebox lid with two latches, hinged at the bottom edge",
         "Broken latches or hinge pins, lid drops open on bumps.")
GB.rect(P, 0, 0, 0.372, 0.156, -0.004, 0.010, "dash", 0.012, 0.003)
GB.ext(P, rr(0, 0, 0.335, 0.122, 0.010), 0.006, 0.0006, "dash_mid", 0, [rr(0, 0, 0.332, 0.119, 0.009)])
for u in (-0.022, 0.022):
    GB.rect(P, u, 0.040, 0.036, 0.026, 0.005, 0.002, "dash_dark", 0.003)
    GB.rect(P, u, 0.044, 0.030, 0.012, 0.006, 0.006, "dash_mid", 0.002, 0.001)
pivot(P.done(), GB.at(0, -0.078), "rotation_euler.y, - = opens (top comes back and down), 0 .. -75 deg; estimated")
P = part("Glovebox_bin", "glovebox tray behind the lid (open top part towards the heater side)", "")
for ce, sz in (((-0.785, -0.398, 0.712), (0.19, 0.350, 0.003)), ((-0.691, -0.398, 0.776), (0.003, 0.350, 0.130)),
               ((-0.785, -0.224, 0.776), (0.19, 0.003, 0.130)), ((-0.785, -0.572, 0.776), (0.19, 0.003, 0.130))):
    P.box(ce, sz, "dash_dark")
P.done()

# =================================================================================================
# STEERING WHEEL, COLUMN, STALKS
# =================================================================================================
WHEEL, JOINT = V((-1.02, CY, 0.93)), V((-0.52, CY, 0.64))
AX = (JOINT - WHEEL).normalized()
W = Face(WHEEL, -AX)                         # u to the driver's right, v up the wheel, h towards the driver
R = 0.176

P = part("Steering_wheel", "steering wheel 380 mm, four spokes, wide horn pad with the brand strip; the pad pulls off, below it the 24 mm nut. "
         "Mark wheel and shaft before pulling it off",
         "Horn silent: worn contact ring under the wheel or broken pad contacts. Wheel off-centre after tie-rod work = wrong toe.",
         SRC + "; diameter 380 mm from Za rulem 2000/09")
P.tube([W.at(R * math.cos(a), R * math.sin(a), 0) for a in [2 * math.pi * i / 72 for i in range(73)]], 0.0142, "plastic_black", smooth=False, seg=16, cap=False)
for sgn in (1, -1):
    for a0, a1, w0, w1 in ((8, 12, 0.030, 0.017), (-38, -48, 0.026, 0.015)):
        secs = []
        for i in range(8):
            t = i / 7
            a = math.radians(a0 + (a1 - a0) * t)
            r = 0.045 + (R - 0.048) * t
            d, q = V((math.cos(a), math.sin(a))), V((-math.sin(a), math.cos(a)))
            wd, th, h = w0 + (w1 - w0) * t, 0.020 - 0.008 * t, -0.012 + 0.010 * t + 0.010 * math.sin(math.pi * t)
            secs.append([W.at(sgn * (d.x * r + q.x * x), d.y * r + q.y * x, h + z) for x, z in k.superellipse(2 * wd, th, 16, 3)])
        P.loft(secs, "plastic_black")
P.lathe(W.at(0, 0, -0.050), W.n, [(0.030, 0), (0.034, 0.010), (0.050, 0.030), (0.052, 0.045), (0, 0.045)], "plastic_black", 32)
pad = k.round_poly([(-0.052, -0.062), (0.052, -0.062), (0.082, -0.005), (0.080, 0.036), (-0.080, 0.036), (-0.082, -0.005)], 0.018, 5)
secs = [[W.at(x * s, (y + 0.013) * s - 0.013, h) for x, y in pad] for s, h in ((1.0, -0.012), (1.0, 0.012), (0.97, 0.021), (0.88, 0.027), (0.6, 0.0305), (0.2, 0.032))]
P.loft(secs, "dash", sharp=60)
W.rect(P, 0, 0.024, 0.120, 0.013, 0.022, 0.0105, "dash_mid", 0.003, 0.001)
W.text(P, "L A D A", 0, 0.024, 0.0095, "mark", 0.0328)
pivot(P.done(), WHEEL, "rotation_euler.z, + = left (anticlockwise for the driver), 0 = straight ahead, -720 .. +720 deg (4 turns lock to lock)", -AX)

P = part("Steering_column", "tilting column tube with the upper shaft; it ends in the upper yoke of the universal joint, which belongs to Chassis_L3 "
         "(Universal_joint_steering_upper) like the intermediate shaft that goes on through the bulkhead opening to the rack. Two bracket bolts at the top, tilt lever below",
         "Knocks over bumps: worn universal joint; play up and down: worn column bearings; tilt lever slips.")
P.cyl(WHEEL + AX * 0.045, WHEEL + AX * 0.13, 0.011, "steel")
P.cyl(WHEEL + AX * 0.12, WHEEL + AX * 0.46, 0.022, "steel_dark")
P.cyl(WHEEL + AX * 0.46, JOINT - AX * 0.036, 0.0105, "steel")
B = WHEEL + AX * 0.30
P.box(B + V((0, 0, 0.034)), (0.085, 0.120, 0.004), "steel_dark", rot=(0, 30, 0))
for s in (1, -1):
    P.box(B + V((0, s * 0.028, 0.004)), (0.075, 0.004, 0.062), "steel_dark", 0.0015, rot=(0, 30, 0))
    P.bolt(B + V((0, s * 0.048, 0.031)), (-0.5, 0, -0.866), 0.008)
    P.tube([B + V((0, s * 0.055, 0.036)), B + V((0.03, s * 0.055, 0.075)), (-0.66, CY + s * 0.055, 0.895)], 0.004, "steel_dark")
P.cyl(B + V((0, -0.045, -0.018)), B + V((0, 0.045, -0.018)), 0.005, "steel", seg=12)
P.tube([B + V((0, 0.040, -0.018)), B + V((-0.05, 0.045, -0.040)), B + V((-0.110, 0.030, -0.060)), B + V((-0.135, 0.020, -0.066))],
       lambda t: 0.004 + 0.004 * max(0, t - 0.6), "steel_dark")
P.done()


def cowl(upper):
    """Half shell of the column cowl split along its middle plane."""
    secs = []
    for d, w, h in ((0.052, 0.098, 0.082), (0.060, 0.106, 0.090), (0.120, 0.112, 0.100), (0.165, 0.110, 0.098), (0.205, 0.100, 0.088)):
        o = Face(WHEEL + AX * d, -AX)
        ol = [(x, y) for x, y in k.superellipse(w, h, 40, 4.5)]
        sg = 1 if upper else -1
        half = sorted([(x, y) for x, y in ol if y * sg > 1e-4], key=lambda q: math.atan2(q[1] * sg, q[0]))
        half = [(w / 2, 0.0006 * sg)] + half + [(-w / 2, 0.0006 * sg)]
        secs.append([o.at(x, y - 0.004) for x, y in half] + [o.at(x * 0.94, max(y * sg - 0.003, 0.0004) * sg - 0.004) for x, y in half[::-1]])
    return secs


for nm, up in (("Steering_column_cowl_upper", True), ("Steering_column_cowl_lower", False)):
    P = part(nm, "half of the column cowl; the lower half is held by screws from below, the upper one lifts off after it. "
             "The ignition lock comes through the right side (Immobiliser part)" if not up else
             "upper half of the column cowl; take it off for access to the stalk switches",
             "Cracked screw posts after careless removal.")
    P.loft(cowl(up), "dash", sharp=50)
    if not up:
        for d, u in ((0.09, 0.025), (0.09, -0.025), (0.17, 0.0)):
            o = Face(WHEEL + AX * d, -AX)
            P.cyl(o.at(u, -0.052 + (0.004 if d < 0.1 else 0)), o.at(u, -0.0555 + (0.004 if d < 0.1 else 0)), 0.0045, "steel_dark", seg=12)
    P.done()

for nm, s, note, fault in (
        ("Stalk_left", -1, "left stalk: indicators (up = right, down = left), main beam pushed forward, flash pulled",
         "Indicators do not self-cancel (broken cam finger under the wheel), main beam does not hold."),
        ("Stalk_right", 1, "right stalk: wipers (single, intermittent, slow, fast), washer pulled; extra positions for the rear wiper on the hatchback",
         "Intermittent wipe lost: relay or stalk contacts.")):
    P = part(nm, note, fault)
    o = Face(WHEEL + AX * 0.082, -AX)
    pts = [o.at(s * a, b, h) for a, b, h in ((0.045, 0.010, 0), (0.075, 0.013, 0.004), (0.115, 0.020, 0.012), (0.158, 0.030, 0.016))]
    P.tube(pts, lambda t: 0.0055 + 0.0045 * min(1, max(0, t - 0.25) * 2), "plastic_black", seg=16)
    P.ball(pts[-1], 0.0100, "plastic_black", (0.8, 1, 0.8))
    P.lathe(o.at(s * 0.050, 0.011, 0), o.r * s, [(0.013, 0), (0.012, 0.006), (0.007, 0.010)], "rubber", 20)
    o2 = Face(pts[2], -AX)
    P.text("<  >" if s < 0 else "0 1 2", o2.at(0, 0, 0.0110), o2.n, o2.up, 0.007, "mark")
    P.done()

# =================================================================================================
# PEDALS (tops and pads where the clutch cable and brake booster expect them)
# =================================================================================================
PZ = V((-0.60, 0, 0.74))
YB, YC, YA = 0.265, 0.455, 0.203             # brake (in line with the measured booster), clutch, accelerator
VB_PED = ("order and construction: vazbook.ru 2110, brake pedal removal (pictures 1294-1299: box bracket of its own that comes off with the booster, cranked arm) "
          "and clutch cable removal (0778-0782: cable eye beside the booster, clutch pedal left of the steering joint); brake Y from the booster measured in photos of the car, the rest estimated")
P = part("Pedal_block", "two separate brackets on the bulkhead, the steering column passes between them: right a box with the brake pedal, held by the booster studs "
         "from the engine bay, brake light switch above the arm; left the bracket of the clutch pedal",
         "Brake light switch: lamps never light or stay on - turn it to adjust, two wires (unplug it when the dash comes out).", VB_PED)
for yc, hw in ((YB, 0.033), (YC, 0.036)):
    P.box((-0.5575, yc, 0.742), (0.004, 2 * hw + 0.004, 0.090), "steel_dark", 0.001, rot=(0, -13, 0))
    for y in (yc - hw, yc + hw):
        P.extrude(k.round_poly([(-0.035, -0.045), (0.035, -0.052), (0.040, -0.004), (0.020, 0.030), (-0.020, 0.030)], 0.008, 3),
                  (-0.597, y - 0.0015, 0.742), (0, 1, 0), 0.003, "steel_dark", up=(0, 0, 1))
    P.cyl((PZ.x, yc - hw - 0.004, PZ.z), (PZ.x, yc + hw + 0.004, PZ.z), 0.006, "steel", seg=16)
    for s in (-1, 1):
        P.bolt((PZ.x, yc + s * (hw + 0.004), PZ.z), (0, s, 0), 0.010)
        P.bolt((-0.5605 + 0.23 * 0.032, yc + s * 0.022, 0.774), (-1, 0, -0.2), 0.008, stud=0.006)
P.cyl((-0.600, YB, 0.792), (-0.640, YB, 0.780), 0.008, "plastic_black", seg=16)
P.cyl((-0.606, YB, 0.790), (-0.612, YB, 0.788), 0.012, "steel", seg=6)
P.box((-0.645, YB, 0.7785), (0.016, 0.014, 0.010), "plastic_white", 0.001)
P.box((-0.603, YB, 0.774), (0.004, 2 * 0.033, 0.034), "steel_dark", 0.001)
P.done()


def pedal(name, y, top, pad, w, h, note, faults, extra=None, travel=-18, crank=0.0):
    """crank: how far the pad stands to the left of the pivot (cranked arm)."""
    P = part(name, note, faults, VB_PED)
    t, b = V((top[0], y, top[1])), V((pad[0], y + crank, pad[1]))
    mid = t.lerp(b, 0.5) + V((-0.018, 0, -0.012))
    path = k.spline([t, t.lerp(b, 0.25) + V((-0.012, -0.25 * crank, -0.004)), mid, b + V((0.006, 0, 0.012))], 6)
    secs = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        n = d.cross(V((0, 1, 0)))
        wd = 0.030 - 0.008 * i / len(path)
        secs.append([p + n * a + V((0, q, 0)) for a, q in ((-wd / 2, -0.005), (wd / 2, -0.005), (wd / 2, 0.005), (-wd / 2, 0.005))])
    P.loft(secs, "steel_dark")
    P.cyl(t - V((0, 0.020, 0)), t + V((0, 0.020, 0)), 0.012, "steel_dark", seg=20)
    F = Face(b + V((-0.004, 0, -0.012 if w > 0.05 else 0.012)), (-0.83, 0, 0.55))
    F.rect(P, 0, 0, w, h, -0.004, 0.003, "steel_dark", 0.006)
    F.rect(P, 0, 0, w + 0.004, h + 0.004, -0.001, 0.008, "rubber", 0.008, 0.002)
    for i in range(int(h / 0.010)):
        F.rect(P, 0, -h / 2 + 0.008 + 0.010 * i, w - 0.010, 0.004, 0.006, 0.0022, "rubber", 0.0015)
    if extra:
        extra(P, t)
    pivot(P.done(), t, f"rotation_euler.y, - = pressed (pad moves forward), 0 .. {travel} deg; range estimated from the pedal travel; the short piece of cable or rod on it turns along")


def clutch_extra(P, t):
    e = t + V((0.012, 0, 0.040))
    P.extrude([(-0.008, -0.012), (0.046, -0.022), (0.046, -0.004), (-0.008, 0.012)], t - V((0, 0.003, 0)), (0, 1, 0), 0.006, "steel_dark")
    P.cyl(e - V((0, 0.010, 0)), e + V((0, 0.010, 0)), 0.004, "steel", seg=10)
    P.tube([e, e + V((0.022, 0, 0.002)), V((-0.566, e.y, e.z + 0.002))], 0.002, "steel", smooth=False)


def brake_extra(P, t):
    a = t + V((-0.004, 0, -0.030))
    P.cyl(a - V((0, 0.013, 0)), a + V((0, 0.013, 0)), 0.005, "steel", seg=12)
    e = V((-0.5478, 0.265, 0.7301))                         # end of Pushrod_brake_pedal in Bay_L3
    d = (e - a).normalized()
    for s in (1, -1):                                       # fork of the push rod round the arm
        P.loft([[p + V((0, s * 0.0095 + q, w)) for q, w in ((-0.0015, -0.007), (0.0015, -0.007), (0.0015, 0.007), (-0.0015, 0.007))]
                for p in (a - d * 0.008, a + d * 0.030)], "steel_dark")
    P.cyl(a + d * 0.026, a + d * 0.032, 0.011, "steel_dark", seg=16)
    P.cyl(a + d * 0.030, e, 0.005, "steel", seg=12)


pedal("Pedal_clutch", YC, (PZ.x, PZ.z), (-0.76, 0.38), 0.066, 0.052,
      "clutch pedal: the cable hooks on the arm above the pivot and leaves through the bulkhead",
      "Squeak or side play: worn plastic pivot bushes. Heavy pedal: cable fraying in its sheath; pedal falls to the floor: cable snapped or hook off.",
      clutch_extra, -19, -0.015)
pedal("Pedal_brake", YB, (PZ.x, PZ.z), (-0.76, 0.38), 0.076, 0.052,
      "brake pedal with the push rod to the vacuum booster",
      "Brake light switch sits above this arm. Pedal sinks slowly: master cylinder seals; rock hard: no vacuum in the booster.", brake_extra, -12, 0.022)


def throttle_extra(P, t):
    P.box((-0.560, t.y, 0.690), (0.004, 0.050, 0.060), "steel_dark", 0.001, rot=(0, -13, 0))
    P.box((-0.573, t.y - 0.022, 0.682), (0.034, 0.003, 0.030), "steel_dark")
    P.box((-0.573, t.y + 0.022, 0.682), (0.034, 0.003, 0.030), "steel_dark")
    e = t + V((0.006, 0, 0.045))
    P.cyl(t, e, 0.004, "steel_dark", seg=10)
    P.cyl(e, V((-0.560, e.y, e.z + 0.002)), 0.0015, "steel", seg=8)


pedal("Pedal_accelerator", YA, (-0.58, 0.68), (-0.78, 0.30), 0.042, 0.080,
      "accelerator pedal with its own bracket; pulls the throttle cable directly (no electronic throttle)",
      "Sticks or returns slowly: dry or kinked throttle cable; mat jammed under the pedal.", throttle_extra, -4)

# =================================================================================================
# GEAR LEVER, HANDBRAKE, TUNNEL COVER
# =================================================================================================
P = part("Gear_lever", "gear lever with knob; push down, then left and forward for reverse. The base joins the "
         "linkage rod of the gearbox under the floor at X=-0.87",
         "Vague shifting: worn linkage bush or a loose clamp on the rod below; grating reverse.",
         SRC + "; base position kept from L2 (gear linkage)")
base, kn = V((-0.865, 0, 0.335)), V((-1.020, 0, 0.640))
P.cyl(base, kn, 0.0065, "steel")
P.ball(base, 0.016, "plastic_black")
d = (kn - base).normalized()
P.lathe(kn - d * 0.030, d, [(0.0085, 0), (0.010, 0.010), (0.016, 0.026), (0.0215, 0.042), (0.0225, 0.052), (0.019, 0.063), (0.012, 0.068), (0, 0.069)], "plastic_black", 32)
tip = kn + d * 0.0395
P.text("1 3 5\nI-I-I\n2 4 R", tip, d, (1, 0, 0), 0.0062, "mark")
pivot(P.done(), base, "rotation_euler.y, + = forward (gears 1, 3, 5), - = back (2, 4, R), about -10 .. +10 deg; rotation_euler.x, + = to the right, "
      "- = to the left, about -8 .. +8 deg; estimated; the boot does not follow")
P = part("Gear_lever_boot", "leatherette boot of the gear lever with its frame", "Torn boot: noise and cold air from below.", SRC)
secs = []
for i in range(13):                          # pleated boot from a square foot to the lever
    t = i / 12
    ce = V((-0.918, 0, 0.452)).lerp(base.lerp(kn, 0.72), t) + V((0.012 * math.sin(math.pi * t), 0, 0))
    w = 0.120 * (1 - t) ** 1.25 + 0.024 + (0.005 if i % 2 else 0)
    ax = V((0, 0, 1)).lerp(d, t)
    fr = k.frame(ax, (1, 0, 0))
    secs.append([ce + fr @ V((x, y, 0)) for x, y in k.superellipse(w, w, 28, 5 - 3 * t)])
P.loft(secs, "dash_dark", sharp=80)
P.loft([[V((-0.918 + x * s, y * s, z)) for x, y in k.superellipse(0.200, 0.180, 32, 6)] for s, z in ((1.0, 0.402), (0.97, 0.448), (0.93, 0.456), (0.72, 0.456), (0.72, 0.402))],
       "dash", cap=False, sharp=40)
P.done()

HB_P, HB_G = V((-1.500, 0, 0.440)), V((-1.215, 0, 0.532))
P = part("Lever_handbrake", "handbrake lever: grip and release button point forward, pivot at the rear end of the slot (2110 tunnel cover "
         "picture). The pull rod to the equaliser hooks under the pivot",
         "More than 2-4 clicks: adjust at the equaliser under the car; worn ratchet teeth: lever drops by itself; "
         "lamp stays on: switch at the lever base.",
         SRC_LAYOUT)
d = (HB_G - HB_P).normalized()
n = V((0, 1, 0)).cross(d)
P.loft([[HB_P + d * a + n * x + V((0, y, 0)) for x, y in k.superellipse(h, w, 16, 5)] for a, h, w in ((-0.020, 0.030, 0.018), (0.02, 0.034, 0.020), (0.14, 0.024, 0.018), (0.17, 0.020, 0.018))], "steel_dark")
P.loft([[HB_P + d * a + n * x + V((0, y, 0)) for x, y in k.superellipse(h, w, 24, 3)] for a, h, w in
        ((0.135, 0.026, 0.024), (0.142, 0.032, 0.029), (0.20, 0.034, 0.031), (0.25, 0.031, 0.029), (0.285, 0.034, 0.030), (0.296, 0.026, 0.024))], "plastic_black", sharp=50)
P.cyl(HB_G - d * 0.004, HB_G + d * 0.012, 0.007, "plastic_grey", seg=16)
pivot(P.done(), HB_P, "rotation_euler.y, - = pulled up, 0 = released, 0 .. -20 deg (normal: holds after 2-4 clicks, about -6 .. -12 deg); angles estimated; "
      "Link_handbrake does not follow")
P = part("Bracket_handbrake", "pressed bracket of the handbrake lever with the pivot pin and the toothed sector, 4 bolts (10 mm) to the tunnel; the lamp switch sits in front",
         "Worn teeth of the sector: the lever jumps back. Lamp stays on or never comes on: switch or its wire.",
         SRC + "; parts after vazbook.ru (rychag ruchnogo tormoza)")
for t in range(9):                            # teeth of the sector
    q = math.radians(150 - 9 * t)
    P.box((HB_P.x + 0.044 * math.cos(q), 0, HB_P.z + 0.044 * math.sin(q)), (0.004, 0.003, 0.006), "steel", rot=(0, 90 - math.degrees(q), 0))
P.extrude([(0.041 * math.sin(math.radians(150 - 9 * t)), -0.041 * math.cos(math.radians(150 - 9 * t))) for t in range(9)] + [(0, 0)], (HB_P.x, -0.0015, HB_P.z), (0, 1, 0), 0.003, "steel_dark")
for x, y in ((0.052, 0.019), (0.052, -0.019), (-0.040, 0.019), (-0.040, -0.019)):
    P.bolt((HB_P.x + x, y, 0.405), (0, 0, 1), 0.006)
P.cyl(HB_P - V((0, 0.022, 0)), HB_P + V((0, 0.022, 0)), 0.006, "steel", seg=12)
for s in (1, -1):
    P.extrude(k.round_poly([(-0.038, -0.040), (-0.038, 0.050), (0.010, 0.020), (0.012, -0.018)], 0.008, 3), (HB_P.x, s * 0.0155 - 0.001, HB_P.z), (0, 1, 0), 0.002, "steel_dark")
P.box((HB_P.x + 0.005, 0, 0.4035), (0.110, 0.048, 0.003), "steel_dark")
P.box((HB_P.x + 0.075, 0.018, 0.424), (0.022, 0.010, 0.016), "plastic_white", 0.001)
P.done()

X0, X1 = -1.030, -1.690                      # tunnel cover ends
YL, YR = 0.062, -0.098


def cover_z(x):
    t = (x - X0) / (X1 - X0)
    return 0.452 + 0.020 * min(1, max(0, (t - 0.12) * 5)) + 0.012 * t


P = part("Tunnel_cover", "tunnel trim between the front seats: handbrake slot, front window switches, blanks for rear windows, seat heater "
         "switches with their lamps, rear ashtray. Which of these the car has is not known",
         "Window switch contacts burn: window moves one way only. Swap the switches left/right to test.")
xs = [X0 + (X1 - X0) * i / 22 for i in range(23)]
slot = lambda x: -1.545 < x < -1.225
secs_t = 0.003
# top built as strips so that the handbrake slot stays open
for ya, yb, cond in ((YL, 0.024, None), (0.024, -0.024, "slot"), (-0.024, YR, None)):
    bm = bmesh.new()
    for a, b in zip(xs, xs[1:]):
        if cond and slot((a + b) / 2):
            continue
        vs = [bm.verts.new((x, y, cover_z(x))) for x, y in ((a, ya), (a, yb), (b, yb), (b, ya))]
        bm.faces.new(vs)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    P.add_bm(bm, "dash", True)
for y, out in ((YL, 1), (YR, -1)):
    P.sheet(lambda u, v: V((X0 + (X1 - X0) * u, y + out * (0.016 * (1 - v) ** 1.0), 0.402 + (cover_z(X0 + (X1 - X0) * u) - 0.402) * v)), 22, 3, "dash", 0)
for x in (X0, X1):
    P.sheet(lambda u, v: V((x, (YL + 0.016 * (1 - v)) * (1 - u) + (YR - 0.016 * (1 - v)) * u, 0.402 + (cover_z(x) - 0.402) * v)), 1, 1, "dash", 0)
for a, b in (((-1.225, 0.024), (-1.545, 0.024)), ((-1.225, -0.024), (-1.545, -0.024))):   # slot lips
    P.tube([V((*a, cover_z(a[0]) + 0.001)), V((*b, cover_z(b[0]) + 0.001))], 0.0022, "dash", smooth=False, seg=8)
for x, n2, lamp in ((-1.36, 2, False), (-1.46, 1, True)):
    z = cover_z(x)
    P.box((x, -0.060, z + 0.0015), (0.086 if n2 == 2 else 0.052, 0.058, 0.005), "dash_dark", 0.002)
    for i in range(n2):
        for y in (-0.047, -0.073):
            xx = x + (0.020 - 0.040 * i if n2 == 2 else -0.002)
            P.box((xx, y, z + 0.0055), (0.032, 0.019, 0.006), "dash_mid", 0.002, rot=(0, 5, 0))
            if lamp:
                P.cyl((xx + 0.022, y, z + 0.003), (xx + 0.022, y, z + 0.005), 0.0025, "mark_amber", seg=10)
P.box((-1.275, -0.060, cover_z(-1.275) + 0.0005), (0.055, 0.052, 0.003), "dash_mid", 0.001)
P.box((X1 - 0.004, -0.018, 0.448), (0.010, 0.100, 0.044), "dash_dark", 0.003)
P.box((X1 - 0.010, -0.018, 0.463), (0.008, 0.050, 0.008), "dash_mid", 0.002)
P.done()


# =================================================================================================
# SEATS
# =================================================================================================
def cushion(P, m, w, l, t, bol=0.022, ins=0.62, seams=(), taper=0.0, crown=0.008, nv=44, n=56, side_mats=("seat_insert", "seat_plain"), split=None):
    """Upholstered pad in local x = width, y = length, z = padding side, placed by matrix m.
    bol: height of the side bolsters; ins: width share of the patterned insert; seams: cross seams at y."""
    rings = []
    for j in range(nv + 1):
        v = -l / 2 + l * j / nv
        q = abs(2 * v / l)
        e = max(0.10, (1 - q ** 7)) ** 0.5
        we = 1 - 0.06 * q ** 10 - taper * (v / l + 0.5)
        ring = []
        for x, z in k.superellipse(1, 1, n, 5):
            u, h = x * w * we, z * t * e
            if z > 0:
                a = abs(2 * x)
                s = min(1, max(0, (a - ins) / 0.22))
                s = s * s * (3 - 2 * s)
                s2 = 1 - max(0, (a - 0.9) / 0.1) ** 2 * 0.5
                h += e * min(1, 4 * z) * (bol * s * s2 + crown * (1 - min(1, a / ins) ** 2))
                for y0 in seams:
                    if a < ins:
                        h -= 0.006 * math.exp(-((v - y0) / 0.006) ** 2)
            ring.append(V((u, v, h)))
        rings.append(ring)
    faces = {0: [], 1: []}
    unit = k.superellipse(1, 1, n, 5)
    top_i = [i for i in range(n // 2) if abs(2 * unit[i][0]) <= ins and abs(2 * unit[i + 1][0]) <= ins]
    idx = set(top_i)
    for j in range(nv):
        for i in range(n):
            i2 = (i + 1) % n
            inside = i in idx and 1 < j < nv - 2
            faces[0 if inside else 1].append((rings[j][i], rings[j][i2], rings[j + 1][i2], rings[j + 1][i]))
    faces[1] += [tuple(rings[0][::-1]), tuple(rings[-1])]
    for key_, mat in zip((0, 1), side_mats):
        bm = bmesh.new()
        for f in faces[key_]:
            bm.faces.new([bm.verts.new(p) for p in f])
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        P.add_bm(bm, mat, True, m, 75)
    # piping along the edge of the insert
    for edge in (min(top_i), max(top_i) + 1):
        line = []
        for j in range(2, nv - 1, 2):
            p = rings[j][edge]
            line.append(m @ (p + V((0, 0, 0.0008))))
        P.tube(line, 0.0022, "plastic_black", smooth=False, seg=6)


def headrest(P, m, w, h, t, ball=False):
    """Head restraint in local x = width, y = height, z = front: tombstone with rounded top, thick below, thin above; ball = rear type."""
    secs = []
    for j in range(23):
        v = 0.5 - 0.5 * math.cos(math.pi * j / 22)
        if ball:
            fw = max(0.10, 1 - abs((v - 0.42) / (0.42 if v < 0.42 else 0.58)) ** 2.6) ** 0.5
            ft = fw ** 0.8
        else:
            up = max(0.0, (v - 0.42) / 0.58)
            low = max(0.0, (0.10 - v) / 0.10)
            fw = max(0.05, 1 - up ** 2.6) ** 0.5 * (1 - 0.10 * low ** 2)
            ft = (1 - 0.50 * up) * max(0.16, 1 - up ** 7) ** 0.5 * (1 - 0.25 * low ** 2)
        secs.append([m @ V((x, (v - 0.5) * h, z - (0.10 * t * v if not ball else 0))) for x, z in k.superellipse(w * fw, t * ft, 36, 2.6)])
    P.loft(secs, "seat_plain", sharp=70)
    for x in (-0.34, 0.34):                   # seams where the side panels meet the front
        P.tube([a[min(range(36), key=lambda i: (abs(k.superellipse(1, 1, 36, 2.6)[i][0] - x) + (9 if k.superellipse(1, 1, 36, 2.6)[i][1] < 0 else 0)))] for a in secs[2:-2]],
               0.0016, "plastic_black", smooth=False, seg=6)


def place(o, xaxis, yaxis):
    x, y = V(xaxis).normalized(), V(yaxis).normalized()
    return Matrix.Translation(o) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()


def back_frame(o, tilt):
    """Local z towards the front of the car, y up the backrest, x to the car's left... right-handed."""
    a = math.radians(tilt)
    return place(o, (0, 1, 0), (-math.sin(a), 0, math.cos(a)))


SEAT_F = ("Cracked frame or torn springs (seat leans to one side), seized slide rails, recliner that slips or cracks under load. "
          "A worn left bolster on the driver's side is normal.")
for nm, y in (("driver", 0.37), ("passenger", -0.37)):
    s = 1 if y > 0 else -1
    P = part(f"Seat_{nm}_cushion", "front seat cushion: plain mid-grey cloth as far as visible from outside, tilted up at the front; on a steel frame with springs",
             SEAT_F, SRC_DRAW)
    a = math.radians(5)
    cushion(P, place((-1.250, y, 0.472), (0, -1, 0), (math.cos(a), 0, math.sin(a))), 0.480, 0.500, 0.115, 0.024, 0.62, (-0.10, 0.03, 0.15))
    P.done()
    P = part(f"Seat_{nm}_backrest", "backrest tilted about 18 degrees, side bolsters, recliner knob on the outer side at the bottom, "
             "tilt hinge covers", SEAT_F, SRC_DRAW)
    m = back_frame((-1.553, y, 0.785), 18)
    cushion(P, m, 0.480, 0.560, 0.105, 0.030, 0.58, (-0.17, -0.03, 0.12), taper=0.10)
    P.box(m @ V((0, 0.02, -0.056)), (0.004, 0.36, 0.44), "plastic_black", 0.0015, rot=(0, -18, 0))
    hub = V((-1.478, y, 0.470))
    for q in (1, -1):
        P.cyl(hub + V((0, q * 0.236, 0)), hub + V((0, q * 0.250, 0)), 0.030, "plastic_black", seg=28)
        P.box(hub + V((-0.018, q * 0.240, 0.045)), (0.030, 0.006, 0.110), "steel_dark", 0.002, rot=(0, -18, 0))
    P.lathe(hub + V((0, s * 0.250, 0)), (0, s, 0), [(0.033, 0), (0.036, 0.004), (0.034, 0.022), (0.030, 0.025), (0, 0.025)], "dash_mid", 12)
    P.done()
    P = part(f"Seat_{nm}_headrest", "large head restraint with rounded top, sits right on the backrest, on two posts; grey cloth", "Locks worn, restraint drops by itself.", SRC_WIN)
    m = back_frame((-1.632, y, 1.140), 9)
    headrest(P, m, 0.268, 0.205, 0.095)
    up = V((-math.sin(math.radians(14)), 0, math.cos(math.radians(14))))
    for q in (0.055, -0.055):
        P.cyl(V((-1.628, y + q, 1.06)), V((-1.628, y + q, 1.06)) - up * 0.055, 0.005, "chrome", seg=14)
    P.done()
    P = part(f"Seat_{nm}_rail", "slide rails with floor stands, cross-tube and the fore-aft release bar at the front",
             "Rails seize from dirt and rust; four bolts each (socket head), the front pair accessible with the seat fully back.", SRC_DRAW)
    for q in (0.172, -0.172):
        P.box((-1.250, y + q, 0.330), (0.460, 0.036, 0.012), "steel_dark", 0.002)
        P.box((-1.265, y + q, 0.350), (0.420, 0.026, 0.026), "steel", 0.002)
        P.box((-1.255, y + q, 0.388), (0.430, 0.030, 0.045), "steel_dark", 0.003)
        for x in (-1.045, -1.455):
            P.box((x, y + q, 0.294), (0.045, 0.046, 0.062), "steel_dark", 0.004)
            P.bolt((x - 0.012, y + q, 0.336), (0, 0, 1), 0.008, washer=False)
    P.cyl((-1.40, y - 0.172, 0.385), (-1.40, y + 0.172, 0.385), 0.010, "steel_dark")
    P.tube([(-1.10, y - 0.165, 0.366), (-1.010, y - 0.160, 0.368), (-0.985, y - 0.120, 0.372), (-0.985, y + 0.120, 0.372), (-1.010, y + 0.160, 0.368), (-1.10, y + 0.165, 0.366)],
           0.005, "steel_dark")
    P.done()

# --- Rear bench ---
P = part("Rear_bench_cushion", "rear seat cushion over the tank, folds forward (hatchback); outer seats shaped, narrow middle",
         "Under it the lid over the fuel pump and level sensor: lift the cushion to reach the pump.", SRC_DRAW)
a = math.radians(5)
for y, w in ((0.350, 0.420), (0.0, 0.272), (-0.350, 0.420)):
    cushion(P, place((-2.050, y, 0.562), (0, -1, 0), (math.cos(a), 0, math.sin(a))), w, 0.450, 0.125, 0.014 if y else 0.004, 0.66, (-0.06, 0.09), nv=32)
P.done()
P = part("Rear_bench_backrest", "larger part (60 %) of the split folding backrest, right side with the middle seat; lock at the outer top corner",
         "Rattling: worn lock striker or missing rubber buffers.", SRC_DRAW)
RB = lambda y: back_frame((-2.330, y, 0.880), 22)
cushion(P, RB(-0.345), 0.430, 0.555, 0.090, 0.016, 0.62, (-0.12, 0.04), nv=32)
cushion(P, RB(-0.006), 0.236, 0.555, 0.090, 0.003, 0.70, (-0.12, 0.04), nv=32)
P.box(RB(-0.225) @ V((0, 0, -0.050)), (0.004, 0.66, 0.52), "carpet", rot=(0, -22, 0))
P.done()
P = part("Rear_bench_backrest_small", "smaller part (40 %) of the split folding backrest, left side", "Same lock as the larger part.", SRC_DRAW)
cushion(P, RB(0.345), 0.440, 0.555, 0.090, 0.016, 0.62, (-0.12, 0.04), nv=32)
P.box(RB(0.345) @ V((0, 0, -0.050)), (0.004, 0.42, 0.52), "carpet", rot=(0, -22, 0))
P.done()
P = part("Rear_bench_headrests", "two large ball-shaped rear head restraints, grey cloth", "", SRC_WIN)
for y in (0.350, -0.350):
    headrest(P, back_frame((-2.402, y, 1.178), 12), 0.285, 0.200, 0.120, True)
    for q in (0.05, -0.05):
        P.cyl((-2.412, y + q, 1.105), (-2.420, y + q, 1.080), 0.005, "chrome", seg=12)
P.done()

# --- Parcel shelf ---
P = part("Parcel_shelf", "removable parcel shelf; lifted by two cords from the tailgate", "Rattles on its side pins; torn-off cords.")
P.sheet(lambda u, v: V((-2.500 - (0.440 - 0.05 * (2 * v - 1) ** 2) * u, -0.585 + 1.17 * v, 1.012 + 0.006 * math.sin(math.pi * u) * math.sin(math.pi * v))), 10, 20, "carpet", 0.010, 60)
P.box((-2.500, 0, 1.010), (0.014, 1.17, 0.022), "plastic_black", 0.004)
for s in (1, -1):
    P.cyl((-2.56, s * 0.575, 1.010), (-2.56, s * 0.600, 1.010), 0.006, "plastic_black", seg=12)
    P.box((-2.700, s * 0.625, 1.004), (0.400, 0.070, 0.012), "dash", 0.004)
    P.cyl((-2.70, s * 0.622, 1.009), (-2.70, s * 0.622, 1.0125), 0.028, "dash_dark", seg=28)
P.done()

# =================================================================================================
# CARPET
# =================================================================================================
P = part("Floor_carpet", "floor carpet with felt underlay on both sides of the tunnel, up the toe board and over the heel step in front of "
         "the rear bench; the strip under the centre console is left open",
         "Wet carpet: blocked drains under the wiper scuttle, heater core or its hoses (sweet smell), door membrane. A wet footwell also "
         "corrodes the connectors of the ECU and relays behind the console.", SRC)
FL = [(-0.505, 0.500), (-0.482, 0.420), (-0.485, 0.340), (-0.530, 0.285), (-0.600, 0.264), (-0.90, 0.262), (-1.30, 0.262), (-1.690, 0.262), (-1.728, 0.285),
      (-1.732, 0.40), (-1.728, 0.470), (-1.760, 0.480), (-1.860, 0.480)]
FLs = k.spline([V((x, 0, z)) for x, z in FL], 4)
for s in (1, -1):
    def f(u, v, s=s):
        p = FLs[min(len(FLs) - 1, round(u * (len(FLs) - 1)))]
        q = v * 1.12
        y = 0.178 + 0.520 * min(1, max(0, q - 0.12))
        rise = max(0, 0.374 - p.z) * max(0, 1 - q / 0.12)
        return V((p.x, s * y, p.z + rise))
    P.sheet(f, len(FLs) - 1, 28, "carpet", 0.0, 60)
P.sheet(lambda u, v: V((-1.055 - 0.660 * u, 0.178 - 0.356 * v, 0.3985)), 2, 2, "carpet", 0)
P.done()
P = part("Floor_mats", "rubber mats in the front footwells (accessory, shown for orientation)", "A loose mat can jam the accelerator.", SRC)
for y in (0.485, -0.455):
    P.extrude(k.round_poly([(-0.215, -0.175), (0.215, -0.175), (0.215, 0.175), (-0.215, 0.175)], 0.04, 5), (-0.865, y, 0.2635), (0, 0, 1), 0.005, "rubber", up=(1, 0, 0))
    for i in range(15):
        P.box((-0.690 - 0.025 * i, y, 0.2695), (0.008, 0.310, 0.003), "rubber")
P.done()

# =================================================================================================
# ROOF AREA, BELTS
# =================================================================================================
for nm, s in (("Sun_visor_driver", 1), ("Sun_visor_passenger", -1)):
    P = part(nm, "sun visor on a swivel arm, turns to the side window", "Tired hinge, visor drops into view.")
    cushion(P, place((-1.092, s * 0.300, 1.3560), (0, -1, 0), (1, 0, -0.10)), 0.380, 0.150, 0.014, 0, 0.85, (), crown=0.0, nv=20, side_mats=("visor_cloth", "visor_cloth"))
    P.tube([(-1.022, s * 0.460, 1.350), (-1.020, s * 0.488, 1.350), (-1.024, s * 0.494, 1.356), (-1.030, s * 0.494, 1.372)], 0.004, "plastic_grey")
    P.box((-1.026, s * 0.112, 1.358), (0.016, 0.012, 0.020), "plastic_grey", 0.003)
    pivot(P.done(), V((-1.022, s * 0.30, 1.350)), "rotation_euler.y, - = swings down, 0 .. -95 deg; estimated")

P = part("Interior_mirror", "interior mirror with the day/night lever", "Shakes: loose ball joint.")
F = Face((-1.055, 0, 1.300), (-0.97, 0.14, -0.10))
F.ext(P, k.superellipse(0.225, 0.062, 40, 3.5), 0.0, 0.010, "plastic_black", 0.003)
F.ext(P, k.superellipse(0.212, 0.050, 40, 3.5), 0.0100, 0.0008, "mirror")
F.rect(P, 0, -0.034, 0.012, 0.014, 0.002, 0.007, "plastic_grey", 0.003)
P.tube([F.at(0, 0, 0), (-1.035, 0, 1.318), (-1.026, 0, 1.352), (-1.022, 0, 1.374)], 0.007, "plastic_grey")
P.ball(F.at(0, 0, -0.004), 0.012, "plastic_grey")
P.done()

P = part("Interior_lamp", "interior lamp and reading spot behind the mirror; the cabin temperature sensor with its small fan for the "
         "automatic heater sits in this unit",
         "Noisy or stopped sensor fan makes the automatic heater overheat or stay cold.")
P.box((-1.215, 0, 1.394), (0.150, 0.080, 0.020), "plastic_grey", 0.005)
P.box((-1.190, 0, 1.3835), (0.070, 0.064, 0.008), "lamp_diffuser", 0.003)
P.lathe((-1.262, 0, 1.385), (0, 0, -1), [(0.022, 0), (0.021, 0.006), (0.016, 0.009), (0, 0.009)], "lamp_diffuser", 24)
P.done()

P = part("Grab_handles", "folding grab handles above the passenger door and both rear doors", "Broken return springs.")
for x, s in ((-1.18, -1), (-1.95, -1), (-1.95, 1)):
    y = s * 0.540
    for dx in (0.085, -0.085):
        P.box((x + dx, y, 1.350), (0.026, 0.016, 0.024), "plastic_grey", 0.004)
    P.tube([(x + 0.082, y, 1.346), (x + 0.062, y - s * 0.022, 1.330), (x, y - s * 0.030, 1.325), (x - 0.062, y - s * 0.022, 1.330), (x - 0.082, y, 1.346)],
           0.0075, "plastic_grey", seg=14)
P.done()


def webbing(P, pts, width_dir, w=0.046, t=0.0014):
    path = k.spline(pts, 6)
    secs = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        wd = V(width_dir)
        wd = (wd - d * wd.dot(d)).normalized()
        n = d.cross(wd)
        secs.append([p + wd * a * w / 2 + n * b * t / 2 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    P.loft(secs, "belt")


P = part("Seat_belts_front", "front inertia-reel belts on the B-pillars, shown unfastened (the bright tongue at the belt line is visible in the front photo); buckles with red buttons beside the tunnel",
         "Belt retracts slowly (dirty webbing or upper guide); reel locks when the car stands on a slope - normal.", SRC)
for s in (1, -1):
    x = -1.592
    P.lathe((x, s * 0.659, 1.108), (0, -s, 0), [(0.026, 0), (0.026, 0.006), (0.018, 0.010), (0, 0.010)], "plastic_black", 24)
    P.box((x, s * 0.655, 1.088), (0.056, 0.006, 0.016), "plastic_black", 0.003)
    webbing(P, [(x, s * 0.660, 1.088), (x, s * 0.673, 1.020), (x, s * 0.692, 0.930), (x, s * 0.713, 0.800), (x, s * 0.720, 0.650), (x, s * 0.712, 0.420)], (1, 0, 0))
    webbing(P, [(x + 0.003, s * 0.655, 1.088), (x + 0.004, s * 0.669, 1.015), (x + 0.006, s * 0.688, 0.925), (x + 0.008, s * 0.706, 0.800), (x + 0.010, s * 0.712, 0.650), (x + 0.010, s * 0.698, 0.345)], (1, 0, 0))
    P.box((x, s * 0.704, 0.385), (0.066, 0.026, 0.080), "plastic_black", 0.005)
    P.box((x + 0.007, s * 0.684, 0.935), (0.050, 0.007, 0.028), "plastic_black", 0.002, rot=(s * 12, 0, 0))
    P.box((x + 0.007, s * 0.6905, 0.905), (0.024, 0.002, 0.034), "chrome", rot=(s * 12, 0, 0))
    b = V((-1.420, s * 0.113, 0.520))
    P.tube([b, b + V((-0.012, 0, -0.050)), b + V((-0.020, 0, -0.105))], 0.006, "steel_dark")
    P.box(b + V((0.004, 0, 0.022)), (0.030, 0.018, 0.060), "plastic_black", 0.004, rot=(0, 12, 0))
    P.box(b + V((0.011, 0, 0.054)), (0.022, 0.013, 0.008), "buckle_red", 0.002, rot=(0, 12, 0))
P.done()
P = part("Seat_belts_rear", "rear belts: outer three-point belts from the C-pillars, buckles between cushion and backrest", "", SRC)
for s in (1, -1):
    webbing(P, [(-2.443, s * 0.545, 1.180), (-2.373, s * 0.520, 1.130), (-2.288, s * 0.525, 0.98), (-2.203, s * 0.535, 0.76), (-2.185, s * 0.545, 0.665)], (0, 1, 0))
    P.box((-2.460, s * 0.547, 1.186), (0.020, 0.058, 0.016), "plastic_black", 0.003)
for y in (0.125, -0.125, 0.165):
    P.box((-2.190, y, 0.655), (0.060, 0.030, 0.018), "plastic_black", 0.004, rot=(0, 30, 0))
    P.box((-2.164, y, 0.670), (0.008, 0.024, 0.013), "buckle_red", 0.002, rot=(0, 30, 0))
P.done()

# =================================================================================================
# CHECK, RENDER, SAVE
# =================================================================================================
body = "Body_L3.blend" if os.path.exists(os.path.join(k.ROOT, "parts", "Body_L3.blend")) else "Body_L2.blend"
k.load(body, ["Body", "Glass"], context=True)
k.load("Chassis_L3.blend", ["Brakes", "Steering"], context=True)
k.load("Powertrain_L3.blend", ["Clutch_Gearbox"], context=True)
k.load("Bay_L3.blend", ["Body", "Brakes", "Clutch_Gearbox"], context=True)
bpy.context.view_layer.update()
print("Context:", body)
mine = [o for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith("ctx_")]
print("OBJECTS", len(mine), "FACES", sum(len(o.data.polygons) for o in mine))
for o in mine:
    if any(-1.05 < q.x < -0.55 and abs(q.y) < 0.2 and q.z < 0.795 for q in (o.matrix_world @ v.co for v in o.data.vertices)):
        print("RESERVED SPACE used by", o.name)
for hit in k.overlaps():
    print("OVERLAP", *hit)

VIEWS = {
    "": dict(eye=(-2.35, 0.03, 1.38), target=(-0.90, 0.0, 0.80), lens=24, hide=("ctx_Roof", "ctx_Glass", "ctx_Door_f", "ctx_Frame", "ctx_Bonnet", "Sun_", "Interior_", "Grab")),
    "_driver": dict(eye=(-1.50, CY, 1.17), target=(-0.80, 0.24, 0.90), lens=20, hide=("ctx_", "Seat_driver", "Interior_m")),
    "_cluster": dict(eye=(-1.35, CY, 1.10), target=(-0.80, CY, 0.975), lens=46, hide=("ctx_", "Steering_wheel", "Stalk")),
    "_centre": dict(eye=(-1.42, 0.02, 1.04), target=(-0.90, 0.0, 0.905), lens=45, hide=("ctx_",)),
    "_passenger": dict(eye=(-1.62, -0.42, 0.98), target=(-0.75, -0.36, 0.62), lens=24, hide=("ctx_", "Seat_passenger")),
    "_pedals": dict(eye=(-1.30, 0.40, 0.66), target=(-0.62, 0.33, 0.55), lens=26, hide=("ctx_", "Seat_driver", "Steering_wheel")),
    "_seats": dict(eye=(-0.15, 1.75, 1.75), target=(-1.60, -0.02, 0.68), lens=32, hide=("ctx_", "Dash", "Instr", "Glove", "Sun_", "Steering", "Stalk", "Interior_", "Grab")),
    "_tunnel": dict(eye=(-1.75, 0.0, 1.35), target=(-1.25, -0.01, 0.45), lens=34, hide=("ctx_", "Seat_driver_b", "Seat_driver_h", "Seat_passenger_b", "Seat_passenger_h")),
}
if "--no-render" not in sys.argv:
    want = [a for a in sys.argv[sys.argv.index("--") + 1:]] if "--" in sys.argv else []
    for nm, kw in VIEWS.items():
        if not want or nm.strip("_") in want or (nm == "" and "main" in want):
            k.render(f"Interior_L3{nm}.png", size=(1000, 720), **kw)
k.save("Interior_L3.blend")
print("SAVED", os.path.getsize(os.path.join(k.ROOT, "parts", "Interior_L3.blend")) // 1024, "kB")

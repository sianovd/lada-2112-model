"""Working inside of the VAZ-2111 (1.5 l, 8 valves) engine, its clutch and the 5-speed 2110 gearbox.

Add-on file like Bay_L3.py: collections Engine, Cooling, Fuel_Intake, Clutch_Gearbox -> parts/Internals_L3.blend.
Outer parts stay in Powertrain_L3.blend (loaded here only as context). Object names, the custom property
"Engine_internals" and the rest pose follow dacia-logan-model/scripts/Engine_internals.py:

  * the MESH of every moving part is in car coordinates in its rest shape: piston at TDC, rod straight below it,
    valve closed, crank angle 0 (= cylinder 1 at firing TDC), gearbox in neutral;
  * the OBJECT TRANSFORM is the pose at crank angle THETA. The page exports the rest shape and moves it itself.

The engine leans 7.5 degrees, so pistons and valves move along UP = (sin 7.5, 0, cos 7.5), not along Z.
Positive angle = right-hand rotation about +Y = clockwise seen from the belt end = wheels rolling forward.

Run:  blender -b --factory-startup --python scripts/Internals_L3.py -- [contract] [save] [check] [renders]
      contract  only writes simulation/INTERNALS.json;  no option = save + check + renders
"""
import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit as k  # noqa: E402

M = k.M
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
THETA = 0.0                                        # crank angle of the saved pose
EST = "estimate (fits the outer parts of Powertrain_L3; not measured)"
WHY = "Engine_internals"

# --- sources --------------------------------------------------------------------------------------
SRC = {
    "bore_stroke": "bore 82, stroke 71: https://www.vazbook.ru/en/10/2110/main/tech/dvigatel-2111 and drive2.ru/b/799063 (21083)",
    "rod": "rod length 121 mm for 2108/21081/21083: https://www.drive2.ru/b/799063/ (2111 shares the rod: general knowledge)",
    "cr": "compression ratio 9.9: https://www.vazbook.ru/en/10/2110/main/tech/dvigatel-2111 (other sources 9.8)",
    "timing": "33 BTDC / 79 ABDC, 47 BBDC / 17 ATDC: https://www.vazbook.ru/en/09/2109/power/engine/mehanizm-gazoraspredeleniya-i-golovka-cilindrov "
              "(2108 family; the camshaft 2110 of the 2111 has more lift, its own angles were not found)",
    "lift": "camshaft 2110-1006015: 9.6 intake, 9.3 exhaust: https://www.zr.ru/archive/zr/1999/05/nie-pierieputai-dietali; 9.6 also in https://www.zr.ru/content/articles/11112-vybiraj/",
    "valves": "intake 37 mm: vazbook.ru 2109 page above; exhaust 31.5, stem 8, tappet 35.3, camshaft journal 24.9 mm: "
              "https://www.vazbook.ru/en/Oka/1111/main/system/gazoraspredelitelnyy-mehanizm (Oka = half of the 2108 engine)",
    "firing": "1-3-4-2: https://vazbook.ru/en/09/2109/main/system/ustroystvo-dvigatelya-avtomobilya",
    "chamber": "chamber 79 x 48 mm, piston pockets 3.85/4.0 mm: https://www.zr.ru/archive/zr/2005/03/vybirai; depth calculated from the compression ratio",
    "ratios": "3.636 / 1.95 / 1.357 / 0.941 / 0.784, reverse 3.5: the VAZ-21809 table at https://ladaman.ru/en/Largus/1/transmission/gearbox/korobka-peredach-jh3-jr5-21809-opisanie-konstrukcii; "
              "one gear set for all 2108/2110 boxes: https://www.zr.ru/archive/zr/1999/08/nie-pierieputai",
    "final": "3.7 for box 2110-1700010 of the 2111/2112 engines: https://www.zr.ru/archive/zr/1999/08/nie-pierieputai",
    "teeth": "tooth counts: whole numbers that give the ratios (40/11, 39/20, 38/28, 32/34, 29/37, 42/12, 63/17), known from general knowledge, no page found = estimate",
    "interference": "pockets in the piston keep the valves off when the belt snaps: https://www.drive2.ru/b/1291773/ (21083), valves of the former 2111 stay whole: https://www.drive2.ru/b/3249066/ . Owners' texts, not a factory statement",
}

# --- outer engine, copied from Powertrain_L3.py (axes do not move) ----------------------------------
CX, CZ, DECK = 0.200, 0.380, 0.575
HB = DECK + 0.0016                                 # lower face of the head
CAMX, CAMZ = 0.2005, 0.750
BL_R, BL_L = -0.306, 0.0965
CYL_Y = (-0.2443, -0.1553, -0.0663, 0.0227)
VALVE_Y = {"exhaust": (-0.266, -0.133, -0.088, 0.045), "intake": (-0.222, -0.177, -0.044, 0.001)}
TILT = math.radians(7.5)
ENG = Matrix.Translation((CX, -0.0475, CZ)) @ Matrix.Rotation(TILT, 4, "Y") @ Matrix.Translation((-CX, 0, -CZ))
ENGI = ENG.inverted()
THF = ENG @ Matrix.Translation((0, 0.0165, 0))
GBF = Matrix.Translation((0, -0.030, 0))
UP = (ENG.to_3x3() @ Vector((0, 0, 1))).normalized()
BELT_Y = -0.3420
PUMP, TENS = (0.118, 0.500), (0.0880, 0.620)
TBC, TBA = Vector((0.0780, -0.0420, 0.8580)), Vector((-0.42, 0.907, 0)).normalized()
TBU = Vector((TBA.y, -TBA.x, 0))

# --- engine numbers ---------------------------------------------------------------------------------
BORE, STROKE, ROD, CR = 0.082, 0.071, 0.121, 9.9
R = STROKE / 2
CROWN = 0.0380                                     # pin to crown, estimate: 0.5 mm below the deck
PIN_Z = CZ + R + ROD                               # piston pin at TDC
TOP = PIN_Z + CROWN
OFFSET = (0.0, 540.0, 180.0, 360.0)                # firing TDC of cylinders 1..4, order 1-3-4-2
# valve lift against cam angle: constant acceleration, constant speed, constant deceleration (flat tappet, so the
# usual cos^2 curve would give a hollow lobe). v = top speed in m per radian of the cam, nose = deceleration
GEAR = {"intake": dict(open=327.0, close=619.0, lift=0.0096, rv=0.0185, pocket=0.0040, v=0.0140, nose=0.0216, clear=0.0002),
        "exhaust": dict(open=133.0, close=377.0, lift=0.0093, rv=0.01575, pocket=0.00385, v=0.0145, nose=0.0213, clear=0.00035)}
for g in GEAR.values():
    g["peak"], g["dur"] = (g["open"] + g["close"]) / 2, g["close"] - g["open"]
    h = math.radians(g["dur"] / 4)                 # half duration in cam radians
    g["t1"] = g["v"] / g["nose"]
    g["t2"] = 2 * (h - g["lift"] / g["v"]) - g["t1"]
    g["h"] = h
    assert g["t2"] > 0 and g["t1"] + g["t2"] < h
CAM_BASE = 0.015
VD = math.pi * BORE ** 2 / 4 * STROKE
CH_X, CH_L, CH_W = 0.2040, 0.079, 0.048            # bathtub chamber in the head
STEM = 0.004
SHIM_R, SHIM_T, TAP_R, TAP_H = 0.0155, 0.0037, 0.01764, 0.026
SHIM_TOP = CAMZ - CAM_BASE - 0.0002
TIP = SHIM_TOP - SHIM_T - 0.00305                   # valve tip under the bucket crown
SEAT = 0.6820                                      # spring seat
_disc = math.pi * BORE ** 2 / 4 * (HB - TOP)
_pock = sum(math.pi * (g["rv"] + 0.0015) ** 2 * g["pocket"] for g in GEAR.values())
VC = VD / (CR - 1)
_area = CH_W * (CH_L - CH_W) + math.pi * CH_W ** 2 / 4
CH_H = (VC - _disc - _pock) / _area                # chamber depth that gives the compression ratio
FACE = HB + CH_H - 0.0003                          # valve faces, closed


def lift(kind, deg):
    """Valve lift (m) at `deg` crank degrees after the firing TDC of the cylinder."""
    g = GEAR[kind]
    x = abs(math.radians((deg - g["peak"] + 1080) % 720 - 360) / 2)
    if x >= g["h"]:
        return 0.0
    if x <= g["t1"]:
        return g["lift"] - g["nose"] * x * x / 2
    if x <= g["h"] - g["t2"]:
        return g["lift"] - g["v"] * g["t1"] / 2 - g["v"] * (x - g["t1"])
    return g["v"] / g["t2"] * (g["h"] - x) ** 2 / 2


def drop(deg):
    a = math.radians(deg)
    return R + ROD - (R * math.cos(a) + math.sqrt(ROD ** 2 - (R * math.sin(a)) ** 2))


# --- gearbox numbers (own frame, 30 mm to the left of the car frame) ----------------------------------
INP, OUT, DIF = (CX, CZ), (0.125, 0.330), (0.030, 0.315)
AW = math.dist(INP, OUT)
GEARS = [(11, 40, 0.245), (20, 39, 0.291), (28, 38, 0.306), (34, 32, 0.341), (37, 29, 0.366)]     # driving, driven, Y
FINAL = (17, 63, 0.2170)
REV = (12, 20, 42)                                 # input, idler, ring on the 1-2 sleeve
REV_M, REV_Y, IDLER_REST = 0.0026, 0.2780, 0.2565
SLEEVES = {"1_2": 0.2680, "3_4": 0.3235, "5": 0.3840}
SHIFT = 0.003
WH, HW = 0.006, 0.0035                             # half widths of gears and of the reverse set
_a1, _a2 = REV_M * (REV[0] + REV[1]) / 2, REV_M * (REV[1] + REV[2]) / 2
_t = (_a1 ** 2 - _a2 ** 2 + AW ** 2) / (2 * AW)
_e = Vector((OUT[0] - INP[0], OUT[1] - INP[1])) / AW
IDL = tuple(Vector(INP) + _e * _t + Vector((-_e.y, _e.x)) * math.sqrt(_a1 ** 2 - _t ** 2))
DIFC = 0.1720                                      # centre of the bevel gears
BEV = (14, 10, 0.0240, 0.0170)                     # side gear / satellite teeth, big radii


def carpt(p, frame=ENG):
    return [round(q, 5) for q in frame @ Vector(p)]


def port_path(kind, i):
    y = VALVE_Y[kind][i]
    z = 0.672 if kind == "intake" else 0.612
    x = CAMX
    a, b, d = Vector((0.1012, y, z)), Vector((x - 0.004, y, z - (0.004 if kind == "intake" else -0.002))), Vector((x, y, FACE + 0.006))
    n = 12
    return [(1 - t) ** 2 * a + 2 * t * (1 - t) * b + t * t * d for t in (j / (n - 1) for j in range(n))]


def contract(extra=None):
    ax = {"dir": [0, 1, 0]}
    g_ = lambda xz, y=0.0: [round(xz[0], 5), round(y - 0.030, 5), round(xz[1], 5)]  # noqa: E731
    d = {
        "about": "Moving parts of parts/Internals_L3.blend for the browser simulation. Metres, car coordinates (X forward, Y left, Z up). Made by scripts/Internals_L3.py, do not edit.",
        "status": "PRELIMINARY: written before modelling; names and axes are fixed" if extra is None else "FINAL: geometry built and checked",
        "conventions": {
            "rest": "mesh = rest shape in car coordinates (piston at TDC, rod straight, valve closed, crank angle 0, neutral). Objects carry the property Engine_internals; "
                    "export their mesh WITHOUT matrix_world and pose them yourself. Parts from Powertrain_L3 have no such property: export them with matrix_world, that is their rest pose too.",
            "sign": "positive angle = right-hand rotation about +Y (Z turns towards +X) = clockwise seen from the belt end (car's right)",
            "rest_crank_deg": 0, "crank_0": "cylinder 1 at firing TDC",
            "difference_to_logan": "the engine leans 7.5 deg: pistons and valves move along `up`, NOT along Z; one valve per object; no rockers; cylinder 1 is at the belt end (car's right, -Y); flat tappets, so use the lift curve below"},
        "up": [round(q, 6) for q in UP], "tilt_deg": 7.5,
        "engine": {
            "bore": BORE, "stroke": STROKE, "crank_radius": R, "rod": ROD, "pin_to_crown": CROWN, "compression_ratio": CR,
            "chamber_m3": round(VC, 9), "displacement_m3": round(4 * VD, 9), "firing_order": [1, 3, 4, 2],
            "offset_deg": list(OFFSET), "offset_meaning": "crank angle at which cylinder i has its firing TDC; local angle = (crank - offset) mod 720: 0-180 power, 180-360 exhaust, 360-540 intake, 540-720 compression",
            "sources": [SRC[q] for q in ("bore_stroke", "rod", "cr", "firing", "chamber")]},
        "axes": {
            "crank": {**ax, "origin": carpt((CX, 0, CZ)), "speed": 1},
            "cam": {**ax, "origin": carpt((CAMX, 0, CAMZ)), "speed": 0.5},
            "water_pump": {**ax, "origin": carpt((PUMP[0], 0, PUMP[1])), "speed": 0.95, "teeth": "19 / 20"},
            "tensioner": {**ax, "origin": carpt((TENS[0], 0, TENS[1])), "speed": -1.1667, "note": "rubs the back of the belt: turns the other way; 19 x 9.525 mm per crank turn round 155 mm"},
            "oil_pump_outer": {**ax, "origin": carpt((CX, 0, CZ - 0.0045)), "speed": 0.8},
            "input": {**ax, "origin": g_(INP), "speed": "crank when the clutch is closed"},
            "output": {**ax, "origin": g_(OUT)}, "idler": {**ax, "origin": g_(IDL)}, "diff": {**ax, "origin": g_(DIF)},
            "throttle": {"origin": [round(q, 5) for q in TBC], "dir": [round(q, 5) for q in TBU], "bore_dir": [round(q, 5) for q in TBA], "open_deg": 85, "sign": "either way; closed = across the bore"},
            "release_fork": {"origin": [0.142, 0.128, 0.38], "dir": [0, 0, 1], "press_deg": 8}},
        "cylinders": [{"n": i + 1, "y": carpt((CX, CYL_Y[i], 0))[1], "offset_deg": OFFSET[i], "pin_tdc": carpt((CX, CYL_Y[i], PIN_Z)), "crown_tdc": carpt((CX, CYL_Y[i], TOP)),
                       "crank_centre": carpt((CX, CYL_Y[i], CZ)), "head_face": carpt((CX, CYL_Y[i], HB)), "spark": carpt((0.2290, CYL_Y[i], HB + 0.004)),
                       "valve_face": {q: carpt((CAMX, VALVE_Y[q][i], FACE)) for q in GEAR}} for i in range(4)],
        "valves": {q: {"open_deg": g["open"], "close_deg": g["close"], "peak_deg": g["peak"], "duration_deg": g["dur"], "lift": g["lift"], "head_radius": g["rv"], "clearance": g["clear"], "count_per_cylinder": 1,
                       "curve": {"accel_rad": round(g["t2"], 5), "nose_rad": round(g["t1"], 5), "half_rad": round(g["h"], 5), "v": g["v"], "nose": g["nose"]},
                       "table_deg_from_peak": [round(g["dur"] / 2 * j / 32, 3) for j in range(33)],
                       "table_lift": [round(lift(q, g["peak"] + g["dur"] / 2 * j / 32), 6) for j in range(33)]} for q, g in GEAR.items()},
        "valve_lift_js": "function lift(v,local){let x=Math.abs(((local-v.peak_deg+1080)%720-360)*Math.PI/360),c=v.curve;if(x>=c.half_rad)return 0;if(x<=c.nose_rad)return v.lift-c.nose*x*x/2;"
                         "if(x<=c.half_rad-c.accel_rad)return v.lift-c.v*c.nose_rad/2-c.v*(x-c.nose_rad);return c.v/c.accel_rad*(c.half_rad-x)**2/2}",
        "valve_sources": [SRC[q] for q in ("timing", "lift", "valves")] + ["shape of the curve between those points: estimate"],
        "interference": {"engine": "non-interference", "source": SRC["interference"]},
        "poses": {
            "crank": "rotate about axes.crank by crank angle", "cam": "rotate about axes.cam by crank/2",
            "pis<i>": "translate by -drop(local) along up; drop(a) = r + L - r cos a - sqrt(L^2 - r^2 sin^2 a)",
            "rod<i>": "rotate about +Y through cylinders[i].pin_tdc by -asin(r sin(local) / L), then translate like the piston",
            "val<kind><i>": "translate by -lift along up",
            "spr<kind><i>": "scale along up about spring.seat by 1 - lift / spring.length. `up` leans, so this is a shear in car axes: position/quaternion/scale CANNOT hold it. Set the matrix directly (three.js: matrixAutoUpdate = false, matrix = T(seat) * R * S(1,1,k) * R^-1 * T(-seat)) or nest groups",
            "gear<k>": "rotate about axes.output by -input * driving / driven (always in mesh)",
            "output": "in gear k: -input * driving / driven; in reverse: +input * 12 / 42; in neutral it follows the wheels",
            "slv<k>": "turns with the output shaft, slides along Y by shift", "idler": "slides along Y by idler_travel when reverse is chosen, then turns -input * 12 / 20",
            "diff": "rotate about axes.diff by -output * 17 / 63"},
        "spring": {"seat": {q: [carpt((CAMX, VALVE_Y[q][i], SEAT)) for i in range(4)] for q in GEAR}, "length": 0.0385, "note": EST},
        "gearbox": {"gears": [{"gear": j + 1, "driving": a, "driven": b, "ratio": round(b / a, 4), "y": round(y - 0.030, 4)} for j, (a, b, y) in enumerate(GEARS)],
                    "reverse": {"teeth": list(REV), "ratio": 3.5, "idler_travel": round(REV_Y - IDLER_REST, 4)}, "final": {"pinion": 17, "ring": 63, "ratio": round(63 / 17, 4)},
                    "sleeves": {q: {"y": round(y - 0.030, 4), "shift": {"1_2": {"1": -SHIFT, "2": SHIFT}, "3_4": {"3": -SHIFT, "4": SHIFT}, "5": {"5": -SHIFT}}[q]} for q, y in SLEEVES.items()},
                    "differential": {"side_gear_teeth": BEV[0], "satellite_teeth": BEV[1], "satellite_axis_dir_rest": [0, 0, 1], "centre": g_(DIF, DIFC)},
                    "centre_distance": round(AW, 5), "sources": [SRC[q] for q in ("ratios", "final", "teeth")] + ["shaft positions, gear widths, spur-like tooth form: estimate"]},
        "clutch": {"bearing_travel": -0.008, "bearing_dir": [0, 1, 0], "free_play": 0.0024, "note": "pedal down: Release_bearing_clutch moves towards the engine (-Y) and bends the diaphragm fingers; " + EST},
        "thermostat": {"open_from_C": 87, "full_C": 102, "lift": 0.008, "dir": [-round(q, 6) for q in UP], "note": "estimate from general knowledge"},
        "belt": {"teeth": 111, "pitch": 0.009525, "crank_teeth": 19, "cam_teeth": 38, "source": "111 teeth and 2:1: " + "https://www.vazbook.ru/en/Oka/1111/main/system/gazoraspredelitelnyy-mehanizm"
                 " (that page says 21 and 42 teeth for the Oka; 19 and 38 are kept from Powertrain_L3, estimate)"},
        "port_centre_lines": {f"Port_{q}_{i + 1}": [carpt(p) for p in port_path(q, i)] for q in GEAR for i in range(4)},
        "objects": {
            "Crankshaft": "crank", "Camshaft": "cam", "Piston_<i>": "pis<i>", "Ring_set_piston_<i>": "pis<i>", "Piston_pin_<i>": "pis<i>", "Connecting_rod_<i>": "rod<i>",
            "Valves_<kind>_<i>": "val<kind><i>", "Tappet_<kind>_<i>": "val<kind><i>", "Shim_<kind>_<i>": "val<kind><i>", "Springs_valve_<kind>_<i>": "spr<kind><i>",
            "Valve_guide_<kind>_<i>": "fixed", "Oil_seals_valve_<kind>_<i>": "fixed", "Port_<kind>_<i>": "gas space, fixed", "Combustion_chamber_<i>": "gas space, fixed", "Cylinder_bore_<i>": "fixed",
            "Main_bearing_caps": "fixed", "Oil_pump_gear_inner": "crank", "Oil_pump_gear_outer": "oil_pump_outer", "Oil_pump_pickup": "fixed", "Water_pump_impeller": "water_pump",
            "Thermostat_frame": "fixed", "Thermostat_valve": "thermostat lift", "Throttle_plate": "throttle", "Release_fork_claws": "release_fork",
            "Gearbox_input_shaft": "input", "Gearbox_output_shaft": "output", "Gearbox_gear_<1-5>": "gear<k>", "Gearbox_sleeve_<1_2|3_4|5>": "slv<k>", "Gearbox_reverse_idler": "idler", "Gearbox_idler_shaft": "fixed",
            "Differential": "diff (replaces the plain one of Powertrain_L3)", "Differential_satellites": "diff (at equal wheel speeds)", "Differential_side_gear_<left|right>": "wheel speed about axes.diff"},
        "from_Powertrain_L3": {
            "Flywheel": "crank", "Pressure_plate_clutch": "crank", "Pulley_crankshaft": "crank", "Pulley_crankshaft_toothed": "crank (holds the crank nose)", "Pulley_camshaft": "cam", "Tensioner_timing_belt": "tensioner",
            "Timing_belt": "path only, no teeth modelled", "Friction_disc_clutch": "input", "Release_bearing_clutch": "bearing_travel", "Release_fork_clutch": "release_fork (axis stands at x 0.142, y 0.128)",
            "Driveshaft_* / Inner_joint_*": "axes.diff, wheel speed"},
        "loose_parts": {"about": "pieces melted into fixed objects of Powertrain_L3; separate them by connected component when exporting", "items": []},
    }
    d.update(extra or {})
    os.makedirs(os.path.join(k.ROOT, "simulation"), exist_ok=True)
    with open(os.path.join(k.ROOT, "simulation", "INTERNALS.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(d, f, indent=1)
    print("CONTRACT written: chamber depth %.2f mm, Vc %.1f cm3" % (CH_H * 1000, VC * 1e6))


if ARGS == ["contract"]:
    contract()
    sys.exit(0)

# =============================================================================
# helpers
# =============================================================================
k.add_material("crank_steel", (0.30, 0.31, 0.33, 1), 0.85, 0.35)
k.add_material("cam_steel", (0.42, 0.40, 0.36, 1), 0.85, 0.3)
k.add_material("piston_alu", (0.66, 0.66, 0.65, 1), 0.75, 0.38)
k.add_material("rod_steel", (0.38, 0.36, 0.33, 1), 0.8, 0.45)
k.add_material("bore_iron", (0.30, 0.29, 0.28, 0.35), 0.5, 0.35)
k.add_material("gear_steel", (0.48, 0.49, 0.51, 1), 0.85, 0.32)
k.add_material("gear_dark", (0.27, 0.28, 0.31, 1), 0.85, 0.35)
k.add_material("synchro_brass", (0.72, 0.52, 0.18, 1), 0.85, 0.35)
k.add_material("valve_in", (0.55, 0.60, 0.66, 1), 0.85, 0.3)
k.add_material("valve_ex", (0.42, 0.30, 0.22, 1), 0.7, 0.45)
k.add_material("spring_steel", (0.16, 0.20, 0.26, 1), 0.7, 0.4)
k.add_material("seal_green", (0.10, 0.35, 0.16, 1), 0.0, 0.6)
k.add_material("port_in", (0.35, 0.60, 0.95, 0.45), 0.0, 0.4)
k.add_material("port_ex", (0.85, 0.45, 0.25, 0.45), 0.0, 0.4)
k.add_material("gas", (1.0, 0.75, 0.30, 0.40), 0.0, 0.4)
Y = Vector((0, 1, 0))
PARTS = []


class Inner(k.Part):
    """Part built in the upright engine frame (or another one) and baked into car coordinates."""
    def __init__(self, name, system, note, source=EST, faults="", frame=ENG):
        super().__init__(name, system, 3, source, note, faults)
        self.frame = frame

    def done(self, role="fixed"):
        self.transform(self.frame)
        o = super().done()
        o[WHY] = "rest shape in the mesh, pose in the object transform"
        o["moves"] = role
        PARTS.append(o)
        return o


def outline(P, pts, y0, y1, mat, bevel=0.0, holes=()):
    """Extrude (x, z) outline along Y."""
    P.extrude([(z, x) for x, z in pts], (0, y0, 0), (0, 1, 0), y1 - y0, mat, bevel=bevel, holes=[[(z, x) for x, z in h] for h in holes])


def hull(circles, n=64):
    out = []
    for j in range(n):
        a = 2 * math.pi * j / n
        d = (math.sin(a), math.cos(a))
        x, z, r = max(circles, key=lambda q: q[0] * d[0] + q[1] * d[1] + q[2])
        out.append((x + r * d[0], z + r * d[1]))
    return out


def circ(x, z, r, n=32):
    return hull([(x, z, r)], n)


def tooth_profile(z, m, add=0.85, ded=1.10, pa=25.0, backlash=0.05, samples=3):
    """Involute outline as (angle in teeth, radius); tooth 0 is centred on angle 0."""
    rp, rb = m * z / 2, m * z / 2 * math.cos(math.radians(pa))
    ra, rf = rp + add * m, rp - ded * m

    def inv(a):
        return math.tan(a) - a

    def half(r):
        return math.pi / (2 * z) * (1 - backlash) + inv(math.radians(pa)) - inv(math.acos(min(1, rb / r)))
    lo = max(rf, rb * 1.0001)
    rr = [lo + (ra - lo) * j / (samples - 1) for j in range(samples)]
    side = [(half(r), r) for r in rr]
    if rf < rb:
        side = [(side[0][0], rf)] + side
    assert side[-1][0] > 0, ("pointed tooth", z)
    f = z / (2 * math.pi)
    return [(-a * f, r) for a, r in side] + [(a * f, r) for a, r in reversed(side)]


def gear_points(z, m, phase=0.0, **kw):
    """[(angle, radius)] of the closed outline; angle from +Z towards +X."""
    pr = tooth_profile(z, m, **kw)
    return [(2 * math.pi * (j + f + phase) / z, r) for j in range(z) for f, r in pr]


def gear(P, xz, y, hw, z, m, mat, phase=0.0, hole=0.0, web=0.0, twist=0.0, **kw):
    """Gear round Y at (x, z) from y-hw to y+hw. twist = helix in teeth over the width; web = depth of the side recess."""
    def ring(pts, yy, rot=0.0):
        return [(xz[0] + r * math.sin(a + rot), yy, xz[1] + r * math.cos(a + rot)) for a, r in pts]
    pts = gear_points(z, m, phase, **kw)
    t = math.pi * twist / z
    rows = [ring(pts, y - hw, -t), ring(pts, y + hw, t)]
    if hole:
        root = m * z / 2 - 1.10 * m
        inner = [(a, hole) for a, _ in pts]
        front, back = [ring(inner, y - hw)], [ring(inner, y + hw)]
        if web:
            r1, r2 = root - 0.0025, hole + 0.0045
            for r, dy in ((r2, 0), (r2 + 0.001, web), (r1 - 0.001, web), (r1, 0)):
                front.append(ring([(a, r) for a, _ in pts], y - hw + dy))
                back.append(ring([(a, r) for a, _ in pts], y + hw - dy))
        rows = front + rows + back[::-1] + [front[0]]
        P.loft(rows, mat, False, 28)
    else:
        P.loft(rows, mat, True, 28)


def mate(za, pa, A, zb, B):
    """Phase of gear b (teeth) so that it meshes with gear a at phase pa."""
    al = math.atan2(B[0] - A[0], B[1] - A[1])
    fa = za * al / (2 * math.pi) - pa
    return (zb * (al + math.pi) / (2 * math.pi) - 0.5 + fa) % 1.0


def cut(bm, cutters):
    """bm minus the cutter bmeshes (exact boolean)."""
    def ob(b, n):
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        me = bpy.data.meshes.new(n)
        b.to_mesh(me)
        b.free()
        o = bpy.data.objects.new(n, me)
        bpy.context.scene.collection.objects.link(o)
        return o
    base = ob(bm, "cut_base")
    tools = [ob(b, "cut_tool") for b in cutters]
    for t in tools:
        md = base.modifiers.new("b", "BOOLEAN")
        md.operation, md.object, md.solver = "DIFFERENCE", t, "EXACT"
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    out = bmesh.new()
    out.from_object(base, dg)
    for o in [base] + tools:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return out


def lathe_bm(at, prof, seg=48):
    bm = bmesh.new()
    rings = []
    for r, h in prof:
        rings.append([bm.verts.new((at[0], at[1], at[2] + h))] if r < 1e-6 else
                     [bm.verts.new((at[0] + r * math.cos(2 * math.pi * j / seg), at[1] + r * math.sin(2 * math.pi * j / seg), at[2] + h)) for j in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for j in range(seg):
            vs = list(dict.fromkeys([a[j % len(a)], a[(j + 1) % seg % len(a)], b[(j + 1) % seg % len(b)], b[j % len(b)]]))
            if len(vs) > 2:
                bm.faces.new(vs)
    return bm


# =============================================================================
# crank train
# =============================================================================
def crank_train():
    P = Inner("Crankshaft", "Engine", "forged crankshaft: 5 main journals, 4 throws (pins 1 and 4 together, 2 and 3 opposite), counterweight on every web, flange for "
              "the flywheel. Its nose with the toothed wheel is in Pulley_crankshaft_toothed.", SRC["bore_stroke"] + "; journals 50.8 / 47.8 mm from general knowledge; webs " + EST,
              "Worn main bearings: low deep rumble and low oil pressure.")
    mains = [(CYL_Y[0] + CYL_Y[1]) / 2 - 0.089] + [(CYL_Y[i] + CYL_Y[i + 1]) / 2 for i in range(3)] + [CYL_Y[3] + 0.0445]
    for i, y in enumerate(mains):
        P.cyl((CX, BL_R + 0.0002 if i == 0 else y - 0.0215, CZ), (CX, 0.0905 if i == 4 else y + 0.0215, CZ), 0.0254, "crank_steel", seg=40)
    P.lathe((CX, 0.0900, CZ), Y, [(0, 0), (0.0385, 0), (0.0400, 0.0015), (0.0400, 0.0112), (0, 0.0112)], "crank_steel", 48)
    for i, y in enumerate(CYL_Y):
        a = math.radians(-OFFSET[i])
        s, c_ = math.sin(a), math.cos(a)
        px, pz = CX + R * s, CZ + R * c_
        P.cyl((px, y - 0.0130, pz), (px, y + 0.0130, pz), 0.0239, "crank_steel", seg=40)
        web = hull([(px, pz, 0.0285), (CX, CZ, 0.0330)] + [(CX - 0.030 * s + e * 0.020 * c_, CZ - 0.030 * c_ - e * 0.020 * s, 0.0250) for e in (-1, 1)])
        for e in (-1, 1):
            y0, y1 = sorted((y + e * 0.0128, y + e * 0.0232))
            outline(P, web, y0, y1, "crank_steel", 0.0012)
    P.done("crank")

    P = Inner("Main_bearing_caps", "Engine", "five main bearing caps, two bolts each; the shells sit between cap and journal", "five supports: https://www.vazbook.ru/en/10/2110/power/engine/dvigatel-avtomobilya-ustroystvo-i-opisanie; shape " + EST)
    arc = [(CX + 0.0262 * math.cos(math.pi + math.pi * j / 20), CZ + 0.0262 * math.sin(math.pi + math.pi * j / 20)) for j in range(21)]
    for y in mains:
        outline(P, [(CX - 0.048, CZ - 0.001), (CX - 0.048, CZ - 0.030), (CX - 0.036, CZ - 0.044), (CX + 0.036, CZ - 0.044), (CX + 0.048, CZ - 0.030), (CX + 0.048, CZ - 0.001)] + arc[::-1], y - 0.0105, y + 0.0105, "bore_iron_solid")
        for e in (-1, 1):
            P.cyl((CX + e * 0.038, y, CZ - 0.050), (CX + e * 0.038, y, CZ - 0.036), 0.0085, "steel_dark", seg=6)
    P.done()

    for i, y in enumerate(CYL_Y):
        n = i + 1
        P = Inner(f"Piston_{n}", "Engine", f"aluminium piston of cylinder {n} with two valve pockets in the crown (they keep the valves off when the belt snaps); 82 mm", SRC["chamber"] + "; pin to crown 38 mm " + EST,
                  "Worn piston or rings: blue smoke, oil use, low compression.")
        prof = [(0, CROWN)]
        prof += [(0.0400, CROWN), (0.0406, CROWN - 0.0006)]
        for z0, w in ((0.0310, 0.0015), (0.0255, 0.0020), (0.0190, 0.0039)):
            prof += [(0.0406, z0 + w / 2), (0.0370, z0 + w / 2), (0.0370, z0 - w / 2), (0.0406, z0 - w / 2)]
        prof += [(0.0407, 0.014), (0.0408, -0.0255), (0.0360, -0.0255), (0.0352, 0.012), (0.0330, 0.0255), (0, 0.0265)]
        cutters = [lathe_bm((CAMX, VALVE_Y[q][i], TOP), [(0, -g["pocket"]), (g["rv"] + 0.0015, -g["pocket"]), (g["rv"] + 0.0015, 0.01), (0, 0.01)], 40) for q, g in GEAR.items()]
        P.add_bm(cut(lathe_bm((CX, y, PIN_Z), prof, 64), cutters), "piston_alu", True, None, 30)
        for e in (-1, 1):
            P.lathe((CX, y + e * 0.0130, PIN_Z), Y * e, [(0.0111, 0), (0.0165, 0), (0.0190, 0.0215), (0.0111, 0.0215)], "piston_alu", 28, True)
        P.done(f"pis{n}")
        P = Inner(f"Ring_set_piston_{n}", "Engine", "two compression rings and the oil scraper ring", "ring count: vazbook.ru engine description; size " + EST, "Stuck or worn rings: compression down, blue smoke.")
        for z0, w in ((0.0310, 0.0013), (0.0255, 0.0018), (0.0190, 0.0037)):
            P.lathe((CX, y, PIN_Z + z0 - w / 2), (0, 0, 1), [(0.0374, 0), (0.04095, 0), (0.04095, w), (0.0374, w)], "steel_dark", 56, True)
        P.done(f"pis{n}")
        P = Inner(f"Piston_pin_{n}", "Engine", f"gudgeon pin of cylinder {n}, 22 mm, pressed into the rod", "22 mm: general knowledge; pressed in: vazbook.ru 2109")
        P.lathe((CX, y - 0.0335, PIN_Z), Y, [(0.0065, 0), (0.0110, 0), (0.0110, 0.067), (0.0065, 0.067)], "steel", 28, True)
        P.done(f"pis{n}")
        P = Inner(f"Connecting_rod_{n}", "Engine", f"forged connecting rod of cylinder {n}, 121 mm between centres; cap with two bolts", SRC["rod"] + "; shape " + EST, "Worn big-end bearing (low oil): deep knock that grows with load.")
        big = PIN_Z - ROD
        P.lathe((CX, y - 0.0110, PIN_Z), Y, [(0.0112, 0), (0.0155, 0), (0.0155, 0.022), (0.0112, 0.022)], "rod_steel", 32, True)
        oval = hull([(CX, big, 0.0300), (CX - 0.0270, big, 0.0085), (CX + 0.0270, big, 0.0085)], 56)
        outline(P, oval, y - 0.0121, y + 0.0121, "rod_steel", 0.0008, holes=[circ(CX, big, 0.0242, 40)])
        for e in (-1, 1):
            outline(P, [(CX + e * 0.0170, big + 0.0245), (CX + e * 0.0105, big + 0.0265), (CX + e * 0.0060, PIN_Z - 0.0135), (CX + e * 0.0100, PIN_Z - 0.0115)][::e], y - 0.0080, y + 0.0080, "rod_steel")
            P.cyl((CX + e * 0.0300, y, big - 0.0165), (CX + e * 0.0300, y, big + 0.0155), 0.0045, "steel_dark", seg=12)
            P.cyl((CX + e * 0.0300, y, big - 0.0195), (CX + e * 0.0300, y, big - 0.0130), 0.0062, "steel_dark", seg=6)
        outline(P, [(CX - 0.0125, big + 0.0255), (CX + 0.0125, big + 0.0255), (CX + 0.0070, PIN_Z - 0.0135), (CX - 0.0070, PIN_Z - 0.0135)], y - 0.0024, y + 0.0024, "rod_steel")
        P.done(f"rod{n}")
        P = Inner(f"Cylinder_bore_{n}", "Engine", f"wall of cylinder {n}: bored straight into the cast-iron block, no separate liner (drawn as a thin tube so that it can be seen through)", SRC["bore_stroke"])
        P.lathe((CX, y, CZ + 0.0670), (0, 0, 1), [(0.0410, 0), (0.0432, 0), (0.0432, DECK - CZ - 0.0672), (0.0410, DECK - CZ - 0.0672)], "bore_iron", 64, True)
        P.done()


# =============================================================================
# valve train
# =============================================================================
def lobe(kind, i, n=132):
    """Cam outline at crank angle 0 for a flat tappet: envelope of the tappet planes."""
    def h(psi):
        return CAM_BASE + lift(kind, math.degrees(2 * (math.pi - psi)) - OFFSET[i])
    out = []
    for j in range(n):
        psi = 2 * math.pi * j / n
        e = 1e-4
        d1 = (h(psi + e) - h(psi - e)) / (2 * e)
        out.append((CAMX + h(psi) * math.sin(psi) + d1 * math.cos(psi), CAMZ + h(psi) * math.cos(psi) - d1 * math.sin(psi)))
    return out


def valve_train():
    P = Inner("Camshaft", "Engine", "camshaft 2110-1006015 over the tappets: 8 lobes, one per valve, 5 bearings; belt wheel on its right end. Lobes are the exact envelope for a flat tappet, phased for 1-3-4-2.",
              SRC["timing"] + "; " + SRC["lift"] + "; base circle 30 mm " + EST, "Worn lobe: tapping, that valve opens less, one cylinder weak.")
    P.cyl((CAMX, BL_R + 0.0002, CAMZ), (CAMX, 0.0972, CAMZ), 0.0112, "cam_steel", seg=32)
    for y in (-0.2935, -0.1995, -0.1105, -0.0215, 0.0800):
        P.cyl((CAMX, y - 0.010, CAMZ), (CAMX, y + 0.010, CAMZ), 0.01246, "cam_steel", seg=40)
    for q in GEAR:
        for i, y in enumerate(VALVE_Y[q]):
            outline(P, lobe(q, i), y - 0.0075, y + 0.0075, "cam_steel")
    P.done("cam")

    for q, g in GEAR.items():
        for i, y in enumerate(VALVE_Y[q]):
            n, at = i + 1, (CAMX, y, 0)
            rv, col = g["rv"], "valve_in" if q == "intake" else "valve_ex"
            up = Vector((0, 0, 1))
            P = Inner(f"Valves_{q}_{n}", "Engine", f"{q} valve of cylinder {n}, head {2000 * rv:.1f} mm, stem 8 mm, lift {1000 * g['lift']:.1f} mm; with retainer and collets", SRC["valves"] + "; length " + EST,
                      "Burnt or leaking valve: low compression, misfire at idle." if q == "exhaust" else "")
            P.lathe((CAMX, y, FACE), up, [(0, 0), (rv, 0), (rv, 0.0014), (rv - 0.0030, 0.0044), (rv * 0.45, 0.0080), (0.0052, 0.0135), (STEM, 0.0210), (STEM, TIP - FACE - 0.0065), (0.0031, TIP - FACE - 0.0060),
                                               (0.0031, TIP - FACE - 0.0040), (STEM, TIP - FACE - 0.0035), (STEM, TIP - FACE - 0.0005), (0.0034, TIP - FACE), (0, TIP - FACE)], col, 40)
            zr = SEAT + 0.0385
            P.lathe(at, up, [(STEM, zr - 0.0030), (0.0071, zr - 0.0030), (0.0073, zr + 0.0001), (0.0140, zr + 0.0001), (0.0140, zr + 0.0018), (0.0088, zr + 0.0040), (STEM, zr + 0.0040)], "steel", 32, True)
            P.done(f"val{q}{n}")
            P = Inner(f"Tappet_{q}_{n}", "Engine", f"bucket tappet of the {q} valve of cylinder {n}, 35.3 mm; slides in the head and carries the shim", SRC["valves"] + "; height " + EST)
            zc = SHIM_TOP - SHIM_T
            P.lathe(at, up, [(0, zc - 0.0030), (0.0160, zc - 0.0030), (0.0163, SHIM_TOP - TAP_H), (TAP_R, SHIM_TOP - TAP_H), (TAP_R, zc + 0.0022), (0.0171, zc + 0.0027), (0.01575, zc + 0.0027), (0.01575, zc), (0, zc)], "steel", 40)
            P.done(f"val{q}{n}")
            P = Inner(f"Shim_{q}_{n}", "Engine", f"adjusting shim of the {q} valve of cylinder {n}, 3 to 4.5 mm in steps of 0.05; sets the clearance {'0.20' if q == 'intake' else '0.35'} mm (cold)",
                      "https://www.vazbook.ru/en/09/2109/power/engine/mehanizm-gazoraspredeleniya-i-golovka-cilindrov; clearance: vazbook.ru 2109 engine page; diameter " + EST,
                      "Clearance too big: tapping. Too small: the valve does not close, burns and the cylinder misfires.")
            P.lathe(at, up, [(0, zc + 0.00005), (SHIM_R, zc + 0.00005), (SHIM_R, SHIM_TOP), (0, SHIM_TOP)], "chrome", 40)
            P.done(f"val{q}{n}")
            P = Inner(f"Springs_valve_{q}_{n}", "Engine", f"two springs, one inside the other, of the {q} valve of cylinder {n}", "two springs per valve: vazbook.ru 2109; sizes " + EST, "Broken spring: tapping, misfire at high revs.")
            for r, w, turns in ((0.0122, 0.0018, 5.5), (0.0090, 0.0013, 7)):
                m_ = int(turns * 14)
                P.tube([(CAMX + r * math.cos(2 * math.pi * turns * j / m_), y + r * math.sin(2 * math.pi * turns * j / m_), SEAT + w + (0.0385 - 2 * w) * j / m_) for j in range(m_ + 1)], w, "spring_steel", 1, 6, False)
            P.done(f"spr{q}{n}")
            P = Inner(f"Valve_guide_{q}_{n}", "Engine", f"guide of the {q} valve of cylinder {n} pressed into the head, with the lower spring plate", "guide 14 / 8 mm: vazbook.ru Oka page; length " + EST, "Worn guide: oil gets into the cylinder, blue smoke after coasting.")
            P.lathe(at, up, [(0.00412, 0.6320), (0.0070, 0.6320), (0.0070, SEAT + 0.006), (0.00412, SEAT + 0.006)], "brass", 28, True)
            P.lathe(at, up, [(0.0071, SEAT - 0.0012), (0.0142, SEAT - 0.0012), (0.0142, SEAT - 0.0001), (0.0071, SEAT - 0.0001)], "steel", 32, True)
            P.done()
            P = Inner(f"Oil_seals_valve_{q}_{n}", "Engine", f"stem seal of the {q} valve of cylinder {n}", EST, "Hard seal: blue smoke after a cold start and after coasting, oil use.")
            P.lathe(at, up, [(0.0042, SEAT + 0.0062), (0.0067, SEAT + 0.0062), (0.0067, SEAT + 0.0110), (0.0052, SEAT + 0.0130), (0.0042, SEAT + 0.0130)], "seal_green", 20, True)
            P.done()
            P = Inner(f"Port_{q}_{n}", "Engine", f"{q} passage inside the head for cylinder {n} (the hollow, not a part you can take out)", EST)
            path = port_path(q, i)
            r0, r1 = (0.0170, rv * 0.88) if q == "intake" else (0.0150, rv * 0.88)
            P.tube(path, lambda t, r0=r0, r1=r1: r0 + (r1 - r0) * max(0, (t - 0.45) / 0.55), "port_in" if q == "intake" else "port_ex", 1, 20, False)
            o = P.done("gas space")
            o["centre_line"] = json.dumps([carpt(p) for p in path])

    for i, y in enumerate(CYL_Y):
        P = Inner(f"Combustion_chamber_{i + 1}", "Engine", f"gas space of cylinder {i + 1} at TDC (hollow in the head, not a part): bathtub 79 x 48 mm with both valves in its roof. Volume includes the piston pockets.", SRC["chamber"])
        n = 64
        bm = bmesh.new()

        def loop(shape, z):
            return [bm.verts.new((*shape(2 * math.pi * j / n), z)) for j in range(n)]

        def disc(a):
            return CX + (BORE / 2 - 0.0002) * math.cos(a), y + (BORE / 2 - 0.0002) * math.sin(a)

        def tub(a, s=0.0):
            dx, dy = math.cos(a), math.sin(a)
            w, e = CH_W / 2 - s, (CH_L - CH_W) / 2
            t = w / abs(dx) if abs(dx) > 1e-9 else 9
            if t * abs(dy) > e:                    # on the round end
                b = e * abs(dy)
                t = b + math.sqrt(b * b - e * e + w * w)
            return CH_X + t * dx, y + t * dy
        rows = [loop(disc, TOP + 0.0002), loop(disc, HB), loop(tub, HB), loop(tub, HB + CH_H - 0.0015), loop(lambda a: tub(a, 0.0015), HB + CH_H)]
        for a, b in zip(rows, rows[1:]):
            for j in range(n):
                bm.faces.new((a[j], a[(j + 1) % n], b[(j + 1) % n], b[j]))
        bm.faces.new(rows[0][::-1])
        bm.faces.new(rows[-1])
        P.add_bm(bm, "gas", True, None, 40)
        o = P.done("gas space")
        o["volume_cm3"] = round(VC * 1e6, 1)


# =============================================================================
# oil, water, air
# =============================================================================
def fluids():
    yo0, yo1, m = -0.3120, -0.3064, 0.0030
    src = "gear pump with internal gears on the crank nose: vazbook.ru engine description; teeth and size " + EST
    P = Inner("Oil_pump_gear_inner", "Engine", "driving gear of the oil pump, turned by the crank nose", src, "Worn gears: low oil pressure, lamp at hot idle.")
    gear(P, (CX, CZ), (yo0 + yo1) / 2, (yo1 - yo0) / 2, 12, m, "gear_steel", 0, hole=0.0141, add=0.70, ded=0.90)
    P.done("crank")
    P = Inner("Oil_pump_gear_outer", "Engine", "driven outer gear of the oil pump, runs eccentrically; the crescent gap carries the oil", src)
    cz = CZ - 0.0045
    hole = [(CX + r * math.sin(a), cz + r * math.cos(a)) for a, r in gear_points(15, m, 0, add=0.95, ded=0.70, backlash=-0.10)]
    outline(P, circ(CX, cz, 0.0290, 60), yo0, yo1, "gear_dark", holes=[hole])
    P.done("oil_pump_outer")
    P = Inner("Oil_pump_pickup", "Engine", "suction pipe with strainer from the bottom of the sump to the oil pump", EST, "Clogged strainer or low oil: the pump draws air, oil lamp flickers in bends.")
    P.tube([(CX, -0.2800, 0.3260), (CX, -0.2790, 0.3090), (CX, -0.2660, 0.2975), (CX, -0.2000, 0.2960), (CX, -0.1300, 0.2920), (CX, -0.1050, 0.2780), (CX, -0.1020, 0.2560)], 0.0070, "steel_dark", 6, 14)
    P.lathe((CX, -0.1020, 0.2420), (0, 0, 1), [(0, 0), (0.0260, 0), (0.0280, 0.002), (0.0270, 0.010), (0.0090, 0.016), (0, 0.016)], "steel", 32)
    P.done()

    P = Inner("Water_pump_impeller", "Cooling", "impeller of the coolant pump on the pump shaft; the belt turns it", EST, "Loose or corroded impeller: engine overheats although the belt runs. Play in the bearing: whine and leak.", ENG)
    P.cyl((PUMP[0], -0.3055, PUMP[1]), (PUMP[0], -0.2900, PUMP[1]), 0.0075, "steel", seg=20)
    P.lathe((PUMP[0], -0.3040, PUMP[1]), Y, [(0.0070, 0), (0.0250, 0), (0.0250, 0.0022), (0.0110, 0.0030), (0.0105, 0.0130), (0.0070, 0.0130)], "alu_cast", 36, True)
    for j in range(7):
        a = 2 * math.pi * j / 7
        v = [(PUMP[0] + r * math.sin(a - s), PUMP[1] + r * math.cos(a - s)) for r, s in ((0.0095, 0), (0.0150, 0.25), (0.0205, 0.55), (0.0245, 0.85))]
        w = [(PUMP[0] + (r + 0.0002) * math.sin(a - s + 1.8e-3 / r), PUMP[1] + (r + 0.0002) * math.cos(a - s + 1.8e-3 / r)) for r, s in ((0.0095, 0), (0.0150, 0.25), (0.0205, 0.55), (0.0245, 0.85))]
        outline(P, v + w[::-1], -0.3020, -0.2935, "alu_cast")
    P.done("water_pump")
    P = Inner("Water_pump_volute", "Cooling", "pump chamber in the right end of the block; the steel pipe from the thermostat ends here", EST)
    P.lathe((PUMP[0], -0.3055, PUMP[1]), Y, [(0.0275, 0), (0.0310, 0), (0.0310, 0.0245), (0.0270, 0.0285), (0, 0.0285), (0, 0.0260), (0.0260, 0.0260), (0.0275, 0.0245)], "alu_cast", 40, True)
    P.done()

    th = "position inside the housing " + EST
    P = Inner("Thermostat_frame", "Cooling", "fixed frame and seat of the thermostat", th, frame=THF)
    o = (CX, 0.132, 0)
    P.lathe(o, (0, 0, 1), [(0.0165, 0.5640), (0.0270, 0.5640), (0.0270, 0.5656), (0.0165, 0.5656)], "brass", 36, True)
    for e in (-1, 1):
        P.tube([(CX + e * 0.0205, 0.132, 0.5650), (CX + e * 0.0190, 0.132, 0.5760), (CX + e * 0.0080, 0.132, 0.5830), (CX, 0.132, 0.5840)], 0.0014, "brass", 4, 8)
    P.done()
    P = Inner("Thermostat_valve", "Cooling", "valve plate with the wax capsule: the wax melts at about 87 degrees C and pushes the plate off its seat, coolant then goes through the radiator", th,
              "Stuck open: engine never gets warm. Stuck closed: overheating with a cold radiator.", THF)
    P.lathe(o, (0, 0, 1), [(0, 0.5430), (0.0060, 0.5430), (0.0070, 0.5445), (0.0070, 0.5600), (0.0185, 0.5618), (0.0185, 0.5638), (0.0030, 0.5645), (0.0018, 0.5700), (0.0018, 0.5815), (0, 0.5815)], "copper", 32)
    P.done("thermostat")

    m4 = Matrix.Translation(TBC) @ Matrix((TBU, TBA, (0, 0, 1))).transposed().to_4x4()
    P = Inner("Throttle_plate", "Fuel_Intake", "throttle plate on its spindle, drawn closed; the cable turns it", "52 mm, position of Throttle_body in Powertrain_L3; " + EST, "Black deposit round the edge: unsteady idle.", m4)
    P.lathe((0, -0.0010, 0), Y, [(0, 0), (0.0258, 0), (0.0258, 0.0020), (0, 0.0020)], "brass", 48)
    P.cyl((-0.0275, 0, 0), (0.0275, 0, 0), 0.0042, "steel", seg=16)
    for e in (-1, 1):
        P.cyl((e * 0.011, 0.0030, 0), (e * 0.011, 0.0052, 0), 0.0028, "steel_dark", seg=12)
    P.done("throttle")


# =============================================================================
# clutch and gearbox (frame GBF)
# =============================================================================
def bevel(P, apex, axis, e1, z, r, h, mat, phase=0.0, back=0.0055):
    """Bevel gear: pitch radius r at distance h from the apex."""
    a, e1 = Vector(axis), Vector(e1)
    e2, m = a.cross(e1), 2 * r / z
    pts = gear_points(z, m, phase, add=0.50, ded=0.85, backlash=0.30)

    def ring(s, dh=0.0, rr=None):
        return [Vector(apex) + (a * h + (e1 * math.cos(t) + e2 * math.sin(t)) * (rr or q)) * s + a * dh for t, q in pts]
    P.loft([ring(0.64), ring(1.0), ring(1.0, 0.0018), ring(1.0, back, r * 0.72)], mat, True, 28)


def gearbox():
    S = "Clutch_Gearbox"

    def part(name, note, source=EST, faults=""):
        return Inner(name, S, note, source, faults, GBF)
    src = SRC["ratios"] + "; " + SRC["teeth"]
    TW = 0.55
    mod = [2 * AW / (a + b) for a, b, _ in GEARS]
    ph = [mate(a, 0, INP, b, OUT) for a, b, _ in GEARS]
    ph_i = mate(REV[0], 0, INP, REV[1], IDL)
    ph_r = mate(REV[1], ph_i, IDL, REV[2], OUT)

    P = part("Gearbox_input_shaft", "input shaft on the crank axis, splined into the clutch disc; carries the driving gears 11, 20, 28, 34, 37 and the reverse gear 12 teeth", src)
    ys = GEARS[0][2]
    P.lathe((INP[0], 0, INP[1]), Y, [(0, 0.0880), (0.0070, 0.0880), (0.0075, 0.0890), (0.0075, 0.1000), (0.0122, 0.1010), (0.0122, 0.1740), (0.0126, 0.1750), (0.0126, 0.4000), (0.0120, 0.4010), (0, 0.4010)], "gear_dark", 32)
    for j in range(20):                            # splines of the clutch disc hub
        a = 2 * math.pi * j / 20
        P.box((INP[0] + 0.0122 * math.sin(a), 0.116, INP[1] + 0.0122 * math.cos(a)), (0.0016, 0.026, 0.0014), "gear_dark", 0, (0, math.degrees(a), 0))
    for (a, b, y), m in zip(GEARS, mod):
        gear(P, INP, y, WH, a, m, "gear_dark", 0, twist=TW)
    gear(P, INP, REV_Y, HW, REV[0], REV_M, "gear_dark", 0)
    P.done("input")

    P = part("Gearbox_output_shaft", "output shaft with the final-drive pinion (17 teeth) and the three synchroniser hubs; the driven gears turn on it freely until a sleeve locks one", src)
    P.lathe((OUT[0], 0, OUT[1]), Y, [(0, 0.1890), (0.0150, 0.1890), (0.0160, 0.1900), (0.0160, 0.3950), (0.0120, 0.3960), (0.0120, 0.4015), (0, 0.4015)], "gear_dark", 32)
    mf = 2 * math.dist(OUT, DIF) / (FINAL[0] + FINAL[1])
    gear(P, OUT, FINAL[2], 0.0110, FINAL[0], mf, "gear_dark", 0, twist=-TW)
    for y in SLEEVES.values():
        P.lathe((OUT[0], y - 0.0060, OUT[1]), Y, [(0.0155, 0), (0.0220, 0), (0.0230, 0.0025), (0.0310, 0.0025), (0.0320, 0), (0.0358, 0), (0.0358, 0.012), (0.0320, 0.012), (0.0310, 0.0095), (0.0230, 0.0095), (0.0220, 0.012), (0.0155, 0.012)], "steel", 40, True)
    P.done("output")

    near = {1: ("1_2", 1), 2: ("1_2", -1), 3: ("3_4", 1), 4: ("3_4", -1), 5: ("5", 1)}
    edge = {"1_2": (-0.0085, 0.0135), "3_4": (-0.0080, 0.0080), "5": (-0.0085, 0.0085)}
    for j, ((a, b, y), m) in enumerate(zip(GEARS, mod), 1):
        P = part(f"Gearbox_gear_{j}", f"driven gear {j} ({b} teeth, ratio {b / a:.3f}): always turns with the input shaft, drives the output shaft only when its sleeve is engaged", src)
        gear(P, OUT, y, WH, b, m, "gear_steel", ph[j - 1], hole=0.0164, web=0.0018 if b > 30 else 0.0, twist=-TW * 1.0)
        s, d = near[j]
        e = SLEEVES[s] + (edge[s][0] if d > 0 else edge[s][1]) + d * 0.0008      # dog teeth end just inside the resting sleeve
        gap = SLEEVES[s] - d * 0.0068                                          # brass ring stops short of the hub
        y0 = y + d * WH
        dog = y0 + (e - y0) * 0.5 if abs(gap - y0) > abs(e - y0) else e
        outline(P, [(OUT[0] + r * math.sin(t), OUT[1] + r * math.cos(t)) for i in range(36) for t, r in ((2 * math.pi * (i + 0.05) / 36, 0.0340), (2 * math.pi * (i + 0.30) / 36, 0.0360), (2 * math.pi * (i + 0.55) / 36, 0.0360), (2 * math.pi * (i + 0.80) / 36, 0.0340))],
                min(y0, dog), max(y0, dog), "gear_steel", holes=[circ(*OUT, 0.0164, 36)])
        if abs(gap - dog) > 0.001:
            P.lathe((OUT[0], min(gap, dog), OUT[1]), Y, [(0.0240, 0), (0.0335, 0), (0.0335, abs(gap - dog)), (0.0240, abs(gap - dog))], "synchro_brass", 40, True)
        P.done(f"gear{j}")
    for s, y in SLEEVES.items():
        P = part(f"Gearbox_sleeve_{s}", f"synchroniser sleeve of gear {s.replace('_', ' and ')}: slides sideways and locks a driven gear to the shaft" + ("; its 42 outer teeth are the reverse gear" if s == "1_2" else ""),
                 "synchronisers on the output shaft, reverse ring on the 1-2 one: https://www.vazbook.ru/en/15/2115/transmission/gearbox/osobennosti-konstrukcii-korobki-peredach; size " + EST,
                 "Worn synchromesh: the gear grates when changing, first when cold.")
        lo, hi = edge[s]
        prof = [(0.0364, lo), (0.0440, lo), (0.0450, lo + 0.001), (0.0450, lo + 0.0045), (0.0405, lo + 0.0050), (0.0405, lo + 0.0110), (0.0450, lo + 0.0115), (0.0450, hi), (0.0364, hi)]
        P.lathe((OUT[0], y, OUT[1]), Y, prof, "synchro_brass" if s != "1_2" else "gear_steel", 48, True)
        if s == "1_2":
            gear(P, OUT, REV_Y, HW, REV[2], REV_M, "gear_steel", ph_r, hole=0.0445)
        P.done(f"slv{s}")
    P = part("Gearbox_reverse_idler", "sliding reverse idler (20 teeth): moved between the reverse gear of the input shaft and the ring on the 1-2 sleeve it turns the output shaft the other way; drawn out of mesh", src)
    gear(P, IDL, IDLER_REST, HW, REV[1], REV_M, "gear_steel", ph_i, hole=0.0052)
    P.done("idler")
    P = part("Gearbox_idler_shaft", "fixed pin the reverse idler slides on")
    P.cyl((IDL[0], 0.2350, IDL[1]), (IDL[0], 0.2985, IDL[1]), 0.0050, "steel", seg=20)
    P.done()
    P = part("Gearbox_bearings", "ball and roller bearings of both shafts and of the differential", EST, "Worn bearing: howling that changes with road speed or, for the input shaft, stops when the clutch pedal is pressed.")
    for c_, y, w, r0, r1 in ((INP, 0.1880, 0.0110, 0.0128, 0.0300), (INP, 0.3485, 0.0100, 0.0128, 0.0310), (OUT, 0.1890, 0.0120, 0.0162, 0.0330), (OUT, 0.3485, 0.0100, 0.0162, 0.0330), (DIF, 0.1270, 0.0110, 0.0222, 0.0300), (DIF, 0.2535, 0.0110, 0.0207, 0.0360)):
        d = (r1 - r0) * 0.28
        P.lathe((c_[0], y, c_[1]), Y, [(r0, 0), (r0 + d, 0), (r0 + d, w), (r0, w)], "steel", 40, True)
        P.lathe((c_[0], y, c_[1]), Y, [(r1 - d, 0), (r1, 0), (r1, w), (r1 - d, w)], "steel", 40, True)
        nb = 10
        for j in range(nb):
            a = 2 * math.pi * j / nb
            P.ball((c_[0] + (r0 + r1) / 2 * math.sin(a), y + w / 2, c_[1] + (r0 + r1) / 2 * math.cos(a)), min((r1 - r0) * 0.26, w * 0.45), "chrome", seg=10)
    P.done()

    P = part("Differential", "final-drive ring gear (63 teeth, 3.706) bolted to the differential cage; windows show the bevel gears that let the wheels turn at different speeds", SRC["final"] + "; " + SRC["teeth"] + "; shape " + EST,
             "Whine on the overrun or under load: worn final drive. Clicking in bends is usually the outer CV joint, not this.")
    gear(P, DIF, FINAL[2], 0.0100, FINAL[1], mf, "gear_steel", mate(FINAL[0], 0, OUT, FINAL[1], DIF), hole=0.0400, web=0.0045, twist=TW * 0.909)
    c0 = (DIF[0], DIFC, DIF[1])
    P.lathe(c0, Y, [(0.0135, -0.0450), (0.0220, -0.0450), (0.0220, -0.0340), (0.0340, -0.0325), (0.0400, -0.0285), (0.0400, -0.0260), (0.0135, -0.0260)], "iron_dark", 40, True)
    P.lathe(c0, Y, [(0.0135, 0.0260), (0.0430, 0.0260), (0.0430, 0.0300), (0.0600, 0.0302), (0.0600, 0.0349), (0.0398, 0.0352), (0.0398, 0.0540), (0.0205, 0.0570), (0.0205, 0.0940), (0.0135, 0.0940)], "iron_dark", 40, True)
    for e in (-1, 1):
        P.box((DIF[0], DIFC, DIF[1] + e * 0.0385), (0.0260, 0.0530, 0.0080), "iron_dark", 0.001)
    P.cyl((DIF[0], DIFC, DIF[1] - 0.0425), (DIF[0], DIFC, DIF[1] + 0.0425), 0.0055, "steel", seg=20)
    for j in range(8):
        a = 2 * math.pi * (j + 0.5) / 8
        P.bolt((DIF[0] + 0.0525 * math.sin(a), DIFC + 0.0302, DIF[1] + 0.0525 * math.cos(a)), (0, -1, 0), 0.007, "steel_dark", washer=False)
    P.done("diff")
    P = part("Differential_satellites", "two satellites (10 teeth) on the pin of the cage; they roll only when the wheels turn at different speeds")
    for e in (-1, 1):
        bevel(P, (c0[0], c0[1], c0[2] + e * 0.0005), (0, 0, e), (0, 1, 0), BEV[1], BEV[3], BEV[2], "synchro_brass", 0.5)
    P.done("diff")
    for side, e, y1 in (("left", 1, 0.4250), ("right", -1, 0.0820)):
        P = part(f"Differential_side_gear_{side}", f"side gear (14 teeth) with the splined stub of the {side} driveshaft")
        bevel(P, c0, (0, e, 0), (0, 0, 1), BEV[0], BEV[2], BEV[3], "gear_steel", 0.0)
        P.cyl((DIF[0], DIFC + e * 0.0220, DIF[1]), (DIF[0], y1, DIF[1]), 0.0115, "gear_dark", seg=28)
        P.done(f"wheel_{side}")

    P = part("Release_fork_claws", "lower end of the clutch fork shaft with the two claws that push the release bearing against the diaphragm spring", EST, "Worn claws: heavy, creaking pedal.")
    fx, fy = 0.142, 0.158
    P.cyl((fx, fy, 0.3420), (fx, fy, 0.4260), 0.0085, "steel_dark", seg=20)
    for e in (-1, 1):
        P.tube([(fx, fy + 0.002, CZ + e * 0.0300), (fx + 0.030, fy + 0.0045, CZ + e * 0.0290), (CX, fy + 0.0030, CZ + e * 0.0270)], 0.0042, "steel_dark", 6, 12)
        P.ball((CX, fy + 0.0010, CZ + e * 0.0270), 0.0040, "steel", seg=12)
    P.done("release_fork")


k.add_material("bore_iron_solid", (0.20, 0.17, 0.15, 1), 0.5, 0.6)
k.add_material("iron_dark", (0.17, 0.16, 0.16, 1), 0.5, 0.55)
k.c.reset_scene()
crank_train()
valve_train()
fluids()
gearbox()
bpy.data.objects["Differential"]["replaces"] = "Differential"


# =============================================================================
# poses
# =============================================================================
def about(p, angle, axis="Y"):
    p = Vector(p)
    return Matrix.Translation(p) @ Matrix.Rotation(angle, 4, axis) @ Matrix.Translation(-p)


CAR = {"crank": ENG @ Vector((CX, 0, CZ)), "cam": ENG @ Vector((CAMX, 0, CAMZ)), "pump": ENG @ Vector((PUMP[0], 0, PUMP[1])), "tens": ENG @ Vector((TENS[0], 0, TENS[1])), "opo": ENG @ Vector((CX, 0, CZ - 0.0045)),
       "in": Vector((*INP[:1], 0, INP[1])), "out": Vector((OUT[0], 0, OUT[1])), "idl": Vector((IDL[0], 0, IDL[1])), "dif": Vector((DIF[0], 0, DIF[1]))}
CTX_ROLE = {"Flywheel": "crank", "Pressure_plate_clutch": "crank", "Pulley_crankshaft": "crank", "Pulley_crankshaft_toothed": "crank", "Pulley_camshaft": "cam", "Tensioner_timing_belt": "tensioner", "Friction_disc_clutch": "input"}


def pose(theta, gearnum=0, clutch=True, full_lift=None):
    """Matrices for every role at crank angle theta (degrees). gearnum 0 = neutral, -1 = reverse."""
    t = math.radians(theta)
    T = {"fixed": Matrix(), "gas space": Matrix(), "thermostat": Matrix(), "throttle": Matrix(), "release_fork": Matrix()}
    T["crank"] = about(CAR["crank"], t)
    T["cam"] = about(CAR["cam"], t / 2)
    T["water_pump"] = about(CAR["pump"], t * 19 / 20)
    T["tensioner"] = about(CAR["tens"], -t * 1.1667)
    T["oil_pump_outer"] = about(CAR["opo"], t * 0.8)
    for i in range(4):
        loc = theta - OFFSET[i]
        dn = Matrix.Translation(-UP * drop(loc))
        T[f"pis{i + 1}"] = dn
        T[f"rod{i + 1}"] = dn @ about(ENG @ Vector((CX, 0, PIN_Z)), -math.asin(R * math.sin(math.radians(loc)) / ROD))
        for q, g in GEAR.items():
            up = lift(q, loc) if full_lift is None else g["lift"]
            T[f"val{q}{i + 1}"] = Matrix.Translation(-UP * up)
            seat = ENG @ Vector((CAMX, VALVE_Y[q][i], SEAT))
            T[f"spr{q}{i + 1}"] = Matrix.Translation(seat) @ Matrix.Scale(1 - up / 0.0385, 4, UP) @ Matrix.Translation(-seat)
    ti = t if clutch else 0.0
    T["input"] = about(CAR["in"], ti)
    for j, (a, b, _) in enumerate(GEARS, 1):
        T[f"gear{j}"] = about(CAR["out"], -ti * a / b)
    to = 0.0
    slide = {s: 0.0 for s in SLEEVES}
    if gearnum > 0:
        to = -ti * GEARS[gearnum - 1][0] / GEARS[gearnum - 1][1]
        slide.update({1: {"1_2": -SHIFT}, 2: {"1_2": SHIFT}, 3: {"3_4": -SHIFT}, 4: {"3_4": SHIFT}, 5: {"5": -SHIFT}}[gearnum])
    if gearnum < 0:
        to = ti * REV[0] / REV[2]
    T["output"] = about(CAR["out"], to)
    for s, q in slide.items():
        T[f"slv{s}"] = Matrix.Translation((0, q, 0)) @ T["output"]
    T["idler"] = Matrix.Translation((0, (REV_Y - IDLER_REST) if gearnum < 0 else 0.0, 0)) @ about(CAR["idl"], -ti * REV[0] / REV[1] if gearnum < 0 else 0.0)
    T["diff"] = T["wheel_left"] = T["wheel_right"] = about(CAR["dif"], -to * FINAL[0] / FINAL[1])
    return T


REST0, SPRINGS = {}, {}


def apply(theta, *a, springs=True, **kw):
    T = pose(theta, *a, **kw)
    for o in PARTS:
        if o["moves"].startswith("spr"):           # scaling along the leaning axis is a shear: an object transform cannot hold it
            if o.name not in SPRINGS:
                SPRINGS[o.name] = [v.co.copy() for v in o.data.vertices]
            m = T[o["moves"]] if springs else Matrix()
            for v, q in zip(o.data.vertices, SPRINGS[o.name]):
                v.co = m @ q
            o.data.update()
            continue
        o.matrix_world = T[o["moves"]]
    for n, r in CTX_ROLE.items():
        o = bpy.data.objects.get("ctx_" + n)
        if o:
            if n not in REST0:
                REST0[n] = o.matrix_world.copy()
            o.matrix_world = T[r] @ REST0[n]
    bpy.context.view_layer.update()


bpy.context.view_layer.update()
apply(THETA)
print("HEAVY", sorted(((len(o.data.vertices), o.name) for o in PARTS), reverse=True)[:14])
print("BUILT", len(PARTS), "objects,", sum(len(o.data.vertices) for o in PARTS), "vertices,", sum(len(p.vertices) - 2 for o in PARTS for p in o.data.polygons), "triangles")


# =============================================================================
# checks
# =============================================================================
def trees(objs):
    from mathutils.bvhtree import BVHTree
    out = {}
    for o in objs:
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        out[o.name] = BVHTree.FromBMesh(bm)
        bm.free()
    return out


def crossings(prefix=None):
    """Pairs of internal parts whose surfaces cut each other in the current pose (gas spaces left out)."""
    objs = [o for o in PARTS if o["moves"] != "gas space"]
    tr = trees(objs)
    out = []
    for i, a in enumerate(objs):
        for b in objs[i + 1:]:
            if {a.name, b.name} == {"Differential", "Differential_satellites"}:      # the pin runs through the satellites
                continue
            n = len(tr[a.name].overlap(tr[b.name]))
            if n:
                out.append((a.name, b.name, n))
    return out


def check():
    res = {}
    # 1. pistons against valves: exact gap over two turns, then the same with the belt snapped (a valve left fully open)
    gap = {q: min(((TOP - drop(a / 2)) - g["pocket"], a) and (FACE - lift(q, a / 2) - (TOP - drop(a / 2) - g["pocket"]), a / 2) for a in range(1440)) for q, g in GEAR.items()}
    snap = {q: FACE - g["lift"] - (TOP - g["pocket"]) for q, g in GEAR.items()}
    flat = {q: FACE - g["lift"] - TOP for q, g in GEAR.items()}
    print("VALVE GAP mm running:", {q: (round(v[0] * 1000, 2), v[1]) for q, v in gap.items()}, "| belt snapped:", {q: round(v * 1000, 2) for q, v in snap.items()}, "| without piston pockets:", {q: round(v * 1000, 2) for q, v in flat.items()})
    res["min_gap_running_mm"] = {q: round(v[0] * 1000, 2) for q, v in gap.items()}
    res["min_gap_belt_snapped_mm"] = {q: round(v * 1000, 2) for q, v in snap.items()}
    # 2. the cam lobe itself must give the lift curve: lowest point of the lobe against the shim
    worst = 0.0
    cam = bpy.data.objects["Camshaft"].data.vertices
    inv = ENGI @ ENG  # noqa: F841
    for q in GEAR:
        for i, y in enumerate(VALVE_Y[q]):
            vs = [ENGI @ v.co for v in cam]
            vs = [(v.x - CAMX, v.z - CAMZ) for v in vs if abs(v.y - y) < 0.0076]
            for a in range(0, 720, 3):
                t = math.radians(a / 2)
                low = max(x * math.sin(t) - z * math.cos(t) for x, z in vs)
                worst = max(worst, abs(low - CAM_BASE - lift(q, a - OFFSET[i])))
    print("LOBE against lift curve: worst error %.3f mm" % (worst * 1000))
    res["lobe_error_mm"] = round(worst * 1000, 3)
    # 3. all pairs of meshes, crank 0..720, every gear and with the belt snapped
    seen = {}
    for a in range(0, 720, 15):
        apply(a, (0, 1, 2, 3, 4, 5, -1)[a // 15 % 7])
        for x, y, n in crossings():
            seen.setdefault((x, y), []).append((a, n))
    for a in range(0, 360, 15):
        apply(a, full_lift=True)
        for x, y, n in crossings():
            if {x.split("_")[0], y.split("_")[0]} == {"Piston", "Valves"}:
                seen.setdefault((x, y + " (belt snapped)"), []).append((a, n))
    for p, v in sorted(seen.items()):
        print("CROSS", p[0], "|", p[1], len(v), "poses, first", v[0])
    res["poses_checked"] = 72
    res["crossing_pairs"] = len(seen)
    apply(THETA)
    return res


def fit():
    """Internals against the outer parts, at rest."""
    k.load("Powertrain_L3.blend", ["Engine", "Clutch_Gearbox", "Cooling", "Fuel_Intake", "Ignition_Electrics", "Exhaust"], context=True)
    bpy.context.view_layer.update()
    names = [o.name for o in PARTS]
    for n, a, b in k.overlaps():
        if (a in names) != (b in names):
            print("FIT", n, a, "|", b)
    # the housings are heaps of closed solids, so cut surfaces say little: look instead whether a part can be seen from outside
    for group, shell in (("Clutch_Gearbox", ("Housing_gearbox", "Housing_clutch", "Plate_clutch_housing", "Cylinder_block", "Inner_joint_left", "Inner_joint_right", "Release_fork_clutch", "Flywheel")),
                         ("Engine", ("Cylinder_block", "Cylinder_head", "Cam_cover", "Oil_sump", "Oil_pump", "Cover_timing", "Cover_timing_rear", "Head_end_cover", "Housing_clutch", "Pulley_camshaft", "Pulley_crankshaft_toothed",
                                     "Flywheel", "Plate_clutch_housing", "Gasket_head"))):
        tr = list(trees([bpy.data.objects["ctx_" + n] for n in shell]).values())
        for o in PARTS:
            if o["system"] != group:
                continue
            out = []
            for v in o.data.vertices:
                p = o.matrix_world @ v.co
                for d in (Vector((1, 0, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)), Vector((0, 0, -1)), Vector((0, 1, 0)), Vector((0, -1, 0))):
                    if all(t.ray_cast(p + d * 1e-5, d)[0] is None for t in tr):
                        out.append((p, d))
                        break
            if out:
                print("OUTSIDE", o.name, len(out), "of", len(o.data.vertices), [round(q, 3) for q in out[0][0]], tuple(out[0][1]))
    loose = []
    for name, what, test in (("Water_pump", "belt wheel of the pump: rotate with water_pump", lambda lo, hi, c_: hi.y < -0.376 and hi.x - lo.x > 0.045),
                             ("Throttle_body", "static throttle plate: leave out, Throttle_plate replaces it", lambda lo, hi, c_: (c_ - TBC).length < 0.003 and abs((hi - lo).z - 0.0524) < 0.002),
                             ("Throttle_body", "throttle spindle: rotate with throttle", lambda lo, hi, c_: (hi - lo).z < 0.011 and (hi - lo).x > 0.08)):
        o = bpy.data.objects.get("ctx_" + name)
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.transform(o.matrix_world)
        todo, hits = set(bm.verts), []
        while todo:
            st = [todo.pop()]
            comp = list(st)
            while st:
                for e in st.pop().link_edges:
                    for v in e.verts:
                        if v in todo:
                            todo.remove(v)
                            st.append(v)
                            comp.append(v)
            lo = Vector([min(v.co[j] for v in comp) for j in range(3)])
            hi = Vector([max(v.co[j] for v in comp) for j in range(3)])
            if test(lo, hi, (lo + hi) / 2):
                hits.append({"object": name, "what": what, "box_min": [round(q, 4) for q in lo], "box_max": [round(q, 4) for q in hi], "vertices": len(comp)})
        bm.free()
        print("LOOSE", name, len(hits), hits)
        loose += hits
    return loose


# =============================================================================
# pictures
# =============================================================================
def half(name, co, no, depth=None):
    """Open a context casting: remove everything on the side `no` of the plane through co."""
    o = bpy.data.objects.get("ctx_" + name)
    if not o:
        return
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    r = bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no, clear_outer=True)
    es = [e for e in r["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    bmesh.ops.triangle_fill(bm, use_beauty=True, edges=es)
    o.matrix_world = Matrix()
    bm.to_mesh(o.data)
    bm.free()


SHOW_CTX = ["Flywheel", "Pressure_plate_clutch", "Friction_disc_clutch", "Release_bearing_clutch", "Pulley_crankshaft", "Pulley_crankshaft_toothed", "Pulley_camshaft", "Tensioner_timing_belt", "Timing_belt", "Water_pump",
            "Cylinder_block", "Cylinder_head", "Gasket_head", "Oil_sump", "Housing_gearbox", "Housing_clutch", "Cam_cover", "Throttle_body"]


def pictures(which):
    no = ENG.to_3x3() @ Vector((1, 0, 0))
    for n in ("Cylinder_block", "Cylinder_head", "Gasket_head", "Cam_cover", "Oil_sump"):
        half(n, ENG @ Vector((CX - (0.0300 if n == "Cylinder_head" else 0.0445), 0, CZ)), no)
    for n in ("Housing_gearbox", "Housing_clutch"):     # plane through input and differential axis, front half away
        half(n, Vector((INP[0], 0, INP[1] + 0.055)), Vector((0.36, 0, -0.93)).normalized())
    show = [o.name for o in PARTS if o["moves"] != "gas space" and not o.name.startswith("Cylinder_bore")] + ["ctx_" + n for n in SHOW_CTX]
    for o in bpy.data.objects:
        o.hide_render = o.type in ("MESH", "CURVE") and o.name not in show
    size = (1500, 1000)
    if "main" in which:
        apply(40, 3)
        k.render("Internals_L3.png", (1.55, -0.20, 0.46), (0.16, -0.010, 0.515), 50, size)
    if "strip" in which:
        frames = []
        for a in (45, 225, 405, 585):
            apply(a, 1)
            p = os.path.join(bpy.app.tempdir, f"strip_{a}.png")
            k.render(p, (1.45, -0.62, 0.66), (0.20, -0.150, 0.535), 85, (640, 800))
            frames.append(p)
        import numpy as np
        rows = []
        for p in frames:
            im = bpy.data.images.load(p)
            rows.append(np.array(im.pixels[:], "f4").reshape(im.size[1], im.size[0], 4))
        a = np.concatenate(rows, 1)
        im = bpy.data.images.new("strip", a.shape[1], a.shape[0])
        im.pixels = a.ravel().tolist()
        im.filepath_raw, im.file_format = os.path.join(k.ROOT, "renders", "Internals_L3_strip.png"), "PNG"
        im.save()
    if "extra" in which:
        out = next((a[4:] for a in ARGS if a.startswith("out=")), bpy.app.tempdir)
        apply(40, 3)
        k.render(os.path.join(out, "gearbox.png"), (0.75, 0.75, -0.25), (0.10, 0.20, 0.34), 70, size)
        k.render(os.path.join(out, "belt.png"), (0.55, -1.3, 0.70), (0.17, -0.33, 0.56), 60, size)
        k.render(os.path.join(out, "valves.png"), (0.75, -0.62, 0.72), (0.21, -0.24, 0.66), 70, size)


WHAT = ARGS or ["save", "check", "main", "strip"]
if "renders" in WHAT:
    WHAT += ["main", "strip"]
results = {}
if "check" in WHAT:
    results = check()
    loose = fit()
    contract({"checks": results, "loose_parts": {"about": "pieces melted into fixed objects of Powertrain_L3; separate them by connected component when exporting (match the box, car coordinates)", "items": loose}})
if {"main", "strip", "extra"} & set(WHAT):
    if not bpy.data.collections.get("ctx_Engine"):
        k.load("Powertrain_L3.blend", ["Engine", "Clutch_Gearbox", "Cooling", "Fuel_Intake"], context=True)
    bpy.context.view_layer.update()
    pictures(WHAT)
    for o in bpy.data.objects:
        o.hide_render = False
if "save" in WHAT:
    apply(THETA, springs=False)                    # springs are saved uncompressed
    k.save("Internals_L3.blend")
    print("SAVED %.2f MB" % (os.path.getsize(os.path.join(k.ROOT, "parts", "Internals_L3.blend")) / 1e6))

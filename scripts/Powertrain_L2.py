"""Level 2: powertrain group refined against references (reference/Powertrain.csv, status/Powertrain.md).

Same collections and object names as Powertrain_L1.py (assemble.py and the references rely on
them); parts a reference fixes carry level=2 and name the reference in `source`, the rest
stay level 1. New parts: Friction_disc_clutch, Regulator_pressure_fuel, Relay_control_system.

Run:  blender -b --factory-startup --python scripts/Powertrain_L2.py
Out:  parts/Powertrain_L2.blend, renders/Powertrain_L2.png, renders/Powertrain_L2_engine_bay.png

Layout: transverse engine in front of the front axle, exhaust side facing the radiator
(+X), intake plenum facing the firewall, timing and auxiliary belts on the right (-Y),
clutch and gearbox on the left (+Y). Crankshaft axis at X=0.20, Z=0.38 (interface,
unchanged); cylinders at Y = -0.254 .. +0.014, pitch 89 mm.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))
ESTIMATE = "L1 estimate from 2112 engine dimensions and the layout of the 2110 family"
UNVERIFIED = "L1 estimate of location, not verified by photo (may be elsewhere)"
# References; what each one says is listed in status/Powertrain.md, section "Sources".
VB = "https://www.vazbook.ru/en/10/2112/"
VB_STEERING = VB + "power/manage/ustroystvo-sistemy-upravleniya-dvigatelem"
VB_ECU = VB + "power/manage/elektronnyy-block-upravleniya-ebu-zamena"
VB_FUEL = VB + "power/fuel/ustroystvo-sistemy-pitaniya-dvigatelya"
VB_FILTER = VB + "power/fuel/vozdushnyy-filter-snyatie-i-ustanovka"
VB_STARTER = VB + "electrics/engine/starter-snyatie-i-ustanovka"
VB_ENGINE = VB + "power/engine/opsanie-konstrukcii-dvigatelya"
VB_EXHAUST = VB + "power/exhaust/ustroystvo-sistemy-vypuska-otrabotavshih-gazov"
VB_CLUTCH = VB + "transmission/clutch/opisanie-konstrukcii-scepleniya"
VB_ROD = VB + "power/engine/nizhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v"
VB_RIGHT = VB + "power/engine/pravaya-support"
ZR_ALT = "https://www.zr.ru/archive/zr/2002/01/riemont-1"
ZR_BLOCK = "https://www.zr.ru/content/articles/11112-vybiraj/"
ZR_CLUTCH = "https://www.zr.ru/archive/zr/1999/03/zapchasti-1"
NISSENS = ("https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/"
           "radiator-engine-cooling-623552-nissens/p80768.html")
AKB = "https://catalog.onliner.by/carbattery/akom/akom6ct55v/reviews"
MODULE = ("https://autosecret.net/rukovodstvo-po-remontu/remont-vaz-2110-2111-2112/elektro-vaz-2110-11-12/"
         "sistema-vpryska-vaz-2110-11-12/292-module-zajiganiya-vaz-2112")
POSITION_ESTIMATE = "; exact position estimated"

c.reset_scene()
GROUP = ["Engine", "Cooling", "Fuel_Intake", "Ignition_Electrics", "Clutch_Gearbox", "Exhaust"]
cols = {n: c.collection(n) for n in GROUP}
mats = {n: c.material(n) for n in GROUP}
mat_hose = c.material("Hose_rubber", (0.05, 0.05, 0.06, 1.0), roughness=0.8)
mat_rubber = c.material("Rubber_bushing", (0.10, 0.10, 0.10, 1.0), roughness=0.9)
mat_weld = c.material("Weld", (1.0, 0.05, 0.05, 1.0))
mat_wire = c.material("HT_lead", (0.85, 0.85, 0.80, 1.0))
mat_sensor = c.material("Sensor", (0.10, 0.85, 0.95, 1.0))

# --- shared engine coordinates ------------------------------------------------
CX, CZ = 0.20, 0.38            # crankshaft axis (X, Z) - interface with Chassis, unchanged
BLOCK_Y = (-0.32, 0.08)        # block length along Y (4 x 82 mm bore, 89 mm pitch; end walls estimate)
CYL_Y = [-0.2535, -0.1645, -0.0755, 0.0135]
DECK_Z = CZ + 0.1948           # main-bearing axis -> deck 194.8 mm: 21114 197.1 minus 2.3 (ZR_BLOCK)
HEAD_TOP = DECK_Z + 0.125


def put(obj, system, source, note="", faults="", mat=None, level=1):
    c.tag(obj, system, level, source, note)
    if faults:
        obj["faults"] = faults
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def box(name, system, lo, hi, source=ESTIMATE, note="", faults="", mat=None, bevel=0.0, level=1):
    centre = [(a + b) / 2 for a, b in zip(lo, hi)]
    size = [b - a for a, b in zip(lo, hi)]
    o = c.box(name, centre, size, cols[system], mats[system], bevel=bevel)
    return put(o, system, source, note, faults, mat, level)


def cyl(name, system, centre, r, depth, axis, source=ESTIMATE, note="", faults="", mat=None, seg=24, level=1):
    o = c.cylinder(name, centre, r, depth, cols[system], mats[system], axis=axis, segments=seg)
    return put(o, system, source, note, faults, mat, level)


def tube(name, system, pts, r, source=ESTIMATE, note="", faults="", mat=None, smooth=True, level=1):
    """Pipe, hose, cable or rod along control points (NURBS, passes near the points)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if smooth and len(pts) > 2 else "POLY")
    sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1.0)
    if sp.type == "NURBS":
        sp.order_u = 3
        sp.use_endpoint_u = True
        sp.resolution_u = 12
    o = bpy.data.objects.new(name, cu)
    cols[system].objects.link(o)
    o.data.materials.append(mat or mats[system])
    c.tag(o, system, level, source, note)
    if faults:
        o["faults"] = faults
    return o


# =============================================================================
# MOTOR
# =============================================================================
S = "Engine"
box("Cylinder_block", S, (CX - 0.115, BLOCK_Y[0], CZ - 0.07), (CX + 0.115, BLOCK_Y[1], DECK_Z),
    source=f"height crank axis -> deck 194.8 mm: {ZR_BLOCK} (21114 197.1 mm = 2111 + 2.3) and {VB_ENGINE} (2112 "
           "block = 2111); block length and width estimated",
    level=2,
    note="cast-iron 2112 block, 4 cylinders in line, bore 82 mm, stroke 71 mm, cylinder spacing 89 mm; outline is "
         "a cuboid",
    faults="Block cracked after freezing (rare). Leaking head gasket = oil/water; only indirectly related to "
            "stalling.", bevel=0.01)
box("Cylinder_head", S, (CX - 0.12, BLOCK_Y[0] + 0.005, DECK_Z), (CX + 0.12, BLOCK_Y[1] - 0.005, DECK_Z + 0.085),
    note="16V DOHC, aluminium; exhaust ports at the front, intake at the rear",
    faults="Blown head gasket (white smoke, coolant loss, overheating). A snapped timing belt bends the valves "
            "(the 2112 1.5 16V is an interference engine) - the engine dies immediately and will not restart. "
            "Replace the 16V timing belt every 45 000 km (vazbook).",
    bevel=0.01)
box("Cam_cover", S, (CX - 0.11, BLOCK_Y[0] + 0.01, DECK_Z + 0.085), (CX + 0.11, BLOCK_Y[1] - 0.01, HEAD_TOP),
    note="head cover over the two camshafts with the oil filler neck; spark plugs in the middle between the cams",
    faults="Leaking cover gasket: oil runs into the spark plug wells, plugs and lead ends sit in oil = spark "
            "jumping, jerking and stalling, worse in damp.", bevel=0.015)
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Spark_plug_well_{i}", S, (CX, y, HEAD_TOP + 0.004), 0.016, 0.012, "Z",
        note=f"spark plug hole for cylinder {i} (cylinder 1 at the timing end, on the right); spark plug AU17DVRM, "
             "thread M14x1.25",
        faults="Water or oil in a spark plug well: cylinder misfire, warning light on (misfire fault), typical "
                "after driving in rain or a car wash.", mat=mat_rubber)
# Front edge kept 3.5 cm behind the block face so the downpipe can drop between the pan and the
# anti-roll bar / front crossbar of Chassis_L2 (X 0.361..0.435, Z 0.19..0.26).
box("Oil_sump", S, (CX - 0.10, BLOCK_Y[0] + 0.02, 0.25), (CX + 0.08, BLOCK_Y[1] - 0.04, CZ - 0.07),
    note="pressed steel sump (outline estimated); lowest point of the engine (below it the sump guard, not in "
         "this group); oil capacity 3.5 l (vazbook)",
    faults="Dented or punctured by a kerb, oil leak at the drain plug. Low oil = oil pressure light, not "
            "check-engine.", bevel=0.008)
box("Cover_timing", S, (CX - 0.10, BLOCK_Y[0] - 0.05, CZ - 0.02), (CX + 0.12, BLOCK_Y[0], HEAD_TOP - 0.01),
    note="plastic timing belt cover on the right side of the engine (2 cam pulleys at the top)",
    faults="Under the cover: timing belt (replace every 45 000 km on the 16V), tensioner, water pump. A jumped "
            "tooth = wrong timing, stalling and a cam/crank sensor fault.", bevel=0.01)
cyl("Pulley_crankshaft", S, (CX, BLOCK_Y[0] - 0.065, CZ), 0.065, 0.03, "Y",
    note="poly-V alternator pulley + 60-2 toothed wheel for the crank sensor (teeth every 6 degrees, gap 18 "
         "degrees)",
    faults="Delaminated damper rubber or a damaged tooth on the 60-2 wheel = faulty crank sensor signal, engine "
            "stalls or will not start (possible).")
cyl("Flywheel", S, (CX, BLOCK_Y[1] + 0.02, CZ), 0.135, 0.025, "Y",
    note="flywheel between block and clutch (hidden by the clutch housing)",
    faults="Worn starter ring gear (starter rattles). On this car the crank sensor reads from the pulley, not "
            "the flywheel.")
# 16V: the inlet manifold blocks lifting the alternator out upwards (ZR_ALT), so it sits on the
# firewall side under the manifold, at the belt end (right support removal needs its belt off: VB_RIGHT).
ALT_C = (CX - 0.19, -0.30, CZ + 0.08)
cyl("Alternator", S, ALT_C, 0.065, 0.14, "Y",
    source=f"at the rear under the intake on the belt side: {ZR_ALT} (16V: remove downwards, the intake blocks the "
           f"way up), {VB_RIGHT} (alternator belt by the right mount){POSITION_ESTIMATE}",
    level=2,
    note="alternator 9402.3701 (80-90 A) on the rear side of the block under the intake, on the right by the "
         "belt; poly-V belt drive from the crank",
    faults="Worn brushes or regulator: charge warning light, weak battery. Low voltage can cause unstable idle "
            "and ECU errors; water on the regulator after rain is possible.")
box("Alternator_belt", S, (ALT_C[0] - 0.065, -0.395, CZ - 0.065), (CX + 0.06, -0.385, ALT_C[2] + 0.065),
    note="poly-V belt crank -> alternator, outside the timing cover; outline as a thin plate",
    faults="Squeals in the wet (slips), a snapped belt = no charging.", mat=mat_hose)
cyl("Oil_filter", S, (CX - 0.15, -0.06, CZ + 0.05), 0.040, 0.085, "X",
    source=f"{VB_ENGINE}: filter boss on the left side of the block seen from the pulley = the bulkhead side"
           f"{POSITION_ESTIMATE}",
    level=2,
    note="on the rear side of the block (towards the bulkhead), under the intake; access from below",
    faults="Leaking sealing ring after replacement; a clogged filter is bypassed through the relief valve.")
tube("Dipstick_oil", S, [(CX + 0.12, -0.10, CZ + 0.02), (CX + 0.13, -0.10, CZ + 0.25), (CX + 0.135, -0.08, HEAD_TOP + 0.02)],
     0.006, note="dipstick guide tube on the front side of the block (estimate)",
     faults="Check oil consumption at every refuelling.")
cyl("Dipstick_oil_grip", S, (CX + 0.135, -0.08, HEAD_TOP + 0.03), 0.015, 0.02, "Z",
    note="yellow dipstick handle", mat=mats["Ignition_Electrics"])
for nm, lo, hi, nt in (
        ("Mount_engine_right", (CX - 0.04, -0.47, DECK_Z - 0.02), (CX + 0.04, -0.38, DECK_Z + 0.04),
         "right mount on the body (by the alternator belt); cushion with upper and lower limiter; position "
         "estimated"),
        ("Mount_engine_left", (CX - 0.04, 0.46, CZ + 0.02), (CX + 0.04, 0.55, CZ + 0.10),
         "left mount on the gearbox; position estimated"),
        ("Mount_engine_rear", (CX - 0.26, 0.06, 0.27), (CX - 0.17, 0.14, 0.34),
         "the 16V has no rear mount like the 8V: instead a lower rod engine -> crossmember and an upper rod "
         f"engine -> body (the upper one is missing in the model; {VB_ROD}); the object keeps the original name, "
         "position estimated")):
    box(nm, S, lo, hi, note=nt,
        faults="Torn or knocked-out bushing: knocks when pulling away and changing gear, vibration at idle. "
                "Engine movement can strain wiring and connectors (possible link with dropouts).", mat=mat_rubber)

# =============================================================================
# COOLING
# =============================================================================
S = "Cooling"
box("Radiator", S, (0.641, -0.28, 0.30), (0.675, 0.28, 0.64), source=f"core 560 x 340 x 34 mm: {NISSENS}{POSITION_ESTIMATE}",
    level=2,
    note="aluminium radiator with plastic tanks (OE 21101301012); core 560 x 340 x 34 mm, necks 32 mm; the side "
         "tanks are missing in the model",
    faults="Cracked plastic tank, clogged fins; overheating. Without A/C there is only one radiator.")
cyl("Fan", S, (0.615, 0.0, 0.47), 0.15, 0.04, "X",
    note="electric fan behind the radiator, switched by the ECU according to temperature",
    faults="Does not switch on (relay, fuse, motor) = overheating in queues. The ECU switches it according to "
            "the temperature sensor.")
box("Fan_cover", S, (0.59, -0.18, 0.31), (0.635, 0.18, 0.63), note="fan shroud", mat=mats["Cooling"])
box("Expansion_tank", S, (-0.32, -0.58, 0.60), (-0.18, -0.44, 0.78), source=UNVERIFIED,
    note="at the rear right by the bulkhead / by the right strut (side estimated); held by a strap, 3 hoses "
         "(vapour from the radiator, vapour from the heater, equalising)",
    faults="Cracked tank or faulty cap (pressure valve) = coolant loss, air in the system, overheating.")
box("Temperature_housing_thermostat", S, (CX - 0.07, BLOCK_Y[1], DECK_Z - 0.05), (CX + 0.0, BLOCK_Y[1] + 0.06, DECK_Z + 0.03),
    source=f"{VB_STEERING}: temperature sensor in the thermostat housing under the air filter; filter on the left "
           f"(see Air_filter_housing){POSITION_ESTIMATE}",
    level=2,
    note="thermostat on the left side of the engine (gearbox side), under the air filter",
    faults="Stuck open: the engine does not warm up, the ECU meters a rich mixture for a cold engine. Stuck "
            "closed: overheating.")
cyl("Water_pump", S, (CX - 0.06, BLOCK_Y[0] - 0.02, CZ + 0.10), 0.045, 0.03, "Y",
    source=f"{VB_ENGINE}: pump in a cavity on the left side of the block seen from the pulley = the bulkhead side, "
           f"driven by the timing belt{POSITION_ESTIMATE}",
    level=2,
    note="water pump under the timing cover, on the rear side, driven by the timing belt",
    faults="Leak or bearing play; a seized pump strips the timing belt = bent valves.")
tube("Hose_upper", S, [(CX - 0.02, BLOCK_Y[1] + 0.06, DECK_Z), (0.30, 0.11, 0.595), (0.50, 0.17, 0.60),
                         (0.641, 0.22, 0.60)],
     0.016, note="outlet from the thermostat housing under the air filter -> upper radiator tank; neck 32 mm",
     mat=mat_hose, faults="Cracked hose or loose clamp: coolant leak, steam from under the bonnet.")
tube("Hose_lower", S, [(0.641, 0.22, 0.33), (0.50, 0.20, 0.42), (0.38, 0.17, 0.545), (0.30, 0.16, 0.545),
                         (CX - 0.035, BLOCK_Y[1] + 0.05, DECK_Z - 0.055)],
     0.016, note="lower radiator tank -> thermostat, above the clutch housing; neck 32 mm", mat=mat_hose,
     faults="Cracked hose, coolant leak.")
tube("Pipe_to_pump", S, [(CX - 0.06, BLOCK_Y[1] + 0.03, DECK_Z - 0.06), (CX - 0.11, -0.05, CZ + 0.17),
                              (CX - 0.09, -0.24, CZ + 0.17), (CX - 0.10, BLOCK_Y[0] + 0.005, CZ + 0.10)],
     0.010, note="connecting pipe thermostat -> pump behind the block, above the alternator (route estimated)")
tube("Hose_expansion", S, [(-0.25, -0.51, 0.60), (-0.05, -0.40, 0.65), (CX - 0.05, BLOCK_Y[1] + 0.04, DECK_Z + 0.02)],
     0.007, note="hose from the expansion tank to the thermostat (route estimated)", mat=mat_hose)

# =============================================================================
# FUEL AND INTAKE
# =============================================================================
S = "Fuel_Intake"
# Air filter on the left: the starter (on the clutch housing, gearbox side) needs it removed
# (VB_STARTER) and the coolant sensor on the thermostat housing sits under it (VB_STEERING).
# Its rear rubber post sits on a bracket of the battery shelf, the front ones in the body
# panel (VB_FILTER) - so the battery stands next to it, at the front left.
box("Air_filter_housing", S, (0.13, 0.13, 0.62), (0.37, 0.39, 0.735),
    source=f"on the left above the gearbox and thermostat: {VB_STARTER} (remove the filter for the starter), "
           f"{VB_STEERING} (temperature sensor under the filter), {VB_FILTER} (3 rubber posts, the rear one on the "
           f"battery tray bracket){POSITION_ESTIMATE}; size estimated (ceiling = bonnet)",
    level=2,
    note="air filter housing on the left above the gearbox, on three rubber posts; right next to the battery",
    faults="Clogged element = less power. Water sucked in from a puddle or a leak: possible stalling (possible). "
            "The intake hose must not touch the starter terminal (vazbook).", bevel=0.01)
tube("Intake_inlet", S, [(0.37, 0.25, 0.68), (0.48, 0.25, 0.685), (0.575, 0.25, 0.665)], 0.028,
     note="intake snorkel from the front wall of the filter housing forwards to the front panel of the body "
          "(screwed to the panel); route estimated")
tube("Intake_piping", S, [(0.04, 0.27, 0.68), (0.02, 0.22, 0.70), (0.045, 0.17, 0.70)],
     0.032, note="corrugated hose from the airflow sensor to the throttle body", mat=mat_hose,
     faults="Cracked corrugated hose behind the airflow sensor = unmetered air, lean mixture, fluctuating revs "
             "and stalling on lifting off, warning light (lean mixture).")
box("Throttle_body", S, (-0.03, 0.10, 0.65), (0.04, 0.16, 0.75),
    note="throttle body on the intake module (on studs); plenum side estimated; throttle cable; coolant flows "
         "through it (heating)",
    faults="Clogged throttle plate and idle passage (carbon): idle fluctuates and drops, stalls when coasting up "
            "to a junction. Cleaning helps.")
box("Intake_resonator", S, (-0.20, -0.30, 0.64), (-0.03, 0.10, 0.76),
    note="16V 2112: aluminium plenum (receiver) behind the head, towards the bulkhead",
    faults="Leaking gasket or vacuum hose to the brake booster = unmetered air.", bevel=0.02)
for i, y in enumerate(CYL_Y, 1):
    tube(f"Intake_runner_{i}", S, [(-0.10, y, 0.64), (-0.08, y, 0.56), (0.02, y, 0.57), (CX - 0.12, y, DECK_Z + 0.04)],
         0.020, note=f"intake runner of cylinder {i}; under the plenum into the head (shape estimated)")
tube("Fuel_rail", S, [(CX - 0.16, -0.30, DECK_Z + 0.07), (CX - 0.16, 0.05, DECK_Z + 0.07)], 0.009,
     note="fuel rail above the intake ports; on the 2112 the pressure regulator sits on it "
          "(Regulator_pressure_fuel)",
     smooth=False,
     faults="Leaking joints = petrol smell. Low pressure (pump, filter, regulator) = stalling under load.")
cyl("Regulator_pressure_fuel", S, (CX - 0.16, 0.07, DECK_Z + 0.07), 0.016, 0.04, "Y",
    source=f"{VB_FUEL}: on the 2112 engine the pressure regulator is on the rail; rail end estimated",
    level=2,
    note="diaphragm fuel pressure regulator at the end of the rail; operating pressure 284-325 kPa (2112), vacuum "
         "hose to the plenum, return line to the tank",
    faults="Ruptured diaphragm: petrol in the vacuum hose, rich mixture, worse hot starting, warning light. "
            "Stuck: low pressure and stalling under load. Check with a pressure gauge on the rail.")
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Injector_{i}", S, (CX - 0.145, y, DECK_Z + 0.045), 0.010, 0.05, "Z",
        note=f"injector of cylinder {i}; electromagnetic, 4 holes, sprays onto the inlet valve",
        faults="Clogged or dripping injector; corroded connector = cylinder misfire and warning light.")
# Saddle tank over the exhaust/handbrake channel (Body_L1: channel Y +-0.155 up to Z 0.38,
# raised rear floor underside Z 0.44, floor step X -1.74; Chassis_L1: arm pivots X -2.00 at
# Y +-0.56, beam X -2.12). Lengthened rearwards between the pivots (they sit outside Y +-0.50)
# so the volume reaches the 43 l of VB_FUEL.
# The extension behind X -1.97 starts at Z 0.245, so the handbrake cables and rear brake lines
# of Chassis_L1 (Z 0.19..0.24 at X -1.9..-2.05) pass underneath it.
TANK_X = (-2.035, -1.76)
TANK_STEP_X, TANK_STEP_Z = -1.97, 0.245
TANK_Z = (0.21, 0.43)
CH_Y, CH_Z = 0.165, 0.39       # channel half-width and roof + 1 cm clearance
_bm = bmesh.new()
for lo, hi in (((TANK_STEP_X, CH_Y, TANK_Z[0]), (TANK_X[1], 0.50, TANK_Z[1])),
               ((TANK_STEP_X, -0.50, TANK_Z[0]), (TANK_X[1], -CH_Y, TANK_Z[1])),
               ((TANK_X[0], CH_Y, TANK_STEP_Z), (TANK_STEP_X + 0.001, 0.50, TANK_Z[1])),
               ((TANK_X[0], -0.50, TANK_STEP_Z), (TANK_STEP_X + 0.001, -CH_Y, TANK_Z[1])),
               ((TANK_X[0], -CH_Y - 0.001, CH_Z), (TANK_X[1], CH_Y + 0.001, TANK_Z[1]))):
    geom = bmesh.ops.create_cube(_bm, size=1.0)["verts"]
    for v in geom:
        v.co = Vector([(l + h) / 2 + v.co[i] * (h - l) for i, (l, h) in enumerate(zip(lo, hi))])
tank = c.mesh_from_bmesh("Fuel_tank", _bm, cols[S], mats[S])
put(tank, S, f"capacity 43 l, 2 steel straps, neck on the right, pump hatch under the rear seat: {VB_FUEL}; shape "
             "(saddle) and dimensions estimated in the space between the floor step and the rear crossmember",
    note="saddle tank under the rear seat ahead of the rear crossmember, saddle over the channel for the exhaust "
         "and handbrake cables; hung on two steel straps; model volume ~43 l according to vazbook",
    faults="Rust and dirt at the bottom: clogged pump strainer.", level=2)
cyl("Fuel_pump", S, (-1.86, -0.33, 0.32), 0.035, 0.22, "Z",
    source=f"{VB_FUEL}: electric pump in the tank (fuel module with level sender), hatch under the rear seat"
           f"{POSITION_ESTIMATE}",
    level=2,
    note="fuel module (pump + level sender) in the right half of the saddle tank, access through a hatch in the "
         "floor under the rear seat; switched by a relay from the ECU",
    faults="Weakening pump or clogged strainer: the engine stalls under load or when hot, then starts again. "
            "Corroded connector under the seat or faulty pump relay (Relay_control_system) = sudden cut-out "
            "(possible link with damp). When the ignition is switched on, ~2 s of buzzing should be heard. Rail "
            "pressure 284-325 kPa.")
cyl("Fuel_filter", S, (-1.55, -0.40, 0.17), 0.018, 0.12, "X",
    note="fine fuel filter (paper element in a metal casing) on the line between pump and rail; location under "
         "the floor estimated",
    faults="Clogged filter = low fuel pressure, stalling at full throttle. Cheap to replace, often neglected.")
tube("Fuel_line", S, [(-1.86, -0.33, 0.434), (-1.86, -0.45, 0.434), (-1.80, -0.53, 0.40),
                            (-1.80, -0.53, 0.20), (-1.74, -0.50, 0.175), (-1.62, -0.40, 0.175), (-0.80, -0.40, 0.175),
                            (-0.37, -0.40, 0.175), (-0.33, -0.40, 0.30), (-0.25, -0.40, 0.45), (-0.05, -0.36, 0.62),
                            (CX - 0.16, -0.32, DECK_Z + 0.07)],
     0.005, smooth=False, note="from the pump flange, down behind the floor step, forwards under the floor on the "
                               "right, then a hose to the rail (route estimated); the return line from the "
                               "regulator on the rail is missing",
     faults="Rusted steel pipes under the floor, sweating hose; fuel leak.")
tube("Filler_neck", S, [(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446),
                         (-2.065, -0.696, 0.482), (-2.125, -0.73, 0.525), (-2.191, -0.752, 0.57),
                         (-2.263, -0.77, 0.611), (-2.341, -0.783, 0.648), (-2.425, -0.775, 0.68),
                         (-2.517, -0.76, 0.709), (-2.619, -0.75, 0.738),
                         (-2.78, -0.75, 0.775), (-2.845, -0.755, 0.79), (-2.86, -0.775, 0.79)], 0.022, smooth=False,
     note="filler neck from the right half of the tank above the right rear wheel (right side confirmed by "
          "vazbook); the last ~0.35 m 5 cm inside the outer panel (Y -0.75), at the flap briefly out to the cap "
          "(route estimated)", mat=mat_hose)
cyl("Cap_tank", S, (-2.86, -0.80, 0.79), 0.035, 0.02, "Y", note="fuel filler cap at the rear right")

# =============================================================================
# IGNITION AND ELECTRICS
# =============================================================================
S = "Ignition_Electrics"
box("Battery", S, (0.168, 0.40, 0.54), (0.41, 0.575, 0.73),
    source=f"55 Ah: {VB}electrics/device/opisanie-elektrooborudovaniya-avtomobilya; 242 x 175 x 190 mm: {AKB}; at "
           f"the front left next to the air filter, whose rear post is on the battery tray bracket: {VB_FILTER} "
           "(side deduced, not confirmed by photo); orientation estimated",
    level=2,
    note="12 V 55 Ah, 242 x 175 x 190 mm; on the left behind the left headlamp (Headlamp_L in Body_L2 ends at X "
         "0.417), next to the air filter housing, above the gearbox",
    faults="Oxidised terminals or loose ground: sudden dropouts, ECU reset, stalling. Also check the "
            "engine-to-body ground.")
# On the cylinder head (MODULE), three nuts on studs, under the decorative engine cover
# (vazbook). Which end of the head is not stated; placed at the gearbox end.
box("Module_ignition", S, (CX - 0.07, BLOCK_Y[1] - 0.004, DECK_Z + 0.035), (CX + 0.05, BLOCK_Y[1] + 0.026, DECK_Z + 0.115),
    source=f"on the cylinder head, 3 nuts on studs: {MODULE} and {VB}"
           "power/manage/modul-zazhiganiya-dvigatelya-2112-1-5i-16v-proverka-i-zamena; which end of the head is "
           "not verified (left assumed)",
    note="2112 1.5 16V from 2002: ignition module with 4 HT leads (the later 21124 has coils on the plugs); on "
         "the cylinder head, which end - not verified",
    faults="Cracked module or moisture on its terminals: two cylinders misfire (1+4 or 2+3), jerking, warning "
            "light, worse in rain. Typical fault.")
MOD_OUT = (CX - 0.01, BLOCK_Y[1] + 0.011, DECK_Z + 0.115)
for i, y in enumerate(CYL_Y, 1):
    tube(f"HT_lead_{i}", S, [(MOD_OUT[0] - 0.045 + 0.03 * (i - 1), MOD_OUT[1], MOD_OUT[2]),
                              (CX - 0.07 + 0.02 * i, 0.03, HEAD_TOP + 0.03),
                              (CX - 0.03, y + 0.02, HEAD_TOP + 0.035), (CX, y, HEAD_TOP + 0.01)],
         0.0045, mat=mat_wire, note=f"HT lead module -> spark plug {i}",
         faults="Punctured insulation or damp ends: in rain the spark jumps to ground, the engine misfires and "
                 "stalls, warning light on. A common cause of stalling in the rain.")
cyl("Sensor_crankshaft", S, (CX + 0.075, BLOCK_Y[0] - 0.065, CZ - 0.04), 0.011, 0.05, "Z", mat=mat_sensor,
    source=f"{VB_STEERING}: inductive, in a boss on the block, reads the teeth of the pulley (6 degrees, gap 18 "
           f"degrees){POSITION_ESTIMATE}",
    level=2,
    note="inductive sensor in a boss on the block over the 60-2 wheel on the crank pulley, at the bottom right",
    faults="Without its signal the engine dies immediately and will not restart. Corroded connector, flooded "
            "with water or oil, or faulty winding (often when hot). Prime suspect for stalling in the rain.")
cyl("Sensor_camshaft", S, (CX - 0.07, BLOCK_Y[0] + 0.01, DECK_Z + 0.07), 0.011, 0.04, "Y", mat=mat_sensor,
    source=f"{VB_STEERING}: Hall sensor on the cylinder head by the rear timing belt cover{POSITION_ESTIMATE}",
    level=2,
    note="phase sensor (Hall) on the right side of the head by the timing cover",
    faults="Failure = phase fault, the ECU switches to group injection; the engine usually runs, warning light "
            "on.")
# Euro 2 VAZ-2112 has one sensor at the bottom of the downpipe before the catalyst (VB_EXHAUST);
# Euro 3 cars add a second one after it (VB_STEERING). The modelled car is Euro 3, so both.
LAMBDA1 = (0.02, 0.02, 0.25)
cyl("Lambda_probe", S, LAMBDA1, 0.011, 0.05, "Z", mat=mat_sensor,
    source=f"{VB_EXHAUST}: on the 2112 low on the front pipe ahead of the catalytic converter{POSITION_ESTIMATE}",
    level=2,
    note="upstream (control) heated lambda sensor low on the front pipe ahead of the catalytic converter, under "
         "the engine",
    faults="Poisoned or old sensor: higher consumption, warning light. Broken or damp heater wire = heater "
            "fault. On its own the engine usually does not stall. Low under the car - connector and cable get "
            "water from the wheel.")
cyl("Lambda_probe_after_catalyst", S, (-0.72, 0.03, 0.31), 0.011, 0.06, "Z", mat=mat_sensor,
    source=f"{VB_STEERING}: Euro 3 cars have a second sensor after the catalytic converter; this car is Euro 3"
           f"{POSITION_ESTIMATE}",
    level=2,
    note="second (diagnostic) sensor after the catalytic converter - Euro 3; whether this car really has it will "
         "be confirmed by a look from below",
    faults="Catalytic converter efficiency fault; the engine runs normally.")
cyl("Sensor_temperature_coolant_fluid", S, (CX - 0.035, BLOCK_Y[1] + 0.065, DECK_Z + 0.01), 0.009, 0.03, "Y",
    mat=mat_sensor,
    source=f"{VB_STEERING}: thermistor in the thermostat housing under the air filter{POSITION_ESTIMATE}",
    level=2,
    note="temperature sensor (thermistor) in the thermostat housing, under the air filter",
    faults="False value (e.g. -40 °C): the ECU enriches the mixture, the engine floods and stalls, warning "
            "light. Corroded connector.")
cyl("Sensor_position_throttle_body", S, (0.046, 0.13, 0.70), 0.020, 0.012, "X", mat=mat_sensor,
    note="potentiometer on the throttle spindle (on the throttle body according to vazbook)",
    faults="Worn potentiometer track: jerking, stalling on lifting off, warning light.")
box("Regulator_idle", S, (-0.03, 0.06, 0.75), (0.03, 0.10, 0.78), mat=mat_sensor,
    note="idle stepper motor with a closing needle on the throttle body",
    faults="Clogged or faulty idle valve: idle drops and fluctuates, the engine stalls when stopping or pressing "
            "the clutch. Strong candidate for stalling on the move when coasting up.")
cyl("Sensor_flow_air", S, (0.085, 0.27, 0.68), 0.037, 0.09, "X", mat=mat_sensor,
    source=f"{VB_STEERING}: hot-film sensor between the air filter and the throttle body; {VB_FILTER}: removed "
           f"together with the filter housing{POSITION_ESTIMATE}",
    level=2,
    note="mass air flow sensor (MAF, DMRV, hot-film) on the filter housing outlet; the 2112 has no MAP sensor",
    faults="Dirty or ageing MAF: inaccurate mixture, surging, stalling on lifting off, warning light. A damp "
            "connector can give dropouts (possible).")
box("Sensor_knock", S, (CX + 0.115, -0.15, CZ + 0.04), (CX + 0.125, -0.12, CZ + 0.07), mat=mat_sensor,
    source=f"{VB_STEERING}: piezo sensor on the front wall of the block{POSITION_ESTIMATE} (between the cylinders "
           "and height)",
    level=2,
    note="piezo knock sensor on the front wall of the block (exhaust side), under the manifold; access from below",
    faults="Loose or faulty: warning light, the ECU retards the ignition, less power. The engine does not stall "
            "because of it.")
cyl("Sensor_speed", S, (0.08, 0.32, 0.53), 0.015, 0.05, "Z", mat=mat_sensor,
    note="vehicle speed sensor on the gearbox, driven by a gear on the differential casing (vazbook); location on "
         "the casing estimated",
    faults="Faulty sensor: speedometer does not work, the ECU does not know the car is moving and may control "
            "idle worse when coasting up (possible link with stalling), warning light.")
box("Control_unit_ECU", S, (-1.00, -0.33, 0.36), (-0.82, -0.19, 0.42),
    source=f"under the centre console, access after removing the right console side panel: {VB_ECU}, {VB_STEERING}"
           f"{POSITION_ESTIMATE}",
    level=2,
    note="ECU under the centre console on the right (by the front passenger's feet), 2 nuts and a plastic "
         "bracket; type (Bosch MP7.0 Euro 3 / Januar / M1.5.4) given by the label",
    faults="Damp in the cabin (water ingress) into the ECU connector, dry joints. If there is no communication, "
            "try diagnostics directly at the ECU connector.")
box("Relay_control_system", S, (-0.98, -0.17, 0.43), (-0.92, -0.11, 0.49), mat=mat_sensor,
    source=f"engine management relays and fuses under the dashboard console: {VB}"
           f"power/manage/rele-i-predohraniteli-sistemy-upravleniya-dvigatelem{POSITION_ESTIMATE}",
    level=2,
    note="bracket for the engine management relays and fuses (main relay, fuel pump relay, fan relay) under the "
         "console next to the ECU",
    faults="Oxidised contacts or a dry joint in the pump relay or main relay: the engine cuts out suddenly on "
            "the move and after a while starts again; damp in the cabin. A cheap candidate for stalling - replace "
            "the relays with new ones.")
# Immobiliser control unit sits under the console with the ECU (VB_STEERING).
box("Immobiliser_APS", S, (-0.80, -0.10, 0.56), (-0.72, -0.02, 0.60),
    source=f"{VB_STEERING}: immobiliser control unit under the dashboard console (together with the ECU)"
           f"{POSITION_ESTIMATE}",
    level=2,
    note="immobiliser control unit (APS-6) under the dashboard console",
    faults="The K-Line from the diagnostic socket runs through the immobiliser connector. When the unit is "
            "disconnected or faulty, the K-Line is broken and OBD diagnostics do not communicate.")
box("Connector_immobiliser", S, (-0.78, -0.03, 0.52), (-0.74, 0.01, 0.55), mat=mat_sensor, source=UNVERIFIED,
    note="immobiliser connector at its unit under the console; the K-Line passes through it",
    faults="Broken K-Line = OBD does not communicate. A disconnected connector can short or corrode.")
tube("Wire_K_Line", S, [(-0.855, 0.17, 0.715), (-0.86, 0.15, 0.68), (-0.80, 0.06, 0.60),
                          (-0.76, -0.01, 0.55), (-0.80, -0.12, 0.50), (-0.91, -0.23, 0.42)],
     0.004, mat=mat_sensor, note="K-Line: OBD socket (OBD_socket in Interior, Body_L1; according to vazbook low "
                                 "on the dashboard on the driver's side) -> immobiliser connector -> ECU (route "
                                 "schematic)",
     faults="Break: most often in the immobiliser connector.")
box("Fuse_housing", S, (-0.82, 0.55, 0.55), (-0.70, 0.70, 0.72), source=UNVERIFIED,
    note="fuse and relay block in the dashboard on the left (estimate)",
    faults="Oxidised fuse or relay contacts (main relay, pump relay, fan relay): the engine cuts out suddenly; "
            "damp in the cabin.")
tube("Main_harness", S, [(-0.76, 0.66, 0.66), (-0.62, 0.68, 0.76), (-0.50, 0.66, 0.74), (-0.38, 0.60, 0.58),
                          (-0.20, 0.47, 0.58), (0.06, 0.45, 0.62), (0.16, 0.47, 0.68)],
     0.012, note="main harness: fuses -> bulkhead grommet -> left side of the engine bay -> battery/front",
     faults="Bulkhead grommet and connectors on the engine side: damp and corrosion, dropouts.")
tube("Harness_control_unit", S, [(-0.92, -0.26, 0.42), (-0.70, -0.22, 0.55), (-0.48, -0.15, 0.68),
                                   (-0.25, -0.05, 0.62), (-0.02, -0.10, 0.60), (CX - 0.16, -0.10, DECK_Z + 0.10),
                                   (CX - 0.14, -0.30, CZ + 0.22), (CX - 0.08, -0.385, CZ + 0.07),
                                   (CX + 0.07, -0.39, CZ - 0.04)],
     0.009, note="ECU harness through the bulkhead to the injectors, sensors and crank sensor (route estimated)",
     faults="Harness chafed on the engine, corroded sensor connectors; water in connectors after rain = stalling "
             "and warning light.")
cyl("Starter", S, (CX - 0.12, 0.30, CZ + 0.02), 0.045, 0.16, "Y", source=UNVERIFIED,
    note="starter on the clutch housing (gearbox side), under the air filter (the filter is removed when "
         "replacing it); front/rear side of the housing estimated",
    faults="Worn brushes or bendix; bad ground.")

# =============================================================================
# CLUTCH AND GEARBOX
# =============================================================================
S = "Clutch_Gearbox"
cyl("Housing_clutch", S, (CX - 0.02, BLOCK_Y[1] + 0.065, CZ), 0.16, 0.09, "Y",
    note="clutch bell housing between engine and gearbox (the first of the three parts of the casing); inside a "
         "200 mm friction plate, pressure plate and release bearing",
    faults="Worn friction plate: clutch bites right at the top, slips uphill (revs rise, the car does not). Then "
            "replace the friction plate, pressure plate and release bearing.")
cyl("Friction_disc_clutch", S, (CX, BLOCK_Y[1] + 0.038, CZ), 0.10, 0.008, "Y",
    source=f"diameter 200 mm: {ZR_CLUTCH} (the 2112 clutch is the same size as the 2110); construction: "
           f"{VB_CLUTCH}; thickness estimated",
    level=2,
    note="driven plate (friction plate) 200 mm, 12 sectors with riveted linings, between flywheel and pressure "
         "plate",
    faults="Worn lining: the pedal rises and the biting point moves up (vazbook: as the lining wears the pedal "
            "rises above the floor), slip uphill. A clutch biting at the top = prime suspect.")
box("Housing_gearbox", S, (-0.02, 0.18, 0.28), (0.30, 0.44, 0.53),
    note="5-speed two-shaft 2112 gearbox with final drive and differential in one casing, on the left side (+Y)",
    faults="Oil leak at the driveshaft seals, noisy bearings, jumping out of gear.", bevel=0.02)
cyl("Differential", S, (0.03, 0.27, 0.31), 0.09, 0.13, "Y",
    note="differential in the lower rear part of the casing; on its casing the drive gear for the speed sensor")
box("Release_fork_clutch", S, (0.10, 0.26, 0.53), (0.14, 0.29, 0.60),
    note="clutch release fork lever on top of the casing; fork shaft in two plastic bushes",
    faults="Worn bush of the fork shaft; play.")
tube("Cable_clutch", S, [(0.12, 0.275, 0.60), (0.06, 0.32, 0.64), (-0.12, 0.56, 0.66), (-0.40, 0.585, 0.68),
                         (-0.55, 0.58, 0.69), (-0.61, 0.58, 0.69)],
     0.005, note="clutch cable from the fork outside the brake booster, through the bulkhead to the upper arm of "
                 "the clutch pedal (Pedal_clutch in Interior, Body_L1, Y=0.58). According to vazbook it is "
                 "adjusted manually - by moving the lower end of the cable sheath in its bracket (not by a "
                 "self-adjusting mechanism)",
     faults="Badly adjusted cable (lower end of the sheath in the bracket) or a sticking cable: shifted biting "
             "point. As the friction plate wears the pedal rises - adjust, and when that is not enough, replace "
             "the clutch.")
for side, y_in, y_out in (("left", 0.44, 0.63), ("right", 0.12, -0.63)):
    sgn = 1 if y_out > 0 else -1
    cyl(f"Inner_joint_{side}", S, (0.03, y_in + sgn * 0.035, 0.315), 0.042, 0.07, "Y",
        note=f"inner CV joint {side} (tripod)")
    ln = abs(y_out - y_in) - 0.12
    cyl(f"Driveshaft_{side}", S, (0.015, (y_in + y_out) / 2 + sgn * 0.005, 0.30), 0.012, ln, "Y",
        note=f"driveshaft {side}; the right one is longer and runs behind the sump")
    cyl(f"Outer_joint_{side}", S, (0.0, y_out - sgn * 0.035, 0.29), 0.045, 0.07, "Y",
        note=f"outer CV joint {side} at the wheel (boot)",
        faults="Torn boot: grease escapes, the joint clicks when turning under power.")
tube("Link_shift", S, [(0.00, 0.22, 0.30), (-0.30, 0.12, 0.26), (-0.60, 0.03, 0.26), (-0.87, 0.0, 0.34)],
     0.008, note="gear change rod from the gearbox through the tunnel to the foot of the lever base (Gear_lever "
                 "in Interior, X=-0.87); lever support joined to the casing by a torque rod with a rubber damper "
                 "(vazbook)",
     smooth=False,
     faults="Knocked-out joints and bushes of the rod: play in the gear lever, imprecise gear changes.")

# =============================================================================
# EXHAUST
# =============================================================================
S = "Exhaust"
box("Exhaust_manifold", S, (CX + 0.12, -0.27, DECK_Z - 0.10), (CX + 0.19, 0.03, DECK_Z + 0.03),
    note="cast-iron 4-1 exhaust manifold on the front side of the head (towards the radiator)",
    faults="Cracked manifold or blown gasket: hissing, unmetered air ahead of the lambda = wrong mixture and "
            "warning light.")
cyl("Manifold_outlet", S, (CX + 0.215, -0.12, DECK_Z - 0.10), 0.035, 0.08, "Z", note="manifold collector neck downwards")
cyl("Flange_manifold", S, (CX + 0.215, -0.12, DECK_Z - 0.145), 0.055, 0.012, "Z", note="manifold / front pipe flange")
# Over the front crossbar and anti-roll bar of Chassis_L2, down behind them, then under the pan.
tube("Front_pipe_Y_pipe", S, [(0.415, -0.12, 0.42), (0.44, -0.11, 0.33), (0.395, -0.08, 0.295),
                                  (0.325, -0.05, 0.29), (0.315, -0.04, 0.22), (0.15, 0.02, 0.20),
                                  (-0.20, 0.03, 0.25)], 0.026, smooth=False,
     note="front (intake) pipe down in front of the engine, over the crossmember and anti-roll bar (Chassis_L2), "
          "down behind them and rearwards under the sump; boss for the control lambda sensor at the bottom; into "
          "the catalytic converter through a flexible joint with a graphite ring and two springs (vazbook)",
     faults="Burnt through at the flange or a leaking flexible joint (graphite ring); a leak ahead of the lambda "
             "distorts its signal.")
box("Lambda_bung", S, (LAMBDA1[0] - 0.015, LAMBDA1[1] - 0.015, 0.205), (LAMBDA1[0] + 0.015, LAMBDA1[1] + 0.015, 0.235),
    note="boss for the control lambda sensor low on the front pipe")
cyl("Flange_catalyst_front", S, (-0.22, 0.03, 0.25), 0.05, 0.012, "X",
    note="flexible joint front pipe / catalytic converter: spherical graphite ring, 2 springs under the bolts")
cyl("Catalyst", S, (-0.45, 0.03, 0.25), 0.065, 0.40, "X",
    note="catalytic converter under the floor behind the engine (Euro 3), with a sheet-metal heat shield above "
         "it; between the front pipe and the auxiliary silencer (vazbook)",
    faults="Clogged or broken-up ceramic monolith: engine chokes, has no power, may stall. Prolonged misfiring "
            "(unburnt fuel) damages it.")
cyl("Flange_catalyst_rear", S, (-0.66, 0.03, 0.25), 0.05, 0.012, "X", note="flange behind the catalytic converter")
tube("Middle_pipe_front", S, [(-0.67, 0.03, 0.25), (-1.20, 0.05, 0.25)], 0.022, smooth=False,
     note="pipe to the resonator")
cyl("Resonator", S, (-1.42, 0.05, 0.25), 0.06, 0.42, "X",
    note="auxiliary silencer (resonator); rigid joint with the rear silencer with a steel ring (vazbook)",
    faults="Cracked weld or rusted-through shell: noise, exhaust gases under the floor (into the cabin). Not "
            "related to stalling or the warning light (it is behind the lambda).")
rez = bpy.data.objects["Resonator"]
cyl("Resonator_weld", S, (-1.20, 0.05, 0.25), 0.030, 0.03, "X", mat=mat_weld,
    note="RED: weld at the resonator inlet (location estimated)",
    faults="Cracked weld: noisy exhaust, gas leak.")
tube("Middle_pipe_rear", S, [(-1.63, 0.05, 0.25), (-1.97, 0.06, 0.26),
                                 (-2.04, 0.12, 0.31), (-2.12, 0.18, 0.385), (-2.25, 0.20, 0.385),
                                 (-2.36, 0.22, 0.37), (-2.50, 0.30, 0.31), (-2.72, 0.35, 0.28)], 0.022, smooth=False,
     note="pipe through the tunnel and the channel under the tank saddle, then up over the rear crossmember "
          "(Chassis_L1 X=-2.12) to the silencer (route estimated)")
cyl("Rear_silencer", S, (-2.93, 0.35, 0.28), 0.10, 0.42, "X", note="rear silencer at the back (side estimated, "
                                                                    "from L0)",
    faults="Rusted-through shell or joints: noise, vibration; hanger torn off.")
tube("Tailpipe", S, [(-3.13, 0.35, 0.195), (-3.33, 0.38, 0.185)], 0.02, smooth=False, note="exhaust tailpipe")
for nm, x, y, z in (("Hanger_front", -0.75, 0.03, 0.32), ("Hanger_resonator", -1.65, 0.05, 0.32),
                    ("Hanger_silencer_front", -2.80, 0.35, 0.40), ("Hanger_silencer_rear", -3.10, 0.35, 0.40)):
    cyl(nm, S, (x, y, z), 0.022, 0.012, "Y", mat=mat_rubber,
        note="rubber hanger cushion (vazbook: 4 cushions, reinforced at the rear silencer); position estimated",
        faults="Torn or perished rubber: exhaust knocks, stresses the welds (mainly the resonator weld).")


# --- checks, save, renders -------------------------------------------------------
def mesh_volume(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    v = bm.calc_volume()
    bm.free()
    return v


# The boxes overlap only in 1 mm slivers, so their summed volume is the tank volume.
print(f"TANK volume {mesh_volume(bpy.data.objects['Fuel_tank']) * 1000:.1f} l (vazbook: 43 l)")

c.save(os.path.join(ROOT, "parts", "Powertrain_L2.blend"))
c.preview(os.path.join(ROOT, "renders", "Powertrain_L2.png"))


def render_view(path, centre, dist, view, lens=35, size=1000):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("ViewCam")
    cam = bpy.data.objects.new("ViewCam", cam_data)
    scene.collection.objects.link(cam)
    d = Vector(view).normalized()
    cam.location = Vector(centre) + d * dist
    cam.rotation_euler = (Vector(centre) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    scene.camera = cam
    scene.render.resolution_x = size
    scene.render.resolution_y = int(size * 0.7)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


bay = (0.10, 0.0, 0.50)
VIEWS = {"engine_bay": (0.9, -1.0, 1.1), "from_behind_top": (-1.0, 0.6, 1.2), "side": (0.0, -1.0, 0.0),
         "from_left": (0.6, 1.0, 0.8)}
for nm, v in VIEWS.items():
    if nm in sys.argv:
        render_view(os.path.join(ROOT, "renders", f"Powertrain_L2_{nm}.png"), bay, 2.0, v)
render_view(os.path.join(ROOT, "renders", "Powertrain_L2_engine_bay.png"), bay, 2.0, VIEWS["engine_bay"])

counts = {n: len(cols[n].objects) for n in GROUP}
lv2 = sum(1 for o in bpy.data.objects if o.get("level") == 2)
print("POWERTRAIN L2 OK", counts, "total", sum(counts.values()), "level2", lv2)

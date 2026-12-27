"""Level 1: powertrain group - engine, cooling, fuel/intake, ignition/electrics,
clutch/gearbox and exhaust, each main sub-part a separate object.

Run:  blender -b --factory-startup --python scripts/Powertrain_L1.py
Out:  parts/Powertrain_L1.blend, renders/Powertrain_L1.png, renders/Powertrain_L1_engine_bay.png

Layout (estimates, see status/Powertrain.md): transverse engine in front of the front
axle, exhaust side facing the radiator (+X), intake plenum facing the firewall,
timing belt on the right (-Y), clutch and gearbox on the left (+Y).
Crankshaft axis at X=0.20, Z=0.38; cylinders at Y = -0.254 .. +0.014.
"""
import math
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
CX, CZ = 0.20, 0.38            # crankshaft axis (X, Z)
BLOCK_Y = (-0.32, 0.08)        # block length along Y (4 x 82 mm bore, ~89 mm pitch, estimate)
CYL_Y = [-0.2535, -0.1645, -0.0755, 0.0135]
DECK_Z = CZ + 0.195            # deck height of the 2112 block ~195 mm (estimate)
HEAD_TOP = DECK_Z + 0.125


def put(obj, system, source, note="", faults="", mat=None):
    c.tag(obj, system, 1, source, note)
    if faults:
        obj["faults"] = faults
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def box(name, system, lo, hi, source=ESTIMATE, note="", faults="", mat=None, bevel=0.0):
    centre = [(a + b) / 2 for a, b in zip(lo, hi)]
    size = [b - a for a, b in zip(lo, hi)]
    o = c.box(name, centre, size, cols[system], mats[system], bevel=bevel)
    return put(o, system, source, note, faults, mat)


def cyl(name, system, centre, r, depth, axis, source=ESTIMATE, note="", faults="", mat=None, seg=24):
    o = c.cylinder(name, centre, r, depth, cols[system], mats[system], axis=axis, segments=seg)
    return put(o, system, source, note, faults, mat)


def tube(name, system, pts, r, source=ESTIMATE, note="", faults="", mat=None, smooth=True):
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
    c.tag(o, system, 1, source, note)
    if faults:
        o["faults"] = faults
    return o


# =============================================================================
# MOTOR
# =============================================================================
S = "Engine"
box("Cylinder_block", S, (CX - 0.115, BLOCK_Y[0], CZ - 0.07), (CX + 0.115, BLOCK_Y[1], DECK_Z),
    note="cast-iron 2112 block, 4 cylinders in line, bore 82 mm; outline is a cuboid",
    faults="Block cracked after freezing (rare). Leaking head gasket = oil/water; only indirectly related to "
            "stalling.", bevel=0.01)
box("Cylinder_head", S, (CX - 0.12, BLOCK_Y[0] + 0.005, DECK_Z), (CX + 0.12, BLOCK_Y[1] - 0.005, DECK_Z + 0.085),
    note="16V DOHC, aluminium; exhaust ports at the front, intake at the rear",
    faults="Blown head gasket (white smoke, coolant loss, overheating). A snapped timing belt bends the valves "
            "(the 2112 1.5 16V is an interference engine) - the engine dies immediately and will not restart.",
    bevel=0.01)
box("Cam_cover", S, (CX - 0.11, BLOCK_Y[0] + 0.01, DECK_Z + 0.085), (CX + 0.11, BLOCK_Y[1] - 0.01, HEAD_TOP),
    note="head cover over the two camshafts; spark plugs in the middle between the cams",
    faults="Leaking cover gasket: oil runs into the spark plug wells, plugs and lead ends sit in oil = spark "
            "jumping, jerking and stalling, worse in damp.", bevel=0.015)
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Spark_plug_well_{i}", S, (CX, y, HEAD_TOP + 0.004), 0.016, 0.012, "Z",
        note=f"spark plug hole for cylinder {i} (cylinder 1 at the timing end, on the right)",
        faults="Water or oil in a spark plug well: cylinder misfire, warning light on (misfire fault), typical "
                "after driving in rain or a car wash.", mat=mat_rubber)
box("Oil_sump", S, (CX - 0.10, BLOCK_Y[0] + 0.02, 0.25), (CX + 0.11, BLOCK_Y[1] - 0.04, CZ - 0.07),
    note="pressed steel sump; lowest point of the engine (below it the sump guard, not in this group)",
    faults="Dented or punctured by a kerb, oil leak at the drain plug. Low oil = oil pressure light, not "
            "check-engine.", bevel=0.008)
box("Cover_timing", S, (CX - 0.10, BLOCK_Y[0] - 0.05, CZ - 0.02), (CX + 0.12, BLOCK_Y[0], HEAD_TOP - 0.01),
    note="plastic timing belt cover on the right side of the engine (2 cam pulleys at the top)",
    faults="Under the cover: timing belt (replace ~60 000 km or by age), tensioner, water pump. A jumped tooth = "
            "wrong timing, stalling and a cam/crank sensor fault.", bevel=0.01)
cyl("Pulley_crankshaft", S, (CX, BLOCK_Y[0] - 0.065, CZ), 0.065, 0.03, "Y",
    note="poly-V alternator pulley + 60-2 toothed wheel for the crank sensor",
    faults="Delaminated damper rubber or a damaged tooth on the 60-2 wheel = faulty crank sensor signal, engine "
            "stalls or will not start (possible).")
cyl("Flywheel", S, (CX, BLOCK_Y[1] + 0.02, CZ), 0.135, 0.025, "Y",
    note="flywheel between block and clutch (hidden by the clutch housing)",
    faults="Worn starter ring gear (starter rattles). On this car the crank sensor reads from the pulley, not "
            "the flywheel.")
cyl("Alternator", S, (CX + 0.21, -0.27, CZ + 0.02), 0.065, 0.14, "Y", source=UNVERIFIED,
    note="alternator at the front bottom right, driven by a V-ribbed (poly-V) belt from the crank",
    faults="Worn brushes or regulator: charge warning light, weak battery. Low voltage can cause unstable idle "
            "and ECU errors; water on the regulator after rain is possible.")
box("Alternator_belt", S, (CX - 0.07, -0.345, CZ - 0.07), (CX + 0.27, -0.335, CZ + 0.09),
    note="poly-V belt crank -> alternator; outline as a thin plate",
    faults="Squeals in the wet (slips), a snapped belt = no charging.", mat=mat_hose)
cyl("Oil_filter", S, (CX - 0.15, -0.06, CZ + 0.05), 0.040, 0.085, "X", source=UNVERIFIED,
    note="on the rear side of the block (towards the bulkhead); possibly at the front, verify",
    faults="Leaking sealing ring after replacement; a clogged filter is bypassed through the relief valve.")
tube("Dipstick_oil", S, [(CX + 0.12, -0.10, CZ + 0.02), (CX + 0.13, -0.10, CZ + 0.25), (CX + 0.135, -0.08, HEAD_TOP + 0.02)],
     0.006, note="dipstick guide tube on the front side of the block (estimate)",
     faults="Check oil consumption at every refuelling.")
cyl("Dipstick_oil_grip", S, (CX + 0.135, -0.08, HEAD_TOP + 0.03), 0.015, 0.02, "Z",
    note="yellow dipstick handle", mat=mats["Ignition_Electrics"])
for nm, lo, hi, nt in (
        ("Mount_engine_right", (CX - 0.04, -0.47, DECK_Z - 0.02), (CX + 0.04, -0.38, DECK_Z + 0.04),
         "right upper mount on the body (at the timing end)"),
        ("Mount_engine_left", (CX - 0.04, 0.46, CZ + 0.02), (CX + 0.04, 0.55, CZ + 0.10),
         "left mount on the gearbox"),
        ("Mount_engine_rear", (CX - 0.26, 0.06, 0.27), (CX - 0.17, 0.14, 0.34),
         "rear mount (gearbox -> body / crossmember)")):
    box(nm, S, lo, hi, note=nt + "; three points, location estimated",
        faults="Torn or knocked-out bushing: knocks when pulling away and changing gear, vibration at idle. "
                "Engine movement can strain wiring and connectors (possible link with dropouts).", mat=mat_rubber)

# =============================================================================
# COOLING
# =============================================================================
S = "Cooling"
box("Radiator", S, (0.645, -0.27, 0.30), (0.675, 0.27, 0.64),
    note="aluminium radiator with plastic tanks; core approx. 540 x 340 mm estimate",
    faults="Cracked plastic tank, clogged fins; overheating. Without A/C there is only one radiator.")
cyl("Fan", S, (0.615, 0.0, 0.47), 0.15, 0.04, "X",
    note="electric fan behind the radiator, switched by the ECU according to temperature",
    faults="Does not switch on (relay, fuse, motor) = overheating in queues. The ECU switches it according to "
            "the temperature sensor.")
box("Fan_cover", S, (0.59, -0.18, 0.31), (0.635, 0.18, 0.63), note="fan shroud", mat=mats["Cooling"])
box("Expansion_tank", S, (-0.32, -0.58, 0.60), (-0.18, -0.44, 0.78), source=UNVERIFIED,
    note="at the rear right by the bulkhead / by the right strut (side estimated)",
    faults="Cracked tank or faulty cap (pressure valve) = coolant loss, air in the system, overheating.")
box("Temperature_housing_thermostat", S, (CX - 0.07, BLOCK_Y[1], DECK_Z - 0.05), (CX + 0.0, BLOCK_Y[1] + 0.06, DECK_Z + 0.03),
    note="thermostat on the left side of the engine (gearbox side)",
    faults="Stuck open: the engine does not warm up, the ECU meters a rich mixture for a cold engine. Stuck "
            "closed: overheating.")
cyl("Water_pump", S, (CX - 0.06, BLOCK_Y[0] - 0.02, CZ + 0.10), 0.045, 0.03, "Y",
    note="water pump under the timing cover, driven by the timing belt",
    faults="Leak or bearing play; a seized pump strips the timing belt = bent valves.")
tube("Hose_upper", S, [(CX - 0.02, BLOCK_Y[1] + 0.06, DECK_Z), (0.40, 0.20, 0.66), (0.60, 0.25, 0.64), (0.645, 0.22, 0.60)],
     0.017, note="outlet from the head/thermostat housing -> upper radiator tank", mat=mat_hose,
     faults="Cracked hose or loose clamp: coolant leak, steam from under the bonnet.")
tube("Hose_lower", S, [(0.645, 0.22, 0.33), (0.55, 0.20, 0.30), (0.33, 0.14, 0.33), (CX - 0.04, BLOCK_Y[1] + 0.05, DECK_Z - 0.06)],
     0.017, note="lower radiator tank -> thermostat", mat=mat_hose,
     faults="Cracked hose, coolant leak.")
tube("Pipe_to_pump", S, [(CX - 0.06, BLOCK_Y[1] + 0.03, DECK_Z - 0.06), (CX - 0.15, -0.10, CZ + 0.08),
                              (CX - 0.12, BLOCK_Y[0] - 0.01, CZ + 0.10)],
     0.010, note="connecting pipe thermostat -> pump behind the block (route estimated)")
tube("Hose_expansion", S, [(-0.25, -0.51, 0.60), (-0.05, -0.40, 0.65), (CX - 0.05, BLOCK_Y[1] + 0.04, DECK_Z + 0.02)],
     0.007, note="hose from the expansion tank to the thermostat (route estimated)", mat=mat_hose)

# =============================================================================
# FUEL AND INTAKE
# =============================================================================
S = "Fuel_Intake"
box("Air_filter_housing", S, (0.38, 0.36, 0.53), (0.575, 0.62, 0.67), source=UNVERIFIED,
    note="air filter housing at the front left above the gearbox (estimate)",
    faults="Clogged element = less power. Water sucked in from a puddle or a leak: possible stalling (possible).", bevel=0.01)
tube("Intake_inlet", S, [(0.50, 0.55, 0.53), (0.52, 0.56, 0.46), (0.60, 0.57, 0.44), (0.665, 0.57, 0.44)], 0.03,
     note="intake snorkel from the bottom of the filter housing forwards under the left headlamp (Headlamp_L Z "
          "0.56..0.68 in Body_L1); route estimated")
tube("Intake_piping", S, [(0.35, 0.45, 0.60), (0.22, 0.36, 0.71), (0.08, 0.24, 0.72), (0.02, 0.17, 0.71)],
     0.032, note="corrugated hose from the airflow sensor to the throttle body", mat=mat_hose,
     faults="Cracked corrugated hose behind the airflow sensor = unmetered air, lean mixture, fluctuating revs "
             "and stalling on lifting off, warning light (lean mixture).")
box("Throttle_body", S, (-0.03, 0.10, 0.65), (0.04, 0.16, 0.75),
    note="throttle body on the left side of the plenum (side estimated); throttle cable",
    faults="Clogged throttle plate and idle passage (carbon): idle fluctuates and drops, stalls when coasting up "
            "to a junction. Cleaning helps.")
box("Intake_resonator", S, (-0.20, -0.30, 0.64), (-0.03, 0.10, 0.76),
    note="16V: large horizontal plenum (receiver) behind the head, towards the bulkhead",
    faults="Leaking gasket or vacuum hose to the brake booster = unmetered air.", bevel=0.02)
for i, y in enumerate(CYL_Y, 1):
    tube(f"Intake_runner_{i}", S, [(-0.10, y, 0.64), (-0.08, y, 0.56), (0.02, y, 0.57), (CX - 0.12, y, DECK_Z + 0.04)],
         0.020, note=f"intake runner of cylinder {i}; under the plenum into the head (shape estimated)")
tube("Fuel_rail", S, [(CX - 0.16, -0.30, DECK_Z + 0.07), (CX - 0.16, 0.05, DECK_Z + 0.07)], 0.009,
     note="fuel rail above the intake ports; pressure regulator in the tank or on the rail (depends on the year)", smooth=False,
     faults="Leaking joints = petrol smell. Low pressure (pump, filter, regulator) = stalling under load.")
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Injector_{i}", S, (CX - 0.145, y, DECK_Z + 0.045), 0.010, 0.05, "Z",
        note=f"injector of cylinder {i}",
        faults="Clogged or dripping injector; corroded connector = cylinder misfire and warning light.")
# Saddle tank over the exhaust/handbrake channel (Body_L1: channel Y +-0.155 up to Z 0.38,
# raised rear floor underside Z 0.44, floor step X -1.74; Chassis_L1: arm pivots X -2.00).
TANK_X = (-1.97, -1.76)
TANK_Z = (0.21, 0.43)
CH_Y, CH_Z = 0.165, 0.39       # channel half-width and roof + 1 cm clearance
_bm = bmesh.new()
for lo, hi in (((TANK_X[0], CH_Y, TANK_Z[0]), (TANK_X[1], 0.50, TANK_Z[1])),
               ((TANK_X[0], -0.50, TANK_Z[0]), (TANK_X[1], -CH_Y, TANK_Z[1])),
               ((TANK_X[0], -CH_Y - 0.001, CH_Z), (TANK_X[1], CH_Y + 0.001, TANK_Z[1]))):
    geom = bmesh.ops.create_cube(_bm, size=1.0)["verts"]
    for v in geom:
        v.co = Vector([(l + h) / 2 + v.co[i] * (h - l) for i, (l, h) in enumerate(zip(lo, hi))])
tank = c.mesh_from_bmesh("Fuel_tank", _bm, cols[S], mats[S])
put(tank, S, ESTIMATE,
    note="saddle tank under the raised rear floor ahead of the rear crossmember, saddle over the channel for the "
         "exhaust and handbrake cables; this space gives ~33 l, the real tank holds about 43 l (figure for the "
         "2110 family, uncertain). Verify shape and floor layout against the drawings in L2.",
    faults="Rust and dirt at the bottom: clogged pump strainer.")
cyl("Fuel_pump", S, (-1.86, -0.33, 0.32), 0.035, 0.22, "Z",
    note="electric pump in the right half of the saddle tank, access through a hatch under the rear seat; "
         "switched by a relay from the ECU",
    faults="Weakening pump or clogged strainer: the engine stalls under load or when hot, then starts again. "
            "Corroded connector under the seat or faulty pump relay = sudden cut-out (possible link with damp). "
            "When the ignition is switched on, ~2 s of buzzing should be heard.")
cyl("Fuel_filter", S, (-1.55, -0.40, 0.17), 0.018, 0.12, "X",
    note="fine fuel filter under the floor on the fuel line (location estimated)",
    faults="Clogged filter = low fuel pressure, stalling at full throttle. Cheap to replace, often neglected.")
tube("Fuel_line", S, [(-1.86, -0.33, 0.434), (-1.86, -0.45, 0.434), (-1.80, -0.53, 0.40),
                            (-1.80, -0.53, 0.20), (-1.74, -0.50, 0.175), (-1.62, -0.40, 0.175), (-0.80, -0.40, 0.175),
                            (-0.37, -0.40, 0.175), (-0.33, -0.40, 0.30), (-0.25, -0.40, 0.45), (-0.05, -0.36, 0.62),
                            (CX - 0.16, -0.32, DECK_Z + 0.07)],
     0.005, smooth=False, note="from the pump flange, down behind the floor step, forwards under the floor on the "
                               "right, then a hose to the rail (route estimated)",
     faults="Rusted steel pipes under the floor, sweating hose; fuel leak.")
tube("Filler_neck", S, [(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446),
                         (-2.065, -0.696, 0.482), (-2.125, -0.73, 0.525), (-2.191, -0.752, 0.57),
                         (-2.263, -0.77, 0.611), (-2.341, -0.783, 0.648), (-2.425, -0.775, 0.68),
                         (-2.517, -0.76, 0.709), (-2.619, -0.75, 0.738),
                         (-2.78, -0.75, 0.775), (-2.845, -0.755, 0.79), (-2.86, -0.775, 0.79)], 0.022, smooth=False,
     note="filler neck from the right half of the tank above the right rear wheel; the last ~0.35 m 5 cm inside "
          "the outer panel (Y -0.75), at the flap briefly out to the cap (route estimated)", mat=mat_hose)
cyl("Cap_tank", S, (-2.86, -0.80, 0.79), 0.035, 0.02, "Y", note="fuel filler cap at the rear right")

# =============================================================================
# IGNITION AND ELECTRICS
# =============================================================================
S = "Ignition_Electrics"
box("Battery", S, (0.33, -0.575, 0.50), (0.57, -0.40, 0.69), source=UNVERIFIED,
    note="12 V ~55 Ah (242x175x190 mm); at the front right - L0 had it on the left, side not verified",
    faults="Oxidised terminals or loose ground: sudden dropouts, ECU reset, stalling. Also check the "
            "engine-to-body ground.")
box("Module_ignition", S, (CX - 0.20, -0.02, CZ + 0.06), (CX - 0.13, 0.12, CZ + 0.14), source=UNVERIFIED,
    note="2112 1.5 16V from 2002: ignition module with 4 HT leads (the later 21124 has coils on the plugs); "
         "location on the rear side of the block estimated",
    faults="Cracked module or moisture on its terminals: two cylinders misfire (1+4 or 2+3), jerking, warning "
            "light, worse in rain. Typical fault.")
for i, y in enumerate(CYL_Y, 1):
    tube(f"HT_lead_{i}", S, [(CX - 0.165, 0.05 if i > 2 else 0.0, CZ + 0.14), (CX - 0.18, y, HEAD_TOP + 0.03),
                              (CX - 0.04, y, HEAD_TOP + 0.06), (CX, y, HEAD_TOP + 0.01)],
         0.0045, mat=mat_wire, note=f"HT lead module -> spark plug {i}",
         faults="Punctured insulation or damp ends: in rain the spark jumps to ground, the engine misfires and "
                 "stalls, warning light on. A common cause of stalling in the rain.")
cyl("Sensor_crankshaft", S, (CX + 0.075, BLOCK_Y[0] - 0.065, CZ - 0.04), 0.011, 0.05, "Z", mat=mat_sensor,
    note="inductive sensor over the 60-2 wheel on the crank pulley, at the bottom right",
    faults="Without its signal the engine dies immediately and will not restart. Corroded connector, flooded "
            "with water or oil, or faulty winding (often when hot). Prime suspect for stalling in the rain.")
cyl("Sensor_camshaft", S, (CX - 0.07, BLOCK_Y[0] + 0.01, DECK_Z + 0.07), 0.011, 0.04, "Y", mat=mat_sensor,
    note="phase sensor on the right side of the head by the intake cams (location estimated)",
    faults="Failure = phase fault, the ECU switches to group injection; the engine usually runs, warning light "
            "on.")
cyl("Lambda_probe", S, (0.47, -0.10, 0.36), 0.011, 0.07, "X", mat=mat_sensor,
    note="upstream (control) lambda sensor in the front pipe before the catalytic converter",
    faults="Poisoned or old sensor: higher consumption, warning light. Broken or damp heater wire = heater "
            "fault. On its own the engine usually does not stall.")
cyl("Lambda_probe_after_catalyst", S, (-0.72, 0.03, 0.31), 0.011, 0.06, "Z", mat=mat_sensor, source=UNVERIFIED,
    note="second (diagnostic) sensor after the catalytic converter - Euro 3 versions only; may not be on this car",
    faults="Catalytic converter efficiency fault; the engine runs normally.")
cyl("Sensor_temperature_coolant_fluid", S, (CX - 0.035, BLOCK_Y[1] + 0.065, DECK_Z + 0.01), 0.009, 0.03, "Y",
    mat=mat_sensor, note="temperature sensor in the thermostat housing (location estimated)",
    faults="False value (e.g. -40 °C): the ECU enriches the mixture, the engine floods and stalls, warning "
            "light. Corroded connector.")
cyl("Sensor_position_throttle_body", S, (0.005, 0.165, 0.70), 0.020, 0.012, "Y", mat=mat_sensor,
    note="potentiometer on the throttle spindle",
    faults="Worn potentiometer track: jerking, stalling on lifting off, warning light.")
box("Regulator_idle", S, (-0.03, 0.06, 0.75), (0.03, 0.10, 0.78), mat=mat_sensor,
    note="idle stepper motor on the throttle body",
    faults="Clogged or faulty idle valve: idle drops and fluctuates, the engine stalls when stopping or pressing "
            "the clutch. Strong candidate for stalling on the move when coasting up.")
cyl("Sensor_flow_air", S, (0.37, 0.47, 0.60), 0.037, 0.09, "X", mat=mat_sensor,
    note="mass air flow sensor (MAF, DMRV) right after the filter",
    faults="Dirty or ageing MAF: inaccurate mixture, surging, stalling on lifting off, warning light. A damp "
            "connector can give dropouts (possible).")
box("Sensor_knock", S, (CX - 0.125, -0.13, CZ + 0.07), (CX - 0.115, -0.10, CZ + 0.10), mat=mat_sensor,
    note="piezo knock sensor on the rear side of the block between cylinders 2 and 3",
    faults="Loose or faulty: warning light, the ECU retards the ignition, less power. The engine does not stall "
            "because of it.")
cyl("Sensor_speed", S, (0.08, 0.32, 0.53), 0.015, 0.05, "Z", mat=mat_sensor,
    note="vehicle speed sensor on the gearbox (speedometer drive and signal for the ECU)",
    faults="Faulty sensor: speedometer does not work, the ECU does not know the car is moving and may control "
            "idle worse when coasting up (possible link with stalling), warning light.")
box("Control_unit_ECU", S, (-1.00, -0.33, 0.36), (-0.82, -0.19, 0.42), source=UNVERIFIED,
    note="ECU under the centre console in the cabin (location estimated, verify)",
    faults="Damp in the cabin (water ingress) into the ECU connector, dry joints. If there is no communication, "
            "try diagnostics directly at the ECU connector.")
box("Immobiliser_APS", S, (-0.80, 0.25, 0.66), (-0.72, 0.33, 0.70), source=UNVERIFIED,
    note="immobiliser (APS) control unit under the dashboard by the steering column",
    faults="The K-Line from the diagnostic socket runs through the immobiliser connector. When the unit is "
            "disconnected or faulty, the K-Line is broken and OBD diagnostics do not communicate.")
box("Connector_immobiliser", S, (-0.78, 0.18, 0.63), (-0.74, 0.22, 0.66), mat=mat_sensor, source=UNVERIFIED,
    note="immobiliser connector; the K-Line passes through it",
    faults="Broken K-Line = OBD does not communicate. A disconnected connector can short or corrode.")
tube("Wire_K_Line", S, [(-0.855, 0.17, 0.715), (-0.86, 0.19, 0.68), (-0.80, 0.20, 0.645),
                          (-0.76, 0.20, 0.645), (-0.84, -0.05, 0.55), (-0.91, -0.23, 0.42)],
     0.004, mat=mat_sensor, note="K-Line: OBD socket (OBD_socket in Interior, Body_L1) -> immobiliser connector "
                                 "-> ECU (route schematic)",
     faults="Break: most often in the immobiliser connector.")
box("Fuse_housing", S, (-0.82, 0.55, 0.55), (-0.70, 0.70, 0.72), source=UNVERIFIED,
    note="fuse and relay block under the dashboard on the left (estimate)",
    faults="Oxidised fuse or relay contacts (main relay, pump relay, fan relay): the engine cuts out suddenly; "
            "damp in the cabin.")
tube("Main_harness", S, [(-0.76, 0.66, 0.66), (-0.62, 0.68, 0.76), (-0.50, 0.66, 0.74), (-0.38, 0.62, 0.58),
                          (-0.25, 0.20, 0.58), (-0.28, -0.25, 0.62), (-0.10, -0.40, 0.58), (0.10, -0.42, 0.66),
                          (0.35, -0.45, 0.70)],
     0.012, note="main harness: fuses -> bulkhead grommet -> rear of the engine bay -> battery/front",
     faults="Bulkhead grommet and connectors on the engine side: damp and corrosion, dropouts.")
tube("Harness_control_unit", S, [(-0.92, -0.26, 0.42), (-0.70, -0.22, 0.55), (-0.48, -0.15, 0.68),
                                   (-0.25, -0.05, 0.62), (-0.02, -0.10, 0.60), (CX - 0.16, -0.10, DECK_Z + 0.10),
                                   (CX - 0.16, -0.36, CZ + 0.10), (CX + 0.07, -0.39, CZ - 0.04)],
     0.009, note="ECU harness through the bulkhead to the injectors, sensors and crank sensor (route estimated)",
     faults="Harness chafed on the engine, corroded sensor connectors; water in connectors after rain = stalling "
             "and warning light.")
cyl("Starter", S, (CX - 0.12, 0.30, CZ + 0.02), 0.045, 0.16, "Y", source=UNVERIFIED,
    note="starter on the clutch housing from behind (estimate)",
    faults="Worn brushes or bendix; bad ground.")

# =============================================================================
# CLUTCH AND GEARBOX
# =============================================================================
S = "Clutch_Gearbox"
cyl("Housing_clutch", S, (CX - 0.02, BLOCK_Y[1] + 0.065, CZ), 0.16, 0.09, "Y",
    note="clutch bell housing between engine and gearbox; inside a 200 mm friction plate and pressure plate",
    faults="Worn friction plate: clutch bites right at the top, slips uphill (revs rise, the car does not). Then "
            "replace the friction plate, pressure plate and release bearing.")
box("Housing_gearbox", S, (-0.02, 0.18, 0.28), (0.30, 0.44, 0.53),
    note="5-speed 2112 gearbox, on the left side (+Y)",
    faults="Oil leak at the driveshaft seals, noisy bearings, jumping out of gear.", bevel=0.02)
cyl("Differential", S, (0.03, 0.27, 0.31), 0.09, 0.13, "Y", note="differential in the lower rear part of the "
                                                                "casing")
box("Release_fork_clutch", S, (0.10, 0.26, 0.53), (0.14, 0.29, 0.60),
    note="clutch release fork lever on top of the casing; pulled by a cable",
    faults="Worn bush of the fork shaft; play.")
tube("Cable_clutch", S, [(0.12, 0.275, 0.60), (0.06, 0.32, 0.65), (-0.12, 0.56, 0.66), (-0.40, 0.585, 0.68),
                         (-0.55, 0.58, 0.69), (-0.61, 0.58, 0.69)],
     0.005, note="clutch cable from the fork outside the brake booster, through the bulkhead to the upper arm of "
                 "the clutch pedal (Pedal_clutch in Interior, Body_L1, Y=0.58); the 2112 has a mechanical "
                 "self-adjusting cable",
     faults="Stretched or sticking cable and non-working self-adjustment: biting point changes. A clutch biting "
             "at the top points rather to a worn friction plate; check the cable too.")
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
                 "in Interior, X=-0.87)",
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
tube("Front_pipe_Y_pipe", S, [(0.415, -0.12, 0.42), (0.45, -0.11, 0.30), (0.40, -0.05, 0.20),
                                  (0.15, 0.02, 0.19), (-0.20, 0.03, 0.25)], 0.026,
     note="front pipe (downpipe) down in front of the engine and rearwards under the engine; boss for the lambda "
          "sensor",
     faults="Burnt through at the flange or flexible joint; a leak ahead of the lambda distorts its signal.")
box("Lambda_bung", S, (0.44, -0.12, 0.34), (0.47, -0.09, 0.38), note="lambda sensor boss")
cyl("Flange_catalyst_front", S, (-0.22, 0.03, 0.25), 0.05, 0.012, "X", note="flange ahead of the catalytic converter")
cyl("Catalyst", S, (-0.45, 0.03, 0.25), 0.065, 0.40, "X",
    note="catalytic converter under the floor behind the engine (Euro 3)",
    faults="Clogged or broken-up ceramic monolith: engine chokes, has no power, may stall. Prolonged misfiring "
            "(unburnt fuel) damages it.")
cyl("Flange_catalyst_rear", S, (-0.66, 0.03, 0.25), 0.05, 0.012, "X", note="flange behind the catalytic converter")
tube("Middle_pipe_front", S, [(-0.67, 0.03, 0.25), (-1.20, 0.05, 0.25)], 0.022, smooth=False,
     note="pipe to the resonator")
cyl("Resonator", S, (-1.42, 0.05, 0.25), 0.06, 0.42, "X",
    note="middle section (resonator)",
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
        note="rubber hanger ring (position estimated)",
        faults="Torn or perished rubber: exhaust knocks, stresses the welds (mainly the resonator weld).")

# --- save, overview and engine-bay renders --------------------------------------
c.save(os.path.join(ROOT, "parts", "Powertrain_L1.blend"))
c.preview(os.path.join(ROOT, "renders", "Powertrain_L1.png"))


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
VIEWS = {"engine_bay": (0.9, -1.0, 1.1), "from_behind_top": (-1.0, 0.6, 1.2), "side": (0.0, -1.0, 0.0)}
for nm, v in VIEWS.items():
    if nm in sys.argv:
        render_view(os.path.join(ROOT, "renders", f"Powertrain_L1_{nm}.png"), bay, 2.0, v)
render_view(os.path.join(ROOT, "renders", "Powertrain_L1_engine_bay.png"), bay, 2.0, VIEWS["engine_bay"])

counts = {n: len(cols[n].objects) for n in GROUP}
print("POWERTRAIN L1 OK", counts, "total", sum(counts.values()))

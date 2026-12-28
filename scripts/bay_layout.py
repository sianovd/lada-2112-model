"""Agreed positions in the engine bay, shared by Powertrain_L3.py and Bay_L3.py.

Read off the photos of the real car (view from the front down into the bay): scale from the strut
towers (Y +-0.549 in the model) and the cam cover (about 0.40 m). Accuracy roughly +-3 cm.
Values are (x, y, z) in metres; boxes are (lo, hi) corners. The car is a VAZ-21122: engine
VAZ-2111, 1.5 l, 8 valves, multipoint injection, Bosch MP7.0 (Euro 3). NOT the 16V 2112 engine.
"""
CRANK = (0.200, 0.0, 0.380)              # crankshaft axis along Y (kept from L2: gearbox and driveshafts fit it)
ENGINE_Y = (-0.390, 0.080)               # timing cover outer face (car's right) .. flywheel end of the block
BLOCK_TOP_Z = 0.575                      # head gasket (deck height 194.8 mm)
CAM_COVER = ((0.130, -0.310, 0.690), (0.275, 0.090, 0.755))      # pressed steel cover, oil cap at its left end
OIL_CAP = (0.215, 0.040, 0.765)
PLENUM = ((-0.060, -0.290, 0.720), (0.060, 0.010, 0.830))        # cast receiver behind the cam cover, axis along Y
THROTTLE_INLET = ((0.000, 0.095, 0.790), (0.0, 1.0, 0.0), 0.030) # centre, direction out of the body, radius:
#                                          the ribbed bellows (Bay) starts here, curves left and forward to the MAF
MAF_OUTLET = ((0.060, 0.215, 0.760), (-1.0, 0.0, 0.0), 0.035)    # bellows ends here; MAF sits on the airbox
AIRBOX = ((0.140, 0.120, 0.600), (0.440, 0.370, 0.790))          # black cover with ribs, stands on the front panel lugs
BATTERY = ((0.110, 0.395, 0.560), (0.355, 0.570, 0.750))         # turned about 12 deg in plan, terminals on the outer side
WASHER_TANK = ((0.080, 0.585, 0.480), (0.480, 0.720, 0.850))     # white, between the left wing and the battery
EXPANSION_TANK = ((-0.330, 0.430, 0.740), (-0.170, 0.640, 0.880))  # amber, behind the LEFT strut tower
CANISTER = ((0.330, -0.520, 0.560), 0.075, 0.230)                # base centre, radius, height; axis Z; car's right front
FRONT_PANEL = ((0.480, -0.700, 0.720), (0.620, 0.700, 0.810))    # painted panel over the radiator (bonnet lands on it)
BULKHEAD_X = -0.400                                              # front face of the felt insulation (bulkhead slopes behind it)
RIGHT_MOUNT = (0.270, -0.430, 0.540)     # round rubber engine mount on the right side member, next to the canister
ALTERNATOR = (0.340, -0.300, 0.420)      # front right of the block, below the mount bracket
IGNITION_MODULE = (0.360, 0.030, 0.500)  # front left of the block, HT leads loop down to it
SPARK_PLUG_Y = (-0.254, -0.165, -0.075, 0.014)                   # cylinders 1..4, plugs on the FRONT face of the head
SPARK_PLUG_X, SPARK_PLUG_Z = 0.320, 0.630
ROUGH_ROAD_SENSOR = (-0.020, 0.420, 0.760)                       # Bosch 0 273 101 021, on the inner side of the left tower
MASTER_CYLINDER_FRONT = (-0.105, 0.420, 0.720)                   # end of the brake master cylinder (Chassis_L2)
RADIATOR = ((0.641, -0.280, 0.300), (0.675, 0.280, 0.640))       # from L2
# Hose hand-over points (centre, outer radius): the engine side builds its hose up to here, or the bay side does
# where noted; both ends must meet at the point.
RAD_TOP_HOSE = ((0.560, 0.230, 0.600), 0.018)    # Powertrain builds the whole upper hose up to the radiator
RAD_BOTTOM_HOSE = ((0.560, 0.230, 0.340), 0.018) # Powertrain builds it
EXPANSION_HOSE = ((-0.150, 0.330, 0.700), 0.011) # Powertrain: engine -> point; Bay: point -> tank
PURGE_HOSE = ((0.020, -0.360, 0.780), 0.007)     # Bay: canister -> point; Powertrain: point -> throttle body
THROTTLE_CABLE = ((0.420, -0.060, 0.780), 0.006) # Powertrain: throttle lever -> bracket on plenum -> forward over the
#                                                  cam cover to this point; Bay: on to the front panel and away, as in photo 1

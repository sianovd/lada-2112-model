# Engine bay (parts bolted to the body)

- Part file: `parts/Bay_L3.blend`, script `scripts/Bay_L3.py`, level L3. Status as of 2026-12-28.
- Based on: photos of the real car; radiator core size from catalogue data (as in L2); `scripts/bay_layout.py` for the
  joints with the engine where no measurement contradicts it.
- Contains: inner wings, strut towers, front panel with lock and lamp brackets, felt bulkhead partition with its fixings,
  scuttle with rubber edge, bonnet seal, wiper linkage; airbox, MAF, bellows, inlet, canister; battery, cables, looms, rough
  road sensor; washer and expansion tanks, radiator, fan; booster, master cylinder, reservoir, brake pipes, booster hose;
  cables and heater hoses.
- Checks: `blender -b --python scripts/Bay_L3.py -- check` prints intersections and the clearance under the bonnet.

## How positions were measured

`scripts/photo_cameras.py` holds the cameras of six photos of the bay. Points seen in two photos are triangulated. Run it with
Blender to get photo | model pairs in `private/comparison/` (needs the private photos, never commit them). Visible parts agree
within about 1-2 cm. The camera of 181945 (behind the plenum) is weaker, 2-4 cm.

Measured, and therefore different from `bay_layout.py` or `Chassis_L3`: airbox and bellows, battery, both tanks, canister, front
panel edges, booster, master cylinder and reservoir (about 15 cm nearer the centre than the pedal of L2 suggested), and the
brake pipes near them. The Bay versions replace those parts in the assembly (`replaces`).

## Estimated, not visible in the photos

Radiator mounting and fan, battery tray, wiper linkage, air inlet duct, bonnet release cable, lower ends of all
looms and hoses, brake pipes below the level of the gearbox, the inner wing below the battery and canister. What the thin white
pipe at the right front is has not been confirmed; follow it on the car. The same goes for the thick grey loom tube across the
gearbox (`Hose_loom_gearbox`).

## Fit with the other groups

- Wheels (rotated `Axis_steer_FL/FR`): inner wings are clear at 15, 30 and 36 degrees of lock both ways. The end of
  `Brake_piping_FL/FR` (at `HOSE_T` of `Chassis_L3`, Y 0.565) is clear at 30 and touched at 36.
- Bonnet closed (`Body_L3`): at least 8 mm under the wings, 4 mm under the lamp brackets; only the lock striker meets the front panel.
- `Battery_cable_minus` still meets the end of `Bonnet_stay_rod` by 3 mm at its earth stud (stud measured in the photo);
  `Air_filter_housing` grazes the rod by under 1 mm at (0.562, 0.300, 0.805).
- `Inner_wing_front_*` and `Brace_scuttle` cut into `Frame_side_*` at X -0.40 to -0.43.
- `Insulation_bulkhead` has a grommet for `Cable_clutch` at (-0.434, 0.474, 0.668).
- `Headlamp_*` and `Leveller_*` of `Body_L3` no longer meet any part of this file.
- `Upper_mount_FL/FR` of `Chassis_L3` has its studs at 60/180/300 degrees; the photos show them at X -0.064, 0.054, -0.024
  (Y 0.510, 0.512, 0.623), as modelled on the towers here.
- `Pushrod_brake_pedal` meets the pin of `Pedal_brake` at (-0.548, 0.265, 0.730).

## Missing or known to be wrong

- Spot welds, sealant runs, scratches and the box sections of the wheel arches; the horn.
- The gutter between wing and rail is simpler than in photo 181932 and has no big wing bolt at the front corner.
- Dirt is procedural, so stains are of the right kind but not in the exact places. Stickers carry generic text only.

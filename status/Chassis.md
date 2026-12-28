# Chassis (front axle, rear axle, brakes, steering, wheels) – level L3

Script `scripts/Chassis_L3.py` → `parts/Chassis_L3.blend` (173 parts and 6 empties, 2.8 MB). It loads `Chassis_L2.blend`, rebuilds the
parts with real materials, bolts, bushes, boots and fittings, and keeps the names, positions and catalogue dimensions
except where stated below. Run with `-- check` to list intersecting parts, `-- render` to make the previews. Second pass 2026-12-28.

Previews `renders/Chassis_L3*.png`: whole chassis, `_underside`, `_wheel`, `_front_corner`, `_front_corner_inside`,
`_front_below`, `_rear_corner`, `_rear_below`, `_handbrake` (left rear brake without drum and wheel),
`_front_brake`, `_regulator`, `_equaliser`.

Every part has `note`, `source` and, where something wears, `faults` (how it shows and **how to check it**).
**Nothing on the chassis has been measured on the car.** Only the wheels are taken from photos; shapes of the other parts are
estimates from the common 2108–2112 design, overall dimensions come from catalogues. Torques, thread sizes and wear
limits given in the texts without a link are general knowledge of the family: verify them in the manual before use.

| System | parts | reference dimensions OK |
| --- | --- | --- |
| Wheels | 16 (4 empties) | 11/11 |
| Front axle | 46 (2 empties) | 4/4 |
| Rear axle | 32 | 2/2 |
| Brakes | 70 | 23/23 |
| Steering | 15 | 2/2 |

`scripts/measure.py` against `reference/Chassis.csv`: 42/42. The row for the anti-roll bar was removed: the bar is no longer flat, so its box says nothing about the 18 mm bar. This only says that the model follows the catalogue numbers.

## Corrected in L3: the car has 13-inch wheels

- The sidewall of the front right tyre in the photo reads **175/70 R13**. L0–L2 assumed 175/65 R14.
- Tyre outer diameter is therefore 575, not 583 mm. The wheel centres stay where all other groups expect them, 4 mm
  higher than the free radius. The shape key `Standing` (on, value 1) stretches the bottom of the tyre to Z 0 with a flat patch
  about 65 mm long and a slight bulge; value 0 gives the round tyre, which is needed when a wheel spins.
- **Front disc: solid 239 × 12**, height 42.5, min. 10.8 ([ABS 15860](https://www.winparts.co.uk/brake-system/brake-discs/c632/brake-disc-15860-abs/p102757.html)),
  instead of the vented 260 × 20 for 14-inch brakes. This is **inferred**: 13-inch wheels, and the 21122 version had
  non-ventilated discs ([Wikipedia](https://ru.wikipedia.org/wiki/ВАЗ-2112)). Measure diameter and thickness before ordering
  discs. The inference is weak: the manual says that only *some early* 8-valve 1.5 cars had solid discs
  ([2110 brakes](https://www.vazbook.ru/en/10/2110/chassis/brake/tormoznaya-sistema-ustroystvo-i-opisanie)), and 13-inch wheels also fit the vented 2110 disc, 20 mm thick,
  min. 17.8 ([types](https://www.vazbook.ru/en/10/2110/main/tech/harakteristiki-tormoznoy-sistemy)). `FRONT_DISC` at the top of the script switches to the 260 × 20 disc.
- Pads 104 × 62 × 17 (OE 2108-3501080) are the same for both.

## What is new

- **Wheels**: five-spoke alloy as in the photos (spoke shape with crease, wide lip, four deep bolt pockets, one bolt in line
  with a spoke, 61 mm cap, valve opposite), tyre with tread; separate wheel bolts. All four wheels share the same meshes.
  Rim width, offset and depth estimated; tread pattern generic.
- **Front corner**: strut with clamp bracket, eccentric camber bolt, spring, bump stop, dust boot, top mount with bearing;
  knuckle, hub bearing, hub nut, splash shield, disc, floating caliper with piston, carrier, guide pins, hose; ball joint,
  I-section arm, bushes, tension strut with caster shims, anti-roll bar links.
- **Steering**: rack with bellows, clamps, preload plunger, rod plate; tie rods, adjusting sleeves, rod ends with boots and split
  pins; flexible coupling, universal joint.
- **Rear**: V-section beam, arms, damper units, rust-red finned drums, bearing, stub axle nut, grease cap, backing plate,
  regulator with bracket and spring lever, hoses separate from pipes, cable clips.
- **Bulkhead**: booster, bracket, push rod up to the brake pedal. `Bay_L3.blend` overrides booster, bracket, master cylinder, reservoir
  and the four pipes from it.

## Moved against L2 (so that parts do not run through each other)

| Part | Change |
| --- | --- |
| Caliper | now **ahead** of the axle, 7° above horizontal (see below) |
| Lower arm, anti-roll bar, tension strut | rebuilt from the manual pictures (see below) |
| Outer rod end | ball 22 mm higher, 8 mm further in: the joint sits on top of the steering arm |
| Handbrake lever in the drum | curved round the drum hub, which the straight L2 lever cut through; cable enters further back |
| Handbrake pull rod | starts under the lever pivot of `Interior_L3` (x −1.50, z 0.44) |

Remaining intersections are joints (bolted, pressed, threaded) and pieces that pass through sheet metal: pull rod through
tunnel, push rod through bulkhead, damper rods and top mounts through their towers (`Body_L2` lacks those holes).
The upper steering joint exists only here; `Steering_column` of `Interior_L3` ends in its upper yoke, so the shaft runs without a gap
from the steering wheel to the rack.

## Second pass: shapes corrected from the repair manual

Compared with the pictures and texts of vazbook.ru (family 2110; pictures not copied). Shape and order of parts follow them,
**positions in millimetres are still estimated**.

| Part | Before | Now | Source |
| --- | --- | --- | --- |
| Front caliper | behind the axle, one lump | ahead of the axle (also visible through the front right wheel of the car); yoke with one long window, separate aluminium cylinder `Cylinder_caliper_*` with guide pin bolts, locking plates and bleed nipple | [front brake](https://www.vazbook.ru/en/10/2110/chassis/brake/peredniy-tormoznoy-mehanizm-ustroystvo-i-opisanie) |
| Lower arm, tension strut | short arm, straight strut | arm about 270 mm in a two-legged carrier, cranked strut | [front suspension](https://www.vazbook.ru/en/10/2110/chassis/suspension/perednyaya-podveska-avtomobilya-ustroystvo-i-opisanie) |
| Anti-roll bar | flat, ahead | behind the axle, dips under the exhaust, links to the arms | same |
| Rear hub | one piece with the drum | `Hub_rear_*` with pressed-in bearing; the drum comes off separately | [rear bearing](https://www.vazbook.ru/en/10/2110/chassis/suspension/podshipnik-stupicy-zadnego-kolesa-zamena) |
| Pressure regulator | box | round body on `Bracket_regulator`, lever plate, elastic rod, shackle on the left arm, gap 2.1 mm | regulator pages below |
| Handbrake under the floor | plate, parallel cables | U-shaped equaliser, sheath bracket, **crossed** cables, return spring at the drum end | handbrake pages below |

## How things move

Every movable part carries the property `opening` (axis, sign, range). At rest all these angles are 0.

| Turn | Property | Range |
| --- | --- | --- |
| Wheel with everything that spins | `Axis_wheel_FL/FR/RL/RR` `rotation_euler.y`, + = forward | endless; set the shape key `Standing` to 0 |
| Front corner on the strut axis (wheel, hub, brake, hose, knuckle) | `Axis_steer_FL/FR` `rotation_euler.z`, + = left, both sides | about ±36° real (estimated) |
| Shoe lever in the drum | `Lever_handbrake_RL/RR` `rotation_euler.y` | 0..−8° |

The tyre is clear of body, wings and this file's brake pipes up to 30° (`HOSE_T` now Y 0.565); at 30° it meets the tension strut, at 33° the inner
wing. The hose turns with the wheel as a rigid piece and touches the side member between 20° and 30°; the real one flexes. Tie rod,
driveshaft and body-side pipes do not follow.
The wheel empties of the front are children of the steering empties, and children sit in other collections than their parents:
load all collections of this file in **one** `libraries.load` call, otherwise Blender duplicates the parents.

## Third round (2026-12-28)

Upper steering joint at Y 0.325 under the moved column; the bulkhead opening has to be centred on (Y 0.325, Z 0.636). Studs of `Upper_mount_*` at the
places measured in the engine bay photos: (X, |Y|) = (-0.064, 0.510), (0.054, 0.512), (-0.024, 0.623). Booster, master cylinder, reservoir,
push rod and front pipes stand where `Bay_L3` measured them (axis Y 0.265); `Bay_L3` still overrides them in the assembly.

## Explanatory pictures

`scripts/Chassis_explain.py` -> `renders/Chassis_L3_explain_handbrake.png`, `_clutch_cable.png`, `_front_brake.png`,
`_rear_regulator.png`: what it is made of, what to check, what the fault looks like. Bright colours only tell the parts apart.
Options `--lang --out --cache --jpeg --label-size --no-table` make a translated set elsewhere (see the docstring).
Values checked against the manual pages on 2026-12-28.

- **Handbrake**: 2-4 clicks when adjusted, up to 8 in use, adjust from 6 ([2112](https://www.vazbook.ru/en/10/2112/chassis/brake/stoyanochnyy-tormoz-regulirovka),
  [table](https://www.vazbook.ru/en/10/2110/main/tech/osnovnye-regulirovochnye-i-kontrolnye-parametry)); nut tightened 2-3 turns at a time, 13 mm nuts, cables always in pairs and crossed
  ([adjusting](https://www.vazbook.ru/en/10/2110/chassis/brake/proverka-i-regulirovka-ruchnogo-tormoza)).
- **Clutch cable**: two 13 mm nuts at the fork, two 17 mm nuts at the gearbox bracket, eye with bush and spring clip on the pedal;
  pedal travel **120-130 mm** when adjusted ([2112](https://www.vazbook.ru/en/10/2112/transmission/clutch/privod-vyklyucheniya-scepleniya-regulirovka)), 120-155 in use (table above).
  The 125-135 mm used before belongs to the 2115. Slackening the nut lengthens the cable and lowers the pedal: read from the drawing, the text does not say it.
- **Front brake**: guide pin bolts 13 mm, bracket bolts 17 mm, pads changed by the lower guide pin bolt (page above).
  Front lining: replace below 2 mm ([2112](https://www.vazbook.ru/en/10/2112/chassis/brake/perednie-tormoznye-kolodki-proverka-iznosa)), absolute limit 1.5 mm (table above); rear 1.5 mm.
  Disc min. 17.8 mm vented ([2112](https://www.vazbook.ru/en/10/2112/chassis/brake/tormoznoy-disk-snyatie-i-ustanovka)); 10.8 mm solid and 0.15 mm run-out come from the
  [2114 table](https://www.vazbook.ru/en/15/2114/chassis/brake/tehnicheskie-harakteristiki-tormoznoy-sistemy). Bleeding order rear right, front left, rear left, front right;
  with the rear wheels hanging the regulator shuts and has to be held open ([2112](https://www.vazbook.ru/en/10/2112/chassis/brake/gidravlicheskiy-privod-tormozov-prokachka)).
  Wheel bolts 65.2-92.6 Nm ([2112](https://www.vazbook.ru/en/10/2112/chassis/wheel/koleso-zamena)), guide pin bolt 31-38 Nm
  ([torques](https://www.vazbook.ru/en/10/2110/main/service/momenty-zatyazhki-rezbovyh-soedineniy)).
- **Regulator**: gap 2.0-2.1 mm **between plate and lever** (the model has them as one piece, so its gap sits at the piston), unloaded car, rear pressed down first; rear locks first -> larger gap, rear brakes too weak -> smaller;
  inspection hole must be dry; readjust after new springs or raising
  ([adjusting](https://www.vazbook.ru/en/10/2112/chassis/brake/regulyator-davleniya-zhidkosti-v-zadnih-tormoznyh-mehanizmah)).
- The tables "usual cause / how to check" combine these pages with general workshop knowledge, not findings on this car.

## Established from sources (kept from L2)

- Rear brake pressure regulator is on the **left** under the floor, worked by a spring lever from the left trailing arm
  ([autosecret](https://autosecret.net/tuning/vaz-servis/193-automobil-vaz/vaz-2110-2111-2112/23-2110-2111-2112),
  [carmanuals](https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema)); position estimated.
- There is no front subframe but a **crossmember** carrying the tension struts
  ([vazbook](https://www.vazbook.ru/en/10/2110/chassis/suspension/poperechina-peredney-podveski-snyatie-ustanovka-zamena)); shape estimated.
- Handbrake: lever → rod → equaliser → two cables → lever on the rear shoe → spreader. It should hold at **2–4 clicks**; the
  self-adjuster is inside the wheel cylinder pistons ([vazbook](https://www.vazbook.ru/en/10/2110/chassis/brake/tormoznaya-sistema-ustroystvo-i-opisanie)).
  Usual failures, most common first: cable rusted in its sheath, seized lever pin, seized adjuster pistons, rusted
  equaliser thread, broken return springs.
- Diagonal brake circuits; rack without power assistance, 4 turns lock to lock; flexible coupling below, universal joint above.
- 8-valve cars have softer 2108 front springs; the modelled ones have the size of the 2112 (16V) spring (zr.ru).

## Raised rear

The model stands at standard height. The 2110–2112 is raised with spacers under the lower damper eye (+40/+55 mm) or longer
springs. That changes the regulator setting, headlamp aim and front caster
([Za rulem 2000/04](https://www.zr.ru/archive/zr/2000/04/dovodim-do-uma)).

## To check on the car

1. Front disc diameter and thickness, solid or vented.
2. Offset and width stamped on the back of the alloy wheel (ET, J); size on the other three tyres.
3. Photo from below: crossmember, regulator, arm brackets, routing of pipes, cables and exhaust.
4. Photo behind the front wheel: caliper position, hose bracket, splash shield.
5. What the rear is raised with, if it is.

Without a source: strut length, booster diameter, 2110 cable lengths, rack and rod end length, shapes of all pressings and castings.

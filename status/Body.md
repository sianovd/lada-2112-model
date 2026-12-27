# Body, glass, lighting, interior – status by parts

Script `scripts/Body_L2.py` → `parts/Body_L2.blend`, previews
`renders/Body_L2*.png` (3/4 from the front, side, front, rear, 3/4 from the rear, from above, from below,
interior without the body, driver's view, pedal detail). The previous level `scripts/Body_L1.py` remains for
comparison. Status as of 2026-12-12.

**Based on:** the factory drawing of the main dimensions of the 2112 (side with dimensions 830 / 2492 / 848 / 4170 /
1435, front and rear with dimensions 1410 / 1676 / 1380 / 1875), reprinted on vazbook.ru:
[bok](https://www.vazbook.ru/img/vaz_2110/1942.webp),
[front and rear](https://www.vazbook.ru/img/vaz_2110/1943.webp). Part positions are measured off the
image at a scale of 6.034 mm/px (wheelbase 2492 mm = 413 px, front axle centre line px 134.5, ground
px 243); the vertical and horizontal scales agree (the tyre comes out at 579 mm, height 1435). The image is
small, so the measured values hold to about ±20 mm. Also the steering wheel diameter 380 mm
([Za rulem 2000/09](https://www.zr.ru/archive/zr/2000/09/profilaktika)) and the windscreen size
1428 × 862 mm (BOR catalogue 4029070, autopiter.ru listing). Each reference value and its
calculation is in `reference/Body.csv`; measurements in `measurements/Body_L1/` (before) and
`measurements/Body_L2/` (after).

**Take care when reading 'OK':** most references are measured off a single image and the model is built
from them, so agreement shows that the model fits the drawing, not that the drawing is accurate.
Only the drawing dimensions, the steering wheel diameter and the glass size are independent.

The car is modelled level in factory condition; the raised rear is not reflected
in the body attitude (the figure for how much is missing).

## Measurement summary (L1 → L2)

| System | parts | with reference | L2 parts | dimensions OK | mean \|difference\| % |
| --- | --- | --- | --- | --- | --- |
| Body | 30 → 34 | 17 (+ whole collection) | 19 | 20/49 → 49/49 | 6.7 → 0.2 |
| Glass | 8 | 8 | 8 | 9/27 → 27/27 | 4.4 → 0.3 |
| Lighting | 12 | 8 | 8 | 4/26 → 26/26 | 25.0 → 0.7 |
| Interior | 22 → 23 | 4 | 4 | 2/10 (3 were missing) → 10/10 | 7.6 → 0.7 |

Difference = model − reference in mm, "before → after". A part with no difference has no reference.

## Body (34 objects)

| part | level | based on | difference before → after (mm) | what is missing |
| --- | --- | --- | --- | --- |
| whole `@Body` collection | – | drawing | dx 0 → 0, xmax −10 → 0, xmin −10 → 0, zmax +20 → +2, dy (over the mirrors 1875) +125 → 0 | – |
| Floor_front | L1 | estimate (interface) | – | swages, stiffeners; 10 mm sheet Z 0.242 … 0.252 (0.19 … 0.22 in L1), so that nothing pokes out below the sills |
| Floor_rear_and_boot | L1 | estimate (interface) | – | spare wheel well; step X −1.74 and filler neck opening unchanged; end of the boot rounded to follow the tail (in L1 it stuck out past the rear corner) |
| Tunnel | L1 | estimate (interface) | – | inside Y ±0.155 and ceiling 0.38 unchanged; walls start at the new floor (Z 0.242) |
| Wall_engine_bay | L1 | estimate | – | 35 mm radius hole for the steering intermediate shaft (intersection of the intermediate shaft axis from Chassis_L2 with the wall plane, X −0.497, Y 0.367, Z 0.630); bottom from Z 0.242; the other grommets are missing |
| Grommet_steering (new) | L1 | position from the intermediate shaft axis, size estimated | – | rubber grommet in the wall opening |
| Brace_scuttle (new) | L1 | visible edge of the grille from the drawing, otherwise estimate | – | water channel and its drains, wiper mounting |
| Side_member_front_L/R | L1 | estimate | – | actual cross-section; front part Z 0.31 … 0.40 (does not poke out below the bumper), rear part from Z 0.242 |
| Tower_damper_front_L/R (new) | L1 | strut top mount from Chassis_L2 (centre X −0.01, Y ±0.5485, top Z 0.866) | – | cup r 0.10 m from Z 0.70, plate on the top mount with a hole for the piston rod; the rest of the inner wing is missing |
| Sill_L/R | L2 | drawing (lower edge Z 0.241) | zmin −51 → 0 | closed section with jacking points |
| Roof | L2 | drawing (front edge, end, height) | xmax −290 → +15, xmin −250 → 0, zmax 0 → 0 | swages, gutters |
| Frame_side_L/R | L2 | drawing (windows, glass edges) | – (position derived from the windows) | a single sheet on the surface above the window line: pillar A along the side edge of the windscreen, gutter edge below the roof edge, B, C, D along the edge of the rear window; openings for the door frames and side window; pillar sections missing |
| Wing_front_L/R | L2 | drawing (door gap, shoulder line) | xmin −45 → −5 | at the front the side turns into the plan-view line of the headlamps and reaches the indicator, down to the bumper and the sill; wheel arch lip, swage missing |
| Side_panel_rear_L/R | L2 | drawing (door gap, window line) | xmax −32 → −12 | flap and filler neck opening retained; added an upper lip to the side frame and the corner above the tail lamp up to the fifth door |
| Flap_tank | L1 | position per Powertrain (the drawing shows only the left side) | – | now flush with the side panel (1.5 cm proud in L1) |
| Wheel_arch_rear_inner_L/R | L1 | estimate (interface) | – | unchanged (spring towers) |
| Door_front_L/R | L2 | drawing (gaps, lower edge, window frame) | xmax −59 → 0, xmin −68 → −3, zmin +4 → 0, zmax +10 → +3 | window frame lies in the plane of the side (previously straight bars); hinges, lock, trim, window regulator |
| Door_rear_L/R | L2 | drawing | xmax +3 → 0, xmin −36 → −11, zmin +4 → 0, zmax +20 → +3 | the same; lower rear corner cut to follow the wheel arch |
| Bonnet | L2 | drawing (front and rear edge) | xmax +97 → 0, zmax −83 → 0 | swage, lock |
| Grille_radiator | L1 | estimate (front of the drawing) | – | grille shape |
| Door_fifth | L2 | drawing (side + rear): lower panel, spoiler, glass frame | dy +249 → −12, zmax +44 → −1, xmin −68 → −13 | spoiler runs across the full width of the frame (Y ±0.60), sits on the glass and on the lower panel; glass frame in the plane of the glass up to the D pillars; hinges, struts, lock, harness missing |
| Rear_panel | L1 | height from the drawing, otherwise estimate | – | – |
| Bumper_front | L2 | drawing (nose 0.83, width 1676, bottom 0.31) | dy −26 → +5, xmax −10 → 0, zmin −100 → 0 | sides flush with the wings up to the wheel arch (cut out r 0.37), upper surface up to the headlamps and grille; reinforcement, grille and fog lamps in the lower part missing |
| Bumper_rear | L2 | drawing | dy −26 → 0, xmin −10 → 0, zmin −85 → 0 | licence plate recess |
| Mirror_L/R | L2 | drawing (width over the mirrors 1875) | ymax +63 → 0, xmin +125 → +5, zmin −20 → 0, zmax −30 → 0 | mirror glass, mechanism |

The panels are now thin shells (4 mm, bonnet 12 mm) on a curved surface: in section the side is
slightly barrel-shaped, in plan view it rounds into the front and tail, above the window line it narrows
(tumblehome), the roof and bonnet are curved both longitudinally and transversely, the bumpers and rear lights
wrap around the corners.

I corrected two fifth door references (`zmax`, `xmin`) after the first measurement: they originally pointed at
the upper and rear edge of the spoiler, but the fifth door reaches right up to the roof and its lower panel to
the plane of the rear lights. The "before" column already uses the corrected rows.

## Shape corrections after checking the previews (2026-12-12)

The dimensions matched, but the previews showed shape defects. Fixed, checked on views 3/4
from the front, from the side, from above and 3/4 from the rear (`renders/Body_L2*.png`) and re-measured (112/112 OK):

1. The pillars, roof gutters and door frames are no longer flat slabs above the roof: `Frame_side_*`
   is a single thin sheet on the surface above the window line with openings, the door frames lie in the same surface.
   The upper edge is below the roof edge, the windscreen corners follow the transverse curvature of the roof.
2. The fifth door spoiler is a closed section from the glass to the lower panel across the full width between
   the D pillars; the rear window frame lies in the plane of the glass. The corners above the tail lamps are closed.
3. Front bumper: the sides are flush with the wings, at the top a surface to the headlamps and grille. The plan-view
   outline of the side at the front now follows the headlamp line (indicator and headlamp are flush with the wing).
4. The wing closes the side from the bumper and indicator to the door and bonnet; the r 0.37 wheel arch cut-out stayed.
5. Nothing pokes out below the sills (Z 0.241): front floor, tunnel, wall and side members start
   at Z 0.242, the front part of the side member at Z 0.31; the end of the boot is inside the tail.
6. The steering intermediate shaft passes through an opening in the wall with a grommet (`Grommet_steering`).
7. The front damper towers (`Tower_damper_front_*`) meet the raised top mounts
   from Chassis_L2 (Z 0.815 … 0.866).
8. The bracket for the upper engine stay (16V) is **missing**: vazbook.ru only describes the upper stay as
   "bolted to the body" ([page](https://www.vazbook.ru/en/10/2112/power/engine/verhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v)),
   it does not give the bracket position; I made nothing up.

**Interface change:** the top surface of the front floor is 32 mm higher (Z 0.252 instead of 0.22). The interference
check against Powertrain_L2 and Chassis_L2 found nothing new; pedals and seats are above it.

**What still looks wrong:** the pillars have no cross-section (they are cut-outs in a single sheet);
on the shoulder above the rear wheel arch there is a small step between the side and the frame, covered by a lip; the spoiler has
a profile measured off a small picture and from the side looks like a sharp fin; the front side member is
visible through the wheel arch; the inner wing between the tower and the wing is missing, so the engine bay is
open from the side below the bonnet; the top preview from `common.preview` is cropped (the car lies across
the picture).

## Glass (8 objects)

| part | level | based on | difference before → after (mm) | what is missing |
| --- | --- | --- | --- | --- |
| Glass_windscreen | L2 | drawing + catalogue 1428 × 862 | dy +12 → −18, dz +23 → −10, xmin −274 → −18, zmax −25 → −3 | curvature longitudinally too; the bottom runs under the scuttle grille |
| Glass_rear | L2 | drawing | zmax −5 → −5, zmin −90 → −6, dy +220 → 0 | heating elements |
| Glass_door_front_L/R | L2 | drawing | zmin −32 → −2, zmax −20 → +6, xmin −57 → −2 | – |
| Glass_door_rear_L/R | L2 | drawing | xmax −26 → −1, xmin +14 → 0, zmax −7 → 0 | – |
| Glass_side_rear_L/R | L2 | drawing (triangle) | xmax −174 → 0, xmin −40 → 0, zmin −60 → 0, zmax +29 → 0 | – |

## Lighting (12 objects)

| part | level | based on | difference before → after (mm) | what is missing |
| --- | --- | --- | --- | --- |
| Headlamp_L/R | L2 | drawing (side + front) | zmin −71 → 0, zmax −104 → 0, xmax +69 → −16, ymin +32 → 0, ymax +121 → 0 | reflector, H4 bulb, connector |
| Indicator_front_L/R | L2 | drawing | ymax +45 → 0, xmin +166 → −11 | – |
| Side_repeater_indicator_L/R | L2 | drawing | cx +656 → 0, cz −126 → 0 (was ahead of the wheel, is behind it) | – |
| Light_rear_L/R | L2 | drawing | zmin +11 → 0, zmax +89 → 0, xmin −63 → +19, ymin +13 → −21 | division into sections |
| Leveller_tilt_L/R | L1 | estimate (position and type) | – | moved up with the headlamp (Z 0.745) |
| Switch_leveller | L1 | estimate | – | – |
| Licence_plate_light | L1 | the licence plate is in the bumper (rear view of the drawing), lamp position estimated | – | now in the upper edge of the bumper (in L1 1 cm behind the tail) |

## Interior (23 objects)

| part | level | based on | difference before → after (mm) | what is missing |
| --- | --- | --- | --- | --- |
| Seat_*_headrest | L2 | drawing (side and front) | xmin −248 → −8, zmax +92 → +7, cy ±7 → ±7 | – |
| Seat_*_cushion, _backrest, _rail | L1 | position from the headrest in the drawing, size estimated | – | seats moved 0.20 m forward; rails shortened to 0.50 m (otherwise they would hit the control unit from Powertrain) and standing on the raised floor (Z 0.275 … 0.395) |
| Rear_bench_cushion, _backrest | L1 | position from the rear headrests in the drawing | – | cushion X −1.83 … −2.29, backrest ahead of the spring towers |
| Rear_bench_headrests (new) | L2 | drawing | was missing → xmin −15, zmax +2, dy −3 | – |
| Steering_wheel | L2 | Za rulem: diameter 380 mm | dy +18 → 0 | centre position estimated |
| Dashboard | L1 | estimate | – | front edge sits under the windscreen; glove box, console, heater |
| Instrument_cluster, Steering_column, pedals, Lever_handbrake, Gear_lever, OBD_bracket, OBD_socket | L1 | estimate (interface) | – | unchanged; interface with Powertrain/Chassis |

Rear legroom: between the back face of the front backrest (at knee height) and the front
edge of the rear cushion there is now about 0.27 m (almost nothing in L1).

## Interfaces with other groups (unchanged, verified)

- Wheel arches: front cut-out r 0.37, rear r 0.335 around the wheel centre; the 175/65 R14 tyres
  (Y ±0.705 / ±0.690) touch no body part (interference check against
  Powertrain_L2 and Chassis_L2 after the shape corrections: only the joint of the steering column with the universal joint remains).
- Tunnel, step X −1.74, filler neck opening, rear spring towers, pedals (clutch Y 0.58),
  gear lever, handbrake lever (pivot X −1.20), steering column ending at (−0.52, 0.37, 0.64)
  and `OBD_socket` are in the same place as in L1. The only change: top surface of the front floor
  Z 0.252 (see Shape corrections).

## Conflicts I did not fix (they belong to another group)

1. The battery (Powertrain) no longer intrudes into the left headlamp (Powertrain_L2 moved it to X 0.168 … 0.41).
2. **The `whole.csv` row `@Body dy 1680`** applies to the body without mirrors, but the mirrors are
   in the Body collection, so the collection will always measure 1875 (drawing). That row will remain a deviation in the
   whole-car summary; either measure another part (e.g. `Bumper_front dy`) or change it to 1875.
3. **The pedals are probably too far back.** According to the headrests in the drawing the seats are 0.20 m forward of
   L1; the driver now has about 0.74 m from hip to pedal, which is tight. The brake pedal is on the axis of the
   booster (Chassis), so I did not move the pedals.
4. The steering column touches the intermediate shaft and universal joint (Steering) – it is a connection, not an error. The engine
   bay wall no longer intrudes into the intermediate shaft (opening with a grommet).
5. The 16V upper engine stay (Powertrain) has no bracket on the body; the position is not in the source (see above).

## Without reference

Floor_front, Floor_rear_and_boot, Tunnel, Wall_engine_bay, Brace_scuttle,
Side_member_front_L/R, Tower_damper_front_L/R, Grommet_steering, Wheel_arch_rear_inner_L/R, Frame_side_L/R (shape derived from the windows, has no
row of its own), Flap_tank, Grille_radiator, Rear_panel, Leveller_tilt_L/R,
Switch_leveller, Licence_plate_light, Seat_*_cushion/_backrest/_rail,
Rear_bench_cushion/_backrest, Dashboard, Instrument_cluster, Steering_column,
Pedal_block, Pedal_clutch/_brake/_accelerator, Lever_handbrake, Gear_lever, OBD_bracket,
OBD_socket.

I searched for and did not find: interior dimensions (H-point, legroom, headroom), body and opening
check dimensions from the manual, headlamp unit size (only the packaging ~510 × 265 ×
190 mm, not used); the 400 l boot volume cannot be measured by a bounding box.

## To be finished in L3

1. Body attitude: measure the wheel arch height front and rear on the actual car and tilt the body,
   lights and leveller.
2. Headlamp: reflector, H4 bulb, connector, actual leveller type and adjusting screws
   (vazbook.ru manual, section Electrics → Light).
3. Fifth door: hinges, gas struts, lock and wiring harness through the hinge (common fault of the licence plate light,
   wiper and heated window).
4. Doors: hinges, locks, window regulators, seals as separate parts (water leaks).
5. Dashboard from a photo: fuse box, heater, centre console; verify the OBD socket.
6. Interior from measurements in the car: driver's H-point, pedal–seat distance, rear bench; then
   move the pedals if needed (with the Chassis group).
7. Water channel under the scuttle grille with drains (leaks into the cabin).
8. Sills and floor as real sections with jacking points (rust).
9. Inner wing between the damper tower, side member and wing; upper engine stay bracket, once there is a source for its position.
10. A–D pillar sections and roof gutters instead of cut-outs in a single sheet.

## Space for the fuel tank (for the Powertrain group)

Under the raised floor between the step and the rear axle pivots: X −1.97 … −1.755, Y ±0.50,
Z 0.21 … 0.44 (underside of the floor). Roughly 49 l; if the exhaust and handbrake cables run here
in the Y ±0.155 channel up to Z 0.38, about 38 l remains (saddle tank). Estimate; unchanged in L2.

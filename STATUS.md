# Lada 2112 – 3D model: what is drawn, what it is based on and how well

Model of a specific car: VAZ 2112, 5-door hatchback, 2002, 1.5 16V engine,
Euro 3, without air conditioning or power steering, 175/65 R14 tyres.
Purpose: to learn where everything is in the car and what can go wrong with it.

## How it works

- Divide-and-conquer approach: level 0 = the whole car in blocks; each further level
  refines one part and replaces it in the assembly.
- Each group has its own script `scripts/<Group>_L<n>.py`, which produces
  `parts/<Group>_L<n>.blend` and a preview in `renders/`.
- `scripts/assemble.py` builds `lada2112.blend`: for each system it takes
  the file with the highest level. Older levels stay for comparison.
- Every object carries the properties `system`, `level`, `source`, `note` and, for
  key parts, `faults` (in Blender: Object Properties → Custom Properties).
- Coordinates: metres, X forward, Y left, Z up, origin on the ground below
  the centre of the front axle (`scripts/common.py`).
- Running (PowerShell):
  `& "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python scripts\assemble.py`

## Quality scale

| Level | What it means |
| --- | --- |
| L0 | rough block or cylinder in an approximate place; only "where it is" |
| L1 | correct outline and size of the part, split into main sub-parts |
| L2 | shape matches the real part from photos or a drawing, main features visible |
| L3 | detail: bolts, connectors, hoses, fittings; usable for repair |
| L4 | based on the measured real car |

## Overview by system

Measurement: `scripts/measure.py` compares the sizes and positions of parts in `lada2112.blend` with `reference/*.csv` (each row links to its source) and writes `measurements/SUMMARY.md`. "OK" means within tolerance (default 5 %, min. 5 mm). The initial L1 state is in `measurements/L1_baseline/` and, by group, in `measurements/<Group>_L1/`.

| System | Level | Based on | Quality / what is missing | Detail |
| --- | --- | --- | --- | --- |
| Body | L2 (31 parts, 19 at L2) | factory dimensioned drawing of the 2112 (vazbook.ru) | curved sheet-metal panels, wings, damper turrets, steering grommet; pillars are cut-outs in a single sheet, inner wing missing, sills under the doors are boxy, spoiler sharp | [Body](status/Body.md) |
| Glass | L2 (8, all at L2) | drawing, windscreen 1428×862 from a catalogue | rakes and sizes per the drawing | [Body](status/Body.md) |
| Lighting | L2 (12, 8 at L2) | drawing | headlamps about 0.1 m higher, side repeaters correctly behind the front wheel; headlamp size has no source | [Body](status/Body.md) |
| Interior | L1–L2 (23, 4 at L2) | drawing (head restraints), steering wheel Ø380 | seats 0.2 m further forward, 0.27 m of knee room in the rear; pedals probably too far back, H-point has no source | [Body](status/Body.md) |
| Engine | L1–L2 (19, 3 at L2) | manual (vazbook) | block, head and sump dimensions estimated | [Powertrain](status/Powertrain.md) |
| Cooling | L1–L2 (10, 3 at L2) | radiator catalogue 560×340×34 | side of the expansion tank not verified | [Powertrain](status/Powertrain.md) |
| Fuel and intake | L1–L2 (21, 4 at L2) | manual, tank capacity 43 l | tank 42.8 l (shape estimated), MAF (not MAP), fuel pressure regulator | [Powertrain](status/Powertrain.md) |
| Ignition and electrics | L2 for the most part (25, 11 at L2) | manual | battery and air filter on the left, module on the head (end not verified), two lambda sensors (Euro 3), ECU under the centre console, immobiliser next to the ECU; the ECU type is given by its label | [Powertrain](status/Powertrain.md) |
| Clutch and gearbox | L1–L2 (13, 1 at L2) | manual | friction plate added; the cable is adjusted by hand (pedal "biting at the top" matches wear or adjustment) | [Powertrain](status/Powertrain.md) |
| Exhaust | L1 (18) | estimate | lengths and diameters have no source; lowest point 166 mm above ground | [Powertrain](status/Powertrain.md) |
| Front axle | L1–L2 (34, 5 at L2) | catalogues, manual | front axle crossmember added (the car has no subframe); damper length has no source | [Chassis](status/Chassis.md) |
| Rear axle | L1–L2 (24, 7 at L2) | catalogues | springs Ø108; raised rear not modelled (options described in the status file) | [Chassis](status/Chassis.md) |
| Brakes | L2 for the most part (57, 19 at L2) | Brembo/catalogues, manual | vented disc 260×20 (for R14), drum Ø200 inside, the whole handbrake mechanism in the drum, regulator on the left; brake booster has no source | [Chassis](status/Chassis.md) |
| Steering | L1–L2 (15, 3 at L2) | catalogues | tie rod 430 mm, lower coupling rubber | [Chassis](status/Chassis.md) |
| Wheels | L2 (8) | 175/65 R14, 5J×14 ET35, 4×98 | matches | [Chassis](status/Chassis.md) |

**Measurements, as of 2026-12-12:**

| Group | dimensions with a reference | OK at L1 | OK at L2 | mean deviation L1 → L2 |
| --- | --- | --- | --- | --- |
| Body, glass, lights, interior | 112 | 35 | 112 | 10.6 % → 0.4 % |
| Powertrain | 9 | 5 | 9 | 2.3 % → 0.0 % |
| Chassis | 35 | 7 | 35 | 16.2 % → 0.2 % |
| Whole car (`measurements/SUMMARY.md`, including overall dimensions) | 170 | — | 170 | 0.3 % |

Note what the measurements mean:
- The model was built from the same references it is measured against, so "OK" means the model matches the drawing or catalogue, not that it has been independently verified.
- What is measured is the part's bounding box, not its shape; the shape is checked with the previews in `renders/`.
- Only 69 of 321 parts have a reference; the rest are estimates (the "Without reference" lists in `status/*.md`).
- Nothing has been measured on the real car.

## Who owns what (boundaries between groups)

- Interior (`Body_L2.py`): everything the driver touches – pedals, gear lever, handbrake lever, steering wheel and upper column, OBD socket.
- Steering (`Chassis_L2.py`): intermediate shaft with joints from the bulkhead down.
- Powertrain: the clutch cable ends at the pedal from the interior, the K-Line starts at the OBD socket from the interior.
- `assemble.py` reports `DUPLICATE` when two groups build the same part.

The "Detail" column links to `status/<Group>.md` with a part-by-part breakdown.

## Sources

| Source | What was taken from it | Verified |
| --- | --- | --- |
| [auto.ru – ВАЗ 2112](https://auto.ru/catalog/cars/vaz/2112/specifications/) | wheelbase 2492, width 1680, height 1435, length 4193, front track 1410 | 2026-12-11 |
| [autospot.ru – ВАЗ 2112](https://autospot.ru/brands/vaz/3226/technical-parameters/) | length 4170, wheelbase 2492 | 2026-12-11 |
| [getoutlines – free Lada 112 drawing](https://getoutlines.com/blueprints/5319/2000-lada-112-hatchback-blueprints) | not downloaded; no longer needed, the body shape follows the factory drawing from vazbook.ru | — |
| [vazbook.ru – 2112](https://vazbook.ru/en/10/2112/electrics/device) | repair manual by system; factory dimensioned drawing of the 2112 ([side](https://www.vazbook.ru/img/vaz_2110/1942.webp), [front and rear](https://www.vazbook.ru/img/vaz_2110/1943.webp)) | 2026-12-12 |
| `reference/*.csv` | all other sources by part (catalogues, Brembo, Za rulem, drive2, autosecret) | 2026-12-12 |
| [Lada 2110 Album (issuu)](https://issuu.com/sepptiming/docs/alb2110engl) | 2112 layout, ECU wiring diagram | — |

## What to finish next (by priority)

Detailed lists are in `status/*.md`; the order is here.

1. Photos of the engine bay and underside of the real car: they will confirm the battery and filter on the left, the expansion tank, the head end with the ignition module, the second lambda sensor behind the catalytic converter and the ECU type (label).
2. Sensors related to stalling in L3 detail including connectors (crankshaft, temperature, throttle body, idle speed regulator, ignition module and leads – main suspects in rain).
3. Variant with a raised rear (spacers under the damper +40/+55 mm, or longer springs): body tilt, brake regulator and headlamp aim.
4. Measure the front disc diameter on the car (260 vented for R14, or 239?).
5. Exhaust: lengths and diameters from a source.
6. Body L3: real pillar cross-sections, inner wings, sills, spoiler; bracket of the upper engine strut (no source for its position).
7. Dimensions without a source: front damper, brake booster, 2110 handbrake cables, steering rack, interior (H-point, pedals).

# Lada 2112 – 3D model: what is drawn, what it is based on and how well

Model of a specific car: VAZ-21122 (2112 body, 5-door hatchback, 2002) with the 8-valve 1.5 VAZ-2111
engine, Bosch MP7.0, Euro 3, without air conditioning or power steering, 175/70 R13 tyres. The type plate and
photos show this; earlier versions of the model (L1, L2) were drawn as the 16-valve car on R14 wheels.
Purpose: to learn where everything is in the car and what can go wrong with it.

## How it works

- Divide-and-conquer approach: level 0 = the whole car in blocks; each further level
  refines one part and replaces it in the assembly.
- Each group has its own script `scripts/<Group>_L<n>.py`, which produces
  `parts/<Group>_L<n>.blend` and a preview in `renders/`.
- `scripts/assemble.py` builds `lada2112.blend`: for each system it takes
  the file with the highest level, then lays the add-ons Bay, Interior, Immobiliser, Internals and Mechanisms on top.
  Older levels stay for comparison.
- Bonnet, doors, tailgate and fuel flap turn about their hinges (property `opening`); wheels turn and steer
  about `Axis_wheel_*` and `Axis_steer_*`.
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

Measurement: `scripts/measure.py` compares the sizes and positions of parts in `lada2112.blend` with `reference/*.csv` (each row links to its source) and writes `measurements/SUMMARY.md`. "OK" means within tolerance (default 5 %, min. 5 mm). `measurements/L1_baseline/` and `measurements/<Group>_L1/` hold the older states.

All systems are at L3 (744 objects). Counts include the add-ons.

| System | Objects | Based on | Quality / what is missing | Detail |
| --- | --- | --- | --- | --- |
| Body, glass, lighting | 105 | 7 photos of the car, factory drawing | outside follows the photos; floor, sills, side members and boot are estimates without a photo; the car sits lower at the nose than the model | [Body](status/Body.md) |
| Engine bay | in the systems below | 6 photos, points triangulated | visible parts within about 1–2 cm, behind the plenum 2–4 cm; some brackets low in front missing | [Bay](status/Bay.md) |
| Interior | 49 | few photos, manual pictures | wheel, cluster and pedals placed from photos and from the booster; clutch pedal about ±30 mm | [Interior](status/Interior.md) |
| Engine, cooling, fuel, ignition, exhaust | 227 | photos, manual, catalogues | the inside moves without contact; valve timing from the related 2108 engine; exhaust estimated | [Powertrain](status/Powertrain.md) |
| Clutch and gearbox | 33 | manual, tables | tooth counts and shaft positions estimated | [Powertrain](status/Powertrain.md) |
| Axles, brakes, steering, wheels | 174 | catalogues, manual | front disc not known: solid or vented, must be measured | [Chassis](status/Chassis.md) |
| Immobiliser and diagnostic line | 74 | wiring diagrams, photos of other cars | nothing checked on this car; the OBD socket was seen in a photo | [Immobiliser](status/Immobiliser.md) |
| Moving insides of brakes, steering, suspension, starter, alternator, wipers, heater, tank | 119 (in the systems above) | manual pictures, mostly of the 2108/2109 family | all move without falling apart; most lengths and ratios estimated | [Mechanisms](status/Mechanisms.md) |

**Measurements, as of 2026-12-28:** 183 dimensions with a reference, 148 OK, 35 deviate, mean difference 2.4 %.
The model used to match the drawing almost exactly. Where the photos of the car disagree with the drawing or a
catalogue, it now follows the photos, so the number of deviations rose. Largest: radiator, battery, rear bumper, bonnet front edge.

Note what the measurements mean:
- Much of the model was built from the same references it is measured against, so "OK" means the model matches the drawing or catalogue, not that it has been independently verified.
- What is measured is the part's bounding box, not its shape; the shape is checked with the previews in `renders/`.
- Only 70 of 738 measured parts have a reference; the rest come from photos or are estimates.
- Nothing has been measured on the real car.

## Who owns what (boundaries between groups)

- Interior (`Interior_L3.py`): dash, seats, pedals, levers, steering wheel and upper column.
- Steering (`Chassis_L3.py`): intermediate shaft with joints from the bulkhead down.
- Bay (`Bay_L3.py`): what surrounds the engine; Powertrain (`Powertrain_L3.py`): engine, gearbox, exhaust, tank.
- Internals (`Internals_L3.py`): moving parts inside the engine, clutch and gearbox.
- Mechanisms (`Mechanisms_L3.py`): moving insides of brakes, steering, suspension, starter, alternator, wipers, heater, tank.
- Immobiliser (`Immobiliser_L3.py`): ECU, immobiliser, their plugs and wires, OBD socket, side trims of the console.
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

1. Photos of the open console: immobiliser, its plug and the ECU label. They decide whether the repair guide fits this car.
2. Measure on the car: front disc diameter and thickness, clutch pedal travel, wheel centre to wing edge front and rear.
3. Photos of the underside: exhaust, second lambda sensor, rear springs, brake regulator, side members.
4. The raised rear: springs or spacers, then body tilt and regulator position.
5. Exhaust lengths and diameters, camshaft timing of the 2110 family, gearbox tooth counts from a source.
6. Real layout of heater, horn, washer pump and wiper motor (now free estimates).

# Powertrain (engine, cooling, fuel and intake, ignition and electrics, clutch and gearbox, exhaust) – level L3

Script `scripts/Powertrain_L3.py` → `parts/Powertrain_L3.blend` (135 objects, 120 of them at L3, about 128 000 vertices).
Options after `--`: `check` prints collisions with chassis, body and bay, `views` writes the renders, `save` saves.
Status as of 2026-12-28. References: `reference/Powertrain.csv`, agreed positions: `scripts/bay_layout.py`.

**The engine is the 8-valve VAZ-2111** (1.5 l, multipoint injection, Euro 3; the car is a VAZ-21122). Levels L0–L2
showed the 16V engine 2112 by mistake; photos of the real engine bay settled it. L2 stays only as history.

| Render | Shows |
| --- | --- |
| `renders/Powertrain_L3.png` | from the front down, same camera as the key photo of the bay |
| `renders/Powertrain_L3_right.png` | timing cover, engine mount, alternator |
| `renders/Powertrain_L3_front.png` | spark plugs, block, ignition module |
| `renders/Powertrain_L3_plenum.png` | plenum from behind with the torn hose and the injector connector |
| `renders/Powertrain_L3_rear.png`, `_left.png`, `_underside.png` | manifold and front pipe; gearbox and thermostat; from below |

## What L3 means here

A part is L3 when it has its real shape with bolts, connectors, hoses and fittings. It does **not** mean every position is
measured. `source` on each object says which of three applies: seen on the photos, stated by a manual, or *estimate*.

Positions of the visible parts are measured from the photos, not fitted by eye. `scripts/photo_cameras.py` holds the
cameras of six bay photos; a point seen in two of them is triangulated, and the script writes photo | model side by side
into `private/comparison/` (needs the private photos). Visible parts agree within about 1-2 cm from the front and side
cameras. Behind the plenum (one photo, camera fitted to four nipples, misfit about 10 px of 1300) expect 2-4 cm.
Measured positions that differ from `scripts/bay_layout.py`: plenum shorter and turning into a slanted throttle body, bellows
end, breather hoses, fuel pressure regulator, hose to the expansion tank (ends at -0.085, 0.330, 0.648; `Bay_L3` continues there).

Dirt (oil, soot, rust, dust) is procedural: `dirty()` in the script mixes two colours by noise and adds dust on upward faces.

## Layout of the 2111

- Spark plugs on the **front** face of the head, boots pointing up and forward. Cylinder 1 is at the belt (car's right).
- Intake **and** exhaust at the **rear**: plenum on top, exhaust manifold under it, front pipe down behind the engine.
- Belt, alternator and right mount on the car's right; thermostat, clutch and gearbox on the left.
- Crankshaft axis unchanged (X 0.20, Z 0.38).

## What is seen and what is estimated

| Area | Seen on the photos | Estimate |
| --- | --- | --- |
| Engine | cam cover, cap nuts, oil cap, front head bolts, front of the block, breather and its hose, dipstick handle, timing cover, right mount with bracket, alternator with its bracket | everything behind the timing cover, sump, oil filter position (rear side per vazbook), left and rear mounts |
| Cooling | upper and lower hose at the thermostat, gauge temperature sender | thermostat body, pump pipe, heater and throttle-heating hose routes |
| Fuel and intake | plenum with nipples, cable bracket, throttle body, rail with regulator at its left end, fuel hoses, breather hoses | runners below the plenum, far end of the torn hose, steel fuel pipes under the floor and across the bulkhead |
| Ignition and electrics | module with leads and combs, knock sensor, injector-harness connector, throttle position sensor, idle valve, starter (rear, on top of the clutch housing) | crankshaft sensor angle, coolant sensor, speed sensor, reversing switch, oil pressure switch, routes of wires |
| Clutch and gearbox | upper side of the housings, clutch lever tip | housing shape, inside of the clutch, joints and driveshafts |
| Exhaust | tailpipe: car's left, about 0.42 m from the centre line, ends just under the bumper | shape of the manifold and all other exhaust parts |

Carried over from L2, only with new materials: tank, pump, filter, fuse box, shift rod, middle exhaust
pipes, resonator weld, second lambda sensor. The ECU, immobiliser, relays, K-Line and ECU harness are unchanged L2 parts
until `Immobiliser_L3` replaces them.

Built in `Bay_L3`, not here: battery, airbox, bellows, air flow sensor, expansion tank, radiator, fan, main harness.

## Findings on the real car

- **Torn white vacuum hose at the plenum** (`Hose_vacuum_torn`): broken right at the nipple. The engine sucks unmetered
  air; if the hose runs to the fuel pressure regulator, as modelled, the fuel pressure is wrong too. Such a leak can cause
  stalling and light the engine lamp. Cheap to fix, so fix it first; it is not proven to be the only fault.
- **Oil on the front of the head** below the cam cover: leaking gasket, oil reaches the plug boots and leads.
- `Hose_vacuum_plugged`: a second nipple is closed only by a hose stub with a plug; check that it is tight.

## Where to look for common faults

- **Stalls while driving, engine lamp on:** `Hose_vacuum_torn`, `Sensor_crankshaft` and `Wire_crankshaft_sensor`,
  `Connector_injector_harness`, `Module_ignition`, `HT_lead_1..4`, `Spark_plug_1..4`, `Regulator_idle`,
  `Regulator_pressure_fuel`, `Fuel_pump`, `Relay_control_system`. Symptoms are in the `faults` property of each part.
- **OBD does not communicate:** `Wire_K_Line`, `Connector_immobiliser`.
- **High clutch pedal:** `Cable_clutch` (adjusting nuts at the lever), then `Friction_disc_clutch`, `Pressure_plate_clutch`,
  `Release_bearing_clutch`.

## Not verified

1. Camshaft phase sensor: sources place it in the rear timing cover on 8V engines, but the 1.5 l has paired injection and may not
   have it. The object is in the model with this warning; look behind the cover.
2. Second lambda sensor after the catalytic converter: vazbook says Euro 3 has it; look from below.
3. The other end of the torn hose, the fuel filter position, the exhaust from below, the left and rear mounts.
4. The 8V engine is commonly said not to bend valves when the belt snaps; no source was found for it.

## Still different from the photos

- Low in front of block and gearbox: the two bracket lugs, the dusty module with its yellowed plug and the bulge of the clutch
  housing are placed from photo 181910; smaller ribs, wire clips and rust patches there are not modelled.
- The braided booster hose runs towards the felt as in the photo, but in the photo it goes on past the felt line; its further route is an estimate.
- Plenum runners seen from above are rounder and closer to the plenum in the photo; the casting skin is smoother in the model.
- The timing cover lacks its moulded relief; lettering on labels is generic on purpose.

## Collisions

`Cap_tank` sits behind the flap of `Body_L3` (X -2.734, Z 0.795, |Y| up to 0.759) and `Filler_neck` leads to it; the neck passes through
`Floor_rear_and_boot` (about 16 mm deep), which has no opening there. The upper radiator hose follows photo 181910.

Checked by surface intersection against `Chassis_L3`, `Bay_L3` and `Body_L3`. Remaining contacts with other groups are
joints or attachments: hose and cable hand-over points, bellows on the throttle body, left mount on the side member, clutch cable
through the bulkhead, fuse box on the main harness; `Pulley_crankshaft` still cuts into `Side_member_front_R`, the
inner joint of the left driveshaft into `Side_member_front_L` (both side members are still L2 shapes); the rear silencer just grazes the tow bar and the tank cap its flap.
`Cable_clutch` ends on the pin of `Pedal_clutch` (-0.588, 0.455, 0.781). Inside the group parts touch where they are bolted, plugged or clamped; HT leads 2 and 3 brush the thick breather hose.

## Measured dimensions

Block height above the crankshaft axis 195.0 mm (reference 194.8), clutch disc 200 mm (reference 200).
Radiator and battery references now concern parts of `Bay_L3`.

## Sources

| Source | What was taken from it |
| --- | --- |
| photos of the real car, 2026-12 (not in the repository) | engine type, everything in the column "Seen on the photos" |
| [vazbook – engine 2111](https://www.vazbook.ru/en/10/2110/main/tech/dvigatel-2111) | the 2111 is the 8V engine fitted to the VAZ-21122 |
| [vazbook – engine management 2110](https://www.vazbook.ru/en/10/2110/power/manage/sistema-upravleniya-dvigatelem-ustroystvo-i-shema) | knock sensor on the front wall of the block, coolant sensor on the thermostat housing, speed sensor on the gearbox, phase sensor in the rear timing cover (the page describes the 2112 and 21124) |
| [vazbook – phase sensor](https://www.vazbook.ru/en/10/2110/power/manage/datchik-polozheniya-raspredvala-dprv-snyatie-proverka-zamena) | 8V: sensor in the rear timing cover |
| [vazbook – engine description 2112](https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya) | oil filter and water pump on the bulkhead side; same block as the 2111 |
| [vazbook – exhaust](https://www.vazbook.ru/en/10/2112/power/exhaust/ustroystvo-sistemy-vypuska-otrabotavshih-gazov), [fuel system](https://www.vazbook.ru/en/10/2112/power/fuel/ustroystvo-sistemy-pitaniya-dvigatelya) | order of exhaust parts, articulated joint, 4 hangers; 43 l tank, pump under the rear seat (from L2) |
| [ZR – block height](https://www.zr.ru/content/articles/11112-vybiraj/), [ZR – clutch](https://www.zr.ru/archive/zr/1999/03/zapchasti-1) | deck height 194.8 mm; clutch 200 mm |

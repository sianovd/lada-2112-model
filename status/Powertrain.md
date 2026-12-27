# Powertrain (engine, cooling, fuel and intake, ignition and electrics, clutch and gearbox, exhaust) – level L2

Script `scripts/Powertrain_L2.py` → `parts/Powertrain_L2.blend` (106 objects, 22 of them at L2), previews
`renders/Powertrain_L2.png` (whole), `renders/Powertrain_L2_engine_bay.png` (from front right) and
`renders/Powertrain_L2_from_left.png` (from front left). The previous level `Powertrain_L1` remains for comparison.
References: `reference/Powertrain.csv`; measurements before `measurements/Powertrain_L1/`, after `measurements/Powertrain_L2/`.
Status as of 2026-12-12.

**What L2 means in this group.** A part is at L2 when its size or place is determined by a source
(a number from a catalogue, or a sentence from a manual such as "the sensor is in the thermostat housing under the air
filter"). Only parts with a source in millimetres have a numerical reference in `reference/Powertrain.csv`;
for the other L2 parts the source determines the side and neighbours, the exact position within that is an estimate
(in Blender `source` ends with "exact position estimated"). All positions are still waiting for photos
of the engine bay.

Layout: transverse engine ahead of the front axle, exhaust at the front (towards the radiator), intake at the rear
(towards the bulkhead), timing belt and alternator belt on the right (−Y), clutch and gearbox on the left (+Y).
Crankshaft axis X = 0.20, Z = 0.38 – **unchanged** (interface with Chassis).

The driver's controls (pedals, gear lever, OBD socket) belong to Interior (`Body_L*.py`);
the powertrain connects to them via the clutch cable, shift linkage and K-Line.

Colours: each system has its own colour (`common.SYSTEMS`); in addition **turquoise** = sensors, relays and
diagnostics, **black** = hoses and rubber, **white** = HT leads, **red ring** = weld on the resonator.

## Measurement summary

| System | parts | with numerical reference | at L2 | dimensions OK before → after | mean \|deviation\| before → after |
| --- | --- | --- | --- | --- | --- |
| Motor | 19 | 1 | 3 | 1/1 → 1/1 | 0,0 % → 0,0 % |
| Cooling | 10 | 1 | 3 | 1/3 → 3/3 | 5.1 % → 0.0 % |
| Fuel and intake | 21 | 0 | 4 | – | – |
| Ignition and electrics | 25 | 1 | 11 | 3/3 → 3/3 | 0.3 % → 0.0 % |
| Clutch and gearbox | 13 | 1 | 1 | 0/2 (part was missing) → 2/2 | – → 0.0 % |
| Exhaust | 18 | 0 | 0 | – | – |

Measured dimensions: block height above the crank axis, radiator core (3 dimensions), battery (3), friction disc
diameter (2). The tank has no dimensional reference, only a volume: model **42.8 l** (L1 ~33 l), source 43 l;
the script prints the volume on every run.

## Engine (19 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Cylinder block | **L2** (height) | height crank axis → deck 194.8 mm = 197.1 − 2.3 ([ZR](https://www.zr.ru/content/articles/11112-vybiraj/), 2112 block = 2111 according to [vazbook](https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya)); bore 82, bore spacing 89 | zmax 574.8 → 574.8 mm (0.2 mm) | block length and width estimated; a plain block without ribs |
| Cylinder head, cam cover, 4 spark plug wells | L1 | estimate | – | shape of the cover, cams; AU17DVRM spark plug only in a note |
| Oil sump | L1 | estimate | front edge shortened by 30 mm (X 310 → 280) so that the front exhaust pipe passes between the sump and the anti-roll bar from `Chassis_L2` | drain plug, actual outline |
| Timing cover, crank pulley, flywheel | L1 | estimate | – | belt and wheels inside |
| Alternator | **L2** (side) | 16V: you cannot take it out upwards, the intake pipes are in the way ([ZR](https://www.zr.ru/archive/zr/2002/01/riemont-1)); the right-hand mount cannot be removed without the alternator belt ([vazbook](https://www.vazbook.ru/en/10/2112/power/engine/pravaya-opora)) | moved **from the front to the rear under the intake**: centre X 410 → 10 mm, Z 400 → 460 mm | height and brackets estimated |
| Alternator belt | L1 | estimate | moved out of the timing cover onto the pulley (Y −390) | – |
| Oil filter | **L2** (side) | boss "on the left side of the block seen from the pulley" = the bulkhead side ([vazbook](https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya)) | unchanged | height estimated |
| Oil dipstick | L1 | estimate | – | – |
| Engine mounts (right, left, 'rear') | L1 | estimate | – | the 16V has no rear mount like the 8V: instead there is a **lower tie rod engine → crossmember** and an **upper tie rod engine → body** ([vazbook](https://www.vazbook.ru/en/10/2112/power/engine/nizhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v)); the object `Mount_engine_rear` keeps its name and stands for the lower rod, the upper rod is missing from the model (position unknown) |

## Cooling (10 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Radiator | **L2** | core 560 × 340 × 34 mm, necks 32 mm, OE 21101301012 ([Nissens 623552](https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/radiator-engine-cooling-623552-nissens/p80768.html)) | dy −20 → 0 mm, dx −4 → 0 mm, dz 0 | side plastic tanks |
| Fan + shroud | L1 | estimate | – | – |
| Expansion tank | L1, **side not verified** | estimate (right rear) | – | the source does not give the side; held by a strap, 3 hoses |
| Thermostat housing | **L2** (side) | the temperature sensor is in the thermostat housing **under the air filter** ([vazbook](https://www.vazbook.ru/en/10/2112/power/manage/ustroystvo-sistemy-upravleniya-dvigatelem)) and the filter is on the left | unchanged | shape |
| Water pump | **L2** (side) | in the block cavity on the side facing the bulkhead, driven by the timing belt (vazbook, engine description) | unchanged | – |
| Upper and lower hoses | L1 | routing estimated, diameter to match the 32 mm necks | routed under the filter and over the clutch housing | hoses to the heater and the throttle body |
| Pipe to the pump, hose from the expansion tank | L1 | routing estimate | the pipe runs above the new alternator position | – |

## Fuel and intake (21 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Air filter housing | **L2** (side) | on the left: the filter is removed to replace the starter ([vazbook](https://www.vazbook.ru/en/10/2112/electrics/engine/starter-snyatie-i-ustanovka)), the temperature sensor is under the filter; 3 rubber posts, the rear one on the battery tray bracket ([vazbook](https://www.vazbook.ru/en/10/2112/power/fuel/vozdushnyy-filtr-snyatie-i-ustanovka)) | centre X 477 → 250, Y 490 → 260, Z 600 → 678 mm (above the thermostat and gearbox, next to the battery) | housing size estimated (height limited by the bonnet) |
| Intake neck, bellows | L1 | routing estimate | reconnected to the new filter and MAF position | – |
| Throttle body, plenum, 4 intake runners | L1 | estimate; 2112 plenum is aluminium (vazbook) | – | actual shape of the 16V plenum, throttle side |
| Fuel rail + 4 injectors | L1 | estimate; injector has 4 holes (vazbook) | – | connectors |
| Fuel pressure regulator | **L2, new** | on the 2112 it sits on the rail, pressure 284–325 kPa ([vazbook](https://www.vazbook.ru/en/10/2112/power/fuel/ustroystvo-sistemy-pitaniya-dvigatelya)) | – | rail end estimated; return line |
| Fuel tank | **L2** (capacity) | 43 l, two steel straps, filler neck on the right, pump hatch under the rear seat (vazbook, fuel system) | capacity ~33 → 42.8 l; dx 210 → 275 mm (extended rearwards between the pivots of the rear axle arms, rear part stepped over the handbrake cables) | actual tank shape (drawing) |
| Fuel pump | **L2** (location) | fuel module with level sender in the tank, hatch under the rear seat (vazbook) | unchanged | – |
| Fuel filter | L1 | 'in the line between the pump and the rail' – the source gives no location | – | location |
| Fuel lines | L1 | routing estimate | – | return line, venting |
| Filler neck + cap | L1 | right-hand side confirmed (vazbook), routing estimated | – | – |

## Ignition and electrics (25 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Battery | **L2** (size, side inferred) | 55 Ah ([vazbook](https://www.vazbook.ru/en/10/2112/electrics/device/opisanie-elektrooborudovaniya-avtomobilya)), 242 × 175 × 190 mm ([6CT-55](https://catalog.onliner.by/carbattery/akom/akom6ct55v/reviews)); on the left next to the filter, because the filter has its rear post on the battery tray bracket | dx 240 → 242 mm; **moved from right to left**: centre Y −488 → +488, X 450 → 289 (behind the left headlight from `Body_L2`) | side inferred, not from a photo; orientation estimated |
| Ignition module + 4 HT leads | L1, **end of head not verified** | the module is **on the cylinder head**, 3 nuts on studs, under the decorative cover ([autosecret](https://autosecret.net/rukovodstvo-po-remontu/remont-vaz-2110-2111-2112/elektro-vaz-2110-11-12/sistema-vpryska-vaz-2110-11-12/292-modul-zajiganiya-vaz-2112), vazbook) | moved from the rear side of the block to the left end of the head: Z 480 → 650 mm; HT leads run over the cam cover | which end of the head – the source does not say |
| Crankshaft sensor | **L2** (location) | inductive, in a boss on the block, reads the teeth of the 60-2 pulley (vazbook, engine management) | unchanged | connector as an object |
| Camshaft sensor | **L2** (location) | Hall type, on the head by the rear timing cover (vazbook) | unchanged | – |
| Lambda sensor (control) | **L2** (location) | on the 2112 low on the front pipe before the catalytic converter ([vazbook](https://www.vazbook.ru/en/10/2112/power/exhaust/ustroystvo-sistemy-vypuska-otrabotavshih-gazov)) | moved from the manifold down under the engine: X 470 → 20, Z 360 → 250 mm | – |
| Lambda sensor after the catalytic converter | **L2** | Euro 3 cars have a second sensor after the catalytic converter (vazbook, engine management); the car is Euro 3 | unchanged | a view from underneath will confirm that this car really has it |
| Coolant temperature sensor | **L2** (location) | thermistor in the thermostat housing under the air filter (vazbook) | unchanged | – |
| Throttle position sensor, idle speed regulator | L1 | on the throttle body (vazbook) | TPS moved to the face of the throttle body (freed the hose inlet) | position of the throttle itself |
| Mass air flow sensor (MAF) | **L2** (location) | film type, between the filter and the throttle, comes off with the filter housing (vazbook); the 2112 has no MAP | moved with the filter: X 370 → 85, Y 470 → 270 mm | – |
| Knock sensor | **L2** (wall) | 'on the front wall of the block' (vazbook, engine management) | moved from the rear wall to the front: X 80 → 320 mm | between which cylinders and height – estimate |
| Speed sensor | L1 | wheel-speed drive on the differential housing (vazbook) | – | location on the housing |
| Engine control unit (ECU) | **L2** (location) | under the centre console, access after removing the right side panel ([vazbook](https://www.vazbook.ru/en/10/2112/power/manage/elektronnyy-blok-upravleniya-ebu-zamena)) | unchanged | type according to the label (see below) |
| Engine management relays and fuses | **L2, new** | under the dashboard console (vazbook, engine management relays and fuses) | – | main relay, pump relay and fan relay as individual objects |
| APS immobiliser | **L2** (location) | the immobiliser control unit is under the console together with the ECU (vazbook) | moved from the steering column to the console: Y 290 → −60, Z 680 → 580 mm | – |
| Immobiliser connector, K-Line | L1 | connector at the unit (estimate), routing schematic | K-Line runs OBD socket → console → ECU | K-Line pins |
| Fuse box | L1 | estimate (under the dashboard, left) | – | – |
| Main harness, ECU harness | L1 | routing estimate | the main harness runs to the battery on the left | branches to the sensors |
| Starter | L1 | under the air filter on the clutch housing (vazbook) | – | front or rear side of the housing |

**Control unit and sensors (questions from L1):**

- **Air sensor:** film-type mass **MAF (DMRV)** between the filter and the throttle, no MAP (vazbook, engine management).
- **Lambda sensors:** one on Euro 2 (vazbook, exhaust); **Euro 3 has two**, the second after the catalytic converter (vazbook, engine management). The car is Euro 3 → two in the model, a view from underneath will make sure.
- **ECU:** the sources do not state the type. Russian Euro 2 2112 cars had the Januar 5.1/7.2 or Bosch M1.5.4, the Bosch M7.9.7 came later; a diagnostic catalogue lists the **Bosch MP7.0 E3** unit for the 1.5 16V Euro 3 (search result only, the page did not load). The label on the ECU under the right side panel of the console decides.
- **Ignition:** module with 4 HT leads on the cylinder head (not coils on the spark plugs – only the 21124 has those).

## Clutch and gearbox (13 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Clutch housing | L1 | estimate | – | – |
| Clutch friction disc | **L2, new** | 200 mm clutch, 2112 the same size as 2110 ([ZR](https://www.zr.ru/archive/zr/1999/03/zapchasti-1)); 12 segments with riveted linings ([vazbook](https://www.vazbook.ru/en/10/2112/transmission/clutch/opisanie-konstrukcii-scepleniya)) | the part was missing → diameter 200 mm | thickness estimated; pressure plate and bearing |
| Gearbox housing, differential | L1 | estimate; 5 gears, 2 shafts, three-piece housing (vazbook) | – | dimensions |
| Clutch fork | L1 | estimate | – | – |
| Clutch cable | L1 | routing estimated | note corrected: the 2112 has **manual adjustment** by moving the end of the Bowden outer in its bracket, not a self-adjuster (vazbook) | – |
| Driveshafts, joints | L1 | estimate | – | – |
| Gearshift rod | L1 | estimate | – | reaction rod with rubber damper |

**High clutch pedal:** vazbook states that as the linings wear, the clutch pedal rises above the floor –
a typical symptom. The first step is to adjust the cable (lower end of the Bowden outer); if that is not enough, replace
the friction disc, pressure plate and bearing.

## Exhaust (18 objects)

Order according to vazbook: manifold → front (downpipe) pipe with articulated joint (graphite ring, two
springs) → catalytic converter with heat shield → additional silencer (resonator) → rear silencer, rigidly
joined by a steel ring; 4 rubber hangers, a reinforced one at the rear silencer. The model matches this
(the middle pipe between the catalytic converter and the resonator stays from L1). No exhaust part has a dimensional
reference, all remain at L1. Lowest point of the exhaust is 166 mm above ground (limit 149).

| Part | Level | Based on | What is missing |
| --- | --- | --- | --- |
| Manifold, neck, flange | L1 | estimate | 4 branches |
| Front pipe + lambda boss | L1 | routing estimate: down in front of the engine, over the crossmember and anti-roll bar from `Chassis_L2`, down behind them and rearwards under the sump; boss low down at the lambda sensor | flexible joint as an object |
| Catalytic converter + flanges | L1 | estimate | length and diameter |
| Middle pipes | L1 | routing estimate | – |
| Resonator + **weld** | L1 | estimate | weld location |
| Rear silencer + tailpipe | L1 | estimate | tailpipe side |
| 4 hangers | L1 | number according to vazbook, positions estimated | – |

## Where to look for common faults

- **Stalling while driving, warning light, in rain:** `HT_lead_1..4`, `Module_ignition`, `Spark_plug_well_*`,
  `Sensor_crankshaft`, `Harness_control_unit`, `Regulator_idle`, `Intake_piping`
  (cracked bellows), `Sensor_temperature_coolant_fluid`, `Fuel_pump`, `Regulator_pressure_fuel`
  and newly `Relay_control_system` (pump relay and main relay under the console, a cheap candidate). Each one
  has its symptoms in `faults`.
- **When OBD does not communicate:** `Wire_K_Line` runs via `Connector_immobiliser` at the immobiliser unit under
  the console; also try diagnostics directly at the ECU connector.
- **High clutch pedal:** `Friction_disc_clutch`, `Cable_clutch` (adjustment).
- **Resonator:** `Resonator`, `Resonator_weld`, hangers.

## Collisions

Checked by surface intersection (BVH) against `parts/Body_L2.blend` and `parts/Chassis_L2.blend` (previously also
against the L1 versions). Only intentional contacts remain with other groups' parts: clutch cable on the pedal, gearshift rod on
the gear lever, K-Line at the OBD socket, harnesses and clutch cable in the bulkhead. The outer driveshaft joints do not
touch the steering knuckles from `Chassis_L2` (gap ~2 mm). Within the group, contacts remain at
connections (hoses on necks, leads on spark plugs, belt on pulley, regulator on the rail).

Solved within the group:
- The extended tank would have hit the handbrake cables and rear brake pipes (`Chassis_L1`, Z 0.19–0.24
  at X −1.9 to −2.05): the rear extension of the tank starts only above Z 0.245.
- The battery and air filter would have hit the left headlight from `Body_L2` (X 0.417–0.665, Y 0.288–0.599,
  Z 0.631–0.784): the battery sits behind it (X 0.168–0.410), the filter next to the battery (X 0.13–0.37, Y 0.13–0.39),
  the intake neck passes the headlight on the inboard side (Y up to 0.278). The source only gives the adjacency of battery and filter; the longitudinal
  position behind the headlight is dictated by the body, not by the source.
- The front exhaust pipe passed through the new front axle crossmember from `Chassis_L2` (X 0.385–0.435,
  Z 0.19–0.24): it now runs over the crossmember and anti-roll bar, drops down behind them (sump shortened) and goes rearwards under the sump.
  Lowest point of the exhaust remains 166 mm.

## Interfaces – unresolved, for other groups

- The **upper engine mount tie rod** (16V) runs from the engine to the body and the **lower rod** to the 'crossmember'. `Chassis_L2`
  has a front axle crossmember (`Front_axle_crossmember`, X 0.385–0.435) – the source does not say whether it is that
  crossmember; `Mount_engine_rear` (standing for the lower rod) does not reach it yet. The bracket for the upper rod on
  the body is missing.
- **Crankshaft axis** unchanged (X 0.20, Z 0.38), nothing for Chassis.
- **OBD socket** (`Interior`): vazbook places it at the bottom of the dashboard on the driver's side; the model has it
  near the centre (Y 0.17) – an estimate, just a warning.
- The tank shape depends on the actual shape of the rear floor (`Body`) and the routing of the handbrake cables
  (`Chassis`); both are estimates.

## Without reference

Parts for which I found no source (they remain L1): cylinder head, cam cover, spark plug wells, oil
sump, timing cover, pulleys, flywheel, dipstick, all three engine mounts (position), fan and shroud,
expansion tank (side), throttle body (side), plenum and intake runners (shape), fuel rail and
injectors (position), fuel filter (location), fuel lines, filler neck (routing), ignition
module (end of head), TPS, idle speed regulator, speed sensor, immobiliser connector, K-Line
(routing), fuse box, harnesses, starter, clutch housing, gearbox, differential, fork, clutch
cable (routing), driveshafts and joints, gearshift rod, the whole exhaust (lengths and diameters of manifold, pipes,
catalytic converter, resonator and silencer – catalogues give no dimensions or could not be loaded).

## To be finished in L3

1. Photos of the engine bay: confirm battery and filter on the left, side of the expansion tank,
   end of the head with the ignition module, side of the throttle body.
2. View from underneath: second lambda sensor after the catalytic converter, weld location on the resonator, tailpipe side,
   fuel filter.
3. ECU label (type and number) and immobiliser connector diagram – K-Line pins.
4. Sensor connectors as separate objects (crankshaft, temperature, TPS, idle speed regulator, MAF,
   injectors, pump under the rear seat) – because of moisture in rain.
5. Clutch: pressure plate, release bearing, Bowden bracket with adjustment.
6. Shape of the 16V plenum and intake runners, 4-branch manifold, articulated joint of the front pipe.
7. Upper and lower engine mount tie rods (with brackets from Body/Chassis).
8. Exhaust part dimensions from a catalogue (Polmo, Bosal, TMK) by part number.
9. Actual tank shape from a drawing.

## Sources

| Source | What was taken from it |
| --- | --- |
| [vazbook – engine management](https://www.vazbook.ru/en/10/2112/power/manage/ustroystvo-sistemy-upravleniya-dvigatelem) | ECU and immobiliser under the console; film-type MAF between filter and throttle; second lambda on Euro 3; crankshaft sensor in a boss on the block (6° teeth, 18° gap); camshaft sensor by the rear timing cover; temperature sensor in the thermostat housing under the filter; knock sensor on the front wall of the block; TPS and idle speed regulator on the throttle body; OBD low on the dashboard by the driver; AU17DVRM spark plugs |
| [vazbook – ECU](https://www.vazbook.ru/en/10/2112/power/manage/elektronnyy-blok-upravleniya-ebu-zamena) | ECU under the console, access from the right side |
| [vazbook – relays and fuses](https://www.vazbook.ru/en/10/2112/power/manage/rele-i-predohraniteli-sistemy-upravleniya-dvigatelem) | engine management relays and fuses under the console |
| [vazbook – ignition module](https://www.vazbook.ru/en/10/2112/power/manage/modul-zazhiganiya-dvigatelya-2112-1-5i-16v-proverka-i-zamena), [autosecret](https://autosecret.net/rukovodstvo-po-remontu/remont-vaz-2110-2111-2112/elektro-vaz-2110-11-12/sistema-vpryska-vaz-2110-11-12/292-modul-zajiganiya-vaz-2112) | module on the cylinder head, 3 nuts, under the decorative cover |
| [vazbook – fuel system](https://www.vazbook.ru/en/10/2112/power/fuel/ustroystvo-sistemy-pitaniya-dvigatelya) | 43 l tank on two straps, filler neck on the right, pump module with hatch under the rear seat, pressure regulator on the rail (2112), pressure 284–325 kPa |
| [vazbook – air filter](https://www.vazbook.ru/en/10/2112/power/fuel/vozdushnyy-filtr-snyatie-i-ustanovka), [vazbook – starter](https://www.vazbook.ru/en/10/2112/electrics/engine/starter-snyatie-i-ustanovka) | filter on 3 posts, the rear one on the battery tray bracket; remove the filter for the starter |
| [vazbook – engine description](https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya) | oil filter and water pump on the side facing the bulkhead, 2112 block = 2111, bore 82 |
| [vazbook – right mount](https://www.vazbook.ru/en/10/2112/power/engine/pravaya-opora), [lower tie rod](https://www.vazbook.ru/en/10/2112/power/engine/nizhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v) | right mount by the alternator belt; the 16V has a lower and an upper tie rod instead of a rear mount |
| [vazbook – exhaust](https://www.vazbook.ru/en/10/2112/power/exhaust/ustroystvo-sistemy-vypuska-otrabotavshih-gazov) | order of parts, 2112 lambda low on the front pipe, 4 hangers, articulated joint |
| [vazbook – clutch](https://www.vazbook.ru/en/10/2112/transmission/clutch/opisanie-konstrukcii-scepleniya), [gearbox](https://www.vazbook.ru/en/10/2112/transmission/gearbox/ustroystvo-korobki-peredach) | 12-segment friction disc, manual cable adjustment, pedal rises with wear; 5-speed gearbox, speed sensor driven from the differential |
| [vazbook – electrical equipment](https://www.vazbook.ru/en/10/2112/electrics/device/opisanie-elektrooborudovaniya-avtomobilya), [alternator](https://www.vazbook.ru/en/10/2112/electrics/engine/opisanie-konstrukcii-generatora) | 55 Ah battery; 9402.3701 alternator, 80–90 A |
| [ZR – block height](https://www.zr.ru/content/articles/11112-vybiraj/) | 21114 block 197.1 mm from the bearing axis, 2.3 mm taller than the 2111 |
| [ZR – 16V alternator](https://www.zr.ru/archive/zr/2002/01/riemont-1) | on the 16V the intake manifold prevents lifting the alternator out upwards |
| [ZR – clutch](https://www.zr.ru/archive/zr/1999/03/zapchasti-1) | 2112 clutch the same size as 2110, 200 mm |
| [Nissens 623552](https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/radiator-engine-cooling-623552-nissens/p80768.html) | radiator core 560 × 340 × 34 mm, necks 32 mm |
| [AKOM 6CT-55](https://catalog.onliner.by/carbattery/akom/akom6ct55v/reviews) | 55 Ah battery 242 × 175 × 190 mm |

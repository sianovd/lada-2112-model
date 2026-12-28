# Sources of the Lada simulation

Car: VAZ-21122, engine VAZ-2111 (1499 cc, 8 valves), Bosch MP7.0 Euro 3. **No drive and no diagnostic log of this car has been measured.**
The simulation is a healthy car of this type according to catalogues and repair guides. "Estimate" means that no source was found.

## Catalogue data

| Item | Value used | Source |
|---|---|---|
| Power, torque | 57.2 kW at 5400, 115.7 Nm at 3000 (Euro 2: 56.4 kW) | [vazbook 2112](https://vazbook.ru/en/10/2112/main/service/tehnicheskie-harakteristiki-avtomobiley). Others: 56 kW at 5600 ([vazbook 2111](https://www.vazbook.ru/en/10/2110/main/tech/dvigatel-2111)), 106 Nm ([otoba](https://otoba.ru/dvigatel/vaz/2111.html)) |
| Torque curve | none found, only the peak points | shape comes out of the calculation |
| Bore, stroke, compression | 82 x 71 mm, 9.8 (also given as 9.9) | same pages |
| Mass, top speed, 0-100 km/h | 1040 kg kerb, 167 km/h, 12.5 s | vazbook 2112 |
| Second catalogue | 1020 kg, 170 km/h, 14 s, 10 / 5.7 / 7.3 l per 100 km | [auto-data](https://www.auto-data.net/en/lada-21122-1.5-i-78hp-13253) |
| Idle speed, firing order | 800-850 rpm, 1-3-4-2 | vazbook 2112 |

## Engine and injection

| Item | Value used | Source |
|---|---|---|
| Valve timing | 33/79 and 47/17 degrees, of the related 2108 engine | [vazbook 2109](https://www.vazbook.ru/en/09/2109/power/engine/mehanizm-gazoraspredeleniya-i-golovka-cilindrov); an owners' forum gives 0/36/30/2 for the 2111 (other lift limit) |
| Valve lift | 9.6 / 9.3 mm | [Za rulem 1999/05](https://www.zr.ru/archive/zr/1999/05/nie-pierieputai-dietali), [Za rulem](https://www.zr.ru/content/articles/11112-vybiraj/) |
| Valve heads | 37 / 31.5 mm (another source 36.8 / 29.4) | vazbook |
| Idle, warm | 760-840 rpm, 6.5-11.5 kg/h air, 20-55 valve steps, spark 8-15 degrees | [chiptuner, MP7.0](https://chiptuner.ru/content/typemp7/) |
| Injection time at idle | 3.2-4.0 ms in repair tables; chiptuner gives 1.4-2.2 ms, which fits half a dose twice per cycle | see above |
| Rail pressure at idle | 2.8-3.2 bar, 0.2-0.7 more without the vacuum hose | autosecret.net; Za rulem 2000/09; regulator difference of 3.5 bar assumed |
| Injector flow | about 131 cc/min (Bosch 0280150996; tables 126-138) | drive2.ru/l/9311377 |
| Control unit | 2111-1411020-50: Euro 3, two lambda probes, canister, cam sensor | [twokarburators](https://twokarburators.ru/ecu-vaz-2114/); injection for each cylinder separately is inferred from the cam sensor |
| Idle valve | 255 steps | Za rulem 2001/02 |
| Thermostat | opens at 87, full at 102 degrees C | Za rulem |
| Pistons and valves after a broken belt | usually do not touch, according to owners | drive2.ru/b/1291773, drive2.ru/b/3249066 |

## Drive, electricity, immobiliser

| Item | Value used | Source |
|---|---|---|
| Gears | 3.636, 1.95, 1.357, 0.941, 0.784, reverse 3.5 (also given as 3.53) | [vaz-rukovodstvo](https://vaz-rukovodstvo.ru/2110/3-210vaz.htm), ladaman.ru |
| Final drive | **3.7 assumed** (63/17); 3.9 also exists | [Za rulem 2008/01](https://www.zr.ru/archive/zr/2008/01/tielo-diesiatoie), Za rulem 1999/08 |
| Tyres | 175/70 R13 | auto-data |
| Alternator | 80 A (90 A also fitted), 13.2-14.7 V | vazbook, generator |
| Starter | 5702.3708, permanent magnets, planetary gear | vazbook, starter |
| Frontal area | 2.03 m2 | carspector (itself an estimate) |
| Immobiliser APS-4 | diagnostic line: control unit pin 55, plug pin 18, unit, plug pin 9, diagnostic socket pin 7 | `reference/immobiliser.md` |
| Brake hydraulics | master and rear cylinders 20.64 mm, front piston 48 mm, disc 239 mm, drum 200 mm, two diagonal circuits (front left with rear right) | `status/Chassis.md`, `status/Mechanisms.md` and the links there |
| Rear pressure regulator | worked by the left rear arm; gap 2.0-2.1 mm on the empty car, to be set again after other springs or lifting | [vazbook 2112](https://www.vazbook.ru/en/10/2112/chassis/brake/regulyator-davleniya-zhidkosti-v-zadnih-tormoznyh-mehanizmah); Za rulem 2000/04 |
| Handbrake | 2-4 clicks after adjustment, adjust from 6 | [vazbook 2112](https://www.vazbook.ru/en/10/2112/chassis/brake/stoyanochnyy-tormoz-regulirovka) |
| Bleeding order | rear right, front left, rear left, front right | [vazbook 2112](https://www.vazbook.ru/en/10/2112/chassis/brake/gidravlicheskiy-privod-tormozov-prokachka) |
| Steering | rack without assistance, 4 turns lock to lock | `status/Chassis.md` |
| Not fitted | power steering, air conditioning (`STATUS.md`), ABS (assumed: none in the parts or the brief) | |

## Estimates

Valve lift curve between the known points, burning speed, wall heat, friction, inertia, clutch, starter curve, cooling, oil pressure,
spark map, idle map, drag coefficient 0.335 (0.30-0.33 quoted for the 2110), fan on at 104 and off at 99 degrees C, tooth counts of the gears
(ratios fit the table), shaft positions in the gearbox.
Knocking is not calculated.

## Brakes, steering, suspension and the rest (`systems.js`)

Calculated: four tyres that share their grip between braking and cornering, differential, turning of the car, booster with its vacuum store,
master cylinder with two circuits, regulator, disc and drum temperatures, steering geometry, body on four springs with roll bar, oil pressure
with relief and filter bypass, gas past the pistons, tank vapour, heater, currents of lights, wipers and fan.
Places of the joints and movements of the parts: `MECHANISMS.json`. `LADA.plug.check(...)` in the page compares them with the points that
Blender calculated (within 0.02 mm; the float and the relief valve are driven by other quantities here).

Estimates: tyre grip 0.85 and stiffness, centre of gravity 0.52 m, springs 18 and 19 N/mm, dampers, roll bar, pedal ratio 3.6, 250 N of a full push,
booster gain 3.5 and size, pad friction 0.38, drum factor 2.0, **regulator: opens at 20 bar on the empty car and 40 bar later per 50 mm of
spring travel, above it 35 % of the rise**, handbrake 480 Nm per wheel, offset of the steering axis 15 mm, heat of the brakes, fluid that hoses
and calipers swallow, air flow of the heater, all currents. The model has room for 30 mm (front) and 20 mm (rear) of upward travel, so with a
load or on a bump the body is drawn a little higher than calculated. The rack of the model moves 62.5 mm each way, the real one probably more.
Hoses and handbrake cables do not bend. The driver does not steer against a pull. There is no rear wiper drive in the model.

`node simulation/scenario.js systems`: full pedal locks the front wheels before the rear ones; from 100 km/h with 60 % of the pedal 55.6 m and
7.1 m/s2; rear pressure 53 % of the front one empty, 83 % with 300 kg in the boot. No measured braking distance of this car was found.

## Result

`node simulation/calibrate.js full|idle|throttle|road`

| | Calculated | Catalogue or guide | |
|---|---|---|---|
| Power at 5400 rpm | 56.9 kW | 57.2 | tuned |
| Torque at 3000 rpm | 114.2 Nm (highest 115.9 at 3500) | 115.7 | tuned |
| Idle | 801 rpm, 7.7 kg/h, 32 steps, 11 degrees, 38 kPa | ranges above | tuned |
| Injection at idle, rail pressure | 4.1 ms, 2.87 bar | 3.2-4.0 ms, 2.8-3.2 bar | injection just above the range |
| Top speed | 173 km/h in 4th, 168 in 5th | 167 | not tuned |
| 60-100 km/h in 4th | 14.4 s driver alone, 15.4 s two people | 14.2 and 14.4 s measured on an 8-valve 2110 ([Za rulem](https://www.zr.ru/content/articles/10785-kak_popast_v_desatku/)) | not tuned |
| 0-100 km/h, test driver | 13.2 s driver alone, 14.0 s two people | 12.5 (factory), 14 | not tuned |
| 0-100 km/h, gentle automatic launch of the page | 15.0 s and 15.8 s | - | launch at about 1350 rpm, 0.55 s for a gear change |
| Consumption out of town (EUDC) | 5.9 l | 5.7 | not tuned |
| Consumption in town (ECE) | 8.6 l | 10 | not tuned, warm engine |
| 90 / 120 km/h | 5.7 / 7.5 l | - | |

The four turning wheels and their slip in `systems.js` added 0.2-0.3 s to these times. The page offers both launches ("Zkoušky").

The time to 100 km/h depended on the driving, not on the car: without launch and gear changes the car agrees with the measurement, so mass,
power and the final drive of 3.7 stay. With 3.9 the 60-100 time would be 13.0 s. The launch at 3500 rpm and 0.35 s for a gear change are estimates.

## Catalyst temperature

`node simulation/scenario.js catalyst` (settled values, degrees C)

| | Gas in the manifold | In front of the catalyst | Catalyst | Reaction heat |
|---|---|---|---|---|
| Idle | 636 | 436 | 408 | 0.6 kW |
| 90 km/h | 788 | 575 | 634 | 2.0 kW |
| 130 km/h | 847 | 677 | 734 | 6.0 kW |
| 160 km/h | 887 | 741 | 816 | 9.1 kW |
| Full throttle, 5th, 169 km/h | 903 | 761 | 759 | 3.1 kW |

At full throttle the mixture is rich (lambda 0.88), little oxygen is left and little burns in the catalyst, so it is cooler than at 160 km/h.
The heat of the reaction follows the oxygen and the unburnt gas that arrive. The loss on the way follows the length of the manifold and the
front pipe in the 3D model, the gas flow, the wind and radiation. **No measured temperature of this catalyst was found.** Estimates: inner
diameters, wall thickness, emissivity 0.8, share of the wind, oxygen (0.77 % by mass at lambda 1) and unburnt gas in the exhaust.

## Faults

Each fault changes a parameter in `engine.js`; texts in `faults.js`; tests in `node simulation/scenario.js faults`. No trouble codes are given.

| Fault | Source |
|---|---|
| Torn vacuum hose | unmetered air behind the air flow sensor: [Za rulem](https://www.zr.ru/content/articles/11668-levyj_vozduh/). In this model the hose also serves the fuel pressure regulator |
| Idle valve | [Za rulem](https://www.zr.ru/a/42851/): starts only with some throttle, clean it first |
| Crankshaft sensor | [Za rulem](https://www.zr.ru/content/articles/3980-polozhenije_obyazyvajet/): the engine stops at once |
| Pump, filter, main relay | checks: [Za rulem 2004/04](https://www.zr.ru/archive/zr/2004/04/a-iesli-zaglokh), relay circuit: 11668 above |
| Timing belt | pistons do not touch the valves according to owners (table above); no factory statement found |
| Immobiliser | `reference/immobiliser.md` |
| Rear regulator, handbrake, bleeding order | table above |
| Air in the fluid, seized caliper, burst hose | general repair practice, no separate source |
| Alternator, battery, ignition, clutch, fan, thermostat | general repair practice, no separate source |

Estimates: hole flow factor 0.7, pump curve (6.5 bar without flow, 23 g/s without pressure), battery resistance up to ten times the new value,
magnetic switch 8 V in and 5.5 V out, control unit needs 6.3 V, length and interval of the drop-outs (1 s every 9 s), clutch capacity.
Time is shortened in two places and the page says so: the alternator fault starts with an almost empty battery, heat runs 20 times faster in the
fan and thermostat faults.

## Export

Build the assembled car, then `blender -b <assembled file> --python simulation/export_model.py` and `node simulation/check.js`.
Colours are baked from the materials, so stickers and rust show. The bonnet, doors and tailgate open by the properties `opening_axis` and
`opening_angle_deg` of Body_L3. More systems plug in through `window.PLUGINS` (see page.js).
The check fails when a moving part, a pipe or a text is missing, or when the gear ratios of the model and of the calculation differ.

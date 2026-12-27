# Chassis (front axle, rear axle, brakes, steering, wheels) – level L2

Script `scripts/Chassis_L2.py` → `parts/Chassis_L2.blend`, previews
`renders/Chassis_L2.png` (from front left above), `renders/Chassis_L2_underside.png`
(from below) and `renders/Chassis_L2_handbrake.png` (left rear brake without drum and wheel,
view from outside). The older `Chassis_L1` remains for comparison. Status as of 2026-12-12.

The references are in `reference/Chassis.csv` (35 dimensions, each with a URL or calculation).
Measurements: `measurements/Chassis_L1/` (L1 against the same references) and `measurements/Chassis_L2/`.

| System | parts L1 → L2 | parts with reference | at L2 | dimensions OK before → after | mean \|difference\| before → after |
| --- | --- | --- | --- | --- | --- |
| Wheels | 8 → 8 | 3 | 8 | 3/3 → 3/3 | 0.0 → 0.0 % |
| Front axle | 33 → 34 | 5 | 5 | 2/5 → 5/5 | 5.4 → 1.0 % |
| Rear axle | 24 → 24 | 2 | 7 | 0/2 → 2/2 | 27.4 → 0.0 % |
| Brakes | 37 → 57 | 13 | 19 | 2/23 → 23/23 | 19.6 → 0.0 % |
| Steering | 15 → 15 | 2 | 3 | 0/2 → 2/2 | 17.2 → 0.3 % |
| **Total** | 117 → 138 | 25 | 42 | 7/35 → 35/35 | 16,2 → 0,2 % |

The "after" agreement is largely because L2 was built from these numbers; it only says
that the model matches the catalogue. Nothing has been measured on the actual car.

Nothing on the chassis has been measured on the actual car. **Parts that often fail have the
`faults` property**: typical faults and how they show. Uncertain things are marked "possibly" or
"estimate". Only parts whose size or layout was confirmed by a source have level 2; the position
of most parts remains an estimate based on the design of the 2108–2112 family.

Colours: each system has its own colour (`common.SYSTEMS`). In addition the springs are **yellow-green**,
rubber, pads and linings **black**, brake pipes **orange**, handbrake cables
**yellow**, the small drum springs **blue**, the lever, spreader
strut, pistons and shoe webs **light steel**, wheel rims **grey**.

## Established from sources

- **The rear brake pressure regulator is on the LEFT** at the rear under the floor, on a body
  bracket with two bolts ([autosecret.net – text of the 2110/2111/2112 manual](https://autosecret.net/tuning/vaz-servis/193-automobil-vaz/vaz-2110-2111-2112/23-2110-2111-2112)).
  It is operated by a spring lever and a shackle to a bracket on the rear axle **arm**
  ([carmanuals.ru 2110](https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema)).
  4 pipes run into the regulator (2 from the master cylinder, 2 to the wheel cylinders); fluid runs out of the
  inspection hole with a plug when the seal rings leak ([vazbook 2112](https://www.vazbook.ru/en/10/2112/chassis/brake/regulyator-davleniya-zhidkosti-v-zadnih-tormoznyh-mehanizmah-snyatie)).
- **There is no front subframe, but there is a crossmember** ("поперечина передней подвески"): it carries
  the front ends of the trailing struts and the lower engine link, and is held to the body by 4 bolts into
  the side members and 2 front brackets ([vazbook 2110](https://www.vazbook.ru/en/10/2110/chassis/suspension/poperechina-peredney-podveski-snyatie-ustanovka-zamena)).
  The lower arms are on the body. New object `Front_axle_crossmember` (shape and
  position estimated).
- **Front disc**: for R14 wheels ventilated **260 × 20**, height 41 (Brembo 09.8903.14);
  for R13 it would be 239 × 20 (09.8894.14) with a different caliper carrier
  ([Brembo, LADA 112 1.5 16V](https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1)).
  L1 had 239. The car has R14 tyres, so the model has 260 – **verify on the car by measuring the disc**.
- **Handbrake**: lever → adjusting rod → equaliser → **two** cables → lever on the
  rear shoe → spreader strut. The self-adjuster is **inside the wheel cylinder** (split
  ring on the piston), not a separate lever. A correctly adjusted handbrake holds at **2–4 clicks**
  ([vazbook 2110](https://www.vazbook.ru/en/10/2110/chassis/brake/tormoznaya-sistema-ustroystvo-i-opisanie), carmanuals.ru).
- **Steering**: the intermediate shaft is joined to the pinion by a **flexible rubber coupling**, not by a
  universal joint; the universal joint is only at the top by the column ([vazbook 2110](https://www.vazbook.ru/en/10/2110/chassis/steering/rulevoe-upravlenie-ustroystvo-i-opisanie)).
  Rack without power steering: 4 turns of the steering wheel lock to lock, variable ratio
  ([zr.ru](https://www.zr.ru/content/articles/10516-s_oblegchenijem/)).
- **The anti-roll bar** is connected to the arms by link rods (vazbook), diameter 18 mm.
- **Rear track 1380** (Wikipedia); auto.mail.ru gives 1370 for the 1.5 16V – a conflict, the model
  keeps 1380 (interface of the other groups).
- **Ground clearance 160 mm** (Wikipedia, auto.mail.ru) – belongs to the whole car, not the chassis; not measured.

## Raised rear

The model is at the standard height, as requested. How the rear of the 2110–2112 is usually raised:

- **Spacers between the lower eye of the rear damper and the eye on the axle** (+40 or
  +55 mm depending on which way they are turned). On the 2108–2112 the spring sits on the damper, so the whole
  damper + spring unit is raised ([Za rulem 2000/04, VAZ-2111](https://www.zr.ru/archive/zr/2000/04/dovodim-do-uma)).
- Longer springs (e.g. from the 2111 or Priora) or "domki" / shims under the springs
  (drive2, owners' experience – a weaker source).

The same article says that raising the rear changes three things: **the brake regulator setting**,
**the headlamp tilt** (a raised rear tips the car nose down, so the lights then aim lower –
correct with the leveller or by adjusting the headlamps) and **the front wheel caster**
(the car then holds its course worse; restored with shims at the struts).

## Wheels (8 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Tyres ×4 (`Tyre_FL` …) | L2 | 175/65 R14 (vehicle size), position = ½ track 1410/1380 (Wikipedia) | cy 0 → 0 mm | tread, lettering |
| Steel wheel rim ×4 (`Wheel_rim_FL` …) | L2 | 14×5 ET35, 4×98, DIA 58.6, M12×1.25 bolt ([tirewheelguide](https://tirewheelguide.com/sizes/vaz/2112/2002/)) | (mounting face via the hub flange) | **newly pressed centre** (mounting surface recessed so that the caliper fits); shape of the pressing, tyre valve and wheel bolts estimated/missing |

## Front axle (34 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Spring ×2 | L2 | 2112-2902712: free length 392, Ø 152, wire 13.25 ([spareto TRW JCS731](https://spareto.com/products/trw-coil-spring/jcs731)); under 325 kgf ≥ 201 mm (zr.ru) | Ø −1 → 0 mm | number of coils; compressed to ~218 mm in the car (estimate) |
| Strut body, piston rod, spring seat ×2 | L1 | vazbook layout | — | strut length without a source. **Moved**: lower end of the strut axis 25 mm inwards (the body otherwise sat inside the tyre), spring seat above the tyre (from 0.60), top mount higher (z ≈ 0.83–0.86). Caster is not in the model |
| Top mount ×2 | L1 | vazbook: 3 nuts to the body | — | bearing, nuts |
| Steering knuckle ×2 | L1 | vazbook: 2 bolts to the strut, upper one eccentric = camber | — | a block; narrowed (y 0.632–0.675) so as not to collide with the outer driveshaft joint (Powertrain) – there is now a visible gap between the strut and the knuckle |
| Hub ×2 | L1 | vazbook: double-row bearing, 2 circlips | — | bearing, nuts |
| Hub flange ×2 | L2 | mounting face = 1410/2 + ET35 | ymax −5 → 0 mm | — |
| Steering arm, ball joint ×2 | L1 | vazbook | — | shape |
| Lower arm, mount ×2 | L1 | estimate | — | bushing, pressing |
| Trailing strut ×2 | L1 | vazbook: bushing at the rear, bushes in the crossmember at the front, caster by shims | — | shims; front end moved into the crossmember (x 0.40) |
| Strut mount ×2 | L1 | vazbook (crossmember eye) | — | — |
| **Front axle crossmember** (`Front_axle_crossmember`, new) | L1 | vazbook: it exists, what it carries, how it is bolted on | — | dimensions and shape without a source |
| Anti-roll bar | L2 | Ø 18 ([drive2](https://www.drive2.ru/o/b/745455415688453154/)); link rods to the arms (vazbook) | Ø +4.5 → −0.9 mm | route estimated, moved back behind the crossmember (x ≤ 0.37) |
| Anti-roll bar link ×2, bushes ×2 | L1 | vazbook (links confirmed) | — | — |

## Rear axle (24 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Spring ×2 | L2 | free length 420, Ø 108, wire 11 ([spareto KYB RA5649](https://spareto.com/products/kyb-coil-spring/ra5649)); under 325 kgf ≥ 233 mm | Ø +29.6 → 0 mm | number of coils; raised rear |
| Damper + piston rod ×2 | L2 | 2110-2915004: length 374–590, body 35, piston rod 15.8, pin at the top, eye at the bottom ([spareto Monroe 26529](https://spareto.com/products/monroe-shock-absorber/26529)) | eye–pin length in the model 471 (within range) | damper tilt (vertical in the longitudinal direction in the model) |
| Trailing arm ×2 | L1 | estimate | — | end of the arm moved inwards (y 0.59) so as not to collide with the tyre; flange reinforced |
| Arm flange, hub spindle ×2 | L1 | estimate | — | bearing and nuts |
| Bushing, arm mount ×2 | L1 | estimate | — | — |
| Torsion beam | L1 | estimate | — | section; the tank (Powertrain L2) ends 33 mm ahead of it |
| Top mount, spring seat, damper bracket ×2 | L1 | estimate | — | — |
| Regulator bracket (`Mount_regulator_on_beam`) | L2 | carmanuals: shackle to the **arm** bracket | — | object moved from the beam to the left arm, name kept |

## Brakes (57 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Front disc ×2 | L2 | 260 × 20, height 41, min. 18, ventilated (Brembo 09.8903.14) | Ø −21 → 0, height +19 → 0 mm | **new: 32 vanes** between two friction rings; verify R13/R14 on the car |
| Pads ×4 | L2 | 104 × 62 × 17, acoustic wear indicator (Brembo P 41 004) | thickness −7 → 0 mm | — |
| Caliper, carrier ×2 | L1 | Lucas, 1 piston 48 mm (Brembo F 41 004) | — | piston and guide pins are not separate; position behind the axis estimated |
| Front hose ×2 | L1 | length 285 (Brembo T 41 005) | — | route estimated |
| Rear drum ×2 | L2 | inner 200 (max. 201.5), friction surface 50, outer 256, height 67.5 ([spareto A.B.S. 2442-S](https://spareto.com/products/ab-s-brake-drum/2442-s), Brembo 14.7079.10) | Ø −26 → 0, height +27.5 → 0 mm | ribbing |
| Brake shoes ×4 | L2 | 200 × 41 ([spareto ATE](https://spareto.com/products/ate-brake-shoe-set/03-0137-0231-2)) | width −3 → 0 mm | **layout corrected**: in L1 the shoes were top and bottom, correctly they are front and rear (wheel cylinder at the top, anchor at the bottom); now with a web |
| Wheel cylinder ×2 | L2 | piston 20.64 (Brembo A 12 107), self-adjuster in the piston | — | — |
| **Wheel cylinder pistons with self-adjuster ×4** (new) | L2 | carmanuals: split ring, clearance 1.25–1.65 mm | — | the ring inside is not drawn |
| **Handbrake lever on the rear shoe ×2** (`Lever_handbrake_RL/RR`, new) | L1 | vazbook 2110/2115, carmanuals | — | dimensions and side relative to the web estimated |
| **Spreader strut ×2** (new) | L1 | ibid. | — | dimensions estimated |
| **Upper and lower return spring ×4** (new) | L1 | ibid. | — | — |
| **Hold-down springs ×4, shoe anchor ×2** (new) | L1 | vazbook 2115 | — | — |
| **Cable end in the drum ×2** (`End_cable_RL/RR`, new) | L1 | ibid. | — | position of the passage through the backplate estimated |
| Backplate ×2 | L1 | estimate | — | moved with the new drum plane |
| Booster, reservoir | L1 | vazbook: vacuum from the intake through a check valve | — | **booster diameter without a source** |
| Master cylinder | L2 | 179 mm, piston 20.6, bolt spacing 90 ([spareto A.B.S. 1069](https://spareto.com/products/ab-s-brake-master-cylinder/1069)) | length −19 → 0 mm | — |
| Pipes (2 to the front, 2 to the rear, 2 from the regulator) | L1 | diagonal split (vazbook); route estimated | — | rear pipes rerouted: down between the rack and the bulkhead, under the floor z = 0.17, under the tank and under the beam to the regulator |
| Pressure regulator + spring lever | L1 | **left side verified** (autosecret, carmanuals); position estimated (x −2.24, behind the beam) | — | the 2.0–2.1 mm setting is from the 2108 manual |
| Rod, equaliser, 2 cables | L1 | vazbook: rod, equaliser, 2 cables, 2–4 clicks | — | **2110 cable length without a source** (Za rulem gives 1623/1365 mm only for one 2108 cable); cables routed under the tank |

### What the model of the handbrake mechanism shows

The cable pulls the lower eye of the lever. The lever turns around the pin at the top of the web of the rear shoe,
pushes the front shoe via the spreader strut and itself pushes the rear shoe against the drum. The return
springs pull the shoes back after release. This is what can seize or fail (from the
most common, according to `faults`):

1. **cable in its outer sheath** – mainly at the arm and in the grommet through the backplate (the handbrake does not hold, or the wheel
   stays partly braked);
2. **lever pin in the shoe web** or a split pin that has dropped out;
3. **wheel cylinder pistons with self-adjuster** – when rusted, the shoes do not take up and the handbrake
   needs more and more clicks;
4. **adjusting nut on the equaliser** – rusted, cannot be tightened;
5. broken **return springs** or a badly fitted **spreader strut/lever** after replacing
   the shoes; linings greasy from a leaking wheel cylinder.

Quick test: how many clicks the lever makes before the car holds on a hill. 2–4 is fine;
more = stretched cables or shoes not taken up; lever with no resistance = snapped cable/rod.

## Steering (15 objects)

| Part | Level | Based on | Deviation before → after | What is missing |
| --- | --- | --- | --- | --- |
| Rack housing, clips ×2, carrier, bellows | L1 | vazbook: 2 rubber supports, 2 clamps, rods in the middle via a bushing | — | housing length and rack travel without a source |
| Tie rod ×2 | L2 | 430 mm, 2110-3414059 ([spareto A.B.S. 250076](https://spareto.com/products/ab-s-tie-rod-axle-joint/250076)) | +73.9 → −1.3 mm | whether 430 includes the rod end – probably not |
| Rod end, ball joint ×2 | L1 | vazbook: threaded sleeve = toe-in | — | rod end length estimated |
| Pinion | L1 | estimate | — | — |
| Intermediate shaft, upper universal joint | L1 | vazbook | — | — |
| `Universal_joint_steering_lower` | L2 | vazbook: it is a **flexible rubber coupling** | — | object name kept for continuity |

## Without reference

Parts for which I found no source with a dimension (no row in `reference/Chassis.csv`):

- length of the front strut and damper insert (OE 2110-2905002), top mount position;
- vacuum booster diameter (2110-3510010);
- length of the 2110 handbrake cables (2110-3508180);
- rack housing length, tie rod end length, ratio in figures;
- lower arm, steering knuckle, hub and bearing, ball joint, bushes, crossmember (existence only);
- rear arm, beam, bushings, regulator position (side yes, coordinates no);
- front and rear hoses: the lengths are known (285, 310), but the model measures the bounding box, not the length;
- driveshafts and joints belong to the Powertrain group.

## Interfaces and collisions (check against `Body_L2` and `Powertrain_L2`)

- **Front axle crossmember × exhaust manifold pipe** (`Front_pipe_Y_pipe`, Powertrain) – the pipe passes through
  the region x 0.39–0.44, z 0.19–0.24. Unresolved: the crossmember position is an estimate, so is the pipe.
- **Powertrain has no lower engine link to the crossmember** (vazbook: the lower link of the power unit is
  bolted to the crossmember). The Powertrain model only has the rear mount at x ≈ 0.
- **Steering intermediate shaft × engine bay wall** – the real shaft passes through the bulkhead
  (grommet); the wall is a solid plate in the model. At the column (−0.52; 0.37; 0.64) the parts
  touch deliberately.
- **The front top mounts are higher** (z ≈ 0.83–0.86 instead of 0.78) so that the 152 mm spring fits
  above the tyre – the damper towers in Body should match.
- The outer driveshaft joints (Powertrain) intruded into the steering knuckle; I narrowed the knuckle, the joints
  stayed.
- The tank (Powertrain L2) reaches x −2.03; the brake pipes and cables run under it (z ≤ 0.20).
- Wheel centres, tracks, start of the handbrake rod (−1.20; 0; 0.36) and end of the intermediate shaft
  are unchanged.

## To be finished in L3

1. Measure on the car: front disc diameter (239/260), rear track, and what the rear is raised
   with (spacers under the damper eye, or springs); then raise the model and readjust
   the regulator spring lever.
2. Photo from below: position of the regulator, crossmember, tank, routing of pipes and cables.
3. Shape of the pressings: lower arm, steering knuckle with lugs, crossmember, rear arm with brace.
4. Handbrake: actual dimensions of the lever and strut, side of the lever relative to the web, cable
   grommet; adjustment procedure with the nuts on the equaliser.
5. Caliper with piston and guide pins, wheel bolts, tyre valve, hub nuts and bearings.
6. Strut caster and rear damper tilt from the drawing.

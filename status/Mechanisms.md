# Mechanisms (working insides) – level L3

Script `scripts/Mechanisms_L3.py` → `parts/Mechanisms_L3.blend` (add-on, 119 parts, 127 200 triangles; 37 of them replace parts of
Chassis_L3, Bay_L3, Interior_L3 and Powertrain_L3 with 48 400 triangles, so the car grows by about 79 000) and
`simulation/MECHANISMS.json` (106 movers). Options: `contract`, `save`, `check`, `renders`, `group=brakes,...`, `out=DIR`.
The surroundings are read from `lada2112.blend`; parts of an earlier run in it are swapped for the originals first.

Pictures `renders/Mechanisms_L3_brakes.png`, `_steering`, `_suspension`, `_fluids`, `_electrics`: housings cut open, several positions.

**Nothing here has been measured on the car.** The order and working of the parts come from the repair manuals linked in the
`source` of every part; lengths, inner diameters and places are estimates that fit the outer parts, unless listed as sourced.

| Group | What moves | Sourced numbers |
| --- | --- | --- |
| Brakes | pedal, push rod, booster valve, body and diaphragm, both master pistons with springs, floating calipers and pistons, wheel cylinders with split rings, shoes, handbrake lever, equaliser, drum lever and strut, pressure regulator with its lever | pistons 20.64 and 48 mm, split ring play 1.25–1.65 mm, regulator gaps H 1.3–1.7 and K 1.6–2.4 mm, layout |
| Steering | column, universal joint, pinion, rack, bellows, tie rods, wheels, driveshafts | layout only |
| Suspension | arms, struts, springs, piston rods, anti-roll bar, tension struts, rear arms, beam, dampers | layout only |
| Oil and fuel | relief valve, bypass valve of the filter, fuel pump rotor, level float | relief valve 4.5 kgf/cm², spring 44.72 / 31.7 mm |
| Electrics, heater | starter with planetary gear, fork, relay; alternator; wiper motor and linkage; fan and flap; horn; washer pump | starter pinion 9 teeth (catalogue entries), layout of starter, alternator, wiper; heater without a tap |

## Differences from the older parts

- **Pinion of the rack:** Chassis_L3 had it behind the rack; a left turn would have steered right. It now stands in front of and above it.
- **Starter:** moved 40 mm forward, 10 mm down (old place was an estimate); before, its pinion could not reach the ring gear. The clutch
  housing got a hole for its nose.
- **Oil filter, brake booster, master cylinder, calipers, dampers, column, alternator** are hollow now; the outside is unchanged.
- **Wiper spindles** stand under the arms of Body_L3; the linkage of Bay_L3 missed them by 40 and 65 mm.

## Checks

`check` moves everything through 27 poses and lists parts that touch and did not at rest. Left as they are:

- the upper end of the starter fork cuts 5 mm into the edge of the gearbox flange: the flange needs a notch (Internals_L3 / Powertrain_L3);
- port of the brake fluid reservoir 1.3 mm inside the bore of the master cylinder;
- brake hoses, handbrake cables and rear pipes do not bend, so they cut into their neighbours by up to 9 mm when the suspension or
  steering moves; the inner boots of the driveshafts likewise;
- at full droop and full lock at once the front tyre touches the tension strut (4 mm) and the right steering arm the side member (2 mm);
- the tail of the right wiper blade passes 3 mm through the bonnet seal at mid stroke; the blades stay within about 12 mm of the glass;
- pads and shoes enter disc and drum when worn, unless the lining is made thinner (see `lining_plane_y` in the JSON).

## Limits and open points

- Rack travel 62.5 mm each way (wheels 25–27°): more would hit the left inner wing of the model. The real travel is probably about 72 mm (not confirmed).
- Wheel travel upwards only 30 mm front and 20 mm rear: then the tyres touch the arches of the model. The real car has more.
- Brake pedal: the pin of the push rod is only 30 mm from the pivot (Interior_L3), so the stroke of the pistons is 6 mm.
- The webs of the rear shoes stand 14 mm outside the axis of the wheel cylinder, and the lower support is 17 mm away from them (Chassis_L3).
- Gears of the oil pump in Internals_L3 (58 mm, 5.6 mm thick) do not match the manual (75 mm seat, at least 7.4 mm); not changed here.
- Heater, horn, washer pump and wiper motor: place and shape are free estimates. Look at them on the car first.

# Immobiliser: how to get diagnostics working

VAZ-21122, engine 2111 (8 valves), ECU Bosch MP7.0, Euro 3, immobiliser APS-4. This guide is for the car's owner.
All sources and pin tables are in [reference/immobiliser.md](reference/immobiliser.md). The 3D version is `immobiliser_repair.blend`
(press Space: every step has its own camera and caption; the scene "Schematic" is the wiring diagram).

**Nothing here has been checked on the real car yet.** What is certain and what is not is listed [near the end](#what-is-certain-and-what-is-not).

## In one minute

The diagnostic line (K-line) does not go straight from the socket to the engine computer (ECU). It passes **through the immobiliser unit**.

![Wiring](renders/Immobiliser_40_schematic.png)

- Unit unplugged and nothing in its place: the line is cut. The engine can run, but the reader gets no answer.
- Cure: a short wire, the **bridge**, between contacts **9 and 18** of the immobiliser plug.
- The bridge goes into the **immobiliser plug**, not into the diagnostic socket.
- If the engine runs with the unit unplugged, the ECU does not ask for it. No chip has to be reprogrammed.

![Overview](renders/Immobiliser_00_overview.png)

## Warnings

1. **Battery minus off** before you pull or push the immobiliser plug or the ECU plug. Ignition off is not enough.
2. **Never put voltage on pin 11 of the diagnostic socket.** It feeds the fuel pump.
3. **Do not plug in an old or unknown immobiliser unit "to try it".** It can teach itself to the ECU, and then the engine will not start without it.
4. **Read and write down the fault codes before you clear them.**
5. **Go by pin position, never by wire colour.** There are two yellow/red wires in the Euro 3 loom, and published diagrams even swap the colours of 9 and 18.
6. **Know which side of the plug you look at.** Left and right swap between the wire side and the contact side.
7. Contact 6 of the immobiliser plug always has +12 V, and the ground, 16, is right opposite it in the other row. A probe or wire across the two is a short circuit.
8. **Disconnecting the battery can erase stored fault codes.** Once the bridge is in, drive the car before you read them, and leave the battery connected until you have.

## Which case is yours?

| What you see | What it means | What to do |
| --- | --- | --- |
| Reader does not even light up | no +12 V or no ground at the socket | [check 1](#first-the-cheap-checks), then the fuses |
| Engine runs, no answer, unit **missing or unplugged**, no bridge | the line is cut at the plug | steps 1-4, 8, 8b, 9, 10, 11, 12 |
| Engine runs, no answer, **bridge already there** | bad contact, wrong contacts, or a break elsewhere | steps 8, 10, 11, then 10b |
| Engine runs, no answer, unit **still plugged in** | the unit may be breaking the line | the [start test](#start-test-only-if-the-unit-is-plugged-in), then the bridge |
| Engine **does not start**, LED flashes | the ECU may be taught and is waiting for the unit | no bridge yet; see [Repairing the unit](#repairing-the-unit-itself) |

## First: the cheap checks

No screws, about 10 minutes.

1. Battery at rest: at least 12.4 V.
2. Find the diagnostic socket: 16 positions (OBD-II), on a metal bracket at the right under the steering wheel. The owner's photos of this car show it.
3. Multimeter on volts, black probe on pin 4 or 5: pin **16 must show battery voltage** ([picture 11](#step-11-battery-on-check-the-diagnostic-socket)). If it shows 0 V, repair the supply first.
4. Ignition on, reader unplugged, pin **7** to ground: near battery voltage, about 10-14 V (forum figures, no factory value found). About 0 V fits a cut line or an ECU without supply. A value in between proves nothing by itself.
5. Try the reader with software that knows **Bosch MP7.0 Euro 3**. A generic OBD app that stays silent proves nothing.
6. Watch the round indicator on the dash after ignition on and note how it flashes ([table](#what-the-indicator-led-says)).

Only when 16, 4 and 5 are good and there is still no answer, open the console.

## Step by step

Tools: Phillips and flat screwdriver, 10 mm spanner, multimeter with thin probes, torch, phone for photos.
For the bridge: 10 cm of insulated wire, two male terminals that fit the contacts, insulating tape or heat-shrink.

### Step 1: battery minus off

![1](renders/Immobiliser_01_battery_off.png)

### Step 2: find the console

![2](renders/Immobiliser_02_locate.png)

### Step 3: three screws of the right side trim

![3](renders/Immobiliser_03_right_screws_out.png)

### Step 4: trim off

![4](renders/Immobiliser_04_right_trim_off.png)

### Step 5: left trim, only if you need more room

![5](renders/Immobiliser_05_left_trim_off.png)

### Step 6: look before you touch

![6](renders/Immobiliser_06_look_first.png)

Take photos, then answer three questions:

- Is the unit there?
- Is its plug on it, or hanging loose?
- Is there already a wire between two contacts, or two wires cut and joined near the plug?

White or green deposits mean that water or coolant got in. Clean and dry the plugs first, and find the leak.

#### Start test, only if the unit is plugged in

1. Battery off, unplug the unit (step 7), tape over the loose plug (contact 6 is live), battery on. Keep the unit.
2. Try to start the engine.
3. **It starts and keeps running:** the ECU does not need the unit. Battery off again, go on with step 8.
4. **It does not start:** battery off, plug the **same** unit back in and stop. The ECU is taught; a bridge alone will not help.

This is the only case in which a unit goes back in: the same one, straight away.

### Step 7: unplug the immobiliser

![7](renders/Immobiliser_07_unplug_immobiliser.png)

### Step 8: count the contacts

![8](renders/Immobiliser_08_count_pins.png)

The same plug from both sides. Compare it with yours before you go on.

![Pin-out](renders/Immobiliser_30_pinout_immobiliser_plug.png)

Count from the latch: its row is 1-10. **Latch up, looking into the contacts: 10 is at the right. Latch up, looking at the wires: 10 is at the left.**
The pictures show large moulded numbers; the source photos show none, so do not rely on finding them.

Self-check on the wire side: 1 and 11 (usually blue and white) sit alone at one end; 9 and 18 are near the **other** end.

### Step 8b: prove contact 9 before you fit the bridge

![8b](renders/Immobiliser_08b_prove_contact_9.png)

Battery off, no bridge yet: 9 to OBD 7 about 0 ohm, 16 to body about 0 ohm, and neither 9 nor 18 connected to 6. If this does not fit, you are counting from the wrong end.

### Step 9: fit the bridge

![9](renders/Immobiliser_09_bridge_9_18.png)

- The terminals must sit firmly and must not touch their neighbours. Do not force thick wire in, it spreads the contacts.
- Lasting version, once it works: cut wires 9 and 18 a few centimetres from the plug, solder the two **loom** ends together, heat-shrink.

### Step 10: measure again with the bridge

Battery still off. 9 to OBD 7 was proved in step 8b; now measure from 18 to OBD 7 with the bridge fitted.

![10](renders/Immobiliser_10_measure_line.png)

### Step 10b: only if there is still no answer

![10b](renders/Immobiliser_10b_measure_to_ecu.png)

![ECU plug](renders/Immobiliser_31_pinout_ecu_plug.png)

The layout in this picture is confirmed by a photo of such a plug. Contacts facing you, long row (1-19) up: cable and metal clip at the right, 55 at the bottom **left**, at the end away from the cable.
A drawing often copied on the web has its "cable side" and "contact side" labels swapped; do not use it.

### Step 11: battery on, check the diagnostic socket

Every plug back on, except the immobiliser. Tape its plug first, then connect the battery.

![11](renders/Immobiliser_11_voltages.png)

### Step 12: connect the reader

![12](renders/Immobiliser_12_connect_reader.png)

Free programs named for MP7.0 Euro 3 with a K-line (KKL) adapter: ICD 1.2.0.1 and Stevaz (one source, not tried).

### Step 13: ECU out, only if needed

Not needed for diagnostics.

![13](renders/Immobiliser_13_ecu_removal.png)

### Step 14: refit

![14](renders/Immobiliser_14_refit.png)

Without the unit the delayed interior light is lost. Check that the light still works with the doors.

## Measurements

**Resistance: battery disconnected.**

| From | To | Good | If not |
| --- | --- | --- | --- |
| immobiliser plug 9 | OBD 7 | about 0 ohm | wire to the socket broken, or wrong contact |
| immobiliser plug 18 | ECU plug 55 (plug off) | about 0 ohm | wire to the ECU broken |
| ECU plug 55 (plug off) | OBD 7, bridge fitted | about 0-1 ohm | bridge has bad contact |
| ECU plug 55 (plug off) | body, and immobiliser plug 6 | no connection | short circuit, do not connect the battery |
| immobiliser plug 16 | body | about 0 ohm | bad ground |
| ECU plug 14, 19, 24 (plug off) | body | about 0 ohm | clean the ground points |
| OBD 4 and 5 | body | about 0 ohm | repair the ground |

**Voltage: battery connected, black probe on ground.**

| Red probe on | Ignition off | Ignition on | If not |
| --- | --- | --- | --- |
| OBD 16 | 12 V | 12 V | fuse or wire of the socket |
| OBD 7, bridge fitted, ECU plugged in | - | about 10-14 V | 0 V: line open, or ECU without supply (fuses F1, F2, main relay) |
| immobiliser plug 6 (black probe on the body, not on 16) | 12 V | 12 V | fuse or wire |
| immobiliser plug 20 | 0 V | 12 V | ignition feed |
| immobiliser plug 10 | 12 V door shut, 0 V open | same | driver's door switch |

"12 V" means battery voltage, usually 12-12.8 V with the engine off.

**All good and still no answer?** Check in this order: ignition on, right software, another adapter, ECU fuses and main relay, corrosion in the ECU plug. The last test is the adapter straight on ECU pin 55, best left to a workshop.

The whole line, with everything else removed:

![K-line](renders/Immobiliser_20_kline_path.png)

## Repairing the unit itself

**You do not need this for diagnostics.** If the engine runs without the unit, leave it out.

![Exploded view](renders/Immobiliser_21_exploded.png)

| Option | When | Risk |
| --- | --- | --- |
| Leave it out, fit the bridge | the engine runs without the unit | no immobiliser; interior light delay lost |
| Clean the plug, resolder the 20-pin header | it works only now and then | low. That cracked joints are the cause is an assumption |
| Teach the keys again | the ECU is taught and you have **its own red key** | a mistake can leave the car not starting; use a healthy battery |
| Fit a **clean** unit and teach it with the old red key | the unit is dead, the ECU taught | a used unit with foreign codes can block the car |
| Have the ECU memory cleared, then bridge | the ECU is taught, red key or unit lost | workshop job; insist on a copy of the original memory |

The teaching sequence is in [reference/immobiliser.md](reference/immobiliser.md), section 5 D. Teaching ties the engine to the keys, so do not do it just to get diagnostics.

![Inside the unit](renders/Immobiliser_22_unit_opened.png)

![Inside the ECU](renders/Immobiliser_23_ecu_opened.png)

### What the indicator LED says

| LED with ignition on | Meaning |
| --- | --- |
| dark, unit unplugged | normal |
| lit all the time | unit never activated |
| lit for 20 s, then off | ECU not taught |
| 1 flash per second for 20 s | no link between unit and ECU, or the ECU is taught and the unit is not |
| 2 flashes per second | waiting for a black key |
| 5 flashes per second for 20 s | fault inside the unit |

## What is certain and what is not

| Statement | How sure |
| --- | --- |
| K-line runs ECU 55 - plug 18, plug 9 - OBD 7; the bridge is 9-18 | several independent sources |
| Numbering of the plug and its mirror view | official instruction for the numbers; photos of both sides for left and right |
| Numbers moulded on the immobiliser plug | **not seen** in any photo |
| An untaught ECU runs without the unit | official instruction and a chip-tuning site |
| Order from top to bottom: unit, ECU, relays | one or two sources, not this car |
| Three screws on the right, two on the left | one manual |
| Wire colours | drawn for a sister model; **may differ** |
| 16-position OBD-II socket on a metal bracket, right under the steering wheel | **confirmed for this car** by the owner's photos |
| Its pins: 7 = K-line, 16 = +12 V, 4 and 5 = ground, 11 = pump | diagrams, **not measured on this car** |
| 8 mm nuts of the unit | taken from another Lada model |
| Which end of the ECU plug pin 1 is at | the cable end: a labelled photo and an Audi drawing of the same plug type |
| 10-14 V on OBD 7 | forum figures only |
| Battery off erases fault codes | general repair advice, not a factory document |
| Heater leak onto the electronics | assumption, but worth a look |
| Sizes, console shape, routing of wires, chip positions | estimates for the model |

## Please photograph

With these the model and this guide can be corrected:

1. Diagnostic socket from the front.
2. Console open from the passenger side, before touching anything.
3. Immobiliser plug: wire side and contact side, latch visible, numbers sharp.
4. Label of the ECU and text on the immobiliser unit.
5. ECU plug with its moulded numbers, once it is off.
6. Relay block with the fuse ratings readable.
7. Unit, plug and ECU next to a ruler.
8. The reader's screen with all fault codes.

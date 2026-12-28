# APS-4 immobiliser and the diagnostic K-line (VAZ-21122, 2111 engine, Bosch MP7.0, Euro 3)

Web research, 27 Dec 2026. For the owner's own car. Nothing here has been checked on the car yet.

Confidence: **C** = confirmed by 2+ sources, **S** = single source, **I** = inference (mine).
"Euro-2 diagram" / "Euro-3 diagram" = [W2] / [W3]; full links at the end.

## 0. The answer in short

1. The K-line is **not one wire**. It runs ECU pin **55** -> immobiliser plug pin **18** | immobiliser plug pin **9** -> diagnostic socket (OBD pin **7**). The unit itself joins 9 and 18. (**C** [T] [W2] [W3])
2. Unit unplugged or removed without a bridge = no diagnostics, although the engine runs. This fits the history of this car exactly. (**C** for the mechanism [N] [CV]; **I** for this car)
3. Fix: unplug the unit, bridge **9 to 18 in the harness plug** (not in the diagnostic socket). (**C** [D1] [CV] [NL] [N])
4. A "clean" ECU lets the engine start with no immobiliser. A "taught" ECU does not. (**C**, official document [T], [CH], [CV]) So if the unit really is unplugged and the car starts, the ECU is clean, and **no EEPROM work is needed**. (**I**)
5. Do not fit an old unit back "to try it". A taught unit can write itself into the ECU again, and the car then stops starting. (**C** [D1] [CH]; [CH] calls it extremely rare and limited to early APS-4 units)

## 1. How the system works

| Item | Fact | Conf. |
| --- | --- | --- |
| Parts | control unit; status indicator on the dash (LED + reading coil in one round part); 2 black working keys; 1 red teaching key; buzzer inside the unit | **C** [T] [CV] |
| Exchange | At ignition-on the ECU asks the unit over the K-line (55 -> 18). The unit returns a code password, the ECU compares it with its memory and allows or refuses running | **C** [T] [ZR] |
| W-line | Not used with APS-4 on the 55-pin ECUs. The W-line belongs to APS-6 with later 81-pin ECUs (unit pin 18 -> ECU pin 71) | **S** [DA]; first half **I** from [T] |
| What is blocked | Fuel pump and ignition, by the ECU itself. No separate relay in the starter circuit | **C** [P1] [CV] |
| Clean state | Factory state of both unit and ECU. Start allowed regardless of the unit | **C** official [T] p. 2, [CH] |
| Taught state | Start only with the right password from the unit. Unplugged unit = no start until the ECU memory is cleared | **C** [T] [CH] |
| Reading a key | Hold it to the indicator, max. 10 mm | **S** official [T] |
| Interior light | The unit also delays the interior light (12 s after the doors close), through pin 10 | **C** [T] [ZR] |
| Known weakness | Codes lost by a flat battery, by plugging in a scan tool with ignition on, or by phone interference | **C** [P1] [CV] |
| Inside | PIC16C65B microcontroller, K-line driver, EEPROM 24C04 (24C02 also seen) | 24C04 **C** [DA] [D1]; PIC **S** [CV] |

### LED codes

| LED | Meaning |
| --- | --- |
| steady all the time with ignition on | unit clean, not activated |
| lit 20 s, then off | ECU not taught |
| 1 per 2.5 s (ignition off) | armed; start blocked |
| 2 per s | reading mode, waiting for a black key (10 s after ignition-on, 1.5 min after the driver's door) |
| 10 per s | teaching mode |
| **1 per s for the first 20 s** | no link unit-ECU (open wire 18-55), **or** ECU taught and unit not |
| **5 per s for the first 20 s** | internal fault of the unit |
| off with ignition on | disarmed, all well (2-3 s of blinking allowed) |

All **S**, official [T]. In standby, a clean unit flashes for 0.5 s and a taught one for 0.1 s, every 2.5 s (**S** [P1]).

Unit fault codes need the TDA-3 tester: 0002/00XX memory, 0105-0108 link with the ECU, 0207/0208 antenna (**S** [T]).

### APS-6 differences

Key chip in the ignition key, reader coil at the ignition lock; also controls windows and rear fog lamps; can be diagnosed over the K-line. About 2004 onwards (**C** [P1] [CV]).
**Warning:** an APS-6 board is often found in a case marked APS-4; the board marking decides (**S** [CV]). Pins 1, 6, 11, 16, 18, 20 keep their role in the fault table of [DA], but use its own diagram.

## 2. Immobiliser plug: 20 positions, 2 rows of 10, 9 used

| Pin | Goes to | Euro-2 diagram, 2110 family [W2] [T] | Euro-3 diagram, ECU 2111-1411020-50 [W3] |
| --- | --- | --- | --- |
| 1 | reading coil + | blue ([T]: light blue; green on 21103) | blue |
| 6 | permanent +12 V | red | red |
| **9** | **diagnostic socket (M / OBD 7)** | **yellow/black** | **yellow/black** |
| 10 | driver's door light switch | green/black | green/black |
| 11 | reading coil - | white | white |
| 16 | ground | brown | brown |
| **18** | **ECU pin 55 (K-line)** | **orange/light blue** | **yellow/red** |
| 19 | LED + | green ([T]: yellow on 21103) | black |
| 20 | ignition (terminal 15), ECU pin 27 | light blue/red | pink/black |

Functions: **C** (three independent drawings agree). Colours: **C** for Euro 2 ([W2], [T] and photo [D1] agree); **S** for Euro 3.

**Two traps**

- [W3] is drawn for the 2108/2109/21099 body, same engine, ECU and Euro-3 norm. No Euro-3 diagram of the 2110 body was found. **Go by pin number, not by colour.**
- On the Euro-3 diagram the wire at 18 (yellow/red) has the **same colour as the L-line** (OBD 15 -> ECU 13). Two yellow/red wires exist in the loom.

### Is "bridge 9 and 18" right? Yes

**C**: the official pin table [T] shows 9 = socket and 18 = ECU, both diagrams agree, and [D1] shows a photo of the finished bridge. Some texts write "9.1" instead of "9" ([CV]); it is the same position, origin of the ".1" unknown.

### Finding the pins

- Numbers: row with the latch = 1-10, other row = 11-20. 9 is one before the end of the latch row; 18 is third from the same end in the other row. They are diagonal neighbours. (**C** [T] [W2] [D1])
- Left/right depends on the side you look from. **Contact side, latch up: 1 left, 10 right. Wire side, latch up: 10 left, 1 right.** (**C**: [T] p. 10 draws 1 on the left without naming the side; photos in [CH] show the bridge from the contact side and the wires from the back, and both fit. [W2] shows 1 on the right.) In photo [D1], wire side, latch up: 10-9-...-1 from left to right, below it 20-19-18-...-11.
- No moulded numbers are visible on the plugs in these photos, only "AMP". Do not count on them; prove 9 by continuity to OBD 7 before bridging.
- Colours of 9 and 18 are swapped between diagrams: [T] has 9 yellow/black and 18 orange/light blue, the diagrams in [CH] and [DA] the reverse. Both agree on the functions.
- Self-check: at the end where 9 sits, the outer pair is 10 (green/black) and 20 (ignition). At the far end is the coil pair 1 and 11 (blue, white).

## 3. ECU Bosch MP7.0H

| Item | Value | Conf. |
| --- | --- | --- |
| VAZ number, 2111 Euro 3 | **2111-1411020-50** (firmware M7V16V12, M7V16X02) | **C** [CT] [W3] |
| 2111 Euro 2 | 2111-1411020-40 (M7V03E65) | **S** [CT] |
| 2112 16V Euro 3 | 2112-1411020-50. Do not mix it up with the 2111 number | **S** [CT] |
| Bosch number | not confirmed; read it from the label | open |
| Plug | 55 pins in 3 rows: 1-19, 20-37, 38-55 | **C** [W2] [W3] |
| Orientation | Contact side, row 1-19 up, cable to the right: 1 top right, 19 top left, 38 bottom right, 55 bottom left. Pin 1 is at the end with the cable and the metal lever | **C** photo [PR], Audi drawing [S2] of the same plug type |
| Wrong drawing | [L8] (copied on many sites) labels the two views the other way round; the text of the E30 wiki puts pin 1 at the end away from the cable. Both contradict the photo | - |

| ECU pin | Function | Euro-3 colour [W3] |
| --- | --- | --- |
| **55** | K-line -> immobiliser 18 | yellow/red |
| 13 | L-line -> OBD 15 (not needed) | yellow/red |
| **18** | permanent +12 V, through its own fuse | red/light blue |
| **27** | ignition, terminal 15 | grey/red |
| 37 | +12 V after main relay | pink/black |
| 36 | main relay control (pulls to ground) | white/black |
| 3 | fuel pump relay control | green/light blue |
| 46 | cooling fan relay control | white/black |
| 15 | check engine lamp | brown |
| **19** | electronics ground | brown |
| 14, 24 | power ground | green; brown/light blue |
| 31 | rough-road sensor (Euro 3) | grey/light blue |
| 29, 41 | second lambda: signal, heater | pink/black; brown/white |
| 5 | canister valve | green/yellow |
| 50 | programming enable, bench only | not wired |

Functions **C** ([AM], scanned table in [W3], [AR] for most). Colours **S**. Note that 14 is **green** on the Euro-3 diagram although it is a ground.

**Diagnostics on a table without the car loom:** 18 and 27 to +12 V, 19 to ground, 55 to the K-line adapter. (**S** [W3])

## 4. Where everything is and how to reach it

Seen from the passenger side with the right console trim off, from top to bottom: **immobiliser unit (standing vertically) -> ECU -> relay and fuse block**.
(ECU above the relays: **S**, photo [VR]. Immobiliser directly above the ECU, vertical: **S** [CV]. All under the console: **C** [VR] [V-SYS] [CV])

### Relay and fuse block (photo order, left to right)

| 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- |
| main relay | F1 7.5 A, engine management circuits | fan relay | F2 7.5 A, **ECU** | fuel pump relay | F3 15 A, fuel pump |

[VR], **S**. Sources disagree on ratings: [VP] gives 3 x 15 A. Follow what is fitted or the car's manual, never a higher value. In the photo the left end appears to be the rear of the car (**I**).

### Order of work

| Step | What | Fasteners | Conf. |
| --- | --- | --- | --- |
| 1 | Ignition off, battery negative off | 10 mm (**I**) | **C** [V-ECU] [V-IP] |
| 2 | **Right** console trim off | 3 screws | **S** [V-IP] |
| 3 | Left console trim (only for access from the driver's side) | 2 Phillips screws, slide the trim back to free its front | **S** [V-IP] |
| 4 | Immobiliser: release the latch, pull the plug. This alone is enough for the bridge | none | **S** [CV] |
| 5 | Immobiliser unit off | 2 nuts, 8 mm socket (**stated for the Niva 21214**, not found for the 2110) | **S** [V-N] |
| 6 | ECU: loosen 2 nuts, push forward, plastic bracket comes off the studs | 10 mm | **S** [V-ECU] |
| 7 | ECU plug: release the latch, pull | none | **S** [V-ECU] |
| 8 | ECU off the plastic bracket | 4 bolts, 10 mm | **S** [V-ECU] |
| - | Indicator: 2 plugs (green and black) under the dash; the body is held from behind by a clip | clip | plugs **C** [V-N] [T]; clip **S**, Niva |
| - | Diagnostic socket bracket | 1 Phillips screw | **S** [V-IP] |

Never unplug the ECU or the immobiliser with the battery connected or ignition on.

**Coolant.** [DA] lists coolant on the ECU as a cause of a lost immobiliser link, but for the Kalina. The heater leak onto the ECU of the 2110 is widely known, yet no page opened here documents it, so treat it as **I**. Look for white or green deposits in the ECU plug, on the immobiliser plug and on the relay block before measuring.

### Diagnostic socket

**This car has the 16-position OBD-II socket (SAE J1962), on a metal bracket at the right under the steering wheel** (seen in the owner's own photos). The pin assignment below comes from diagrams and is not measured on the car.

| Signal | Pin [OE] [W3] |
| --- | --- |
| **K-line** | **7** (yellow/black) |
| +12 V permanent | 16 (red) |
| Ground | 4 and 5 |
| L-line | 15 |
| Fuel pump test lead | 11 (non-standard, green) |

- +12 V on 16 is not confirmed for this car, so measure it. Without it an ELM-type adapter does not even light up.
- **Never put voltage on 11 by accident**: it feeds the fuel pump.
- Older cars had a 12-pin socket with letters; diagrams for it do not apply here.

## 5. Procedure

### A. Look first (5 minutes)

1. Battery at least 12.4 V at rest. A weak battery alone can stop the adapter talking (**I**).
2. Right trim off. Is the unit there? Is the plug on it? Is there already a bridge or a cut and joined pair of wires?
3. Does the dash indicator flash?

| What you find | Meaning | Do |
| --- | --- | --- |
| Unit gone or unplugged, no bridge | K-line open | step C |
| Unplugged, bridge present | bad bridge, wrong pins, or another break | step B |
| Unit still plugged in, car starts | system never activated, or working; the unit may be breaking the line | step B, then C |

### B. Measure

Resistance only with the **battery disconnected** and the ECU and immobiliser plugs off. Touch the side of the contacts with a thin probe; do not force a thick probe in.

| # | From -> to | Expected | If not |
| --- | --- | --- | --- |
| 1 | immobiliser plug 9 -> OBD 7 | about 0 ohm | break towards the socket |
| 2 | immobiliser plug 18 -> ECU plug 55 | about 0 ohm | break towards the ECU |
| 3 | **ECU 55 -> OBD 7, bridge fitted** | **about 0-1 ohm** | bad bridge |
| 4 | ECU 55 -> ground, and -> plug 6 (+12 V) | open | short |
| 5 | immobiliser plug 16 -> body | about 0 ohm | bad ground |
| 6 | ECU plug 19, 14, 24 -> body | about 0 ohm | clean the ground points |
| 7 | OBD 4 and 5 -> body | about 0 ohm | repair the ground |

Voltage, battery connected, black probe on ground:

| # | Where | Ignition off | Ignition on |
| --- | --- | --- | --- |
| 8 | OBD 16 | 12 V | 12 V |
| 9 | immobiliser plug 6 | 12 V | 12 V |
| 10 | immobiliser plug 20 | 0 V | 12 V |
| 11 | immobiliser plug 10 | 12 V door shut, 0 V door open | same |
| 12 | OBD 7, ECU plugged in, bridge fitted | - | near battery voltage (about 10-14 V) |

9-11: official [T]. 12: **C**, but forum figures only ([M]: 12 +/- 2 V; [CF]: a couple of volts below the battery); no factory value found. Unplug the reader first; use a multimeter, never a test lamp. 1-7 follow from the pinout (**I**). In 12, 0 V means an open line or an unpowered ECU: then check F2, F1 and the main relay.

### C. Bypass (recommended if the car starts with the unit unplugged)

1. Test first that it starts with the unit unplugged. **If it does not, plug the unit back in and stop: the ECU is taught, see D.**
2. Battery off. Unit unplugged and left out.
3. Bridge 9 and 18. Reversible way: a short insulated wire with matching male terminals in the front of the plug. Permanent way: cut both wires a few cm from the plug, join the two **loom** ends (9 side and 18 side), solder, heat-shrink. Do not twist and tape.
4. Insulate and tie the plug up, away from the heater. Pin 6 is still live.
5. Measure row 3, then connect the adapter with **ignition off**, and only then switch on.

The unit can also stay plugged in for the interior light delay, with wires 9 and 18 cut from its plug and joined (**S** [CV]). Without the unit the delay is lost; some cars may lose the interior light through the door circuit, so check it (**I**).

### D. Repair or removal when the ECU is taught

| Way | What | Conf. |
| --- | --- | --- |
| Re-teach | needs the **red key that belongs to this ECU**; sequence below | **S** official [T] |
| Replace the unit | use a **clean** unit, then teach with the old red key | **S** official [T] |
| Replace the ECU | use a **clean** ECU, then teach with the old red key | **S** official [T] |
| Clean the ECU EEPROM | unplug the immobiliser, back up the chip, write an untaught image, refit, bridge 9-18. Job for an ECU workshop | **C** [MP] [CV] [D1] |

**EEPROM of MP7.0:** 8-pin **24C02** in the opened example. The guide pictured on the same page lists 24C02, 24C04 or B58253, so versions differ (**S** [MP]). It can be read with a clip without desoldering. An all-FF chip does not always work, and that page's working image differs from the recipe for M1.5.4 (bytes 02-07 to FF). Always keep the original dump. Alternative without opening: CombiSet/Combiloader over the K-line (**C** [MP] [CV]).

**Teaching sequence [T]** (healthy battery, all keys at hand):

1. Ignition on. LED steady (clean) or 2 per s (already taught).
2. Red key to the indicator; holding it there, ignition off. Short beep, remove the key.
3. After 3-5 s the LED flashes 10 per s. Within 20 s hold black key 1 until the 1 s beep. Within 20 s black key 2 (up to four).
4. Within 20 s the red key again, until the 1 s beep; LED lights.
5. Within 15 s ignition on, after 2-3 s off. Short beep, LED off. After 10-15 s it arms.
6. Ignition on/off, black key to the indicator, ignition on. If the LED flashes 1 per s for 20 s: off for 15 s, on again.
7. After a mistake wait at least 15 s with ignition off, then start again.

**Consequence:** teaching ties the car to the keys. If the goal is only diagnostics on an old car, do not activate it; use C.

### E. Faults of the unit itself

| Symptom | Check | Cause |
| --- | --- | --- |
| LED dead | pins 6-16 = 12 V; pin 10 as in row 11 | wire, then indicator, then unit [T] |
| Keys not read | try the second black key; coil between 1 and 11, a few ohms | if neither reads: indicator, then unit [T]. The 6-8 ohm figure is for the APS-6 coil [DA] |
| Beeps but one key fails | the other key works | transponder in that key. It is passive, with **no battery** (**I**) |
| 1 per s | wire 18-55 | wire, unit, ECU, in this order [T] |
| 5 per s | unplug, replug, re-teach | unit [T] |
| Works by chance | plug and ground 16; solder joints of the 20-pin header on the board | oxidation, cracked joints (**I**) |

### F. If the line measures good and there is still no reply

Ignition on? Adapter ground present (some K-line leads use pin 4, others 5: **S** [D2])? Software that knows MP7.0H? A generic ELM327 app is not proof of a fault. Free programs listed for MP7.0H Euro 3 with a KKL adapter: ICD 1.2.0.1 and Stevaz (**S**, https://www.drive2.ru/b/976313). Last test: adapter straight to ECU pin 55.

## 6. Shapes and sizes for the model

| Part | Look | Size, mm | Conf. |
| --- | --- | --- | --- |
| APS-4 unit | black matt plastic box, mounting ear on each short side; moulded text "21102-3840010-01 / 2115-3840010-03, АПС-4 12В, СДЕЛАНО В РОССИИ"; one maker has small vent slots at the edges | 130 x 90 x 50 (shop, probably with ears and plug or packaging). Suggested body 115 x 75 x 35 | shop **S** [EL]; body **I** from photos |
| Its board | green, two clipped corners, 20-pin header in the middle of a long side, 2 screws beside it, black plug sticking out | about 110 x 73 | **I** from photo, assuming 3.5 mm pitch |
| 20-pin harness plug | black, 2 x 10, latch in the middle of the long side, raised guides at both ends | about 42 x 26, pitch about 3.5 | **I** from photo [D1] on squared paper |
| Indicator | round flat dark head on a threaded stem, red LED near the edge, coil inside, key outline on the face; two short leads with a green and a black 2-pin plug | head about 25-30, stem about 12 | shape **C** [T] [W2]; size guess |
| Keys | flat rounded tag with a loop at one end, raised oval Lada logo, "АПС-4"; one red, two black | about 45 x 18 x 7 | shape **C** [DA] [T]; size guess |
| ECU MP7.0H | cast aluminium tray, bare metal, lid on a grooved rim with screws at the corners and in the middle of the long sides; mounting flange each short side; black 55-pin plug along one long side; green board | about 1.25 : 1 in plan. No confirmed size. Suggested 175 x 140 x 40 without flanges | look **S**, photo [MP]; size **I** |
| ECU bracket | black plastic plate, wider than the ECU, two hooks on each short side | about 1.3 x ECU width | **S**, photos [MP] [V-ECU] |
| 55-pin plug | long, narrow, 3 rows, first row 19, others 18 | - | **C** [W2] [W3] |
| Relays | black cubes with blade contacts 30, 85, 86, 87 | about 28 x 28 x 26 body | contacts **C** [W3]; size typical, **I** |
| Fuses | blade type; 7.5 A brown-red, 15 A blue | 19 x 19 x 5 | colour **S**, photo [VR]; size standard, **I** |
| Steel bracket | yellow-zinc sheet with studs, carries ECU above and relay block below | - | **S**, photo [VR] |

The ECU photos on vazbook show a **later two-plug (81-pin) ECU**. Do not model MP7.0 from them; use [MP].

## 7. Open points

1. Real wire colours on this car (Euro 3, 2110 body). Settle by pin number and continuity.
2. Whether OBD pin 16 has +12 V, and the other socket pins. The socket type itself is settled: 16 positions.
3. Whether the unit is unplugged, removed, already bridged, or hidden in another place.
4. Number of trim screws and the fixing of the unit in the 2110 (single source / taken from the Niva).
5. Fuse ratings (7.5/7.5/15 A or 3 x 15 A).
6. All dimensions. One photo with a ruler of the unit, its plug and the ECU settles them.
7. Whether it has an APS-4 or an APS-6 board, and the Bosch number of the ECU.

## Sources

| Mark | Link |
| --- | --- |
| [T] | ITC AVTO technical instruction 3100.25100.12020, APS-4 (17 pages, pin table p. 9, 2110 wiring p. 10, fault charts p. 14-17): http://rv-auto.ru/books/46%20Protivougonnaia_sistema_APS_4_printsip_raboty_diagnostika_poisk_i_ustranenie_neispravnostei.pdf |
| [W2] | MP7.0 Euro 2, VAZ-21102: http://www.autosecret.net/elektro-vaz-2110-11-12/337-elektroshema-vaz-21102-mr7 |
| [W3] | MP7.0 Euro 3, ECU 2111-1411020-50, 2108/09/099: https://www.drive2.ru/b/557596982135228293/ |
| [D1] | bridge photo with wire colours, M1.5.4: https://www.drive2.ru/b/505368805426332726/ |
| [MP] | MP7.0 opened, EEPROM: https://www.drive2.ru/o/b/470662446017675328/ |
| [CV] | APS-4/6 article: https://chipvaz.ucoz.ru/forum/66-269-1 |
| [DA] | photos, part numbers, APS-6 fault table: https://dok-auto.narod.ru/index/0-6 |
| [P1] | https://www.drive2.ru/b/2094661/ |
| [D2] | https://www.drive2.ru/l/10488734/ |
| [N] | https://www.niva4x4.ru/t/ssB2a0DkS-G7TAYo-I-IZA/55 |
| [NL] | https://new-lada.ru/immobilajzer-vaz-2110-otklyuchit-svoimi-rukami/ |
| [CH] | APS-4/6 article with photos of the bridged plug from both sides: https://chiptuner.ru/content/immobil/ ; the larger pair of photos: https://carfrance.ru/kak-otklyuchit-immobilajzer-na-vaz-2112-svoimi-rukami/ |
| [PR] | labelled photo of the 55-pin plug, contact side (Yanvar 5, same plug): https://prodemio.ru/raspinovka-jebu-bosch-2111-1411020-70/ |
| [S2] | http://www.s2central.com/motronic_pinout_ABY.html |
| [L8] | https://lada-2108.ru/tech.php?id=45 |
| [CF] | https://chiptuner.ru/forum/showthread.php?p=2209426 |
| [ZR] | https://www.zr.ru/content/articles/8607-princip_snizu_vverkh/ |
| [M] | https://otvet.mail.ru/question/224371255 |
| [AM] | 55-pin ECU table: https://avtomastera.net/thread-834-1-1.html |
| [AR] | https://autoruk.ru/sistemi/nujnie-soveti/ebu-vaz-i-gaz-s-55-ti-kontaktnymi-raz-emami-opisanie-kontaktov |
| [CT] | firmware and ECU numbers: https://chiptuner.ru/content/ser_b70/ |
| [OE] | diagnostic sockets: https://openecu.net/blog/VAZ_GAZ_ZAZ/166.html |
| [V-ECU] | https://www.vazbook.ru/en/10/2112/power/manage/elektronnyy-blok-upravleniya-ebu-zamena |
| [V-SYS] | https://www.vazbook.ru/en/10/2112/power/manage/ustroystvo-sistemy-upravleniya-dvigatelem |
| [VR] | https://www.vazbook.ru/en/10/2112/power/manage/rele-i-predohraniteli-sistemy-upravleniya-dvigatelem |
| [V-IP] | https://www.vazbook.ru/en/10/2110/body/interior/snyatie-i-ustanovka-paneli-priborov |
| [V-N] | Niva 21214: https://www.vazbook.ru/en/Niva/21214/power/manage/snyatie-bloka-upravleniya-immobilayzera-i-indikatora-sostoyaniya |
| [VP] | https://vsepredohraniteli.ru/lada/vaz-2110-2111-2112.html |
| [EL] | https://el-car63.ru/catalog/itelma/21102-3840010-03 |

# Interior L3

`scripts/Interior_L3.py` -> `parts/Interior_L3.blend` (add-on, 49 parts, checked against Body_L3; second pass 2026-12-28), renders `renders/Interior_L3*.png`.

**Based on:** pictures of the 2110-family interior with the early dashboard on vazbook.ru
([controls](https://www.vazbook.ru/en/10/2110/main/service/organy-upravleniya-v-peredney-chasti-salona),
[instruments](https://www.vazbook.ru/en/10/2110/main/service/schitok-priborov),
[heater panel](https://www.vazbook.ru/en/10/2110/main/service/blok-indikacii-bortovoy-sistemy-kontrolya-immobilayzer),
[tunnel cover](https://www.vazbook.ru/en/10/2110/main/service/organy-upravleniya-na-nakladke-tunnelya-pola)),
seat and head restraint positions from the factory drawing (L2), wheel diameter 380 mm. There are no photos taken inside the
car; only what shows through the windows has been compared. Layout is from the pictures, sizes are estimates.

**Seen through the windows** (photos of 27 Dec): 120938 front, 120943 front left, 120950 left side, 120959 rear left, 121010 rear right
(shapes only), 121019 right side; 121005 rear shows only reflections, the engine bay photos nothing. Corrected from them: plain mid-grey
cloth, large rounded front headrests, ball-shaped rear ones, their positions and heights, mirror on a stem, lower dash and
instrument hood, belt with a light tongue on the pillar. 
**Third round (2026-12-28):** wheel, column, hood and cluster stand at **Y 0.325** (seat stays at 0.37). Two sources point there: photos
120938/120943 through the windscreen and the booster measured at Y 0.265 in the engine bay. The hood's right flank is narrower because the
centre stack limits it. Pedals, left to right: clutch Y 0.455, column, brake 0.265 (pad cranked to 0.287), accelerator 0.203; pin of the
clutch cable **(-0.588, 0.455, 0.781)**. Brake and clutch have separate brackets with the column between them, as in the vazbook pictures of
[brake pedal removal](https://www.vazbook.ru/en/10/2110/chassis/brake/pedal-tormoza-snyatie-i-ustanovka) and
[clutch cable removal](https://www.vazbook.ru/en/10/2110/transmission/clutch/tros-scepleniya-snyatie-i-ustanovka) (cable eye just outboard of the
booster). Nothing found contradicts 0.265; no source gives the clutch position in millimetres, it is estimated from picture 0778 (about +-30 mm).
Front belts and dash ends were moved clear of the new doors and pillars of Body_L3.

**Second pass:** one upper steering joint (in Chassis_L3), the column ends in its yoke; sun visors lowered clear of the roof; front
belts moved out of the pillars and doors (they touch the pillar only at their mountings); gear lever boot and handbrake bracket added.

**How things move** (property `opening` on each part, 0 at rest): `Steering_wheel` rotation_euler.z, + = left, +-720 deg; `Pedal_clutch` y 0..-19,
`Pedal_brake` y 0..-12, `Pedal_accelerator` y 0..-4 (then it meets the carpet); `Gear_lever` y fore/aft, x sideways; `Lever_handbrake` y 0..-20 (further up it meets the pull rod,
which does not follow); `Glovebox_lid`, `Sun_visor_*`. Tested at the ends of these ranges, steering wheel at 90 deg, without new contacts.

**Left to Immobiliser_L3:** console below the dash (X -1.05..-0.55, |Y| < 0.20, Z < 0.80) including the radio niche, ashtray and
lighter; ignition lock (right side of the column cowl), immobiliser sensor (right of the column, below the light dimmer),
fuse box and its lid (below the left driver panel), OBD socket. The gear lever with its boot frame stands in that space
(X -1.02..-0.82, |Y| < 0.09, up to Z 0.71); the console needs an opening for it.

**Interfaces**
- Pedal height and depth as in L2 (accelerator pad centre 24 mm higher, it touched the floor); sideways see the third round.
- Handbrake lever: L2 had it facing backwards. Now the grip points forward and the pivot is at X -1.50, Z 0.44. `Link_handbrake`
  of Chassis_L3 starts there.
- `Rear_bench_backrest` is now only the 60 % part, the rest is `Rear_bench_backrest_small`.

**Weak points:** the centre stack is squeezed by roughly 15-25 % in height to fit above Z 0.80; labels on the monitor and the air
slider are English words instead of the symbols; seat pattern is a guess; equipment (seat heating, windows, fog lamps,
monitor, clock or trip computer) unknown; the check-engine lamp is shown lit on purpose; no headlining, no belt for the middle seat.

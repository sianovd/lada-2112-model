# Body, glass, lighting - level L3, second pass

Script `scripts/Body_L3.py` -> `parts/Body_L3.blend` (Body 62, Glass 8, Lighting 16, Interior 23 carried over from L2 and replaced by Interior_L3; 196 k faces, 3.8 MB).
As of 2026-12-28. **The photos of the car decide shapes and details, the drawing decides overall size.** Nothing was measured on the car.
Options after `--`: `--no-render`, `--views a,b`, `--out DIR`, `--overlaps`, `--blend PATH` (save elsewhere).

Comparison with the photos: `scripts/photo_cameras_exterior.py` holds a fitted camera for each of the 7 exterior photos and composes
photo | model and an edge overlay into `private/comparison/` (git-ignored, the only place where photos may go).

## Opening

Each panel has its origin on the hinge line and the properties `opening`, `opening_axis`, `opening_angle_deg`, `how_to_open`. Rotate the one object;
its children follow (`moves_with`). Closed = 0. `scripts/assemble.py` keeps the parents.

| object | local axis, angle | what moves with it |
| --- | --- | --- |
| Bonnet | Y -65 deg | inner frame, striker, hook (own mesh) |
| Door_front_L / _R | Z -65 / +65 deg | glass, mirror, window trim |
| Door_rear_L / _R | Z -65 / +65 deg | glass, window trim |
| Door_fifth | Y +75 deg | rear glass, wiper, third brake light, inner lamps, garnish |
| Flap_tank | Z +100 deg | - |

Door card, armrest, winder, handles and hinge leaves are part of the door mesh. Swept in the assembled car: bonnet clear from -6 deg,
doors clear from about 20 deg (before that they brush seals and the wing edge), tailgate clear once off its soft seal.

## Hidden structure (estimated, no photo)

Floor with beads, tunnel, closed sills with jacking points, front side members, bulkhead with openings, boot floor with wheel well, spare wheel and jack,
inner rear arches, rear panel. Rust-prone places are in the property `faults`.

- Side members arch over the inner drive shaft joint; the right one is pushed outwards past the crank pulley, both are waisted for the steered tyre.
- Bulkhead openings: steering shaft Y .325 Z .636, brake push rod Y .264 Z .735, clutch cable Y .455 Z .738, harness, two heater hoses.

## Reference/Body.csv: rows changed, with the reason in the row

- `Door_rear_*` xmax and xmin: the old values are the window trim and the window corner, not the door gaps.
- `Headlamp` zmax and xmax, `Indicator_front_*` xmin: from the photos; the drawing is too short at the nose.
- `Headlamp_*` split into `_L` and `_R`, because the pattern also caught the lamp brackets of the engine bay.

## Still different or uncertain

- Bumpers are narrower than the drawing (front about 60 mm, rear about 115 mm) because the photos show them drawn in at the corners; the rear lower edge is about 60 mm higher.
- Quarter window, screens and front door gap differ from the drawing by 28-59 mm; there the photos were followed. Overall length includes the tow bar.
- The real car sits lower at the nose; the model stands at the nominal height.
- Emblem, badge letters and lamp optics are simplified. Hinge axes are simplified to one straight line; gas struts of the tailgate are not drawn.
- The fuel flap touches the edge of its opening while it turns.
- L2 leftovers: `Tower_damper_front_*`, `Brace_scuttle` and the Interior objects; the assembly replaces them.

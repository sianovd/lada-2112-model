# Immobiliser L3

| What | Script | Output |
| --- | --- | --- |
| Parts under the console | `scripts/Immobiliser_L3.py` | `parts/Immobiliser_L3.blend` (74 objects, collection "Immobiliser") |
| Animated repair and pictures | `scripts/Immobiliser_steps.py` | `immobiliser_repair.blend`, `renders/Immobiliser_*.png` |
| Guide | - | `IMMOBILISER.md` |

`Immobiliser_steps.py` needs Interior_L3 and Body_L2 for context. Arguments after `--`: `--no-render`, or parts of picture names
(`-- 07 pinout`). It draws the labels with Pillow in the system Python (`python` on the PATH).

**Based on:** `reference/immobiliser.md`; pictures on vazbook.ru for the console, relay block and brackets. No photo of this area on the
real car exists, so **nothing here is verified on it**.

**Conventions**
- Magenta = K-line, bright green = bridge. These are markers, not real wire colours. The coloured rings on the ECU plug are markers too.
- `Bridge_9_18` is hidden in the parts file and shown in the repair file.
- Replaces the L2 objects Control_unit_ECU, Immobiliser_APS, Connector_immobiliser, Relay_control_system, Wire_K_Line,
  Harness_control_unit, OBD_socket, OBD_bracket and Fuse_housing. The new `Harness_control_unit` ends at the bulkhead grommet; the engine side of the L2 one is
  not in it.

**Weak points**
- Estimated: all sizes, console shape, wire routing, position of the unit and its plug direction, chip positions on both boards.
- Assumed: the end of the 55-way plug where counting starts, and the 8 mm nuts of the immobiliser unit.
- Small intended contacts remain (pins in sockets, screws in trims, lock in the cowl). `Console_frame` touches `Bracket_ECU_steel`; the wires run through each other
  slightly inside the bundle.
- In the repair file the wires follow the plugs with shape keys, so they stretch a little in steps 8-14.

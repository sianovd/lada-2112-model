# Lada 2112 – 3D model for learning and repair

A Blender model of a VAZ/Lada 2112 (five-door hatchback, 2002, 1.5 16V, Euro 3), split into systems and
named parts, to show what is where in the car and what tends to fail.

![Assembled model](renders/assembly.png)

- `lada2112.blend` – the assembled car. Open it in Blender (made with 5.x).
- Every object carries custom properties: `system`, `level` (how exact it is), `source` (where the
  dimension comes from), `note`, and for key parts `faults` (typical faults). See Object Properties →
  Custom Properties.
- [STATUS.md](STATUS.md) – what is modelled, from which source and how well; details per group in `status/`.
- `reference/` – sourced dimensions; `measurements/` – the model measured against them.

**It is not a survey of a real car.** Most parts have no sourced dimension and are estimates; check `level`
and `source` before relying on a measurement.

## Build

Each group has a script that writes its `parts/*.blend`; `assemble.py` puts the highest level of each
system together:

```
blender -b --factory-startup --python scripts/Body_L2.py
blender -b --factory-startup --python scripts/assemble.py
blender -b lada2112.blend --python scripts/measure.py
```

Everything in this repository is in English: part and file names, properties, comments and documents.

Coordinates: metres, X forward, Y left, Z up, origin on the ground under the front axle centre.

A sister project: [dacia-logan-model](https://github.com/sianovd/dacia-logan-model).

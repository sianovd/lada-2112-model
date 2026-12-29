# Lada 2112 – 3D model for learning and repair

A Blender model of a VAZ/Lada 2112 (five-door hatchback, type VAZ-21122 with the 1.5 8-valve VAZ-2111
engine, Bosch MP7.0, Euro 3), split into systems and named parts, to show what is where in the car and what
tends to fail.

| With the body on | See-through, coloured by system |
| --- | --- |
| ![Lada 2112 with an opaque body](renders/showcase_opaque.png) | ![Lada 2112 with a see-through body](renders/showcase_see_through.png) |

**[Run the simulation in your browser](https://sianovd.github.io/lada-2112-model/simulation/)** – start the engine, drive, slow time
down and look inside. Nothing to install; the page is in Czech and downloads about 8 MB.

- `lada2112.blend` – the assembled car. Open it in Blender (made with 5.x).
- Every object carries custom properties: `system`, `level` (how exact it is), `source` (where the
  dimension comes from), `note`, and for key parts `faults` (typical faults). See Object Properties →
  Custom Properties.
- [STATUS.md](STATUS.md) – what is modelled, from which source and how well; details per group in `status/`.
- [IMMOBILISER.md](IMMOBILISER.md) – how the APS-4 immobiliser works, why it cuts the diagnostic line, and how to
  restore that line step by step; the scene is `immobiliser_repair.blend`.
- `simulation/` – the source of the simulation page. See
  [simulation/SOURCES.md](simulation/SOURCES.md) for what it is based on.
- `reference/` – sourced dimensions; `measurements/` – the model measured against them.

**It is not a survey of a real car.** The outside and the engine bay were matched to photos of one car; most
other parts have no sourced dimension and are estimates, and nothing was measured on the car; check `level`
and `source` before relying on a measurement.

## Build

Each group has a script that writes its `parts/*.blend`; `assemble.py` puts the highest level of each
system together:

```
blender -b --factory-startup --python scripts/Body_L3.py
blender -b --factory-startup --python scripts/assemble.py
blender -b lada2112.blend --python scripts/measure.py
blender -b lada2112.blend --python simulation/export_model.py
blender -b lada2112.blend --python scripts/showcase.py
node simulation/check.js
```

The groups are Body, Chassis, Interior, Powertrain, Bay (what surrounds the engine), Internals (inside the engine,
clutch and gearbox), Mechanisms (inside brakes, steering, starter and so on) and Immobiliser. `Immobiliser_steps.py` and `Chassis_explain.py` draw the explanatory
pictures. The bonnet, doors, tailgate and fuel flap turn about their hinges: the axis and angle are in their
`opening` property. Serve `simulation/` with any static web server; it loads three.js from the internet.

Everything in this repository is in English: part and file names, properties, comments and documents.

Coordinates: metres, X forward, Y left, Z up, origin on the ground under the front axle centre.

A sister project: [dacia-logan-model](https://github.com/sianovd/dacia-logan-model).

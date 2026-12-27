"""Level 0: the whole car as coarse blocks, one collection per system.

Run:  blender -b --factory-startup --python scripts/L0_rough.py
Out:  parts/L0_rough.blend, renders/L0_rough.png
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = "L0 estimate from 2112 dimensions (STATUS.md Sources)"

c.reset_scene()
cols = {name: c.collection(name) for name in c.SYSTEMS}
mats = {name: c.material(name) for name in c.SYSTEMS}


def extruded_profile(name, pts, half_width, col, mat):
    """Side profile (x, z) extruded symmetrically across Y."""
    bm = bmesh.new()
    left = [bm.verts.new((x, half_width, z)) for x, z in pts]
    right = [bm.verts.new((x, -half_width, z)) for x, z in pts]
    bm.faces.new(left)
    bm.faces.new(list(reversed(right)))
    n = len(pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((left[i], left[j], right[j], right[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return c.mesh_from_bmesh(name, bm, col, mat)


# --- Body: lower body + greenhouse ------------------------------------
fx = c.FRONT_OVERHANG
rx = -(c.WHEELBASE + c.REAR_OVERHANG)
lower = [(fx, 0.22), (fx + 0.02, 0.50), (fx - 0.12, 0.70), (-0.50, 0.92),
         (-3.10, 0.99), (rx + 0.02, 0.95), (rx, 0.45), (rx + 0.06, 0.22)]
body = extruded_profile("Body_underside", lower, c.WIDTH / 2, cols["Body"], mats["Body"])
cabin = [(-0.50, 0.92), (-1.30, 1.40), (-2.60, c.HEIGHT), (-3.10, 0.99)]
greenhouse = extruded_profile("Body_cabin", cabin, 0.66, cols["Glass"], mats["Glass"])

# wheel arches cut out of the lower body
for i, (x, track) in enumerate(((0.0, c.TRACK_FRONT), (-c.WHEELBASE, c.TRACK_REAR))):
    cutter = c.cylinder(f"_arch{i}", (x, 0, c.WHEEL_RADIUS), c.WHEEL_RADIUS + 0.05,
                        c.WIDTH + 0.2, cols["Body"], axis="Y")
    mod = body.modifiers.new(f"Wheel_arch{i}", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter)
c.tag(body, "Body", 0, SRC, "single block without doors and panels")
c.tag(greenhouse, "Glass", 0, SRC, "cabin as a single transparent wedge")

# --- Wheels -------------------------------------------------------------------
for name, x, track in (("FL", 0.0, c.TRACK_FRONT), ("FR", 0.0, -c.TRACK_FRONT),
                       ("RL", -c.WHEELBASE, c.TRACK_REAR), ("RR", -c.WHEELBASE, -c.TRACK_REAR)):
    y = track / 2
    w = c.cylinder(f"Wheel_{name}", (x, y, c.WHEEL_RADIUS), c.WHEEL_RADIUS,
                   c.TYRE_WIDTH, cols["Wheels"], mats["Wheels"], axis="Y")
    c.tag(w, "Wheels", 0, "175/65 R14", "cylinder, without wheel disc")
    disc = c.cylinder(f"Brake_{name}", (x, y - (0.05 if y > 0 else -0.05), c.WHEEL_RADIUS),
                      0.12 if x == 0 else 0.10, 0.03, cols["Brakes"], mats["Brakes"], axis="Y")
    c.tag(disc, "Brakes", 0, SRC, "front disc / rear drum as a cylinder")

# --- Engine and gearbox (transverse, ahead of the front axle) ------------------------
eng = c.box("Engine_block_head", (0.28, -0.12, 0.50), (0.30, 0.46, 0.45),
            cols["Engine"], mats["Engine"], bevel=0.02)
c.tag(eng, "Engine", 0, SRC, "1.5 16V: block + head as a cuboid")
gb = c.box("Gearbox", (0.22, 0.30, 0.48), (0.30, 0.34, 0.32),
           cols["Clutch_Gearbox"], mats["Clutch_Gearbox"], bevel=0.02)
c.tag(gb, "Clutch_Gearbox", 0, SRC, "clutch + gearbox to the left of the engine")

# --- Cooling ----------------------------------------------------------------
rad = c.box("Radiator", (0.70, 0.0, 0.48), (0.04, 0.60, 0.38), cols["Cooling"], mats["Cooling"])
c.tag(rad, "Cooling", 0, SRC)

# --- Electrics ----------------------------------------------------------------
bat = c.box("Battery", (0.45, 0.52, 0.60), (0.18, 0.24, 0.19),
            cols["Ignition_Electrics"], mats["Ignition_Electrics"])
c.tag(bat, "Ignition_Electrics", 0, SRC, "location on the left of the engine bay, not verified")

# --- Fuel ------------------------------------------------------------------
tank = c.box("Fuel_tank", (-2.05, 0.0, 0.33), (0.45, 0.85, 0.22),
             cols["Fuel_Intake"], mats["Fuel_Intake"], bevel=0.03)
c.tag(tank, "Fuel_Intake", 0, SRC, "under the rear seats, shape estimated")

# --- Exhaust -------------------------------------------------------------------
path = [Vector(p) for p in ((0.45, -0.05, 0.45), (0.45, -0.05, 0.22), (0.10, 0.05, 0.20),
                            (-1.20, 0.05, 0.20), (-2.70, 0.25, 0.22), (-3.30, 0.40, 0.25))]
curve = bpy.data.curves.new("Exhaust", "CURVE")
curve.dimensions = "3D"
curve.bevel_depth = 0.025
spl = curve.splines.new("POLY")
spl.points.add(len(path) - 1)
for p, co in zip(spl.points, path):
    p.co = (*co, 1)
vy = bpy.data.objects.new("Exhaust_path", curve)
cols["Exhaust"].objects.link(vy)
vy.data.materials.append(mats["Exhaust"])
c.tag(vy, "Exhaust", 0, SRC, "route as a tube, without catalytic converter and silencers")
for nm, x, ln in (("Catalyst", -0.20, 0.35), ("Resonator", -1.40, 0.45), ("Rear_silencer", -2.95, 0.45)):
    y = 0.05 if x > -2.5 else 0.30
    t = c.cylinder(nm, (x, y, 0.21), 0.07 if nm != "Rear_silencer" else 0.10, ln,
                   cols["Exhaust"], mats["Exhaust"], axis="X")
    c.tag(t, "Exhaust", 0, SRC)

# --- Axles -----------------------------------------------------------------
for s in (1, -1):
    st = c.cylinder(f"Damper_front_{'L' if s > 0 else 'R'}", (0.0, s * 0.60, 0.52), 0.05, 0.55,
                    cols["Front_axle"], mats["Front_axle"], axis="Z")
    c.tag(st, "Front_axle", 0, SRC, "McPherson as a cylinder")
beam = c.box("Rear_silencer_beam", (-2.30, 0.0, 0.28), (0.08, 1.20, 0.08),
             cols["Rear_axle"], mats["Rear_axle"])
c.tag(beam, "Rear_axle", 0, SRC, "torsion beam, arms missing")
steer = c.box("Rack_steering", (-0.10, 0.0, 0.40), (0.06, 0.80, 0.06), cols["Steering"], mats["Steering"])
c.tag(steer, "Steering", 0, SRC, "rack and pinion steering without power assistance")

# --- Interior ----------------------------------------------------------------
for nm, x, y in (("Seat_driver", -1.45, 0.37), ("Seat_passenger", -1.45, -0.37)):
    s = c.box(nm, (x, y, 0.55), (0.50, 0.48, 0.12), cols["Interior"], mats["Interior"])
    back = c.box(nm + "_backrest", (x - 0.25, y, 0.85), (0.10, 0.48, 0.60), cols["Interior"], mats["Interior"])
    c.tag(s, "Interior", 0, SRC)
    c.tag(back, "Interior", 0, SRC)
rear = c.box("Rear_bench", (-2.35, 0.0, 0.55), (0.48, 1.25, 0.12), cols["Interior"], mats["Interior"])
c.tag(rear, "Interior", 0, SRC)
dash = c.box("Dashboard", (-0.70, 0.0, 0.85), (0.35, 1.36, 0.22), cols["Interior"], mats["Interior"])
c.tag(dash, "Interior", 0, SRC)

# --- Lighting ---------------------------------------------------------------
for s in (1, -1):
    hl = c.box(f"Headlamp_{'L' if s > 0 else 'R'}", (fx - 0.06, s * 0.58, 0.64), (0.10, 0.38, 0.12),
               cols["Lighting"], mats["Lighting"])
    c.tag(hl, "Lighting", 0, SRC)

c.save(os.path.join(ROOT, "parts", "L0_rough.blend"))
c.preview(os.path.join(ROOT, "renders", "L0_rough.png"))
print("L0 OK", len(bpy.data.objects), "objects")

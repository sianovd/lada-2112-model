"""Render the two README pictures of the assembled car: real look and see-through.

Run:  blender -b <car>.blend --python scripts/showcase.py -- [opaque] [see_through]
Out:  renders/showcase_opaque.png, renders/showcase_see_through.png; the .blend is not saved.
"""
import os
import re
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(bpy.data.filepath)
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = next((a[4:] for a in args if a.startswith("out=")), os.path.join(ROOT, "renders"))
MODES = [a for a in args if a in ("opaque", "see_through")] or ["opaque", "see_through"]

# Materials of the outer shell, and the paint where the model has only a working colour (seen in photos of the car).
SHELL = {"mat_paint", "mat_paint_bay", "mat_bay_paint", "Body", "Body_drain"}
PAINT = {"Body": (0.012, 0.022, 0.075), "Body_drain": (0.012, 0.022, 0.075)}
GLASS = {"mat_glass_tint", "Glass"}
LENS = {"L3_glass_svetla", "L3_glass_red", "L3_glass_orange"}
# See-through: one colour per system, so that the parts can be told apart.
COLOURS = {
    "Engine": (0.75, 0.10, 0.06), "Cooling": (0.03, 0.22, 0.75), "Fuel_Intake": (0.85, 0.45, 0.02),
    "LPG": (0.95, 0.22, 0.01), "Ignition_Electrics": (0.80, 0.65, 0.03), "Ignition": (0.80, 0.65, 0.03),
    "Electrics": (0.80, 0.65, 0.03), "Engine_control": (0.02, 0.55, 0.65), "Immobiliser": (0.02, 0.55, 0.65),
    "Clutch_Gearbox": (0.30, 0.09, 0.55), "Exhaust": (0.30, 0.14, 0.06), "Front_axle": (0.05, 0.40, 0.12),
    "Rear_axle": (0.05, 0.40, 0.12), "Brakes": (0.75, 0.03, 0.25), "Steering": (0.25, 0.50, 0.04),
}
GHOSTS = {"Body": 0.07, "Glass": 0.05, "Interior": 0.16, "Lighting": 0.30}

scene = bpy.context.scene
car = scene.collection.children[0]


def base(name):
    return re.sub(r"\.\d{3}$", "", name)


def shader(mat, rgb, alpha=1.0, metallic=0.0, roughness=0.45, coat=0.0):
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    b = tree.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*rgb, 1)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = roughness
    b.inputs["Alpha"].default_value = alpha
    b.inputs["Coat Weight"].default_value = coat
    tree.links.new(b.outputs[0], out.inputs[0])


def opaque():
    for mat in bpy.data.materials:
        name, rgba = base(mat.name), tuple(mat.diffuse_color)
        if name in SHELL:
            shader(mat, PAINT.get(name, rgba[:3]), metallic=0.35, roughness=0.35, coat=0.8)
        elif name in GLASS:
            shader(mat, (0.02, 0.025, 0.03), alpha=0.72, roughness=0.03)
        elif name in LENS:
            shader(mat, rgba[:3], alpha=0.6, roughness=0.08)
        elif rgba[3] < 1:
            shader(mat, rgba[:3], alpha=max(rgba[3], 0.5), roughness=0.08)


def see_through():
    for col in car.children:
        mat = bpy.data.materials.new("showcase_" + col.name)
        if col.name in GHOSTS:
            shader(mat, (0.35, 0.45, 0.60), alpha=GHOSTS[col.name], roughness=0.3)
        elif col.name in COLOURS:
            shader(mat, COLOURS[col.name], roughness=0.4)
        else:
            continue
        for obj in col.all_objects:
            if obj.type in {"MESH", "CURVE"}:
                if not obj.material_slots:
                    obj.data.materials.append(mat)
                for slot in obj.material_slots:
                    slot.link = "OBJECT"
                    slot.material = mat


def stage():
    objs = [o for o in car.all_objects if o.type in {"MESH", "CURVE"} and not o.hide_render]
    pts = [o.matrix_world @ Vector(b) for o in objs for b in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    centre = (lo + hi) / 2
    ground = bpy.data.materials.new("showcase_ground")
    shader(ground, (0.62, 0.64, 0.66), roughness=0.9)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(centre.x, centre.y, lo.z))
    bpy.context.object.data.materials.append(ground)
    world = bpy.data.worlds.new("showcase")
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.80, 0.86, 0.95, 1)
    bg.inputs[1].default_value = 0.75
    scene.world = world
    for loc, size, power in (((3, -5, 6), 5, 650), ((5, 4, 4), 4, 260)):
        light = bpy.data.lights.new("showcase", "AREA")
        light.size, light.energy = size, power
        lamp = bpy.data.objects.new("showcase", light)
        lamp.location = centre + Vector(loc)
        lamp.rotation_euler = (centre - lamp.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lamp)
    cam_data = bpy.data.cameras.new("showcase")
    cam_data.lens, cam_data.clip_end = 60, 1000
    cam = bpy.data.objects.new("showcase", cam_data)
    cam.location = centre + Vector((1.0, -1.15, 0.42)).normalized() * (hi - lo).length * 1.75
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1400, 800, 100
    r.film_transparent = False
    r.image_settings.file_format = "PNG"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.glossy_bounces = 4, 2, 2
    scene.cycles.transparent_max_bounces = 32
    scene.view_settings.view_transform = "AgX"


stage()
for mode in sorted(MODES):          # "opaque" first: "see_through" overrides the materials per object
    {"opaque": opaque, "see_through": see_through}[mode]()
    scene.render.filepath = os.path.join(OUT, f"showcase_{mode}.png")
    bpy.ops.render.render(write_still=True)

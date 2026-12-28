"""Shared helpers for the Lada 2112 model scripts.

Coordinate system (all scripts): metres, X = forward (front of car is +X),
Y = left, Z = up. Origin = ground point under the centre of the FRONT axle.
Rear axle is at X = -WHEELBASE.

Every system lives in its own collection named after SYSTEMS keys, so the
assembled file can show/hide/explode whole systems.
"""
import bpy
import bmesh
from mathutils import Vector

# --- Reference dimensions (sources: see STATUS.md, section "Sources") ---
WHEELBASE = 2.492          # auto.ru / autospot.ru, all sources agree
LENGTH = 4.170             # 4170 (autospot) .. 4193 (auto.ru)
WIDTH = 1.680
HEIGHT = 1.435
FRONT_OVERHANG = 0.82      # estimate: LENGTH - WHEELBASE split ~ 0.82 / 0.86
REAR_OVERHANG = LENGTH - WHEELBASE - FRONT_OVERHANG
TRACK_FRONT = 1.410        # auto.ru
TRACK_REAR = 1.380         # estimate (2110 family)
TYRE_WIDTH = 0.175         # 175/65 R14 (the car's size)
WHEEL_DIAMETER = 14 * 0.0254 + 2 * 0.65 * TYRE_WIDTH   # 0.583 m
WHEEL_RADIUS = WHEEL_DIAMETER / 2
RIM_DIAMETER = 14 * 0.0254
GROUND_CLEARANCE = 0.160

# Colour per system, so a part's system is readable at a glance.
SYSTEMS = {
    "Body":        (0.55, 0.57, 0.60, 0.45),  # grey pastel; see-through to show what is inside
    "Glass":             (0.60, 0.75, 0.85, 0.35),
    "Interior":         (0.20, 0.20, 0.22, 1.0),
    "Engine":            (0.75, 0.25, 0.20, 1.0),
    "Cooling":         (0.20, 0.45, 0.85, 1.0),
    "Fuel_Intake":      (0.90, 0.65, 0.10, 1.0),
    "Ignition_Electrics": (0.95, 0.90, 0.20, 1.0),
    "Clutch_Gearbox": (0.55, 0.35, 0.70, 1.0),
    "Exhaust":            (0.45, 0.30, 0.20, 1.0),
    "Front_axle":   (0.25, 0.65, 0.35, 1.0),
    "Rear_axle":    (0.20, 0.55, 0.50, 1.0),
    "Brakes":            (0.85, 0.20, 0.45, 1.0),
    "Steering":           (0.40, 0.60, 0.20, 1.0),
    "Wheels":             (0.08, 0.08, 0.08, 1.0),
    "Lighting":        (1.00, 0.95, 0.80, 1.0),
    "Immobiliser":     (0.10, 0.75, 0.95, 1.0),  # immobiliser, ECU, relays, diagnostic socket and their wiring
}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"


def collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def material(name, rgba=None, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    rgba = rgba or SYSTEMS.get(name, (0.8, 0.8, 0.8, 1.0))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if rgba[3] < 1.0:
        bsdf.inputs["Alpha"].default_value = rgba[3]
        try:
            mat.surface_render_method = "BLENDED"
        except (AttributeError, TypeError):
            pass
    mat.diffuse_color = rgba
    return mat


def tag(obj, system, level, source, note=""):
    """Record what a part is, so STATUS.md can be checked against the file."""
    obj["system"] = system
    obj["level"] = level          # 0 = rough block ... 4 = detail
    obj["source"] = source
    if note:
        obj["note"] = note


def link(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)
    return obj


def mesh_from_bmesh(name, bm, col, mat=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    if mat:
        obj.data.materials.append(mat)
    return obj


def box(name, center, size, col, mat=None, bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2])) + Vector(center)
    obj = mesh_from_bmesh(name, bm, col, mat)
    if bevel:
        m = obj.modifiers.new("Bevel", "BEVEL")
        m.width = bevel
        m.segments = 3
    return obj


def cylinder(name, center, radius, depth, col, mat=None, axis="Y", segments=32):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    rot = {"X": ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
           "Y": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
           "Z": None}[axis]
    for v in bm.verts:
        c = v.co.copy()
        if rot:
            c = Vector((sum(rot[0][i] * c[i] for i in range(3)),
                        sum(rot[1][i] * c[i] for i in range(3)),
                        sum(rot[2][i] * c[i] for i in range(3))))
        v.co = c + Vector(center)
    obj = mesh_from_bmesh(name, bm, col, mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def save(path):
    bpy.ops.wm.save_as_mainfile(filepath=path)


def preview(path, target_cols=None, size=900, view=(1.0, -1.25, 0.55)):
    """Workbench render from a 3/4 view, framing everything visible."""
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_WORKBENCH"
    except TypeError:
        pass
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = size
    scene.render.resolution_y = int(size * 0.62)
    scene.render.film_transparent = False
    objs = [o for o in scene.objects if o.type == "MESH"]
    lo = Vector((min(min((o.matrix_world @ Vector(b)).x for b in o.bound_box) for o in objs),
                 min(min((o.matrix_world @ Vector(b)).y for b in o.bound_box) for o in objs),
                 min(min((o.matrix_world @ Vector(b)).z for b in o.bound_box) for o in objs)))
    hi = Vector((max(max((o.matrix_world @ Vector(b)).x for b in o.bound_box) for o in objs),
                 max(max((o.matrix_world @ Vector(b)).y for b in o.bound_box) for o in objs),
                 max(max((o.matrix_world @ Vector(b)).z for b in o.bound_box) for o in objs)))
    centre = (lo + hi) / 2
    radius = (hi - lo).length / 2
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam)
    d = Vector(view).normalized()
    cam.location = centre + d * radius * 3.1
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = 50
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)

"""Cameras of the 7 exterior photos and the body landmarks they give; comparison pictures photo | model.

The cameras and the landmarks were solved together (bundle adjustment, 2026-12): 7 photos, about 270 picked image
points of 80 landmarks, one common focal length, no lens distortion, landmarks of the left and right side tied by
symmetry. Scale: number plates 520 x 110 mm and wheelbase 2492 mm. Attitude of the body: heights of the factory
drawing (repeater, lamps, belt, quarter window). RMS error 3-4 px of 4000, i.e. about 3-6 mm on the car.
On the real car the front wheel centres then lie 39 mm HIGHER in the arch than in the drawing and the rear ones 13 mm
lower (nose down: sagged front springs, spacers at the rear); the model stands as in the drawing.

Photo coordinates: 4000 x 3000 px, x right, y down. R rows = image right, image down, viewing direction in car axes.

Run:  blender -b parts/Body_L3.blend --python scripts/photo_cameras_exterior.py [-- 120938 120943 ... --out DIR]
Out:  private/comparison/ext_<photo>.jpg (photo | model) and ext_<photo>_edges.jpg (model edges over the photo).
The photos are private: write comparisons only under private/ or outside the repository.
"""
import glob
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, F = 4000, 3000, 2887.8
CAMERAS = {     # photo time: (position, rotation rows, crop box of the car x0, y0, x1, y1)
    "120938": ((3.9739, 0.1016, 1.5279), ((-0.0036, 0.99991, 0.01284), (0.16121, 0.01325, -0.98683), (-0.98691, -0.00148, -0.16124)), (1220, 1000, 2620, 2150)),
    "120943": ((3.4091, 2.1906, 1.4354), ((-0.50184, 0.86496, 0.00276), (0.11288, 0.06866, -0.99123), (-0.85756, -0.49713, -0.13209)), (1080, 1060, 2960, 2220)),
    "120950": ((-0.6302, 3.9868, 1.4124), ((-0.99024, 0.1321, 0.04442), (-0.02672, 0.13285, -0.99078), (-0.13678, -0.98229, -0.12803)), (280, 1060, 3740, 2320)),
    "120959": ((-4.9702, 2.7827, 1.3465), ((-0.74576, -0.66573, 0.02531), (-0.1104, 0.08603, -0.99016), (0.657, -0.74121, -0.13766)), (420, 980, 2820, 2300)),
    "121005": ((-6.0358, 0.1582, 1.3227), ((-0.042, -0.99895, 0.0181), (-0.14823, -0.01169, -0.98888), (0.98806, -0.04421, -0.14759)), (1230, 960, 2800, 2180)),
    "121010": ((-5.4114, -1.9737, 1.3968), ((0.48533, -0.87347, 0.03878), (-0.11436, -0.10739, -0.98762), (0.86682, 0.47489, -0.15201)), (800, 980, 2920, 2340)),
    "121019": ((-1.8464, -3.6668, 1.4932), ((0.99434, -0.10342, 0.02448), (0.00387, -0.195, -0.9808), (0.10621, 0.97533, -0.1935)), (240, 940, 3860, 2340)),
}
LANDMARKS = {   # mm, body axes of the model, left side (EMB, LB*, BI* as they are)
    "lens_in_top": (689, 314, 742), "lens_in_bot": (745, 311, 648), "lens_out_top": (645, 610, 746), "lens_out_bot": (685, 606, 649),
    "indicator_in_top": (632, 622, 750), "indicator_in_bot": (683, 618, 649), "indicator_out_top": (509, 721, 755), "indicator_out_bot": (539, 736, 657),
    "grille_panel_top": (694, 298, 748), "slot_end_top": (745, 256, 690), "slot_end_bot": (763, 263, 661), "emblem": (743, 0, 721),
    "seam_at_bumper": (784, 289, 613), "front_plate_top": (840, 260, 566), "front_plate_bot": (844, 260, 458),
    "wing_front_top": (494, 735, 764), "wing_front_bot": (528, 745, 616), "bumper_top_at_arch": (226, 810, 622), "bumper_black_at_arch": (324, 792, 412),
    "cowl_corner": (-486, 705, 979), "screen_top_corner": (-1039, 533, 1371), "repeater": (-354, 827, 739), "mirror_triangle_foot": (-604, 726, 980),
    "gap_wing_door_feature": (-449, 805, 814), "gap_wing_door_black": (-463, 814, 423), "gap_B_feature": (-1480, 806, 851), "gap_B_black": (-1477, 805, 439),
    "gap_B_top": (-1551, 519, 1418), "gap_rear_feature": (-2423, 783, 875), "gap_rear_black": (-2162, 806, 441), "gap_rear_belt": (-2419, 709, 1030),
    "gap_rear_top": (-2121, 495, 1411), "win_front_rear_bot": (-1431, 736, 1002), "win_front_rear_top": (-1490, 555, 1377),
    "win_rear_front_bot": (-1557, 736, 1006), "win_rear_front_top": (-1602, 556, 1382), "win_rear_rear_bot": (-2287, 709, 1031), "win_rear_rear_top": (-2093, 554, 1372),
    "quarter_front": (-2457, 699, 1034), "quarter_top": (-2212, 555, 1358), "quarter_rear": (-2916, 642, 1055),
    "handle_front": (-1348, 790, 910), "handle_rear": (-2266, 767, 934), "lock": (-1383, 827, 792),
    "flap_front_top": (-2637, 780, 859), "flap_front_bot": (-2638, 801, 724), "flap_rear_top": (-2828, 768, 862), "flap_rear_bot": (-2833, 787, 737),
    "tail_lamp_front_top": (-3040, 724, 882), "tail_lamp_front_mid": (-3046, 747, 799), "tail_lamp_front_bot": (-3054, 760, 729),
    "tail_lamp_in_top": (-3216, 522, 884), "tail_lamp_in_mid": (-3201, 496, 795), "tail_lamp_in_bot": (-3238, 522, 738),
    "inner_lamp_out_top": (-3216, 509, 882), "inner_lamp_out_bot": (-3238, 508, 738), "garnish_end_top": (-3231, 323, 885), "garnish_end_bot": (-3262, 323, 741),
    "tailgate_corner": (-3187, 599, 889), "tailgate_at_belt": (-3121, 571, 1060), "rear_glass_top": (-2402, 481, 1382), "rear_glass_bot": (-3094, 504, 1095),
    "ear_step": (-2835, 537, 1194), "third_light_top": (-3298, 105, 1096), "third_light_bot": (-3282, 103, 1072),
    "rear_plate_top": (-3303, 260, 637), "rear_plate_bot": (-3327, 260, 530), "bumper_black_at_quarter": (-3059, 760, 467),
    "badge_left_l": (-3199, 528, 952), "badge_left_r": (-3226, 251, 959), "badge_right_l": (-3213, -398, 952), "badge_right_r": (-3191, -541, 949),
    "wheel_front": (0, 785, 327), "wheel_rear": (-2494, 769, 275),
}


def photo_file(tag):
    return glob.glob(os.path.join(ROOT, "photos", f"IMG_20261220_{tag}*"))[0]


def make_camera(tag, crop=None, width=1100):
    """Blender camera equal to the photo camera, framing only the crop box; returns (camera, resolution)."""
    pos, R, box = CAMERAS[tag]
    x0, y0, x1, y1 = crop or box
    cd = bpy.data.cameras.new("photo_cam")
    cam = bpy.data.objects.new("photo_cam", cd)
    bpy.context.scene.collection.objects.link(cam)
    r, d, z = (Vector(v) for v in R)
    cam.matrix_world = Matrix.Translation(pos) @ Matrix((r, -d, -z)).transposed().to_4x4()
    cd.sensor_fit, cd.sensor_width, cd.clip_start = "HORIZONTAL", 36.0, 0.05
    cd.lens = F * 36.0 / (x1 - x0)
    cd.shift_x = ((x0 + x1) / 2 - W / 2) / (x1 - x0)
    cd.shift_y = -((y0 + y1) / 2 - H / 2) / (x1 - x0)
    return cam, (width, round(width * (y1 - y0) / (x1 - x0)))


def project(tag, p):
    """Car point (metres) -> photo pixel."""
    pos, R, _ = CAMERAS[tag]
    v = Vector(p) - Vector(pos)
    x, y, z = (v.dot(Vector(a)) for a in R)
    return W / 2 + F * x / z, H / 2 + F * y / z


def sky():
    """Overcast sky, dark ground, soft sun: the light of the photos."""
    sc = bpy.context.scene
    if sc.world is not None and "sky" in sc.world:
        return
    w = sc.world = bpy.data.worlds.new("Sky")
    w["sky"] = 1
    w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc, sep, ramp, mp = (nt.nodes.new(t) for t in ("ShaderNodeTexCoord", "ShaderNodeSeparateXYZ", "ShaderNodeValToRGB", "ShaderNodeMapRange"))
    mp.inputs[1].default_value, mp.inputs[2].default_value = -1, 1
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    nt.links.new(sep.outputs[2], mp.inputs[0])
    nt.links.new(mp.outputs[0], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    el = ramp.color_ramp.elements
    el[0].position, el[0].color = 0.0, (0.16, 0.165, 0.13, 1)
    el[1].position, el[1].color = 1.0, (0.62, 0.65, 0.72, 1)
    for pos, col in ((0.485, (0.20, 0.205, 0.16, 1)), (0.51, (0.40, 0.41, 0.40, 1)), (0.60, (0.72, 0.74, 0.78, 1)), (0.80, (0.95, 0.96, 1.0, 1))):
        el.new(pos).color = col
    bg.inputs[1].default_value = 1.0
    ld = bpy.data.lights.new("ctx_sun", "SUN")
    ld.energy, ld.angle = 0.9, math.radians(40)
    lo = bpy.data.objects.new("ctx_sun", ld)
    lo.rotation_euler = (math.radians(28), math.radians(-14), 0)
    sc.collection.objects.link(lo)
    g = bpy.data.meshes.new("ground")
    g.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)])
    go = bpy.data.objects.new("ctx_ground", g)
    m = bpy.data.materials.new("ground")
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.16, 0.17, 0.13, 1), 0.95
    m.diffuse_color = (0.16, 0.17, 0.13, 1)
    g.materials.append(m)
    sc.collection.objects.link(go)


def eevee():
    sc = bpy.context.scene
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try:
            sc.render.engine = e
            break
        except TypeError:
            pass
    sc.view_settings.view_transform = "Standard"
    for a, v in (("use_raytracing", True), ("taa_render_samples", 48), ("use_shadows", True)):
        try:
            setattr(sc.eevee, a, v)
        except AttributeError:
            pass


def _pixels(path):
    im = bpy.data.images.load(path)
    im.colorspace_settings.name = "Non-Color"
    a = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], 4)[::-1, :, :3].copy()
    bpy.data.images.remove(im)
    return a


def _save(a, path):
    im = bpy.data.images.new("out", a.shape[1], a.shape[0])
    im.colorspace_settings.name = "Non-Color"
    b = np.ones((a.shape[0], a.shape[1], 4), np.float32)
    b[:, :, :3] = a
    im.pixels.foreach_set(b[::-1].ravel())
    im.file_format, im.filepath_raw = "JPEG", path
    im.save()
    bpy.data.images.remove(im)


def _photo(tag, box, size):
    a = _pixels(photo_file(tag))[box[1]:box[3], box[0]:box[2]]
    s = a.shape[1] / size[0]
    n = max(1, int(s))
    ys, xs = ((np.arange(m) * s).astype(int) for m in (size[1], size[0]))
    out = np.zeros((size[1], size[0], 3), np.float32)
    for i in range(n):
        for j in range(n):
            out += a[np.minimum(ys + i, a.shape[0] - 1)][:, np.minimum(xs + j, a.shape[1] - 1)]
    return out / (n * n)


def compare(tag, out=None, crop=None, width=1100, name=None, edges=True, picture=True):
    """Render the current scene from the photo's camera; write photo | model and the edge overlay."""
    out = out or os.path.join(ROOT, "private", "comparison")
    os.makedirs(out, exist_ok=True)
    name = name or f"ext_{tag}"
    sc = bpy.context.scene
    box = crop or CAMERAS[tag][2]
    cam, size = make_camera(tag, crop, width)
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = *size, 100
    sc.render.image_settings.file_format = "PNG"
    tmp = os.path.join(out, "_tmp.png")
    sc.render.filepath = tmp
    ph = _photo(tag, box, size)
    if picture:
        sky()
        eevee()
        bpy.ops.render.render(write_still=True)
        _save(np.concatenate([ph, _pixels(tmp)], 1 if size[1] > 0.55 * size[0] else 0), os.path.join(out, name + ".jpg"))
    if edges:
        sc.render.engine = "BLENDER_WORKBENCH"
        sh = sc.display.shading
        sh.light, sh.show_shadows, sh.show_cavity, sh.show_object_outline = "FLAT", False, False, False
        sc.display.render_aa = "OFF"
        mask = np.zeros((size[1], size[0]), bool)
        for typ in ("RANDOM", "MATERIAL"):
            sh.color_type = typ
            bpy.ops.render.render(write_still=True)
            a = _pixels(tmp)
            e = np.zeros_like(mask)
            e[:, 1:] |= np.abs(a[:, 1:] - a[:, :-1]).sum(2) > 0.02
            e[1:] |= np.abs(a[1:] - a[:-1]).sum(2) > 0.02
            mask |= e
        o = ph * 0.9 + 0.05
        o[mask] = (1.0, 0.05, 0.05)
        _save(o, os.path.join(out, name + "_edges.jpg"))
    os.remove(tmp)
    bpy.data.objects.remove(cam)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    dest = args[args.index("--out") + 1] if "--out" in args else None
    tags = [a for a in args if a in CAMERAS] or list(CAMERAS)
    for t in tags:
        compare(t, dest)
        print("COMPARED", t)

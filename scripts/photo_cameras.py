"""Cameras of the 6 engine-bay photos and comparison pictures photo | model from exactly the same place.

Solved together (bundle adjustment, 2026-12): about 200 automatically matched image points between the photos, 25
hand-picked ones, one phone (one focal length; 184801 is another phone, portrait). The positions in the car come from
points with known places: the strut-tower caps (Y +-547 mm), the tower studs and the front panel. Median error 0.2 px of
1300, for 181932 1.5 px, about 1 cm on the car. 181945 (looking down on the plenum) was fitted afterwards to the four nipples of the plenum: +-2 cm.
Check on something not used in the solution: the battery comes out 175 mm wide, as it is.

Numbers only: position, viewing direction and image-up in car axes (metres), focal length in px of the image width.

As a script:  blender -b --factory-startup --python scripts/photo_cameras.py [-- 181910 181917 ... --size=1000]
              loads the finished parts and writes private/comparison/bay_<photo>.jpg (photo left, model right).
From a script: photo_cameras.compare("181910", out="..."), with the scene already loaded.
The photos are private: comparisons go only under private/ (git-ignored) or outside the repository.
"""
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

#          eye                       forward                    up                         f / image width, height / width
CAMERAS = {
    "181910": ((0.763, -0.046, 1.332), (-0.599, 0.031, -0.801), (-0.801, -0.012, 0.598), 0.7055, 0.75),
    "181917": ((0.474, 0.403, 1.285), (-0.606, -0.100, -0.789), (-0.775, -0.148, 0.614), 0.7055, 0.75),
    "181923": ((0.545, 0.415, 1.178), (-0.328, -0.055, -0.943), (-0.921, -0.204, 0.332), 0.7055, 0.75),
    "181932": ((0.536, -0.635, 1.202), (-0.265, 0.271, -0.925), (-0.901, 0.272, 0.338), 0.7055, 0.75),
    "181945": ((0.109, -0.186, 1.059), (-0.521, -0.113, -0.846), (0.571, 0.691, -0.443), 0.7055, 0.75),
    "184801": ((0.538, 0.464, 1.102), (-0.330, 0.037, -0.943), (-0.942, -0.073, 0.327), 0.8970, 1.3485),
}


HIDE = tuple("ctx_" + n for n in ("Bonnet", "Leveller_tilt", "Wire_K_Line", "Glass_w", "Windscreen", "Roof", "Wiper", "Hood"))


def lens(photo):
    """Focal length for a 36 mm Blender sensor (which spans the longer side of the picture)."""
    f, ratio = CAMERAS[photo][3:]
    return 36 * f / max(1.0, ratio)


def view(photo):
    """(eye, target, lens, up) for kit.render."""
    eye, fwd, up = CAMERAS[photo][:3]
    return eye, tuple(e + 0.8 * d for e, d in zip(eye, fwd)), lens(photo), up


def size(photo, width=1000):
    return width, int(round(width * CAMERAS[photo][4]))


def _pixels(path, colorspace=None):
    import bpy
    import numpy as np
    im = bpy.data.images.load(path)
    a = np.empty(len(im.pixels), dtype=np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(im.size[1], im.size[0], im.channels)[::-1, :, :3].copy()
    bpy.data.images.remove(im)
    return a


def _flash_pre(scene, *_):
    """Dark surroundings and a flash next to the lens instead of the studio light of kit.render."""
    import bpy
    bg = next(n for n in scene.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[1].default_value = 0.13
    cam = scene.camera
    for o in scene.objects:
        if o.type == "LIGHT" and o.name.startswith("RenderLight"):
            o.data.energy *= 0.35
    ld = bpy.data.lights.new("RenderFlash", "AREA")
    ld.energy, ld.size = 17.0 * scene.get("flash", 0.62), 0.05
    lo = bpy.data.objects.new("RenderFlash", ld)
    scene.collection.objects.link(lo)
    lo.matrix_world = cam.matrix_world.copy()
    lo.location = cam.matrix_world @ __import__("mathutils").Vector((0.03, 0.04, 0.0))


def _flash_post(scene, *_):
    import bpy
    for o in [o for o in bpy.data.objects if o.name.startswith("RenderFlash")]:
        bpy.data.objects.remove(o)


def night(on=True):
    """Light the following kit.render calls like the photos: flash, dark ground under the car."""
    import bpy
    for lst, f in ((bpy.app.handlers.render_init, _flash_pre), (bpy.app.handlers.render_complete, _flash_post)):
        while f in lst:
            lst.remove(f)
        if on:
            lst.append(f)
    g = bpy.data.objects.get("ctx_ground")
    if on and g is None:
        me = bpy.data.meshes.new("ctx_ground")
        me.from_pydata([(-3, -3, -0.01), (3, -3, -0.01), (3, 3, -0.01), (-3, 3, -0.01)], [], [(0, 1, 2, 3)])
        mat = bpy.data.materials.new("ctx_ground")
        mat.use_nodes = True
        b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        b.inputs["Base Color"].default_value = (0.030, 0.034, 0.018, 1)
        b.inputs["Roughness"].default_value = 1.0
        me.materials.append(mat)
        bpy.context.scene.collection.objects.link(bpy.data.objects.new("ctx_ground", me))
    elif not on and g is not None:
        bpy.data.objects.remove(g)


def compare(photo, out=None, width=1000, hide=()):
    """Render the loaded scene through the camera of the photo and write photo | model side by side."""
    import bpy
    import numpy as np
    import kit as k
    out = out or os.path.join(ROOT, "private", "comparison")
    os.makedirs(out, exist_ok=True)
    w, h = size(photo, width)
    eye, tgt, ln, up = view(photo)
    tmp = os.path.join(out, f"bay_{photo}_model.png")
    night()
    bpy.context.scene["flash"] = {"181945": 0.035, "181910": 0.62, "181917": 0.45, "181932": 0.22}.get(photo, 0.32)
    k.render(tmp, eye, tgt, ln, (w, h), up=up, hide=hide)
    night(False)
    right = _pixels(tmp)
    path = glob.glob(os.path.join(ROOT, "photos", f"IMG_*_{photo}*.jpg"))
    if not path:
        return tmp
    a = _pixels(path[0])
    if (a.shape[0] > a.shape[1]) != (h > w):
        a = a[::-1].transpose(1, 0, 2)      # phone held upright: turn 90 degrees clockwise
    left = a[(np.arange(h) * a.shape[0] // h)][:, (np.arange(w) * a.shape[1] // w)]
    both = np.concatenate([left, np.ones((h, 6, 3), np.float32), right], 1)
    im = bpy.data.images.new("cmp", both.shape[1], h)
    im.pixels.foreach_set(np.concatenate([both[::-1], np.ones((*both.shape[:2], 1), np.float32)], 2).ravel())
    im.filepath_raw, im.file_format = os.path.join(out, f"bay_{photo}.jpg"), "JPEG"
    im.save()
    bpy.data.images.remove(im)
    os.remove(tmp)
    return os.path.join(out, f"bay_{photo}.jpg")


if __name__ == "__main__":
    import common as c
    import kit as k
    c.reset_scene()
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = next((a[6:] for a in args if a.startswith("--out=")), None)
    width = int(next((a[7:] for a in args if a.startswith("--size=")), 1000))
    for f, cols in (("Bay_L3.blend", None), ("Powertrain_L3.blend", None), ("Chassis_L3.blend", None), ("Body_L3.blend", ["Body", "Lighting"])):
        k.load(f, cols or ["Engine", "Cooling", "Fuel_Intake", "Ignition_Electrics", "Clutch_Gearbox", "Exhaust", "Body", "Lighting", "Brakes", "Steering", "Front_axle", "Immobiliser"], context=True)
    import bpy
    import re
    gone = {"ctx_" + n.strip() for o in bpy.data.objects if o.get("replaces") for n in o["replaces"].split(",")}
    for o in list(bpy.data.objects):
        base = re.sub(r"\.\d{3}$", "", o.name)
        if base in gone or base != o.name or o.name.startswith(HIDE):       # name.001: replaced by the part loaded first (the bay)
            bpy.data.objects.remove(o)
    for p in [a for a in args if a in CAMERAS] or CAMERAS:
        print(compare(p, out, width))

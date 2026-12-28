"""Repair walk-through for the immobiliser: animated .blend plus the labelled pictures.

Takes parts/Immobiliser_L3.blend, light context from Interior_L3 and Body_L2, and builds one timeline segment per step:
a marker with its own camera, a text object, the parts in the right state. A second scene "Schematic" holds the wiring
diagram as 3D objects. The labels in the pictures are drawn with Pillow by this same file, run by the system Python.

Run:  blender -b --factory-startup --python scripts/Immobiliser_steps.py [-- --no-render | -- 07 pinout ...]
Out:  immobiliser_repair.blend, renders/Immobiliser_*.png

Another language (optional, after "--"; nothing in the repository is overwritten then):
  --lang FILE.json     translations {"English string": "translation"}; missing ones are reported and stay English
  --out FOLDER         where the pictures go
  --cache FOLDER       keeps the raw renders and labels.json, so that new labels need no Blender:
                       python scripts/Immobiliser_steps.py --labels CACHE/labels.json --lang FILE.json --out FOLDER
  --jpeg WIDTH         JPEG of that width instead of PNG
  --label-size PX      size of the label text (default 19)
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
W, H, TOP, BOTTOM = 1400, 1000, 72, 46                 # picture, title bar, foot bar


def take_option(argv, name):
    """Remove "name value" from argv and return the value (None if absent)."""
    if name not in argv:
        return None
    i = argv.index(name)
    value = argv[i + 1]
    del argv[i:i + 2]
    return value


OPT = {n: take_option(sys.argv, "--" + n) for n in ("lang", "out", "cache", "jpeg", "label-size")}
WORDS = json.load(open(OPT["lang"], encoding="utf-8")) if OPT["lang"] else None


def tr(text):
    """Translation of a visible string; without --lang the string itself."""
    if WORDS is None or not any(ch.isalpha() for ch in text):
        return text
    if text not in WORDS:
        print("NO TRANSLATION", repr(text))
    return WORDS.get(text, text)


# =================================================================================================
# PART 1: labels, runs in the system Python (Pillow)
# =================================================================================================
def draw_labels(spec_file):
    from PIL import Image, ImageDraw, ImageFont
    fonts = {}

    def font(size, bold=False):
        if (size, bold) not in fonts:
            for name in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
                try:
                    fonts[size, bold] = ImageFont.truetype(name, size)
                    break
                except OSError:
                    continue
        return fonts[size, bold]

    COL = {"k": (200, 0, 85), "g": (20, 120, 0), "r": (190, 20, 10), "n": (25, 30, 38), "o": (190, 90, 0)}

    def wrap(d, text, f, width):
        out = []
        for para in text.split("\n"):
            line = ""
            for w in para.split(" "):
                t = (line + " " + w).strip()
                if d.textlength(t, font=f) <= width or not line:
                    line = t
                else:
                    out.append(line)
                    line = w
            out.append(line)
        return out

    def spread(items, lo, hi, gap):
        """items: [wanted centre, size]; shift the centres so that nothing overlaps, keep the order."""
        n = len(items)
        pos = [q for q, _ in items]
        for _ in range(400):
            moved = False
            for i in range(n - 1):
                need = (items[i][1] + items[i + 1][1]) / 2 + gap
                if pos[i + 1] - pos[i] < need - 0.01:
                    mid = (pos[i] + pos[i + 1]) / 2
                    pos[i], pos[i + 1] = mid - need / 2, mid + need / 2
                    moved = True
            for i in range(n):
                q = min(max(pos[i], lo + items[i][1] / 2), hi - items[i][1] / 2)
                moved |= abs(q - pos[i]) > 0.01
                pos[i] = q
            if not moved:
                break
        return pos

    def annotate(d, labels, box, size=19, colw=262):
        """Labels in columns (left/right) or rows (top/bottom) along the edges of box, with leader lines."""
        x0, y0, x1, y1 = box
        f = font(size)
        todo = []
        for side in ("left", "right", "top", "bottom"):
            ls = [q for q in labels if (q.get("side") or ("left" if q["x"] < (x0 + x1) / 2 else "right")) == side]
            horizontal = side in ("top", "bottom")
            ls.sort(key=lambda q: q["x"] if horizontal else q["y"])
            sized = []
            for q in ls:
                lines = wrap(d, q["text"], f, q.get("w", colw) - 18)
                w = max(d.textlength(t, font=f) for t in lines) + 18
                sized.append((q, lines, w, len(lines) * (size + 5) + 11))
            if horizontal:
                pos = spread([[q["x"], w] for q, _, w, _ in sized], x0 + 6, x1 - 6, 6)
            else:
                pos = spread([[q["y"], h] for q, _, _, h in sized], y0 + 8, y1 - 8, 9)
            for (q, lines, w, h), p in zip(sized, pos):
                if side == "left":
                    r = (x0 + 10, p - h / 2, x0 + 10 + w, p + h / 2)
                    a = (r[2], p)
                elif side == "right":
                    r = (x1 - 10 - w, p - h / 2, x1 - 10, p + h / 2)
                    a = (r[0], p)
                elif side == "top":
                    r = (p - w / 2, y0 + 8, p + w / 2, y0 + 8 + h)
                    a = (p, r[3])
                else:
                    r = (p - w / 2, y1 - 8 - h, p + w / 2, y1 - 8)
                    a = (p, r[1])
                todo.append((q, lines, r, a))
        for q, _, r, a in todo:                          # all leader lines under all boxes
            c = COL[q.get("c", "n")]
            b = (q["x"], q["y"])
            d.line([a, b], fill=(255, 255, 255), width=6)
            d.line([a, b], fill=c, width=3)
            d.ellipse([b[0] - 6, b[1] - 6, b[0] + 6, b[1] + 6], fill=c, outline=(255, 255, 255), width=2)
        for q, lines, r, a in todo:
            c = COL[q.get("c", "n")]
            d.rounded_rectangle(r, 6, fill=(255, 255, 255), outline=c, width=2)
            for i, t in enumerate(lines):
                d.text((r[0] + 9, r[1] + 5 + i * (size + 5)), t, font=f, fill=c)

    zoom = float(OPT["label-size"] or 19) / 19
    for sp in json.load(open(spec_file, encoding="utf-8")):
        for name in ("title", "sub", "foot"):
            sp[name] = tr(sp.get(name) or "")
        if OPT["out"]:
            sp["out"] = os.path.join(OPT["out"], os.path.basename(sp["out"]))
        w, h = sp.get("size", (W, H))
        im = Image.new("RGB", (w, h), (238, 240, 243))
        d = ImageDraw.Draw(im)
        for p in sp["panels"]:
            base = Image.open(p["base"]).convert("RGB")
            im.paste(base, tuple(p["at"]))
        for p in sp["panels"]:
            x, y = p["at"]
            pw, ph = p["size"]
            labels = [dict(q, x=q["x"] + x, y=q["y"] + y, text=tr(q["text"])) for q in p["labels"]]
            for q in labels:
                if "w" in q:
                    q["w"] *= zoom
            annotate(d, labels, (x, y + (40 if p.get("caption") else 0), x + pw, y + ph), round(p.get("fs", 19) * zoom), p.get("colw", 262) * zoom)
            if p.get("caption"):
                d.rectangle((x, y, x + pw, y + 40), fill=(30, 60, 95))
                d.text((x + 12, y + 7), tr(p["caption"]), font=font(22, True), fill=(255, 255, 255))
        if sp.get("table"):
            t = sp["table"]
            x, y = t["at"]
            for r, row in enumerate(t["rows"]):
                c = "n"
                if isinstance(row, dict):
                    c, row = row["c"], row["cells"]
                rh = t.get("rh", 30)
                d.rectangle((x, y + r * rh, x + sum(t["cols"]), y + (r + 1) * rh), fill=(214, 220, 228) if r == 0 else (255, 235, 243) if c == "k" else (255, 255, 255), outline=(170, 176, 185))
                xx = x
                for cell, cw in zip(map(tr, row), t["cols"]):
                    if d.textlength(cell, font=font(18, r == 0 or c == "k")) > cw - 10:
                        print("TOO LONG", sp["out"], cell)
                    d.text((xx + 8, y + r * rh + (rh - 24) // 2), cell, font=font(18, r == 0 or c == "k"), fill=COL[c])
                    xx += cw
        if sp.get("note"):
            x, y, text = sp["note"]
            d.text((x, y), tr(text), font=font(20, True), fill=COL["n"])
        d.rectangle((0, 0, w, TOP), fill=(255, 255, 255))
        d.line((0, TOP, w, TOP), fill=(170, 176, 185), width=2)
        x = 16
        if sp.get("no"):
            d.rounded_rectangle((12, 10, 12 + 56, 62), 8, fill=(30, 60, 95))
            tw = d.textlength(sp["no"], font=font(32, True))
            d.text((40 - tw / 2, 17), sp["no"], font=font(32, True), fill=(255, 255, 255))
            x = 82
        d.text((x, 8), sp["title"], font=font(28, True), fill=(20, 24, 30))
        d.text((x, 43), sp.get("sub", ""), font=font(19), fill=(70, 76, 85))
        if sp.get("foot"):
            fc = {"r": (178, 24, 14), "n": (30, 60, 95)}[sp.get("fc", "n")]
            d.rectangle((0, h - BOTTOM, w, h), fill=fc)
            d.text((16, h - BOTTOM + 11), sp["foot"], font=font(20, True), fill=(255, 255, 255))
        for name, s, b in (("title", 28, True), ("sub", 19, False), ("foot", 20, True)):
            if sp.get(name) and d.textlength(sp[name], font=font(s, b)) + x > w - 8:
                print("TOO LONG", sp["out"], name)
        if OPT["jpeg"]:
            sp["out"] = os.path.splitext(sp["out"])[0] + ".jpg"
            jw = int(OPT["jpeg"])
            im.resize((jw, round(h * jw / w)), Image.LANCZOS).save(sp["out"], quality=82, optimize=True, progressive=True)
        else:
            im.save(sp["out"], optimize=True)
        print("PICTURE", os.path.basename(sp["out"]))


if "--labels" in sys.argv:
    draw_labels(sys.argv[sys.argv.index("--labels") + 1])
    sys.exit(0)

# =================================================================================================
# PART 2: scene, runs in Blender
# =================================================================================================
sys.path.insert(0, HERE)
import math  # noqa: E402

import bpy  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as c  # noqa: E402
import kit as k  # noqa: E402

V = Vector
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
TMP = OPT["cache"] or tempfile.mkdtemp(prefix="immo_")
c.reset_scene()
sc = bpy.context.scene
sc.name = "Repair"


def load_objects(path, collection, names, target):
    """Append single objects (names = prefixes, None = all) of a part file."""
    with bpy.data.libraries.load(os.path.join(ROOT, "parts", path), link=False) as (src, dst):
        dst.collections = [collection]
    col = dst.collections[0]
    col.name = "loading"
    out = []
    tgt = k.collection(target)
    for o in list(col.all_objects):
        if names is None or any(o.name.startswith(n) for n in names):
            tgt.objects.link(o)
            out.append(o)
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(col)
    return out


parts = load_objects("Immobiliser_L3.blend", "Immobiliser", None, "Immobiliser")
DASH = ["Dashboard", "Heater_controls", "Hazard_switch", "Onboard_monitor", "Clock", "Instrument_hood", "Dash_panel", "Glovebox_lid", "Steering_wheel", "Steering_column", "Stalk", "Glovebox_bin"]
LOW = ["Pedal", "Gear_lever", "Floor_carpet"]
dash = load_objects("Interior_L3.blend", "Interior", DASH, "Context_dash")
low = load_objects("Interior_L3.blend", "Interior", LOW, "Context_floor")
body = load_objects("Body_L2.blend", "Body", ["Floor_front", "Tunnel", "Wall_engine_bay"], "Context_body")
for m in bpy.data.materials:                              # materials that Immobiliser_L3.py added are usable by name here too
    k._DEFS.setdefault(m.name.removeprefix("mat_"), ((0.5, 0.5, 0.5, 1), 0.0, 0.5))
O = bpy.data.objects
bridge = O["Bridge_9_18"]
bridge.hide_render = bridge.hide_viewport = False


def bsdf(mat):
    return next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


def flat(name, rgba, emit=0.0, rough=0.6):
    m = k.add_material(name, rgba, 0, rough)
    if emit:
        bsdf(m).inputs["Emission Color"].default_value = (*rgba[:3], 1)
        bsdf(m).inputs["Emission Strength"].default_value = emit
    return m


# blacks are lifted a little here: this file is for reading, not for realism
for nm, v in (("mat_plastic_black", 0.045), ("mat_plug_black", 0.065), ("mat_tape", 0.050), ("mat_console_dark", 0.060), ("mat_console", 0.17), ("mat_rubber", 0.04), ("mat_chip", 0.035),
              ("mat_wire_black", 0.03), ("mat_carpet_grey", 0.11)):
    m = bpy.data.materials.get(nm)
    if m:
        bsdf(m).inputs["Base Color"].default_value = (v, v, v * 1.06, 1)
flat("body_paint", (0.50, 0.52, 0.55, 1))
for o in body:
    o.data.materials.clear()
    o.data.materials.append(k.M.carpet_grey if o.name.startswith("Tunnel") else k.M.body_paint)
GHOST = flat("ghost", (0.55, 0.62, 0.70, 0.07), 0.0, 0.9)
ARROW = flat("arrow", (1.0, 0.55, 0.0, 1), 0.7)
flat("meter_yellow", (0.85, 0.60, 0.03, 1), 0.1)
flat("screen", (0.45, 0.60, 0.42, 1), 0.3)
flat("batt", (0.05, 0.05, 0.055, 1))
flat("text", (0.02, 0.03, 0.05, 1), 0.0)
flat("caption_back", (0.95, 0.95, 0.95, 1), 0.6)
flat("led_ok", (0.05, 0.9, 0.1, 1), 1.0)
flat("live", (0.90, 0.03, 0.02, 1), 0.4)


def ghosts(objs, prefix="ghost_"):
    """See-through twins that share the mesh."""
    out = []
    for o in objs:
        g = o.copy()
        g.name = prefix + o.name
        k.collection("Ghosts").objects.link(g)
        for s in g.material_slots:
            s.link = "OBJECT"
            s.material = GHOST
        out.append(g)
    return out


g_dash = ghosts([o for o in dash if o.name.split(".")[0] in ("Dashboard", "Dash_panel_driver", "Dash_panel_passenger", "Glovebox_lid", "Steering_wheel", "Steering_column_cowl_lower",
                                                                "Steering_column_cowl_upper", "Instrument_hood")])
g_cons = ghosts([O[n] for n in ("Console_side_right", "Console_side_left", "Console_frame", "Radio_blank", "Heater_unit_lower")])
g_low = ghosts([o for o in low if o.name.startswith(("Gear_lever", "Pedal"))])

# --- props ---------------------------------------------------------------------------------------
PR = "Props"


def prop(name, note):
    return k.Part(name, PR, 3, "prop of the walk-through, not a car part model", note)


BC = V((0.232, 0.482, 0.655))                             # battery position from bay_layout.py
P = prop("Battery", "battery in the engine bay (simple prop; position read off the photos of this car)")
P.box(BC, (0.245, 0.175, 0.170), "batt", 0.006)
P.box(BC + V((0, 0, 0.087)), (0.235, 0.165, 0.012), "batt", 0.004)
NEG, POS = BC + V((0.085, 0.060, 0.093)), BC + V((-0.085, 0.060, 0.093))
for q, t, m in ((NEG, "-", "mark_white"), (POS, "+", "live")):
    P.cyl(q, q + V((0, 0, 0.018)), 0.0090, "tin", 0.0080)
    P.text(t, q + V((0, -0.038, 0.0005)), (0, 0, 1), (-1, 0, 0), 0.050, m, 0.0005)
P.box(POS + V((0, 0, 0.010)), (0.030, 0.026, 0.014), "live", 0.003)
P.tube([POS + V((-0.012, 0, 0.012)), POS + V((-0.06, 0.02, 0.02)), POS + V((-0.12, 0.05, -0.05)), POS + V((-0.16, 0.06, -0.16))], 0.006, "live", 8, 12)
batt = P.done()
P = prop("Battery_clamp_minus", "clamp of the battery minus cable; 10 mm spanner (size assumed)")
P.lathe(NEG + V((0, 0, 0.003)), (0, 0, 1), [(0.0090, 0), (0.0150, 0), (0.0150, 0.012), (0.0090, 0.012)], "steel", 28, True)
P.box(NEG + V((0.018, 0, 0.009)), (0.016, 0.014, 0.012), "steel", 0.001)
P.bolt(NEG + V((0.019, -0.007, 0.009)), (0, -1, 0), 0.006, "steel", 0.010)
P.tube([NEG + V((0.022, 0, 0.009)), NEG + V((0.045, 0.004, 0.012)), NEG + V((0.075, 0.03, -0.03)), NEG + V((0.085, 0.05, -0.12))], 0.0065, "wire_black", 8, 12)
clamp = P.done()


def arrow(name, a, b, r=0.004):
    P = prop(name, "movement arrow")
    a, b = V(a), V(b)
    d = (b - a).normalized()
    P.cyl(a, b - d * r * 4, r, "arrow")
    P.cyl(b - d * r * 4, b, r * 2.4, "arrow", 0.0002)
    return P.done()


PLUG = Matrix.Translation((-0.7025, -0.1175, 0.6255)) @ Matrix(((0, 0, -1), (0, -1, 0), (-1, 0, 0))).to_4x4()       # as in Immobiliser_L3.py
cav = lambda i: ((5.5 - i) * 0.0035, 0.0010) if i <= 10 else ((15.5 - i) * 0.0035, -0.0050)
POSE_A = Matrix.Translation((-0.032, -0.014, 0.0)) @ PLUG                                                                 # pulled off the unit
POSE_B = Matrix.Translation((-0.800, -0.225, 0.612)) @ Matrix(((-1, 0, 0), (0, 0, 1), (0, 1, 0))).to_4x4()              # contacts to the viewer, latch up
OBD = V((-0.862, 0.186, 0.757))
obd_pin = lambda i: OBD + V((0, -0.0030 if i <= 8 else 0.0030, 0.0140 - 0.0040 * ((i - 1) % 8)))


def ecu_pin(i):
    row, idx, off = (0, i - 1, 0) if i <= 19 else (1, i - 20, 0.5) if i <= 37 else (2, i - 38, 0.5)
    return V((-0.7095 - 0.045 + 0.005 * (idx + off), -0.116, 0.5160 + 0.0065 * (1 - row)))


def meter(name, center, red, black, reading, turn=0, size=1.0):
    """Multimeter with two probes: red/black = (tip, direction from the tip to the handle)."""
    P = prop(name, "multimeter")
    ce = V(center)
    P.box((0, 0, 0), (0.070, 0.022, 0.120), "meter_yellow", 0.006)
    P.box((0, -0.0115, 0.034), (0.052, 0.002, 0.030), "screen", 0.0005)
    P.text(reading, (0, -0.0128, 0.034), (0, -1, 0), (0, 0, 1), 0.016, "text", 0.0002)
    P.lathe((0, -0.0110, -0.012), (0, -1, 0), [(0.016, 0), (0.015, 0.005), (0, 0.005)], "batt", 28)
    P.box((0, -0.0170, -0.004), (0.003, 0.002, 0.014), "mark_white")
    P.transform(Matrix.Translation(ce) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4))
    R = Matrix.Rotation(math.radians(turn), 3, "Z") @ Matrix.Scale(size, 3)
    for (tip, d), m, dx in ((red, "live", 0.014), (black, "batt", -0.014)):
        tip, d = V(tip), V(d).normalized()
        P.cyl(tip, tip + d * 0.020, 0.0007, "tin", 0.0010, 10)
        P.cyl(tip + d * 0.018, tip + d * 0.026, 0.0016, m, 0.0036, 16)
        P.cyl(tip + d * 0.026, tip + d * 0.085, 0.0036, m, 0.0046, 16)
        end, jack = tip + d * 0.085, ce + R @ V((dx, -0.012, -0.050))
        P.tube([end, end + d * 0.03, (end + jack) / 2 + V((0, -0.02, -0.06)), jack + R @ V((0, -0.025, -0.01)), jack], 0.0017, m, 10, 8)
    return P.done()


m_K = POSE_B @ V((*cav(9), 0.001))
m9 = meter("Meter_9_to_OBD7", (-0.990, -0.140, 0.640), (POSE_B @ V((*cav(9), 0.002)), (-0.25, -1, 0.35)), (obd_pin(7) + V((0.004, 0, 0)), (-1, -0.35, -0.10)), "0.3", -40)
m18o = meter("Meter_18_to_OBD7", (-0.990, -0.140, 0.640), (POSE_B @ V((*cav(18), 0.002)), (-0.25, -1, -0.35)), (obd_pin(7) + V((0.004, 0, 0)), (-1, -0.35, -0.10)), "0.3", -40)
ECU_OFF = Matrix.Translation((-0.010, -0.085, 0.0)) @ Matrix.Translation((-0.785, -0.143, 0.517)) @ Matrix.Rotation(math.radians(80), 4, "X") @ Matrix.Translation((0.785, 0.143, -0.517))    # contacts turned up
m18 = meter("Meter_18_to_ECU55", (-0.850, -0.330, 0.450), (POSE_B @ V((*cav(18), 0.002)), (0.75, -1, 0.10)), (ECU_OFF @ (ecu_pin(55) + V((0, 0.001, 0))), (0.75, -0.55, 0.9)), "0.2", -35)
m12 = meter("Meter_OBD_voltage", (-0.955, 0.112, 0.712), (obd_pin(16) + V((0.004, 0, 0)), (-0.6, 1, -0.55)), (obd_pin(4) + V((0.004, 0, 0)), (-0.6, 1, 0.55)), "12.5", -78, 0.7)
P = prop("Diagnostic_reader", "diagnostic adapter (K-line capable) in the socket")
P.box(OBD + V((-0.008, 0, 0)), (0.030, 0.0130, 0.0350), "batt", 0.001)
P.box(OBD + V((-0.045, 0, 0)), (0.046, 0.0260, 0.0500), "lead_blue", 0.004)
P.text("K-LINE", OBD + V((-0.045, -0.0131, 0.004)), (0, -1, 0), (0, 0, 1), 0.0105, "mark_white", 0.0002)
P.ball(OBD + V((-0.069, 0, 0.012)), 0.0030, "led_ok")
P.tube([OBD + V((-0.066, 0, -0.012)), OBD + V((-0.095, -0.005, -0.03)), OBD + V((-0.12, -0.02, -0.12)), OBD + V((-0.13, -0.06, -0.24))], 0.0028, "wire_black", 8, 10)
reader = P.done()
bv = lambda q: POSE_B @ V(q)
arrows = {
    "minus": arrow("Arrow_minus", NEG + V((0, 0, 0.055)), NEG + V((0, 0, 0.110)), 0.006),
    "trim_r": arrow("Arrow_trim_right", (-0.66, -0.200, 0.545), (-0.66, -0.275, 0.545), 0.006),
    "trim_l": arrow("Arrow_trim_left", (-0.700, 0.215, 0.545), (-0.780, 0.215, 0.545), 0.006),
    "plug": arrow("Arrow_plug", (-0.722, -0.152, 0.590), (-0.772, -0.152, 0.590), 0.0035),
    "bridge": arrow("Arrow_bridge", bv((0.012, 0.012, -0.050)), bv((0.012, 0.012, -0.015)), 0.0025),
    "ecu": arrow("Arrow_ECU", (-0.690, -0.150, 0.558), (-0.620, -0.150, 0.558), 0.005),
}
for o in [o for o in O if o.get("system") == PR]:
    ce = sum((V(b) for b in o.bound_box), V((0, 0, 0))) / 8
    o.data.transform(Matrix.Translation(-ce))
    o.location = ce
bpy.context.view_layer.update()
BASE = {o: o.matrix_world.copy() for o in O if o.type == "MESH"}

TIED = Matrix.Translation((-0.800, -0.165, 0.625)) @ Matrix.Rotation(math.radians(-82), 4, "Z") @ PLUG.to_3x3().to_4x4()   # beside the unit, bridge visible
# --- wires that follow the plugs: shape keys with a fading rigid motion ------------------------------------
PLUG_WIRES = [o for o in parts if o.name.startswith("Wire_immo_")] + [O["Tie_immobiliser_wires"]]
ECU_FAR = Matrix.Translation((-0.050, -0.105, -0.030)) @ Matrix.Translation((-0.77, -0.14, 0.517)) @ Matrix.Rotation(math.radians(-20), 4, "Z") @ Matrix.Translation((0.77, 0.14, -0.517))


def follow(o, name, motion, centre, near, far, pin=None):
    """Shape key: vertices closer than `near` to centre move rigidly with `motion`, fading to nothing at `far` and at the point `pin`."""
    if not o.data.shape_keys:
        o.shape_key_add(name="Basis", from_mix=False)
    key = o.shape_key_add(name=name, from_mix=False)
    mw, inv = BASE[o], BASE[o].inverted()
    q1, piv = motion.to_quaternion(), V(centre)
    shift = motion @ piv - piv
    for i, v in enumerate(o.data.vertices):
        p = mw @ v.co
        t = min(1, max(0, (far - (p - piv).length) / (far - near)))
        w = t * t * (3 - 2 * t)
        if pin is not None:
            t = min(1, max(0, ((p - pin).length - 0.022) / 0.055))
            w *= t * t * (3 - 2 * t)
        if w:
            r = Matrix.Identity(3).to_quaternion().slerp(q1, w).to_matrix()
            key.data[i].co = inv @ (piv + r @ (p - piv) + shift * w)
    key.value = 0


wc = PLUG @ V((0, -0.002, 0.030))
W18 = O["Wire_immo_18_K_to_ECU"]
e18 = min((BASE[W18] @ v.co for v in W18.data.vertices), key=lambda q: q.z)     # its end at the ECU plug
for o in PLUG_WIRES:
    pin = e18 if o is W18 else None
    follow(o, "pulled", POSE_A @ PLUG.inverted(), wc, 0.020, 0.140, pin)
    follow(o, "tied", TIED @ PLUG.inverted(), wc, 0.022, 0.170, pin)
    follow(o, "in_hand", POSE_B @ PLUG.inverted(), wc, 0.022, 0.190, pin)
ec = V((-0.785, -0.143, 0.517))
for o in (O["Harness_control_unit"], O["Wire_immo_18_K_to_ECU"], O["Harness_relay_block"]):
    pin = wc if o is W18 else None
    follow(o, "ecu_plug_off", ECU_OFF, ec, 0.028, 0.120, pin)
    follow(o, "ecu_plug_far", ECU_FAR, ec, 0.028, 0.150, pin)

# =================================================================================================
# TIMELINE
# =================================================================================================
FR = 25
names = lambda *p: [o for o in BASE if any(o.name.startswith(q) for q in p)]
INNER = [o for o in parts if o.name.startswith(("ECU_board", "ECU_EEPROM", "APS4_"))]
UNIT = names("Immobiliser_APS", "Immobiliser_header", "Immobiliser_back", "APS4_")
ECUS = names("Control_unit_ECU", "ECU_", "Bolt_ECU")
ECUG = ECUS + names("Bracket_ECU_plastic")
SCR_R, SCR_L = names("Screw_console_right"), names("Screw_console_left")
TRIM_R, TRIM_L = O["Console_side_right"], O["Console_side_left"]
PLUGO, LOCK55, PLUG55 = O["Connector_immobiliser_plug"], O["Lock_ECU_plug"], O["Connector_ECU_55"]
CAR = [o for o in parts if o is not bridge]
FULL = CAR + dash + low + body
less = lambda base, *drop: [o for o in base if not any(o is d or (isinstance(d, (list, tuple)) and o in d) for d in drop)]
T = lambda *v: Matrix.Translation(v)

state = {"pose": {}, "keys": {}}                           # accumulated over the steps
segments = []


def pose(objs, m):
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        state["pose"][o] = m


def step(code, no, title, sub, foot, cam, show, labels=(), fc="n", jump=False, moves=(), keys=None, **kw):
    """moves: [(objects, world matrix applied to the rest position)]."""
    for objs, m in moves:
        pose(objs, m)
    if keys is not None:
        state["keys"] = keys
    segments.append(dict(code=code, no=no, title=title, sub=sub, foot=foot, cam=cam, show=set(show), labels=labels, fc=fc, jump=jump, pose=dict(state["pose"]), keys=dict(state["keys"]), **kw))


pt = lambda o, dx=0, dy=0, dz=0: (lambda: (O[o].matrix_world.translation + V((dx, dy, dz))))
pb = lambda i, z=0.0, m=POSE_B: (lambda: m @ V((*cav(i), z)))
at = lambda *v: (lambda: V(v))
RIGHT_IN = less(FULL, TRIM_R, SCR_R)
OPEN = less(FULL, TRIM_R, TRIM_L, SCR_R, SCR_L)

step("00_overview", "0", "Overview: where everything is", "Seen from the passenger seat through a transparent dash and console. Magenta = the diagnostic line (K-line).",
     "Tester gets no answer but the engine runs? First suspect: the magenta line is cut at the immobiliser plug.",
     ((-1.42, -0.72, 1.02), (-0.755, 0.070, 0.655), 30),
     less(CAR, TRIM_R, TRIM_L, SCR_R, SCR_L, names("Console_frame", "Radio_blank", "Heater_unit_lower", "Fuse_box_lid"), INNER) + body + g_dash + g_cons + g_low + names("Floor_carpet"),
     [("Immobiliser unit APS-4", pt("Immobiliser_APS", 0, -0.017, 0.03), "right", "n"), ("Immobiliser plug: the K-line passes through pins 9 and 18", pt("Connector_immobiliser_plug"), "right", "k"),
      ("Engine control unit (ECU) Bosch MP7.0", pt("ECU_lid", 0.06, -0.03), "right", "n"), ("Relays and fuses of the engine management", pt("Relay_fan"), "right", "n"),
      ("Diagnostic socket (OBD), pin 7 = K-line", pt("OBD_socket"), "left", "k"), ("Status indicator with LED", pt("Immobiliser_indicator"), "left", "n"),
      ("Ignition lock", pt("Ignition_lock", 0, 0, 0.02), "left", "n"), ("Main fuse box", pt("Fuse_housing", 0, -0.04), "left", "n"),
      ("Gear lever", at(-0.965, 0, 0.53), "left", "n"), ("Heater pipes: a leak here drips on the electronics (inference)", pt("Heater_hoses_leak_zone"), "right", "o")])
step("01_battery_off", "1", "Battery minus off", "Ignition off, key out. Loosen the clamp nut on the MINUS pole (about 10 mm), lift the clamp off, push it aside.",
     "First measure: at least 12.4 V at rest. Read and write down fault codes before you clear anything.",
     ((0.62, 0.10, 1.16), (0.262, 0.470, 0.700), 40), [batt, clamp, arrows["minus"]],
     [("MINUS clamp: take this one off first", lambda: NEG + V((0.035, 0.035, 0.046)), "right", "n"), ("PLUS: leave it on, do not touch it with the spanner", lambda: POS + V((0, 0, 0.017)), "right", "r"),
      ("Battery, in the engine bay on the left of the car", at(BC.x + 0.02, BC.y - 0.087, BC.z + 0.02), "left", "n")],
     moves=[(clamp, T(0.035, 0.035, 0.035)), (arrows["minus"], T(0.035, 0.035, -0.012))])
step("02_locate", "2", "Find the console in the passenger footwell", "Kneel in front of the passenger seat, look at the side of the console between dash and gear lever.",
     "Before removing anything: does the indicator LED flash? Do the cheap checks at the diagnostic socket first.",
     ((-1.40, -0.86, 0.98), (-0.775, -0.040, 0.625), 29), FULL,
     [("Right side trim: ECU and immobiliser are behind it", pt("Console_side_right", 0.02, -0.005, -0.02), "right", "n"), ("Gear lever", at(-1.02, 0, 0.64), "left", "n"),
      ("Console rear: pocket, ashtray (layout estimated)", at(-0.852, -0.02, 0.575), "left", "n"), ("Glovebox", at(-0.905, -0.40, 0.77), "right", "n"), ("Carpet: feel whether it is wet", at(-0.62, -0.28, 0.24), "right", "n")])
for i, s in enumerate(SCR_R):
    pose(s, T(0, -0.030, 0.003))
step("03_right_screws_out", "3", "Undo the 3 screws of the right side trim", "Two at the rear edge next to the gear lever, one at the upper front corner (glovebox drawn transparent here).",
     "Slotted or Phillips, whichever is fitted. The number of screws comes from one manual: look for extra ones.",
     ((-1.17, -0.70, 0.735), (-0.735, -0.155, 0.585), 38), less(FULL, names("Glovebox", "Dash_panel_passenger")) + names("ghost_Glovebox", "ghost_Dash_panel_passenger"),
     [("Screw 1", pt("Screw_console_right_1"), "left", "o"), ("Screw 2", pt("Screw_console_right_2"), "left", "o"), ("Screw 3, front corner", pt("Screw_console_right_3"), "right", "o"),
      ("Right side trim", pt("Console_side_right", 0.03, -0.004, -0.03), "right", "n")])
step("04_right_trim_off", "4", "Take the right side trim off", "Pull it straight out towards you. It is brittle when cold: do not lever at the screw holes.",
     "Do not pull any plug yet. First look and take photos.",
     ((-1.17, -0.76, 0.735), (-0.735, -0.175, 0.545), 31), less(FULL, SCR_R) + [arrows["trim_r"]],
     [("Trim comes off sideways, into the footwell", pt("Console_side_right", -0.04, 0, -0.05), "right", "n"), ("Immobiliser unit", pt("Immobiliser_APS", 0, -0.017, 0.03), "left", "n"), ("ECU, plug towards you", pt("Connector_ECU_55", -0.02), "left", "n"),
      ("Relays and fuses", pt("Relay_main"), "left", "n")],
     moves=[(TRIM_R, T(0.05, -0.200, -0.105) @ T(-0.71, -0.16, 0.54) @ Matrix.Rotation(math.radians(38), 4, "X") @ T(0.71, 0.16, -0.54))])
for s in SCR_L:
    pose(s, T(-0.020, 0.095, 0.003))
step("05_left_trim_off", "5", "Left side trim (only if you need more room)", "Driver's side. 2 screws at the rear edge, then slide the trim BACKWARDS so that its front unhooks.",
     "Not needed for the bridge. Skip it if you can reach the immobiliser plug from the passenger side.",
     ((-1.22, 0.62, 0.70), (-0.740, 0.120, 0.590), 34), less(RIGHT_IN, names("Steering_wheel", "Pedal_brake", "Pedal_clutch", "Pedal_accelerator")) + [arrows["trim_l"]],
     [("Screw 1", pt("Screw_console_left_1"), "right", "o"), ("Screw 2", pt("Screw_console_left_2"), "right", "o"), ("Slide backwards first, then out", pt("Console_side_left", 0.02, 0.003, -0.03), "left", "n"),
      ("Diagnostic socket on its metal holder", pt("OBD_socket"), "left", "k")],
     moves=[(TRIM_L, T(-0.050, 0.055, -0.004))])
step("06_look_first", "6", "Look: is the unit there? Is its plug on? Is there already a bridge?", "From top to bottom: immobiliser, ECU, relay block. Take photos before you touch anything.",
     "Green or white deposits on the plugs = coolant or water got in. Clean and dry them before measuring.",
     ((-1.02, -0.66, 0.715), (-0.722, -0.110, 0.555), 40), OPEN,
     [("Immobiliser unit, upright. Missing? Then only its plug hangs here", pt("Immobiliser_APS", 0.01, -0.017, 0.035), "right", "n"), ("Its 20-way plug. Look for a wire loop between two contacts", pt("Connector_immobiliser_plug", 0, -0.01), "left", "k"),
      ("Magenta: K-line to the ECU", at(-0.800, -0.138, 0.560), "left", "k"), ("ECU with its 55-way plug", pt("Connector_ECU_55", 0.0, -0.018), "right", "n"), ("Main relay", pt("Relay_main", 0, -0.013), "left", "n"),
      ("Fuse F2: ECU supply", pt("Fuse_F2_ECU", 0, -0.007, 0.009), "right", "n")])
step("07_unplug_immobiliser", "7", "Release the latch and pull the immobiliser plug", "Press the latch in the middle of the long side, pull on the plug body, never on the wires.",
     "Battery must be OFF. Do not plug an old unit back in just to try it: it can lock the ECU.",
     ((-0.965, -0.420, 0.700), (-0.728, -0.120, 0.612), 42), OPEN + [arrows["plug"]],
     [("Press this latch", lambda: POSE_A @ V((0, 0.0150, 0.0215)), "left", "o"), ("Pull this way (drawn: towards the rear of the car)", pt("Arrow_plug", -0.015), "left", "o"), ("Unit stays where it is, or comes off with 2 nuts (8 mm, not confirmed)", pt("Nut_immobiliser_2"), "right", "n"),
      ("Socket of the unit with 20 pins", at(-0.712, -0.119, 0.644), "right", "n"), ("9 wires in the plug, 11 positions are empty", lambda: POSE_A @ V((0.006, -0.004, 0.040)), "left", "n")],
     fc="r", moves=[(PLUGO, POSE_A @ PLUG.inverted())], keys={"pulled": 1.0})
step("08_count_pins", "8", "Count from the latch: its row is 1 to 10", "Latch up, contacts facing you (this end goes into the unit): 1 is at the left, 10 is at the right.",
     "From the back (wire side) it is mirrored: 10 is at the left. The drawn numbers are only an aid.",
     ((-0.772, -0.390, 0.655), (-0.800, -0.222, 0.609), 50), OPEN,
     [("Row at the latch: 1 to 10", pb(3), "left", "n"), ("1", lambda: POSE_B @ V((cav(1)[0], 0.0054, 0)), "left", "n"), ("9: one before the end", pb(9), "right", "k"), ("18: third from the same end, other row", pb(18), "right", "k"),
      ("Other row: 11 to 20", pb(13), "left", "n"), ("Latch", lambda: POSE_B @ V((0, 0.0130, 0.003)), "right", "n")],
     fc="r", moves=[(PLUGO, POSE_B @ PLUG.inverted()), (bridge, POSE_B @ T(0, 0, -0.050) @ PLUG.inverted())], keys={"in_hand": 1.0}, rename=True)
g_show = less(OPEN, dash, names("Console_frame", "Radio_blank", "Heater_unit_lower", "Fuse_box_lid", "Gear_lever", "Pedal"), INNER) + [g for g in g_dash if "Steering_wheel" not in g.name and "Glovebox" not in g.name] + names("ghost_Console_frame", "ghost_Radio")
step("08b_prove_contact_9", "8b", "Prove contact 9 BEFORE you fit the bridge: plug 9 to OBD 7", "Battery OFF, meter on ohms. One probe on contact 9 of the immobiliser plug, the other on pin 7 of the diagnostic socket.",
     "About 0 ohm = right contact. No connection: count again from the latch, you may be at the wrong end.",
     ((-1.34, -0.62, 0.86), (-0.840, -0.060, 0.640), 34), g_show + [m9],
     [("Red probe on plug contact 9", pb(9, 0.0), "right", "k"), ("Black probe on OBD pin 7", lambda: obd_pin(7), "left", "k"), ("About 0 ohm", at(-1.005, -0.150, 0.674), "left", "n"),
      ("No bridge yet. Also check: 16 to body about 0 ohm, 9 and 18 NOT connected to 6", pb(16), "right", "n"), ("ECU plug stays on for this test", pt("Connector_ECU_55", 0.01, -0.018), "right", "n")], fc="n")
step("09_bridge_9_18", "9", "Bridge 9 and 18", "First measure 9 to OBD 7 (step 8b). Then fit a short insulated wire with two male terminals that fit the contacts.",
     "6 (+12 V) and 16 (ground) are opposite each other: never bridge them. Afterwards tape the plug.",
     ((-0.740, -0.385, 0.670), (-0.800, -0.228, 0.609), 48), OPEN + [bridge],
     [("Bridge 9-18", lambda: POSE_B @ V((-0.0125, -0.002, -0.041)), "right", "g"), ("Terminal in 9: to the diagnostic socket", pb(9, -0.010), "right", "k"), ("Terminal in 18: to the ECU", pb(18, -0.010), "right", "k"),
      ("6 = +12 V, live. Keep clear", pb(6), "left", "r"), ("1", lambda: POSE_B @ V((cav(1)[0], 0.0054, 0)), "left", "n"), ("16 = ground. Keep clear", pb(16), "left", "n")],
     fc="r", moves=[(bridge, POSE_B @ PLUG.inverted())])
step("10_measure_line", "10", "Bridge fitted: measure again, plug 18 to OBD 7", "Battery still OFF, meter on ohms. One probe on contact 18 of the immobiliser plug, the other on pin 7 of the diagnostic socket.",
     "About 0 ohm = the bridge works. No connection = the bridge has bad contact or sits in the wrong contacts.",
     ((-1.34, -0.62, 0.86), (-0.840, -0.060, 0.640), 34), g_show + [bridge, m18o],
     [("Red probe on plug contact 18", pb(18, 0.0), "right", "k"), ("Black probe on OBD pin 7", lambda: obd_pin(7), "left", "k"), ("About 0 ohm", at(-1.005, -0.150, 0.674), "left", "n"),
      ("Bridge 9-18 is fitted", lambda: POSE_B @ V((-0.012, -0.002, -0.041)), "right", "g"), ("ECU plug stays on for this test", pt("Connector_ECU_55", 0.01, -0.018), "right", "n")], fc="n")
step("10b_measure_to_ecu", "10b", "Only if there is still no answer: plug 18 to ECU 55", "Battery OFF, wait 1 minute. Pull the ECU plug (clip at the cable end) and turn its contacts up. Thin probes, no force.",
     "About 0 ohm = the wire to the ECU is good. Then the fault is in the supply, the reader, or the ECU.",
     ((-1.03, -0.68, 0.98), (-0.775, -0.235, 0.530), 40), less(OPEN, dash) + [bridge, m18],
     [("Probe on plug pin 18", pb(18, 0.0), "left", "k"), ("Probe on ECU plug contact 55", lambda: ECU_OFF @ ecu_pin(55), "right", "k"), ("About 0 ohm", at(-0.872, -0.330, 0.487), "left", "n"), ("ECU plug, contacts turned up", lambda: ECU_OFF @ V((-0.750, -0.118, 0.523)), "left", "n"),
      ("Socket of the ECU", at(-0.690, -0.125, 0.527), "right", "n")],
     fc="r", moves=[([PLUG55, LOCK55], ECU_OFF)], keys={"in_hand": 1.0, "ecu_plug_off": 1.0})
step("11_voltages", "11", "All plugs back except the immobiliser, battery on: check the diagnostic socket", "Black probe on pin 4 or 5, red on the pin you check. The pin numbers come from diagrams and are not measured on this car yet.",
     "NEVER put voltage on pin 11: it feeds the fuel pump. Use a multimeter, never a test lamp.",
     ((-1.200, 0.090, 0.800), (-0.865, 0.170, 0.748), 46), less(OPEN, names("Steering_wheel", "Stalk")) + [bridge, m12],
     [("16: +12 V always. 0 V = the reader stays dark", lambda: obd_pin(16) + V((0.007, 0, 0)), "left", "r"), ("4 and 5: ground", lambda: (obd_pin(4) + obd_pin(5)) / 2 + V((0.007, 0, 0)), "right", "n"), ("7: K-line, ignition ON, reader unplugged: near battery voltage", lambda: obd_pin(7) + V((0.007, 0, 0)), "right", "k"),
      ("11: do NOT touch", lambda: obd_pin(11) + V((0.007, 0, 0)), "left", "r"), ("Here: 16 to 4 = battery voltage", at(-0.963, 0.096, 0.731), "right", "n")],
     fc="r", moves=[([PLUG55, LOCK55], Matrix.Identity(4))], keys={"in_hand": 1.0})
pose(reader, T(-0.075, 0, 0))
step("12_connect_reader", "12", "Connect the reader with ignition OFF, then switch on", "Use a K-line adapter and a program that knows Bosch MP7.0 (Euro 3). Generic OBD apps may stay silent.",
     "Write down and photograph all fault codes BEFORE clearing them.",
     ((-1.215, -0.020, 0.880), (-0.880, 0.185, 0.765), 36), less(OPEN, names("Steering_wheel")) + [bridge, reader],
     [("Diagnostic socket, right of the steering column", lambda: OBD + V((-0.010, -0.008, 0.0165)), "right", "k"), ("Reader", lambda: OBD + V((-0.045, -0.013, -0.012)), "right", "n"), ("1. plug in\n2. ignition on\n3. start the program", pt("Ignition_lock", -0.01, -0.01, 0.0), "left", "n"),
      ("Indicator: dead while the unit is unplugged, that is normal", at(-0.915, 0.170, 0.838), "left", "n")],
     moves=[(reader, Matrix.Identity(4))])
step("13_ecu_removal", "13", "Only if needed: take the ECU out", "Battery OFF. Loosen 2 nuts (10 mm), push the ECU forward off the studs, tilt it out, open the lock, pull the plug.",
     "Needed only for: reading the label, cleaning wet pins, or an ECU workshop. Not needed for diagnostics.",
     ((-1.06, -0.70, 0.76), (-0.700, -0.175, 0.530), 36), less(OPEN, INNER) + [bridge],
     [("2 nuts, 10 mm", pt("Nut_ECU_1"), "left", "o"), ("Slotted ears of the plastic tray slide off the studs", lambda: O["Bracket_ECU_plastic"].matrix_world @ (BASE[O["Bracket_ECU_plastic"]].inverted() @ V((-0.663, -0.130, 0.482))), "right", "n"),
      ("READ THIS LABEL: photograph it", lambda: O["ECU_lid"].matrix_world @ V((-0.022, 0, 0.004)), "right", "o"), ("Plug: press the clip at the cable end, swing it out", pt("Lock_ECU_plug", 0, 0, 0), "left", "n"),
      ("Pin 55 = K-line", lambda: O["Connector_ECU_55"].matrix_world @ (BASE[O["Connector_ECU_55"]].inverted() @ V((-0.667, -0.154, 0.516))), "left", "k")],
     fc="r", moves=[(ECUG, T(0.060, -0.180, -0.020) @ T(-0.71, -0.04, 0.51) @ Matrix.Rotation(math.radians(24), 4, "X") @ T(0.71, 0.04, -0.51)), ([PLUG55, LOCK55], ECU_FAR),
                    (names("Nut_ECU"), T(0, -0.022, 0))], keys={"in_hand": 1.0, "ecu_plug_far": 1.0})
step("14_refit", "14", "Refit", "ECU on its studs, all plugs clicked in, bridge taped, plug tied up. Trims on, battery minus on last.",
     "Final test: engine starts, reader connects, interior light works. Take a photo of the bridge for the next owner.",
     ((-1.02, -0.66, 0.715), (-0.722, -0.110, 0.555), 40), OPEN + [bridge],
     [("Bridge stays in the plug", lambda: TIED @ V((-0.010, -0.002, -0.028)), "left", "g"), ("Insulate the plug: pin 6 is still live", lambda: TIED @ V((0, -0.004, 0.013)), "left", "r"), ("The unit may stay on its bracket, unplugged", pt("Immobiliser_APS", 0.01, -0.017, 0.03), "right", "n"),
      ("ECU plug locked, 2 nuts tight", pt("Connector_ECU_55", 0.0, -0.018), "right", "n"), ("Relays and fuses pressed in. Then both side trims", pt("Relay_fuel_pump", 0, -0.013), "right", "n")],
     moves=[(ECUG + [PLUG55, LOCK55] + names("Nut_ECU"), Matrix.Identity(4)), ([PLUGO, bridge], TIED @ PLUG.inverted())], keys={"tied": 1.0})

# --- extra views, each jumps to its own state
state["pose"], state["keys"] = {}, {}
KSET = names("Wire_immo_09", "Wire_immo_18", "Connector_immobiliser_plug", "Connector_ECU_55", "Lock_ECU", "OBD_socket", "OBD_bracket", "Immobiliser_APS", "Immobiliser_header", "Control_unit", "ECU_lid", "Bracket_ECU_plastic", "Bracket_ECU_steel")
step("20_kline_path", "", "The K-line, followed from end to end", "Everything else removed. The reader talks to the ECU over this one line, and the immobiliser unit sits in the middle of it.",
     "Unit unplugged = gap between 18 and 9 = no diagnostics, while an untaught ECU still lets the engine run.",
     ((-1.24, -0.62, 0.90), (-0.790, 0.020, 0.640), 40), KSET + [o for o in g_cons if "Console_frame" in o.name or "Radio" in o.name] + [g for g in g_dash if "Dashboard" in g.name or "column" in g.name] + body[:0] + names("Tunnel"),
     [("1. ECU plug, pin 55", lambda: O["Connector_ECU_55"].matrix_world @ (BASE[O["Connector_ECU_55"]].inverted() @ V((-0.667, -0.154, 0.516))), "right", "k"), ("2. Wire up to immobiliser plug pin 18", at(-0.802, -0.138, 0.563), "left", "k"),
      ("3. Unit joins 18 and 9 inside", pt("Immobiliser_APS", 0.01, -0.017, -0.02), "right", "n"), ("4. Wire from pin 9 to the socket", at(-0.7550, 0.030, 0.702), "right", "k"), ("5. Diagnostic socket, pin 7", lambda: obd_pin(7), "left", "k")], jump=True)
EXP = {"Console_side_right": (0, -0.36, 0), "Screw_console_right": (0, -0.44, 0), "Nut_immobiliser": (0.0, -0.290, 0.085), "Immobiliser_APS": (0.0, -0.200, 0.085), "Immobiliser_header": (0.0, -0.200, 0.085), "APS4_": (0.0, -0.120, 0.085), "Immobiliser_back": (0.0, -0.060, 0.085),
       "Bracket_immobiliser": (0, 0, 0.085), "Connector_ECU_55": (0, -0.210, 0.0), "Lock_ECU": (-0.045, -0.210, 0.0), "ECU_lid": (0, 0.0, 0.085), "ECU_board": (0, 0, 0.045), "ECU_EEPROM": (0, 0, 0.045), "Bolt_ECU": (0, 0, 0.110), "Control_unit": (0, 0, 0), "ECU_header": (0, 0, 0), "Nut_ECU": (0, -0.110, -0.090),
       "Bracket_ECU_plastic": (0, 0, -0.045), "Bracket_ECU_steel": (0, 0.0, -0.090), "Relay_control": (0, -0.030, -0.150), "Relay_main": (0, -0.110, -0.150), "Relay_fan": (0, -0.110, -0.150), "Relay_fuel": (0, -0.110, -0.150), "Fuse_F": (0, -0.150, -0.150)}
ex_moves, ex_show = [], []
for pre, dv in EXP.items():
    if pre.startswith(("Console_side", "Screw_")):
        continue
    objs = names(pre)
    if pre == "Relay_control":
        objs = names("Relay_control")
    ex_moves.append((objs, T(*dv)))
    ex_show += objs
PLUG_X = T(-0.230, -0.200, 0.085) @ PLUG
ex_moves += [(PLUGO, PLUG_X @ PLUG.inverted()), (bridge, T(-0.150, -0.200, 0.085))]
step("21_exploded", "", "Exploded view: all parts you may touch", "The parts pulled apart in the order in which they sit. Orange chips = memories (EEPROM), workshop work only.",
     "For the bridge you need only two of these: the immobiliser plug and the green bridge.",
     ((-1.30, -0.98, 0.86), (-0.760, -0.185, 0.535), 38), ex_show + [PLUGO, bridge],
     [("Immobiliser plug (20-way)", pt("Connector_immobiliser_plug"), "left", "k"), ("Bridge 9-18", pt("Bridge_9_18"), "left", "g"), ("Immobiliser case", pt("Immobiliser_APS", 0, -0.01, 0.04), "left", "n"), ("Its circuit board", pt("APS4_board", 0.01, 0, 0.045), "right", "n"),
      ("Rear cover and bracket", pt("Bracket_immobiliser", 0.0, 0, 0.0), "right", "n"), ("ECU lid with label", pt("ECU_lid", 0.05, 0.02), "right", "n"), ("ECU circuit board", pt("ECU_board", 0.06, -0.02), "right", "n"), ("ECU case", pt("Control_unit_ECU", 0.09, -0.03, -0.005), "right", "n"),
      ("ECU plug (55-way) and its clip", pt("Connector_ECU_55", -0.02, -0.01), "left", "n"), ("Plastic tray with slotted ears", pt("Bracket_ECU_plastic", 0.09, -0.06), "right", "n"), ("2 nuts, 10 mm", pt("Nut_ECU_1"), "left", "n"),
      ("Steel bracket with studs", pt("Bracket_ECU_steel", 0.09, -0.06), "right", "n"), ("Main relay", pt("Relay_main"), "left", "n"), ("Fuses F1, F2, F3", pt("Fuse_F2_ECU"), "right", "n")], jump=True, moves=ex_moves)
state["pose"], state["keys"] = {}, {}
step("22_unit_opened", "", "Inside the APS-4 unit (only if you repair the unit itself)", "Front of the case removed. Positions of the parts on the board are simplified; look for the markings on the chips.",
     "Not needed for diagnostics. A unit with a changed memory, plugged in again, can lock the ECU.",
     ((-0.740, -0.340, 0.665), (-0.664, -0.110, 0.6245), 48), less(UNIT, [O["Immobiliser_APS"]]) + names("Bracket_immobiliser"),
     [("Memory 24C04 (or 24C02): key codes and password", pt("APS4_EEPROM_24C04"), "right", "o"), ("Microcontroller PIC16C65B", pt("APS4_MCU", 0.004, -0.003, -0.019), "right", "n"), ("K-line driver: joins 9 and 18", pt("APS4_K_line_driver"), "left", "k"),
      ("20-pin header: check its solder joints for cracks", at(-0.703, -0.119, 0.640), "left", "n"), ("Buzzer", pt("APS4_buzzer"), "right", "n"), ("Coil circuit (reads the key through pins 1 and 11)", pt("APS4_coil_circuit"), "left", "n")], jump=True, near=True)
step("23_ecu_opened", "", "Inside the ECU MP7.0 (workshop only)", "Lid removed. Chip positions are taken from one opened example and simplified: typical, NOT verified for your ECU.",
     "Only for a TAUGHT ECU that blocks the engine. Always save the original memory content first.",
     ((-0.780, -0.330, 0.800), (-0.7095, -0.050, 0.512), 48), less(ECUS, names("ECU_lid")),
     [("Memory 24C02 with the immobiliser code (typical place)", pt("ECU_EEPROM_24C02"), "left", "o"), ("Processor", lambda: V((-0.6875, -0.008, 0.519)), "right", "n"), ("Program memory", lambda: V((-0.7215, -0.006, 0.519)), "left", "n"),
      ("Pin 55 = K-line", lambda: ecu_pin(55) + V((0, -0.004, 0)), "right", "k"), ("55-way socket", at(-0.745, -0.128, 0.527), "left", "n")], jump=True, near=True)

# --- keyframes, cameras, texts ---------------------------------------------------------------------------
k.collection("Cameras"), k.collection("Step_texts")
ALL = set(BASE)
prev_show, prev_pose, prev_keys = None, {}, {}
keyed = [o for o in ALL if o.data.shape_keys]


def key_pose(o, m, f):
    w = m @ BASE[o]
    o.rotation_mode = "QUATERNION"
    o.location, o.rotation_quaternion = w.translation, w.to_quaternion()
    o.keyframe_insert("location", frame=f)
    o.keyframe_insert("rotation_quaternion", frame=f)


ID = Matrix.Identity(4)
moving = {o for s in segments for o in s["pose"]}
for n, s in enumerate(segments):
    f0 = 1 + FR * n
    s["frame"] = f0 + 20
    for o in ALL:
        vis = o in s["show"]
        if prev_show is None or vis != (o in prev_show):
            o.hide_render = o.hide_viewport = not vis
            o.keyframe_insert("hide_render", frame=f0)
            o.keyframe_insert("hide_viewport", frame=f0)
    for o in moving:
        a, b = prev_pose.get(o, ID), s["pose"].get(o, ID)
        if n == 0 or a != b:
            key_pose(o, b if s["jump"] else a, f0)
            key_pose(o, b, f0 if s["jump"] else f0 + 14)
        elif a == b:
            key_pose(o, b, f0)
    for o in keyed:
        for kb in o.data.shape_keys.key_blocks[1:]:
            a, b = prev_keys.get(kb.name, 0.0), s["keys"].get(kb.name, 0.0)
            kb.value = b if s["jump"] else a
            kb.keyframe_insert("value", frame=f0)
            kb.value = b
            kb.keyframe_insert("value", frame=f0 if s["jump"] else f0 + 14)
    for o in moving:                                     # hold to the end of the segment
        key_pose(o, s["pose"].get(o, ID), f0 + FR - 1)
    for o in keyed:
        for kb in o.data.shape_keys.key_blocks[1:]:
            kb.value = s["keys"].get(kb.name, 0.0)
            kb.keyframe_insert("value", frame=f0 + FR - 1)
    prev_show, prev_pose, prev_keys = s["show"], s["pose"], s["keys"]
    eye, tgt, lens = s["cam"]
    cd = bpy.data.cameras.new("Cam_" + s["code"])
    cam = O.new("Cam_" + s["code"], cd)
    k.collection("Cameras").objects.link(cam)
    cd.lens, cd.clip_start = lens, 0.01
    cam.location = eye
    cam.rotation_euler = (V(tgt) - V(eye)).to_track_quat("-Z", "Y").to_euler()
    s["camera"] = cam
    mk = sc.timeline_markers.new(s["code"], frame=f0)
    mk.camera = cam
    cu = bpy.data.curves.new("Text_" + s["code"], "FONT")
    cu.body = (f"STEP {s['no']}: " if s["no"] and s["no"] != "0" else "") + s["title"] + "\n" + s["foot"]
    cu.size, cu.align_x, cu.align_y = 0.0040, "CENTER", "TOP"
    cu.materials.append(k.M.text)
    tx = O.new("Text_" + s["code"], cu)
    k.collection("Step_texts").objects.link(tx)
    tx.parent = cam
    d = 0.030                                             # closer than any part, so nothing cuts through the caption
    half = d * 18 / lens
    longest = max(len(t) for t in cu.body.split("\n"))
    cu.size = min(half * 2 * 0.94 / (longest * 0.50), half * 0.085)
    top = half * (H - TOP - BOTTOM) / W
    tx.location = (0, top * 0.97, -d)
    me = bpy.data.meshes.new("Text_back_" + s["code"])
    low_y = top * 0.97 - cu.size * 2.6
    me.from_pydata([(-half * 1.05, low_y, 0), (half * 1.05, low_y, 0), (half * 1.05, top * 1.05, 0), (-half * 1.05, top * 1.05, 0)], [], [(0, 1, 2, 3)])
    me.materials.append(k.M.caption_back)
    back = O.new("Text_back_" + s["code"], me)
    k.collection("Step_texts").objects.link(back)
    back.parent = cam
    back.location = (0, 0, -d - 0.0004)
    s["text"], s["back"] = tx, back
for s in segments:
    for f, vis in [(1, False)] * (s is not segments[0]) + [(s["frame"] - 20, True), (s["frame"] + 5, False)]:
        for o in (s["text"], s["back"]):
            o.hide_render = o.hide_viewport = not vis
            o.keyframe_insert("hide_render", frame=f)
            o.keyframe_insert("hide_viewport", frame=f)
sc.frame_start, sc.frame_end = 1, FR * len(segments)
sc.render.fps = 12

# --- light and render settings ------------------------------------------------------------------------------
for engine in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        sc.render.engine = engine
        break
    except TypeError:
        pass
sc.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value, bg.inputs[1].default_value = (0.86, 0.89, 0.93, 1), 0.60
for nm, rot, e, sh in (("Sun_key", (38, 0, -50), 1.3, False), ("Sun_fill", (70, 0, 35), 0.5, False), ("Sun_soft_shadow", (15, 10, -20), 0.6, True), ("Sun_low", (100, 0, -20), 0.35, False)):
    ld = bpy.data.lights.new(nm, "SUN")
    ld.energy, ld.angle, ld.use_shadow = e, 0.3, sh
    lo = O.new(nm, ld)
    lo.rotation_euler = [math.radians(a) for a in rot]
    k.collection("Lights").objects.link(lo)
sc.render.resolution_x, sc.render.resolution_y = W, H - TOP - BOTTOM
sc.render.image_settings.file_format = "PNG"

# =================================================================================================
# SCHEMATIC SCENE
# =================================================================================================
sch = bpy.data.scenes.new("Schematic")
sch.world = world
flat("s_ecu", (0.30, 0.42, 0.55, 1), 0.25)
flat("s_unit", (0.20, 0.20, 0.23, 1), 0.2)
flat("s_plug", (0.60, 0.64, 0.70, 1), 0.3)
flat("s_obd", (0.10, 0.32, 0.36, 1), 0.25)
flat("s_ok", (0.02, 0.38, 0.06, 1), 0.4)
flat("s_bad", (0.75, 0.02, 0.01, 1), 0.4)
flat("s_line", (0.25, 0.27, 0.30, 1), 0.2)
flat("s_card", (0.93, 0.94, 0.96, 1), 0.25)
flat("s_off", (0.62, 0.62, 0.64, 1), 0.3)


ARIAL = os.path.join(os.environ.get("WINDIR", ""), "Fonts", "arial.ttf")


def flat_text(s, x, y, size, mat="text", align="CENTER", z=0.02):
    s = tr(s)
    cu = bpy.data.curves.new("t_" + s[:18], "FONT")
    cu.body, cu.size, cu.align_x, cu.align_y = s, size, align, "CENTER"
    if WORDS and os.path.exists(ARIAL):                    # the built-in font lacks proper accented letters
        cu.font = bpy.data.fonts.load(ARIAL, check_existing=True)
    cu.materials.append(getattr(k.M, mat))
    o = O.new("t_" + s[:18], cu)
    o.location = (x, y, z)
    sch.collection.objects.link(o)


def schematic_row(y, name, plugged, bridged):
    tag = name.split(":")[0].replace(" ", "_")
    P = k.Part("Schematic_" + tag, "SCH_tmp", 3, "reference/immobiliser.md", name)
    P.box((0, y, -0.02), (13.6, 2.86, 0.01), "s_card", 0.004)
    P.box((-5.35, y - 0.10, 0), (2.1, 1.5, 0.02), "s_ecu", 0.005)
    P.box((0, y - 0.62, 0), (3.6, 0.62, 0.02), "s_plug", 0.005)
    uy = y + (0.42 if plugged else 0.62)
    P.box((0, uy, 0), (3.6, 0.85, 0.02), "s_unit" if plugged else "s_off", 0.005)
    P.box((3.95, y - 0.10, 0), (1.5, 1.5, 0.02), "s_obd", 0.005)
    P.box((5.90, y - 0.10, 0), (1.35, 0.95, 0.02), "lead_blue", 0.005)
    P.box((4.95, y - 0.10, 0), (0.56, 0.16, 0.02), "s_line")
    k9, k18 = (0.95, y - 0.62), (-0.95, y - 0.62)
    good = plugged or bridged
    lw, z = 0.055, 0.018

    def line(pts, m):
        for a, b in zip(pts, pts[1:]):
            P.cyl((*a, z), (*b, z), lw, m, seg=12)
        for a in pts:
            P.ball((*a, z), lw, m, seg=12)
    line([(-4.3, y - 0.10), (-3.0, y - 0.10), (-3.0, k18[1]), k18], "kline")
    line([k9, (2.6, k9[1]), (2.6, y - 0.10), (3.2, y - 0.10)], "kline")
    if plugged:
        line([k18, (k18[0], y + 0.42), (k9[0], y + 0.42), k9], "kline")
    if bridged:
        line([k18, (k18[0], y - 1.10), (k9[0], y - 1.10), k9], "bridge")
    for q in (k18, k9):
        P.cyl((*q, 0.0), (*q, 0.09), 0.20, "mark_white", seg=32)
    if not good:
        for a, b in (((-0.28, y - 0.90), (0.28, y - 0.34)), ((-0.28, y - 0.34), (0.28, y - 0.90))):
            P.cyl((*a, 0.03), (*b, 0.03), 0.06, "s_bad", seg=10)
    o = P.done()
    sch.collection.objects.link(o)
    flat_text(name, -6.6, y + 1.18, 0.26, "text", "LEFT")
    flat_text("ECU", -5.55, y + 0.25, 0.36, "mark_white")
    flat_text("Bosch MP7.0", -5.45, y - 0.42, 0.21, "mark_white")
    flat_text("55", -4.52, y - 0.10, 0.30, "mark_white")
    flat_text("18", k18[0], k18[1], 0.22, "text", z=0.10)
    flat_text("9", k9[0], k9[1], 0.22, "text", z=0.10)
    flat_text("plug", 0, y - 0.62 if good else y - 1.08, 0.20)
    flat_text("immobiliser unit" + ("" if plugged else " (unplugged)"), 0, uy + (0.24 if plugged else 0.0), 0.21, "mark_white" if plugged else "text")
    flat_text("OBD", 4.10, y + 0.32, 0.30, "mark_white")
    flat_text("socket", 4.10, y - 0.55, 0.21, "mark_white")
    flat_text("7", 3.42, y - 0.10, 0.30, "mark_white")
    flat_text("reader", 5.90, y - 0.10, 0.26, "mark_white")
    if bridged:
        flat_text("BRIDGE", 0, y - 1.29, 0.18, "s_ok")
    flat_text("line restored" if bridged else "reader connects" if good else "NO ANSWER", 5.35, y + 1.18, 0.30, "s_ok" if good else "s_bad")
    return o


schematic_row(3.05, "1. Normal: unit plugged in", True, False)
schematic_row(0.0, "2. Unit unplugged, no bridge: line cut", False, False)
schematic_row(-3.05, "3. Unit unplugged, bridge 9-18 in the plug", False, True)
tmpc = bpy.data.collections.get("SCH_tmp")
if tmpc:
    bpy.data.collections.remove(tmpc)
cd = bpy.data.cameras.new("Cam_schematic")
cd.type, cd.ortho_scale = "ORTHO", 14.7
scam = O.new("Cam_schematic", cd)
scam.location = (0, 0, 5)
sch.collection.objects.link(scam)
sch.camera = scam
ld = bpy.data.lights.new("Sun_schematic", "SUN")
ld.energy, ld.use_shadow = 0.9, False
sch.collection.objects.link(O.new("Sun_schematic", ld))
sch.render.engine = sc.render.engine
sch.view_settings.view_transform = "Standard"
sch.render.resolution_x, sch.render.resolution_y = W, H - TOP - BOTTOM
sch.render.image_settings.file_format = "PNG"

# --- save the walk-through ------------------------------------------------------------------------------------
sc.frame_set(1)
sc.camera = segments[0]["camera"]
bpy.ops.outliner.orphans_purge(do_recursive=True)
if not OPT["lang"]:                                     # the walk-through file itself stays English
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "immobiliser_repair.blend"), compress=True)
    print("Immobiliser_steps saved,", len(segments), "segments")
if "--no-render" in args:
    sys.exit(0)

# =================================================================================================
# PICTURES
# =================================================================================================
specs = []
wanted = lambda code: not args or any(a in code for a in args)
out = lambda code: os.path.join(OPT["out"] or os.path.join(ROOT, "renders"), f"Immobiliser_{code}.png")


def project(cam, p, size, scene=None):
    q = world_to_camera_view(scene or sc, cam, V(p))
    return q.x * size[0], (1 - q.y) * size[1]


def shoot(cam, name, size):
    sc.camera = cam
    sc.render.resolution_x, sc.render.resolution_y = size
    sc.render.filepath = os.path.join(TMP, name + ".png")
    bpy.ops.render.render(write_still=True, scene=sc.name)
    return sc.render.filepath


full = (W, H - TOP - BOTTOM)
markers = {m: m.camera for m in sc.timeline_markers}
for m in markers:                                        # the bound cameras would override the pin-out cameras
    m.camera = None
for s in segments:
    for o in (s["text"], s["back"]):
        o.animation_data_clear()
        o.hide_render = o.hide_viewport = True
for s in segments:
    if not wanted(s["code"]):
        continue
    sc.frame_set(s["frame"])
    bpy.context.view_layer.update()
    base = shoot(s["camera"], s["code"], full)
    labels = []
    for text, where, side, col in s["labels"]:
        x, y = project(s["camera"], where(), full)
        if not (0 < x < full[0] and 0 < y < full[1]):
            print("LABEL OUTSIDE", s["code"], text)
        labels.append(dict(text=text, x=x, y=y, side=side, c=col))
    specs.append(dict(out=out(s["code"]), no=s["no"], title=s["title"], sub=s["sub"], foot=s["foot"], fc=s["fc"], panels=[dict(base=base, at=(0, TOP), size=full, labels=labels)]))

FUNC = {1: ("reading coil +", "blue", "blue"), 6: ("+12 V permanent (LIVE)", "red", "red"), 9: ("K-LINE to diagnostic socket, OBD 7", "yellow/black", "yellow/black"), 10: ("driver's door light switch", "green/black", "green/black"),
        11: ("reading coil -", "white", "white"), 16: ("ground", "brown", "brown"), 18: ("K-LINE to ECU pin 55", "orange/light blue", "yellow/red"), 19: ("indicator LED", "green", "black"), 20: ("ignition (+12 V when on)", "light blue/red", "pink/black")}
SHORT = {1: "1 coil", 6: "6 +12 V", 9: "9 K to OBD", 10: "10 door", 11: "11 coil", 16: "16 ground", 18: "18 K to ECU", 19: "19 LED", 20: "20 ignition"}


def free_cam(name, eye, tgt, lens, up):
    cd = bpy.data.cameras.new(name)
    cam = O.new(name, cd)
    sc.collection.objects.link(cam)
    cd.lens, cd.clip_start = lens, 0.01
    z = (V(eye) - V(tgt)).normalized()
    y = (V(up) - z * V(up).dot(z)).normalized()
    cam.location = eye
    cam.rotation_euler = Matrix((y.cross(z), y, z)).transposed().to_euler()
    bpy.context.view_layer.update()
    return cam


def only(show):
    old = {o: o.hide_render for o in ALL}
    for o in ALL:
        o.hide_render = o not in show
    return old


def restore(old):
    for o, h in old.items():
        o.hide_render = h


if wanted("30_pinout"):
    seg = next(s for s in segments if s["code"].startswith("08"))
    sc.frame_set(seg["frame"])
    # keyed visibility would come back on render, so cut the animation of what we hide (the file is already saved)
    show = {PLUGO} | set(o for o in PLUG_WIRES if o.name.startswith("Wire"))
    poses = {o: o.matrix_world.copy() for o in ALL}
    kv = {o: {b.name: b.value for b in o.data.shape_keys.key_blocks} for o in keyed}
    for o in ALL:
        o.animation_data_clear()
        o.matrix_world = poses[o]
    for o in keyed:
        o.data.shape_keys.animation_data_clear()
        for b in o.data.shape_keys.key_blocks:
            b.value = kv[o][b.name]
    import bmesh
    bm = bmesh.new()                                      # the far part of the ECU wire would hang through both pictures
    bm.from_mesh(W18.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (BASE[W18] @ v.co - wc).length > 0.050], context="VERTS")
    bm.to_mesh(W18.data)
    bm.free()
    old = only(show)
    ce = POSE_B @ V((0, -0.0010, 0.013))
    panel = (690, 440)
    up = V((0, 0, 1))
    cams = [("wire", free_cam("Pin_wire", ce + V((0.0, 0.230, 0.030)), ce, 70, up), 0.026), ("mate", free_cam("Pin_mate", ce + V((0.0, -0.230, 0.018)), ce, 70, up), 0.0)]
    panels = []
    for i, (nm, cam, z) in enumerate(cams):
        old_h = {o: o.hide_render for o in show}
        if nm == "wire":                                  # shorten the picture of the loom: only the plug and the wire ends
            cam.data.clip_start, cam.data.clip_end = 0.170, 0.262
        base = shoot(cam, "pin_" + nm, panel)
        labels = []
        for p, t in SHORT.items():
            x, y = project(cam, POSE_B @ V((*cav(p), z)), panel)
            labels.append(dict(text=t, x=x, y=y, side="top" if p <= 10 else "bottom", c="k" if p in (9, 18) else "r" if p == 6 else "n", w=150))
        panels.append(dict(base=base, at=(5 + 700 * i, TOP + 6), size=panel, labels=labels, fs=19,
                           ))
    rows = [["Pin", "Goes to", "Usual colour, Euro 2", "Colour, Euro 3 sister model", "Check"]]
    chk = {1: "1 to 11: a few ohms", 6: "12 V always", 9: "0 ohm to OBD 7", 10: "12 V shut, 0 V open", 11: "", 16: "0 ohm to body", 18: "0 ohm to ECU plug 55", 19: "", 20: "12 V with ignition on"}
    for p, (f, c2, c3) in FUNC.items():
        rows.append({"c": "k" if p in (9, 18) else "n", "cells": [str(p), f, c2, c3, chk[p]]})
    specs.append(dict(out=out("30_pinout_immobiliser_plug"), size=(1400, 980), title="Immobiliser plug: the same plug seen from both sides", sub="Latch UP in both pictures. The row at the latch is 1-10. Left and right swap when you turn the plug round.",
                      note=(20, 540, "The drawn numbers are only an aid: no photo of a real plug shows them. Published diagrams even swap the colours of 9 and 18."),
                      foot="Go by position from the latch, then prove 9 to OBD 7. Never go by colour. Bridge only 9 and 18.", fc="r", no="", panels=panels,
                      captions=1, table=dict(at=(20, 590), cols=[60, 420, 260, 330, 290], rows=rows, rh=33)))
    for p, cap in zip(panels, ("A: WIRE SIDE (back, where the wires go in)", "B: CONTACT SIDE (front, bridge goes in here)")):
        p["cap2"] = cap
        p["labels"] = [dict(q, y=q["y"] + 0) for q in p["labels"]]
        p["caption"] = cap
    # --- 55-way plug, contact side
    if True:
        only({PLUG55})
        PLUG55.matrix_world = BASE[PLUG55]
        ce = V((-0.7095, -0.116, 0.516))
        size = (1400, 420)
        cam = free_cam("Pin_55", ce + V((0, 0.30, 0.0)), ce, 88, up)
        base = shoot(cam, "pin_55", size)
        lab = {3: "3 pump relay", 14: "14 ground", 15: "15 check lamp", 18: "18 +12 V", 19: "19 ground", 24: "24 ground", 27: "27 ignition", 36: "36 main relay", 55: "55 K-LINE"}
        labels = []
        for p, t in lab.items():
            x, y = project(cam, ecu_pin(p), size)
            labels.append(dict(text=t, x=x, y=y, side="top" if p <= 19 else "bottom", c="k" if p == 55 else "r" if p in (18, 27) else "n", w=200))
        specs.append(dict(out=out("31_pinout_ecu_plug"), size=(1400, 900), title="ECU plug (55-way): contacts that matter", sub="Seen from the CONTACT side, row 1-19 up. Pin 1 at the cable end, confirmed by a photo of the same plug type.",
                          foot="Pull this plug only with the battery disconnected. Touch the contacts from the side with a thin probe.", fc="r", no="",
                          panels=[dict(base=base, at=(0, TOP + 2), size=size, labels=labels)],
                          table=dict(at=(20, 520), cols=[70, 520, 330, 440], rh=32, rows=[["Pin", "What it is", "Colour, Euro 3 sister model", "Check"],
                                     {"c": "k", "cells": ["55", "K-line, to immobiliser plug pin 18", "yellow/red", "0 ohm to immobiliser plug 18"]}, ["18", "permanent +12 V through fuse F2", "red/light blue", "12 V always"], ["27", "ignition (+12 V when on)", "grey/red", "12 V with ignition on"],
                                     ["36", "switches the main relay", "white/black", "-"], ["3", "switches the fuel pump relay", "green/light blue", "-"], ["15", "check engine lamp", "brown", "-"], ["19", "electronics ground", "brown", "0 ohm to body, battery off"],
                                     ["14, 24", "power grounds (14 is green although it is a ground)", "green; brown/light blue", "0 ohm to body, battery off"]])))
if wanted("40_schematic"):
    sch.render.filepath = os.path.join(TMP, "schematic.png")
    bpy.ops.render.render(write_still=True, scene="Schematic")
    specs.append(dict(out=out("40_schematic"), no="", title="Wiring in one picture: why there is no answer, and why the bridge helps", sub="Magenta = K-line (diagnostic line). It is not one wire: it runs through the immobiliser unit.",
                      foot="The bridge goes into the immobiliser plug, NOT into the diagnostic socket.", panels=[dict(base=sch.render.filepath, at=(0, TOP), size=full, labels=[])]))

spec_file = os.path.join(TMP, "labels.json")
json.dump(specs, open(spec_file, "w", encoding="utf-8"))
passed = [q for n, v in OPT.items() if v and n != "cache" for q in ("--" + n, v)]
print(subprocess.run(["python", os.path.abspath(__file__), "--labels", spec_file, *passed], capture_output=True, text=True))

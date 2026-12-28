"""Explanatory pictures of the four mechanisms that give trouble: handbrake, clutch cable, front brake, rear pressure regulator.

Uses the finished parts files (nothing is saved) and the label drawing of Immobiliser_steps.py (Pillow, system Python).
Facts and their sources: status/Chassis.md, section "Explanatory pictures".

Run:  blender -b --factory-startup --python scripts/Chassis_explain.py [-- handbrake clutch_cable front_brake rear_regulator]
Out:  renders/Chassis_L3_explain_<name>.png

Another language (optional, after "--"; nothing in the repository is overwritten then), as in Immobiliser_steps.py:
  --lang FILE.json     translations {"English string": "translation"}; missing ones are reported and stay English
  --out FOLDER         where the pictures go
  --cache FOLDER       keeps the raw renders and labels.json, so that new labels need no Blender:
                       python scripts/Immobiliser_steps.py --labels CACHE/labels.json --lang FILE.json --out FOLDER
  --jpeg WIDTH         JPEG of that width instead of PNG
  --label-size PX      size of the label text (19 = as in the default pictures)
  --no-table           leaves out the fault table (for pages that show it as text)
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import common as c  # noqa: E402
import kit as k  # noqa: E402

V = Vector
WANT = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def take_option(name):
    """Remove "--name value" from WANT and return the value (None if absent)."""
    if "--" + name not in WANT:
        return None
    i = WANT.index("--" + name)
    value = WANT[i + 1]
    del WANT[i:i + 2]
    return value


OPT = {n: take_option(n) for n in ("lang", "out", "cache", "jpeg", "label-size")}
NO_TABLE = "--no-table" in WANT
if NO_TABLE:
    WANT.remove("--no-table")
for _folder in (OPT["out"], OPT["cache"]):
    if _folder:
        os.makedirs(_folder, exist_ok=True)
TMP = os.path.abspath(OPT["cache"]) if OPT["cache"] else tempfile.mkdtemp()
W, TOP, BOTTOM = 1600, 72, 46
SPECS = []

c.reset_scene()
O = bpy.data.objects                     # only valid after the reset
k.load("Chassis_L3.blend", ["Front_axle", "Rear_axle", "Brakes", "Steering", "Wheels"])
k.load("Interior_L3.blend", ["Interior"])
k.load("Powertrain_L3.blend", ["Clutch_Gearbox", "Engine"])
bpy.context.view_layer.update()
bpy.context.scene.view_settings.exposure = 0.15
for nm, rgb in (("x_red", (0.62, 0.03, 0.05)), ("x_blue", (0.03, 0.16, 0.55)), ("x_green", (0.05, 0.33, 0.07)), ("x_orange", (0.75, 0.24, 0.02)),
                ("x_grey", (0.24, 0.25, 0.26)), ("x_pale", (0.45, 0.46, 0.47)), ("x_yellow", (0.75, 0.52, 0.04)), ("x_violet", (0.26, 0.07, 0.40))):
    k.add_material(nm, (*rgb, 1), 0, 0.5)


def paint(**kw):
    """paint(x_red=("Cable_handbrake_L",)): one plain colour per part, only in memory."""
    for mat, names in kw.items():
        for n in names:
            o = O[n]
            o.data = o.data.copy()
            for i in range(len(o.data.materials)):
                o.data.materials[i] = getattr(k.M, mat)


def shot(name, at, size, eye, target, lens, show, labels, caption, hide=(), up=None, colw=250):
    """Render the named parts and return a panel; labels: (point, text, colour[, side])."""
    path = os.path.join(TMP, name + ".png")
    k.render(path, eye, target, lens, size, show=show, hide=hide, up=up)
    eye, target = V(eye), V(target)
    q = (target - eye).to_track_quat("-Z", "Y") if up is None else None
    if q is None:
        z = (eye - target).normalized()
        y = (V(up) - z * V(up).dot(z)).normalized()
        x = y.cross(z)
    else:
        x, y, z = (q @ V(a) for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    f = lens / 36 * max(size)
    out = []
    for lb in labels:
        d = V(lb[0]) - eye
        px, py = size[0] / 2 + f * d.dot(x) / -d.dot(z), size[1] / 2 - f * d.dot(y) / -d.dot(z)
        if not (0 <= px <= size[0] and 40 <= py <= size[1]):
            print("LABEL OUTSIDE", name, lb[1], round(px), round(py))
        out.append({"x": px, "y": py, "text": lb[1], "c": lb[2], **({"side": lb[3]} if len(lb) > 3 else {})})
    return {"base": path, "at": list(at), "size": list(size), "labels": out, "caption": caption, "colw": colw, "fs": 18}


def sheet(name, title, sub, foot, panels, rows, ph):
    """ph = height of the panel area; table of fault, cause, check below it."""
    h = TOP + ph + BOTTOM + (0 if NO_TABLE else 10 + 30 * (len(rows) + 1) + 10)
    SPECS.append({"out": os.path.join(k.ROOT, "renders", f"Chassis_L3_explain_{name}.png"), "size": [W, h], "title": title, "sub": sub, "foot": foot, "fc": "n",
                  "panels": panels, "table": {"at": [10, TOP + ph + 10], "cols": [430, 500, 650], "rh": 30,
                                              "rows": [["What you notice", "Usual cause", "How to check"]] + rows}})
    if NO_TABLE:
        del SPECS[-1]["table"]


def want(n):
    return not WANT or n in WANT


def handbrake():
    paint(x_red=("Cable_handbrake_L", "End_cable_RL"), x_blue=("Cable_handbrake_R", "End_cable_RR"), x_green=("Link_handbrake",), x_orange=("Equaliser_handbrake",),
          x_yellow=("Lever_handbrake", "Lever_handbrake_RL", "Lever_handbrake_RR"), x_violet=("Spreader_plate_RL", "Spreader_plate_RR"),
          x_grey=("Rear_beam", "Arm_rear_L", "Arm_rear_R", "Shield_brake_RL", "Shield_brake_RR", "Bracket_cables_handbrake", "Bracket_handbrake"),
          x_pale=("Brake_shoe_front_RL", "Brake_shoe_rear_RL", "Brake_shoe_front_RR", "Brake_shoe_rear_RR", "Hub_rear_RL", "Hub_rear_RR"))
    line = ("Cable_handbrake", "End_cable", "Link_hand", "Equaliser", "Lever_handbrake", "Bracket_cables", "Bracket_handbrake", "Rear_beam", "Arm_rear", "Shield_brake", "Brake_shoe",
            "Hub_rear", "Spreader", "Brake_wheel_cyl")
    a = shot("hb1", (0, TOP), (1600, 380), (-1.15, 2.05, 1.55), (-1.86, 0.02, 0.22), 38, line, [
        ((-1.25, 0, 0.52), "Lever in the cabin with ratchet and lamp switch", "o", "left"), ((-1.575, -0.052, 0.24), "Pull rod through the tunnel", "g", "left"),
        ((-1.655, -0.06, 0.19), "Equaliser: shares the pull between both cables", "o", "left"), ((-2.04, -0.42, 0.195), "Right cable (blue)", "n", "right"),
        ((-2.05, 0.43, 0.20), "Left cable (red)", "k", "right"), ((-2.12, 0, 0.34), "Rear beam", "n", "right")], "The whole line, seen from above on the left (exhaust and floor hidden)")
    b = shot("hb2", (0, TOP + 390), (795, 480), (-1.44, -0.44, -0.10), (-1.695, -0.055, 0.190), 50, ("Cable_handbrake", "Link_hand", "Equaliser", "Bracket_cables"), [
        ((-1.60, -0.059, 0.198), "Pull rod, M8 thread", "g"), ((-1.647, -0.02, 0.183), "Equaliser: U-channel, must hang square to the rod", "o"),
        ((-1.663, -0.060, 0.176), "Adjusting nut + lock nut, 13 mm", "o"), ((-1.722, -0.094, 0.183), "Left wheel's cable goes through the RIGHT hole", "k"),
        ((-1.727, -0.026, 0.183), "Right wheel's cable goes through the LEFT hole", "n"), ((-1.722, -0.17, 0.228), "Bracket on the floor stops the sheaths", "n")],
        "Under the car, seen from the front right", colw=225)
    e = shot("hb3", (805, TOP + 390), (795, 480), (-2.34, 1.45, 0.36), (-2.492, 0.66, 0.292), 66, ("Cable_handbrake_L", "End_cable_RL", "Lever_handbrake_RL", "Spreader_plate_RL", "Shield_brake_RL",
             "Brake_shoe", "Brake_wheel_cylinder_RL", "Piston_wheel", "Spring_brake", "Support_brake", "Hold_down"), [
        ((-2.492, 0.67, 0.3715), "Wheel cylinder with built-in self-adjusters", "n"), ((-2.500, 0.678, 0.3385), "Spreader bar pushes the front shoe", "n"),
        ((-2.543, 0.678, 0.30), "Lever on the rear shoe; its pin rusts solid", "o"), ((-2.540, 0.676, 0.232), "Cable hooks in here, return spring on the bare cable", "k"),
        ((-2.400, 0.69, 0.265), "Front shoe", "n")], "Left rear wheel, drum off (hub hidden, it stays on the car)", colw=215)
    sheet("handbrake", "Handbrake: lever, rod, equaliser, two crossed cables, lever and spreader in each rear drum",
          "It must hold after 2-4 clicks and release completely. Positions under the floor are estimated, the way it works and the crossing are from the manual.",
          "Adjust only after both rear brakes work: rear raised, lever down, tighten the nut 2-3 turns at a time, both wheels must still turn freely, lock the nut.",
          [a, b, e], [
              ["Lever comes up too far, holds poorly", "Stretched cables, worn shoes, self-adjusters stuck", "6 clicks or more = adjust; lining at least 1.5 mm; thread left at the equaliser"],
              ["One wheel holds, the other does not", "One cable rusted in its sheath, oil on the shoes", "Equaliser hangs askew; pull each bare cable by hand"],
              ["Wheel stays braked, drum gets hot", "Cable or shoe lever does not go back", "Lever down: does the shoe lever touch its stop? It must fall back by itself"],
              ["Adjusting nut will not turn", "Rusted thread", "Wire brush and oil a day before; hold the rod; grease it afterwards"],
              ["No thread left", "Both cables have stretched", "Do not shorten them - replace both cables together"]], 880)


def clutch_cable():
    paint(x_red=("Cable_clutch",), x_orange=("Release_fork_clutch",), x_yellow=("Pedal_clutch",), x_grey=("Housing_gearbox", "Housing_clutch", "Pedal_block"), x_pale=("Pedal_brake",))
    fork = O["Release_fork_clutch"]
    dy = max((fork.matrix_world @ v.co).y for v in fork.data.vertices) - 0.249       # the gearbox group may be shifted as a whole along Y
    a = shot("cc1", (0, TOP), (1000, 640), (0.50, 0.98, 1.12), (0.030, 0.300, 0.500), 52, ("Cable_clutch", "Release_fork", "Housing_gear", "Housing_clutch"), [
        ((0.117, 0.244 + dy, 0.549), "Threaded end with adjusting nut and lock nut, 13 mm", "o", "left"), ((0.127, 0.195 + dy, 0.546), "Release fork lever", "o", "left"),
        ((0.093, 0.30 + dy, 0.561), "Bare inner cable: must be clean and unfrayed", "k", "right"), ((0.070, 0.356 + dy, 0.573), "Sheath end: two nuts 17 mm in the bracket on the gearbox", "k", "right"),
        ((-0.03, 0.415 + dy, 0.600), "Sheath: wide bends, not against the exhaust", "k", "right"), ((0.10, 0.36 + dy, 0.42), "Gearbox (left side of the car)", "n", "right")],
        "Lower end on the gearbox, seen from the front left (airbox and battery removed)")
    b = shot("cc2", (1010, TOP), (590, 640), (-1.32, 0.86, 0.95), (-0.635, 0.385, 0.585), 40, ("Pedal_clutch", "Pedal_block", "Pedal_brake", "Cable_clutch", "Steering_column", "Universal_joint_steering_upper"), [
        ((-0.588, 0.464, 0.781), "Cable eye on the pedal pin: plastic bush and spring clip", "k", "left"), ((-0.60, 0.478, 0.74), "Pedal pivot", "o", "left"),
        ((-0.768, 0.44, 0.372), "Clutch pedal: travel 120-130 mm when adjusted", "o", "left"), ((-0.768, 0.287, 0.372), "Brake pedal", "n", "right"), ((-0.68, 0.325, 0.733), "Steering column: passes between the two pedals", "n", "right")],
        "Upper end in the footwell", colw=235)
    sheet("clutch_cable", "Clutch cable: pedal pulls the inner cable, the sheath pushes against the bracket on the gearbox",
          "There is no hydraulics and no self-adjuster: as the friction plate wears the pedal rises and the nut at the lower end has to follow.",
          "Set the pedal travel with the lower nuts (hold one, turn the other), press the pedal 2-3 times, measure again, lock the nut.",
          [a, b], [
              ["Pedal stands high, bites at the top", "Worn friction plate or cable never adjusted", "Travel at the pad: set to 120-130 mm, in use 155 at most; then re-check"],
              ["Clutch slips although adjusted", "Friction plate or diaphragm spring worn out", "No thread left / still slips after adjusting: not the cable"],
              ["Heavy or jerky pedal", "Cable frayed or dry in its sheath", "Unhook the lower end, move the inner cable by hand: must slide easily"],
              ["Gears grate, clutch does not free", "Cable slack, stretched or tearing", "Helper presses the pedal: does the fork lever follow at once?"],
              ["Pedal falls to the floor", "Cable snapped or eye off the pin", "Look at the eye and spring clip above the pedal first"]], 640)


def front_brake():
    paint(x_red=("Caliper_FL",), x_green=("Brake_pad_inner_FL", "Brake_pad_outer_FL"), x_blue=("Bracket_caliper_FL",), x_yellow=("Piston_caliper_FL",), x_orange=("Brake_hose_FL",))
    a = shot("fb1", (0, TOP), (690, 620), (0.72, 1.12, 0.46), (0.045, 0.665, 0.295), 66, ("Brake_disc_FL", "Caliper_FL", "Cylinder_caliper_FL", "Piston_caliper_FL", "Brake_pad", "Bracket_caliper_FL", "Brake_hose_FL",
             "Steering_knuckle_FL", "Hub_front_FL", "Flange_hub_FL", "Splash_shield_front_FL", "Damper_front_FL", "Bearing_hub_front_FL", "Bolts_knuckle_strut_FL"), [
        ((0.055, 0.550, 0.424), "Brake hose", "o", "left"), ((0.118, 0.63, 0.345), "Bleed nipple on top", "n", "left"), ((0.133, 0.70, 0.30), "Window: look at the pads here", "g", "left"),
        ((-0.03, 0.71, 0.375), "Disc", "n", "right"), ((0.0, 0.74, 0.2915), "Hub nut", "n", "right")], "Left front wheel off, caliper ahead of the axle", hide=("Brake_pad_inner_FR", "Brake_pad_outer_FR"), colw=190)
    off = {"Cylinder_caliper_FL": -0.27, "Piston_caliper_FL": -0.185, "Bracket_caliper_FL": -0.115, "Brake_pad_inner_FL": -0.045, "Brake_disc_FL": 0.03, "Brake_pad_outer_FL": 0.105, "Caliper_FL": 0.19}
    for n, d in off.items():
        O[n].location.y += d
    bpy.context.view_layer.update()
    b = shot("fb2", (700, TOP), (900, 620), (1.02, 0.96, 0.60), (0.07, 0.670, 0.275), 52, tuple(off), [
        ((0.100, 0.625 - 0.27, 0.30), "Cylinder (aluminium): 2 bolts to the yoke, 2 guide pin bolts 13 mm with locking plates", "n", "bottom"),
        ((0.100, 0.67 - 0.185, 0.312), "Piston 48 mm + dust boot", "o", "top"), ((0.115, 0.652 - 0.115, 0.232), "Bracket with the 2 guide pins, 17 mm bolts", "n", "bottom"),
        ((0.100, 0.690 - 0.045, 0.340), "Inner pad", "g", "top"), ((0.05, 0.72 + 0.03, 0.395), "Disc", "n", "top"), ((0.100, 0.725 + 0.105, 0.340), "Outer pad", "g", "top"),
        ((0.120, 0.70 + 0.19, 0.250), "Yoke: pulls the outer pad against the disc", "k", "bottom")], "Taken apart along the axle", colw=215)
    for n, d in off.items():
        O[n].location.y -= d
    sheet("front_brake", "Front brake: floating caliper - one piston presses the inner pad, the sliding yoke pulls the outer one",
          "Disc 239 mm, solid 12 mm is INFERRED; a vented one 20 mm thick is just as possible - measure before buying. Pads can be changed with the hose connected.",
          "Pads: undo only the lower guide pin bolt, swing the caliper up, never let it hang on the hose. Press the pedal before driving off.",
          [a, b], [
              ["Wheel hot, car pulls to one side", "Piston or guide pins seized, hose closed inside", "Workshop: nipple opened, wheel comes free = hose or master cylinder"],
              ["Inner pad worn, outer almost new", "Guide pins dry, caliper does not float", "Pull the pins out of their boots: smooth and greased (brake grease only)"],
              ["Pedal and steering wheel shake", "Disc warped or rust under it on the flange", "Run-out max. 0.15 mm; thickness min. 10.8 solid, 17.8 vented; clean flange"],
              ["Squeal, scraping", "Pads at the end or bent splash shield", "Look through the window: lining under 2 mm = new pads on both sides"],
              ["Pedal long and soft", "Air or a leak", "Damp boot or hose; bleed: rear right, front left, rear left, front right"]], 620)


def rear_regulator():
    paint(x_blue=("Regulator_pressure_rear_brake",), x_red=("Spring_lever_regulator",), x_grey=("Arm_rear_L", "Mount_arm_rear_L", "Rear_beam", "Bracket_regulator"), x_orange=("Mount_regulator_on_beam",),
          x_green=("Brake_piping_rear_1", "Brake_piping_rear_2"), x_yellow=("Brake_piping_rear_L", "Brake_piping_rear_R"))
    a = shot("rr1", (0, TOP), (930, 600), (-1.52, 1.16, 0.16), (-1.945, 0.565, 0.345), 56, ("Regulator", "Spring_lever", "Arm_rear_L", "Mount_arm_rear_L", "Mount_reg", "Rear_beam", "Bracket_regulator", "Brake_piping_rear", "Bushing_arm_L"), [
        ((-1.835, 0.57, 0.360), "Pressure regulator", "n", "top"), ((-1.768, 0.565, 0.352), "Gap A", "k", "left"), ((-1.90, 0.640, 0.322), "Elastic rod of the lever", "k", "bottom"),
        ((-2.085, 0.630, 0.318), "Shackle with clip on the rear arm", "o", "right"), ((-1.72, 0.59, 0.226), "2 pipes from the master cylinder", "g", "bottom"),
        ((-2.02, 0.54, 0.4255), "2 pipes to the rear wheels", "n", "right"), ((-2.12, 0.565, 0.300), "Left rear arm: rises when the car is loaded", "n", "bottom")],
        "Left side under the floor, ahead of the rear axle, seen from outside and below", colw=230)
    b = shot("rr2", (940, TOP), (660, 600), (-1.690, 0.950, 0.330), (-1.786, 0.560, 0.362), 100, ("Regulator", "Spring_lever", "Bracket_regulator"), [
        ((-1.7779, 0.560, 0.3655), "Gap A between plate and lever 2.0-2.1 mm: a 2 mm drill must just fit", "k", "top"), ((-1.783, 0.562, 0.361), "Piston: must move when the pedal is pressed", "n", "left"),
        ((-1.803, 0.558, 0.392), "Front bolt 13 mm: slacken to move the adjusting bracket", "o", "left"), ((-1.766, 0.563, 0.350), "Lever", "k", "right"),
        ((-1.831, 0.555, 0.344), "Plug of the inspection hole: must be dry", "n", "bottom")], "Front end with the lever (simplified)", hide=("Brake_piping",), colw=215)
    sheet("rear_regulator", "Rear brake pressure regulator: lowers the pressure to the rear brakes while the back of the car is light",
          "Rear sinks: the arm lifts the shackle, the rod presses harder on the piston, the rear brakes get more pressure. Position in the model is estimated.",
          "Set it on level ground, car empty, rear pressed down a few times first. Again after new rear springs or raising the rear.",
          [a, b], [
              ["Rear wheels lock before the front ones", "Gap too small or piston stuck open", "Measure the gap; then make it LARGER"],
              ["Rear brakes do almost nothing", "Piston seized shut, rod off, gap too large", "Helper presses the pedal hard: does the piston move? Gap SMALLER"],
              ["Fluid at the plug or on the body", "Worn cuffs inside", "Workshop: wet = new regulator, bleed all four wheels, set the gap"],
              ["Rear pulls to one side when braking", "Rusted regulator, or one rear cylinder leaking", "Workshop: nipples opened, is the flow at both rear wheels equal?"],
              ["Bolts and unions rusted solid", "Salt, never moved", "Soak for days; pipe spanner; have new pipes ready before you start"]], 600)


for n in ("handbrake", "clutch_cable", "front_brake", "rear_regulator"):
    if want(n):
        globals()[n]()
spec = os.path.join(TMP, "labels.json")
json.dump(SPECS, open(spec, "w", encoding="utf-8"))
passed = [q for n, v in OPT.items() if v and n != "cache" for q in ("--" + n, v)]
print(subprocess.run(["python", os.path.join(HERE, "Immobiliser_steps.py"), "--labels", spec, *passed], capture_output=True, text=True))

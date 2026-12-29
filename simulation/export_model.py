"""Exports the assembled car for the browser simulation: simulation/model.js.

    blender -b <assembled file> --python simulation/export_model.py

Works on any file made by scripts/assemble.py that also holds the moving inside (parts/Internals_L3.blend).
Shapes are thinned to a triangle limit per part, small screws are left out. Moving parts of the engine go out in their
rest shape (property Engine_internals), the page moves them by simulation/INTERNALS.json, which is copied into model.js. The same
holds for brakes, steering, suspension and the rest (parts/Mechanisms_L3.blend, simulation/MECHANISMS.json).
Centre lines of hoses, cables and pipes go out too, so that flow runs inside the real parts: the tubes are meshes made
of rings of vertices, the centre of each ring is a point of the line.
Colours are baked: every corner gets the colour its own material has at that place (rust, dust, labels), stored as a number in a
palette of 256. The raw data are packed with gzip.
Nothing personal is exported: only shapes, part names, systems and colours."""
import base64
import gzip
import json
import os
import re
from collections import defaultdict

import bmesh
import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
KIN = json.load(open(os.path.join(HERE, "INTERNALS.json"), encoding="utf-8"))
MECH = json.load(open(os.path.join(HERE, "MECHANISMS.json"), encoding="utf-8"))
SKIP = re.compile(r"^(Bridge_9_18|Key_teaching_red|Screw_|Nut_|Bolt_ECU|Tie_(?!rod)|Clips_|APS4_(?!board)|ECU_(EEPROM|board|header)|Lock_ECU|"
                  r"Immobiliser_(back|header)|Hold_down|Harness_relay_block|Carpet_edge|Floor_mats|"
                  r"Combustion_chamber|Port_|Bolts_knuckle|Interior_mirror|Stalk|Grab_handles|Sun_visor|Seat_belts)")
RENAME = {"Hose_vacuum_torn": "Hose_vacuum_regulator", "Hose_vacuum_plugged": "Hose_vacuum_plug"}      # the simulated car is healthy
# triangles allowed: first pattern that fits the name, then the system
LIMIT = [(r"^(Door_|Bumper|Side_panel|Frame_side|Wing_)", 6500), (r"^(Front_panel|Inner_wing_|Air_filter_housing)", 9000), (r"^(Bellows_air|Insulation_bulkhead)", 6500), (r"^Bonnet$", 7000),
         (r"^(Intake_|Cam_cover|Cover_timing|Mount_engine|Tower_damper|Reservoir_brake|Expansion_tank|Washer_tank|Oil_filler|Radiator|Canister|"
          r"Brake_master|Brake_booster|Sensor_flow|Battery|Wall_engine|Harness_front|Connector_injector|HT_lead|Module_ign)", 3400),
         (r"^(Hose|Cable_throttle|Seal_bonnet|Brace_scuttle|Headlamp|Regulator|Fuel_rail)", 2000),
         (r"^Tyre", 2400), (r"^Wheel_rim", 2200), (r"^(Cylinder_head|Housing_gearbox|Exhaust_manifold|Cylinder_block)$", 4200),
         (r"^(Crankshaft|Camshaft|Differential|Gearbox_)", 3400), (r"^(Piston_|Connecting_rod|Valves_|Flywheel|Throttle_body)", 1700),
         (r"^(Tappet|Shim|Springs_valve|Valve_guide|Oil_seals|Ring_set)", 420),
         (r"^(Bumper_front$|Bonnet$|Front_panel$|Wing_)", 4600),
         (r"^(Door_|Bonnet$|Bumper|Front_panel|Inner_wing|Roof|Frame_side|Side_panel)", 2300),
         (r"^(Harness|Main_harness|Connector|Wire)", 1000),
         (r"^Brake_(shoe|pad|wheel)|^(Bracket|Piston_caliper|Piston_wheel|Spreader|Support|Mount)", 450)]
SYS = {"Body": 1500, "Glass": 700, "Lighting": 900, "Interior": 1000, "Immobiliser": 500, "Front_axle": 700, "Rear_axle": 700,
       "Brakes": 900, "Steering": 700}
NO_TUBES = ("Body", "Glass", "Wheels", "Lighting", "Interior", "Front_axle", "Rear_axle", "Steering")
parts, mats, matkey, paths = [], [], {}, {}
P, N, I, C = [], [], [], []
LABEL = re.compile(r"label_|mark_white|bay_blue|bay_red|tyre_text")
nv = ni = 0


def material(o):
    m = o.active_material
    col, metal, rough = (0.6, 0.6, 0.6, 1.0), 0.0, 0.6
    if m:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
        if b:
            c = b.inputs["Base Color"].default_value
            col = (c[0], c[1], c[2], b.inputs["Alpha"].default_value)
            metal, rough = b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value
        else:
            col, metal, rough = tuple(m.diffuse_color), m.metallic, m.roughness
    k = tuple(round(v, 2) for v in (*col, metal, rough))
    if k not in matkey:
        matkey[k] = len(mats)
        mats.append(k)
    return matkey[k]


def main_material(o):
    """An object can have more materials: take the one with the largest area."""
    if o.type == "MESH" and len(o.material_slots) > 1:
        area = defaultdict(float)
        for p in o.data.polygons:
            area[p.material_index] += p.area
        o.active_material_index = min(max(area, key=area.get), len(o.material_slots) - 1)
    return material(o)


def thin(pts, n=60):
    pts = np.asarray(pts, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, s[-1], max(2, min(n, int(s[-1] / 0.02) + 2)))
    return [[round(float(np.interp(q, s, pts[:, k])), 4) for k in range(3)] for q in t]


def components(n, edges):
    p = list(range(n))

    def f(a):
        while p[a] != a:
            p[a] = p[p[a]]
            a = p[a]
        return a
    for a, b in edges:
        a, b = f(a), f(b)
        if a != b:
            p[max(a, b)] = min(a, b)
    d = defaultdict(list)
    for i in range(n):
        d[f(i)].append(i)
    return list(d.values())


def world(o):
    co = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", co)
    M = np.identity(4) if o.get("Engine_internals") else np.array(o.matrix_world)
    return co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]


def tubes(comps, edges, co):
    """Centre lines of the tubes in a mesh, the longest first."""
    E, out = {tuple(sorted(e)) for e in edges}, []
    for c in comps:
        if len(c) < 18 or c[-1] - c[0] + 1 != len(c):
            continue
        a = c[0]
        for s in range(5, 33):
            if len(c) % s or len(c) // s < 3:
                continue
            if (a, a + s - 1) in E and all((k, k + s) in E for k in range(a, a + len(c) - s, max(1, s // 2))):
                r = co[c].reshape(-1, s, 3)
                q = r.mean(1)
                length = np.linalg.norm(np.diff(q, axis=0), axis=1).sum()
                if length > 0.05 and length > 4 * np.linalg.norm(r[0] - q[0], axis=1).mean():
                    out.append((length, q))
                break
    return [q for _, q in sorted(out, key=lambda t: -t[0])]


def centre_line(o):
    cu = o.data
    keep = cu.bevel_depth, cu.extrude
    cu.bevel_depth = cu.extrude = 0
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = o.evaluated_get(dg).to_mesh()
    pts = [tuple(o.matrix_world @ v.co) for v in me.vertices]
    o.evaluated_get(dg).to_mesh_clear()
    cu.bevel_depth, cu.extrude = keep
    return pts


def mesh_of(o):
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)


BAKE = bpy.data.scenes.new("bake")
BAKE.render.engine = "CYCLES"
BAKE.cycles.samples = 1
BAKE.cycles.device = "CPU"
FLAT, NODES = {}, {}


def srgb(c):
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c < 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def flat(m):
    """Colour of a plain material, or None when nodes draw it (rust, dust). Those materials are rewired to shine with their colour."""
    if m is None:
        return np.array([0.6, 0.6, 0.6])
    if m.name not in FLAT:
        b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if m.node_tree else None
        if not b:
            FLAT[m.name] = srgb(m.diffuse_color[:3])
        elif not b.inputs["Base Color"].links:
            FLAT[m.name] = srgb(b.inputs["Base Color"].default_value[:3])
        else:
            FLAT[m.name] = None
            c = m.copy()
            c.name = "bake " + m.name
            t = c.node_tree
            b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED")
            e = t.nodes.new("ShaderNodeEmission")
            t.links.new(b.inputs["Base Color"].links[0].from_socket, e.inputs["Color"])
            for w in [n for n in t.nodes if n.type == "OUTPUT_MATERIAL"]:
                t.links.new(e.outputs[0], w.inputs["Surface"])
            NODES[m.name] = c
    return FLAT[m.name]


def colours(p):
    """sRGB colour of each corner of the thinned mesh."""
    me = p.data
    out = np.full((len(me.loops), 3), 0.6)
    mi, ls, lt = (np.empty(len(me.polygons), "i4") for _ in range(3))
    me.polygons.foreach_get("material_index", mi)
    me.polygons.foreach_get("loop_start", ls)
    me.polygons.foreach_get("loop_total", lt)
    corner = np.empty(len(me.loops), "i4")
    for a, b, k in zip(ls, lt, mi):
        corner[a:a + b] = k
    mats_ = list(me.materials) or [None]
    fl = [flat(m) for m in mats_]
    if any(f is None for f in fl):
        for k, m in enumerate(mats_):
            if fl[k] is None:
                me.materials[k] = NODES[m.name]
        at = me.color_attributes.new("bake", "FLOAT_COLOR", "CORNER")
        me.color_attributes.active_color = at
        me.color_attributes.render_color_index = me.color_attributes.find("bake")
        BAKE.collection.objects.link(p)
        with bpy.context.temp_override(scene=BAKE, view_layer=BAKE.view_layers[0], active_object=p, object=p, selected_objects=[p],
                                       selected_editable_objects=[p]):
            BAKE.view_layers[0].objects.active = p
            p.select_set(True, view_layer=BAKE.view_layers[0])
            bpy.ops.object.bake(type="EMIT", target="VERTEX_COLORS", use_clear=True)
        a = np.empty(len(me.loops) * 4, "f4")
        me.color_attributes["bake"].data.foreach_get("color", a)
        baked = srgb(a.reshape(-1, 4)[:, :3])
        BAKE.collection.objects.unlink(p)
    for k, f in enumerate(fl):
        w = corner == k
        out[w] = baked[w] if f is None else f
    return out


def palette(c, n=256):
    """At most n colours for the whole car (k-means on the colours that occur)."""
    q, inv, cnt = np.unique(np.round(c * 63).astype("i4"), axis=0, return_inverse=True, return_counts=True)
    inv, q, w = inv.ravel(), q / 63, np.sqrt(cnt)
    cen, d = [q[w.argmax()]], np.full(len(q), 9.0)
    while len(cen) < min(n, len(q)):                # start: colours far from those already taken
        d = np.minimum(d, ((q - cen[-1]) ** 2).sum(1))
        cen.append(q[(d * w ** 0.5).argmax()])
    cen = np.array(cen)
    for _ in range(12):
        near = ((q[:, None] - cen[None]) ** 2).sum(2).argmin(1)
        for k in range(len(cen)):
            m = near == k
            if m.any():
                cen[k] = np.average(q[m], axis=0, weights=w[m])
    return np.round(cen * 255).astype(int).tolist(), near[inv].astype("u1")


def emit(o, name, only=None):
    """Writes the triangles of o (only = set of vertices of a loose piece, chosen before thinning)."""
    global nv, ni
    if only is not None:
        me = o.data.copy()
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in only], context="VERTS")
        bm.to_mesh(me)
        bm.free()
        q = o.copy()
        q.data = me
        bpy.context.scene.collection.objects.link(q)
        o = q
        bpy.context.view_layer.update()
    mt = main_material(o)
    limit = 0.84 * next((n for r, n in LIMIT if re.match(r, name)), SYS.get(o.get("system"), 1100))
    q = bpy.data.objects.new("bake", mesh_of(o))
    q.matrix_world = o.matrix_world
    bpy.context.scene.collection.objects.link(q)
    names = [m.name if m else "" for m in q.data.materials]
    lab = {k for k, m in enumerate(names) if LABEL.search(m)}
    if lab:                                         # letters are cut out first, thinning would melt them
        lab |= {k for k, m in enumerate(names) if "wire_black" in m}
    # painted sheet and black sills in one part: each material is thinned on its own, so that the border between them stays straight
    groups = [set(range(len(names))) - lab, lab] if lab else [None]
    if re.match(r"^(Door_|Bumper|Side_panel|Frame_side|Wing_)", name) and len(names) > 1:
        dark = {k for k, m in enumerate(names) if "bumper_black" in m}
        gap = {k for k, m in enumerate(names) if "gap_dark" in m}         # dark strip in the gap: thinned with the paint it would stick out in splinters
        groups = [g for g in (set(range(len(names))) - dark - gap - lab, dark, gap, lab) if g]
    q.data.calc_loop_triangles()
    whole = max(1, len(q.data.loop_triangles))
    pieces = []
    for want in groups:
        p = q.copy()
        p.data = q.data.copy()
        bpy.context.scene.collection.objects.link(p)
        if want is not None:
            bm = bmesh.new()
            bm.from_mesh(p.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in want], context="FACES")
            bm.to_mesh(p.data)
            bm.free()
        p.data.calc_loop_triangles()
        nt = len(p.data.loop_triangles)
        most = max(300, min(2600, nt * 0.35)) if want and want == lab else limit * (1 if len(groups) < 3 and not (want and lab == set()) else nt / whole)
        if nt > most and not o.get("Mechanism") and o.type == "MESH":
            p.modifiers.new("thin", "DECIMATE").ratio = most / nt
            p.data = mesh_of(p)
            p.modifiers.clear()
        pieces.append(p)
    CO, CN, KEY, COL, off = [], [], [], [], 0
    for p in pieces:
        me = p.data
        me.calc_loop_triangles()
        nt = len(me.loop_triangles)
        if not nt:
            continue
        co = np.empty(len(me.vertices) * 3, "f4")
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        cn = np.empty(len(me.loops) * 3, "f4")
        me.corner_normals.foreach_get("vector", cn)
        cn = cn.reshape(-1, 3)
        lv = np.empty(len(me.loops), "i4")
        me.loops.foreach_get("vertex_index", lv)
        tri = np.empty(nt * 3, "i4")
        me.loop_triangles.foreach_get("loops", tri)
        rgb = colours(p)
        if not o.get("Engine_internals"):           # moving parts of the engine stay in their rest shape
            M = np.array(o.matrix_world)
            co = co @ M[:3, :3].T + M[:3, 3]
            cn = cn @ np.linalg.inv(M[:3, :3])
            if np.linalg.det(M[:3, :3]) < 0:
                tri = tri.reshape(-1, 3)[:, ::-1].ravel()
        cn = cn / np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-9)
        CO.append(co[lv[tri]])
        CN.append(cn[tri])
        COL.append(rgb[tri])
        # coarse normal and colour: joins corners that look almost the same
        KEY.append(np.c_[lv[tri] + off, np.round(cn[tri] * 3).astype("i4"), np.round(rgb[tri] * 14).astype("i4")])
        off += len(co)
    for p in pieces + [q]:
        me = p.data
        bpy.data.objects.remove(p)
        bpy.data.meshes.remove(me)
    if not CO:
        return
    CO, CN, COL = np.concatenate(CO), np.concatenate(CN), np.concatenate(COL)
    _, first, inv = np.unique(np.concatenate(KEY), axis=0, return_index=True, return_inverse=True)
    inv = inv.ravel()
    v, nn = CO[first], CN[first]
    assert len(v) < 65536, name
    lo, size = v.min(0), np.maximum(v.max(0) - v.min(0), 1e-6)
    P.append(np.round((v - lo) / size * 65535).astype("<u2"))
    N.append(np.round(nn * 127).astype("i1"))
    I.append(inv.astype("<u2"))
    C.append(COL[first])
    parts.append([name, o.get("system", "?"), nv, len(v), ni, len(inv), [round(float(x), 5) for x in lo],
                  [round(float(x), 6) for x in size], mt])
    nv += len(v)
    ni += len(inv)


def inside(co, lo, hi, eps=0.0015):
    return bool((co.min(0) > np.array(lo) - eps).all() and (co.max(0) < np.array(hi) + eps).all())


loose = defaultdict(list)
for q in KIN["loose_parts"]["items"]:
    loose[q["object"]].append(q)
LOOSE = {"Water_pump": "Pulley_water_pump", "Throttle_body": "Throttle_spindle"}
pivots, split = {}, []
if "alternator" in MECH["movers"]:
    pivots["alternator"] = MECH["movers"]["alternator"]["pivot"]
for o in sorted(bpy.data.objects, key=lambda q: (q.get("system", ""), q.name)):
    if o.type not in ("MESH", "CURVE") or SKIP.match(o.name) or not o.get("system"):
        continue
    name = RENAME.get(o.name, o.name)
    if o.type == "CURVE":
        if len(o.data.splines) == 1:
            q = centre_line(o)
            if len(q) > 1:
                paths[name] = thin(q)
        o.data.resolution_u = 3
        o.data.render_resolution_u = 0
        o.data.bevel_resolution = 2
        emit(o, name)
        continue
    edges = [tuple(e.vertices) for e in o.data.edges]
    co = world(o)
    comps = components(len(co), edges)
    if o.get("system") not in NO_TUBES and not o.get("Engine_internals"):
        for k, q in enumerate(tubes(comps, edges, co)[:4]):
            paths[name + (f"#{k}" if k else "")] = thin(q)
    taken, moving = set(), []
    for q in loose.get(o.name, []):                 # pieces melted into fixed parts that really turn
        for c in comps:
            if inside(co[c], q["box_min"], q["box_max"]):
                taken |= set(c)
                split.append(q["what"].split(":")[0])
                if "leave out" not in q["what"]:
                    moving += c
    if o.name == "Alternator" and "alternator" not in MECH["movers"]:                      # belt wheel, shaft end and nut
        c0 = [c for c in comps if co[c][:, 1].max() < -0.41]
        moving = [i for c in c0 for i in c]
        taken = set(moving)
        big = max(c0, key=len)
        pivots["alternator"] = [round(float(x), 4) for x in (co[big].min(0) + co[big].max(0)) / 2]
    if moving:
        emit(o, LOOSE.get(o.name, o.name + "_pulley"), set(moving))
    emit(o, name, set(range(len(co))) - taken if taken else None)


def belt(circles, y, n=6):
    """Closed line round circles [(x, z, r)], all touched from inside, circles listed clockwise."""
    tang = []
    for (x1, z1, r1), (x2, z2, r2) in zip(circles, circles[1:] + circles[:1]):
        dx, dz = x2 - x1, z2 - z1
        tang.append(np.arctan2(dz, dx) + np.arccos(np.clip((r1 - r2) / np.hypot(dx, dz), -1, 1)))
    out = []
    for k, (x, z, r) in enumerate(circles):
        turn = (tang[k - 1] - tang[k]) % (2 * np.pi)
        out += [[x + r * np.cos(tang[k - 1] - turn * t / n), y, z + r * np.sin(tang[k - 1] - turn * t / n)] for t in range(n + 1)]
    return thin(out + out[:1], 90)


def xz(k):
    return KIN["axes"][k]["origin"][0], KIN["axes"][k]["origin"][2]


def belt_y(n):
    return float(world(bpy.data.objects[n])[:, 1].mean())


paths["Belt_timing"] = belt([(*xz("crank"), 0.0325), (*xz("water_pump"), 0.031), (*xz("cam"), 0.061)], belt_y("Timing_belt"))
paths["Belt_alternator"] = belt([(*xz("crank"), 0.058), (pivots["alternator"][0], pivots["alternator"][2], 0.031)], belt_y("Alternator_belt"))
kin = {k: KIN[k] for k in ("up", "axes", "cylinders", "spring", "gearbox", "clutch", "thermostat", "belt")}
kin["ports"] = KIN["port_centre_lines"]
kin["pivots"] = pivots
kin["mech"] = {k: {q: v for q, v in m.items() if q not in ("driver", "formula", "basis", "note", "group", "reuse", "lining_note", "bracket_stays", "nodes")}
               for k, m in MECH["movers"].items()}
kin["look_inside"] = sum(MECH["transparent_for_a_look_inside"].values(), [])
# doors, bonnet, tailgate, tank flap: hinge, axis and angle are properties of the objects in Body_L3
kin["open"] = {o.name: dict(pivot=[round(v, 4) for v in o.matrix_world.translation], axis=str(o["opening_axis"]), deg=float(o["opening_angle_deg"]),
                            parts=[RENAME.get(c.name, c.name) for c in o.children_recursive])
               for o in bpy.data.objects if o.get("opening_axis") and o.get("system")}

out = dict(parts=parts, mats=mats, paths=paths, kin=kin, nv=nv, ni=ni)
out["palette"], ci = palette(np.concatenate(C))
raw = np.concatenate(P).tobytes() + np.concatenate(I).tobytes() + np.concatenate(N).tobytes() + ci.tobytes()
raw = gzip.compress(raw, 9, mtime=0)
target = os.path.join(HERE, "model.js")
with open(target, "w", encoding="utf-8", newline="\n") as f:
    f.write("// Made by export_model.py. Do not edit.\nwindow.MODEL=" + json.dumps(out, separators=(",", ":")))
    f.write(';\nwindow.MODEL.data="' + base64.b64encode(raw).decode() + '";\n')
names = {q[0] for q in parts}
lost = [m for m in ("Piston_1", "Camshaft", "Gearbox_gear_1", "Throttle_plate", "Throttle_spindle", "Pulley_water_pump") if m not in names]
print("EXPORT parts", len(parts), "triangles", ni // 3, "vertices", nv, "materials", len(mats), "paths", len(paths), "MB",
      round(os.path.getsize(target) / 1e6, 2), "pivots", pivots, "split", split, "MISSING" if lost else "", *lost)

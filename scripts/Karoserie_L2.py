"""Level 2: body, glass, lighting and interior of the VAZ 2112, shaped to the factory drawing.

Systems built here: Karoserie, Skla, Osvetleni, Interier (collection names from
common.SYSTEMS). Every other system stays with its own group's file. Object names are the
same as in Karoserie_L1.py, so references and assemble.py keep working; new sub-parts
(Vyztuha_torpeda, Zadni_lavice_oprerky) have new names.

Run:  blender -b --factory-startup --python scripts/Karoserie_L2.py
Out:  parts/Karoserie_L2.blend, renders/Karoserie_L2*.png

Shape source: the manufacturer's dimension drawing of the 2112 reproduced by vazbook.ru
(side view https://www.vazbook.ru/img/vaz_2110/1942.webp, front/rear views .../1943.webp).
Positions were read off the side view at 6.034 mm per pixel (wheelbase 2492 mm = 413 px,
front axle at px 134.5, ground at px 243); the drawing is a small illustration, so read
values are good to roughly +-20 mm. Every reference value and its calculation is in
reference/Karoserie.csv. Parts the drawing does not show stay estimates (level 1).
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))
SRC = "L1 odhad z rozmeru 2112 (common.py) a tvaru 2112, bez vykresu"
SRC2 = ("L2 tovarni vykres hlavnich rozmeru 2112 (vazbook.ru 1942.webp bok, 1943.webp predek/zadek), "
        "odmereno 6.034 mm/px; viz reference/Karoserie.csv")
SIDES = ((1, "L"), (-1, "P"))   # L = +Y (strana ridice), P = -Y

c.reset_scene()
GROUP = ("Karoserie", "Skla", "Osvetleni", "Interier")
cols = {n: c.collection(n) for n in GROUP}
mats = {n: c.material(n) for n in GROUP}

REAR_AXLE = -c.WHEELBASE
# Wheel-arch cut radii. Tyres are 0.2915 m in radius; front arch from the drawing (arch top
# ~0.70 m), rear arch kept with 4 cm clearance (the drawing shows the rear tyre tucked into
# the arch lip, which a cylinder cut cannot do without touching the tyre).
ARCH_R_FRONT = 0.37
ARCH_R_REAR = 0.335
SHELL_T = 0.004     # outer panel thickness used for display (real steel ~0.8 mm)


# --- body width functions (from the front/rear views of the drawing) ----------
def W(x, z):
    """Half-width of the body side below the beltline at (x, z): 1676/2 at the widest,
    slight barrel section. In front of X 0.40 the side wraps round the nose along the
    headlamp/indicator plan line xf(y) (so wing, indicator and headlamp meet flush); behind
    X -2.98 it is rounded into the tail."""
    w = 0.838 - 0.25 * (z - 0.62) ** 2
    if x > 0.40:
        w *= math.sqrt(max(0.0, (0.70 - x) / 0.30))
    if x < -2.98:
        w -= 1.6 * (-2.98 - x) ** 2
    return w


def WG(x, z):
    """Half-width of the greenhouse above the beltline: 0.80 at Z 1.0, 0.56 at the roof
    (drawing front/rear view), narrower towards the A-pillar base and towards the tailgate
    (so that the D pillars end at the rear glass edge, 1160/2 + frame)."""
    w = 0.80 - 0.595 * (z - 1.0)
    if x > -0.70:
        w -= 0.08 * min(1.0, (x + 0.70) / 0.35)
    if x < -2.60:
        w -= 0.24 * (-2.60 - x)
    return w


def xf(y):
    """Plan-view line of the headlamp fronts: inner end X 0.664, outer end of indicator 0.463."""
    return 0.70 - 0.30 * (abs(y) / 0.838) ** 2


def xr(y):
    """Plan-view line of the rear face (tail lamps, tailgate, rear panel)."""
    return -3.29 + 0.20 * (abs(y) / 0.80) ** 4


# --- bmesh building blocks (several may go into one object) -----------------
def add_plate(bm, pts, t, n=None):
    """Flat n-gon from 3D points, thickened by t along its normal (or along n)."""
    pts = [Vector(p) for p in pts]
    if n is None:
        n = Vector((0, 0, 0))
        for i, p in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            n += Vector(((p.y - q.y) * (p.z + q.z), (p.z - q.z) * (p.x + q.x), (p.x - q.x) * (p.y + q.y)))
    n = Vector(n).normalized() * t
    a = [bm.verts.new(p) for p in pts]
    b = [bm.verts.new(p + n) for p in pts]
    bm.faces.new(a)
    bm.faces.new(list(reversed(b)))
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((a[i], a[j], b[j], b[i]))


def add_prism(bm, pts_xz, y0, y1):
    """Side profile (x, z) extruded from y0 to y1."""
    add_plate(bm, [(x, y0, z) for x, z in pts_xz], y1 - y0, (0, 1, 0))


def add_bar(bm, p0, p1, w, t, n):
    """Flat bar from p0 to p1, width w, thickness t, lying across normal n."""
    p0, p1, n = Vector(p0), Vector(p1), Vector(n).normalized()
    s = n.cross(p1 - p0).normalized() * (w / 2)
    add_plate(bm, (p0 - s, p1 - s, p1 + s, p0 + s), t, n)


def add_box(bm, center, size, tilt_deg=0.0):
    m = (Matrix.Translation(center) @ Matrix.Rotation(math.radians(tilt_deg), 4, "Y")
         @ Matrix.Diagonal((*size, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=m)


def add_rod(bm, p0, p1, r, segments=16):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    m = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r, radius2=r,
                          depth=d.length, matrix=m)


def add_torus(bm, centre, normal, R, r, seg=32, seg2=8):
    q = Vector(normal).to_track_quat("Z", "Y")
    rows = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        row = []
        for j in range(seg2):
            b = 2 * math.pi * j / seg2
            local = Vector(((R + r * math.cos(b)) * math.cos(a),
                            (R + r * math.cos(b)) * math.sin(a), r * math.sin(b)))
            row.append(bm.verts.new(Vector(centre) + q @ local))
        rows.append(row)
    for i in range(seg):
        for j in range(seg2):
            i2, j2 = (i + 1) % seg, (j + 1) % seg2
            bm.faces.new((rows[i][j], rows[i2][j], rows[i2][j2], rows[i][j2]))


def add_grid(bm, outer, inner):
    """Closed thin shell from two matching grids of points (outer skin, inner skin)."""
    nu, nv = len(outer) - 1, len(outer[0]) - 1
    o = [[bm.verts.new(p) for p in row] for row in outer]
    n = [[bm.verts.new(p) for p in row] for row in inner]
    for i in range(nu):
        for j in range(nv):
            bm.faces.new((o[i][j], o[i + 1][j], o[i + 1][j + 1], o[i][j + 1]))
            bm.faces.new((n[i][j + 1], n[i + 1][j + 1], n[i + 1][j], n[i][j]))
    for i in range(nu):
        for j in (0, nv):
            bm.faces.new((o[i][j], n[i][j], n[i + 1][j], o[i + 1][j]))
    for j in range(nv):
        for i in (0, nu):
            bm.faces.new((o[i][j], o[i][j + 1], n[i][j + 1], n[i][j]))


def resample(poly, n):
    """n points spaced evenly by length along a polyline of 2D tuples."""
    pts = [Vector(p) for p in poly]
    seg = [(b - a).length for a, b in zip(pts, pts[1:])]
    total = sum(seg)
    out = []
    for k in range(n):
        d = total * k / (n - 1)
        for a, b, s in zip(pts, pts[1:], seg):
            if d <= s or b is pts[-1]:
                out.append(a.lerp(b, min(1.0, d / s) if s else 0.0))
                break
            d -= s
    return out


def side_shell(bm, left, right, s, wf=W, t=SHELL_T, nu=28, nv=14, out=0.0):
    """Body-side panel lying on the surface y = s * wf(x, z). left/right are its front and
    rear edges in side view (x, z), bottom to top; top and bottom edges are straight."""
    L, R = resample(left, nv + 1), resample(right, nv + 1)
    outer, inner = [], []
    for i in range(nu + 1):
        u = i / nu
        o_row, i_row = [], []
        for j in range(nv + 1):
            p = L[j].lerp(R[j], u)
            y = s * (wf(p.x, p.y) + out)
            o_row.append(Vector((p.x, y, p.y)))
            i_row.append(Vector((p.x, y - s * t, p.y)))
        outer.append(o_row)
        inner.append(i_row)
    add_grid(bm, outer, inner)


def plan_band(bm, plan, z0, z1, t, bulge=lambda z: 0.0, nu=40, nv=8):
    """Band that follows a plan-view polyline (x, y) and spans z0..z1; bulge(z) pushes the
    surface out along the plan normal (rounded vertical profile); t = thickness inwards."""
    P = resample(plan, nu + 1)
    normals = []
    for i in range(nu + 1):
        a, b = P[max(0, i - 1)], P[min(nu, i + 1)]
        tng = (b - a).normalized()
        normals.append(Vector((tng.y, -tng.x)))
    outer, inner = [], []
    for i in range(nu + 1):
        o_row, i_row = [], []
        for j in range(nv + 1):
            z = z0 + (z1 - z0) * j / nv
            q = P[i] + normals[i] * bulge(z)
            o_row.append(Vector((q.x, q.y, z)))
            i_row.append(Vector((q.x - normals[i].x * t, q.y - normals[i].y * t, z)))
        outer.append(o_row)
        inner.append(i_row)
    add_grid(bm, outer, inner)


def sheet(bm, f, nu, nv, off):
    """Surface from f(u, v) -> Vector with u, v in 0..1, thickened by the vector off."""
    outer = [[f(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)]
    inner = [[p + Vector(off) for p in row] for row in outer]
    add_grid(bm, outer, inner)


def interp(pts, x):
    """Piecewise-linear z(x) through (x, z) points sorted by decreasing x."""
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        if x1 <= x <= x0:
            return z0 + (z1 - z0) * (x0 - x) / (x0 - x1)
    return pts[0][1] if x > pts[0][0] else pts[-1][1]


def side_patch(bm, x0, x1, z0, z1, s, wf, out=0.0, t=SHELL_T, nu=60, nv=24):
    """Rectangle (side view) x0..x1 x z0..z1 lying on the surface y = s * (wf(x, z) + out);
    trimmed to its real outline afterwards with bool_with()."""
    outer, inner = [], []
    for i in range(nu + 1):
        x = x0 + (x1 - x0) * i / nu
        o_row, i_row = [], []
        for j in range(nv + 1):
            z = z0 + (z1 - z0) * j / nv
            y = s * (wf(x, z) + out)
            o_row.append(Vector((x, y, z)))
            i_row.append(Vector((x, y - s * t, z)))
        outer.append(o_row)
        inner.append(i_row)
    add_grid(bm, outer, inner)


def side_prism(pts_xz, s):
    """Builder of a side-view outline extruded across one body side (boolean tool)."""
    return lambda bm: add_prism(bm, pts_xz, *sorted((s * 0.25, s * 1.30)))


def bool_with(obj, builder, op="DIFFERENCE"):
    """Apply a boolean with a throw-away tool mesh made by builder(bm)."""
    bm = bmesh.new()
    builder(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("_rez")
    bm.to_mesh(me)
    bm.free()
    tool = bpy.data.objects.new("_rez", me)
    cols["Karoserie"].objects.link(tool)
    mod = obj.modifiers.new("Bool", "BOOLEAN")
    mod.object = tool
    mod.operation = op
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(tool)


def top_flange(bm, x0, x1, ztop, s, n=24):
    """Near-horizontal strip closing the shoulder between the body side (W) and the
    greenhouse (WG) along a top edge z = ztop(x)."""
    def f(u, v):
        x = x0 + (x1 - x0) * u
        z = ztop(x)
        return Vector((x, s * (W(x, z) * (1 - v) + WG(x, z) * v), z))
    sheet(bm, f, n, 2, (0, 0, -SHELL_T))


def make(name, bm, system, note="", poruchy=None, source=SRC, level=1):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    obj = c.mesh_from_bmesh(name, bm, cols[system], mats[system])
    c.tag(obj, system, level, source, note)
    if poruchy:
        obj["poruchy"] = poruchy
    return obj


def part(name, system, builder, note="", poruchy=None, source=SRC, level=1):
    bm = bmesh.new()
    builder(bm)
    return make(name, bm, system, note, poruchy, source, level)


def cut_arch(obj, x, r):
    cutter = c.cylinder("_podbeh", (x, 0, c.WHEEL_RADIUS), r, c.WIDTH + 0.4,
                        cols["Karoserie"], axis="Y", segments=64)
    mod = obj.modifiers.new("Podbeh", "BOOLEAN")
    mod.object = cutter
    mod.operation = "DIFFERENCE"
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter)


def bevelled(obj, width):
    m = obj.modifiers.new("Bevel", "BEVEL")
    m.width = width
    m.segments = 2
    return obj


def tilted_box(name, system, center, size, tilt_deg, note="", poruchy=None, bevel=0.0,
               source=SRC, level=1):
    """Box rotated about Y around its centre; negative tilt leans the top backwards (-X)."""
    obj = c.box(name, (0, 0, 0), size, cols[system], mats[system], bevel=bevel)
    obj.location = center
    obj.rotation_euler = (0, math.radians(tilt_deg), 0)
    c.tag(obj, system, level, source, note)
    if poruchy:
        obj["poruchy"] = poruchy
    return obj


# =============================================================================
# KAROSERIE
# =============================================================================
# Side-view key points (x, z) read off the drawing (see module docstring):
#   bumper nose 0.83 / bottom 0.31; bonnet front edge 0.643/0.827 -> rear edge -0.20/1.008;
#   windscreen visible base -0.342/1.05 (glass runs on under the cowl to ~-0.25/1.00),
#   top -1.00/1.415; roof 1.435; roof end / tailgate glass top -2.43/1.405; spoiler tip
#   -3.21/1.27; tail lamps Z 0.709..0.871; rear bumper bottom 0.305; beltline 1.00;
#   door bottom 0.326; sill bottom 0.241; door cut lines -0.461, -1.487/-1.578, -2.088..-2.314.

# --- Floor, tunnel, firewall, front side members (L1 layout; interfaces kept) ----------
# Everything of the floor pan stays above the sill bottom (Z 0.241, drawing) so that nothing
# shows below the sills in side view: the front floor is a 10 mm sheet Z 0.242..0.252.
STEP_X = -1.74      # schod (heel kick) za prednimi sedadly; za nim zvysena podlaha nad nadrzi
TUN_HW = 0.155      # vnitrni polovicni sirka tunelu
TUN_TOP = 0.38      # vnitrni vyska stropu tunelu


def fw_x(z):
    """X of the sloped firewall at height z: -0.40 at the floor, -0.56 under the windscreen."""
    return -0.40 - 0.16 * (z - 0.21) / 0.69


FLOOR_BOT, FLOOR_TOP = 0.242, 0.252
part("Podlaha_predni", "Karoserie",
     lambda bm: [add_box(bm, ((-0.40 + STEP_X) / 2, s * (TUN_HW + 0.78) / 2, (FLOOR_BOT + FLOOR_TOP) / 2),
                         (-0.40 - STEP_X, 0.78 - TUN_HW, FLOOR_TOP - FLOOR_BOT)) for s in (1, -1)],
     f"podlaha od paty prepazky (X=-0.40) po schod (X={STEP_X}); uprostred vyrez pro tunel",
     "Rez pod koberci (zatéká dveřmi nebo čelním sklem), prorezlé dno u prahů; mokrý koberec = hledat netěsnost.")
part("Podlaha_zadni_a_kufr", "Karoserie",
     lambda bm: (add_box(bm, ((STEP_X - 2.15) / 2, 0, 0.455), (STEP_X + 2.15, 1.56, 0.03)),
                 # mezi podbehy uzsi, u vezi pruzin jeste uzsi (pruzina prochazi do veze)
                 add_box(bm, (-2.255, 0, 0.455), (0.21, 1.14, 0.03)),
                 add_box(bm, (-2.46, 0, 0.455), (0.20, 0.86, 0.03)),
                 add_box(bm, (-2.705, 0, 0.455), (0.29, 1.14, 0.03)),
                 add_box(bm, (-2.925, 0, 0.455), (0.15, 1.56, 0.03)),
                 # boot floor end rounded in plan like the rear face (stays inside the body)
                 add_plate(bm, [(-3.0, 0.78, 0.44), (-3.06, 0.74, 0.44), (-3.10, 0.70, 0.44)]
                           + [(xr(y) + 0.03, y, 0.44) for y in (0.66, 0.55, 0.40, 0.20, 0.0, -0.20, -0.40,
                                                                -0.55, -0.66)]
                           + [(-3.10, -0.70, 0.44), (-3.06, -0.74, 0.44), (-3.0, -0.78, 0.44)],
                           0.03, (0, 0, 1)),
                 # schod: dve casti vedle vyrezu pro vyfuk, pod nimi volno pro lanka rucni brzdy
                 *[add_box(bm, (STEP_X - 0.0075, s * (TUN_HW + 0.78) / 2, 0.355),
                           (0.015, 0.78 - TUN_HW, 0.23)) for s in (1, -1)],
                 add_box(bm, (STEP_X - 0.0075, 0, (TUN_TOP + 0.47) / 2), (0.015, 2 * TUN_HW, 0.47 - TUN_TOP))),
     "zvysena podlaha (spodni strana Z=0.44) nad nadrzi a kufr; schod za prednimi sedadly "
     f"X={STEP_X} s vyrezem pro vyfuk; mezi podbehy uzsi; jamka rezervy chybi; otvor pro plnici hrdlo",
     "Voda v jamce rezervy (netěsné páté dveře nebo zadní světla), rez kolem nádrže.")


def tunnel(bm):
    for s in (1, -1):    # bocni steny
        add_box(bm, ((-0.40 + STEP_X) / 2, s * (TUN_HW + 0.0075), (FLOOR_BOT + TUN_TOP) / 2),
                (-0.40 - STEP_X, 0.015, TUN_TOP - FLOOR_BOT))
    add_box(bm, ((-0.40 + STEP_X) / 2, 0, TUN_TOP + 0.0075), (-0.40 - STEP_X, 2 * TUN_HW + 0.03, 0.015))


part("Tunel", "Karoserie", tunnel,
     "stredovy tunel: obraceny U otevreny dolu, vnitrek Y +-0.155, strop Z 0.38; uvnitr vyfuk, "
     "tahlo razeni a tahlo rucni brzdy",
     "Rez a propálení nad katalyzátorem / u závěsů výfuku; uvolněný tepelný štít drnčí.")
part("Stena_motoroveho_prostoru", "Karoserie",
     lambda bm: add_plate(bm, ((fw_x(FLOOR_BOT), 0.74, FLOOR_BOT), (fw_x(FLOOR_BOT), TUN_HW + 0.015, FLOOR_BOT),
                               (fw_x(TUN_TOP + 0.015), TUN_HW + 0.015, TUN_TOP + 0.015),
                               (fw_x(TUN_TOP + 0.015), -TUN_HW - 0.015, TUN_TOP + 0.015),
                               (fw_x(FLOOR_BOT), -TUN_HW - 0.015, FLOOR_BOT), (fw_x(FLOOR_BOT), -0.74, FLOOR_BOT),
                               (fw_x(0.90), -0.74, 0.90), (fw_x(0.90), 0.74, 0.90)), 0.02),
     "prepazka motor/kabina sikmo X -0.40 (dole) .. -0.56 (nahore), dole vykrojena pro tunel "
     "(katalyzator pod ni); pred ni hreben rizeni a posilovac brzd z Podvozek_L1, za ni pedaly; "
     "nahore na ni navazuje Vyztuha_torpeda",
     "Netěsné průchodky (kabeláž, lanko spojky) – voda a hluk z motoru v kabině.")
# Steering intermediate shaft (Podvozek_L2, group Rizeni) passes the firewall between its two
# joints: lower flexible coupling centre (-0.306, 0.3375, 0.547), upper universal joint centre
# (-0.52, 0.37, 0.64). Hole + rubber grommet where that axis meets the firewall plane.
SHAFT_A, SHAFT_B = Vector((-0.306, 0.3375, 0.547)), Vector((-0.52, 0.37, 0.64))


def fw_gap(p):
    return p.x - fw_x(p.z)


_t = fw_gap(SHAFT_A) / (fw_gap(SHAFT_A) - fw_gap(SHAFT_B))
SHAFT_PASS = SHAFT_A.lerp(SHAFT_B, _t)
SHAFT_DIR = (SHAFT_B - SHAFT_A).normalized()
bool_with(bpy.data.objects["Stena_motoroveho_prostoru"],
         lambda bm: add_rod(bm, SHAFT_PASS - SHAFT_DIR * 0.08, SHAFT_PASS + SHAFT_DIR * 0.08, 0.035, 24))
bpy.data.objects["Stena_motoroveho_prostoru"]["note"] += "; otvor pro mezihridel rizeni"
part("Pruchodka_rizeni", "Karoserie",
     lambda bm: add_torus(bm, SHAFT_PASS, SHAFT_DIR, 0.035, 0.009, 24, 8),
     "pryzova pruchodka (tesneni) mezihridele rizeni ve stene motoroveho prostoru; poloha = pruchod osy "
     "mezihridele (Podvozek_L2) rovinou steny, rozmer odhad",
     "Natržená nebo vypadlá průchodka – hluk motoru a voda u pedálů.")
part("Vyztuha_torpeda", "Karoserie",
     lambda bm: (add_plate(bm, ((fw_x(0.90), 0.70, 0.90), (fw_x(0.90), -0.70, 0.90),
                                (-0.21, -0.70, 0.975), (-0.21, 0.70, 0.975)), 0.012),
                 # mrizka pod celnim sklem (mezi zadni hranou kapoty a viditelnym spodkem skla)
                 add_plate(bm, ((-0.19, 0.68, 0.995), (-0.19, -0.68, 0.995),
                                (-0.345, -0.68, 1.065), (-0.345, 0.68, 1.065)), 0.008)),
     "horni prepazka (torpedo, vodni kanal) od horni hrany steny motoroveho prostoru pod celni sklo "
     "+ mrizka pod celnim sklem; viditelna hrana mrizky podle vykresu (X -0.342, Z 1.05), zbytek odhad",
     "Ucpaný odtok vodního kanálu pod mřížkou – voda teče do topení a na koberec u spolujezdce.")
SPAR_NOTE = ("predni podelnik (odhad): na okraji motoroveho prostoru Y 0.45..0.55, prerusen nad osou "
             "poloos; predni cast nese levy silentblok motoru a konzolu vzpery, zadni cast klesa pod podlahu")
for s, sd in SIDES:
    part(f"Podelnik_predni_{sd}", "Karoserie",
         lambda bm, s=s: (add_box(bm, (0.39, s * 0.50, 0.355), (0.58, 0.10, 0.09)),
                          add_prism(bm, [(-0.08, 0.38), (-0.40, 0.30), (-0.85, 0.30), (-0.85, FLOOR_BOT),
                                         (-0.40, FLOOR_BOT), (-0.08, 0.28)], *sorted((s * 0.45, s * 0.55)))),
         SPAR_NOTE,
         "Rez a deformace po nárazu; praskliny u uchycení motoru a ramen.")
    # Sill: closed box section under the doors; bottom Z 0.241 from the drawing, outer face on W.
    part(f"Prah_{sd}", "Karoserie",
         lambda bm, s=s: add_prism(bm, [(-0.36, 0.241), (-2.15, 0.241), (-2.15, 0.336), (-0.36, 0.336)],
                                   *sorted((s * 0.72, s * W(-1.2, 0.29)))),
         "prah mezi podbehy, spodni hrana Z 0.241 podle vykresu, vnejsi plocha v rovine boku",
         "Nejčastější rez na 2112: prahy rezaví zevnitř, díry u zvedákových bodů; kontrolovat zespodu.",
         source=SRC2, level=2)

# Front strut towers: cup over the strut top mount of Podvozek_L2 (Horni_ulozeni_PL/PP: centre
# X -0.01, Y +-0.5485, top Z 0.866); top plate on the mount with a hole for the piston rod.
STRUT_TOP = (-0.01, 0.5485, 0.866)
for s, sd in SIDES:
    cx, cy, cz = STRUT_TOP[0], s * STRUT_TOP[1], STRUT_TOP[2]
    v = part(f"Vez_tlumice_predni_{sd}", "Karoserie",
             lambda bm, cx=cx, cy=cy, cz=cz: (add_rod(bm, (cx, cy, 0.70), (cx, cy, cz + 0.010), 0.10, 32)),
             "vez predniho tlumice (miska v predni casti vnitrniho blatniku): horni deska dosedá na horni "
             "operu vzpery z Podvozek_L2 (Z 0.866), otvor pro pistnici; prumer a spodni okraj odhad",
             "Praskliny a rez kolem otvorů šroubů horní opěry (voda pod těsněním kapoty).")
    bool_with(v, lambda bm, cx=cx, cy=cy, cz=cz: add_rod(bm, (cx, cy, 0.69), (cx, cy, cz), 0.096, 32))
    bool_with(v, lambda bm, cx=cx, cy=cy, cz=cz: add_rod(bm, (cx, cy, cz - 0.01), (cx, cy, cz + 0.02), 0.025, 24))

for s, sd in SIDES:
    part(f"Podbeh_zadni_vnitrni_{sd}", "Karoserie",
         lambda bm, s=s: (add_box(bm, (-2.255, s * 0.58, 0.555), (0.21, 0.02, 0.23)),
                          add_box(bm, (-2.705, s * 0.58, 0.555), (0.29, 0.02, 0.23)),
                          add_box(bm, (-2.50, s * 0.69, 0.655), (0.70, 0.24, 0.03)),
                          # dutá vez nad pruzinou a tlumicem: dve cela, vnitrni stena, strop
                          *[add_box(bm, (x, s * 0.515, 0.6), (0.01, 0.17, 0.32)) for x in (-2.355, -2.565)],
                          add_box(bm, (-2.46, s * 0.425, 0.6), (0.22, 0.01, 0.32)),
                          add_box(bm, (-2.46, s * 0.515, 0.7555), (0.22, 0.18, 0.015))),
         "vnitrni zadni podbeh jako stena + strop nad kolem + duta vez pro pruzinu a tlumic "
         "(horni uchyceni Z=0.75 podle Podvozek_L1); stena az nad podlahou, rameno a trubky pod ni",
         "Rez na spoji vnitřního a vnějšího podběhu; zatéká do kufru.")

# --- Roof and upper side frames (A, B, C, D pillars + roof rail) -------------
ROOF = [(-0.965, 1.412), (-1.30, 1.428), (-1.90, 1.435), (-2.15, 1.428), (-2.43, 1.405)]
ROOF_HW = 0.565
ROOF_CROWN = 0.03


def roof_z(x, y=0.0):
    return interp(ROOF, x) - ROOF_CROWN * (y / ROOF_HW) ** 2


def roof_sheet(bm):
    def f(u, v):
        y = (2 * v - 1) * ROOF_HW
        x = (-0.965 - 0.05 * (y / ROOF_HW) ** 2) * (1 - u) + (-2.43) * u
        return Vector((x, y, roof_z(x, y)))
    sheet(bm, f, 30, 12, (0, 0, -0.006))


part("Strecha", "Karoserie", roof_sheet,
     "strecha prohnuta podelne i pricne; predni hrana nad celnim sklem X -0.95..-1.00, nejvyssi bod "
     "1.435 u X -1.9, zadni hrana (horni hrana zadniho skla) X -2.43 podle vykresu",
     "Rez pod okapovými lištami a kolem antény; zatékání na stropnici.", SRC2, 2)

# Window openings in side view (x, z), from the drawing.
WIN_FRONT = [(-0.62, 1.0), (-1.17, 1.388), (-1.465, 1.388), (-1.465, 1.0)]
WIN_REAR = [(-1.585, 1.0), (-1.585, 1.389), (-2.115, 1.389), (-2.314, 1.0)]
WIN_QUARTER = [(-2.483, 1.05), (-2.266, 1.343), (-2.96, 1.065)]


def gpt(x, z, s, out=0.0):
    """Point on the greenhouse surface, pushed out by `out`."""
    return (x, s * (WG(x, z) + out), z)


# Outer outline of each door's window frame (side view): the body side frame leaves these open.
DOOR_FRAME = {
    "predni": [(-0.585, 0.95), (-0.585, 1.0), (-1.15, 1.398), (-1.487, 1.398), (-1.487, 0.95)],
    "zadni": [(-1.578, 0.95), (-1.578, 1.398), (-2.125, 1.398), (-2.325, 1.0), (-2.33, 0.95)],
}
# Body side frame above the beltline: from the windscreen side edge (A pillar) along the roof
# edge to the rear glass side edge (D pillar), down to the beltline of the quarter panel.
GREENHOUSE = ([(-0.35, 1.0), (-1.015, 1.387)]
              + [(x, roof_z(x, ROOF_HW) - 0.004) for x in (-1.15, -1.30, -1.60, -1.90, -2.15, -2.43)]
              + [(-3.07, 1.13), (-3.12, 1.07), (-2.32, 1.0)])


def add_to(obj, builder):
    """Append more geometry (made by builder(bm)) to an existing object's mesh."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    builder(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()


def outline_patch(name, system, outline, holes, s, wf, out, note, poruchy=None, source=SRC2, level=2):
    """Thin panel lying on the surface y = s * (wf + out), trimmed to a side-view outline,
    with side-view holes cut through it."""
    xs, zs = [p[0] for p in outline], [p[1] for p in outline]
    obj = part(name, system, lambda bm: side_patch(bm, min(xs) - 0.02, max(xs) + 0.02,
                                                   min(zs) - 0.02, max(zs) + 0.02, s, wf, out),
               note, poruchy, source, level)
    bool_with(obj, side_prism(outline, s), "INTERSECT")
    for h in holes:
        bool_with(obj, side_prism(h, s))
    return obj


for s, sd in SIDES:
    outline_patch(f"Ram_bocni_{sd}", "Karoserie", GREENHOUSE,
                  [DOOR_FRAME["predni"], DOOR_FRAME["zadni"], WIN_QUARTER], s, WG, 0.0,
                  "bocni ram nad okenni linii jako jeden plech na plose bocnice (tumblehome): sloupek A "
                  "podel bocni hrany celniho skla, nad dvermi okapova hrana strechy, sloupek B mezi "
                  "dvermi, C pred bocnim okenkem, D podel bocni hrany zadniho skla; otvory pro ramecky "
                  "dveri a bocni okenko podle vykresu",
                  "Rez u paty sloupku A a pod okapem; netěsnost okapu = voda na stropnici.")

# --- Front wings (with arch) and rear quarter panels (with arch) -------------
WING_TOP = [(0.465, 0.81), (-0.47, 0.99)]     # ramenni linie blatniku (horni hrana boku)


def wing_top_z(x):
    return interp(WING_TOP, x)


for s, sd in SIDES:
    def wing(bm, s=s):
        # side from the A pillar / front door gap round the front corner to the indicator (the side
        # surface W wraps onto the headlamp line there), down to the bumper top and the sill
        side_shell(bm, [(0.455, 0.31), (0.465, 0.81)], [(-0.461, 0.241), (-0.47, 0.99)], s, nu=40, nv=24)
        # top flange between the bonnet and the side (to the inner edge Y 0.68)
        def f(u, v):
            x = 0.465 - 0.935 * u
            z = wing_top_z(x)
            return Vector((x, s * (W(x, z) * (1 - v) + 0.68 * v), z))
        sheet(bm, f, 20, 2, (0, 0, -SHELL_T))
    w = part(f"Blatnik_predni_{sd}", "Karoserie", wing,
             "predni blatnik, sroubovany: bok od spary dveri X -0.461 (vykres) pres podbeh az k predni "
             "smerovce, kde se bok stáčí do pudorysne linie svetlometu; dole k horni hrane narazniku a "
             "k prahu; vyrez podbehu r 0.37 kolem X=0",
             "Rez na hraně podběhu a u spodního konce za kolem (sbírá vodu a sůl).", SRC2, 2)
    cut_arch(w, 0.0, ARCH_R_FRONT)

    def quarter(bm, s=s):
        side_shell(bm, [(-2.10, 0.33), (-2.20, 0.45), (-2.27, 0.62), (-2.305, 0.80), (-2.32, 1.0)],
                   [(-3.13, 0.33), (-3.13, 1.07)], s)
        # shoulder between the quarter top and the greenhouse
        top_flange(bm, -2.32, -3.13, lambda x: 1.0 + 0.07 * (-2.32 - x) / 0.81, s)

    def rear_corner(bm, s=s):
        # rear corner above the tail lamp, turned onto the rear face (plan line xr) up to the tailgate
        ys = [0.80, 0.76, 0.72, 0.68, 0.64, 0.60, 0.56, 0.52, 0.49]
        plan = [(xr(y), s * y) for y in ys]
        if s < 0:
            plan = list(reversed(plan))
        plan_band(bm, plan, 0.871, 1.07, SHELL_T, nu=12, nv=4)
    q = part(f"Bocnice_zadni_{sd}", "Karoserie", quarter,
             "zadni bocnice (privarena) od zadni spary zadnich dveri po zadni roh vcetne rohu nad zadni "
             "svitilnou az k patym dverim; okenni linie stoupa k zadnimu okenku podle vykresu; vyrez "
             "podbehu r 0.335 kolem X=-2.492",
             "Rez zadního podběhu a u spoje s prahem; přes díry teče voda do kufru.", SRC2, 2)
    cut_arch(q, REAR_AXLE, ARCH_R_REAR)
    add_to(q, rear_corner)

# --- Fuel filler (right rear, side P): neck route from Pohon_L1 Plnici_hrdlo ---
FILLER_ROUTE = [(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446),
                (-2.065, -0.696, 0.482), (-2.125, -0.73, 0.525), (-2.191, -0.752, 0.57),
                (-2.263, -0.77, 0.611), (-2.341, -0.783, 0.648), (-2.425, -0.79, 0.68),
                (-2.517, -0.794, 0.709), (-2.619, -0.797, 0.738), (-2.73, -0.799, 0.764),
                (-2.85, -0.80, 0.79), (-2.88, -0.80, 0.795)]   # stredova cara vyhlazene trubky z Pohon_L1, vzorkovano


def cut_with(obj, builder):
    bool_with(obj, builder, "DIFFERENCE")


def add_sweep(bm, route, r, seg=16):
    """Closed tube of radius r along a polyline, built from one swept curve (one clean cutter)."""
    cu = bpy.data.curves.new("_sweep", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = seg // 4
    cu.use_fill_caps = True
    spl = cu.splines.new("POLY")
    spl.points.add(len(route) - 1)
    for pt, co in zip(spl.points, route):
        pt.co = (*co, 1)
    ob = bpy.data.objects.new("_sweep", cu)
    bpy.context.scene.collection.objects.link(ob)
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm.from_mesh(me)
    ob.to_mesh_clear()
    bpy.data.objects.remove(ob)
    bpy.data.curves.remove(cu)


for target in ("Podlaha_zadni_a_kufr", "Podbeh_zadni_vnitrni_P", "Bocnice_zadni_P"):
    cut_with(bpy.data.objects[target], lambda bm: add_sweep(bm, FILLER_ROUTE, 0.05))
cut_with(bpy.data.objects["Bocnice_zadni_P"],
         lambda bm: add_box(bm, (-2.86, -0.815, 0.79), (0.12, 0.10, 0.12)))
bpy.data.objects["Podbeh_zadni_vnitrni_P"]["note"] += "; otvor pro plnici hrdlo"
bpy.data.objects["Bocnice_zadni_P"]["note"] += "; otvor dvirek nadrze kolem X=-2.86, Z=0.79"
FILLER_Y = W(-2.86, 0.79)
part("Dvirka_nadrze", "Karoserie",
     lambda bm: add_box(bm, (-2.86, -(FILLER_Y + 0.002), 0.79), (0.11, 0.004, 0.11)),
     "dvirka palivove nadrze vpravo vzadu nad vickem (Pohon_L1 Vicko_nadrze), lici s bocnici; "
     "poloha podle Pohon, vykres ukazuje jen levy bok",
     "Zaseklý zámek nebo utržené lanko otevírání dvířek; rez pod dvířky a v misce hrdla.")

# --- Doors: outer panel below the beltline + window frame (framed doors) -----
DOOR_EDGES = {   # front edge, rear edge (x, z) bottom -> top, from the drawing
    "predni": ([(-0.461, 0.326), (-0.47, 1.0)], [(-1.487, 0.326), (-1.49, 1.0)]),
    "zadni": ([(-1.578, 0.326), (-1.585, 1.0)],
              [(-2.088, 0.326), (-2.19, 0.45), (-2.26, 0.62), (-2.295, 0.80), (-2.31, 1.0)]),
}
DOOR_FAULTS = {
    "predni": "Těsnění dveří propouští vodu do kabiny (mokrý koberec), povolené panty – dveře padají, "
              "zámek/táhla kliky, vázne stahování okna (mechanismus s lankem), rez na spodní hraně dveří.",
    "zadni": "Těsnění dveří propouští vodu, rez na spodní hraně, vázne zámek a dětská pojistka, "
             "stahování okna.",
}
DOOR_WINDOW = {"predni": WIN_FRONT, "zadni": WIN_REAR}
for which in ("predni", "zadni"):
    for s, sd in SIDES:
        d = outline_patch(f"Dvere_{which}_{sd}", "Karoserie", DOOR_FRAME[which], [DOOR_WINDOW[which]],
                          s, WG, 0.002,
                          f"{which} dvere: vnejsi panel pod okenni linii (Z 0.326..1.0) + ramecek okna "
                          "na plose bocnice; spary podle vykresu", DOOR_FAULTS[which])
        # trim the frame at the beltline, then add the outer panel below it
        bool_with(d, lambda bm: add_box(bm, (-1.4, 0, 0.95), (2.0, 3.0, 0.10)))
        add_to(d, lambda bm, s=s, which=which: (
            side_shell(bm, *DOOR_EDGES[which], s, out=0.001),
            top_flange(bm, DOOR_EDGES[which][0][-1][0], DOOR_EDGES[which][1][-1][0], lambda x: 1.0, s)))
        if which == "zadni":
            cut_arch(d, REAR_AXLE, ARCH_R_REAR + 0.01)

# --- Bonnet, cowl grille, radiator grille, tailgate -------------------------
BONNET_FRONT, BONNET_REAR = 0.643, -0.20


def bonnet(bm):
    L = BONNET_FRONT - BONNET_REAR

    def f(u, v):
        hw = 0.64 + 0.06 * u
        y = (2 * v - 1) * hw
        x_front = BONNET_FRONT - 0.10 * (y / 0.70) ** 2
        x = x_front * (1 - u) + BONNET_REAR * u
        t = (BONNET_FRONT - x) / L
        z = 0.827 + 0.181 * t + 0.02 * math.sin(math.pi * t) - 0.045 * (y / 0.70) ** 2
        return Vector((x, y, z))
    sheet(bm, f, 24, 14, (0, 0, -0.012))


part("Kapota", "Karoserie", bonnet,
     "kapota prohnuta podelne i pricne, predni hrana X 0.643 / Z 0.827, zadni hrana X -0.20 / Z 1.008 "
     "(vykres); predni hrana v pudorysu sleduje svetlomety",
     "Utržené lanko zámku kapoty (nejde otevřít), rez na přední hraně od kamínků.", SRC2, 2)
part("Mrizka_chladice", "Karoserie",
     lambda bm: add_box(bm, (0.675, 0, 0.71), (0.03, 0.54, 0.11)),
     "uzka maska mezi svetlomety (nad chladicem, pod predni hranou kapoty)")

REAR_GLASS_TOP, REAR_GLASS_BOT = (-2.43, 1.40), (-3.06, 1.15)


def tailgate(bm):
    # lower panel between the tail lamps, leaning forward towards the top
    plan_low = [(xr(y), y) for y in [k / 10 * 0.50 for k in range(-10, 11)]]
    lean = 0.10
    outer, inner = [], []
    P = resample(plan_low, 21)
    for p in P:
        o_row, i_row = [], []
        for j in range(9):
            z = 0.71 + (1.10 - 0.71) * j / 8
            dx = lean * (z - 0.71) / (1.10 - 0.71)
            o_row.append(Vector((p.x + dx, p.y, z)))
            i_row.append(Vector((p.x + dx + SHELL_T, p.y, z)))
        outer.append(o_row)
        inner.append(i_row)
    add_grid(bm, outer, inner)
    # spoiler at the bottom of the rear glass (2112 "wing"): side profile from the drawing, closed
    # down onto the glass and onto the top of the lower panel, as wide as the glass frame and
    # rounded in plan like the rear face
    prof = [(-2.87, 1.225), (-3.05, 1.25), (-3.21, 1.27), (-3.19, 1.10), (-3.12, 1.09), (-2.93, 1.17)]
    hw = 0.60
    ys = [hw * k / 12 for k in range(-12, 13)]
    rings = [[Vector((x + (xr(y) - xr(0)), y, z)) for x, z in prof] for y in ys]
    vs = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(prof)
    for i in range(len(ys) - 1):
        for j in range(n):
            k = (j + 1) % n
            bm.faces.new((vs[i][j], vs[i][k], vs[i + 1][k], vs[i + 1][j]))
    bm.faces.new(vs[0])
    bm.faces.new(list(reversed(vs[-1])))

    # frame of the rear glass, in the plane of the glass: top strip and the two side strips out
    # to the D pillars
    def glass_pt(u, y, lift=0.004):
        x0 = REAR_GLASS_TOP[0] + (REAR_GLASS_BOT[0] - REAR_GLASS_TOP[0]) * u
        z0 = REAR_GLASS_TOP[1] + (REAR_GLASS_BOT[1] - REAR_GLASS_TOP[1]) * u
        return Vector((x0 + 0.002, y, z0 + lift))

    def top_strip(u, v):
        p = glass_pt(-0.02 + 0.03 * u, (2 * v - 1) * 0.55, 0.0)
        p.z -= 0.015 * ((2 * v - 1) * 0.55 / 0.51) ** 2
        return p
    sheet(bm, top_strip, 1, 16, (0, 0, -0.02))
    for s in (1, -1):
        def side_strip(u, v, s=s):
            hwg = 0.51 + 0.07 * u
            x0 = REAR_GLASS_TOP[0] + (REAR_GLASS_BOT[0] - REAR_GLASS_TOP[0]) * u
            z0 = REAR_GLASS_TOP[1] + (REAR_GLASS_BOT[1] - REAR_GLASS_TOP[1]) * u
            y = s * (hwg - 0.01 + (WG(x0, z0) + 0.002 - hwg + 0.01) * v)
            return glass_pt(u, y) - Vector((0, 0, 0.015))
        sheet(bm, side_strip, 12, 1, (0, 0, -0.02))


part("Dvere_pate", "Karoserie", tailgate,
     "pate dvere (vyklopne): spodni panel mezi zadnimi svetly (Z 0.71..1.10), spoiler na spodni hrane "
     "zadniho skla a ramecek skla, vse podle vykresu (bok + zadni pohled)",
     "Přetržené vodiče ve svazku u pantů pátých dveří (nesvítí osvětlení SPZ, netopí zadní sklo, "
     "nejde zadní stěrač), slabé plynové vzpěry (dveře nedrží nahoře), zámek, rez pod těsněním skla.",
     SRC2, 2)
part("Zadni_celo", "Karoserie",
     lambda bm: plan_band(bm, [(xr(y) + 0.02, y) for y in [k / 10 * 0.79 for k in range(10, -11, -1)]],
                          0.33, 0.71, SHELL_T),
     "zadni panel pod patymi dvermi a pod svetly (za naraznikem), v pudorysu zaobleny jako zadni cast; "
     "vyska mezi naraznikem a svetly podle vykresu, jinak odhad")

# --- Bumpers and mirrors -----------------------------------------------------
HALF_W = 0.838      # 1676 / 2 (drawing)


def bumper_x(y):
    """Plan line of the front bumper face: nose X 0.83 (drawing), full width 1676 at X 0.40
    where the bumper side runs on flush with the wing (quarter ellipse in plan)."""
    k = min(1.0, abs(y) / HALF_W)
    return 0.40 + 0.43 * math.sqrt(max(0.0, 1 - k * k))


def front_bumper(bm):
    ys = [HALF_W * math.sin(math.pi / 2 * k / 30) for k in range(-30, 31)]
    plan = ([(0.12, -HALF_W - 0.003), (0.30, -HALF_W - 0.003)]
            + [(bumper_x(y), y + math.copysign(0.003, y) * (abs(y) / HALF_W) ** 8) for y in ys]
            + [(0.30, HALF_W + 0.003), (0.12, HALF_W + 0.003)])
    plan_band(bm, plan, 0.31, 0.62, 0.035, lambda z: -0.04 * ((z - 0.48) / 0.14) ** 2, nu=90)

    # top of the bumper back to the headlamp / grille line, so the nose reads as one body
    def f(u, v):
        y = (2 * u - 1) * HALF_W * 0.995
        xb = bumper_x(y) - 0.04 * (1 - (abs(y) / HALF_W) ** 2)
        xin = max(xf(y), 0.68) if abs(y) < 0.30 else xf(y)    # stays in front of the radiator
        return Vector((xb * (1 - v) + xin * v, y, 0.62))
    sheet(bm, f, 40, 3, (0, 0, -0.01))


def rear_bumper(bm):
    plan = ([(-2.98, HALF_W)]
            + [(-3.34 + 0.26 * (abs(y) / HALF_W) ** 2.5, y) for y in [k / 20 * HALF_W for k in range(20, -21, -1)]]
            + [(-2.98, -HALF_W)])
    plan_band(bm, plan, 0.305, 0.60, 0.035, lambda z: -0.04 * ((z - 0.45) / 0.15) ** 2, nu=60)


fb = part("Naraznik_predni", "Karoserie", front_bumper,
          "plastovy naraznik zaobleny v pudorysu i v rezu, nos X 0.83, sirka 1676, spodni hrana Z 0.31 "
          "(vykres); boky lici s blatnikem az k podbehu, horni plocha az ke svetlometum a masce",
          "Prasklé úchyty, utržený spodní spoiler (nízký nájezd).", SRC2, 2)
cut_arch(fb, 0.0, ARCH_R_FRONT)
part("Naraznik_zadni", "Karoserie", rear_bumper,
     "plastovy naraznik zaobleny, zadni bod X -3.34, spodni hrana Z 0.305, boky k zadnimu podbehu (vykres); "
     "uprostred misto pro SPZ",
     "Prasklé úchyty; za nárazníkem se drží bláto a rezaví zadní čelo.", SRC2, 2)
for s, sd in SIDES:
    part(f"Zrcatko_{sd}", "Karoserie",
         lambda bm, s=s: (add_box(bm, (-0.7775, s * 0.87, 1.045), (0.115, 0.135, 0.11)),
                          add_box(bm, (-0.66, s * 0.78, 1.015), (0.10, 0.06, 0.05))),
         "vnejsi zrcatko v prednim rohu okna dveri; sirka pres zrcatka 1875 (vykres)",
         "Uvolněný mechanismus nastavení (lanko/páčka zevnitř), prasklé sklíčko.", SRC2, 2)

# =============================================================================
# SKLA
# =============================================================================
GT = 0.005
WS_BASE, WS_TOP = (-0.25, 1.00), (-0.965, 1.412)     # centreline of the windscreen
WS_N = Vector((math.sin(math.radians(29.6)), 0, math.cos(math.radians(29.6))))


def windscreen(bm):
    def f(u, v):
        x0, z0 = WS_BASE[0] + (WS_TOP[0] - WS_BASE[0]) * u, WS_BASE[1] + (WS_TOP[1] - WS_BASE[1]) * u
        hw = 0.705 + (0.545 - 0.705) * u
        y = (2 * v - 1) * hw
        bow = 0.10 + (0.05 - 0.10) * u          # corners swept back in plan
        # top edge follows the roof crown so that the corners stay under the roof edge
        return Vector((x0 - bow * (y / hw) ** 2, y, z0 - ROOF_CROWN * u * (y / hw) ** 2))
    sheet(bm, f, 12, 24, -WS_N * GT)


def rear_glass(bm):
    def f(u, v):
        x0 = REAR_GLASS_TOP[0] + (REAR_GLASS_BOT[0] - REAR_GLASS_TOP[0]) * u
        z0 = REAR_GLASS_TOP[1] + (REAR_GLASS_BOT[1] - REAR_GLASS_TOP[1]) * u
        hw = 0.51 + (0.58 - 0.51) * u
        y = (2 * v - 1) * hw
        return Vector((x0, y, z0 - 0.015 * (y / hw) ** 2))
    sheet(bm, f, 12, 24, (0.002, 0, -GT))


def side_glass(name, left, right, s, note, poruchy=None):
    return part(name, "Skla", lambda bm: side_shell(bm, left, right, s, WG, GT, 12, 8),
                note, poruchy, SRC2, 2)


part("Sklo_celni", "Skla", windscreen,
     "celni sklo vlepene, prohnute v pudorysu, sklon 29.6 st. od vodorovne; dole zajizdi pod mrizku "
     "torpeda (vykres + katalogovy rozmer 1428 x 862)",
     "Prasklina od kamínku se šíří; netěsné lepení = voda na koberci u nohou a rez v rámu skla.", SRC2, 2)
part("Sklo_zadni", "Skla", rear_glass,
     "zadni sklo v patych dverich, sklon cca 22 st., dole pod spoilerem (vykres), s vyhrivanim",
     "Nefunguje vyhřívání (přerušené vlákno nebo vodič v pantu pátých dveří).", SRC2, 2)
for s, sd in SIDES:
    side_glass(f"Sklo_dveri_predni_{sd}", WIN_FRONT[:2], [WIN_FRONT[3], WIN_FRONT[2]], s,
               "stahovaci sklo prednich dveri na plose bocnice (tumblehome)",
               "Sklo drhne nebo padá – vytahané lanko / vodítka stahovačky.")
    side_glass(f"Sklo_dveri_zadni_{sd}", WIN_REAR[:2], [WIN_REAR[3], WIN_REAR[2]], s,
               "stahovaci sklo zadnich dveri na plose bocnice",
               "Sklo drhne nebo padá – vytahané lanko / vodítka stahovačky.")
    side_glass(f"Sklo_bocni_zadni_{sd}", WIN_QUARTER[:2], [WIN_QUARTER[2], (-2.275, 1.338)], s,
               "pevne bocni okenko za zadnimi dvermi, trojuhelnik podle vykresu")

# =============================================================================
# OSVETLENI
# =============================================================================
HL_Z = (0.631, 0.784)       # headlamp lens bottom/top (drawing)
for s, sd in SIDES:
    def headlamp(bm, s=s):
        y0, y1 = 0.288, 0.599
        # lens + reflector (front 6 cm) over the full lens height
        add_plate(bm, [(xf(y0), s * y0, HL_Z[0]), (xf(y1), s * y1, HL_Z[0]),
                       (xf(y1) - 0.06, s * y1, HL_Z[0]), (xf(y0) - 0.06, s * y0, HL_Z[0])],
                  HL_Z[1] - HL_Z[0], (0, 0, 1))
        # rear housing with the bulb cap, upper part only
        add_plate(bm, [(xf(y0) - 0.06, s * (y0 + 0.03), 0.69), (xf(y1) - 0.06, s * (y1 - 0.03), 0.69),
                       (xf(y1) - 0.13, s * (y1 - 0.03), 0.69), (xf(y0) - 0.13, s * (y0 + 0.03), 0.69)],
                  HL_Z[1] - 0.69, (0, 0, 1))
    part(f"Svetlomet_{sd}", "Osvetleni", headlamp,
         "blok svetlometu (potkavaci + dalkove, H4): sklo Y 0.288..0.599, Z 0.631..0.784, sikmo v pudorysu "
         "podle vykresu; zadni kryt s objimkou zarovky",
         "Zamlžené/zažloutlé sklo, spálená žárovka H4, zkorodovaný konektor; "
         "svítí nízko – viz korektor sklonu.", SRC2, 2)
    kx = xf(0.45) - 0.13
    part(f"Korektor_sklonu_{sd}", "Osvetleni",
         lambda bm, s=s, kx=kx: (add_rod(bm, (kx, s * 0.45, 0.745), (kx - 0.035, s * 0.45, 0.745), 0.025),
                                 add_rod(bm, (kx + 0.01, s * 0.56, 0.775), (kx - 0.02, s * 0.56, 0.775), 0.008)),
         "korektor sklonu na zadni strane svetlometu (motorek ovladany kolieckem na palubce) "
         "+ serizovaci sroub; poloha odhad",
         "Světla míří moc nízko: zkontrolovat (1) kolečko korektoru na palubce v poloze 0; "
         "(2) zadřený nebo vadný motorek korektoru – reflektor zůstane dole; (3) seřizovací šrouby. "
         "Zvednutý zadek naklání auto přídí dolů, takže světla míří níž – po úpravě podvozku seřídit na stanici.")
    part(f"Smerovka_predni_{sd}", "Osvetleni",
         lambda bm, s=s: add_plate(bm, [(xf(0.599), s * 0.599, 0.645), (xf(0.745), s * 0.745, 0.645),
                                        (xf(0.745) - 0.01, s * 0.745, 0.645), (xf(0.599) - 0.05, s * 0.599, 0.645)],
                                   0.125, (0, 0, 1)),
         "predni smerovka ve vnejsim konci bloku svetlometu, Y 0.599..0.745 (vykres)",
         "Spálená žárovka nebo zkorodovaná objímka – rychlé blikání ukazatele.", SRC2, 2)
    part(f"Opakovac_smerovky_{sd}", "Osvetleni",
         lambda bm, s=s: add_box(bm, (-0.356, s * (W(-0.356, 0.746) + 0.003), 0.746), (0.06, 0.008, 0.025)),
         "bocni opakovac na blatniku za prednim kolem pred dvermi (vykres)", source=SRC2, level=2)

    def tail_lamp(bm, s=s):
        plan = [(xr(y), s * y) for y in (0.507, 0.58, 0.65, 0.72, 0.78, 0.80)] + [(-3.06, s * 0.815)]
        if s > 0:    # traverse so that the plan normal points outwards (rearwards / sideways)
            plan = list(reversed(plan))
        plan_band(bm, plan, 0.709, 0.871, 0.07, nu=14, nv=4)
    part(f"Svetlo_zadni_{sd}", "Osvetleni", tail_lamp,
         "zadni sdruzena svitilna (obrys, brzdove, smerovka, couvaci/mlhovka) na rohu karoserie, "
         "zatocena na bok; Y 0.507..0.83, Z 0.709..0.871 (vykres)",
         "Zatéká do svítilny i do kufru (těsnění), propálené kontakty desky s objímkami.", SRC2, 2)
part("Osvetleni_SPZ", "Osvetleni",
     lambda bm: add_box(bm, (-3.322, 0, 0.590), (0.02, 0.14, 0.018)),
     "osvetleni registracni znacky v horni hrane zadniho narazniku nad SPZ (SPZ je v narazniku podle "
     "zadniho pohledu vykresu; poloha svitilny odhad)",
     "Nesvítí: přerušený vodič ve svazku u pantů pátých dveří nebo zkorodovaná objímka.")
part("Ovladac_korektoru", "Osvetleni",
     lambda bm: add_rod(bm, (-1.00, 0.62, 0.86), (-1.02, 0.62, 0.86), 0.015),
     "kolecko korektoru sklonu na palubni desce vlevo dole od volantu (odhad umisteni)",
     "Poloha 0 = nezatížené auto; vyšší čísla světla sklápějí dolů.")

# =============================================================================
# INTERIER
# =============================================================================
# Front seats moved 0.20 m forward against L1: the drawing shows the front headrests just
# behind the B pillar (rear edge X -1.685, top Z 1.195) and the rear headrests at X -2.43..-2.51.
SEAT_DX = 0.20
SEAT_FAULTS = ("Prasklý rám nebo vytahané pružiny sedáku, zaseklé kolejnice podélného posuvu, "
               "ulomená páčka sklonu opěradla.")
for nm, y in (("ridic", 0.37), ("spolujezdec", -0.37)):
    c.tag(bevelled(c.box(f"Sedadlo_{nm}_sedak", (-1.45 + SEAT_DX, y, 0.47), (0.50, 0.48, 0.12),
                         cols["Interier"], mats["Interier"]), 0.03),
          "Interier", 1, SRC, "sedak na kolejnicich; poloha podle opierky z vykresu, rozmer odhad")
    bpy.data.objects[f"Sedadlo_{nm}_sedak"]["poruchy"] = SEAT_FAULTS
    tilted_box(f"Sedadlo_{nm}_operadlo", "Interier", (-1.76 + SEAT_DX, y, 0.80), (0.10, 0.48, 0.60), -18,
               "operadlo sklonene cca 18 st.", bevel=0.03)
    tilted_box(f"Sedadlo_{nm}_oprerka", "Interier", (-1.84 + SEAT_DX, y, 1.115), (0.08, 0.26, 0.17), -12,
               "opierka hlavy; poloha podle vykresu (bok a predek)", bevel=0.02, source=SRC2, level=2)
    part(f"Sedadlo_{nm}_kolejnice", "Interier",
         lambda bm, y=y: [add_box(bm, (-1.46 + SEAT_DX, y + d, 0.335), (0.50, 0.03, 0.12)) for d in (-0.18, 0.18)],
         "kolejnice podelneho posuvu se stojany", SEAT_FAULTS)
c.tag(bevelled(c.box("Zadni_lavice_sedak", (-2.06, 0, 0.55), (0.46, 1.12, 0.14),
                     cols["Interier"], mats["Interier"]), 0.03),
      "Interier", 1, SRC, "zadni sedak na zvysene podlaze nad nadrzi, pred vezemi zadnich pruzin; "
                          "poloha odvozena od zadnich opierek z vykresu, rozmer odhad")
tilted_box("Zadni_lavice_operadlo", "Interier", (-2.33, 0, 0.88), (0.10, 1.14, 0.56), -22,
           "sklopne opěradlo zadni lavice (pred vezemi pruzin)", "Zámek sklopného opěradla nedrží (chrastí).",
           bevel=0.03)
part("Zadni_lavice_oprerky", "Interier",
     lambda bm: [add_box(bm, (-2.465, y, 1.165), (0.08, 0.24, 0.17), -12) for y in (0.35, -0.35)],
     "dve opierky hlavy zadnich krajnich mist (vykres: X -2.43..-2.51, horni okraj Z 1.255)",
     source=SRC2, level=2)

part("Palubni_deska", "Interier",
     lambda bm: add_prism(bm, [(-0.40, 0.97), (-0.72, 1.00), (-1.00, 0.97), (-1.02, 0.86),
                               (-0.90, 0.76), (-0.62, 0.79), (-0.47, 0.85)], -0.72, 0.72),
     "palubni deska jako profil pres celou sirku, vpredu dosedne pod celni sklo; pod ni volne misto "
     "pro pedaly a sloupek",
     "Vrzání a chrastění úchytů; pod ní pojistková skříň a konektory (vlhkost od čelního skla).")
part("Pristrojovy_stit", "Interier",
     lambda bm: (add_box(bm, (-0.95, 0.37, 0.92), (0.05, 0.30, 0.12)),
                 add_plate(bm, ((-0.84, 0.53, 1.00), (-0.84, 0.21, 1.00),
                                (-1.00, 0.21, 0.995), (-1.00, 0.53, 0.995)), 0.012, (0, 0, 1))),
     "pristrojovy stit (otackomer, tachometr, palivo, teplota) se stitkem proti odleskum",
     "Tachometr nejde nebo skáče (snímač rychlosti na převodovce), studené spoje na desce stítu, "
     "kontrolka Check Engine svítí – číst chyby přes OBD.")

# Steering: wheel -> upper column -> universal joint -> intermediate shaft -> pinion on the rack.
WHEEL = Vector((-1.02, 0.37, 0.93))
# Upper universal joint of the Rizeni group's intermediate shaft (Podvozek_L1: Kardan_rizeni_horni);
# the shaft, pinion and rack below it belong to Rizeni.
JOINT = Vector((-0.52, 0.37, 0.64))
COL_DIR = (JOINT - WHEEL).normalized()
part("Volant", "Interier",
     lambda bm: (add_torus(bm, WHEEL, COL_DIR, 0.176, 0.014),
                 add_rod(bm, WHEEL - COL_DIR * 0.02, WHEEL + COL_DIR * 0.05, 0.05),
                 *[add_rod(bm, WHEEL, WHEEL + (COL_DIR.cross(Vector(v)).normalized() * 0.17), 0.01, 8)
                   for v in ((0, 0, 1), (0, 0, -1))]),
     "volant prumer 380 mm (Za rulem 2000/09: volant 2110 o prumeru 380 mm), kolmy ke sloupku; "
     "poloha stredu odhad", source="L2 Za rulem 2000/09 (prumer 380 mm), poloha odhad", level=2)
part("Sloupek_rizeni", "Interier",
     lambda bm: (add_rod(bm, WHEEL + COL_DIR * 0.05, JOINT, 0.028),
                 add_box(bm, WHEEL + COL_DIR * 0.14, (0.10, 0.12, 0.10))),
     "horni sloupek v trubce s krytem spinacu, sklon cca 35 st.; konci v hornim kardanu "
     "mezihridele (Rizeni, X=-0.52 Z=0.64)",
     "Vůle nebo klepání ve sloupku a kardanu (klepe na nerovnostech), vadný spínač pod volantem "
     "(blinkry, stěrače), opotřebený zámek řízení.")

# Pedal box (left-hand drive: driver at +Y). Left to right as seen by the driver: clutch, brake, accelerator.
part("Pedalovy_blok", "Interier",
     lambda bm: add_box(bm, (-0.58, 0.44, 0.74), (0.10, 0.34, 0.08)),
     "konzola pedalu na prepazce za posilovacem brzd (Podvozek_L1, Y=0.45)")
for nm, y, top, pad, fault in (
        ("Pedal_spojky", 0.58, (-0.60, 0.74), (-0.76, 0.38),
         "Opotřebená plastová pouzdra čepu (pedál vrže, má boční vůli), vytahané nebo přetržené lanko spojky."),
        ("Pedal_brzdy", 0.45, (-0.60, 0.74), (-0.76, 0.38),
         "Spínač brzdových světel u pedálu (nesvítí nebo svítí stále), vrzání čepu."),
        ("Pedal_plynu", 0.27, (-0.58, 0.68), (-0.78, 0.30),
         "Vytahané lanko plynu, zadrhávání; pedál se nevrací.")):
    part(nm, "Interier",
         lambda bm, y=y, top=top, pad=pad: (
             add_bar(bm, (top[0], y, top[1]), (pad[0], y, pad[1]), 0.02, 0.008, (0, 1, 0)),
             add_box(bm, (pad[0] - 0.01, y, pad[1] - 0.02), (0.02, 0.08 if "plynu" not in nm else 0.06, 0.07))),
         "zaveseny pedal z pedaloveho bloku", fault)

part("Paka_rucni_brzdy", "Interier",
     lambda bm: (add_box(bm, (-1.22, 0, 0.405), (0.10, 0.06, 0.03)),
                 add_rod(bm, (-1.20, 0, 0.41), (-1.50, 0, 0.52), 0.014),
                 add_rod(bm, (-1.40, 0, 0.485), (-1.52, 0, 0.528), 0.022)),
     "paka mezi prednimi sedadly na tunelu, cep vpredu (X=-1.20 jako Konzola_paky_rucni v Brzdy), "
     "rukojet vzadu nahore",
     "Vytahaná lanka – páka jde moc vysoko (víc než 4–5 cvaknutí), opotřebená západka, "
     "zarezlá lanka u zadních bubnů; špatně držící ruční brzda na kopci.")
part("Radici_paka", "Interier",
     lambda bm: (add_rod(bm, (-0.865, 0, 0.33), (-1.02, 0, 0.64), 0.008),
                 add_rod(bm, (-1.01, 0, 0.62), (-1.04, 0, 0.68), 0.022),
                 add_rod(bm, (-0.875, 0, 0.39), (-0.90, 0, 0.45), 0.06)),
     "radici paka s hlavici a manzetou na tunelu; pata na X=-0.87, kde konci tahlo razeni "
     "ze Spojka_Prevodovka",
     "Vůle a nepřesné řazení (opotřebené pouzdro kulisy/tahla), drhnoucí zpátečka, roztržená manžeta.")

# OBD: 16-pin socket under the dash to the right of the steering column, on a metal bracket.
part("OBD_drzak", "Interier",
     lambda bm: (add_box(bm, (-0.80, 0.17, 0.755), (0.06, 0.08, 0.004)),
                 add_box(bm, (-0.828, 0.17, 0.72), (0.004, 0.08, 0.07))),
     "plechovy uhelnik pod palubkou vpravo od sloupku (poloha a rozmer odhad)")
part("OBD_zasuvka", "Interier",
     lambda bm: add_box(bm, (-0.842, 0.17, 0.715), (0.022, 0.045, 0.02)),
     "diagnosticka zasuvka OBD, 16 pinu (J1962), u 2112 komunikace po K-Line pres imobilizer",
     "Tester se nepřipojí: spálená pojistka napájení zásuvky (pin 16), K-Line blokovaná "
     "imobilizérem (APS), uvolněné nebo zkorodované piny, chybějící kostra (piny 4/5).")

# =============================================================================
c.save(os.path.join(ROOT, "parts", "Karoserie_L2.blend"))
counts = {n: len(cols[n].objects) for n in GROUP}
print("Karoserie_L2 OK", counts)
if "--no-render" in sys.argv:
    sys.exit(0)
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2.png"))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_bok.png"), view=(0.0, -1.0, 0.02))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_predek.png"), view=(1.0, 0.0, 0.02))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_zadek.png"), view=(-1.0, 1.1, 0.5))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_spodek.png"), view=(0.35, -0.45, -1.0))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_shora.png"), view=(0.001, 0.0, 1.0))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_34zadek.png"), view=(-1.0, -1.1, 0.45))
for n in ("Karoserie", "Skla"):
    cols[n].hide_render = True
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_interier.png"), view=(0.6, -0.8, 1.0))
c.preview(os.path.join(ROOT, "renders", "Karoserie_L2_ridic.png"), view=(-1.0, -0.15, 0.35))


def closeup(path, centre, dist, view):
    """Render like c.preview, but aimed at one region instead of framing everything."""
    scene = bpy.context.scene
    cam = bpy.data.objects.new("CloseCam", bpy.data.cameras.new("CloseCam"))
    scene.collection.objects.link(cam)
    centre = Vector(centre)
    cam.location = centre + Vector(view).normalized() * dist
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


closeup(os.path.join(ROOT, "renders", "Karoserie_L2_pedaly.png"), (-0.72, 0.30, 0.60), 1.5, (-0.25, -1.0, 0.05))

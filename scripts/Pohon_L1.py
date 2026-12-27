"""Level 1: powertrain group - engine, cooling, fuel/intake, ignition/electrics,
clutch/gearbox and exhaust, each main sub-part a separate object.

Run:  blender -b --factory-startup --python scripts/Pohon_L1.py
Out:  parts/Pohon_L1.blend, renders/Pohon_L1.png, renders/Pohon_L1_motorovy_prostor.png

Layout (estimates, see stav/Pohon.md): transverse engine in front of the front
axle, exhaust side facing the radiator (+X), intake plenum facing the firewall,
timing belt on the right (-Y), clutch and gearbox on the left (+Y).
Crankshaft axis at X=0.20, Z=0.38; cylinders at Y = -0.254 .. +0.014.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

import common as c  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(__file__))
ODHAD = "L1 odhad z rozmeru motoru 2112 a usporadani rady 2110"
NEOVERENO = "L1 odhad umisteni, neovereno fotkou (mozna jinde)"

c.reset_scene()
GROUP = ["Motor", "Chlazeni", "Palivo_Sani", "Zapalovani_Elektrika", "Spojka_Prevodovka", "Vyfuk"]
cols = {n: c.collection(n) for n in GROUP}
mats = {n: c.material(n) for n in GROUP}
mat_hose = c.material("Hadice_pryz", (0.05, 0.05, 0.06, 1.0), roughness=0.8)
mat_rubber = c.material("Pryz_silentblok", (0.10, 0.10, 0.10, 1.0), roughness=0.9)
mat_weld = c.material("Svar", (1.0, 0.05, 0.05, 1.0))
mat_wire = c.material("Kabel_VN", (0.85, 0.85, 0.80, 1.0))
mat_sensor = c.material("Snimac", (0.10, 0.85, 0.95, 1.0))

# --- shared engine coordinates ------------------------------------------------
CX, CZ = 0.20, 0.38            # crankshaft axis (X, Z)
BLOCK_Y = (-0.32, 0.08)        # block length along Y (4 x 82 mm bore, ~89 mm pitch, estimate)
CYL_Y = [-0.2535, -0.1645, -0.0755, 0.0135]
DECK_Z = CZ + 0.195            # deck height of the 2112 block ~195 mm (estimate)
HEAD_TOP = DECK_Z + 0.125


def put(obj, system, source, note="", poruchy="", mat=None):
    c.tag(obj, system, 1, source, note)
    if poruchy:
        obj["poruchy"] = poruchy
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def box(name, system, lo, hi, source=ODHAD, note="", poruchy="", mat=None, bevel=0.0):
    centre = [(a + b) / 2 for a, b in zip(lo, hi)]
    size = [b - a for a, b in zip(lo, hi)]
    o = c.box(name, centre, size, cols[system], mats[system], bevel=bevel)
    return put(o, system, source, note, poruchy, mat)


def cyl(name, system, centre, r, depth, axis, source=ODHAD, note="", poruchy="", mat=None, seg=24):
    o = c.cylinder(name, centre, r, depth, cols[system], mats[system], axis=axis, segments=seg)
    return put(o, system, source, note, poruchy, mat)


def tube(name, system, pts, r, source=ODHAD, note="", poruchy="", mat=None, smooth=True):
    """Pipe, hose, cable or rod along control points (NURBS, passes near the points)."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 3
    cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if smooth and len(pts) > 2 else "POLY")
    sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (*co, 1.0)
    if sp.type == "NURBS":
        sp.order_u = 3
        sp.use_endpoint_u = True
        sp.resolution_u = 12
    o = bpy.data.objects.new(name, cu)
    cols[system].objects.link(o)
    o.data.materials.append(mat or mats[system])
    c.tag(o, system, 1, source, note)
    if poruchy:
        o["poruchy"] = poruchy
    return o


# =============================================================================
# MOTOR
# =============================================================================
S = "Motor"
box("Blok_valcu", S, (CX - 0.115, BLOCK_Y[0], CZ - 0.07), (CX + 0.115, BLOCK_Y[1], DECK_Z),
    note="litinovy blok 2112, 4 valce v rade, vrtani 82 mm; obrys kvadr",
    poruchy="Prasklý blok po zamrznutí (vzácné). Netěsnost těsnění pod hlavou = olej/voda; "
            "s chcípáním souvisí jen nepřímo.", bevel=0.01)
box("Hlava_valcu", S, (CX - 0.12, BLOCK_Y[0] + 0.005, DECK_Z), (CX + 0.12, BLOCK_Y[1] - 0.005, DECK_Z + 0.085),
    note="16V DOHC, hlinikova; vpredu vyfukove kanaly, vzadu sani",
    poruchy="Propálené těsnění pod hlavou (bílý dým, úbytek chladicí kapaliny, přehřívání). "
            "Prasklý řemen rozvodů ohne ventily (2112 1.5 16V je kolizní motor) - motor okamžitě zhasne a nenaskočí.",
    bevel=0.01)
box("Kryt_vacek", S, (CX - 0.11, BLOCK_Y[0] + 0.01, DECK_Z + 0.085), (CX + 0.11, BLOCK_Y[1] - 0.01, HEAD_TOP),
    note="viko hlavy nad dvema vackovymi hrideli; svicky uprostred mezi vackami",
    poruchy="Prosakující těsnění víka: olej stéká do studní svíček, svíčky a koncovky kabelů v oleji "
            "= přeskakování jiskry, škubání a chcípání, horší ve vlhku.", bevel=0.015)
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Studna_svicky_{i}", S, (CX, y, HEAD_TOP + 0.004), 0.016, 0.012, "Z",
        note=f"otvor pro svicku valce {i} (valec 1 u rozvodu, vpravo)",
        poruchy="Voda nebo olej ve studni svíčky: vynechávání válce, rozsvícená kontrolka (chyba vynechávání), "
                "typické po jízdě v dešti nebo myčce.", mat=mat_rubber)
box("Olejova_vana", S, (CX - 0.10, BLOCK_Y[0] + 0.02, 0.25), (CX + 0.11, BLOCK_Y[1] - 0.04, CZ - 0.07),
    note="lisovana plechova vana; nejnizsi bod motoru (pod ni ochrana karteru, neni v teto skupine)",
    poruchy="Promáčknutí nebo proražení o obrubník, únik oleje u výpustného šroubu. Málo oleje = kontrolka tlaku oleje, "
            "ne check-engine.", bevel=0.008)
box("Kryt_rozvodu", S, (CX - 0.10, BLOCK_Y[0] - 0.05, CZ - 0.02), (CX + 0.12, BLOCK_Y[0], HEAD_TOP - 0.01),
    note="plastovy kryt ozubeneho remene rozvodu na prave strane motoru (2 vackove kola nahore)",
    poruchy="Pod krytem: řemen rozvodů (výměna ~60 000 km nebo dle stáří), napínák, vodní čerpadlo. "
            "Přeskočený zub = špatné časování, zhasínání a chyba snímače vačky/kliky.", bevel=0.01)
cyl("Remenice_klikoveho_hridele", S, (CX, BLOCK_Y[0] - 0.065, CZ), 0.065, 0.03, "Y",
    note="remenice poly-V alternatoru + ozubene kolo 60-2 pro snimac kliky",
    poruchy="Rozvrstvená pryž tlumiče nebo poškozený zub kola 60-2 = chybný signál snímače kliky, motor chcípe "
            "nebo nenaskočí (možná).")
cyl("Setrvacnik", S, (CX, BLOCK_Y[1] + 0.02, CZ), 0.135, 0.025, "Y",
    note="setrvacnik mezi blokem a spojkou (zakryty skrini spojky)",
    poruchy="Opotřebený věnec startéru (startér drnčí). Na tomto voze se snímač kliky čte z řemenice, ne ze setrvačníku.")
cyl("Alternator", S, (CX + 0.21, -0.27, CZ + 0.02), 0.065, 0.14, "Y", source=NEOVERENO,
    note="alternator vpredu dole vpravo, pohon klinovym (poly-V) remenem od kliky",
    poruchy="Opotřebené uhlíky nebo regulátor: kontrolka dobíjení, slabá baterie. Nízké napětí může způsobit "
            "nestabilní volnoběh a chyby ECU; voda na regulátoru po dešti možná.")
box("Remen_alternatoru", S, (CX - 0.07, -0.345, CZ - 0.07), (CX + 0.27, -0.335, CZ + 0.09),
    note="poly-V remen kliky -> alternator; obrys jako tenka deska",
    poruchy="Pískání za mokra (prokluzuje), prasklý řemen = nedobíjí.", mat=mat_hose)
cyl("Olejovy_filtr", S, (CX - 0.15, -0.06, CZ + 0.05), 0.040, 0.085, "X", source=NEOVERENO,
    note="na zadni strane bloku (smer k prepazce); mozna vpredu, overit",
    poruchy="Netěsnost těsnicího kroužku po výměně; ucpaný filtr obtéká přetlakový ventil.")
tube("Merka_oleje", S, [(CX + 0.12, -0.10, CZ + 0.02), (CX + 0.13, -0.10, CZ + 0.25), (CX + 0.135, -0.08, HEAD_TOP + 0.02)],
     0.006, note="vodici trubka merky na prední strane bloku (odhad)",
     poruchy="Spotřeba oleje kontrolovat při každém tankování.")
cyl("Merka_oleje_rukojet", S, (CX + 0.135, -0.08, HEAD_TOP + 0.03), 0.015, 0.02, "Z",
    note="zluta rukojet merky", mat=mats["Zapalovani_Elektrika"])
for nm, lo, hi, nt in (
        ("Ulozeni_motoru_prave", (CX - 0.04, -0.47, DECK_Z - 0.02), (CX + 0.04, -0.38, DECK_Z + 0.04),
         "prave horni ulozeni na karoserii (u rozvodu)"),
        ("Ulozeni_motoru_leve", (CX - 0.04, 0.46, CZ + 0.02), (CX + 0.04, 0.55, CZ + 0.10),
         "leve ulozeni na prevodovce"),
        ("Ulozeni_motoru_zadni", (CX - 0.26, 0.06, 0.27), (CX - 0.17, 0.14, 0.34),
         "zadni ulozeni (prevodovka -> karoserie / pricka)")):
    box(nm, S, lo, hi, note=nt + "; tri body, umisteni odhad",
        poruchy="Utržený nebo vytlučený silentblok: rány při rozjezdu a řazení, vibrace na volnoběh. "
                "Pohyb motoru může namáhat kabeláž a konektory (možná souvislost s výpadky).", mat=mat_rubber)

# =============================================================================
# CHLAZENI
# =============================================================================
S = "Chlazeni"
box("Chladic", S, (0.645, -0.27, 0.30), (0.675, 0.27, 0.64),
    note="hlinikovy chladic s plastovymi komorami; jadro cca 540 x 340 mm odhad",
    poruchy="Prasklá plastová komora, ucpané lamely; přehřátí. Bez A/C jen jeden chladič.")
cyl("Ventilator", S, (0.615, 0.0, 0.47), 0.15, 0.04, "X",
    note="elektricky ventilator za chladicem, spina ECU podle teploty",
    poruchy="Nespíná (relé, pojistka, motor) = přehřívání v koloně. Spíná ho ECU podle snímače teploty.")
box("Ventilator_kryt", S, (0.59, -0.18, 0.31), (0.635, 0.18, 0.63), note="difuzor ventilatoru", mat=mats["Chlazeni"])
box("Expanzni_nadrzka", S, (-0.32, -0.58, 0.60), (-0.18, -0.44, 0.78), source=NEOVERENO,
    note="vpravo vzadu u prepazky / u prave vzpery (odhad strany)",
    poruchy="Prasklá nádržka nebo vadné víčko (ventil přetlaku) = úbytek kapaliny, vzduch v systému, přehřívání.")
box("Teplotni_skrin_termostatu", S, (CX - 0.07, BLOCK_Y[1], DECK_Z - 0.05), (CX + 0.0, BLOCK_Y[1] + 0.06, DECK_Z + 0.03),
    note="termostat na leve strane motoru (strana prevodovky)",
    poruchy="Zaseknutý otevřený: motor se nezahřeje, ECU dávkuje bohatou směs pro studený motor. "
            "Zaseknutý zavřený: přehřátí.")
cyl("Vodni_cerpadlo", S, (CX - 0.06, BLOCK_Y[0] - 0.02, CZ + 0.10), 0.045, 0.03, "Y",
    note="vodni cerpadlo pod krytem rozvodu, pohani ho remen rozvodu",
    poruchy="Netěsnost nebo vůle ložiska; zadřené čerpadlo strhne řemen rozvodů = ohnuté ventily.")
tube("Hadice_horni", S, [(CX - 0.02, BLOCK_Y[1] + 0.06, DECK_Z), (0.40, 0.20, 0.66), (0.60, 0.25, 0.64), (0.645, 0.22, 0.60)],
     0.017, note="vystup z hlavy/termostatove skrine -> horni komora chladice", mat=mat_hose,
     poruchy="Popraskaná hadice nebo povolená spona: únik kapaliny, pára z pod kapoty.")
tube("Hadice_dolni", S, [(0.645, 0.22, 0.33), (0.55, 0.20, 0.30), (0.33, 0.14, 0.33), (CX - 0.04, BLOCK_Y[1] + 0.05, DECK_Z - 0.06)],
     0.017, note="dolni komora chladice -> termostat", mat=mat_hose,
     poruchy="Popraskaná hadice, únik kapaliny.")
tube("Trubka_k_cerpadlu", S, [(CX - 0.06, BLOCK_Y[1] + 0.03, DECK_Z - 0.06), (CX - 0.15, -0.10, CZ + 0.08),
                              (CX - 0.12, BLOCK_Y[0] - 0.01, CZ + 0.10)],
     0.010, note="spojovaci trubka termostat -> cerpadlo za blokem (odhad trasy)")
tube("Hadice_expanzni", S, [(-0.25, -0.51, 0.60), (-0.05, -0.40, 0.65), (CX - 0.05, BLOCK_Y[1] + 0.04, DECK_Z + 0.02)],
     0.007, note="hadice z expanzni nadrzky k termostatu (odhad trasy)", mat=mat_hose)

# =============================================================================
# PALIVO A SANI
# =============================================================================
S = "Palivo_Sani"
box("Vzduchovy_filtr_skrin", S, (0.38, 0.36, 0.53), (0.575, 0.62, 0.67), source=NEOVERENO,
    note="skrin vzduchoveho filtru vlevo vpredu nad prevodovkou (odhad)",
    poruchy="Zanesená vložka = menší výkon. Nasátá voda v louži nebo zatékání: možné zhasnutí (možná).", bevel=0.01)
tube("Sani_vstup", S, [(0.50, 0.55, 0.53), (0.52, 0.56, 0.46), (0.60, 0.57, 0.44), (0.665, 0.57, 0.44)], 0.03,
     note="nasavaci hrdlo ze spodku skrine filtru dopredu pod levy svetlomet (Svetlomet_L Z 0.56..0.68 "
          "v Karoserie_L1); trasa odhad")
tube("Sani_potrubi", S, [(0.35, 0.45, 0.60), (0.22, 0.36, 0.71), (0.08, 0.24, 0.72), (0.02, 0.17, 0.71)],
     0.032, note="vlnovec od snimace prutoku vzduchu ke skrtici klapce", mat=mat_hose,
     poruchy="Prasklý vlnovec za snímačem průtoku vzduchu = falešný vzduch, chudá směs, kolísavé otáčky "
             "a chcípání při ubrání plynu, kontrolka (chudá směs).")
box("Skrtici_klapka", S, (-0.03, 0.10, 0.65), (0.04, 0.16, 0.75),
    note="teleso skrtici klapky na leve strane receiveru (odhad strany); lanko plynu",
    poruchy="Zanesená klapka a kanál volnoběhu (karbon): kolísá a padá volnoběh, chcípá při dojezdu na křižovatku. "
            "Čištění pomáhá.")
box("Sani_receiver", S, (-0.20, -0.30, 0.64), (-0.03, 0.10, 0.76),
    note="16V: velky vodorovny receiver (plenum) za hlavou, smer k prepazce",
    poruchy="Netěsné těsnění nebo hadička podtlaku k brzdovému posilovači = falešný vzduch.", bevel=0.02)
for i, y in enumerate(CYL_Y, 1):
    tube(f"Sani_rameno_{i}", S, [(-0.10, y, 0.64), (-0.08, y, 0.56), (0.02, y, 0.57), (CX - 0.12, y, DECK_Z + 0.04)],
         0.020, note=f"sací rameno valce {i}; pod receiverem do hlavy (tvar odhad)")
tube("Palivova_lista", S, [(CX - 0.16, -0.30, DECK_Z + 0.07), (CX - 0.16, 0.05, DECK_Z + 0.07)], 0.009,
     note="palivova rampa nad sacimi kanaly; regulator tlaku v nadrzi nebo na rampe (zalezi na roku)", smooth=False,
     poruchy="Netěsnost spojů = zápach benzínu. Nízký tlak (čerpadlo, filtr, regulátor) = chcípání při zátěži.")
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Vstrikovac_{i}", S, (CX - 0.145, y, DECK_Z + 0.045), 0.010, 0.05, "Z",
        note=f"vstrikovac valce {i}",
        poruchy="Ucpaný nebo kapající vstřikovač; zkorodovaný konektor = vynechávání válce a kontrolka.")
# Saddle tank over the exhaust/handbrake channel (Karoserie_L1: channel Y +-0.155 up to Z 0.38,
# raised rear floor underside Z 0.44, floor step X -1.74; Podvozek_L1: arm pivots X -2.00).
TANK_X = (-1.97, -1.76)
TANK_Z = (0.21, 0.43)
CH_Y, CH_Z = 0.165, 0.39       # channel half-width and roof + 1 cm clearance
_bm = bmesh.new()
for lo, hi in (((TANK_X[0], CH_Y, TANK_Z[0]), (TANK_X[1], 0.50, TANK_Z[1])),
               ((TANK_X[0], -0.50, TANK_Z[0]), (TANK_X[1], -CH_Y, TANK_Z[1])),
               ((TANK_X[0], -CH_Y - 0.001, CH_Z), (TANK_X[1], CH_Y + 0.001, TANK_Z[1]))):
    geom = bmesh.ops.create_cube(_bm, size=1.0)["verts"]
    for v in geom:
        v.co = Vector([(l + h) / 2 + v.co[i] * (h - l) for i, (l, h) in enumerate(zip(lo, hi))])
tank = c.mesh_from_bmesh("Palivova_nadrz", _bm, cols[S], mats[S])
put(tank, S, ODHAD,
    note="sedlova nadrz pod zvysenou zadni podlahou pred zadni prickou, sedlo nad kanalem pro vyfuk a lanka "
         "rucni brzdy; v tomto prostoru vychazi ~33 l, skutecna nadrz ma asi 43 l (udaj rady 2110, nejiste). "
         "Tvar i usporadani podlahy overit podle vykresu na L2.",
    poruchy="Rez a nečistoty na dně: ucpané sítko čerpadla.")
cyl("Palivove_cerpadlo", S, (-1.86, -0.33, 0.32), 0.035, 0.22, "Z",
    note="elektricke cerpadlo v prave polovine sedlove nadrze, pristup poklopem pod zadnim sedakem; "
         "spina ho rele z ECU",
    poruchy="Slábnoucí čerpadlo nebo zanesené sítko: motor chcípá při zátěži nebo za tepla, pak zase naskočí. "
            "Zkorodovaný konektor pod sedadlem nebo vadné relé čerpadla = náhlé zhasnutí (možná souvislost "
            "s vlhkem). Při zapnutí klíčku má být slyšet ~2 s bzučení.")
cyl("Palivovy_filtr", S, (-1.55, -0.40, 0.17), 0.018, 0.12, "X",
    note="jemny palivovy filtr pod podlahou na palivovem vedeni (odhad mista)",
    poruchy="Ucpaný filtr = nízký tlak paliva, chcípání při plném plynu. Levná výměna, často zanedbaná.")
tube("Palivove_vedeni", S, [(-1.86, -0.33, 0.434), (-1.86, -0.45, 0.434), (-1.80, -0.53, 0.40),
                            (-1.80, -0.53, 0.20), (-1.74, -0.50, 0.175), (-1.62, -0.40, 0.175), (-0.80, -0.40, 0.175),
                            (-0.37, -0.40, 0.175), (-0.33, -0.40, 0.30), (-0.25, -0.40, 0.45), (-0.05, -0.36, 0.62),
                            (CX - 0.16, -0.32, DECK_Z + 0.07)],
     0.005, smooth=False, note="z priruby cerpadla, za schodem podlahy dolu, pod podlahou vpravo dopredu, pak hadice k rampe "
                 "(trasa odhad)",
     poruchy="Prorezlé ocelové trubky pod podlahou, zapařená hadice; únik paliva.")
tube("Plnici_hrdlo", S, [(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446),
                         (-2.065, -0.696, 0.482), (-2.125, -0.73, 0.525), (-2.191, -0.752, 0.57),
                         (-2.263, -0.77, 0.611), (-2.341, -0.783, 0.648), (-2.425, -0.775, 0.68),
                         (-2.517, -0.76, 0.709), (-2.619, -0.75, 0.738),
                         (-2.78, -0.75, 0.775), (-2.845, -0.755, 0.79), (-2.86, -0.775, 0.79)], 0.022, smooth=False,
     note="plnici hrdlo z prave poloviny nadrze nad pravym zadnim kolem; poslednich ~0.35 m 5 cm uvnitr "
          "vnejsiho plechu (Y -0.75), u dvirek kratce ven k vicku (trasa odhad)", mat=mat_hose)
cyl("Vicko_nadrze", S, (-2.86, -0.80, 0.79), 0.035, 0.02, "Y", note="vicko nadrze vpravo vzadu")

# =============================================================================
# ZAPALOVANI A ELEKTRIKA
# =============================================================================
S = "Zapalovani_Elektrika"
box("Baterie", S, (0.33, -0.575, 0.50), (0.57, -0.40, 0.69), source=NEOVERENO,
    note="12 V ~55 Ah (242x175x190 mm); vpravo vpredu - L0 ji mel vlevo, strana neoverena",
    poruchy="Zoxidované svorky nebo uvolněná kostra: náhlé výpadky, reset ECU, chcípání. "
            "Zkontrolovat i kostru motor-karoserie.")
box("Modul_zapalovani", S, (CX - 0.20, -0.02, CZ + 0.06), (CX - 0.13, 0.12, CZ + 0.14), source=NEOVERENO,
    note="2112 1.5 16V z roku 2002: zapalovaci modul se 4 kabely VN (pozdejsi 21124 ma civky na svickach); "
         "misto na zadni strane bloku odhad",
    poruchy="Prasklý modul nebo vlhkost na jeho vývodech: vynechávají dva válce (1+4 nebo 2+3), škubání, "
            "kontrolka, horší za deště. Typická závada.")
for i, y in enumerate(CYL_Y, 1):
    tube(f"Kabel_VN_{i}", S, [(CX - 0.165, 0.05 if i > 2 else 0.0, CZ + 0.14), (CX - 0.18, y, HEAD_TOP + 0.03),
                              (CX - 0.04, y, HEAD_TOP + 0.06), (CX, y, HEAD_TOP + 0.01)],
         0.0045, mat=mat_wire, note=f"kabel vysokeho napeti modul -> svicka {i}",
         poruchy="Prorazená izolace nebo vlhké koncovky: za deště jiskra přeskakuje na kostru, motor vynechává "
                 "a chcípá, svítí kontrolka. Častá příčina chcípání v dešti.")
cyl("Snimac_klikoveho_hridele", S, (CX + 0.075, BLOCK_Y[0] - 0.065, CZ - 0.04), 0.011, 0.05, "Z", mat=mat_sensor,
    note="indukcni snimac nad kolem 60-2 na remenici kliky, vpravo dole",
    poruchy="Bez jeho signálu motor okamžitě zhasne a nenaskočí. Zkorodovaný konektor, zalitý vodou "
            "nebo olejem, nebo vadné vinutí (často za tepla). Hlavní podezřelý pro chcípání v dešti.")
cyl("Snimac_vackoveho_hridele", S, (CX - 0.07, BLOCK_Y[0] + 0.01, DECK_Z + 0.07), 0.011, 0.04, "Y", mat=mat_sensor,
    note="snimac faze na prave strane hlavy u sacich vacek (odhad mista)",
    poruchy="Porucha = chyba fáze, ECU přejde na skupinové vstřikování; motor obvykle jede, svítí kontrolka.")
cyl("Lambda_sonda", S, (0.47, -0.10, 0.36), 0.011, 0.07, "X", mat=mat_sensor,
    note="horni (ridici) lambda sonda v prednim potrubi pred katalyzatorem",
    poruchy="Otrávená nebo stará sonda: vyšší spotřeba, kontrolka. Přerušený nebo vlhký kabel ohřevu = chyba ohřevu. "
            "Sama o sobě motor obvykle nezhasne.")
cyl("Lambda_sonda_za_katalyzatorem", S, (-0.72, 0.03, 0.31), 0.011, 0.06, "Z", mat=mat_sensor, source=NEOVERENO,
    note="druha (diagnosticka) sonda za katalyzatorem - jen u Euro 3 verze; mozna na tomto voze neni",
    poruchy="Chyba účinnosti katalyzátoru; motor jede normálně.")
cyl("Snimac_teploty_chladici_kapaliny", S, (CX - 0.035, BLOCK_Y[1] + 0.065, DECK_Z + 0.01), 0.009, 0.03, "Y",
    mat=mat_sensor, note="snimac teploty v termostatove skrini (odhad mista)",
    poruchy="Falešná hodnota (např. -40 °C): ECU obohatí směs, motor se topí a zhasíná, kontrolka. "
            "Zkorodovaný konektor.")
cyl("Snimac_polohy_skrtici_klapky", S, (0.005, 0.165, 0.70), 0.020, 0.012, "Y", mat=mat_sensor,
    note="potenciometr na hrideli klapky",
    poruchy="Opotřebená dráha potenciometru: škubání, zhasnutí při ubírání plynu, kontrolka.")
box("Regulator_volnobehu", S, (-0.03, 0.06, 0.75), (0.03, 0.10, 0.78), mat=mat_sensor,
    note="krokovy motor volnobehu na telesu klapky",
    poruchy="Zanesený nebo vadný regulátor: padá a kolísá volnoběh, motor chcípne při zastavení nebo sešlápnutí spojky. "
            "Silný kandidát na chcípání v jízdě při dojezdu.")
cyl("Snimac_prutoku_vzduchu", S, (0.37, 0.47, 0.60), 0.037, 0.09, "X", mat=mat_sensor,
    note="hmotnostni snimac prutoku vzduchu (MAF, DMRV) hned za filtrem",
    poruchy="Znečištěný nebo stárnoucí MAF: nepřesná směs, cukání, zhasínání při ubrání plynu, kontrolka. "
            "Vlhký konektor může dávat výpadky (možná).")
box("Snimac_klepani", S, (CX - 0.125, -0.13, CZ + 0.07), (CX - 0.115, -0.10, CZ + 0.10), mat=mat_sensor,
    note="piezo snimac klepani na zadni strane bloku mezi valci 2 a 3",
    poruchy="Volný nebo vadný: kontrolka, ECU opoždí zapalování, menší výkon. Motor kvůli němu nezhasíná.")
cyl("Snimac_rychlosti", S, (0.08, 0.32, 0.53), 0.015, 0.05, "Z", mat=mat_sensor,
    note="snimac rychlosti na prevodovce (pohon tachometru i signal pro ECU)",
    poruchy="Vadný snímač: nejde tachometr, ECU neví o jízdě a může hůř řídit volnoběh při dojezdu "
            "(možná souvislost s chcípáním), kontrolka.")
box("Ridici_jednotka_ECU", S, (-1.00, -0.33, 0.36), (-0.82, -0.19, 0.42), source=NEOVERENO,
    note="ECU pod stredovou konzolou v kabine (odhad mista, overit)",
    poruchy="Vlhkost v kabině (zatékání) do konektoru ECU, studené spoje. Při nekomunikaci zkusit diagnostiku "
            "přímo na konektoru ECU.")
box("Imobilizer_APS", S, (-0.80, 0.25, 0.66), (-0.72, 0.33, 0.70), source=NEOVERENO,
    note="ridici jednotka imobilizeru (APS) pod palubni deskou u sloupku rizeni",
    poruchy="K-Line z diagnostické zásuvky jde přes konektor imobilizéru. Když je jednotka odpojená nebo vadná, K-Line se přeruší a diagnostika přes OBD nekomunikuje.")
box("Konektor_imobilizeru", S, (-0.78, 0.18, 0.63), (-0.74, 0.22, 0.66), mat=mat_sensor, source=NEOVERENO,
    note="konektor imobilizeru; prochazi jim K-Line",
    poruchy="Přerušená K-Line = OBD nekomunikuje. Rozpojený konektor se může zkratovat nebo korodovat.")
tube("Vedeni_K_Line", S, [(-0.855, 0.17, 0.715), (-0.86, 0.19, 0.68), (-0.80, 0.20, 0.645),
                          (-0.76, 0.20, 0.645), (-0.84, -0.05, 0.55), (-0.91, -0.23, 0.42)],
     0.004, mat=mat_sensor, note="K-Line: zasuvka OBD (OBD_zasuvka v Interier, Karoserie_L1) -> konektor "
                                 "imobilizeru -> ECU (trasa schematicka)",
     poruchy="Přerušení: nejčastěji v konektoru imobilizéru.")
box("Pojistkova_skrin", S, (-0.82, 0.55, 0.55), (-0.70, 0.70, 0.72), source=NEOVERENO,
    note="montazni blok pojistek a rele pod palubni deskou vlevo (odhad)",
    poruchy="Zoxidované kontakty pojistek nebo relé (hlavní relé, relé čerpadla, relé ventilátoru): náhlé zhasnutí "
            "motoru; vlhkost v kabině.")
tube("Hlavni_svazek", S, [(-0.76, 0.66, 0.66), (-0.62, 0.68, 0.76), (-0.50, 0.66, 0.74), (-0.38, 0.62, 0.58),
                          (-0.25, 0.20, 0.58), (-0.28, -0.25, 0.62), (-0.10, -0.40, 0.58), (0.10, -0.42, 0.66),
                          (0.35, -0.45, 0.70)],
     0.012, note="hlavni svazek: pojistky -> pruchodka v prepazce -> zadni strana motoroveho prostoru -> baterie/predek",
     poruchy="Pruchodka v přepážce a konektory na straně motoru: vlhkost a koroze, výpadky.")
tube("Svazek_ridici_jednotky", S, [(-0.92, -0.26, 0.42), (-0.70, -0.22, 0.55), (-0.48, -0.15, 0.68),
                                   (-0.25, -0.05, 0.62), (-0.02, -0.10, 0.60), (CX - 0.16, -0.10, DECK_Z + 0.10),
                                   (CX - 0.16, -0.36, CZ + 0.10), (CX + 0.07, -0.39, CZ - 0.04)],
     0.009, note="svazek ECU pres prepazku k vstrikovacum, snimacum a ke snimaci kliky (trasa odhad)",
     poruchy="Prodřený svazek o motor, zkorodované konektory snímačů; voda v konektorech po dešti = chcípání a kontrolka.")
cyl("Starter", S, (CX - 0.12, 0.30, CZ + 0.02), 0.045, 0.16, "Y", source=NEOVERENO,
    note="starter na skrini spojky zezadu (odhad)",
    poruchy="Opotřebené uhlíky nebo bendix; špatná kostra.")

# =============================================================================
# SPOJKA A PREVODOVKA
# =============================================================================
S = "Spojka_Prevodovka"
cyl("Skrin_spojky", S, (CX - 0.02, BLOCK_Y[1] + 0.065, CZ), 0.16, 0.09, "Y",
    note="zvonova skrin spojky mezi motorem a prevodovkou; uvnitr lamela 200 mm a pritlacny talir",
    poruchy="Opotřebená lamela: spojka zabírá úplně nahoře, prokluzuje do kopce (otáčky rostou, auto ne). Pak výměna lamely, přítlačného talíře a ložiska.")
box("Skrin_prevodovky", S, (-0.02, 0.18, 0.28), (0.30, 0.44, 0.53),
    note="5stupnova prevodovka 2112, na leve strane (+Y)",
    poruchy="Únik oleje u těsnění poloos, hlučná ložiska, vyskakující rychlost.", bevel=0.02)
cyl("Diferencial", S, (0.03, 0.27, 0.31), 0.09, 0.13, "Y", note="diferencial v zadni dolni casti skrine")
box("Vidlicka_spojky", S, (0.10, 0.26, 0.53), (0.14, 0.29, 0.60),
    note="paka vidlicky vypinani spojky nahore na skrini; lanko ji tahne",
    poruchy="Opotřebené pouzdro hřídele vidličky; vůle.")
tube("Lanko_spojky", S, [(0.12, 0.275, 0.60), (0.06, 0.32, 0.65), (-0.12, 0.56, 0.66), (-0.40, 0.585, 0.68),
                         (-0.55, 0.58, 0.69), (-0.61, 0.58, 0.69)],
     0.005, note="lanko spojky od vidlicky vne posilovace brzd, pres prepazku k hornimu ramenu pedalu spojky "
                 "(Pedal_spojky v Interier, Karoserie_L1, Y=0.58); 2112 ma mechanicke samostavitelne lanko",
     poruchy="Natažené nebo zadrhávající lanko a nefunkční samostavění: změna bodu záběru. Spojka zabírající "
             "nahoře ukazuje spíš na opotřebenou lamelu; lanko zkontrolovat taky.")
for side, y_in, y_out in (("leva", 0.44, 0.63), ("prava", 0.12, -0.63)):
    sgn = 1 if y_out > 0 else -1
    cyl(f"Vnitrni_kloub_{side}", S, (0.03, y_in + sgn * 0.035, 0.315), 0.042, 0.07, "Y",
        note=f"vnitrni homokineticky kloub {side} (tripod)")
    ln = abs(y_out - y_in) - 0.12
    cyl(f"Poloosa_{side}", S, (0.015, (y_in + y_out) / 2 + sgn * 0.005, 0.30), 0.012, ln, "Y",
        note=f"hnaci hridel {side}; prava je delsi a vede za olejovou vanou")
    cyl(f"Vnejsi_kloub_{side}", S, (0.0, y_out - sgn * 0.035, 0.29), 0.045, 0.07, "Y",
        note=f"vnejsi homokineticky kloub {side} u kola (manzeta)",
        poruchy="Roztržená manžeta: vyteče mazivo, kloub cvaká při zatáčení s plynem.")
tube("Tahlo_razeni", S, [(0.00, 0.22, 0.30), (-0.30, 0.12, 0.26), (-0.60, 0.03, 0.26), (-0.87, 0.0, 0.34)],
     0.008, note="tahlo razeni od prevodovky tunelem k pate radici paky (Radici_paka v Interier, X=-0.87)",
     smooth=False,
     poruchy="Vytlučené klouby a pouzdra tahla: vůle v řadicí páce, nepřesné řazení.")

# =============================================================================
# VYFUK
# =============================================================================
S = "Vyfuk"
box("Vyfukove_svody", S, (CX + 0.12, -0.27, DECK_Z - 0.10), (CX + 0.19, 0.03, DECK_Z + 0.03),
    note="litinovy vyfukovy svod 4-1 na predni strane hlavy (smer k chladici)",
    poruchy="Prasklý svod nebo propálené těsnění: syčení, falešný vzduch před lambdou = chybná směs a kontrolka.")
cyl("Svod_vystup", S, (CX + 0.215, -0.12, DECK_Z - 0.10), 0.035, 0.08, "Z", note="sberne hrdlo svodu dolu")
cyl("Priruba_svod", S, (CX + 0.215, -0.12, DECK_Z - 0.145), 0.055, 0.012, "Z", note="priruba svod / predni trubka")
tube("Predni_trubka_kalhoty", S, [(0.415, -0.12, 0.42), (0.45, -0.11, 0.30), (0.40, -0.05, 0.20),
                                  (0.15, 0.02, 0.19), (-0.20, 0.03, 0.25)], 0.026,
     note="predni trubka (kalhoty) dolu pred motorem a pod motorem dozadu; nalitek pro lambda sondu",
     poruchy="Propálení u příruby nebo pružného spoje; únik před lambdou zkresluje její signál.")
box("Nalitek_lambda", S, (0.44, -0.12, 0.34), (0.47, -0.09, 0.38), note="nalitek (boss) lambda sondy")
cyl("Priruba_katalyzator_predni", S, (-0.22, 0.03, 0.25), 0.05, 0.012, "X", note="priruba pred katalyzatorem")
cyl("Katalyzator", S, (-0.45, 0.03, 0.25), 0.065, 0.40, "X",
    note="katalyzator pod podlahou za motorem (Euro 3)",
    poruchy="Ucpaný nebo rozpadlý keramický monolit: motor se dusí, nemá výkon, může zhasínat. "
            "Poškodí ho dlouhé vynechávání zapalování (nespálené palivo).")
cyl("Priruba_katalyzator_zadni", S, (-0.66, 0.03, 0.25), 0.05, 0.012, "X", note="priruba za katalyzatorem")
tube("Stredni_trubka_predni", S, [(-0.67, 0.03, 0.25), (-1.20, 0.05, 0.25)], 0.022, smooth=False,
     note="trubka ke rezonatoru")
cyl("Rezonator", S, (-1.42, 0.05, 0.25), 0.06, 0.42, "X",
    note="stredni dil (rezonator)",
    poruchy="Prasklý svar nebo prorezlý plášť: hluk, výfukové plyny pod podlahou (do kabiny). "
            "S chcípáním a kontrolkou nesouvisí (je za lambdou).")
rez = bpy.data.objects["Rezonator"]
cyl("Rezonator_svar", S, (-1.20, 0.05, 0.25), 0.030, 0.03, "X", mat=mat_weld,
    note="CERVENE: svar na vstupu rezonatoru (misto odhad)",
    poruchy="Prasklý svar: hlučný výfuk, únik spalin.")
tube("Stredni_trubka_zadni", S, [(-1.63, 0.05, 0.25), (-1.97, 0.06, 0.26),
                                 (-2.04, 0.12, 0.31), (-2.12, 0.18, 0.385), (-2.25, 0.20, 0.385),
                                 (-2.36, 0.22, 0.37), (-2.50, 0.30, 0.31), (-2.72, 0.35, 0.28)], 0.022, smooth=False,
     note="trubka tunelem a kanalem pod sedlem nadrze, pak nahoru pres zadni pricku "
          "(Podvozek_L1 X=-2.12) k tlumici (trasa odhad)")
cyl("Koncovy_tlumic", S, (-2.93, 0.35, 0.28), 0.10, 0.42, "X", note="koncovy tlumic vzadu (strana odhad, z L0)",
    poruchy="Prorezlý plášť nebo spoje: hluk, vibrace; zavěšení utržené.")
tube("Koncovka", S, [(-3.13, 0.35, 0.195), (-3.33, 0.38, 0.185)], 0.02, smooth=False, note="koncovka vyfuku")
for nm, x, y, z in (("Zaveseni_predni", -0.75, 0.03, 0.32), ("Zaveseni_rezonator", -1.65, 0.05, 0.32),
                    ("Zaveseni_tlumic_predni", -2.80, 0.35, 0.40), ("Zaveseni_tlumic_zadni", -3.10, 0.35, 0.40)):
    cyl(nm, S, (x, y, z), 0.022, 0.012, "Y", mat=mat_rubber,
        note="pryzovy zavesovy krouzek (poloha odhad)",
        poruchy="Utržená nebo zpuchřelá gumička: výfuk klepe, namáhá svary (hlavně svar rezonátoru).")

# --- save, overview and engine-bay renders --------------------------------------
c.save(os.path.join(ROOT, "parts", "Pohon_L1.blend"))
c.preview(os.path.join(ROOT, "renders", "Pohon_L1.png"))


def render_view(path, centre, dist, view, lens=35, size=1000):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("ViewCam")
    cam = bpy.data.objects.new("ViewCam", cam_data)
    scene.collection.objects.link(cam)
    d = Vector(view).normalized()
    cam.location = Vector(centre) + d * dist
    cam.rotation_euler = (Vector(centre) - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    scene.camera = cam
    scene.render.resolution_x = size
    scene.render.resolution_y = int(size * 0.7)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)


bay = (0.10, 0.0, 0.50)
VIEWS = {"motorovy_prostor": (0.9, -1.0, 1.1), "zezadu_shora": (-1.0, 0.6, 1.2), "bok": (0.0, -1.0, 0.0)}
for nm, v in VIEWS.items():
    if nm in sys.argv:
        render_view(os.path.join(ROOT, "renders", f"Pohon_L1_{nm}.png"), bay, 2.0, v)
render_view(os.path.join(ROOT, "renders", "Pohon_L1_motorovy_prostor.png"), bay, 2.0, VIEWS["motorovy_prostor"])

counts = {n: len(cols[n].objects) for n in GROUP}
print("POHON L1 OK", counts, "celkem", sum(counts.values()))

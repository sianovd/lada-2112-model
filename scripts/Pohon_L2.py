"""Level 2: powertrain group refined against references (reference/Pohon.csv, stav/Pohon.md).

Same collections and object names as Pohon_L1.py (assemble.py and the references rely on
them); parts a reference fixes carry level=2 and name the reference in `source`, the rest
stay level 1. New parts: Lamela_spojky, Regulator_tlaku_paliva, Rele_ridiciho_systemu.

Run:  blender -b --factory-startup --python scripts/Pohon_L2.py
Out:  parts/Pohon_L2.blend, renders/Pohon_L2.png, renders/Pohon_L2_motorovy_prostor.png

Layout: transverse engine in front of the front axle, exhaust side facing the radiator
(+X), intake plenum facing the firewall, timing and auxiliary belts on the right (-Y),
clutch and gearbox on the left (+Y). Crankshaft axis at X=0.20, Z=0.38 (interface,
unchanged); cylinders at Y = -0.254 .. +0.014, pitch 89 mm.
"""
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
# References; what each one says is listed in stav/Pohon.md, section "Zdroje".
VB = "https://www.vazbook.ru/en/10/2112/"
VB_RIZENI = VB + "power/manage/ustroystvo-sistemy-upravleniya-dvigatelem"
VB_ECU = VB + "power/manage/elektronnyy-blok-upravleniya-ebu-zamena"
VB_PALIVO = VB + "power/fuel/ustroystvo-sistemy-pitaniya-dvigatelya"
VB_FILTR = VB + "power/fuel/vozdushnyy-filtr-snyatie-i-ustanovka"
VB_STARTER = VB + "electrics/engine/starter-snyatie-i-ustanovka"
VB_MOTOR = VB + "power/engine/opsanie-konstrukcii-dvigatelya"
VB_VYFUK = VB + "power/exhaust/ustroystvo-sistemy-vypuska-otrabotavshih-gazov"
VB_SPOJKA = VB + "transmission/clutch/opisanie-konstrukcii-scepleniya"
VB_TYC = VB + "power/engine/nizhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v"
VB_PRAVA = VB + "power/engine/pravaya-opora"
ZR_ALT = "https://www.zr.ru/archive/zr/2002/01/riemont-1"
ZR_BLOK = "https://www.zr.ru/content/articles/11112-vybiraj/"
ZR_SPOJKA = "https://www.zr.ru/archive/zr/1999/03/zapchasti-1"
NISSENS = ("https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/"
           "radiator-engine-cooling-623552-nissens/p80768.html")
AKB = "https://catalog.onliner.by/carbattery/akom/akom6ct55v/reviews"
MODUL = ("https://autosecret.net/rukovodstvo-po-remontu/remont-vaz-2110-2111-2112/elektro-vaz-2110-11-12/"
         "sistema-vpryska-vaz-2110-11-12/292-modul-zajiganiya-vaz-2112")
POLOHA_ODHAD = "; presna poloha odhad"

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
CX, CZ = 0.20, 0.38            # crankshaft axis (X, Z) - interface with Podvozek, unchanged
BLOCK_Y = (-0.32, 0.08)        # block length along Y (4 x 82 mm bore, 89 mm pitch; end walls estimate)
CYL_Y = [-0.2535, -0.1645, -0.0755, 0.0135]
DECK_Z = CZ + 0.1948           # main-bearing axis -> deck 194.8 mm: 21114 197.1 minus 2.3 (ZR_BLOK)
HEAD_TOP = DECK_Z + 0.125


def put(obj, system, source, note="", poruchy="", mat=None, level=1):
    c.tag(obj, system, level, source, note)
    if poruchy:
        obj["poruchy"] = poruchy
    if mat is not None:
        obj.data.materials.clear()
        obj.data.materials.append(mat)
    return obj


def box(name, system, lo, hi, source=ODHAD, note="", poruchy="", mat=None, bevel=0.0, level=1):
    centre = [(a + b) / 2 for a, b in zip(lo, hi)]
    size = [b - a for a, b in zip(lo, hi)]
    o = c.box(name, centre, size, cols[system], mats[system], bevel=bevel)
    return put(o, system, source, note, poruchy, mat, level)


def cyl(name, system, centre, r, depth, axis, source=ODHAD, note="", poruchy="", mat=None, seg=24, level=1):
    o = c.cylinder(name, centre, r, depth, cols[system], mats[system], axis=axis, segments=seg)
    return put(o, system, source, note, poruchy, mat, level)


def tube(name, system, pts, r, source=ODHAD, note="", poruchy="", mat=None, smooth=True, level=1):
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
    c.tag(o, system, level, source, note)
    if poruchy:
        o["poruchy"] = poruchy
    return o


# =============================================================================
# MOTOR
# =============================================================================
S = "Motor"
box("Blok_valcu", S, (CX - 0.115, BLOCK_Y[0], CZ - 0.07), (CX + 0.115, BLOCK_Y[1], DECK_Z),
    source=f"vyska osa kliky -> deska 194.8 mm: {ZR_BLOK} (21114 197.1 mm = 2111 + 2.3) a {VB_MOTOR} "
           "(blok 2112 = 2111); delka a sirka bloku odhad",
    level=2,
    note="litinovy blok 2112, 4 valce v rade, vrtani 82 mm, zdvih 71 mm, roztec valcu 89 mm; obrys kvadr",
    poruchy="Prasklý blok po zamrznutí (vzácné). Netěsnost těsnění pod hlavou = olej/voda; "
            "s chcípáním souvisí jen nepřímo.", bevel=0.01)
box("Hlava_valcu", S, (CX - 0.12, BLOCK_Y[0] + 0.005, DECK_Z), (CX + 0.12, BLOCK_Y[1] - 0.005, DECK_Z + 0.085),
    note="16V DOHC, hlinikova; vpredu vyfukove kanaly, vzadu sani",
    poruchy="Propálené těsnění pod hlavou (bílý dým, úbytek chladicí kapaliny, přehřívání). "
            "Prasklý řemen rozvodů ohne ventily (2112 1.5 16V je kolizní motor) - motor okamžitě zhasne a nenaskočí. "
            "Řemen rozvodů 16V měnit po 45 000 km (vazbook).",
    bevel=0.01)
box("Kryt_vacek", S, (CX - 0.11, BLOCK_Y[0] + 0.01, DECK_Z + 0.085), (CX + 0.11, BLOCK_Y[1] - 0.01, HEAD_TOP),
    note="viko hlavy nad dvema vackovymi hrideli s plnicim hrdlem oleje; svicky uprostred mezi vackami",
    poruchy="Prosakující těsnění víka: olej stéká do studní svíček, svíčky a koncovky kabelů v oleji "
            "= přeskakování jiskry, škubání a chcípání, horší ve vlhku.", bevel=0.015)
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Studna_svicky_{i}", S, (CX, y, HEAD_TOP + 0.004), 0.016, 0.012, "Z",
        note=f"otvor pro svicku valce {i} (valec 1 u rozvodu, vpravo); svicka AU17DVRM, zavit M14x1.25",
        poruchy="Voda nebo olej ve studni svíčky: vynechávání válce, rozsvícená kontrolka (chyba vynechávání), "
                "typické po jízdě v dešti nebo myčce.", mat=mat_rubber)
# Front edge kept 3.5 cm behind the block face so the downpipe can drop between the pan and the
# anti-roll bar / front crossbar of Podvozek_L2 (X 0.361..0.435, Z 0.19..0.26).
box("Olejova_vana", S, (CX - 0.10, BLOCK_Y[0] + 0.02, 0.25), (CX + 0.08, BLOCK_Y[1] - 0.04, CZ - 0.07),
    note="lisovana plechova vana (obrys odhad); nejnizsi bod motoru (pod ni ochrana karteru, neni v teto skupine); "
         "olejova napln 3.5 l (vazbook)",
    poruchy="Promáčknutí nebo proražení o obrubník, únik oleje u výpustného šroubu. Málo oleje = kontrolka tlaku oleje, "
            "ne check-engine.", bevel=0.008)
box("Kryt_rozvodu", S, (CX - 0.10, BLOCK_Y[0] - 0.05, CZ - 0.02), (CX + 0.12, BLOCK_Y[0], HEAD_TOP - 0.01),
    note="plastovy kryt ozubeneho remene rozvodu na prave strane motoru (2 vackove kola nahore)",
    poruchy="Pod krytem: řemen rozvodů (výměna po 45 000 km u 16V), napínák, vodní čerpadlo. "
            "Přeskočený zub = špatné časování, zhasínání a chyba snímače vačky/kliky.", bevel=0.01)
cyl("Remenice_klikoveho_hridele", S, (CX, BLOCK_Y[0] - 0.065, CZ), 0.065, 0.03, "Y",
    note="remenice poly-V alternatoru + ozubene kolo 60-2 pro snimac kliky (zuby po 6 stupnich, mezera 18 stupnu)",
    poruchy="Rozvrstvená pryž tlumiče nebo poškozený zub kola 60-2 = chybný signál snímače kliky, motor chcípe "
            "nebo nenaskočí (možná).")
cyl("Setrvacnik", S, (CX, BLOCK_Y[1] + 0.02, CZ), 0.135, 0.025, "Y",
    note="setrvacnik mezi blokem a spojkou (zakryty skrini spojky)",
    poruchy="Opotřebený věnec startéru (startér drnčí). Na tomto voze se snímač kliky čte z řemenice, ne ze setrvačníku.")
# 16V: the inlet manifold blocks lifting the alternator out upwards (ZR_ALT), so it sits on the
# firewall side under the manifold, at the belt end (right support removal needs its belt off: VB_PRAVA).
ALT_C = (CX - 0.19, -0.30, CZ + 0.08)
cyl("Alternator", S, ALT_C, 0.065, 0.14, "Y",
    source=f"vzadu pod sacim potrubim na strane remenu: {ZR_ALT} (16V: vyndat dolu, nahoru brani sani), "
           f"{VB_PRAVA} (remen alternatoru u prave opery){POLOHA_ODHAD}",
    level=2,
    note="alternator 9402.3701 (80-90 A) na zadni strane bloku pod sacim potrubim, vpravo u remenu; "
         "pohon poly-V remenem od kliky",
    poruchy="Opotřebené uhlíky nebo regulátor: kontrolka dobíjení, slabá baterie. Nízké napětí může způsobit "
            "nestabilní volnoběh a chyby ECU; voda na regulátoru po dešti možná.")
box("Remen_alternatoru", S, (ALT_C[0] - 0.065, -0.395, CZ - 0.065), (CX + 0.06, -0.385, ALT_C[2] + 0.065),
    note="poly-V remen kliky -> alternator, vne krytu rozvodu; obrys jako tenka deska",
    poruchy="Pískání za mokra (prokluzuje), prasklý řemen = nedobíjí.", mat=mat_hose)
cyl("Olejovy_filtr", S, (CX - 0.15, -0.06, CZ + 0.05), 0.040, 0.085, "X",
    source=f"{VB_MOTOR}: nalitek filtru na leve strane bloku pri pohledu od remenice = strana k prepazce{POLOHA_ODHAD}",
    level=2,
    note="na zadni strane bloku (smer k prepazce), pod sacim potrubim; pristup zespodu",
    poruchy="Netěsnost těsnicího kroužku po výměně; ucpaný filtr obtéká přetlakový ventil.")
tube("Merka_oleje", S, [(CX + 0.12, -0.10, CZ + 0.02), (CX + 0.13, -0.10, CZ + 0.25), (CX + 0.135, -0.08, HEAD_TOP + 0.02)],
     0.006, note="vodici trubka merky na prední strane bloku (odhad)",
     poruchy="Spotřeba oleje kontrolovat při každém tankování.")
cyl("Merka_oleje_rukojet", S, (CX + 0.135, -0.08, HEAD_TOP + 0.03), 0.015, 0.02, "Z",
    note="zluta rukojet merky", mat=mats["Zapalovani_Elektrika"])
for nm, lo, hi, nt in (
        ("Ulozeni_motoru_prave", (CX - 0.04, -0.47, DECK_Z - 0.02), (CX + 0.04, -0.38, DECK_Z + 0.04),
         "prava opera na karoserii (u remenu alternatoru); polstar s hornim a dolnim omezovacem; poloha odhad"),
        ("Ulozeni_motoru_leve", (CX - 0.04, 0.46, CZ + 0.02), (CX + 0.04, 0.55, CZ + 0.10),
         "leva opera na prevodovce; poloha odhad"),
        ("Ulozeni_motoru_zadni", (CX - 0.26, 0.06, 0.27), (CX - 0.17, 0.14, 0.34),
         "16V nema zadni operu jako 8V: misto ni spodni tyc motor -> priceka a horni tyc motor -> karoserie "
         f"(horni v modelu chybi; {VB_TYC}); objekt drzi puvodni jmeno, poloha odhad")):
    box(nm, S, lo, hi, note=nt,
        poruchy="Utržený nebo vytlučený silentblok: rány při rozjezdu a řazení, vibrace na volnoběh. "
                "Pohyb motoru může namáhat kabeláž a konektory (možná souvislost s výpadky).", mat=mat_rubber)

# =============================================================================
# CHLAZENI
# =============================================================================
S = "Chlazeni"
box("Chladic", S, (0.641, -0.28, 0.30), (0.675, 0.28, 0.64), source=f"jadro 560 x 340 x 34 mm: {NISSENS}{POLOHA_ODHAD}",
    level=2,
    note="hlinikovy chladic s plastovymi komorami (OE 21101301012); jadro 560 x 340 x 34 mm, hrdla 32 mm; "
         "komory po stranach v modelu chybi",
    poruchy="Prasklá plastová komora, ucpané lamely; přehřátí. Bez A/C jen jeden chladič.")
cyl("Ventilator", S, (0.615, 0.0, 0.47), 0.15, 0.04, "X",
    note="elektricky ventilator za chladicem, spina ECU podle teploty",
    poruchy="Nespíná (relé, pojistka, motor) = přehřívání v koloně. Spíná ho ECU podle snímače teploty.")
box("Ventilator_kryt", S, (0.59, -0.18, 0.31), (0.635, 0.18, 0.63), note="difuzor ventilatoru", mat=mats["Chlazeni"])
box("Expanzni_nadrzka", S, (-0.32, -0.58, 0.60), (-0.18, -0.44, 0.78), source=NEOVERENO,
    note="vpravo vzadu u prepazky / u prave vzpery (odhad strany); drzi ji pasek, 3 hadice "
         "(par z chladice, par z topeni, vyrovnavaci)",
    poruchy="Prasklá nádržka nebo vadné víčko (ventil přetlaku) = úbytek kapaliny, vzduch v systému, přehřívání.")
box("Teplotni_skrin_termostatu", S, (CX - 0.07, BLOCK_Y[1], DECK_Z - 0.05), (CX + 0.0, BLOCK_Y[1] + 0.06, DECK_Z + 0.03),
    source=f"{VB_RIZENI}: snimac teploty v termostatove skrini pod vzduchovym filtrem; filtr vlevo (viz "
           f"Vzduchovy_filtr_skrin){POLOHA_ODHAD}",
    level=2,
    note="termostat na leve strane motoru (strana prevodovky), pod vzduchovym filtrem",
    poruchy="Zaseknutý otevřený: motor se nezahřeje, ECU dávkuje bohatou směs pro studený motor. "
            "Zaseknutý zavřený: přehřátí.")
cyl("Vodni_cerpadlo", S, (CX - 0.06, BLOCK_Y[0] - 0.02, CZ + 0.10), 0.045, 0.03, "Y",
    source=f"{VB_MOTOR}: cerpadlo v dutine na leve strane bloku pri pohledu od remenice = strana k prepazce, "
           f"pohani ho remen rozvodu{POLOHA_ODHAD}",
    level=2,
    note="vodni cerpadlo pod krytem rozvodu, na zadni strane, pohani ho remen rozvodu",
    poruchy="Netěsnost nebo vůle ložiska; zadřené čerpadlo strhne řemen rozvodů = ohnuté ventily.")
tube("Hadice_horni", S, [(CX - 0.02, BLOCK_Y[1] + 0.06, DECK_Z), (0.30, 0.11, 0.595), (0.50, 0.17, 0.60),
                         (0.641, 0.22, 0.60)],
     0.016, note="vystup z termostatove skrine pod vzduchovym filtrem -> horni komora chladice; hrdlo 32 mm",
     mat=mat_hose, poruchy="Popraskaná hadice nebo povolená spona: únik kapaliny, pára z pod kapoty.")
tube("Hadice_dolni", S, [(0.641, 0.22, 0.33), (0.50, 0.20, 0.42), (0.38, 0.17, 0.545), (0.30, 0.16, 0.545),
                         (CX - 0.035, BLOCK_Y[1] + 0.05, DECK_Z - 0.055)],
     0.016, note="dolni komora chladice -> termostat, nad skrini spojky; hrdlo 32 mm", mat=mat_hose,
     poruchy="Popraskaná hadice, únik kapaliny.")
tube("Trubka_k_cerpadlu", S, [(CX - 0.06, BLOCK_Y[1] + 0.03, DECK_Z - 0.06), (CX - 0.11, -0.05, CZ + 0.17),
                              (CX - 0.09, -0.24, CZ + 0.17), (CX - 0.10, BLOCK_Y[0] + 0.005, CZ + 0.10)],
     0.010, note="spojovaci trubka termostat -> cerpadlo za blokem, nad alternatorem (odhad trasy)")
tube("Hadice_expanzni", S, [(-0.25, -0.51, 0.60), (-0.05, -0.40, 0.65), (CX - 0.05, BLOCK_Y[1] + 0.04, DECK_Z + 0.02)],
     0.007, note="hadice z expanzni nadrzky k termostatu (odhad trasy)", mat=mat_hose)

# =============================================================================
# PALIVO A SANI
# =============================================================================
S = "Palivo_Sani"
# Air filter on the left: the starter (on the clutch housing, gearbox side) needs it removed
# (VB_STARTER) and the coolant sensor on the thermostat housing sits under it (VB_RIZENI).
# Its rear rubber post sits on a bracket of the battery shelf, the front ones in the body
# panel (VB_FILTR) - so the battery stands next to it, at the front left.
box("Vzduchovy_filtr_skrin", S, (0.13, 0.13, 0.62), (0.37, 0.39, 0.735),
    source=f"vlevo nad prevodovkou a termostatem: {VB_STARTER} (pro starter sundat filtr), {VB_RIZENI} "
           f"(snimac teploty pod filtrem), {VB_FILTR} (3 pryzove sloupky, zadni na drzaku police baterie)"
           f"{POLOHA_ODHAD}; rozmer odhad (strop = kapota)",
    level=2,
    note="skrin vzduchoveho filtru vlevo nad prevodovkou, na trech pryzovych sloupcich; hned vedle baterie",
    poruchy="Zanesená vložka = menší výkon. Nasátá voda v louži nebo zatékání: možné zhasnutí (možná). "
            "Hadice sání se nesmí dotýkat svorky startéru (vazbook).", bevel=0.01)
tube("Sani_vstup", S, [(0.37, 0.25, 0.68), (0.48, 0.25, 0.685), (0.575, 0.25, 0.665)], 0.028,
     note="nasavaci hrdlo z predni steny skrine filtru dopredu k celu karoserie (prisroubovane k panelu); trasa odhad")
tube("Sani_potrubi", S, [(0.04, 0.27, 0.68), (0.02, 0.22, 0.70), (0.045, 0.17, 0.70)],
     0.032, note="vlnovec od snimace prutoku vzduchu ke skrtici klapce", mat=mat_hose,
     poruchy="Prasklý vlnovec za snímačem průtoku vzduchu = falešný vzduch, chudá směs, kolísavé otáčky "
             "a chcípání při ubrání plynu, kontrolka (chudá směs).")
box("Skrtici_klapka", S, (-0.03, 0.10, 0.65), (0.04, 0.16, 0.75),
    note="teleso skrtici klapky na sacim modulu (na svornicich); strana receiveru odhad; lanko plynu; "
         "protéká jím chladicí kapalina (ohřev)",
    poruchy="Zanesená klapka a kanál volnoběhu (karbon): kolísá a padá volnoběh, chcípá při dojezdu na křižovatku. "
            "Čištění pomáhá.")
box("Sani_receiver", S, (-0.20, -0.30, 0.64), (-0.03, 0.10, 0.76),
    note="16V 2112: hlinikovy receiver (plenum) za hlavou, smer k prepazce",
    poruchy="Netěsné těsnění nebo hadička podtlaku k brzdovému posilovači = falešný vzduch.", bevel=0.02)
for i, y in enumerate(CYL_Y, 1):
    tube(f"Sani_rameno_{i}", S, [(-0.10, y, 0.64), (-0.08, y, 0.56), (0.02, y, 0.57), (CX - 0.12, y, DECK_Z + 0.04)],
         0.020, note=f"sací rameno valce {i}; pod receiverem do hlavy (tvar odhad)")
tube("Palivova_lista", S, [(CX - 0.16, -0.30, DECK_Z + 0.07), (CX - 0.16, 0.05, DECK_Z + 0.07)], 0.009,
     note="palivova rampa nad sacimi kanaly; u 2112 na ni sedi regulator tlaku (Regulator_tlaku_paliva)",
     smooth=False,
     poruchy="Netěsnost spojů = zápach benzínu. Nízký tlak (čerpadlo, filtr, regulátor) = chcípání při zátěži.")
cyl("Regulator_tlaku_paliva", S, (CX - 0.16, 0.07, DECK_Z + 0.07), 0.016, 0.04, "Y",
    source=f"{VB_PALIVO}: u motoru 2112 je regulator tlaku na rampe; konec rampy odhad",
    level=2,
    note="membranovy regulator tlaku paliva na konci rampy; provozni tlak 284-325 kPa (2112), podtlakova hadicka "
         "do receiveru, zpetne vedeni do nadrze",
    poruchy="Protržená membrána: benzín v podtlakové hadičce, bohatá směs, horší startování za tepla, kontrolka. "
            "Zaseklý: nízký tlak a chcípání při zátěži. Kontrola manometrem na rampě.")
for i, y in enumerate(CYL_Y, 1):
    cyl(f"Vstrikovac_{i}", S, (CX - 0.145, y, DECK_Z + 0.045), 0.010, 0.05, "Z",
        note=f"vstrikovac valce {i}; elektromagneticky, 4 otvory, strika na sací ventil",
        poruchy="Ucpaný nebo kapající vstřikovač; zkorodovaný konektor = vynechávání válce a kontrolka.")
# Saddle tank over the exhaust/handbrake channel (Karoserie_L1: channel Y +-0.155 up to Z 0.38,
# raised rear floor underside Z 0.44, floor step X -1.74; Podvozek_L1: arm pivots X -2.00 at
# Y +-0.56, beam X -2.12). Lengthened rearwards between the pivots (they sit outside Y +-0.50)
# so the volume reaches the 43 l of VB_PALIVO.
# The extension behind X -1.97 starts at Z 0.245, so the handbrake cables and rear brake lines
# of Podvozek_L1 (Z 0.19..0.24 at X -1.9..-2.05) pass underneath it.
TANK_X = (-2.035, -1.76)
TANK_STEP_X, TANK_STEP_Z = -1.97, 0.245
TANK_Z = (0.21, 0.43)
CH_Y, CH_Z = 0.165, 0.39       # channel half-width and roof + 1 cm clearance
_bm = bmesh.new()
for lo, hi in (((TANK_STEP_X, CH_Y, TANK_Z[0]), (TANK_X[1], 0.50, TANK_Z[1])),
               ((TANK_STEP_X, -0.50, TANK_Z[0]), (TANK_X[1], -CH_Y, TANK_Z[1])),
               ((TANK_X[0], CH_Y, TANK_STEP_Z), (TANK_STEP_X + 0.001, 0.50, TANK_Z[1])),
               ((TANK_X[0], -0.50, TANK_STEP_Z), (TANK_STEP_X + 0.001, -CH_Y, TANK_Z[1])),
               ((TANK_X[0], -CH_Y - 0.001, CH_Z), (TANK_X[1], CH_Y + 0.001, TANK_Z[1]))):
    geom = bmesh.ops.create_cube(_bm, size=1.0)["verts"]
    for v in geom:
        v.co = Vector([(l + h) / 2 + v.co[i] * (h - l) for i, (l, h) in enumerate(zip(lo, hi))])
tank = c.mesh_from_bmesh("Palivova_nadrz", _bm, cols[S], mats[S])
put(tank, S, f"objem 43 l, 2 ocelove pasy, hrdlo vpravo, poklop cerpadla pod zadnim sedakem: {VB_PALIVO}; "
             "tvar (sedlo) a rozmery odhad v prostoru mezi schodem podlahy a zadni prickou",
    note="sedlova nadrz pod zadnim sedakem pred zadni prickou, sedlo nad kanalem pro vyfuk a lanka rucni brzdy; "
         "zavesena na dvou ocelovych pasech; objem modelu ~43 l podle vazbook",
    poruchy="Rez a nečistoty na dně: ucpané sítko čerpadla.", level=2)
cyl("Palivove_cerpadlo", S, (-1.86, -0.33, 0.32), 0.035, 0.22, "Z",
    source=f"{VB_PALIVO}: elektricke cerpadlo v nadrzi (palivovy modul s cidlem hladiny), poklop pod zadnim "
           f"sedakem{POLOHA_ODHAD}",
    level=2,
    note="palivovy modul (cerpadlo + cidlo hladiny) v prave polovine sedlove nadrze, pristup poklopem v podlaze "
         "pod zadnim sedakem; spina ho rele z ECU",
    poruchy="Slábnoucí čerpadlo nebo zanesené sítko: motor chcípá při zátěži nebo za tepla, pak zase naskočí. "
            "Zkorodovaný konektor pod sedadlem nebo vadné relé čerpadla (Rele_ridiciho_systemu) = náhlé zhasnutí "
            "(možná souvislost s vlhkem). Při zapnutí klíčku má být slyšet ~2 s bzučení. Tlak na rampě 284-325 kPa.")
cyl("Palivovy_filtr", S, (-1.55, -0.40, 0.17), 0.018, 0.12, "X",
    note="jemny palivovy filtr (papirova vlozka v kovovem pouzdre) na vedeni mezi cerpadlem a rampou; "
         "misto pod podlahou odhad",
    poruchy="Ucpaný filtr = nízký tlak paliva, chcípání při plném plynu. Levná výměna, často zanedbaná.")
tube("Palivove_vedeni", S, [(-1.86, -0.33, 0.434), (-1.86, -0.45, 0.434), (-1.80, -0.53, 0.40),
                            (-1.80, -0.53, 0.20), (-1.74, -0.50, 0.175), (-1.62, -0.40, 0.175), (-0.80, -0.40, 0.175),
                            (-0.37, -0.40, 0.175), (-0.33, -0.40, 0.30), (-0.25, -0.40, 0.45), (-0.05, -0.36, 0.62),
                            (CX - 0.16, -0.32, DECK_Z + 0.07)],
     0.005, smooth=False, note="z priruby cerpadla, za schodem podlahy dolu, pod podlahou vpravo dopredu, pak hadice k rampe "
                 "(trasa odhad); zpetne vedeni od regulatoru na rampe chybi",
     poruchy="Prorezlé ocelové trubky pod podlahou, zapařená hadice; únik paliva.")
tube("Plnici_hrdlo", S, [(-1.90, -0.44, 0.39), (-1.92, -0.48, 0.40), (-1.963, -0.571, 0.419), (-2.011, -0.643, 0.446),
                         (-2.065, -0.696, 0.482), (-2.125, -0.73, 0.525), (-2.191, -0.752, 0.57),
                         (-2.263, -0.77, 0.611), (-2.341, -0.783, 0.648), (-2.425, -0.775, 0.68),
                         (-2.517, -0.76, 0.709), (-2.619, -0.75, 0.738),
                         (-2.78, -0.75, 0.775), (-2.845, -0.755, 0.79), (-2.86, -0.775, 0.79)], 0.022, smooth=False,
     note="plnici hrdlo z prave poloviny nadrze nad pravym zadnim kolem (prava strana potvrzena vazbook); poslednich "
          "~0.35 m 5 cm uvnitr vnejsiho plechu (Y -0.75), u dvirek kratce ven k vicku (trasa odhad)", mat=mat_hose)
cyl("Vicko_nadrze", S, (-2.86, -0.80, 0.79), 0.035, 0.02, "Y", note="vicko nadrze vpravo vzadu")

# =============================================================================
# ZAPALOVANI A ELEKTRIKA
# =============================================================================
S = "Zapalovani_Elektrika"
box("Baterie", S, (0.168, 0.40, 0.54), (0.41, 0.575, 0.73),
    source=f"55 Ah: {VB}electrics/device/opisanie-elektrooborudovaniya-avtomobilya; 242 x 175 x 190 mm: {AKB}; "
           f"vlevo vpredu vedle vzduchoveho filtru, ktery ma zadni sloupek na drzaku police baterie: {VB_FILTR} "
           "(strana odvozena, fotkou nepotvrzena); orientace odhad",
    level=2,
    note="12 V 55 Ah, 242 x 175 x 190 mm; vlevo za levym svetlometem (Svetlomet_L v Karoserie_L2 konci X 0.417), "
         "vedle skrine vzduchoveho filtru, nad prevodovkou",
    poruchy="Zoxidované svorky nebo uvolněná kostra: náhlé výpadky, reset ECU, chcípání. "
            "Zkontrolovat i kostru motor-karoserie.")
# On the cylinder head (MODUL), three nuts on studs, under the decorative engine cover
# (vazbook). Which end of the head is not stated; placed at the gearbox end.
box("Modul_zapalovani", S, (CX - 0.07, BLOCK_Y[1] - 0.004, DECK_Z + 0.035), (CX + 0.05, BLOCK_Y[1] + 0.026, DECK_Z + 0.115),
    source=f"na hlave valcu, 3 matice na svornicich: {MODUL} a {VB}power/manage/"
           "modul-zazhiganiya-dvigatelya-2112-1-5i-16v-proverka-i-zamena; konec hlavy neoveren (dan levy)",
    note="2112 1.5 16V z roku 2002: zapalovaci modul se 4 kabely VN (pozdejsi 21124 ma civky na svickach); "
         "na hlave valcu, ktery konec - neovereno",
    poruchy="Prasklý modul nebo vlhkost na jeho vývodech: vynechávají dva válce (1+4 nebo 2+3), škubání, "
            "kontrolka, horší za deště. Typická závada.")
MOD_OUT = (CX - 0.01, BLOCK_Y[1] + 0.011, DECK_Z + 0.115)
for i, y in enumerate(CYL_Y, 1):
    tube(f"Kabel_VN_{i}", S, [(MOD_OUT[0] - 0.045 + 0.03 * (i - 1), MOD_OUT[1], MOD_OUT[2]),
                              (CX - 0.07 + 0.02 * i, 0.03, HEAD_TOP + 0.03),
                              (CX - 0.03, y + 0.02, HEAD_TOP + 0.035), (CX, y, HEAD_TOP + 0.01)],
         0.0045, mat=mat_wire, note=f"kabel vysokeho napeti modul -> svicka {i}",
         poruchy="Prorazená izolace nebo vlhké koncovky: za deště jiskra přeskakuje na kostru, motor vynechává "
                 "a chcípá, svítí kontrolka. Častá příčina chcípání v dešti.")
cyl("Snimac_klikoveho_hridele", S, (CX + 0.075, BLOCK_Y[0] - 0.065, CZ - 0.04), 0.011, 0.05, "Z", mat=mat_sensor,
    source=f"{VB_RIZENI}: indukcni, v nalitku bloku, cte zuby remenice (6 stupnu, mezera 18 stupnu){POLOHA_ODHAD}",
    level=2,
    note="indukcni snimac v nalitku bloku nad kolem 60-2 na remenici kliky, vpravo dole",
    poruchy="Bez jeho signálu motor okamžitě zhasne a nenaskočí. Zkorodovaný konektor, zalitý vodou "
            "nebo olejem, nebo vadné vinutí (často za tepla). Hlavní podezřelý pro chcípání v dešti.")
cyl("Snimac_vackoveho_hridele", S, (CX - 0.07, BLOCK_Y[0] + 0.01, DECK_Z + 0.07), 0.011, 0.04, "Y", mat=mat_sensor,
    source=f"{VB_RIZENI}: Hallův snimac na hlave valcu u zadniho krytu remene rozvodu{POLOHA_ODHAD}",
    level=2,
    note="snimac faze (Hall) na prave strane hlavy u krytu rozvodu",
    poruchy="Porucha = chyba fáze, ECU přejde na skupinové vstřikování; motor obvykle jede, svítí kontrolka.")
# Euro 2 VAZ-2112 has one sensor at the bottom of the downpipe before the catalyst (VB_VYFUK);
# Euro 3 cars add a second one after it (VB_RIZENI). The modelled car is Euro 3, so both.
LAMBDA1 = (0.02, 0.02, 0.25)
cyl("Lambda_sonda", S, LAMBDA1, 0.011, 0.05, "Z", mat=mat_sensor,
    source=f"{VB_VYFUK}: u 2112 dole na predni trubce pred katalyzatorem{POLOHA_ODHAD}",
    level=2,
    note="horni (ridici) lambda sonda s ohrevem dole na predni trubce pred katalyzatorem, pod motorem",
    poruchy="Otrávená nebo stará sonda: vyšší spotřeba, kontrolka. Přerušený nebo vlhký kabel ohřevu = chyba ohřevu. "
            "Sama o sobě motor obvykle nezhasne. Dole pod autem - konektor a kabel dostávají vodu z kola.")
cyl("Lambda_sonda_za_katalyzatorem", S, (-0.72, 0.03, 0.31), 0.011, 0.06, "Z", mat=mat_sensor,
    source=f"{VB_RIZENI}: vozy Euro 3 maji druhou sondu za katalyzatorem; tento vuz je Euro 3{POLOHA_ODHAD}",
    level=2,
    note="druha (diagnosticka) sonda za katalyzatorem - Euro 3; jestli ji tento vuz skutecne ma, potvrdi pohled zespodu",
    poruchy="Chyba účinnosti katalyzátoru; motor jede normálně.")
cyl("Snimac_teploty_chladici_kapaliny", S, (CX - 0.035, BLOCK_Y[1] + 0.065, DECK_Z + 0.01), 0.009, 0.03, "Y",
    mat=mat_sensor,
    source=f"{VB_RIZENI}: termistor v termostatove skrini pod vzduchovym filtrem{POLOHA_ODHAD}",
    level=2,
    note="snimac teploty (termistor) v termostatove skrini, pod vzduchovym filtrem",
    poruchy="Falešná hodnota (např. -40 °C): ECU obohatí směs, motor se topí a zhasíná, kontrolka. "
            "Zkorodovaný konektor.")
cyl("Snimac_polohy_skrtici_klapky", S, (0.046, 0.13, 0.70), 0.020, 0.012, "X", mat=mat_sensor,
    note="potenciometr na hrideli klapky (na telese klapky podle vazbook)",
    poruchy="Opotřebená dráha potenciometru: škubání, zhasnutí při ubírání plynu, kontrolka.")
box("Regulator_volnobehu", S, (-0.03, 0.06, 0.75), (0.03, 0.10, 0.78), mat=mat_sensor,
    note="krokovy motor volnobehu s uzaviraci jehlou na telesu klapky",
    poruchy="Zanesený nebo vadný regulátor: padá a kolísá volnoběh, motor chcípne při zastavení nebo sešlápnutí spojky. "
            "Silný kandidát na chcípání v jízdě při dojezdu.")
cyl("Snimac_prutoku_vzduchu", S, (0.085, 0.27, 0.68), 0.037, 0.09, "X", mat=mat_sensor,
    source=f"{VB_RIZENI}: filmovy snimac mezi vzduchovym filtrem a skrtici klapkou; {VB_FILTR}: snima se spolu "
           f"se skrini filtru{POLOHA_ODHAD}",
    level=2,
    note="hmotnostni snimac prutoku vzduchu (MAF, DMRV, filmovy) na vystupu skrine filtru; MAP snimac 2112 nema",
    poruchy="Znečištěný nebo stárnoucí MAF: nepřesná směs, cukání, zhasínání při ubrání plynu, kontrolka. "
            "Vlhký konektor může dávat výpadky (možná).")
box("Snimac_klepani", S, (CX + 0.115, -0.15, CZ + 0.04), (CX + 0.125, -0.12, CZ + 0.07), mat=mat_sensor,
    source=f"{VB_RIZENI}: piezo snimac na predni stene bloku{POLOHA_ODHAD} (mezi valci a vyska)",
    level=2,
    note="piezo snimac klepani na predni stene bloku (strana vyfuku), pod svodem; pristup zespodu",
    poruchy="Volný nebo vadný: kontrolka, ECU opoždí zapalování, menší výkon. Motor kvůli němu nezhasíná.")
cyl("Snimac_rychlosti", S, (0.08, 0.32, 0.53), 0.015, 0.05, "Z", mat=mat_sensor,
    note="snimac rychlosti na prevodovce, pohon od kola na skrini diferencialu (vazbook); misto na skrini odhad",
    poruchy="Vadný snímač: nejde tachometr, ECU neví o jízdě a může hůř řídit volnoběh při dojezdu "
            "(možná souvislost s chcípáním), kontrolka.")
box("Ridici_jednotka_ECU", S, (-1.00, -0.33, 0.36), (-0.82, -0.19, 0.42),
    source=f"pod stredovou konzolou, pristup po sundani prave bocnice konzoly: {VB_ECU}, {VB_RIZENI}{POLOHA_ODHAD}",
    level=2,
    note="ECU pod stredovou konzolou vpravo (u nohou spolujezdce), 2 matice a plastovy drzak; typ (Bosch MP7.0 "
         "Euro 3 / Januar / M1.5.4) urci stitek",
    poruchy="Vlhkost v kabině (zatékání) do konektoru ECU, studené spoje. Při nekomunikaci zkusit diagnostiku "
            "přímo na konektoru ECU.")
box("Rele_ridiciho_systemu", S, (-0.98, -0.17, 0.43), (-0.92, -0.11, 0.49), mat=mat_sensor,
    source=f"rele a pojistky ridiciho systemu pod konzolou palubni desky: {VB}power/manage/"
           f"rele-i-predohraniteli-sistemy-upravleniya-dvigatelem{POLOHA_ODHAD}",
    level=2,
    note="drzak rele a pojistek ridiciho systemu motoru (hlavni rele, rele palivoveho cerpadla, rele ventilatoru) "
         "pod konzolou vedle ECU",
    poruchy="Zoxidované kontakty nebo studený spoj v relé čerpadla či hlavním relé: motor v jízdě náhle zhasne "
            "a po chvíli zase naskočí; vlhkost v kabině. Levný kandidát na chcípání - vyměnit relé za nové.")
# Immobiliser control unit sits under the console with the ECU (VB_RIZENI).
box("Imobilizer_APS", S, (-0.80, -0.10, 0.56), (-0.72, -0.02, 0.60),
    source=f"{VB_RIZENI}: ridici jednotka imobilizeru pod konzolou palubni desky (spolu s ECU){POLOHA_ODHAD}",
    level=2,
    note="ridici jednotka imobilizeru (APS-6) pod konzolou palubni desky",
    poruchy="K-Line z diagnostické zásuvky jde přes konektor imobilizéru. Když je jednotka odpojená nebo vadná, K-Line se přeruší a diagnostika přes OBD nekomunikuje.")
box("Konektor_imobilizeru", S, (-0.78, -0.03, 0.52), (-0.74, 0.01, 0.55), mat=mat_sensor, source=NEOVERENO,
    note="konektor imobilizeru u jeho jednotky pod konzolou; prochazi jim K-Line",
    poruchy="Přerušená K-Line = OBD nekomunikuje. Rozpojený konektor se může zkratovat nebo korodovat.")
tube("Vedeni_K_Line", S, [(-0.855, 0.17, 0.715), (-0.86, 0.15, 0.68), (-0.80, 0.06, 0.60),
                          (-0.76, -0.01, 0.55), (-0.80, -0.12, 0.50), (-0.91, -0.23, 0.42)],
     0.004, mat=mat_sensor, note="K-Line: zasuvka OBD (OBD_zasuvka v Interier, Karoserie_L1; podle vazbook dole na "
                                 "palubni desce na strane ridice) -> konektor imobilizeru -> ECU (trasa schematicka)",
     poruchy="Přerušení: nejčastěji v konektoru imobilizéru.")
box("Pojistkova_skrin", S, (-0.82, 0.55, 0.55), (-0.70, 0.70, 0.72), source=NEOVERENO,
    note="montazni blok pojistek a rele v palubni desce vlevo (odhad)",
    poruchy="Zoxidované kontakty pojistek nebo relé (hlavní relé, relé čerpadla, relé ventilátoru): náhlé zhasnutí "
            "motoru; vlhkost v kabině.")
tube("Hlavni_svazek", S, [(-0.76, 0.66, 0.66), (-0.62, 0.68, 0.76), (-0.50, 0.66, 0.74), (-0.38, 0.60, 0.58),
                          (-0.20, 0.47, 0.58), (0.06, 0.45, 0.62), (0.16, 0.47, 0.68)],
     0.012, note="hlavni svazek: pojistky -> pruchodka v prepazce -> levy bok motoroveho prostoru -> baterie/predek",
     poruchy="Průchodka v přepážce a konektory na straně motoru: vlhkost a koroze, výpadky.")
tube("Svazek_ridici_jednotky", S, [(-0.92, -0.26, 0.42), (-0.70, -0.22, 0.55), (-0.48, -0.15, 0.68),
                                   (-0.25, -0.05, 0.62), (-0.02, -0.10, 0.60), (CX - 0.16, -0.10, DECK_Z + 0.10),
                                   (CX - 0.14, -0.30, CZ + 0.22), (CX - 0.08, -0.385, CZ + 0.07),
                                   (CX + 0.07, -0.39, CZ - 0.04)],
     0.009, note="svazek ECU pres prepazku k vstrikovacum, snimacum a ke snimaci kliky (trasa odhad)",
     poruchy="Prodřený svazek o motor, zkorodované konektory snímačů; voda v konektorech po dešti = chcípání a kontrolka.")
cyl("Starter", S, (CX - 0.12, 0.30, CZ + 0.02), 0.045, 0.16, "Y", source=NEOVERENO,
    note="starter na skrini spojky (strana prevodovky), pod vzduchovym filtrem (pri vymene se filtr sundava); "
         "predni/zadni strana skrine odhad",
    poruchy="Opotřebené uhlíky nebo bendix; špatná kostra.")

# =============================================================================
# SPOJKA A PREVODOVKA
# =============================================================================
S = "Spojka_Prevodovka"
cyl("Skrin_spojky", S, (CX - 0.02, BLOCK_Y[1] + 0.065, CZ), 0.16, 0.09, "Y",
    note="zvonova skrin spojky mezi motorem a prevodovkou (prvni ze tri casti skrine); uvnitr lamela 200 mm, "
         "pritlacny talir a vypinaci lozisko",
    poruchy="Opotřebená lamela: spojka zabírá úplně nahoře, prokluzuje do kopce (otáčky rostou, auto ne). Pak výměna lamely, přítlačného talíře a ložiska.")
cyl("Lamela_spojky", S, (CX, BLOCK_Y[1] + 0.038, CZ), 0.10, 0.008, "Y",
    source=f"prumer 200 mm: {ZR_SPOJKA} (spojka 2112 stejne velikosti jako 2110); stavba: {VB_SPOJKA}; tloustka odhad",
    level=2,
    note="hnany kotouc (lamela) 200 mm, 12 sektoru s nanytovanym oblozenim, mezi setrvacnikem a pritlacnym talirem",
    poruchy="Opotřebené obložení: pedál se zvedá a bod záběru jde nahoru (vazbook: s opotřebením obložení se pedál "
            "zvedá nad podlahou), prokluz do kopce. Spojka zabírající nahoře = hlavní podezřelý.")
box("Skrin_prevodovky", S, (-0.02, 0.18, 0.28), (0.30, 0.44, 0.53),
    note="5stupnova dvouhridelova prevodovka 2112 se stalym prevodem a diferencialem v jedne skrini, na leve strane (+Y)",
    poruchy="Únik oleje u těsnění poloos, hlučná ložiska, vyskakující rychlost.", bevel=0.02)
cyl("Diferencial", S, (0.03, 0.27, 0.31), 0.09, 0.13, "Y",
    note="diferencial v zadni dolni casti skrine; na jeho skrini kolo pohonu snimace rychlosti")
box("Vidlicka_spojky", S, (0.10, 0.26, 0.53), (0.14, 0.29, 0.60),
    note="paka vidlicky vypinani spojky nahore na skrini; hridel vidlicky ve dvou plastovych pouzdrech",
    poruchy="Opotřebené pouzdro hřídele vidličky; vůle.")
tube("Lanko_spojky", S, [(0.12, 0.275, 0.60), (0.06, 0.32, 0.64), (-0.12, 0.56, 0.66), (-0.40, 0.585, 0.68),
                         (-0.55, 0.58, 0.69), (-0.61, 0.58, 0.69)],
     0.005, note="lanko spojky od vidlicky vne posilovace brzd, pres prepazku k hornimu ramenu pedalu spojky "
                 "(Pedal_spojky v Interier, Karoserie_L1, Y=0.58). Podle vazbook se seridi rucne - posunem dolniho "
                 "konce bovdenu v drzaku (ne samostavecim mechanismem)",
     poruchy="Špatně seřízené lanko (dolní konec bovdenu v držáku) nebo zadrhávající lanko: posunutý bod záběru. "
             "S opotřebením lamely se pedál zvedá - seřídit, a když nestačí, měnit spojku.")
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
     0.008, note="tahlo razeni od prevodovky tunelem k pate radici paky (Radici_paka v Interier, X=-0.87); "
                 "podpera paky spojena se skrini reakcni tyci s pryzovym tlumicem (vazbook)",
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
# Over the front crossbar and anti-roll bar of Podvozek_L2, down behind them, then under the pan.
tube("Predni_trubka_kalhoty", S, [(0.415, -0.12, 0.42), (0.44, -0.11, 0.33), (0.395, -0.08, 0.295),
                                  (0.325, -0.05, 0.29), (0.315, -0.04, 0.22), (0.15, 0.02, 0.20),
                                  (-0.20, 0.03, 0.25)], 0.026, smooth=False,
     note="predni (prijimaci) trubka dolu pred motorem, pres pricku a stabilizator (Podvozek_L2), za nimi dolu "
          "a pod vanou dozadu; dole nalitek ridici lambda sondy; "
          "do katalyzatoru pres kloubovy spoj s grafitovym krouzkem a dvema pruzinami (vazbook)",
     poruchy="Propálení u příruby nebo netěsný kloubový spoj (grafitový kroužek); únik před lambdou zkresluje její signál.")
box("Nalitek_lambda", S, (LAMBDA1[0] - 0.015, LAMBDA1[1] - 0.015, 0.205), (LAMBDA1[0] + 0.015, LAMBDA1[1] + 0.015, 0.235),
    note="nalitek (boss) ridici lambda sondy dole na predni trubce")
cyl("Priruba_katalyzator_predni", S, (-0.22, 0.03, 0.25), 0.05, 0.012, "X",
    note="kloubovy spoj predni trubka / katalyzator: kulovy grafitovy krouzek, 2 pruziny pod srouby")
cyl("Katalyzator", S, (-0.45, 0.03, 0.25), 0.065, 0.40, "X",
    note="katalyzator pod podlahou za motorem (Euro 3), nad nim plechovy tepelny stit; mezi predni trubkou "
         "a pridavnym tlumicem (vazbook)",
    poruchy="Ucpaný nebo rozpadlý keramický monolit: motor se dusí, nemá výkon, může zhasínat. "
            "Poškodí ho dlouhé vynechávání zapalování (nespálené palivo).")
cyl("Priruba_katalyzator_zadni", S, (-0.66, 0.03, 0.25), 0.05, 0.012, "X", note="priruba za katalyzatorem")
tube("Stredni_trubka_predni", S, [(-0.67, 0.03, 0.25), (-1.20, 0.05, 0.25)], 0.022, smooth=False,
     note="trubka ke rezonatoru")
cyl("Rezonator", S, (-1.42, 0.05, 0.25), 0.06, 0.42, "X",
    note="pridavny tlumic (rezonator); s koncovym tlumicem pevny spoj "
         "s ocelovym krouzkem (vazbook)",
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
        note="pryzovy zavesovy polstar (vazbook: 4 polstare, u koncoveho tlumice zesileny); poloha odhad",
        poruchy="Utržená nebo zpuchřelá gumička: výfuk klepe, namáhá svary (hlavně svar rezonátoru).")


# --- checks, save, renders -------------------------------------------------------
def mesh_volume(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    v = bm.calc_volume()
    bm.free()
    return v


# The boxes overlap only in 1 mm slivers, so their summed volume is the tank volume.
print(f"NADRZ objem {mesh_volume(bpy.data.objects['Palivova_nadrz']) * 1000:.1f} l (vazbook: 43 l)")

c.save(os.path.join(ROOT, "parts", "Pohon_L2.blend"))
c.preview(os.path.join(ROOT, "renders", "Pohon_L2.png"))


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
VIEWS = {"motorovy_prostor": (0.9, -1.0, 1.1), "zezadu_shora": (-1.0, 0.6, 1.2), "bok": (0.0, -1.0, 0.0),
         "zleva": (0.6, 1.0, 0.8)}
for nm, v in VIEWS.items():
    if nm in sys.argv:
        render_view(os.path.join(ROOT, "renders", f"Pohon_L2_{nm}.png"), bay, 2.0, v)
render_view(os.path.join(ROOT, "renders", "Pohon_L2_motorovy_prostor.png"), bay, 2.0, VIEWS["motorovy_prostor"])

counts = {n: len(cols[n].objects) for n in GROUP}
lv2 = sum(1 for o in bpy.data.objects if o.get("level") == 2)
print("POHON L2 OK", counts, "celkem", sum(counts.values()), "level2", lv2)

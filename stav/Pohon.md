# Pohon (motor, chlazení, palivo a sání, zapalování a elektrika, spojka a převodovka, výfuk) – úroveň L2

Skript `scripts/Pohon_L2.py` → `parts/Pohon_L2.blend` (106 objektů, z toho 22 na L2), náhledy
`renders/Pohon_L2.png` (celek), `renders/Pohon_L2_motorovy_prostor.png` (zepředu zprava) a
`renders/Pohon_L2_zleva.png` (zepředu zleva). Předchozí úroveň `Pohon_L1` zůstává pro srovnání.
Reference: `reference/Pohon.csv`; měření před `mereni/Pohon_L1/`, po `mereni/Pohon_L2/`.
Stav k 2026-12-12.

**Co znamená L2 v této skupině.** Díl je na L2, když jeho velikost nebo místo určuje zdroj
(číslo z katalogu, nebo věta z návodu typu „snímač je v termostatové skříni pod vzduchovým
filtrem“). Číselnou referenci v `reference/Pohon.csv` mají jen díly se zdrojem v milimetrech;
u ostatních L2 dílů zdroj určuje stranu a sousedy, přesná poloha v rámci toho je odhad
(v Blenderu `source` končí „presna poloha odhad“). Všechny polohy stále čekají na fotky
motorového prostoru.

Uspořádání: motor napříč před přední nápravou, výfuk vpředu (k chladiči), sání vzadu
(k přepážce), rozvodový řemen i řemen alternátoru vpravo (−Y), spojka a převodovka vlevo (+Y).
Osa klikového hřídele X = 0,20, Z = 0,38 – **nezměněna** (rozhraní s Podvozkem).

Ovládací prvky řidiče (pedály, řadicí páka, OBD zásuvka) patří Interiéru (`Karoserie_L*.py`);
pohon na ně navazuje lankem spojky, táhlem řazení a K-Line.

Barvy: každý systém má svou barvu (`common.SYSTEMS`); navíc **tyrkysové** = snímače, relé a
diagnostika, **černé** = hadice a pryž, **bílé** = kabely VN, **červený kroužek** = svar na rezonátoru.

## Souhrn měření

| Systém | dílů | s číselnou referencí | na L2 | rozměry OK před → po | průměr \|odchylka\| před → po |
| --- | --- | --- | --- | --- | --- |
| Motor | 19 | 1 | 3 | 1/1 → 1/1 | 0,0 % → 0,0 % |
| Chlazení | 10 | 1 | 3 | 1/3 → 3/3 | 5,1 % → 0,0 % |
| Palivo a sání | 21 | 0 | 4 | – | – |
| Zapalování a elektrika | 25 | 1 | 11 | 3/3 → 3/3 | 0,3 % → 0,0 % |
| Spojka a převodovka | 13 | 1 | 1 | 0/2 (díl chyběl) → 2/2 | – → 0,0 % |
| Výfuk | 18 | 0 | 0 | – | – |

Měřené rozměry: výška bloku nad osou kliky, jádro chladiče (3 rozměry), baterie (3), průměr
lamely (2). Nádrž nemá rozměrovou referenci, jen objem: model **42,8 l** (L1 ~33 l), zdroj 43 l;
skript objem vypisuje při každém běhu.

## Motor (19 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Blok válců | **L2** (výška) | výška osa kliky → deska 194,8 mm = 197,1 − 2,3 ([ZR](https://www.zr.ru/content/articles/11112-vybiraj/), blok 2112 = 2111 podle [vazbook](https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya)); vrtání 82, rozteč 89 | zmax 574,8 → 574,8 mm (0,2 mm) | délka a šířka bloku odhad; kvádr bez žeber |
| Hlava válců, kryt vaček, 4 studny svíček | L1 | odhad | – | tvar víka, vačky; svíčka AU17DVRM jen v poznámce |
| Olejová vana | L1 | odhad | přední hrana zkrácena o 30 mm (X 310 → 280), aby mezi vanou a stabilizátorem z `Podvozek_L2` prošla přední trubka výfuku | výpustný šroub, skutečný obrys |
| Kryt rozvodů, řemenice kliky, setrvačník | L1 | odhad | – | řemen a kola uvnitř |
| Alternátor | **L2** (strana) | 16V: nahoru ho nevyndáš, brání sací potrubí ([ZR](https://www.zr.ru/archive/zr/2002/01/riemont-1)); pravou operu nelze sundat bez řemenu alternátoru ([vazbook](https://www.vazbook.ru/en/10/2112/power/engine/pravaya-opora)) | přesunut **zepředu dozadu pod sání**: střed X 410 → 10 mm, Z 400 → 460 mm | výška a držáky odhad |
| Řemen alternátoru | L1 | odhad | posunut ven z krytu rozvodů na řemenici (Y −390) | – |
| Olejový filtr | **L2** (strana) | nálitek „na levé straně bloku při pohledu od řemenice“ = strana k přepážce ([vazbook](https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya)) | beze změny | výška odhad |
| Měrka oleje | L1 | odhad | – | – |
| Uložení motoru (pravé, levé, „zadní“) | L1 | odhad | – | 16V nemá zadní operu jako 8V: místo ní **spodní tyč motor → příčka** a **horní tyč motor → karoserie** ([vazbook](https://www.vazbook.ru/en/10/2112/power/engine/nizhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v)); objekt `Ulozeni_motoru_zadni` drží jméno a stojí za spodní tyč, horní tyč v modelu chybí (poloha neznámá) |

## Chlazení (10 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Chladič | **L2** | jádro 560 × 340 × 34 mm, hrdla 32 mm, OE 21101301012 ([Nissens 623552](https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/radiator-engine-cooling-623552-nissens/p80768.html)) | dy −20 → 0 mm, dx −4 → 0 mm, dz 0 | boční plastové komory |
| Ventilátor + difuzor | L1 | odhad | – | – |
| Expanzní nádržka | L1, **strana neověřena** | odhad (vpravo vzadu) | – | zdroj stranu neuvádí; drží ji pásek, 3 hadice |
| Skříň termostatu | **L2** (strana) | snímač teploty je v termostatové skříni **pod vzduchovým filtrem** ([vazbook](https://www.vazbook.ru/en/10/2112/power/manage/ustroystvo-sistemy-upravleniya-dvigatelem)) a filtr je vlevo | beze změny | tvar |
| Vodní čerpadlo | **L2** (strana) | v dutině bloku na straně k přepážce, pohon řemenem rozvodů (vazbook, popis motoru) | beze změny | – |
| Horní a dolní hadice | L1 | trasa odhad, průměr podle hrdel 32 mm | trasy pod filtr a nad skříň spojky | hadice k topení a ke škrticí klapce |
| Trubka k čerpadlu, hadice z expanzní nádržky | L1 | odhad trasy | trubka vede nad novou polohou alternátoru | – |

## Palivo a sání (21 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Skříň vzduchového filtru | **L2** (strana) | vlevo: pro výměnu startéru se sundává filtr ([vazbook](https://www.vazbook.ru/en/10/2112/electrics/engine/starter-snyatie-i-ustanovka)), snímač teploty je pod filtrem; 3 pryžové sloupky, zadní na držáku police baterie ([vazbook](https://www.vazbook.ru/en/10/2112/power/fuel/vozdushnyy-filtr-snyatie-i-ustanovka)) | střed X 477 → 250, Y 490 → 260, Z 600 → 678 mm (nad termostat a převodovku, vedle baterie) | rozměr skříně odhad (výšku omezuje kapota) |
| Sací hrdlo, vlnovec | L1 | odhad trasy | přepojeny na novou polohu filtru a MAF | – |
| Škrticí klapka, receiver, 4 sací ramena | L1 | odhad; receiver 2112 hliníkový (vazbook) | – | skutečný tvar 16V receiveru, strana klapky |
| Palivová lišta + 4 vstřikovače | L1 | odhad; vstřikovač 4 otvory (vazbook) | – | konektory |
| Regulátor tlaku paliva | **L2, nový** | u 2112 sedí na rampě, tlak 284–325 kPa ([vazbook](https://www.vazbook.ru/en/10/2112/power/fuel/ustroystvo-sistemy-pitaniya-dvigatelya)) | – | konec rampy odhad; zpětné vedení |
| Palivová nádrž | **L2** (objem) | 43 l, dva ocelové pásy, hrdlo vpravo, poklop čerpadla pod zadním sedákem (vazbook, systém napájení) | objem ~33 → 42,8 l; dx 210 → 275 mm (prodloužena dozadu mezi čepy ramen zadní nápravy, zadní část se schodem nad lanky ruční brzdy) | skutečný tvar nádrže (výkres) |
| Palivové čerpadlo | **L2** (místo) | palivový modul s čidlem hladiny v nádrži, poklop pod zadním sedákem (vazbook) | beze změny | – |
| Palivový filtr | L1 | „ve vedení mezi čerpadlem a rampou“ – místo zdroj neuvádí | – | místo |
| Palivové vedení | L1 | odhad trasy | – | zpětné vedení, odvětrání |
| Plnicí hrdlo + víčko | L1 | pravá strana potvrzena (vazbook), trasa odhad | – | – |

## Zapalování a elektrika (25 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Baterie | **L2** (rozměr, strana odvozená) | 55 Ah ([vazbook](https://www.vazbook.ru/en/10/2112/electrics/device/opisanie-elektrooborudovaniya-avtomobilya)), 242 × 175 × 190 mm ([6CT-55](https://catalog.onliner.by/carbattery/akom/akom6ct55v/reviews)); vlevo vedle filtru, protože filtr má zadní sloupek na držáku police baterie | dx 240 → 242 mm; **přesunuta zprava doleva**: střed Y −488 → +488, X 450 → 289 (za levým světlometem z `Karoserie_L2`) | strana odvozená, ne z fotky; orientace odhad |
| Modul zapalování + 4 kabely VN | L1, **konec hlavy neověřen** | modul je **na hlavě válců**, 3 matice na svornících, pod ozdobným krytem ([autosecret](https://autosecret.net/rukovodstvo-po-remontu/remont-vaz-2110-2111-2112/elektro-vaz-2110-11-12/sistema-vpryska-vaz-2110-11-12/292-modul-zajiganiya-vaz-2112), vazbook) | přesunut ze zadní strany bloku na levý konec hlavy: Z 480 → 650 mm; kabely VN vedou přes víko | který konec hlavy – zdroj neuvádí |
| Snímač klikového hřídele | **L2** (místo) | indukční, v nálitku bloku, čte zuby řemenice 60-2 (vazbook, řídicí systém) | beze změny | konektor jako objekt |
| Snímač vačkového hřídele | **L2** (místo) | Hallův, na hlavě u zadního krytu rozvodů (vazbook) | beze změny | – |
| Lambda sonda (řídicí) | **L2** (místo) | u 2112 dole na přední trubce před katalyzátorem ([vazbook](https://www.vazbook.ru/en/10/2112/power/exhaust/ustroystvo-sistemy-vypuska-otrabotavshih-gazov)) | přesunuta od svodu dolů pod motor: X 470 → 20, Z 360 → 250 mm | – |
| Lambda sonda za katalyzátorem | **L2** | vozy Euro 3 mají druhou sondu za katalyzátorem (vazbook, řídicí systém); vůz je Euro 3 | beze změny | že ji tento vůz skutečně má, potvrdí pohled zespodu |
| Snímač teploty chladicí kapaliny | **L2** (místo) | termistor v termostatové skříni pod vzduchovým filtrem (vazbook) | beze změny | – |
| Snímač polohy škrticí klapky, regulátor volnoběhu | L1 | na tělese klapky (vazbook) | TPS přesunut na čelo klapky (uvolnil vstup hadice) | poloha klapky samotné |
| Snímač průtoku vzduchu (MAF) | **L2** (místo) | filmový, mezi filtrem a klapkou, sundává se se skříní filtru (vazbook); MAP 2112 nemá | přesunut s filtrem: X 370 → 85, Y 470 → 270 mm | – |
| Snímač klepání | **L2** (stěna) | „na přední stěně bloku“ (vazbook, řídicí systém) | přesunut ze zadní stěny na přední: X 80 → 320 mm | mezi kterými válci a výška – odhad |
| Snímač rychlosti | L1 | pohon od kola na skříni diferenciálu (vazbook) | – | místo na skříni |
| Řídicí jednotka (ECU) | **L2** (místo) | pod středovou konzolou, přístup po sundání pravé bočnice ([vazbook](https://www.vazbook.ru/en/10/2112/power/manage/elektronnyy-blok-upravleniya-ebu-zamena)) | beze změny | typ podle štítku (viz níže) |
| Relé a pojistky řídicího systému | **L2, nový** | pod konzolou palubní desky (vazbook, relé a pojistky řídicího systému) | – | hlavní relé, relé čerpadla a ventilátoru jako jednotlivé objekty |
| Imobilizér APS | **L2** (místo) | řídicí jednotka imobilizéru je pod konzolou spolu s ECU (vazbook) | přesunut od sloupku řízení ke konzole: Y 290 → −60, Z 680 → 580 mm | – |
| Konektor imobilizéru, vedení K-Line | L1 | konektor u jednotky (odhad), trasa schematická | K-Line vede OBD zásuvka → konzola → ECU | piny K-Line |
| Pojistková skříň | L1 | odhad (pod deskou vlevo) | – | – |
| Hlavní svazek, svazek ECU | L1 | odhad trasy | hlavní svazek vede k baterii vlevo | větve ke snímačům |
| Startér | L1 | pod vzduchovým filtrem na skříni spojky (vazbook) | – | přední nebo zadní strana skříně |

**Řídicí jednotka a snímače (otázky z L1):**

- **Snímač vzduchu:** hmotnostní filmový **MAF (DMRV)** mezi filtrem a klapkou, žádný MAP (vazbook, řídicí systém).
- **Lambda sondy:** u Euro 2 jedna (vazbook, výfuk); **Euro 3 má dvě**, druhou za katalyzátorem (vazbook, řídicí systém). Vůz je Euro 3 → v modelu dvě, jistotu dá pohled zespodu.
- **ECU:** typ zdroje neurčují. Ruské Euro 2 vozy 2112 měly Januar 5.1/7.2 nebo Bosch M1.5.4, Bosch M7.9.7 přišel později; diagnostický katalog vede pro 1.5 16V Euro 3 jednotku **Bosch MP7.0 E3** (jen výsledek vyhledávání, stránka se nenačetla). Rozhodne štítek na ECU pod pravou bočnicí konzoly.
- **Zapalování:** modul se 4 kabely VN na hlavě válců (ne cívky na svíčkách – ty má až 21124).

## Spojka a převodovka (13 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Skříň spojky | L1 | odhad | – | – |
| Lamela spojky | **L2, nový** | spojka 200 mm, 2112 stejné velikosti jako 2110 ([ZR](https://www.zr.ru/archive/zr/1999/03/zapchasti-1)); 12 sektorů s nanýtovaným obložením ([vazbook](https://www.vazbook.ru/en/10/2112/transmission/clutch/opisanie-konstrukcii-scepleniya)) | díl chyběl → průměr 200 mm | tloušťka odhad; přítlačný talíř a ložisko |
| Skříň převodovky, diferenciál | L1 | odhad; 5 stupňů, 2 hřídele, tři části skříně (vazbook) | – | rozměry |
| Vidlička spojky | L1 | odhad | – | – |
| Lanko spojky | L1 | trasa odhad | poznámka opravena: 2112 má **ruční seřízení** posunem konce bovdenu v držáku, ne samostavění (vazbook) | – |
| Poloosy, klouby | L1 | odhad | – | – |
| Táhlo řazení | L1 | odhad | – | reakční tyč s pryžovým tlumičem |

**Spojka nahoře:** vazbook uvádí, že s opotřebením obložení se pedál spojky zvedá nad podlahu –
typický příznak. První krok je seřízení lanka (dolní konec bovdenu), když nestačí, výměna
lamely, talíře a ložiska.

## Výfuk (18 objektů)

Pořadí podle vazbook: svod → přední (přijímací) trubka s kloubovým spojem (grafitový kroužek, dvě
pružiny) → katalyzátor s tepelným štítem → přídavný tlumič (rezonátor) → koncový tlumič, pevně
spojené ocelovým kroužkem; 4 pryžové polštáře, u koncového tlumiče zesílený. Model tomu odpovídá
(střední trubka mezi katalyzátorem a rezonátorem zůstává z L1). Žádný výfukový díl nemá rozměrovou
referenci, všechny zůstávají na L1. Nejnižší bod výfuku 166 mm nad zemí (limit 149).

| Díl | Úroveň | Podle čeho | Co chybí |
| --- | --- | --- | --- |
| Svod, hrdlo, příruba | L1 | odhad | 4 větve |
| Přední trubka + nálitek lambdy | L1 | odhad trasy: dolů před motorem, přes příčku a stabilizátor z `Podvozek_L2`, za nimi dolů a pod vanou dozadu; nálitek dole u lambdy | pružný spoj jako objekt |
| Katalyzátor + příruby | L1 | odhad | délka a průměr |
| Střední trubky | L1 | odhad trasy | – |
| Rezonátor + **svar** | L1 | odhad | místo svaru |
| Koncový tlumič + koncovka | L1 | odhad | strana koncovky |
| 4 závěsy | L1 | počet podle vazbook, polohy odhad | – |

## Kde hledat časté závady

- **Chcípání v jízdě, kontrolka, v dešti:** `Kabel_VN_1..4`, `Modul_zapalovani`, `Studna_svicky_*`,
  `Snimac_klikoveho_hridele`, `Svazek_ridici_jednotky`, `Regulator_volnobehu`, `Sani_potrubi`
  (prasklý vlnovec), `Snimac_teploty_chladici_kapaliny`, `Palivove_cerpadlo`, `Regulator_tlaku_paliva`
  a nově `Rele_ridiciho_systemu` (relé čerpadla a hlavní relé pod konzolou, levný kandidát). Každý
  má v `poruchy` příznaky.
- **Když Když Když OBD nekomunikuje:** `Vedeni_K_Line` vede přes `Konektor_imobilizeru` u jednotky imobilizéru pod
  konzolou; zkusit diagnostiku i přímo na konektoru ECU.
- **Spojka nahoře:** `Lamela_spojky`, `Lanko_spojky` (seřízení).
- **Rezonátor:** `Rezonator`, `Rezonator_svar`, závěsy.

## Kolize

Kontrola průnikem ploch (BVH) proti `parts/Karoserie_L2.blend` a `parts/Podvozek_L2.blend` (dříve i
proti L1 verzím). S cizími díly zbývají jen záměrné dotyky: lanko spojky na pedálu, táhlo řazení na
řadicí páce, K-Line na zásuvce OBD, svazky a lanko spojky v přepážce. Vnější klouby poloos se
těhlic z `Podvozek_L2` nedotýkají (mezera ~2 mm). Uvnitř skupiny zbývají dotyky
spojů (hadice na hrdlech, kabely na svíčkách, řemen na řemenici, regulátor na rampě).

Vyřešeno uvnitř skupiny:
- Prodloužená nádrž by zasáhla lanka ruční brzdy a zadní brzdové trubky (`Podvozek_L1`, Z 0,19–0,24
  u X −1,9 až −2,05): zadní prodloužení nádrže začíná až nad Z 0,245.
- Baterie a vzduchový filtr by zasáhly levý světlomet z `Karoserie_L2` (X 0,417–0,665, Y 0,288–0,599,
  Z 0,631–0,784): baterie stojí za ním (X 0,168–0,410), filtr vedle baterie (X 0,13–0,37, Y 0,13–0,39),
  sací hrdlo míjí světlomet zevnitř (Y do 0,278). Zdroj dává jen sousedství baterie a filtru; podélnou
  polohu za světlometem určuje karoserie, ne zdroj.
- Přední trubka výfuku procházela novou příčkou přední nápravy z `Podvozek_L2` (X 0,385–0,435,
  Z 0,19–0,24): vede přes příčku a stabilizátor, za nimi dolů (vana zkrácena) a pod vanou dozadu.
  Nejnižší bod výfuku zůstává 166 mm.

## Rozhraní – nevyřešené, pro jiné skupiny

- **Horní tyč uložení motoru** (16V) vede z motoru na karoserii a **spodní tyč** na „příčku“. `Podvozek_L2`
  má příčku přední nápravy (`Poperecina_predni_napravy`, X 0,385–0,435) – jestli je to ta příčka, zdroj
  neříká; `Ulozeni_motoru_zadni` (stojí za spodní tyč) k ní zatím nevede. Konzola pro horní tyč na
  karoserii chybí.
- **Osa kliky** nezměněna (X 0,20, Z 0,38), nic pro Podvozek.
- **OBD zásuvka** (`Interier`): vazbook ji dává dole na palubní desku na straně řidiče; model ji má
  u středu (Y 0,17) – odhad, jen upozornění.
- Tvar nádrže závisí na skutečném tvaru zadní podlahy (`Karoserie`) a vedení lanek ruční brzdy
  (`Podvozek`); obojí je odhad.

## Bez reference

Díly, ke kterým jsem nenašel zdroj (zůstávají L1): hlava válců, kryt vaček, studny svíček, olejová
vana, kryt rozvodů, řemenice, setrvačník, měrka, všechna tři uložení (poloha), ventilátor a difuzor,
expanzní nádržka (strana), škrticí klapka (strana), receiver a sací ramena (tvar), palivová lišta a
vstřikovače (poloha), palivový filtr (místo), palivové vedení, plnicí hrdlo (trasa), modul
zapalování (konec hlavy), TPS, regulátor volnoběhu, snímač rychlosti, konektor imobilizéru, K-Line
(trasa), pojistková skříň, svazky, startér, skříň spojky, převodovka, diferenciál, vidlička, lanko
spojky (trasa), poloosy a klouby, táhlo řazení, celý výfuk (délky a průměry svodu, trubek,
katalyzátoru, rezonátoru i tlumiče – katalogy rozměry neuvádějí nebo nešly načíst).

## Co dodělat na L3

1. Fotky motorového prostoru: potvrdit baterii a filtr vlevo, stranu expanzní nádržky,
   konec hlavy s modulem zapalování, stranu škrticí klapky.
2. Pohled zespodu: druhá lambda za katalyzátorem, místo svaru na rezonátoru, strana koncovky,
   palivový filtr.
3. Štítek ECU (typ a číslo) a schéma konektoru imobilizéru – piny K-Line.
4. Konektory snímačů jako samostatné objekty (klika, teplota, TPS, regulátor volnoběhu, MAF,
   vstřikovače, čerpadlo pod sedákem) – kvůli vlhkosti v dešti.
5. Spojka: přítlačný talíř, vypínací ložisko, držák bovdenu se seřízením.
6. Tvar 16V receiveru a sacích ramen, svod se 4 větvemi, kloubový spoj přední trubky.
7. Horní a spodní tyč uložení motoru (s konzolami od Karoserie/Podvozku).
8. Rozměry výfukových dílů z katalogu (Polmo, Bosal, TMK) podle čísel dílů.
9. Skutečný tvar nádrže podle výkresu.

## Zdroje

| Zdroj | Co z něj |
| --- | --- |
| [vazbook – řídicí systém](https://www.vazbook.ru/en/10/2112/power/manage/ustroystvo-sistemy-upravleniya-dvigatelem) | ECU a imobilizér pod konzolou; MAF filmový mezi filtrem a klapkou; druhá lambda u Euro 3; snímač kliky v nálitku bloku (zuby 6°, mezera 18°); snímač vačky u zadního krytu rozvodů; snímač teploty v termostatové skříni pod filtrem; klepání na přední stěně bloku; TPS a regulátor volnoběhu na klapce; OBD dole na desce u řidiče; svíčky AU17DVRM |
| [vazbook – ECU](https://www.vazbook.ru/en/10/2112/power/manage/elektronnyy-blok-upravleniya-ebu-zamena) | ECU pod konzolou, přístup z pravé strany |
| [vazbook – relé a pojistky](https://www.vazbook.ru/en/10/2112/power/manage/rele-i-predohraniteli-sistemy-upravleniya-dvigatelem) | relé a pojistky řídicího systému pod konzolou |
| [vazbook – modul zapalování](https://www.vazbook.ru/en/10/2112/power/manage/modul-zazhiganiya-dvigatelya-2112-1-5i-16v-proverka-i-zamena), [autosecret](https://autosecret.net/rukovodstvo-po-remontu/remont-vaz-2110-2111-2112/elektro-vaz-2110-11-12/sistema-vpryska-vaz-2110-11-12/292-modul-zajiganiya-vaz-2112) | modul na hlavě válců, 3 matice, pod ozdobným krytem |
| [vazbook – napájení](https://www.vazbook.ru/en/10/2112/power/fuel/ustroystvo-sistemy-pitaniya-dvigatelya) | nádrž 43 l na dvou pásech, hrdlo vpravo, modul čerpadla s poklopem pod zadním sedákem, regulátor tlaku na rampě (2112), tlak 284–325 kPa |
| [vazbook – vzduchový filtr](https://www.vazbook.ru/en/10/2112/power/fuel/vozdushnyy-filtr-snyatie-i-ustanovka), [vazbook – startér](https://www.vazbook.ru/en/10/2112/electrics/engine/starter-snyatie-i-ustanovka) | filtr na 3 sloupcích, zadní na držáku police baterie; pro startér sundat filtr |
| [vazbook – popis motoru](https://www.vazbook.ru/en/10/2112/power/engine/opsanie-konstrukcii-dvigatelya) | olejový filtr a vodní čerpadlo na straně k přepážce, blok 2112 = 2111, vrtání 82 |
| [vazbook – pravá opera](https://www.vazbook.ru/en/10/2112/power/engine/pravaya-opora), [spodní tyč](https://www.vazbook.ru/en/10/2112/power/engine/nizhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v) | pravá opera u řemenu alternátoru; 16V má spodní a horní tyč místo zadní opery |
| [vazbook – výfuk](https://www.vazbook.ru/en/10/2112/power/exhaust/ustroystvo-sistemy-vypuska-otrabotavshih-gazov) | pořadí dílů, lambda 2112 dole na přední trubce, 4 polštáře, kloubový spoj |
| [vazbook – spojka](https://www.vazbook.ru/en/10/2112/transmission/clutch/opisanie-konstrukcii-scepleniya), [převodovka](https://www.vazbook.ru/en/10/2112/transmission/gearbox/ustroystvo-korobki-peredach) | lamela 12 sektorů, ruční seřízení lanka, pedál se s opotřebením zvedá; převodovka 5 st., snímač rychlosti od diferenciálu |
| [vazbook – elektrovýbava](https://www.vazbook.ru/en/10/2112/electrics/device/opisanie-elektrooborudovaniya-avtomobilya), [alternátor](https://www.vazbook.ru/en/10/2112/electrics/engine/opisanie-konstrukcii-generatora) | baterie 55 Ah; alternátor 9402.3701, 80–90 A |
| [ZR – výška bloku](https://www.zr.ru/content/articles/11112-vybiraj/) | blok 21114 197,1 mm od osy ložisek, o 2,3 mm vyšší než 2111 |
| [ZR – alternátor 16V](https://www.zr.ru/archive/zr/2002/01/riemont-1) | u 16V brání sací potrubí vyndat alternátor nahoru |
| [ZR – spojka](https://www.zr.ru/archive/zr/1999/03/zapchasti-1) | spojka 2112 stejné velikosti jako 2110, 200 mm |
| [Nissens 623552](https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/radiator-engine-cooling-623552-nissens/p80768.html) | jádro chladiče 560 × 340 × 34 mm, hrdla 32 mm |
| [AKOM 6CT-55](https://catalog.onliner.by/carbattery/akom/akom6ct55v/reviews) | baterie 55 Ah 242 × 175 × 190 mm |

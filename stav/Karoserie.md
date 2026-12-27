# Karoserie, skla, osvětlení, interiér – stav po dílech

Skript `scripts/Karoserie_L2.py` → `parts/Karoserie_L2.blend`, náhledy
`renders/Karoserie_L2*.png` (3/4 zpředu, bok, předek, zadek, 3/4 zezadu, shora, zespodu,
interiér bez karoserie, pohled řidiče, detail pedálů). Předchozí úroveň `scripts/Karoserie_L1.py` zůstává pro
srovnání. Stav k 2026-12-12.

**Podle čeho:** tovární výkres hlavních rozměrů 2112 (bok s kótami 830 / 2492 / 848 / 4170 /
1435, předek a zadek s kótami 1410 / 1676 / 1380 / 1875), přetištěný na vazbook.ru:
[bok](https://www.vazbook.ru/img/vaz_2110/1942.webp),
[předek a zadek](https://www.vazbook.ru/img/vaz_2110/1943.webp). Polohy dílů jsou z obrázku
odměřené v měřítku 6.034 mm/px (rozvor 2492 mm = 413 px, osa přední nápravy px 134.5, zem
px 243); měřítko svisle i vodorovně sedí (pneumatika vychází 579 mm, výška 1435). Obrázek je
malý, takže odměřené hodnoty platí zhruba ±20 mm. Dále průměr volantu 380 mm
([Za rulem 2000/09](https://www.zr.ru/archive/zr/2000/09/profilaktika)) a rozměr čelního skla
1428 × 862 mm (katalog BOR 4029070, výpis autopiter.ru). Každá referenční hodnota a její
výpočet je v `reference/Karoserie.csv`; měření v `mereni/Karoserie_L1/` (před) a
`mereni/Karoserie_L2/` (po).

**Pozor při čtení „OK“:** většina referencí je odměřená z jednoho obrázku a model je podle
nich postavený, takže shoda ukazuje, že model sedí na výkres, ne že je výkres přesný.
Nezávislé jsou jen kóty výkresu, průměr volantu a rozměr skla.

Auto je modelované vodorovně v továrním stavu; zvednutý zadek není
ve sklonu karoserie (chybí údaj, o kolik).

## Souhrn měření (L1 → L2)

| Systém | dílů | s referencí | L2 dílů | rozměrů OK | průměr \|rozdíl\| % |
| --- | --- | --- | --- | --- | --- |
| Karoserie | 30 → 34 | 17 (+ celá kolekce) | 19 | 20/49 → 49/49 | 6.7 → 0.2 |
| Skla | 8 | 8 | 8 | 9/27 → 27/27 | 4.4 → 0.3 |
| Osvětlení | 12 | 8 | 8 | 4/26 → 26/26 | 25.0 → 0.7 |
| Interiér | 22 → 23 | 4 | 4 | 2/10 (3 chyběly) → 10/10 | 7.6 → 0.7 |

Rozdíl = model − reference v mm, „před → po“. Díl bez rozdílu nemá referenci.

## Karoserie (34 objektů)

| díl | úroveň | podle čeho | rozdíl před → po (mm) | co chybí |
| --- | --- | --- | --- | --- |
| celá kolekce `@Karoserie` | – | výkres | dx 0 → 0, xmax −10 → 0, xmin −10 → 0, zmax +20 → +2, dy (přes zrcátka 1875) +125 → 0 | – |
| Podlaha_predni | L1 | odhad (rozhraní) | – | prolisy, výztuhy; plech 10 mm Z 0.242 … 0.252 (v L1 0.19 … 0.22), aby nic nečouhalo pod prahy |
| Podlaha_zadni_a_kufr | L1 | odhad (rozhraní) | – | jamka rezervy; schod X −1.74 a otvor hrdla beze změny; konec kufru zaoblen podle zádi (v L1 trčel za zadní roh) |
| Tunel | L1 | odhad (rozhraní) | – | vnitřek Y ±0.155 a strop 0.38 beze změny; stěny začínají u nové podlahy (Z 0.242) |
| Stena_motoroveho_prostoru | L1 | odhad | – | otvor r 35 mm pro mezihřídel řízení (průsečík osy mezihřídele z Podvozek_L2 s rovinou stěny, X −0.497, Y 0.367, Z 0.630); spodek od Z 0.242; ostatní průchodky chybí |
| Pruchodka_rizeni (nový) | L1 | poloha z osy mezihřídele, rozměr odhad | – | pryžová průchodka v otvoru stěny |
| Vyztuha_torpeda (nový) | L1 | viditelná hrana mřížky z výkresu, jinak odhad | – | vodní kanál a jeho odtoky, uchycení stěračů |
| Podelnik_predni_L/P | L1 | odhad | – | skutečný průřez; přední část Z 0.31 … 0.40 (nečouhá pod nárazník), zadní od Z 0.242 |
| Vez_tlumice_predni_L/P (nový) | L1 | horní opěra vzpěry z Podvozek_L2 (střed X −0.01, Y ±0.5485, vršek Z 0.866) | – | miska r 0.10 m od Z 0.70, deska na opěře s otvorem pro pístnici; zbytek vnitřního blatníku chybí |
| Prah_L/P | L2 | výkres (spodní hrana Z 0.241) | zmin −51 → 0 | uzavřený profil se zvedákovými body |
| Strecha | L2 | výkres (přední hrana, konec, výška) | xmax −290 → +15, xmin −250 → 0, zmax 0 → 0 | prolisy, okapy |
| Ram_bocni_L/P | L2 | výkres (okna, hrany skel) | – (poloha odvozena z oken) | jeden plech na ploše nad okenní linií: sloupek A podél boční hrany čelního skla, okapová hrana pod hranou střechy, B, C, D podél hrany zadního skla; otvory pro rámečky dveří a boční okénko; profily sloupků chybí |
| Blatnik_predni_L/P | L2 | výkres (spára dveří, ramenní linie) | xmin −45 → −5 | bok se vpředu stáčí do půdorysné linie světlometů a sahá ke směrovce, dolů k nárazníku a k prahu; lem podběhu, prolis chybí |
| Bocnice_zadni_L/P | L2 | výkres (spára dveří, okenní linie) | xmax −32 → −12 | otvor dvířek a hrdla zachován; přidán horní lem k bočnímu rámu a roh nad zadní svítilnou až k pátým dveřím |
| Dvirka_nadrze | L1 | poloha podle Pohon (výkres ukazuje jen levý bok) | – | teď lícují s bočnicí (v L1 1.5 cm venku) |
| Podbeh_zadni_vnitrni_L/P | L1 | odhad (rozhraní) | – | beze změny (věže pružin) |
| Dvere_predni_L/P | L2 | výkres (spáry, spodní hrana, rám okna) | xmax −59 → 0, xmin −68 → −3, zmin +4 → 0, zmax +10 → +3 | rámeček okna leží v ploše boku (dřív rovné lišty); panty, zámek, čalounění, stahovačka |
| Dvere_zadni_L/P | L2 | výkres | xmax +3 → 0, xmin −36 → −11, zmin +4 → 0, zmax +20 → +3 | totéž; spodní zadní roh vyříznut podle podběhu |
| Kapota | L2 | výkres (přední a zadní hrana) | xmax +97 → 0, zmax −83 → 0 | prolis, zámek |
| Mrizka_chladice | L1 | odhad (předek výkresu) | – | tvar mřížky |
| Dvere_pate | L2 | výkres (bok + zadek): spodní panel, spoiler, rám skla | dy +249 → −12, zmax +44 → −1, xmin −68 → −13 | spoiler jde přes celou šířku rámu (Y ±0.60), sedí na skle a na spodním panelu; rám skla v rovině skla až ke sloupkům D; panty, vzpěry, zámek, svazek chybí |
| Zadni_celo | L1 | výška podle výkresu, jinak odhad | – | – |
| Naraznik_predni | L2 | výkres (nos 0.83, šířka 1676, spodek 0.31) | dy −26 → +5, xmax −10 → 0, zmin −100 → 0 | boky lícují s blatníkem až k podběhu (vyříznut r 0.37), horní plocha až ke světlometům a masce; výztuha, mřížka a mlhovky ve spodku chybí |
| Naraznik_zadni | L2 | výkres | dy −26 → 0, xmin −10 → 0, zmin −85 → 0 | prohlubeň pro SPZ |
| Zrcatko_L/P | L2 | výkres (šířka přes zrcátka 1875) | ymax +63 → 0, xmin +125 → +5, zmin −20 → 0, zmax −30 → 0 | sklíčko, mechanismus |

Panely jsou teď tenké skořepiny (4 mm, kapota 12 mm) na zakřivené ploše: bok je v řezu
mírně soudkovitý, v půdorysu se zaobluje do předku a zádi, nad okenní linií se zužuje
(tumblehome), střecha a kapota jsou prohnuté podélně i příčně, nárazníky a zadní světla
obtáčejí rohy.

Dvě reference pátých dveří (`zmax`, `xmin`) jsem po prvním měření opravil: původně mířily na
horní a zadní hranu spoileru, ale páté dveře sahají až ke střeše a jejich spodní panel do
roviny zadních světel. Sloupec „před“ už počítá s opravenými řádky.

## Opravy tvaru po kontrole náhledů (2026-12-12)

Rozměry seděly, ale náhledy ukázaly tvarové vady. Opraveno a zkontrolováno na pohledech 3/4
zpředu, z boku, shora a 3/4 zezadu (`renders/Karoserie_L2*.png`) a znovu změřeno (112/112 OK):

1. Sloupky, okapové lišty a rámečky dveří už nejsou rovné desky nad střechou: `Ram_bocni_*`
   je jeden tenký plech na ploše nad okenní linií s otvory, rámečky dveří leží ve stejné ploše.
   Horní hrana je pod hranou střechy, rohy čelního skla sledují příčné prohnutí střechy.
2. Spoiler pátých dveří je uzavřený profil od skla ke spodnímu panelu přes celou šířku mezi
   sloupky D; rám zadního skla leží v rovině skla. Rohy nad zadními svítilnami jsou zavřené.
3. Přední nárazník: boky lícují s blatníkem, nahoře plocha ke světlometům a masce. Půdorys
   boku vpředu teď sleduje linii světlometů (směrovka i světlomet lícují s blatníkem).
4. Blatník zavírá bok od nárazníku a směrovky po dveře a kapotu; výřez podběhu r 0.37 zůstal.
5. Pod prahy (Z 0.241) nic nečouhá: přední podlaha, tunel, stěna a podélníky začínají
   na Z 0.242, přední část podélníku na Z 0.31; konec kufru je uvnitř zádi.
6. Mezihřídel řízení prochází otvorem ve stěně s průchodkou (`Pruchodka_rizeni`).
7. Věže předních tlumičů (`Vez_tlumice_predni_*`) dosedají na zvednuté horní opěry
   z Podvozek_L2 (Z 0.815 … 0.866).
8. Konzola horní tyče motoru (16V) **chybí**: vazbook.ru popisuje horní tyč jen jako
   „přišroubovanou ke karoserii“ ([stránka](https://www.vazbook.ru/en/10/2112/power/engine/verhnyaya-shtanga-krepleniya-dvigateley-2112-i-21124-16v)),
   polohu konzoly neuvádí; nic jsem nevymyslel.

**Změna rozhraní:** horní plocha přední podlahy je o 32 mm výš (Z 0.252 místo 0.22). Kontrola
průniků proti Pohon_L2 a Podvozek_L2 nic nového nenašla; pedály a sedadla jsou nad ní.

**Co je pořád vidět špatně:** sloupky nemají profil (jsou to výřezy v jednom plechu);
na rameni nad zadním podběhem je mezi bokem a rámem malý schod zakrytý lemem; spoiler má
profil odměřený z malého obrázku a z boku působí jako ostrá ploutev; přední podélník je
vidět podběhem; vnitřní blatník mezi věží a blatníkem chybí, takže motorový prostor je
z boku pod kapotou otevřený; náhled shora z `common.preview` je ořezaný (auto leží napříč
obrázku).

## Skla (8 objektů)

| díl | úroveň | podle čeho | rozdíl před → po (mm) | co chybí |
| --- | --- | --- | --- | --- |
| Sklo_celni | L2 | výkres + katalog 1428 × 862 | dy +12 → −18, dz +23 → −10, xmin −274 → −18, zmax −25 → −3 | prohnutí i podélně; spodek zajíždí pod mřížku torpéda |
| Sklo_zadni | L2 | výkres | zmax −5 → −5, zmin −90 → −6, dy +220 → 0 | topná vlákna |
| Sklo_dveri_predni_L/P | L2 | výkres | zmin −32 → −2, zmax −20 → +6, xmin −57 → −2 | – |
| Sklo_dveri_zadni_L/P | L2 | výkres | xmax −26 → −1, xmin +14 → 0, zmax −7 → 0 | – |
| Sklo_bocni_zadni_L/P | L2 | výkres (trojúhelník) | xmax −174 → 0, xmin −40 → 0, zmin −60 → 0, zmax +29 → 0 | – |

## Osvětlení (12 objektů)

| díl | úroveň | podle čeho | rozdíl před → po (mm) | co chybí |
| --- | --- | --- | --- | --- |
| Svetlomet_L/P | L2 | výkres (bok + předek) | zmin −71 → 0, zmax −104 → 0, xmax +69 → −16, ymin +32 → 0, ymax +121 → 0 | reflektor, žárovka H4, konektor |
| Smerovka_predni_L/P | L2 | výkres | ymax +45 → 0, xmin +166 → −11 | – |
| Opakovac_smerovky_L/P | L2 | výkres | cx +656 → 0, cz −126 → 0 (byl před kolem, je za ním) | – |
| Svetlo_zadni_L/P | L2 | výkres | zmin +11 → 0, zmax +89 → 0, xmin −63 → +19, ymin +13 → −21 | dělení na sekce |
| Korektor_sklonu_L/P | L1 | odhad (poloha i typ) | – | posunut se světlometem nahoru (Z 0.745) |
| Ovladac_korektoru | L1 | odhad | – | – |
| Osvetleni_SPZ | L1 | SPZ je v nárazníku (zadní pohled výkresu), poloha svítilny odhad | – | teď v horní hraně nárazníku (v L1 1 cm za zádí) |

## Interiér (23 objektů)

| díl | úroveň | podle čeho | rozdíl před → po (mm) | co chybí |
| --- | --- | --- | --- | --- |
| Sedadlo_*_oprerka | L2 | výkres (bok a předek) | xmin −248 → −8, zmax +92 → +7, cy ±7 → ±7 | – |
| Sedadlo_*_sedak, _operadlo, _kolejnice | L1 | poloha podle opěrky z výkresu, rozměr odhad | – | sedadla posunuta o 0.20 m dopředu; kolejnice zkráceny na 0.50 m (jinak by zasáhly řídicí jednotku z Pohon) a stojí na zvýšené podlaze (Z 0.275 … 0.395) |
| Zadni_lavice_sedak, _operadlo | L1 | poloha podle zadních opěrek z výkresu | – | sedák X −1.83 … −2.29, opěradlo před věžemi pružin |
| Zadni_lavice_oprerky (nový) | L2 | výkres | chyběl → xmin −15, zmax +2, dy −3 | – |
| Volant | L2 | Za rulem: průměr 380 mm | dy +18 → 0 | poloha středu odhad |
| Palubni_deska | L1 | odhad | – | přední okraj dosedne pod čelní sklo; schránka, konzola, topení |
| Pristrojovy_stit, Sloupek_rizeni, pedály, Paka_rucni_brzdy, Radici_paka, OBD_drzak, OBD_zasuvka | L1 | odhad (rozhraní) | – | beze změny; rozhraní s Pohon/Podvozek |

Místo na nohy vzadu: mezi zadní plochou předního opěradla (ve výšce kolen) a předním
okrajem zadního sedáku je teď asi 0.27 m (v L1 skoro nic).

## Rozhraní s ostatními skupinami (nezměněno, ověřeno)

- Podběhy: přední výřez r 0.37, zadní r 0.335 kolem středu kola; pneumatiky 175/65 R14
  (Y ±0.705 / ±0.690) se s žádným dílem karoserie nedotýkají (kontrola průniků proti
  Pohon_L2 a Podvozek_L2 po opravách tvaru: zbývá jen spoj sloupku řízení s kardanem).
- Tunel, schod X −1.74, otvor plnicího hrdla, věže zadních pružin, pedály (spojka Y 0.58),
  řadicí páka, páka ruční brzdy (čep X −1.20), sloupek řízení končící v (−0.52, 0.37, 0.64)
  a `OBD_zasuvka` jsou na stejném místě jako v L1. Jediná změna: horní plocha přední podlahy
  Z 0.252 (viz Opravy tvaru).

## Konflikty, které jsem nespravoval (patří jiné skupině)

1. Baterie (Pohon) už do levého světlometu nezasahuje (Pohon_L2 ji posunul na X 0.168 … 0.41).
2. **`celek.csv` řádek `@Karoserie dy 1680`** platí pro karoserii bez zrcátek, ale zrcátka jsou
   v kolekci Karoserie, takže kolekce vždy změří 1875 (výkres). Ten řádek bude v souhrnu
   celku pořád odchylka; buď měřit jiný díl (např. `Naraznik_predni dy`), nebo ho změnit na 1875.
3. **Pedály jsou asi příliš vzadu.** Podle opěrek z výkresu jsou sedadla o 0.20 m vpředu proti
   L1; řidič má teď od kyčle k pedálu asi 0.74 m, což je těsné. Pedál brzdy je v ose
   posilovače (Podvozek), proto jsem pedály neposouval.
4. Sloupek řízení se dotýká mezihřídele a kardanu (Řízení) – jde o spoj, ne chybu. Stěna
   motorového prostoru už mezihřídel nezasahuje (otvor s průchodkou).
5. Horní tyč motoru 16V (Pohon) nemá na karoserii konzolu; poloha není ve zdroji (viz výše).

## Bez reference

Podlaha_predni, Podlaha_zadni_a_kufr, Tunel, Stena_motoroveho_prostoru, Vyztuha_torpeda,
Podelnik_predni_L/P, Vez_tlumice_predni_L/P, Pruchodka_rizeni, Podbeh_zadni_vnitrni_L/P, Ram_bocni_L/P (tvar odvozen z oken, vlastní
řádek nemá), Dvirka_nadrze, Mrizka_chladice, Zadni_celo, Korektor_sklonu_L/P,
Ovladac_korektoru, Osvetleni_SPZ, Sedadlo_*_sedak/_operadlo/_kolejnice,
Zadni_lavice_sedak/_operadlo, Palubni_deska, Pristrojovy_stit, Sloupek_rizeni,
Pedalovy_blok, Pedal_spojky/_brzdy/_plynu, Paka_rucni_brzdy, Radici_paka, OBD_drzak,
OBD_zasuvka.

Hledal jsem a nenašel: rozměry interiéru (H-bod, místo na nohy, výška stropu), kontrolní
rozměry karoserie a otvorů z manuálu, rozměr bloku světlometu (jen balení ~510 × 265 ×
190 mm, nepoužito); objem kufru 400 l nejde měřit obálkou.

## Co dodělat na L3

1. Sklon karoserie: změřit výšku podběhů vpředu a vzadu na skutečném autě a naklonit karoserii,
   světla a korektor.
2. Světlomet: reflektor, žárovka H4, konektor, skutečný typ korektoru a seřizovací šrouby
   (manuál vazbook.ru, sekce Electrics → Light).
3. Páté dveře: panty, plynové vzpěry, zámek a svazek kabelů přes pant (častá závada SPZ,
   stěrače a vyhřívání).
4. Dveře: panty, zámky, stahovačky, těsnění jako samostatné díly (zatékání).
5. Palubní deska podle fotky: pojistková skříň, topení, středová konzola; ověřit OBD zásuvku.
6. Interiér podle měření v autě: H-bod řidiče, vzdálenost pedál–sedák, zadní lavice; podle
   toho případně posunout pedály (se skupinou Podvozek).
7. Vodní kanál pod mřížkou torpéda s odtoky (zatékání do kabiny).
8. Prahy a podlaha jako skutečné profily se zvedákovými body (rez).
9. Vnitřní blatník mezi věží tlumiče, podélníkem a blatníkem; konzola horní tyče motoru, až bude zdroj polohy.
10. Profily sloupků A–D a okapové lišty místo výřezů v jednom plechu.

## Místo pro palivovou nádrž (pro skupinu Pohon)

Pod zvýšenou podlahou mezi schodem a čepy zadní nápravy: X −1.97 … −1.755, Y ±0.50,
Z 0.21 … 0.44 (spodní strana podlahy). Hrubě 49 l; pokud tudy vede výfuk a lanka ruční brzdy
v kanálu Y ±0.155 do Z 0.38, zbývá asi 38 l (sedlová nádrž). Odhad; v L2 beze změny.

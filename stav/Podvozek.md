# Podvozek (přední náprava, zadní náprava, brzdy, řízení, kola) – úroveň L2

Skript `scripts/Podvozek_L2.py` → `parts/Podvozek_L2.blend`, náhledy
`renders/Podvozek_L2.png` (zepředu zleva shora), `renders/Podvozek_L2_spodek.png`
(zespodu) a `renders/Podvozek_L2_rucni_brzda.png` (levý zadní buben bez bubnu a kola,
pohled zvenku). Starší `Podvozek_L1` zůstává pro srovnání. Stav k 2026-12-12.

Reference jsou v `reference/Podvozek.csv` (35 rozměrů, každý s URL nebo výpočtem).
Měření: `mereni/Podvozek_L1/` (L1 proti stejným referencím) a `mereni/Podvozek_L2/`.

| Systém | dílů L1 → L2 | dílů s referencí | na L2 | rozměrů OK před → po | průměr \|rozdíl\| před → po |
| --- | --- | --- | --- | --- | --- |
| Kola | 8 → 8 | 3 | 8 | 3/3 → 3/3 | 0,0 → 0,0 % |
| Přední náprava | 33 → 34 | 5 | 5 | 2/5 → 5/5 | 5,4 → 1,0 % |
| Zadní náprava | 24 → 24 | 2 | 7 | 0/2 → 2/2 | 27,4 → 0,0 % |
| Brzdy | 37 → 57 | 13 | 19 | 2/23 → 23/23 | 19,6 → 0,0 % |
| Řízení | 15 → 15 | 2 | 3 | 0/2 → 2/2 | 17,2 → 0,3 % |
| **Celkem** | 117 → 138 | 25 | 42 | 7/35 → 35/35 | 16,2 → 0,2 % |

Shoda „po“ je z velké části dána tím, že L2 je postavené podle těchto čísel; říká jen,
že model odpovídá katalogu. Na skutečném autě není změřené nic.

Nic z podvozku není změřené na skutečném autě. **Díly, které se často kazí, mají vlastnost
`poruchy`**: typické závady a jak se projevují. Nejisté věci jsou označené „možná“ nebo
„odhad“. Úroveň 2 mají jen díly, jejichž rozměr nebo uspořádání potvrdil zdroj; poloha
většiny dílů zůstává odhad podle konstrukce řady 2108–2112.

Barvy: každý systém má svou barvu (`common.SYSTEMS`). Navíc **žlutozelené** jsou
pružiny, **černé** pryž, destičky a obložení, **oranžové** brzdové trubky, **žluté**
lanka ruční brzdy, **modré** pružinky v bubnu, **světle ocelové** páčka, rozpěrná
planka, pístky a žebra čelistí, **šedé** disky kol.

## Zjištěno ze zdrojů

- **Regulátor tlaku zadních brzd je VLEVO** vzadu pod podlahou, na kronštejnu
  karoserie dvěma šrouby ([autosecret.net – text manuálu 2110/2111/2112](https://autosecret.net/tuning/vaz-servis/193-automobil-vaz/vaz-2110-2111-2112/23-2110-2111-2112)).
  Ovládá ho pružná páčka a náušnice ke kronštejnu na **rameni** zadní nápravy
  ([carmanuals.ru 2110](https://carmanuals.ru/vaz/vaz-2110/tormoznaya-sistema/tormoznaya-sistema)).
  Do regulátoru vedou 4 trubky (2 od hlavního válce, 2 k válečkům), z kontrolního
  otvoru se zátkou teče kapalina, když jsou netěsné kroužky ([vazbook 2112](https://www.vazbook.ru/en/10/2112/chassis/brake/regulyator-davleniya-zhidkosti-v-zadnih-tormoznyh-mehanizmah-snyatie)).
- **Pomocný rám vpředu není, ale je příčka** („поперечина передней подвески“): nese
  přední konce podélných vzpěr a dolní táhlo motoru, ke karoserii ji drží 4 šrouby do
  podélníků a 2 přední držáky ([vazbook 2110](https://www.vazbook.ru/en/10/2110/chassis/suspension/poperechina-peredney-podveski-snyatie-ustanovka-zamena)).
  Spodní ramena jsou na karoserii. Nový objekt `Poperecina_predni_napravy` (tvar a
  poloha odhad).
- **Přední kotouč**: pro kola R14 ventilovaný **260 × 20**, výška 41 (Brembo 09.8903.14);
  pro R13 by byl 239 × 20 (09.8894.14) a s jiným držákem třmenu
  ([Brembo, LADA 112 1.5 16V](https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1)).
  L1 měl 239. Auto má pneu R14, takže model má 260 – **na autě ověřit změřením kotouče**.
- **Ruční brzda**: páka → seřizovací táhlo → vyrovnávač → **dvě** lanka → páčka na
  zadní čelisti → rozpěrná planka. Samostavěč je **uvnitř kolového válečku** (rozřezný
  kroužek na pístku), ne zvláštní páka. Správně seřízená ruční brzda drží na **2–4 zuby**
  ([vazbook 2110](https://www.vazbook.ru/en/10/2110/chassis/brake/tormoznaya-sistema-ustroystvo-i-opisanie), carmanuals.ru).
- **Řízení**: mezihřídel je s pastorkem spojená **pryžovou pružnou spojkou**, ne
  kardanem; kardan je až nahoře u sloupku ([vazbook 2110](https://www.vazbook.ru/en/10/2110/chassis/steering/rulevoe-upravlenie-ustroystvo-i-opisanie)).
  Hřeben bez posilovače: 4 otáčky volantu od dorazu k dorazu, proměnný převod
  ([zr.ru](https://www.zr.ru/content/articles/10516-s_oblegchenijem/)).
- **Stabilizátor** je k ramenům připojen tyčkami (vazbook), průměr 18 mm.
- **Zadní rozchod 1380** (Wikipedia); auto.mail.ru uvádí pro 1.5 16V 1370 – rozpor, model
  drží 1380 (rozhraní ostatních skupin).
- **Světlá výška 160 mm** (Wikipedia, auto.mail.ru) – patří celku, ne podvozku; neměřeno.

## Zvýšený zadek

Model je v sériové výšce, jak bylo zadáno. Jak se zadek na 2110–2112 obvykle zvedá:

- **Distanční vložky mezi dolní oko zadního tlumiče a oko na nápravě** (+40 nebo
  +55 mm podle otočení). Na 2108–2112 sedí pružina na tlumiči, takže se zvedne celá
  jednotka tlumič + pružina ([Za rulem 2000/04, VAZ-2111](https://www.zr.ru/archive/zr/2000/04/dovodim-do-uma)).
- Delší pružiny (např. z 2111 nebo Priory) nebo „domky“ / podložky pod pružiny
  (drive2, zkušenosti majitelů – slabší zdroj).

Stejný článek říká, že zvednutí zadku mění tři věci: **seřízení regulátoru brzd**,
**sklon světlometů** (zvednutý zadek nakloní auto čumákem dolů, světla pak míří níž –
srovnat korektorem nebo seřízením světlometů) a **záklon předních kol**
(auto pak hůř drží směr; vrací se podložkami u vzpěr).

## Kola (8 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Pneu ×4 (`Pneu_PL` …) | L2 | 175/65 R14 (rozměr vozu), poloha = ½ rozchodu 1410/1380 (Wikipedia) | cy 0 → 0 mm | dezén, nápisy |
| Ocelový disk ×4 (`Disk_kola_PL` …) | L2 | 14×5 ET35, 4×98, DIA 58,6, šroub M12×1,25 ([tirewheelguide](https://tirewheelguide.com/sizes/vaz/2112/2002/)) | (dosedací plocha přes přírubu náboje) | **nově prolisovaný střed** (montážní plocha zapuštěná, aby se vešel třmen); tvar prolisu, ventilek a šrouby kol odhad/chybí |

## Přední náprava (34 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Pružina ×2 | L2 | 2112-2902712: volná 392, Ø 152, drát 13,25 ([spareto TRW JCS731](https://spareto.com/products/trw-coil-spring/jcs731)); pod 325 kgf ≥ 201 mm (zr.ru) | Ø −1 → 0 mm | počet závitů; v autě stlačená na ~218 mm (odhad) |
| Pouzdro stojky, pístnice, miska ×2 | L1 | uspořádání vazbook | — | délka stojky bez zdroje. **Posunuto**: osa stojky dole o 25 mm dovnitř (pouzdro jinak sedělo v pneu), miska pružiny nad pneu (z 0,60), horní opora výš (z ≈ 0,83–0,86). Záklon v modelu není |
| Horní opora ×2 | L1 | vazbook: 3 matice ke karoserii | — | ložisko, matice |
| Těhlice ×2 | L1 | vazbook: 2 šrouby ke stojce, horní výstředný = odklon | — | kvádr; zúžen (y 0,632–0,675), aby nekolidoval s vnějším kloubem poloosy (Pohon) – mezi stojkou a těhlicí je teď viditelná mezera |
| Náboj ×2 | L1 | vazbook: dvouřadé ložisko, 2 pojistné kroužky | — | ložisko, matice |
| Příruba náboje ×2 | L2 | dosedací plocha = 1410/2 + ET35 | ymax −5 → 0 mm | — |
| Otočná páka, kulový čep ×2 | L1 | vazbook | — | tvar |
| Spodní rameno, kronštejn ×2 | L1 | odhad | — | silentblok, výlisek |
| Podélná vzpěra ×2 | L1 | vazbook: vzadu silentblok, vpředu podušky v příčce, záklon podložkami | — | podložky; přední konec přesunut do příčky (x 0,40) |
| Kronštejn vzpěry ×2 | L1 | vazbook (oko příčky) | — | — |
| **Příčka přední nápravy** (`Poperecina_predni_napravy`, nová) | L1 | vazbook: existuje, co nese, jak je přišroubovaná | — | rozměry a tvar bez zdroje |
| Stabilizátor | L2 | Ø 18 ([drive2](https://www.drive2.ru/o/b/745455415688453154/)); tyčky k ramenům (vazbook) | Ø +4,5 → −0,9 mm | trasa odhad, posunut dozadu za příčku (x ≤ 0,37) |
| Tyčka stabilizátoru ×2, podušky ×2 | L1 | vazbook (tyčky potvrzeny) | — | — |

## Zadní náprava (24 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Pružina ×2 | L2 | volná 420, Ø 108, drát 11 ([spareto KYB RA5649](https://spareto.com/products/kyb-coil-spring/ra5649)); pod 325 kgf ≥ 233 mm | Ø +29,6 → 0 mm | počet závitů; zvednutí zadku |
| Tlumič + pístnice ×2 | L2 | 2110-2915004: délka 374–590, těleso 35, pístnice 15,8, nahoře čep, dole oko ([spareto Monroe 26529](https://spareto.com/products/monroe-shock-absorber/26529)) | délka oko–čep v modelu 471 (v rozsahu) | sklon tlumiče (v modelu svislý v podélném směru) |
| Podélné rameno ×2 | L1 | odhad | — | konec ramene posunut dovnitř (y 0,59), aby nekolidoval s pneu; příruba zesílena |
| Příruba ramene, čep náboje ×2 | L1 | odhad | — | ložisko a matice |
| Silentblok, kronštejn ramene ×2 | L1 | odhad | — | — |
| Zkrutná příčka | L1 | odhad | — | profil; nádrž (Pohon L2) končí 33 mm před ní |
| Horní uložení, miska, držák tlumiče ×2 | L1 | odhad | — | — |
| Kronštejn regulátoru (`Kronstejn_regulatoru_na_pricce`) | L2 | carmanuals: náušnice ke kronštejnu **ramene** | — | objekt přesunut z příčky na levé rameno, název ponechán |

## Brzdy (57 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Přední kotouč ×2 | L2 | 260 × 20, výška 41, min. 18, ventilovaný (Brembo 09.8903.14) | Ø −21 → 0, výška +19 → 0 mm | **nově 32 žeber** mezi dvěma třecími mezikružími; R13/R14 ověřit na autě |
| Destičky ×4 | L2 | 104 × 62 × 17, akustický indikátor (Brembo P 41 004) | tl. −7 → 0 mm | — |
| Třmen, držák ×2 | L1 | Lucas, 1 píst 48 mm (Brembo F 41 004) | — | píst a vodicí čepy nejsou zvlášť; poloha za osou odhad |
| Přední hadice ×2 | L1 | délka 285 (Brembo T 41 005) | — | trasa odhad |
| Zadní buben ×2 | L2 | vnitřní 200 (max. 201,5), třecí plocha 50, vnější 256, výška 67,5 ([spareto A.B.S. 2442-S](https://spareto.com/products/ab-s-brake-drum/2442-s), Brembo 14.7079.10) | Ø −26 → 0, výška +27,5 → 0 mm | žebrování |
| Čelisti ×4 | L2 | 200 × 41 ([spareto ATE](https://spareto.com/products/ate-brake-shoe-set/03-0137-0231-2)) | šířka −3 → 0 mm | **opraveno uspořádání**: v L1 byly čelisti nahoře a dole, správně jsou vpředu a vzadu (váleček nahoře, opěra dole); nově s žebrem |
| Kolový váleček ×2 | L2 | píst 20,64 (Brembo A 12 107), samostavěč v pístu | — | — |
| **Pístky válečku se samostavěčem ×4** (nové) | L2 | carmanuals: rozřezný kroužek, vůle 1,25–1,65 mm | — | kroužek uvnitř není kreslen |
| **Páčka ruční brzdy na zadní čelisti ×2** (`Packa_rucni_brzdy_ZL/ZP`, nová) | L1 | vazbook 2110/2115, carmanuals | — | rozměry a strana vůči žebru odhad |
| **Rozpěrná planka ×2** (nová) | L1 | tamtéž | — | rozměry odhad |
| **Horní a dolní stahovací pružina ×4** (nové) | L1 | tamtéž | — | — |
| **Přídržné pružiny ×4, opěra čelistí ×2** (nové) | L1 | vazbook 2115 | — | — |
| **Konec lanka v bubnu ×2** (`Konec_lanka_ZL/ZP`, nový) | L1 | tamtéž | — | poloha průchodky štítem odhad |
| Štít ×2 | L1 | odhad | — | posunut s novou rovinou bubnu |
| Posilovač, nádobka | L1 | vazbook: podtlak ze sání přes zpětný ventil | — | **průměr posilovače bez zdroje** |
| Hlavní válec | L2 | 179 mm, píst 20,6, rozteč šroubů 90 ([spareto A.B.S. 1069](https://spareto.com/products/ab-s-brake-master-cylinder/1069)) | délka −19 → 0 mm | — |
| Trubky (2 dopředu, 2 dozadu, 2 od regulátoru) | L1 | dělení do kříže (vazbook); trasa odhad | — | zadní trubky přeloženy: dolů mezi hřebenem a přepážkou, pod podlahou z = 0,17, pod nádrží a pod příčkou k regulátoru |
| Regulátor tlaku + pružná páčka | L1 | **strana levá ověřena** (autosecret, carmanuals); poloha odhad (x −2,24, za příčkou) | — | seřízení 2,0–2,1 mm je z manuálu 2108 |
| Táhlo, vyrovnávač, 2 lanka | L1 | vazbook: táhlo, vyrovnávač, 2 lanka, 2–4 zuby | — | **délka lanek 2110 bez zdroje** (Za rulem uvádí 1623/1365 mm jen pro jedno lanko 2108); lanka vedena pod nádrží |

### Co ukazuje model mechanismu ruční brzdy

Lanko táhne za dolní oko páčky. Páčka se otočí kolem čepu nahoře v žebru zadní čelisti,
přes rozpěrnou planku tlačí přední čelist a sama tlačí zadní čelist k bubnu. Vratné
pružiny čelisti po uvolnění stáhnou zpět. Zaseknout se nebo selhat může tohle (od
nejčastějšího, podle `poruchy`):

1. **lanko v bovdenu** – hlavně u ramene a v průchodce štítem (ruční nedrží, nebo kolo
   zůstane přibrzděné);
2. **čep páčky v žebru čelisti** nebo vypadlá závlačka;
3. **pístky válečku se samostavěčem** – když zarezlé, čelisti se nedostavují a ruční
   potřebuje stále víc zubů;
4. **seřizovací matice na vyrovnávači** – zarezlá, nejde dotáhnout;
5. prasklé **vratné pružiny** nebo špatně nasazená **rozpěrná planka/páčka** po výměně
   čelistí; mastné obložení od tekoucího válečku.

Rychlý test: kolik zubů páka udělá, než auto drží na kopci. 2–4 je v pořádku;
víc = natažená lanka nebo nedostavené čelisti; páka bez odporu = utržené lanko/táhlo.

## Řízení (15 objektů)

| Díl | Úroveň | Podle čeho | Odchylka před → po | Co chybí |
| --- | --- | --- | --- | --- |
| Skříň hřebene, příchytky ×2, unášeč, měch | L1 | vazbook: 2 pryžové podpěry, 2 třmeny, tyče uprostřed přes silentblok | — | délka skříně a zdvih hřebene bez zdroje |
| Spojovací tyč ×2 | L2 | 430 mm, 2110-3414059 ([spareto A.B.S. 250076](https://spareto.com/products/ab-s-tie-rod-axle-joint/250076)) | +73,9 → −1,3 mm | zda 430 zahrnuje koncovku – pravděpodobně ne |
| Konec tyče, kulový čep ×2 | L1 | vazbook: závitová vložka = sbíhavost | — | délka koncovky odhad |
| Pastorek | L1 | odhad | — | — |
| Mezihřídel, horní kardan | L1 | vazbook | — | — |
| `Kardan_rizeni_dolni` | L2 | vazbook: je to **pryžová pružná spojka** | — | název objektu ponechán kvůli kontinuitě |

## Bez reference

Díly, pro které jsem nenašel zdroj s rozměrem (žádný řádek v `reference/Podvozek.csv`):

- délka přední stojky a vložky tlumiče (OE 2110-2905002), poloha horní opory;
- průměr podtlakového posilovače (2110-3510010);
- délka lanek ruční brzdy 2110 (2110-3508180);
- délka skříně hřebene, délka koncovky spojovací tyče, převod v číslech;
- spodní rameno, těhlice, náboj a ložisko, kulový čep, podušky, příčka (jen existence);
- zadní rameno, příčka, silentbloky, poloha regulátoru (strana ano, souřadnice ne);
- přední a zadní hadice: délky jsou známé (285, 310), ale model měří obálku, ne délku;
- poloosy a klouby patří skupině Pohon.

## Rozhraní a kolize (kontrola proti `Karoserie_L2` a `Pohon_L2`)

- **Příčka přední nápravy × svod výfuku** (`Predni_trubka_kalhoty`, Pohon) – svod prochází
  oblastí x 0,39–0,44, z 0,19–0,24. Neřešeno: poloha příčky je odhad, svod taky.
- **Pohon nemá dolní táhlo motoru k příčce** (vazbook: dolní táhlo pohonné jednotky je
  přišroubované k příčce). Model Pohonu má jen zadní uložení u x ≈ 0.
- **Mezihřídel řízení × stěna motorového prostoru** – skutečná hřídel prochází přepážkou
  (průchodka); stěna je v modelu plná deska. U sloupku (−0,52; 0,37; 0,64) se díly
  dotýkají záměrně.
- **Přední horní opory jsou výš** (z ≈ 0,83–0,86 místo 0,78), aby se pružina 152 mm vešla
  nad pneu – věže tlumičů v Karoserii by měly odpovídat.
- Vnější klouby poloos (Pohon) zasahovaly do těhlice; zúžil jsem těhlici, klouby
  zůstaly.
- Nádrž (Pohon L2) sahá do x −2,03; brzdové trubky a lanka vedou pod ní (z ≤ 0,20).
- Středy kol, rozchody, začátek táhla ruční brzdy (−1,20; 0; 0,36) a konec mezihřídele
  jsou beze změny.

## Co dodělat na L3

1. Změřit na autě: průměr předního kotouče (239/260), zadní rozchod, a čím je zvednutý
   zadek (vložky pod okem tlumiče, nebo pružiny); pak zvednout model a přeseřídit
   pružnou páčku regulátoru.
2. Fotka zespodu: poloha regulátoru, příčky, nádrže, vedení trubek a lanek.
3. Tvar výlisků: spodní rameno, těhlice s ušima, příčka, zadní rameno s výztuhou.
4. Ruční brzda: skutečné rozměry páčky a planky, strana páčky vůči žebru, průchodka
   lanka; postup seřízení s maticemi na vyrovnávači.
5. Třmen s pístem a vodicími čepy, šrouby kol, ventilek, matice nábojů a ložiska.
6. Záklon stojky a sklon zadních tlumičů podle výkresu.

# Lada 2112 – 3D model: co je nakreslené, podle čeho a jak kvalitně

Model konkrétního auta: VAZ 2112, 5dveřový hatchback, 2002, motor 1.5 16V,
Euro 3, bez klimatizace a posilovače řízení, pneu 175/65 R14.
Účel: naučit se, co kde v autě je a co se na tom může pokazit.

## Jak to funguje

- Postup rozděl a panuj: úroveň 0 = celé auto v blocích; každá další úroveň
  zpřesní jeden díl a nahradí ho v sestavě.
- Každá skupina má vlastní skript `scripts/<Skupina>_L<n>.py`, ten vyrobí
  `parts/<Skupina>_L<n>.blend` a náhled v `renders/`.
- `scripts/assemble.py` složí `lada2112.blend`: za každý systém vezme
  soubor s nejvyšší úrovní. Starší úrovně zůstávají pro srovnání.
- Každý objekt nese vlastnosti `system`, `level`, `source`, `note` a u
  klíčových dílů `poruchy` (v Blenderu: Object Properties → Custom Properties).
- Souřadnice: metry, X dopředu, Y doleva, Z nahoru, počátek na zemi pod
  středem přední nápravy (`scripts/common.py`).
- Spuštění (PowerShell):
  `& "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python scripts\assemble.py`

## Stupnice kvality

| Úroveň | Co znamená |
| --- | --- |
| L0 | hrubý blok nebo válec na přibližném místě; jen „kde to je“ |
| L1 | správný obrys a rozměr dílu, rozdělený na hlavní poddíly |
| L2 | tvar odpovídá skutečnému dílu podle fotek nebo výkresu, viditelné hlavní prvky |
| L3 | detail: šrouby, konektory, hadice, přípojky; použitelné k opravě |
| L4 | podle změřeného skutečného auta |

## Přehled po systémech

Měření: `scripts/measure.py` porovná rozměry a polohy dílů v `lada2112.blend` s `reference/*.csv` (každý řádek má odkaz na zdroj) a zapíše `mereni/SOUHRN.md`. „OK“ znamená v toleranci (výchozí 5 %, min. 5 mm). Výchozí stav L1 je v `mereni/L1_vychozi/` a po skupinách v `mereni/<Skupina>_L1/`.

| Systém | Úroveň | Podle čeho | Kvalita / co chybí | Detail |
| --- | --- | --- | --- | --- |
| Karoserie | L2 (31 dílů, 19 na L2) | tovární kótovaný výkres 2112 (vazbook.ru) | zakřivené plechové panely, blatníky, věže tlumičů, průchodka řízení; sloupky jsou výřezy v jednom plechu, chybí vnitřní blatník, prahy pod dveřmi hranaté, spoiler ostrý | [Karoserie](stav/Karoserie.md) |
| Skla | L2 (8, všechna na L2) | výkres, čelní sklo 1428×862 z katalogu | sklony a velikosti podle výkresu | [Karoserie](stav/Karoserie.md) |
| Osvětlení | L2 (12, 8 na L2) | výkres | světlomety o ~0,1 m výš, opakovače směrovek správně za předním kolem; velikost světlometu bez zdroje | [Karoserie](stav/Karoserie.md) |
| Interiér | L1–L2 (23, 4 na L2) | výkres (opěrky), volant Ø380 | sedadla o 0,2 m dopředu, vzadu 0,27 m na kolena; pedály asi příliš vzadu, H-bod bez zdroje | [Karoserie](stav/Karoserie.md) |
| Motor | L1–L2 (19, 3 na L2) | manuál (vazbook) | rozměry bloku, hlavy a vany odhad | [Pohon](stav/Pohon.md) |
| Chlazení | L1–L2 (10, 3 na L2) | katalog chladiče 560×340×34 | strana expanzní nádobky neověřena | [Pohon](stav/Pohon.md) |
| Palivo a sání | L1–L2 (21, 4 na L2) | manuál, objem nádrže 43 l | nádrž 42,8 l (tvar odhad), MAF (ne MAP), regulátor tlaku paliva | [Pohon](stav/Pohon.md) |
| Zapalování a elektrika | L2 z velké části (25, 11 na L2) | manuál | baterie a vzduchový filtr vlevo, modul na hlavě (konec neověřen), dvě lambdy (Euro 3), ECU pod středovou konzolí, imobilizér u ECU; typ ECU určí štítek | [Pohon](stav/Pohon.md) |
| Spojka a převodovka | L1–L2 (13, 1 na L2) | manuál | přidána lamela; lanko se seřizuje ručně (pedál „bere nahoře“ odpovídá opotřebení nebo seřízení) | [Pohon](stav/Pohon.md) |
| Výfuk | L1 (18) | odhad | délky a průměry bez zdroje; nejnižší bod 166 mm nad zemí | [Pohon](stav/Pohon.md) |
| Přední náprava | L1–L2 (34, 5 na L2) | katalogy, manuál | přidána příčka přední nápravy (pomocný rám nemá); délka tlumiče bez zdroje | [Podvozek](stav/Podvozek.md) |
| Zadní náprava | L1–L2 (24, 7 na L2) | katalogy | pružiny Ø108; zvýšení zadku nemodelováno (možnosti popsané ve stav) | [Podvozek](stav/Podvozek.md) |
| Brzdy | L2 z velké části (57, 19 na L2) | Brembo/katalogy, manuál | kotouč 260×20 větraný (pro R14), buben Ø200 uvnitř, celá mechanika ruční brzdy v bubnu, regulátor vlevo; posilovač bez zdroje | [Podvozek](stav/Podvozek.md) |
| Řízení | L1–L2 (15, 3 na L2) | katalogy | tyč 430 mm, dolní spojka pryžová | [Podvozek](stav/Podvozek.md) |
| Kola | L2 (8) | 175/65 R14, 5J×14 ET35, 4×98 | odpovídá | [Podvozek](stav/Podvozek.md) |

**Měření, stav k 2026-12-12:**

| Skupina | rozměrů s referencí | OK na L1 | OK na L2 | průměrná odchylka L1 → L2 |
| --- | --- | --- | --- | --- |
| Karoserie, skla, světla, interiér | 112 | 35 | 112 | 10,6 % → 0,4 % |
| Pohon | 9 | 5 | 9 | 2,3 % → 0,0 % |
| Podvozek | 35 | 7 | 35 | 16,2 % → 0,2 % |
| Celé auto (`mereni/SOUHRN.md`, včetně celkových rozměrů) | 170 | — | 170 | 0,3 % |

Pozor, co měření znamená:
- Model byl stavěn podle stejných referencí, kterými se měří, takže „OK“ znamená, že model odpovídá výkresu nebo katalogu, ne že je ověřený nezávisle.
- Měří se obalová krabice dílu, ne jeho tvar; tvar se kontroluje náhledy v `renders/`.
- Jen 69 z 321 dílů má referenci; ostatní jsou odhad (seznamy „Bez reference“ ve `stav/*.md`).
- Nic není změřené na skutečném autě.

## Kdo co vlastní (hranice mezi skupinami)

- Interiér (`Karoserie_L2.py`): všechno, na co sahá řidič – pedály, řadicí páka, páka ruční brzdy, volant a horní sloupek, OBD zásuvka.
- Řízení (`Podvozek_L2.py`): mezihřídel s klouby od přepážky dolů.
- Pohon: lanko spojky končí na pedálu z interiéru, K-Line začíná v OBD zásuvce z interiéru.
- `assemble.py` hlásí `DUPLICITA`, když stejný díl postaví dvě skupiny.

Sloupec „Detail“ odkazuje na `stav/<Skupina>.md` s rozpisem po dílech.

## Zdroje

| Zdroj | Co z něj | Ověřeno |
| --- | --- | --- |
| [auto.ru – ВАЗ 2112](https://auto.ru/catalog/cars/vaz/2112/specifications/) | rozvor 2492, šířka 1680, výška 1435, délka 4193, přední rozchod 1410 | 2026-12-11 |
| [autospot.ru – ВАЗ 2112](https://autospot.ru/brands/vaz/3226/technical-parameters/) | délka 4170, rozvor 2492 | 2026-12-11 |
| [getoutlines – Lada 112 výkres zdarma](https://getoutlines.com/blueprints/5319/2000-lada-112-hatchback-blueprints) | nestaženo; už není potřeba, tvar karoserie je podle továrního výkresu z vazbook.ru | — |
| [vazbook.ru – 2112](https://vazbook.ru/en/10/2112/electrics/device) | návod k opravám po systémech; tovární kótovaný výkres 2112 ([bok](https://www.vazbook.ru/img/vaz_2110/1942.webp), [předek a zadek](https://www.vazbook.ru/img/vaz_2110/1943.webp)) | 2026-12-12 |
| `reference/*.csv` | všechny další zdroje po dílech (katalogy, Brembo, Za rulem, drive2, autosecret) | 2026-12-12 |
| [Lada 2110 Album (issuu)](https://issuu.com/sepptiming/docs/alb2110engl) | uspořádání 2112, schéma ECU | — |

## Co dodělat dál (podle priority)

Podrobné seznamy jsou v `stav/*.md`; tady pořadí.

1. Fotky motorového prostoru a spodku skutečného auta: potvrdí baterii a filtr vlevo, expanzní nádobku, konec hlavy se zapalovacím modulem, druhou lambdu za katalyzátorem a typ ECU (štítek).
2. Snímače kolem chcípání v detailu L3 i s konektory (klikový hřídel, teplota, škrticí klapka, regulátor volnoběhu, zapalovací modul a kabely – v dešti hlavní podezřelí).
3. Varianta se zvýšeným zadkem (podložky pod tlumič +40/+55 mm, nebo delší pružiny): sklon karoserie, regulátor brzd a míření světel.
4. Změřit na autě průměr předního kotouče (260 větraný pro R14, nebo 239?).
5. Výfuk: délky a průměry ze zdroje.
6. Karoserie L3: skutečné průřezy sloupků, vnitřní blatníky, prahy, spoiler; konzola horní vzpěry motoru (zdroj polohy chybí).
7. Rozměry bez zdroje: tlumič přední, posilovač brzd, lanka ruční brzdy 2110, hřeben řízení, interiér (H-bod, pedály).

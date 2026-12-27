# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Brzdy | 37 | 13 | 23 | 2 | 21 | 0 | 19.6 | Brzdovy_kotouc_PL dy +46.3 % |
| Kola | 8 | 3 | 3 | 3 | 0 | 0 | 0.0 | Pneu_PP cy +0.0 % |
| Predni_naprava | 33 | 5 | 5 | 2 | 3 | 0 | 5.4 | Stabilizator dz +24.8 % |
| Rizeni | 15 | 2 | 2 | 0 | 2 | 0 | 17.2 | Spojovaci_tyc_PL dy +17.2 % |
| Zadni_naprava | 24 | 2 | 2 | 0 | 2 | 0 | 27.4 | Pruzina_zadni_P dx +27.5 % |
| **Celkem** | 117 | 25 | 35 | 7 | 28 | 0 | 16.2 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |
| Brzdovy_kotouc_PL | dy | 41.0 | 60.0 | 19.0 | 46.3 | https://www.bremboparts.com/europe/en/catalogue/disc/09-8903-14 (Height A 41) |
| Brzdovy_kotouc_PP | dy | 41.0 | 60.0 | 19.0 | 46.3 | https://www.bremboparts.com/europe/en/catalogue/disc/09-8903-14 (Height A 41) |
| Desticka_vnejsi_PL | dy | 17.0 | 10.0 | -7.0 | -41.2 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (P 41 004: 104x62x17) |
| Desticka_vnejsi_PP | dy | 17.0 | 10.0 | -7.0 | -41.2 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (P 41 004: 104x62x17) |
| Desticka_vnitrni_PL | dy | 17.0 | 10.0 | -7.0 | -41.2 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (P 41 004: 104x62x17) |
| Desticka_vnitrni_PP | dy | 17.0 | 10.0 | -7.0 | -41.2 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (P 41 004: 104x62x17) |
| Brzdovy_buben_ZL | dy | 67.5 | 95.0 | 27.5 | 40.7 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (14.7079.10 height 67,5 |
| Brzdovy_buben_ZP | dy | 67.5 | 95.0 | 27.5 | 40.7 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (14.7079.10 height 67,5 |
| Pruzina_zadni_P | dx | 108.0 | 137.7 | 29.7 | 27.5 | https://spareto.com/products/kyb-coil-spring/ra5649 (LADA 110/112 zadni: delka 420, prumer 108, drat 11) |
| Pruzina_zadni_L | dx | 108.0 | 137.5 | 29.5 | 27.3 | https://spareto.com/products/kyb-coil-spring/ra5649 (LADA 110/112 zadni: delka 420, prumer 108, drat 11) |
| Stabilizator | dz | 18.0 | 22.5 | 4.5 | 24.8 | https://www.drive2.ru/o/b/745455415688453154/ (rada 2110/2111/2112: prumer tyce 18 mm) |
| Spojovaci_tyc_PL | dy | 430.0 | 503.9 | 73.9 | 17.2 | https://spareto.com/products/ab-s-tie-rod-axle-joint/250076 (OE 2110-3414059, delka 430) |
| Spojovaci_tyc_PP | dy | 430.0 | 503.9 | 73.9 | 17.2 | https://spareto.com/products/ab-s-tie-rod-axle-joint/250076 (OE 2110-3414059, delka 430) |
| Hlavni_brzdovy_valec | dx | 179.0 | 160.0 | -19.0 | -10.6 | https://spareto.com/products/ab-s-brake-master-cylinder/1069 (OE 2108-3505010, Length 2 179 mm, pist 20.6) |
| Brzdovy_buben_ZL | dx | 256.0 | 230.0 | -26.0 | -10.2 | https://spareto.com/products/ab-s-brake-drum/2442-s (OE 2108-3502070, vnejsi prumer 256) |
| Brzdovy_buben_ZP | dx | 256.0 | 230.0 | -26.0 | -10.2 | https://spareto.com/products/ab-s-brake-drum/2442-s (OE 2108-3502070, vnejsi prumer 256) |
| Brzdovy_buben_ZL | dz | 256.0 | 230.0 | -26.0 | -10.2 | https://spareto.com/products/ab-s-brake-drum/2442-s |
| Brzdovy_buben_ZP | dz | 256.0 | 230.0 | -26.0 | -10.2 | https://spareto.com/products/ab-s-brake-drum/2442-s |
| Brzdovy_kotouc_PL | dx | 260.0 | 239.0 | -21.0 | -8.1 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (09.8903.14, brzdy 14") |
| Brzdovy_kotouc_PP | dx | 260.0 | 239.0 | -21.0 | -8.1 | https://www.bremboparts.com/europe/en/catalogue/lada-112-2112-1-5-16v/000011637-1 (09.8903.14, brzdy 14") |
| Brzdovy_kotouc_PL | dz | 260.0 | 239.0 | -21.0 | -8.1 | https://www.bremboparts.com/europe/en/catalogue/disc/09-8903-14 |
| Brzdovy_kotouc_PP | dz | 260.0 | 239.0 | -21.0 | -8.1 | https://www.bremboparts.com/europe/en/catalogue/disc/09-8903-14 |
| Celist_predni_ZL | dy | 41.0 | 38.0 | -3.0 | -7.3 | https://spareto.com/products/ate-brake-shoe-set/03-0137-0231-2 (OE 2108-3502090: 200 x 41) |
| Celist_predni_ZP | dy | 41.0 | 38.0 | -3.0 | -7.3 | https://spareto.com/products/ate-brake-shoe-set/03-0137-0231-2 (OE 2108-3502090: 200 x 41) |
| Celist_zadni_ZL | dy | 41.0 | 38.0 | -3.0 | -7.3 | https://spareto.com/products/ate-brake-shoe-set/03-0137-0231-2 (OE 2108-3502090: 200 x 41) |
| Celist_zadni_ZP | dy | 41.0 | 38.0 | -3.0 | -7.3 | https://spareto.com/products/ate-brake-shoe-set/03-0137-0231-2 (OE 2108-3502090: 200 x 41) |
| Priruba_naboje_PL | ymax | 740.0 | 735.0 | -5.0 | -0.7 | vypocet: 1410/2 + ET35 (https://tirewheelguide.com/sizes/vaz/2112/2002/ disk 14x5 ET35 4x98 DIA 58.6) |
| Priruba_naboje_PP | ymin | -740.0 | -735.0 | 5.0 | -0.7 | vypocet: 1410/2 + ET35 (https://tirewheelguide.com/sizes/vaz/2112/2002/) |

# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| (nenalezeno) | 0 | 0 | 3 | 0 | 0 | 3 | — | — |
| Interier | 22 | 3 | 7 | 2 | 5 | 0 | 7.6 | Sedadlo_ridic_oprerka xmin +14.7 % |
| Karoserie | 30 | 18 | 49 | 20 | 29 | 0 | 6.7 | Naraznik_predni zmin -32.3 % |
| Osvetleni | 12 | 8 | 26 | 4 | 22 | 0 | 25.0 | Opakovac_smerovky_L cx -184.3 % |
| Skla | 8 | 8 | 27 | 9 | 18 | 0 | 4.4 | Sklo_celni xmin +27.4 % |
| **Celkem** | 72 | 37 | 112 | 35 | 74 | 3 | 10.6 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |
| Opakovac_smerovky_L | cx | -356.0 | 300.0 | 656.0 | -184.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 188..199 -> -(193.5-134.5)*6.034 |
| Opakovac_smerovky_P | cx | -356.0 | 300.0 | 656.0 | -184.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 188..199 -> -(193.5-134.5)*6.034 |
| Smerovka_predni_L | xmin | 464.0 | 630.0 | 166.0 | 35.8 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni konec px 57.6 |
| Smerovka_predni_P | xmin | 464.0 | 630.0 | 166.0 | 35.8 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni konec px 57.6 |
| Naraznik_predni | zmin | 310.0 | 210.0 | -100.0 | -32.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana px 191.5, zem px 243, meritko 6.034 mm/px (rozvor 2492 = 413 px) |
| Strecha | xmax | -980.0 | -1270.0 | -290.0 | 29.6 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni okraj celniho skla px 297 -> -(297-134.5)*6.034 |
| Naraznik_zadni | zmin | 305.0 | 220.0 | -85.0 | -27.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana px 190.5 -> (243-190.5)*6.034 |
| Sklo_celni | xmin | -999.0 | -1272.6 | -273.6 | 27.4 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni roh skla px 300 -> -(300-134.5)*6.034 |
| Prah_L | zmin | 241.0 | 190.0 | -51.0 | -21.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana boku px 203 -> (243-203)*6.034 |
| Prah_P | zmin | 241.0 | 190.0 | -51.0 | -21.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana boku px 203 -> (243-203)*6.034 |
| Dvere_pate | dy | 1220.0 | 1469.3 | 249.3 | 20.4 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp: ram zadniho skla px 462..667 * 5.968 mm/px (kota 1875 = 314 px) |
| Svetlomet_L | ymax | 599.0 | 720.0 | 121.0 | 20.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp: hranice se smerovkou px 259.6 |
| Svetlomet_P | ymin | -599.0 | -720.0 | -121.0 | 20.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp (zrcadlove) |
| Sklo_zadni | dy | 1160.0 | 1380.0 | 220.0 | 19.0 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp: spodni hrana skla px 467.8..661.8 * 5.968 |
| Opakovac_smerovky_L | cz | 746.0 | 620.0 | -126.0 | -16.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 116..122.5 |
| Opakovac_smerovky_P | cz | 746.0 | 620.0 | -126.0 | -16.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 116..122.5 |
| Kapota | xmax | 643.0 | 740.0 | 97.0 | 15.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni hrana kapoty px 28 -> (134.5-28)*6.034 |
| Zrcatko_L | xmin | -840.0 | -715.0 | 125.0 | -14.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 273 -> -(273-134.5)*6.034 |
| Zrcatko_P | xmin | -840.0 | -715.0 | 125.0 | -14.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 273 -> -(273-134.5)*6.034 |
| Sedadlo_ridic_oprerka | xmin | -1685.0 | -1932.6 | -247.6 | 14.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni okraj opierky v okne px 413.8 |
| Sedadlo_spolujezdec_oprerka | xmin | -1685.0 | -1932.6 | -247.6 | 14.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp (stejna poloha) |
| Svetlomet_L | zmax | 784.0 | 680.0 | -104.0 | -13.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni hrana px 113 |
| Svetlomet_P | zmax | 784.0 | 680.0 | -104.0 | -13.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni hrana px 113 |
| Dvere_predni_L | xmax | -461.0 | -520.0 | -59.0 | 12.8 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni spara px 211 -> -(211-134.5)*6.034 |
| Dvere_predni_P | xmax | -461.0 | -520.0 | -59.0 | 12.8 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni spara px 211 -> -(211-134.5)*6.034 |
| Svetlomet_L | zmin | 631.0 | 560.0 | -71.0 | -11.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana px 138.5 -> (243-138.5)*6.034 |
| Svetlomet_P | zmin | 631.0 | 560.0 | -71.0 | -11.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana px 138.5 -> (243-138.5)*6.034 |
| Svetlomet_L | ymin | 288.0 | 320.0 | 32.0 | 11.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp: vnitrni okraj px 207.6, osa px 159.6, 5.99 mm/px (kota 1676 = 280 px) |
| Svetlomet_P | ymax | -288.0 | -320.0 | -32.0 | 11.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp (zrcadlove) |
| Strecha | xmin | -2430.0 | -2680.0 | -250.0 | 10.3 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: konec strechy / horni hrana zadniho skla px 537 -> -(537-134.5)*6.034 |
| Svetlo_zadni_L | zmax | 871.0 | 960.0 | 89.0 | 10.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni hrana px 98.7 |
| Svetlo_zadni_P | zmax | 871.0 | 960.0 | 89.0 | 10.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni hrana px 98.7 |
| Svetlomet_L | xmax | 681.0 | 750.0 | 69.0 | 10.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni bod px 21.6 -> (134.5-21.6)*6.034 |
| Svetlomet_P | xmax | 681.0 | 750.0 | 69.0 | 10.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni bod px 21.6 -> (134.5-21.6)*6.034 |
| Blatnik_predni_L | xmin | -465.0 | -510.0 | -45.0 | 9.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni spara prednich dveri px 211.5 -> -(211.5-134.5)*6.034 |
| Blatnik_predni_P | xmin | -465.0 | -510.0 | -45.0 | 9.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni spara prednich dveri px 211.5 -> -(211.5-134.5)*6.034 |
| Kapota | zmax | 1008.0 | 925.0 | -83.0 | -8.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni hrana kapoty px 76 -> (243-76)*6.034 |
| Sklo_zadni | zmin | 1136.0 | 1045.9 | -90.1 | -7.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp: spodni hrana skla v zadnim pohledu px 54.6, zem px 237.7, 5.968 mm/px, svisle prepocteno na vysku 1435 |
| Sklo_bocni_zadni_L | xmax | -2266.0 | -2440.0 | -174.0 | 7.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni horni roh px 510 |
| Sklo_bocni_zadni_P | xmax | -2266.0 | -2440.0 | -174.0 | 7.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni horni roh px 510 |
| Sedadlo_ridic_oprerka | zmax | 1195.0 | 1287.3 | 92.3 | 7.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni okraj px 45 |
| Sedadlo_spolujezdec_oprerka | zmax | 1195.0 | 1287.3 | 92.3 | 7.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni okraj px 45 |
| @Karoserie | dy | 1875.0 | 2000.0 | 125.0 | 6.7 | https://www.vazbook.ru/img/vaz_2110/1943.webp (kota 1875 pres zrcatka) |
| Zrcatko_L | ymax | 937.0 | 1000.0 | 63.0 | 6.7 | https://www.vazbook.ru/img/vaz_2110/1943.webp: 1875 / 2 |
| Zrcatko_P | ymin | -937.0 | -1000.0 | -63.0 | 6.7 | https://www.vazbook.ru/img/vaz_2110/1943.webp: 1875 / 2 |
| Smerovka_predni_L | ymax | 745.0 | 790.0 | 45.0 | 6.0 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp: vnejsi okraj px 284 |
| Smerovka_predni_P | ymin | -745.0 | -790.0 | -45.0 | 6.0 | vypocet z https://www.vazbook.ru/img/vaz_2110/1943.webp (zrcadlove) |
| Sklo_bocni_zadni_P | zmin | 1050.0 | 988.3 | -61.7 | -5.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana px 69 |
| Sklo_bocni_zadni_L | zmin | 1050.0 | 990.0 | -60.0 | -5.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: spodni hrana px 69 |
| Volant | dy | 380.0 | 398.0 | 18.0 | 4.7 | https://www.zr.ru/archive/zr/2000/09/profilaktika ('barankoj 2110 diametrom 380 mm') |
| Dvere_predni_L | xmin | -1487.0 | -1555.0 | -68.0 | 4.6 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni spara px 381 -> -(381-134.5)*6.034 |
| Dvere_predni_P | xmin | -1487.0 | -1555.0 | -68.0 | 4.6 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni spara px 381 -> -(381-134.5)*6.034 |
| Sklo_dveri_predni_L | xmin | -1463.0 | -1520.0 | -57.0 | 3.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni hrana okna px 377 -> -(377-134.5)*6.034 |
| Sklo_dveri_predni_P | xmin | -1463.0 | -1520.0 | -57.0 | 3.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni hrana okna px 377 -> -(377-134.5)*6.034 |
| Sklo_dveri_predni_P | zmin | 1002.0 | 968.3 | -33.7 | -3.4 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: okenni linie px 77 -> (243-77)*6.034 |
| Sklo_dveri_predni_L | zmin | 1002.0 | 970.0 | -32.0 | -3.2 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: okenni linie px 77 -> (243-77)*6.034 |
| Dvere_pate | zmax | 1406.0 | 1449.9 | 43.9 | 3.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni hrana zadniho skla a jeho ramu px 10 -> (243-10)*6.034 |
| Zrcatko_L | zmax | 1100.0 | 1070.0 | -30.0 | -2.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 60.6 -> (243-60.6)*6.034 |
| Zrcatko_P | zmax | 1100.0 | 1070.0 | -30.0 | -2.7 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 60.6 -> (243-60.6)*6.034 |
| Dvere_pate | xmin | -3277.0 | -3345.0 | -68.0 | 2.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni plocha mezi svetly px 677.6 -> -(677.6-134.5)*6.034 |
| Sklo_bocni_zadni_L | zmax | 1343.0 | 1371.7 | 28.7 | 2.1 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni roh px 20.5 |
| Sklo_bocni_zadni_P | zmax | 1343.0 | 1370.0 | 27.0 | 2.0 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni roh px 20.5 |
| Svetlo_zadni_L | xmin | -3277.0 | -3340.0 | -63.0 | 1.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 677.6 |
| Svetlo_zadni_P | xmin | -3277.0 | -3340.0 | -63.0 | 1.9 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: px 677.6 |
| Sklo_celni | zmax | 1415.0 | 1390.0 | -25.0 | -1.8 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: horni okraj skla pod strechou |
| Naraznik_predni | dy | 1676.0 | 1650.0 | -26.0 | -1.6 | https://www.vazbook.ru/img/vaz_2110/1943.webp (kota 1676) |
| Dvere_zadni_L | xmin | -2314.0 | -2350.0 | -36.0 | 1.6 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni spara v okenni linii px 518 -> -(518-134.5)*6.034 |
| Dvere_zadni_P | xmin | -2314.0 | -2350.0 | -36.0 | 1.6 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni spara v okenni linii px 518 -> -(518-134.5)*6.034 |
| Sklo_dveri_zadni_L | xmax | -1584.0 | -1610.0 | -26.0 | 1.6 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni hrana okna px 397 |
| Sklo_dveri_zadni_P | xmax | -1584.0 | -1610.0 | -26.0 | 1.6 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: predni hrana okna px 397 |
| Bocnice_zadni_L | xmax | -2088.0 | -2120.0 | -32.0 | 1.5 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni spara zadnich dveri u prahu px 480.6 -> -(480.6-134.5)*6.034 |
| Bocnice_zadni_P | xmax | -2088.0 | -2120.0 | -32.0 | 1.5 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni spara zadnich dveri u prahu px 480.6 -> -(480.6-134.5)*6.034 |
| Sklo_bocni_zadni_L | xmin | -2960.0 | -3000.0 | -40.0 | 1.4 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni roh px 625 |
| Sklo_bocni_zadni_P | xmin | -2960.0 | -3000.0 | -40.0 | 1.4 | vypocet z https://www.vazbook.ru/img/vaz_2110/1942.webp: zadni roh px 625 |

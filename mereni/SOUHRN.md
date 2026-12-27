# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Brzdy | 57 | 13 | 23 | 23 | 0 | 0 | 0.0 | Brzdovy_buben_ZL ymax +0.0 % |
| Chlazeni | 10 | 1 | 3 | 3 | 0 | 0 | 0.0 | Chladic dy +0.0 % |
| Interier | 23 | 4 | 10 | 10 | 0 | 0 | 0.7 | Sedadlo_ridic_oprerka cy -1.9 % |
| Karoserie | 34 | 18 | 51 | 51 | 0 | 0 | 0.2 | Strecha xmax -1.5 % |
| Kola | 8 | 4 | 13 | 13 | 0 | 0 | 0.0 | Pneu_PP cy +0.0 % |
| Lada_2112 | 0 | 1 | 2 | 2 | 0 | 0 | 0.0 | @Lada_2112 dx -0.0 % |
| Motor | 19 | 1 | 1 | 1 | 0 | 0 | 0.0 | Blok_valcu zmax +0.0 % |
| Osvetleni | 12 | 8 | 26 | 26 | 0 | 0 | 0.7 | Svetlo_zadni_L ymin -4.1 % |
| Palivo_Sani | 21 | 0 | 0 | 0 | 0 | 0 | — | — |
| Predni_naprava | 34 | 5 | 5 | 5 | 0 | 0 | 1.0 | Stabilizator dz -4.9 % |
| Rizeni | 15 | 2 | 2 | 2 | 0 | 0 | 0.3 | Spojovaci_tyc_PL dy -0.3 % |
| Skla | 8 | 8 | 27 | 27 | 0 | 0 | 0.3 | Sklo_celni dz -2.3 % |
| Spojka_Prevodovka | 13 | 1 | 2 | 2 | 0 | 0 | 0.0 | Lamela_spojky dz -0.0 % |
| Vyfuk | 18 | 0 | 0 | 0 | 0 | 0 | — | — |
| Zadni_naprava | 24 | 2 | 2 | 2 | 0 | 0 | 0.0 | Pruzina_zadni_L dx -0.0 % |
| Zapalovani_Elektrika | 25 | 1 | 3 | 3 | 0 | 0 | 0.0 | Baterie dz +0.0 % |
| **Celkem** | 321 | 69 | 170 | 170 | 0 | 0 | 0.3 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |

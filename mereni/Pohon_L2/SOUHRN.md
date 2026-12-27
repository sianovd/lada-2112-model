# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Chlazeni | 10 | 1 | 3 | 3 | 0 | 0 | 0.0 | Chladic dy +0.0 % |
| Motor | 19 | 1 | 1 | 1 | 0 | 0 | 0.0 | Blok_valcu zmax +0.0 % |
| Palivo_Sani | 21 | 0 | 0 | 0 | 0 | 0 | — | — |
| Spojka_Prevodovka | 13 | 1 | 2 | 2 | 0 | 0 | 0.0 | Lamela_spojky dz -0.0 % |
| Vyfuk | 18 | 0 | 0 | 0 | 0 | 0 | — | — |
| Zapalovani_Elektrika | 25 | 1 | 3 | 3 | 0 | 0 | 0.0 | Baterie dz +0.0 % |
| **Celkem** | 106 | 4 | 9 | 9 | 0 | 0 | 0.0 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |

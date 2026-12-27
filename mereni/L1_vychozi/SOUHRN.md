# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Brzdy | 37 | 0 | 0 | 0 | 0 | 0 | — | — |
| Chlazeni | 10 | 0 | 0 | 0 | 0 | 0 | — | — |
| Interier | 22 | 0 | 0 | 0 | 0 | 0 | — | — |
| Karoserie | 30 | 1 | 1 | 0 | 1 | 0 | 19.0 | @Karoserie dy +19.0 % |
| Kola | 8 | 4 | 10 | 10 | 0 | 0 | 0.0 | Pneu_PL dz +0.0 % |
| Lada_2112 | 0 | 1 | 2 | 2 | 0 | 0 | 0.8 | @Lada_2112 dz +1.4 % |
| Motor | 19 | 0 | 0 | 0 | 0 | 0 | — | — |
| Osvetleni | 12 | 0 | 0 | 0 | 0 | 0 | — | — |
| Palivo_Sani | 20 | 0 | 0 | 0 | 0 | 0 | — | — |
| Predni_naprava | 33 | 0 | 0 | 0 | 0 | 0 | — | — |
| Rizeni | 15 | 0 | 0 | 0 | 0 | 0 | — | — |
| Skla | 8 | 0 | 0 | 0 | 0 | 0 | — | — |
| Spojka_Prevodovka | 12 | 0 | 0 | 0 | 0 | 0 | — | — |
| Vyfuk | 18 | 0 | 0 | 0 | 0 | 0 | — | — |
| Zadni_naprava | 24 | 0 | 0 | 0 | 0 | 0 | — | — |
| Zapalovani_Elektrika | 24 | 0 | 0 | 0 | 0 | 0 | — | — |
| **Celkem** | 292 | 6 | 13 | 12 | 1 | 0 | 1.6 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |
| @Karoserie | dy | 1680.0 | 2000.0 | 320.0 | 19.0 | auto.ru, autospot.ru |

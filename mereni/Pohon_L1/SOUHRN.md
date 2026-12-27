# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| (nenalezeno) | 0 | 0 | 2 | 0 | 0 | 2 | — | — |
| Chlazeni | 10 | 1 | 3 | 1 | 2 | 0 | 5.1 | Chladic dx -11.8 % |
| Motor | 19 | 1 | 1 | 1 | 0 | 0 | 0.0 | Blok_valcu zmax +0.0 % |
| Palivo_Sani | 20 | 0 | 0 | 0 | 0 | 0 | — | — |
| Spojka_Prevodovka | 12 | 0 | 0 | 0 | 0 | 0 | — | — |
| Vyfuk | 18 | 0 | 0 | 0 | 0 | 0 | — | — |
| Zapalovani_Elektrika | 24 | 1 | 3 | 3 | 0 | 0 | 0.3 | Baterie dx -0.8 % |
| **Celkem** | 103 | 3 | 9 | 5 | 2 | 2 | 2.3 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |
| Chladic | dx | 34.0 | 30.0 | -4.0 | -11.8 | https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/radiator-engine-cooling-623552-nissens/p80768.html |
| Chladic | dy | 560.0 | 540.0 | -20.0 | -3.6 | https://winparts.co.uk/cooling-system-heating/cooling-system/car-radiator/c14/radiator-engine-cooling-623552-nissens/p80768.html (Nissens 623552, OE 21101301012, Lada 112 1.5 16V) |

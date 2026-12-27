# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Brzdy | 57 | 13 | 23 | 23 | 0 | 0 | 0.0 | Brzdovy_buben_ZL ymax +0.0 % |
| Kola | 8 | 3 | 3 | 3 | 0 | 0 | 0.0 | Pneu_PP cy +0.0 % |
| Predni_naprava | 34 | 5 | 5 | 5 | 0 | 0 | 1.0 | Stabilizator dz -4.9 % |
| Rizeni | 15 | 2 | 2 | 2 | 0 | 0 | 0.3 | Spojovaci_tyc_PL dy -0.3 % |
| Zadni_naprava | 24 | 2 | 2 | 2 | 0 | 0 | 0.0 | Pruzina_zadni_L dx -0.0 % |
| **Celkem** | 138 | 25 | 35 | 35 | 0 | 0 | 0.2 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |

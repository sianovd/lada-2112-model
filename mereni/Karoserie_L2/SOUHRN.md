# Měření modelu proti referenci

Generováno `scripts/measure.py` z `lada2112.blend` a `reference/*.csv`. Rozdíl = model − reference. OK = v toleranci (výchozí 5 %, min. 5 mm).

| Systém | dílů | dílů s referencí | rozměrů | OK | odchylka | chybí v modelu | průměr \|rozdíl\| % | největší odchylka |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Interier | 23 | 4 | 10 | 10 | 0 | 0 | 0.7 | Sedadlo_ridic_oprerka cy -1.9 % |
| Karoserie | 34 | 18 | 49 | 49 | 0 | 0 | 0.2 | Strecha xmax -1.5 % |
| Osvetleni | 12 | 8 | 26 | 26 | 0 | 0 | 0.7 | Svetlo_zadni_L ymin -4.1 % |
| Skla | 8 | 8 | 27 | 27 | 0 | 0 | 0.3 | Sklo_celni dz -2.3 % |
| **Celkem** | 77 | 38 | 112 | 112 | 0 | 0 | 0.4 | |

Odchylky (seřazeno od největší):

| Díl | rozměr | reference mm | model mm | rozdíl mm | rozdíl % | zdroj |
| --- | --- | --- | --- | --- | --- | --- |

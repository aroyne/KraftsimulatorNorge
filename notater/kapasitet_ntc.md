# Overføringskapasitet: FRAM mot faktisk handelskapasitet (NTC) i 2023

> Desember 2026. Data: ENTSO-E Transparency Platform (fysisk flyt og «offered capacity» per forbindelse og retning,
> `python verktoy/hent_entsoe.py 2023 --bare flyt ntc`). Kontroll: `python verktoy/sjekk_kapasitet.py 2023`.
> Modell: `inndata.lag(2023, kapasitet="ntc")`, `python verktoy/valider_2023.py --ntc`.

## Hvorfor

Med SE1–SE4 og vannverdier for hele systemet ([systemsdp.md](systemsdp.md)) ble nord omtrent like dyrt som sør, mens
NO3, NO4, SE1 og SE2 i virkeligheten var mye billigere (30–40 mot 65–80 EUR/MWh). To magasiner (nord og sør) hjalp ikke.
Mistanken var at FRAM-kapasitetene er høyere enn det markedet faktisk fikk bruke.

## Handelskapasitet mot FRAM

ENTSO-E har ikke «day-ahead NTC» for Norden, men «offered capacity» (daglig, A01), som er kapasiteten som ble gitt til
day-ahead-markedet. Snitt over 2023:

| Linje | FRAM (MW) | NTC snitt (MW) | NTC / FRAM |
|---|---|---|---|
| NO3→NO1 | 500 | 171 | 34 % |
| NO3→NO5 | 800 | 154 | 19 % |
| NO1→NO3 | 500 | 2 | 0 % |
| NO5→NO3 | 500 | 114 | 23 % |
| NO3→NO4 | 400 | 193 | 48 % |
| NO4→NO3 | 1200 | 920 | 77 % |
| NO4→SE1 / NO4→SE2 | 700 / 250 | 469 / 96 | 67 % / 38 % |
| SE2→SE3 | 7300 | 6292 | 86 % |
| SE3→SE4 | 6200 | 4472 | 72 % |
| FI→SE3 | 1200 | 283 | 24 % |
| NO2→DE-LU / DK1 / GB / NL | 1444 / 1680 / 1400 / 700 | 1031 / 1431 / 1294 / 549 | 71–92 % |

- **NO3 var nesten avskåret fra Sør-Norge:** ca. 325 MW sørover (FRAM 1300) og ca. 115 MW nordover (FRAM 1000).
- **Fra nord til sør** (NO3→NO1, NO3→NO5, SE2→SE3) var det i snitt 6600 MW, mot 8600 i FRAM.
- **Utenlandskablene** hadde 70–90 % av full kapasitet i snitt, med perioder på 0 (vedlikehold og feil).
- Kapasiteten varierer mye time for time. NO4–FI mangler i ENTSO-E (FRAM-kapasiteten brukes).

Den fysiske flyten bekrefter bildet: i timene med prisforskjell gikk det 214 MW NO3→NO1 og 121 MW NO3→NO5 (median).
Fysisk flyt på vekselstrømsnettet følger ikke handelen nøyaktig (sløyfeflyt), så NTC er det riktige tallet for modellen.

## Modellen med NTC time for time

Pris i snitt (avvik i månedspris i parentes), EUR/MWh. Systempris = forbruksvektet per time, snitt over året.

**Bare Norge** (Sverige og nabolandene med faste priser):

| | NO1 | NO2 | NO3 | NO4 | NO5 | Snitt avvik | NO2 − NO4 | Systempris |
|---|---|---|---|---|---|---|---|---|
| Faktisk | 67 | 79 | 39 | 30 | 67 | | 49 | 58,7 |
| Regel, FRAM | 63 (11) | 65 (17) | 51 (17) | 42 (20) | 63 (12) | 15,5 | 23 | 58,2 |
| Regel, NTC | 64 (9) | 67 (17) | 43 (38) | 29 (22) | 65 (9) | 19,1 | 38 | 55,2 |
| SystemSDP, ett magasin, NTC | 50 (34) | 54 (33) | 31 (22) | 25 (18) | 51 (36) | 28,7 | 29 | 43,6 |
| SystemSDP, nord/sør, NTC | 55 (30) | 62 (27) | 33 (19) | 26 (16) | 56 (32) | 24,9 | 37 | 48,0 |

**Med Sverige (SE1–SE4 i modellen):**

| | NO1 | NO2 | NO3 | NO4 | NO5 | SE1 | SE2 | SE3 | SE4 | Snitt avvik | NO2 − NO4 | Systempris |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Faktisk | 67 | 79 | 39 | 30 | 67 | 40 | 40 | 52 | 65 | | 49 | 55,3 |
| Regel, FRAM | 68 (14) | 69 (17) | 66 (35) | 64 (43) | 68 (14) | 64 (32) | 65 (33) | 68 (25) | 68 (20) | 26,0 | 5 | 67,3 |
| Regel, NTC | 64 (17) | 67 (22) | 66 (63) | 51 (40) | 64 (17) | 51 (32) | 53 (33) | 63 (26) | 74 (21) | 30,1 | 16 | 63,2 |
| SystemSDP, ett magasin, FRAM | 61 (31) | 64 (25) | 58 (26) | 55 (29) | 61 (33) | 56 (23) | 57 (23) | 61 (17) | 61 (17) | 25,0 | 9 | 60,4 |
| SystemSDP, ett magasin, NTC | 56 (30) | 61 (27) | 47 (22) | 44 (24) | 57 (33) | 46 (18) | 47 (18) | 57 (15) | 71 (12) | 21,9 | 17 | 55,6 |
| SystemSDP, nord/sør, FRAM | 58 (35) | 59 (29) | 57 (26) | 56 (29) | 57 (37) | 56 (23) | 57 (23) | 59 (17) | 59 (18) | 26,4 | 4 | 58,2 |
| SystemSDP, nord/sør, NTC | 53 (34) | 57 (31) | 51 (22) | 47 (24) | 53 (36) | 48 (18) | 50 (18) | 56 (16) | 71 (12) | 23,4 | 10 | 55,0 |

### Det som blir bedre

- **Med Sverige og systemSDP treffer NTC prisnivået nesten nøyaktig** (systempris 55,6 mot 55,3), og varianten har det
  minste avviket av alle med Sverige (21,9 i snitt). Alle de svenske områdene blir bedre: SE1/SE2 46–47 mot 40 (før 56–57),
  SE4 71 mot 65 med avvik 12 i månedspris.
- **Forskjellen mellom nord og sør kommer fram.** Med bare Norge og regelen treffer NO4 nøyaktig (29 mot 30), og
  NO2 − NO4 blir 38 mot 23 med FRAM (faktisk 49). Med Sverige dobles forskjellen, men den er fortsatt for liten (10–17).
- Prisforskjellen kommer fra flaskehalsene, som var det som manglet. To magasiner er ikke nødvendig for å få den fram.

### Det som ikke blir bedre

- **Regelen med normalfylling blir ustabil i NO3.** Med NTC kan NO3 bare importere ca. 115 MW fra Sør-Norge. Regelen bruker
  områdets egen simulerte pris som forventning, så en høy pris gir høyere vannverdi og enda høyere pris. I januar blir
  prisen 172 mot faktisk 65 (magasinet startet under normalen), i november–desember 17–22 mot 55–68 (fullere enn normalen).
  Snittprisen i NO3 er rimelig, men avviket i månedspris blir 38 (bare Norge) og 63 (med Sverige).
- **Sør-Norge blir fortsatt for billig med systemSDP** (NO1/NO2/NO5 53–61 mot 67–79), og sesongen er fortsatt for flat.
  NTC endrer ikke det.
- **Nord blir fortsatt for dyrt med Sverige** (NO3/NO4 44–51 mot 30–39). SE2→SE3 hadde 86 % av FRAM-kapasiteten, så
  Norrland er fortsatt godt koblet til SE3 i modellen.

## Vurdering

Overføringskapasiteten var en viktig del av forklaringen: FRAM-kapasitetene er nominelle verdier, og i 2023 fikk markedet
bruke mye mindre, særlig rundt NO3. For å gjenskape historiske år bør NTC time for time brukes. For scenarioer er FRAM-
kapasiteten (med nye linjer og kabler) det naturlige utgangspunktet, men en typisk tilgjengelighet (f.eks. 70–90 % på
kablene) bør vurderes. Standard i koden er fortsatt FRAM.

Beste variant for 2023 med Sverige er nå systemSDP med ett magasin og NTC. Med bare Norge er regelen med FRAM-kapasitet
fortsatt best målt i avvik i månedspris, fordi den er forankret i de faktiske svenske og kontinentale prisene.

## Neste steg (forslag)

1. **Forventningen i regelen:** bruk regionens eller nabolandenes pris (ikke bare områdets egen) som forventning, slik at
   et isolert område som NO3 ikke forsterker seg selv. Alternativt: dempe tilbakekoblingen (alfa i `simuler_iterativt`).
2. **Faktisk svensk tilsig for 2023** (produksjon og fylling per område fra ENTSO-E, hentes nå). Det kan forklare noe av
   prisnivået i Norrland.
3. **Sesongen i systemSDP:** prisforventning for neste år (`neste_aar`) og en myk nedre grense på magasinet, se
   [systemsdp.md](systemsdp.md).

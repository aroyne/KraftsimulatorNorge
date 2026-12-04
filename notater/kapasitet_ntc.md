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

## Forventningen i regelen for NO3

Regelen setter vannverdien til forventet pris × exp(−(fylling − normal)/σ), og forventningen er områdets eget simulerte
snitt de neste fire ukene (`simuler_iterativt`, seks runder). For NO3 med NTC, bare Norge:

| Runde | 3 | 4 | 5 | 6 | Faktisk pris |
|---|---|---|---|---|---|
| Januar: forventning / pris | 109 / 204 | 104 / 198 | 96 / 186 | 88 / 172 | 65 |
| Oktober: forventning / pris | 33 / 11 | 24 / 10 | 19 / 8 | 16 / 7 | 14 |

Tilbakekoblingen går begge veier: i januar er NO3 8 prosentpoeng under normalen (54 mot 62 %), regelen dobler vannverdien,
NO3 kan nesten ikke importere, og den høye prisen blir neste rundes forventning. Om høsten er NO3 over normalen, og
forventningen synker runde for runde.

Testet (`simuler_iterativt(..., forventning_fra=...)`, ny parameter). Snitt avvik i månedspris (EUR/MWh), NO3 i januar i parentes:

| Forventning | Bare Norge, FRAM | Bare Norge, NTC | Sverige, FRAM | Sverige, NTC |
|---|---|---|---|---|
| Egen pris (som før) | 15,5 (93) | 19,1 (172) | 26,0 (123) | 30,1 (251) |
| Egen, halvparten nabolandene (alfa 0,5) | 18,6 (104) | 21,6 (193) | 28,0 (128) | 30,1 (229) |
| Regionens pris (nord/sør) | **15,2** (92) | **17,1** (126) | **25,8** (122) | **28,7** (184) |
| Systemets pris | 15,8 (99) | 19,5 (169) | 25,9 (126) | 29,2 (204) |
| Region + justering relativt til regionen | 31,8 | 35,7 | 29,5 | 31,0 |
| Faktisk NO3 januar | (65) | (65) | (65) | (65) |

Med regionens pris og NTC (bare Norge) blir NO1–NO5 64/66/39/30/66 mot faktisk 67/79/39/30/67, og avviket i NO3 faller fra
38 til 29. NO3 og NO4 treffer snittprisen nøyaktig.

- **Regionens pris er litt bedre i alle fire tilfellene**, men januar i NO3 blir fortsatt for dyr (126–184). Regionens pris
  (NO3 + NO4) er dominert av NO3 selv, så tilbakekoblingen dempes, men forsvinner ikke.
- **Hovedårsaken er fyllingsjusteringen, ikke forventningen.** Med systemets pris (der NO3 veier lite) blir januar like dyr.
  Med σ = 0,2 eller 0,3 blir januar 108–151, men da blir Sør-Norge verre (snitt avvik 19,6–21,6).
- **Justering relativt til regionen** (som i systemSDP-en) virker ikke med regelen: da er det ingenting som trekker
  regionens samlede fylling mot normalen, og Sør-Norge blir 15 EUR/MWh for billig. Det virker bare når nivået kommer fra
  en SDP. Fjernet igjen.
- I virkeligheten tappet NO3 jevnt fra 54 til 34 % fram til mars. Modellen holder igjen i januar og tapper i februar, med
  omtrent riktig fylling i mars. Feilen ligger altså i fordelingen over vinteren, ikke i hvor mye vann som brukes.

Regionens pris er nå standard (`forventning_fra="region"`). `--egen` i `valider_2023.py` gir den gamle varianten.
Tabellene over («Modellen med NTC time for time») er laget med områdets egen pris.

## Fyllingsjusteringen og budkurve

Med regionens pris som forventning blir januar i NO3 fortsatt for dyr. Tre måter å myke opp fyllingsjusteringen på
(regionens pris som forventning i alle). Snitt avvik i månedspris (EUR/MWh), NO3 i januar i parentes:

| Variant | Bare Norge, FRAM | Bare Norge, NTC | Sverige, FRAM | Sverige, NTC |
|---|---|---|---|---|
| Standard (σ = 0,1, én vannverdi per område) | 15,2 (92) | 17,1 (126) | 25,8 (122) | 28,7 (184) |
| σ etter lagringstid (magasin / effekt) | 15,8 (90) | 17,1 (99) | 25,6 (123) | 28,8 (172) |
| σ etter historisk spredning i fyllingen | 15,1 (93) | 17,6 (139) | 25,8 (123) | 29,0 (202) |
| Budkurve, 5 trinn, spredning 0,3 | **15,0** (88) | 14,4 (94) | **24,3** (118) | 22,7 (144) |
| Budkurve, 5 trinn, spredning 0,5 | 15,5 (86) | **13,9** (86) | **24,3** (116) | 20,1 (130) |
| Budkurve, 5 trinn, spredning 0,7 | | 14,2 (82) | | **18,9** (120) |
| Budkurve, 5 trinn, spredning 1,0 | | 15,4 (78) | | 19,7 (114) |
| Budkurve, 10 trinn, spredning 0,5 | | 14,0 (85) | | 19,8 (127) |

**Budkurve** (`budtrinn`, `budspredning` i `simuler`): regulert vannkraft i hvert område byr inn i fem like store deler,
til vannverdien × exp(spredning × z), der z er kvantiler i normalfordelingen (ved spredning 0,5: 0,52–1,93 × vannverdien).
Det etterligner at kraftverkene i et område har ulike magasiner og ulike vannverdier. Med én vannverdi går et område fra
full produksjon til ingenting ved én pris. Er området nesten isolert (NO3 med NTC), blir prisen da nøyaktig vannverdien.

- **Med NTC er budkurven den største forbedringen så langt.** Bare Norge: snitt avvik 13,9 (spredning 0,5), bedre enn
  noen variant med FRAM. NO3 og NO4 37/32 mot faktisk 39/30, med avvik 16 og 13 i månedspris (før 29 og 21).
  Med Sverige: 18,9 (spredning 0,7), bedre enn systemSDP-en med NTC (21,9). SE1/SE2 55 mot 40, avvik 22–23 (før 31–32).
- Med FRAM-kapasitet endres lite (15,0–15,5 bare Norge, 24,3 med Sverige).
- **σ per område hjelper ikke.** NO3 har verken spesielt kort lagringstid (1860 timer, snitt 2400) eller stor spredning
  i fyllingen (8,7 prosentpoeng i januar, omtrent som de andre).
- Januar i NO3 er fortsatt for dyr (82–94 bare Norge, 114–144 med Sverige, mot 65), men mye bedre enn 172–251 før.
- Spredningen er et nytt fritt parameter. 0,5–0,7 er best for 2023; det bør sjekkes mot et annet år før det låses.

### Kontroll mot 2022

2022 var et ekstremt år: Sør-Norge 192–211 EUR/MWh, NO3/NO4 42/24, Tyskland 235. Snitt avvik i månedspris (EUR/MWh):

| Variant | Bare Norge, FRAM | Bare Norge, NTC | Sverige, FRAM | Sverige, NTC |
|---|---|---|---|---|
| Egen pris som forventning (gammel) | 75,8 | 83,0 | 122,4 | 126,3 |
| Regionens pris (standard) | 75,8 | 82,9 | 122,6 | 123,1 |
| Budkurve, spredning 0,3 | 72,2 | 77,2 | 125,2 | 121,6 |
| Budkurve, spredning 0,5 | 69,5 | 73,2 | 126,4 | 120,8 |
| Budkurve, spredning 0,7 | **66,0** | **70,5** | 126,9 | **120,5** |

- **Budkurven er bedre også i 2022** i tre av fire tilfeller, og i samme retning som i 2023 (0,5–0,7 best). Med Sverige
  og FRAM-kapasitet blir den litt verre.
- Med bare Norge og NTC treffer nord godt: NO3/NO4 43/30 mot 42/24. Sør-Norge blir for billig (167–179 mot 192–211).
- **Men avvikene er store uansett variant (70–127), og de har en annen årsak:** tilsiget. Modellens magasin i NO2 er
  20 prosentpoeng fullere enn NVEs gjennom sommeren og høsten (73 mot 50 % i august). Fra oktober er NO2 da over normalen,
  vannverdien faller, og prisen blir 13–44 mot faktisk 109–257. Tilsiget regnes fra en energibalanse for hele landet,
  fordelt på områdene etter normal andel. I 2022 var sør svært tørt og nord vått, så sør får for mye tilsig.
- Med Sverige blir nord altfor dyrt (NO3/NO4/SE1/SE2 109–146 mot 24–62). Sverige-delen er ikke laget for et år som 2022.

### Tilsig per område fra faktisk produksjon

Tilsiget i et historisk år regnes som en energibalanse per uke: tilsig = produksjon + endring i magasinet. Før ble den
nasjonale produksjonen fordelt på områdene etter normal andel (NVEs middelproduksjon). Nå brukes faktisk vannkraftproduksjon
per område fra ENTSO-E som fordelingsnøkkel (`inndata.vannkraft_per_omraade`, `tilsig_fra_balanse(per_omraade=True)`,
standard når dataene finnes). For 2022 flytter det 5,5 TWh tilsig ut av NO2 og ca. 7 TWh inn i NO3 og NO4.

Snitt avvik i månedspris (EUR/MWh), med budkurve og regionens pris (ny standard). Fylling: snitt avvik mot NVE, NO1–NO5:

| | Bare Norge, FRAM | Bare Norge, NTC | Sverige, FRAM | Sverige, NTC | Fylling (%-poeng) |
|---|---|---|---|---|---|
| 2022, normal andel | 69,5 | 73,2 | 126,4 | 120,8 | 7,7–8,4 |
| 2022, per område | **58,7** | **68,0** | **113,0** | **93,5** | 6,3–7,0 |
| 2023, normal andel | **15,5** | 13,9 | **24,2** | **19,9** | 4,5–4,7 |
| 2023, per område | 15,8 | **12,7** | 24,7 | 20,5 | 3,6–3,9 |

- **2022 blir mye bedre** (5–27 EUR/MWh lavere avvik), og fyllingen treffer bedre i alle åtte tilfellene. For 2023 er
  prisene omtrent uendret (±0,6), fyllingen bedre.
- **Det som gjenstår i 2022 er markedsatferden, ikke tilsiget.** NO2 startet året 20 prosentpoeng under normalen. Regelen
  gir da tre ganger forventet pris som vannverdi, og modellen produserer 2,0 GW i januar mot faktisk 6,2 GW. Modellen ligger
  deretter 12–18 prosentpoeng fullere enn NVE hele året, er på normalen i november og gir 44–48 EUR/MWh i november–desember
  mot faktisk 109–257. Produsentene i 2022 godtok å ligge langt under normalen hele året; regelen trekker mot normalen.
- Med bare Norge og NTC blir nord for billig i 2022 (NO3/NO4 16/12 mot 42/24).

### Normalkurven i regelen: forventet fylling gitt startfyllingen

Regelen trekker hvert område mot historisk median fylling for uka, uansett hvor det startet. I NVEs historikk (1995–2025)
varer avvikene lenge. Tilpasset avvik(uke) ≈ avvik(uke 1) · exp(−(uke − 1)/τ) (`vannkraft.varighet_avvik`):

| | NO1 | NO2 | NO3 | NO4 | NO5 | SE1 | SE2 | SE3 | SE4 |
|---|---|---|---|---|---|---|---|---|---|
| τ (uker) | 13 | 31 | 19 | 46 | 14 | 20 | 8 | 16 | 7 |

NO2 var 23 prosentpoeng under normalen i uke 1 i 2022, og fortsatt 25 under i uke 30. Ny mulighet:
`inndata.lag(..., maalfylling="betinget")` (`--betinget`) lar regelen trekke mot normal + avviket ved start × exp(−t/τ).

Snitt avvik i månedspris / snitt avvik i fylling mot NVE (NO1–NO5, prosentpoeng):

| | 2022 Norge FRAM | 2022 Norge NTC | 2022 Sverige FRAM | 2022 Sverige NTC | 2023 Norge FRAM | 2023 Norge NTC | 2023 Sverige FRAM | 2023 Sverige NTC |
|---|---|---|---|---|---|---|---|---|
| Regel, median (standard) | 58,7 / 6,4 | 68,0 / 7,0 | 113,0 / 7,0 | 93,5 / 6,3 | **15,8** / 3,7 | **12,7** / 3,6 | 24,7 / 3,9 | 20,5 / 3,7 |
| Regel, betinget | 57,8 / **3,8** | 64,6 / **4,6** | 115,2 / **4,4** | 97,6 / **4,6** | 16,7 / 4,2 | 13,4 / 4,1 | 24,5 / 4,2 | 19,6 / 4,0 |
| Regel, alfa 0,5 (halvparten nabolandenes pris) | **52,5** / 8,9 | **56,5** / 10,1 | 104,2 / 7,4 | 84,5 / 7,4 | 16,4 / 4,1 | 14,7 / 4,5 | 26,6 / 4,0 | 23,6 / 4,1 |
| SystemSDP, ett magasin | 63,6 / 12,3 | 81,6 / 14,0 | **65,0** / 13,2 | **56,2** / 9,8 | 23,3 / 11,8 | 25,8 / 10,1 | **21,3** / 11,2 | **18,0** / 8,8 |

- **Betinget normal treffer fyllingen i 2022 mye bedre** (6,3–7,0 → 3,8–4,6 prosentpoeng). NO2 ligger på NVEs fylling
  gjennom hele året, og produksjonen i januar og november–desember er riktig (6,3 mot 6,2 GW i januar).
- **Men prisen blir nesten ikke bedre**, og for 2023 litt verre. Normalkurven var ikke hovedfeilen i 2022.
- **Hovedfeilen i 2022 er prisnivået i sør.** Med riktig produksjon blir NO2 i desember 69 mot faktisk 257 (Tyskland 252).
  Vannverdien er regionens egen simulerte pris, og den er lav: sør verdsetter vannet lavt, kablene går fulle, sør får sin
  egen lave pris, og forventningen blir lav igjen. Det er en likevekt som henger sammen, men er feil; i virkeligheten
  verdsatte NO2 vannet på kontinentalt nivå.
- **Å binde forventningen delvis til nabolandene (alfa 0,5)** løfter sør i 2022 (NO2 195 mot 211, snitt avvik 52,5), men
  gjør 2023 verre. Det er ingen alfa som er best i begge årene.
- **SystemSDP-en med Sverige er best i begge årene** (2022: 56,2 med NTC mot 93,5 med regelen; 2023: 18,0). Den setter
  prisnivået selv og treffer nord i 2022 (NO3/NO4 40/31 mot 42/24, SE1/SE2 52/53 mot 59/62), men sør blir for billig
  (NO2 152 mot 211). Fyllingen treffer dårligere (9–14 prosentpoeng). Uten Sverige er systemSDP-en dårligere enn regelen.

## Svenske linjer: flyt og NTC

Kapasitetssjekken med svensk flyt (`sjekk_kapasitet.py 2023`):

| Linje | FRAM | NTC snitt | Timer med flaskehals | Flyt ved flaskehals (median) |
|---|---|---|---|---|
| SE1→SE2 | 3300 | 2927 | 0 % | |
| SE2→SE3 | 7300 | 6288 | 23 % | 6605 (90 % av FRAM) |
| SE3→SE4 | 6200 | 4469 | 25 % | 3796 (61 %) |
| NO3→SE2 / SE2→NO3 | 600 / 1000 | 583 / 676 | 18 % / 13 % | 376 / 580 |
| NO4→SE1 / SE1→NO4 | 700 / 600 | 469 / 502 | 45 % / 5 % | 318 / 345 |
| NO1→SE3 / SE3→NO1 | 2145 / 2095 | 1518 / 1852 | 18 % / 51 % | 693 / 772 (32–37 %) |

- **SE2→SE3 var ikke flaskehalsen modellen mangler.** Den hadde 86 % av FRAM i snitt og ble brukt fullt (6600 MW) når det var
  prisforskjell. Det var prisforskjell bare 23 % av timene. SE2 var billigere enn SE3 i snitt (40 mot 52) fordi forskjellen
  var stor i de timene, ikke fordi linjen var trang hele tiden.
- At nord blir for dyrt med Sverige, må da forklares med noe annet, f.eks. svensk tilsig og produksjon i 2023 (neste steg).
- Fysisk flyt NO1↔SE3 er bare en tredjedel av FRAM ved flaskehals, men NTC er 71–88 %. Det er sløyfeflyt gjennom
  nettet; modellen bruker NTC.

## Neste steg (forslag)

1. ~~Budkurve som standard~~ (gjort: 5 trinn, spredning 0,5). Med systemSDP-en, Sverige og NTC for 2023: snitt avvik
   18,7 mot 21,9 uten; NO3/NO4 43/40 og SE1/SE2 42/43 (faktisk 39/30 og 40).
2. ~~Tilsig per område fra faktisk produksjon~~ (gjort). ~~Normalkurven~~ (betinget normal som valg; hjelper fyllingen,
   ikke prisen).
3. **Prisnivået i sør i et år som 2022:** systemSDP-en med Sverige er best, men sør blir for billig og fyllingen treffer
   dårligere. Neste: systemSDP med to regioner (nord/sør) for 2022, der flaskehalsen mellom dem faktisk var bindende,
   og/eller betinget normal i systemSDP-ens justering per område.
4. **Faktisk svensk tilsig for 2023** (produksjon og fylling per område fra ENTSO-E, nå hentet). Det kan forklare noe av
   prisnivået i Norrland.
5. **Sesongen i systemSDP:** prisforventning for neste år (`neste_aar`) og en myk nedre grense på magasinet, se
   [systemsdp.md](systemsdp.md).

# Forsyningssikkerhet i de verste timene

> 7. desember 2026. Årsprisen sier lite om de få timene der det er trangt. `kraftnorge/forsyning.py` regner
> nøkkeltall for de verste timene i hver kjøring (slås på med `scenario.kjor_vaeraar(forsyning=True)`), og
> `verktoy/regn_forsyning.py` regner dem for ett valg om gangen (162 kjøringer, ferdige 8. desember 2026). Appen viser dem i kortet «De verste
> timene: er det nok strøm?».

## Hva som måles

For Norge, nord (NO3, NO4) og sør (NO1, NO2, NO5), per værår:

| Tall | Hva |
|---|---|
| Udekket forbruk (GWh, timer) | forbruk modellen ikke klarer å dekke (prisen når taket, 4000 EUR/MWh): rasjonering |
| Laveste fylling (%) | den laveste fyllingen i magasinene i løpet av året |
| Timer med knapphetspris | timer der prisen er over 1,5 × prisnivået i Europa i scenarioet (krise 300, normal 120, lav 60 EUR/MWh) |
| De 100 dyreste timene (EUR/MWh) | snittprisen i de 100 dyreste timene; høyeste timepris er også lagret |
| Laveste margin uten import (GW) | vannkraft (turbinene, høyst det som er i magasinet) + vind + annet (også kjernekraft) + fleksibelt forbruk som kan kobles ut − forbruket, i den strammeste timen |
| Laveste margin med import (GW) | det samme pluss det linjene inn til området kan føre den timen |

## Første test (krise, 2023-systemet)

Ett kaldt år (2010) og ett tørt (1996), uten utbygging og med 20 TWh ny industri i nord (uten nytt nett):

| | Uten, 2010 | Uten, 1996 | Industri i nord 20, 2010 | Industri i nord 20, 1996 |
|---|---|---|---|---|
| Laveste margin uten import, nord (GW) | 3,6 | 3,7 | 1,1 | 1,4 |
| Laveste margin uten import, Norge (GW) | 12,2 | 13,6 | 9,7 | 11,1 |
| Høyeste timepris, nord (EUR/MWh) | 346 | 383 | 1996 | 1216 |
| Timer over 300 EUR/MWh, nord | 287 | 215 | 3897 | 2631 |
| Udekket forbruk | 0 | 0 | 0 | 0 |

- **Norge har nok effekt:** selv i den strammeste timen kan vannkraften i Norge dekke forbruket med 10–14 GW til
  overs. Knappheten i Norge er energi (vann i magasinene), ikke effekt.
- **Knappheten viser seg som pris, ikke som utkobling:** vannverdiene stiger når magasinene tømmes, så prisen stiger
  lenge før forbruket ikke kan dekkes. Modellen kobler nesten aldri ut forbruk. Derfor måles knapphet som timer med
  svært høy pris og lav fylling.
- **Nord blir trangt med mye ny industri uten nett:** marginen i nord faller fra ca. 3,6 til ca. 1,1 GW, og prisen
  er over 300 EUR/MWh i 3–4 000 timer i stedet for ca. 250.

## Alle valgene, ett år om gangen

Alle 162 kjøringene: 27 valg, med og uten nytt nett, i tre scenarioer, over 29 værår, hvert år fra normal fylling.
Timer med knapphetspris er medianen over værårene. Laveste margin uten import er den strammeste timen i alle værårene.

| Valg (uten nytt nett) | Knapphetstimer nord, normal / krise | Knapphetstimer sør, normal / krise | Laveste margin nord (GW) | Laveste margin Norge (GW) |
|---|---|---|---|---|
| Ingen utbygging | 0 / 0 | 7 / 86 | 3,1 | 12,2 |
| Industri i nord 10 TWh | 0 / 39 | 11 / 145 | 1,9 | 10,9 |
| Industri i nord 20 TWh | **654 / 1731** | 73 / 274 | **0,7** | 9,6 |
| Industri i nord 20 TWh, med nytt nett | 42 / 322 | 43 / 256 | 0,7 | 9,6 |
| Industri i sør 20 TWh | 0 / 18 | **478 / 742** | 3,0 | 9,5 |
| Elbiler 10 TWh | 0 / 3 | 89 / 248 | 2,3 | 9,8 |
| Bedre bygg 10 TWh | 0 / 0 | 0 / 1 | 4,0 | 14,8 |
| Vind på land i nord 20 TWh | 0 / 0 | 0 / 52 | 3,6 | 13,4 |
| Kjernekraft i Midt-Norge 20 TWh | 0 / 0 | 0 / 40 | 5,7 | 14,8 |
| Havvind i sør 20 TWh | 0 / 0 | 0 / 0 | 3,1 | 12,8 |
| Sol på tak 20 TWh | 0 / 0 | 0 / 0 | 3,2 | 12,6 |
| Mer effekt i vannkraften 5 GW | 0 / 0 | 0 / 28 | 4,6 | 17,2 |
| Pumpekraft på Sørlandet 2 GW | 0 / 0 | 0 / 49 | 3,1 | 14,2 |
| Batterier 2 GW | 0 / 0 | 2 / 74 | 3,1 | 12,2 |

- **I normal og krise gir ingen valg udekket forbruk i ett enkelt år** når magasinene er normalt fylt 1. januar. Det
  skjer bare med tørre år på rad (se under).
- **I lav (lave priser i Europa) kan det skje i det tørreste året, 1996:** vannet er lite verdt, så det brukes tidlig.
  Uten utbygging gir det 4 GWh, med industri i nord 10 TWh 41 GWh og med 20 TWh 231 GWh (verst i 2010). Med nytt nett
  er det ingenting udekket for noen valg.
- **Industri i nord uten nett er det eneste valget som gjør nord trangt:** marginen faller til 0,7 GW, og prisen er
  høy i flere hundre timer i et vanlig år. Nytt nett tar det meste bort i normal, men ikke i krisen.
- **Stort nytt forbruk i sør (industri, elbiler)** gir flere dyre timer i sør. Det er mer pris enn mangel: marginen i
  Norge er fortsatt 9–10 GW.
- **Bedre bygg, mer effekt i vannkraften og pumpekraft gir mest margin.** Bedre bygg senker toppen i forbruket.
  Turbinene og pumpekraften gir mer effekt å kjøre i den kaldeste timen.
- **Batteriene teller ikke med i marginen**, fordi de bare har energi til noen timer. De tar likevel bort noen av de
  dyreste timene i sør.
- **Med nytt nett kan det bli flere dyre timer i sør** når det bygges mye i nord (kjernekraft eller vind 20 TWh:
  16 timer i normal mot 0), fordi prisene jevnes ut mellom nord og sør.

## Tørre år på rad

> Kode: `scenario.kjor_rekker`, `python verktoy/torre_aar.py` → `data/resultater/torre_aar/`.

Ellers regnes hvert værår for seg med normal fylling 1. januar (68 %). Den største risikoen for Norge er likevel at
magasinene ikke fylles opp mellom to tørre år. Her er korte rekker regnet etter hverandre, der fyllingen ved slutten
av et år er starten på det neste:

- **1996 og 2010 alene:** de to tørreste årene (tilsig 96 og 107 TWh, mot 130–140 i et vanlig år).
- **1996–1997, 2009–2010 og 2002–2003:** de tørreste parene som faktisk kom etter hverandre (ca. 240 TWh på to år).
- **2010–1996:** en konstruert påkjenning, de to tørreste årene rett etter hverandre (204 TWh på to år).

Tallene gjelder det andre året i rekken (for ett år: det året), for ett valg om gangen. Udekket forbruk i Norge,
GWh (timer), scenario normal:

| | 1996 | 2010 | 1996–1997 | 2009–2010 | 2002–2003 | 2010–1996 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 0 | 0 | 46 (111 t) | 0 | 0 | 465 (548 t) |
| Ingen utbygging, nytt nett | 0 | 0 | 3 (8 t) | 0 | 0 | 24 (108 t) |
| Industri i nord 10 TWh | 0 | 0 | 165 (215 t) | 76 (148 t) | 56 (81 t) | 892 (751 t) |
| Industri i nord 10 TWh, nytt nett | 0 | 0 | 1 (3 t) | 0 | 0 | 109 (202 t) |
| Industri i nord 20 TWh | 0 | 0 | 455 (501 t) | 400 (418 t) | 160 (166 t) | 2656 (1712 t) |
| Industri i nord 20 TWh, nytt nett | 0 | 0 | 3 (8 t) | 0 | 0 | 347 (334 t) |
| Industri i sør 10 TWh | 0 | 0 | 31 (106 t) | 0 | 0 | 491 (535 t) |
| Industri i sør 20 TWh | 0 | 0 | 26 (76 t) | 0 | 0 | 567 (510 t) |
| Industri i sør 20 TWh, nytt nett | 0 | 0 | 1 (4 t) | 0 | 0 | 188 (234 t) |
| Elbiler i hele landet 10 TWh | 0 | 0 | 90 (134 t) | 1 (6 t) | 0 | 712 (611 t) |
| Bedre bygg i hele landet 10 TWh | 0 | 0 | 9 (55 t) | 0 | 0 | 231 (424 t) |
| Vind på land i nord 10 TWh | 0 | 0 | 17 (64 t) | 0 | 0 | 263 (387 t) |
| Vind på land i nord 20 TWh | 0 | 0 | 0 | 0 | 0 | 127 (328 t) |
| Havvind i sør 10 TWh | 0 | 0 | 57 (145 t) | 12 (41 t) | 0 | 540 (572 t) |
| Havvind i sør 20 TWh | 0 | 0 | 71 (160 t) | 20 (62 t) | 15 (53 t) | 611 (616 t) |
| Kjernekraft i Midt-Norge 10 TWh | 0 | 0 | 22 (97 t) | 0 | 0 | 96 (281 t) |
| Kjernekraft på Østlandet 10 TWh | 0 | 0 | 61 (148 t) | 11 (37 t) | 0 | 457 (546 t) |
| Solceller på tak 20 TWh | 0 | 0 | 13 (49 t) | 0 | 0 | 216 (318 t) |
| Opprusting av vannkraft 10 TWh | 0 | 0 | 22 (86 t) | 0 | 0 | 418 (516 t) |
| Mer effekt i vannkraften 5 GW | 0 | 0 | 75 (184 t) | 42 (82 t) | 17 (59 t) | 512 (562 t) |
| Pumpekraft på Sørlandet 2 GW | 0 | 0 | 48 (115 t) | 0 | 0 | 477 (552 t) |

Scenario krise:

| | 1996 | 2010 | 1996–1997 | 2009–2010 | 2002–2003 | 2010–1996 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 0 | 0 | 0 | 0 | 0 | 170 (273 t) |
| Ingen utbygging, nytt nett | 0 | 0 | 0 | 0 | 0 | 0 |
| Industri i nord 10 TWh | 0 | 0 | 0 | 0 | 0 | 465 (507 t) |
| Industri i nord 10 TWh, nytt nett | 0 | 0 | 0 | 0 | 0 | 1 (3 t) |
| Industri i nord 20 TWh | 0 | 0 | 168 (188 t) | 0 | 0 | 1523 (1115 t) |
| Industri i nord 20 TWh, nytt nett | 0 | 0 | 0 | 0 | 0 | 14 (41 t) |
| Industri i sør 10 TWh | 0 | 0 | 0 | 0 | 0 | 154 (233 t) |
| Industri i sør 20 TWh | 0 | 0 | 0 | 0 | 0 | 118 (184 t) |
| Industri i sør 20 TWh, nytt nett | 0 | 0 | 0 | 0 | 0 | 11 (31 t) |
| Elbiler i hele landet 10 TWh | 0 | 0 | 0 | 0 | 0 | 255 (301 t) |
| Bedre bygg i hele landet 10 TWh | 0 | 0 | 0 | 0 | 0 | 77 (176 t) |
| Vind på land i nord 10 TWh | 0 | 0 | 0 | 0 | 0 | 78 (197 t) |
| Vind på land i nord 20 TWh | 0 | 0 | 0 | 0 | 0 | 41 (187 t) |
| Havvind i sør 10 TWh | 0 | 0 | 0 | 0 | 0 | 227 (351 t) |
| Havvind i sør 20 TWh | 0 | 0 | 0 | 0 | 0 | 275 (379 t) |
| Kjernekraft i Midt-Norge 10 TWh | 0 | 0 | 0 | 0 | 0 | 39 (176 t) |
| Kjernekraft på Østlandet 10 TWh | 0 | 0 | 0 | 0 | 0 | 208 (327 t) |
| Solceller på tak 20 TWh | 0 | 0 | 0 | 0 | 0 | 107 (203 t) |
| Opprusting av vannkraft 10 TWh | 0 | 0 | 0 | 0 | 0 | 176 (300 t) |
| Mer effekt i vannkraften 5 GW | 0 | 0 | 0 | 0 | 0 | 260 (367 t) |
| Pumpekraft på Sørlandet 2 GW | 0 | 0 | 0 | 0 | 0 | 178 (281 t) |

Pris i Norge det andre året, EUR/MWh, normal:

| | 1996 | 2010 | 1996–1997 | 2009–2010 | 2002–2003 | 2010–1996 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 82 | 75 | 83 | 79 | 79 | 172 |
| Ingen utbygging, nytt nett | 81 | 74 | 74 | 79 | 81 | 129 |
| Industri i nord 10 TWh | 91 | 84 | 109 | 105 | 97 | 222 |
| Industri i nord 10 TWh, nytt nett | 89 | 83 | 81 | 88 | 88 | 174 |
| Industri i nord 20 TWh | 106 | 105 | 164 | 162 | 118 | 406 |
| Industri i nord 20 TWh, nytt nett | 99 | 93 | 92 | 98 | 96 | 237 |
| Industri i sør 10 TWh | 91 | 84 | 87 | 87 | 87 | 183 |
| Industri i sør 20 TWh | 101 | 93 | 95 | 95 | 94 | 208 |
| Industri i sør 20 TWh, nytt nett | 98 | 92 | 89 | 95 | 95 | 199 |
| Elbiler i hele landet 10 TWh | 91 | 84 | 96 | 89 | 87 | 197 |
| Bedre bygg i hele landet 10 TWh | 72 | 65 | 67 | 70 | 71 | 145 |
| Vind på land i nord 10 TWh | 75 | 68 | 67 | 70 | 70 | 135 |
| Vind på land i nord 20 TWh | 70 | 61 | 56 | 64 | 65 | 103 |
| Havvind i sør 10 TWh | 74 | 68 | 80 | 76 | 74 | 174 |
| Havvind i sør 20 TWh | 66 | 60 | 75 | 71 | 72 | 178 |
| Kjernekraft i Midt-Norge 10 TWh | 73 | 67 | 70 | 70 | 69 | 110 |
| Kjernekraft på Østlandet 10 TWh | 73 | 66 | 79 | 75 | 72 | 161 |
| Solceller på tak 20 TWh | 67 | 60 | 60 | 64 | 65 | 126 |
| Opprusting av vannkraft 10 TWh | 77 | 70 | 71 | 73 | 74 | 161 |
| Mer effekt i vannkraften 5 GW | 80 | 73 | 92 | 89 | 87 | 178 |
| Pumpekraft på Sørlandet 2 GW | 82 | 75 | 84 | 79 | 80 | 174 |

Fyllingen 1. januar det andre året (normal, ingen utbygging): 37 % (1997), 62 % (2010), 48 % (2003), 41 % (1996 etter
2010). Laveste fylling i løpet av året: 9–12 %, mot 14 % når et tørt år starter fra normal fylling.

- **Dagens system klarer de tørre parene som faktisk har kommet** (som i virkeligheten: 1996 og 2002–2003 ga høye
  priser, men ikke rasjonering). Unntaket er en liten mengde udekket forbruk våren 1997 (46 GWh), før snøsmeltingen,
  etter en høst med 37 % fylling.
- **Ett tørt år alene sier lite om risikoen.** Uten tørre år på rad blir det aldri udekket forbruk, uansett valg.
  Med den konstruerte påkjenningen (2010 og så 1996) blir det udekket forbruk også i dag (0,5 TWh i normal), og
  prisen dobles.
- **Nord er flaskehalsen.** I påkjenningen er 348 av 465 GWh udekket forbruk i nord. Nytt nett nord–sør alene fjerner
  nesten alt (24 GWh, og ingenting i krisen): da kan sør hjelpe nord.
- **Industri i nord uten nytt nett er det klart mest sårbare valget:** 10 TWh gir udekket forbruk i alle de tre
  historiske parene i normal (56–165 GWh), 20 TWh 160–455 GWh og 2,7 TWh i påkjenningen, nesten alt i nord. Prisen i
  NO3 blir 300–900 EUR/MWh. Med nytt nett nord–sør forsvinner nesten alt i de historiske parene. Industrien i nord
  tåler altså vanlige år, men ikke tørre år på rad, uten mer nett. I krisen holdes mer vann igjen, og bare 20 TWh i
  1996–97 gir udekket forbruk i de historiske parene.
- **Ny produksjon i nord hjelper mest:** vind på land i nord (20 TWh: ingen udekket forbruk i de historiske parene,
  påkjenningen ned fra 465 til 127 GWh) og kjernekraft i Midt-Norge (10 TWh: ned til 96 GWh). Vind og kjernekraft gir
  energi uavhengig av tilsiget, så vannet kan spares.
- **Ny produksjon i sør hjelper ikke**, og gjør det litt verre: havvind i sør (20 TWh: 611 GWh) og kjernekraft på
  Østlandet (457 GWh). Den kommer ikke fram til nord uten mer nett, og den senker vannverdiene, så det brukes litt
  mer vann det første tørre året (fylling 40 mot 41 % før det andre). Det samme gjelder større turbiner (512 GWh).
- **Sol på tak (20 TWh) og bedre bygg (10 TWh) halverer påkjenningen** (216 og 231 GWh): de er spredt over hele
  landet, også i nord. Elbiler (10 TWh) gjør den verre (712 GWh).
- **Opprusting og pumpekraft** endrer lite: opprustingen gir mindre når det er tørt (den er en andel av tilsiget), og
  pumpekraft flytter bare energi.
- **I krisen blir det mindre udekket forbruk enn i normal**, fordi høye vannverdier gjør at produsentene holder
  igjen mer vann (fylling 53 mot 41 % før det andre året i påkjenningen). Prisene er høyere hele tiden.

Udekket forbruk i modellen betyr at prisen når taket (4000 EUR/MWh) fordi det ikke er nok vann eller import.
Modellen har bare det fleksible forbruket (2500 MW) å koble ut, ingen reservekraft, ingen ekstra sparing når prisen
er svært høy, og Sverige er like tørr samme år (samme værår). Tallene er derfor et tegn på at det trengs tiltak
(rasjonering, sparing, reservekraft), ikke et anslag på hvor mye som faktisk må kobles ut. De er best til å
sammenligne valg.

### Pakker: ny industri sammen med ny produksjon

Udekket forbruk (GWh) det andre året, scenario normal (krise i parentes for påkjenningen):

| Pakke | 1996–97 | 2009–10 | 2002–03 | 2010–1996 |
|---|---|---|---|---|
| Ingen utbygging | 46 | 0 | 0 | 465 (170) |
| Industri i nord 20 TWh | 455 | 400 | 160 | 2656 (1523) |
| Industri i nord 20 + vind på land i nord 20 | 26 | 67 | 0 | 792 (363) |
| Industri i nord 20 + vind i nord 20, nytt nett | 0 | 0 | 0 | 141 (0) |
| Industri i nord 20 + kjernekraft i Midt-Norge 20 | 27 | 0 | 0 | **128** (43) |
| Industri i nord 20 + havvind i sør 20, nytt nett | 27 | 0 | 0 | 788 (71) |
| Industri i nord 20, bare nytt nett | 2 | 0 | 0 | 347 (14) |
| Industri i nord 10 + vind i nord 10 | 33 | 14 | 0 | 638 (248) |
| Industri i nord 10 + vind i nord 20 | 20 | 0 | 0 | 380 (131) |
| Industri i nord 10 + kjernekraft i Midt-Norge 10 | 24 | 0 | 0 | 188 (44) |
| Industri i sør 20 + havvind i sør 20 | 58 | 0 | 0 | 821 (279) |
| Industri i sør 20 + kjernekraft på Østlandet 20 | 51 | 0 | 0 | 472 (193) |

- **Ny kraft i nord tar bort det meste av problemet med industri i nord** i de historiske parene. Like mye vind som
  industri (20 + 20) gir 0–67 GWh i stedet for 160–455.
- **Men vind er ikke like god som kjernekraft i tørre år.** I påkjenningen er vind og industri 20 + 20 (792 GWh)
  verre enn dagens system (465), mens kjernekraft og industri 20 + 20 (128) er bedre. De tørreste årene var også
  stille: vinden i nord ga 8–14 % mindre enn normalt i 1996 og 2010, og vintrene ga ca. 20 % mindre enn i andre
  år. Vinden senker dessuten vannverdiene, så det brukes mer vann det første året. Kjernekraften gir det samme hvert
  år og full effekt hele vinteren.
- **Nytt nett er det som virker best sammen med industri i nord:** vind 20 + industri 20 med nytt nett gir 141 GWh i
  påkjenningen og ingenting i krisen.
- **Havvind i sør hjelper ikke industri i nord** i tørre år, heller ikke med nytt nett (788 GWh i påkjenningen, mot
  347 med bare nett).
- **Industri i sør med like mye ny kraft i sør** er omtrent som i dag i de historiske parene, men verre i
  påkjenningen med havvind (821).

### Hvor sikre er tallene? Følsomhetstester

Tre forutsetninger endret én om gangen (`verktoy/torre_aar_folsomhet.py`, scenario normal), påkjenningen 2010–1996,
GWh udekket forbruk det andre året:

| Valg | Som før | Ekstra sparing | Sverige i et vanlig år | Lav fylling 1. januar |
|---|---|---|---|---|
| Ingen utbygging | 465 | 207 | 275 | 514 |
| Nytt nett | 24 | 3 | 5 | 36 |
| Industri i nord 10 TWh | 892 | 496 | 667 | 978 |
| Industri i nord 20 TWh | 2656 | 1416 | 2333 | 3681 |
| Industri i nord 20 TWh, nytt nett | 347 | 63 | 122 | 480 |
| Vind på land i nord 20 TWh | 127 | 52 | 94 | 167 |
| Havvind i sør 20 TWh | 611 | 295 | 447 | 648 |

- **Ekstra sparing:** 1000 MW kobles ut ved 500 EUR/MWh og 1000 MW til ved 1500 EUR/MWh (ca. 10 + 10 % av det
  alminnelige forbruket), i tillegg til det fleksible forbruket. Det omtrent halverer tallene.
- **Sverige i et vanlig år** (tilsiget fra 2009) i stedet for like tørr som Norge: ca. 10–40 % mindre. Tørre år i
  Norge og Sverige henger sammen (korrelasjon 0,86), så det er mest realistisk at begge er tørre.
- **Lav fylling 1. januar** (80 % av normalt, ca. 54 % i stedet for 68 %, som etter høsten 2022): litt verre i
  påkjenningen, men **da gir også ett enkelt tørt år udekket forbruk i dagens system** (1996: 136 GWh; 2010: 62 GWh),
  og alle de historiske parene gir 38–56 GWh.
- **Rekkefølgen mellom valgene er den samme i alle testene:** nytt nett hjelper mest, industri i nord uten nett er
  verst, vind i nord hjelper og havvind i sør gjør det litt verre. Konklusjonene holder, men mengdene kan være
  halvparten eller noe mer.

## Begrensninger

- Ingen reserver (Statnett holder av effekt til reserver), ingen feil på kraftverk eller linjer, og ingen
  flaskehalser inne i hvert område. Marginene er derfor bedre enn i virkeligheten; tallene er best til å sammenligne
  valg.
- Ett år om gangen med normal startfylling. Tørre år på rad er regnet for seg (se under).
- Regnet for ett valg om gangen. Spillvarme og Europa-valgene er ikke med.
- Lokale nettgrenser (om nettet i en kommune tåler mer forbruk) er ikke med; se køen for tilknytning i appen.

# Forsyningssikkerhet i de verste timene

> 7. desember 2026. Årsprisen sier lite om de få timene der det er trangt. `kraftnorge/forsyning.py` regner
> nøkkeltall for de verste timene i hver kjøring (slås på med `scenario.kjor_vaeraar(forsyning=True)`), og
> `verktoy/regn_forsyning.py` regner dem for ett valg om gangen (102 kjøringer). Appen viser dem i kortet «De verste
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

## Tørre år på rad

> Kode: `scenario.kjor_rekker`, `python verktoy/torre_aar.py` → `data/resultater/torre_aar/`.

Ellers regnes hvert værår for seg med normal fylling 1. januar (68 %). Den største risikoen for Norge er likevel at
magasinene ikke fylles opp mellom to tørre år. Her er korte rekker regnet etter hverandre, der fyllingen ved slutten
av et år er starten på det neste:

- **1996 og 2010 alene:** de to tørreste årene (tilsig 96 og 107 TWh, mot 130–140 i et vanlig år).
- **1996–1997, 2009–2010 og 2002–2003:** de tørreste parene som faktisk kom etter hverandre (ca. 240 TWh på to år).
- **2010–1996:** en konstruert påkjenning, de to tørreste årene rett etter hverandre (204 TWh på to år).

Tallene gjelder det andre året i rekken (for ett år: det året). Udekket forbruk i Norge, GWh (timer), scenario
normal:

| | 1996 | 2010 | 1996–1997 | 2009–2010 | 2002–2003 | 2010–1996 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 0 | 0 | 46 (111 t) | 0 | 0 | 465 (548 t) |
| Industri i nord 10 TWh | 0 | 0 | 165 (215 t) | 76 (148 t) | 56 (81 t) | 892 (751 t) |
| Industri i nord 20 TWh | 0 | 0 | 455 (501 t) | 400 (418 t) | 160 (166 t) | 2656 (1712 t) |
| Industri i nord 20 TWh, nytt nett | 0 | 0 | 3 (8 t) | 0 | 0 | 347 (334 t) |
| Industri i sør 20 TWh | 0 | 0 | 26 (76 t) | 0 | 0 | 567 (510 t) |
| Vind på land i nord 20 TWh | 0 | 0 | 0 | 0 | 0 | 127 (328 t) |
| Opprusting av vannkraft 10 TWh | 0 | 0 | 22 (86 t) | 0 | 0 | 418 (516 t) |

Scenario krise:

| | 1996 | 2010 | 1996–1997 | 2009–2010 | 2002–2003 | 2010–1996 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 0 | 0 | 0 | 0 | 0 | 170 (273 t) |
| Industri i nord 10 TWh | 0 | 0 | 0 | 0 | 0 | 465 (507 t) |
| Industri i nord 20 TWh | 0 | 0 | 168 (188 t) | 0 | 0 | 1523 (1115 t) |
| Industri i nord 20 TWh, nytt nett | 0 | 0 | 0 | 0 | 0 | 14 (41 t) |
| Industri i sør 20 TWh | 0 | 0 | 0 | 0 | 0 | 118 (184 t) |
| Vind på land i nord 20 TWh | 0 | 0 | 0 | 0 | 0 | 41 (187 t) |
| Opprusting av vannkraft 10 TWh | 0 | 0 | 0 | 0 | 0 | 176 (300 t) |

Pris i Norge det andre året, EUR/MWh, normal:

| | 1996 | 2010 | 1996–1997 | 2009–2010 | 2002–2003 | 2010–1996 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 82 | 75 | 83 | 79 | 79 | 172 |
| Industri i nord 10 TWh | 91 | 84 | 109 | 105 | 97 | 222 |
| Industri i nord 20 TWh | 106 | 105 | 164 | 162 | 118 | 406 |
| Industri i nord 20 TWh, nytt nett | 99 | 93 | 92 | 98 | 96 | 237 |
| Industri i sør 20 TWh | 101 | 93 | 95 | 95 | 94 | 208 |
| Vind på land i nord 20 TWh | 70 | 61 | 56 | 64 | 65 | 103 |
| Opprusting av vannkraft 10 TWh | 77 | 70 | 71 | 73 | 74 | 161 |

Fyllingen 1. januar det andre året (normal, ingen utbygging): 37 % (1997), 62 % (2010), 48 % (2003), 41 % (1996 etter
2010). Laveste fylling i løpet av året: 9–12 %, mot 14 % når et tørt år starter fra normal fylling.

- **Dagens system klarer de tørre parene som faktisk har kommet** (som i virkeligheten: 1996 og 2002–2003 ga høye
  priser, men ikke rasjonering). Unntaket er en liten mengde udekket forbruk våren 1997 (46 GWh), før snøsmeltingen,
  etter en høst med 37 % fylling.
- **Ett tørt år alene sier lite om risikoen.** Uten tørre år på rad blir det aldri udekket forbruk, uansett valg.
  Med den konstruerte påkjenningen (2010 og så 1996) blir det udekket forbruk også i dag (0,5 TWh i normal), og
  prisen dobles.
- **20 TWh industri i nord uten nytt nett er det klart mest sårbare valget:** udekket forbruk i alle de tre
  historiske parene (160–455 GWh i normal), og 2,7 TWh i påkjenningen, nesten alt i nord. Prisen i NO3 blir
  300–900 EUR/MWh. Med nytt nett nord–sør forsvinner nesten alt i de historiske parene. Industrien i nord tåler
  altså vanlige år, men ikke tørre år på rad, uten mer nett. Også 10 TWh gir udekket forbruk i alle de historiske parene i normal
  (56–165 GWh), men ikke i krisen, der mer vann holdes igjen.
- **Industri i sør** gjør påkjenningen litt verre (567 mot 465 GWh), men klarer de historiske parene.
- **Vind i nord hjelper mest** av valgene her: ingen udekket forbruk i de historiske parene, og påkjenningen går ned
  fra 465 til 127 GWh. Vinden gir energi uavhengig av tilsiget, så vannet kan spares. Opprusting av vannkraften
  (10 TWh) gir mer vann, men mindre når det er tørt (opprustingen er en andel av tilsiget), og hjelper lite.
- **I krisen blir det mindre udekket forbruk enn i normal**, fordi høye vannverdier gjør at produsentene holder
  igjen mer vann (fylling 53 mot 41 % før det andre året i påkjenningen). Prisene er høyere hele tiden.

Udekket forbruk i modellen betyr at prisen når taket (4000 EUR/MWh) fordi det ikke er nok vann eller import.
Modellen har bare det fleksible forbruket (2500 MW) å koble ut, ingen reservekraft, ingen ekstra sparing når prisen
er svært høy, og Sverige er like tørr samme år (samme værår). Tallene er derfor et tegn på at det trengs tiltak
(rasjonering, sparing, reservekraft), ikke et anslag på hvor mye som faktisk må kobles ut. De er best til å
sammenligne valg.

## Begrensninger

- Ingen reserver (Statnett holder av effekt til reserver), ingen feil på kraftverk eller linjer, og ingen
  flaskehalser inne i hvert område. Marginene er derfor bedre enn i virkeligheten; tallene er best til å sammenligne
  valg.
- Ett år om gangen med normal startfylling. Tørre år på rad er regnet for seg (se under).
- Regnet for ett valg om gangen. Spillvarme og Europa-valgene er ikke med.
- Lokale nettgrenser (om nettet i en kommune tåler mer forbruk) er ikke med; se køen for tilknytning i appen.

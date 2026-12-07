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

## Begrensninger

- Ingen reserver (Statnett holder av effekt til reserver), ingen feil på kraftverk eller linjer, og ingen
  flaskehalser inne i hvert område. Marginene er derfor bedre enn i virkeligheten; tallene er best til å sammenligne
  valg.
- Ett år om gangen med normal startfylling: flere tørre år på rad (som 2002–2003, 2010–2011) er ikke med.
  `scenario.kjor_rekke` kan regne år etter hverandre.
- Regnet for ett valg om gangen. Spillvarme og Europa-valgene er ikke med.
- Lokale nettgrenser (om nettet i en kommune tåler mer forbruk) er ikke med; se køen for tilknytning i appen.

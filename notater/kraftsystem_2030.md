# Kraftsystemet i 2030

> 9. desember 2026. Simulatoren regner ellers med kraftsystemet i 2023. Her er forbruket og produksjonen satt til det
> NVE og Statnett venter i 2030 (`kraftnorge/grunnlag.py`), og kjernen av valgene er regnet på nytt
> (`verktoy/forhandsberegn.py --2030`, 474 kombinasjoner; tørre år på rad: `verktoy/torre_aar.py --2030`). I appen
> velges det under «Kraftsystemet».

## Hva som er endret

Kilder: NVE (2026) *Status og utvikling i kraftsystemet 2025–2030* (rapport 17/2026) og Statnett (2025)
*Kortsiktig markedsanalyse 2025–2030*. De er nesten enige:

- **Forbruket** øker til ca. 157 TWh i 2030. Det meste er datasentre (3 → 8 TWh), elektrifisering av sokkelen og
  Melkøya, transport og noe industri.
- **Produksjonen** øker bare ca. 4 TWh: vannkraft +3 og sol +1. Ingen ny vindkraft før 2030.
- **Kraftoverskuddet** i et normalår faller fra ca. 22 TWh i 2023 til ca. 4 TWh i 2030. Fallet er størst i
  Nord-Norge (fra ca. 9 til 4,5 TWh fra 2025 til 2030).

Slik er det lagt inn:

| Område | Fall i kraftbalansen (TWh) | Nytt forbruk, flatt over året (TWh) |
|---|---|---|
| NO1 Øst | 3,8 | 4,8 |
| NO2 Sør | 3,8 | 5,4 |
| NO3 Midt | 3,8 | 4,9 |
| NO4 Nord | 5,5 | 6,4 |
| NO5 Vest | 1,9 | 2,6 |
| Sum | 18,8 | 24,1 |

- Vannkraft +2,3 TWh og sol +1,4 TWh, fordelt som valgene «opprusting» og «solceller på tak».
- Vindkraften er satt til normalårsnivået for dagens anlegg (15,5 TWh; 2023 var et svakt vindår).
- Det nye forbruket er fallet i kraftbalansen pluss den nye produksjonen i området. Forbruket i modellen blir ca.
  159 TWh (NVE: 157).
- **Som i dag:** Sverige, nettet i Norge, kablene til utlandet og Europa (prisnivået velges i scenarioet). Statnetts
  nettforsterkninger før 2030 er ikke med.

## Resultater: pris

Median over 29 værår, scenario normal, EUR/MWh (øre/kWh i parentes, 11,5 kr/EUR):

| Valg | Norge i dag | Norge 2030 | NO3 i dag | NO3 2030 | Eksport i dag (TWh) | Eksport 2030 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 60,0 (69) | 74,8 (86) | 54,1 | 71,9 | 20 | 10 |
| Nytt nett nord–sør | 59,1 | 74,0 | 55,8 | 72,8 | 21 | 10 |
| Industri i nord 20 TWh | 79,0 | 114,7 | 88,9 | 156,5 | 11 | 0 |
| Industri i nord 20 TWh, nytt nett | 75,0 | 92,0 | 75,5 | 94,5 | 10 | −3 |
| Industri i sør 20 TWh | 77,1 | 91,1 | 62,9 | 81,8 | 7 | −5 |
| Vind på land i nord 20 TWh | 45,4 | 59,8 | 23,3 | 42,0 | 26 | 18 |
| Havvind i sør 20 TWh | 42,5 | 59,6 | 43,5 | 61,8 | 31 | 22 |
| Sol på tak 20 TWh | 44,4 | 60,3 | 40,9 | 58,1 | 30 | 21 |
| Industri og vind i nord, 20 + 20 TWh | 59,4 | 75,6 | 56,3 | 76,3 | 20 | 10 |
| Industri og kjernekraft i nord, 20 + 20 TWh | 58,0 | 75,2 | 46,5 | 61,8 | 20 | 10 |

Med krisepriser blir prisen i Norge 202 EUR/MWh i 2030 uten utbygging (163 i dag), og Norge eksporterer nesten
ingenting netto i et vanlig år. 20 TWh industri i nord uten nytt nett gir da 578 EUR/MWh i Midt-Norge (262 i dag).
Med lave priser: 33 EUR/MWh (25 i dag).

## Resultater: tørre år på rad

Scenario normal: forbruk som ikke kan dekkes det andre året (GWh), med fylling 1. januar før det andre året i parentes
(% av magasinene; samme rekker som i [forsyningssikkerhet](forsyningssikkerhet.md)):

| Valg | Tørre par slik de har skjedd, i dag | Det samme, 2030 | 2010, så 1996, i dag | 2010, så 1996, 2030 |
|---|---|---|---|---|
| Ingen utbygging | 0–46 | 8–160 | 465 (41 %) | 1 000 (40 %) |
| Nytt nett nord–sør | 0–3 | 0–7 | 24 | 271 |
| Industri i nord 20 TWh | 160–455 | 790–4 680 | 2 660 (36 %) | 11 430 (29 %) |
| Industri i nord 20 TWh, nytt nett | 0–2 | 0–72 | 347 | 2 950 |
| Industri i sør 20 TWh | 0–26 | 0–101 | 567 | 1 490 |
| Vind på land i nord 20 TWh | 0 | 0–16 | 127 | 431 |
| Havvind i sør 20 TWh | 15–71 | 80–196 | 611 | 1 330 |
| Industri og vind i nord, 20 + 20 TWh | 0–67 | 0–232 | 792 | 1 500 |
| Industri og kjernekraft i nord, 20 + 20 TWh | 0–27 | 0–61 | 128 | 400 |

«Tørre par slik de har skjedd» er 1996–97, 2002–03 og 2009–10.

- **Forsyningen blir mer sårbar i 2030:** de to tørreste årene rett etter hverandre gir omtrent dobbelt så mye forbruk
  som ikke kan dekkes (1 000 mot 465 GWh), og også de tørre parene vi har sett gir litt mangel.
- **Med 20 TWh ny industri i nord gir også ett enkelt tørt år mangel i 2030** (232 GWh i 1996, fra vanlig fylling),
  ikke bare to på rad. I dagens system gir ett tørt år ingen mangel.
- **20 TWh ny industri i nord uten nytt nett er ikke forenlig med 2030-systemet i tørre år:** 0,8–4,7 TWh udekket
  forbruk i de historiske parene, og over 11 TWh i påkjenningen. Det er 5–10 ganger mer enn i dagens system.
- **Nytt nett nord–sør gjør fortsatt mest:** uten annen utbygging nesten ingen mangel i de historiske parene. Men med
  20 TWh industri i nord er nettet ikke lenger nok i de tørreste årene (2 950 GWh).
- **Jevn kraft i nord er best sammen med industri i nord** (kjernekraft: 400 GWh i påkjenningen). Vind i nord hjelper
  mye i de vanlige tørre parene, men mindre i de tørreste årene (de var også stille).
- **Havvind i sør gjør tørre år litt verre**, både i dag og i 2030: produsentene bruker mer vann tidlig når det blåser,
  og vinden hjelper ikke Midt- og Nord-Norge.

## Hva det betyr

- **Prisen i 2030 er ca. 25 % høyere enn i dagens system** med de samme prisene i Europa (ca. 17 øre/kWh med normale
  priser). Mest i nord: Midt- og Nord-Norge mister mye av overskuddet, og prisen der nærmer seg prisen i sør.
- **Ny produksjon virker omtrent like mye som i dag:** 20 TWh senker prisen med ca. 15 EUR/MWh (17 øre/kWh).
- **Nytt forbruk i sør virker også omtrent likt.**
- **Ny industri i nord uten nytt nett virker dobbelt så mye som i dag:** 20 TWh gir ca. +85 EUR/MWh i Midt-Norge
  (ca. +100 øre/kWh), mot +35 i dag. Nord har ikke lenger overskudd å ta av, og nettet sørfra er for svakt. Med nytt
  nett nord–sør er virkningen omtrent som i dag.
- **Industri sammen med like mye ny kraft i nord holder prisen der den er**, også i 2030.
- **Forsyningen i tørre år blir mer sårbar.** Det mindre overskuddet gjør tørre år på rad omtrent dobbelt så
  krevende, og 20 TWh industri i nord uten noe annet gir 5–10 ganger mer mangel enn i dag.
- Funnene i oppsummeringen gjelder fortsatt, men det haster mer: **i 2030 er det lite buffer igjen.** Nytt nett
  nord–sør alene er ikke nok for 20 TWh ny industri i nord i de tørreste årene. Industrien trenger like mye ny, jevn
  kraft i nord (kjernekraft: 400 GWh i påkjenningen, mindre enn 2030-systemet uten industri).

## Begrensninger

- Bare forbruket og produksjonen i Norge er endret. Sverige, Finland og Europa vil også endre seg fram mot 2030
  (Statnett venter ca. 50 TWh mer forbruk i Norden og at overskuddet i Nord-Sverige krymper). Det ville trolig gjort
  knappheten i nord større.
- Nettforsterkningene Statnett bygger før 2030 er ikke med.
- Det nye forbruket er flatt over året. Transport og bygg (små i sum) varierer mer.
- Fleksibelt forbruk svarer på den høyere prisen, så eksporten faller bare ca. 10 TWh, ikke like mye som kraftbalansen
  (ca. 19 TWh).
- Valgene for Europa, nett bare nord–sør eller bare kabel, og de verste timene er ikke regnet for 2030. Tørre år på
  rad er bare regnet for valgene i tabellen, med normale priser.

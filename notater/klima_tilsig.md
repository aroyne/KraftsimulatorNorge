# Klimaendringer i tilsiget

> 8. desember 2026. Simulatoren bruker været 1991–2019. Her er tilsiget justert for et klima rundt 2050, og noen valg
> er regnet på nytt (`verktoy/klima.py`). Resultatene ligger i `data/resultater/klima/`.

## Hvordan tilsiget er endret

Ca. 2031–2060 i et høyt utslippsscenario, sammenlignet med 1991–2020 (`inndata.KLIMA_SCENARIOER["2050"]`):

| Årstid | Endring i tilsig | Grunnlag |
|---|---|---|
| Vinter (des–feb) | +34 % | Halvparten av endringen mot 2071–2100 i Klima i Norge 2025 (+68 %) |
| Vår (mar–mai) | +21 % | Satt slik at året i alt øker med 5 %; snøsmeltingen kommer tidligere |
| Sommer (jun–aug) | −14 % | Halvparten av −27 % (mindre snøsmelting, mer fordampning) |
| Høst (sep–nov) | +12 % | Halvparten av +24 % |

- **Året i alt:** +5 % i Norge. NVE (2019) fant +4 % mot 2031–2060 (RCP8.5), og Klima i Norge 2025 +7 % avrenning
  mot midten av århundret.
- **Etter område:** de samme faktorene gir minst økning der mye av tilsiget kommer om sommeren: NO4 ca. +2 %, NO5
  +3 %, NO3 +6 %, NO1 og NO2 +7 %. Det stemmer med NVE, som venter minst endring i nord (nedgang i Finnmark).
- **Sverige:** bare fordelingen over året endres, ikke mengden. Faktorene er laget for Norge og ville gitt Sør-Sverige
  (mye vintertilsig) +14–18 %.
- **Vannverdiene** regnes også med det nye tilsiget: produsentene vet at klimaet er endret.
- Hvert værår er skalert. **De tørre årene blir derfor litt mindre tørre, men ikke borte:** 1996 er fortsatt det
  tørreste året. Mer ekstreme tørre år enn det vi har sett, er ikke med.

## Resultater

Pris i Norge (EUR/MWh, median over 29 værår):

| Valg | Normal, i dag | Normal, 2050 | Krise, i dag | Krise, 2050 |
|---|---|---|---|---|
| Ingen utbygging | 60,0 | 53,3 (−11 %) | 163,1 | 151,9 (−7 %) |
| Industri i nord 20 TWh | 79,0 | 72,4 | 226,9 | 210,8 |
| Industri i sør 20 TWh | 77,1 | 71,7 | 200,0 | 190,2 |
| Vind på land i nord 20 TWh | 45,4 | 40,4 | 130,4 | 117,6 |
| Havvind i sør 20 TWh | 42,5 | 35,1 | 125,9 | 112,5 |
| Sol på tak 20 TWh | 44,4 | 37,5 | 126,8 | 114,6 |

Tørre år på rad, scenario normal, udekket forbruk det andre året (GWh):

| Valg | 1996–97, i dag | 1996–97, 2050 | 2009–10, i dag | 2009–10, 2050 | 2010–1996, i dag | 2010–1996, 2050 |
|---|---|---|---|---|---|---|
| Ingen utbygging | 46 | 13 | 0 | 0 | 465 | 474 |
| Nytt nett | 3 | 1 | 0 | 0 | 24 | 29 |
| Industri i nord 20 TWh | 455 | 332 | 400 | 169 | 2656 | 2261 |
| Industri i nord 20 TWh, nytt nett | 2 | 15 | 0 | 0 | 347 | 410 |
| Industri i sør 20 TWh | 26 | 16 | 0 | 0 | 567 | 609 |
| Vind på land i nord 20 TWh | 0 | 0 | 0 | 0 | 127 | 156 |
| Havvind i sør 20 TWh | 71 | 38 | 20 | 7 | 611 | 609 |
| Sol på tak 20 TWh | 13 | 6 | 0 | 0 | 216 | 196 |

## Hva det betyr

- **Et våtere klima senker prisen omtrent like mye som 8–9 TWh ny kraft:** ca. 7 EUR/MWh (8 øre/kWh) med normale
  priser og 11 EUR/MWh i en krise. Den laveste fyllingen i løpet av året blir høyere (31 mot 28 %).
- **Virkningen av valgene er nesten den samme:** 20 TWh industri i nord øker prisen med 19 EUR/MWh både i dag og i
  2050. Konklusjonene om pris og sted står seg.
- **Tørre år slik vi har sett dem blir lettere:** mindre udekket forbruk i de historiske parene (dagens system 46 → 13
  GWh i 1996–97; industri i nord 160–455 → 77–332).
- **Men de tørreste årene rett etter hverandre blir ikke mindre farlige.** I påkjenningen 2010–1996 er tallene omtrent
  de samme eller litt høyere. Produsentene venter mer vann og bruker mer i det første tørre året (fylling 39 mot 41 %
  før det andre), og snøsmeltingen som fyller magasinene om sommeren blir mindre. Mer vann om vinteren betyr altså
  ikke at magasinene kan holde mindre i reserve.
- **Klimaendringene endrer derfor ikke behovet for nett nord–sør eller for ny kraft i nord** sammen med ny industri.

## Begrensninger

- Faktorene er de samme for alle værår og områder (bortsett fra mengden i Sverige). Regionale forskjeller i
  framskrivningene og endringer i hvor ofte det blir tørre år er ikke med.
- Bare tilsiget er endret: forbruket (mildere vintre gir mindre oppvarming), vinden og prisene i Europa er som i dag.
  Mildere vintre ville trukket prisen og knappheten om vinteren litt ned.
- Breene smelter: mer tilsig fra breer nå, mindre mot slutten av århundret. Ikke med.

## Kilder

- NVE (2019): *Vannkraftverkene i Norge får mer tilsig*, rapport 50/2019.
- Norsk klimaservicesenter (2025): *Klima i Norge 2100* (oppdatert), sesongendringer i avrenning, slik de er gjengitt
  i Landbruksdirektoratets vedlegg om klimaendringer og værhendelser i Norge.
- Miljødirektoratet (2018): *Oppdatering av kunnskap om konsekvenser av klimaendringer i Norge* (M-1209).

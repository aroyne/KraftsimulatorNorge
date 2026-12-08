# Kontroll av tilnærmingene i simulatoren

> 7. desember 2026. Mange valg i appen er satt sammen av nærliggende kjøringer i stedet for å være regnet ut:
> mengder mellom 0, 10 og 20 TWh (interpolert), spillvarme og elektrifisering (regnet alene og lagt til), og Europa
> (regnet for én utbygging om gangen og lagt til). `verktoy/kontroller_tilnaerming.py` regner noen slike
> kombinasjoner nøyaktig over alle 29 værårene og sammenligner med appen. Resultatene ligger i
> `data/privat/validering_tilnaerming/`.

## Resultater

Pris i Norge (snitt av områdene), EUR/MWh, median over værårene:

| Tilfelle | Nøyaktig | Appen | Avvik (median) | Største avvik i et værår |
|---|---|---|---|---|
| Havvind i sør 5 TWh (interpolert), normal | 56,0 | 55,8 | 0,0 | 0,1 |
| Industri i nord 5 TWh (interpolert), krise | 173,4 | 174,8 | +0,8 | 2,2 |
| Kjernekraft i Midt-Norge 15 TWh (interpolert), nett, normal | 52,5 | 52,4 | −0,2 | 0,3 |
| Datasentre i sør 10 TWh med spillvarme (2 TWh), normal | 66,7 | 66,7 | 0,0 | 0,3 |
| Kjernekraft på Østlandet 10 TWh med fjernvarme (2 TWh), nett, normal | 53,6 | 53,4 | −0,2 | 0,3 |
| Havvind i sør 10 TWh + elbiler 5 + bedre bygg 5, normal | 51,5 | 51,6 | 0,0 | 0,2 |
| **Industri i nord 20 TWh + elbiler 10, krise, uten nett** | **286,4** | **245,4** | **−43,2** | **134,4** |

I det siste tilfellet er feilen i nord: NO3 388,6 nøyaktig mot 282,9 i appen (−111), NO4 345,6 mot 271,9 (−74). I sør
er avviket ca. +3.

## Hva det betyr

- **Interpolasjon, spillvarme og elektrifisering virker godt** så lenge systemet ikke er nær knapphet: avvik under
  1 EUR/MWh.
- **Når nord nesten går tom for kraft** (mye ny industri i nord, uten nett nord–sør, særlig i krisen) stiger prisen
  bratt, og summen av hver endring blir for lav.
- **Derfor er disse kombinasjonene nå regnet nøyaktig:** industri i nord (10 og 20 TWh) sammen med elbiler eller
  bedre bygg (5 og 10 TWh), uten nett nord–sør, i alle tre scenarioer (24 kjøringer, `forhandsberegn.kombinasjoner_nord`,
  kjørt med `verktoy/regn_liste.py nord`). Appen bruker dem når det ikke er valgt ny produksjon og bare én av elbiler og
  bedre bygg (`nord_eksakt`); mengder imellom interpoleres. Appen sier fortsatt fra (`usikker_kombinasjon`) når det i
  tillegg er valgt ny produksjon, eller både elbiler og bedre bygg. Europa-valgene legges til som før.
- **Europa lagt til andre valg virker også godt** (kontrollert 8. desember 2026, med det ferdige rutenettet):

| Tilfelle | Nøyaktig | Appen | Avvik (median) | Største avvik i et værår |
|---|---|---|---|---|
| Havvind i sør 10 + industri i sør 10, nett, mer sol og vind, normal | 55,7 | 56,0 | +0,1 | 0,3 |
| Vind på land i nord 20 + industri i nord 10, mer jevn produksjon, normal | 56,8 | 56,1 | −0,7 | 1,4 |
| Havvind i sør 20, kabel, mer sol og vind, normal | 44,8 | 44,6 | −0,3 | 0,8 |
| Kjernekraft på Østlandet 10 + industri i sør 10, nord–sør, mer sol og vind, krise | 140,0 | 141,2 | +1,0 | 2,4 |

  Størst avvik i ett område: NO3 og NO4 ca. −2 EUR/MWh i tilfellet med vind og industri i nord. Det nøyaktig regnede
  tilfellet med industri i nord og elbiler gir nå samme tall i appen (286,4).

# Sammenligning med NVE og Statnett

> Desember 2026. Sammenligner utslagene i rutenettet til simulatoren (`data/resultater/simulator/`, scenario normal,
> snitt over værårene 1991–2019) med analyser fra NVE, Statnett og Offshore Norge. Prisene er regnet om med 11,5 kr per
> euro (1 EUR/MWh = 1,15 øre/kWh).

## Kildene

- **NVE, Scenarioer for kraftmarkedet 2026** (rapport 37/2026): økt forbruk og mindre vindkraft mot 2035, sammenlignet
  med basisbanen i Langsiktig kraftmarkedsanalyse 2025 (LA25). Snitt over 30 værår. Basis 2035: 49–51 øre/kWh i nord,
  56–57 i sør, Tyskland 84 øre/kWh, kraftbalanse ca. 20 TWh.
  <https://publikasjoner.nve.no/rapport/2026/rapport2026_37.pdf>
- **Statnett, Fagrapport om havvind i Sørlige Nordsjø II** (2022): havvind på radial og hybrid, med og uten like mye
  nytt (flatt) industriforbruk, i 2030 og 2040, når Norge er i kraftbalanse. Snitt over 29 værår.
  <https://www.statnett.no/globalassets/havvind/fagrapport-om-havvind-i-sorlige-nordsjo-ii.pdf>
- **Statnett, Kortsiktig markedsanalyse 2024–2029**: sensitiviteter med svært høy forbruksvekst (kvalitativt her;
  tallene i figurene lot seg ikke lese ut av PDF-en).
  <https://www.statnett.no/globalassets/for-aktorer-i-kraftsystemet/planer-og-analyser/kma/kortsiktig-markedsanalyse-2024-2029.pdf>
- **Offshore Norge, Mer vind til havs – mindre å betale hjemme** (april 2026; interesseorganisasjon): 2 og 4 GW havvind
  på radial til NO2 i 2040, 30 værår.
  <https://www.offshorenorge.no/globalassets/dokumenter/naringspolitikk/havvind/mer-vind-til-havs-mindre-a-betale-hjemme.pdf_.pdf>

## Tallene

Endring i årlig snittpris, øre/kWh. «Per TWh» er endringen delt på endringen i produksjon eller forbruk.

| Endring | Andre | Modellen |
|---|---|---|
| Forbruk i sør, per TWh | NVE: ca. +1,0 (Klimaplan +4 TWh: +4; Klimatiltak +16 TWh: +14–16 i sør, +17–18 i nord) | +1,6 (10 TWh i NO1/NO2: +16, med eller uten nett) |
| Havvind i NO2 på radial, per TWh, i sør | NVE: −1,0 til −1,2 (9 TWh: 9–11); Offshore Norge: −0,7 til −0,8 (9 TWh: −6,4 i Norge, −7 i NO2) | −1,9 uten ny kabel; −0,5 med 1400 MW kabel per 10 TWh |
| Landvind i nord, per TWh, i NO4 | NVE: ca. −1,7 (7 TWh: +12 i NO4, +8 i NO3, +5 i sør når den uteblir) | −2,8 uten nett; −1,3 med nett nord–sør |
| Landvind i nord, per TWh, i sør | NVE: ca. −0,7 | −0,7 uten nett; −0,2 med nett |
| Havvind og like mye flatt industriforbruk, radial | Statnett: «i underkant av 1 €/MWh» / «rundt 1 €/MWh» høyere i sør | +0,7 til +1,5 øre (0,6–1,3 EUR/MWh) i sør |
| Ny kabel til utlandet, med havvind og like mye forbruk, NO2 | Statnett: hybrid 1400 MW +4 EUR/MWh (2030) og +1 (2040); stor hybrid 2800 MW +7 og +2 | +4,0 EUR/MWh (1400 MW) og +6,3 (2800 MW), med nett nord–sør i tillegg |
| Prisnivå mot kontinentet | NVE 2035: Norge ca. 0,6–0,7 × Tyskland med 20 TWh overskudd. Statnett: lik europeisk medianpris i kraftbalanse | 0,75 × kontinentet med 18 TWh eksport |

## Hva det betyr

**Modellen får mekanismene og de samlede virkningene riktig:**

- Havvind og like mye nytt forbruk utligner hverandre nesten (+1 EUR/MWh), som hos Statnett.
- En ny kabel til utlandet løfter prisen i Norge omtrent like mye som hos Statnett i 2030.
- Nord er mer følsomt enn sør, og landvind i nord slår mest ut der, som hos NVE.
- Prisnivået mot kontinentet er omtrent som hos NVE, gitt overskuddet.
- Statnetts tommelfingerregel stemmer med modellen: norsk pris er nær europeisk pris i kraftbalanse, lavere med
  overskudd og høyere med underskudd.

**Men modellen reagerer ca. 1,5–2 ganger for sterkt når kraftbalansen endres i én retning:** industri alene
(+1,6 mot ca. +1,0 øre/kWh per TWh), og havvind alene uten ny kabel (−1,9 mot −0,7 til −1,2). Med nett blir
havvind-utslaget derimot mindre enn hos NVE (−0,5), fordi «nytt nett» i simulatoren også gir en ny kabel, mens NVE
og Offshore Norge regner havvinden på radial.

Sannsynlige årsaker, i rekkefølge:

1. **Forbruket er fast i modellen.** Hos NVE, Statnett og Offshore Norge svarer deler av forbruket på prisen
   (industri, hydrogen, elkjeler, batterier). Offshore Norge skriver at om forbruket øker med halvparten av
   havvindproduksjonen, blir prisvirkningen omtrent halvert. Det er punktet «fleksibel industri» i
   [simulator_plan.md](simulator_plan.md).
2. **Systemet er dagens** (2023, NTC-snitt 2019–2024), mens NVE og Offshore Norge regner på 2035 og 2040 med mer nett
   i Norden, mer fornybar i Europa og et større svensk overskudd. Det demper utslagene.
3. **Kontinentet svarer lite** på norsk eksport og import (β), og forventningen er en fast faktor. Testene i
   [simulator_plan.md](simulator_plan.md) viste likevel at β betyr lite for utslagene.

## Kalibrering: fleksibelt forbruk

Gjort 6. desember 2026 (`kraftnorge/fleks.py`). En del av forbruket i Norge svarer nå på prisen: «ned» reduserer
forbruket når prisen er høy (industri, forbruk som kan utsettes), «opp» bruker mer når prisen er lav (elkjeler,
hydrogen). Prisene for trinnene er faktorer av prisnivået på kontinentet. Kalibrert med ett år (2023-været, scenario
normal, 10 TWh av hver utbygging), øre/kWh per TWh:

| MW hver vei | Trinn (× kontinentet) | Industri i sør, i sør | Havvind i sør, i sør | Landvind i nord, i NO4 | Pris uten utbygging (EUR/MWh) |
|---|---|---|---|---|---|
| 0 (før) | – | +1,82 | −2,01 | −2,91 | 57,9 |
| 1000 | ned 1,0–1,5, opp 0,2–0,5 | +1,65 | −1,76 | −2,59 | 58,3 |
| 2500 | ned 1,0–1,5, opp 0,2–0,5 | +1,46 | −1,51 | −2,29 | 58,7 |
| **2500 (valgt)** | **ned 0,8–1,2, opp 0,35–0,65** | **+1,18** | **−1,15** | **−1,90** | **58,4** |
| 5000 | ned 0,8–1,2, opp 0,35–0,65 | +0,84 | −0,81 | −1,38 | 58,4 |
| NVE | | ca. +1,0 | −1,0 til −1,2 | ca. −1,7 | |

- **Hvor trinnene ligger, betyr mer enn hvor mange MW.** Prisen i Norge er ca. 0,7 × kontinentet; trinn langt unna
  det brukes sjelden.
- **2500 MW hver vei** treffer NVE på alle tre, og endrer prisen uten utbygging under 1 %. Uten utbygging flyttes ca.
  3,5 TWh hver vei i løpet av året; med 10 TWh industri reduseres forbruket med 6,4 TWh, med 10 TWh havvind øker det
  med 6,4 TWh.
- **I hele rutenettet** (29 værår, normal, uten nett, 7. desember) er utslagene per TWh nå +1,2 øre/kWh i sør for
  10 TWh industri i sør (før +2,0), −1,2 i sør for 10 TWh havvind i sør (før −2,0) og −2,0 i nord (snitt NO3/NO4)
  for 10 TWh landvind i nord (før −3,1), dvs. omtrent som hos NVE. «Før» er her regnet på samme måte (snitt for sør og
  nord), og er litt større enn i tabellen over, som brukte enkeltområder og Norge.
- **Det er mer fleksibelt forbruk enn Norge har i dag** (elkjeler er 1–2 GW), men på linje med det NVE regner med
  mot 2035 (hydrogen, datasentre, mer fleksibel industri). Det er altså en kalibrering, ikke en beskrivelse av
  dagens forbruk: den står for alt som demper prisutslagene i virkeligheten og mangler i modellen (punkt 2 og 3 over).

## Forslag

1. ~~**Fleksibelt forbruk:**~~ (gjort, se over) la en del av forbruket (f.eks. industri og elkjeler) redusere ved høye priser og øke ved
   lave, og kalibrer mengden slik at utslaget per TWh blir som hos NVE (ca. 1 øre/kWh). Deretter kjøres rutenettet på
   nytt.
2. **I appen:** inntil det er gjort, bør teksten si at utslagene trolig er for store, og at NVE finner ca. 1 øre/kWh
   per TWh endring i kraftbalansen.
3. **Nett:** skille ny kabel til utlandet fra nett nord–sør i valget, så havvind på radial (som Sørlige Nordsjø II)
   kan sammenlignes direkte med NVE.

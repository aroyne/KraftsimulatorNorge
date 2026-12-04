# Standardscenarioer: prisnivå på kontinentet og forventninger

> Desember 2026. Kode: `kraftnorge/scenario.py`, `python verktoy/scenarioer.py [--forventning]`.
> Grunnlag: 2023 (forbruk, vind, tilsig, magasin), NO1–NO5 og SE1–SE4, FRAM-kapasitet, systemSDP med ett magasin.

## Hvorfor

Arbeidet med 2022 og 2023 viste at modellen treffer mengdene (fylling og produksjon), men ikke prisnivået i et ekstremt
år. Grunnen er at vannverdien avhenger av hva produsentene venter at prisene blir framover. I 2022 ventet de enda høyere
priser og holdt igjen vann, selv om Sør-Norge fysisk ikke var kort på energi ([systemsdp.md](systemsdp.md)).

Målet er derfor ikke å gjenskape et bestemt år nøyaktig, men å få med dynamikken: hvordan prisene i Norge påvirkes av
prisene på kontinentet og av forventningene. Simulatoren får tre faste pakker.

## De tre pakkene

| Scenario | Prisnivå på kontinentet | Forventning til årene etter | Beskrivelse |
|---|---|---|---|
| Krise | 200 EUR/MWh | ×1,6 | Krig eller energikrise: høye priser, og de ventes å bli enda høyere |
| Normal | 80 EUR/MWh | ×1 | Et vanlig år: priser som i 2023, neste år som i år |
| Lav | 40 EUR/MWh | ×0,6 | Mye fornybar kraft og kjernekraft, ingen kriser: lave priser, og de ventes å falle videre |

- **Prisnivå:** snittprisen hos nabolandene, vektet med kapasiteten Norden har mot hvert land (2023: 84 EUR/MWh).
  Timeprofilen er fra ENTSO-E for referanseåret, skalert til nivået. Nivået handler mest om utbyggingen av fornybar kraft
  og kjernekraft på kontinentet (og gass- og CO₂-prisen).
- **Forventning:** `systemsdp.beregn(neste_aar=...)` skalerer prisene i årene etter. ×1,6 er omtrent det 2022 tilsier
  (forholdet mellom nabolandenes pris i slutten og starten av året var 1,6–1,9); lav er satt symmetrisk (×0,6).
- **Utbygging i Norge** (vind, kabler) er ikke en del av pakkene. Den skal brukeren velge selv.

## Resultat (grunnlag 2023)

| | Krise | Normal | Lav |
|---|---|---|---|
| Prisnivå kontinent | 200 | 80 | 40 |
| Snittpris Norge (forbruksvektet) | 155 | 54 | 22 |
| NO2 / NO4 | 168 / 143 | 57 / 50 | 23 / 21 |
| SE1 / SE3 | 143 / 152 | 51 / 54 | 21 / 23 |
| Vinter / sommer, Norge | 191 / 121 | 66 / 42 | 27 / 18 |
| Nettoeksport Norge (TWh) | 18 | 27 | 31 |
| Fylling Norge 1. oktober / 31. desember (%) | 77 / 62 | 72 / 52 | 69 / 47 |

Norge ligger på 55–80 % av prisnivået på kontinentet. I krisen sparer produsentene vann (mindre eksport, fullere
magasiner ved nyttår); i lavprisscenarioet bruker de vannet nå, før prisene faller videre.

### Prisnivå og forventning hver for seg

Snittpris i Norge (EUR/MWh), prisnivå på kontinentet (rader) mot forventning (kolonner). Diagonalen er de tre pakkene:

| Prisnivå \ forventning | Krise (×1,6) | Normal (×1) | Lav (×0,6) |
|---|---|---|---|
| Krise (200) | **155** | 127 | 102 |
| Normal (80) | 66 | **54** | 42 |
| Lav (40) | 35 | 28 | **22** |

- **Forventningen alene flytter prisen i Norge med omtrent ±20–25 %**, med samme andel på alle prisnivåer.
- Et normalt år med frykt for krise gir 66 mot 54: prisen stiger før noe har skjedd (som i 2022).
- En krise som ventes å gå over gir 102 mot 155: vannet brukes mens prisene er høye.

## Begrensninger

- Ett værår (2023). Spredningen mellom tørre og våte år er ikke med.
- Forskjellen mellom nord og sør er liten med FRAM-kapasitet (2–25 EUR/MWh mellom NO2 og NO4).
- Prisprofilen er skalert likt for alle nabolandene og alle timer; i virkeligheten endres også formen (f.eks. flere timer
  med lave priser med mye sol og vind).
- Grunnlaget bruker fortsatt produksjonsdata fra Energy-Charts (bare internt), så resultatene ligger i `data/privat/`.

## Neste steg (forslag)

1. **Flere værår:** kjør hvert scenario over værårene 1991–2020 (tilsig fra FRAM i timemodellen) og vis spredningen.
2. **Utbygging i Norge påvirker forventningen:** mye ny kraft bør trekke forventningen ned.
3. **Grunnlag uten Energy-Charts:** forbruk og produksjon fra ENTSO-E, slik at resultatene kan publiseres.
4. **Formen på prisprofilen** per scenario (mer variasjon og flere lave timer i «lav»).

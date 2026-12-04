# Standardscenarioer: prisnivå på kontinentet og forventninger

> Desember 2026. Kode: `kraftnorge/scenario.py`, `python verktoy/scenarioer.py [--forventning] [--vaeraar]`.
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

## Over værårene 1991–2019

`python verktoy/scenarioer.py --vaeraar` kjører hvert scenario over de 29 værårene 1991–2019 i FRAM (`inndata.vaeraar`),
med normal fylling ved årets start. Tilsig, vind og forbruk er fra samme værår, så været henger sammen:

- **Tilsig:** FRAMs tilsig per område for værået.
- **Vind:** FRAMs vindprofil på land for værået, delt på snittet for 1991–2019 og ganget med grunnlagets snitt. Den
  installerte effekten er altså fra grunnlaget; bare været varierer.
- **Forbruk:** grunnlagets timeforbruk, ganget med avviket i døgnforbruket for værået i forhold til et normalår
  (FRAMs værårsprofiler), dempet til halvparten (`TEMPERATURFOLSOMHET = 0,5`). Rene FRAM-profiler ga for stor
  sesongforskjell (topplast 33 GW i 2010). Med dempingen er årsforbruket 131–140 TWh og topplasten 22–26 GW.
- Sol er fortsatt fra grunnlaget. Vind mangler for 2020 i FRAM, så det året er ikke med.

Over 1991–2019 er det klar sammenheng: våte år er også vindfulle (korrelasjon 0,77 mellom årlig tilsig og vind) og milde
(−0,57 mellom tilsig og forbruk). Vannverdiene regnes én gang per scenario; bare tilsigsklassen (tørt/normalt/vått)
følger værået (`systemsdp.med_klasse`). Ca. 3–4 minutter per scenario med parallelle prosesser.

Median over værårene (10–90 % i parentes):

| | Krise | Normal | Lav |
|---|---|---|---|
| Snittpris Norge (EUR/MWh) | 149 (129–175) | 51 (44–64) | 20 (17–30) |
| NO2 | 169 (142–189) | 60 (48–69) | 25 (19–31) |
| NO4 | 141 (110–158) | 49 (38–57) | 20 (15–26) |
| Vinter / sommer, Norge | 176 / 122 | 60 / 41 | 24 / 16 |
| Vannkraft Norge (TWh) | 140 (131–144) | 147 (138–151) | 151 (142–156) |
| Nettoeksport Norge (TWh) | 21 (9–27) | 29 (17–33) | 34 (22–37) |
| Laveste fylling Norge (%) | 25 (16–29) | 23 (13–27) | 22 (11–26) |
| Fylling 31. desember (%) | 65 (47–86) | 57 (38–81) | 52 (32–77) |

- **Været gir omtrent ±15–25 % rundt medianen** (10–90 %): mindre enn forskjellen mellom forventningene (±20–25 %) og
  mye mindre enn forskjellen mellom prisnivåene. Det tørreste året (1996) er dyrest i alle tre scenarioene.
- **Sammenhengende vær gjør ytterpunktene tydeligere, men flytter ikke medianen.** Med bare tilsig (1991–2020,
  `--vaeraar --bare-tilsig`) var medianen 148 / 51 / 20. Standardavviket mellom årene øker med ca. 30 % (krise 17 → 21,
  normal 7,6 → 9,8, lav 4,8 → 7,1 EUR/MWh). Kalde, tørre år blir dyrere (2010 +16 i krisen, 1996 +8 i normal), og våte,
  vindfulle år blir billigere (2015 −11 i krisen). Rekkefølgen mellom årene er nesten den samme (korrelasjon 0,98–0,99).
- **Spredningen vokser utover året.** Alle værår starter med normal fylling, så januar er nesten lik; fra mai skiller
  tilsiget årene, og spredningen er størst i november–desember.
- **Forventningen styrer hvor mye vann som brukes:** i krisen produseres 7–11 TWh mindre vannkraft enn i normal og lav,
  eksporten er lavere, og magasinene er fullere ved nyttår (65 mot 52–57 %).
- Flomtap er nesten null; vannet brukes i alle scenarioene.

## Begrensninger

- Sol varierer ikke mellom værårene. Den installerte vindkraften og forbruksnivået er fra grunnlaget.
- Temperaturfølsomheten i forbruket (0,5) er et skjønn; FRAMs værårsprofiler alene gir urealistisk høy topplast.
- Prisene på kontinentet følger ikke værået. I virkeligheten er et vindstille, kaldt år også dyrere i Tyskland.
- Hvert værår simuleres for seg fra normal fylling; et tørt år etter et tørt år er ikke med.
- Forskjellen mellom nord og sør er liten med FRAM-kapasitet (2–25 EUR/MWh mellom NO2 og NO4).
- Prisprofilen er skalert likt for alle nabolandene og alle timer; i virkeligheten endres også formen (f.eks. flere timer
  med lave priser med mye sol og vind).
- Grunnlaget bruker fortsatt produksjonsdata fra Energy-Charts (bare internt), så resultatene ligger i `data/privat/`.

## Neste steg (forslag)

1. ~~Flere værår~~ (gjort: tilsig, vind og forbruk). Mulig videre: la prisene på kontinentet følge været (vind i
   Tyskland og Danmark samme værår), og kjør værår etter hverandre (tørt år etter tørt år).
2. **Utbygging i Norge påvirker forventningen:** mye ny kraft bør trekke forventningen ned.
3. **Grunnlag uten Energy-Charts:** forbruk og produksjon fra ENTSO-E, slik at resultatene kan publiseres.
4. **Formen på prisprofilen** per scenario (mer variasjon og flere lave timer i «lav»).

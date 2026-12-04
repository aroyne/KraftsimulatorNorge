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
- **Prisene på kontinentet** følger også værået (`kraftnorge/kontinent.py`, se under).
- Sol i Norden er fortsatt fra grunnlaget. Vind mangler for 2020 i FRAM, så det året er ikke med.

Over 1991–2019 er det klar sammenheng: våte år er også vindfulle (korrelasjon 0,77 mellom årlig tilsig og vind) og milde
(−0,57 mellom tilsig og forbruk). Vannverdiene regnes én gang per scenario; bare tilsigsklassen (tørt/normalt/vått)
følger værået (`systemsdp.med_klasse`). Ca. 3–4 minutter per scenario med parallelle prosesser.

### Prisene på kontinentet i værårene

Hvert naboland (DE-LU, DK1, DK2, NL, PL, FI, LT; GB følger NL) får en døgnfaktor på prisen:

  pris_værår = pris_referanse × exp(ε · (RL_værår − RL_referanse) / snittforbruk)

der RL er residuallasten (forbruk − vind − sol). RL_referanse er referanseårets faktiske døgnverdier fra ENTSO-E. RL_værår
er det samme med vind og sol fra FRAMs værårsprofiler og forbruket justert med værårets temperaturavvik (som for Norge).
Referanseårets eget vær byttes altså ut med værårets; timeformen beholdes.

- **ε** er kalibrert på døgndata fra ENTSO-E for 2019, 2020, 2021 og 2023 (`kontinent.kalibrer()`): logaritmen av
  døgnprisen mot døgnets residuallast, begge som avvik fra månedssnittet, slik at gass- og CO₂-prisen faller bort.

  | | DE-LU | DK1 | DK2 | NL | PL | FI | LT |
  |---|---|---|---|---|---|---|---|
  | ε | 1,9 | 0,8 | 1,6 | 2,1 | 1,4 | 3,7 | 2,0 |
  | R² | 0,70 | 0,41 | 0,49 | 0,53 | 0,55 | 0,42 | 0,48 |

  For Tyskland: residuallast 10 % av snittforbruket over det normale gir ca. 20 % høyere døgnpris.
- **Normering:** faktoren deles på det prisvektede snittet over 1991–2019, slik at snittprisen over værårene er
  scenarioets prisnivå. Uten normering falt prisnivået med 9 %: de dyreste døgnene i 2023 var vindstille og ble
  billigere med tilfeldig vær.
- **Sesongform:** snittet over værårene gir også en annen sesongform enn 2023 (november–desember 2023 var vindfulle, så
  normalvær gir ca. 18 % dyrere desember i Tyskland og ca. 12 % billigere sommer). Vannverdiene regnes derfor på
  normalværsprofilen (`kontinent.normalpriser`), slik at de ser samme sesongform som værårene.
- **Resultat for kontinentet:** prisnivået varierer 75–87 EUR/MWh i normalscenarioet (snitt 80). 1996 er dyrest
  (+7 %), 2015 billigst (−6 %). Årsfaktoren i Tyskland har korrelasjon −0,62 med tilsiget i Norge: tørre år er også dyre
  på kontinentet.

### Resultat

Median over værårene (10–90 % i parentes), med tilsig, vind, forbruk og kontinentpriser fra samme værår:

| | Krise | Normal | Lav |
|---|---|---|---|
| Snittpris Norge (EUR/MWh) | 147 (127–173) | 53 (45–65) | 21 (17–30) |
| NO2 | 164 (139–183) | 60 (49–69) | 25 (19–32) |
| NO4 | 142 (113–158) | 51 (40–59) | 20 (15–26) |
| Vinter / sommer, Norge | 174 / 120 | 62 / 43 | 25 / 17 |
| Vannkraft Norge (TWh) | 136 (126–140) | 145 (136–149) | 151 (141–155) |
| Nettoeksport Norge (TWh) | 18 (6–22) | 27 (15–31) | 33 (21–37) |
| Laveste fylling Norge (%) | 27 (16–31) | 23 (13–28) | 21 (11–27) |
| Fylling 31. desember (%) | 70 (51–88) | 59 (40–83) | 52 (32–78) |

- **Været gir omtrent ±15–25 % rundt medianen** (10–90 %): mindre enn forskjellen mellom forventningene (±20–25 %) og
  mye mindre enn forskjellen mellom prisnivåene. Det tørreste året (1996) er dyrest i alle tre scenarioene.
- **Sammenhengende vær gjør ytterpunktene tydeligere, men flytter ikke medianen.** Med bare tilsig (1991–2020,
  `--vaeraar --bare-tilsig`) var medianen 148 / 51 / 20. Standardavviket mellom årene øker med ca. 30 % (krise 17 → 21,
  normal 7,6 → 9,8, lav 4,8 → 7,1 EUR/MWh). Kalde, tørre år blir dyrere (2010 +16 i krisen, 1996 +8 i normal), og våte,
  vindfulle år blir billigere (2015 −11 i krisen). Rekkefølgen mellom årene er nesten den samme (korrelasjon 0,98–0,99).
- **Kontinentpriser som følger været endrer eksporten, ikke prisen i Norge.** Med faste kontinentpriser
  (`--fast-kontinent`) er standardavviket i snittprisen i Norge det samme (krise 21,4 mot 21,5, normal 9,8 mot 9,6).
  Det som endres er eksport og magasin: det våte, vindfulle 2015 gir 4–6 TWh mindre eksport og 4 prosentpoeng fullere
  magasiner ved nyttår, fordi kontinentet er billigere. Prisen i Norge settes av vannverdiene, og de avhenger av
  fyllingen, ikke av hvor dyrt kontinentet er det året.
- **Kontinentpris per værår også i vannverdiene** (`--sdp-vaer=kontinent`, `systemsdp.beregn(vaer=...)`): hvert
  tilsigsscenario i SDP-en får kontinentprisene (og med `alt` også vind og forbruk i Norden) fra samme værår, slik at
  vannverdien i en tørr klasse er snittet over år som er både tørre og dyre. Resultat (median, standardavvik mellom
  årene i parentes):

  | Vannverdier regnet med | Krise | Normal | Lav |
  |---|---|---|---|
  | Faste 2023-priser (kontinent fast også i timemodellen) | 149 (21,4) | 51 (9,8) | 20 (7,1) |
  | Normalværsprofil | 147 (21,5) | 53 (9,6) | 21 (7,5) |
  | Kontinentpris per værår | 135 (21,3) | 49 (10,4) | 20 (8,2) |
  | Kontinentpris, vind og forbruk per værår | 136 (21,9) | 49 (10,5) | 21 (8,0) |

  - Tilsigsklassene skiller nesten ikke mer enn før (2–3 EUR/MWh mellom tørt og vått ved halv fylling). Klassen
    bygger på tilsiget de siste 4 ukene, og det sier lite om kontinentprisen resten av året (tørr klasse: 1–2 %
    dyrere kontinent). Sammenhengen over hele året (−0,62) kan ikke produsentene se på forhånd.
  - Spredningen øker litt i normal og lav (1996 blir dyrere), men lite.
  - Normalværsprofilen er for glatt: snittet over 29 værår fjerner forskjellen mellom vindfulle og vindstille døgn
    (standardavvik i log døgnpris innen måneden, Tyskland: 2023 0,47, normalvær 0,36, værårene 0,50). Med den ble
    vannverdiene for høye, og det ble brukt 2–4 TWh for lite vann. Med pris per værår er vannkraft, eksport og
    fylling tilbake på nivået med faste 2023-priser.
  - Men prisnivået i krisen faller til 135 (mot 149). Timeprisene per værår svinger ca. 30 % mer enn i 2023
    (standardavvik time for time i Tyskland 59 mot 45 EUR/MWh i normalscenarioet), fordi en døgnfaktor over 1 også
    forsterker forskjellen mellom timene i døgnet, og 3–4 % av døgnene treffer grensen (×3 eller ×1/3). Mer svingning gir lavere
    vannverdier i SDP-en. Dette er trolig delvis en metodefeil (se begrensninger).
  - Vind og forbruk i Norden per værår i SDP-en («alt») endrer nesten ingenting og tar dobbelt så lang tid.
- **Spredningen vokser utover året.** Alle værår starter med normal fylling, så januar er nesten lik; fra mai skiller
  tilsiget årene, og spredningen er størst i november–desember.
- **Forventningen styrer hvor mye vann som brukes:** i krisen produseres 7–11 TWh mindre vannkraft enn i normal og lav,
  eksporten er lavere, og magasinene er fullere ved nyttår (65 mot 52–57 %).
- Flomtap er nesten null; vannet brukes i alle scenarioene.

## Begrensninger

- Sol i Norden varierer ikke mellom værårene. Den installerte vindkraften og forbruksnivået er fra grunnlaget.
- Temperaturfølsomheten i forbruket (0,5) er et skjønn; FRAMs værårsprofiler alene gir urealistisk høy topplast.
- Vannverdiene vet ikke at et tørt år også pleier å være dyrt på kontinentet: SDP-en har tilsigsklasser, men samme
  kontinentpris i alle klasser. Derfor gir kontinentprisene i værårene lite utslag i prisen i Norge.
- Døgnfaktoren på kontinentet gir ca. 30 % mer svingning time for time enn i referanseåret: en faktor over 1 forsterker
  også forskjellen mellom timene i døgnet, og exp er konveks. Alternativer: flytte døgnnivået med et tillegg
  (EUR/MWh) i stedet for en faktor, eller en lavere grense enn ×3.
- Kontinentprisene følger bare residuallasten i hvert land; tilgjengelighet for kjernekraft (som i Frankrike 2022),
  brenselspriser og flyt mellom nabolandene er ikke med. GB følger NL fordi GB mangler i ENTSO-E etter 2020.
- Hvert værår simuleres for seg fra normal fylling; et tørt år etter et tørt år er ikke med.
- Forskjellen mellom nord og sør er liten med FRAM-kapasitet (2–25 EUR/MWh mellom NO2 og NO4).
- Prisprofilen er skalert likt for alle nabolandene og alle timer; i virkeligheten endres også formen (f.eks. flere timer
  med lave priser med mye sol og vind).
- Grunnlaget bruker fortsatt produksjonsdata fra Energy-Charts (bare internt), så resultatene ligger i `data/privat/`.

## Neste steg (forslag)

1. ~~Flere værår~~ (gjort: tilsig, vind, forbruk og kontinentpriser). Mulig videre: la vannverdiene se sammenhengen
   mellom tilsig og kontinentpris (kontinentpris per tilsigsklasse i SDP-en), og kjør værår etter hverandre (tørt år
   etter tørt år).
2. **Utbygging i Norge påvirker forventningen:** mye ny kraft bør trekke forventningen ned.
3. **Grunnlag uten Energy-Charts:** forbruk og produksjon fra ENTSO-E, slik at resultatene kan publiseres.
4. **Formen på prisprofilen** per scenario (mer variasjon og flere lave timer i «lav»).

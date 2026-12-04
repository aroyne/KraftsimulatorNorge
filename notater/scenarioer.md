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

  faktor = exp(ε · (RL_værår − RL_referanse) / snittforbruk), holdt mellom 1/2 og 2
  pris_værår = pris_referanse + døgnsnittet av pris_referanse × (faktor − 1)

Alle timene i døgnet flyttes med samme beløp (et tillegg), slik at forskjellen mellom timene i døgnet er som i
referanseåret. Å gange hver time med faktoren forsterket også forskjellen mellom timene.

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
- **Døgnsvingningen er kalibrert** i to trinn, slik at prisene i værårene ikke svinger mer fra døgn til døgn enn de
  faktiske prisene:
  1. FRAMs vind- og solprofiler svinger mer fra døgn til døgn enn den samlede produksjonen i landene (ENTSO-E
     2019–2023). Avviket fra månedssnittet skaleres ned (`kontinent.svingning()`; vind i Tyskland ×0,88, Finland ×0,82).
  2. ε dempes per land slik at døgnsvingningen i prisen (standardavvik i døgnprisen delt på månedssnittet) i snitt
     over værårene er som i referanseåret (`kontinent.demping()`, lagret i `data/entsoe/2023/kontinent_demping.csv`):

     | | DE-LU | DK1 | DK2 | NL | PL | FI | LT |
     |---|---|---|---|---|---|---|---|
     | Demping av ε | 0,69 | 0,72 | 0,63 | 0,80 | 1,00 | 0,97 | 0,79 |
     | Døgnsvingning 2023 | 0,36 | 0,42 | 0,47 | 0,33 | 0,25 | 0,79 | 0,38 |

  Dette betyr mye: vannverdiene i SDP-en er følsomme for hvor mye kontinentprisen svinger fra døgn til døgn. Med
  2023-priser uten døgnsvingning blir vannverdien i krisen (halv fylling) 211, med 2023-prisene 197, med
  ukalibrerte værårspriser 183 og med kalibrerte 194 EUR/MWh. Prisene svinger mer når kontinentet har mye vind og sol, så dette
  er også en reell mekanisme: mer svingning på kontinentet gir lavere vannverdier i Norge.
- **Normering:** faktoren deles på det prisvektede snittet over 1991–2019, slik at snittprisen over værårene er
  scenarioets prisnivå. Uten normering falt prisnivået med 9 %: de dyreste døgnene i 2023 var vindstille og ble
  billigere med tilfeldig vær.
- **Sesongform:** snittet over værårene gir også en annen sesongform enn 2023 (november–desember 2023 var vindfulle, så
  normalvær gir dyrere desember i Tyskland og billigere sommer). Det påvirker ikke vannverdiene merkbart.
- **Resultat for kontinentet** (kalibrert): prisnivået varierer 191–215 EUR/MWh i krisen og 76–86 i normalscenarioet
  (standardavvik 2,8 %). Det kalde 2010 er dyrest (+7 %), det våte og vindfulle 2000 billigst (−5 %). Prisnivået har
  korrelasjon −0,74 med tilsiget i Norge: tørre år er også dyre på kontinentet.

### Resultat

Median over værårene (10–90 % i parentes), med tilsig, vind, forbruk og kontinentpriser fra samme værår, og
kontinentpris per værår også i vannverdiene (standard):

| | Krise | Normal | Lav |
|---|---|---|---|
| Snittpris Norge (EUR/MWh) | 148 (128–175) | 52 (45–65) | 21 (17–32) |
| NO2 | 167 (141–187) | 60 (49–70) | 25 (19–32) |
| NO4 | 140 (111–157) | 50 (39–58) | 20 (15–26) |
| Vinter / sommer, Norge | 174 / 120 | 61 / 42 | 25 / 17 |
| Vannkraft Norge (TWh) | 140 (130–144) | 148 (138–152) | 152 (142–156) |
| Nettoeksport Norge (TWh) | 21 (9–26) | 30 (18–33) | 34 (22–38) |
| Laveste fylling Norge (%) | 24 (14–29) | 22 (12–27) | 21 (10–26) |
| Fylling 31. desember (%) | 66 (47–86) | 56 (37–81) | 51 (31–76) |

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
- **Kontinentpris per værår også i vannverdiene** (standard; `--sdp-vaer=kontinent|alt|ingen`, `systemsdp.beregn(vaer=...)`): hvert
  tilsigsscenario i SDP-en får kontinentprisene (og med `alt` også vind og forbruk i Norden) fra samme værår, slik at
  vannverdien i en tørr klasse er snittet over år som er både tørre og dyre. Resultat (median, standardavvik mellom
  årene i parentes):

  | Vannverdier regnet med | Krise | Normal | Lav |
  |---|---|---|---|
  | Faste 2023-priser (kontinent fast også i timemodellen) | 149 (21,4) | 51 (9,8) | 20 (7,1) |
  | Normalværsprofil | 147 (21,5) | 53 (9,6) | 21 (7,5) |
  | Kontinentpris per værår (faktor, ukalibrert) | 135 (21,3) | 49 (10,4) | 20 (8,2) |
  | Kontinentpris, vind og forbruk per værår (ukalibrert) | 136 (21,9) | 49 (10,5) | 21 (8,0) |
  | Kontinentpris per værår (tillegg, ukalibrert) | 138 (22,4) | 50 (10,7) | 21 (8,5) |
  | **Kontinentpris per værår (tillegg, kalibrert)** | **148 (21,8)** | **52 (10,4)** | **21 (8,3)** |

  - Tilsigsklassene skiller nesten ikke mer enn før (2–3 EUR/MWh mellom tørt og vått ved halv fylling). Klassen
    bygger på tilsiget de siste 4 ukene, og det sier lite om kontinentprisen resten av året (tørr klasse: 1–2 %
    dyrere kontinent). Sammenhengen over hele året (−0,62) kan ikke produsentene se på forhånd.
  - Spredningen øker litt i normal og lav (1996 blir dyrere), men lite.
  - Normalværsprofilen er for glatt: snittet over 29 værår fjerner forskjellen mellom vindfulle og vindstille døgn
    (standardavvik i log døgnpris innen måneden, Tyskland: 2023 0,47, normalvær 0,36, værårene 0,50). Med den ble
    vannverdiene for høye, og det ble brukt 2–4 TWh for lite vann. Med pris per værår er vannkraft, eksport og
    fylling tilbake på nivået med faste 2023-priser.
  - Ukalibrert falt prisnivået i krisen til 135–138: kontinentprisene svingte mer fra døgn til døgn enn de faktiske,
    og det ga lavere vannverdier. Med kalibrert døgnsvingning er krisen tilbake på 148, og 1996 er dyrere enn med
    faste priser i alle tre scenarioene (210 / 89 / 56 mot 209 / 83 / 48).
  - Vind og forbruk i Norden per værår i SDP-en («alt») endrer nesten ingenting og tar dobbelt så lang tid.
- **Spredningen vokser utover året.** Alle værår starter med normal fylling, så januar er nesten lik; fra mai skiller
  tilsiget årene, og spredningen er størst i november–desember.
- **Forventningen styrer hvor mye vann som brukes:** i krisen produseres 8–12 TWh mindre vannkraft enn i normal og lav,
  eksporten er lavere, og magasinene er fullere ved nyttår (66 mot 51–56 %).
- Flomtap er nesten null; vannet brukes i alle scenarioene.

### Værårene etter hverandre

`python verktoy/scenarioer.py --rekke` (`scenario.kjor_rekke`): værårene 1991–2019 i den rekkefølgen de kom, med
fyllingen ved slutten av ett år som startfylling neste år (første år: normal fylling, 68 %). Ca. 5 minutter per scenario.

| Snittpris Norge (EUR/MWh) | Median (10–90 %) | Standardavvik | Maks | Laveste fylling (%) |
|---|---|---|---|---|
| Krise, uavhengige | 148 (128–175) | 22 | 210 | 10 |
| Krise, etter hverandre | 151 (128–199) | 26 | 206 | 5 |
| Normal, uavhengige | 52 (45–65) | 10 | 89 | 8 |
| Normal, etter hverandre | 64 (53–124) | 28 | 147 | 2 |
| Lav, uavhengige | 21 (17–32) | 8 | 56 | 6 |
| Lav, etter hverandre | 51 (27–122) | 36 | 142 | 1 |

- **Tørre år etter hverandre blir svært dyre:** i normalscenarioet gir 1996–97, 2002–04 og 2010–11 130–147 EUR/MWh,
  med magasiner nær tomme. I lavscenarioet blir prisen i Norge over tre ganger kontinentets (140 mot 40).
- **Men det kommer mest av en ubalanse i modellen.** Med uavhengige år ender magasinene i snitt lavere enn de
  startet: krise 65 %, normal 57 % og lav 52 %, mot 68 % ved start. Bare krisen er i balanse. Etter hverandre
  synker fyllingen 1. januar derfor til rundt 50 % i normal og 45 % i lav, og når tørre år kommer, er det lite å gå på.
  - I normal er det en ren modellfeil: SDP-en er syklisk og regner med at året går i balanse, men timemodellen
    bruker ca. 11 prosentpoeng (ca. 9 TWh) mer vann per år.
  - I lav og krise kommer det i tillegg av forventningen: «prisene faller videre neste år» (×0,6) gjentas hvert år,
    selv om de aldri faller. For én enkelt år er det en rimelig forventning, men ikke for 29 år på rad.

## Utbygging i Norge trekker forventningen ned

> Kode: `kraftnorge/utbygging.py`, `scenario.kjor(..., forventet=...)`, `python verktoy/utbygging.py [scenario]`.

Utbygging i Norge (ny vind, nytt forbruk, nye kabler) velger brukeren selv (`utbygging.bygg`). Den påvirker
prisene på to måter:

- **På plass:** utbyggingen er der i året som simuleres. Vannverdiene regnes da også med det utbygde systemet i
  årene etter, så forventningen kommer med av seg selv.
- **Forventet:** utbyggingen er vedtatt eller under bygging, men ikke ferdig. Året som simuleres er dagens system,
  men årene etter i vannverdiberegningen har utbyggingen (`systemsdp.beregn(d_neste=...)`). Vann som spares til neste
  år møter da mer vindkraft, og vannverdien faller allerede nå.

Forventningen er altså ikke en fast faktor, som for kontinentet, men et annet kraftsystem i årene etter. Hvor mye
det trekker prisen ned, følger av modellen.

Normalscenarioet, grunnlag 2023. Ny vind er fordelt med 50 % i NO2 (havvind), 20 % i NO3 og 30 % i NO4; nytt
forbruk er flatt over året.

| Utbygging | Snittpris Norge, forventet | Snittpris Norge, på plass | Nettoeksport, forventet / på plass (TWh) |
|---|---|---|---|
| Ingen | 54 | 54 | 27 |
| +10 TWh vind | 49 | 43 | 30 / 36 |
| +20 TWh vind | 44 | 32 | 32 / 44 |
| +40 TWh vind | 36 | 10 | 37 / 57 |
| +20 TWh forbruk (industri) | 63 | 73 | 21 / 9 |
| +20 TWh vind og +20 TWh forbruk | 54 | 54 | 27 / 27 |
| +1400 MW kabel NO2–DE | 56 | 58 (NO2 65) | 25 / 27 |

- **Forventningen alene gir omtrent halvparten av virkningen** for 10–20 TWh vind: 20 TWh ventet vind gir 19 % lavere
  pris før en eneste ny turbin er på plass. Det er omtrent like mye som å vente at prisene på kontinentet faller med
  40 % (lav forventning, ×0,6, gir 42).
- Produsentene bruker mer vann nå når de venter ny vind (vannkraften øker fra 145 til 151 TWh med 20 TWh ventet
  vind), eksporterer mer og går inn i neste år med tommere magasiner (46 mot 52 % ved nyttår).
- Ventet nytt forbruk virker motsatt: 20 TWh ventet industri gir 16 % høyere pris nå, og vannet spares.
- Vind og forbruk som veier hverandre opp, gir nesten ingen endring.
- En ny kabel til Tyskland trekker prisen opp i Norge, mest i NO2; forventningen alene gir ca. halvparten.
- Med 40 TWh ny vind på plass og dagens kabler blir det store overskudd, og prisen faller mot 10 EUR/MWh. Da må
  eksporten gjennom kablene, og nabolandenes prisfunksjon (β) bestemmer hvor mye prisen faller.

### Over værårene

`python verktoy/utbygging.py --vaeraar`: normalscenarioet over værårene 1991–2019 (som over, med tilsig, vind,
forbruk og kontinentpriser fra samme værår). Snittpris i Norge (EUR/MWh):

| | Median (10–90 %) | Standardavvik | 1996 (tørt) | 2015 (vått) | Laveste fylling (%) |
|---|---|---|---|---|---|
| Ingen utbygging | 52 (45–65) | 10,4 | 89 | 43 | 22 |
| +20 TWh vind, ventet | 42 (35–62) | 13,7 | **93** | 32 | 20 |
| +20 TWh vind, på plass | 31 (24–46) | 10,4 | 66 | 22 | 24 |
| +20 TWh forbruk, ventet | 60 (53–71) | 8,7 | 86 | 50 | 24 |
| +20 TWh forbruk, på plass | 70 (63–83) | 12,2 | 114 | 61 | 21 |

- **Ventet vind gjør systemet mer sårbart for et tørt år.** Medianprisen faller (52 → 42), men spredningen øker
  (standardavvik 10 → 14), og i det tørre 1996 blir prisen *høyere* enn uten utbygging (93 mot 89). Produsentene
  bruker vannet tidligere fordi de venter billig kraft senere, magasinene blir lavere (laveste fylling 20 mot 22 %), og
  når tilsiget svikter før vinden er på plass, er det mindre vann igjen.
- **Ventet forbruk virker motsatt:** vann spares, spredningen blir mindre (9), og det tørre året blir billigere enn
  uten (86 mot 89), selv om snittprisen er høyere.
- **På plass** flytter hele fordelingen uten å endre spredningen for vind (10,4); for forbruk øker spredningen, og det
  tørre året blir mye dyrere (114).

## Begrensninger

- Sol i Norden varierer ikke mellom værårene. Den installerte vindkraften og forbruksnivået er fra grunnlaget.
- Temperaturfølsomheten i forbruket (0,5) er et skjønn; FRAMs værårsprofiler alene gir urealistisk høy topplast.
- Tilsigsklassen (siste 4 uker) sier lite om kontinentprisen resten av året, så vannverdiene får bare litt med av at
  tørre år også pleier å være dyre på kontinentet, selv med kontinentpris per værår i SDP-en.
- Døgnsvingningen på kontinentet er kalibrert mot referanseåret. Svinger referanseåret uvanlig mye eller lite (2023
  hadde mer enn 2019), følger det med; vannverdiene er følsomme for dette.
- Kontinentprisene følger bare residuallasten i hvert land; tilgjengelighet for kjernekraft (som i Frankrike 2022),
  brenselspriser og flyt mellom nabolandene er ikke med. GB følger NL fordi GB mangler i ENTSO-E etter 2020.
- Hvert værår simuleres for seg fra normal fylling; et tørt år etter et tørt år er ikke med.
- Forskjellen mellom nord og sør er liten med FRAM-kapasitet (2–25 EUR/MWh mellom NO2 og NO4).
- Prisprofilen er skalert likt for alle nabolandene og alle timer; i virkeligheten endres også formen (f.eks. flere timer
  med lave priser med mye sol og vind).
- Utbyggingen ventes fullt ut i alle årene etter (ingen gradvis innfasing eller usikkerhet om den blir noe av). Ny
  vind har samme timeprofil som områdets vind i dag. Nye kabler kan bare legges på forbindelser som finnes.
- Ventet utbygging endrer ikke prisene på kontinentet; mye ny eksport fra Norge senker dem bare gjennom β.
- Grunnlaget bruker fortsatt produksjonsdata fra Energy-Charts (bare internt), så resultatene ligger i `data/privat/`.

## Neste steg (forslag)

1. ~~Flere værår~~ (gjort: tilsig, vind, forbruk og kontinentpriser). Mulig videre: la vannverdiene se sammenhengen
   mellom tilsig og kontinentpris (kontinentpris per tilsigsklasse i SDP-en), og kjør værår etter hverandre (tørt år
   etter tørt år).
2. ~~Utbygging i Norge påvirker forventningen~~ (gjort). Mulig videre: gradvis innfasing og sannsynlighet for at
   utbyggingen blir noe av, nye forbindelser (ikke bare mer kapasitet på dem som finnes), og sol.
3. **Grunnlag uten Energy-Charts:** forbruk og produksjon fra ENTSO-E, slik at resultatene kan publiseres.
4. **Formen på prisprofilen** per scenario (mer variasjon og flere lave timer i «lav»).

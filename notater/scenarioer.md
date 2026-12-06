# Standardscenarioer: prisnivå på kontinentet og forventninger

> Desember 2026. Kode: `kraftnorge/scenario.py`, `python verktoy/scenarioer.py [--forventning] [--vaeraar]`.
> Grunnlag: 2023 (forbruk, vind, tilsig, magasin), NO1–NO5 og SE1–SE4, handelskapasitet (NTC) time for time, snitt
> 2019–2024, systemSDP med ett magasin og myk nedre grense på magasinet (standard fra 4. desember 2026; tallene for
> eldre varianter står der de er sammenlignet).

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
  Timeprofilen er fra ENTSO-E, skalert til nivået (se «Formen på prisprofilen»). Nivået handler mest om utbyggingen av
  fornybar kraft og kjernekraft på kontinentet (og gass- og CO₂-prisen).
- **Forventning:** `systemsdp.beregn(neste_aar=...)` skalerer prisene i årene etter. ×1,6 er omtrent det 2022 tilsier
  (forholdet mellom nabolandenes pris i slutten og starten av året var 1,6–1,9); lav er satt symmetrisk (×0,6).
- **Utbygging i Norge** (vind, kabler) er ikke en del av pakkene. Den skal brukeren velge selv.

## Resultat (grunnlag 2023)

| | Krise | Normal | Lav |
|---|---|---|---|
| Prisnivå kontinent | 200 | 80 | 40 |
| Profilår (formen innen måneden) | 2022 | 2023 | 2024 |
| Snittpris Norge (forbruksvektet) | 168 | 58 | 24 |
| NO2 / NO4 | 185 / 153 | 65 / 50 | 26 / 20 |
| SE1 / SE3 / SE4 | 149 / 163 / 180 | 51 / 58 / 69 | 22 / 24 / 30 |
| Vinter / sommer, Norge | 204 / 136 | 72 / 46 | 29 / 19 |
| Vannkraft Norge (TWh) | 129 | 136 | 140 |
| Nettoeksport Norge (TWh) | 10 | 17 | 22 |
| Laveste fylling / fylling 31. desember, Norge (%) | 24 / 71 | 21 / 63 | 19 / 58 |

Med sentrert budkurve (se «Værårene etter hverandre»), egen prisprofil per scenario (se «Formen på prisprofilen»),
NTC-snitt og myk nedre grense. Uten grensen var snittprisen 160 / 53 / 21 (NTC-snitt) og 164 / 55 / 22 (NTC 2023);
med FRAM-kapasitet 178 / 63 / 25, med 2023-profilen for alle 177 / 63 / 26, og før sentreringen 155 / 54 / 22.
Norge ligger på 65–90 % av prisnivået på kontinentet. I krisen sparer produsentene vann (mindre eksport, fullere
magasiner ved nyttår); i lavprisscenarioet bruker de vannet nå, før prisene faller videre.

### Prisnivå og forventning hver for seg

Snittpris i Norge (EUR/MWh), prisnivå på kontinentet (rader) mot forventning (kolonner). Diagonalen er de tre pakkene:

| Prisnivå \ forventning | Krise (×1,6) | Normal (×1) | Lav (×0,6) |
|---|---|---|---|
| Krise (200) | **168** | 142 | 115 |
| Normal (80) | 70 | **58** | 46 |
| Lav (40) | 36 | 29 | **24** |

- **Forventningen alene flytter prisen i Norge med omtrent ±20 %**, med samme andel på alle prisnivåer.
- Et normalt år med frykt for krise gir 70 mot 58: prisen stiger før noe har skjedd (som i 2022).
- En krise som ventes å gå over gir 115 mot 168: vannet brukes mens prisene er høye.

### Formen på prisprofilen

Et høyt eller lavt prisnivå skyldes ulike ting, og da ser prisene over døgnet også ulike ut. Hvert scenario har derfor
et eget **profilår** fra ENTSO-E (`SCENARIOER[...]["profilaar"]`, slås av med `scenario.PROFIL_PER_SCENARIO`):

| Scenario | Profilår | DE: svingning innen måneden / snitt | Negative timer | Midt på dagen / kveld |
|---|---|---|---|---|
| Krise | 2022 | 0,46 | 0,8 % | 0,66 |
| Normal | 2023 | 0,47 | 3,4 % | 0,57 |
| Lav | 2024 | 0,58 | 5,2 % | 0,42 |

- I **krisen** setter gass prisen nesten hele døgnet. Svingningene er store i euro, men små i forhold til nivået, og
  det er få negative timer.
- I **lav** gir mye sol en dyp dal midt på dagen og flere timer med negative priser.
- **Bare formen innenfor hver måned** (døgn, uke, enkelttimer) hentes fra profilåret. Nivået fra måned til måned er
  grunnlagsårets (`scenario.profil`). Med hele 2022-profilen ble august dyrest (1,95 × snittet, gasstoppen) og
  januar–februar billigst (0,6–0,7). Krisen havnet da om sommeren, når Norge har mest vann, og snittprisen i Norge falt
  fra 177 til 154. Det er en enkelthendelse fra 2022 og ikke noe som følger av at prisene er høye.
- Et annet år legges på samme ukedag som grunnlaget (`inndata.paa_tidsakse`), slik at helgene treffer.
- Kontinentprisene i værårene (`kontinent.py`) bruker profilåret som referanse: værårets avvik fra profilårets eget
  vær legges på (krever forbruk og produksjon fra ENTSO-E for nabolandene i profilåret).

Ett år (grunnlag 2023, FRAM-kapasitet, uten myk grense):

| | Krise, 2023-profil | Krise, 2022-profil | Lav, 2023-profil | Lav, 2024-profil |
|---|---|---|---|---|
| Snittpris Norge | 177 | 178 | 26,4 | 25,2 |
| Midt på dagen / kveld (11–15 / 17–21) | 167 / 197 | 174 / 197 | 25,7 / 28,6 | 24,0 / 27,7 |
| Standardavvik per time | 62 | 51 | 8,1 | 7,3 |
| Nettoeksport (TWh) | 10,5 | 10,3 | 27,9 | 27,4 |

Formen flytter snittprisen lite. Den endrer mest hvordan prisene fordeler seg over døgnet: krisen blir jevnere og
lav får en dypere soldal. Normal er uendret (profilår = grunnlagsår).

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
     over værårene er som i referanseåret (`kontinent.demping()`, lagret i `data/entsoe/<år>/kontinent_demping.csv`).
     Referanseåret er scenarioets profilår (krise 2022, normal 2023, lav 2024):

     | Demping av ε | DE-LU | DK1 | DK2 | NL | PL | FI | LT |
     |---|---|---|---|---|---|---|---|
     | 2022 (krise) | 0,88 | 0,71 | 0,65 | 0,77 | 1,00 | 0,85 | 0,87 |
     | 2023 (normal) | 0,69 | 0,72 | 0,63 | 0,80 | 1,00 | 0,97 | 0,79 |
     | 2024 (lav) | 0,90 | 0,95 | 0,87 | 0,75 | 1,00 | 1,00 | 0,84 |

     Døgnsvingningen i 2023: DE-LU 0,36, DK1 0,42, DK2 0,47, NL 0,33, PL 0,25, FI 0,79, LT 0,38.

  Dette betyr mye: vannverdiene i SDP-en er følsomme for hvor mye kontinentprisen svinger fra døgn til døgn. Med
  2023-priser uten døgnsvingning blir vannverdien i krisen (halv fylling) 211, med 2023-prisene 197, med
  ukalibrerte værårspriser 183 og med kalibrerte 194 EUR/MWh. Prisene svinger mer når kontinentet har mye vind og sol, så dette
  er også en reell mekanisme: mer svingning på kontinentet gir lavere vannverdier i Norge.
- **Normering:** faktoren deles på det prisvektede snittet over 1991–2019, slik at snittprisen over værårene er
  scenarioets prisnivå. Uten normering falt prisnivået med 9 %: de dyreste døgnene i 2023 var vindstille og ble
  billigere med tilfeldig vær.
- **Sesongform:** snittet over værårene gir også en annen sesongform enn 2023 (november–desember 2023 var vindfulle, så
  normalvær gir dyrere desember i Tyskland og billigere sommer). Det påvirker ikke vannverdiene merkbart.
- **Resultat for kontinentet** (kalibrert, 2023-profilen for alle): prisnivået varierer 191–215 EUR/MWh i krisen og 76–86 i normalscenarioet
  (standardavvik 2,8 %). Det kalde 2010 er dyrest (+7 %), det våte og vindfulle 2000 billigst (−5 %). Prisnivået har
  korrelasjon −0,74 med tilsiget i Norge: tørre år er også dyre på kontinentet.

### Resultat

Median over værårene (10–90 % i parentes), med tilsig, vind, forbruk og kontinentpriser fra samme værår, og
kontinentpris per værår også i vannverdiene (standard):

| | Krise | Normal | Lav |
|---|---|---|---|
| Snittpris Norge (EUR/MWh) | 159 (133–190) | 59 (46–73) | 23 (17–33) |
| NO2 | 182 (148–208) | 69 (51–84) | 28 (19–39) |
| NO4 | 136 (102–162) | 46 (33–56) | 18 (12–24) |
| Vinter / sommer, Norge | 188 / 132 | 69 / 48 | 28 / 18 |
| Vannkraft Norge (TWh) | 132 (121–136) | 138 (128–142) | 142 (133–146) |
| Nettoeksport Norge (TWh) | 13 (1–20) | 20 (8–24) | 24 (13–28) |
| Laveste fylling Norge (%) | 30 (20–33) | 27 (17–31) | 26 (14–30) |
| Fylling 31. desember (%) | 74 (59–89) | 68 (51–86) | 62 (45–84) |
| Dyreste værår | 1996: 234 | 1996: 94 | 1996: 63 |

Med sentrert budkurve (se «Værårene etter hverandre» under), egen prisprofil per scenario, NTC-snitt og myk nedre
grense. Med NTC 2023 uten grense var medianen 156 / 56 / 22, med FRAM-kapasitet og 2023-profilen for alle
169 / 61 / 25, og før sentreringen 148 / 52 / 21; tabellene lenger ned som er regnet før sentreringen, er merket.

- **Været gir omtrent ±20–25 % rundt medianen** (10–90 %) i krise og normal: like mye som forskjellen mellom
  forventningene og mye mindre enn forskjellen mellom prisnivåene.
- **De to tørreste årene skiller seg ut** (1996 og 2010): i normalscenarioet 85–94 mot medianen 59, og i lav 56–63,
  omtrent halvannen gang kontinentprisen (40). Når magasinene nærmer seg tomme og importen er begrenset, settes prisen
  av vannverdien og ikke av kontinentet. Den myke nedre grensen demper dette (uten den: lav 86–89, normal 94–100):
  produsentene sparer litt mer vann i vanlige år.
- Nord blir mye billigere enn sør over værårene (NO2 − NO4 26 i normal), og våte år gir noe flomtap i nord (snitt
  1,2–1,8 TWh, mest i våte år).
- **Sammenhengende vær gjør ytterpunktene tydeligere, men flytter ikke medianen** (regnet før sentreringen). Med bare tilsig (1991–2020,
  `--vaeraar --bare-tilsig`) var medianen 148 / 51 / 20. Standardavviket mellom årene øker med ca. 30 % (krise 17 → 21,
  normal 7,6 → 9,8, lav 4,8 → 7,1 EUR/MWh). Kalde, tørre år blir dyrere (2010 +16 i krisen, 1996 +8 i normal), og våte,
  vindfulle år blir billigere (2015 −11 i krisen). Rekkefølgen mellom årene er nesten den samme (korrelasjon 0,98–0,99).
- **Kontinentpriser som følger været endrer eksporten, ikke prisen i Norge** (regnet før sentreringen). Med faste kontinentpriser
  (`--fast-kontinent`) er standardavviket i snittprisen i Norge det samme (krise 21,4 mot 21,5, normal 9,8 mot 9,6).
  Det som endres er eksport og magasin: det våte, vindfulle 2015 gir 4–6 TWh mindre eksport og 4 prosentpoeng fullere
  magasiner ved nyttår, fordi kontinentet er billigere. Prisen i Norge settes av vannverdiene, og de avhenger av
  fyllingen, ikke av hvor dyrt kontinentet er det året.
- **Kontinentpris per værår også i vannverdiene** (regnet før sentreringen; standard; `--sdp-vaer=kontinent|alt|ingen`, `systemsdp.beregn(vaer=...)`): hvert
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

**Første kjøring avslørte en ubalanse.** Med uavhengige år endte magasinene i snitt lavere enn de startet (normal
57 % mot 68 %), og etter hverandre sank fyllingen 1. januar til rundt 50 %. Tørre år på rad ga da 130–147 EUR/MWh i
normalscenarioet og magasiner nær tomme.

**Årsaken var budkurven.** Diagnose (normalscenarioet):
- Vannregnskapet stemmer: tilsiget i SDP-en og i timemodellen er det samme, og flomtapet er nesten null. Norge og
  Sverige tappes like mye.
- SDP-ens egen politikk (det samlede magasinet simulert framover med SDP-ens vannverdier og verdikurver) går i balanse:
  61,6 % ved årets slutt i snitt over 1991–2019, mot 63 % ved start (Norge og Sverige samlet).
- Timemodellen med én vannverdi per område treffer politikken (62,7 mot 63,4 % i 1993, 1999 og 2014). Med budkurven
  ender den 6 prosentpoeng lavere: de billigste delene av budkurven (ned til 0,53 × vannverdien) produserer i timer
  med lav pris, og samlet brukes det mer vann enn SDP-en regner med. Justeringen per område er ikke årsaken (uten den
  blir det verre).

**Rettingen:** med vannverdier fra SDP-en flyttes hele budkurven opp med `BUDSENTRERING_SYSTEM = 1,27`
(`sonemodell.simuler(budsentrering=...)`). ×1,2 ga 61,9 % og ×1,3 64,0 %, mot politikkens 63,4 %. Regelen er ikke
endret. Valideringen med systemSDP og NTC ble bedre (snitt avvik i månedspris / fylling): 2023 25,8 / 10,1 → 21,1 / 7,4
(Norge) og 18,0 / 8,8 → 18,3 / 6,6 (med Sverige); 2022 69,4 / 12,4 → 60,3 / 10,7 (Norge) og 52,6 / 8,5 → 48,6 / 7,5
(med Sverige). Se [systemsdp.md](systemsdp.md).

**Forventningen gjelder bare det første året** (standard i `kjor_rekke`, `forventning="første"`). Scenarioets
forventning til årene etter (×1,6 / ×1 / ×0,6) brukes i vannverdiene det første året. Deretter ventes neste år å
bli som i år (×1), mens prisnivået på kontinentet blir værende. Når prisene ikke steg eller falt videre slik
produsentene ventet, justerer de forventningen. Gjentas forventningen hvert år (`--hvert-aar`), holder krisen
igjen vann år for år (fyllingen 1. januar stiger mot 76 %), og lav tapper (mot 51 %, med tørre perioder opp mot 109
EUR/MWh, nesten tre ganger kontinentet).

Med sentrert budkurve og forventningen bare det første året:

| Snittpris Norge (EUR/MWh) | Median (10–90 %) | Standardavvik | Maks | Fylling 1. jan, snitt (min–maks, %) |
|---|---|---|---|---|
| Krise, uavhengige | 159 (133–190) | 27 | 234 | 68 |
| Krise, etter hverandre | 132 (104–185) | 30 | 205 | 70 (41–93) |
| Normal, uavhengige | 59 (46–73) | 13 | 94 | 68 |
| Normal, etter hverandre | 57 (40–81) | 15 | 92 | 69 (41–94) |
| Lav, uavhengige | 23 (17–33) | 11 | 63 | 68 |
| Lav, etter hverandre | 28 (19–45) | 10 | 51 | 69 (40–95) |

Med NTC-snitt, myk nedre grense og egen prisprofil per scenario. Med NTC 2023 uten grense var medianen etter hverandre
132 / 56 / 28, men maks 257 / 143 / 113 og standardavvik 40 / 27 / 25; med FRAM-kapasitet og 2023-profilen for alle
149 / 65 / 35.

- **Alle tre er i balanse:** fyllingen 1. januar ligger i snitt på 69–70 % (normalfylling 68 %), og den varierer
  med været (40–95 %).
- **Etter det første året er krise og lav som prisnivået med normal forventning:** krisen gir 132 og lav 28, som i
  rutenettet over (142 og 29). Det første året (1991) gir 189 / 73 / 32. Forventningen gir altså et utslag det året
  den kommer; holder den ikke stikk, forsvinner virkningen.
- **Tørre år på rad blir dyrere, men med den myke nedre grensen ikke ekstreme.** Det dyreste året i normal er 92
  (1996), og 1997, 2003–04 og 2010 ligger på 81–87. I lav er 1996–97 dyrest (51). Uten grensen (NTC 2023) ga tørre år
  på rad 121–143 i normal og 94–113 i lav, nær tre ganger kontinentprisen: grensen gjør at produsentene ikke tømmer
  magasinene like hardt før et tørt år.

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
| Ingen | 58 | 58 | 17 |
| +10 TWh vind | 51 | 43 | 21 / 27 |
| +20 TWh vind | 44 | 28 (NO4 16) | 24 / 36 |
| +40 TWh vind | 31 | 5 | 29 / 46 |
| +20 TWh forbruk (industri) | 70 | 92 (NO4 118) | 11 / 0 |
| +20 TWh vind og +20 TWh forbruk | 58 | 58 | 18 / 18 |
| +1400 MW kabel NO2–DE | 62 | 65 (NO2 77) | 15 / 16 |

NTC-snitt og myk nedre grense (før: NTC 2023 uten grense, og FRAM-kapasitet, se under).

- **Forventningen alene gir omtrent halvparten av virkningen** for 10–20 TWh vind: 20 TWh ventet vind gir 24 % lavere
  pris før en eneste ny turbin er på plass. Det er omtrent like mye som å vente at prisene på kontinentet faller med
  40 % (lav forventning, ×0,6, gir 46).
- Produsentene bruker mer vann nå når de venter ny vind (vannkraften øker fra 136 til 143 TWh med 20 TWh ventet
  vind), eksporterer mer og går inn i neste år med tommere magasiner (55 mot 63 % ved nyttår).
- Ventet nytt forbruk virker motsatt: 20 TWh ventet industri gir 21 % høyere pris nå, og vannet spares.
- Vind og forbruk som veier hverandre opp, gir nesten ingen endring i snitt, men flytter prisen mellom områdene.
- En ny kabel til Tyskland trekker prisen opp i Norge, mest i NO2; forventningen alene gir ca. 60 %.
- **Med NTC slår utbyggingen hardere ut enn med FRAM-kapasitet**, særlig i nord: 30 % av den nye vinden kommer i NO4,
  og den kommer ikke sørover. 20 TWh ny vind på plass gir 28 mot 38, og NO4 faller til 16. 20 TWh ny industri på
  plass gir NO4 118 (høyere enn NO2) fordi 8 TWh av den er i NO4. Med 40 TWh ny vind på plass faller prisen mot
  5 EUR/MWh: overskuddet kommer ikke ut.

**Nett nord–sør** (`NETT_NORD_SOR`: +1000 MW NO4–NO3 og NO3–NO1, +500 MW NO3–NO5, begge veier), normal, NTC-snitt:

| | Norge | NO1 | NO2 | NO3 | NO4 | NO5 |
|---|---|---|---|---|---|---|
| Ingen | 58 | 59 | 65 | 53 | 50 | 58 |
| Nett på plass | 57 | 56 | 61 | 55 | 55 | 55 |
| +20 TWh vind på plass | 28 | 31 | 34 | 24 | 16 | 31 |
| +20 TWh vind og nett på plass | 27 | 27 | 28 | 26 | 25 | 27 |

- **Nettet flytter prisen mellom områdene, ikke snittet:** med ny vind løfter det NO4 fra 16 til 25 og senker NO2 fra
  34 til 28. Snittet i Norge endres med ca. 1 EUR/MWh.
- **Ventet nett gir ingen virkning:** vannverdiene regnes med ett samlet magasin for hele systemet (systemSDP), og der
  finnes ikke nettet mellom områdene. Forventningen om et sterkere nett kommer derfor ikke med; bare forventninger
  som endrer energibalansen (vind, forbruk, kabler til utlandet) gjør det.

Med FRAM-kapasitet (som før): ingen 63; +20 TWh vind 51 forventet / 38 på plass; +40 TWh vind 39 / 13; +20 TWh
forbruk 73 / 84; kabel 66 / 68.

### Over værårene

`python verktoy/utbygging.py --vaeraar`: normalscenarioet over værårene 1991–2019 (som over, med tilsig, vind,
forbruk og kontinentpriser fra samme værår). Snittpris i Norge (EUR/MWh):

| | Median (10–90 %) | Standardavvik | 1996 (tørt) | 2015 (vått) | Laveste fylling (%) |
|---|---|---|---|---|---|
| Ingen utbygging | 59 (46–73) | 12,7 | 94 | 44 | 27 |
| +20 TWh vind, ventet | 45 (33–64) | 17,4 | **102** | 31 | 24 |
| +20 TWh vind, på plass | 30 (20–48) | 13,9 | 73 | 18 | 29 |
| +20 TWh forbruk, ventet | 68 (55–81) | 11,8 | 100 | 53 | 29 |
| +20 TWh forbruk, på plass | 86 (72–103) | 14,1 | 123 | 75 | 27 |

NTC-snitt, myk nedre grense og egen prisprofil per scenario. Med NTC 2023 uten grense var tallene 56 / 42 / 29 / 67 /
82 (median) og 100 / 123 / 80 / 96 / 117 (1996); med FRAM-kapasitet 61 / 50 / 38 / 70 / 80 og 90 / 90 / 71 / 95 / 108.

- **Ventet vind gjør systemet mer sårbart for et tørt år.** Medianprisen faller (59 → 45), men spredningen øker
  (standardavvik 12,7 → 17,4), og det tørre 1996 blir **dyrere** enn uten utbygging (102 mot 94), mens nesten alle
  andre år blir billigere. Produsentene bruker vannet tidligere fordi de venter billig kraft senere, magasinene blir
  lavere (laveste fylling 24 mot 27 %), og når tilsiget svikter før vinden er på plass, er det mindre vann igjen. Den
  myke nedre grensen demper dette (uten den: 123 mot 100).
- **Ventet forbruk virker motsatt:** vann spares og spredningen blir mindre (11,8); det tørre året blir bare litt
  dyrere enn uten (100 mot 94), selv om snittprisen er 9 høyere.
- **På plass** flytter hele fordelingen med omtrent samme spredning.

## Begrensninger

- Sol i Norden varierer ikke mellom værårene. Den installerte vindkraften og forbruksnivået er fra grunnlaget.
- Temperaturfølsomheten i forbruket (0,5) er et skjønn; FRAMs værårsprofiler alene gir urealistisk høy topplast.
- Tilsigsklassen (siste 4 uker) sier lite om kontinentprisen resten av året, så vannverdiene får bare litt med av at
  tørre år også pleier å være dyre på kontinentet, selv med kontinentpris per værår i SDP-en.
- Døgnsvingningen på kontinentet er kalibrert mot referanseåret. Svinger referanseåret uvanlig mye eller lite (2023
  hadde mer enn 2019), følger det med; vannverdiene er følsomme for dette.
- Kontinentprisene følger bare residuallasten i hvert land; tilgjengelighet for kjernekraft (som i Frankrike 2022),
  brenselspriser og flyt mellom nabolandene er ikke med. GB følger NL fordi GB mangler i ENTSO-E etter 2020.
- I `--vaeraar` simuleres hvert værår for seg fra normal fylling; `--rekke` tar med tørt år etter tørt år, men bare i
  den historiske rekkefølgen 1991–2019.
- Forskjellen mellom nord og sør er for liten, også med NTC (standard fra desember 2026, nå som snitt over 2019–2024;
  før var det FRAM-kapasitet).
  Ett år (2023), NO2 − NO4 (EUR/MWh):

  | | Krise | Normal | Lav |
  |---|---|---|---|
  | FRAM-kapasitet (`--fram`) | 17 | 6 | 2 |
  | NTC time for time (2023, `--ntc-aar`) | 30 | 15 | 6 |
  | Snittpris Norge, FRAM / NTC (uten myk grense) | 178 / 164 | 63 / 55 | 25 / 22 |

  Faktisk i 2023 var forskjellen 49 ved en systempris på 59 (se [kapasitet_ntc.md](kapasitet_ntc.md)).
  **NTC-snitt 2019–2024** (`kapasitet="ntc-snitt"`, snittet for hver time i året; NordLink og NSL fra 2022): 2023 hadde
  mer kapasitet sørover fra NO3 enn snittet (NO3→NO1 171 mot 134 MW; 64–104 i 2019–2021), mens kablene til utlandet var
  omtrent som snittet. Med snittet blir Norge 2–4 EUR/MWh billigere (uten myk grense: krise 160, normal 53, lav 21) og
  NO2 − NO4 litt større (36 / 16 / 6). NTC gir to til
  tre ganger så stor forskjell, men den er fortsatt for liten. Med NTC blir Norge 8–12 % billigere, fordi mindre
  kapasitet sørover holder mer kraft i nord, og SE4 blir dyrere enn SE3. NTC er 2023-kalenderen (vedlikehold og
  begrensninger det året) og følger ikke værårene.
- Formen på prisprofilen er et historisk år per scenario (2022/2023/2024), ikke en modell av hva som gir formen. Nivået
  fra måned til måned er grunnlagsårets i alle scenarioene.
- Utbyggingen ventes fullt ut i alle årene etter (ingen gradvis innfasing eller usikkerhet om den blir noe av). Ny
  vind har samme timeprofil som områdets vind i dag. Nye kabler kan bare legges på forbindelser som finnes.
  Ventet nett mellom områdene påvirker ikke vannverdiene (ett samlet magasin i systemSDP).
- Ventet utbygging endrer ikke prisene på kontinentet; mye ny eksport fra Norge senker dem bare gjennom β.
- **β (hvor mye nabolandenes pris faller per MW eksport, 0,02) betyr lite.** Ett år, NTC, snittpris Norge:

  | | β = 0,01 | 0,02 | 0,04 |
  |---|---|---|---|
  | Krise | 160 | 164 | 172 |
  | Normal | 54 | 55 | 58 |
  | Lav | 21 | 22 | 23 |
  | Normal, +20 TWh vind på plass | 27 | 26 | 22 |
  | Normal, +40 TWh vind på plass | 6 | 4 | 2 |

  Halvert eller doblet β flytter prisen med under 5 % i scenarioene. Med mye ny vind er det kapasiteten ut av landet som
  holder prisen nede, ikke β: kablene er fulle i timene med overskudd, og større β gjør bare eksporten mindre verdt.
  Forskjellen mellom nord og sør blir litt mindre med større β (normal: 18 / 15 / 12).
- Grunnlaget er ENTSO-E (forbruk, produksjon, utveksling, priser), NVE (FRAM) og SSB. Scenarioresultatene ligger i
  `data/resultater/` og kan deles med kildehenvisning. Valideringen (timeserier og figurer) ligger i
  `data/privat/`; års- og månedssnitt av faktiske priser som siteres i notatene, er ENTSO-Es day-ahead-priser.

## Neste steg (forslag)

1. ~~Flere værår~~ (gjort: tilsig, vind, forbruk og kontinentpriser, kontinentpris per værår i SDP-en, værår etter
   hverandre).
2. ~~Utbygging i Norge påvirker forventningen~~ (gjort). Mulig videre: gradvis innfasing og sannsynlighet for at
   utbyggingen blir noe av, nye forbindelser (ikke bare mer kapasitet på dem som finnes), og sol.
3. ~~Grunnlag uten Energy-Charts~~ (gjort: ENTSO-E gir samme grunnlag som Energy-Charts for 2022 og 2023, og
   valideringen for begge årene er uendret).
4. ~~Formen på prisprofilen per scenario~~ (gjort: profilår 2022/2023/2024).

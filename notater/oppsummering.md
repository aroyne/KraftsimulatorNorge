# Hva skjer med strømprisen og forsyningen? Hovedfunn fra kraftsimulatoren

> For politikere og andre som skal ta stilling til ny industri, ny kraftproduksjon og nett. Desember 2026.
> Simulatoren: <https://aroyne.github.io/KraftsimulatorNorge/>. Lenkene «Se i appen» åpner den med valgene satt.
> Tallene er fra en modell av kraftsystemet i 2023 (og i 2030, funn 7) og 29 værår (1991–2019), ikke prognoser. De er best til å sammenligne valg.

## Funnene

### 1. Prisene i Europa betyr mest

Strømprisen i Norge, i et vanlig år:

| Prisene i Europa | Strømpris i Norge |
|---|---|
| Lave (mye fornybar kraft, ingen kriser) | ca. 29 øre/kWh |
| Normale (som i 2023) | ca. 69 øre/kWh |
| Krise (som under energikrisen) | ca. 188 øre/kWh |

Hvert scenario gjelder både prisene i Europa det året (ca. 46, 92 og 230 øre/kWh) og hva kraftprodusentene venter
for neste år (lavere, like eller høyere priser). Forventningen avgjør hvor mye vann de sparer.

Hva Europa gjør, flytter prisen mer enn noe Norge selv bygger. Valgene i Norge endrer prisen med en andel av
dette nivået: **10 TWh nytt forbruk gir ca. 14 % høyere pris, og 10 TWh ny produksjon ca. 14 % lavere.** Med
normale priser er det ca. 10 øre/kWh, i en krise ca. 20 øre/kWh.

Se i appen: [krise](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?scenario=krise), [lave priser](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?scenario=lav), [10 TWh industri i sør med krisepriser](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?scenario=krise&industri=i+s%C3%B8r).

### 2. Det er stedet som avgjør, ikke bare mengden

Norge har lite nett mellom nord og sør. Det som bygges i Midt- og Nord-Norge, virker derfor mest der:

| Valg (normale priser, uten nytt nett) | Midt- og Nord-Norge | Sør-Norge |
|---|---|---|
| 20 TWh ny industri i nord | ca. +40 øre/kWh | ca. +9 øre/kWh |
| 20 TWh ny industri i sør | ca. +9 øre/kWh | ca. +23 øre/kWh |
| 20 TWh vind på land i nord | ca. −38 øre/kWh | ca. −6 øre/kWh |
| 20 TWh havvind i sør | ca. −11 øre/kWh | ca. −24 øre/kWh |
| 20 TWh industri og 20 TWh vind, begge i nord | ca. 0 | ca. 0 |

**Ny industri og ny kraft på samme sted** holder prisen omtrent der den er. Nytt nett nord–sør jevner ut prisene:
nord får litt høyere og sør litt lavere pris.

Se i appen: [20 TWh industri i nord](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?industri=i+nord&industri_twh=20&omraade=NO3), [industri og vind i nord](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?produksjon=vind+p%C3%A5+land+i+nord&produksjon_twh=20&industri=i+nord&industri_twh=20&omraade=NO3), [havvind i sør](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?produksjon=havvind+i+s%C3%B8r&produksjon_twh=20&omraade=NO2).

### 3. Den egentlige risikoen er tørre år på rad, særlig i nord

I ett enkelt år, med vanlig fylling i magasinene 1. januar, er det nok strøm i alle valgene vi har regnet på.
Knappheten viser seg som høye priser, ikke som mangel. Men når to tørre år kommer etter hverandre, rekker ikke
magasinene å fylles opp igjen:

| To tørre år på rad (normale priser) | Forbruk som ikke kan dekkes det andre året |
|---|---|
| Slik det har skjedd (1996–97, 2002–03, 2009–10), dagens system | 0–46 GWh |
| Det samme med 20 TWh ny industri i nord, uten nytt nett | 160–455 GWh |
| De to tørreste årene rett etter hverandre (2010, så 1996), dagens system | ca. 465 GWh |
| Det samme med nytt nett nord–sør | ca. 24 GWh |

Mangelen er nesten bare i Midt- og Nord-Norge, fordi nettet mot sør er for svakt til at Sør-Norge kan hjelpe.
**Nytt nett nord–sør er det enkelttiltaket som gjør mest for forsyningssikkerheten.** 465 GWh er omtrent
årsforbruket til ca. 30 000 husholdninger.

Se i appen (kortet «De verste timene», under «Tørre år på rad»): [dagens system](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/), [nytt nett nord–sør](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?nett=nord%E2%80%93s%C3%B8r).

### 4. Ny industri i nord trenger nett eller ny kraft i nord

20 TWh ny industri i Midt- og Nord-Norge (omtrent 14 % av dagens forbruk i Norge) uten noe annet gir ca.
40 øre/kWh høyere pris der, og mangel på strøm i alle tørre år på rad vi har sett. Med noe i tillegg:

| 20 TWh ny industri i nord, sammen med | Tørre år slik de har skjedd | De to tørreste rett etter hverandre |
|---|---|---|
| Ingenting | 160–455 GWh | ca. 2 700 GWh |
| 20 TWh vind på land i nord | 0–67 GWh | ca. 790 GWh |
| 20 TWh kjernekraft i Midt-Norge | 0–27 GWh | ca. 130 GWh |
| Nytt nett nord–sør | 0–2 GWh | ca. 350 GWh |
| Vind i nord og nytt nett | 0 | ca. 140 GWh |
| Havvind i sør og nytt nett | 0–27 GWh | ca. 790 GWh |

- **Ny kraft eller nytt nett i nord gjør industrien mulig** i de tørre årene vi har sett.
- **Kraft som gir like mye hvert år, er bedre enn vind i tørre år.** De tørreste årene var også stille, og vinden
  får produsentene til å bruke mer vann tidlig.
- **Ny kraft i sør hjelper lite for industri i nord,** heller ikke med nytt nett.

«Nytt nett» er sterkere nett mellom nord og sør, og en ny kabel til utlandet når det bygges ny kraft.

Se i appen: [industri i nord alene](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?industri=i+nord&industri_twh=20), [med vind i nord](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?produksjon=vind+p%C3%A5+land+i+nord&produksjon_twh=20&industri=i+nord&industri_twh=20), [med kjernekraft i Midt-Norge](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?produksjon=kjernekraft+i+Midt-Norge&produksjon_twh=20&industri=i+nord&industri_twh=20), [med nytt nett](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?industri=i+nord&industri_twh=20&nett=ja).

### 5. Hvor sikre er tallene?

Modellen har ikke reservekraft, ingen ekstra sparing når prisen blir svært høy, og lar Sverige være like tørr som
Norge. Vi har testet hva som skjer om dette endres:

- **Med ekstra sparing** (folk og bedrifter bruker 10–20 % mindre når prisen blir svært høy) blir mangelen omtrent
  halvparten så stor.
- **Med Sverige i et vanlig år** blir den 10–40 % mindre. Men tørre år i Norge og Sverige kommer som regel samtidig.
- **Med lav fylling i magasinene ved nyttår** (som etter høsten 2022) kan også ett enkelt tørt år gi mangel i dagens
  system.
- **Rekkefølgen mellom valgene er den samme i alle testene.** Mengdene kan være halvparten eller mer, men det er de
  samme valgene som hjelper og skader.

### 6. Sol, batterier og pumpekraft

- **Solceller på tak** gir mest strøm om sommeren, når vi har nok fra før. 20 TWh (et ytterpunkt: ca. 25 ganger mer
  enn i dag) senker prisen med ca. 18 øre/kWh uten nytt nett, men bare ca. halvparten med nytt nett, fordi mye av
  sommerstrømmen da eksporteres. NVE fant enda mindre virkning. Sol på tak hjelper likevel i tørre år, fordi den er spredt over hele landet.
- **Batterier og pumpekraft** flytter strøm fra time til time. De endrer årsprisen nesten ikke, men gir mer effekt
  i de strammeste timene. De løser ikke tørre år, fordi de ikke lager ny energi.
- **Bedre bygg** (etterisolering og varmepumper) senker både prisen og toppen i forbruket, og hjelper i tørre år.
  **Flere elbiler** øker forbruket og gjør tørre år litt verre.

Se i appen: [sol på tak 20 TWh](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?produksjon=solceller+p%C3%A5+tak&produksjon_twh=20), [med nytt nett](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?produksjon=solceller+p%C3%A5+tak&produksjon_twh=20&nett=ja), [batterier 2 GW](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?batteri=2000), [bedre bygg 10 TWh](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?bygg=10).

### 7. I 2030 er det mindre å gå på

NVE og Statnett venter at forbruket øker ca. 20 TWh mer enn produksjonen fram til 2030 (datasentre, sokkelen,
Melkøya, transport), og nesten ingen ny vindkraft. Kraftoverskuddet i et normalår faller fra ca. 22 til ca. 4 TWh.
Med det lagt inn i modellen (normale priser):

| | Dagens system | 2030 |
|---|---|---|
| Strømpris i Norge | ca. 69 øre/kWh | ca. 86 øre/kWh |
| 20 TWh ny industri i nord, uten nytt nett: endring i Midt-Norge | ca. +40 øre/kWh | ca. +97 øre/kWh |
| De to tørreste årene rett etter hverandre: forbruk som ikke kan dekkes | ca. 465 GWh | ca. 1 000 GWh |
| Det samme med 20 TWh ny industri i nord | ca. 2 700 GWh | ca. 11 400 GWh |
| Det samme med 20 TWh industri og 20 TWh kjernekraft i nord | ca. 130 GWh | ca. 400 GWh |

- **Ny produksjon og nytt forbruk i sør virker omtrent som i dag.** Ny industri i nord virker dobbelt så mye, fordi
  nord ikke lenger har overskudd å ta av.
- **I 2030 er nytt nett alene ikke nok** for 20 TWh ny industri i nord i de tørreste årene (ca. 2 950 GWh). Industrien
  trenger like mye ny, jevn kraft i nord.

Sverige, nettet og Europa er som i dag. Mer forbruk i Sverige og Finland ville trolig gjort det strammere.
Mer i [kraftsystemet i 2030](kraftsystem_2030.md).

Se i appen: [2030](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?system=2030), [2030 med 20 TWh industri i nord](https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?system=2030&industri=i+nord&industri_twh=20&omraade=NO3).

## Hva betyr det for beslutninger?

- **Ny industri i Midt- og Nord-Norge bør komme sammen med nytt nett nord–sør eller ny, jevn kraftproduksjon i
  nord.** Uten det blir prisen mye høyere der, og forsyningen sårbar i tørre år. Med forbruket som ventes i 2030 er
  nytt nett alene ikke nok i de tørreste årene; industrien trenger ny kraft i nord.
- **Nytt nett nord–sør gjør mest for forsyningssikkerheten** av alt vi har regnet på.
- **Strømprisen avgjøres mest av Europa.** Norske valg flytter prisen med omtrent 1 øre/kWh per TWh med normale
  priser, og mer i en krise.
- **Sparing (bedre bygg) virker både på pris og forsyning.** Flere elbiler og mer industri virker motsatt.
- **Lagring (batterier, pumpekraft) løser timer, ikke tørre år.**

## Hva modellen ikke tar med

- Kraftsystemet i 2023. For 2030 er forbruket og produksjonen i Norge endret (funn 7), men nettet, Sverige og Europa er som i dag.
- Ingen reserver, feil på kraftverk eller nett, og ingen flaskehalser inne i hvert prisområde.
- Lokale nettgrenser (om nettet i en kommune tåler mer forbruk) er ikke med.
- Været 1991–2019. En test med klimaendringer i tilsiget mot 2050 (mer vann om vinteren, mindre om sommeren, ca.
  5 % mer i året) ga ca. 8 øre/kWh lavere pris med normale priser og mindre knapphet i tørre år slik vi har sett
  dem, men like mye når de to tørreste årene kommer rett etter hverandre: produsentene venter mer vann og bruker
  mer tidlig ([klimaendringer i tilsiget](klima_tilsig.md)). Konklusjonene over endres ikke.

Mer om modellen og tallene: [notatene](../README.md#notater), særlig
[forsyningssikkerhet](forsyningssikkerhet.md) og [sammenligningen med NVE og Statnett](sammenligning_nve_statnett.md).

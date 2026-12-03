# Vannkraften samlet per prisområde

2026-12-03. Skript: `verktoy/samle_vannkraft.py` (referansedata: `verktoy/hent_nve_referanse.py`).
Resultater i `data/vannkraft/`.

## Metode

FRAM-datasettet har vannkraften som 1164 norske moduler (690 kraftverk) med vannveier.
Magasin og tilsig er regnet om til energi med **akkumulert energiekvivalent**: summen av
energiekvivalentene (kWh/m³) til alle kraftverkene vannet passerer på vei mot havet.
Effekt = slukeevne × energiekvivalent × 3,6, eller største effekt i PQ-kurven når den finnes.
Effekt og magasin hører til prisområdet for første kraftverk nedstrøms. Tilsiget (energien) fordeles
på kraftverkene vannet passerer, og dermed på prisområdene de ligger i. Vann kan renne gjennom flere
prisområder, for eksempel fra fjellet i vestre Buskerud (NO5) og ned gjennom kraftverk i NO1.

Referanse: NVEs liste over vannkraftverk i drift (maksytelse, middelproduksjon 1991–2020)
og NVEs magasinstatistikk (kapasitet per prisområde). Begge er hentet desember 2026.

## Resultat

| | Effekt FRAM (MW) | Effekt NVE (MW) | Magasin FRAM (TWh) | Magasin NVE (TWh) | Tilsig FRAM (TWh/år, 1991–2020) | Middelprod. NVE (TWh/år) | Magasin / tilsig |
|---|---:|---:|---:|---:|---:|---:|---:|
| NO1 | 3 776 | 3 778 | 4,7 | 6,0 | 21,3 | 17,7 | 0,2 |
| NO2 | 12 249 | 11 585 | 34,1 | 34,0 | 49,5 | 46,6 | 0,7 |
| NO3 | 4 987 | 4 795 | 9,0 | 8,9 | 21,0 | 19,7 | 0,4 |
| NO4 | 6 319 | 5 519 | 21,1 | 21,1 | 26,1 | 24,2 | 0,8 |
| NO5 | 9 508 | 8 357 | 18,4 | 17,4 | 32,3 | 30,1 | 0,6 |
| **Norge** | **36 839** | **34 033** | **87,3** | **87,4** | **150,2** | **138,3** | **0,6** |

Pumpekraft i FRAM: ca. 1,1 GW (mest NO2 og NO5).

### Tilsig i ulike år (TWh)

| År | NO1 | NO2 | NO3 | NO4 | NO5 | Norge | |
|---|---:|---:|---:|---:|---:|---:|---|
| 1996 | 15,5 | 29,1 | 15,0 | 23,6 | 21,6 | **104,9** | tørreste år (70 % av normalt) |
| 2010 | 20,5 | 34,7 | 16,1 | 21,3 | 24,4 | 117,0 | tørt |
| 2018 | 20,5 | 49,9 | 19,8 | 24,5 | 34,7 | 149,4 | omtrent normalt totalt |
| 2020 | 25,3 | 65,6 | 25,2 | 31,8 | 41,2 | **189,0** | våteste år (126 %) |

(Uskalert FRAM-tilsig. Se skaleringen lenger ned.)

Forskjellen mellom tørre og våte år er rundt 80 TWh. Det er over halvparten av Norges forbruk,
og det er derfor værår er et sentralt valg i simulatoren.

## Vurdering

- **Magasinene stemmer svært godt** (87,3 mot 87,4 TWh). Avviket i NO1 (4,7 mot 6,0 TWh) skyldes trolig
  at noen magasiner er plassert i et annet område, eller at små magasiner mangler. Det er ufarlig for formålet.
- **Effekten er 8 % for høy** (36,8 mot 34,0 GW). De 370 kraftverkene som kan matches på navn, stemmer innen
  1,5 %. Overskuddet ligger i moduler som ikke matcher, trolig små kraftverk som er slått sammen.
  Løsning: skalere effekten per område til NVEs tall.
- **Tilsiget er 9 % høyere enn NVEs middelproduksjon** (se kontrollen og skaleringen under).
  I NO1 er avviket 20 %, men NO1 og NO5 henger sammen gjennom vassdragene, og sammen er avviket 11 %.
- **Forholdet magasin/tilsig** viser hvor fleksibelt hvert område er. NO2 og NO4 kan lagre ca. 70–80 % av et
  årstilsig, NO1 bare 20–30 % (mye elvekraft i Glomma og Drammenselva). Det må med i modellen:
  hvert område trenger trolig både et magasin og en del uregulert tilsig (elvekraft).

## Regulerbart og uregulert tilsig

### Definisjon

Vannet i hver modul følges nedstrøms. Energien vannet gir i kraftverkene **før** det når et regulerende
magasin, er **uregulert**: den må produseres når vannet kommer, ellers renner det over.
Fra og med første regulerende magasin er energien **regulerbar**: magasinet kan holde vannet tilbake, og
kraftverkene nedenfor går når vannet slippes. Hver bit energi tilordnes prisområdet til kraftverket der
den produseres.

Et magasin regnes som regulerende hvis det rommer minst 5 % av årstilsiget som renner inn i det,
inkludert alt oppstrøms (ca. 2,5 uker). Mindre magasiner, som inntaksdammer og døgnregulering,
jevner ut over timer og dager, men ikke over sesongen.

### Resultat (terskel 5 %, normalt tilsig 1991–2020)

| | Regulerbart (TWh/år) | Uregulert (TWh/år) | Uregulert andel | Magasin (TWh) | Magasin / regulerbart tilsig |
|---|---:|---:|---:|---:|---:|
| NO1 | 12,1 | 9,3 | 43 % | 4,7 | 0,39 |
| NO2 | 40,9 | 8,7 | 17 % | 34,1 | 0,84 |
| NO3 | 14,4 | 6,5 | 31 % | 9,0 | 0,62 |
| NO4 | 21,1 | 5,0 | 19 % | 21,1 | 1,00 |
| NO5 | 23,2 | 9,2 | 28 % | 18,4 | 0,80 |
| **Norge** | **111,6** | **38,6** | **26 %** | **87,3** | **0,78** |

Den siste kolonnen viser hvor lenge magasinet kan holde på det regulerbare tilsiget. NO4 kan lagre et
helt års regulerbart tilsig. NO1 har mye elvekraft i store, flate vassdrag (Glomma, Drammenselva) og
lite magasin.

### Hvor følsomt er dette for terskelen?

Uregulert andel (%) for ulike terskler:

| | > 0 | ≥ 1 % | ≥ 2 % | **≥ 5 %** | ≥ 10 % | ≥ 20 % |
|---|---:|---:|---:|---:|---:|---:|
| NO1 | 12 | 20 | 28 | **43** | 45 | 64 |
| NO2 | 7 | 13 | 15 | **17** | 21 | 36 |
| NO3 | 20 | 27 | 28 | **31** | 35 | 45 |
| NO4 | 12 | 15 | 17 | **19** | 24 | 26 |
| NO5 | 16 | 21 | 21 | **28** | 34 | 45 |
| Norge | 12 | 18 | 20 | **26** | 30 | 42 |

Terskelen betyr mye, særlig i NO1. Det finnes ikke ett riktig svar: inndelingen er en forenkling av et
glidende spekter fra elvekraft til flerårsmagasiner. Bedre enn å gjette terskelen er å **kalibrere** den
(eventuelt per område) slik at modellen gjenskaper faktisk magasinfylling og produksjonsmønster
(NVEs magasinstatistikk 1995–2025 ligger i `data/referanse/`).

### Sesong

![Tilsig gjennom året](figurer/tilsig_sesong.png)

- Snøsmeltingen i mai–juli dominerer overalt, mest i nord (NO4) og i høyfjellet (NO5).
- Det uregulerte tilsiget er jevnere og kommer tidligere. I NO2 kommer det meste om høsten og
  vinteren (regn på Sørlandet og Sørvestlandet), og i NO1 topper det i mai (lavlandssmelting i Glomma).
- Det betyr at mye uregulert kraft kommer om våren og høsten, når forbruket er lavt.
  Det er da prisene faller, og flomtap og eksport øker. Dette er nettopp den typen sammenheng
  simulatoren bør vise.

### Filer

- `data/vannkraft/tilsig_regulerbart_uregulert.csv`: tabellen over
- `data/vannkraft/tilsig_GWh_per_dag_regulerbart_uregulert.csv`: daglige serier 1981–2020 per område og type
- `data/vannkraft/tilsig_maanedsandel.csv`: månedsprofiler
- `data/vannkraft/uregulert_andel_terskler.csv`: følsomhet for terskelen

## Kontroll av tilsiget mot en energibalanse

Skript: `verktoy/sjekk_tilsig.py`. Resultat: `data/vannkraft/tilsig_kontroll_energibalanse.csv`.

NVEs nyttbart tilsig ligger bare i en interaktiv Power BI-rapport uten åpen nedlasting. Fra 2015
beregner NVE det fra produksjon og magasinfylling. Den samme balansen er satt opp her for hele landet:

    nyttbart tilsig ≈ vannkraftproduksjon (SSB 08307) − pumpekraft (SSB) + endring i magasinfylling (NVE, årsslutt)

![Kontroll av tilsiget](figurer/tilsig_kontroll.png)

| | FRAM | Energibalanse |
|---|---:|---:|
| Snitt 1996–2020 (TWh/år) | 150,7 | 127,3 |
| Standardavvik (TWh) | 20,5 | 16,9 |
| Tørreste år | 1996: 104,9 | 1996: 86,5 |
| Våteste år | 2020: 189,0 | 2020: 159,7 |
| Korrelasjon år for år | r = 0,95 | |

**Variasjonen fra år til år er svært god** (r = 0,95, og samme tørre og våte år). **Nivået er 18 % for høyt.**
Avviket har tre forklaringer:

1. **Dagens system mot historisk system.** FRAM beskriver dagens kraftverk. Balansen bygger på faktisk
   produksjon, med det systemet som fantes da. Forholdet synker fra 1,22 (1996–2005) til 1,15 (2011–2020)
   i takt med utbyggingen. Det er nok 3–7 prosentpoeng.
2. **Brutto mot netto.** FRAM gir alt vann som renner inn. Nyttbart tilsig er etter flomtap og minstevannføring.
   Det passer med at avviket er størst i våte år (differansen øker med ca. 0,2 TWh per TWh tilsig).
3. **Overvurdering i FRAM.** Det som er igjen, ca. 8–9 %, er det samme avviket som mot NVEs middelproduksjon
   for dagens system (150,2 mot 138,3 TWh) og effekten (36,8 mot 34,0 GW). Det henger sannsynligvis sammen med
   de sammenslåtte modulene som ikke kunne matches mot NVEs kraftverk.

### Konsekvens: skalere tilsiget per område

Den beste referansen for dagens system er NVEs **middelproduksjon 1991–2020** per prisområde.
Tilsiget i FRAM bør skaleres slik at snittet treffer den. Variasjonen fra år til år er proporsjonal med nivået
(forholdet mellom standardavvikene er 1,21, nesten det samme som forholdet mellom snittene), så én faktor per
område holder:

| | NO1 | NO2 | NO3 | NO4 | NO5 | Norge |
|---|---:|---:|---:|---:|---:|---:|
| NVE middelprod. / FRAM-tilsig | 0,83 | 0,94 | 0,94 | 0,93 | 0,93 | 0,92 |

(Et første anslag ga 1,07 for NO1 og 0,86 for NO5. Det var fordi tilsiget da ble plassert i området
der vannet kommer inn, ikke der det produseres. Tallene over er de riktige.)

Forbehold: middelproduksjon er også etter flomtap. Skaleringen gjør dermed tilsiget om til
«produserbart» tilsig, og modellen vil da gi for lite flomtap. Det er trolig akseptabelt for formålet.

## Skalering og kalibrering mot magasinfylling

Skript: `verktoy/kalibrer_magasin.py`. Resultater: `data/vannkraft/omraader.yaml` (parametre),
`kalibrering_beste.csv`, `kalibrering_rutenett.csv` og `tilsig_skalert_GWh_per_dag.csv` (1981–2020).

### Skalering til NVE

- **Tilsig:** skalert per område slik at snittet 1991–2020 = NVEs middelproduksjon (faktorene over).
- **Effekt:** NVEs samlede maksytelse per område (faktorer 0,87–1,00).
- **Magasin:** NVEs magasinkapasitet per område (bare NO1 endres merkbart: 4,7 → 6,0 TWh).

### Magasinmodell

Én modell per prisområde, døgn for døgn, med samme logikk som vannverdien i Energia:

    ønsket produksjon = snittilsig × forbruksprofil × exp((fylling − normalfylling) / σ)

- Forbruksprofilen er FRAMs temperaturavhengige profil for samme værår (vinter ca. 2 × sommer).
- Uregulert tilsig produseres når det kommer. Det som overstiger effekten, renner over.
- Magasinet dekker resten av ønsket produksjon, innenfor effekt og vann i magasinet. Fullt magasin gir flomtap.
- Normalfyllingen er medianen av NVEs fyllingsgrad per uke (1995–2025).
- σ angir hvor sterkt produksjonen reagerer på avvik fra normalen. Liten σ betyr at området holder seg tett
  på normalkurven; stor σ betyr at det kjører etter tilsig og forbruk.

Det er ingen utveksling mellom områdene og ingen priser. Modellen spør bare om tilsiget og en enkel
driftsregel kan forklare hvordan magasinene faktisk ble kjørt.

### Kalibrering

Terskel (0–30 %) og σ (0,03–1) er tilpasset per område på 1996–2010 og testet på 2011–2020.
Målet er avviket (RMSE) i fyllingsgrad, sammenlignet med å bare gjette normalkurven («klimatologi»).

| | Terskel | σ | RMSE tilpasning | RMSE test | RMSE klimatologi (test) | Ferdighet (test) |
|---|---:|---:|---:|---:|---:|---:|
| NO1 | 5 % | 0,05 | 5,9 | 5,7 | 6,9 | 17 % |
| NO2 | 20 % | 0,4 | 6,2 | 6,1 | 9,2 | 34 % |
| NO3 | 10 % | 0,2 | 6,1 | 7,2 | 8,1 | 11 % |
| NO4 | 2 % | 1,0 | 8,7 | 7,1 | 9,9 | 28 % |
| NO5 | 0 % | 0,4 | 5,6 | 4,3 | 7,0 | 38 % |

(RMSE i prosentpoeng fyllingsgrad. Ferdighet = 1 − RMSE_modell / RMSE_klimatologi.
Oppdatert etter at en feil i normalkurven rundt nyttår (uke 53) ble rettet. Det endret bare NO3, fra 20 % / 5 % ferdighet til 10 % / 11 %.)

![Magasinfylling: målt og modell](figurer/magasin_kalibrering.png)

**Resultat:**

- **Modellen følger den målte fyllingen godt**, med typisk avvik på 4–8 prosentpoeng, også i årene den
  ikke er tilpasset til. Tørrårene (1996, vinteren 2002–03, 2010–11) og våtårene (2015, 2020) kommer
  med i riktig retning og omtrent riktig størrelse.
- **Modellen slår normalkurven i alle områder.** Den er tydelig bedre i NO2, NO4 og NO5, mens NO3 bare er litt
  bedre (11 %). En mulig forklaring er at NO3 har lite magasin og stort underskudd, og derfor drives mye av utvekslingen med naboområdene, som denne modellen ikke har.
- **Terskelen er dårlig bestemt.** Avviket endrer seg lite med terskelen i NO2, NO3 og NO4 (se `kalibrering_rutenett.csv`).
  Bare NO1 (5–10 %) og NO5 (lav) har et tydelig optimum. Terskelen er derfor ikke en viktig kilde
  til usikkerhet for magasinkjøringen, men den påvirker hvor mye kraft som kommer om våren og høsten.
- **σ = 1,0 for NO4** ligger i kanten av rutenettet. NO4 har store magasiner i forhold til tilsiget og
  trenger nesten ingen tilbakekobling. Modellen ville gjerne kjørt enda mer etter tilsig og forbruk.
- **NO2 hadde sterkere nedtapping enn modellen** i tørre vintre (2002–03, 2010–11). Det skyldes trolig
  eksport og høye priser i Europa, som denne modellen ikke har.

**Forbehold:** Normalkurven er hentet fra de samme målingene, så modellen får vite noe om hvordan
magasinene «pleier» å kjøres. Det er greit for en simulator (den skal gjenskape vanlig drift), men det betyr
at god treff i et normalår ikke sier så mye. Det er avvikene i tørre og våte år som tester modellen.

## Neste steg

1. Bruke områdeparametrene (`data/vannkraft/omraader.yaml`) i en første sonemodell for 2023,
   med utveksling mellom områdene og mot nabolandene, og vannverdier i stedet for den enkle driftsregelen.
2. Sammenligne med faktisk produksjon, priser og utveksling (krever ENTSO-E-data: gratis nøkkel).

# Vannverdier med prisdannelse for hele systemet (systemSDP)

> Desember 2026. Kode: `kraftnorge/systemsdp.py`, `sonemodell.simuler(..., systemverdi=...)`. Eksperimentell.
> Tallene under gjelder 2023, med SE1–SE4 som egne områder og svenske magasinkurver fra ENTSO-E (se [sverige.md](sverige.md)).

## Hvorfor

Med SE1–SE4 i modellen fløt prisnivået (se [sverige.md](sverige.md)). Både regelen med normalfylling og den første
SDP-en ([vannverdier.md](vannverdier.md)) henter prisnivået utenfra: fra nabolandenes priser eller fra en tidligere
modellkjøring. Når hele den nordiske vannkraften er i modellen, er det ingenting som binder nivået.

I virkeligheten bestemmes nivået av at tilsiget må brukes. Holder produsentene igjen for mye vann, renner magasinene
over, og prisen faller mot null når eksportlinjene er fulle. Den forventningen holder vannverdiene nede også før flommen
kommer. EMPS (Samkjøringsmodellen) fanger dette opp ved å regne ut prisen inne i vannverdiberegningen. SystemSDP-en
er en sterkt forenklet utgave av det samme.

## Metode

**Ett samlet magasin.** Alle områdene i modellen (NO1–NO5, og SE1–SE4 hvis de er med) slås sammen: 121 TWh magasin,
samlet turbinkapasitet, og tilsig 149 TWh regulert + 54 TWh uregulert per år (FRAM, værårene 1991–2020).

**Prisdannelse hver uke og hvert værår.** For hver time:

- Restforbruk r = forbruk − vind − annen fast produksjon − uregulert tilsig (værårets).
- Regulert vannkraft dekker restforbruket og eksporten: q = r + Σ eksport.
- Eksporten til hvert naboland følger samme prisfunksjon som i timemodellen:
  pris = faktisk pris − β · (eksport − faktisk eksport), innenfor kapasiteten på linjene.

For en felles systempris λ gir dette eksport til hvert land og dermed produksjon q(λ) i hver time, innenfor 0 og
turbinkapasiteten. Ukas produksjon er E(λ) = Σ q. Vannet fordeles slik at prisen er lik i alle timer der
vannkraften er marginal, og verdien av å produsere E i uka er W(E) = ∫ λ dE. Er eksportlinjene fulle, er ekstra vann
verdt null. Det er dette som gir lave priser i et vått år.

**SDP-en** er ellers som i `vannverdi.beregn`: tilstanden er samlet fylling og tilsigsklasse (tørt, normalt, vått), værårene er
like sannsynlige, og året gjentas baklengs til kurvene er sykliske. Hele beregningen tar ca. 2 sekunder.

**I timemodellen** byr hvert område inn til systemets vannverdi, justert for om området er fullere eller tommere enn
systemet i forhold til normalen:

    vannverdi_o = VV_system(uke, klasse, samlet fylling) · exp(−[(f_o − normal_o) − (f_sys − normal_sys)] / σ)

Faktoren exp(…) holdes mellom 1/3 og 3 (`sonemodell.MAKS_JUSTERING`). Uten tak fikk SE4 vannverdier på over 1000 EUR/MWh
da normalkurven var lånt fra NO1.

**Forenklinger:**

- Flaskehalser inne i systemet er ikke med i SDP-en (bare i timemodellen). Et vått Nord-Norge og et tørt Sør-Norge ser
  like ut for SDP-en.
- Bare tilsiget varierer mellom værårene. Forbruk, vind og kontinentale priser er årets (2023).
- Snømagasinet er ikke med i tilstanden, bare tilsiget de siste fire ukene (tilsigsklassen).

## Vannverdiene

Systemets vannverdi (EUR/MWh) i en normal tilsigsklasse, etter samlet fylling:

| Uke | 20 % | 40 % | 60 % | 80 % |
|---|---|---|---|---|
| 1 | 161 | 89 | 64 | 47 |
| 9 | 79 | 60 | 41 | 17 |
| 17 | 62 | 41 | 15 | 1 |
| 21 | 73 | 55 | 29 | 4 |
| 27 | 104 | 80 | 62 | 40 |
| 33 | 127 | 99 | 73 | 56 |
| 41 | 153 | 109 | 77 | 58 |
| 47 | 176 | 110 | 71 | 54 |
| 52 | 165 | 93 | 61 | 44 |

Formen er rimelig: vannet er billig like før vårflommen (uke 17–21) og dyrt om høsten og vinteren, og et nesten tomt
magasin er mye mer verdt enn et fullt. Tilsigsklassen betyr lite (ved 60 % fylling skiller tørr og våt klasse bare 2–7 EUR/MWh).

## Resultat mot 2023

Pris i snitt (avvik i månedspris i parentes), EUR/MWh:

| | NO1 | NO2 | NO3 | NO4 | NO5 | SE1 | SE2 | SE3 | SE4 |
|---|---|---|---|---|---|---|---|---|---|
| Faktisk | 67 | 79 | 39 | 30 | 67 | 40 | 40 | 52 | 65 |
| Regel med normalfylling | 68 (14) | 69 (17) | 66 (35) | 64 (43) | 68 (14) | 64 (32) | 65 (33) | 68 (25) | 68 (20) |
| SystemSDP | 61 (31) | 64 (25) | 58 (26) | 55 (29) | 61 (33) | 56 (23) | 57 (23) | 61 (17) | 61 (17) |

| | Regel | SystemSDP | Faktisk |
|---|---|---|---|
| Systempris (forbruksvektet per time, snitt over året) | 67,3 | 60,4 | 55,3 |
| Norsk vannkraft (TWh) | 133,7 | 140,8 | 136,3 |
| Svensk vannkraft (TWh) | 65,2 | 67,9 | 65,9 |
| Norges nettoeksport (TWh) | 15,2 | 22,3 | 17,1 |
| Norsk magasin ved årsslutt (%) | | 58 | 63 |
| Avvik i norsk magasinfylling (RMSE, %-poeng, snitt over områdene) | | 8,6 | |

Systemprisen per måned (forbruksvektet, EUR/MWh):

| | Jan | Feb | Mar | Apr | Mai | Jun | Jul | Aug | Sep | Okt | Nov | Des |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SystemSDP | 68 | 67 | 66 | 63 | 55 | 57 | 55 | 53 | 56 | 55 | 62 | 67 |
| Faktisk | 89 | 77 | 76 | 70 | 45 | 52 | 34 | 30 | 19 | 28 | 72 | 72 |

Norsk magasinfylling ved slutten av hver måned (%):

| | Jan | Feb | Mar | Apr | Mai | Jun | Jul | Aug | Sep | Okt | Nov | Des |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SystemSDP | 52 | 40 | 27 | 19 | 32 | 54 | 66 | 72 | 76 | 76 | 67 | 58 |
| NVE | 56 | 47 | 36 | 28 | 41 | 62 | 74 | 79 | 83 | 83 | 74 | 63 |
| Normal | 56 | 45 | 35 | 33 | 49 | 68 | 78 | 82 | 84 | 84 | 77 | 68 |

### Det som fungerer

- **Prisnivået kommer fra modellen selv** og ligger nærmere det faktiske: systemprisen er 5 EUR/MWh for høy, mot 12 med
  regelen. Ingen startgjetning eller fast prisserie trengs.
- **Nord blir billigere enn sør**, og SE1–SE4 treffer bedre enn med regelen (avvik i månedspris 17–23 mot 20–33).
- **Svensk vannkraft og formen på vannverdiene** er rimelige.

### Det som ikke fungerer

1. **Sesongen er for flat.** Modellen gir 53–68 EUR/MWh gjennom året, mot 19–89 i virkeligheten. Vinteren er for billig,
   sensommeren og høsten for dyr.
2. **Magasinene tappes for hardt.** Den norske fyllingen ligger 4–9 prosentpoeng under NVE hele året, og vannkraften blir
   4,5 TWh for høy. Det trekker prisen ned om vinteren og våren, og gir mindre vann å presse ut om høsten.
3. **Forskjellen mellom nord og sør er for liten.** NO3 og NO4 ligger på 55–58 mot 30–39, NO2 på 64 mot 79. Med ett samlet
   magasin ser ikke SDP-en at vannet i nord er «fanget» bak flaskehalsene, eller at Sør-Norge kom tørt inn i 2023.
4. **Sør-Norge blir dårligere enn med regelen** (avvik i månedspris 25–33 mot 14–17). Regelen var forankret i de faktiske
   kontinentale prisene gjennom vinteren, og det betyr mye for NO1, NO2 og NO5.

Punkt 1 og 2 henger sammen: 2023 kom ut av energikrisen med høye forventede priser og lave magasiner i sør, og produsentene
holdt igjen mer vann enn en syklisk SDP med 2023-priser tilsier. Høsten 2023 var svært våt (ekstremværet «Hans» i august),
og prisene falt mot null i nord. Det får ikke modellen fram når magasinene allerede er lavere enn de faktiske.

## Følsomhet

| Variant | Systempris | Norsk vannkraft (TWh) | Norges nettoeksport (TWh) | Norsk magasin, slutt (%) | Avvik i fylling (%-poeng) |
|---|---|---|---|---|---|
| Standard (σ = 0,1, ingen nedre grense) | 60,4 | 140,8 | 22,3 | 58 | 8,6 |
| σ = 0,05 | 59,9 | 140,5 | 22,0 | 59 | 8,4 |
| σ = 0,2 | 60,7 | 140,9 | 22,4 | 58 | 8,7 |
| Nedre grense: laveste historiske fylling per uke | 71,5 | 133,3 | 14,8 | 67 | 6,0 |
| Nedre grense: 10 %-kvantil | 75,9 | 129,8 | 11,3 | 71 | 5,8 |
| Faktisk | 55,3 | 136,3 | 17,1 | 63 | |

- **σ betyr lite:** systemets vannverdi bestemmer nivået, σ bare fordelingen mellom områdene.
- **En nedre grense på magasinet** retter tappingen (fyllingen treffer bedre), men løfter prisen 11–16 EUR/MWh for mye.
  Riktig svar ligger et sted mellom, f.eks. en myk straff i stedet for en hard grense.
- **Uten Sverige** (svenske priser faste): NO3 og NO4 treffer godt (42 og 35 mot 39 og 30, avvik i månedspris 17), men sør
  blir altfor billig (NO2 55 mot 79), og nettoeksporten blir 24 TWh. Prisankeret i Sverige gjør da jobben for nord, men
  sør får for lave vannverdier.

### Myk nedre grense (desember 2026)

> Kode: `systemsdp.beregn(myk=...)`, `MYK_STRAFF`, `MYK_SKALA`, `MYK_KVANTIL`; `valider_2023.py --myk=X --myk-skala=Y`.

I stedet for en hard grense trekker SDP-en fra `straff × prisnivået` (snittet av nabolandenes pris) per MWh som
systemmagasinet ligger under grensen ved slutten av uka. Grensen er `MYK_SKALA` × laveste historiske fylling per uke
(NVE, summert over områdene: 16–17 % om våren, 57–64 % om høsten). Med Sverige, systemSDP, NTC og sentrert budkurve,
snitt avvik i månedspris (EUR/MWh) / fylling (%-poeng) over områdene:

| Variant | 2023 | Pris Norge 2023 (faktisk 56) | 2022 | Pris Norge 2022 (faktisk 133) |
|---|---|---|---|---|
| Ingen grense (`--myk=0`) | 18,3 / 6,6 | 57 | 48,6 / 7,5 | 115 |
| Full grense, straff 0,05–2 | 21,8–23,2 / 4,7–5,0 | 67–70 | 53,0–55,8 / 9,1–10,2 | 143–148 |
| **Grense × 0,5, straff 0,25–1 (standard: 1)** | 19,5–19,7 / 5,7–5,8 | 61–62 | 47,4 / 7,2 | 125 |
| Grense × 0,3, straff 1 | 19,0 / 6,1 | 60 | 47,6 / 7,3 | 120 |

- **Full grense virker som en hard grense**, uansett straff (selv 0,05 × prisnivået): den binder om høsten i vanlige år
  og løfter prisen 10–14 EUR/MWh for mye.
- **Med lavere grense er nettoeffekten liten:** 2022 blir litt bedre (pris og fylling), 2023 litt verre i pris og
  bedre i fylling. Hvor høy grensen er, betyr mer enn hvor stor straffen er.
- **I scenarioene demper den de tørre årene** (grense × 0,5, straff 1, NTC 2023, over værårene 1991–2019):

  | | Median | 1996 | 2010 | Standardavvik |
  |---|---|---|---|---|
  | Normal, uten grense | 56 | 100 | 94 | 13,8 |
  | Normal, grense × 0,5 | 60 | 95 | 85 | 12,2 |
  | Lav, uten grense | 22 | 86 | 89 | 17,8 |
  | Lav, grense × 0,5 | 24 | 62 | 59 | 10,8 |

  Produsentene sparer litt mer vann i vanlige år (medianen +2–4), og de tørreste årene blir mye billigere i lav. Med
  grense × 0,3 er virkningen liten (lav 1996 / 2010: 81 / 82).
- **Standard fra desember 2026** (`MYK_STRAFF = 1`, `MYK_SKALA = 0,5`), også i valideringen med `--system`
  (`--myk=0` slår den av).

## Vurdering

SystemSDP-en gjør det den skulle: prisnivået kommer fra at tilsiget må brukes, og ikke fra et startgjett. Det er
nødvendig for scenarioer (ny industri, mer vind, nye kabler), der prisene ikke kan hentes fra historien. For 2023 er
regelen med normalfylling fortsatt bedre for Sør-Norge, men den kan bare gjenta historien.

Regelen er fortsatt standard i `valider_2023.py`. SystemSDP brukes slik:

```python
from kraftnorge import inndata, systemsdp, sonemodell as sm
d = inndata.lag(2023, med_sverige=True)
r = sm.simuler(d, systemverdi=systemsdp.beregn(d))
```

## To magasiner (nord og sør)

> Kode: `systemsdp.beregn2` (eksperimentell, ca. 30 s). Brukes som `sm.simuler(d, systemverdi=systemsdp.beregn2(d))`.

Systemet deles i to regioner med hvert sitt magasin, sin egen prisdannelse og en overføringsgrense mellom dem.
Ukas verdi er W(E_nord, E_sør) = maks over τ [W_nord(E_nord − τ) + W_sør(E_sør + τ)], der τ er energien som går fra nord
til sør i løpet av uka. Finland deles mellom regionene etter linjekapasiteten. SDP-en har fyllingen i nord og i sør som
tilstand (21 × 21 nivåer) og gir to vannverdier. I timemodellen byr hvert område inn til vannverdien i sin region.

| Nord-region | Overføring nord→sør | Pris NO4 / SE2 / NO2 | Systempris |
|---|---|---|---|
| Faktisk | | 30 / 40 / 79 | 55,3 |
| Ett magasin | | 55 / 57 / 64 | 60,4 |
| NO3, NO4, SE1, SE2 | 8600 MW | 56 / 57 / 59 | 58,2 |
| NO3, NO4 | 2850 MW | 60 / 60 / 65 | 62,5 |
| NO4, SE1, SE2 | 9500 MW | 56 / 57 / 59 | 58,1 |

**Det hjelper ikke.** Vannverdiene i nord og sør blir nesten like (1–2 EUR/MWh forskjell ved lik fylling), og nord blir
ikke billigere. Bare når fyllingen er svært ulik (f.eks. nord 80 %, sør 40 % i uke 17: 5 mot 26 EUR/MWh) skiller de seg.

Grunnen: nord (NO3, NO4, SE1, SE2) har et overskudd på ca. 51 TWh/år, mens kapasiteten ut av regionen tilsvarer ca. 90 TWh/år.
Med fri fordeling av produksjonen over uka kan nord legge vannkraften i timene der linjene er ledige, og vannet er sjelden
«fanget» en hel uke. Med NO3 og NO4 alene jevner underskuddet i NO3 ut overskuddet i NO4.

I virkeligheten var nord mye billigere. Modellen treffer hvor ofte det er prisforskjell mellom SE2 og SE3 (22 % mot 23 % av
timene), men forskjellen blir for liten når den først oppstår. En mulig forklaring er at kapasitetene i FRAM (f.eks. SE2→SE3
7300 MW) er høyere enn det som faktisk var tilgjengelig i 2023. Det kan sjekkes mot ENTSO-Es fysiske flyt per linje.

### To magasiner for 2022 (desember 2026)

2022 var året der flaskehalsen mellom nord og sør faktisk var bindende (NO2 211, NO4 24 EUR/MWh). Med budkurve, tilsig per
område og NTC/FRAM. Snitt avvik i månedspris (EUR/MWh) / fylling mot NVE (prosentpoeng):

| | Norge, FRAM | Norge, NTC | Sverige, FRAM | Sverige, NTC |
|---|---|---|---|---|
| Ett magasin | **63,6** / 12,3 | **81,6** / 14,0 | **65,0** / 13,2 | **56,2** / 9,8 |
| Nord/sør | 81,0 / 17,4 | 85,9 / 14,9 | 84,9 / 21,6 | 80,7 / 19,3 |
| Ett magasin, kjent årstilsig | 60,6 / 11,4 | 77,4 / 13,3 | 65,4 / 13,5 | 57,4 / 10,0 |
| Nord/sør, kjent årstilsig | 77,4 / 14,7 | 81,8 / 12,1 | 84,7 / 20,4 | 79,4 / 17,3 |

**To magasiner er verre i alle tilfellene, også i 2022.** Sør blir billigere og nord dyrere enn med ett magasin, altså
motsatt av det som trengs. Med Sverige og FRAM får alle ni områdene samme pris (96).

Grunnen er justeringen per område. Med ett magasin regnes den relativt til hele systemet: sør var under normalen og nord
over, så sør får høyere og nord lavere vannverdi enn systemet. Det er den som gir forskjellen mellom nord og sør. Med to
magasiner regnes justeringen relativt til regionen, og da forsvinner forskjellen, siden alle områdene i sør er omtrent
like langt under normalen. Den skulle i stedet komme fra regionenes vannverdier, men SDP-en har ukesteg: overføringen er
en energigrense per uke (kapasitet × 168 timer), og den binder sjelden selv om linjene er fulle mange timer. SDP-en jevner
da ut vannverdiene mellom regionene.

**Kjent årstilsig** (SDP-ens tilsigsscenarier skalert til årets faktiske tilsig per område, som om produsentene visste
det på forhånd) endrer lite (0–4 EUR/MWh). NO2 hadde bare ca. 10 % mindre tilsig enn normalt i 2022 etter energibalansen.
Forventet tilsig forklarer altså ikke at sør blir for billig.

Konklusjon: `beregn2` legges til side. For at to regioner skal hjelpe, må SDP-en se flaskehalsen time for time (f.eks.
eksport- og overføringskurver per uke som i `_region_kurver`, men med overføringen inne i timeoppgjøret), og justeringen
per område må regnes relativt til systemet, ikke regionen.

### Hvorfor sør blir for billig i 2022

Ett magasin, Sverige, NTC (best av variantene for 2022). Per måned for NO2: systemets vannverdi fra SDP-en, faktoren for
området (fylling relativt til systemet) og prisen:

| Måned | 1 | 3 | 5 | 7 | 8 | 9 | 10 | 12 |
|---|---|---|---|---|---|---|---|---|
| Systemets vannverdi | 86 | 85 | 95 | 85 | 87 | 92 | 87 | 82 |
| Faktor NO2 (tak 3) | 2,9 | 2,3 | 1,7 | 3,0 | 3,0 | 3,0 | 3,0 | 2,2 |
| NO2 modell | 143 | 175 | 102 | 192 | 217 | 222 | 109 | 144 |
| NO2 faktisk | 140 | 192 | 163 | 258 | 443 | 354 | 127 | 257 |
| Tyskland | 168 | 252 | 178 | 315 | 465 | 346 | 153 | 252 |

- **Systemets vannverdi er 80–95 EUR/MWh hele året**, mens kontinentet lå på 130–465. Selv med nesten tomt system (20 %)
  gir SDP-en bare ca. 185 om høsten. Grunnen er at alt vannet er i ett magasin: overskuddet i nord, som i 2022 var stengt
  inne bak flaskehalsene (NO4 24, SE1/SE2 ca. 60 EUR/MWh), regnes som vann hele systemet kan bruke. Systemets vannverdi
  blir et snitt av billig vann i nord og knapt vann i sør.
- **Sør får høy pris bare gjennom faktoren for området**, og den traff taket 3 fra juli til oktober.
- Kablene fra NO2 til kontinentet var fulle bare 8–80 % av timene, så NO2 var ikke stengt ute fra kontinentet: prisen
  er NO2s egen vannverdi.

**Tak 5 for systemSDP-en** (`MAKS_JUSTERING_SYSTEM`, ny standard; regelen beholder 3). Snitt avvik i månedspris / fylling:

| | 2022 Norge, NTC | 2022 Sverige, NTC | 2023 Norge, NTC | 2023 Sverige, NTC |
|---|---|---|---|---|
| Tak 3 | 81,6 / 14,0 | 56,2 / 9,8 | 25,8 / 10,1 | 18,0 / 8,8 |
| **Tak 5** | **69,4** / 12,4 | **52,6** / 8,5 | 25,8 / 10,1 | 18,0 / 8,8 |
| Tak 10 | 65,5 / 11,2 | 52,2 / 8,3 | 25,8 / 10,1 | 18,0 / 8,8 |
| Tak 5, σ 0,07 | 64,3 / 11,0 | 50,9 / 8,0 | 25,3 / 10,0 | 17,5 / 8,6 |
| **Tak 5, sentrert budkurve** (standard fra 4. des. 2026) | **60,3** / 10,7 | **48,6** / 7,5 | **21,1** / 7,4 | 18,3 / **6,6** |

**Sentrert budkurve** (`sonemodell.BUDSENTRERING_SYSTEM = 1,27`, se [scenarioer.md](scenarioer.md)): med vannverdier
fra systemSDP-en brukte budkurven mer vann enn SDP-ens politikk. Etter sentreringen er alle fire variantene like gode
eller bedre, og fyllingen treffer bedre i alle. 2022 med Sverige og NTC: NO1/NO2/NO5 164/186/144 mot faktisk 193/211/192
(før 150/169/127), NO3/NO4 47/33 mot 42/24, SE3/SE4 129/138 mot 129/152. Kjør:
`python verktoy/valider_2023.py 2022 --system --ntc --sverige` (`--usentrert` gir den gamle).

Taket binder aldri i 2023. Med tak 5 (Sverige, NTC): NO1/NO2/NO5 150/169/127 mot faktisk 193/211/192, NO3/NO4 36/25 mot
42/24, SE1/SE2 53/54 mot 59/62, SE3/SE4 119/130 mot 129/152. σ 0,07 hjelper litt, men er ikke tatt i bruk (ett parameter
til tilpasset ett år).

**Det som gjenstår:** NO5 blir for billig (127 mot 192). NO5 eksporterer fullt til NO2 nesten hele året, prisen settes av
egen vannverdi (systemet × faktor 1–2), og modellen tapper NO5 om høsten (56–66 % mot NVE 70–86 %). I virkeligheten holdt
NO5 igjen og hadde samme pris som NO1. Hovedårsaken er den samme: systemets vannverdi er for lav for sør. Det riktige
grepet er en vannverdi for sør som ikke blandes med vannet i nord, f.eks. en systemSDP for sør der nord er et «naboland»
med prisfunksjon og NTC time for time (som kontinentet), i stedet for et eget magasin med ukesgrense.

### SDP for sør med nord som naboland

`systemsdp.beregn_sor` (eksperimentell): sør (NO1, NO2, NO5, SE3, SE4) får sitt eget magasin, og nord er et naboland
med prisfunksjon rundt nordens pris og flyten mot sør i en referansekjøring (systemSDP med ett magasin), og NTC time for
time på linjene mellom dem. I timemodellen bruker sør denne vannverdien og nord systemets
(`sonemodell.simuler(systemverdi=[...])`, `systemsdp.nord_og_sor`). Snitt avvik i månedspris:

| | 2022 Norge, NTC | 2022 Sverige, NTC | 2023 Norge, NTC | 2023 Sverige, NTC |
|---|---|---|---|---|
| Ett magasin | **69,4** | **52,6** | 25,8 | **18,0** |
| Sør-SDP | 91,4 | 85,9 | **22,9** | 18,7 |

**Det gjør 2022 mye verre** (sør 45–70 EUR/MWh mot faktisk 190–210). Sør-SDP-en gir lavere vannverdi enn systemet
(70 mot 105 ved 50 % fylling om høsten). Energibalansen forklarer det: med normalt tilsig (106 TWh), vind og annen fast
produksjon (80 TWh) og import fra nord som i referansekjøringen (54 TWh, linjene fulle 58 % av timene) har sør ca. 15 TWh
mer enn forbruket (189 TWh) og den faktiske eksporten (36 TWh). **Fysisk var sør ikke kort på energi i 2022.** Den høye
prisen må komme fra prisforventningene, ikke fra knapphet på vann.

### Prisforventning for neste år

`systemsdp.beregn(neste_aar=...)` skalerer de kontinentale prisene i årene etter (SDP-en er ellers syklisk: samme år
igjen og igjen). Testet med «nabo»: nabolandenes pris de siste 8 ukene / de første 8 (2022: 1,64 med Sverige, 1,92 uten;
2023: 0,75–0,80). Snitt avvik i månedspris / fylling:

| | 2022 Norge, FRAM | 2022 Norge, NTC | 2022 Sverige, NTC | 2023 Norge, NTC | 2023 Sverige, NTC |
|---|---|---|---|---|---|
| neste_aar = 1 | 55,6 / 11,7 | 69,4 / 12,4 | 52,6 / 8,5 | **25,8** / 10,1 | **18,0** / 8,8 |
| neste_aar = «nabo» | **35,7** / 7,3 | **48,6** / 9,0 | **46,2** / 7,1 | 30,8 / 11,8 | 19,7 / 10,3 |

- **I 2022 er dette det største enkeltgrepet så langt.** Bare Norge med FRAM: NO2 200 mot faktisk 211, snitt avvik 35,7
  (fra 55,6), og fyllingen treffer bedre. Produsentene i 2022 verdsatte vannet etter at prisene skulle bli enda høyere.
- **I 2023 blir det litt verre:** sør var allerede for billig, og forholdet under 1 senker det mer.
- Forholdet mellom spotpriser på slutten og starten av året er en grov stedfortreder for forventningene. Det riktige er
  terminprisene (for eksempel tysk årskontrakt for neste år) slik de var gjennom året. Ikke standard.

## Neste steg (forslag)

1. ~~Sjekke kapasitetene mellom områdene~~ (gjort: NTC time for time, se [kapasitet_ntc.md](kapasitet_ntc.md)).
2. **Myk nedre grense** på magasinet (straff som øker når fyllingen går under historisk minimum), kalibrert mot NVE.
3. **Faktisk svensk tilsig for 2023** fra ENTSO-E (produksjon og fylling per område), i stedet for et normalår.
4. **Vær i alle ledd:** vind og forbruk per værår (FRAM har serier for 1991–2020), ikke bare tilsig. Et vått år er ofte
   også mildt og vindfullt.
5. ~~Prisforventning for neste år~~ (prøvd: stor forbedring i 2022, litt verre i 2023). Neste: terminpriser
   (neste års kontrakt gjennom året) i stedet for forholdet mellom spotpriser på slutten og starten av året.

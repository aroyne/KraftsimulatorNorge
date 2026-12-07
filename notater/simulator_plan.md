# Simulatoren: plan for formidlingsverktøyet

> Desember 2026. Utkast. Kode så langt: `scenario.ukeserier`, `scenario.kjor_vaeraar(detaljer=True)`,
> `verktoy/forhandsberegn.py`, appen `apper/simulator/app.py` og `apper/bygg.py` (Shinylive).

## Målgruppe og valg

**Brukerne er beslutningstakere på lavt nivå**, f.eks. lokalpolitikere. De skal kunne utforske hva **utbygging av ny
energiproduksjon og ny industri i Norge** gjør med prisene, og etter hvert **elektrifisering** (elbillading,
oppvarming) og **boligstandarder** (energieffektivisering). Det betyr:

- **Plassering er et hovedvalg**, ikke bare mengde: industri i nord og i sør gir svært ulike priser lokalt.
- **Få valg, enkelt språk**, og forklaring av hvorfor resultatet blir som det blir.
- Forventninger (ventet utbygging) er et viktig budskap, men ikke et valg i første versjon.

## Hva den skal vise

Brukeren skal kunne utforske hvordan prisene i Norge henger sammen med

- **prisene på kontinentet** (krise, normal, lav),
- **forventningene** (hva produsentene tror om prisene og kraftsystemet framover),
- **utbygging i Norge** (ny vind, nytt forbruk), og om den er ventet eller på plass,
- **været** (29 værår med tilsig, vind, forbruk og kontinentpriser som henger sammen).

Målet er dynamikken, ikke å gjenskape et bestemt år. Budskapene modellen kan bære (se
[scenarioer.md](scenarioer.md) og [vannverdier_oppsummering.md](vannverdier_oppsummering.md)):

- Prisnivået i Norge følger kontinentet, men ligger lavere, og hvor mye lavere avhenger av vann og kabler.
- Forventninger flytter prisen like mye som været: frykt for krise gir høyere pris nå, ventet vind lavere.
- Ventet vind senker prisen før noe er bygget, men gjør et tørt år dyrere.
- Tørre år, og særlig tørre år på rad, er dyre fordi magasinene tømmes og importen er begrenset.
- Nord og sør skilles av nettet, ikke av vannet.

## Hvordan: forhåndsberegnet, i nettleseren

Modellen er for treg til å kjøre mens brukeren venter (ett værår tar ca. 1 minutt, med vannverdier for systemet og
8760 markedsoppgjør). Planen:

1. **Forhåndsberegne et rutenett** av valg over alle værårene (`verktoy/forhandsberegn.py`).
2. **En nettapp** som blar i resultatene, laget som Energia-appene: Shiny for Python via Shinylive, slik at Python
   kjører i nettleseren og appen kan ligge på GitHub Pages uten server.

### Rutenettet (første versjon)

| Valg | Verdier |
|---|---|
| Scenario (prisnivå og forventning på kontinentet) | krise, normal, lav |
| Ny produksjon | ingen; vind på land i nord (NO3/NO4), havvind i sør (NO2), kjernekraft i Midt-Norge (NO3) eller på Østlandet (NO1): 10 eller 20 TWh/år |
| Ny industri (flatt forbruk) | ingen; i nord (NO3/NO4) eller i sør (NO1/NO2): 10 eller 20 TWh/år |
| Nytt nett samtidig | nei; ja (nett nord–sør, og for ny produksjon en kabel NO2–Tyskland på 1400 MW per 10 TWh) |
| Utbyggingen er | på plass |
| Værår | 1991–2019 |

150 kombinasjoner × 29 værår (de 75 uten nytt nett først, de med nett lagt til 6. desember). Ukeserier per kombinasjon og værår: pris per
område og i Norge, kontinentpris, fylling, vannkraft, vind, forbruk og nettoeksport. Ca. 5 MB komprimert.

Kjørt 4.–6. desember 2026 (logg i `data/privat/logg/`). Hver kombinasjon tar ca. 85 sekunder på strøm (29 værår i
parallell), altså ca. 1,8 time per 75 kombinasjoner.

### Appen (første utkast, `apper/simulator/app.py`)

Kjør lokalt med `shiny run apper/simulator/app.py`, eller bygg den til nettleseren med `python apper/bygg.py --vis`
(begge i energia-miljøet, som har shiny og shinylive). Den bygde appen (`bygg/`, ikke i git) er ca. 50 MB med
Pyodide og kan legges på GitHub Pages. Den er testet i Chromium, både lokalt og bygd. Prisene vises i øre/kWh (fast
kurs 11,5 kr/EUR), som engrospris uten nettleie og avgifter.

Det som er med:

- **Valg:** prisene i Europa (lav, normal, krise), ny kraftproduksjon (type og 10 eller 20 TWh), ny industri
  (plassering og 10 eller 20 TWh), hvor du bor (Norge eller et prisområde) og været (alle værår, typisk, tørt 1996,
  vått 2015).
- **Nøkkeltall:** strømpris der du bor, endring fra i dag (uten utbygging) og nettoeksport.
- **Figurer:** ukespris gjennom året med og uten utbyggingen, med Europa stiplet (median og 8 av 10 år som bånd, eller
  ett værår), og årspris per værår med og uten utbyggingen.
- **Forklaring i tekst:** hvorfor prisen endrer seg, nord mot sør, og tørre og våte år.

Værårene i søylefiguren er sortert etter årlig tilsig i Norge (fra FRAM, skalert til dagens system; 96 TWh i 1996
til 168 TWh i 2000), så de tørre og dyre årene står til venstre. Valget «nytt nett» er med (se under).

Mangler: fyllingen og et eget nord/sør-tall.

### Resultatene (rutenettet, 7. desember 2026, med fleksibelt forbruk)

Median over værårene, EUR/MWh (nord = snitt NO3/NO4, sør = snitt NO1/NO2/NO5), én utbygging om gangen, uten nytt nett:

| Utbygging | Normal: Norge | nord | sør | Krise: Norge | nord | sør | Lav: Norge | nord | sør |
|---|---|---|---|---|---|---|---|---|---|
| Ingen | 60 | 52 | 64 | 163 | 151 | 172 | 25 | 22 | 27 |
| Vind på land i nord, 10 TWh | 53 | 35 | 61 | 146 | 109 | 165 | 22 | 14 | 26 |
| Vind på land i nord, 20 TWh | 45 | 18 | 58 | 130 | 62 | 161 | 18 | 6 | 24 |
| Havvind i sør, 10 TWh | 52 | 48 | 54 | 145 | 140 | 151 | 20 | 19 | 22 |
| Havvind i sør, 20 TWh | 42 | 42 | 43 | 126 | 128 | 129 | 16 | 16 | 16 |
| Kjernekraft i Midt-Norge, 10 TWh | 52 | 35 | 60 | 145 | 110 | 165 | 21 | 14 | 25 |
| Kjernekraft i Midt-Norge, 20 TWh | 45 | 16 | 58 | 127 | 60 | 161 | 18 | 5 | 24 |
| Kjernekraft på Østlandet, 10 TWh | 51 | 47 | 53 | 143 | 139 | 150 | 20 | 19 | 22 |
| Kjernekraft på Østlandet, 20 TWh | 41 | 41 | 43 | 123 | 125 | 127 | 15 | 16 | 16 |
| Industri i nord, 10 TWh | 68 | 67 | 68 | 186 | 189 | 182 | 29 | 29 | 29 |
| Industri i nord, 20 TWh | 79 | 87 | 72 | 227 | 252 | 189 | 34 | 37 | 31 |
| Industri i sør, 10 TWh | 68 | 56 | 74 | 181 | 160 | 195 | 30 | 24 | 33 |
| Industri i sør, 20 TWh | 77 | 60 | 84 | 200 | 170 | 219 | 34 | 26 | 38 |

Med nytt nett (nord–sør, og 1400 MW kabel NO2–Tyskland per 10 TWh ny produksjon), samme oppsett:

| Utbygging | Normal: Norge | nord | sør | Krise: Norge | nord | sør | Lav: Norge | nord | sør |
|---|---|---|---|---|---|---|---|---|---|
| Ingen (bare nett nord–sør) | 59 | 56 | 60 | 163 | 157 | 166 | 24 | 23 | 25 |
| Vind på land i nord, 10 TWh | 56 | 49 | 59 | 154 | 144 | 162 | 22 | 19 | 24 |
| Vind på land i nord, 20 TWh | 50 | 39 | 57 | 147 | 121 | 163 | 19 | 14 | 22 |
| Havvind i sør, 10 TWh | 56 | 53 | 57 | 157 | 154 | 160 | 22 | 21 | 22 |
| Havvind i sør, 20 TWh | 52 | 50 | 53 | 153 | 150 | 154 | 18 | 18 | 19 |
| Kjernekraft i Midt-Norge, 10 TWh | 55 | 50 | 58 | 155 | 145 | 162 | 22 | 20 | 23 |
| Kjernekraft i Midt-Norge, 20 TWh | 50 | 39 | 56 | 148 | 122 | 161 | 19 | 14 | 22 |
| Kjernekraft på Østlandet, 10 TWh | 55 | 52 | 57 | 154 | 149 | 157 | 22 | 20 | 22 |
| Kjernekraft på Østlandet, 20 TWh | 49 | 46 | 51 | 147 | 138 | 150 | 18 | 17 | 19 |
| Industri i nord, 10 TWh | 67 | 66 | 67 | 183 | 182 | 183 | 29 | 28 | 29 |
| Industri i nord, 20 TWh | 75 | 75 | 74 | 204 | 207 | 199 | 33 | 33 | 33 |
| Industri i sør, 10 TWh | 67 | 64 | 68 | 182 | 173 | 184 | 29 | 26 | 30 |
| Industri i sør, 20 TWh | 75 | 70 | 76 | 200 | 190 | 203 | 33 | 30 | 34 |

Med fleksibelt forbruk (fra 7. desember, se under) er utslagene uten nett ca. 30–50 % mindre enn i første kjøring
(5.–6. desember): 20 TWh havvind i sør gir 42 EUR/MWh i Norge (før 26), 20 TWh industri i nord 79 (før 112), og
vind på land i nord 18 i nord (før 7). De første tallene ligger i git-historikken og i `data/privat/deler_uten_fleks/`.

Med nett blir utslagene omtrent halvert igjen, og forskjellen mellom nord og sør nesten borte for industri. I krisen
gir ny produksjon mindre utslag enn i normal (relativt): med kabler følger Norge den høye prisen i Europa. Vind på
land og kjernekraft i nord gir fortsatt lavere pris i nord, fordi nettet nord–sør (+1000 MW) er lite mot 20 TWh
(2,3–2,5 GW i snitt).

**Kjernekraft gir nesten samme priser som vind på samme sted** (normal, 20 TWh, uten nett: Midt-Norge 45 mot 45 for
vind på land i nord, Østlandet 41 mot 42 for havvind i sør; vinterpris 46,5 mot 47,5 i sør). Vannmagasinene jevner ut
at vinden varierer, så **hvor** kraften bygges og om nettet følger med, betyr mye mer enn **hva slags** kraft det er.
Kjernekraften gir litt lavere pris om vinteren og i tørre år (1996: 65 mot 66 for havvind), men forskjellen er liten.
Modellen ser ikke det kjernekraft kan gi utover energien: sikker effekt i kalde, vindstille timer med lite vann, og
mindre behov for nett for å dekke slike timer. Kostnaden for å bygge er heller ikke med.

Retningen er rimelig: ny produksjon senker prisen mest der den bygges, industri øker den mest der den ligger, og
nettet mellom nord og sør skiller områdene.

### Nettet forklarer de store utslagene (6. desember 2026)

Kjøringer med basisåret (2023-vær, normal, EUR/MWh) viser at det er **kapasiteten ut av landet og mellom nord og sør**
som gir de store utslagene, ikke prisresponsen i nabolandene eller formen på vindprofilen:

| Utbygging | Norge | nord | sør | Nettoeksport (TWh) |
|---|---|---|---|---|
| Ingen | 58 | 52 | 61 | 17 |
| 20 TWh havvind i sør | 27 | | | 36 |
| … med glattere vindprofil (som havvind, brukstid ca. 50 %) | 27 | | | 36 |
| … med β = 0,005 i stedet for 0,02 (nabolandets pris faller mindre) | 28 | | | 36 |
| … med 1400 MW ny kabel til Tyskland | 40 | | | 38 |
| … med 2800 MW ny kabel til Tyskland | 47 | | | 37 |
| … med 3500 MW nye kabler (Tyskland, Storbritannia, Nederland) | 56 | | | 36 |
| 20 TWh vind på land i nord | 32 | 7 | 45 | 32 |
| … med nett nord–sør og 2800 MW kabel | 46 | 29 | 53 | 33 |
| 20 TWh industri i nord | 155 | 258 | 70 | 7 |
| … med nett nord–sør | 87 | 90 | 83 | −1 |
| 20 TWh industri i sør | 85 | 71 | 91 | −4 |

Eksporten er omtrent den samme med og uten nye kabler; forskjellen er **hvor mange timer kablene er fulle**. Da
kobles Norge fra prisen i Europa, og vannverdiene faller fordi ekstra vann bare kan selges i timene med ledig
kapasitet. Modellen svarer altså på «hva om vi bygger uten nett». Det er et viktig budskap, men bare halvparten av
bildet, så **nytt nett er nå et eget valg i appen**:

- **Nett nord–sør** (som i `verktoy/utbygging.py`: NO3–NO4 og NO1–NO3 1000 MW, NO3–NO5 500 MW) for alle utbygginger.
- **Ny kabel NO2–Tyskland**, 1400 MW (som NordLink) per 10 TWh ny produksjon, uansett hvor den bygges.

Med nett blir utslagene mer moderate: 10 TWh ny vind senker prisen ca. 9 %, 20 TWh ca. 20 %, og industri i nord gir
omtrent samme pris som industri i sør. Valget av nett er grovt (hvor mye, hvor, og om nettet kommer samtidig), og
appen viser begge deler så forskjellen synes.

Fortsatt åpent:

- ~~**Industri som er fleksibel**~~ er med fra 6. desember (se under).
- **Vind på land i nord gir nær null i nord** uten nett (20 TWh: 7 i normal, 2 i lav). Det er rimelig når nettet er
  fullt, men bør forklares (avkorting, lav pris for produsentene).
- **Sammenligning med NVE og Statnett** (6. desember, se [sammenligning_nve_statnett.md](sammenligning_nve_statnett.md)):
  modellen får de samlede virkningene riktig (havvind og like mye industri utligner hverandre, en ny kabel løfter
  prisen omtrent som hos Statnett), men reagerer ca. 1,5–2 ganger for sterkt når kraftbalansen endres i én retning
  (industri alene ca. +1,6 øre/kWh per TWh mot ca. +1,0 hos NVE). Trolig fordi forbruket er fast i modellen.

### Opprinnelig skisse av appen

- **Valg (venstre):** scenario, ny produksjon (type, plassering, mengde), ny industri (plassering, mengde), værår (eller
  «alle værår»), og hvilket prisområde brukeren vil se (sitt eget).
- **Hovedfigur:** ukespris i Norge gjennom året for valgt værår, med kontinentprisen stiplet, og fyllingen under.
  Med «alle værår»: medianen og 10–90 % som bånd.
- **Sammenlign med utgangspunktet:** samme værår uten utbygging som grå linje, så forskjellen synes.
- **Nøkkeltall:** snittpris Norge, nord og sør, eksport, laveste fylling.
- **Fordeling over værårene:** snittpris per værår som søyler eller punkter, sortert etter tilsig, slik at tørre og
  våte år synes.

## Neste steg og åpne spørsmål

Gjort 6.–7. desember (rutenettet kjørt på nytt, 270 kombinasjoner):

- **Fleksibelt forbruk** (`kraftnorge/fleks.py`): 2500 MW i Norge som reduserer forbruket ved høye priser
  (0,8–1,2 × prisnivået på kontinentet) og 2500 MW som bruker mer ved lave (0,35–0,65 ×), fordelt etter forbruket.
  Med i både timeoppgjøret og vannverdiene. Kalibrert mot NVE, se
  [sammenligning_nve_statnett.md](sammenligning_nve_statnett.md#kalibrering-fleksibelt-forbruk).
- **Kjernekraft som valg** (`utbygging.bygg(kjernekraft=...)`): full effekt utenom sommeren, 60 % i juni–august
  (revisjon), ca. 90 % brukstid, dvs. 10 TWh ≈ 1,3 GW. To steder: Midt-Norge (NO3) og Østlandet (NO1), 10 eller 20
  TWh. Med nytt nett får kjernekraft samme kabel til utlandet som vind (1400 MW per 10 TWh).

- **Størrelser og spillvarme** (vurdert 7. desember, se [storrelser_og_spillvarme.md](storrelser_og_spillvarme.md)):
  appen viser hva valget tilsvarer (Fosen, Sørlige Nordsjø II, SMR, Melkøya, datasentre). Mindre mengder kan
  interpoleres; spillvarme fra datasentre og kjernekraft er foreslått som valg.

- **Nye valg 7. desember** (rutenettet utvidet til 714 kombinasjoner):
  - mengder 1, 2, 5, 10, 15 og 20 TWh (interpolert fra 0, 10 og 20);
  - datasentre (flatt forbruk) med spillvarme, og kjernekraft med fjernvarme (20 % av energien blir spart strøm,
    høyst 2 TWh; spillvarmen er regnet alene og lagt til);
  - nett nord–sør og ny kabel til utlandet hver for seg;
  - hva Europa bygger: som i dag, mye mer sol og vind (svingningene innenfor uka × 2) eller mer jevn produksjon
    (× 0,5), med samme ukesnitt (`scenario.EUROPA`). Regnet for én utbygging om gangen med dagens nett eller nett og
    kabel; for andre valg legger appen til Europa-virkningen av produksjonen og industrien hver for seg. Prisene
    holdes over −50 EUR/MWh, så snittet blir ca. 2 % høyere med mye sol og vind.

- **Flere valg senere 7. desember** (egne jobber ved siden av rutenettet, `verktoy/regn_liste.py`):
  - industri i nord + elektrifisering uten nett regnet nøyaktig (24 kjøringer; der virket ikke sammenleggingen,
    [kontroll_tilnaerming.md](kontroll_tilnaerming.md));
  - solceller på tak som ny produksjon (10 og 20 TWh, med alt annet: 144 kjøringer);
  - opprusting, større turbiner, pumpekraft og batterier, regnet alene med alle tre Europa-valgene (144 kjøringer),
    [sol_vannkraft_lagring.md](sol_vannkraft_lagring.md);
  - de verste timene (forsyningssikkerhet) for ett valg om gangen (162 kjøringer),
    [forsyningssikkerhet.md](forsyningssikkerhet.md).

Deretter:

1. ~~**Elektrifisering og boligstandarder**~~ første versjon 7. desember: flere elbiler og bedre bygg, se
   [elektrifisering.md](elektrifisering.md), med temperatur i elbiler og varmepumper. Gjenstår: tungtransport, lokalt nett.
   Opprinnelig: **Elektrifisering og boligstandarder** krever forbruksprofiler, ikke bare flatt forbruk: elbillading (kveld og
   natt), oppvarming (følger temperaturen, størst på kalde vinterdager) og bedre boliger (mindre oppvarming).
   Temperaturfølsomheten finnes allerede per værår (`inndata.vaeraar`); Energia har sektormodeller som kan gjenbrukes.
2. **Rutenettet vokser raskt** (hvert nytt valg ganger antall kombinasjoner). Med flere typer, områder og
   elektrifisering blir det for stort til å forhåndsberegne alt. Alternativer: en raskere, forenklet modell som kan
   kjøre i appen, eller en enkel responsmodell tilpasset de forhåndsberegnede kjøringene.
   Andre kandidater: ~~sol, kabel til utlandet, nett nord–sør~~ (lagt inn).
3. **Tørre år på rad:** skal appen vise værårene etter hverandre (`kjor_rekke`), eller bare hvert år for seg?
4. ~~**Hvor skal den ligge?**~~ GitHub Pages, som Energia: bygges og publiseres ved push til `main`
   (`.github/workflows/pages.yml`).
5. **Begrensninger som må sies:** NTC-snitt 2019–2024, ett samlet magasin i vannverdiene, forventningen som fast
   faktor, kontinentet påvirkes bare lite av norsk utbygging.

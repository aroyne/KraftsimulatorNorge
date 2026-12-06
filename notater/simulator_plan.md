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
| Ny produksjon | ingen; vind på land i nord (NO3/NO4) eller havvind i sør (NO2): 10 eller 20 TWh/år |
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

### Resultatene (rutenettet, 5.–6. desember 2026)

Median over værårene, EUR/MWh (nord = snitt NO3/NO4, sør = snitt NO1/NO2/NO5), én utbygging om gangen, uten nytt nett:

| Utbygging | Normal: Norge | nord | sør | Krise: Norge | nord | sør | Lav: Norge | nord | sør |
|---|---|---|---|---|---|---|---|---|---|
| Ingen | 59 | 50 | 65 | 159 | 145 | 174 | 23 | 20 | 27 |
| Vind på land i nord, 10 TWh | 48 | 23 | 58 | 134 | 78 | 160 | 18 | 7 | 23 |
| Vind på land i nord, 20 TWh | 38 | 7 | 52 | 113 | 29 | 151 | 11 | 2 | 17 |
| Havvind i sør, 10 TWh | 43 | 40 | 48 | 130 | 123 | 141 | 14 | 14 | 17 |
| Havvind i sør, 20 TWh | 26 | 29 | 28 | 95 | 98 | 101 | 8 | 9 | 7 |
| Industri i nord, 10 TWh | 74 | 75 | 72 | 201 | 220 | 189 | 31 | 32 | 32 |
| Industri i nord, 20 TWh | 112 | 153 | 76 | 341 | 514 | 191 | 48 | 66 | 35 |
| Industri i sør, 10 TWh | 74 | 58 | 82 | 188 | 163 | 209 | 33 | 24 | 36 |
| Industri i sør, 20 TWh | 86 | 64 | 95 | 219 | 180 | 239 | 40 | 28 | 45 |

Med nytt nett (nord–sør, og 1400 MW kabel NO2–Tyskland per 10 TWh ny produksjon), samme oppsett:

| Utbygging | Normal: Norge | nord | sør | Krise: Norge | nord | sør | Lav: Norge | nord | sør |
|---|---|---|---|---|---|---|---|---|---|
| Ingen (bare nett nord–sør) | 56 | 54 | 58 | 159 | 153 | 163 | 22 | 21 | 23 |
| Vind på land i nord, 10 TWh | 51 | 45 | 55 | 149 | 135 | 159 | 18 | 16 | 19 |
| Vind på land i nord, 20 TWh | 44 | 29 | 54 | 138 | 103 | 159 | 13 | 8 | 17 |
| Havvind i sør, 10 TWh | 51 | 50 | 53 | 151 | 148 | 155 | 18 | 18 | 18 |
| Havvind i sør, 20 TWh | 46 | 45 | 47 | 147 | 142 | 148 | 13 | 12 | 13 |
| Industri i nord, 10 TWh | 72 | 71 | 72 | 192 | 193 | 192 | 30 | 29 | 31 |
| Industri i nord, 20 TWh | 86 | 87 | 84 | 225 | 237 | 214 | 39 | 39 | 38 |
| Industri i sør, 10 TWh | 71 | 67 | 73 | 190 | 181 | 193 | 30 | 28 | 31 |
| Industri i sør, 20 TWh | 84 | 78 | 86 | 218 | 207 | 221 | 38 | 34 | 39 |

Med nett blir utslagene omtrent halvert eller mer, og forskjellen mellom nord og sør nesten borte for industri. I
krisen gir vind mindre utslag enn i normal (relativt): med kabler følger Norge den høye prisen i Europa. Vind på land
i nord gir fortsatt lav pris i nord, fordi nettet nord–sør (+1000 MW) er lite mot 20 TWh (2,3 GW i snitt).

Retningen er rimelig: vind senker prisen mest der den bygges, industri øker den mest der den ligger, og nettet
mellom nord og sør skiller områdene. Men utslagene er store: 20 TWh havvind i sør halverer prisen, og 20 TWh
industri i nord gir svært høye priser i nord.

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

- **Industri som er fleksibel** (kan redusere ved høye priser) ville dempet prisene i nord. Nå er forbruket flatt.
- **Vind på land i nord gir nær null i nord** uten nett (20 TWh: 7 i normal, 2 i lav). Det er rimelig når nettet er
  fullt, men bør forklares (avkorting, lav pris for produsentene).
- **Sammenligning med NVE og Statnett** (første søk 6. desember; dokumentene er ikke lest i detalj, tallene må
  kontrolleres). Retningen stemmer: Statnetts kortsiktige markedsanalyser (2023–2028 og 2024–2029) forklarer de lave
  prisene i nord med flaskehalser i nettet og overskudd i Nord-Norge og Nord-Sverige, og sier at moderat høyere
  forbruksvekst i nord og midt vil løfte prisene der vesentlig. Analysen av transportkanaler beskriver et svakt nett
  i Nord-Norge med stort overføringsbehov ut av området. Fagrapporten om Sørlige Nordsjø II skal ifølge sammendraget
  finne liten prisvirkning av havvind og høyere forbruk sammen når Norge er i energibalanse. Ingen direkte
  sammenlignbare tall (pris per TWh) er funnet ennå. Kilder:
  [KMA 2023–2028](https://www.statnett.no/globalassets/for-aktorer-i-kraftsystemet/planer-og-analyser/kma/kortsiktig-markedsanalyse-kma-2023-2028.pdf),
  [KMA 2024–2029](https://statnett.no/globalassets/for-aktorer-i-kraftsystemet/planer-og-analyser/kma/kortsiktig-markedsanalyse-2024-2029.pdf),
  [Transportkanaler 2023–2050](https://www.statnett.no/globalassets/for-aktorer-i-kraftsystemet/planer-og-analyser/atk/analyse-av-transportkanaler-2023-2050.pdf),
  [Havvind i Sørlige Nordsjø II](https://www.statnett.no/globalassets/havvind/fagrapport-om-havvind-i-sorlige-nordsjo-ii.pdf),
  [NVE: Utviklingen i kraftmarkedet mot 2050](https://publikasjoner.nve.no/diverse/2024/utviklingen-i-kraftmarkedet-mot-2050.pdf).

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

1. **Elektrifisering og boligstandarder** krever forbruksprofiler, ikke bare flatt forbruk: elbillading (kveld og
   natt), oppvarming (følger temperaturen, størst på kalde vinterdager) og bedre boliger (mindre oppvarming).
   Temperaturfølsomheten finnes allerede per værår (`inndata.vaeraar`); Energia har sektormodeller som kan gjenbrukes.
2. **Rutenettet vokser raskt** (hvert nytt valg ganger antall kombinasjoner). Med flere typer, områder og
   elektrifisering blir det for stort til å forhåndsberegne alt. Alternativer: en raskere, forenklet modell som kan
   kjøre i appen, eller en enkel responsmodell tilpasset de forhåndsberegnede kjøringene.
   Andre kandidater: sol, kabel til utlandet, nett nord–sør.
3. **Tørre år på rad:** skal appen vise værårene etter hverandre (`kjor_rekke`), eller bare hvert år for seg?
4. ~~**Hvor skal den ligge?**~~ GitHub Pages, som Energia: bygges og publiseres ved push til `main`
   (`.github/workflows/pages.yml`).
5. **Begrensninger som må sies:** NTC-snitt 2019–2024, ett samlet magasin i vannverdiene, forventningen som fast
   faktor, kontinentet påvirkes bare lite av norsk utbygging.

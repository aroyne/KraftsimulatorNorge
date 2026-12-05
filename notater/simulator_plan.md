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
| Utbyggingen er | på plass |
| Værår | 1991–2019 |

75 kombinasjoner × 29 værår, ca. 4 minutter per kombinasjon (5 timer). Ukeserier per kombinasjon og værår: pris per
område og i Norge, kontinentpris, fylling, vannkraft, vind, forbruk og nettoeksport. Ca. 5 MB komprimert.

Kjørt 4.–5. desember 2026 (logg i `data/privat/logg/`). Hver kombinasjon tar ca. 80 sekunder på strøm (29 værår i
parallell), altså ca. 1,5 time for hele rutenettet.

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

Mangler: fyllingen, sortering av værårene etter tilsig, og et eget nord/sør-tall.

### Resultatene (rutenettet, 5. desember 2026)

Median over værårene, EUR/MWh (nord = snitt NO3/NO4, sør = snitt NO1/NO2/NO5), én utbygging om gangen:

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

Retningen er rimelig: vind senker prisen mest der den bygges, industri øker den mest der den ligger, og nettet
mellom nord og sør skiller områdene. **Men utslagene er trolig for store**, og det må sjekkes før appen vises fram:

- **20 TWh havvind i sør halverer prisen** (59 → 26 i normal). Ekstra kraft som ikke kommer ut, presser vannverdiene
  ned, og eksporten er begrenset av NTC-snittet, og nabolandenes pris faller lite per MW eksport (β). I virkeligheten
  ville nok mer av kraften gått ut, eller kablene blitt utvidet. Sammenlign med utbygging.py og med analyser fra NVE
  og Statnett.
- **Industri i nord gir ekstreme priser i nord** (20 TWh: 153 i normal, 514 i krise). NO3 og NO4 har lite import,
  så prisen settes av at vannet blir knapt. Ekte industri ville trolig vært noe fleksibel, og nettet ville blitt
  bygget ut. En variant med mer nett nord–sør (som «Nett nord–sør» i `verktoy/utbygging.py`) bør med i rutenettet.
- **Vind på land i nord gir nær null i nord** (20 TWh: 7 i normal, 2 i lav), som er rimelig når nettet er fullt,
  men bør forklares (avkorting, lav pris for produsentene).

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
4. **Hvor skal den ligge?** GitHub Pages som Energia, eller et annet sted.
5. **Begrensninger som må sies:** NTC-snitt 2019–2024, ett samlet magasin i vannverdiene, forventningen som fast
   faktor, kontinentet påvirkes bare lite av norsk utbygging.

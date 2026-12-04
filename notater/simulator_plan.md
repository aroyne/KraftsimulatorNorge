# Simulatoren: plan for formidlingsverktøyet

> Desember 2026. Utkast. Kode så langt: `scenario.ukeserier`, `scenario.kjor_vaeraar(detaljer=True)`,
> `verktoy/forhandsberegn.py`.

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

Kjøres om natta 4.–5. desember 2026 (logg i `data/privat/logg/`).

### Skisse av appen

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

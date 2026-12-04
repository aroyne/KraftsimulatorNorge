# Slik virker modellen: flytskjema

> Oppdateres når modellen endres. Sist oppdatert: desember 2026 (NTC time for time, regionens pris som forventning,
> budkurve som standard, tilsig per område fra faktisk produksjon, standardscenarioer for prisnivå og forventning,
> grunnlag fra ENTSO-E, egen prisprofil per scenario). Skjemaene er i Mermaid og vises direkte på GitHub og i VS Code (Markdown-forhåndsvisning).

## 1. Oversikt: fra data til priser

```mermaid
flowchart TD
    subgraph DATA["Datagrunnlag"]
        FRAM["FRAM (NVE)<br/>forbruksprofiler og -nivå, vindkapasitet,<br/>linjekapasitet, vannkraft per område,<br/>tilsig, vind og forbruk for værårene"]
        NVE["NVEs magasinstatistikk<br/>fylling per uke og område"]
        ENTSOE["ENTSO-E (standard)<br/>timepriser, forbruk, produksjon, utveksling,<br/>NTC time for time, svensk magasinfylling"]
        EC["Energy-Charts / Nord Pool<br/>(valgfritt grunnlag og faktiske priser<br/>til valideringen; bare internt, data/privat/)"]
    end

    subgraph INN["Inndata for ett år: inndata.lag(år)"]
        FB["Forbruk per område og time<br/>FRAM-profil, skalert til faktisk forbruk"]
        VIND["Vind og annen fast produksjon<br/>faktisk produksjon, fordelt etter kapasitet"]
        TILSIG["Tilsig, regulert og uregulert, per område<br/>energibalanse: områdets produksjon<br/>+ endring i områdets magasin"]
        MAG["Magasin og turbinkapasitet,<br/>startfylling og normalfylling"]
        LINJER["Linjer mellom områdene<br/>FRAM eller NTC time for time"]
        NABO["Nabolandene<br/>faktisk pris og faktisk utveksling per time"]
    end

    FRAM --> FB & LINJER & MAG & TILSIG
    NVE --> MAG & TILSIG
    ENTSOE --> FB & VIND & LINJER & MAG & TILSIG & NABO
    EC -. "kilde=energy-charts" .-> FB & VIND & TILSIG & NABO

    INN --> VV

    subgraph VV["Vannverdier: hva er vannet i magasinet verdt?"]
        direction LR
        REGEL["A. Regelen (standard)<br/>forventet pris × justering for fylling"]
        SDP["B. SDP per område<br/>vannverdi.py, --sdp"]
        SSDP["C. SystemSDP<br/>ett eller to samlede magasiner,<br/>prisdannelse inne i SDP-en"]
    end

    VV --> TIME["Timemodellen: sonemodell.simuler<br/>ett markedsoppgjør per time, hele året"]
    TIME --> UT["Resultat per time og område<br/>pris, produksjon, flyt, fylling, flomtap"]
    UT -. "regelen: ny forventning,<br/>6 runder" .-> REGEL
    UT --> VAL["Validering: valider_2023.py<br/>mot faktiske priser, NVE-fylling og utveksling"]
    EC -. "faktiske priser" .-> VAL
```

**Modellområdene** er NO1–NO5, og med `med_sverige=True` også SE1–SE4. Alle andre land (Danmark, Tyskland,
Nederland, Storbritannia, Finland og, uten Sverige i modellen, de svenske områdene) er **naboland**: de er ikke modellert,
men har en pris som svarer på hvor mye vi handler med dem (se del 3).

## 2. Vannverdiene

Vannverdien er det regulert vannkraft byr inn til i markedet. Tre alternativer, valgt med flagg i `valider_2023.py`:

```mermaid
flowchart LR
    subgraph A["A. Regelen med normalfylling (standard)"]
        A1["Start: forventet pris =<br/>nabolandenes pris de neste 4 ukene"] --> A2["Vannverdi = forventet pris ×<br/>exp(−(fylling − normal) / σ)<br/>faktoren mellom 1/3 og 3"]
        A2 --> A3["Kjør hele året<br/>(timemodellen)"]
        A3 --> A4["Ny forventning = regionens<br/>simulerte pris de neste 4 ukene<br/>(nord: NO3, NO4, SE1, SE2; sør: resten)"]
        A4 -- "dempet, 6 runder" --> A2
    end

    subgraph C["C. SystemSDP (--system, --system2)"]
        C1["Slå sammen magasinene<br/>(ett, eller nord og sør)"] --> C2["For hver uke og hvert værår 1991–2020:<br/>pris fra tilbud og etterspørsel,<br/>eksport etter nabolandenes prisfunksjon"]
        C2 --> C3["Baklengs over året, gjentatt<br/>til kurvene er sykliske"]
        C3 --> C4["Vannverdi for systemet<br/>(uke, tilsigsklasse, fylling)"]
        C4 --> C5["Per område: × justering for om<br/>området er fullere eller tommere<br/>enn systemet (1/5–5)"]
    end
```

- **Fyllingsjusteringen:** under normalen er vannet mer verdt (produser mindre nå), over normalen mindre verdt.
  σ = 0,1: 10 prosentpoeng under normalen gir 2,7 ganger forventet pris (taket er 3).
- **B. SDP per område** (`--sdp`): vannverdikurver for hvert område for seg, regnet fra prisene i en kjøring med regelen.
  Eksperimentell, se [vannverdier.md](vannverdier.md).
- Mer om C i [systemsdp.md](systemsdp.md), og om forventningen i regelen i [kapasitet_ntc.md](kapasitet_ntc.md).

## 3. Én time i timemodellen

```mermaid
flowchart TD
    M0["Magasin ved starten av timen"] --> M1["+ regulert tilsig<br/>det som går over magasinet, er flomtap"]
    M1 --> BUD

    subgraph BUD["Bud inn i markedet (hvert område)"]
        B1["Vind, annen fast produksjon:<br/>pris ≈ 0"]
        B2["Uregulert vannkraft:<br/>pris ≈ 0, ellers går den tapt"]
        B3["Regulert vannkraft: budkurve i 5 trinn,<br/>0,5–1,9 × vannverdien<br/>begrenset av magasin og turbinkapasitet"]
        B4["Udekket forbruk: 4000 EUR/MWh"]
    end

    subgraph NETT["Nett og naboland"]
        N1["Linjer: flyt innenfor kapasiteten<br/>denne timen (FRAM eller NTC)"]
        N2["Naboland: pris = faktisk pris −<br/>β × (vår eksport − faktisk eksport)<br/>β = 0,02 EUR/MWh per MW"]
    end

    BUD --> LP["LP-problem (HiGHS):<br/>dekk forbruket i alle områder<br/>til lavest mulig kostnad"]
    NETT --> LP
    LP --> P["Pris i hvert område =<br/>kostnaden ved 1 MWh mer forbruk"]
    LP --> Q["Produksjon, flyt, eksport"]
    Q --> M2["Magasin − regulert produksjon<br/>→ neste time"]
```

- **Uten flaskehalser** blir prisen lik i alle områdene. Prisforskjeller oppstår bare når en linje er full.
- **Nabolandene:** handler vi akkurat som i virkeligheten, får de sin faktiske pris. Eksporterer vi mer, faller
  prisen der. Det er det som binder prisnivået i Norge til Europa.
- **Budkurve** (`budtrinn`, `budspredning`): i stedet for én vannverdi per område byr regulert vannkraft inn i fem
  deler til ulike priser, slik kraftverk med ulike magasiner gjør. Uten den går et nesten isolert område fra full
  produksjon til ingenting ved én pris.

## 4. Scenarioer: prisnivå og forventning

I simulatoren er det ikke et historisk år som skal gjenskapes, men dynamikken. Tre faste pakker bestemmer prisene på
kontinentet og hva produsentene venter seg (se [scenarioer.md](scenarioer.md)):

```mermaid
flowchart LR
    PAKKE["Scenario<br/>krise / normal / lav"] --> NIVA["Prisnivå på kontinentet<br/>200 / 80 / 40 EUR/MWh<br/>(formen innen måneden fra<br/>2022 / 2023 / 2024, ENTSO-E)"]
    PAKKE --> FORV["Forventning til årene etter<br/>×1,6 / ×1 / ×0,6"]
    BRUKER["Brukerens valg<br/>utbygging i Norge:<br/>vind, kabler, forbruk"] --> INN2["Inndata"]
    NIVA --> INN2
    INN2 --> SDP2["SystemSDP<br/>vannverdier"]
    FORV --> SDP2
    BRUKER -. "ventet utbygging<br/>(årene etter)" .-> SDP2
    SDP2 --> TIME2["Timemodellen"]
    INN2 --> TIME2
    VAER["Værår 1991–2019<br/>(tilsig, vind og forbruk fra FRAM)"] --> TIME2
    VAER --> KONT["Kontinentpriser per værår<br/>(residuallast i nabolandene,<br/>ε kalibrert på ENTSO-E)"] --> TIME2
    TIME2 --> RES2["Priser, produksjon,<br/>eksport, fylling"]
```

Høyere forventet pris → mer vann spares → høyere pris nå. Forventningen alene flytter prisen i Norge med ±20–25 %.
Brukerens utbygging kan være på plass (inndata) eller bare ventet: da regnes vannverdiene med det utbygde systemet i
årene etter (stiplet pil), og 20 TWh ventet vind trekker prisen ned ca. 29 % før noe er bygget (NTC, normal).
Hvert scenario kan kjøres over værårene 1991–2019 (`--vaeraar`): tilsig, vind og forbruk fra samme værår i FRAM, slik
at spredningen mellom tørre, kalde og vindstille år og våte, milde og vindfulle år kommer med. Prisene på
kontinentet følger samme værår (residuallasten i nabolandene); vannverdiene regnes med kontinentprisene fra
hvert værår (døgnsvingningen kalibrert mot referanseåret).

## 5. Valg og hvor de ligger i koden

| Valg | Standard | Alternativ | Kode |
|---|---|---|---|
| Scenario | (historisk år) | krise, normal, lav | `scenario.kjor(d, navn)`, `verktoy/scenarioer.py` |
| Område | NO1–NO5 | + SE1–SE4 (`--sverige`) | `inndata.lag(med_sverige=)` |
| Linjekapasitet | validering: FRAM (nominell); scenarioer: NTC time for time, snitt 2019–2024 | validering: NTC for året (`--ntc`); scenarioer: FRAM (`--fram`), NTC for grunnlagsåret (`--ntc-aar`) | `inndata.lag(kapasitet=)`, `scenario.KAPASITET` |
| Nedre grense på magasinet (systemSDP) | myk: straff 1 × prisnivået under halvparten av laveste historiske fylling | ingen (`--myk=0`), hard (`minfylling=`) | `systemsdp.MYK_STRAFF`, `MYK_SKALA` |
| Vannverdier | regelen | SDP per område (`--sdp`), systemSDP (`--system`, `--system2`) | `sonemodell`, `vannverdi`, `systemsdp` |
| Forventet pris i regelen | regionens pris | områdets egen (`--egen`), hele systemets | `simuler_iterativt(forventning_fra=)` |
| Bud fra regulert vannkraft | budkurve, 5 trinn, spredning 0,5 | én vannverdi (`--ettbud`) | `simuler(budtrinn=, budspredning=)` |
| Fyllingen regelen trekker mot | historisk median per uke | forventet fylling gitt startfyllingen (`--betinget`) | `inndata.lag(maalfylling=)` |
| Utbygging i Norge | ingen | vind, forbruk, kabler, på plass eller ventet | `utbygging.bygg`, `scenario.kjor(forventet=)`, `verktoy/utbygging.py` |
| Formen på prisprofilen | profilår per scenario (2022 / 2023 / 2024), månedsnivå fra grunnlaget | grunnlagsårets profil for alle | `scenario.PROFIL_PER_SCENARIO`, `scenario.profil` |
| Grunnlag (forbruk, produksjon, utveksling) | ENTSO-E | Energy-Charts (bare internt) | `inndata.lag(kilde=)`, `inndata.KILDE` |
| Værår | grunnlagsåret | 1991–2019 med tilsig, vind, forbruk og kontinentpriser (`--vaeraar`) | `scenario.kjor_vaeraar`, `kontinent` |
| Været i vannverdiene (værår) | kontinentpris per værår | normalvær (`--sdp-vaer=ingen`), også vind og forbruk (`alt`) | `systemsdp.beregn(vaer=)` |
| Tilsig i historiske år | fordelt etter faktisk produksjon per område (ENTSO-E) | etter normal andel | `tilsig_fra_balanse(per_omraade=)` |

## Slik oppdateres skjemaet

Rediger Mermaid-blokkene over (tekst, ingen tegneverktøy). Sjekk at det vises riktig i forhåndsvisningen i VS Code
eller på GitHub, og oppdater datoen øverst. Tommelfingerregel: nye datakilder i del 1, nye vannverdimetoder i del 2,
endringer i markedsoppgjøret i del 3, scenarioer i del 4, nye valg i tabellen i del 5.

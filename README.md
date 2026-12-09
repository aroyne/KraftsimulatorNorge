# Kraftsimulator for Norge

Forstudie til et formidlingsverktøy for å utforske scenarioer for det norske kraftsystemet
(ny industri, nye kraftkilder, endret forbruk, nett og kabler, værår).
Bygger på erfaringene fra [KraftsystemSimulator](../KraftsystemSimulator) (Energia, FYS1030).

> Forstudie, påbegynt desember 2026.

**Simulatoren:** <https://aroyne.github.io/KraftsimulatorNorge/>. Brukeren velger prisnivå og hva Europa bygger (som i
dag, mer sol og vind, mer jevn produksjon), ny kraftproduksjon (vind på land i nord, havvind i sør, kjernekraft i
Midt-Norge eller på Østlandet, med eller uten fjernvarme, solceller på tak), nytt forbruk (industri eller datasentre,
med eller uten spillvarme), 1–20 TWh, flere elbiler og bedre bygg, mer av vannkraften (opprusting, større turbiner),
pumpekraft og batterier, og nett nord–sør og ny kabel til utlandet. Appen viser prisen og hvor trangt det blir i de
verste timene. Resultatene er forhåndsberegnet over 29 værår.
Valgene kan settes i lenken, f.eks.
<https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/?industri=i+nord&industri_twh=20&nett=ja>
(navnene er de samme som i appen; adressefeltet viser alltid valgene som er gjort).

## Innhold

| Mappe | Innhold |
|---|---|
| `notater/` | Vurderinger av eksisterende modeller og datasett |
| `kraftnorge/` | Selve modellen (Python-pakke): inndata og sonemodell |
| `verktoy/` | Skript for å hente og bearbeide data, kalibrere og validere |
| `data/entsoe/` | Data fra ENTSO-E (hentes med `verktoy/hent_entsoe.py`, holdes utenfor git) |
| `data/resultater/` | Modellresultater som bygger på ENTSO-E, NVE og SSB (kan deles med kildehenvisning) |
| `data/privat/` | Data med begrenset lisens og valideringen mot dem (bare intern bruk, holdes utenfor git) |
| `data/referanse/` | Referansetall fra NVE (kraftverk, magasinstatistikk) |
| `data/vannkraft/` | Vannkraft samlet per prisområde (laget av `verktoy/samle_vannkraft.py`) |
| `eksterne_data/` | Nedlastede datasett og kode fra andre (holdes utenfor git) |

## Notater

- **[Hovedfunn: oppsummering for politikere](notater/oppsummering.md)**: pris, sted, tørre år på rad, pakker og hvor sikre tallene er
- **[Slik virker modellen (flytskjema)](notater/modell_flytskjema.md)**: datagrunnlag, vannverdier og markedsoppgjøret time for time
- **[Vannverdier: hva vi har lært](notater/vannverdier_oppsummering.md)**: hva SDP er, og hvilke mekanismer som bestemmer vannverdiene og prisen i Norge
- [Simulatoren: plan for formidlingsverktøyet](notater/simulator_plan.md): forhåndsberegnet rutenett og nettapp (utkast)
- [Sammenligning med NVE og Statnett](notater/sammenligning_nve_statnett.md): utslagene per TWh mot NVE, Statnett og Offshore Norge (og kalibreringen av fleksibelt forbruk)
- [Størrelser, flere valg og spillvarme](notater/storrelser_og_spillvarme.md): hva valgene tilsvarer, interpolasjon, fjernvarme og spillvarme
- [Elektrifisering og bedre bygg](notater/elektrifisering.md): elbiler og bygg; årsprisen følger mengden, toppen følger når strømmen brukes
- [Sol, mer vannkraft og lagring](notater/sol_vannkraft_lagring.md): solceller på tak (potensial og virkning), opprusting, større turbiner, pumpekraft og batterier; lagring endrer årsprisen lite i Norge
- [Forsyningssikkerhet i de verste timene](notater/forsyningssikkerhet.md): knapphet viser seg som pris og lav fylling, ikke som for lite effekt; tørre år på rad er den største risikoen, særlig med mye industri i nord uten nytt nett; pakker og følsomhetstester
- [Kraftsystemet i 2030](notater/kraftsystem_2030.md): forbruket NVE og Statnett venter i 2030 gir ca. 25 % høyere pris og omtrent dobbelt så sårbar forsyning i tørre år; ny industri i nord virker dobbelt så mye
- [Klimaendringer i tilsiget](notater/klima_tilsig.md): et våtere klima mot 2050 senker prisen ca. 11 %, men gjør ikke de tørreste årene på rad mindre farlige
- [Kontroll av tilnærmingene i simulatoren](notater/kontroll_tilnaerming.md): interpolasjon og sammenlegging mot nøyaktige kjøringer
- [FRAM-datasettet (NVE)](notater/fram_datasett.md): åpent datasett for Nord-Europa, CC BY 4.0
- [ODIN (KTH)](notater/odin.md): åpen nordisk dispatchmodell i Python
- [Vannkraft per prisområde](notater/vannkraft_per_omraade.md): FRAM samlet og sammenlignet med NVE
- [Første sonemodell: Norge 2023](notater/sonemodell_2023.md): NO1–NO5 med utveksling, kontrollert mot 2023
- [Vannverdier med SDP](notater/vannverdier.md): vannverdikurver per område, sammenlignet med regelen med normalfylling
- [Sverige som egne områder](notater/sverige.md): SE1–SE4 i modellen; volumene treffer, prisnivået i nord gjør det ikke
- [Vannverdier med prisdannelse for hele systemet](notater/systemsdp.md): prisnivået kommer fra modellen selv; for flat sesong, for liten forskjell mellom nord og sør
- [Standardscenarioer: krise, normal, lav](notater/scenarioer.md): prisnivå på kontinentet og forventninger; forventningen alene flytter prisen i Norge ±20–25 %
- [Overføringskapasitet: FRAM mot NTC](notater/kapasitet_ntc.md): markedet fikk bruke mye mindre enn FRAM-kapasiteten i 2023, særlig rundt NO3; NTC time for time gir riktig systempris og større forskjell mellom nord og sør

## Kom i gang

```bash
conda env create -f environment.yml
conda activate kraftnorge
python verktoy/hent_nve_referanse.py   # referansetall fra NVE
python verktoy/samle_vannkraft.py      # krever FRAM-dataene i eksterne_data/
python verktoy/samle_vannkraft_sverige.py   # svensk vannkraft per område (SE1–SE4)
python verktoy/figur_tilsig.py         # figur i notater/figurer/
python verktoy/sjekk_tilsig.py         # kontroll mot energibalanse (SSB + NVE)
python verktoy/kalibrer_magasin.py     # skalering til NVE og kalibrering mot magasinfylling
python verktoy/hent_entsoe.py --test   # sjekk ENTSO-E-nøkkelen (entsoe_token.txt, se under)
python verktoy/hent_entsoe.py 2023     # priser, forbruk, produksjon, flyt, magasin for NO1–NO5 og SE1–SE4 → data/entsoe/
python verktoy/hent_entsoe.py 2023 --land sverige   # bare de svenske områdene (flettes inn)
python verktoy/hent_entsoe.py 2022 2024 --bare priser   # profilår for krise og lav
python verktoy/hent_entsoe.py 2022 2023 2024 --land nabo --bare forbruk produksjon   # været i nabolandene (kontinentpriser per værår)
python verktoy/hent_energy_charts.py 2023   # (valgfritt) faktiske nordiske priser til valideringen, bare intern bruk → data/privat/
python verktoy/valider_2023.py         # kjør sonemodellen for 2023 og sammenlign → data/privat/
python verktoy/valider_2023.py --sdp   # samme, med vannverdikurver fra SDP (eksperimentelt)
python verktoy/valider_2023.py --sverige   # med SE1–SE4 som egne områder (kan kombineres med --sdp)
python verktoy/valider_2023.py --sverige --system --ntc   # vannverdier for hele systemet og NTC time for time (--system2: nord og sør)
python verktoy/sjekk_kapasitet.py 2023   # FRAM-kapasitet mot ENTSO-Es flyt og NTC
python verktoy/scenarioer.py            # standardscenarioene krise, normal, lav (--forventning: 3 × 3) → data/resultater/
python verktoy/scenarioer.py --vaeraar  # over værårene 1991–2019 (--rekke: etter hverandre)
python verktoy/utbygging.py             # utbygging i Norge, på plass eller ventet (--vaeraar)
python verktoy/forhandsberegn.py        # rutenett av valg over værårene til simulatoren → data/resultater/simulator/
python verktoy/regn_liste.py sol        # egne lister ved siden av (nord, sol, mer); samles med forhandsberegn.py --samle
python verktoy/regn_forsyning.py        # de verste timene, ett valg om gangen → data/resultater/simulator/forsyning.csv
python verktoy/torre_aar.py             # tørre år på rad (2002–2003, 2010 og så 1996 osv.) → data/resultater/torre_aar/
python verktoy/kontroller_tilnaerming.py  # kontroll av appens tilnærminger (--sammenlign) → data/privat/
```

Simulatoren (nettappen) trenger shiny og shinylive, f.eks. energia-miljøet fra KraftsystemSimulator:

```bash
shiny run apper/simulator/app.py        # lokalt
python apper/bygg.py --vis              # bygget til nettleseren (Shinylive) → bygg/, klar for GitHub Pages
```

Appen bygges og legges ut på GitHub Pages automatisk ved push til `main` (`.github/workflows/pages.yml`). Det krever
at Pages er satt til «Source: GitHub Actions» under Settings → Pages.

## Kilder og lisenser

Koden er under MIT-lisens (se [LICENSE](LICENSE)). Dataene har egne vilkår og må oppgis med kilde ved gjenbruk:

- **NVE:** [FRAM-datasettet](https://zenodo.org/records/17570105) (CC BY 4.0): tilsig, vannkraft, vind, sol
  (profiler per område, brukt til solceller på tak), forbruk og værår. Også magasinstatistikk og vannkraftverk fra NVEs åpne API-er (`data/referanse/`, `data/vannkraft/`).
- **ENTSO-E:** [Transparency Platform](https://transparency.entsoe.eu): priser, forbruk, produksjon, utveksling og
  handelskapasitet (NTC). Faktiske priser som siteres i notatene (års- og månedssnitt), er ENTSO-Es day-ahead-priser.
- **SSB:** vannkraftproduksjon og pumpekraft (tabell 08307).

Modellresultatene i `data/resultater/` bygger bare på disse kildene. Data fra Energy-Charts og Nord Pool brukes bare
internt i valideringen og ligger utenfor git (`data/privat/`).

## ENTSO-E

Data fra [ENTSO-E Transparency Platform](https://transparency.entsoe.eu) kan gjenbrukes med kildeangivelse.
API-et krever en personlig nøkkel:

1. Registrer deg på transparency.entsoe.eu og bekreft e-postadressen.
2. Send e-post til transparency@entsoe.eu med emnet «RESTful API access» og e-postadressen du registrerte deg med.
3. Når tilgangen er gitt: logg inn, gå til «My Account Settings» og generer en «Web API Security Token».
4. Lagre nøkkelen i `entsoe_token.txt` i prosjektmappen (holdes utenfor git).

## Eksterne data

Lastes ned på nytt slik:

- FRAM demodatasett v0.2: <https://zenodo.org/records/17570105> → pakk ut til `eksterne_data/fram_demo_v0.2/`
- ODIN: <https://github.com/ElisNycander/nordic_model> → `eksterne_data/odin/`

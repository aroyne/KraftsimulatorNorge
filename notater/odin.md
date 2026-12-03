# ODIN – Open DIspatch model for the Nordic power system

Sjekket 2026-12-03. Kode lastet ned til `eksterne_data/odin/nordic_model-main/`.

- **Kilde:** <https://github.com/ElisNycander/nordic_model> (arkivert på Zenodo: 5554151, 5887637)
- **Artikkel:** Nycander & Söder, *An open dispatch model for the Nordic power system*,
  Energy Strategy Reviews 39 (2022), doi:10.1016/j.esr.2021.100775
- **Lisens:** MIT (koden)
- **Status:** Siste endring mars 2022, 3 stjerner. I praksis ikke vedlikeholdt (doktorgradsprosjekt, KTH).

## Hva modellen er

- Python (Pyomo eller Gurobi-API). Standardløser i koden er `ipopt`; eksempelet bruker Gurobi.
  Pyomo med en åpen LP-løser (HiGHS/CBC) skal kunne fungere, men det er ikke testet.
- Alle nordiske prisområder (NO1–NO5, SE1–SE4, FI, DK1–DK2). Landene rundt (DE, NL, GB, PL, baltiske land)
  er med som faste priser eller fast utveksling.
- **Ett magasin per prisområde.**
- **Hele året optimeres samlet.** Magasinfyllingen ved start og slutt er låst til historiske
  ENTSO-E-data. Modellen er altså bygget for å **gjenskape historiske år** (2016–2020) og validere mot dem,
  ikke for fremtidsscenarioer med ny kapasitet.
- Vær: vind, sol og tilsig fra ENTSO-E MAF 2020 (PECD), værår 1982–2016.

## Data

- Liten Excel-data ligger i repoet (`Data/`: mapping MAF→prisområder, lastandeler, kostnadstilpasning).
- Hoveddataene (SQLite) må hentes fra en **Google Drive-lenke** i README og suppleres ved å laste ned fra
  ENTSO-E Transparency (personlig API-nøkkel, oppgitt ca. 15 timer nedlasting).
- Lisens per datakilde står i `Data/data_sources.xlsx`: ENTSO-E (fri bruk), MAF 2020 («free, see email»),
  utledet tilsig («sui generis database right»). **Videreformidling i en offentlig app må avklares.**

## Vurdering for Norge-simulatoren

| Bra | Mindre bra |
|---|---|
| Riktig geografi (prisområder) og Python | Ikke vedlikeholdt siden 2022, data bare til 2020 |
| Validert mot historiske produksjons- og utvekslingsmønstre | Optimering over hele året med låst magasin passer dårlig for «hva hvis» |
| Ferdig kode for MAF-tilsig → prisområder og ENTSO-E-nedlasting | Tung datainnhenting og uklar lisens for MAF-data |

**Konklusjon:** Ikke et godt grunnlag å bygge videre på direkte. Nyttig som **referanse og kodebibliotek**:
koblingen fra MAF/PECD-tilsig til prisområder (`maf_hydro_data.py`), ENTSO-E-nedlastingen
(`entsoe_transparency_db.py`) og valideringsoppsettet (`statistic_calculations.py`).

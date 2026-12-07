# NVEs FRAM-demodatasett (v0.2)

Sjekket 2026-12-03. Pakket ut i `eksterne_data/fram_demo_v0.2/` (ca. 540 MB, holdes utenfor git).

- **Kilde:** Zenodo, <https://zenodo.org/records/17570105> (v0.2, 16.12.2025; v0.1: 17294467)
- **Lisens:** CC BY 4.0, som tillater videreformidling med kildeangivelse.
- **Laget av:** NVE, fra åpne kilder (ENTSO-E, NVE, PyPSA). Kontakt: fram@nve.no
- **Status:** «Work in progress». NVE ønsker tilbakemeldinger og bidrag.
- **Bruk i FRAM-demoen:** Systemet i 2023 kjøres med tre påfølgende værår (1995–1997) i JulES (Julia).
  Varianter: BASE (vannkraft samlet per prisområde), DETAILED (detaljert nordisk vannkraft),
  MODIFIED (norsk forbruk +20 %) og MODIFIED_NORDIC (bare Norden; resten med faste priser fra BASE).

## Innhold

| Del | Innhold | Kommentar for Norge |
|---|---|---|
| Noder | 25 prisområder: NO1–NO5, SE1–SE4, FIN, DK1–2, DEU, NLD, GBR, POL, baltiske land, pluss AUT, BEL, CHE, CZE, FRA, SVK som «dummy» | Riktig geografi |
| Vannkraft | **690 norske kraftverk** (231 svenske, 9 finske), 1463 moduler, 982 magasiner, 136 vassdrag, med vannveier, pumper, forbitapping, PQ-kurver og magasinkurver | Detaljert, på EMPS-nivå. Kan samles til ett magasin per område. |
| Tilsig | 160 tilsigsserier, **daglige, 1981–2020** (40 år); normalperiode 1991–2020 | Lang nok til tørrår (1996, 2010) |
| Vind | Timeserier **1951–2019** (69 år), «stock» og «new» per område. Norge: bare **vind på land** (≈5,1 GW i 2023) | **Mangler norsk havvind.** Profil må lages selv. |
| Sol | Timeserier 1951–2019. Norge: nesten null (17 MW i 2025) | Profiler finnes for NO-områdene; brukt til solceller på tak i simulatoren (samme lisens, CC BY 4.0) |
| Forbruk | Norge delt i **bygninger / industri / annet** per område, i alt ≈134 TWh (2023). Årstall 2021, 2023, 2025. Profiler for 2023 + temperaturavhengige profiler for **værår 1960–2020** | Passer godt med sektormodellene fra Energia |
| Overføring | 94 forbindelser med kapasitet (NTC) og tap for 2021/2023/2025, inkl. alle interne NO-snitt og kablene (NordLink, NSL, NorNed, Skagerrak) | Klar til bruk |
| Termisk | 2206 enheter (mest Tyskland) med brensel, virkningsgrad og CO₂ | Gir prisdannelse i Europa |
| Priser | CO₂ 90 €/t, gass 24,6 €/MWh (flate) | Bør gjøres til brukervalg |

Format: Excel (statiske data) og HDF5 (tidsserier), i NVEs eget skjema (leses av `fram-data`).
Kan også leses direkte med pandas/h5py.

## Vurdering

**Mye bedre enn ventet.** Dette er det beste åpne datagrunnlaget for det norske kraftsystemet jeg har funnet:
riktig inndeling i prisområder, detaljert vannkraft, lange værserier, forbruk per sektor og Europa rundt.
Lisensen tillater bruk i et offentlig verktøy. At datasettet kommer fra NVE, gir troverdighet.

**Mangler og forbehold:**
- Ingen profiler for norsk havvind. Kan lages fra ERA5 eller tilsvarende, eller fra tyske/danske profiler som midlertidig løsning.
- Flate brensel- og CO₂-priser. Ingen prisprofil gjennom året.
- Ikke kalibrert eller dokumentert for andre formål enn FRAM-demoen. Det er versjon 0.x og kan endre struktur
  (endret mappestruktur og landkoder fra v0.1 til v0.2).
- Vannkraften er for detaljert for en interaktiv modell. Den må samles til områdemagasiner,
  og vannverdier må beregnes (eller hentes fra en JulES-kjøring).

## Neste steg

1. Samle vannkraften per prisområde (magasin i TWh, installert effekt, tilsig i TWh/år) og sjekk mot NVEs statistikk.
2. Lag en enkel sonemodell (NO1–NO5 + naboland) for 2023 og sammenlign med faktiske priser og utveksling.
3. Ta kontakt med FRAM-teamet (fram@nve.no) om planene for datasettet, og om ønsket bruk.

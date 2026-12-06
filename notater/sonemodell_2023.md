# Første sonemodell: Norge 2023

2026-12-03. Kode: `kraftnorge/inndata.py`, `kraftnorge/sonemodell.py`. Validering: `verktoy/valider_2023.py`.

> **Kilder:** Kontrollen ble først gjort med timepriser og utveksling fra Energy-Charts, der prisene for de fleste
> nordiske områdene er merket «for private and internal use only» (Nord Pool). Rådata, modellresultater og figurer
> fra kontrollen ligger derfor i `data/privat/` (utenfor git). Års- og månedssnittene som siteres i dette og de andre
> notatene, er de samme som ENTSO-Es day-ahead-priser (kontrollert 6. desember 2026), og kilden for dem er
> [ENTSO-E Transparency Platform](https://transparency.entsoe.eu).

## Hva modellen gjør

- **Områder:** NO1–NO5, time for time gjennom hele 2023 (8760 timer).
- **Naboland:** SE1, SE2, SE3, FI, DK1, DE, NL og GB (GB-pris mangler; NL brukes i stedet).
  Hvert naboland har en prisfunksjon rundt det som faktisk skjedde den timen:

      pris = faktisk pris − β × (eksport fra Norge − faktisk eksport)

  Med samme handel som i virkeligheten får nabolandet sin faktiske pris. Mer eksport fra Norge senker prisen der.
- **Nett:** overføringskapasitet (NTC) mellom områdene og til utlandet, fra FRAM (2023).
- **Forbruk:** FRAMs timeprofiler per område og sektor, skalert til faktisk norsk forbruk (134,5 TWh).
- **Vind og annet:** faktisk norsk vindproduksjon (13,9 TWh) fordelt etter kapasitet per område. Gasskraft
  ligger etter FRAMs anlegg, og avfall og annen fornybar etter forbruket.
- **Vannkraft:** ett magasin og en elvekraftdel per område (`data/vannkraft/omraader.yaml`).
  Tilsiget i 2023 er regnet ut som produksjon + endring i magasin per uke og område (nyttbart tilsig).
- **Markedet:** ett LP-problem per time. Vind, elvekraft og annet byr inn til null, regulert vannkraft til
  vannverdien, og nabolandene etter prisfunksjonen. Prisen i området er skyggeprisen på kraftbalansen.
- **Vannverdi:**

      vannverdi = forventet pris × exp(−(fylling − normalfylling) / σ)

  Forventet pris er områdets eget prissnitt de neste fire ukene, hentet fra modellen selv i
  gjentatte runder. Første runde bruker nabolandenes priser.

Standardverdier: σ = 0,1, β = 0,02 EUR/MWh per MW, horisont 4 uker. Én kjøring tar ca. 7 s, og med
6 runder for forventningene ca. 45 s.

## Resultat mot 2023

| | Pris modell | Pris faktisk | Korrelasjon (uke) | Fylling, avvik (%-poeng) | Fylling ved årsslutt, modell / NVE |
|---|---:|---:|---:|---:|---:|
| NO1 | 63 | 67 | 0,93 | 5,5 | 62 / 64 % |
| NO2 | 65 | 79 | 0,87 | 2,9 | 70 / 69 % |
| NO3 | 51 | 39 | 0,76 | 6,3 | 61 / 54 % |
| NO4 | 42 | 30 | 0,46 | 7,4 | 65 / 55 % |
| NO5 | 63 | 67 | 0,93 | 3,1 | 65 / 64 % |

(Priser i EUR/MWh, årssnitt.)

| | Modell | Faktisk |
|---|---:|---:|
| Vannkraft (TWh) | 133,4 | 136,3 |
| Eksport / import (TWh) | 38,1 / 23,3 | 28,4 / 11,4 |
| Nettoeksport (TWh) | 14,8 | 17,1 |
| – derav import fra Sverige (TWh) | 15,4 | 5,9 |

### Det som fungerer

- **Sør-Norge (NO1, NO2, NO5):** prisene følger det faktiske forløpet gjennom året (korrelasjon 0,87–0,93 på ukenivå),
  med høye priser om vinteren, fall i snøsmeltingen og stigning om høsten. Nivået er 3–4 EUR/MWh for lavt i NO1 og NO5.
- **Magasinfyllingen** følger NVEs målinger godt i NO1, NO2 og NO5 (avvik 3–5 prosentpoeng).
- **Prisforskjellen mellom nord og sør** kommer fram, fordi overføringskapasiteten mellom områdene er med.
- **Energibalansen** går opp time for time, og modellen er rask nok til å kjøre mange scenarioer.

### Det som ikke fungerer ennå

1. **For mye handel, særlig med Sverige.** Modellen importerer 15 TWh fra Sverige, mot faktisk 6, og sender mye
   videre til kontinentet. Prisfunksjonen for nabolandene demper dette, men ikke nok. Med større β blir handelen
   mer realistisk, men prisene i Norge drives for mye mot nabolandenes. Sannsynlig årsak: én felles β for alle land,
   og at Sverige i virkeligheten har egne flaskehalser og egen vannkraft.
2. **Nord-Norge (NO3, NO4) er for dyrt** (12 EUR/MWh for høyt) og holder igjen for mye vann.
   I 2023 kjørte produsentene i nord magasinene langt under normalen ved lave priser. Det klarer ikke en regel
   som trekker mot normalfyllingen.
3. **NO2 er for billig om sommeren og høsten** (ca. 40 mot 60–80 EUR/MWh). Vannverdien bygger på
   forventet pris de neste fire ukene. Et halvt års horisont ble testet og ga ikke bedre resultat, men det
   underliggende problemet er det samme: verdien av vann som spares til vinteren fanges dårlig.
4. **Forventningene konvergerer ikke helt** etter 6 runder (endring ca. 5 EUR/MWh i siste runde).

Prøvd uten å løse problemene: horisont 4–52 uker, σ 0,05–0,4, β 0–0,1 og forankring av forventningen
mot nabolandenes priser (andel 0–1). Grid-resultatene er beskrevet i samtalen og kan gjenskapes med
`simuler_iterativt` og ulike parametre.

## Vurdering

Som første versjon er dette lovende. Den grunnleggende mekanikken fungerer: værbestemt tilsig, magasiner,
flaskehalser og utveksling gir prisforskjeller og sesongmønster i riktig retning. Sør-Norge treffer godt.
De to største svakhetene, handelen med Sverige og vannverdiene i nord, er kjente problemer i
markedsmodellering, og begge har etablerte løsninger.

## Neste steg (forslag)

1. **Bedre vannverdier.** Regn ut vannverdikurver (verdi som funksjon av fylling og uke) med enkel
   stokastisk dynamisk programmering over mange værår, i stedet for regelen med normalfylling. Det er slik
   EMPS/Samkjøringsmodellen gjør det, i forenklet form. Det er viktigst for nord og for scenarioer.
   *Første forsøk gjort, se [vannverdier.md](vannverdier.md): ikke bedre enn regelen for 2023 ennå;
   med prisrespons treffer SDP-en volumene bedre, regelen prisene.*
2. **Nabolandene.** Egen β per land (større marked = flatere kurve), eller modellere Sverige (SE1–SE4)
   som egne områder med egen vannkraft. FRAM-datasettet har det som trengs.
   *Sverige er lagt inn, se [sverige.md](sverige.md): volumene treffer, men prisnivået i nord flyter
   uten de faste svenske prisene som anker.*
3. **Data med åpen lisens.** ENTSO-E Transparency (gratis nøkkel) gir priser, flyt og produksjon per prisområde.
   Det trengs for publisering, og gir bedre kontroll av produksjonen per område.
4. **Scenarioer.** Når modellen er god nok: kjøre «2023-systemet + endring» over mange værår (FRAM 1991–2020)
   i stedet for ett historisk år. Det er dette formidlingsverktøyet skal vise.

# Vannverdier med stokastisk dynamisk programmering (SDP)

> Desember 2026. Kode: `kraftnorge/vannverdi.py`, `sonemodell.simuler_sdp`.
> Kontroll: `python verktoy/valider_2023.py --sdp` (resultater i `data/privat/validering_2023_sdp/`).

## Hvorfor

Sonemodellen setter i dag vannverdien med en regel:
vannverdi = forventet pris × exp(−(fylling − normalfylling)/σ).
Normalfyllingen er medianen av NVEs magasinstatistikk. Regelen er kalibrert på hvordan magasinene
faktisk har blitt kjørt, og det er både styrken og svakheten:

- For et historisk år treffer den godt, fordi den arver all praktisk erfaring som ligger i fyllingskurvene.
- I et scenario med et annet kraftsystem (mye nytt forbruk, mer vind, nye kabler) er det ingen grunn
  til at den historiske normalfyllingen fortsatt er riktig. Da trengs vannverdier som følger av
  systemet selv. Det er dette EMPS/Samkjøringsmodellen og ProdRisk gjør.

## Metoden

Én SDP per prisområde, med ett samlet magasin:

- **Tilstand:** fylling (41 nivåer) og tilsigsklasse forrige uke (tørt / normalt / vått, fra
  tilsiget de siste 4 ukene). Ukentlige steg, 52 uker.
- **Usikkerhet:** de 30 værårene 1991–2020 fra FRAM, skalert til NVE. Hvert værår følges som det er,
  slik at overgangen mellom tilsigsklasser er hentet fra virkelige år.
- **Inntekt:** vannet produseres i ukas dyreste timer, innenfor turbinkapasiteten minus normalt
  uregulert tilsig. Prisene er områdets timepriser fra en modellkjøring (kraftverkene er pristakere).
- **Baklengs og syklisk:** året regnes baklengs 4 ganger, slik at slutten av året henger sammen med starten.
- **Vannverdi** = den deriverte av forventet framtidig verdi med hensyn på fylling.
- **Nedre grense (valgfri):** 10 %-kvantilen av NVEs historiske fylling per uke (unntatt året som
  simuleres). Den skal representere at et samlet magasin ikke kan tømmes helt: enkeltmagasiner,
  manøvreringsreglement og sikkerhetsmargin mot sen snøsmelting.

Vannverdikurvene regnes ut på under ett sekund for alle fem områder. En kjøring av året tar 5–7 s.

## Resultat mot 2023

| | Regel (normalfylling) | SDP, første utgave | + tilsigsklasse og nedre grense | + prisrespons | + prisnivå neste år | Faktisk |
|---|---|---|---|---|---|---|
| Snittpris NO1–NO5 (EUR/MWh) | 63 / 65 / 51 / 42 / 63 | 68 / 71 / 55 / 41 / 67 | 69 / 76 / 59 / 47 / 69 | 65 / 73 / 55 / 45 / 64 | 59 / 65 / 51 / 43 / 59 | 67 / 79 / 39 / 30 / 67 |
| RMSE månedspris (EUR/MWh) | 11 / 17 / 17 / 20 / 12 | 33 / 20 / 24 / 18 / 35 | 24 / 16 / 23 / 20 / 24 | 25 / 16 / 22 / 19 / 25 | 25 / 18 / 19 / 17 / 25 | |
| Korrelasjon ukepris | 0,93 / 0,87 / 0,76 / 0,46 / 0,93 | 0,42 / 0,67 / 0,55 / 0,46 / 0,30 | 0,74 / 0,68 / 0,75 / 0,58 / 0,74 | 0,75 / 0,80 / 0,67 / 0,56 / 0,74 | 0,80 / 0,83 / 0,68 / 0,56 / 0,80 | |
| RMSE fylling (%-poeng) | 5,5 / 2,9 / 6,3 / 7,4 / 3,1 | 16,8 / 6,9 / 6,1 / 4,5 / 11,1 | 11,9 / 2,5 / 5,8 / 8,7 / 6,2 | 18,5 / 3,0 / 5,5 / 4,8 / 4,7 | 15,4 / 4,1 / 4,6 / 3,7 / 4,6 | |
| Vannkraft (TWh) | 133,4 | 131,5 | 128,7 | 131,3 | 135,9 | 136,3 |
| Nettoeksport (TWh) | 14,8 | 12,9 | 10,1 | 12,7 | 17,2 | 17,1 |
| Eksport / import (TWh) | 39,7 / 24,9 | 40,2 / 27,3 | 36,6 / 26,5 | 39,7 / 27,0 | 40,9 / 23,7 | 28,4 / 11,4 |

«SDP, første utgave»: uavhengig tilsig fra uke til uke, ingen nedre grense, pristaker, iterert 4 runder.
De andre SDP-kolonnene bygger på hverandre fra venstre mot høyre, med én runde fra regelens priser.
Siste kolonne er det `valider_2023.py --sdp` kjører (ca. 2 minutter).

### Prisrespons

I første utgave var kraftverkene pristakere: de så faste timepriser og la produksjonen i de dyreste timene.
Nå ser de at prisen faller når de produserer mer:

- **Måling:** sonemodellen kjøres to ganger per område med områdets regulerte produksjon låst til
  referansen ± 15 % av effekten. Resten av systemet (andre områder, nabolandene med sin β, linjene) svarer
  som i modellen. Det gir per time hvor mye prisen faller ved mer produksjon og stiger ved mindre
  (glattet over et døgn). Ti kjøringer, ca. 70 s.
- **Typiske tall (median):** 7–25 EUR/MWh per GW, størst i NO4. Når linjene ut er fulle, faller prisen mye
  mer: +1 GW i NO4 gir i snitt −24 EUR/MWh, −1 GW gir +170 EUR/MWh.
- **I SDP-en:** ukas vann fordeles slik at prisen blir lik i alle timer der det produseres (slik EMPS gjør),
  og verdien er arealet under priskurven (samfunnsøkonomisk overskudd), ikke inntekt til faste priser.

Effekt: bedre ukekorrelasjon i NO2 (0,68 → 0,80) og bedre fylling i NO4 og NO5.

### Prisnivået neste år

Den sykliske beregningen antar at neste år ligner dette. For 2023 betyr det at modellen venter en ny vinter
med januarpriser på over 100 EUR/MWh (slutten av energikrisen) og sparer vann gjennom høsten. Med
`neste_aar="nabo"` skaleres prisene i de framtidige årene med nabolandenes prisnivå de siste 8 ukene delt på
de første 8 (0,74 for 2023). Året som simuleres beholder sine egne priser. Da treffer vannkraftproduksjonen
(135,9 mot 136,3 TWh) og nettoeksporten (17,2 mot 17,1 TWh) godt, og fyllingen i NO3 og NO4 treffer bedre enn med regelen.

Dette er et grep for å gjenskape et historisk år. I scenarioer over mange værår med et fast system er
syklisk (1,0) riktig.

### Hva vi lærte

1. **SDP-en tømmer magasinene for hardt mot våren.** Uten nedre grense går NO1 og NO5 ned i 0–4 %
   i april, mot 20–30 % i virkeligheten. Ett samlet, fullt fleksibelt magasin per område er mye mer
   fleksibelt enn hundrevis av enkeltmagasiner med reglement.
2. **Uavhengig tilsig fra uke til uke gir nesten ingen tørrårsrisiko.** Tørre og våte uker jevner seg ut
   over året. Tilsigsklassene var ment å rette på dette, men 4 ukers tilsig sier lite om framtida:
   kurvene for tørt og vått ble nesten like. Det som virkelig gir informasjon, snømagasinet før
   vårflommen, er ikke med.
3. **Iterasjon mellom priser og vannverdier flater ut alt.** Når vannverdiene regnes fra modellens egne
   priser, og prisene settes av vannverdiene, ender begge på en flat linje på 65–80 EUR/MWh hele året.
   Sesongmønsteret i 2023 kom utenfra: kontinentale priser og snøsmelting. Én runde fra regelens priser
   er bedre enn fire.
4. **Kontinentale priser direkte gir for høye priser i nord.** SDP på nabolandenes referansepris gir 66–71 EUR/MWh
   i alle områder, med fylling langt over NVE i NO3/NO4.
5. **Med nedre grense nærmer SDP-en seg, men regelen er fortsatt bedre for 2023**, særlig i NO1 og NO5.
   SDP-en ser høye vinterpriser og sparer vann gjennom høsten. Året ender for fullt (NO1 84 % mot 64 %),
   og sommerprisene blir for lave. Prisresponsen og prisnivået neste år retter en del av dette.
6. **Det som gjenstår:** vinterprisene blir for lave og flate (NO2 ca. 85 mot 100–118 EUR/MWh i jan–mars)
   fordi modellen jevner ut prisen over vinteren. NO1 blir fortsatt fullt om høsten (100 % i november mot 90 %).
   NO1 har et lite magasin i forhold til tilsiget, og 2023 hadde en svært våt høst. Handelen med Sverige
   er fortsatt for stor (import 16 mot 6 TWh), men det skyldes nabomodellen, ikke vannverdiene.

## Vurdering

Med prisrespons og prisnivå neste år treffer SDP-en **volumene** bedre enn regelen: vannkraft, nettoeksport,
og fylling i NO3 og NO4. Regelen treffer fortsatt **prisene** bedre, særlig i NO1 og NO5 (månedsavvik 11–12 mot
25 EUR/MWh), fordi den er forankret i nabolandenes faktiske prisforløp gjennom vinteren.

Regelen er fortsatt standard i `simuler_iterativt` og `valider_2023.py`. SDP er tilgjengelig som
`simuler_sdp` (prisrespons og nedre grense er på som standard) og `--sdp`.

For scenarioer er SDP det riktige prinsippet, fordi regelen bare kan gjenta historien. Neste forbedringer:

1. **Snø som tilstand:** FRAM har tilsig per dag. Akkumulert vintertilsig over normalen kan brukes som
   en grov snøindikator for klassen (i stedet for de siste 4 ukene). Det gir ekte tørrårsrisiko og bør
   holde mer vann igjen om vinteren, som i virkeligheten.
2. **Én SDP for hele Norge** (eller Nord/Sør), med områdene koblet via linjene, i stedet for fem uavhengige.
   Nå måles hvert områdes prisrespons mens de andre følger regelen. Når alle bruker SDP, kan de
   forsterke hverandre.
3. **Nedre grense** som en myk straff i stedet for en hard grense, og kalibrert, ikke bare valgt som 10 %-kvantil.
4. **Sverige som egne områder** (se sonemodell_2023.md), som trolig betyr mer for prisene i nord enn vannverdiene.

# Størrelser, flere valg og spillvarme

> 7. desember 2026. Vurderer størrelsene brukeren kan velge i simulatoren, om det bør være flere valg, og hva
> spillvarme fra datasentre og kjernekraft betyr for prisene. Modelltestene er ett år (2023-været, scenario normal,
> med fleksibelt forbruk); rutenettet er 29 værår.

## Hva valgene tilsvarer

| Kjent anlegg | Effekt | TWh/år | Kilde |
|---|---|---|---|
| Fosen Vind, største vindkraftverk på land | 1057 MW | ca. 3,4–3,6 (2,5 i 2022) | Statkraft, NIB, SNL |
| Sørlige Nordsjø II, første del | 1500 MW | ca. 7 | Regjeringen |
| Kjernekraftverk som utredes i Taftøy næringspark (Aure og Heim) | inntil 1500 MW (SMR på inntil 300 MW) | ca. 12,5 | Melding med forslag til utredningsprogram |
| Én SMR på 300 MW (90 % brukstid) | 300 MW | ca. 2,4 | egen utregning |
| Elektrifisering av Melkøya | ca. 410 MW i snitt | inntil 3,6 | Equinor (søknad) |
| Alle datasentre i Norge, 2025 | | 3,1–3,3 | NVE, Elhub |
| Datasenteret ved Narvik (Nscale/OpenAI), første trinn | 230 MW (mål 520 MW) | ca. 2 (egen utregning) | OpenAI |
| Hydro Sunndal, største aluminiumsverk i Europa | | ca. 6,5 (2008) | TU |
| Én husholdning (uten hytte) | | 14 700 kWh | SSB 2024 |
| All fjernvarme i Norge | | 7,6 (netto produksjon 2024) | SSB, regjeringen |

**10 TWh er altså stort**: 3 Fosen, 1,4 Sørlige Nordsjø II, 4 SMR, 3 Melkøya eller tre ganger alle datasentrene i dag.
For lokalpolitikere er de fleste konkrete prosjekter 0,5–4 TWh. Appen viser nå hva valget tilsvarer under hvert
valg av mengde (`storrelse_tekst` i `apper/simulator/app.py`).

## Mindre mengder kan regnes ut fra rutenettet

Utslaget er nesten proporsjonalt med mengden (Norge, EUR/MWh, endring fra 58,4 uten utbygging):

| TWh | Havvind i sør | Kjernekraft på Østlandet | Industri på Østlandet (NO1) |
|---|---|---|---|
| 2 | −1,8 | −1,8 | +1,7 |
| 5 | −4,4 | −4,4 | +4,3 |
| 10 | −8,7 | −8,8 | +8,8 |
| 20 | −17,2 | | +17,9 |

I hele rutenettet er 20 TWh ca. 2 × 10 TWh (median over områdene 1,8–2,4). Halvparten av 20 TWh avviker fra 10 TWh
med under 3 EUR/MWh, unntatt i krisen uten nytt nett i nord (opptil 18). **Mengder mellom 0 og 20 TWh kan derfor
interpoleres** fra 0, 10 og 20 TWh, med en liten feil, i stedet for å regnes ut. Det gjør det mulig å la brukeren
velge f.eks. 1, 2, 5, 10, 15 og 20 TWh uten nye kjøringer.

**Summen av to utbygginger er derimot ikke alltid summen av hver for seg.** Produksjon og industri på samme sted uten
nytt nett utligner hverandre lokalt: i krisen i nord avviker summen opptil 30 EUR/MWh. Kombinasjonene må fortsatt
regnes ut.

## Spillvarme

Et datasenter gjør nesten all strømmen om til varme (25–40 °C). Et kjernekraftverk slipper ut ca. 2 MWh varme per
MWh strøm. Varmen senker strømprisen **bare hvis den erstatter strøm**: i fjernvarme som ellers ville brukt elkjeler
eller varmepumper, eller i bygg som ellers ville hatt elektrisk oppvarming. Erstatter den avfallsforbrenning eller bio
i fjernvarmen, endrer den lite for strømmen. Varmen trengs mest om vinteren, når strømmen er dyrest.

Modellert som mindre strømforbruk som følger oppvarmingen (vinter), i NO1:

| Utbygging på Østlandet | Norge (EUR/MWh) | NO1 vinter (jan–mar, nov–des) |
|---|---|---|
| Ingen | 58,4 | 74,6 |
| Datasenter 5 TWh, uten spillvarme | 62,7 (+4,3) | 80,6 (+6,0) |
| … spillvarmen erstatter 1 TWh strøm | 61,7 (+3,3) | 78,9 (+4,3) |
| … spillvarmen erstatter 2 TWh strøm | 60,8 (+2,4) | 77,2 (+2,6) |
| Kjernekraft 10 TWh, uten fjernvarme | 49,6 (−8,8) | 62,0 (−12,6) |
| … fjernvarme som erstatter 2 TWh strøm (0,35 TWh mindre strøm fra verket) | 48,1 (−10,3) | 59,4 (−15,2) |
| … fjernvarme som erstatter 4 TWh strøm (0,7 TWh mindre strøm) | 46,6 (−11,8) | 56,8 (−17,8) |

- **Datasenter:** å bruke spillvarmen kan ta bort en fjerdedel til halvparten av prisøkningen, og mer om vinteren.
  Det krever et fjernvarmenett eller annet varmebehov i nærheten (Oslo-området, ikke Narvik). 1–2 TWh spart strøm fra
  ett datasenter er mye: det er 15–30 % av all fjernvarme i Norge. I dag utnytter få store datasentre varmen (Stack på
  Ulven i Oslo er et eksempel).
- **Kjernekraft:** varmen er mye større enn behovet. 1,3 GW strøm gir ca. 2,5 GW varme, ca. 20 TWh i året, mot
  7,6 TWh fjernvarme i hele Norge. Det som begrenser, er varmebehovet nær verket. Å tappe damp til fjernvarme koster
  litt strøm (antatt ca. 1 MWh strøm per 6 MWh varme). Fjernvarme som erstatter 2–4 TWh strøm, senker prisen ca. 15–35 %
  mer enn kjernekraften alene, og mest om vinteren der verket ligger. På Østlandet er det mulig; i Aure og Heim er det
  lite varmebehov, så der er det industri (f.eks. havbruk, hydrogen, tørking) som kan bruke varmen.
  Haldenreaktoren leverte damp til Saugbrugs i Halden.
- **Per TWh spart strøm er virkningen omtrent som 1 TWh mindre forbruk** (ca. 1 EUR/MWh i Norge per TWh), litt mer
  om vinteren i området. Spillvarme er derfor et tillegg i samme størrelsesorden som 10–40 % av anlegget selv.
- **Det modellen ikke får med:** at varmen kutter toppene i kalde timer (effekt), som betyr mer for nettet og
  forsyningssikkerheten enn for årsprisen, og kostnaden for fjernvarmenett og rør.

## Fjernvarme i Norge i dag, og potensialet

- **I dag:** 7,5–7,6 TWh netto produksjon (2024–2025), 6,6–6,8 TWh levert til forbrukere, ca. 2 % av all
  energibruk og ca. 15 % av energibruken i bygg. Til sammenligning dekker fjernvarme ca. 58 % av oppvarmingen i
  Sverige og ca. 66 % i Danmark. I Norge er det mest i byene: Oslo (Celsio, størst), Trondheim, Bergen, Stavanger,
  Drammen og flere. Fjernvarmen i Oslo dekker ca. 30 % av den lokale effekten om vinteren, og i Trondheim sparer
  den regionalnettet for ca. 2 milliarder kroner.
- **Hva den lages av:** ca. 38 % fra avfallsforbrenning (2,9 TWh i 2024), resten bio, varmepumper, elkjeler, spillvarme
  og litt fossilt (ca. 4 %). Elkjelene brukes mest når strømmen er billig.
- **Potensialet:** Energikommisjonen (NOU 2023: 3) anslår 2–4 TWh mer innen 2030 og det dobbelte innen 2040.
  Bransjen (Norsk Fjernvarme) mener en dobling til ca. 15 TWh innen 2035 er teknisk mulig. SINTEF (2023) anslår at
  utstrakt bruk av fjernvarme kan spare opptil 17 TWh strøm, men det er et teoretisk tak.
- **Hva det betyr for spillvarme:** det trengs nye kunder i byene for at spillvarmen skal erstatte strøm. Ellers
  fortrenger den bare avfall og bio. Grensen i appen (høyst 2 TWh spart strøm, 20 % av datasenterets forbruk) svarer
  omtrent til halvparten av veksten Energikommisjonen ser for seg innen 2030.

Kilder: SSB fjernvarme og fjernkjøling
(<https://www.ssb.no/energi-og-industri/energi/statistikk/fjernvarme-og-fjernkjoling>), regjeringens delrapport om
samfunnsøkonomisk verdi av fjernvarme
(<https://www.regjeringen.no/contentassets/6335929a35004eb38e53b57c97addfe3/delrapport-1-samfunnsokonomisk-verdi-av-fjernvarme_22.05.pdf>),
Stortinget Innst. 387 S (2024–2025) (<https://stortinget.no/no/Saker-og-publikasjoner/Publikasjoner/Innstillinger/Stortinget/2024-2025/inns-202425-387s/?all=true>),
TU om fjernvarme og strøm (<https://www.tu.no/artikler/rapport-fjernvarme-kan-frigjore-strom-for-milliarder-bransjen-kritiserer-regjeringen/572579>),
Forskningsrådet, Energi2050 om fjern- og nærvarme
(<https://www.forskningsradet.no/siteassets/energi2050_referat_fjern-narvarme_27.04.2026.pdf>).

## Forslag til valg

1. **Hva valget tilsvarer** (gjort): tekst under mengden med kjente anlegg og husholdninger.
2. **Flere mengder** (gjort 7. desember): 1, 2, 5, 10, 15 og 20 TWh, interpolert fra rutenettet, med en merknad i
   appen om at det er en tilnærming.
3. **Datasenter som egen type forbruk** (gjort 7. desember): samme som flat industri for prisen, med valget
   «spillvarmen brukes til fjernvarme». Spart strøm: 20 % av datasenterets forbruk, høyst 2 TWh. Spillvarme alene er
   regnet i et lite rutenett (2 og 4 TWh, i nord og sør, 24 kombinasjoner), og appen legger forskjellen til.
4. **Spillvarme for kjernekraft på Østlandet:** valget «leverer fjernvarme» (ja/nei).
5. **Spillvarme som eget lite rutenett:** bare spillvarmen (mindre forbruk om vinteren i NO1 og NO3, f.eks. 1, 2 og
   4 TWh) × scenario × nett, ca. 36 kjøringer (ca. 1 time). Appen legger forskjellen til valget. Spillvarmen er liten,
   så feilen ved å legge den til er liten. Alternativet er å kjøre alle kombinasjonene på nytt med spillvarme, som
   dobler rutenettet (ca. 15 timer).
6. **Senere:** ny kabel til utlandet som eget valg (skilt fra nett nord–sør), og hydrogen eller elkjeler som fleksibelt
   forbruk (bruker strøm når den er billig).

## Kilder

- Statkraft, Fosen Vind: <https://www.statkraft.com/Global-presence/norway/fosen-vind/>; SNL:
  <https://snl.no/Fosen_Vind>; NIB: <https://nib.int/loan/tronderenergi-as-22757>
- Regjeringen, Sørlige Nordsjø II:
  <https://www.regjeringen.no/en/topics/energy/landingssider/havvind/sorlige-nordsjo-ii/id2967231/>
- Melding med forslag til utredningsprogram, kjernekraftverk Taftøy:
  <https://cms12.regjeringen.no/contentassets/5ab0870c1b254b8b8b36326d1936d609/melding-med-forslag-til-utredningsprogram.-kjernekraftverk-taftoy.pdf>;
  World Nuclear News: <https://world-nuclear-news.org/articles/assessment-of-proposed-norwegian-smr-plant-to-begin>
- Melkøya (3,6 TWh): <https://www.tu.no/artikler/vi-raser-mot-melkoya-elektrifisering-mens-norgespris-gir-tilsvarende-okning-i-stromforbruk/568018>
- Datasentre: NVE <https://www.nve.no/media/19312/rapport2025_28.pdf>; NTB/Elhub
  <https://www.tu.no/nyhetsstudio/132452>; OpenAI <https://openai.com/index/introducing-stargate-norway>
- Hydro Sunndal (6,5 TWh, 2008): <https://www.tu.no/artikler/aluminium-pa-syv-fotballbaner/266332>
- SSB, strømforbruk i husholdningene:
  <https://www.ssb.no/energi-og-industri/energi/artikler/hva-er-gjennomsnittlig-stromforbruk-i-husholdningene>
- SSB, fjernvarme 2024: <https://www.ssb.no/energi-og-industri/energi/statistikk/fjernvarme-og-fjernkjoling>
- Spillvarme fra datasentre: TU <https://www.tu.no/artikler/overskuddsvarme-er-ikke-en-ressurs-for-noen-kan-bruke-den/576855>;
  NVE <https://nve.no/media/17339/202403770-2-nves-vurdering-av-utvidelse-av-regelverk-knyttet-til-utnyttelse-av-overskuddsvarme.pdf>
- Haldenreaktoren og Saugbrugs: <https://www.tu.no/artikler/halden-reaktoren-har-generert-data-i-50-ar/259086>
- Fjernvarme fra kjernekraft (Loviisa 3 og Helsingfors): <https://eprints.whiterose.ac.uk/id/eprint/115835/1/Leurent%20et%20al%202017%20full%20paper%20accepted.pdf>

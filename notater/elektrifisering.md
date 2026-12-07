# Elektrifisering og bedre bygg

> 7. desember 2026. Første versjon av elektrifisering i simulatoren: flere elbiler og bedre bygg. Kode:
> `utbygging.bygg(elbiler=..., byggsparing=...)`, `verktoy/forhandsberegn.py` (ELEKTRIFISERING) og valgene i
> `apper/simulator/app.py`.

## Hvor stort er det?

| | TWh/år | Kilde |
|---|---|---|
| Strøm til veitransport, 2025 | 3,3 (2,8 i 2024) | SSB, energibalansen |
| Elbiler, andel av personbilene, utgangen av 2025 | 32 % (945 000) | SSB, bilparken |
| Alle personbiler elektriske, i alt | ca. 7–10 (eldre anslag: 7) | egen utregning fra SSB; Nysgjerrigper 2019 |
| Resten av personbilene elektriske, i tillegg til i dag | ca. 5–7 | egen utregning |
| Stortingets mål for bygg: mindre strøm i 2030 enn i 2015 | 10 | handlingsplan for energieffektivisering, vedtatt juni 2024 |
| Strømforbruket i Norge i alt | ca. 135–140 | |

Komiteen på Stortinget mener Norge er langt unna å nå byggmålet. Tungtransport (lastebiler, busser) og ferger er ikke
regnet ut her; de kan legges til som mer veitransport.

## Når forbruket kommer, betyr lite for årsprisen, men mye for toppen

Test med ett år (2023-været, scenario normal, fleksibelt forbruk). Endringen er fordelt på områdene etter forbruket:

| Endring | Norge (EUR/MWh) | Vinter (des–feb) | Kveld 17–23 | Natt 0–6 | Høyeste forbruk i Norge (GW) |
|---|---|---|---|---|---|
| Ingen | 58,4 | 69,9 | 59,9 | 53,6 | 22,5 |
| +5 TWh flatt | 62,6 | 74,7 | 64,4 | 57,6 | 23,0 |
| +5 TWh elbiler, lading om kvelden (17–23) | 62,7 | 74,8 | 67,6 | 56,6 | 23,9 |
| +5 TWh elbiler, smart lading om natten (23–06) | 62,5 | 74,7 | 63,3 | 60,1 | 22,5 |
| +5 TWh oppvarming (følger temperaturen) | 62,8 | 76,0 | 64,7 | 57,7 | 23,8 |
| −5 TWh flatt | 54,1 | 65,1 | 55,6 | 49,7 | 21,9 |
| −5 TWh bedre bygg (oppvarming) | 53,8 | 63,7 | 55,2 | 49,5 | 21,2 |
| −10 TWh bedre bygg | 49,2 | 57,7 | 50,5 | 45,2 | 19,9 |

- **Årsprisen avhenger nesten bare av mengden**, ikke av når på døgnet eller året strømmen brukes (62,5–62,8 for
  +5 TWh). Vannkraften flytter produksjonen dit den trengs.
- **Når betyr mye for toppen:** lading om kvelden øker den høyeste timen med ca. 1,4 GW (0,28 GW per TWh), smart
  lading om natten nesten ikke. Bedre bygg senker toppen med ca. 0,26 GW per TWh. Toppen bestemmer hvor mye nett
  som trengs, særlig lokalt, og det får ikke modellen med.
- **Prisen flyttes til timene der forbruket kommer:** kveldslading gjør kvelden dyrere (+7,7 mot +3,4 for natt), smart
  lading natten.
- **Bedre bygg virker mest om vinteren** (−6,2 EUR/MWh i vinterprisen for −5 TWh, mot −4,8 for flatt).

## Slik er det lagt inn

- **Elbiler og annen veitransport:** nytt forbruk i hele Norge, fordelt etter forbruket i hvert område. Lades
  halvparten om kvelden og halvparten om natten i modellkjøringene; valget av lading i appen endrer bare teksten
  om toppen, siden årsprisen nesten er den samme.
- **Bedre bygg:** mindre forbruk i hele Norge som følger oppvarmingsbehovet i hvert område (se Temperatur).
- **Regnet alene** (5 og 10 TWh, med og uten nett nord–sør, alle scenarioer: 24 kombinasjoner), og appen legger
  forskjellen fra «ingen» til de andre valgene, som spillvarmen. Det er en tilnærming: summen av to endringer er
  omtrent summen av hver for seg når de ikke ligger på samme sted ([storrelser_og_spillvarme.md](storrelser_og_spillvarme.md)).
  Unntaket er mye industri i nord uten nett nord–sør: der er kombinasjonen regnet nøyaktig
  ([kontroll_tilnaerming.md](kontroll_tilnaerming.md)).
- **Valg i appen:** elbiler +2, +5 eller +10 TWh; bedre bygg −2, −5 eller −10 TWh. 2 TWh interpoleres. Toppen i
  teksten er fra tabellen under (Temperatur).

## Temperatur

Elbiler og bedre bygg følger temperaturen i hvert værår (`utbygging.temperaturtillegg`, regnet på nytt i
`inndata.vaeraar`). Oppvarmingsbehovet H(t) i hvert område er oppvarmingsdelen av forbruket (ukesnittet over
sommerbunnen), med snitt 1 i grunnlagsåret 2023, og større i kalde år og uker.

- **Elbiler** bruker mer når det er kaldt (batteri og kupé må varmes): forbruket er 0,8 × snittet om sommeren (H = 0)
  og øker lineært med H, til ca. 1,3 × på de kaldeste dagene. Antatt, i tråd med at rekkevidden faller 20–30 % om
  vinteren.
- **Bedre bygg** er halvt etterisolering (sparer i forhold til H) og halvt varmepumper, som sparer varmen × (1 − 1/COP).
  COP er 3,2 ved H = 1 og faller med 0,9 per enhet H over 1, til minst 1,3. Varmepumpene sparer derfor minst på de
  kaldeste dagene.
- Mengden er nøyaktig valget i 2023-været. Kalde år gir mer: 10 TWh elbiler blir 10,4 TWh i 2010 og 9,8 i 2014;
  10 TWh bedre bygg sparer 11,1 TWh i 2010 og 9,0 i 2014.

Virkningen på prisen (normal, +10 TWh): elbiler +9,0 EUR/MWh i det kalde 2010 og +8,3 i det milde 2014; bedre bygg
−9,7 og −8,0.

**Forbrukstoppen** i Norge (22,5 GW i 2023-været) endres ikke proporsjonalt med mengden, GW:

| | 2 TWh | 5 TWh | 10 TWh |
|---|---|---|---|
| Elbiler, all lading om kvelden (17–23) | +0,25 | +1,97 | +4,83 |
| Elbiler, all lading om natten (23–06) | 0 | +0,41 | +2,85 |
| Bedre bygg | −0,47 | −1,18 | −2,37 |

Kveldslading når morgentoppen først ved noen TWh. Mye nattlading lager en ny topp om natten (10 TWh på sju
nattetimer om vinteren er ca. 5 GW); det stemmer med at smart lading som følger prisen, synkroniseres. Med
temperaturen blir toppen større for elbiler og mindre for bygg enn uten (bygg: −2,56 GW uten).

## Ikke med ennå

- Tungtransport, ferger og hurtiglading langs veien (andre døgnprofiler).
- Smart lading som svarer på prisen time for time (som fleksibelt forbruk), ikke bare om natten.
- Lokale nettgrenser: om nettet i en kommune tåler mer forbruk.

## Kilder

- SSB, energibruk i transport 2025: <https://www.ssb.no/energi-og-industri/energi/statistikk/produksjon-og-forbruk-av-energi-energibalanse-og-energiregnskap/artikler/lavere-energibruk-i-transport-i-2025>
- SSB, elbiler i bilparken: <https://www.ssb.no/transport-og-reiseliv/landtransport/statistikk/bilparken/artikler/nysgjerrig-pa-elbiler-i-norge-se-siste-elbilstatistikk-her>
- Nysgjerrigper (2019), strøm til alle bilene: <https://www.nysgjerrigper.no/bladet/2019-3/nok-strom-til-bilene/Download>
- NVE, 10 TWh redusert strømbruk i bygningsmassen til 2030 (notat 2024):
  <https://www.nve.no/media/16914/endelig-versjon-10-twh-redusert-stroembruk-i-bygningsmassen-til-2030_notat-19feb24.pdf>
- Regjeringen, energieffektivisering: <https://www.regjeringen.no/no/aktuelt/regjeringen-styrker-arbeidet-med-energieffektivisering2/id2998063/>
- Stortinget, Innst. 160 S (2024–2025): <https://www.stortinget.no/globalassets/pdf/innstillinger/stortinget/2024-2025/inns-202425-160s.pdf>
- NVE, elbil og strømnett: <https://www.nve.no/Media/4720/elbil_strømnett_rapport.pdf>
- Statnett, fleksibilitet fra elbiler og panelovner:
  <https://www.statnett.no/en/about-statnett/news-and-press-releases/news-archive-2021/safeguarding-the-power-supply-with-help-from-electric-cars-panel-heaters-and-ventilation-systems/>

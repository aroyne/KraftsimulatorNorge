# Sol, mer vannkraft og lagring

> 7. desember 2026. Nye valg: solceller på tak (som ny produksjon), opprusting av vannkraften, større turbiner,
> pumpekraft og batterier (regnet alene og lagt til, som elektrifiseringen). Kode: `utbygging.bygg(sol=...,
> opprusting=..., effekt=..., pumpe=..., batteri=...)`, lagringen i `sonemodell.simuler`, kjøringene i
> `verktoy/forhandsberegn.py` (PRODUKSJON, MER, kombinasjoner_sol, kombinasjoner_mer) og `verktoy/regn_liste.py`.

## Hvor stort er det?

| | | Kilde |
|---|---|---|
| Sol i Norge ved utgangen av 2025 | 0,88 GW (0,90 GW i mai 2026); 0,35 TWh produsert i 2025 (0,2 % av produksjonen) | NVE (via pv magazine), SSB |
| Regjeringens mål for sol | 8 TWh i 2030 (ca. 10 GW) | NVE 2024 |
| NVEs anslag (langsiktig kraftmarkedsanalyse 2023, dagens virkemidler) | 4 TWh i 2030, 9 TWh i 2040 | NVE 2024 |
| Teknisk potensial på tak | 30 TWh/år (IFE 2023: bolig 18, yrkesbygg 12) til 58 TWh/år (Multiconsult 2022: bolig 36, yrkesbygg 22); med vegger 65 TWh | NVE 2024, IFE, Multiconsult |
| Andre nedbygde arealer | parkering 4,5 TWh, deponier 2,1 TWh | Multiconsult 2022 (via NVE 2024) |
| Lønnsomt potensial på bygg | 0,4–6 TWh/år, opp til 15–32 med høye priser og eget forbruk | Multiconsult for Solenergiklyngen |
| Opprusting og utvidelse | nye løpehjul ca. 1,5 TWh (NVE); 10–20 TWh teknisk (NTNU); 20 prosjekter siden 2000 ga ca. 4 TWh | NVE faktaark 3/2025, Stortinget |
| Vannkraft, installert | ca. 34 GW | |
| Pumpekraft i dag | ca. 1,4 GW i ti anlegg; Saurdal 640 MW (2 × 160 MW pumper); Tonstad: søknad om 960 MW (2008) | NTNU, Statkraft |

1 TWh sol ≈ 1,2 GW paneler i Norge (ca. 850 kWh per kW; NVE regner 8 TWh ≈ 10 GW, altså det samme). 20 TWh på
tak er ca. 24 GW, eller ca. 1/3–2/3 av det tekniske takpotensialet (30–58 TWh), og mer enn dobbelt så mye som NVE
venter i 2040. NVE skriver at potensialet på tak er mye høyere enn det som teknisk og økonomisk kan bygges ut (bæreevne,
retning, skygge), og NVE har ikke kvalitetssikret potensialtallene. 20 TWh er derfor en øvre ytterkant: «storstilt»
solkraft på tak, ca. 25 ganger dagens. 10 TWh er omtrent regjeringens mål for 2030 eller NVEs anslag for 2040.

**Forbehold om prisvirkningen:** NVE fant med Samnett (2030-systemet, 30 værår) at 8 mot 4 TWh sol gir «lite utslag»
på årsprisen, mest lavere priser vår og sommer og i ukene før snøsmeltingen i tørre år. Solkraft får lavest oppnådd
pris av alle teknologiene, fordi sola skinner samtidig i hele Europa. Vår modell gir sol omtrent samme prisvirkning
per TWh som annen produksjon (ca. −0,8 EUR/MWh per TWh), med Europa som i dag. Med «mye mer sol og vind» i Europa
blir prisene lave når sola skinner også der, og virkningen av norsk sol burde bli mindre.

Sjekket med de ferdige Europa-kjøringene (normal, median over værårene, Norge snitt, EUR/MWh):

| 20 TWh sol på tak | Europa som i dag | Mye mer sol og vind | Mer jevn produksjon |
|---|---|---|---|
| Uten nytt nett | 60,0 → 44,4 (−15,6) | 51,8 → 35,5 (−16,3) | 64,9 → 49,7 (−15,2) |
| Med nytt nett | 59,1 → 51,8 (−7,3) | 50,6 → 44,6 (−6,0) | 64,4 → 55,9 (−8,5) |

- **Mer sol i Europa gjør nesten ikke norsk sol mindre verdt i modellen.** Vannkraften flytter vannet fra sommer til
  vinter uansett, så prisvirkningen er omtrent den samme.
- **Nettet betyr mer:** med nytt nett (mer kabelkapasitet) eksporteres mye av sommersola, og virkningen halveres. Det
  ligger nærmere NVEs resultat, som bygger på nettet i 2030.
- Tallene for sol uten nytt nett er derfor trolig i overkant; tallene med nytt nett er mer på linje med NVE.

## Slik er det lagt inn

- **Solceller på tak:** ny produksjon i «annet», fordelt omtrent etter hvor folk bor (NO1 40 %, NO2 25 %, NO3 og NO5
  13 %, NO4 9 %), med FRAMs solprofil for hvert område. Profilen er snittet av værårene 1991–2019 i grunnlaget og
  værårets profil i hver værårskjøring (solrike år gir mer). Kan kuttes (avkortes) når det er for mye kraft. Med i
  rutenettet som de andre produksjonsvalgene (10 og 20 TWh, med industri, nett, kabel og Europa).
- **Opprusting og utvidelse:** mer regulert tilsig i hvert område (fordelt etter tilsiget), også i vannverdiene
  (systemsdp). 5 og 10 TWh.
- **Større turbiner:** mer turbinkapasitet, samme vann (fordelt etter dagens kapasitet). 2 og 5 GW.
- **Pumpekraft på Sørlandet (NO2):** pumper vann opp i magasinet (75 % virkningsgrad for en runde) og like mye ny
  turbinkapasitet. Det pumpes bare når prisen er under 75 % av det laveste budet fra vannkraften i området, altså
  ved overskudd. (Med snittet av budene i stedet pumpet 1 GW 5,5 TWh i året, også mens billig vannkraft i samme
  område produserte; det er ikke lønnsomt i virkeligheten.) 1 og 2 GW.
- **Batterier:** 2 timer ved full effekt, 85 % virkningsgrad, fordelt etter forbruket. Lader når prisen er under
  snittet i området det siste døgnet og leverer over (justert for hvor fullt batteriet er). 1 og 2 GW.
- Pumpekraft og batterier er ikke med i vannverdiene (systemsdp), og hvordan de kjøres, er forenklet.

## Første test (scenario normal, værår 2010, ett valg om gangen)

| | Ingen | Sol 5 TWh | Sol 20 TWh | Opprusting 5 TWh | Turbiner +2 GW | Pumpekraft 1 GW | Batterier 1 GW |
|---|---|---|---|---|---|---|---|
| Norge (EUR/MWh) | 75,2 | 71,4 | 60,1 | 72,6 | 74,6 | 75,2 | 75,3 |
| Vinter | 90,3 | 86,6 | 75,6 | 87,0 | 89,1 | 89,7 | 90,4 |
| Sommer | 63,2 | 58,8 | 46,1 | 61,0 | 62,9 | 63,6 | 63,2 |
| Nettoeksport (TWh) | 12,9 | 15,8 | 23,4 | 14,9 | 13,3 | 13,0 | 12,9 |
| Svingning time for time NO2 (std) | 24,9 | 25,2 | 26,6 | 24,4 | 24,8 | 23,7 | 24,8 |
| Timer med knapphetspris i sør | 275 | 255 | 149 | 253 | 250 | 288 | 272 |

Pumpekraften pumpet 0,74 TWh (med den endelige regelen); batteriene tok inn 0,62 og leverte 0,52 TWh (ca. 300
fulle runder).

- **Sol om sommeren senker også vinterprisen:** vannkraften sparer vann når sola skinner og bruker det om vinteren.
  20 TWh sol gir ca. −15 EUR/MWh i Norge, omtrent som 10 TWh havvind. Det meste går til eksport (+10 TWh).
- **Opprusting virker som ny, regulerbar produksjon:** −2,6 EUR/MWh for 5 TWh.
- **Lagring endrer årsprisen lite i Norge:** vannkraften kan allerede flytte strøm fra time til time. Pumpekraft og
  batterier jevner ut timeprisene litt. Virkningen blir større med mer sol og vind i Europa (prisene svinger mer).
- **Større turbiner** gir litt lavere pris og færre timer med knapphet.

## Lagring med mer sol og vind i Europa

Samme test (normal, 2010), men Europa bygger mye mer sol og vind (prisene der svinger dobbelt så mye innenfor uka):

| | Ingen | Turbiner +2 GW | Pumpekraft 1 GW | Pumpekraft 2 GW | Batterier 1 GW | Batterier 2 GW |
|---|---|---|---|---|---|---|
| Norge (EUR/MWh) | 68,4 | 67,8 | 68,4 | 68,4 | 68,4 | 68,4 |
| Vinter | 82,0 | 80,9 | 81,2 | 80,5 | 82,0 | 82,1 |
| Sommer | 58,1 | 57,9 | 58,8 | 59,5 | 58,1 | 58,1 |
| Svingning time for time NO2 (std) | 30,3 | 29,9 | 27,7 | 25,7 | 30,1 | 29,9 |
| De 100 dyreste timene NO2 | 175 | 167 | 163 | 162 | 175 | 174 |
| Timer med knapphetspris i sør | 290 | 262 | 262 | 242 | 284 | 278 |
| Pumpet / ladet inn (TWh) | | | 1,04 | 1,80 | 0,68 | 1,26 |

Til sammenligning med Europa som i dag: pumpekraft 1 GW pumpet 0,74 TWh og senket svingningen i NO2 fra 24,9 til 23,7.

- **Årsprisen endres fortsatt nesten ikke** av lagring, heller ikke med mer sol og vind i Europa.
- **Pumpekraft blir mer nyttig:** den pumper 40 % mer, jevner ut timeprisene i NO2 med 9 % (1 GW) og 15 % (2 GW),
  senker de dyreste timene med ca. 7 % og gir 10–17 % færre timer med knapphetspris. Den flytter også verdi fra
  sommer til vinter: sommerprisen stiger (pumpingen bruker billig strøm) og vinterprisen faller.
- **Batterier betyr lite** for prisene i Norge: 1–2 GW er lite mot vannkraften (ca. 34 GW som kan skrus opp og ned),
  og 2 timer er kort når prisene svinger over flere dager med været. De kan likevel være lønnsomme for eieren og
  nyttige lokalt (nett og reserver), noe modellen ikke får med.
- **Større turbiner** gjør omtrent det samme som pumpekraft for de dyreste timene, og senker årsprisen litt.

Ett værår og ett scenario. Rutenettet (kombinasjoner_mer) har alle tre Europa-valgene (144 kjøringer), og appen bruker virkningen av lagringen med det Europa-valget som er valgt.

## Kilder

- SSB, solkraft: <https://www.ssb.no/energi-og-industri/faktaside/solkraft>
- pv magazine, Norge 2025: <https://www.pv-magazine.com/2026/01/13/norway-adds-117-mw-of-solar-in-2025/>
- Forskningsrådet, Energi2050 om solenergi (2026): <https://www.forskningsradet.no/siteassets/energi2050_referat_solenergi_24032026.pdf>
- NVE (5.2.2024), svar på oppdrag om solkraft: <https://www.nve.no/media/16752/notatet-nves-svar-paa-oppdrag-om-solkraft-og-annen-lokal-energiproduksjon.pdf>
- IFE (2023), solkraft på eksisterende norske tak (SunPoint), omtalt i pv magazine 3.10.2025: <https://www.pv-magazine.com/2025/10/03/rooftop-solar-could-generate-30-twh-of-electricity-in-norway/>
- Multiconsult for Solenergiklyngen m.fl., solkraft i bygningsmassen (2023): <https://www.nhoelektro.no/contentassets/f6d806685ea14792a651440c146005ca/230926-rapport-solkraft-i-bygningsmassen-og-samfunnet-rapport-utarbeidet-for-solenergiklyngen-nbbl-og-nelfo-av-multiconsult.pdf>
- Multiconsult, teknoøkonomisk potensial på bygg: <https://www.nhoelektro.no/contentassets/f6d806685ea14792a651440c146005ca/230926-vedlegg-3-tekno-okonomisk-potensial-for-solkraft-pa-bygg.pdf>
- NVE faktaark 3/2025, opprusting og utvidelse: <https://publikasjoner.nve.no/fakta/2025/fakta2025_03.pdf>
- SINTEF, O/U: <https://www.sintef.no/en/sintef-research-areas/hydropower/ou-upgrading-and-expanding-hydropower>
- NTNU HydroCen, pumpeturbiner: <https://ntnu.edu/hydrocen/2.3-pump-turbines-in-existing-power-plants>
- Statkraft, Saurdal: <https://www.statkraft.com/Global-presence/norway/saurdal-hydropower-plant/>
- Tonstad: <https://en.wikipedia.com/wiki/Tonstad_Hydroelectric_Power_Station>

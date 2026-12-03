# Sverige (SE1–SE4) som egne områder

> Desember 2026. Kode: `verktoy/samle_vannkraft_sverige.py`, `inndata.lag(med_sverige=True)`.
> Kontroll: `python verktoy/valider_2023.py --sverige` (resultater i `data/privat/validering_2023_sverige/`).

## Hvorfor

I den første sonemodellen var Sverige et naboland med fast pris (den faktiske prisen i SE1–SE3) og
en prisfunksjon rundt den faktiske flyten. To problemer:

- Norge importerte altfor mye fra Sverige (15 mot 6 TWh i 2023).
- I scenarioer kan ikke Sveriges pris være fast. Mer norsk forbruk eller ny industri i nord endrer
  også prisene i Sverige, og svensk vannkraft, vind og kjernekraft påvirker Norge.

## Hva som er gjort

**Svensk vannkraft fra FRAM** (`samle_vannkraft_sverige.py`, samme metode som for Norge):

| | SE1 | SE2 | SE3 | SE4 | Sverige | Referanse (Sverige) |
|---|---|---|---|---|---|---|
| Effekt (MW) | 5 238 | 8 609 | 2 173 | 559 | 16 579 | ca. 16 400 |
| Magasin (TWh) | 14,9 | 15,9 | 2,5 | 0,2 | 33,5 | ca. 33,7 |
| Tilsig FRAM (TWh/år) | 19,9 | 38,2 | 11,3 | 1,5 | 71,0 | normalår ca. 65 |
| Kraftverk | 32 | 133 | 53 | 13 | 231 | |

Referansetallene er omtrentlige (Energiföretagen, Svenska kraftnät) og bør sjekkes mot ENTSO-E.
Tilsiget er skalert ned til 65 TWh/år (faktor 0,92). Terskelen for regulerende magasin er 5 %, som i
Norge; den er ikke kalibrert for Sverige.

**Inndata for 2023** (`inndata.sverige`):

- **Forbruk:** FRAMs profil per område, skalert til faktisk svensk forbruk (130,6 TWh, Energy-Charts).
- **Vind:** faktisk svensk vindproduksjon (34,2 TWh), fordelt etter FRAMs kapasitet per område.
- **Kjernekraft:** faktisk produksjon (46,6 TWh), i SE3. Sol og annet (mest kraftvarme) etter forbruk.
- **Tilsig:** normalt forløp gjennom året (snitt 1991–2020), skalert til årets svenske vannkraft
  (65,9 TWh). Ikke det faktiske tilsiget i 2023: det trengs svensk magasinstatistikk for å regne det ut.
- **Fylling:** først normalkurven i et norsk område med lignende magasin (SE1/SE2 som NO4, SE3/SE4 som NO1).
  Nå ENTSO-Es magasinstatistikk per område (se under).
- **Linjer:** alle FRAM-forbindelser mellom og ut fra NO1–NO5 og SE1–SE4. Nye naboland med pris:
  DK2, PL og LT. Finland, Danmark og Tyskland får nå flyt både fra Norge og Sverige.

Modellen er gjort generell: områdene kommer fra inndataene (`d.omraader`), ikke fra en fast liste.
Uten Sverige gir den nøyaktig de samme resultatene som før.

## Resultat mot 2023

| | NO1 | NO2 | NO3 | NO4 | NO5 | SE1 | SE2 | SE3 | SE4 |
|---|---|---|---|---|---|---|---|---|---|
| Faktisk pris (EUR/MWh) | 67 | 79 | 39 | 30 | 67 | 40 | 40 | 52 | 65 |
| Modell uten Sverige | 63 | 65 | 51 | 42 | 63 | | | | |
| Modell med Sverige | 69 | 71 | 68 | 66 | 69 | 65 | 65 | 68 | 68 |
| Avvik i månedspris, uten Sverige | 11 | 17 | 17 | 20 | 12 | | | | |
| Avvik i månedspris, med Sverige | 16 | 15 | 35 | 43 | 16 | 33 | 33 | 22 | 21 |

| TWh | Modell uten Sverige | Modell med Sverige | Faktisk |
|---|---|---|---|
| Norsk vannkraft | 133,4 | 133,4 | 136,3 |
| Svensk vannkraft | | 66,3 | 65,9 |
| Norges nettoeksport | 14,8 | 15,0 | 17,1 |
| Sveriges nettoeksport | | 24,9 | 28,6 |
| Norge → Sverige, eksport / import | 6,1 / 15,4 | 7,1 / 14,6 | 4,4 / 5,9 |
| Sverige → Finland, eksport / import | | 7,6 / 5,9 | 9,1 / 0,8 |

### Det som fungerer

- **Volumene:** svensk vannkraft, nettoeksport fra begge land og flaskehalsen mellom SE2 og SE3
  (prisforskjell 22 % av timene i modellen, 23 % i virkeligheten) treffer godt.
- **Sør-Norge:** NO2 blir litt bedre (avvik i månedspris 15 mot 17), NO1 og NO5 litt dårligere.

### Det som ikke fungerer

1. **Prisnivået i nord er altfor høyt.** Med Sverige i modellen ender alle områdene på 65–70 EUR/MWh, mot
   30–40 i NO4, SE1 og SE2. Vinteren er verst: SE2 får omtrent 100 EUR/MWh i januar–mars mot 46–63.
   Før var NO3 og NO4 bundet til de faktiske svenske prisene. Nå finnes det ikke noe anker igjen i nord.
2. **For mye handel i begge retninger,** fortsatt også med Sverige (import 14,6 mot 5,9 TWh) og nå også med
   Finland. Modellen flytter kraft perfekt fram og tilbake hver time, uten tap, rampebegrensninger eller
   usikkerhet.

### Hvorfor prisnivået flyter

Regelen for vannverdi er «forventet pris × en faktor for fylling», og den forventede prisen hentes fra
modellen selv. Regelen bestemmer bare *når* vannet brukes (slik at magasinet følger normalen), ikke
*prisnivået*. Når hele den nordiske vannkraften er i modellen, er det ikke noe annet som binder nivået
enn startgjettet (nabolandenes pris, ca. 95 EUR/MWh mot kontinentet). Iterasjonene trekker det bare litt ned.

SDP-vannverdiene hjelper ikke: de arver prisnivået fra regelkjøringen. Jeg prøvde også å måle
prisresponsen med de andre områdenes vannkraft låst (`prisrespons(..., andre_laast=True)`). Da faller
prisen mer når et område produserer mer (13–28 EUR/MWh per GW), men nivået ble det samme (ca. 70 EUR/MWh).

I virkeligheten bestemmes nivået av at nordisk vannkraft må bruke opp tilsiget: holder produsentene vannet
tilbake til kontinentale priser, renner magasinene over om sommeren og høsten. Prisen faller da til nesten
null i nord, som i september–oktober 2023 (SE2 9–15 EUR/MWh). Den forventningen er det som holder
vannverdiene nede gjennom vinteren. Det er dette EMPS fanger opp ved å regne vannverdiene med en egen
prisdannelse (forbruk, eksportkapasitet og kontinentale priser) for hver uke og hvert værår.

## Neste steg (forslag)

1. **Prisdannelse inne i SDP-en** (det EMPS gjør): for hver uke og hvert tilsigsscenario regnes prisen ut fra
   tilbud og etterspørsel i Norden, ikke fra en fast prisserie. Én samlet SDP for Norden (eller nord og sør)
   med ukentlig kraftbalanse og eksportlinjer. Det er den viktigste og største jobben, og den som gir modellen
   et eget prisnivå i scenarioer.
2. **ENTSO-E-data:** ~~svensk magasinfylling~~ (gjort, se under) og produksjon per område erstatter det
   klimatologiske tilsiget, og gir faktisk svensk tilsig for 2023.
3. **Mindre «perfekt» handel:** overføringstap og en liten kostnad per MWh på linjene (som i FRAM) demper
   handel fram og tilbake som ikke gir noe.
4. **Finland som område** (FRAM har det) hvis handelen med Finland fortsatt er feil når 1–3 er på plass.

## Svensk magasinstatistikk fra ENTSO-E

> Desember 2026. Hentet med `python verktoy/hent_entsoe.py 2015 … 2022 --land sverige --bare magasin`.
> Kode: `vannkraft.entsoe_fylling_sverige`, `vannkraft.fylling_alle`.

Ukentlig fylling per område, 2015–2022 (430 uker, ingen hull). Høyeste målte fylling er 13,8 / 15,0 / 2,5 / 0,2 TWh
i SE1–SE4, mot FRAM-magasinene 14,9 / 15,9 / 2,5 / 0,2 TWh. Fyllingsgraden regnes mot FRAM-magasinene, som i modellen.

Median fylling (%) mot de norske kurvene som ble brukt før:

| Uke | 1 | 9 | 14 | 18 | 22 | 26 | 30 | 35 | 40 | 44 | 48 | 52 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SE1 | 57 | 41 | 28 | 22 | 37 | 55 | 73 | 78 | 80 | 78 | 71 | 60 |
| SE2 | 63 | 33 | 21 | 22 | 61 | 81 | 84 | 80 | 80 | 81 | 74 | 63 |
| NO4 (brukt for SE1, SE2) | 67 | 50 | 41 | 37 | 48 | 64 | 77 | 83 | 87 | 83 | 78 | 70 |
| SE3 | 78 | 49 | 45 | 63 | 84 | 81 | 77 | 78 | 74 | 83 | 80 | 80 |
| SE4 | 65 | 74 | 69 | 64 | 57 | 53 | 48 | 42 | 33 | 31 | 40 | 61 |
| NO1 (brukt for SE3, SE4) | 62 | 29 | 15 | 21 | 57 | 78 | 84 | 87 | 88 | 87 | 80 | 66 |

- **SE4 går motsatt vei:** fullest om vinteren og våren, lavest om høsten (regnstyrt, ingen snøsmelting). Med NO1s
  kurve ble SE4 tom i april og ventet på en vårflom som aldri kom. Det ga vannverdier på over 1000 EUR/MWh.
- **SE3** tappes til ca. 45 %, ikke 15 % som NO1. **SE1 og SE2** tappes dypere enn NO4 om våren.

Normalkurve, startfylling (målt ved årsskiftet: 60 / 56 / 64 / 32 %) og nedre grense i SDP-en bygger nå på disse dataene.
Den norske kurven brukes bare som reserve hvis dataene mangler.

**Virkning for 2023** (med Sverige):

- SE3 og SE4 følger nå sin egen normalkurve. SE4-vannverdiene i systemSDP ligger på 56–149 EUR/MWh (før opptil 1273, med
  tak 205).
- Prisene endres lite (1–3 EUR/MWh), fordi magasinene i SE3 og SE4 er små. Svensk vannkraft blir 67,9 TWh med
  systemSDP (faktisk 65,9).
- Regelen med normalfylling (`simuler_iterativt`) ga SE4 vannverdier på opptil ca. 3000 EUR/MWh i enkelttimer.
  Nå har også regelen tak på justeringen (1/3–3 × forventet pris, `sonemodell.MAKS_JUSTERING`): høyst 369 EUR/MWh.
  Uten Sverige slår taket aldri inn (resultatene er de samme som i sonemodell_2023.md), og med Sverige er prisene
  uendret.

Fortsatt mangler faktisk svensk tilsig for 2023 (krever svensk produksjon per område og fylling for 2023, som hentes nå).


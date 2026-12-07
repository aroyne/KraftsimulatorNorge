# Vannverdier: hva vi har lært

> Desember 2026. Oppsummerer arbeidet i [vannverdier.md](vannverdier.md), [systemsdp.md](systemsdp.md),
> [kapasitet_ntc.md](kapasitet_ntc.md) og [scenarioer.md](scenarioer.md). Tallene er fra de notatene.

Vannverdien er det produsentene mener vannet i magasinet er verdt, og det de byr inn til i markedet. Den setter
prisen i Norge det meste av tiden. Den er i bunn og grunn en **forventet framtidig pris, justert for risiko**, og den
bestemmes av tre ting:

- **Hva vannet kan selges for senere:** prisnivået på kontinentet, forventningen om framtidige priser og hvor mye
  prisene svinger.
- **Hvor knapt vannet er:** fyllingen i forhold til normalen, og hvor lett magasinene går tomme eller renner over.
- **Hvor godt Norge er koblet til omverdenen:** kapasiteten på kablene til utlandet og i nettet.

## Hvordan vannverdiene regnes ut: SDP

SDP (stokastisk dynamisk programmering) er standardmetoden for vannverdier, og den som bransjemodellen EMPS bygger
på. Hver uke må produsenten velge mellom å produsere nå eller spare vannet, uten å vite hvor mye tilsig som kommer.

- **Stokastisk:** framtiden er usikker. Her er usikkerheten tilsiget, med værårene 1991–2020 som like sannsynlige utfall.
- **Dynamisk:** vann som brukes nå, kan ikke brukes senere, så hver ukes valg påvirker de neste.
- **Programmering:** optimering (planlegging), ikke dataprogrammering.

SDP-en regner baklengs fra siste uke. For hver uke og hver fylling prøver den alle mulige produksjoner og velger den
som gir mest: inntekt nå pluss forventet verdi av vannet som blir igjen (snittet over værårene). Året gjentas til
starten og slutten henger sammen. Resultatet er hvor mye magasinet er verdt for hver uke og fylling; **vannverdien**
er hvor mye mer det er verdt med én MWh mer vann.

I modellen er tilstanden uke, fylling og tilsigsklasse (tørt, normalt eller vått de siste 4 ukene). Standardvarianten
er **systemSDP** (`kraftnorge/systemsdp.py`): alle magasinene er slått sammen til ett, og prisen regnes ut i SDP-en
selv for hver uke og hvert værår fra tilbud, etterspørsel og eksport til nabolandene. Systemets vannverdi fordeles så
på områdene etter om de er fullere eller tommere enn systemet.

## 1. Prisnivået må forankres utenfra

- **Uten anker flyter nivået fritt.** Regnes vannverdiene fra modellens egne priser, og settes prisene av
  vannverdiene, ender begge på en flat linje (65–80 EUR/MWh hele året i 2023). Sesongmønsteret i virkeligheten
  kommer utenfra: kontinentpriser og snøsmelting ([vannverdier.md](vannverdier.md)).
- **SystemSDP-ens anker er at tilsiget må brukes.** Holder produsentene igjen for mye vann, renner magasinene over,
  og når eksportkablene er fulle, er ekstra vann verdt nesten null. Det holder vannverdiene nede i våte år, også før
  flommen kommer.
- **Prisnivået på kontinentet er det klart viktigste:** krise / normal / lav (200 / 80 / 40 EUR/MWh på kontinentet)
  gir 168 / 58 / 24 i Norge (ett år).

## 2. Forventninger flytter prisen like mye som været

- **Forventet pris neste år:** venter produsentene høyere priser, sparer de vann, og prisen stiger allerede nå. Alene
  flytter forventningen prisen i Norge ca. ±20–25 %, omtrent like mye som forskjellen mellom vanlige våte og tørre år.
  Den forklarer mye av 2022: modellen traff mengdene, men ikke prisen, før forventningen kom med
  ([systemsdp.md](systemsdp.md)).
- **Forventningen gjelder året den kommer.** Når værårene kjøres etter hverandre og prisene ikke stiger slik
  produsentene ventet, forsvinner virkningen året etter. Gjentas den hvert år, fyller krisen magasinene og lav tømmer
  dem, år for år.
- **Ventet utbygging virker på samme måte:** 20 TWh ventet vind gir 24 % lavere pris før noe er bygget, fordi vann
  som spares, møter mer vind senere. Ventet industri virker motsatt (+21 %).
- **Ventet nett mellom områdene ser ikke vannverdiene**, fordi de regnes med ett samlet magasin.

## 3. Fylling og risiko: vannet er mest verdt når det er lite av det

- **Vannverdien stiger når fyllingen er under normalen**, og risikoen for å gå tom er en del av verdien.
- **Ett samlet magasin er for fleksibelt.** Virkeligheten er hundrevis av enkeltmagasiner med reglement og
  sikkerhetsmarginer. Uten grense tømmer SDP-en magasinene ned mot 0–4 % om våren, mot 20–30 % i virkeligheten.
- **En hard nedre grense** (laveste historiske fylling per uke) retter tappingen, men løfter prisen 10–14 EUR/MWh for
  mye: grensen er 57–64 % om høsten og binder i vanlige år. **En myk grense** (straff for vann under halvparten av
  laveste historiske fylling) gir en liten nettogevinst i valideringen: 2022 litt bedre, 2023 litt verre i pris. Hvor
  høyt grensen ligger, betyr mer enn hvor stor straffen er. I scenarioene demper den de tørre årene: i lav går 1996 og
  2010 fra 86–89 til 59–62 EUR/MWh, mens medianen øker med 2–4 fordi produsentene sparer litt mer vann i vanlige år
  ([systemsdp.md](systemsdp.md)).
- **Tomme magasiner er dyre når importen er begrenset.** Uten nedre grense og med NTC 2023 gikk fyllingen ned mot
  10 % i de tørreste værårene (1996, 2010), og prisen ble 2–3 ganger kontinentprisen; tørre år på rad ga 121–143
  EUR/MWh i normal. Med den myke grensen (standard) er de tørreste årene 85–94 og tørre år på rad høyst 92, mot
  medianen 59 ([scenarioer.md](scenarioer.md)). Hvor dyre de tørre årene blir, er det mest usikre resultatet.
- **Ventet vind gjør systemet mer sårbart:** produsentene bruker vannet tidligere, og det tørre 1996 blir dyrere med
  20 TWh ventet vind enn uten (102 mot 94 EUR/MWh; uten nedre grense 123 mot 100), selv om medianen faller.

## 4. Informasjonen om framtidig tilsig er svak

- **4 ukers tilsig sier lite om resten av året.** Vannverdiene for tørre, normale og våte klasser blir nesten like.
  Det som virkelig gir informasjon, snømagasinet før vårflommen, er ikke med i tilstanden.
- **Tørre år er også dyre på kontinentet** (korrelasjon −0,74 mellom tilsig i Norge og prisnivå på kontinentet), men
  vannverdiene får bare litt med av det, også med kontinentpris per værår i SDP-en.
- **Kontinentpriser som følger været endrer eksporten, ikke prisen i Norge.** Prisen settes av vannverdiene, og de
  avhenger av fyllingen, ikke av hvor dyrt kontinentet er det året.

## 5. Svingninger på kontinentet senker vannverdien

- **Fleksibel vannkraft tjener på å flytte produksjonen** til de dyre timene og døgnene. Svinger prisene mye, er
  vannet mindre verdt på et bestemt tidspunkt. Vannverdien i krisen ved halv fylling: 211 EUR/MWh uten svingning fra
  døgn til døgn, 197 med 2023-prisene, 183–194 med værårspriser ([scenarioer.md](scenarioer.md)).
- Mer vind og sol på kontinentet gir derfor lavere vannverdier i Norge. Formen innenfor døgnet betyr mindre:
  prisprofil per scenario flytter snittprisen 1–3 %.
- **Sol og vind eller jevn produksjon i Europa** (test 7. desember 2026, 2023-været, normal, fleksibelt forbruk): med
  samme snittpris på kontinentet (80 EUR/MWh) og svingningene innenfor uka ganget med en faktor ble prisen i Norge:

  | Svingning i Europa | Norge (EUR/MWh) | Nettoeksport (TWh) |
  |---|---|---|
  | × 0,5 (mer jevn produksjon: kjernekraft, gass) | 63,4 | 20,1 |
  | × 1 (som i dag) | 58,4 | 17,3 |
  | × 1,5 | 54,6 | 14,7 |
  | × 2 (mye mer sol og vind) | 51,0 | 12,8 |
  | × 0,5 bare ventet (i år som i dag) | 60,8 | 16,5 |
  | × 2 bare ventet (i år som i dag) | 55,1 | 18,3 |

  Mer sol og vind i Europa gir lavere pris i Norge, selv med samme snittpris der. Norge importerer i de billige
  timene og sparer vannet, men kablene er fulle i de dyre timene, så det er de billige timene som bestemmer hva ekstra
  vann er verdt. Forventningen alene gir omtrent halvparten av virkningen. Prisen i Norge svinger nesten like lite fra
  time til time i alle tilfellene: det er vannverdien som flyttes. Testen endrer bare svingningene innenfor uka, ikke
  sesongen (mer sol: billigere sommer) eller snittprisen, og ser bort fra at batterier og annen fleksibilitet i Europa
  vil dempe svingningene igjen.

## 6. Fra systemets vannverdi til hvert område

- **Justeringen per område** (fullere eller tommere enn systemet, σ) betyr lite for nivået, bare for fordelingen.
- **Forskjellen mellom nord og sør kommer fra nettet, ikke fra vannverdiene.** To magasiner (nord og sør) hjalp ikke:
  nord kan legge produksjonen i timene der linjene er ledige, så vannet er sjelden «fanget» en hel uke. Handelskapasiteten
  (NTC) time for time ga to til tre ganger så stor forskjell som FRAM-kapasiteten, men fortsatt mindre enn den faktiske
  ([kapasitet_ntc.md](kapasitet_ntc.md)).

## 7. Hvordan vannverdien blir bud, betyr like mye som verdien

- **Budkurve:** med én vannverdi går et område fra full produksjon til ingenting ved én pris. Fem trinn
  (0,5–1,9 × vannverdien) gir et mer realistisk tilbud.
- **Budkurven brukte mer vann enn SDP-en regnet med:** de billigste trinnene produserte i timer med lav pris, og
  magasinene endte 6 prosentpoeng lavere per år. Kurven flyttes derfor opp (×1,27) med SDP-vannverdier.
- **Hvor mye nabolandenes pris faller per MW eksport (β) betyr lite** (under 5 %); kapasiteten på kablene betyr mye.

## Hva modellen fanger, og hva den ikke fanger

Modellen fanger de tre hovedmekanismene godt nok til å vise dynamikken: prisnivå og forventning på kontinentet,
knapphet på vann og kapasiteten ut av landet.

De svakeste punktene:

- **Den ser kortere framover enn produsentene:** snømagasinet er ikke med, og forventningen er en fast faktor
  (×1,6 / ×1 / ×0,6), ikke terminpriser.
- **Ett samlet magasin er for fleksibelt**, så tømmingen i tørre år er det mest usikre resultatet.
- **Nettet mellom områdene er ikke med i vannverdiene**, bare i timemodellen.

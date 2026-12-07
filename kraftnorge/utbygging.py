"""
Utbygging i Norge (og Sverige): ny vindkraft, nytt forbruk og nye kabler, valgt av brukeren.

bygg(d, vind=..., forbruk=..., kabler=...) gir en kopi av inndata med utbyggingen. Den kan brukes på to måter:

  - Utbyggingen er på plass i året som simuleres: simuler med bygg(d, ...). Vannverdiene regnes da også med det
    utbygde systemet i årene etter, så forventningen om lavere priser kommer med av seg selv.
  - Utbyggingen er ventet, men ikke på plass ennå (forventet=... i scenario.kjor og scenario.kjor_vaeraar):
    året som simuleres er dagens system, men årene etter i vannverdiberegningen (systemsdp.beregn(d_neste=...))
    har utbyggingen. Vann som spares til neste år møter da mer vindkraft, og vannverdien faller allerede nå.

Det er altså ikke en fast faktor på forventet pris (som neste_aar for kontinentet), men en forventning om et
annet kraftsystem. Hvor mye det trekker prisen ned, følger av modellen.
"""

from copy import copy

import numpy as np
import pandas as pd

# Nettforsterkning nord–sør: der handelskapasiteten (NTC) i 2023 var minst (NO3→NO1 175 MW, NO3→NO5 120 MW i snitt)
NETT_NORD_SOR = {("NO3", "NO4"): 1000, ("NO1", "NO3"): 1000, ("NO3", "NO5"): 500}


# Kjernekraft: full effekt utenom sommeren, revisjon i juni–august. Gir ca. 90 % brukstid (som i Finland og
# Sverige), dvs. ca. 7,9 TWh/år per GW.
KJERNE_SOMMER = 0.6  # andel av full effekt i juni–august


def kjerneprofil(tid):
    """Produksjonsprofil for kjernekraft med snitt 1 (ganges med snittproduksjonen i MW)."""
    p = pd.Series(1.0, index=tid)
    p[tid.month.isin([6, 7, 8])] = KJERNE_SOMMER
    return p / p.mean()


def varmeprofil(d, o):
    """Oppvarmingsdelen av forbruket i område o (snitt 1): ukesnittet minus sommerbunnen (5 %-kvantilen)."""
    f = d.forbruk[o].rolling(168, center=True, min_periods=1).mean()
    p = (f - f.quantile(0.05)).clip(lower=0)
    return p / p.mean()


NORGE = ["NO1", "NO2", "NO3", "NO4", "NO5"]
LADING_KVELD = range(17, 23)  # elbiler som lades når folk kommer hjem
LADING_NATT = [23, 0, 1, 2, 3, 4, 5]  # smart lading om natten
LADING_ANDEL_KVELD = 0.5  # i modellkjøringene: halvparten om kvelden, halvparten om natten


def ladeprofil(tid, andel_kveld=LADING_ANDEL_KVELD):
    """Elbillading over døgnet (snitt 1): andel_kveld om kvelden, resten om natten, likt hele året."""
    kveld = np.isin(tid.hour, list(LADING_KVELD)).astype(float)
    natt = np.isin(tid.hour, LADING_NATT).astype(float)
    p = andel_kveld * kveld / kveld.mean() + (1 - andel_kveld) * natt / natt.mean()
    return pd.Series(p, index=tid)


# Temperatur (se notater/elektrifisering.md). Oppvarmingsbehovet H(t) i hvert område er oppvarmingsdelen av forbruket
# (ukesnitt over sommerbunnen), med snitt 1 i grunnlagsåret, og følger værået (kalde år og dager gir større H).
ELBIL_SOMMER = 0.8  # elbilenes forbruk ved H = 0 (sommer), i forhold til snittet; øker lineært med H
VARMEPUMPE_ANDEL = 0.5  # andel av «bedre bygg» som er varmepumper (resten etterisolering)
COP_SNITT, COP_FALL, COP_MIN = 3.2, 0.9, 1.3  # varmepumpens COP ved H = 1, fall per enhet H over 1, laveste COP


def _oppvarming(f, bunn, norm):
    """Oppvarmingsbehovet H(t) fra forbruket f (Series): ukesnittet over bunnen, delt på norm."""
    uke = f.rolling(168, center=True, min_periods=1).mean()
    return (uke - bunn).clip(lower=0) / norm


def _cop(H):
    return np.maximum(COP_SNITT - COP_FALL * np.maximum(H - 1.0, 0.0), COP_MIN)


def temperaturtillegg(forbruk, spes):
    """Ekstra forbruk (MW, DataFrame over de norske områdene) fra elbiler og bedre bygg som avhenger av temperaturen.
    forbruk: forbruket uten tillegget (grunnlaget eller værårets); spes: fra bygg (mengder, andeler, bunn, norm og
    formfaktorer fra grunnlagsåret, slik at et kaldt værår gir mer enn et varmt)."""
    tid = forbruk.index
    n = len(tid)
    lad = ladeprofil(tid).values
    ut = {}
    for o, andel in spes["andel"].items():
        H = _oppvarming(forbruk[o], spes["bunn"][o], spes["norm"][o]).values
        mw = np.zeros(n)
        if spes.get("elbiler"):
            form = lad * (ELBIL_SOMMER + (1 - ELBIL_SOMMER) * H)
            mw += spes["elbiler"] * andel * 1e6 / n * form / spes["elbil_norm"][o]
        if spes.get("byggsparing"):
            isol = H
            vp = H * (1 - 1 / _cop(H))
            form = (1 - VARMEPUMPE_ANDEL) * isol + VARMEPUMPE_ANDEL * vp / spes["vp_norm"][o]
            mw -= spes["byggsparing"] * andel * 1e6 / n * form
        ut[o] = mw
    return pd.DataFrame(ut, index=tid)


def _temperaturspes(d, elbiler, byggsparing):
    """Mengder og normering fra grunnlagsåret d (uten tillegget), slik at grunnlagsåret får nøyaktig mengden."""
    omr = [o for o in NORGE if o in d.omraader]
    snitt = d.forbruk[omr].mean()
    spes = {"elbiler": elbiler or 0.0, "byggsparing": byggsparing or 0.0, "andel": (snitt / snitt.sum()).to_dict(),
            "bunn": {}, "norm": {}, "elbil_norm": {}, "vp_norm": {}}
    lad = ladeprofil(d.tid).values
    for o in omr:
        uke = d.forbruk[o].rolling(168, center=True, min_periods=1).mean()
        spes["bunn"][o] = float(uke.quantile(0.05))
        spes["norm"][o] = float((uke - spes["bunn"][o]).clip(lower=0).mean())
        H = _oppvarming(d.forbruk[o], spes["bunn"][o], spes["norm"][o]).values
        spes["elbil_norm"][o] = float((lad * (ELBIL_SOMMER + (1 - ELBIL_SOMMER) * H)).mean())
        spes["vp_norm"][o] = float((H * (1 - 1 / _cop(H))).mean())
    return spes


def _hele_landet(d, twh, profil):
    """twh fordelt på de norske områdene etter snittforbruket, med profil(o) (snitt 1): område → MW per time."""
    omr = [o for o in NORGE if o in d.omraader]
    andel = d.forbruk[omr].mean() / d.forbruk[omr].mean().sum()
    return {o: profil(o) * twh * andel[o] * 1e6 / len(d.tid) for o in omr}


# ---- Sol, vannkraft og lagring (se notater/sol_vannkraft_lagring.md) ----
# Pumpekraft: virkningsgrad for en runde (pumpe opp, kjøre ned igjen). Batterier: virkningsgrad og timer ved full
# effekt. Brukes av sonemodell.simuler (d.info["lagring"]).
PUMPE_VIRKNING = 0.75
BATTERI_VIRKNING = 0.85
BATTERI_TIMER = 2.0


def solprofil(tid, omr):
    """Solprofil (snitt 1) for et område: snittet av FRAMs værår 1991–2019 time for time (et «normalt» år)."""
    from kraftnorge import inndata
    p = inndata._fram_profiler("db20_solar/Solar.Generators.profiles.h5", [f"{omr}_solar_stock_profile"])
    a0, a1 = inndata.NORMALPERIODE
    snitt = np.mean([inndata._paa_tidsakse(p, a, tid)[:, 0] for a in range(a0, a1 + 1)], axis=0)
    return pd.Series(snitt / snitt.mean(), index=tid)


def solprofil_vaeraar(tid, omr, aar):
    """Solprofilen i et værår (snitt 1 over normalperioden, så solrike år gir mer)."""
    from kraftnorge import inndata
    p = inndata._vaerprofil("db20_solar/Solar.Generators.profiles.h5", [f"{omr}_solar_stock_profile"], aar, tid)
    return pd.Series(p.values[:, 0], index=tid)


def opprustingsfaktor(info, omr):
    """Faktor på regulert tilsig i et område fra opprusting og utvidelse (info["opprusting"]), ellers 1."""
    f = (info or {}).get("opprusting") if isinstance(info, dict) else None
    return float(f.get(omr, 1.0)) if f else 1.0


def bygg(d, vind=None, forbruk=None, kabler=None, kjernekraft=None, varme=None, varmetap=None, elbiler=None,
         byggsparing=None, sol=None, opprusting=None, effekt=None, pumpe=None, batteri=None):
    """Kopi av inndata med utbygging.

    vind:    dict område → ny vindkraft (TWh/år). Fordeles over timene med områdets vindprofil i d
             (for værår følger den værårets profil, se inndata.vaeraar).
    forbruk: dict område → nytt forbruk (TWh/år), flatt over året (industri, hydrogen, datasentre).
             Negativt tall gir mindre forbruk.
    kabler:  dict (fra, til) → ny kapasitet (MW) på en forbindelse som finnes i d.linjer, i begge retninger.
    kjernekraft: dict område → ny kjernekraft (TWh/år), nesten flat (kjerneprofil). Legges i «annet»
             (produksjon som ikke styres etter prisen). 1 GW ≈ 7,9 TWh/år.
    varme:   dict område → strøm spart (TWh/år) fordi spillvarme (fra datasentre, kjernekraft) erstatter elektrisk
             oppvarming eller elkjeler i fjernvarmen. Trekkes fra forbruket med oppvarmingsprofilen (varmeprofil), så
             mest om vinteren. Se notater/storrelser_og_spillvarme.md.
    varmetap: dict område → mindre strømproduksjon (TWh/år) fordi et kjernekraftverk tapper damp til fjernvarme,
             med oppvarmingsprofilen. Legges til forbruket (samme virkning på kraftbalansen).
    elbiler: nytt forbruk til elbiler og annen veitransport (TWh/år) i hele Norge, fordelt etter forbruket, med
             ladeprofil (halvparten om kvelden, halvparten om natten).
    byggsparing: mindre forbruk (TWh/år) i hele Norge fra bedre bygg (etterisolering, varmepumper), med
             oppvarmingsprofilen i hvert område. Se notater/elektrifisering.md.
    sol:     dict område → ny solkraft (TWh/år i et normalår), med FRAMs solprofil for området. Legges i «annet»;
             for værår brukes værårets solprofil (inndata.vaeraar).
    opprusting: dict område → mer vannkraft (TWh/år) fra opprusting og utvidelse: mer regulert tilsig (bedre
             virkningsgrad, nye overføringer), som andel av områdets regulerte tilsig. Også i vannverdiene.
    effekt:  dict område → mer turbinkapasitet (MW) i vannkraften, uten mer vann (effektutvidelse).
    pumpe:   dict område → ny pumpekraft (MW): pumper vann opp i magasinet når prisen er lav (og like mye ny
             turbinkapasitet). Virkningsgrad PUMPE_VIRKNING.
    batteri: dict område → nye batterier (MW, BATTERI_TIMER timer ved full effekt).
    Sol, vannkraft og lagring: se notater/sol_vannkraft_lagring.md.
    """
    ny = copy(d)
    n = len(d.tid)
    if vind:
        ny.vind = d.vind.copy()
        for o, twh in vind.items():
            profil = d.vind[o] / d.vind[o].mean() if d.vind[o].mean() > 0 else pd.Series(1.0, index=d.tid)
            ny.vind[o] = d.vind[o] + profil * twh * 1e6 / n
    if forbruk:
        ny.forbruk = d.forbruk.copy()
        for o, twh in forbruk.items():
            ny.forbruk[o] = d.forbruk[o] + twh * 1e6 / n
    if varme:
        ny.forbruk = (ny.forbruk if forbruk else d.forbruk).copy()
        for o, twh in varme.items():
            ny.forbruk[o] = ny.forbruk[o] - varmeprofil(d, o) * twh * 1e6 / n
    temp = None
    if elbiler or byggsparing:
        # Temperaturavhengig: regnes på nytt for hvert værår i inndata.vaeraar (fra info["temperatur"])
        grunn = ny.forbruk if (forbruk or varme or varmetap) else d.forbruk
        spes = _temperaturspes(d, elbiler, byggsparing)
        tillegg = temperaturtillegg(grunn, spes)
        ny.forbruk = grunn.copy()
        ny.forbruk[tillegg.columns] = ny.forbruk[tillegg.columns] + tillegg
        forrige = d.info.get("temperatur")
        temp = {"spes": spes, "tillegg": tillegg} if forrige is None else None
        if forrige is not None:
            raise ValueError("elbiler/byggsparing kan bare bygges én gang på samme inndata")
    if kjernekraft:
        ny.annet = d.annet.copy()
        profil = kjerneprofil(d.tid)
        for o, twh in kjernekraft.items():
            ny.annet[o] = d.annet[o] + profil * twh * 1e6 / n
    if varmetap:
        # Lagt til forbruket (samme kraftbalanse som mindre produksjon), så det også går når kjernekraftverket
        # ikke er med i samme kjøring (spillvarmen regnes alene i verktoy/forhandsberegn.py)
        ny.forbruk = (ny.forbruk if (forbruk or varme) else d.forbruk).copy()
        for o, twh in varmetap.items():
            ny.forbruk[o] = ny.forbruk[o] + varmeprofil(d, o) * twh * 1e6 / n
    ekstra = {}
    if sol:
        ny.annet = (ny.annet if kjernekraft else d.annet).copy()
        for o, twh in sol.items():
            ny.annet[o] = ny.annet[o] + solprofil(d.tid, o) * twh * 1e6 / n
        ekstra["sol"] = {**(d.info.get("sol") or {}), **{o: (d.info.get("sol") or {}).get(o, 0.0) + twh
                                                       for o, twh in sol.items()}}
    if opprusting:
        ny.tilsig_reg = d.tilsig_reg.copy()
        faktor = dict(d.info.get("opprusting") or {})
        for o, twh in opprusting.items():
            aar_twh = d.tilsig_reg[o].sum() / 1e6 / opprustingsfaktor(d.info, o)  # uten tidligere opprusting
            f = opprustingsfaktor(d.info, o) + twh / aar_twh
            ny.tilsig_reg[o] = d.tilsig_reg[o] / opprustingsfaktor(d.info, o) * f
            faktor[o] = f
        ekstra["opprusting"] = faktor
    if effekt or pumpe:
        ny.effekt = d.effekt.copy()
        for o, mw in {**(effekt or {})}.items():
            ny.effekt[o] += mw
        for o, mw in (pumpe or {}).items():
            ny.effekt[o] += mw
    if pumpe or batteri:
        lag = {k: dict(v) for k, v in (d.info.get("lagring") or {}).items()}
        for k, v in [("pumpe", pumpe), ("batteri", batteri)]:
            for o, mw in (v or {}).items():
                lag.setdefault(k, {})[o] = lag.get(k, {}).get(o, 0.0) + mw
        ekstra["lagring"] = lag
    if kabler:
        ny.linjer = d.linjer.copy()
        ny.kap_fram_t = None if d.kap_fram_t is None else d.kap_fram_t.copy()
        ny.kap_tilbake_t = None if d.kap_tilbake_t is None else d.kap_tilbake_t.copy()
        for (fra, til), mw in kabler.items():
            rad = ny.linjer.index[(ny.linjer["fra"] == fra) & (ny.linjer["til"] == til)]
            if len(rad) == 0:
                raise ValueError(f"fant ikke forbindelsen {fra}→{til} i linjene")
            k = rad[0]
            ny.linjer.loc[k, ["kap_fram", "kap_tilbake"]] += mw
            for t in (ny.kap_fram_t, ny.kap_tilbake_t):
                if t is not None:
                    t[k] = t[k] + mw
    ny.info = {**d.info, **({"temperatur": temp} if temp else {}), **ekstra, "utbygging": {"vind": vind, "forbruk": forbruk, "kabler": kabler,
                                       "kjernekraft": kjernekraft, "varme": varme,
                                       "varmetap": varmetap, "elbiler": elbiler, "byggsparing": byggsparing,
                                       "sol": sol, "opprusting": opprusting, "effekt": effekt, "pumpe": pumpe,
                                       "batteri": batteri}}
    return ny


def balanse(vind=None, forbruk=None, kjernekraft=None):
    """Netto ny energi (TWh/år): ny vind og kjernekraft − nytt forbruk."""
    return sum((vind or {}).values()) + sum((kjernekraft or {}).values()) - sum((forbruk or {}).values())

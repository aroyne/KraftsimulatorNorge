"""
Standardscenarioer for prisene på kontinentet: krise, normal og lav.

Hvert scenario er en pakke med to ting:
  - prisnivå: snittprisen hos nabolandene i året som simuleres (EUR/MWh), vektet med kapasiteten Norden har
    mot hvert land. Timeprofilen er fra et referanseår (ENTSO-E), skalert til nivået. Nivået har mye med
    utbyggingen av fornybar kraft og kjernekraft på kontinentet å gjøre (og med gass- og CO₂-prisen).
  - forventning: hva produsentene venter at prisnivået blir i årene etter, i forhold til i år
    (systemsdp.beregn(neste_aar=...)). Høyere forventet pris → mer vann spares → høyere pris nå.

Det er forventningen som gjør at samme vann og samme kontinentale priser kan gi ulik pris i Norge.
I 2022 ventet produsentene at prisene skulle bli enda høyere, og forholdet mellom nabolandenes pris i
slutten og starten av året var ca. 1,7. Med den forventningen treffer modellen 2022 langt bedre
(notater/systemsdp.md). Krise og lav er satt symmetrisk rundt normalen (×1,6 og ×0,6).

Utbygging i Norge (ny vind, nytt forbruk, nye kabler) er ikke en del av scenarioene; brukeren velger den selv
(kraftnorge/utbygging.py). Ventet utbygging trekker forventningen ned: vannverdiene regnes med det utbygde
systemet i årene etter (kjor(..., forventet=...)).

Kjør:  python verktoy/scenarioer.py              # ett værår (grunnlagets tilsig)
       python verktoy/scenarioer.py --vaeraar    # værårene 1991–2019 (tilsig, vind, forbruk)
"""

import os
from concurrent.futures import ProcessPoolExecutor
from copy import copy

import numpy as np
import pandas as pd

from kraftnorge import DATA, OMRAADER

SCENARIOER = {
    "krise": {"prisnivaa": 200.0, "neste_aar": 1.6, "profilaar": 2022,
              "tekst": "Krig eller energikrise: høye priser på kontinentet, og de ventes å bli enda høyere."},
    "normal": {"prisnivaa": 80.0, "neste_aar": 1.0, "profilaar": 2023,
               "tekst": "Et vanlig år: priser som i 2023, og neste år ventes å bli som i år."},
    "lav": {"prisnivaa": 40.0, "neste_aar": 0.6, "profilaar": 2024,
            "tekst": "Mye fornybar kraft og kjernekraft, ingen kriser: lave priser, og de ventes å falle videre."},
}
ERSTATNING = {"GB": "NL"}  # mangler i ENTSO-E-filen
# Formen på prisprofilen per scenario: svingningene innenfor hver måned (døgn, uke, negative timer) fra profilåret
# (ENTSO-E), mens nivået fra måned til måned er grunnlagsårets (se profil). Krise: 2022 (gass setter prisen nesten
# hele døgnet: relativt jevnere, få negative timer), normal: 2023, lav: 2024 (mest sol: dyp dal midt på dagen, flere
# negative timer). False: grunnlagsårets profil for alle.
PROFIL_PER_SCENARIO = True
# Linjekapasitet i scenarioene: «ntc-snitt» (handelskapasiteten fra ENTSO-E, snittet over 2019–2024 for hver time i året;
# gir to til tre ganger så stor forskjell mellom nord og sør som FRAM, nærmere det faktiske), «ntc» (grunnlagsårets
# NTC time for time) eller «fram» (FRAM-kapasiteten hele året).
KAPASITET = "ntc-snitt"


def prisnivaa(d, priser=None):
    """Snittprisen hos nabolandene (EUR/MWh), vektet med kapasiteten fra modellområdene til hvert land."""
    priser = d.nabopriser if priser is None else priser
    ut = d.linjer[~d.linjer["til"].isin(d.omraader)]
    vekt = ut.groupby("til")["kap_fram"].sum()
    return float(((priser[vekt.index] * vekt).sum(axis=1) / vekt.sum()).mean())


def entsoe_priser(d, aar):
    """Nabolandenes timepriser fra ENTSO-E (data/entsoe/<år>/priser.csv) på modellens tidsakse."""
    p = pd.read_csv(DATA / "entsoe" / str(aar) / "priser.csv", index_col=0)
    p.index = pd.to_datetime(p.index, utc=True).tz_convert(d.tid.tz)
    from kraftnorge.inndata import paa_tidsakse
    p = paa_tidsakse(p, d.tid)  # et annet år legges på samme ukedag
    return pd.DataFrame({n: p[ERSTATNING.get(n, n)] for n in d.nabopriser.columns}, index=d.tid)


def profil(d, profilaar):
    """Nabolandenes timepriser med formen innenfor hver måned fra profilåret og månedsnivåene fra grunnlagsåret.
    Profilårets egne månedsnivåer tas ikke med: i 2022 var august dyrest (gasstoppen) og vinteren billig, en
    enkelthendelse som ellers ville lagt krisen til sommeren (da Norge har mest vann) i alle værår."""
    grunn = entsoe_priser(d, d.tid[0].year)
    if profilaar == d.tid[0].year:
        return grunn
    p = entsoe_priser(d, profilaar)
    mnd = p.index.month
    return p / p.groupby(mnd).transform("mean") * grunn.groupby(mnd).transform("mean")


# Hva Europa bygger (valg i simulatoren): svingningene i nabolandenes priser innenfor hver uke ganges med faktoren,
# med samme ukesnitt. Mer sol og vind gir større svingninger, mer jevn produksjon (kjernekraft, gass) mindre.
# Gjelder både året og forventningen til årene etter. Settes med d.info["europa"]. Se
# notater/vannverdier_oppsummering.md (punkt 5).
EUROPA = {"som i dag": 1.0, "mer sol og vind": 2.0, "mer jevn produksjon": 0.5}
NEDRE_PRIS = -50.0  # EUR/MWh: laveste pris etter skaleringen


def svingning(p, k):
    """Svingningene i prisene p (DataFrame, timer) innenfor hver uke × k, med samme ukesnitt (før nedre grense)."""
    if k == 1.0:
        return p
    uke = p.groupby(np.arange(len(p)) // 168).transform("mean")
    return (uke + k * (p - uke)).clip(lower=NEDRE_PRIS)


def anvend(d, navn, profilaar=None):
    """Kopi av inndata med nabolandenes priser skalert til scenarioets prisnivå, og svingningene etter hva Europa
    bygger (d.info["europa"], standard «som i dag»). Returnerer (inndata, neste_aar)."""
    s = SCENARIOER[navn]
    profilaar = profilaar or (s["profilaar"] if PROFIL_PER_SCENARIO else d.tid[0].year)
    p = profil(d, profilaar)
    ny = copy(d)
    europa = d.info.get("europa", "som i dag")
    ny.nabopriser = svingning(p * (s["prisnivaa"] / prisnivaa(d, p)), EUROPA[europa])
    ny.info = {**d.info, "scenario": navn, "prisnivaa": s["prisnivaa"], "neste_aar": s["neste_aar"],
               "profilaar": profilaar, "europa": europa}
    return ny, s["neste_aar"]


def kjor(d, navn, beta=0.02, forventet=None, logg=False):
    """Simuler ett scenario med vannverdier for hele systemet (systemSDP, ett magasin).
    forventet: utbygging som ventes i årene etter (dict med vind, forbruk, kabler; se utbygging.bygg). Året som
    simuleres er d; vannverdiene regnes med det utbygde systemet i årene etter."""
    from kraftnorge import sonemodell as sm, systemsdp, utbygging
    ds, neste_aar = anvend(d, navn)
    d_neste = utbygging.bygg(ds, **forventet) if forventet else None
    tab = systemsdp.beregn(ds, beta=beta, neste_aar=neste_aar, d_neste=d_neste, logg=logg)
    return ds, sm.simuler(ds, beta=beta, systemverdi=tab)


def nokkeltall(d, r):
    """Nøkkeltall for én kjøring: priser, eksport, fylling. Norge = forbruksvektet NO1–NO5."""
    v = d.forbruk[OMRAADER]
    no = (r.pris[OMRAADER] * v).sum(axis=1) / v.sum(axis=1)
    ut_l = d.linjer[(d.linjer["fra"].isin(OMRAADER)) & ~d.linjer["til"].isin(OMRAADER)]
    eks = sum(r.flyt[f"{a}→{b}"] for a, b in ut_l[["fra", "til"]].values)
    M = d.magasin[OMRAADER]
    fyll = (r.fylling[OMRAADER] * M).sum(axis=1) / M.sum()
    mnd = no.index.month
    rad = {"Kontinent (EUR/MWh)": prisnivaa(d), "Norge (EUR/MWh)": no.mean()}
    rad.update({o: r.pris[o].mean() for o in d.omraader})
    rad.update({"Vinter Norge (jan–mar, nov–des)": no[np.isin(mnd, [1, 2, 3, 11, 12])].mean(),
                "Sommer Norge (mai–aug)": no[np.isin(mnd, [5, 6, 7, 8])].mean(),
                "Vannkraft Norge (TWh)": (r.vann_reg + r.vann_ureg)[OMRAADER].sum().sum() / 1e6,
                "Nettoeksport Norge (TWh)": eks.sum() / 1e6,
                "Flomtap og avkorting Norge (TWh)": (r.flomtap[OMRAADER].sum().sum() + r.avkortet[OMRAADER].sum().sum()) / 1e6,
                "Laveste fylling Norge (%)": 100 * fyll.min(),
                "Fylling Norge 31. des (%)": 100 * fyll.iloc[-1]})
    return rad, no


_ARBEID = {}


def _start(ds, tab, beta, vaer, detaljer=False, forsyning=False):
    _ARBEID.update(ds=ds, tab=tab, beta=beta, vaer=vaer, detaljer=detaljer, forsyning=forsyning)


def ukeserier(d, r):
    """Ukesverdier (uke 0–51 i året; uke 51 tar med de siste dagene) for formidling: pris per område og i Norge
    (forbruksvektet), prisnivået på kontinentet, fylling i Norge (%), og vannkraft, vind, forbruk og nettoeksport i
    Norge (GWh per uke). Returnerer DataFrame med uke som indeks."""
    uke = np.minimum((d.tid.dayofyear.values - 1) // 7, 51)
    v = d.forbruk[OMRAADER]
    no = (r.pris[OMRAADER] * v).sum(axis=1) / v.sum(axis=1)
    M = d.magasin[OMRAADER]
    ut_l = d.linjer[(d.linjer["fra"].isin(OMRAADER)) & ~d.linjer["til"].isin(OMRAADER)]
    eks = sum(r.flyt[f"{a}→{b}"] for a, b in ut_l[["fra", "til"]].values)
    ut_n = d.linjer[~d.linjer["til"].isin(d.omraader)]
    vekt = ut_n.groupby("til")["kap_fram"].sum()
    timer = pd.DataFrame({
        **{f"pris {o}": r.pris[o] for o in d.omraader},
        "pris Norge": no,
        "pris kontinent": (d.nabopriser[vekt.index] * vekt).sum(axis=1) / vekt.sum(),
        "fylling Norge (%)": 100 * (r.fylling[OMRAADER] * M).sum(axis=1) / M.sum(),
    }, index=d.tid)
    energi = pd.DataFrame({
        "vannkraft Norge (GWh)": (r.vann_reg + r.vann_ureg)[OMRAADER].sum(axis=1),
        "vind Norge (GWh)": d.vind[OMRAADER].sum(axis=1),
        "forbruk Norge (GWh)": d.forbruk[OMRAADER].sum(axis=1),
        "nettoeksport Norge (GWh)": eks,
    }, index=d.tid) / 1e3
    snitt = timer.groupby(uke).mean()
    snitt["fylling Norge (%)"] = timer["fylling Norge (%)"].groupby(uke).last()
    ut = pd.concat([snitt, energi.groupby(uke).sum()], axis=1)
    ut.index.name = "uke"
    return ut


def _simuler_vaeraar(aar, startfylling="normal"):
    """Ett værår med oppsettet i _ARBEID. Returnerer (nøkkeltall, ukespris Norge, fylling per område ved slutten)."""
    from kraftnorge import inndata, sonemodell as sm, systemsdp
    vaer = dict(_ARBEID["vaer"])
    kontinent_med = vaer.pop("kontinent", False)
    dv = inndata.vaeraar(_ARBEID["ds"], aar, startfylling=startfylling, **vaer)
    if kontinent_med:
        from kraftnorge import kontinent
        dv.nabopriser = kontinent.vaerpriser(dv, aar)
    r = sm.simuler(dv, beta=_ARBEID["beta"], systemverdi=systemsdp.med_klasse(_ARBEID["tab"], dv))
    rad, no = nokkeltall(dv, r)
    M = dv.magasin[OMRAADER]
    rad["Fylling Norge 1. jan (%)"] = 100 * float((dv.fylling0[OMRAADER] * M).sum() / M.sum())
    if _ARBEID.get("forsyning"):
        from kraftnorge import forsyning
        rad.update(forsyning.nokkeltall(dv, r))
    if _ARBEID.get("detaljer"):
        _ARBEID["serier"] = ukeserier(dv, r)
    return rad, no.resample("W").mean(), r.fylling[dv.omraader].iloc[-1]


def _ett_vaeraar(aar):
    rad, uke, _ = _simuler_vaeraar(aar)
    return aar, rad, uke, _ARBEID.pop("serier", None)


def vaer_for_sdp(ds, hva="kontinent"):
    """Været per tilsigsscenario i SDP-en (systemsdp.beregn(vaer=...)): dict år → inndata.
    hva: «kontinent» (bare nabolandenes priser følger værået) eller «alt» (også vind og forbruk i Norden).
    2020 har ikke vind i FRAM og får normalpriser (og bare forbruk ved «alt»)."""
    from kraftnorge import inndata, kontinent
    ut = {}
    for a in range(1991, 2021):
        med_vind = a <= 2019
        dv = inndata.vaeraar(ds, a, vind=med_vind and hva == "alt", forbruk=hva == "alt") if hva == "alt" else copy(ds)
        dv.nabopriser = kontinent.vaerpriser(ds, a) if med_vind else kontinent.normalpriser(ds)
        ut[a] = dv
    return ut


def _forbered(d, navn, beta, vind, forbruk, kontinent, sdp_vaer, forventet, neste_aar=None):
    """Scenarioets inndata og vannverdier for værårskjøringer. Returnerer (ds, tabell, værvalg for _ARBEID).
    neste_aar: overstyrer scenarioets forventning (f.eks. 1.0 for årene etter det første i kjor_rekke)."""
    from kraftnorge import systemsdp
    ds, na = anvend(d, navn)
    neste_aar = na if neste_aar is None else neste_aar
    kontinent = kontinent and vind
    if kontinent:  # vannverdier med normalværsprofil på kontinentet (brukes bare uten sdp_vaer)
        from kraftnorge import kontinent as kont
        ds_vv = copy(ds)
        ds_vv.nabopriser = kont.normalpriser(ds)
    else:
        ds_vv = ds
    vaer_sdp = vaer_for_sdp(ds, sdp_vaer) if (sdp_vaer and kontinent) else None
    d_neste = vaer_neste = None
    if forventet:
        from kraftnorge import utbygging
        d_neste = utbygging.bygg(ds_vv, **forventet)
        if vaer_sdp:
            vaer_neste = {a: utbygging.bygg(x, **forventet) for a, x in vaer_sdp.items()}
    tab = systemsdp.beregn(ds_vv, beta=beta, neste_aar=neste_aar, vaer=vaer_sdp, d_neste=d_neste,
                           vaer_neste=vaer_neste)
    return ds, tab, {"vind": vind, "forbruk": forbruk, "kontinent": kontinent}


def kjor_rekke(d, navn, aar=None, beta=0.02, vind=True, forbruk=True, kontinent=True, sdp_vaer="kontinent",
               forventet=None, forventning="første", logg=False, forsyning=False):
    """Værårene etter hverandre i den rekkefølgen de kom (standard 1991–2019): fyllingen ved slutten av ett år er
    startfyllingen neste år (det første året starter med normal fylling). Da kommer det med at tørre (og våte) år
    ofte kommer etter hverandre. Kjøres i én prosess (ca. 10 s per år).
    forventning: «første» (standard): scenarioets forventning til årene etter (×1,6 / ×1 / ×0,6) gjelder bare det
    første året; deretter ventes neste år å bli som i år (×1), mens prisnivået på kontinentet blir værende. «hvert»:
    forventningen gjentas hvert år (prisene ventes å stige/falle videre hvert år, uten at de gjør det; da tapper
    lav og fyller krise magasinene år for år).
    forsyning=True: nøkkeltallene får også forsyningssikkerhet i de verste timene (kraftnorge.forsyning).
    Returnerer (tabell med nøkkeltall per værår, ukespris i Norge per værår)."""
    aar = list(aar or range(1991, 2020 if vind else 2021))
    ds, tab, vaer = _forbered(d, navn, beta, vind, forbruk, kontinent, sdp_vaer, forventet)
    tab_senere = tab
    if forventning == "første" and SCENARIOER[navn]["neste_aar"] != 1.0:
        tab_senere = _forbered(d, navn, beta, vind, forbruk, kontinent, sdp_vaer, forventet, neste_aar=1.0)[1]
    elif forventning not in ("første", "hvert"):
        raise ValueError(f"ukjent forventning: {forventning}")
    rader, uker, fylling = {}, {}, "normal"
    for i, a in enumerate(aar):
        _start(ds, tab if i == 0 else tab_senere, beta, vaer, forsyning=forsyning)
        rad, uke, fylling = _simuler_vaeraar(a, fylling)
        rader[a], uker[a] = rad, uke
        if logg:
            print(f"  {navn} {a}: Norge {rad['Norge (EUR/MWh)']:.0f} EUR/MWh, fylling 1. jan "
                  f"{rad['Fylling Norge 1. jan (%)']:.0f} %", flush=True)
    return pd.DataFrame(rader).T, pd.DataFrame(uker)


def kjor_rekker(d, navn, rekker, beta=0.02, sdp_vaer="kontinent", forventning="første", forsyning=True,
                logg=False, startfylling=1.0, aar_sverige=None):
    """Korte rekker av værår, f.eks. tørre år på rad: [[2002, 2003], [2010, 1996]]. Hver rekke starter med normal
    fylling 1. januar det første året; fyllingen ved slutten av et år er starten på det neste (som i kjor_rekke).
    Vannverdiene regnes én gang for alle rekkene. Forventningen som i kjor_rekke.
    Følsomhetstester: startfylling (faktor på normalfyllingen 1. januar det første året, f.eks. 0,8) og aar_sverige
    (tilsiget i Sverige fra dette værået hvert år, i stedet for samme år som Norge).
    Returnerer en tabell med én rad per år i hver rekke (kolonnene rekke, år nr., værår og nøkkeltallene, med
    forsyningssikkerhet når forsyning=True)."""
    ds, tab, vaer = _forbered(d, navn, beta, True, True, True, sdp_vaer, None)
    if aar_sverige is not None:
        vaer = {**vaer, "aar_sverige": aar_sverige}
    start = "normal" if startfylling == 1.0 else ds.normal[ds.omraader].iloc[0] * startfylling
    tab_senere = tab
    if forventning == "første" and SCENARIOER[navn]["neste_aar"] != 1.0:
        tab_senere = _forbered(d, navn, beta, True, True, True, sdp_vaer, None, neste_aar=1.0)[1]
    rader = []
    for rekke in rekker:
        fylling = start
        for i, a in enumerate(rekke):
            _start(ds, tab if i == 0 else tab_senere, beta, vaer, forsyning=forsyning)
            rad, _, fylling = _simuler_vaeraar(a, fylling)
            rader.append({"rekke": "–".join(map(str, rekke)), "år nr.": i + 1, "værår": a, **rad})
            if logg:
                print(f"  {navn} {rader[-1]['rekke']} ({a}): Norge {rad['Norge (EUR/MWh)']:.0f} EUR/MWh, fylling "
                      f"1. jan {rad['Fylling Norge 1. jan (%)']:.0f} %", flush=True)
    return pd.DataFrame(rader)


def kjor_vaeraar(d, navn, aar=None, beta=0.02, arbeidere=None, vind=True, forbruk=True, kontinent=True,
                 sdp_vaer="kontinent", forventet=None, detaljer=False, logg=False, forsyning=False):
    """Ett scenario over mange værår (tilsig, og som standard vind og forbruk, fra FRAM; normal startfylling).
    kontinent=True: nabolandenes priser følger også været (kraftnorge/kontinent.py; krever vind).
    sdp_vaer: «kontinent» (standard) eller «alt»: hvert tilsigsscenario i SDP-en har også kontinentpriser (og vind og
    forbruk) fra samme værår (vaer_for_sdp). None: vannverdier på normalværsprofilen (for glatt, gir for høye
    vannverdier). Brukes bare når kontinent=True.
    forventet: utbygging som ventes i årene etter (se kjor).
    detaljer=True: returnerer også ukeserier (se ukeserier) per værår som tredje element (dict værår → DataFrame).
    forsyning=True: nøkkeltallene får også forsyningssikkerhet i de verste timene (kraftnorge.forsyning).
    Vannverdiene regnes én gang. aar: standard 1991–2019 (vind mangler for 2020), 1991–2020 med bare tilsig.
    Returnerer (tabell med nøkkeltall per værår, ukespris i Norge per værår)."""
    aar = aar or range(1991, 2020 if vind else 2021)
    ds, tab, vaer = _forbered(d, navn, beta, vind, forbruk, kontinent, sdp_vaer, forventet)
    arbeidere = arbeidere or max(1, (os.cpu_count() or 2) - 1)
    rader, uker = {}, {}
    serier = {}
    with ProcessPoolExecutor(arbeidere, initializer=_start, initargs=(ds, tab, beta, vaer, detaljer, forsyning)) as ex:
        for a, rad, uke, ser in ex.map(_ett_vaeraar, list(aar)):
            rader[a], uker[a], serier[a] = rad, uke, ser
            if logg:
                print(f"  {navn} {a}: Norge {rad['Norge (EUR/MWh)']:.0f} EUR/MWh", flush=True)
    if detaljer:
        return pd.DataFrame(rader).T, pd.DataFrame(uker), serier
    return pd.DataFrame(rader).T, pd.DataFrame(uker)

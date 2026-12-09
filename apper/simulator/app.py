"""Kraftsimulator for Norge – nettapp (Shiny for Python), første utkast.

For beslutningstakere på lavt nivå (f.eks. lokalpolitikere): hva skjer med strømprisen der du bor hvis det bygges ny
kraftproduksjon eller ny industri i Norge? Appen blar i forhåndsberegnede modellkjøringer
(verktoy/forhandsberegn.py), fordi modellen selv er for treg til å kjøre mens man venter.

Kjører lokalt med   shiny run apper/simulator/app.py
og i nettleseren (uten server) etter   python apper/bygg.py
"""

import functools
import json
import math
from html import escape
from pathlib import Path

import pandas as pd
from shiny import App, reactive, render, ui

# Lokalt ligger dataene i data/resultater/simulator/; i den ferdigbygde appen i data/ ved siden av app.py.
_her = Path(__file__).resolve().parent
DATA = _her / "data" if (_her / "data").exists() else _her.parent.parent / "data" / "resultater" / "simulator"

NOKKEL = ["scenario", "produksjon", "produksjon TWh", "industri", "industri TWh", "nytt nett", "Europa"]
PRISER = ["pris NO1", "pris NO2", "pris NO3", "pris NO4", "pris NO5", "pris Norge", "pris kontinent"]


def slank(aar, uker):
    """Gir hver kombinasjon av valg et nummer (komb) og beholder bare kolonnene appen bruker i ukeseriene.
    Den bygde appen (apper/bygg.py) får dataene slik, så de blir mindre å laste ned og raskere å lese i nettleseren."""
    k = aar[NOKKEL].drop_duplicates().reset_index(drop=True).rename_axis("komb").reset_index()
    return aar.merge(k, on=NOKKEL), uker.merge(k, on=NOKKEL)[["komb", "værår", "uke", *PRISER]]


def til_npz(uker, mappe, aar):
    """Ukesprisene som binærfiler, én per scenario (uker_<scenario>.npz, heltall EUR/MWh): pris[komb, værår, uke, PRISER].
    Mye raskere å lese i nettleseren enn CSV (Python kjører der som WebAssembly og bruker mange sekunder på å lese
    millioner av CSV-rader), og bare scenarioet som er valgt, pakkes ut."""
    scen = aar.drop_duplicates("komb").set_index("komb")["scenario"]
    for s, g in uker.groupby(uker["komb"].map(scen)):
        _til_npz(g, mappe / f"uker_{s.replace(' ', '_')}.npz")


def _til_npz(uker, fil):
    import numpy as np
    u = uker.sort_values(["komb", "værår", "uke"])
    komb, aar, uke = np.unique(u["komb"]), np.unique(u["værår"]), np.unique(u["uke"])
    pris = np.rint(u[PRISER].to_numpy(float)).astype(np.int16).reshape(len(komb), len(aar), len(uke), len(PRISER))
    np.savez_compressed(fil, komb=komb, aar=aar, uke=uke, pris=pris)


class Ukeserier:
    """Ukesprisene per kombinasjon (som DataFrame), laget først når en kombinasjon trengs. Filen for et scenario
    (uker_<scenario>.npz) leses først når et valg i det scenarioet trengs."""

    def __init__(self, mappe, aar):
        self.mappe = mappe
        self.scenario = aar.drop_duplicates("komb").set_index("komb")["scenario"].to_dict()
        self.tom = pd.DataFrame(columns=["komb", "værår", "uke", *PRISER])

    @functools.lru_cache(maxsize=3)
    def _fil(self, s):
        import numpy as np
        z = np.load(self.mappe / f"uker_{s.replace(' ', '_')}.npz")
        return z["pris"], z["aar"], z["uke"], {int(k): i for i, k in enumerate(z["komb"])}

    @functools.lru_cache(maxsize=64)
    def __getitem__(self, k):
        import numpy as np
        pris, aar, uke, indeks = self._fil(self.scenario[k])
        p = pris[indeks[k]]
        a, u = np.meshgrid(aar, uke, indexing="ij")
        df = pd.DataFrame(p.reshape(-1, len(PRISER)).astype(float), columns=PRISER)
        df.insert(0, "uke", u.ravel())
        df.insert(0, "værår", a.ravel())
        df.insert(0, "komb", k)
        return df


AAR = pd.read_csv(DATA / "aar.csv")
if list(DATA.glob("uker_*.npz")):  # den bygde appen (apper/bygg.py)
    UKER = None
else:  # hele resultatfilene (lokalt), én fil per scenario
    UKER = pd.concat([pd.read_csv(p) for p in sorted(DATA.glob("uker_*.csv.gz"))] or [pd.read_csv(DATA / "uker.csv.gz")])
    if "Europa" not in UKER:
        UKER["Europa"] = "som i dag"
if "Europa" not in AAR:  # resultater fra før Europa ble et valg
    AAR["Europa"] = "som i dag"
if "komb" not in AAR:
    AAR, UKER = slank(AAR, UKER)
# Oppslag: valgene → kombinasjonens nummer → tabellene for den (i stedet for å filtrere hele tabellen ved hvert klikk)
KOMB = {(s, p, int(pt), i, int(it), n, e): k
        for k, s, p, pt, i, it, n, e in AAR[["komb", *NOKKEL]].drop_duplicates().itertuples(index=False)}
if UKER is None:
    _UKESERIER = Ukeserier(DATA, AAR)
    TABELL = {"aar": {k: d for k, d in AAR.groupby("komb")}, "uker": _UKESERIER}
    TOM = {"aar": AAR.iloc[:0], "uker": _UKESERIER.tom}
else:
    TABELL = {"aar": {k: d for k, d in AAR.groupby("komb")}, "uker": {k: d for k, d in UKER.groupby("komb")}}
    TOM = {"aar": AAR.iloc[:0], "uker": UKER.iloc[:0]}
VALG = json.loads((DATA / "valg.json").read_text(encoding="utf-8"))
# Forsyningssikkerhet i de verste timene, for ett valg om gangen (verktoy/regn_forsyning.py)
FORSYNING = {}
if (DATA / "forsyning.csv").exists():
    _f = pd.read_csv(DATA / "forsyning.csv")
    FORSYNING = {(s, p, int(pt), i, int(it), n): t for (s, p, pt, i, it, n), t in
                 _f.groupby(["scenario", "produksjon", "produksjon TWh", "industri", "industri TWh", "nytt nett"])}
# Tørre år på rad, for noen valg (verktoy/torre_aar.py): det siste året i hver rekke
TORRE = {}
if (DATA / "torre_aar.csv").exists():
    _t = pd.read_csv(DATA / "torre_aar.csv")
    TORRE = {(s, p, int(pt), i, int(it), n): t.set_index("rekke") for (s, p, pt, i, it, n), t in
             _t.groupby(["scenario", "produksjon", "produksjon TWh", "industri", "industri TWh", "nytt nett"])}
# Tilsig per værår (TWh); værårene vises fra tørrest til våtest
TILSIG = pd.Series({int(a): v for a, v in VALG.get("tilsig Norge TWh", {}).items()}, dtype=float)

KURS = 11.5  # NOK per EUR, fast
OPPSUMMERING = "https://github.com/aroyne/KraftsimulatorNorge/blob/main/notater/oppsummering.md"
ORE = KURS / 10  # EUR/MWh → øre/kWh
TORT, VAATT = 1996, 2015

OMRAADER = {
    "Norge": "Hele Norge",
    "NO1": "Øst (NO1)",
    "NO2": "Sør (NO2)",
    "NO3": "Midt (NO3)",
    "NO4": "Nord (NO4)",
    "NO5": "Vest (NO5)",
}
STED = {"Norge": "i hele Norge", "NO1": "i Øst-Norge", "NO2": "i Sør-Norge", "NO3": "i Midt-Norge",
        "NO4": "i Nord-Norge", "NO5": "i Vest-Norge"}
SCENARIOER = {
    "lav": "Lave priser: mye fornybar kraft, ingen kriser. Ventes å falle videre",
    "normal": "Normale priser, som i 2023. Ventes å holde seg",
    "krise": "Krise: høye priser, som under energikrisen. Ventes å stige videre",
}
# Kraftsystemet: dagens (2023) eller 2030 (kraftnorge/grunnlag.py). I resultatene er 2030 egne scenarioer
# («normal 2030» osv.); bare kjernen av valgene er regnet for 2030 (verktoy/forhandsberegn.py --2030).
SYSTEM = {"i dag": "Som i dag (2023)",
          "2030": "2030: ca. 19 TWh mer forbruk enn ny kraft (NVE og Statnett)"}
SYSTEM_2030 = (AAR["scenario"].astype(str).str.endswith(" 2030")).any()


IKKE_2030 = ("Dette valget er ikke regnet for kraftsystemet i 2030. For 2030 er det regnet med Europa som i dag, og "
             "nytt nett enten «Nei» eller «Begge deler».")


def scen_nokkel(s, system):
    """Scenarioet slik det står i resultatene: «normal» eller «normal 2030»."""
    return f"{s} 2030" if system == "2030" else s


def grunnscenario(s):
    return s.removesuffix(" 2030")


VAER = {"alle": "Alle værår (1991–2019)", "typisk": "Et typisk år", "tort": f"Et tørt år ({TORT})",
        "vaatt": f"Et vått år ({VAATT})"}

# Hva nettet betyr for ny produksjon
NETT_TEKST = {
    "nei": "Overskuddet må selges, men kablene til utlandet og nettet mellom nord og sør er fulle i mange timer. Da "
           "faller prisen, mest der kraften produseres.",
    "nord–sør": "Med sterkere nett mellom nord og sør sprer kraften seg i Norge, men kablene til utlandet er fulle i "
                "mange timer, så prisen faller i hele landet.",
    "kabel": "Med en ny kabel til utlandet (1400 MW per 10 TWh, fra Sør-Norge) kan mer av overskuddet selges til "
             "Europa, men nettet mellom nord og sør kan bli en flaskehals for kraft fra nord.",
    "ja": "Med nytt nett og en ny kabel til utlandet kan overskuddet selges til Europa, og prisen faller lite.",
}
EUROPA = {
    "som i dag": "Som i dag",
    "mer sol og vind": "Mye mer sol og vind: prisene svinger dobbelt så mye",
    "mer jevn produksjon": "Mer jevn produksjon (f.eks. kjernekraft): prisene svinger halvparten så mye",
}
ELBILER = {"0": "Ingen", "2": "+2 TWh", "5": "+5 TWh", "10": "+10 TWh"}
LADING = {"kveld": "Lades når folk kommer hjem (kveld)", "natt": "Smart lading om natten"}
BYGG = {"0": "Ingen", "2": "−2 TWh", "5": "−5 TWh", "10": "−10 TWh"}
# Mer av vannkraften og lagring: valgene (TWh eller MW) og mengdene som er regnet (verktoy/forhandsberegn.py, MER)
OPPRUSTING = {"0": "Ingen", "2": "+2 TWh", "5": "+5 TWh", "10": "+10 TWh"}
GW_VALG = {"0": "Ingen", "500": "0,5 GW", "1000": "1 GW", "2000": "2 GW"}
EFFEKT_VALG = {"0": "Ingen", "1000": "+1 GW", "2000": "+2 GW", "5000": "+5 GW"}
MER_BEREGNET = {"opprusting av vannkraft": (5, 10), "mer effekt i vannkraften": (2000, 5000),
                "pumpekraft på Sørlandet": (1000, 2000), "batterier": (1000, 2000)}
# Endring i den høyeste timen med forbruk i Norge (GW) for 2, 5 og 10 TWh, med temperatur (elbiler bruker mer i kulde,
# varmepumper sparer mindre), regnet med 2023-forbruket (topp 22,5 GW); se notater/elektrifisering.md. Ikke
# proporsjonalt: kveldslading når morgentoppen først ved noen TWh, og mye nattlading lager en ny topp om natten.
# Modellen regner prisen med halvparten kveld og halvparten natt.
TOPP_GW = {"kveld": {2: 0.25, 5: 1.97, 10: 4.83}, "natt": {2: 0.0, 5: 0.41, 10: 2.85},
           "bygg": {2: -0.47, 5: -1.18, 10: -2.37}}
MENGDER = {m: m for m in ["1", "2", "5", "10", "15", "20"]}  # TWh/år; utenom 10 og 20 interpolert (velg)

BLAA, GRAA, ROED = "#2a6f97", "#9a9893", "#c0392b"


def kolonne(omr):
    return "Norge (EUR/MWh)" if omr == "Norge" else omr


def ukekolonne(omr):
    return f"pris {omr}"


def velg_beregnet(hva, scen, prod, prod_twh, ind, ind_twh, nett="nei", europa="som i dag"):
    """Tabellen («aar» eller «uker») for én beregnet kombinasjon; None hvis den ikke er beregnet."""
    if prod == "ingen" and nett in ("kabel", "nord–sør"):  # kabelen følger ny produksjon; uten den er den ikke med
        nett = "nei" if nett == "kabel" else "ja"
    if prod in ELEKTRIFISERING_NAVN and ind == "ingen":  # elektrifisering alene står i industri-plassen
        prod, prod_twh, ind, ind_twh = "ingen", 0, prod, prod_twh
    k = KOMB.get((scen, prod, prod_twh, ind, ind_twh, nett, europa))
    return None if k is None else TABELL[hva][k]


BEREGNET = (10, 20)  # TWh i rutenettet; mengder imellom interpoleres
VARME_BEREGNET = (2, 4)  # TWh strøm spart av spillvarme, regnet alene
SPILLVARME_ANDEL, SPILLVARME_MAKS = 0.2, 2.0  # strøm spart: 20 % av datasenterets forbruk, høyst 2 TWh


def _punkter(navn, twh, beregnet=BEREGNET):
    """Beregnede punkter og vekter for lineær interpolasjon mellom 0 («ingen») og de beregnede mengdene."""
    if twh <= 0 or navn == "ingen":
        return [(("ingen", 0), 1.0)]
    nivaa = [0, *beregnet]
    twh = min(twh, nivaa[-1])
    i = next(j for j in range(1, len(nivaa)) if twh <= nivaa[j])
    lo, hi = nivaa[i - 1], nivaa[i]
    w = (twh - lo) / (hi - lo)
    p_lo = ("ingen", 0) if lo == 0 else (navn, lo)
    return [(p, v) for p, v in [(p_lo, 1 - w), ((navn, hi), w)] if v > 0]


def _verdikolonner(tab):
    return [c for c in tab.columns if c not in (*NOKKEL, "komb", "værår", "uke") and pd.api.types.is_numeric_dtype(tab[c])]


def _veid(hva, scen, punkter_p, punkter_i, nett, europa="som i dag"):
    ut, kol = None, None
    for (p, pt), wp in punkter_p:
        for (i, it), wi in punkter_i:
            t = velg_beregnet(hva, scen, p, pt, i, it, nett, europa)
            if t is None:
                return None
            if ut is None:
                ut = t.copy()
                kol = _verdikolonner(t)
                ut[kol] = 0.0
            ut[kol] = ut[kol].values + wp * wi * t[kol].values
    return ut


@functools.lru_cache(maxsize=256)
def varmetillegg(prod, prod_twh, ind, ind_twh, datavarme, kjernevarme):
    """Spillvarme som tillegg: ((navn i rutenettet, TWh strøm spart), ...)."""
    ut = []
    if datavarme and ind.startswith("datasenter") and ind_twh:
        ut.append(("spillvarme " + ind.replace("datasenter ", ""), min(SPILLVARME_ANDEL * ind_twh, SPILLVARME_MAKS),
                   VARME_BEREGNET))
    if kjernevarme and prod.startswith("kjernekraft") and prod_twh:
        ut.append((prod.replace("kjernekraft", "kjernevarme"), min(SPILLVARME_ANDEL * prod_twh, SPILLVARME_MAKS),
                   VARME_BEREGNET))
    return tuple(ut)


ELEKTRIFISERING_BEREGNET = (5, 10)  # TWh, regnet alene i hele landet
ELEKTRIFISERING_NAVN = ("elbiler i hele landet", "bedre bygg i hele landet")


def nord_eksakt(prod, ind, ind_twh, nett, tillegg):
    """Elektrifiseringen som er regnet nøyaktig sammen med industri i nord uten nett nord–sør
    (forhandsberegn.kombinasjoner_nord; her virker det dårlig å legge sammen), eller None."""
    elek = [t for t in tillegg if t[0] in ELEKTRIFISERING_NAVN]
    if prod == "ingen" and ind.endswith("i nord") and ind_twh and nett in ("nei", "kabel") and len(elek) == 1:
        return elek[0]
    return None


def mertillegg(opprusting, effekt, pumpe, batteri):
    """Mer av vannkraften og lagring som tillegg: ((navn i rutenettet, mengde, beregnede mengder), ...)."""
    return tuple((navn, m, MER_BEREGNET[navn]) for navn, m in
                 [("opprusting av vannkraft", opprusting), ("mer effekt i vannkraften", effekt),
                  ("pumpekraft på Sørlandet", pumpe), ("batterier", batteri)] if m)


def elektrifiseringstillegg(elbiler, bygg):
    """Elektrifisering som tillegg: ((navn i rutenettet, TWh, beregnede mengder), ...)."""
    ut = []
    if elbiler:
        ut.append(("elbiler i hele landet", elbiler, ELEKTRIFISERING_BEREGNET))
    if bygg:
        ut.append(("bedre bygg i hele landet", bygg, ELEKTRIFISERING_BEREGNET))
    return tuple(ut)


@functools.lru_cache(maxsize=256)
def velg(hva, scen, prod, prod_twh, ind, ind_twh, nett="nei", tillegg=(), europa="som i dag"):
    """Tabellen («aar» eller «uker») for et valg. Mengder mellom de beregnede (0, 10, 20 TWh) interpoleres lineært,
    og datasentre er flatt forbruk som industri. tillegg: spillvarme ((navn, TWh strøm spart), ...), lagt til som
    forskjellen mellom spillvarmen alene og ingen utbygging (se notater/storrelser_og_spillvarme.md).
    europa: hva Europa bygger. Det er regnet for én utbygging om gangen (med dagens nett eller nett og kabel); for
    andre valg legges virkningen av Europa på produksjonen og industrien hver for seg til (se europa_tillegg).
    Tom hvis noe mangler."""
    pp, pi = _punkter(prod, prod_twh), _punkter(ind.replace("datasenter ", ""), ind_twh)
    ut = None
    elek = nord_eksakt(prod, ind, ind_twh, nett, tillegg)
    if elek is not None:  # regnet nøyaktig; elektrifiseringen står da i produksjon-plassen
        ut = _veid(hva, scen, _punkter(*elek), pi, nett)
        if ut is not None:
            tillegg = tuple(t for t in tillegg if t != elek)
    if ut is None:
        ut = _veid(hva, scen, pp, pi, nett)
    if ut is None:
        return TOM[hva]
    if europa != "som i dag":
        eksakt = _veid(hva, scen, pp, pi, nett, europa) if nett in ("nei", "ja") and elek is None else None
        if eksakt is not None:
            ut = eksakt
        else:
            ne = "ja" if nett in ("ja", "kabel") else "nei"  # nærmeste beregnede nett for Europa-virkningen
            null = [(("ingen", 0), 1.0)]
            deler = [(pp, null, 1), (null, pi, 1), (null, null, -1)]
            kol = _verdikolonner(ut)
            for a, b, fortegn in deler:
                e, t = _veid(hva, scen, a, b, ne, europa), _veid(hva, scen, a, b, ne)
                if e is None or t is None:
                    return TOM[hva]
                ut[kol] = ut[kol].values + fortegn * (e[kol].values - t[kol].values)
    if tillegg:
        null = velg_beregnet(hva, scen, "ingen", 0, "ingen", 0, nett)
        kol = _verdikolonner(ut)
        for navn, twh, beregnet in tillegg:
            v, n0 = None, null
            if europa != "som i dag" and navn in MER_BEREGNET:  # vannkraft og lagring er regnet med Europa-valgene
                v = _veid(hva, scen, [(("ingen", 0), 1.0)], _punkter(navn, twh, beregnet), nett, europa)
                n0 = velg_beregnet(hva, scen, "ingen", 0, "ingen", 0, nett, europa)
            if v is None or n0 is None:
                v, n0 = _veid(hva, scen, [(("ingen", 0), 1.0)], _punkter(navn, twh, beregnet), nett), null
            if v is None or n0 is None:
                return TOM[hva]
            ut[kol] = ut[kol].values + v[kol].values - n0[kol].values
    return ut


# ---- Forsyningssikkerhet i de verste timene ----
GRUPPE = {"Norge": "Norge", "NO1": "sør", "NO2": "sør", "NO5": "sør", "NO3": "nord", "NO4": "nord"}
GRUPPE_TEKST = {"Norge": "i hele Norge", "nord": "i Midt- og Nord-Norge", "sør": "i Øst-, Sør- og Vest-Norge"}


def forsyning_valg(prod, pt, ind, it, nett, tillegg):
    """Valget som ett valg om gangen, slik forsyningen er regnet: ((plass, navn, TWh, beregnet), nett), eller None
    hvis det er flere valg samtidig. Spillvarme regnes ikke med; nett nord–sør regnes som nytt nett og kabel."""
    deler = []
    if prod != "ingen" and pt:
        deler.append(("prod", prod, pt, BEREGNET))
    if ind != "ingen" and it:
        deler.append(("ind", ind.replace("datasenter ", ""), it, BEREGNET))
    deler += [("ind", n, twh, b) for n, twh, b in tillegg if n in ELEKTRIFISERING_NAVN or n in MER_BEREGNET]
    if len(deler) > 1:
        return None
    return (deler[0] if deler else None), ("ja" if nett in ("ja", "nord–sør") else "nei")


def forsyning_tabell(scen, valget, nett):
    """Nøkkeltallene per værår for valget (interpolert mellom de beregnede mengdene), eller None."""
    if valget is None:
        punkter = [((("ingen", 0), ("ingen", 0)), 1.0)]
    else:
        plass, navn, twh, beregnet = valget
        punkter = [(((n, t), ("ingen", 0)) if plass == "prod" else (("ingen", 0), (n, t)), w)
                   for (n, t), w in _punkter(navn, twh, beregnet)]
    ut = None
    for ((p, pt), (i, it)), w in punkter:
        t = FORSYNING.get((scen, p, pt, i, it, nett))
        if t is None:
            return None
        t = t.set_index("værår").select_dtypes("number")
        ut = w * t if ut is None else ut + w * t
    return ut


def _tall(x, des=0):
    return f"{x:,.{des}f}".replace(",", " ").replace(".", ",").replace("-", "−")


def verste_timer_html(med, uten, gruppe, scen):
    """Tabell: uten og med valget, median over værårene og det verste året."""
    rader = [("Timer med knapphetspris", f"Timer med knapphetspris {gruppe}", 1, max, 0,
              "timer der prisen er over 1,5 × prisnivået i Europa"),
             ("Pris i de 100 dyreste timene", f"De 100 dyreste timene {gruppe} (EUR/MWh)", ORE, max, 0, "øre/kWh"),
             ("Laveste fylling i magasinene", f"Laveste fylling {gruppe} (%)", 1, min, 0, "%"),
             ("Laveste margin uten import", f"Laveste margin uten import {gruppe} (GW)", 1, min, 1,
              "GW: egen produksjonsevne minus forbruket i den strammeste timen")]
    if max(med[f"Udekket forbruk {gruppe} (GWh)"].max(), uten[f"Udekket forbruk {gruppe} (GWh)"].max()) > 0.5:
        rader.append(("Forbruk som ikke blir dekket", f"Udekket forbruk {gruppe} (GWh)", 1, max, 1, "GWh i året"))
    th = "padding:4px 10px;text-align:right;font-weight:600"
    hode = (f"<tr><th style='padding:4px 10px'></th><th style='{th}'>Uten utbyggingen</th><th style='{th}'>Med valget</th>"
            f"<th style='{th}'>Uten, verste år</th><th style='{th}'>Med valget, verste år</th></tr>")
    linjer = []
    for tekst, k, f, verst, des, enhet in rader:
        celler = [uten[k].median(), med[k].median(), verst(uten[k]), verst(med[k])]
        td = "".join(f"<td style='padding:4px 10px;text-align:right'>{_tall(c * f, des)}</td>" for c in celler)
        linjer.append(f"<tr><td style='padding:4px 10px'>{tekst}<br><span style='color:{GRAA};font-size:0.8em'>"
                      f"{enhet}</span></td>{td}</tr>")
    return ui.HTML(f"<table style='border-collapse:collapse;font-size:0.92em'>{hode}{''.join(linjer)}</table>")


# ---- Tørre år på rad ----
REKKER = [("1996", "1996 alene", "det tørreste året, fra vanlig fylling"),
          ("2002–2003", "2002 og 2003", "tørre år som kom etter hverandre"),
          ("2009–2010", "2009 og 2010", "tørre år som kom etter hverandre"),
          ("1996–1997", "1996 og 1997", "lite vann i magasinene ved nyttår før 1997"),
          ("2010–1996", "2010 og så 1996", "konstruert: de to tørreste årene rett etter hverandre")]
TORRE_VALG = ("industri, vind, havvind, kjernekraft, sol på tak, elbiler, bedre bygg, opprusting, større turbiner "
              "og pumpekraft, og noen pakker med industri og ny produksjon, men bare for noen mengder")

TORRE_VALG_2030 = ("for 2030 industri i nord og i sør, vind i nord og havvind i sør (20 TWh), nytt nett, og industri i "
                   "nord sammen med vind eller kjernekraft i nord")


def torre_pakke(scen, prod, pt, ind, it, nett, tillegg):
    """Tabellen for en pakke (ny produksjon og nytt forbruk samtidig, uten andre valg), eller None."""
    if prod == "ingen" or ind == "ingen" or not pt or not it or float(pt) != int(float(pt)) \
            or float(it) != int(float(it)):
        return None
    if [x for x in tillegg if x[0] in ELEKTRIFISERING_NAVN or x[0] in MER_BEREGNET]:
        return None
    n = "ja" if nett in ("ja", "nord–sør") else "nei"
    return TORRE.get((scen, prod, int(float(pt)), ind.replace("datasenter ", ""), int(float(it)), n))


def torre_tabell(scen, valget, nett):
    """(uten, med) for tørre år på rad: tabellene per rekke, med = None hvis valget ikke er regnet."""
    uten = TORRE.get((scen, "ingen", 0, "ingen", 0, nett))
    if valget is None:
        return uten, None
    plass, navn, twh, _ = valget
    if twh != int(twh):
        return uten, None
    nokkel = (scen, navn, int(twh), "ingen", 0, nett) if plass == "prod" else (scen, "ingen", 0, navn, int(twh), nett)
    return uten, TORRE.get(nokkel)


def torre_html(uten, med):
    """Tabell: pris og forbruk som ikke blir dekket det andre tørre året, uten og med valget."""
    th = "padding:4px 10px;text-align:right;font-weight:600"
    kol = [("Uten utbyggingen", uten)] + ([("Med valget", med)] if med is not None else [])
    hode = "<tr><th style='padding:4px 10px'></th>" + "".join(
        f"<th style='{th}'>{n}: pris</th><th style='{th}'>{n}: ikke dekket</th>" for n, _ in kol) + "</tr>"
    linjer = []
    for r, tekst, forkl in REKKER:
        celler = []
        for _, t in kol:
            x = t.loc[r]
            g = x["Udekket forbruk Norge (GWh)"]
            celler += [f"{_tall(x['Norge (EUR/MWh)'] * ORE)} øre/kWh",
                       "–" if g < 0.5 else f"<b>{_tall(g)} GWh</b> ({_tall(x['Timer med udekket forbruk Norge'])} timer)"]
        td = "".join(f"<td style='padding:4px 10px;text-align:right'>{c}</td>" for c in celler)
        linjer.append(f"<tr><td style='padding:4px 10px'>{tekst}<br><span style='color:{GRAA};font-size:0.8em'>"
                      f"{forkl}</span></td>{td}</tr>")
    return ui.HTML(f"<table style='border-collapse:collapse;font-size:0.92em'>{hode}{''.join(linjer)}</table>")


def nord_torr_advarsel(ind, it, nett):
    """Advarsel om tørre år på rad med mye ny industri i nord uten nytt nett nord–sør, eller None."""
    if not ind.endswith("i nord") or it < 10 or nett in ("ja", "nord–sør"):
        return None
    return ("Tørre år på rad: med 10 TWh eller mer ny industri i Midt- og Nord-Norge og uten nytt nett nord–sør "
            "kan det bli for lite strøm i nord når to tørre år kommer etter hverandre, slik de gjorde i 1996–97, "
            "2002–03 og 2009–10. I modellen skjer det i alle tre med vanlige priser i Europa. Prisen i Midt-Norge blir "
            "da flere kroner per kWh i mange timer, og noe forbruk må kobles ut. Med nytt nett nord–sør forsvinner "
            "nesten alt dette. Se «Tørre år på rad» under «De verste timene».")


# ---- Figurer som SVG ----
# Figurene tegnes som SVG-tekst i stedet for med matplotlib: det er mye raskere i nettleseren (Python kjører der som
# WebAssembly, og matplotlib er tungt å kjøre ved hvert klikk), og appen blir mindre å laste ned.
B, ML, MR, MT, MB = 900, 58, 12, 30, 30  # bredde og marger (piksler i viewBox)
TEKST = "#52514e"


def _akse(maks):
    """Pen øvre grense og steg for y-aksen (ca. 5 streker)."""
    maks = max(maks, 1e-9)
    raa = maks / 5
    mag = 10 ** math.floor(math.log10(raa))
    steg = next(m * mag for m in (1, 2, 2.5, 5, 10) if raa <= m * mag)
    return math.ceil(maks / steg) * steg, steg


def _svg(h, innhold, tittel):
    return ui.HTML(f'<svg viewBox="0 0 {B} {h}" width="100%" role="img" aria-label="{escape(tittel)}" '
                   f'style="font-family:inherit;font-size:12px;display:block">{"".join(innhold)}</svg>')


def _ramme(h, ymaks, steg, ytekst, mb=MB):
    """Rutenett, y-akse med tall og aksetekst (mb: marg nederst). Returnerer (deler, y(v))."""
    y = lambda v: MT + (1 - v / ymaks) * (h - MT - mb)  # noqa: E731
    deler = []
    for i in range(int(round(ymaks / steg)) + 1):
        v = i * steg
        deler.append(f'<line x1="{ML}" x2="{B - MR}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e6e5e2"/>'
                     f'<text x="{ML - 6}" y="{y(v) + 4:.1f}" text-anchor="end" fill="{TEKST}">{v:g}</text>')
    deler.append(f'<text transform="translate(14 {(MT + h - mb) / 2:.0f}) rotate(-90)" text-anchor="middle" '
                 f'fill="{TEKST}">{escape(ytekst)}</text>')
    return deler, y


def _forklaring(elementer, x0=ML + 8, ypos=14):
    """Tegnforklaring på én linje øverst: (navn, farge, type) med type «linje», «stiplet» eller «boks»."""
    deler, x = [], x0
    for navn, farge, typ in elementer:
        if typ == "boks":
            deler.append(f'<rect x="{x}" y="{ypos - 8}" width="14" height="9" fill="{farge}"/>')
        else:
            strek = ' stroke-dasharray="5 4"' if typ == "stiplet" else ""
            deler.append(f'<line x1="{x}" x2="{x + 18}" y1="{ypos - 4}" y2="{ypos - 4}" stroke="{farge}" '
                         f'stroke-width="2.5"{strek}/>')
        deler.append(f'<text x="{x + 24}" y="{ypos}" fill="{TEKST}">{escape(navn)}</text>')
        x += 24 + 7 * len(navn) + 22
    return deler


def svg_ukepris(serier, baand, h=330, undertittel=""):
    """Ukespris gjennom året. serier: [(navn, verdier (52), farge, bredde, stiplet)]; baand: [(nedre, øvre, farge)]."""
    alle = [v for _, s, *_ in serier for v in s] + [v for lo, hi, _ in baand for v in hi]
    ymaks, steg = _akse(max(v for v in alle if v == v))
    deler, y = _ramme(h, ymaks, steg, "øre/kWh (ukesnitt)")
    x = lambda i: ML + i / 51 * (B - ML - MR)  # noqa: E731
    for uke, mnd in zip([0, 9, 17, 26, 35, 43], ["jan", "mar", "mai", "jul", "sep", "nov"]):
        deler.append(f'<text x="{x(uke):.1f}" y="{h - MB + 18}" text-anchor="middle" fill="{TEKST}">{mnd}</text>')
    for lo, hi, farge in baand:
        pkt = [f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(hi)] + \
              [f"{x(i):.1f},{y(v):.1f}" for i, v in reversed(list(enumerate(lo)))]
        deler.append(f'<polygon points="{" ".join(pkt)}" fill="{farge}" fill-opacity="0.15" stroke="none"/>')
    for navn, s, farge, bredde, stiplet in serier:
        pkt = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(s) if v == v)
        strek = ' stroke-dasharray="5 4"' if stiplet else ""
        deler.append(f'<polyline points="{pkt}" fill="none" stroke="{farge}" stroke-width="{bredde}"{strek} '
                     f'stroke-linejoin="round"><title>{escape(navn)}</title></polyline>')
    deler.append(f'<line x1="{ML}" x2="{B - MR}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{TEKST}"/>')
    deler += _forklaring([(n, f, "stiplet" if st else "linje") for n, _, f, _, st in serier])
    if undertittel:
        deler.append(f'<text x="{B - MR}" y="14" text-anchor="end" fill="{TEKST}" font-size="11">'
                     f'{escape(undertittel)}</text>')
    return _svg(h, deler, "Strømprisen gjennom året")


def svg_vaeraar(aar, serier, h=280, xtekst=""):
    """Søyler per værår. aar: liste med år; serier: [(navn, verdier, farge)] (én eller to)."""
    mb = MB + 14 if xtekst else MB
    ymaks, steg = _akse(max(v for _, s, _ in serier for v in s if v == v))
    deler, y = _ramme(h, ymaks, steg, "øre/kWh (årssnitt)", mb)
    n, m = len(aar), len(serier)
    gb = (B - ML - MR) / n
    sb = gb * (0.4 if m == 2 else 0.7)
    for j, (navn, s, farge) in enumerate(serier):
        for i, (a, v) in enumerate(zip(aar, s)):
            if v != v:
                continue
            x0 = ML + i * gb + (gb - m * sb) / 2 + j * sb
            deler.append(f'<rect x="{x0:.1f}" y="{y(v):.1f}" width="{sb:.1f}" height="{y(0) - y(v):.1f}" '
                         f'fill="{farge}"><title>{a}: {v:.0f} øre/kWh ({escape(navn.lower())})</title></rect>')
    for i, a in enumerate(aar):
        deler.append(f'<text x="{ML + (i + 0.5) * gb:.1f}" y="{h - mb + 14}" text-anchor="middle" fill="{TEKST}" '
                     f'font-size="10">{str(a)[2:]}</text>')
    deler.append(f'<line x1="{ML}" x2="{B - MR}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{TEKST}"/>')
    if xtekst:
        deler.append(f'<text x="{(ML + B - MR) / 2:.0f}" y="{h - 4}" text-anchor="middle" fill="{TEKST}" '
                     f'font-size="11">{escape(xtekst)}</text>')
    if m == 2:
        deler += _forklaring([(nv, f, "boks") for nv, _, f in serier])
    return _svg(h, deler, "Strømprisen i hvert værår")


def typisk_aar(tab, omr):
    """Værået med pris nærmest medianen uten utbygging."""
    p = tab.set_index("værår")[kolonne(omr)]
    return int((p - p.median()).abs().idxmin())


_LITEN = "font-size:0.92em"
OM = ui.div(
    ui.h6("Hva prisene er"),
    ui.p("Prisene er spotprisen i strømmarkedet (engrosprisen), som snitt over året. Strømregningen har mer i seg: "
         "nettleie (ca. 30–35 øre/kWh for husholdninger), elavgift (7,1 øre/kWh i 2026), Enova-avgift (1 øre/kWh) og "
         "25 % moms (ikke i Nordland, Troms og Finnmark). Husholdninger med Norgespris betaler en fast pris på 40 øre/kWh "
         "uten moms i 2026, uansett spotpris; staten dekker forskjellen. Bedrifter og kommuner betaler spotpris eller "
         "det de har avtalt. Kronekursen er satt fast til 11,5 kr per euro.", style=_LITEN),
    ui.h6("Hva modellen gjør"),
    ui.p("Modellen regner ut prisen time for time i de fem prisområdene i Norge og fire i Sverige, med kablene til "
         "nabolandene. Vannkraftprodusentene sparer vann når det er knapt og bruker det når det er mye, ut fra hva de "
         "venter av priser og tilsig. Hver kombinasjon av valg er kjørt for 29 værår (1991–2019) med tilsig, vind, "
         "forbruk og priser i Europa som hører sammen. Systemet ellers er som i dag (2023), med dagens nett. Under "
         "«Kraftsystemet» kan du i stedet velge 2030, med forbruket og produksjonen NVE og Statnett venter da. "
         "Sol og vind følger været i hvert værår; pumpekraft og batterier lagrer strøm fra billige til dyre timer.",
         style=_LITEN),
    ui.p("Det betyr at Norden og Europa er som i dag, også i 2030-valget. NVE og Statnett regner på 2030–2040, med "
         "mer vind og sol, mer nett og et annet Sverige, og får andre prisnivåer. Simulatoren viser derfor først og fremst hvor mye valgene "
         "endrer prisen, ikke hva prisen blir i et bestemt år framover.", style=_LITEN),
    ui.p("En del av forbruket svarer på prisen (industri som skrur ned når strømmen er dyr, elkjeler som bruker mer når "
         "den er billig). Det er justert slik at prisen endres omtrent like mye per TWh som i NVEs analyser: ca. 1 "
         "øre/kWh i Sør-Norge per TWh nytt forbruk eller ny produksjon.", style=_LITEN),
    ui.h6("Hva modellen ikke får med"),
    ui.tags.ul(
        ui.tags.li("Hva utbyggingen koster, og hvem som betaler (nettleie, støtte)."),
        ui.tags.li("Klimaendringer: været er 1991–2019. En test med tilsiget i et klima rundt 2050 (mer om vinteren, "
                   "mindre om sommeren, ca. 5 % mer i året) ga ca. 8 øre/kWh lavere pris med normale priser, men like "
                   "mye knapphet når de to tørreste årene kommer rett etter hverandre."),
        ui.tags.li("Om det er plass i strømnettet: nytt forbruk står ofte i kø hos Statnett og nettselskapene."),
        ui.tags.li("At Europa også endrer seg over tid: prisnivået er satt i scenarioet, og Europa svarer bare litt på "
                   "norsk handel."),
        ui.tags.li("Forsyningssikkerhet bare delvis: «De verste timene» viser knapphetspriser, fylling og margin, men "
                   "ett år om gangen; tørre år på rad er bare regnet for noen valg. Uten reserver og feil på kraftverk og linjer, og uten "
                   "om nettet lokalt tåler mer forbruk."),
        ui.tags.li("Pumpekraft og batterier: hvordan de kjøres, er forenklet (pumpekraften pumper bare når det er "
                   "overskudd; batteriene lader under snittprisen det siste døgnet). Vannverdiene tar ikke hensyn til dem."),
        ui.tags.li("Mengder utenom 10 og 20 TWh, spillvarme, elektrifisering, vannkraft, lagring og noen kombinasjoner med Europa er "
                   "satt sammen av nærliggende kjøringer. En kontroll viste at det stort sett gir under 1 EUR/MWh feil, "
                   "men mye mer i Midt- og Nord-Norge når det nesten er for lite kraft der (appen sier fra)."),
        ui.tags.li("Tørre år er det mest usikre: hvor dyre de blir, avhenger av hvordan magasinene tømmes."),
        style=_LITEN,
    ),
    ui.p(ui.HTML(f'Hovedfunnene: <a href="{OPPSUMMERING}" target="_blank">oppsummeringen</a>. '
                 'Data: NVE (FRAM, CC BY 4.0), ENTSO-E og SSB. Koden og notatene er åpne (MIT-lisens): '
                 '<a href="https://github.com/aroyne/KraftsimulatorNorge" target="_blank">'
                 'github.com/aroyne/KraftsimulatorNorge</a>.'), style=_LITEN),
)

PRODUKSJON_VALG = {"ingen": "Ingen", "vind på land i nord": "Vindkraft på land i Midt- og Nord-Norge",
                   "havvind i sør": "Havvind i Sør-Norge", "kjernekraft i Midt-Norge": "Kjernekraft i Midt-Norge",
                   "kjernekraft på Østlandet": "Kjernekraft på Østlandet",
                   "solceller på tak": "Solceller på tak i hele landet"}
INDUSTRI_VALG = {"ingen": "Ingen", "i nord": "Industri i Midt- og Nord-Norge", "i sør": "Industri i Øst- og Sør-Norge",
                 "datasenter i nord": "Datasentre i Midt- og Nord-Norge",
                 "datasenter i sør": "Datasentre i Øst- og Sør-Norge"}
NETT_VALG = {"nei": "Nei, dagens nett", "nord–sør": "Sterkere nett mellom nord og sør",
             "kabel": "Ny kabel til utlandet for den nye kraften", "ja": "Begge deler"}

APP_URL = "https://aroyne.github.io/KraftsimulatorNorge/apper/simulator/"
# Lenker med valgene satt: ?scenario=krise&industri=i+nord&industri_twh=20 (input-navn = verdi; det som ikke står i
# lenken, får standardverdien). (valgene, standard) for hver radioknapp og liste; avkrysningsboksene er «1» eller «0».
LENKE_VALG = {"system": (SYSTEM, "i dag"), "scenario": (SCENARIOER, "normal"), "europa": (EUROPA, "som i dag"),
              "produksjon": (PRODUKSJON_VALG, "ingen"), "produksjon_twh": (MENGDER, "10"),
              "industri": (INDUSTRI_VALG, "ingen"), "industri_twh": (MENGDER, "10"), "elbiler": (ELBILER, "0"),
              "lading": (LADING, "kveld"), "bygg": (BYGG, "0"), "opprusting": (OPPRUSTING, "0"),
              "effekt": (EFFEKT_VALG, "0"), "pumpe": (GW_VALG, "0"), "batteri": (GW_VALG, "0"),
              "nett": (NETT_VALG, "nei"), "omraade": (OMRAADER, "Norge"), "vaer": (VAER, "alle")}
LENKE_BOKSER = ["kjernevarme", "spillvarme"]


LENKE_JS = """
(function () {
  function send() {
    var s = window.location.search;
    try { if (window.parent !== window && window.parent.location.search) { s = window.parent.location.search; } }
    catch (e) {}
    Shiny.setInputValue('url_lenke', s || '?', {priority: 'event'});
  }
  var sendt = false;
  function en() { if (!sendt) { sendt = true; send(); } }
  $(document).on('shiny:sessioninitialized', en);
  // Hvis økten alt er i gang når skriptet kjører, sendes adressen litt senere
  if (window.Shiny && Shiny.shinyapp && Shiny.shinyapp.isConnected && Shiny.shinyapp.isConnected()) {
    setTimeout(en, 500);
  }
})();
Shiny.addCustomMessageHandler('lenke', function (m) {
  try {
    var w = window.parent !== window ? window.parent : window;
    w.history.replaceState(null, '', w.location.pathname + m.sok);
  } catch (e) {}
});
"""


def lenke_fra(valg):
    """Adressen til appen med valgene (dict input-navn → verdi) som avviker fra standard."""
    from urllib.parse import urlencode
    q = {k: v for k, v in valg.items() if k in LENKE_VALG and v != LENKE_VALG[k][1]}
    q.update({k: "1" for k in LENKE_BOKSER if valg.get(k)})
    if q.get("produksjon", "ingen") == "ingen":
        q.pop("produksjon_twh", None)
    if q.get("industri", "ingen") == "ingen":
        q.pop("industri_twh", None)
    return APP_URL + ("?" + urlencode(q) if q else "")


app_ui = ui.page_sidebar(
    ui.sidebar(
        *([ui.input_radio_buttons("system", "Kraftsystemet", SYSTEM, selected="i dag"),
           ui.panel_conditional("input.system == '2030'", ui.tags.p(
               "Forbruket øker til ca. 157 TWh (datasentre, sokkelen, Melkøya, transport, industri), men produksjonen "
               "bare litt (vannkraft og sol). Kraftoverskuddet i et normalår faller fra ca. 22 TWh i 2023 til ca. 4 TWh. "
               "Nettet, Sverige og Europa er som i dag.", style="color:#52514e;font-size:0.85em")),
           ui.tags.hr()] if SYSTEM_2030 else [ui.input_radio_buttons("system", None, {"i dag": "i dag"}),
                                               ui.tags.style("#system{display:none}")]),
        ui.input_radio_buttons("scenario", "Prisene i Europa", SCENARIOER, selected="normal"),
        ui.tags.p("Valget gjelder to ting: prisene i Europa det året som regnes (ca. 46, 92 eller 230 øre/kWh i "
                  "snitt), og hva kraftprodusentene venter for neste år. Prisene i år bestemmer prisnivået i Norge. "
                  "Forventningen avgjør hvor mye vann produsentene sparer i magasinene til neste år.",
                  style="color:#52514e;font-size:0.85em"),
        ui.input_radio_buttons("europa", "Hva Europa bygger", EUROPA, selected="som i dag"),
        ui.tags.hr(),
        ui.input_radio_buttons("produksjon", "Ny kraftproduksjon i Norge", PRODUKSJON_VALG),
        ui.input_radio_buttons("produksjon_twh", "TWh/år", MENGDER, selected="10", inline=True),
        ui.panel_conditional("input.produksjon.startsWith('kjernekraft')",
                             ui.input_checkbox("kjernevarme", "Varmen brukes til fjernvarme", False)),
        ui.output_ui("storrelse_prod"),
        ui.input_radio_buttons("industri", "Nytt forbruk i Norge", INDUSTRI_VALG),
        ui.input_radio_buttons("industri_twh", "TWh/år", MENGDER, selected="10", inline=True),
        ui.panel_conditional("input.industri.startsWith('datasenter')",
                             ui.input_checkbox("spillvarme", "Spillvarmen brukes til fjernvarme", False)),
        ui.output_ui("storrelse_ind"),
        ui.tags.hr(),
        ui.input_radio_buttons("elbiler", "Flere elbiler og elektrisk veitransport", ELBILER, selected="0", inline=True),
        ui.panel_conditional("input.elbiler != '0'",
                             ui.input_radio_buttons("lading", None, LADING, selected="kveld")),
        ui.input_radio_buttons("bygg", "Bedre bygg: etterisolering og varmepumper", BYGG, selected="0", inline=True),
        ui.output_ui("storrelse_elektrifisering"),
        ui.tags.hr(),
        ui.input_radio_buttons("opprusting", "Opprusting av vannkraftverkene (mer vann til strøm)", OPPRUSTING,
                               selected="0", inline=True),
        ui.input_radio_buttons("effekt", "Større turbiner i vannkraften (samme vann)", EFFEKT_VALG, selected="0",
                               inline=True),
        ui.input_radio_buttons("pumpe", "Pumpekraft på Sørlandet", GW_VALG, selected="0", inline=True),
        ui.input_radio_buttons("batteri", "Batterier (2 timer)", GW_VALG, selected="0", inline=True),
        ui.output_ui("storrelse_mer"),
        ui.tags.hr(),
        ui.input_radio_buttons("nett", "Bygges det nytt strømnett samtidig?", NETT_VALG),
        ui.tags.hr(),
        ui.input_select("omraade", "Hvor bor du?", OMRAADER, selected="Norge"),
        ui.input_radio_buttons("vaer", "Været", VAER, selected="alle"),
        ui.output_ui("lenke"),
        ui.tags.script(ui.HTML(LENKE_JS)),
        ui.tags.p("1 TWh er 1 milliard kWh. 10 TWh er omtrent 7 % av forbruket i Norge, eller strømmen til ca. "
                  "680 000 husholdninger (14 700 kWh i året, SSB 2024).",
                  style="color:#52514e;font-size:0.85em"),
        width=330,
    ),
    ui.p(ui.HTML(f'Hva er de viktigste funnene? <a href="{OPPSUMMERING}" target="_blank">Les oppsummeringen</a> '
                 '(én side, for politikere og andre som skal ta stilling til industri, kraft og nett).'),
         style="margin-bottom:0;font-size:0.95em"),
    ui.output_ui("tall"),
    ui.card(ui.card_header("Strømprisen gjennom året"), ui.output_ui("figur_aar")),
    ui.card(ui.card_header("Strømprisen i hvert værår"), ui.output_ui("figur_vaeraar")),
    ui.card(ui.card_header("Hvorfor blir det slik?"), ui.output_ui("forklaring")),
    ui.card(ui.card_header("De verste timene: er det nok strøm?"), ui.output_ui("verste_timer"),
            ui.h6("Tørre år på rad", style="margin-top:1em"), ui.output_ui("torre_aar")),
    ui.accordion(ui.accordion_panel("Om simulatoren, og hva prisen betyr for strømregningen", OM), open=False),
    ui.tags.p(
        "Modellresultater, ikke prognoser. Prisene er engrospriser (uten nettleie, avgifter og påslag), regnet om med "
        f"{KURS:g} kr per euro. Grunnlag: NVE (FRAM), ENTSO-E og SSB. Første utkast.",
        style="color:#9a9893;font-size:0.8em"),
    title="Kraftsimulator for Norge: hva skjer med strømprisen?",
    fillable=False,
)


# Kjente anlegg å sammenligne med (TWh/år). Kilder: Statkraft (Fosen), regjeringen (Sørlige Nordsjø II),
# melding om kjernekraftverk i Taftøy næringspark (Aure og Heim), Equinor (Melkøya), NVE (datasentre 2025).
def storrelse_tekst(hva, twh):
    def ganger(x):
        return f"{x:.0f}" if x >= 2.5 else f"{x:.1f}".replace(".", ",")
    if hva == "vind på land i nord":
        return f"Som {ganger(twh / 3.5)} vindkraftverk på størrelse med Fosen Vind (1057 MW, ca. 3,5 TWh/år)."
    if hva == "havvind i sør":
        return (f"Som {ganger(twh / 7)} ganger første del av Sørlige Nordsjø II (1500 MW, ca. 7 TWh/år), "
                f"ca. {f'{twh / 8.76 / 0.55:.1f}'.replace('.', ',')} GW havvind.")
    if hva.startswith("kjernekraft"):
        return (f"Ca. {f'{twh / 7.9:.1f}'.replace('.', ',')} GW: {twh / 2.4:.0f} små modulære reaktorer (SMR) på 300 MW, "
                f"eller {ganger(twh / 12.5)} ganger kraftverket som utredes i Aure og Heim (inntil 1500 MW, ca. 12,5 TWh/år).")
    if hva == "solceller på tak":
        gw = twh * SOL_GW_PER_TWH
        return (f"Ca. {f'{gw:.1f}'.replace('.', ',')} GW solcellepaneler, {ganger(gw / 0.9)} ganger alt som var "
                f"installert i Norge ved utgangen av 2025 (ca. 0,9 GW, 0,35 TWh i 2025). Det er ca. "
                f"{100 * twh / 58:.0f}–{100 * twh / 30:.0f} % av det som teknisk får plass på takene (30–58 TWh/år, "
                "IFE og Multiconsult), men NVE regner med at mye mindre kan bygges i praksis. Regjeringens mål er 8 TWh "
                "sol i 2030; NVE venter 4 TWh i 2030 og 9 TWh i 2040. Mesteparten kommer om sommeren.")
    if hva.startswith("datasenter"):
        return (f"Som {ganger(twh / 3.3)} ganger alle datasentrene i Norge i 2025 (3,3 TWh), eller {ganger(twh / 2)} "
                f"datasentre på 230 MW som det som bygges ved Narvik (ca. 2 TWh/år hver).")
    if hva in ("i nord", "i sør"):
        return (f"Som {ganger(twh / 3.6)} ganger elektrifiseringen av Melkøya (3,6 TWh/år), eller {ganger(twh / 6.5)} "
                f"ganger Hydros aluminiumsverk på Sunndalsøra (ca. 6,5 TWh/år).")
    return ""


SOL_GW_PER_TWH = 1.2  # ca. 850 kWh/år per kW installert i Norge


def mer_tekst(opprusting, effekt, pumpe, batteri):
    gw = lambda mw: f"{mw / 1000:g}".replace(".", ",")  # noqa: E731
    deler = []
    if opprusting:
        deler.append(f"Opprusting og utvidelse (nye løpehjul, større tunneler, nye overføringer) gir {opprusting} TWh mer "
                     "regulerbar vannkraft. Nye løpehjul alene kan gi ca. 1,5 TWh (NVE); fagmiljøer ved NTNU anslår "
                     "10–20 TWh. Siden 2000 har 20 prosjekter gitt ca. 4 TWh.")
    if effekt:
        deler.append(f"{gw(effekt)} GW større turbiner (Norge har ca. 34 GW vannkraft): samme vann, men det kan "
                     "brukes i færre og dyrere timer.")
    if pumpe:
        deler.append(f"{gw(pumpe)} GW pumpekraft pumper vann opp i magasinet når strømmen er billig, og kjører det ned "
                     "igjen når den er dyr; ca. 25 % går tapt. Norge har ca. 1,4 GW pumpekraft (største: Saurdal, "
                     "640 MW). Sira-Kvina søkte i 2008 om å utvide Tonstad med 960 MW pumpekraft.")
    if batteri:
        deler.append(f"{gw(batteri)} GW batterier som kan levere i 2 timer ({gw(2 * batteri)} GWh), som ca. "
                     f"{2 * batteri / 0.075 / 1000:.0f} 000 elbilbatterier. De lades i billige timer og leverer i dyre.")
    return " ".join(deler)


def elektrifisering_tekst(elbiler, lading, bygg):
    deler = []
    if elbiler:
        topp = f"{TOPP_GW[lading][elbiler]:.1f}".replace(".", ",")
        deler.append("Veitransporten brukte 3,3 TWh strøm i 2025, og 32 % av personbilene var elektriske (SSB). Blir "
                     "resten av personbilene elektriske, trengs ca. 5–7 TWh til, mer i kalde år. "
                     + (f"Lades de om kvelden, øker forbrukstoppen i Norge (22,5 GW i dag) med ca. {topp} GW."
                        if lading == "kveld" else
                        f"Med smart lading om natten øker forbrukstoppen i Norge (22,5 GW i dag) med ca. {topp} GW."
                        + (" Lader mange samtidig om natten, blir natten den nye toppen." if elbiler >= 10 else "")))
    if bygg:
        gw = f"{-TOPP_GW['bygg'][bygg]:.1f}".replace(".", ",")
        deler.append(f"Stortinget har som mål at bygg skal bruke 10 TWh mindre strøm i 2030 enn i 2015. {bygg} TWh "
                     f"mindre, mest om vinteren, senker forbrukstoppen med ca. {gw} GW. Varmepumper sparer minst på de "
                     "kaldeste dagene, fordi de blir mindre effektive i kulde.")
    return " ".join(deler)


# Hva endringen betyr i kroner, og hvem som merker den. Husholdninger: 14 700 kWh/år (SSB 2024). Norgespris: ca.
# 55 % av husholdningenes forbruk (Elhub, februar 2026) av ca. 40 TWh (2024, med hytter og lading hjemme), dvs. ca.
# 22 TWh; staten dekker forskjellen mellom spotprisen og 40 øre/kWh (uten moms).
HUSHOLDNING_KWH = 14_700
NORGESPRIS_TWH = 22


def usikker_kombinasjon(prod, ind, ind_twh, nett, tillegg):
    """Kombinasjoner der det å legge sammen kjøringer gir dårlige tall (se notater/kontroll_tilnaerming.md): mye nytt
    forbruk i nord uten nett nord–sør, og i tillegg elektrifisering."""
    nord = ind.endswith("i nord") and ind_twh >= 10 and nett in ("nei", "kabel")
    if not nord or not any(t[0] in ELEKTRIFISERING_NAVN for t in tillegg):
        return False
    elek = nord_eksakt(prod, ind, ind_twh, nett, tillegg)  # regnet nøyaktig, hvis delene finnes
    return elek is None or velg_beregnet("aar", "normal", elek[0], ELEKTRIFISERING_BEREGNET[0], ind.replace(
        "datasenter ", ""), 10, "nei") is None


def kroner_tekst(med, uten, omr):
    d_omr = (med[kolonne(omr)].median() - uten[kolonne(omr)].median()) * ORE  # øre/kWh
    d_norge = (med[kolonne("Norge")].median() - uten[kolonne("Norge")].median()) * ORE
    mer = "mer" if d_omr >= 0 else "mindre"
    hus = abs(d_omr) * HUSHOLDNING_KWH / 100
    bedrift = abs(d_omr) * 1e6 / 100
    stat = f"{abs(d_norge) * NORGESPRIS_TWH / 100:.1f}".replace(".", ",")  # TWh × øre/kWh → milliarder kr
    tall = lambda x: f"{x:,.0f}".replace(",", " ")  # noqa: E731
    return (f"Hva betyr det i kroner? Spotprisen {STED[omr]} endres med ca. {d_omr:+.0f} øre/kWh i et vanlig år. "
            f"For en husholdning som bruker 14 700 kWh i året (snittet, SSB), er det ca. {tall(round(hus, -2))} kr {mer} i året "
            f"uten moms. Men husholdninger med Norgespris (over halvparten av forbruket) betaler fast pris, så for dem "
            f"merker staten endringen i stedet: ca. {stat} milliarder kroner {mer} i året for hele landet. "
            f"Bedrifter og kommuner betaler spotpris eller det de har avtalt: en bedrift som bruker 1 GWh i året, "
            f"betaler ca. {tall(round(bedrift, -3))} kr {mer}.")


NETTKO = ui.p(ui.HTML(
    "Nytt forbruk må også få plass i strømnettet, og det er ofte den største begrensningen lokalt. Statnett hadde "
    "reservert ca. 7 800 MW til nytt forbruk i 2026, mange prosjekter står i kø, og nord for Svartisen er nye "
    "reservasjoner til industri satt på pause. Spør det lokale nettselskapet, og se "
    '<a href="https://www.statnett.no/om-statnett/nyheter-og-pressemeldinger/nyhetsarkiv-2025/storre-apenhet-om-'
    'reservert-nettkapasitet-og-hvem-som-star-i-ko/" target="_blank">Statnetts oversikt over reservert kapasitet og kø</a>.'))


def server(input, output, session):
    lenke_lest = reactive.value(False)

    @reactive.effect
    @reactive.event(input.url_lenke)
    def _valg_fra_lenken():
        """Setter valgene fra adressen (?scenario=krise&industri=i+nord ...), én gang når appen starter. I Shinylive
        kjører appen i en ramme, så adressen leses fra siden rundt (skriptet LENKE_JS)."""
        from urllib.parse import parse_qs
        q = {k: v[0] for k, v in parse_qs((input.url_lenke() or "").lstrip("?")).items()}
        for k, v in q.items():
            if k in LENKE_VALG and v in LENKE_VALG[k][0]:
                if k == "omraade":
                    ui.update_select(k, selected=v)
                else:
                    ui.update_radio_buttons(k, selected=v)
            elif k in LENKE_BOKSER:
                ui.update_checkbox(k, value=v in ("1", "ja", "true"))
        lenke_lest.set(True)

    @reactive.calc
    def lenke_url():
        return lenke_fra({k: input[k]() for k in LENKE_VALG} | {k: input[k]() for k in LENKE_BOKSER})

    @reactive.effect
    async def _adressefelt():
        """Adressefeltet viser valgene, så adressen kan kopieres (etter at valgene fra lenken er satt)."""
        url = lenke_url()
        if lenke_lest.get():
            await session.send_custom_message("lenke", {"sok": url[len(APP_URL):]})

    @render.ui
    def lenke():
        url = lenke_url()
        return ui.div(
            ui.tags.label("Lenke til disse valgene", style="font-size:0.9em;margin-bottom:0.2em"),
            ui.tags.input(type="text", value=url, readonly=True, onclick="this.select()",
                          style="width:100%;font-size:0.8em;padding:3px;border:1px solid #ccc;border-radius:4px"),
            ui.HTML(f'<a href="{escape(url)}" target="_blank" style="font-size:0.8em">Åpne i ny fane</a>'),
            style="margin-bottom:0.8em")

    @render.ui
    def storrelse_elektrifisering():
        t = elektrifisering_tekst(int(input.elbiler()), input.lading(), int(input.bygg()))
        return ui.tags.p(t, style="color:#52514e;font-size:0.85em;margin-top:-0.5em") if t else ""

    @render.ui
    def storrelse_mer():
        t = mer_tekst(int(input.opprusting()), int(input.effekt()), int(input.pumpe()), int(input.batteri()))
        return ui.tags.p(t, style="color:#52514e;font-size:0.85em;margin-top:-0.5em") if t else ""

    @render.ui
    def storrelse_prod():
        p = input.produksjon()
        return "" if p == "ingen" else ui.tags.p(storrelse_tekst(p, int(input.produksjon_twh())),
                                                  style="color:#52514e;font-size:0.85em;margin-top:-0.5em")

    @render.ui
    def storrelse_ind():
        i = input.industri()
        return "" if i == "ingen" else ui.tags.p(storrelse_tekst(i, int(input.industri_twh())),
                                                  style="color:#52514e;font-size:0.85em;margin-top:-0.5em")

    @reactive.calc
    def valg():
        prod, ind = input.produksjon(), input.industri()
        it = 0 if ind == "ingen" else int(input.industri_twh())
        pt = 0 if prod == "ingen" else int(input.produksjon_twh())
        return (scen_nokkel(input.scenario(), input.system()), prod, pt, ind, it, input.nett(),
                varmetillegg(prod, pt, ind, it, input.spillvarme(), input.kjernevarme())
                + elektrifiseringstillegg(int(input.elbiler()), int(input.bygg()))
                + mertillegg(int(input.opprusting()), int(input.effekt()), int(input.pumpe()), int(input.batteri())),
                input.europa())

    @reactive.calc
    def aar_med():
        return velg("aar", *valg())

    @reactive.calc
    def aar_uten():
        return velg("aar", valg()[0], "ingen", 0, "ingen", 0, europa=input.europa())

    @reactive.calc
    def utbygd():
        v = valg()
        return v[1] != "ingen" or v[3] != "ingen" or v[5] != "nei" or bool(v[6])

    @reactive.calc
    def vaeraar():
        """Værår som vises: None for alle, ellers ett år."""
        v = input.vaer()
        if v == "alle":
            return None
        if v == "tort":
            return TORT
        if v == "vaatt":
            return VAATT
        return typisk_aar(aar_uten(), input.omraade())

    def snitt(tab, omr):
        p = tab[kolonne(omr)]
        aar = vaeraar()
        return float(p.median() if aar is None else tab.set_index("værår").loc[aar, kolonne(omr)]) * ORE

    @render.ui
    def tall():
        med, uten = aar_med(), aar_uten()
        if med.empty:
            if input.system() == "2030":
                return ui.div(ui.tags.p(IKKE_2030, style=f"color:{ROED}"))
            return ui.div(ui.tags.p("Denne kombinasjonen er ikke beregnet ennå.", style=f"color:{ROED}"))
        omr = input.omraade()
        p_med, p_uten = snitt(med, omr), snitt(uten, omr)
        endring = p_med - p_uten
        hvor = "hele Norge" if omr == "Norge" else OMRAADER[omr]
        aar = vaeraar()
        naar = "i et vanlig år (median over værårene)" if aar is None else f"i værået {aar}"
        kort = [ui.value_box(f"Strømpris, {hvor}", f"{p_med:.0f} øre/kWh", naar)]
        if utbygd():
            tegn = "+" if endring >= 0 else "−"
            kort.append(ui.value_box("Endring fra 2030 uten valgene" if input.system() == "2030" else "Endring fra i dag",
                                     f"{tegn}{abs(endring):.0f} øre/kWh",
                                     f"{100 * endring / p_uten:+.0f} % (uten utbyggingen: {p_uten:.0f} øre/kWh)"))
        elif input.system() == "2030":
            idag = velg("aar", grunnscenario(valg()[0]), "ingen", 0, "ingen", 0, europa=input.europa())
            if not idag.empty:
                d = p_uten - snitt(idag, omr)
                kort.append(ui.value_box("Endring fra dagens system", f"{'+' if d >= 0 else '−'}{abs(d):.0f} øre/kWh",
                                         f"{100 * d / snitt(idag, omr):+.0f} % (i dag: {snitt(idag, omr):.0f} øre/kWh)"))
        eks = med["Nettoeksport Norge (TWh)"]
        e = float(eks.median() if aar is None else med.set_index("værår").loc[aar, "Nettoeksport Norge (TWh)"])
        kort.append(ui.value_box("Norge eksporterer", f"{e:.0f} TWh", "netto i året"))
        return ui.layout_columns(*kort)

    @render.ui
    def figur_aar():
        k = ukekolonne(input.omraade())
        u_med = velg("uker", *valg())
        u_uten = velg("uker", valg()[0], "ingen", 0, "ingen", 0, europa=input.europa())
        if u_med.empty:
            return ui.p("")
        aar = vaeraar()
        serier, baand = [], []
        for df, farge, navn, bredde in [(u_uten, GRAA, "Uten utbyggingen", 1.8), (u_med, BLAA, "Med utbyggingen", 2.6)]:
            if not utbygd() and farge == BLAA:
                continue
            if aar is None:
                q = df.groupby("uke")[k].quantile([0.1, 0.5, 0.9]).unstack() * ORE
                baand.append((q[0.1].tolist(), q[0.9].tolist(), farge))
                serier.append((navn, q[0.5].tolist(), farge, bredde, False))
            else:
                serier.append((navn, (df[df["værår"] == aar].set_index("uke")[k] * ORE).tolist(), farge, bredde, False))
        kont = u_uten.groupby("uke")["pris kontinent"].median() if aar is None else \
            u_uten[u_uten["værår"] == aar].set_index("uke")["pris kontinent"]
        serier.append(("Europa (Tyskland, Danmark …)", (kont * ORE).tolist(), GRAA, 1.2, True))
        return svg_ukepris(serier, baand, undertittel="Median over værårene; skyggen viser 8 av 10 år"
                           if aar is None else f"Værår {aar}")

    @render.ui
    def figur_vaeraar():
        k = kolonne(input.omraade())
        med, uten = aar_med(), aar_uten()
        if med.empty:
            return ui.p("")
        p_uten = uten.set_index("værår")[k] * ORE
        p_med = med.set_index("værår")[k] * ORE
        if not TILSIG.empty:
            p_uten = p_uten.reindex(TILSIG.reindex(p_uten.index).sort_values().index)
        serier = [("Uten utbyggingen", p_uten.tolist(), GRAA), ("Med utbyggingen", p_med.reindex(p_uten.index).tolist(), BLAA)] \
            if utbygd() else [("Pris", p_uten.tolist(), BLAA)]
        return svg_vaeraar(list(p_uten.index), serier,
                           xtekst="Værår, fra det tørreste (lite nedbør og snø) til det våteste" if not TILSIG.empty else "")

    @render.ui
    def verste_timer():
        s, prod, pt, ind, it, nett, tillegg, europa = valg()
        if s.endswith(" 2030"):
            return ui.p("De verste timene er ikke regnet for kraftsystemet i 2030 ennå.", style=f"color:{GRAA}")
        if not FORSYNING:
            return ui.p("Beregnes ennå.", style=f"color:{GRAA}")
        fv = forsyning_valg(prod, pt, ind, it, nett, tillegg)
        if fv is None:
            return ui.p("De verste timene er bare regnet for ett valg om gangen (produksjon, industri, elbiler, "
                        "bedre bygg, vannkraft eller lagring). Velg bare ett for å se dem.", style=f"color:{GRAA}")
        valget, n = fv
        med, uten = forsyning_tabell(s, valget, n), forsyning_tabell(s, None, n)
        if med is None or uten is None:
            return ui.p("Ikke beregnet for dette valget.", style=f"color:{GRAA}")
        g = GRUPPE[input.omraade()]
        tekst = [f"Tallene gjelder {GRUPPE_TEKST[g]}, i scenarioet «{s}»"
                 + (" med nytt nett og ny kabel" if n == "ja" else " med dagens nett") + ". «Verste år» er det værået "
                 "som er verst for hvert tall."]
        tekst.append("Norge har mye vannkraft som kan skrus opp, så det er sjelden for lite effekt (kraftverk og "
                     "linjer) i én time. Det som kan bli knapt, er vannet i magasinene. Da stiger prisen lenge før "
                     "noen må kobles ut: høye priser i mange timer og lav fylling er tegnene på at det er trangt.")
        if europa != "som i dag":
            tekst.append("Tallene er regnet med Europa som i dag.")
        if valget is not None and any(t[0] not in ELEKTRIFISERING_NAVN and t[0] not in MER_BEREGNET for t in tillegg):
            tekst.append("Spillvarmen er ikke regnet med her.")
        return ui.div(verste_timer_html(med, uten, g, s),
                      *[ui.tags.p(t, style="margin-top:0.8em;font-size:0.92em") for t in tekst])

    @render.ui
    def torre_aar():
        s, prod, pt, ind, it, nett, tillegg, europa = valg()
        if s.endswith(" 2030") and s != "normal 2030":
            return ui.p("Tørre år på rad er regnet for kraftsystemet i 2030 bare med normale priser.",
                        style=f"color:{GRAA}")
        if not TORRE:
            return ui.p("Beregnes ennå.", style=f"color:{GRAA}")
        if s not in ("normal", "krise", "normal 2030"):
            return ui.p("Tørre år på rad er regnet for scenarioene normal og krise.", style=f"color:{GRAA}")
        fv = forsyning_valg(prod, pt, ind, it, nett, tillegg)
        valget, n = fv if fv is not None else (None, "ja" if nett in ("ja", "nord–sør") else "nei")
        uten, med = torre_tabell(s, valget, n)
        pakke = torre_pakke(s, prod, pt, ind, it, nett, tillegg) if fv is None else None
        if pakke is not None:
            valget, med = "pakke", pakke
            uten = TORRE.get((s, "ingen", 0, "ingen", 0, n))
        uten_dagens = uten is None and n == "ja"
        if uten_dagens:  # ingen utbygging er bare regnet med dagens nett
            uten = TORRE.get((s, "ingen", 0, "ingen", 0, "nei"))
        if uten is None:
            return ui.p("Ikke beregnet.", style=f"color:{GRAA}")
        tekst = ["Ellers regnes hvert værår for seg, med vanlig fylling i magasinene 1. januar. Den største risikoen "
                 "for Norge er likevel at magasinene ikke fylles opp mellom to tørre år. Tabellen viser det andre "
                 "året i hver rekke (pris i Norge og forbruk som ikke blir dekket)"
                 + (", med nytt nett nord–sør." if n == "ja" else ", med dagens nett.")]
        if med is None and (fv is None or valget is not None):
            tekst.append(f"Tørre år på rad er bare regnet for ett valg om gangen: "
                         f"{TORRE_VALG_2030 if s.endswith(' 2030') else TORRE_VALG}. Dette valget er ikke regnet, så "
                         "tabellen viser bare " + ("kraftsystemet i 2030 uten valgene." if s.endswith(" 2030")
                                                   else "dagens system."))
        tekst.append("«Ikke dekket» betyr at det ikke er nok vann eller import, og prisen når taket i modellen. Modellen "
                     "har ikke reservekraft eller ekstra sparing når prisen er svært høy, så tallet viser at det "
                     "trengs tiltak (sparing, rasjonering, reservekraft), ikke hvor mye som faktisk må kobles ut. "
                     "En test med ekstra sparing når prisen er svært høy omtrent halverer tallene, men rekkefølgen "
                     "mellom valgene er den samme.")
        if uten_dagens:
            tekst.append("«Uten utbyggingen» er her med dagens nett.")
        if europa != "som i dag":
            tekst.append("Tallene er regnet med Europa som i dag.")
        return ui.div(torre_html(uten, med), *[ui.tags.p(t, style="margin-top:0.8em;font-size:0.92em") for t in tekst])

    @render.ui
    def forklaring():
        s, prod, pt, ind, it, nett, tillegg, europa = valg()
        med, uten = aar_med(), aar_uten()
        if med.empty:
            return ui.p("")
        tekst = []
        omr = input.omraade()
        p_nord = med[["NO3", "NO4"]].mean(axis=1).median() * ORE
        p_sor = med[["NO1", "NO2", "NO5"]].mean(axis=1).median() * ORE
        if s.endswith(" 2030"):
            idag = velg("aar", grunnscenario(s), "ingen", 0, "ingen", 0, europa=europa)
            if not idag.empty and not uten.empty:
                p0, p1 = idag[kolonne(omr)].median() * ORE, uten[kolonne(omr)].median() * ORE
                e0 = idag["Nettoeksport Norge (TWh)"].median()
                e1 = uten["Nettoeksport Norge (TWh)"].median()
                tekst.append(f"I 2030 bruker Norge ca. 24 TWh mer strøm enn i dag (datasentre, elektrifisering av "
                             "sokkelen og Melkøya, transport og industri), mens produksjonen bare øker ca. 5 TWh "
                             f"(vannkraft, sol og vind i et vanlig år). Uten noen av valgene blir prisen {STED[omr]} "
                             f"ca. {p1:.0f} øre/kWh, mot {p0:.0f} i dagens system, og eksporten faller fra ca. "
                             f"{e0:.0f} til {e1:.0f} TWh. Det mindre overskuddet gjør at nytt forbruk slår mer ut på "
                             "prisen enn i dag.")
        if grunnscenario(s) == "krise":
            tekst.append("Prisene i Europa er høye. Norge selger kraft til Europa, så prisene her blir også høye, men "
                         "lavere enn i Europa fordi vi har mye billig vannkraft. I krisen venter produsentene enda "
                         "høyere priser neste år, så de sparer vann: Norge eksporterer mindre og fyller magasinene.")
        elif grunnscenario(s) == "lav":
            tekst.append("Prisene i Europa er lave. Da blir prisene i Norge også lave. Produsentene venter enda lavere "
                         "priser neste år, så de bruker vannet nå: Norge eksporterer mer og tømmer magasinene mer.")
        else:
            tekst.append("Prisene i Norge følger prisene i Europa, men ligger lavere fordi vi har mye vannkraft.")
        if europa != "som i dag":
            idag = velg("aar", s, prod, pt, ind, it, nett, tillegg)
            if not idag.empty:
                d_ore = (med[kolonne(omr)].median() - idag[kolonne(omr)].median()) * ORE
                retning = "lavere" if d_ore < 0 else "høyere"
                if europa == "mer sol og vind":
                    tekst.append("Med mye mer sol og vind i Europa svinger prisene der mye mer, men snittet er det samme. "
                                 "Norge kan kjøpe billig kraft når det blåser og sola skinner, og spare vannet. Men "
                                 "kablene er fulle når prisene er høye, så det er de billige timene som bestemmer hva "
                                 f"vannet er verdt. Prisen {STED[omr]} blir ca. {abs(d_ore):.0f} øre/kWh {retning} enn "
                                 "om Europa bygger som i dag.")
                else:
                    tekst.append("Med mer jevn produksjon i Europa (f.eks. kjernekraft) svinger prisene der mindre, men "
                                 "snittet er det samme. Da er det mindre å tjene på å kjøpe billig og spare vannet, og "
                                 f"vannet blir mer verdt. Prisen {STED[omr]} blir ca. {abs(d_ore):.0f} øre/kWh "
                                 f"{retning} enn om Europa bygger som i dag.")
        if prod.startswith("kjernekraft"):
            sted = prod.removeprefix("kjernekraft ")
            gw = pt / 7.9  # ca. 90 % brukstid
            tekst.append(f"{pt} TWh kjernekraft {sted} er ca. {f'{gw:.1f}'.replace('.', ',')} GW (en stor reaktor er ca. 1–1,6 GW, en liten "
                         "modulær reaktor ca. 0,3 GW). Den produserer jevnt hele året, unntatt revisjon om sommeren, også når det er "
                         "lite vind og lite vann. " + NETT_TEKST[nett])
        elif prod == "solceller på tak":
            tekst.append(f"{pt} TWh solceller på tak gir mest strøm om sommeren, når vi allerede har mye vann og "
                         "prisen er lav, og nesten ingenting om vinteren. Men vannkraften kan spare vannet om sommeren "
                         "og bruke det om vinteren, så solkraften senker også vinterprisen. Mye sol om sommeren må "
                         "eksporteres, og da er kablene ofte fulle. Med nytt nett kan mer av sommersola eksporteres, og "
                         "virkningen på prisen blir omtrent halvparten. NVE, som regner med nettet i 2030, fant lite "
                         "utslag på årsprisen av 4 TWh mer sol, så tallene her er trolig i overkant. "
                         + NETT_TEKST[nett])
        elif prod != "ingen":
            sted = "i Midt- og Nord-Norge" if "nord" in prod else "i Sør-Norge"
            tekst.append(f"{pt} TWh ny vindkraft {sted} gir mer kraft enn vi bruker. " + NETT_TEKST[nett])
        if ind != "ingen":
            sted = "i Midt- og Nord-Norge" if ind.endswith("i nord") else "i Øst- og Sør-Norge"
            hva = "nye datasentre" if ind.startswith("datasenter") else "ny industri"
            tekst.append(f"{it} TWh {hva} {sted} bruker mer strøm. Da blir det mindre å selge, og prisen stiger, "
                         + ("men nettet sprer økningen over hele landet." if nett in ("ja", "nord–sør")
                            else "mest der industrien ligger, fordi nettet bare kan frakte en del av kraften dit."))
        varmen = tuple(t for t in tillegg if t[0].startswith(("spillvarme", "kjernevarme")))
        if varmen:
            uten_varme = velg("aar", s, prod, pt, ind, it, nett, tuple(t for t in tillegg if t not in varmen),
                              europa)
            if not uten_varme.empty:
                d_ore = (uten_varme[kolonne(omr)].median() - med[kolonne(omr)].median()) * ORE
                fra = " og ".join("datasentrene" if n.startswith("spillvarme") else "kjernekraftverket" for n, _, _ in varmen)
                twh = f"{sum(t for _, t, _ in varmen):.1f}".replace(".", ",")
                tekst.append(f"Spillvarmen fra {fra} brukes til fjernvarme og erstatter ca. {twh} TWh strøm til "
                             f"oppvarming, mest om vinteren. Det senker prisen {STED[omr]} med ca. {d_ore:.0f} øre/kWh. "
                             "Det forutsetter et fjernvarmenett i nærheten med nye kunder, slik at varmen erstatter "
                             "strøm (ikke avfall eller bio, som fjernvarmen ellers bruker)."
                             + (" Et kjernekraftverk som leverer varme, gir litt mindre strøm." if any(
                                 n.startswith("kjernevarme") for n, _, _ in varmen) else ""))
        if (prod != "ingen" and pt not in BEREGNET) or (ind != "ingen" and it not in BEREGNET):
            tekst.append("Mengder utenom 10 og 20 TWh er regnet ut fra kjøringene med 0, 10 og 20 TWh. Det er en "
                         "tilnærming, men god: virkningen er nesten proporsjonal med mengden.")
        mer = tuple(t for t in tillegg if t[0] in MER_BEREGNET)
        if mer:
            uten_mer = velg("aar", s, prod, pt, ind, it, nett, tuple(t for t in tillegg if t not in mer), europa)
            if not uten_mer.empty:
                d_ore = (med[kolonne(omr)].median() - uten_mer[kolonne(omr)].median()) * ORE
                navn = {"opprusting av vannkraft": "opprusting av vannkraften", "mer effekt i vannkraften":
                        "større turbiner", "pumpekraft på Sørlandet": "pumpekraft", "batterier": "batterier"}
                hva = " og ".join(navn[n] for n, _, _ in mer)
                t = f"{hva[0].upper() + hva[1:]} endrer prisen {STED[omr]} med ca. {d_ore:+.0f} øre/kWh i et vanlig år."
                if any(n == "opprusting av vannkraft" for n, _, _ in mer):
                    t += " Opprusting gir mer strøm av det samme vannet, og den kan styres: den virker som ny produksjon."
                if any(n != "opprusting av vannkraft" for n, _, _ in mer):
                    t += (" Større turbiner, pumpekraft og batterier gir ikke mer strøm over året; de flytter den til "
                          "timene der den er mest verdt. Norge har allerede mye vannkraft som kan skrus opp og ned, så "
                          "det endrer årsprisen lite, men det kan gi mer eksport i dyre timer og flere timer med god "
                          "margin (se de verste timene).")
                tekst.append(t)
        elek = tuple(t for t in tillegg if t[0] in ("elbiler i hele landet", "bedre bygg i hele landet"))
        if elek:
            uten_elek = velg("aar", s, prod, pt, ind, it, nett, tuple(t for t in tillegg if t not in elek), europa)
            if not uten_elek.empty:
                d_ore = (med[kolonne(omr)].median() - uten_elek[kolonne(omr)].median()) * ORE
                hva = " og ".join(("flere elbiler" if n.startswith("elbiler") else "bedre bygg") for n, _, _ in elek)
                tekst.append(f"{hva[0].upper() + hva[1:]} endrer prisen {STED[omr]} med ca. {d_ore:+.0f} øre/kWh. "
                             "Over året betyr det mest hvor mye strøm som brukes, ikke når: lading om kvelden og om "
                             "natten gir nesten samme pris i snitt. Men lading om kvelden øker forbrukstoppen, og det kan "
                             "kreve mer nett lokalt. Bedre bygg sparer mest om vinteren, når strømmen er dyrest og "
                             "nettet mest belastet.")
        if prod != "ingen" or ind != "ingen" or elek:
            tekst.append(f"Prisen er nå ca. {p_nord:.0f} øre/kWh i Midt- og Nord-Norge og {p_sor:.0f} øre/kWh i Sør- "
                         "og Vest-Norge (median over værårene).")
        if prod != "ingen" or ind != "ingen":
            annen = velg("aar", s, prod, pt, ind, it, "nei" if nett != "nei" else "ja", tillegg, europa)
            if not annen.empty:
                p_annen = annen[kolonne(omr)].median() * ORE
                hvor = STED[omr]
                tekst.append(f"Nettet betyr mye: {'med dagens nett' if nett != 'nei' else 'med nytt nett og ny kabel'} "
                             f"ville prisen {hvor} vært ca. {p_annen:.0f} øre/kWh i et vanlig år, mot "
                             f"{med[kolonne(omr)].median() * ORE:.0f} med valget ditt.")
        p = med.set_index("værår")[kolonne(omr)] * ORE
        tekst.append(f"Været betyr mye: i et tørt år som {TORT} blir prisen {p[TORT]:.0f} øre/kWh, i et vått år som "
                     f"{VAATT} {p[VAATT]:.0f} øre/kWh. I tørre år er det lite vann i magasinene, og vannet blir "
                     "mer verdt.")
        advarsel = nord_torr_advarsel(ind, it, nett)
        if advarsel:
            tekst.append(ui.p(ui.tags.b("Merk: "), advarsel))
        if usikker_kombinasjon(prod, ind, it, nett, tillegg):
            tekst.append("Merk: dette valget er satt sammen av flere modellkjøringer. Med mye ny industri i Midt- og "
                         "Nord-Norge og uten sterkere nett nord–sør er det nesten for lite kraft i nord, og da øker "
                         "prisen der mye mer enn summen av hver endring. En kontroll med krisepriser viste at prisen i "
                         "Midt-Norge kan bli ca. 100 øre/kWh høyere enn det som vises her. Tallene for Sør- og "
                         "Vest-Norge er gode.")
        utbygd_ = prod != "ingen" or ind != "ingen" or bool(tillegg) or nett != "nei"
        if utbygd_ and not uten.empty:
            tekst.append(kroner_tekst(med, uten, omr))
        if ind != "ingen" or any(t[0].startswith("elbiler") for t in tillegg):
            tekst.append(NETTKO)
        if s.endswith(" 2030"):
            tekst.append("Kraftsystemet i 2030 bygger på NVEs og Statnetts forventninger til forbruk og produksjon. "
                         "Nettet, kablene, Sverige og Europa er som i dag. Tallene viser først og fremst hvor mye "
                         "valgene endrer prisen.")
        else:
            tekst.append("Modellen bygger på dagens kraftsystem (2023). Tallene viser derfor først og fremst hvor mye "
                         "valgene endrer prisen, ikke hva prisen blir i et bestemt år framover.")
        return ui.div(*[ui.p(t) if isinstance(t, str) else t for t in tekst])


app = App(app_ui, server)

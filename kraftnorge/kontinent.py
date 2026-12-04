"""
Prisene hos nabolandene i et værår: samme vær som i Norge (vind, sol og temperatur), slik at et kaldt og
vindstille år også er dyrere på kontinentet.

Metode (per naboland og døgn):
  residuallast RL = forbruk − vind − sol
  faktor = exp(ε · (RL_værår − RL_referanse) / snittforbruk)
  pris_værår = pris_referanse + døgnsnittet av pris_referanse × (faktor − 1)

  - RL_referanse er referanseårets faktiske døgnverdier fra ENTSO-E (data/entsoe/<år>/forbruk.csv og
    produksjon_<land>.csv).
  - RL_værår er det samme, men med vind og sol fra FRAMs værårsprofil (delt på snittet for 1991–2019 og ganget
    med referanseårets snittproduksjon), og forbruket justert med værårets temperaturavvik (som for Norge,
    dempet med inndata.TEMPERATURFOLSOMHET). Det er altså referanseårets eget vær som byttes ut med værårets.
  - ε (prisfølsomheten) er kalibrert på døgndata fra ENTSO-E (kalibrer()): logaritmen av døgnprisen mot
    døgnets residuallast, begge regnet som avvik fra månedssnittet, slik at gass- og CO₂-prisen faller bort.
  - Timeformen i referanseåret beholdes; bare døgnnivået endres. Som standard flyttes alle timene i døgnet med
    samme beløp (MAATE = «tillegg»), slik at forskjellen mellom timene er som i referanseåret.
  - Faktoren normeres slik at snittprisen over værårene 1991–2019 er lik referanseårets per land: prisnivået er da
    snittet over været, og hvert værår ligger over eller under.

Land uten temperaturprofil i FRAM (PL, LT) får bare vind og sol. GB mangler i ENTSO-E og bruker NLs pris
(scenario.ERSTATNING) og dermed NLs faktor.
"""

import numpy as np
import pandas as pd

from kraftnorge import DATA

# ENTSO-E-navn → FRAM-navn
FRAM_NAVN = {"DE-LU": "DEU", "DK1": "DK1", "DK2": "DK2", "NL": "NLD", "PL": "POL", "FI": "FIN", "LT": "LTU"}
ERSTATNING = {"GB": "NL"}
MED_TEMPERATUR = {"DEU", "DK1", "DK2", "NLD", "FIN"}  # har værårsprofil for forbruk i FRAM
KALIBRERINGSAAR = (2019, 2020, 2021, 2023)
MAKS_FAKTOR = 2.0  # døgnfaktoren holdes mellom 1/2 og 2
# Hvordan døgnfaktoren brukes på timeprisene:
#   «tillegg»: alle timene i døgnet flyttes med samme beløp, døgnsnitt × (faktor − 1). Døgnnivået blir det samme
#              som med «faktor», men forskjellen mellom timene i døgnet er referanseårets.
#   «faktor»:  hver time ganges med faktoren. Det forsterker også forskjellen mellom timene i døgnet.
MAATE = "tillegg"
# Skaler døgnsvingningen i FRAMs vind- og solprofiler til den observerte (svingning()).
KALIBRER_SVINGNING = True
# Demp ε slik at døgnsvingningen i prisene i snitt over værårene er som i referanseåret (demping()).
DEMP_EPS = True

_ENTSOE = {}


def _les(aar, fil):
    nok = (aar, fil)
    if nok not in _ENTSOE:
        x = pd.read_csv(DATA / "entsoe" / str(aar) / fil, index_col=0)
        x.index = pd.to_datetime(x.index, utc=True).tz_convert("Etc/GMT-1")
        _ENTSOE[nok] = x
    return _ENTSOE[nok]


def faktisk(land, aar):
    """Faktisk forbruk, vind og sol (MW, time) for et naboland fra ENTSO-E."""
    forbruk = _les(aar, "forbruk.csv")[land]
    prod = _les(aar, f"produksjon_{land}.csv")
    vind = prod[[k for k in prod.columns if k.startswith("Wind") and "(forbruk)" not in k]].sum(axis=1)
    sol = prod[[k for k in prod.columns if k.startswith("Solar") and "(forbruk)" not in k]].sum(axis=1)
    return pd.DataFrame({"forbruk": forbruk, "vind": vind, "sol": sol}).interpolate(limit_direction="both")


def _dogn(x):
    return x.resample("D").mean()


def kalibrer(aar=KALIBRERINGSAAR, land=tuple(FRAM_NAVN)):
    """ε per land: stigningstallet for log(døgnpris) mot døgnets residuallast / årets snittforbruk, begge som avvik
    fra månedssnittet. Returnerer tabell med ε, R² og antall døgn."""
    ut = {}
    for n in land:
        xs, ys = [], []
        for a in aar:
            try:
                f = faktisk(n, a)
                p = _les(a, "priser.csv")[n]
            except (FileNotFoundError, KeyError):
                continue
            dg = _dogn(f)
            rl = (dg["forbruk"] - dg["vind"] - dg["sol"]) / f["forbruk"].mean()
            pd_ = _dogn(p).reindex(rl.index)
            ok = (pd_ > 5) & rl.notna()
            x, y = rl[ok], np.log(pd_[ok])
            mnd = x.index.to_period("M")
            xs.append(x - x.groupby(mnd).transform("mean"))
            ys.append(y - y.groupby(mnd).transform("mean"))
        if not xs:
            continue
        x, y = pd.concat(xs), pd.concat(ys)
        eps = float((x * y).sum() / (x * x).sum())
        r2 = 1 - ((y - eps * x) ** 2).sum() / (y * y).sum()
        ut[n] = {"ε": eps, "R²": float(r2), "døgn": len(x)}
    return pd.DataFrame(ut).T


_EPS = {}


def folsomhet():
    """ε per land fra kalibrer() (før demping), regnet én gang per prosess."""
    if not _EPS:
        _EPS.update(kalibrer()["ε"].to_dict())
    return _EPS


def _cv(p, tid):
    """Døgnsvingningen i en prisserie: standardavviket i døgnprisen, som avvik fra og delt på månedssnittet."""
    x = pd.Series(np.asarray(p, float), index=tid).resample("D").mean()
    m = x.groupby(x.index.month).transform("mean")
    return float(((x - m) / m).std())


_DEMPING = {}
_PROVE = None  # demping som prøves under kalibreringen


def demping(refaar):
    """Demping av ε per land (0,2–1), slik at prisene i værårene i snitt svinger like mye fra døgn til døgn som i
    referanseåret (_cv). Uten demping svinger de mer (Tyskland: 0,40 mot 0,36 i 2023), og mer svingning gir
    merkbart lavere vannverdier i Norge. Lagres i data/entsoe/<refaar>/kontinent_demping.csv."""
    global _PROVE
    if refaar in _DEMPING:
        return _DEMPING[refaar]
    fil = DATA / "entsoe" / str(refaar) / "kontinent_demping.csv"
    if fil.exists():
        _DEMPING[refaar] = pd.read_csv(fil, index_col=0)["demping"]
        return _DEMPING[refaar]
    from kraftnorge.inndata import NORMALPERIODE, _tidsakse
    tid = _tidsakse(refaar)
    ref = _les(refaar, "priser.csv").reindex(tid).interpolate(limit_direction="both")
    land = [n for n in FRAM_NAVN if n in folsomhet()]
    maal = {n: _cv(ref[n].values, tid) for n in land}
    lo, hi = pd.Series(0.2, index=land), pd.Series(1.0, index=land)
    aar = range(NORMALPERIODE[0], NORMALPERIODE[1] + 1)
    for _ in range(7):  # halvering, alle land samtidig
        _PROVE = (lo + hi) / 2
        _NORMERING.clear()
        sim = {n: [] for n in land}
        for a in aar:
            p = _bruk(ref[land], faktor(tid, refaar, a))
            for n in land:
                sim[n].append(_cv(p[n].values, tid))
        for n in land:
            if np.mean(sim[n]) > maal[n]:
                hi[n] = _PROVE[n]
            else:
                lo[n] = _PROVE[n]
    _PROVE = None
    _NORMERING.clear()
    ut = ((lo + hi) / 2).rename("demping")
    ut.to_frame().assign(cv_referanse=pd.Series(maal)).to_csv(fil, float_format="%.3f")
    _DEMPING[refaar] = ut
    return ut


def _fram_vind_sol(f, refaar, vaeraar, tid):
    """Vind og sol (relativ profil, snitt 1 over normalperioden) for et værår, time for time på «tid».
    Vind er land og hav vektet med FRAM-kapasiteten i referanseåret."""
    from kraftnorge import inndata as inn
    vind = inn._vaerprofil("db10_wind/Wind.Generators.profiles.h5",
                           [f"{f}_wind_onshore_stock_profile", f"{f}_wind_offshore_stock_profile"], vaeraar, tid)
    kap = inn._fram("db10_wind/Wind.Generators.capacity.xlsx").set_index("ID")
    k = inn._kolonne(kap, refaar)
    w = np.array([kap.at[f"{f}_wind_onshore_stock_capacity", k], kap.at[f"{f}_wind_offshore_stock_capacity", k]])
    w = np.where(np.isfinite(vind.values).all(axis=0), w, 0.0)
    sol = inn._vaerprofil("db20_solar/Solar.Generators.profiles.h5", [f"{f}_solar_stock_profile"], vaeraar, tid)
    return np.nan_to_num(vind.values) @ w / w.sum(), sol.values[:, 0]


def _dognavvik_sd(x, tid):
    """Standardavviket i døgnsnittet av x, regnet som avvik fra månedssnittet og delt på årssnittet."""
    dg = pd.Series(np.asarray(x, float), index=tid).resample("D").mean()
    return float((dg - dg.groupby(dg.index.month).transform("mean")).std() / dg.mean())


def _demp(x, s, tid):
    """Skalerer avviket i døgnsnittet fra månedssnittet med s (timeformen innen døgnet beholdes som tillegg)."""
    x = pd.Series(np.asarray(x, float), index=tid)
    dg = x.groupby(np.arange(len(tid)) // 24).transform("mean")
    mnd = dg.groupby(tid.month).transform("mean")
    return (x + (s - 1.0) * (dg - mnd)).values


_SVINGNING = {}


def svingning(aar=KALIBRERINGSAAR):
    """Forholdet mellom observert døgnsvingning (ENTSO-E, kalibreringsårene) og døgnsvingningen i FRAMs
    værårsprofiler (1991–2019), per land, for vind og sol. FRAMs profiler for én region svinger mer fra døgn til
    døgn enn den samlede produksjonen i et land (f.eks. ca. 20 % mer for vind i Tyskland), og det gir
    kontinentpriser som svinger for mye. Returnerer tabell (land × {vind, sol})."""
    if not _SVINGNING:
        from kraftnorge.inndata import NORMALPERIODE, _tidsakse
        tid = _tidsakse(2023)
        for n, f in FRAM_NAVN.items():
            obs = {"vind": [], "sol": []}
            for a in aar:
                try:
                    fa = faktisk(n, a)
                except (FileNotFoundError, KeyError):
                    continue
                for t in obs:
                    if fa[t].mean() > 1.0:
                        obs[t].append(_dognavvik_sd(fa[t].values, fa.index))
            fr = {"vind": [], "sol": []}
            for a in range(NORMALPERIODE[0], NORMALPERIODE[1] + 1):
                v, sl = _fram_vind_sol(f, 2023, a, tid)
                fr["vind"].append(_dognavvik_sd(v, tid))
                fr["sol"].append(_dognavvik_sd(sl, tid))
            _SVINGNING[n] = {t: (np.mean(obs[t]) / np.mean(fr[t]) if obs[t] else 1.0) for t in obs}
    return pd.DataFrame(_SVINGNING).T


def _raa_faktor(tid, refaar, vaeraar):
    """Døgnfaktor før normering: exp(ε · ΔRL / snittforbruk), holdt mellom 1/MAKS_FAKTOR og MAKS_FAKTOR."""
    from kraftnorge import inndata as inn
    eps = dict(folsomhet())
    if _PROVE is not None:
        eps = {n: e * _PROVE.get(n, 1.0) for n, e in eps.items()}
    elif DEMP_EPS:
        dm = demping(refaar)
        eps = {n: e * dm.get(n, 1.0) for n, e in eps.items()}
    sv = svingning() if KALIBRER_SVINGNING else None
    ut = {}
    for n, f in FRAM_NAVN.items():
        if n not in eps:
            continue
        fa = inn.paa_tidsakse(faktisk(n, refaar), tid)
        vind, sol = _fram_vind_sol(f, refaar, vaeraar, tid)
        if sv is not None:
            vind, sol = _demp(vind, sv.at[n, "vind"], tid), _demp(sol, sv.at[n, "sol"], tid)
        vind_v, sol_v = vind * fa["vind"].mean(), sol * fa["sol"].mean()
        forbruk_v = fa["forbruk"].values.copy()
        if f in MED_TEMPERATUR:
            avvik = inn._vaeravvik("db50_demand/Demand.Consumers.profiles.weatheryears.h5",
                                   [f"{f}_consumption_profile"], vaeraar, tid).values[:, 0]
            forbruk_v = forbruk_v * (1 + inn.TEMPERATURFOLSOMHET * (avvik - 1))
        d_rl = pd.Series((forbruk_v - vind_v - sol_v) - (fa["forbruk"] - fa["vind"] - fa["sol"]).values, index=tid)
        d_rl = d_rl.groupby(np.arange(len(tid)) // 24).transform("mean")  # døgnsnitt
        ut[n] = np.clip(np.exp(eps[n] * d_rl / fa["forbruk"].mean()), 1 / MAKS_FAKTOR, MAKS_FAKTOR)
    return pd.DataFrame(ut, index=tid)


_NORMERING = {}


def normering(tid, refaar):
    """Snittet av den rå faktoren over normalperioden, per land, vektet med referanseårets timepris. Med
    normeringen er snittprisen over værårene lik referanseårets (og dermed scenarioets prisnivå).

    Uten vekting faller prisene likevel: de dyreste døgnene i referanseåret var gjerne vindstille, og når de
    byttes ut med tilfeldig vær, blir de billigere (i 2023 ga det 9 % lavere snittpris i Tyskland)."""
    from kraftnorge.inndata import NORMALPERIODE
    nok = (refaar, tid[0], len(tid))
    if nok not in _NORMERING:
        aar = range(NORMALPERIODE[0], NORMALPERIODE[1] + 1)
        from kraftnorge.inndata import paa_tidsakse
        pris = paa_tidsakse(_les(refaar, "priser.csv"), tid)
        rad = []
        for a in aar:
            f = _raa_faktor(tid, refaar, a)
            rad.append(pd.Series({n: float((f[n] * pris[n]).sum() / pris[n].sum()) for n in f.columns}))
        _NORMERING[nok] = pd.concat(rad, axis=1).mean(axis=1)
    return _NORMERING[nok]


def faktor(tid, refaar, vaeraar):
    """Døgnfaktor (time for time på «tid») per naboland: hvor mye dyrere (>1) eller billigere (<1) døgnet er med
    værårets vær enn med referanseårets, normert slik at det prisvektede snittet over normalperioden er 1."""
    return _raa_faktor(tid, refaar, vaeraar) / normering(tid, refaar)


def vaerpriser(d, vaeraar, refaar=None):
    """Nabolandenes priser i d (scenarioets nivå og referanseårets timeform) justert til værårets vær."""
    refaar = refaar or d.info.get("profilaar") or d.tid[0].year
    return _bruk(d.nabopriser, faktor(d.tid, refaar, vaeraar))


def _bruk(priser, fak, maate=None):
    """Døgnfaktoren brukt på timeprisene (se MAATE). Med tillegg holdes timer som ikke var negative på 0 eller over."""
    maate = maate or MAATE
    ny = priser.copy()
    dag = np.arange(len(priser)) // 24
    for n in ny.columns:
        kilde = n if n in fak else ERSTATNING.get(n)
        if kilde not in fak:
            continue
        p, f = ny[n].values, fak[kilde].values
        if maate == "faktor":
            ny[n] = p * f
        elif maate == "tillegg":
            snitt = pd.Series(p).groupby(dag).transform("mean").values
            ny[n] = np.maximum(p + snitt * (f - 1.0), np.minimum(p, 0.0))
        else:
            raise ValueError(f"ukjent måte: {maate}")
    return ny


def normalpriser(d, refaar=None):
    """Nabolandenes priser med normalvær: referanseprisen × snittet av faktoren over værårene, time for time.
    Brukes til vannverdiene, slik at de ser samme sesongform som værårene (referanseårets eget vær, f.eks.
    vindfulle måneder, er tatt ut)."""
    from kraftnorge.inndata import NORMALPERIODE
    refaar = refaar or d.info.get("profilaar") or d.tid[0].year
    aar = range(NORMALPERIODE[0], NORMALPERIODE[1] + 1)
    return _bruk(d.nabopriser, sum(faktor(d.tid, refaar, a) for a in aar) / len(aar))

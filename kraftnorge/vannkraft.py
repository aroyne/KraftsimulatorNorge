"""Vannkraft per prisområde: parametre, magasinfylling fra NVE og normalfylling."""

import numpy as np
import pandas as pd
import yaml

from kraftnorge import DATA, OMRAADER, SVERIGE


def omraadeparametre():
    """Effekt, magasin og kalibrerte parametre per område (fra verktoy/kalibrer_magasin.py)."""
    with open(DATA / "vannkraft" / "omraader.yaml") as f:
        return yaml.safe_load(f)


# Reserve hvis svensk magasinstatistikk fra ENTSO-E mangler (verktoy/hent_entsoe.py --land sverige
# --bare magasin): fyllingskurven i et norsk område med lignende magasin. Passer dårlig, særlig for
# SE4, som er regnstyrt og fullest om vinteren (se notater/sverige.md).
FYLLING_PROXY = {"SE1": "NO4", "SE2": "NO4", "SE3": "NO1", "SE4": "NO1"}


def entsoe_fylling_sverige():
    """Ukentlig fyllingsgrad (0–1) for SE1–SE4 fra ENTSO-E (data/entsoe/<år>/magasin.csv), alle år som
    er hentet. Fyllingsgraden regnes mot magasinene i data/vannkraft/sverige.yaml (FRAM), slik at den
    passer med modellen. None hvis ingen data er hentet."""
    deler = []
    for f in sorted((DATA / "entsoe").glob("*/magasin.csv")):
        m = pd.read_csv(f, index_col=0)
        if not set(SVERIGE) <= set(m.columns):
            continue
        m.index = pd.to_datetime(m.index, utc=True).tz_convert("Etc/GMT-1").tz_localize(None).normalize()
        deler.append(m[SVERIGE].dropna())
    if not deler:
        return None
    m = pd.concat(deler)
    m = m[~m.index.duplicated()].sort_index()  # hvert år hentes med to ukers margin: årsskiftene overlapper
    with open(DATA / "vannkraft" / "sverige.yaml") as f:
        par = yaml.safe_load(f)
    kap = pd.Series({o: par[o]["magasin_TWh"] * 1e6 for o in SVERIGE})
    return (m / kap).clip(upper=1.0)


def fylling_alle():
    """Ukentlig fyllingsgrad for NO1–NO5 (NVE) og SE1–SE4 (ENTSO-E, ellers norsk reserve)."""
    f = nve_fylling()
    se = entsoe_fylling_sverige()
    if se is None:
        print("Advarsel: mangler svensk magasinstatistikk fra ENTSO-E; bruker norske områder som reserve")
        for o, p in FYLLING_PROXY.items():
            f[o] = f[p]
        return f
    return f.join(se, how="outer")


def nve_fylling():
    """Ukentlig fyllingsgrad (0–1) per prisområde fra NVEs magasinstatistikk."""
    ms = pd.read_csv(DATA / "referanse" / "nve_magasinstatistikk.csv")
    el = ms[ms["omrType"] == "EL"].copy()
    el["omraade"] = "NO" + el["omrnr"].astype(str)
    el["dato"] = pd.to_datetime(el["dato_Id"])
    return el.pivot_table(index="dato", columns="omraade", values="fyllingsgrad")[OMRAADER]


def nve_fylling_norge_TWh():
    ms = pd.read_csv(DATA / "referanse" / "nve_magasinstatistikk.csv")
    no = ms[ms["omrType"] == "NO"].copy()
    no["dato"] = pd.to_datetime(no["dato_Id"])
    return no.set_index("dato").sort_index()["fylling_TWh"]


def normalfylling(fylling, dager):
    """Median fyllingsgrad per ISO-uke, interpolert til hver dag (eller time) i året, sirkulært."""
    uke = fylling.index.isocalendar().week.values
    # Uke 53 finnes bare i noen år og ville havnet oppå uke 1 i den sirkulære interpolasjonen
    med = fylling[uke <= 52].groupby(uke[uke <= 52]).median()
    med = med.reindex(range(1, 53)).interpolate(limit_direction="both")
    x = 7 * med.index.values - 3.5  # midt i uke u
    dag = np.asarray(dager.dayofyear) + np.asarray(getattr(dager, "hour", 0)) / 24
    ut = {}
    for o in med.columns:
        y = med[o].values
        ut[o] = np.interp(dag, np.concatenate([x - 365, x, x + 365]), np.concatenate([y, y, y]))
    return pd.DataFrame(ut, index=dager)


def varighet_avvik(uker=40):
    """Hvor lenge et avvik fra normalfyllingen varer, per område (uker): τ i  avvik(uke) ≈ avvik(uke 1) · exp(−(uke − 1)/τ),
    tilpasset NVEs (og ENTSO-Es) historiske fylling med minste kvadraters metode over ukene 1–«uker».
    2023-tall: NO1 13, NO2 31, NO3 19, NO4 46, NO5 14, SE1 20, SE2 8, SE3 16, SE4 7 uker."""
    from scipy.optimize import minimize_scalar
    f = fylling_alle()
    iso = f.index.isocalendar()
    f = f[iso.week.values <= 52]
    iso = f.index.isocalendar()
    uke, aar = iso.week.values, iso.year.values
    avvik = f - f.groupby(uke).median().loc[uke].values
    w = np.arange(1, uker + 1)
    tau = {}
    for o in f.columns:
        p = pd.DataFrame({"d": avvik[o].values, "u": uke, "a": aar}).pivot_table(index="a", columns="u", values="d")
        p = p[p[1].notna()].reindex(columns=w)
        feil = lambda t: np.nansum((p[w].values - p[1].values[:, None] * np.exp(-(w - 1) / t)[None, :]) ** 2)  # noqa: E731
        tau[o] = minimize_scalar(feil, bounds=(1, 200), method="bounded").x
    return pd.Series(tau)


def betinget_normal(normal, fylling0, tid):
    """Forventet fylling gitt startfyllingen: normal + avviket ved start, som avtar med tiden (varighet_avvik).
    Et område som starter året langt under normalen, forventes å ligge under normalen en god stund."""
    tau = varighet_avvik()[normal.columns]
    t = (tid - tid[0]).total_seconds().values / (7 * 24 * 3600)
    avvik0 = (fylling0[normal.columns] - normal.iloc[0]).values
    return normal + np.exp(-t[:, None] / tau.values[None, :]) * avvik0[None, :]

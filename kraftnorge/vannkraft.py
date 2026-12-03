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

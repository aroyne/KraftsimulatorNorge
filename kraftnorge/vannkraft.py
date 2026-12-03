"""Vannkraft per prisområde: parametre, magasinfylling fra NVE og normalfylling."""

import numpy as np
import pandas as pd
import yaml

from kraftnorge import DATA, OMRAADER


def omraadeparametre():
    """Effekt, magasin og kalibrerte parametre per område (fra verktoy/kalibrer_magasin.py)."""
    with open(DATA / "vannkraft" / "omraader.yaml") as f:
        return yaml.safe_load(f)


# Svensk magasinstatistikk per område er ikke lastet ned ennå (kommer med ENTSO-E). Til da brukes
# fyllingskurven i et norsk område med lignende magasin og tilsig: Norrland (SE1, SE2) har store
# magasiner med snøsmelting som NO4; SE3 og SE4 har små magasiner og tidligere vårflom som NO1.
FYLLING_PROXY = {"SE1": "NO4", "SE2": "NO4", "SE3": "NO1", "SE4": "NO1"}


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

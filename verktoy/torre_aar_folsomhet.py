"""Tørre år på rad: hvor mye avhenger det udekkede forbruket av forutsetningene?

Regner de samme rekkene som verktoy/torre_aar.py (scenario normal) for noen valg, med én forutsetning endret om gangen:

  - sparing:  mer forbruk kobles ut når prisen blir svært høy (1000 MW ved 500 EUR/MWh og 1000 MW til ved
              1500 EUR/MWh, i tillegg til det fleksible forbruket). Ca. 10 + 10 % av det alminnelige forbruket,
              som frivillig sparing og tiltak før rasjonering (fleks.KRISESPARING).
  - sverige:  tilsiget i Sverige er som i et vanlig år (2009, nær medianen) også når Norge er tørt. Ellers er
              Sverige like tørr samme år (tilsiget i Norge og Sverige henger sammen: korrelasjon 0,86).
  - lavstart: magasinene i Norden er 80 % av normalt fylt 1. januar det første året (ca. 54 % mot 68 % i Norge),
              omtrent som etter høsten 2022.

Resultatet skrives til data/resultater/torre_aar/folsomhet/ (deler og folsomhet.csv med det siste året i hver rekke).

    python verktoy/torre_aar_folsomhet.py [--arbeidere 3] [--samle]
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import pandas as pd  # noqa: E402

import forhandsberegn as f  # noqa: E402
import torre_aar as t  # noqa: E402
from kraftnorge import fleks, inndata, scenario, utbygging  # noqa: E402

UT = inndata.resultatmappe("torre_aar") / "folsomhet"
DELER = UT / "deler"
VARIANTER = {"sparing": {"krisesparing": [(1000.0, 500.0), (1000.0, 1500.0)]},
             "sverige": {"aar_sverige": 2009},
             "lavstart": {"startfylling": 0.8}}
VALG = [("ingen", 0, "ingen", 0, "nei"),
        ("ingen", 0, "ingen", 0, "ja"),
        ("ingen", 0, "i nord", 10, "nei"),
        ("ingen", 0, "i nord", 20, "nei"),
        ("ingen", 0, "i nord", 20, "ja"),
        ("vind på land i nord", 20, "ingen", 0, "nei"),
        ("havvind i sør", 20, "ingen", 0, "nei")]
SCENARIO = "normal"
_D = {}


def _init():
    _D["d"] = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)


def _navn(variant, v):
    return f"{variant}_{f.navn(SCENARIO, *v)}"


def _en(jobb):
    variant, v = jobb
    t0 = time.time()
    oppsett = VARIANTER[variant]
    fleks.KRISESPARING[:] = oppsett.get("krisesparing", [])
    try:
        d = _D["d"]
        dd = utbygging.bygg(d, **f.utbygg(*v)) if (v[1] or v[3] or v[4] != "nei") else d
        tab = scenario.kjor_rekker(dd, SCENARIO, t.REKKER, forsyning=True,
                                   startfylling=oppsett.get("startfylling", 1.0),
                                   aar_sverige=oppsett.get("aar_sverige"))
    finally:
        fleks.KRISESPARING[:] = []
    pt, pm, it, im, nett = v
    tab = tab.assign(variant=variant, scenario=SCENARIO, produksjon=pt, **{"produksjon TWh": pm}, industri=it,
                     **{"industri TWh": im, "nytt nett": nett})
    tab.to_csv(DELER / f"{_navn(variant, v)}.csv", index=False, float_format="%.2f")
    return _navn(variant, v), time.time() - t0


def samle():
    deler = sorted(DELER.glob("*.csv"))
    if not deler:
        return
    alle = pd.concat([pd.read_csv(p) for p in deler])
    nokkel = ["variant", "scenario", "produksjon", "produksjon TWh", "industri", "industri TWh", "nytt nett", "rekke"]
    siste = alle[alle.groupby(nokkel)["år nr."].transform("max") == alle["år nr."]]
    kol = [c for c in t.VIS + ["Udekket forbruk nord (GWh)", "Udekket forbruk sør (GWh)"] if c in siste.columns]
    siste[nokkel + kol].to_csv(UT / "folsomhet.csv", index=False, float_format="%.1f")
    print(f"{len(deler)} deler samlet → {UT / 'folsomhet.csv'}")


if __name__ == "__main__":
    if "--samle" in sys.argv:
        samle()
        sys.exit()
    n = int(sys.argv[sys.argv.index("--arbeidere") + 1]) if "--arbeidere" in sys.argv else 3
    DELER.mkdir(parents=True, exist_ok=True)
    jobber = [(var, v) for var in VARIANTER for v in VALG if not (DELER / f"{_navn(var, v)}.csv").exists()]
    print(f"{len(jobber)} jobber, {n} arbeidere", flush=True)
    with ProcessPoolExecutor(n, initializer=_init) as ex:
        for i, (navn, sek) in enumerate(ex.map(_en, jobber)):
            print(f"[{i + 1}/{len(jobber)}] {navn} ({sek:.0f} s)", flush=True)
    samle()

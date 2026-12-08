"""Klimaendringer i tilsiget: hva betyr et våtere og mildere klima mot 2050 for prisen og for tørre år på rad?

Regner noen valg på nytt med tilsiget justert etter inndata.KLIMA_SCENARIOER["2050"] (mer om vinteren og høsten,
tidligere og mindre snøsmelting, mindre om sommeren, ca. +5 % i året i Norge; i Sverige bare fordelingen over året),
og sammenligner med de vanlige kjøringene (dagens klima, værårene 1991–2019):

  - pris over alle værårene, scenario normal og krise (forhandsberegn.beregn);
  - tørre år på rad, scenario normal (de samme rekkene som verktoy/torre_aar.py).

Vannverdiene regnes også med det nye tilsiget (produsentene vet at klimaet er endret). Resultatene legges i
data/resultater/klima/.

    python verktoy/klima.py [--arbeidere 4] [--samle]
"""
import os

os.environ["KRAFTNORGE_KLIMA"] = "2050"  # før kraftnorge importeres, så det gjelder også i prosessene som startes

import sys  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor  # noqa: E402
from pathlib import Path  # noqa: E402

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import pandas as pd  # noqa: E402

import forhandsberegn as f  # noqa: E402
import torre_aar as t  # noqa: E402
from kraftnorge import inndata, scenario, utbygging  # noqa: E402

UT = inndata.resultatmappe("klima")
DELER = UT / "deler"
VALG = [("ingen", 0, "ingen", 0, "nei"),
        ("ingen", 0, "ingen", 0, "ja"),
        ("ingen", 0, "i nord", 20, "nei"),
        ("ingen", 0, "i nord", 20, "ja"),
        ("ingen", 0, "i sør", 20, "nei"),
        ("vind på land i nord", 20, "ingen", 0, "nei"),
        ("havvind i sør", 20, "ingen", 0, "nei"),
        ("solceller på tak", 20, "ingen", 0, "nei")]
PRIS_SCENARIOER = ["normal", "krise"]
TORR_SCENARIO = "normal"
_D = {}


def _d():
    if "d" not in _D:
        _D["d"] = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    return _D["d"]


def _rekker(v):
    t0 = time.time()
    d = _d()
    dd = utbygging.bygg(d, **f.utbygg(*v)) if (v[1] or v[3] or v[4] != "nei") else d
    tab = scenario.kjor_rekker(dd, TORR_SCENARIO, t.REKKER, forsyning=True)
    pt, pm, it, im, nett = v
    tab = tab.assign(scenario=TORR_SCENARIO, produksjon=pt, **{"produksjon TWh": pm}, industri=it,
                     **{"industri TWh": im, "nytt nett": nett})
    navn = f.navn(TORR_SCENARIO, *v)
    tab.to_csv(DELER / f"torre_{navn}.csv", index=False, float_format="%.2f")
    return navn, time.time() - t0


def samle():
    nokkel = ["scenario", "produksjon", "produksjon TWh", "industri", "industri TWh", "nytt nett"]
    pris = sorted(DELER.glob("pris_*.csv"))
    torr = sorted(DELER.glob("torre_*.csv"))
    if pris:
        ny = pd.concat([pd.read_csv(p) for p in pris])
        gml = pd.read_csv(f.UT / "aar.csv")
        gml = gml[gml["Europa"] == "som i dag"] if "Europa" in gml else gml
        kol = ["Norge (EUR/MWh)", "NO1", "NO2", "NO3", "NO4", "NO5", "Fylling Norge 31. des (%)",
               "Laveste fylling Norge (%)", "Nettoeksport Norge (TWh)"]
        kol = [c for c in kol if c in ny.columns and c in gml.columns]
        a = gml.groupby(nokkel)[kol].median().add_suffix(" i dag")
        b = ny.groupby(nokkel)[kol].median().add_suffix(" klima 2050")
        sam = a.join(b, how="inner").reset_index()
        sam.to_csv(UT / "pris.csv", index=False, float_format="%.1f")
        print(f"{len(pris)} priskjøringer → {UT / 'pris.csv'}")
    if torr:
        ny = pd.concat([pd.read_csv(p) for p in torr])
        siste = ny[ny.groupby(nokkel + ["rekke"])["år nr."].transform("max") == ny["år nr."]]
        gml = pd.read_csv(t.UT / "torre_aar_sammendrag.csv")
        kol = ["Udekket forbruk Norge (GWh)", "Norge (EUR/MWh)", "Fylling Norge 1. jan (%)"]
        sam = (gml[nokkel + ["rekke"] + kol].merge(siste[nokkel + ["rekke"] + kol], on=nokkel + ["rekke"],
                                                    suffixes=(" i dag", " klima 2050")))
        sam.to_csv(UT / "torre_aar.csv", index=False, float_format="%.1f")
        print(f"{len(torr)} tørrårskjøringer → {UT / 'torre_aar.csv'}")


if __name__ == "__main__":
    if "--samle" in sys.argv:
        samle()
        sys.exit()
    n = int(sys.argv[sys.argv.index("--arbeidere") + 1]) if "--arbeidere" in sys.argv else 4
    DELER.mkdir(parents=True, exist_ok=True)
    # Tørre år på rad: én prosess per valg
    jobber = [v for v in VALG if not (DELER / f"torre_{f.navn(TORR_SCENARIO, *v)}.csv").exists()]
    print(f"Tørre år: {len(jobber)} jobber, {n} arbeidere", flush=True)
    with ProcessPoolExecutor(n) as ex:
        for i, (navn, sek) in enumerate(ex.map(_rekker, jobber)):
            print(f"[{i + 1}/{len(jobber)}] tørre år {navn} ({sek:.0f} s)", flush=True)
    # Pris over værårene: forhandsberegn.beregn fordeler værårene på prosesser selv
    jobber = [(s, v) for s in PRIS_SCENARIOER for v in VALG
              if not (DELER / f"pris_{f.navn(s, *v)}.csv").exists()]
    print(f"Pris: {len(jobber)} jobber", flush=True)
    for i, (s, v) in enumerate(jobber):
        t0 = time.time()
        aarstab, _ = f.beregn(_d(), s, *v)
        aarstab.to_csv(DELER / f"pris_{f.navn(s, *v)}.csv", index=False, float_format="%.2f")
        print(f"[{i + 1}/{len(jobber)}] pris {f.navn(s, *v)} ({time.time() - t0:.0f} s)", flush=True)
    samle()

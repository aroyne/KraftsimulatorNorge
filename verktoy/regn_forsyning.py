"""Forsyningssikkerhet i de verste timene (kraftnorge.forsyning) for ett valg om gangen, alle værår, som egen jobb ved
siden av rutenettet i forhandsberegn.py. Delene skrives til data/resultater/simulator/forsyning_deler/ (ferdige deler
hoppes over) og samles i data/resultater/simulator/forsyning.csv (også med --samle).

Valgene: ingen utbygging, hver produksjon (10 og 20 TWh), industri i nord og sør (10 og 20 TWh) og elbiler og bedre
bygg (5 og 10 TWh), opprusting, effekt, pumpekraft og batterier (se forhandsberegn.MER), med dagens nett og med nytt
nett og kabel, i krise, normal og lav (162 kjøringer, med solceller på tak)."""
import itertools
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import pandas as pd  # noqa: E402

import forhandsberegn as f  # noqa: E402
from kraftnorge import forsyning, inndata, scenario, utbygging  # noqa: E402

DELER = f.UT / "forsyning_deler"
PRISKOLONNER = ["Kontinent (EUR/MWh)", "Norge (EUR/MWh)", "NO1", "NO2", "NO3", "NO4", "NO5", "Laveste fylling Norge (%)"]


def kombinasjoner():
    valg = ([("ingen", 0, "ingen", 0)]
            + [(p, m, "ingen", 0) for p in f.PRODUKSJON for m in f.MENGDER]
            + [("ingen", 0, i, m) for i in f.INDUSTRI for m in f.MENGDER]
            + [("ingen", 0, e, m) for e in f.ELEKTRIFISERING for m in f.ELEKTRIFISERING_MENGDER]
            + [("ingen", 0, e, m) for e in f.MER for m in f.MER[e][2]])
    for s, nett, (pt, pm, it, im) in itertools.product(["krise", "normal", "lav"], ["nei", "ja"], valg):
        yield s, pt, pm, it, im, nett


def beregn(d, s, pt, pm, it, im, nett):
    u = f.utbygg(pt, pm, it, im, nett)
    dd = utbygging.bygg(d, **u) if (pm or im or nett != "nei") else d
    t, _ = scenario.kjor_vaeraar(dd, s, forsyning=True)
    kol = PRISKOLONNER + [c for c in t.columns if c not in PRISKOLONNER and c not in f.NOKKELTALL
                          and any(g in c for g in forsyning.GRUPPER)]
    merke = {"scenario": s, "produksjon": pt, "produksjon TWh": pm, "industri": it, "industri TWh": im,
             "nytt nett": nett}
    return t[kol].rename_axis("værår").reset_index().assign(**merke)


def samle():
    deler = sorted(DELER.glob("*.csv"))
    if deler:
        pd.concat([pd.read_csv(p) for p in deler]).to_csv(f.UT / "forsyning.csv", index=False, float_format="%.2f")
        print(f"{len(deler)} kombinasjoner samlet → {f.UT / 'forsyning.csv'}")


if __name__ == "__main__":
    if "--samle" in sys.argv:
        samle()
        sys.exit()
    DELER.mkdir(parents=True, exist_ok=True)
    d = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    alle = list(kombinasjoner())
    for i, k in enumerate(alle):
        fil = DELER / f"{f.navn(*k)}.csv"
        if fil.exists():
            continue
        t0 = time.time()
        tab = beregn(d, *k)
        tab.to_csv(fil, index=False, float_format="%.2f")
        print(f"[{i + 1}/{len(alle)}] {f.navn(*k)}: høyeste timepris nord (median) "
              f"{tab['Høyeste timepris nord (EUR/MWh)'].median():.0f}, knapphetstimer nord "
              f"{tab['Timer med knapphetspris nord'].median():.0f} ({time.time() - t0:.0f} s)", flush=True)
    samle()

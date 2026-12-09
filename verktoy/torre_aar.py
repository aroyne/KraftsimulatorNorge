"""Tørre år på rad: forsyningssikkerhet når magasinene ikke fylles opp mellom to tørre år.

Ellers regnes hvert værår for seg med normal fylling 1. januar. Her regnes korte rekker av værår etter hverandre
(scenario.kjor_rekker), med nøkkeltallene for de verste timene (kraftnorge.forsyning):

  - 1996 og 2010 alene: de to tørreste årene (tilsig 96 og 107 TWh, mot 130–140 i et vanlig år), fra normal fylling;
  - 1996–1997, 2009–2010 og 2002–2003: de tørreste parene som faktisk kom etter hverandre (ca. 240 TWh på to år);
  - 2010–1996: konstruert påkjenning, de to tørreste årene rett etter hverandre (204 TWh på to år).

For mange valg (ingen utbygging, industri i nord og sør, vind, havvind, kjernekraft, sol på tak, elbiler, bedre
bygg, opprusting, større turbiner og pumpekraft, og pakker med industri og ny produksjon), med og uten nytt nett,
i normal og krise. Resultatet skrives til data/resultater/torre_aar/torre_aar.csv; --samle lager sammendraget
(torre_aar_sammendrag.csv) av det andre året i hver rekke.

    python verktoy/torre_aar.py [--arbeidere 3] [--samle]
    python verktoy/torre_aar.py --2030   # noen valg i kraftsystemet i 2030 (kraftnorge.grunnlag), scenario «normal 2030»
"""
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import pandas as pd  # noqa: E402

import forhandsberegn as f  # noqa: E402
from kraftnorge import grunnlag, inndata, scenario, utbygging  # noqa: E402

UT = inndata.resultatmappe("torre_aar")
DELER = UT / "deler"
REKKER = [[1996], [2010], [1996, 1997], [2009, 2010], [2002, 2003], [2010, 1996]]
VALG = [("ingen", 0, "ingen", 0, "nei"),
        ("ingen", 0, "i nord", 10, "nei"),
        ("ingen", 0, "i nord", 20, "nei"),
        ("ingen", 0, "i nord", 20, "ja"),
        ("ingen", 0, "i sør", 20, "nei"),
        ("vind på land i nord", 20, "ingen", 0, "nei"),
        ("ingen", 0, "opprusting av vannkraft", 10, "nei"),
        # Lagt til etterpå: flere valg, og nytt nett uten annen utbygging (til sammenligning med valgene med nett)
        ("ingen", 0, "ingen", 0, "ja"),
        ("ingen", 0, "i nord", 10, "ja"),
        ("ingen", 0, "i sør", 10, "nei"),
        ("ingen", 0, "i sør", 20, "ja"),
        ("vind på land i nord", 10, "ingen", 0, "nei"),
        ("havvind i sør", 10, "ingen", 0, "nei"),
        ("havvind i sør", 20, "ingen", 0, "nei"),
        ("kjernekraft i Midt-Norge", 10, "ingen", 0, "nei"),
        ("kjernekraft på Østlandet", 10, "ingen", 0, "nei"),
        ("solceller på tak", 20, "ingen", 0, "nei"),
        ("ingen", 0, "elbiler i hele landet", 10, "nei"),
        ("ingen", 0, "bedre bygg i hele landet", 10, "nei"),
        ("ingen", 0, "pumpekraft på Sørlandet", 2000, "nei"),
        ("ingen", 0, "mer effekt i vannkraften", 5000, "nei"),
        # Pakker: ny industri sammen med ny produksjon og/eller nett
        ("vind på land i nord", 10, "i nord", 10, "nei"),
        ("vind på land i nord", 20, "i nord", 10, "nei"),
        ("vind på land i nord", 20, "i nord", 20, "nei"),
        ("vind på land i nord", 20, "i nord", 20, "ja"),
        ("kjernekraft i Midt-Norge", 10, "i nord", 10, "nei"),
        ("kjernekraft i Midt-Norge", 20, "i nord", 20, "nei"),
        ("havvind i sør", 20, "i nord", 20, "ja"),
        ("havvind i sør", 20, "i sør", 20, "nei"),
        ("kjernekraft på Østlandet", 20, "i sør", 20, "nei")]
SCENARIOER = ["normal", "krise"]
# Kraftsystemet i 2030: de viktigste valgene, scenario normal
AAR_2030 = "--2030" in sys.argv
VALG_2030 = [("ingen", 0, "ingen", 0, "nei"),
             ("ingen", 0, "ingen", 0, "ja"),
             ("ingen", 0, "i nord", 20, "nei"),
             ("ingen", 0, "i nord", 20, "ja"),
             ("ingen", 0, "i sør", 20, "nei"),
             ("vind på land i nord", 20, "ingen", 0, "nei"),
             ("havvind i sør", 20, "ingen", 0, "nei"),
             ("vind på land i nord", 20, "i nord", 20, "nei"),
             ("kjernekraft i Midt-Norge", 20, "i nord", 20, "nei")]
VIS = ["Norge (EUR/MWh)", "NO3", "NO2", "Fylling Norge 1. jan (%)", "Laveste fylling Norge (%)",
       "De 100 dyreste timene nord (EUR/MWh)", "De 100 dyreste timene sør (EUR/MWh)",
       "Timer med knapphetspris nord", "Timer med knapphetspris sør", "Udekket forbruk Norge (GWh)",
       "Laveste margin med import nord (GW)"]

_D = {}


def _init():
    _D["d"] = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    if AAR_2030:
        _D["d"] = grunnlag.lag_2030(_D["d"])


def _en(jobb):
    s, (pt, pm, it, im, nett) = jobb
    t0 = time.time()
    d = _D["d"]
    dd = utbygging.bygg(d, **f.utbygg(pt, pm, it, im, nett)) if (pm or im or nett != "nei") else d
    tab = scenario.kjor_rekker(dd, s, REKKER, forsyning=True)
    merke = {"scenario": f"{s} 2030" if AAR_2030 else s, "produksjon": pt, "produksjon TWh": pm, "industri": it, "industri TWh": im,
             "nytt nett": nett}
    tab = tab.assign(**merke)
    navn = f.navn(s, pt, pm, it, im, nett) + ("_2030" if AAR_2030 else "")
    tab.to_csv(DELER / f"{navn}.csv", index=False, float_format="%.2f")
    return navn, time.time() - t0


def samle():
    deler = sorted(DELER.glob("*.csv"))
    if not deler:
        return
    alle = pd.concat([pd.read_csv(p) for p in deler])
    alle.to_csv(UT / "torre_aar.csv", index=False, float_format="%.2f")
    # Sammendrag: siste år i hver rekke (for rekkene på ett år: det året)
    siste = alle[alle.groupby(["scenario", "produksjon", "industri", "nytt nett", "rekke"])["år nr."]
                 .transform("max") == alle["år nr."]]
    kol = ["scenario", "produksjon", "produksjon TWh", "industri", "industri TWh", "nytt nett", "rekke"]
    sam = siste[kol + [c for c in VIS if c in siste.columns]]
    sam.to_csv(UT / "torre_aar_sammendrag.csv", index=False, float_format="%.1f")
    app = [c for c in siste.columns if c.startswith("Udekket forbruk") or c.startswith("Timer med udekket")]
    siste[kol + ["Norge (EUR/MWh)", "NO3", "Fylling Norge 1. jan (%)", "Laveste fylling Norge (%)"] + app].to_csv(
        f.UT / "torre_aar.csv", index=False, float_format="%.1f")  # til simulatoren
    print(f"{len(deler)} deler samlet → {UT / 'torre_aar.csv'}")
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(sam.round(1).to_string(index=False))


if __name__ == "__main__":
    if "--samle" in sys.argv:
        samle()
        sys.exit()
    n = int(sys.argv[sys.argv.index("--arbeidere") + 1]) if "--arbeidere" in sys.argv else 3
    DELER.mkdir(parents=True, exist_ok=True)
    jobber = ([("normal", v) for v in VALG_2030 if not (DELER / f"{f.navn('normal', *v)}_2030.csv").exists()]
              if AAR_2030 else
              [(s, v) for s in SCENARIOER for v in VALG if not (DELER / f"{f.navn(s, *v)}.csv").exists()])
    print(f"{len(jobber)} jobber, {n} arbeidere", flush=True)
    with ProcessPoolExecutor(n, initializer=_init) as ex:
        for i, (navn, sek) in enumerate(ex.map(_en, jobber)):
            print(f"[{i + 1}/{len(jobber)}] {navn} ({sek:.0f} s)", flush=True)
    samle()

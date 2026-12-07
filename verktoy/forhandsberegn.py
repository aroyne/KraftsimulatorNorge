"""
Forhåndsberegner resultater for simulatoren (formidlingsverktøyet): et rutenett av valg (scenario, ny produksjon og
ny industri, med type, mengde og plassering, og om det bygges nytt nett samtidig), hvert kjørt over værårene
1991–2019. Utbyggingen er på plass.
Målgruppen er beslutningstakere på lavt nivå (f.eks. lokalpolitikere), se notater/simulator_plan.md. Modellen er for treg til å kjøre i nettleseren
(ett værår tar omtrent ett minutt), så appen blar i disse resultatene.

Resultatene legges i data/resultater/simulator/:
  - aar.csv:    nøkkeltall per kombinasjon og værår (én rad per kombinasjon × værår)
  - uker.csv.gz: ukeserier (scenario.ukeserier) per kombinasjon og værår, i langt format
  - valg.json:  rutenettet, slik appen trenger det
Allerede beregnede kombinasjoner hoppes over (data/resultater/simulator/deler/), så kjøringen kan avbrytes og startes
igjen.

Kjør:  python verktoy/forhandsberegn.py           # hele rutenettet (ca. 1,5 min per kombinasjon på strøm)
       python verktoy/forhandsberegn.py --test    # to kombinasjoner, to værår
       python verktoy/forhandsberegn.py --samle   # bare samle delene til filene appen leser
"""

import itertools
import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import inndata, scenario, utbygging  # noqa: E402

UT = inndata.resultatmappe("simulator")
DELER = UT / "deler"
TEST = "--test" in sys.argv

SCENARIOER = ["normal", "krise", "lav"]
MENGDER = [10, 20]  # TWh/år
# Ny produksjon: type og plassering → fordeling på områdene (vind med områdets vindprofil, kjernekraft nesten flat
# med revisjon om sommeren, se utbygging.bygg). 10 TWh kjernekraft ≈ 1,3 GW, 20 TWh ≈ 2,5 GW.
PRODUKSJON = {"vind på land i nord": {"NO3": 0.5, "NO4": 0.5}, "havvind i sør": {"NO2": 1.0},
              "kjernekraft i Midt-Norge": {"NO3": 1.0}, "kjernekraft på Østlandet": {"NO1": 1.0}}
# Ny industri: flatt forbruk over året
INDUSTRI = {"i nord": {"NO3": 0.5, "NO4": 0.5}, "i sør": {"NO1": 0.5, "NO2": 0.5}}
# Nytt nett samtidig: sterkere nett nord–sør, og for ny kraftproduksjon en ny utenlandskabel (1400 MW per 10 TWh, som
# NordLink) fra NO2 til Tyskland. Uten den blir kablene ut av landet fulle i mange timer, og prisen i Norge faller langt
# under Europas (se notater/simulator_plan.md).
NETT = [False, True]
KABEL_PER_10_TWH = 1400  # MW
NOKKELTALL = ["Kontinent (EUR/MWh)", "Norge (EUR/MWh)", "NO1", "NO2", "NO3", "NO4", "NO5",
              "Vinter Norge (jan–mar, nov–des)", "Sommer Norge (mai–aug)", "Vannkraft Norge (TWh)",
              "Nettoeksport Norge (TWh)", "Flomtap og avkorting Norge (TWh)", "Laveste fylling Norge (%)",
              "Fylling Norge 31. des (%)"]


def _valg(typer):
    return [("ingen", 0)] + [(t, m) for t in typer for m in MENGDER]


def kombinasjoner():
    """(scenario, produksjonstype, TWh, industriplassering, TWh, nytt nett). Uten nett først."""
    for nett, s, (pt, pm), (it, im) in itertools.product(NETT, SCENARIOER, _valg(PRODUKSJON), _valg(INDUSTRI)):
        yield s, pt, pm, it, im, nett


def navn(s, pt, pm, it, im, nett=False):
    kort = lambda t: (t.replace("vind på land i ", "land").replace("havvind i ", "hav")
                      .replace("kjernekraft i Midt-Norge", "kjernemidt").replace("kjernekraft på Østlandet", "kjerneost")
                      .replace("i ", "").replace("ø", "o"))
    return f"{s}_prod-{kort(pt)}{pm or ''}_ind-{kort(it)}{im or ''}{'_nett' if nett else ''}"


def utbygg(pt, pm, it, im, nett=False):
    ny = {o: pm * a for o, a in PRODUKSJON[pt].items()} if pm else None
    kjerne = pt.startswith("kjernekraft")
    u = {"vind": None if kjerne else ny, "kjernekraft": ny if kjerne else None,
         "forbruk": {o: im * a for o, a in INDUSTRI[it].items()} if im else None}
    if nett:
        u["kabler"] = dict(utbygging.NETT_NORD_SOR)
        if pm:
            u["kabler"][("NO2", "DE-LU")] = KABEL_PER_10_TWH * pm / 10
    return u


def beregn(d, s, pt, pm, it, im, nett=False, aar=None):
    u = utbygg(pt, pm, it, im, nett)
    dd = utbygging.bygg(d, **u) if (pm or im or nett) else d
    t, _, ser = scenario.kjor_vaeraar(dd, s, aar=aar, detaljer=True)
    merke = {"scenario": s, "produksjon": pt, "produksjon TWh": pm, "industri": it, "industri TWh": im,
             "nytt nett": "ja" if nett else "nei"}
    aarstab = t[NOKKELTALL].rename_axis("værår").reset_index().assign(**merke)
    uker = pd.concat(ser, names=["værår"]).reset_index().assign(**merke)
    return aarstab, uker


def tilsig(aar):
    """Årlig tilsig i Norge (TWh, regulert og uregulert, skalert til dagens system) per værår, for å vise tørre og
    våte år i appen."""
    return {int(a): round(float(inndata.tilsig_vaeraar(a).filter(regex="^NO").sum().sum()) / 1e3, 1) for a in aar}


def samle():
    deler = sorted(DELER.glob("*_aar.csv"))
    if not deler:
        print("ingen deler å samle")
        return
    # Delene fra før nett ble et valg, mangler kolonnen «nytt nett»: de er uten nytt nett.
    les = lambda p: pd.read_csv(p).pipe(lambda df: df if "nytt nett" in df else df.assign(**{"nytt nett": "nei"}))
    aar = pd.concat([les(p) for p in deler])
    uker = pd.concat([les(p.with_name(p.name.replace("_aar.csv", "_uker.csv.gz"))) for p in deler])
    aar.to_csv(UT / "aar.csv", index=False, float_format="%.1f")
    uker.to_csv(UT / "uker.csv.gz", index=False, float_format="%.1f")
    valg = {"scenario": SCENARIOER, "produksjon": ["ingen", *PRODUKSJON], "industri": ["ingen", *INDUSTRI],
            "mengder TWh": MENGDER, "fordeling produksjon": PRODUKSJON, "fordeling industri": INDUSTRI,
            "nytt nett": {"nord–sør (MW)": {f"{a}–{b}": mw for (a, b), mw in utbygging.NETT_NORD_SOR.items()},
                          "kabel NO2–DE per 10 TWh ny produksjon (MW)": KABEL_PER_10_TWH},
            "værår": sorted(aar["værår"].unique().tolist()), "kombinasjoner": len(deler),
            "tilsig Norge TWh": tilsig(sorted(aar["værår"].unique().tolist())),
            "kapasitet": scenario.KAPASITET, "grunnlag": 2023}
    (UT / "valg.json").write_text(json.dumps(valg, ensure_ascii=False, indent=1))
    print(f"{len(deler)} kombinasjoner samlet → {UT.relative_to(inndata.DATA.parent)}/ "
          f"(uker.csv.gz {(UT / 'uker.csv.gz').stat().st_size / 1e6:.1f} MB)")


def main():
    if "--samle" in sys.argv:
        return samle()
    DELER.mkdir(parents=True, exist_ok=True)
    d = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    alle = list(kombinasjoner())
    if TEST:
        alle, aar = [("normal", "ingen", 0, "ingen", 0, False), ("normal", "havvind i sør", 20, "i nord", 10, True)], [1996, 2015]
    else:
        aar = None
    print(f"{len(alle)} kombinasjoner", flush=True)
    for i, k in enumerate(alle):
        fil = DELER / f"{navn(*k)}{'_test' if TEST else ''}_aar.csv"
        if fil.exists():
            continue
        t0 = time.time()
        aarstab, uker = beregn(d, *k, aar=aar)
        uker.to_csv(fil.with_name(fil.name.replace("_aar.csv", "_uker.csv.gz")), index=False, float_format="%.1f")
        aarstab.to_csv(fil, index=False, float_format="%.1f")  # sist: delen teller som ferdig når denne finnes
        print(f"[{i + 1}/{len(alle)}] {navn(*k)}: median Norge {aarstab['Norge (EUR/MWh)'].median():.0f} EUR/MWh "
              f"({time.time() - t0:.0f} s)", flush=True)
    if not TEST:
        samle()


if __name__ == "__main__":
    main()

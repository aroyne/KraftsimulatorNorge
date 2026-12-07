"""Kontroll av tilnærmingene i simulatoren: regner ut noen kombinasjoner nøyaktig som appen ellers setter sammen
(interpolerte mengder, spillvarme, elektrifisering og Europa lagt til, nett og kabel hver for seg), og sammenligner med
appens tall når rutenettet er ferdig.

    python verktoy/kontroller_tilnaerming.py            # regner tilfellene (ca. 2–4 min hver)
    python verktoy/kontroller_tilnaerming.py --sammenlign

Resultatene legges i data/privat/validering_tilnaerming/ (modellresultater, men holdes sammen med annen validering).
"""

import sys
from copy import copy
from pathlib import Path

import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]

# Sammenligningen kjører i miljøet med shiny (appen), regningen i modellmiljøet
UT = Path(__file__).resolve().parent.parent / "data" / "privat" / "validering_tilnaerming"
# navn: (scenario, produksjon, TWh, industri/forbruk, TWh, nett, ekstra til utbygging.bygg, Europa, appens tillegg)
TILFELLER = {
    "hav5": ("normal", "havvind i sør", 5, "ingen", 0, "nei", {}, "som i dag", ()),
    "indN5_krise": ("krise", "ingen", 0, "i nord", 5, "nei", {}, "som i dag", ()),
    "kjerneMidt15_nett": ("normal", "kjernekraft i Midt-Norge", 15, "ingen", 0, "ja", {}, "som i dag", ()),
    "dataSor10_varme": ("normal", "ingen", 0, "i sør", 10, "nei", {"varme": {"NO1": 1.0, "NO2": 1.0}}, "som i dag",
                        (("spillvarme i sør", 2.0, (2, 4)),)),
    "kjerneOst10_fjernvarme_nett": ("normal", "kjernekraft på Østlandet", 10, "ingen", 0, "ja",
                                    {"varme": {"NO1": 2.0}, "varmetap": {"NO1": 2.0 / 6}}, "som i dag",
                                    (("kjernevarme på Østlandet", 2.0, (2, 4)),)),
    "hav10_elbil5_bygg5": ("normal", "havvind i sør", 10, "ingen", 0, "nei", {"elbiler": 5, "byggsparing": 5},
                           "som i dag", (("elbiler i hele landet", 5, (5, 10)), ("bedre bygg i hele landet", 5, (5, 10)))),
    "indN20_elbil10_krise": ("krise", "ingen", 0, "i nord", 20, "nei", {"elbiler": 10}, "som i dag",
                             (("elbiler i hele landet", 10, (5, 10)),)),
    "hav10_indS10_nett_solvind": ("normal", "havvind i sør", 10, "i sør", 10, "ja", {}, "mer sol og vind", ()),
    "land20_indN10_jevn": ("normal", "vind på land i nord", 20, "i nord", 10, "nei", {}, "mer jevn produksjon", ()),
    "hav20_kabel_solvind": ("normal", "havvind i sør", 20, "ingen", 0, "kabel", {}, "mer sol og vind", ()),
    "kjerneOst10_indS10_ns_krise_solvind": ("krise", "kjernekraft på Østlandet", 10, "i sør", 10, "nord–sør", {},
                                            "mer sol og vind", ()),
}


def regn():
    import forhandsberegn as f
    from kraftnorge import inndata, scenario, utbygging
    UT.mkdir(parents=True, exist_ok=True)
    d = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    for navn, (s, pt, pm, it, im, nett, ekstra, europa, _) in TILFELLER.items():
        fil = UT / f"{navn}.csv"
        if fil.exists():
            continue
        u = f.utbygg(pt, pm, it, im, nett)
        for k, v in ekstra.items():
            u[k] = {**(u.get(k) or {}), **v} if isinstance(v, dict) else v
        dd = utbygging.bygg(d, **u)
        if europa != "som i dag":
            dd = copy(dd)
            dd.info = {**dd.info, "europa": europa}
        t, _ = scenario.kjor_vaeraar(dd, s, arbeidere=3)
        t[f.NOKKELTALL].rename_axis("værår").reset_index().to_csv(fil, index=False, float_format="%.2f")
        print(f"{navn}: median Norge {t['Norge (EUR/MWh)'].median():.1f}", flush=True)


def sammenlign():
    import runpy
    app = runpy.run_path(str(Path(__file__).resolve().parent.parent / "apper" / "simulator" / "app.py"))
    rader = []
    for navn, (s, pt, pm, it, im, nett, _, europa, tillegg) in TILFELLER.items():
        fil = UT / f"{navn}.csv"
        if not fil.exists():
            continue
        eksakt = pd.read_csv(fil).set_index("værår")
        ind = "datasenter i sør" if navn.startswith("dataSor") else it
        tilnaermet = app["velg"]("aar", s, pt, pm, ind, im, nett, tillegg, europa)
        if tilnaermet.empty:
            rader.append({"tilfelle": navn, "merknad": "mangler i rutenettet"})
            continue
        tilnaermet = tilnaermet.set_index("værår")
        for k in ["Norge (EUR/MWh)", "NO1", "NO2", "NO3", "NO4", "NO5"]:
            feil = tilnaermet[k] - eksakt[k]
            rader.append({"tilfelle": navn, "område": k.split(" ")[0], "nøyaktig (median)": eksakt[k].median(),
                          "appen (median)": tilnaermet[k].median(), "avvik median": feil.median(),
                          "største avvik i et værår": feil.abs().max()})
    df = pd.DataFrame(rader)
    print(df.round(1).to_string(index=False))
    return df


if __name__ == "__main__":
    sammenlign() if "--sammenlign" in sys.argv else regn()

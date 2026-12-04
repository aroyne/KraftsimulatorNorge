"""
Kjører de tre standardscenarioene (krise, normal, lav) og sammenligner prisene i Norge.

Grunnlaget (forbruk, vind, tilsig, magasin) er et referanseår (standard 2023) med NO1–NO5 og SE1–SE4 og
FRAM-kapasitet. Bare prisene på kontinentet og forventningene endres mellom scenarioene.

Resultatene legges i data/privat/scenarioer/ fordi grunnlaget fortsatt bygger på produksjonsdata fra
Energy-Charts (bare internt). Selve prisprofilen for kontinentet er fra ENTSO-E.

Kjør:  python verktoy/scenarioer.py [år]
I tillegg:  --forventning   kjør hvert prisnivå med alle tre forventningene (3 × 3)
"""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import DATA, OMRAADER, inndata, scenario  # noqa: E402
from kraftnorge import sonemodell as sm, systemsdp  # noqa: E402

AAR = int(next((a for a in sys.argv[1:] if a.isdigit()), 2023))
ALLE = "--forventning" in sys.argv
UT = DATA / "privat" / "scenarioer"
FARGE = {"krise": "#c0392b", "normal": "#2a6f97", "lav": "#3a9d5d"}


def nokkeltall(d, r):
    v = d.forbruk[OMRAADER]
    no = (r.pris[OMRAADER] * v).sum(axis=1) / v.sum(axis=1)
    ut_l = d.linjer[(d.linjer["fra"].isin(OMRAADER)) & ~d.linjer["til"].isin(OMRAADER)]
    eks = sum(r.flyt[f"{a}→{b}"] for a, b in ut_l[["fra", "til"]].values)
    rad = {"Kontinent (EUR/MWh)": scenario.prisnivaa(d), "Norge (EUR/MWh)": no.mean()}
    rad.update({f"{o}": r.pris[o].mean() for o in d.omraader})
    rad.update({"Vinter NO (jan–mar, nov–des)": no[no.index.month.isin([1, 2, 3, 11, 12])].mean(),
                "Sommer NO (mai–aug)": no[no.index.month.isin([5, 6, 7, 8])].mean(),
                "Nettoeksport Norge (TWh)": eks.sum() / 1e6,
                "Fylling Norge 1. okt (%)": 100 * (r.fylling[OMRAADER] * d.magasin[OMRAADER]).sum(axis=1).loc[f"{AAR}-10-01"].mean()
                / d.magasin[OMRAADER].sum(),
                "Fylling Norge 31. des (%)": 100 * (r.fylling[OMRAADER].iloc[-1] * d.magasin[OMRAADER]).sum()
                / d.magasin[OMRAADER].sum()})
    return rad, no


def main():
    UT.mkdir(parents=True, exist_ok=True)
    d = inndata.lag(AAR, med_sverige=True)
    rader, uke = {}, {}
    for navn in scenario.SCENARIOER:
        print(f"{navn}: {scenario.SCENARIOER[navn]['tekst']}", flush=True)
        ds, r = scenario.kjor(d, navn)
        rad, no = nokkeltall(ds, r)
        rader[navn] = rad
        uke[navn] = (no.resample("W").mean(), ds.nabopriser.mean(axis=1).resample("W").mean())
    tab = pd.DataFrame(rader)
    tab.to_csv(UT / f"scenarioer_{AAR}.csv", float_format="%.1f")
    pd.set_option("display.width", 200)
    print(tab.round(1).to_string())

    if ALLE:  # hvert prisnivå med hver forventning
        kryss = {}
        for nivaa in scenario.SCENARIOER:
            ds, _ = scenario.anvend(d, nivaa)
            for forv, s in scenario.SCENARIOER.items():
                r = sm.simuler(ds, systemverdi=systemsdp.beregn(ds, neste_aar=s["neste_aar"]))
                kryss[(nivaa, forv)] = nokkeltall(ds, r)[0]["Norge (EUR/MWh)"]
                print(f"  prisnivå {nivaa}, forventning {forv}: Norge {kryss[(nivaa, forv)]:.0f}", flush=True)
        k = pd.Series(kryss).unstack()
        k.index.name, k.columns.name = "prisnivå", "forventning"
        k.to_csv(UT / f"prisnivaa_forventning_{AAR}.csv", float_format="%.1f")
        print("\nSnittpris Norge (EUR/MWh): prisnivå på kontinentet (rader) × forventning (kolonner)")
        print(k[list(scenario.SCENARIOER)].loc[list(scenario.SCENARIOER)].round(0).to_string())

    fig, ax = plt.subplots(figsize=(11, 4.5))
    for navn, (no, kont) in uke.items():
        ax.plot(no, color=FARGE[navn], lw=2, label=f"Norge, {navn}")
        ax.plot(kont, color=FARGE[navn], lw=1, ls="--", label=f"Kontinent, {navn}")
    ax.set_ylabel("EUR/MWh (ukesnitt)")
    ax.set_title(f"Tre scenarioer for prisene på kontinentet (grunnlag {AAR}, NO1–NO5 og SE1–SE4, FRAM-kapasitet)",
                 loc="left", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(ncol=3, fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(UT / f"scenarioer_{AAR}.png", dpi=130)
    print(f"\n→ {UT.relative_to(DATA.parent)}/")


if __name__ == "__main__":
    main()

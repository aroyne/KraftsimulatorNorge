"""
Kjører de tre standardscenarioene (krise, normal, lav) og sammenligner prisene i Norge.

Grunnlaget (forbruk, vind, tilsig, magasin) er et referanseår (standard 2023) med NO1–NO5 og SE1–SE4 og
handelskapasitet (NTC, snitt 2019–2024). Bare prisene på kontinentet og forventningene endres mellom scenarioene.

Resultatene legges i data/resultater/scenarioer/. Grunnlaget er ENTSO-E, NVE (FRAM) og SSB, så de kan deles med
kildehenvisning (se KILDER.txt i mappen).

Kjør:  python verktoy/scenarioer.py [år]
I tillegg:  --forventning   kjør hvert prisnivå med alle tre forventningene (3 × 3)
            --vaeraar       kjør hvert scenario over værårene 1991–2019 (tilsig, vind og forbruk fra FRAM)
                            og prisene på kontinentet følger også værået (kraftnorge/kontinent.py)
                            --bare-tilsig   sammen med --vaeraar: bare tilsiget varierer (1991–2020)
                            --fast-kontinent  sammen med --vaeraar: kontinentprisene følger ikke været
            --rekke         værårene etter hverandre (slutten av ett år er starten på neste), sammenlignet med
                            --vaeraar (hvert år fra normal fylling; kjør den først). Forventningen (×1,6 / ×0,6)
                            gjelder bare det første året; --hvert-aar gjentar den hvert år
                            --sdp-vaer=kontinent|alt|ingen  hva vannverdiene ser per værår (standard: kontinentpriser)
            --fram          FRAM-kapasiteten hele året i stedet for handelskapasiteten (NTC), snittet over 2019–2024
                            for hver time i året, som er standard (scenario.KAPASITET; filnavn med _fram)
            --ntc-aar       grunnlagsårets NTC time for time (filnavn med _ntc)
"""

import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import DATA, OMRAADER, inndata, scenario  # noqa: E402
from kraftnorge import sonemodell as sm, systemsdp  # noqa: E402

AAR = int(next((a for a in sys.argv[1:] if a.isdigit()), 2023))
ALLE = "--forventning" in sys.argv
VAERAAR = "--vaeraar" in sys.argv
KAPASITET = "fram" if "--fram" in sys.argv else "ntc" if "--ntc-aar" in sys.argv else scenario.KAPASITET
MERKE = str(AAR) if KAPASITET == scenario.KAPASITET else f"{AAR}_{KAPASITET}"  # i filnavnene
KAPTEKST = {"fram": "FRAM-kapasitet", "ntc": f"NTC {AAR}", "ntc-snitt": "NTC 2019–2024"}[KAPASITET]
REKKE = "--rekke" in sys.argv
FORVENTNING = "hvert" if "--hvert-aar" in sys.argv else "første"
BARE_TILSIG = "--bare-tilsig" in sys.argv
FAST_KONTINENT = "--fast-kontinent" in sys.argv
SDP_VAER = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("--sdp-vaer=")), "kontinent")
SDP_VAER = None if SDP_VAER == "ingen" else SDP_VAER
PERIODE = "1991–2020" if BARE_TILSIG else "1991–2019"
UT = inndata.resultatmappe("scenarioer")
FARGE = {"krise": "#c0392b", "normal": "#2a6f97", "lav": "#3a9d5d"}


def nokkeltall(d, r):
    return scenario.nokkeltall(d, r)


def vaeraar(d):
    """Hvert scenario over alle værårene: fordeling av nøkkeltallene og ukesprisene."""
    alle, uker = {}, {}
    for navn in scenario.SCENARIOER:
        print(f"{navn}: værårene {PERIODE} …", flush=True)
        tab, uke = scenario.kjor_vaeraar(d, navn, vind=not BARE_TILSIG, forbruk=not BARE_TILSIG,
                                            kontinent=not FAST_KONTINENT, sdp_vaer=SDP_VAER)
        tab.to_csv(UT / f"vaeraar_{navn}_{MERKE}.csv", float_format="%.1f")
        alle[navn], uker[navn] = tab, uke
    # Sammendrag: median og 10–90 % over værårene
    kol = ["Norge (EUR/MWh)", "NO2", "NO4", "Vinter Norge (jan–mar, nov–des)", "Sommer Norge (mai–aug)",
           "Vannkraft Norge (TWh)", "Nettoeksport Norge (TWh)", "Flomtap og avkorting Norge (TWh)",
           "Laveste fylling Norge (%)", "Fylling Norge 31. des (%)"]
    sam = {}
    for navn, tab in alle.items():
        for k in kol:
            q = tab[k].quantile([0.1, 0.5, 0.9])
            sam[(k, navn)] = f"{q[0.5]:.0f} ({q[0.1]:.0f}–{q[0.9]:.0f})"
    sam = pd.Series(sam).unstack()[list(scenario.SCENARIOER)]
    sam.to_csv(UT / f"vaeraar_sammendrag_{MERKE}.csv")
    print(f"\nMedian over værårene {PERIODE} (10–90 % i parentes)")
    print(sam.loc[kol].to_string())
    tørr = {n: t["Norge (EUR/MWh)"].idxmax() for n, t in alle.items()}
    print("\nDyreste værår per scenario:", tørr)

    fig, ax = plt.subplots(figsize=(11, 4.5))
    for navn, uke in uker.items():
        q = uke.quantile([0.1, 0.5, 0.9], axis=1).T
        ax.fill_between(q.index, q[0.1], q[0.9], color=FARGE[navn], alpha=0.2, lw=0)
        ax.plot(q[0.5], color=FARGE[navn], lw=2, label=f"{navn} (median, 10–90 % av værårene)")
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
    ax.set_ylabel("Pris Norge, EUR/MWh (ukesnitt)")
    ax.set_title(f"Tre scenarioer over værårene {PERIODE} (grunnlag {AAR}, NO1–NO5 og SE1–SE4, {KAPTEKST})",
                 loc="left", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(UT / f"vaeraar_{MERKE}.png", dpi=130)
    print(f"\n→ {UT.relative_to(DATA.parent)}/")


def _en_rekke(navn):
    d = inndata.lag(AAR, med_sverige=True, kapasitet=KAPASITET)
    return navn, scenario.kjor_rekke(d, navn, sdp_vaer=SDP_VAER, forventning=FORVENTNING)


def rekke():
    """Værårene etter hverandre for hvert scenario (parallelt), sammenlignet med uavhengige værår."""
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(len(scenario.SCENARIOER)) as ex:
        res = dict(ex.map(_en_rekke, scenario.SCENARIOER))
    kol = ["Norge (EUR/MWh)", "Fylling Norge 1. jan (%)", "Laveste fylling Norge (%)", "Fylling Norge 31. des (%)"]
    sam, aarvis = {}, {}
    for navn, (tab, uke) in res.items():
        tab.to_csv(UT / f"rekke_{navn}_{MERKE}.csv", float_format="%.1f")
        fri = pd.read_csv(UT / f"vaeraar_{navn}_{MERKE}.csv", index_col=0)
        for v, t in [("uavhengige", fri), ("etter hverandre", tab)]:
            p = t["Norge (EUR/MWh)"]
            q = p.quantile([0.1, 0.5, 0.9])
            sam[(navn, v)] = {"median": q[0.5], "10 %": q[0.1], "90 %": q[0.9], "std": p.std(), "maks": p.max(),
                              "dyreste år": int(p.idxmax()),
                              "laveste fylling (%)": t["Laveste fylling Norge (%)"].min()}
        aarvis[navn] = pd.DataFrame({"uavhengige": fri["Norge (EUR/MWh)"], "etter hverandre": tab["Norge (EUR/MWh)"],
                                     "fylling 1. jan": tab["Fylling Norge 1. jan (%)"]})
    sam = pd.DataFrame(sam).T
    sam.to_csv(UT / f"rekke_sammendrag_{MERKE}.csv", float_format="%.1f")
    pd.set_option("display.width", 200)
    print(sam.round(1).to_string())
    for navn, t in aarvis.items():
        t["forskjell"] = t["etter hverandre"] - t["uavhengige"]
        print(f"\n{navn}: årene med størst forskjell")
        print(t.reindex(t["forskjell"].abs().sort_values(ascending=False).index[:8]).round(1).to_string())

    fig, ax = plt.subplots(figsize=(11, 4.5))
    for navn, t in aarvis.items():
        ax.plot(t.index, t["uavhengige"], color=FARGE[navn], lw=1, ls="--", marker="o", ms=3)
        ax.plot(t.index, t["etter hverandre"], color=FARGE[navn], lw=2, marker="o", ms=3,
                label=f"{navn}: etter hverandre (heltrukket) / uavhengige (stiplet)")
    ax.set_ylabel("Pris Norge, EUR/MWh (årssnitt)")
    ax.set_xlabel("Værår")
    ax.set_title(f"Værårene 1991–2019 etter hverandre og hver for seg (grunnlag {AAR})", loc="left", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(UT / f"rekke_{MERKE}.png", dpi=130)
    print(f"\n→ {UT.relative_to(DATA.parent)}/")


def main():
    if REKKE:
        return rekke()
    d = inndata.lag(AAR, med_sverige=True, kapasitet=KAPASITET)
    if VAERAAR:
        return vaeraar(d)
    rader, uke = {}, {}
    for navn in scenario.SCENARIOER:
        print(f"{navn}: {scenario.SCENARIOER[navn]['tekst']}", flush=True)
        ds, r = scenario.kjor(d, navn)
        rad, no = nokkeltall(ds, r)
        rader[navn] = rad
        uke[navn] = (no.resample("W").mean(), ds.nabopriser.mean(axis=1).resample("W").mean())
    tab = pd.DataFrame(rader)
    tab.to_csv(UT / f"scenarioer_{MERKE}.csv", float_format="%.1f")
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
        k.to_csv(UT / f"prisnivaa_forventning_{MERKE}.csv", float_format="%.1f")
        print("\nSnittpris Norge (EUR/MWh): prisnivå på kontinentet (rader) × forventning (kolonner)")
        print(k[list(scenario.SCENARIOER)].loc[list(scenario.SCENARIOER)].round(0).to_string())

    fig, ax = plt.subplots(figsize=(11, 4.5))
    for navn, (no, kont) in uke.items():
        ax.plot(no, color=FARGE[navn], lw=2, label=f"Norge, {navn}")
        ax.plot(kont, color=FARGE[navn], lw=1, ls="--", label=f"Kontinent, {navn}")
    ax.set_ylabel("EUR/MWh (ukesnitt)")
    ax.set_title(f"Tre scenarioer for prisene på kontinentet (grunnlag {AAR}, NO1–NO5 og SE1–SE4, {KAPTEKST})",
                 loc="left", fontsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(ncol=3, fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(UT / f"scenarioer_{MERKE}.png", dpi=130)
    print(f"\n→ {UT.relative_to(DATA.parent)}/")


if __name__ == "__main__":
    main()

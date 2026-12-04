"""
Kjører sonemodellen for et historisk år (standard 2023) og sammenligner med det som faktisk skjedde.

Resultater og figurer legges i data/privat/ fordi de bygger på priser som bare er lisensiert for
intern bruk (Energy-Charts / Nord Pool). Skal ikke publiseres.

Kjør:  python verktoy/valider_2023.py              # vannverdier fra regelen med normalfylling
       python verktoy/valider_2023.py --sdp        # vannverdikurver fra SDP (→ validering_2023_sdp/)
       python verktoy/valider_2023.py --sverige    # SE1–SE4 som egne områder (→ validering_2023_sverige/)
       python verktoy/valider_2023.py --ntc        # handelskapasitet time for time fra ENTSO-E i stedet for FRAM
       python verktoy/valider_2023.py --system     # vannverdier for hele systemet, ett magasin (systemsdp.beregn)
       python verktoy/valider_2023.py --system2    # vannverdier for hele systemet, nord og sør (systemsdp.beregn2)
       python verktoy/valider_2023.py --egen       # regelen med områdets egen pris som forventning (før: standard)
       python verktoy/valider_2023.py --ettbud     # én vannverdi per område (uten budkurve, før: standard)
       python verktoy/valider_2023.py --betinget   # regelen trekker mot forventet fylling gitt startfyllingen
       python verktoy/valider_2023.py --usentrert  # budkurven uten sentrering med systemSDP (før 4. des. 2026)
       python verktoy/valider_2023.py 2022 ...     # et annet år (→ validering_2022.../)
Valgene kan kombineres; mappenavnet får et ledd per valg.
"""

import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import DATA, OMRAADER, inndata  # noqa: E402
from kraftnorge import sonemodell as sm  # noqa: E402
from kraftnorge import systemsdp  # noqa: E402

AAR = int(next((a for a in sys.argv[1:] if a.isdigit()), 2023))
SDP = "--sdp" in sys.argv
SVERIGE = "--sverige" in sys.argv
NTC = "--ntc" in sys.argv
SYSTEM = "--system" in sys.argv
SYSTEM2 = "--system2" in sys.argv
MYK = next((float(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--myk=")), None)  # myk nedre grense i systemSDP
MYK_SKALA = next((float(a.split("=", 1)[1]) for a in sys.argv if a.startswith("--myk-skala=")), None)
EGEN = "--egen" in sys.argv
ETTBUD = "--ettbud" in sys.argv
BETINGET = "--betinget" in sys.argv
USENTRERT = "--usentrert" in sys.argv
BUD = {"budtrinn": 1} if ETTBUD else {}
if USENTRERT:
    BUD["budsentrering"] = 1.0
UT = DATA / "privat" / (f"validering_{AAR}" + ("_sverige" if SVERIGE else "") + ("_sdp" if SDP else "")
                        + ("_system" if SYSTEM else "") + ("_system2" if SYSTEM2 else "") + ("_ntc" if NTC else "") + ("_egen" if EGEN else "") + ("_ettbud" if ETTBUD else "") + ("_betinget" if BETINGET else "") + ("_usentrert" if USENTRERT else "") + (f"_myk{MYK:g}" if MYK is not None else "") + (f"_skala{MYK_SKALA:g}" if MYK_SKALA is not None else ""))
LAND = {"SE1": "Sverige", "SE2": "Sverige", "SE3": "Sverige", "SE4": "Sverige", "FI": "Finland", "DK1": "Danmark",
        "DK2": "Danmark", "DE-LU": "Tyskland", "NL": "Nederland", "GB": "Storbritannia", "PL": "Polen",
        "LT": "Litauen", "NO1": "Norge", "NO2": "Norge", "NO3": "Norge", "NO4": "Norge", "NO5": "Norge"}
ENGELSK = {"Sweden": "Sverige", "Finland": "Finland", "Denmark": "Danmark", "Germany": "Tyskland",
           "Netherlands": "Nederland", "United Kingdom": "Storbritannia", "Poland": "Polen",
           "Lithuania": "Litauen", "Norway": "Norge"}


def utveksling_land(r, d, land):
    """Modellert og faktisk eksport (TWh) fra et land («NO»/«SE») per naboland."""
    m = {}
    for _, rad in d.linjer.iterrows():
        a, b = rad["fra"], rad["til"]
        if a.startswith(land) == b.startswith(land):
            continue
        x = r.flyt[f"{a}→{b}"] * (1 if a.startswith(land) else -1)
        motpart = LAND[b if a.startswith(land) else a]
        m[motpart] = m.get(motpart, 0) + x
    m = pd.DataFrame(m)
    f = d.info["utveksling_faktisk"][land].rename(columns=ENGELSK)[m.columns]
    utv = pd.DataFrame({
        "Eksport modell": m.clip(lower=0).sum() / 1e6, "Eksport faktisk": f.clip(lower=0).sum() / 1e6,
        "Import modell": -m.clip(upper=0).sum() / 1e6, "Import faktisk": -f.clip(upper=0).sum() / 1e6,
    })
    utv.loc["Sum"] = utv.sum()
    return utv, m.sum(axis=1), f.sum(axis=1)
BLAA, ORANSJE, GRAA = "#2a6f97", "#e07a5f", "0.7"


def main():
    UT.mkdir(parents=True, exist_ok=True)
    d = inndata.lag(AAR, med_sverige=SVERIGE, kapasitet="ntc" if NTC else "fram",
                    maalfylling="betinget" if BETINGET else "median")
    O = d.omraader
    t0 = time.time()
    if SYSTEM or SYSTEM2:
        if MYK_SKALA is not None:
            systemsdp.MYK_SKALA = MYK_SKALA
        tab = systemsdp.beregn2(d, logg=True) if SYSTEM2 else systemsdp.beregn(d, myk=MYK, logg=True)
        r = sm.simuler(d, systemverdi=tab, **BUD)
    else:
        r = sm.simuler_iterativt(d, forventning_fra="egen" if EGEN else "region", logg=True, **BUD)
    if SDP:
        r, _ = sm.simuler_sdp(d, start=r, neste_aar="nabo", logg=True)
    print(f"Kjøretid: {time.time() - t0:.0f} s (inkl. iterasjoner)")

    fp = d.info["faktiske_priser"]
    nve = d.info["nve_fylling"].loc[f"{AAR}-01-08":]
    nve.index = nve.index.tz_localize("Etc/GMT-1") + pd.Timedelta(hours=23)

    # --- Nøkkeltall --------------------------------------------------------
    mnd = r.pris.resample("MS").mean()
    mnd_f = fp.resample("MS").mean()
    tab = pd.DataFrame({
        "Pris modell (EUR/MWh)": r.pris.mean(),
        "Pris faktisk (EUR/MWh)": fp.mean(),
        "Korrelasjon time": [r.pris[o].corr(fp[o]) for o in O],
        "Korrelasjon uke": [r.pris[o].resample("W").mean().corr(fp[o].resample("W").mean()) for o in O],
        "RMSE måned (EUR/MWh)": ((mnd - mnd_f) ** 2).mean() ** 0.5,
        "Fylling RMSE (%-poeng)": ((r.fylling[OMRAADER].reindex(nve.index) - nve) ** 2).mean() ** 0.5 * 100,
        "Fylling slutt modell (%)": r.fylling.iloc[-1] * 100,
        "Fylling slutt NVE (%)": nve.iloc[-1] * 100,
    })  # NVE-fylling bare for Norge
    tab.to_csv(UT / "nokkeltall_omraader.csv", float_format="%.2f")
    pd.set_option("display.width", 220)
    print(tab.round(2).to_string())

    # Utveksling per land, fra Norge (og fra Sverige hvis det er med)
    utv, eks_m, eks_f = utveksling_land(r, d, "NO")
    utv.to_csv(UT / "utveksling_TWh.csv", float_format="%.2f")
    print("\nUtveksling fra Norge (TWh):")
    print(utv.round(1).to_string())
    if SVERIGE:
        utv_se, eks_m_se, eks_f_se = utveksling_land(r, d, "SE")
        utv_se.to_csv(UT / "utveksling_sverige_TWh.csv", float_format="%.2f")
        print("\nUtveksling fra Sverige (TWh):")
        print(utv_se.round(1).to_string())

    vann_m = (r.vann_reg + r.vann_ureg)[OMRAADER].sum(axis=1)
    prod = d.info["faktisk_produksjon"]
    vann_f = prod[["Hydro Run-of-River", "Hydro water reservoir", "Hydro pumped storage"]].sum(axis=1)
    balanse = {
        "Vannkraft Norge modell (TWh)": vann_m.sum() / 1e6, "Vannkraft Norge faktisk (TWh)": vann_f.sum() / 1e6,
        "Nettoeksport Norge modell (TWh)": eks_m.sum() / 1e6, "Nettoeksport Norge faktisk (TWh)": eks_f.sum() / 1e6,
    }
    if SVERIGE:
        se = [o for o in O if o.startswith("SE")]
        balanse.update({
            "Vannkraft Sverige modell (TWh)": (r.vann_reg + r.vann_ureg)[se].sum().sum() / 1e6,
            "Vannkraft Sverige faktisk (TWh)": d.info["vannkraft_faktisk_sverige_TWh"],
            "Nettoeksport Sverige modell (TWh)": eks_m_se.sum() / 1e6, "Nettoeksport Sverige faktisk (TWh)": eks_f_se.sum() / 1e6,
        })
    balanse = pd.Series({**balanse,
        "Flomtap/avkorting modell (TWh)": (r.flomtap.sum().sum() + r.avkortet.sum().sum()) / 1e6,
        "Udekket forbruk modell (GWh)": r.udekket.sum().sum() / 1e3,
    })
    balanse.to_csv(UT / "balanse.csv", header=["verdi"], float_format="%.2f")
    print("\n" + balanse.round(1).to_string())

    # --- Figur 1: ukespriser per område --------------------------------------
    fig, akser = plt.subplots(len(O), 1, figsize=(12, 2.2 * len(O)), sharex=True)
    for ax, o in zip(akser, O):
        ax.plot(fp[o].resample("W").mean(), color=BLAA, label="Faktisk")
        ax.plot(r.pris[o].resample("W").mean(), color=ORANSJE, label="Modell")
        ax.set_ylabel(f"{o}\nEUR/MWh")
        ax.set_title(f"{o}: snitt modell {r.pris[o].mean():.0f}, faktisk {fp[o].mean():.0f} EUR/MWh. "
                     f"Korrelasjon (uke) {tab.at[o, 'Korrelasjon uke']:.2f}", fontsize=9, loc="left")
        ax.spines[["top", "right"]].set_visible(False)
    akser[0].legend(frameon=False, ncol=2)
    fig.suptitle(f"Ukessnitt av timepris {AAR} (internt: bygger på Nord Pool-priser)", fontsize=10)
    fig.tight_layout()
    fig.savefig(UT / "priser_uke.png", dpi=120)

    # --- Figur 2: magasinfylling ---------------------------------------------
    fig, akser = plt.subplots(1, len(O), figsize=(3 * len(O), 3.4), sharey=True)
    for ax, o in zip(akser, O):
        ax.plot(d.normal[o] * 100, color=GRAA, lw=0.8, label="Normal")
        if o in nve:
            ax.plot(nve[o] * 100, color=BLAA, label="Målt (NVE / ENTSO-E)")
        elif "fylling_maalt_sverige" in d.info and o in d.info["fylling_maalt_sverige"]:
            se = d.info["fylling_maalt_sverige"][o].dropna()
            se.index = se.index.tz_localize("Etc/GMT-1")
            ax.plot(se * 100, color=BLAA)
        ax.plot(r.fylling[o] * 100, color=ORANSJE, label="Modell")
        ax.set_title(o)
        ax.set_ylim(0, 100)
        ax.tick_params(axis="x", labelrotation=45, labelsize=7)
        ax.spines[["top", "right"]].set_visible(False)
    akser[0].set_ylabel("Fylling (%)")
    akser[0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(UT / "magasin.png", dpi=120)

    # --- Figur 3: vannkraft og utveksling ------------------------------------
    fig, ax = plt.subplots(1, 2, figsize=(13, 4))
    ax[0].plot(vann_f.resample("W").mean() / 1000, color=BLAA, label="Faktisk")
    ax[0].plot(vann_m.resample("W").mean() / 1000, color=ORANSJE, label="Modell")
    ax[0].set_ylabel("GW (ukessnitt)")
    ax[0].set_title("Vannkraftproduksjon i Norge")
    ax[0].legend(frameon=False)
    u = utv.drop("Sum")
    x = np.arange(len(u))
    ax[1].bar(x - 0.2, u["Eksport faktisk"] - u["Import faktisk"], 0.4, color=BLAA, label="Faktisk")
    ax[1].bar(x + 0.2, u["Eksport modell"] - u["Import modell"], 0.4, color=ORANSJE, label="Modell")
    ax[1].set_xticks(x, u.index, rotation=30)
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set_ylabel("Nettoeksport fra Norge (TWh)")
    ax[1].set_title(f"Utveksling per land {AAR}")
    ax[1].legend(frameon=False)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(UT / "vannkraft_utveksling.png", dpi=120)


if __name__ == "__main__":
    main()

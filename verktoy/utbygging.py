"""
Hvordan utbygging i Norge påvirker prisene, og hvor mye av det som kommer av forventningen alene.

For hver utbygging kjøres scenarioet (standard: normal) tre ganger:
  - ingen:     dagens system, og det ventes ingen endring
  - forventet: dagens system i år, men utbyggingen ventes i årene etter (vannverdiene regnes med den)
  - på plass:  utbyggingen er der i år (og i årene etter)

Resultatene legges i data/resultater/scenarioer/ (grunnlaget er ENTSO-E, NVE og SSB; kan deles med kildehenvisning).

Kjør:  python verktoy/utbygging.py [scenario]
       python verktoy/utbygging.py [scenario] --vaeraar   # over værårene 1991–2019 (færre utbygginger, ca. 20 min)
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import DATA, inndata, scenario, utbygging  # noqa: E402

NAVN = next((a for a in sys.argv[1:] if a in scenario.SCENARIOER), "normal")
VAERAAR = "--vaeraar" in sys.argv
UT = inndata.resultatmappe("scenarioer")
FORDELING = {"NO2": 0.5, "NO3": 0.2, "NO4": 0.3}  # ny vind: mest havvind i sør, resten på land i Midt- og Nord-Norge


# Nettforsterkning nord–sør: der handelskapasiteten (NTC) i 2023 var minst (NO3→NO1 175 MW, NO3→NO5 120 MW i snitt)
NETT_NORD_SOR = {("NO3", "NO4"): 1000, ("NO1", "NO3"): 1000, ("NO3", "NO5"): 500}


def vind(twh):
    return {o: twh * a for o, a in FORDELING.items()}


UTBYGGINGER = {
    "+10 TWh vind": {"vind": vind(10)},
    "+20 TWh vind": {"vind": vind(20)},
    "+40 TWh vind": {"vind": vind(40)},
    "+20 TWh forbruk (industri)": {"forbruk": {"NO2": 8, "NO3": 4, "NO4": 8}},
    "+20 TWh vind og +20 TWh forbruk": {"vind": vind(20), "forbruk": {"NO2": 8, "NO3": 4, "NO4": 8}},
    "+1400 MW kabel NO2–DE": {"kabler": {("NO2", "DE-LU"): 1400}},
    "Nett nord–sør": {"kabler": NETT_NORD_SOR},
    "+20 TWh vind og nett nord–sør": {"vind": vind(20), "kabler": NETT_NORD_SOR},
}


VAERAAR_UTBYGGINGER = ["+20 TWh vind", "+20 TWh forbruk (industri)"]


def vaeraar(d):
    """Ingen, ventet og utbygd over værårene: median, 10–90 % og standardavvik mellom årene."""
    tab = {("ingen", ""): scenario.kjor_vaeraar(d, NAVN)[0]}
    print(f"{NAVN}, ingen: median {tab[('ingen', '')]['Norge (EUR/MWh)'].median():.1f}", flush=True)
    for navn in VAERAAR_UTBYGGINGER:
        u = UTBYGGINGER[navn]
        tab[(navn, "forventet")] = scenario.kjor_vaeraar(d, NAVN, forventet=u)[0]
        tab[(navn, "på plass")] = scenario.kjor_vaeraar(utbygging.bygg(d, **u), NAVN)[0]
        print(f"{navn}: forventet {tab[(navn, 'forventet')]['Norge (EUR/MWh)'].median():.1f}, "
              f"på plass {tab[(navn, 'på plass')]['Norge (EUR/MWh)'].median():.1f}", flush=True)
    alle = pd.concat(tab, names=["utbygging", "variant", "værår"])
    alle.to_csv(UT / f"utbygging_vaeraar_{NAVN}_2023.csv", float_format="%.1f")
    rader = {}
    for k, t in tab.items():
        p = t["Norge (EUR/MWh)"]
        q = p.quantile([0.1, 0.5, 0.9])
        rader[k] = {"Norge median": q[0.5], "10 %": q[0.1], "90 %": q[0.9], "std": p.std(),
                    "1996 (tørt)": p[1996], "2015 (vått)": p[2015],
                    "Vannkraft (TWh)": t["Vannkraft Norge (TWh)"].median(),
                    "Nettoeksport (TWh)": t["Nettoeksport Norge (TWh)"].median(),
                    "Fylling 31. des (%)": t["Fylling Norge 31. des (%)"].median(),
                    "Laveste fylling (%)": t["Laveste fylling Norge (%)"].median()}
    sam = pd.DataFrame(rader).T
    sam.to_csv(UT / f"utbygging_vaeraar_sammendrag_{NAVN}_2023.csv", float_format="%.1f")
    pd.set_option("display.width", 200)
    print()
    print(sam.round(1).to_string())


def main():
    d = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    if VAERAAR:
        return vaeraar(d)
    rader = {}
    ds, r = scenario.kjor(d, NAVN)
    rader[("ingen", "")] = scenario.nokkeltall(ds, r)[0]
    print(f"{NAVN}, ingen utbygging: Norge {rader[('ingen', '')]['Norge (EUR/MWh)']:.1f}", flush=True)
    for navn, u in UTBYGGINGER.items():
        ds, r = scenario.kjor(d, NAVN, forventet=u)
        rader[(navn, "forventet")] = scenario.nokkeltall(ds, r)[0]
        ds, r = scenario.kjor(utbygging.bygg(d, **u), NAVN)
        rader[(navn, "på plass")] = scenario.nokkeltall(ds, r)[0]
        print(f"{navn}: forventet {rader[(navn, 'forventet')]['Norge (EUR/MWh)']:.1f}, "
              f"på plass {rader[(navn, 'på plass')]['Norge (EUR/MWh)']:.1f}", flush=True)
    tab = pd.DataFrame(rader).T
    tab.to_csv(UT / f"utbygging_{NAVN}_2023.csv", float_format="%.1f")
    kol = ["Norge (EUR/MWh)", "NO2", "NO4", "Nettoeksport Norge (TWh)", "Vannkraft Norge (TWh)",
           "Fylling Norge 31. des (%)"]
    pd.set_option("display.width", 200)
    print()
    print(tab[kol].round(1).to_string())
    print(f"\n→ {UT.relative_to(DATA.parent)}/utbygging_{NAVN}_2023.csv")


if __name__ == "__main__":
    main()

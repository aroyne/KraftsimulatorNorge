"""
Hvordan utbygging i Norge påvirker prisene, og hvor mye av det som kommer av forventningen alene.

For hver utbygging kjøres scenarioet (standard: normal) tre ganger:
  - ingen:     dagens system, og det ventes ingen endring
  - forventet: dagens system i år, men utbyggingen ventes i årene etter (vannverdiene regnes med den)
  - på plass:  utbyggingen er der i år (og i årene etter)

Resultatene legges i data/privat/scenarioer/ (grunnlaget bygger på Energy-Charts).

Kjør:  python verktoy/utbygging.py [scenario]
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import DATA, inndata, scenario, utbygging  # noqa: E402

NAVN = next((a for a in sys.argv[1:] if a in scenario.SCENARIOER), "normal")
UT = DATA / "privat" / "scenarioer"
FORDELING = {"NO2": 0.5, "NO3": 0.2, "NO4": 0.3}  # ny vind: mest havvind i sør, resten på land i Midt- og Nord-Norge


def vind(twh):
    return {o: twh * a for o, a in FORDELING.items()}


UTBYGGINGER = {
    "+10 TWh vind": {"vind": vind(10)},
    "+20 TWh vind": {"vind": vind(20)},
    "+40 TWh vind": {"vind": vind(40)},
    "+20 TWh forbruk (industri)": {"forbruk": {"NO2": 8, "NO3": 4, "NO4": 8}},
    "+20 TWh vind og +20 TWh forbruk": {"vind": vind(20), "forbruk": {"NO2": 8, "NO3": 4, "NO4": 8}},
    "+1400 MW kabel NO2–DE": {"kabler": {("NO2", "DE-LU"): 1400}},
}


def main():
    d = inndata.lag(2023, med_sverige=True)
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

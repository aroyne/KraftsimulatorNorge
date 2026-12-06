"""
Sammenligner overføringskapasitetene i FRAM med den fysiske flyten i ENTSO-E for ett år.

For hver linje og retning:
  - FRAM-kapasiteten (MW)
  - største flyt og 99-persentilen av flyten (MW)
  - timer med prisforskjell: når prisen er ulik i de to områdene, er linjen full i retning
    mot den dyreste siden. Flyten de timene er da den kapasiteten som faktisk var tilgjengelig.
    Medianen av den flyten er et anslag på den reelle kapasiteten.

Forbehold: fysisk flyt er ikke det samme som handelsflyt (sløyfeflyt gjennom nabonettet), og
markedet kobles på handelskapasitet (NTC eller flytbasert fra slutten av 2024). Linjer med
flere parallelle forbindelser til samme område summeres.

Har ntc.csv (handelskapasiteten gitt til markedet, se hent_entsoe.py) blitt hentet, vises den også.

Kjør:  python verktoy/sjekk_kapasitet.py 2023     # → data/entsoe/2023/kapasitet_sjekk.csv
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import DATA, OMRAADER, SVERIGE  # noqa: E402
from kraftnorge.inndata import linjer_fram  # noqa: E402

TERSKEL = 0.5  # EUR/MWh: prisforskjell som regnes som flaskehals


def main(aar):
    mappe = DATA / "entsoe" / str(aar)
    flyt = pd.read_csv(mappe / "flyt.csv", index_col=0)
    flyt.index = pd.to_datetime(flyt.index, utc=True)
    pris = pd.read_csv(mappe / "priser.csv", index_col=0)
    pris.index = pd.to_datetime(pris.index, utc=True)
    pris = pris.reindex(flyt.index)
    ntc = None
    if (mappe / "ntc.csv").exists():
        ntc = pd.read_csv(mappe / "ntc.csv", index_col=0)
        ntc.index = pd.to_datetime(ntc.index, utc=True)

    linjer = linjer_fram(aar, OMRAADER + SVERIGE)
    rader = []
    for _, r in linjer.iterrows():
        a, b = r["fra"], r["til"]
        for fra, til, kap in [(a, b, r["kap_fram"]), (b, a, r["kap_tilbake"])]:
            k_ut, k_inn = f"{fra}→{til}", f"{til}→{fra}"
            rad_ntc = {}
            if ntc is not None and k_ut in ntc:
                n_ = ntc[k_ut].dropna()
                rad_ntc = {"NTC snitt (MW)": n_.mean(), "NTC 10 % (MW)": n_.quantile(0.1),
                           "NTC maks (MW)": n_.max(), "NTC snitt / FRAM (%)": 100 * n_.mean() / kap if kap else np.nan}
            if k_ut not in flyt and k_inn not in flyt:
                rader.append({"linje": k_ut, "FRAM (MW)": kap, **rad_ntc, "merknad": "ingen flytdata"})
                continue
            netto = flyt.get(k_ut, 0.0) - flyt.get(k_inn, 0.0)  # positiv i retning fra → til
            netto = pd.Series(netto, index=flyt.index).dropna()
            rad = {"linje": k_ut, "FRAM (MW)": kap, **rad_ntc, "maks flyt (MW)": netto.max(),
                   "99 % (MW)": netto.quantile(0.99), "snitt (MW)": netto.clip(lower=0).mean()}
            if fra in pris and til in pris:
                dp = (pris[til] - pris[fra]).reindex(netto.index)
                flaske = dp > TERSKEL  # dyrere på mottakersiden: linjen er full fra → til
                rad["timer med flaskehals (%)"] = 100 * flaske.mean()
                if flaske.sum() > 20:
                    f = netto[flaske]
                    rad["flyt ved flaskehals, median (MW)"] = f.median()
                    rad["flyt ved flaskehals, 90 % (MW)"] = f.quantile(0.9)
                    rad["andel av FRAM (%)"] = 100 * f.median() / kap if kap else np.nan
            rader.append(rad)
    ut = pd.DataFrame(rader).set_index("linje")
    ut.to_csv(mappe / "kapasitet_sjekk.csv", float_format="%.1f")
    pd.set_option("display.width", 250)
    print(ut.round(0).to_string())
    print(f"\n→ {(mappe / 'kapasitet_sjekk.csv').relative_to(DATA.parent)}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2023)

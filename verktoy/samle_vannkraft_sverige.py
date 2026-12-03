"""
Samler den svenske vannkraften i FRAM-datasettet til ett områdemagasin per prisområde (SE1–SE4),
med samme metode som for Norge (se samle_vannkraft.py).

Det finnes ingen kalibrering mot svensk magasinstatistikk ennå (kommer med ENTSO-E-dataene).
Tilsiget skaleres slik at hele Sverige får et normalår på NORMALAAR_TWH, Energiföretagens tall
for normalårsproduksjon (ca. 65 TWh). Fordelingen mellom områdene og gjennom året er FRAMs.

Skriver:
  data/vannkraft/sverige.yaml                            effekt, magasin og tilsig per område
  data/vannkraft/tilsig_sverige_skalert_GWh_per_dag.csv  daglig tilsig 1981–2020, regulerbart/uregulert

Kjør:  python verktoy/samle_vannkraft_sverige.py
"""

import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from samle_vannkraft import UT, akkumulert, daglig_tilsig, del_tilsig, last_fram  # noqa: E402

SVERIGE = ["SE1", "SE2", "SE3", "SE4"]
TERSKEL = 0.05  # samme terskel for regulerende magasin som standard i Norge (ikke kalibrert)
NORMALAAR_TWH = 65.0  # Energiföretagen: normalårsproduksjon fra svensk vannkraft


def main():
    gen, mod, mag, tilsig, _ = last_fram()
    E_akk, omr = akkumulert(mod, gen)
    t = pd.DataFrame({"omraade": omr, "E_akk": E_akk}, index=mod.index)
    t["magasin_GWh"] = mod["Reservoir"].map(mag["Capacity"]).fillna(0.0) * t["E_akk"]
    g = mod.dropna(subset=["Generator"])
    MW_q = g["CapacityRelease"] * g["Generator"].map(gen["EnergyEq"]) * 3.6
    t["effekt_MW"] = g["Generator"].map(gen["pq_maks_MW"]).fillna(MW_q).reindex(t.index).fillna(0.0)
    se = t[t["omraade"].isin(SVERIGE)]

    d = del_tilsig(mod, gen, mag, tilsig, TERSKEL)
    d = d[d["omraade"].isin(SVERIGE)]
    tab = d.pivot_table(index="omraade", columns="type", values="GWh_aar", aggfunc="sum").fillna(0) / 1000
    tab["effekt_MW"] = se.groupby("omraade")["effekt_MW"].sum()
    tab["magasin_TWh"] = se.groupby("omraade")["magasin_GWh"].sum() / 1000
    tab["kraftverk"] = se[se["effekt_MW"] > 0].groupby("omraade").size()
    tab = tab.reindex(SVERIGE).fillna(0.0)
    sum_fram = tab["regulerbart"].sum() + tab["uregulert"].sum()
    skala = NORMALAAR_TWH / sum_fram
    tab.loc["Sverige"] = tab.sum()
    print("FRAM, svensk vannkraft (TWh/år ved normalt tilsig 1991–2020):")
    print(tab.round(2).to_string())
    print(f"\nTilsig i FRAM: {sum_fram:.1f} TWh/år → skaleres med {skala:.3f} til {NORMALAAR_TWH:.0f} TWh/år")

    dag = daglig_tilsig(mod, tilsig, d)
    dag = dag[[f"{o}_{ty}" for o in SVERIGE for ty in ["regulerbart", "uregulert"] if f"{o}_{ty}" in dag]]
    for o in SVERIGE:  # områder uten en av typene får en kolonne med nuller
        for ty in ["regulerbart", "uregulert"]:
            if f"{o}_{ty}" not in dag:
                dag[f"{o}_{ty}"] = 0.0
    dag = dag[[f"{o}_{ty}" for o in SVERIGE for ty in ["regulerbart", "uregulert"]]] * skala
    dag.to_csv(UT / "tilsig_sverige_skalert_GWh_per_dag.csv", float_format="%.3f")

    par = {o: {"effekt_MW": round(float(tab.at[o, "effekt_MW"])),
               "magasin_TWh": round(float(tab.at[o, "magasin_TWh"]), 2),
               "terskel": TERSKEL,
               "tilsig_skala": round(float(skala), 3),
               "tilsig_reg_TWh": round(float(tab.at[o, "regulerbart"] * skala), 2),
               "tilsig_ureg_TWh": round(float(tab.at[o, "uregulert"] * skala), 2)} for o in SVERIGE}
    with open(UT / "sverige.yaml", "w") as f:
        f.write("# Svensk vannkraft per prisområde, fra FRAM (samle_vannkraft_sverige.py).\n"
                f"# Tilsig skalert til {NORMALAAR_TWH:.0f} TWh/år for hele Sverige. Ikke kalibrert mot magasinstatistikk.\n")
        yaml.safe_dump(par, f, sort_keys=False, allow_unicode=True)
    print(f"\n→ {UT / 'sverige.yaml'}")


if __name__ == "__main__":
    main()

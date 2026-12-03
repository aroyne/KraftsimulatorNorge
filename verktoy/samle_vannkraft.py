"""
Samler den detaljerte vannkraften i NVEs FRAM-datasett til ett «områdemagasin» per prisområde.

FRAM-datasettet beskriver vannkraften som moduler (som i EMPS/Samkjøringsmodellen):
hver modul har eget tilsig (Mm³/år), eventuelt et magasin (Mm³) og et kraftverk med
energiekvivalent e (kWh/m³: energien én kubikkmeter vann gir i dette kraftverket).
Vannet som slippes, går videre til neste modul nedstrøms (ReleaseTo).

Energien i vann som ligger i en modul, er derfor ikke bare e for kraftverket der, men summen
for alle kraftverkene vannet passerer på vei mot havet: den akkumulerte energiekvivalenten

    E_akk(modul) = e(eget kraftverk) + E_akk(modulen nedstrøms)

Med den blir
    magasin (GWh)   = magasinvolum (Mm³) × E_akk (kWh/m³)
    tilsig (GWh/år) = tilsig (Mm³/år)    × E_akk (kWh/m³)

Installert effekt (MW) = slukeevne (m³/s) × e (kWh/m³) × 3,6
(m³/s × kWh/m³ = kWh/s = 3600 kW = 3,6 MW). Finnes en PQ-kurve, brukes største effekt der.

Hver modul plasseres i prisområdet til første kraftverk nedstrøms (eller sitt eget).
Moduler uten kraftverk nedstrøms (vann som renner rett i havet) gir ingen energi.

Kjør:  python verktoy/samle_vannkraft.py
"""

from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import yaml

ROT = Path(__file__).resolve().parent.parent
FRAM = ROT / "eksterne_data" / "fram_demo_v0.2"
REF = ROT / "data" / "referanse"
UT = ROT / "data" / "vannkraft"

OMRAADER = ["NO1", "NO2", "NO3", "NO4", "NO5"]

# Et magasin regnes som regulerende hvis det rommer minst denne andelen av årstilsiget
# som renner inn i det (inkludert alt oppstrøms). 5 % ≈ 2,5 uker: mindre magasiner
# (inntaksdammer, døgnregulering) oppfører seg som elvekraft over sesongen.
TERSKEL = 0.05
TERSKLER = [0.0, 0.01, 0.02, 0.05, 0.10, 0.20]


def les(fil):
    return pd.read_excel(FRAM / fil, sheet_name="Data")


def last_fram():
    noder = les("db00_nodes/Power.Nodes.xlsx").set_index("NodeID")
    gen = les("db30_hydropower/Hydropower.Generators.xlsx").set_index("GeneratorID")
    mod = les("db30_hydropower/Hydropower.Modules.xlsx").set_index("ModuleID")
    mag = les("db30_hydropower/Hydropower.Reservoirs.xlsx").set_index("ReservoirID")
    tilsig = les("db30_hydropower/Hydropower.Inflow.xlsx").set_index("InflowID")
    pumper = les("db30_hydropower/Hydropower.Pumps.xlsx")
    with open(FRAM / "db32_hydropower_curves/Hydropower.pqcurves.yaml") as f:
        pq = yaml.safe_load(f)
    pq.pop("Metadata", None)
    gen["omraade"] = noder.loc[gen["PowerNode"], "Elspot"].values
    gen["pq_maks_MW"] = gen["PQCurve"].map(lambda k: max(pq[k]["Power"]) if isinstance(k, str) and k in pq else np.nan)
    pumper["omraade"] = noder.loc[pumper["PowerNode"], "Elspot"].values
    return gen, mod, mag, tilsig, pumper


def akkumulert(mod, gen):
    """E_akk og prisområde for hver modul, ved å følge vannet nedstrøms."""
    e_egen = mod["Generator"].map(gen["EnergyEq"]).fillna(0.0)
    omr_egen = mod["Generator"].map(gen["omraade"])
    E, omr = {}, {}

    def finn(m, sti=()):
        if m in E:
            return E[m], omr[m]
        if m in sti:  # sløyfe (skal ikke skje)
            raise RuntimeError(f"Sløyfe i vannveiene ved {m}")
        ned = mod.at[m, "ReleaseTo"]
        if isinstance(ned, str) and ned in mod.index:
            E_ned, omr_ned = finn(ned, sti + (m,))
        else:
            E_ned, omr_ned = 0.0, None
        E[m] = e_egen[m] + E_ned
        omr[m] = omr_egen[m] if isinstance(omr_egen[m], str) else omr_ned
        return E[m], omr[m]

    for m in mod.index:
        finn(m)
    return pd.Series(E), pd.Series(omr)


def nedstroms(mod):
    """Liste over moduler vannet passerer (inkludert modulen selv), for hver modul."""
    sti = {}
    for m in mod.index:
        s, k = [], m
        while isinstance(k, str) and k in mod.index and k not in s:
            s.append(k)
            k = mod.at[k, "ReleaseTo"]
        sti[m] = s
    return sti


def reguleringsgrad(mod, mag, tilsig, sti):
    """Magasin / samlet årstilsig oppstrøms (inkl. eget), for hver modul med magasin."""
    vol = mod["Inflow"].map(tilsig["YearlyVolume"]).fillna(0.0)
    oppstroms = pd.Series(0.0, index=mod.index)
    for m, s in sti.items():
        for k in s:
            oppstroms[k] += vol[m]
    M = mod["Reservoir"].map(mag["Capacity"]).fillna(0.0)
    return (M / oppstroms.replace(0, np.nan)).fillna(0.0)


def del_tilsig(mod, gen, mag, tilsig, terskel):
    """Fordel energien i tilsiget til hver modul på kraftverk, prisområde og regulerbart/uregulert.

    Tilsig til modul m renner gjennom kraftverkene i sti[m]. Energien i kraftverkene FØR første
    regulerende magasin (reguleringsgrad ≥ terskel) er uregulert; fra og med det magasinet er den
    regulerbar. Returnerer en tabell med én rad per (tilsigsmodul, prisområde, type) med
    GWh/år ved normalt tilsig.
    """
    sti = nedstroms(mod)
    rg = reguleringsgrad(mod, mag, tilsig, sti)
    regulerende = rg >= terskel if terskel > 0 else rg > 0
    e = mod["Generator"].map(gen["EnergyEq"]).fillna(0.0)
    omr = mod["Generator"].map(gen["omraade"])
    vol = mod["Inflow"].map(tilsig["YearlyVolume"]).fillna(0.0)
    rader = []
    for m, s in sti.items():
        if vol[m] == 0:
            continue
        regulert = False
        for k in s:
            regulert = regulert or regulerende[k]
            if e[k] > 0:
                rader.append((m, omr[k], "regulerbart" if regulert else "uregulert", vol[m] * e[k]))
    return pd.DataFrame(rader, columns=["modul", "omraade", "type", "GWh_aar"])


def daglig_tilsig(mod, tilsig, fordeling):
    """Daglige serier (GWh/dag) per område og type, 1981–2020.

    fordeling: resultatet fra del_tilsig (filtrert til Norge). Hver moduls normaliserte
    tilsigsprofil vektes med energien modulen gir i hvert område og av hver type.
    """
    with h5py.File(FRAM / "db31_hydropower_time_vectors/Hydropower.Inflow.profiles.h5") as h:
        tid = pd.to_datetime([x.decode() for x in h["common_index"][:]])
        prof = {k: h["vectors"][k][:] for k in h["vectors"]}
    normal = (tid >= "1991-01-01") & (tid < "2021-01-01")
    pid = mod["Inflow"].map(tilsig["InflowProfileID"])
    serier = {}
    for (o, ty), gr in fordeling.groupby(["omraade", "type"]):
        s = np.zeros(len(tid))
        for m, GWh in zip(gr["modul"], gr["GWh_aar"]):
            p = prof[pid[m]]
            s += GWh * p / p[normal].mean() / 365.25
        serier[f"{o}_{ty}"] = s
    return pd.DataFrame(serier, index=tid)



def main():
    UT.mkdir(parents=True, exist_ok=True)
    gen, mod, mag, tilsig, pumper = last_fram()
    E_akk, omr = akkumulert(mod, gen)

    t = pd.DataFrame(index=mod.index)
    t["omraade"] = omr
    t["E_akk_kWh_per_m3"] = E_akk
    t["magasin_Mm3"] = mod["Reservoir"].map(mag["Capacity"]).fillna(0.0)
    t["tilsig_Mm3_aar"] = mod["Inflow"].map(tilsig["YearlyVolume"]).fillna(0.0)
    t["InflowProfileID"] = mod["Inflow"].map(tilsig["InflowProfileID"])
    t["magasin_GWh"] = t["magasin_Mm3"] * t["E_akk_kWh_per_m3"]
    t["tilsig_GWh_aar"] = t["tilsig_Mm3_aar"] * t["E_akk_kWh_per_m3"]
    # Installert effekt per kraftverk (modul med generator)
    g = mod.dropna(subset=["Generator"])
    e = g["Generator"].map(gen["EnergyEq"])
    MW_q = g["CapacityRelease"] * e * 3.6
    MW_pq = g["Generator"].map(gen["pq_maks_MW"])
    t["effekt_MW"] = MW_pq.fillna(MW_q).reindex(t.index).fillna(0.0)
    t["Watershed"] = mod["Watershed"]

    no = t[t["omraade"].isin(OMRAADER)].copy()
    uten = t[t["omraade"].isna()]
    print(f"Moduler i Norge: {len(no)}  (uten kraftverk nedstrøms, alle land: {len(uten)}, "
          f"tilsig {uten['tilsig_Mm3_aar'].sum():.0f} Mm³/år)")
    no.to_csv(UT / "moduler_norge.csv")

    pump = pumper[pumper["omraade"].isin(OMRAADER)].groupby("omraade")["PowerCapacity"].sum()

    fram = no.groupby("omraade").agg(
        effekt_MW=("effekt_MW", "sum"),
        magasin_TWh=("magasin_GWh", lambda x: x.sum() / 1000),
        kraftverk=("effekt_MW", lambda x: int((x > 0).sum())),
    )
    # Tilsig (energi) fordelt etter hvor kraftverkene ligger: vann kan renne gjennom kraftverk
    # i flere prisområder (f.eks. fra vestre Buskerud i NO5 og ned i NO1)
    fordeling = del_tilsig(mod, gen, mag, tilsig, 0.0)
    fordeling = fordeling[fordeling["omraade"].isin(OMRAADER)]
    fram["tilsig_TWh_aar"] = fordeling.groupby("omraade")["GWh_aar"].sum() / 1000
    fram["pumpe_MW"] = pump.reindex(fram.index).fillna(0.0)
    fram.loc["Norge"] = fram.sum()

    # --- Referanse fra NVE -------------------------------------------------
    kv = pd.read_csv(REF / "nve_vannkraftverk.csv")
    kv["omraade"] = "NO" + kv["ElspotomraadeNummer"].astype(str)
    nve = kv.groupby("omraade").agg(effekt_MW=("MaksYtelse", "sum"),
                                    midprod_TWh=("MidProd_91_20", lambda x: x.sum() / 1000),
                                    kraftverk=("MaksYtelse", "size"))
    nve.loc["Norge"] = nve.sum()
    ms = pd.read_csv(REF / "nve_magasinstatistikk.csv")
    siste = ms[ms["dato_Id"] == ms["dato_Id"].max()]
    kap = siste[siste["omrType"] == "EL"].set_index("omrnr")["kapasitet_TWh"]
    nve["magasin_TWh"] = [kap.get(int(o[-1])) for o in nve.index[:-1]] + [siste.loc[siste["omrType"] == "NO", "kapasitet_TWh"].iloc[0]]

    sml = pd.DataFrame({
        "Effekt FRAM (MW)": fram["effekt_MW"], "Effekt NVE (MW)": nve["effekt_MW"],
        "Magasin FRAM (TWh)": fram["magasin_TWh"], "Magasin NVE (TWh)": nve["magasin_TWh"],
        "Tilsig FRAM (TWh/år)": fram["tilsig_TWh_aar"], "Middelprod. NVE 1991–2020 (TWh/år)": nve["midprod_TWh"],
        "Kraftverk FRAM": fram["kraftverk"], "Kraftverk NVE": nve["kraftverk"],
        "Pumpe FRAM (MW)": fram["pumpe_MW"],
    })
    sml["Magasin / tilsig FRAM"] = sml["Magasin FRAM (TWh)"] / sml["Tilsig FRAM (TWh/år)"]
    sml.to_csv(UT / "omraader_sammenligning.csv", float_format="%.2f")
    pd.set_option("display.width", 250)
    print(sml.round(1).to_string())

    # Tidsserier for tilsig per område
    dag0 = daglig_tilsig(mod, tilsig, fordeling)
    prof = pd.DataFrame({o: dag0[[c for c in dag0.columns if c.startswith(o)]].sum(axis=1) for o in OMRAADER})
    prof.to_csv(UT / "tilsig_GWh_per_dag.csv", float_format="%.2f")
    aar = prof.groupby(prof.index.year).sum() / 1000
    aar = aar.loc[1981:2020]
    aar["Norge"] = aar.sum(axis=1)
    aar.to_csv(UT / "tilsig_TWh_per_aar.csv", float_format="%.2f")
    print("\nÅrstilsig (TWh), Norge: snitt 1991–2020 = %.1f, min = %.1f (%d), maks = %.1f (%d)" % (
        aar.loc[1991:2020, "Norge"].mean(), aar["Norge"].min(), aar["Norge"].idxmin(),
        aar["Norge"].max(), aar["Norge"].idxmax()))
    print(aar.loc[[1996, 2003, 2010, 2011, 2015, 2018, 2020]].round(1).to_string())

    # --- Regulerbart og uregulert tilsig -------------------------------------
    print("\nUregulert andel av tilsiget (energi) for ulike terskler for reguleringsgrad:")
    rader = {}
    for terskel in TERSKLER:
        d = del_tilsig(mod, gen, mag, tilsig, terskel)
        d = d[d["omraade"].isin(OMRAADER)]
        p = d.pivot_table(index="omraade", columns="type", values="GWh_aar", aggfunc="sum").fillna(0) / 1000
        p.loc["Norge"] = p.sum()
        rader[f"≥ {terskel:.0%}" if terskel else "> 0"] = p["uregulert"] / (p["uregulert"] + p["regulerbart"])
    sens = pd.DataFrame(rader)
    sens.to_csv(UT / "uregulert_andel_terskler.csv", float_format="%.3f")
    print((sens * 100).round(0).to_string())

    d = del_tilsig(mod, gen, mag, tilsig, TERSKEL)
    d = d[d["omraade"].isin(OMRAADER)]
    tab = d.pivot_table(index="omraade", columns="type", values="GWh_aar", aggfunc="sum").fillna(0) / 1000
    tab.loc["Norge"] = tab.sum()
    tab["uregulert_andel"] = tab["uregulert"] / (tab["uregulert"] + tab["regulerbart"])
    tab["magasin_TWh"] = fram["magasin_TWh"]
    tab["magasin_per_regulerbart"] = tab["magasin_TWh"] / tab["regulerbart"]
    tab.to_csv(UT / "tilsig_regulerbart_uregulert.csv", float_format="%.3f")
    print(f"\nValgt terskel {TERSKEL:.0%} (TWh/år ved normalt tilsig 1991–2020):")
    print(tab.round(2).to_string())

    dag = daglig_tilsig(mod, tilsig, d)
    dag.to_csv(UT / "tilsig_GWh_per_dag_regulerbart_uregulert.csv", float_format="%.3f")
    normal = (dag.index >= "1991-01-01") & (dag.index < "2021-01-01")

    # Sesong: andel av årets tilsig per måned (snitt 1991–2020)
    mnd = dag.loc[normal].groupby(dag.index[normal].month).sum()
    mnd = mnd / mnd.sum()
    mnd.to_csv(UT / "tilsig_maanedsandel.csv", float_format="%.4f")
    print("\nMånedsandel av årstilsiget (%), snitt 1991–2020:")
    print((mnd * 100).round(1).to_string())


if __name__ == "__main__":
    main()

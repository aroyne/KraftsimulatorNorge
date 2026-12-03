"""
Skalering av vannkraften til NVEs tall og kalibrering av en enkel magasinmodell per prisområde
mot NVEs ukentlige magasinfylling.

Skalering (per prisområde):
  - tilsig: slik at snittet 1991–2020 = NVEs middelproduksjon 1991–2020
  - effekt: NVEs samlede maksytelse
  - magasin: NVEs magasinkapasitet (magasinstatistikken)

Magasinmodell (per prisområde, døgnoppløsning):
  Ønsket produksjon følger forbruket (FRAM-profilen for samme værår) og justeres etter hvor fullt
  magasinet er i forhold til normalt for årstiden:

      ønsket(t) = snittilsig × forbruksprofil(t) × exp((fylling(t) − normalfylling(t)) / σ)

  Uregulert tilsig produseres når det kommer (det som overstiger effekten, renner over).
  Magasinene dekker resten: regulert(t) = ønsket(t) − uregulert(t), innenfor 0, effekt og vann i magasinet.
  Blir magasinet fullt, renner resten over (flomtap).

  Normalfyllingen er medianen av NVEs fyllingsgrad per uke (1995–2025). Dette er samme logikk som
  vannverdien i Energia: lav fylling → vannet er mer verdt → produser mindre.

Kalibrering: terskel for regulerende magasin (fra samle_vannkraft.py) og σ, per område.
Tilpasses på 1996–2010 og testes på 2011–2020. Målet er avvik (RMSE) i fyllingsgrad.
Referanse: «klimatologi» = å gjette normalfyllingen hver uke. Ferdighet = 1 − RMSE_modell / RMSE_klimatologi.

Kjør:  python verktoy/kalibrer_magasin.py   (etter hent_nve_referanse.py)
"""

import sys
from pathlib import Path

import h5py
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

import samle_vannkraft as sv

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge.vannkraft import normalfylling  # noqa: E402

ROT = sv.ROT
REF = ROT / "data" / "referanse"
UT = ROT / "data" / "vannkraft"
FIG = ROT / "notater" / "figurer"
OMRAADER = sv.OMRAADER

TERSKLER = [0.0, 0.01, 0.02, 0.05, 0.10, 0.20, 0.30]
SIGMAER = [0.03, 0.05, 0.10, 0.20, 0.40, 1.00]
TILPASNING = ("1996-01-01", "2010-12-31")
TEST = ("2011-01-01", "2020-12-31")
START = "1995-01-08"  # første uke i magasinstatistikken
SLUTT = "2020-12-31"  # siste dag med tilsig i FRAM


# ---------------------------------------------------------------------------
# Referansetall fra NVE
# ---------------------------------------------------------------------------

def nve_referanse():
    kv = pd.read_csv(REF / "nve_vannkraftverk.csv")
    kv["omraade"] = "NO" + kv["ElspotomraadeNummer"].astype(str)
    g = kv.groupby("omraade")
    ref = pd.DataFrame({"effekt_MW": g["MaksYtelse"].sum(), "midprod_GWh": g["MidProd_91_20"].sum()})
    ms = pd.read_csv(REF / "nve_magasinstatistikk.csv")
    el = ms[ms["omrType"] == "EL"].copy()
    el["omraade"] = "NO" + el["omrnr"].astype(str)
    el["dato"] = pd.to_datetime(el["dato_Id"])
    siste = el[el["dato"] == el["dato"].max()].set_index("omraade")
    ref["magasin_GWh"] = siste["kapasitet_TWh"] * 1000
    fylling = el.pivot_table(index="dato", columns="omraade", values="fyllingsgrad")
    return ref.loc[OMRAADER], fylling



def forbruksprofil(dager):
    """Daglig forbruksprofil per område (snitt 1 per år), fra FRAMs værårsprofiler."""
    with h5py.File(sv.FRAM / "db50_demand/Demand.Consumers.profiles.weatheryears.h5") as h:
        tid = pd.to_datetime([x.decode() for x in h["common_index"][:]])
        df = pd.DataFrame({o: h["vectors"][f"{o}_consumption_profile"][:] for o in OMRAADER}, index=tid)
    d = df.resample("D").sum()
    d = d / d.groupby(d.index.year).transform("mean")
    return d.reindex(dager).ffill()


# ---------------------------------------------------------------------------
# Magasinmodellen
# ---------------------------------------------------------------------------

def simuler(reg, ureg, profil, normal, M_GWh, C_GWh_dag, sigma, fylling0):
    """Ett område, døgn for døgn. Returnerer fyllingsgrad, produksjon og flomtap (GWh/dag)."""
    n = len(reg)
    snitt = reg.mean() + ureg.mean()
    M = fylling0 * M_GWh
    f = np.empty(n)
    prod = np.empty(n)
    flom = np.empty(n)
    for t in range(n):
        u = min(ureg[t], C_GWh_dag)
        tap = ureg[t] - u
        onsket = snitt * profil[t] * np.exp((M / M_GWh - normal[t]) / sigma)
        r = min(max(onsket - u, 0.0), C_GWh_dag - u, M + reg[t])
        M = M + reg[t] - r
        if M > M_GWh:
            tap += M - M_GWh
            M = M_GWh
        f[t] = M / M_GWh
        prod[t] = u + r
        flom[t] = tap
    return f, prod, flom


def rmse(sim, obs, periode):
    s = sim.loc[periode[0]:periode[1]]
    o = obs.loc[periode[0]:periode[1]]
    felles = s.index.intersection(o.dropna().index)
    return float(np.sqrt(np.mean((s[felles] - o[felles]) ** 2)))


def main():
    ref, fylling = nve_referanse()
    dager = pd.date_range(START, SLUTT, freq="D")
    normal = normalfylling(fylling, dager)
    profil = forbruksprofil(dager)

    gen, mod, mag, tilsig, _ = sv.last_fram()
    E_akk, omr = sv.akkumulert(mod, gen)

    # Effekt i FRAM per område (til skaleringsfaktoren)
    g = mod.dropna(subset=["Generator"])
    MW = (g["Generator"].map(gen["pq_maks_MW"]).fillna(g["CapacityRelease"] * g["Generator"].map(gen["EnergyEq"]) * 3.6))
    fram_MW = MW.groupby(g["Generator"].map(gen["omraade"])).sum().reindex(OMRAADER)

    # Daglige tilsigsserier for hver terskel, skalert til NVEs middelproduksjon
    serier, faktor = {}, None
    for th in TERSKLER:
        d = sv.del_tilsig(mod, gen, mag, tilsig, th)
        d = d[d["omraade"].isin(OMRAADER)]
        dag = sv.daglig_tilsig(mod, tilsig, d)
        if faktor is None:  # samme for alle terskler (totalen endres ikke)
            normal_periode = dag.loc["1991":"2020"]
            tot = {o: normal_periode[[f"{o}_regulerbart", f"{o}_uregulert"]].sum(axis=1).mean() * 365.25 for o in OMRAADER}
            faktor = pd.Series({o: ref.at[o, "midprod_GWh"] / tot[o] for o in OMRAADER})
        for o in OMRAADER:
            dag[f"{o}_regulerbart"] *= faktor[o]
            dag[f"{o}_uregulert"] *= faktor[o]
        serier[th] = dag.reindex(dager)
    print("Skaleringsfaktor tilsig:", faktor.round(3).to_dict())
    print("Skaleringsfaktor effekt:", (ref["effekt_MW"] / fram_MW).round(3).to_dict())

    # Observert fylling, daglig indeks (bare målte datoer)
    obs = fylling.reindex(dager)

    rader = []
    for o in OMRAADER:
        M_GWh = ref.at[o, "magasin_GWh"]
        C = ref.at[o, "effekt_MW"] * 24 / 1000
        f0 = fylling[o].iloc[0]
        kl = pd.Series(normal[o].values, index=dager)
        for th in TERSKLER:
            reg = serier[th][f"{o}_regulerbart"].values
            ureg = serier[th][f"{o}_uregulert"].values
            for s in SIGMAER:
                f, _, flom = simuler(reg, ureg, profil[o].values, normal[o].values, M_GWh, C, s, f0)
                sim = pd.Series(f, index=dager)
                rader.append({"omraade": o, "terskel": th, "sigma": s,
                              "rmse_tilpasning": rmse(sim, obs[o], TILPASNING), "rmse_test": rmse(sim, obs[o], TEST),
                              "flomtap_TWh_aar": flom.sum() / 1000 / (len(dager) / 365.25)})
        rader.append({"omraade": o, "terskel": np.nan, "sigma": np.nan,
                      "rmse_tilpasning": rmse(kl, obs[o], TILPASNING), "rmse_test": rmse(kl, obs[o], TEST),
                      "flomtap_TWh_aar": np.nan})
    res = pd.DataFrame(rader)
    res.to_csv(UT / "kalibrering_rutenett.csv", index=False, float_format="%.4f")

    # Beste parametre per område (på tilpasningsperioden)
    beste = []
    for o in OMRAADER:
        r = res[(res["omraade"] == o) & res["terskel"].notna()]
        b = r.loc[r["rmse_tilpasning"].idxmin()]
        kl = res[(res["omraade"] == o) & res["terskel"].isna()].iloc[0]
        beste.append({
            "omraade": o, "terskel": b["terskel"], "sigma": b["sigma"],
            "rmse_tilpasning": b["rmse_tilpasning"], "rmse_test": b["rmse_test"],
            "rmse_klima_tilpasning": kl["rmse_tilpasning"], "rmse_klima_test": kl["rmse_test"],
            "ferdighet_test": 1 - b["rmse_test"] / kl["rmse_test"],
            "flomtap_TWh_aar": b["flomtap_TWh_aar"],
        })
    beste = pd.DataFrame(beste).set_index("omraade")
    pd.set_option("display.width", 220)
    print("\nBeste parametre (tilpasset 1996–2010, testet 2011–2020). RMSE i fyllingsgrad (0–1):")
    print(beste.round(3).to_string())

    # Hvor flat er RMSE i terskel? (beste σ for hver terskel)
    flat = (res[res["terskel"].notna()].groupby(["omraade", "terskel"])["rmse_tilpasning"].min().unstack())
    print("\nBeste RMSE (tilpasning) for hver terskel:")
    print(flat.round(3).to_string())

    # Lagre områdeparametre
    param = {}
    for o in OMRAADER:
        th = float(beste.at[o, "terskel"])
        d = sv.del_tilsig(mod, gen, mag, tilsig, th)
        d = d[d["omraade"] == o]
        reg_TWh = d.loc[d["type"] == "regulerbart", "GWh_aar"].sum() * faktor[o] / 1000
        ureg_TWh = d.loc[d["type"] == "uregulert", "GWh_aar"].sum() * faktor[o] / 1000
        param[o] = {
            "effekt_MW": round(float(ref.at[o, "effekt_MW"]), 0),
            "magasin_TWh": round(float(ref.at[o, "magasin_GWh"]) / 1000, 2),
            "tilsig_regulerbart_TWh": round(float(reg_TWh), 2),
            "tilsig_uregulert_TWh": round(float(ureg_TWh), 2),
            "skalering_tilsig": round(float(faktor[o]), 3),
            "skalering_effekt": round(float(ref.at[o, "effekt_MW"] / fram_MW[o]), 3),
            "terskel_regulerende_magasin": th,
            "sigma": float(beste.at[o, "sigma"]),
        }
    with open(UT / "omraader.yaml", "w") as fil:
        fil.write("# Vannkraft per prisområde, skalert til NVE og kalibrert mot magasinfylling.\n"
                  "# Laget av verktoy/kalibrer_magasin.py. Tilsig: normalår 1991–2020.\n")
        yaml.safe_dump(param, fil, allow_unicode=True, sort_keys=False)
    beste.to_csv(UT / "kalibrering_beste.csv", float_format="%.4f")

    # Lagre skalerte serier (hele 1981–2020) for valgte terskler
    alle = {}
    for o in OMRAADER:
        th = param[o]["terskel_regulerende_magasin"]
        d = sv.del_tilsig(mod, gen, mag, tilsig, th)
        d = d[d["omraade"] == o]
        full = sv.daglig_tilsig(mod, tilsig, d) * faktor[o]
        alle[f"{o}_regulerbart"] = full[f"{o}_regulerbart"]
        alle[f"{o}_uregulert"] = full[f"{o}_uregulert"]
    pd.DataFrame(alle).to_csv(UT / "tilsig_skalert_GWh_per_dag.csv", float_format="%.3f")

    # Figur: observert og simulert fylling
    fig, akser = plt.subplots(5, 1, figsize=(13, 12), sharex=True)
    for ax, o in zip(akser, OMRAADER):
        th, s = param[o]["terskel_regulerende_magasin"], param[o]["sigma"]
        f, _, _ = simuler(serier[th][f"{o}_regulerbart"].values, serier[th][f"{o}_uregulert"].values,
                          profil[o].values, normal[o].values, ref.at[o, "magasin_GWh"],
                          ref.at[o, "effekt_MW"] * 24 / 1000, s, fylling[o].iloc[0])
        ax.plot(dager, normal[o] * 100, color="0.75", lw=0.8, label="Normal (median)")
        ax.plot(fylling.loc[:SLUTT].index, fylling.loc[:SLUTT, o] * 100, color="#2a6f97", lw=1.0, label="NVE (målt)")
        ax.plot(dager, f * 100, color="#e07a5f", lw=1.0, label="Modell")
        ax.axvline(pd.Timestamp(TEST[0]), color="k", lw=0.6, ls=":")
        ax.set_ylabel(f"{o}\nfylling (%)")
        ax.set_ylim(0, 100)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_title(f"{o}: terskel {th:.0%}, σ = {s}. Ferdighet i testperioden: {beste.at[o, 'ferdighet_test']:.0%}",
                     fontsize=9, loc="left")
    akser[0].legend(frameon=False, ncol=3, loc="lower left", fontsize=8)
    akser[-1].text(pd.Timestamp("2011-03-01"), 5, "testperiode →", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIG / "magasin_kalibrering.png", dpi=120)


if __name__ == "__main__":
    main()

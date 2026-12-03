"""
Kontroll av tilsiget i FRAM-datasettet mot en energibalanse fra offisielle tall.

NVEs «nyttbart tilsig» publiseres bare i en interaktiv Power BI-rapport. Fra 2015 beregner NVE det
fra kraftproduksjon og magasinfylling. Den samme balansen kan settes opp for hele Norge per år:

    nyttbart tilsig ≈ vannkraftproduksjon − pumpekraftforbruk + (magasin ved årets slutt − ved forrige års slutt)

- Vannkraftproduksjon og pumpekraftforbruk: SSB tabell 08307 (GWh per år)
- Magasinfylling: NVEs magasinstatistikk (TWh, ukentlig), siste uke i hvert år

Nyttbart tilsig er netto: flomtap (vann som renner over) og minstevannføring er trukket fra.
FRAM-tilsiget er brutto (alt vann som renner inn). FRAM bør derfor ligge noe over, mest i våte år.

Kjør:  python verktoy/sjekk_tilsig.py   (etter samle_vannkraft.py og hent_nve_referanse.py)
"""

import json
import urllib.request
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROT = Path(__file__).resolve().parent.parent
REF = ROT / "data" / "referanse"
VK = ROT / "data" / "vannkraft"
FIG = ROT / "notater" / "figurer"

SSB_URL = "https://data.ssb.no/api/v0/no/table/08307"


def hent_ssb():
    sporring = {
        "query": [{"code": "ContentsCode", "selection": {"filter": "item", "values": ["VannKraft", "Pumpekraftforbruk"]}}],
        "response": {"format": "json-stat2"},
    }
    req = urllib.request.Request(SSB_URL, data=json.dumps(sporring).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as svar:
        d = json.load(svar)
    aar = list(d["dimension"]["Tid"]["category"]["index"])
    var = list(d["dimension"]["ContentsCode"]["category"]["index"])
    verdier = np.array(d["value"], dtype=float).reshape(len(var), len(aar))
    df = pd.DataFrame(verdier.T, index=pd.Index(aar, name="aar").astype(int), columns=var) / 1000  # TWh
    df.to_csv(REF / "ssb_08307_vannkraft_pumpe_TWh.csv", float_format="%.3f")
    return df


def magasin_aarsslutt():
    ms = pd.read_csv(REF / "nve_magasinstatistikk.csv")
    no = ms[ms["omrType"] == "NO"].copy()
    no["dato"] = pd.to_datetime(no["dato_Id"])
    no = no.sort_values("dato")
    # Siste måling i hvert kalenderår
    return no.groupby(no["dato"].dt.year).last()["fylling_TWh"]


def main():
    ssb = hent_ssb()
    mag = magasin_aarsslutt()
    dmag = mag.diff()
    bal = pd.DataFrame({
        "vannkraft_TWh": ssb["VannKraft"],
        "pumpe_TWh": ssb["Pumpekraftforbruk"].fillna(0),
        "delta_magasin_TWh": dmag,
    }).dropna()
    bal["nyttbart_tilsig_TWh"] = bal["vannkraft_TWh"] - bal["pumpe_TWh"] + bal["delta_magasin_TWh"]

    fram = pd.read_csv(VK / "tilsig_TWh_per_aar.csv", index_col=0)["Norge"]
    bal["FRAM_tilsig_TWh"] = fram
    bal["differanse_TWh"] = bal["FRAM_tilsig_TWh"] - bal["nyttbart_tilsig_TWh"]
    bal["forhold"] = bal["FRAM_tilsig_TWh"] / bal["nyttbart_tilsig_TWh"]
    bal.to_csv(VK / "tilsig_kontroll_energibalanse.csv", float_format="%.2f")

    felles = bal.dropna()
    pd.set_option("display.width", 200)
    print(bal.round(1).to_string())
    r = np.corrcoef(felles["FRAM_tilsig_TWh"], felles["nyttbart_tilsig_TWh"])[0, 1]
    print(f"\nFelles år {felles.index.min()}–{felles.index.max()} (n = {len(felles)}):")
    print(f"  snitt FRAM = {felles['FRAM_tilsig_TWh'].mean():.1f} TWh, snitt balanse = {felles['nyttbart_tilsig_TWh'].mean():.1f} TWh")
    print(f"  snittdifferanse = {felles['differanse_TWh'].mean():.1f} TWh, forhold = {felles['forhold'].mean():.3f}")
    print(f"  standardavvik FRAM = {felles['FRAM_tilsig_TWh'].std():.1f}, balanse = {felles['nyttbart_tilsig_TWh'].std():.1f}")
    print(f"  korrelasjon r = {r:.3f}")
    # Lineær sammenheng: differanse mot tilsig (flomtap bør øke i våte år)
    k = np.polyfit(felles["FRAM_tilsig_TWh"], felles["differanse_TWh"], 1)
    print(f"  differanse ≈ {k[0]:.3f} × FRAM-tilsig + {k[1]:.1f}")

    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].plot(bal.index, bal["nyttbart_tilsig_TWh"], "o-", label="Energibalanse (SSB + NVE)", color="#2a6f97")
    ax[0].plot(bal.index, bal["FRAM_tilsig_TWh"], "s-", label="FRAM-datasettet", color="#e07a5f")
    ax[0].set_ylabel("TWh per år")
    ax[0].set_title("Tilsig i Norge")
    ax[0].legend(frameon=False)
    ax[1].scatter(felles["nyttbart_tilsig_TWh"], felles["FRAM_tilsig_TWh"], color="#2a6f97")
    for a, rad in felles.iterrows():
        ax[1].annotate(str(a), (rad["nyttbart_tilsig_TWh"], rad["FRAM_tilsig_TWh"]), fontsize=7, xytext=(3, 3), textcoords="offset points")
    lim = [felles[["nyttbart_tilsig_TWh", "FRAM_tilsig_TWh"]].min().min() - 5, felles[["nyttbart_tilsig_TWh", "FRAM_tilsig_TWh"]].max().max() + 5]
    ax[1].plot(lim, lim, "k--", lw=0.8, label="1:1")
    ax[1].set_xlabel("Energibalanse (TWh)")
    ax[1].set_ylabel("FRAM (TWh)")
    ax[1].set_title(f"Samme år (r = {r:.2f})")
    ax[1].legend(frameon=False)
    for a in ax:
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG / "tilsig_kontroll.png", dpi=130)


if __name__ == "__main__":
    main()

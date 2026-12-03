"""
Henter timepriser (day-ahead) per prisområde og norsk produksjon per type for ett år fra
Energy-Charts (Fraunhofer ISE), https://api.energy-charts.info.

LISENS: Varierer per område. Priser fra SMARD (Bundesnetzagentur) er CC BY 4.0. Andre priser
(bl.a. NO1, NO3–NO5, SE1–SE3, FI) er merket «for private and internal use only» (Nord Pool).
Dataene lagres derfor i data/privat/, som holdes utenfor git, og brukes bare til kalibrering
og kontroll. De skal ikke publiseres eller inngå i en offentlig app.

Kjør:  python verktoy/hent_energy_charts.py 2023           # priser, Norge og Sverige
       python verktoy/hent_energy_charts.py 2023 sverige   # bare svensk produksjon og utveksling
"""

import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

UT = Path(__file__).resolve().parent.parent / "data" / "privat"
API = "https://api.energy-charts.info"
OMRAADER = ["NO1", "NO2", "NO3", "NO4", "NO5", "SE1", "SE2", "SE3", "SE4", "FI",
            "DK1", "DK2", "DE-LU", "NL", "GB", "PL", "EE", "LT"]


def hent(url, forsok=6):
    for i in range(forsok):
        try:
            with urllib.request.urlopen(url, timeout=120) as svar:
                return json.load(svar)
        except urllib.error.HTTPError as e:
            if e.code == 429:  # for mange forespørsler: vent og prøv igjen
                time.sleep(20 * (i + 1))
                continue
            raise
    raise RuntimeError(f"Ga opp: {url}")


def main(aar):
    UT.mkdir(parents=True, exist_ok=True)
    start = f"{aar}-01-01T00:00%2B01:00"
    slutt = f"{aar}-12-31T23:59%2B01:00"

    priser, lisens = {}, {}
    for b in OMRAADER:
        try:
            d = hent(f"{API}/price?bzn={b}&start={start}&end={slutt}")
        except Exception as e:  # noqa: BLE001
            print(f"  {b}: feilet ({e})")
            continue
        s = pd.Series(d["price"], index=pd.to_datetime(d["unix_seconds"], unit="s", utc=True), dtype=float)
        priser[b] = s
        lisens[b] = d.get("license_info", "")[:80]
        print(f"  {b}: {len(s)} verdier, snitt {s.mean():.1f} EUR/MWh | {lisens[b][:50]}")
        time.sleep(6)
    df = pd.DataFrame(priser)
    # Noen områder har kvartersoppløsning fra okt. 2025; gjør alt om til timer
    df = df.resample("h").mean()
    df.index = df.index.tz_convert("Etc/GMT-1")  # norsk normaltid (UTC+1), som i Energia
    df.to_csv(UT / f"priser_{aar}.csv", float_format="%.2f")
    pd.Series(lisens).to_csv(UT / f"priser_{aar}_lisens.csv", header=["lisens"])

    for land, navn_prod, navn_utv in LAND:
        time.sleep(6)
        hent_land(land, aar, navn_prod, navn_utv)


# Land: (kode hos Energy-Charts, filnavn for produksjon, filnavn for utveksling)
LAND = [("no", "norge_produksjon", "utveksling"), ("se", "sverige_produksjon", "utveksling_sverige")]


def hent_land(land, aar, navn_prod, navn_utv):
    """Produksjon per type og forbruk (MW), og fysisk utveksling per naboland (MW, positiv = import)."""
    start = f"{aar}-01-01T00:00%2B01:00"
    slutt = f"{aar}-12-31T23:59%2B01:00"
    d = hent(f"{API}/public_power?country={land}&start={start}&end={slutt}")
    idx = pd.to_datetime(d["unix_seconds"], unit="s", utc=True)
    prod = pd.DataFrame({p["name"]: p["data"] for p in d["production_types"]}, index=idx)
    prod = prod.resample("h").mean()
    prod.index = prod.index.tz_convert("Etc/GMT-1")
    prod.to_csv(UT / f"{navn_prod}_{aar}.csv", float_format="%.1f")
    print(f"Produksjon ({land}): " + ", ".join(f"{k} {prod[k].sum() / 1e6:.1f}" for k in prod.columns
                                              if "share" not in k) + " TWh")

    time.sleep(6)
    d = hent(f"{API}/cbpf?country={land}&start={start}&end={slutt}")
    idx = pd.to_datetime(d["unix_seconds"], unit="s", utc=True)
    flyt = pd.DataFrame({c["name"]: c["data"] for c in d["countries"] if c["name"] != "sum"}, index=idx).astype(float) * 1000
    flyt = flyt.resample("h").mean()
    flyt.index = flyt.index.tz_convert("Etc/GMT-1")
    flyt.to_csv(UT / f"{navn_utv}_{aar}.csv", float_format="%.1f")
    print(f"Utveksling ({land}) (TWh import/eksport): " + ", ".join(
        f"{k} {flyt[k].clip(lower=0).sum() / 1e6:.1f}/{-flyt[k].clip(upper=0).sum() / 1e6:.1f}" for k in flyt))


if __name__ == "__main__":
    aar = int(sys.argv[1]) if len(sys.argv) > 1 else 2023
    if "sverige" in sys.argv[2:]:
        UT.mkdir(parents=True, exist_ok=True)
        hent_land("se", aar, "sverige_produksjon", "utveksling_sverige")
    else:
        main(aar)

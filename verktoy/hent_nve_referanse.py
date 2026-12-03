"""
Henter referansetall for norsk vannkraft fra NVEs åpne API-er og lagrer dem i data/referanse/.

- Vannkraftverk i drift (NVE): maksytelse (MW), middelproduksjon 1991–2020 (GWh) og prisområde
  for hvert kraftverk. https://api.nve.no/web/Powerplant/GetHydroPowerPlantsInOperation
- Magasinstatistikk (NVE): magasinkapasitet (TWh) og ukentlig fylling per prisområde.
  https://biapi.nve.no/magasinstatistikk

Data fra NVE er lisensiert under Norsk lisens for offentlige data (NLOD) / CC BY 4.0.

Kjør:  python verktoy/hent_nve_referanse.py
"""

import json
import urllib.request
from pathlib import Path

import pandas as pd

UT = Path(__file__).resolve().parent.parent / "data" / "referanse"

KRAFTVERK_URL = "https://api.nve.no/web/Powerplant/GetHydroPowerPlantsInOperation"
MAGASIN_URL = "https://biapi.nve.no/magasinstatistikk/api/Magasinstatistikk/HentOffentligData"


def hent_json(url):
    with urllib.request.urlopen(url, timeout=120) as svar:
        return json.load(svar)


def main():
    UT.mkdir(parents=True, exist_ok=True)

    kv = pd.DataFrame(hent_json(KRAFTVERK_URL))
    kolonner = ["VannKraftverkID", "Navn", "VannKVType", "Fylke", "ElspotomraadeNummer", "MaksYtelse",
                "MidProd_91_20", "BruttoFallhoyde_M", "Slukeevne", "EnEkv", "IDriftDato", "Nedborsfeltnavn"]
    kv = kv[kolonner]
    kv.to_csv(UT / "nve_vannkraftverk.csv", index=False)
    print(f"Vannkraftverk: {len(kv)} rader → {UT / 'nve_vannkraftverk.csv'}")

    mag = pd.DataFrame(hent_json(MAGASIN_URL))
    mag.to_csv(UT / "nve_magasinstatistikk.csv", index=False)
    print(f"Magasinstatistikk: {len(mag)} rader → {UT / 'nve_magasinstatistikk.csv'}")


if __name__ == "__main__":
    main()

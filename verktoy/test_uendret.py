"""Test: gir dagens kode de samme resultatene som de lagrede kjøringene i rutenettet?

Kjør før en ny runde med beregninger (og etter endringer i kraftnorge/): noen lagrede kombinasjoner i
data/resultater/simulator/deler/ regnes på nytt for noen værår og sammenlignes med nøkkeltallene som er lagret. Nye
valg skal være av når de ikke er valgt, så de gamle resultatene skal ikke endres.

    python verktoy/test_uendret.py                 # standard: 3 kombinasjoner, værårene 1996 og 2010 (ca. 5–10 min)
    python verktoy/test_uendret.py --aar 1996      # færre værår, raskere
    python verktoy/test_uendret.py --alle          # også sol, elektrifisering i nord og vannkraft/lagring

Avslutter med kode 1 hvis et nøkkeltall avviker mer enn TOLERANSE (de lagrede tallene har én desimal).
"""
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import pandas as pd  # noqa: E402

import forhandsberegn as f  # noqa: E402
from kraftnorge import inndata, scenario  # noqa: E402

TOLERANSE = 0.11  # EUR/MWh, %, TWh: lagret med én desimal
STANDARD = [("normal", "ingen", 0, "ingen", 0, "nei"),
            ("krise", "havvind i sør", 10, "i nord", 10, "ja"),
            ("normal", "ingen", 0, "elbiler i hele landet", 10, "ja")]
EKSTRA = [("lav", "kjernekraft i Midt-Norge", 20, "i sør", 10, "nei"),
          ("normal", "solceller på tak", 20, "ingen", 0, "nei"),
          ("krise", "elbiler i hele landet", 10, "i nord", 20, "nei"),
          ("normal", "ingen", 0, "pumpekraft på Sørlandet", 2000, "nei"),
          ("normal", "ingen", 0, "opprusting av vannkraft", 10, "nei")]


def sammenlign(d, k, aar):
    """Største avvik (og kolonnen) mellom ny kjøring og lagret del for kombinasjonen k, eller None uten lagret del."""
    fil = f.DELER / f"{f.navn(*k)}_aar.csv"
    if not fil.exists():
        return None
    gml = pd.read_csv(fil)
    gml = gml[gml["værår"].isin(aar)].set_index("værår")
    ny, _ = f.beregn(d, *k, aar=aar)
    ny = ny.set_index("værår")
    kol = [c for c in f.NOKKELTALL if c in gml.columns and c in ny.columns]
    avvik = (ny.loc[gml.index, kol].round(1) - gml[kol]).abs().max()
    return float(avvik.max()), avvik.idxmax()


if __name__ == "__main__":
    aar = [int(sys.argv[sys.argv.index("--aar") + 1])] if "--aar" in sys.argv else [1996, 2010]
    liste = STANDARD + (EKSTRA if "--alle" in sys.argv else [])
    d = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    feil = 0
    for k in liste:
        t0 = time.time()
        r = sammenlign(d, k, aar)
        if r is None:
            print(f"  –   {f.navn(*k)}: ingen lagret del, hoppet over", flush=True)
            continue
        avvik, kol = r
        ok = avvik <= TOLERANSE
        feil += not ok
        print(f"  {'OK ' if ok else 'FEIL'} {f.navn(*k)}: største avvik {avvik:.2f} ({kol}) ({time.time() - t0:.0f} s)",
              flush=True)
    print("Alle like." if not feil else f"{feil} kombinasjoner avviker.")
    sys.exit(1 if feil else 0)

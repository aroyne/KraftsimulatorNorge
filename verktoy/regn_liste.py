"""Regner én av listene i forhandsberegn som egen jobb, ved siden av hovedkjøringen:

    python verktoy/regn_liste.py nord   # kombinasjoner_nord: industri i nord + elektrifisering, uten nett
    python verktoy/regn_liste.py sol    # kombinasjoner_sol: solceller på tak med alt annet
    python verktoy/regn_liste.py mer    # kombinasjoner_mer: opprusting, effekt, pumpekraft og batterier alene

Delene skrives til samme mappe som hovedkjøringen; ferdige deler hoppes over. Samles med forhandsberegn.py --samle."""
import sys
import time
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
import forhandsberegn as f  # noqa: E402
from kraftnorge import inndata, scenario  # noqa: E402

LISTER = {"nord": f.kombinasjoner_nord, "sol": f.kombinasjoner_sol, "mer": f.kombinasjoner_mer}

if __name__ == "__main__":
    d = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    alle = list(LISTER[sys.argv[1]]())
    for i, k in enumerate(alle):
        fil = f.DELER / f"{f.navn(*k)}_aar.csv"
        if fil.exists():
            continue
        t0 = time.time()
        aarstab, uker = f.beregn(d, *k)
        uker.to_csv(fil.with_name(fil.name.replace("_aar.csv", "_uker.csv.gz")), index=False, float_format="%.1f")
        aarstab.to_csv(fil, index=False, float_format="%.1f")
        print(f"[{i + 1}/{len(alle)}] {f.navn(*k)}: median Norge {aarstab['Norge (EUR/MWh)'].median():.0f} EUR/MWh "
              f"({time.time() - t0:.0f} s)", flush=True)

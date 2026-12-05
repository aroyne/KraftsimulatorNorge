"""Bygger simulatoren til statiske filer som kjører Python i nettleseren (Shinylive).

    python apper/bygg.py              # bygger appen til bygg/apper/simulator/
    python apper/bygg.py --vis        # og starter en lokal webserver for å teste

Resultatet i bygg/ kan legges rett ut på GitHub Pages: det trengs ingen server. app.py kopieres sammen med de
forhåndsberegnede resultatene (data/resultater/simulator/, uten delene) og kildeangivelsen inn i en midlertidig mappe,
som Shinylive pakker. Krever shinylive (f.eks. energia-miljøet i KraftsystemSimulator).
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
RESULTATER = ROT / "data" / "resultater" / "simulator"
UTMAPPE = ROT / "bygg"


def pakk(tmp):
    mappe = tmp / "simulator"
    mappe.mkdir(parents=True)
    shutil.copy(ROT / "apper" / "simulator" / "app.py", mappe / "app.py")
    (mappe / "requirements.txt").write_text("pandas\nmatplotlib\n")
    (mappe / "data").mkdir()
    for navn in ["aar.csv", "uker.csv.gz", "valg.json", "KILDER.txt"]:
        if (RESULTATER / navn).exists():
            shutil.copy(RESULTATER / navn, mappe / "data" / navn)
    return mappe


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--vis", action="store_true", help="start en lokal webserver etterpå")
    args = parser.parse_args()

    tmp = Path(tempfile.mkdtemp(prefix="kraftnorge_app_"))
    shinylive = Path(sys.executable).parent / "shinylive"
    (UTMAPPE / "apper").mkdir(parents=True, exist_ok=True)
    subprocess.run([str(shinylive), "export", str(pakk(tmp)), str(UTMAPPE), "--subdir", "apper/simulator"],
                   check=True)
    shutil.rmtree(tmp)
    print(f"\nFerdig: {UTMAPPE / 'apper' / 'simulator'}")
    if args.vis:
        print("Åpne http://localhost:8009/apper/simulator/ (Ctrl+C for å stoppe)")
        subprocess.run([sys.executable, "-m", "http.server", "8009", "--directory", str(UTMAPPE)])


if __name__ == "__main__":
    main()

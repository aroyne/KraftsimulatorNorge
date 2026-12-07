"""Bygger simulatoren til statiske filer som kjører Python i nettleseren (Shinylive).

    python apper/bygg.py              # bygger appen til bygg/apper/simulator/
    python apper/bygg.py --vis        # og starter en lokal webserver for å teste

Resultatet i bygg/ kan legges rett ut på GitHub Pages: det trengs ingen server. Det gjøres automatisk ved push til
main (.github/workflows/pages.yml). bygg/index.html sender videre til simulatoren. app.py kopieres sammen med de
forhåndsberegnede resultatene (data/resultater/simulator/, uten delene) og kildeangivelsen inn i en midlertidig mappe,
som Shinylive pakker. Krever shinylive (f.eks. energia-miljøet i KraftsystemSimulator).
"""

import argparse
import runpy
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROT = Path(__file__).resolve().parent.parent
RESULTATER = ROT / "data" / "resultater" / "simulator"
UTMAPPE = ROT / "bygg"


# Forsiden på Pages sender videre til simulatoren
FORSIDE = """<!DOCTYPE html>
<html lang="no">
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="0; url=apper/simulator/">
<title>Kraftsimulator for Norge</title>
</head>
<body>
<p><a href="apper/simulator/">Kraftsimulator for Norge</a></p>
</body>
</html>
"""


def pakk(tmp):
    mappe = tmp / "simulator"
    mappe.mkdir(parents=True)
    shutil.copy(ROT / "apper" / "simulator" / "app.py", mappe / "app.py")
    (mappe / "requirements.txt").write_text("pandas\n")
    shutil.copy(ROT / "LICENSE", mappe / "LICENSE")  # MIT-lisensen følger koden
    (mappe / "data").mkdir()
    for navn in ["valg.json", "KILDER.txt", "forsyning.csv", "torre_aar.csv"]:
        if (RESULTATER / navn).exists():
            shutil.copy(RESULTATER / navn, mappe / "data" / navn)
    # Slanke data: bare kolonnene appen bruker, med kombinasjonene nummerert (app.slank)
    app = runpy.run_path(str(ROT / "apper" / "simulator" / "app.py"))
    app["AAR"].to_csv(mappe / "data" / "aar.csv", index=False, float_format="%.1f")
    app["til_npz"](app["UKER"], mappe / "data" / "uker.npz")  # hele EUR/MWh holder i ukesfigurene; binært, raskt å lese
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
    (UTMAPPE / "index.html").write_text(FORSIDE, encoding="utf-8")
    print(f"\nFerdig: {UTMAPPE / 'apper' / 'simulator'}")
    if args.vis:
        print("Åpne http://localhost:8009/apper/simulator/ (Ctrl+C for å stoppe)")
        subprocess.run([sys.executable, "-m", "http.server", "8009", "--directory", str(UTMAPPE)])


if __name__ == "__main__":
    main()

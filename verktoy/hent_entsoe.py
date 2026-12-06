"""
Henter data for det norske og svenske kraftsystemet fra ENTSO-E Transparency Platform.

Krever en personlig API-nøkkel (security token) i filen entsoe_token.txt i prosjektmappen
(holdes utenfor git). Slik får du den: registrer deg på https://transparency.entsoe.eu,
send e-post til transparency@entsoe.eu med emnet «RESTful API access», og generer nøkkelen
under «My Account Settings» når tilgangen er gitt.

Henter for hvert år (time for time, norsk normaltid UTC+1), for NO1–NO5 og SE1–SE4:
  - priser.csv           day-ahead-priser (EUR/MWh): NO1–NO5, SE1–SE4 og nabolandene
  - forbruk.csv          faktisk forbruk (MW) per prisområde
  - produksjon_XXx.csv   faktisk produksjon per type (MW) per prisområde
  - flyt.csv             fysisk flyt (MW) på alle forbindelser til, fra og mellom norske og svenske områder
  - ntc.csv              handelskapasitet gitt til day-ahead-markedet (MW) på de samme forbindelsene
  - magasin.csv          magasinfylling (MWh, ukentlig) per prisområde
  - kapasitet.csv        installert produksjonskapasitet per type (MW) per prisområde
  - kilde.txt            når og hva som er hentet

Data fra ENTSO-E kan gjenbrukes med kildeangivelse («Kilde: ENTSO-E Transparency Platform»).
Rådataene lagres i data/entsoe/ (holdes utenfor git for å holde repoet lite).

Kjør:
  python verktoy/hent_entsoe.py --test          # sjekk at nøkkelen virker (henter ett døgn)
  python verktoy/hent_entsoe.py 2023            # ett år
  python verktoy/hent_entsoe.py 2021 2022 2023  # flere år
  python verktoy/hent_entsoe.py 2023 --bare priser flyt   # bare noen datasett
  python verktoy/hent_entsoe.py 2023 --land sverige       # bare svenske områder, flettes inn i filene
  python verktoy/hent_entsoe.py 2019 2023 --land nabo --bare forbruk produksjon   # nabolandene (værkalibrering)
"""

import argparse
import datetime as dt
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

ROT = Path(__file__).resolve().parent.parent
TOKEN_FIL = ROT / "entsoe_token.txt"
UT = ROT / "data" / "entsoe"
TZ = "Etc/GMT-1"  # norsk normaltid, som i resten av modellen

# Våre navn → ENTSO-E-koder i entsoe-py
NORGE = {"NO1": "NO_1", "NO2": "NO_2", "NO3": "NO_3", "NO4": "NO_4", "NO5": "NO_5"}
SVERIGE = {"SE1": "SE_1", "SE2": "SE_2", "SE3": "SE_3", "SE4": "SE_4"}
NABO = {"FI": "FI", "DK1": "DK_1", "DK2": "DK_2",
        "DE-LU": "DE_LU", "NL": "NL", "GB": "GB", "PL": "PL", "EE": "EE", "LT": "LT"}
KODE = NORGE | SVERIGE | NABO
# Nabolandene: bare forbruk og produksjon (til å kalibrere hvordan prisene der følger været, se
# kraftnorge/kontinent.py). GB mangler i ENTSO-E etter 2020.
NABO_VAER = {n: NABO[n] for n in ["DE-LU", "DK1", "DK2", "NL", "PL", "FI", "LT"]}
LAND = {"norge": NORGE, "sverige": SVERIGE, "nabo": NABO_VAER}
STANDARD_LAND = ["norge", "sverige"]

# Alle forbindelser til, fra og mellom norske prisområder (som i FRAM-datasettet)
FORBINDELSER = [
    ("NO1", "NO2"), ("NO1", "NO3"), ("NO1", "NO5"), ("NO2", "NO5"), ("NO3", "NO4"), ("NO3", "NO5"),
    ("NO1", "SE3"), ("NO3", "SE2"), ("NO4", "SE1"), ("NO4", "SE2"), ("NO4", "FI"),
    ("NO2", "DK1"), ("NO2", "DE-LU"), ("NO2", "NL"), ("NO2", "GB"),
]
# Forbindelser mellom og ut fra svenske prisområder (unntatt dem mot Norge, som står over)
FORBINDELSER_SVERIGE = [
    ("SE1", "SE2"), ("SE2", "SE3"), ("SE3", "SE4"), ("SE1", "FI"), ("SE3", "FI"), ("SE3", "DK1"),
    ("SE4", "DK2"), ("SE4", "DE-LU"), ("SE4", "PL"), ("SE4", "LT"),
]
FORBINDELSER_LAND = {"norge": FORBINDELSER, "sverige": FORBINDELSER_SVERIGE, "nabo": []}
DATASETT = ["priser", "forbruk", "produksjon", "flyt", "ntc", "magasin", "kapasitet"]
ARBEIDERE = 6  # spørringer samtidig (endres med --arbeidere)
TIDSGRENSE = 180  # sekunder per HTTP-kall


def klient():
    try:
        from entsoe import EntsoePandasClient
    except ImportError:
        sys.exit("Mangler entsoe-py. Bruk prosjektmiljøet: conda env create -f environment.yml; conda activate kraftnorge")
    if not TOKEN_FIL.exists():
        sys.exit(f"Fant ikke {TOKEN_FIL}. Legg API-nøkkelen fra ENTSO-E der (én linje).")
    token = TOKEN_FIL.read_text().strip()
    if not token:
        sys.exit(f"{TOKEN_FIL} er tom.")
    # timeout: uten den kan et kall henge for alltid når ENTSO-E ikke svarer; da gir det en feil og prøves på nytt
    return EntsoePandasClient(api_key=token, retry_count=5, retry_delay=10, timeout=TIDSGRENSE)


def til_time(x):
    """Gjør om til timeoppløsning (snitt; noen serier har 15 eller 30 min) og norsk normaltid."""
    if x is None or len(x) == 0:
        return x
    x = x.tz_convert(TZ)
    return x.resample("h").mean()


def hent_trygt(navn, funksjon, *args, **kwargs):
    """Kaller ENTSO-E; manglende data gir en advarsel i stedet for at alt stopper."""
    from entsoe.exceptions import NoMatchingDataError
    for forsok in range(3):
        try:
            return funksjon(*args, **kwargs)
        except NoMatchingDataError:
            print(f"    {navn}: ingen data")
            return None
        except Exception as e:  # noqa: BLE001  (nettverk, tidsavbrudd, serverfeil)
            print(f"    {navn}: feil ({type(e).__name__}: {str(e)[:120]}), prøver igjen")
            time.sleep(15 * (forsok + 1))
    print(f"    {navn}: ga opp")
    return None


def periode(aar):
    # Litt margin på hver side, slik at hele året dekkes etter omregning til UTC+1
    start = pd.Timestamp(f"{aar - 1}-12-31 00:00", tz="Europe/Oslo")
    slutt = pd.Timestamp(f"{aar + 1}-01-02 00:00", tz="Europe/Oslo")
    return start, slutt


def kutt(df, aar):
    return df.loc[f"{aar}-01-01":f"{aar}-12-31"] if df is not None else None


def parallelt(oppgaver):
    """Kjører spørringene samtidig (ARBEIDERE om gangen). oppgaver: dict navn → funksjon uten argumenter.
    Returnerer dict navn → resultat (None hvis det ikke finnes data eller spørringen feilet).
    ENTSO-E tillater 400 spørringer i minuttet per nøkkel; hver spørring tar typisk 10 s – 3 min."""
    with ThreadPoolExecutor(ARBEIDERE) as ex:
        fut = {n: ex.submit(hent_trygt, n, f) for n, f in oppgaver.items()}
        return {n: f.result() for n, f in fut.items()}


def hent_priser(k, aar):
    start, slutt = periode(aar)
    res = parallelt({navn: (lambda kode=kode: klient().query_day_ahead_prices(kode, start=start, end=slutt))
                     for navn, kode in KODE.items()})
    s = {}
    for navn, x in res.items():
        if x is not None:
            s[navn] = til_time(x)
            print(f"    pris {navn}: snitt {s[navn].mean():.1f} EUR/MWh")
    return kutt(pd.DataFrame(s), aar)


def hent_forbruk(k, aar, omraader=NORGE):
    start, slutt = periode(aar)
    res = parallelt({navn: (lambda kode=kode: klient().query_load(kode, start=start, end=slutt))
                     for navn, kode in omraader.items()})
    s = {}
    for navn, x in res.items():
        if x is not None:
            x = x.iloc[:, 0] if isinstance(x, pd.DataFrame) else x
            s[navn] = til_time(x)
            print(f"    forbruk {navn}: {s[navn].sum() / 1e6:.1f} TWh")
    return kutt(pd.DataFrame(s), aar)


def hent_produksjon(k, aar, omraader=NORGE):
    start, slutt = periode(aar)
    res = parallelt({navn: (lambda kode=kode: klient().query_generation(kode, start=start, end=slutt, psr_type=None))
                     for navn, kode in omraader.items()})
    ut = {}
    for navn, x in res.items():
        if x is None:
            continue
        if isinstance(x.columns, pd.MultiIndex):
            # (type, «Actual Aggregated»/«Actual Consumption»): behold produksjon, ta med pumping som egen kolonne
            prod = x.xs("Actual Aggregated", axis=1, level=1, drop_level=True) if "Actual Aggregated" in x.columns.get_level_values(1) else x
            forbruk = x.xs("Actual Consumption", axis=1, level=1, drop_level=True) if "Actual Consumption" in x.columns.get_level_values(1) else None
            if forbruk is not None:
                prod = prod.join(forbruk.add_suffix(" (forbruk)"))
            x = prod
        # noen land (f.eks. DE-LU) gir en blanding av navn og (type, art)-tupler
        def navn_paa(c):
            if isinstance(c, tuple):
                return c[0] + (" (forbruk)" if len(c) > 1 and c[1] == "Actual Consumption" else "")
            return c
        x = x.T.groupby([navn_paa(c) for c in x.columns]).sum(min_count=1).T
        x = kutt(til_time(x), aar)
        ut[navn] = x
        print(f"    produksjon {navn}: {x.sum().sum() / 1e6:.1f} TWh, typer: {', '.join(x.columns)}")
    return ut


def _per_linje(forbindelser, sporring):
    """Én spørring per forbindelse og retning. sporring(fra_kode, til_kode) → serie."""
    oppg = {}
    for a, b in forbindelser:
        for fra, til in [(a, b), (b, a)]:
            oppg[f"{fra}→{til}"] = (lambda f=KODE[fra], t=KODE[til]: sporring(f, t))
    return parallelt(oppg)


def hent_flyt(k, aar, forbindelser=FORBINDELSER):
    start, slutt = periode(aar)
    res = _per_linje(forbindelser, lambda f, t: klient().query_crossborder_flows(f, t, start=start, end=slutt))
    s = {n: til_time(x) for n, x in res.items() if x is not None}
    for a, b in forbindelser:
        if f"{a}→{b}" in s or f"{b}→{a}" in s:
            netto = s.get(f"{a}→{b}", 0) - s.get(f"{b}→{a}", 0)
            print(f"    flyt {a}→{b}: netto {netto.sum() / 1e6:+.1f} TWh")
    return kutt(pd.DataFrame(s), aar)


def hent_ntc(k, aar, forbindelser=FORBINDELSER):
    """Handelskapasitet som ble gitt til day-ahead-markedet (MW) per forbindelse og retning.
    ENTSO-E har ikke «day-ahead NTC» for Norden; «offered capacity» (daglig, A01) er det samme tallet."""
    start, slutt = periode(aar)
    res = _per_linje(forbindelser, lambda f, t: klient().query_offered_capacity(
        f, t, start=start, end=slutt, contract_marketagreement_type="A01"))
    s = {n: til_time(x) for n, x in res.items() if x is not None}
    for n, x in s.items():
        print(f"    NTC {n}: snitt {x.mean():.0f} MW (min {x.min():.0f}, maks {x.max():.0f})")
    return kutt(pd.DataFrame(s), aar)


def hent_magasin(k, aar, omraader=NORGE):
    start, slutt = periode(aar)
    start = start - pd.Timedelta(days=14)  # ukentlig serie: ta med uka før årsskiftet
    res = parallelt({navn: (lambda kode=kode: klient().query_aggregate_water_reservoirs_and_hydro_storage(
        kode, start=start, end=slutt)) for navn, kode in omraader.items()})
    s = {}
    for navn, x in res.items():
        if x is not None:
            x = x.iloc[:, 0] if isinstance(x, pd.DataFrame) else x
            s[navn] = x.tz_convert(TZ)
            print(f"    magasin {navn}: maks {s[navn].max() / 1e6:.1f} TWh")
    return pd.DataFrame(s)


def hent_kapasitet(k, aar, omraader=NORGE):
    start = pd.Timestamp(f"{aar}-01-01", tz="Europe/Oslo")
    slutt = pd.Timestamp(f"{aar}-12-31", tz="Europe/Oslo")
    res = parallelt({navn: (lambda kode=kode: klient().query_installed_generation_capacity(
        kode, start=start, end=slutt, psr_type=None)) for navn, kode in omraader.items()})
    rader = []
    for navn, x in res.items():
        if x is not None:
            rad = x.iloc[0]
            rad.name = navn
            rader.append(rad)
            print(f"    kapasitet {navn}: {rad.sum():.0f} MW")
    return pd.DataFrame(rader)


def lagre(df, fil, flett=False):
    """flett: filen finnes fra før (f.eks. med norske områder) og får de nye kolonnene (eller radene)
    lagt til; kolonner (rader) med samme navn byttes ut."""
    if df is None or len(df) == 0:
        print(f"  (ingenting å lagre i {fil.name})")
        return
    if flett and fil.exists():
        gammel = pd.read_csv(fil, index_col=0)
        if isinstance(df.index, pd.DatetimeIndex):
            gammel.index = pd.to_datetime(gammel.index, utc=True).tz_convert(df.index.tz)
            df = gammel.drop(columns=df.columns, errors="ignore").join(df, how="outer")
        else:  # kapasitet: én rad per område
            df = pd.concat([gammel.drop(index=df.index, errors="ignore"), df])
    df.to_csv(fil, float_format="%.2f")
    print(f"  → {fil.relative_to(ROT)}")


def test():
    k = klient()
    i_gaar = pd.Timestamp(dt.date.today() - dt.timedelta(days=2), tz="Europe/Oslo")
    x = k.query_day_ahead_prices("NO_1", start=i_gaar, end=i_gaar + pd.Timedelta(days=1))
    print(f"Nøkkelen virker. NO1-pris {i_gaar.date()}: snitt {x.mean():.1f} EUR/MWh ({len(x)} verdier)")


def main():
    p = argparse.ArgumentParser(description="Hent data fra ENTSO-E Transparency Platform")
    p.add_argument("aar", nargs="*", type=int, help="år som skal hentes, f.eks. 2023")
    p.add_argument("--test", action="store_true", help="sjekk bare at nøkkelen virker")
    p.add_argument("--bare", nargs="+", choices=DATASETT, help="hent bare disse datasettene")
    p.add_argument("--land", nargs="+", choices=list(LAND), default=STANDARD_LAND,
                   help="områdene forbruk, produksjon, flyt, magasin og kapasitet hentes for (standard: norge og sverige; "
                        "nabo: nabolandene, bruk med --bare forbruk produksjon). "
                        "Priser hentes alltid for alle områder. Bare ett land: kolonnene flettes inn i filene som finnes.")
    p.add_argument("--arbeidere", type=int, default=ARBEIDERE, help=f"spørringer samtidig (standard {ARBEIDERE})")
    a = p.parse_args()
    globals()["ARBEIDERE"] = a.arbeidere
    if a.test:
        test()
        return
    if not a.aar:
        p.error("oppgi minst ett år, eller --test")
    k = klient()
    valgt = a.bare or DATASETT
    omr = {n: kode for land in a.land for n, kode in LAND[land].items()}
    forb = [f for land in a.land for f in FORBINDELSER_LAND[land]]
    flett = set(a.land) != set(STANDARD_LAND)
    for aar in a.aar:
        mappe = UT / str(aar)
        mappe.mkdir(parents=True, exist_ok=True)
        print(f"\n=== {aar} ===")
        t0 = time.time()
        if "priser" in valgt:
            print("Priser:")
            lagre(hent_priser(k, aar), mappe / "priser.csv")
        if "forbruk" in valgt:
            print("Forbruk:")
            lagre(hent_forbruk(k, aar, omr), mappe / "forbruk.csv", flett)
        if "produksjon" in valgt:
            print("Produksjon:")
            for navn, df in hent_produksjon(k, aar, omr).items():
                lagre(df, mappe / f"produksjon_{navn}.csv")
        if "flyt" in valgt:
            print("Fysisk flyt:")
            lagre(hent_flyt(k, aar, forb), mappe / "flyt.csv", flett)
        if "ntc" in valgt:
            print("Handelskapasitet (NTC):")
            lagre(hent_ntc(k, aar, forb), mappe / "ntc.csv", flett)
        if "magasin" in valgt:
            print("Magasinfylling:")
            lagre(hent_magasin(k, aar, omr), mappe / "magasin.csv", flett)
        if "kapasitet" in valgt:
            print("Installert kapasitet:")
            lagre(hent_kapasitet(k, aar, omr), mappe / "kapasitet.csv", flett)
        with open(mappe / "kilde.txt", "a") as f:
            f.write(f"{dt.datetime.now():%Y-%m-%d %H:%M}: hentet {', '.join(valgt)} fra ENTSO-E Transparency Platform "
                    f"for {', '.join(a.land)} (https://transparency.entsoe.eu) med verktoy/hent_entsoe.py\n")
        print(f"Ferdig med {aar} på {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()

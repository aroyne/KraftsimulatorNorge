"""
Forhåndsberegner resultater for simulatoren (formidlingsverktøyet): et rutenett av valg (scenario, ny produksjon og
ny industri, med type, mengde og plassering, og om det bygges nytt nett samtidig), hvert kjørt over værårene
1991–2019. Utbyggingen er på plass.
Målgruppen er beslutningstakere på lavt nivå (f.eks. lokalpolitikere), se notater/simulator_plan.md. Modellen er for treg til å kjøre i nettleseren
(ett værår tar omtrent ett minutt), så appen blar i disse resultatene.

Resultatene legges i data/resultater/simulator/:
  - aar.csv:    nøkkeltall per kombinasjon og værår (én rad per kombinasjon × værår)
  - uker_<scenario>.csv.gz: ukeserier (scenario.ukeserier) per kombinasjon og værår, i langt format, én fil per
    scenario (krise, normal, lav) så hver fil holder seg godt under GitHubs grense på 50 MB
  - valg.json:  rutenettet, slik appen trenger det
Allerede beregnede kombinasjoner hoppes over (data/resultater/simulator/deler/), så kjøringen kan avbrytes og startes
igjen.

Kjør:  python verktoy/forhandsberegn.py           # hele rutenettet (ca. 1,5 min per kombinasjon på strøm)
       python verktoy/forhandsberegn.py --test    # to kombinasjoner, to værår
       python verktoy/forhandsberegn.py --samle   # bare samle delene til filene appen leser
       python verktoy/forhandsberegn.py --2030 [--del 1/3]   # kraftsystemet i 2030 (kraftnorge.grunnlag),
                                                  # kjernen av rutenettet; --del fordeler på flere prosesser
Kombinasjonene i 2030 får scenarioet «<scenario> 2030» (f.eks. «normal 2030»), og delene legges i deler_2030/.
"""

import itertools
import json
import sys
import time
from copy import copy
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from kraftnorge import grunnlag, inndata, scenario, utbygging  # noqa: E402

UT = inndata.resultatmappe("simulator")
DELER = UT / "deler"
DELER_2030 = UT / "deler_2030"
TEST = "--test" in sys.argv
AAR_2030 = "--2030" in sys.argv

SCENARIOER = ["normal", "krise", "lav"]
MENGDER = [10, 20]  # TWh/år
# Ny produksjon: type og plassering → fordeling på områdene (vind med områdets vindprofil, kjernekraft nesten flat
# med revisjon om sommeren, se utbygging.bygg). 10 TWh kjernekraft ≈ 1,3 GW, 20 TWh ≈ 2,5 GW.
PRODUKSJON = {"vind på land i nord": {"NO3": 0.5, "NO4": 0.5}, "havvind i sør": {"NO2": 1.0},
              "kjernekraft i Midt-Norge": {"NO3": 1.0}, "kjernekraft på Østlandet": {"NO1": 1.0},
              # Solceller på tak: fordelt omtrent etter hvor folk bor (bygningene), med FRAMs solprofil i hvert område
              "solceller på tak": {"NO1": 0.40, "NO2": 0.25, "NO3": 0.13, "NO4": 0.09, "NO5": 0.13}}
# Produksjon som er lagt til etter at hovedkjøringen startet: regnes som egen jobb (kombinasjoner_sol)
NY_PRODUKSJON = ["solceller på tak"]
# Ny industri: flatt forbruk over året
INDUSTRI = {"i nord": {"NO3": 0.5, "NO4": 0.5}, "i sør": {"NO1": 0.5, "NO2": 0.5}}
# Spillvarme (fra datasentre) som erstatter strøm til oppvarming: regnes bare alene (uten annen utbygging), og appen
# legger forskjellen fra «ingen» til valget. Strøm spart per år, TWh; appen interpolerer (se
# notater/storrelser_og_spillvarme.md).
VARME = {"spillvarme i nord": {"NO3": 0.5, "NO4": 0.5}, "spillvarme i sør": {"NO1": 0.5, "NO2": 0.5},
         "kjernevarme i Midt-Norge": {"NO3": 1.0}, "kjernevarme på Østlandet": {"NO1": 1.0}}
VARME_MENGDER = [2, 4]
# Elektrifisering i hele landet (regnes alene, og appen legger forskjellen til, som spillvarmen): flere elbiler og
# annen veitransport (nytt forbruk) og bedre bygg (mindre forbruk om vinteren). TWh/år; se notater/elektrifisering.md.
ELEKTRIFISERING = {"elbiler i hele landet": "elbiler", "bedre bygg i hele landet": "byggsparing"}
ELEKTRIFISERING_MENGDER = [5, 10]
# Der det ikke holder å legge sammen (nesten for lite kraft i nord): industri i nord uten nett nord–sør, sammen med
# elektrifisering, regnes nøyaktig. Elektrifiseringen står da i «produksjon» (se notater/kontroll_tilnaerming.md).
def kombinasjoner_nord():
    for s, e, m, im in itertools.product(SCENARIOER, ELEKTRIFISERING, ELEKTRIFISERING_MENGDER, MENGDER):
        yield s, e, m, "i nord", im, "nei"

# Mer av vannkraften og lagring (regnes alene, og appen legger forskjellen til, som elektrifiseringen). Mengde i TWh/år
# (opprusting) eller MW; fordelt etter regulert tilsig (opprusting), turbinkapasitet (effekt) eller forbruk
# (batterier). Se notater/sol_vannkraft_lagring.md.
MER = {"opprusting av vannkraft": ("opprusting", {"NO1": 0.13, "NO2": 0.34, "NO3": 0.12, "NO4": 0.17, "NO5": 0.24}, [5, 10]),
       "mer effekt i vannkraften": ("effekt", {"NO1": 0.11, "NO2": 0.34, "NO3": 0.14, "NO4": 0.16, "NO5": 0.25}, [2000, 5000]),
       "pumpekraft på Sørlandet": ("pumpe", {"NO2": 1.0}, [1000, 2000]),
       "batterier": ("batteri", {"NO1": 0.26, "NO2": 0.26, "NO3": 0.21, "NO4": 0.15, "NO5": 0.12}, [1000, 2000])}


def kombinasjoner_sol():
    """Solceller på tak med alt annet (som den øvrige produksjonen i rutenettet)."""
    for nett, s, (pt, pm), (it, im) in itertools.product(NETT[:2], SCENARIOER, [(t, m) for t in NY_PRODUKSJON for m in MENGDER],
                                                         _valg(INDUSTRI)):
        yield s, pt, pm, it, im, nett
    for nett, s, pt, pm, (it, im) in itertools.product(NETT[2:], SCENARIOER, NY_PRODUKSJON, MENGDER, _valg(INDUSTRI)):
        yield s, pt, pm, it, im, nett
    for e, nett, s, pt, pm in itertools.product(EUROPA[1:], NETT[:2], SCENARIOER, NY_PRODUKSJON, MENGDER):
        yield s, pt, pm, "ingen", 0, nett, e


def kombinasjoner_mer():
    """Hver for seg, med dagens nett og nytt nett, og med alle valgene for Europa (lagring betyr mer når prisene
    i Europa svinger mer)."""
    for e, nett, s, m in itertools.product(EUROPA, NETT[:2], SCENARIOER, MER):
        for mengde in MER[m][2]:
            yield (s, "ingen", 0, m, mengde, nett) + (() if e == "som i dag" else (e,))


# Kjernekraft som leverer fjernvarme taper litt strøm: ca. 1 MWh strøm per 6 MWh varme (dampen tappes ved høyere
# temperatur). Antar at 1 MWh varme erstatter 1 MWh strøm.
KJERNEVARME_TAP = 1 / 6
# Nytt nett samtidig: sterkere nett nord–sør, og for ny kraftproduksjon en ny utenlandskabel (1400 MW per 10 TWh, som
# NordLink) fra NO2 til Tyskland. Uten den blir kablene ut av landet fulle i mange timer, og prisen i Norge faller langt
# under Europas (se notater/simulator_plan.md).
# «nei»: dagens nett; «ja»: begge deler; «nord–sør»: bare nett nord–sør; «kabel»: bare ny kabel til utlandet.
# Uten ny produksjon er «kabel» det samme som «nei» og «nord–sør» det samme som «ja», og regnes ikke.
NETT = ["nei", "ja", "nord–sør", "kabel"]
NETT_NAVN = {"nei": "", "ja": "_nett", "nord–sør": "_ns", "kabel": "_kabel"}
# Hva Europa bygger (scenario.EUROPA): «som i dag» for hele rutenettet; de andre bare for én utbygging om gangen
# (produksjon eller industri, med og uten nytt nett). Appen legger forskjellen til de andre kombinasjonene.
EUROPA = list(scenario.EUROPA)
EUROPA_NAVN = {"som i dag": "", "mer sol og vind": "_solvind", "mer jevn produksjon": "_jevn"}
KABEL_PER_10_TWH = 1400  # MW
NOKKELTALL = ["Kontinent (EUR/MWh)", "Norge (EUR/MWh)", "NO1", "NO2", "NO3", "NO4", "NO5",
              "Vinter Norge (jan–mar, nov–des)", "Sommer Norge (mai–aug)", "Vannkraft Norge (TWh)",
              "Nettoeksport Norge (TWh)", "Flomtap og avkorting Norge (TWh)", "Laveste fylling Norge (%)",
              "Fylling Norge 31. des (%)"]


def _valg(typer):
    return [("ingen", 0)] + [(t, m) for t in typer for m in MENGDER if t not in NY_PRODUKSJON]


def kombinasjoner():
    """(scenario, produksjonstype, TWh, industriplassering, TWh, nytt nett). Uten nett først, så spillvarme, så nett
    og kabel hver for seg."""
    for nett, s, (pt, pm), (it, im) in itertools.product(NETT[:2], SCENARIOER, _valg(PRODUKSJON), _valg(INDUSTRI)):
        yield s, pt, pm, it, im, nett
    # Spillvarme alene (som «industri» med mengden strøm spart)
    for nett, s, v, m in itertools.product(NETT[:2], SCENARIOER, VARME, VARME_MENGDER):
        yield s, "ingen", 0, v, m, nett
    for nett, s, e, m in itertools.product(NETT[:2], SCENARIOER, ELEKTRIFISERING, ELEKTRIFISERING_MENGDER):
        yield s, "ingen", 0, e, m, nett
    yield from kombinasjoner_nord()
    for nett, s, (pt, pm), (it, im) in itertools.product(NETT[2:], SCENARIOER, _valg(PRODUKSJON), _valg(INDUSTRI)):
        if pm:
            yield s, pt, pm, it, im, nett
    for e, nett, s, (pt, pm), (it, im) in itertools.product(EUROPA[1:], NETT[:2], SCENARIOER, _valg(PRODUKSJON),
                                                             _valg(INDUSTRI)):
        if not (pm and im):
            yield s, pt, pm, it, im, nett, e
    yield from kombinasjoner_sol()
    yield from kombinasjoner_mer()


def navn(s, pt, pm, it, im, nett="nei", europa="som i dag"):
    kort = lambda t: (t.replace("vind på land i ", "land").replace("havvind i ", "hav")
                      .replace("kjernekraft i Midt-Norge", "kjernemidt").replace("kjernekraft på Østlandet", "kjerneost")
                      .replace("spillvarme i ", "varme")
                      .replace("elbiler i hele landet", "elbiler").replace("solceller på tak", "soltak")
                      .replace("opprusting av vannkraft", "opprusting").replace("mer effekt i vannkraften", "effekt")
                      .replace("pumpekraft på Sørlandet", "pumpe").replace("batterier", "batteri").replace("bedre bygg i hele landet", "byggsparing")
                      .replace("kjernevarme i Midt-Norge", "kjernevarmemidt").replace("kjernevarme på Østlandet", "kjernevarmeost").replace("i ", "").replace("ø", "o"))
    return f"{s}_prod-{kort(pt)}{pm or ''}_ind-{kort(it)}{im or ''}{NETT_NAVN[nett]}{EUROPA_NAVN[europa]}"


def utbygg(pt, pm, it, im, nett="nei"):
    ns, kabel = nett in ("ja", "nord–sør"), nett in ("ja", "kabel")
    if it in MER:
        hva, fordeling, _ = MER[it]
        u = {hva: {o: im * a for o, a in fordeling.items()}}
        if ns:
            u["kabler"] = dict(utbygging.NETT_NORD_SOR)
        return u
    if it in ELEKTRIFISERING:
        u = {ELEKTRIFISERING[it]: im}
        if ns:
            u["kabler"] = dict(utbygging.NETT_NORD_SOR)
        return u
    if it in VARME:
        u = {"varme": {o: im * a for o, a in VARME[it].items()}}
        if it.startswith("kjernevarme"):
            u["varmetap"] = {o: im * a * KJERNEVARME_TAP for o, a in VARME[it].items()}
        if ns:
            u["kabler"] = dict(utbygging.NETT_NORD_SOR)
        return u
    if pt in ELEKTRIFISERING:  # elektrifisering sammen med industri (kombinasjoner_nord)
        u = {ELEKTRIFISERING[pt]: pm, "forbruk": {o: im * a for o, a in INDUSTRI[it].items()} if im else None}
        if ns:
            u["kabler"] = dict(utbygging.NETT_NORD_SOR)
        return u
    ny = {o: pm * a for o, a in PRODUKSJON[pt].items()} if pm else None
    kjerne, sol = pt.startswith("kjernekraft"), pt.startswith("solceller")
    u = {"vind": None if (kjerne or sol) else ny, "kjernekraft": ny if kjerne else None, "sol": ny if sol else None,
         "forbruk": {o: im * a for o, a in INDUSTRI[it].items()} if im else None}
    if ns or (kabel and pm):
        u["kabler"] = dict(utbygging.NETT_NORD_SOR) if ns else {}
        if kabel and pm:
            u["kabler"][("NO2", "DE-LU")] = KABEL_PER_10_TWH * pm / 10
    return u


def beregn(d, s, pt, pm, it, im, nett="nei", europa="som i dag", aar=None):
    u = utbygg(pt, pm, it, im, nett)
    dd = utbygging.bygg(d, **u) if (pm or im or nett != "nei") else d
    if europa != "som i dag":
        dd = copy(dd)
        dd.info = {**dd.info, "europa": europa}
    t, _, ser = scenario.kjor_vaeraar(dd, s, aar=aar, detaljer=True)
    merke = {"scenario": s, "produksjon": pt, "produksjon TWh": pm, "industri": it, "industri TWh": im,
             "nytt nett": nett, "Europa": europa}
    aarstab = t[NOKKELTALL].rename_axis("værår").reset_index().assign(**merke)
    uker = pd.concat(ser, names=["værår"]).reset_index().assign(**merke)
    return aarstab, uker


def tilsig(aar):
    """Årlig tilsig i Norge (TWh, regulert og uregulert, skalert til dagens system) per værår, for å vise tørre og
    våte år i appen."""
    return {int(a): round(float(inndata.tilsig_vaeraar(a).filter(regex="^NO").sum().sum()) / 1e3, 1) for a in aar}


def kombinasjoner_2030():
    """Kjernen av rutenettet for kraftsystemet i 2030: produksjon (også sol) og industri med dagens og nytt nett,
    og spillvarme, elektrifisering, vannkraft og lagring alene og industri i nord med elektrifisering, med Europa
    som i dag. Ikke regnet: Europa-valgene og nett bare nord–sør eller bare kabel."""
    prod = [("ingen", 0)] + [(t, m) for t in PRODUKSJON for m in MENGDER]
    for nett, s, (pt, pm), (it, im) in itertools.product(NETT[:2], SCENARIOER, prod, _valg(INDUSTRI)):
        yield s, pt, pm, it, im, nett
    for nett, s, e, m in itertools.product(NETT[:2], SCENARIOER, ELEKTRIFISERING, ELEKTRIFISERING_MENGDER):
        yield s, "ingen", 0, e, m, nett
    for nett, s, m in itertools.product(NETT[:2], SCENARIOER, MER):
        for mengde in MER[m][2]:
            yield s, "ingen", 0, m, mengde, nett
    for nett, s, v, m in itertools.product(NETT[:2], SCENARIOER, VARME, VARME_MENGDER):
        yield s, "ingen", 0, v, m, nett
    yield from kombinasjoner_nord()


def samle():
    deler = sorted(DELER.glob("*_aar.csv")) + sorted(DELER_2030.glob("*_aar.csv"))
    if not deler:
        print("ingen deler å samle")
        return
    # Delene fra før nett ble et valg, mangler kolonnen «nytt nett»: de er uten nytt nett.
    # Delene fra før Europa ble et valg, er «som i dag».
    def les(p):
        df = pd.read_csv(p)
        for k, v in [("nytt nett", "nei"), ("Europa", "som i dag")]:
            if k not in df:
                df[k] = v
        return df
    aar = pd.concat([les(p) for p in deler])
    uker = pd.concat([les(p.with_name(p.name.replace("_aar.csv", "_uker.csv.gz"))) for p in deler])
    aar.to_csv(UT / "aar.csv", index=False, float_format="%.1f")
    for s, g in uker.groupby("scenario"):
        g.to_csv(UT / f"uker_{s.replace(' ', '_')}.csv.gz", index=False, float_format="%.1f")
    (UT / "uker.csv.gz").unlink(missing_ok=True)  # den gamle samlede filen
    valg = {"scenario": SCENARIOER, "produksjon": ["ingen", *PRODUKSJON], "industri": ["ingen", *INDUSTRI],
            "mengder TWh": MENGDER, "fordeling produksjon": PRODUKSJON, "fordeling industri": INDUSTRI,
            "Europa (svingning × faktor)": scenario.EUROPA,
            "elektrifisering (TWh)": {"valg": ELEKTRIFISERING, "mengder": ELEKTRIFISERING_MENGDER},
            "spillvarme (TWh strøm spart)": {"fordeling": VARME, "mengder": VARME_MENGDER},
            "nytt nett": {"nord–sør (MW)": {f"{a}–{b}": mw for (a, b), mw in utbygging.NETT_NORD_SOR.items()},
                          "kabel NO2–DE per 10 TWh ny produksjon (MW)": KABEL_PER_10_TWH,
                          "valg": NETT},
            "værår": sorted(aar["værår"].unique().tolist()), "kombinasjoner": len(deler),
            "tilsig Norge TWh": tilsig(sorted(aar["værår"].unique().tolist())),
            "kapasitet": scenario.KAPASITET, "grunnlag": 2023,
            "kraftsystemet 2030 (TWh/år, scenario «<s> 2030»)": grunnlag.endringer_2030(
                inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET))[1]}
    (UT / "valg.json").write_text(json.dumps(valg, ensure_ascii=False, indent=1))
    print(f"{len(deler)} kombinasjoner samlet → {UT.relative_to(inndata.DATA.parent)}/ "
          f"(ukeseriene {', '.join(f'{p.name} {p.stat().st_size / 1e6:.1f} MB' for p in sorted(UT.glob('uker_*.csv.gz')))})")


def main():
    if "--samle" in sys.argv:
        return samle()
    mappe = DELER_2030 if AAR_2030 else DELER
    mappe.mkdir(parents=True, exist_ok=True)
    d = inndata.lag(2023, med_sverige=True, kapasitet=scenario.KAPASITET)
    if AAR_2030:
        d = grunnlag.lag_2030(d)
    alle = list(kombinasjoner_2030() if AAR_2030 else kombinasjoner())
    if "--del" in sys.argv:  # f.eks. --del 2/3: hver tredje kombinasjon, fra nr. 2
        i, n = map(int, sys.argv[sys.argv.index("--del") + 1].split("/"))
        alle = alle[i - 1::n]
    if TEST:
        alle, aar = [("normal", "ingen", 0, "ingen", 0, "nei"), ("normal", "havvind i sør", 20, "i nord", 10, "ja")], [1996, 2015]
    else:
        aar = None
    print(f"{len(alle)} kombinasjoner", flush=True)
    for i, k in enumerate(alle):
        fil = mappe / f"{navn(*k)}{'_2030' if AAR_2030 else ''}{'_test' if TEST else ''}_aar.csv"
        if fil.exists():
            continue
        t0 = time.time()
        aarstab, uker = beregn(d, *k, aar=aar)
        if AAR_2030:
            aarstab["scenario"] = uker["scenario"] = f"{k[0]} 2030"
        uker.to_csv(fil.with_name(fil.name.replace("_aar.csv", "_uker.csv.gz")), index=False, float_format="%.1f")
        aarstab.to_csv(fil, index=False, float_format="%.1f")  # sist: delen teller som ferdig når denne finnes
        print(f"[{i + 1}/{len(alle)}] {navn(*k)}: median Norge {aarstab['Norge (EUR/MWh)'].median():.0f} EUR/MWh "
              f"({time.time() - t0:.0f} s)", flush=True)
    if not TEST and "--del" not in sys.argv:
        samle()


if __name__ == "__main__":
    main()

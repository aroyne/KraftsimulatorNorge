"""
Inndata til sonemodellen for ett historisk år (foreløpig 2023), time for time.

Kilder:
  - FRAM-datasettet (NVE): forbruksprofiler og -nivå per område og sektor, vindkapasitet,
    overføringskapasiteter, termiske anlegg
  - data/vannkraft/omraader.yaml: vannkraft per område (skalert til NVE, kalibrert)
  - NVEs magasinstatistikk: startfylling og normalfylling
  - ENTSO-E Transparency Platform (data/entsoe/<år>/, standard; kan gjenbrukes med kildehenvisning): timepriser,
    forbruk og produksjon per type per prisområde, og fysisk flyt per forbindelse (verktoy/hent_entsoe.py).
    Alternativt Energy-Charts (data/privat/, bare internt; lag(kilde="energy-charts")). For 2022 og 2023 gir de
    to kildene det samme grunnlaget (Energy-Charts bygger på ENTSO-E for Norden).

Tilsiget i 2023 finnes ikke i FRAM (som går til 2020). Det regnes ut som en energibalanse per uke
for hele landet, slik NVE gjør for nyttbart tilsig:
    tilsig(uke) = vannkraftproduksjon(uke) + endring i magasinfylling(uke)
og fordeles på områder og på regulerbart/uregulert etter normal fordeling for den uka (FRAM 1991–2020).

Sverige (SE1–SE4, med sverige=True): forbruk, vind, kjernekraft og vannkraft for hele Sverige (summert over
SE1–SE4), fordelt på områdene etter FRAM. Vannkraften fra data/vannkraft/sverige.yaml. Tilsiget
har normal fordeling gjennom året, skalert til årets svenske vannkraftproduksjon (magasinet antas å
være like fullt ved slutten av året). Normal- og startfylling fra ENTSO-Es magasinstatistikk.
"""

import os
from dataclasses import dataclass, field

import h5py
import numpy as np
import pandas as pd

from kraftnorge import DATA, FRAM, OMRAADER, SVERIGE
from kraftnorge import vannkraft as vk

# Nabolandsnoder i FRAM → prisområde
NABO = {"FIN": "FI", "DEU": "DE-LU", "NLD": "NL", "GBR": "GB", "POL": "PL", "LTU": "LT"}
# GB-prisen finnes ikke i grunnlaget (ENTSO-E etter 2020, Energy-Charts); NL brukes som erstatning (kabelen NSL, 1400 MW)
ERSTATNING = {"GB": "NL"}


@dataclass
class Inndata:
    tid: pd.DatetimeIndex
    forbruk: pd.DataFrame  # MW per område
    vind: pd.DataFrame  # MW per område
    annet: pd.DataFrame  # MW per område (gass, avfall, annen fornybar): fast produksjon
    tilsig_reg: pd.DataFrame  # MW per område (energi inn i magasinet per time)
    tilsig_ureg: pd.DataFrame  # MW per område
    effekt: pd.Series  # MW per område
    magasin: pd.Series  # MWh per område
    fylling0: pd.Series  # fyllingsgrad ved start
    normal: pd.DataFrame  # normal fyllingsgrad per time
    linjer: pd.DataFrame  # fra, til, kap_fram (MW), kap_tilbake (MW)
    nabopriser: pd.DataFrame  # EUR/MWh per nabo-prisområde
    naboeksport: pd.DataFrame  # MW: faktisk eksport fra Norge til hvert nabo-prisområde (negativ = import)
    info: dict = field(default_factory=dict)
    omraader: list = field(default_factory=lambda: list(OMRAADER))  # områdene i modellen
    # Kapasitet per time (MW), samme kolonner som linjene (rad i linjer). None: FRAM-kapasiteten hele året
    kap_fram_t: pd.DataFrame = None
    kap_tilbake_t: pd.DataFrame = None


def linjekapasitet(d):
    """Kapasitet fram og tilbake per time og linje (arrays n × antall linjer)."""
    n = len(d.tid)
    if d.kap_fram_t is None:
        return (np.tile(d.linjer["kap_fram"].values.astype(float), (n, 1)),
                np.tile(d.linjer["kap_tilbake"].values.astype(float), (n, 1)))
    return d.kap_fram_t.values, d.kap_tilbake_t.values


# År som inngår i snittet med kapasitet="ntc-snitt"
NTC_AAR = [2019, 2020, 2021, 2022, 2023, 2024]
# Kabler som var i oppstart (lav kapasitet mens de ble prøvd ut) teller i snittet først fra dette året
NTC_FULL_DRIFT = {"NO2→DE-LU": 2022, "DE-LU→NO2": 2022, "NO2→GB": 2022, "GB→NO2": 2022}  # NordLink, NSL


def _ntc_aar(aar, tid):
    """NTC for ett år, lagt på tid etter posisjon i året (time nr. i, fra 1. januar)."""
    ntc = pd.read_csv(DATA / "entsoe" / str(aar) / "ntc.csv", index_col=0)
    ntc.index = pd.to_datetime(ntc.index, utc=True).tz_convert(tid.tz)
    ntc = ntc[~ntc.index.duplicated()].reindex(_tidsakse(aar))
    v = ntc.values[np.minimum(np.arange(len(tid)), len(ntc) - 1)]
    return pd.DataFrame(v, index=tid, columns=ntc.columns)


def ntc_snitt(tid, aar=None):
    """Snittet av NTC over flere år for hver time i året (standard NTC_AAR). Timer uten data et år (f.eks. før en kabel
    var i drift, eller før NTC_FULL_DRIFT) teller ikke med. Vedlikehold og begrensninger som går igjen fra år til år, beholdes; et utfall
    i ett bestemt år jevnes ut."""
    aar = aar or NTC_AAR
    alle = [_ntc_aar(a, tid) for a in aar]
    for a, x in zip(aar, alle):
        for k, fra in NTC_FULL_DRIFT.items():
            if a < fra and k in x:
                x[k] = np.nan
    kol = sorted(set().union(*(x.columns for x in alle)), key=str)
    return pd.DataFrame(np.nanmean(np.stack([x.reindex(columns=kol).values for x in alle]), axis=0),
                        index=tid, columns=kol)


def ntc_entsoe(aar, tid, linjer, snitt=False):
    """Handelskapasitet gitt til day-ahead-markedet (MW per time) fra data/entsoe/<år>/ntc.csv
    (hent_entsoe.py --bare ntc). Mangler en linje eller time, brukes FRAM-kapasiteten.
    snitt=True: snittet over NTC_AAR for hver time i året (ntc_snitt) i stedet for året selv.
    Returnerer (fram, tilbake) som DataFrames (tid × linje), og en liste over linjer uten NTC."""
    if snitt:
        ntc = ntc_snitt(tid)
    else:
        ntc = pd.read_csv(DATA / "entsoe" / str(aar) / "ntc.csv", index_col=0)
        ntc.index = pd.to_datetime(ntc.index, utc=True).tz_convert(tid.tz)
        ntc = ntc.reindex(tid)
    fram, tilbake, mangler = {}, {}, []
    for k, r in linjer.iterrows():
        for ut, navn, kap in [(fram, f"{r['fra']}→{r['til']}", r["kap_fram"]),
                              (tilbake, f"{r['til']}→{r['fra']}", r["kap_tilbake"])]:
            if navn in ntc:
                ut[k] = ntc[navn].fillna(kap).clip(lower=0.0)
            else:
                ut[k] = pd.Series(float(kap), index=tid)
                mangler.append(navn)
    return pd.DataFrame(fram, index=tid), pd.DataFrame(tilbake, index=tid), mangler


def _fram(fil):
    return pd.read_excel(FRAM / fil, sheet_name="Data")


def _tidsakse(aar):
    return pd.date_range(f"{aar}-01-01 00:00", f"{aar}-12-31 23:00", freq="h", tz="Etc/GMT-1")


def paa_tidsakse(x, tid):
    """Timeserie(r) fra et historisk år lagt på tidsaksen «tid». Er x fra samme år, er det bare reindeksering.
    Er x fra et annet år (f.eks. prisprofilen fra 2024 i et scenario med grunnlag 2023), starter den på samme
    ukedag som tid[0] (som værårene, se _paa_tidsakse), slik at helg og ukedager stemmer, og går rundt ved slutten."""
    x = x.copy()
    x.index = pd.to_datetime(x.index, utc=True).tz_convert(tid.tz)
    aar = tid[0].year
    if (x.index.year == aar).sum() >= 0.9 * len(tid):
        return x.reindex(tid).interpolate(limit_direction="both")
    kilde = int(pd.Series(x.index.year).mode()[0])
    akse = _tidsakse(kilde)
    xs = x[~x.index.duplicated()].reindex(akse).interpolate(limit_direction="both")
    start = int(np.argmax((akse.dayofweek == tid[0].dayofweek) & (akse.hour == 0)))
    v = xs.values[(start + np.arange(len(tid))) % len(akse)]
    return (pd.DataFrame(v, index=tid, columns=xs.columns) if isinstance(xs, pd.DataFrame)
            else pd.Series(v, index=tid, name=xs.name))


def _til_aar(serie, tid):
    """Legg en FRAM-profil (52 uker fra første mandag) på kalenderåret: manglende timer tas fra uka etter."""
    s = pd.Series(serie.values, index=serie.index.tz_localize("Etc/GMT-1"))
    ut = s.reindex(tid)
    mangler = ut.isna()
    ut[mangler] = s.reindex(tid[mangler] + pd.Timedelta(days=7)).values
    return ut.ffill().bfill()


def forbruk_fram(aar, tid, omraader=OMRAADER):
    """Forbruk per område (MW): FRAMs nivå for året × FRAMs timeprofiler.

    Norge er delt i bygg, industri og annet; Sverige har én profil per område.
    """
    kap = _fram("db50_demand/Demand.Consumers.capacity.xlsx").set_index("ID")
    with h5py.File(FRAM / "db50_demand/Demand.Consumers.profiles.h5") as h:
        idx = pd.to_datetime([x.decode() for x in h["common_index"][:]])
        prof = {k: h["vectors"][k][:] for k in h["vectors"]}
    kol = _kolonne(kap, aar)  # nivået skaleres til faktisk forbruk i lag()
    ut = {}
    for o in omraader:
        deler = [(f"{o}_{x}_cap", f"{o}_{x}_profile") for x in ["buildings", "industry", "other"]]
        if deler[0][0] not in kap.index:
            deler = [(f"{o}_consumption_cap", f"{o}_consumer_profile")]
        s = 0
        for k_id, p_id in deler:
            p = pd.Series(prof[p_id], index=idx)
            s = s + kap.at[k_id, kol] * 1000 / 8760 * _til_aar(p / p.mean(), tid)
        ut[o] = s
    return pd.DataFrame(ut, index=tid)


def _kolonne(kap, aar):
    """FRAM-kolonnen for et år: året selv, ellers nærmeste år (FRAM har 2021, 2023, 2025, …), det senere ved
    likt avstand. For 2022 gir det 2023: i 2021-kolonnen er kablene til DE-LU og GB ikke med, men de gikk
    hele 2022. Kolonnenavnene kan være tall eller tekst."""
    aarstall = {int(k): k for k in kap.columns if str(k).isdigit()}
    return aarstall[min(aarstall, key=lambda a: (abs(a - aar), -a))]


def linjer_fram(aar, omraader=OMRAADER):
    """Alle forbindelser som berører områdene i modellen. Modellområdet står først (fra); mellom to
    modellområder står det først som kommer først i listen (norsk side før svensk)."""
    t = _fram("db60_transmission/Transmission.Grid.xlsx")
    kap = _fram("db60_transmission/Transmission.Grid.capacity.xlsx").set_index("ID")
    t["kap"] = t["Capacity"].map(kap[_kolonne(kap, aar)])
    no = t[t["FromNode"].isin(omraader) | t["ToNode"].isin(omraader)]
    rekkef = lambda x: (omraader.index(x) if x in omraader else len(omraader), x)  # noqa: E731
    rader = {}
    for _, r in no.iterrows():
        a, b = r["FromNode"], r["ToNode"]
        par = tuple(sorted([a, b], key=rekkef))
        d = rader.setdefault(par, {"fra": par[0], "til": par[1], "kap_fram": 0.0, "kap_tilbake": 0.0})
        if (a, b) == par:
            d["kap_fram"] = float(r["kap"])
        else:
            d["kap_tilbake"] = float(r["kap"])
    df = pd.DataFrame(rader.values())
    df["til"] = df["til"].map(lambda x: NABO.get(x, x))
    return df.reset_index(drop=True)


def termisk_fordeling():
    """Andel av norsk gasskraft per område, fra FRAMs termiske anlegg."""
    th = _fram("db40_thermal/Thermal.Generators.xlsx")
    noder = _fram("db00_nodes/Power.Nodes.xlsx").set_index("NodeID")
    kap = _fram("db40_thermal/Thermal.Generators.capacity.xlsx").set_index("ID")
    th["omraade"] = th["PowerNode"].map(noder["Elspot"])
    th = th[th["omraade"].isin(OMRAADER)]
    MW = th["Capacity"].map(kap[2023])
    andel = MW.groupby(th["omraade"]).sum()
    return (andel / andel.sum()).reindex(OMRAADER).fillna(0.0)


def vindkapasitet(aar):
    kap = _fram("db10_wind/Wind.Generators.capacity.xlsx").set_index("ID")
    kol = _kolonne(kap, aar)
    return pd.Series({o: kap.at[f"{o}_wind_onshore_stock_capacity", kol] for o in OMRAADER})


def vannkraft_per_omraade(aar):
    """Faktisk vannkraftproduksjon per område og time (MW) fra ENTSO-E (data/entsoe/<år>/produksjon_NO*.csv),
    eller None hvis filene mangler."""
    filer = {o: DATA / "entsoe" / str(aar) / f"produksjon_{o}.csv" for o in OMRAADER}
    if not all(f.exists() for f in filer.values()):
        return None
    ut = {}
    for o, f in filer.items():
        x = pd.read_csv(f, index_col=0)
        x.index = pd.to_datetime(x.index, utc=True).tz_convert("Etc/GMT-1")
        ut[o] = x[[k for k in x.columns if k.startswith("Hydro")]].sum(axis=1)
    return pd.DataFrame(ut)


def tilsig_fra_balanse(aar, tid, produksjon, per_omraade=True):
    """Tilsig per område og type (MW, time for time) for et år uten FRAM-tilsig.

    Per uke og område:  tilsig = områdets vannkraftproduksjon + endring i områdets magasin.
    Nasjonal produksjon fra grunnlaget (ENTSO-E eller Energy-Charts); fordelingen på områdene etter faktisk produksjon per område
    fra ENTSO-E (per_omraade=True og dataene finnes), ellers etter områdets del av NVEs middelproduksjon.
    Med middelproduksjonen får et område for mye tilsig når det holder igjen vann (Sør-Norge i 2022).
    Uregulert tilsig settes til normalt uregulert tilsig for uka, skalert med hvor vått uka var i hele
    landet; resten er regulerbart.
    """
    vann = produksjon[["Hydro Run-of-River", "Hydro water reservoir", "Hydro pumped storage"]].sum(axis=1)
    mag = vk.nve_fylling_norge_TWh() * 1e6  # MWh
    uker = mag.loc[f"{aar - 1}-12-25":f"{aar}-12-31"]
    # Magasinfylling per område (MWh) og produksjonsandel per område
    ms = pd.read_csv(DATA / "referanse" / "nve_magasinstatistikk.csv")
    el = ms[ms["omrType"] == "EL"].copy()
    el["omraade"] = "NO" + el["omrnr"].astype(str)
    mag_o = el.pivot_table(index=pd.to_datetime(el["dato_Id"]), columns="omraade", values="fylling_TWh")[OMRAADER] * 1e6
    kv = pd.read_csv(DATA / "referanse" / "nve_vannkraftverk.csv")
    midprod = kv.groupby("NO" + kv["ElspotomraadeNummer"].astype(str))["MidProd_91_20"].sum()[OMRAADER]
    prod_andel = midprod / midprod.sum()
    prod_o = vannkraft_per_omraade(aar) if per_omraade else None
    # Klimatologisk fordeling per dag i året (1991–2020), skalerte serier
    klima = pd.read_csv(DATA / "vannkraft" / "tilsig_skalert_GWh_per_dag.csv", index_col=0, parse_dates=True)
    klima = klima.loc["1991":"2020"]
    klima = klima.groupby(klima.index.dayofyear).mean()

    reg = pd.DataFrame(0.0, index=tid, columns=OMRAADER)
    ureg = pd.DataFrame(0.0, index=tid, columns=OMRAADER)
    tilsig_uke = []
    for slutt, forrige in zip(uker.index[1:], uker.index[:-1]):
        # NVEs uke slutter søndag (dato_Id); fyllingen gjelder ved ukas slutt
        start_t = pd.Timestamp(forrige.date(), tz="Etc/GMT-1") + pd.Timedelta(days=1)
        slutt_t = pd.Timestamp(slutt.date(), tz="Etc/GMT-1") + pd.Timedelta(days=1)
        timer = tid[(tid >= start_t) & (tid < slutt_t)]
        if len(timer) == 0:
            continue
        p = vann.reindex(timer).dropna()
        if len(p) < len(timer) * 0.9:  # uke utenfor produksjonsdataene (f.eks. jul året før)
            continue
        P = p.mean() * 24 * 7  # MWh produsert i uka
        E = P + (uker[slutt] - uker[forrige])  # MWh tilsig i uka, hele landet
        tilsig_uke.append((slutt, E / 1e3))
        doy = pd.date_range(slutt - pd.Timedelta(days=6), slutt).dayofyear
        k = klima.loc[klima.index.intersection(doy)].sum()
        vaathet = max(E, 0.0) / k.sum() / 1e3  # forhold til normalt tilsig denne uka (k i GWh)
        andel = prod_andel
        if prod_o is not None:
            q = prod_o.reindex(timer).mean()
            if q.notna().all() and q.sum() > 0:
                andel = q / q.sum()
        for o in OMRAADER:
            E_o = max(andel[o] * P + (mag_o.at[slutt, o] - mag_o.at[forrige, o]), 0.0)
            E_ureg = min(k[f"{o}_uregulert"] * 1e3 * vaathet, E_o)
            reg.loc[timer, o] = (E_o - E_ureg) / (7 * 24)  # ukas energi fordelt jevnt på ukas timer
            ureg.loc[timer, o] = E_ureg / (7 * 24)
    # 1. januar mangler (uka startet i fjor): bruk første hele uke
    forste = reg.index[reg.sum(axis=1) > 0][0]
    reg.loc[:forste - pd.Timedelta(hours=1)] = reg.loc[forste].values
    ureg.loc[:forste - pd.Timedelta(hours=1)] = ureg.loc[forste].values
    return reg, ureg, pd.DataFrame(tilsig_uke, columns=["uke_slutt", "tilsig_GWh"]).set_index("uke_slutt")


LAND = {"SE1": "Sweden", "SE2": "Sweden", "SE3": "Sweden", "SE4": "Sweden", "FI": "Finland", "DK1": "Denmark",
        "DK2": "Denmark", "DE-LU": "Germany", "NL": "Netherlands", "GB": "United Kingdom", "PL": "Poland",
        "LT": "Lithuania", "NO1": "Norway", "NO2": "Norway", "NO3": "Norway", "NO4": "Norway", "NO5": "Norway"}
UTVEKSLING = {"Norway": "utveksling", "Sweden": "utveksling_sverige"}  # filer i data/privat/


def resultatmappe(navn, kilde=None):
    """Mappe for resultater: data/resultater/<navn>/ med grunnlag fra ENTSO-E (kan deles med kildehenvisning),
    data/privat/<navn>/ med Energy-Charts (bare internt). Lager mappen og en kildefil."""
    if (kilde or KILDE) == "energy-charts":
        ut = DATA / "privat" / navn
        ut.mkdir(parents=True, exist_ok=True)
        return ut
    ut = DATA / "resultater" / navn
    ut.mkdir(parents=True, exist_ok=True)
    (ut / "KILDER.txt").write_text(
        "Modellresultater fra KraftsimulatorNorge.\n"
        "Grunnlag: ENTSO-E Transparency Platform (priser, forbruk, produksjon, utveksling, NTC; "
        "https://transparency.entsoe.eu), NVE (FRAM-datasett, tilsig, magasinstatistikk, vannkraftverk) og SSB.\n"
        "Ingen data fra Energy-Charts eller Nord Pool.\n")
    return ut


def _privat(navn, aar, tid):
    x = pd.read_csv(DATA / "privat" / f"{navn}_{aar}.csv", index_col=0, parse_dates=True)
    x.index = pd.to_datetime(x.index, utc=True).tz_convert("Etc/GMT-1")
    return x.reindex(tid).interpolate(limit_direction="both").fillna(0.0)


# Grunnlag fra ENTSO-E (kan publiseres med kildehenvisning) i stedet for Energy-Charts (bare internt).
# Tabellene får samme kolonnenavn som Energy-Charts-filene, slik at resten av modellen er lik.
KILDE = "entsoe"
ENTSOE_TIL_EC = {"Hydro Run-of-river and pondage": "Hydro Run-of-River", "Hydro Water Reservoir": "Hydro water reservoir",
                 "Hydro Pumped Storage": "Hydro pumped storage", "Fossil Gas": "Fossil gas", "Wind Onshore": "Wind onshore",
                 "Wind Offshore": "Wind offshore", "Waste": "Waste", "Biomass": "Biomass", "Nuclear": "Nuclear",
                 "Solar": "Solar", "Other renewable": "Other renewables", "Other": "Others"}


def _entsoe(fil, aar, tid):
    x = pd.read_csv(DATA / "entsoe" / str(aar) / fil, index_col=0)
    x.index = pd.to_datetime(x.index, utc=True).tz_convert("Etc/GMT-1")
    return x.reindex(tid).interpolate(limit_direction="both").fillna(0.0)


def _entsoe_produksjon(omraader, aar, tid, forbruk_omr):
    """Produksjon per type for flere prisområder summert (MW), med Energy-Charts-navn, pluss «Load» og
    «Cross border electricity trading» (nettoimport, positiv = import)."""
    sum_ = None
    for o in omraader:
        x = _entsoe(f"produksjon_{o}.csv", aar, tid)
        x = x[[k for k in x.columns if "(forbruk)" not in k]].rename(columns=ENTSOE_TIL_EC)
        x = x.T.groupby(level=0).sum().T
        sum_ = x if sum_ is None else sum_.add(x, fill_value=0.0)
    prod = sum_.fillna(0.0)
    prod["Load"] = _entsoe("forbruk.csv", aar, tid)[forbruk_omr].sum(axis=1)
    return prod


def _entsoe_utveksling(land, aar, tid):
    """Fysisk utveksling (MW) fra et land («Norway»/«Sweden») per naboland, positiv = import (som Energy-Charts)."""
    flyt = _entsoe("flyt.csv", aar, tid)
    ut = {}
    for k in flyt.columns:
        a, b = k.split("→")
        if LAND.get(a) == land and LAND.get(b) not in (None, land):
            ut[LAND[b]] = ut.get(LAND[b], 0.0) - flyt[k]
        elif LAND.get(b) == land and LAND.get(a) not in (None, land):
            ut[LAND[a]] = ut.get(LAND[a], 0.0) + flyt[k]
    return pd.DataFrame(ut, index=tid)


def _tabell(navn, aar, tid, kilde=None):
    """Grunnlagstabell fra valgt kilde: «priser», «norge_produksjon», «sverige_produksjon», «utveksling»
    (fra Norge) eller «utveksling_sverige». kilde: «entsoe» (standard, KILDE) eller «energy-charts» (data/privat/)."""
    kilde = kilde or KILDE
    if kilde == "energy-charts":
        return _privat(navn, aar, tid)
    if kilde != "entsoe":
        raise ValueError(f"ukjent kilde: {kilde}")
    if navn == "priser":
        p = pd.read_csv(DATA / "entsoe" / str(aar) / "priser.csv", index_col=0)
        p.index = pd.to_datetime(p.index, utc=True).tz_convert("Etc/GMT-1")
        return p.reindex(tid).interpolate(limit_direction="both")
    if navn in ("norge_produksjon", "sverige_produksjon"):
        omr = OMRAADER if navn == "norge_produksjon" else SVERIGE
        prod = _entsoe_produksjon(omr, aar, tid, omr)
        prod["Cross border electricity trading"] = _entsoe_utveksling(
            "Norway" if navn == "norge_produksjon" else "Sweden", aar, tid).sum(axis=1)
        return prod
    if navn in ("utveksling", "utveksling_sverige"):
        return _entsoe_utveksling("Norway" if navn == "utveksling" else "Sweden", aar, tid)
    raise ValueError(f"ukjent tabell: {navn}")


def historisk_eksport(aar, tid, linjer, omraader=OMRAADER, kilde=None):
    """Faktisk eksport (MW) fra modellområdene til hvert nabo-prisområde utenfor modellen.

    Grunnlaget gir flyten per land og naboland (positiv = import). Har nabolandet flere
    prisområder mot samme land (f.eks. SE1–SE3 mot Norge, DK1/DK2 mot Sverige), fordeles flyten
    etter kapasiteten i forbindelsene i den retningen flyten går. Flyt mellom to land som begge
    er i modellen (Norge–Sverige), er ikke med: den er en del av modellen.
    """
    ut = linjer[~linjer["til"].isin(omraader)].copy()
    ut["fra_land"] = ut["fra"].map(LAND)
    ut["til_land"] = ut["til"].map(LAND)
    eks = pd.DataFrame(0.0, index=tid, columns=sorted(ut["til"].unique()))
    for fra_land, gr in ut.groupby("fra_land"):
        flyt = _tabell(UTVEKSLING[fra_land], aar, tid, kilde)
        kap_ut = gr.groupby("til")["kap_fram"].sum()
        kap_inn = gr.groupby("til")["kap_tilbake"].sum()
        for nb in kap_ut.index:
            land = LAND[nb]
            brodre = [n for n in kap_ut.index if LAND[n] == land]
            e = -flyt[land]  # eksport positiv
            andel_ut = kap_ut[nb] / kap_ut[brodre].sum()
            andel_inn = kap_inn[nb] / kap_inn[brodre].sum()
            eks[nb] += np.where(e >= 0, e * andel_ut, e * andel_inn)
    return eks


def sverige(aar, tid, kilde=None):
    """Inndata for SE1–SE4 (se modulens beskrivelse). Returnerer dict med samme felt som Inndata."""
    prod = _tabell("sverige_produksjon", aar, tid, kilde)
    fb = forbruk_fram(aar, tid, SVERIGE)
    fb *= prod["Load"].sum() / fb.sum().sum()
    kap = _fram("db10_wind/Wind.Generators.capacity.xlsx").set_index("ID")
    kol = _kolonne(kap, aar)
    vk_ = pd.Series({o: kap.at[f"{o}_wind_onshore_stock_capacity", kol] for o in SVERIGE})
    vind = pd.DataFrame({o: prod["Wind onshore"] * vk_[o] / vk_.sum() for o in SVERIGE}, index=tid)
    # Kjernekraft i SE3; sol, gass og «annet» (mest kraftvarme) etter forbruk
    rest = prod[[k for k in ["Solar", "Others", "Fossil gas", "Biomass", "Waste"] if k in prod]].sum(axis=1)
    andel_fb = fb.sum() / fb.sum().sum()
    annet = pd.DataFrame({o: rest * andel_fb[o] for o in SVERIGE}, index=tid)
    annet["SE3"] += prod.get("Nuclear", 0.0)

    with open(DATA / "vannkraft" / "sverige.yaml") as f:
        import yaml
        par = yaml.safe_load(f)
    effekt = pd.Series({o: float(par[o]["effekt_MW"]) for o in SVERIGE})
    magasin = pd.Series({o: par[o]["magasin_TWh"] * 1e6 for o in SVERIGE})
    # Tilsig: normalt forløp (snitt per dag i året 1991–2020), skalert til årets produksjon
    klima = pd.read_csv(DATA / "vannkraft" / "tilsig_sverige_skalert_GWh_per_dag.csv", index_col=0, parse_dates=True)
    klima = klima.loc["1991":"2020"]
    klima = klima.groupby(klima.index.dayofyear).mean()
    doy = np.minimum(tid.dayofyear, 365)
    timer = klima.reindex(doy).set_axis(tid) * 1000 / 24  # MW
    vann_aar = prod["Hydro water reservoir"].sum() + prod.get("Hydro Run-of-River", pd.Series(0.0, index=tid)).sum()
    timer *= vann_aar / timer.sum().sum()
    reg = pd.DataFrame({o: timer[f"{o}_regulerbart"] for o in SVERIGE}, index=tid)
    ureg = pd.DataFrame({o: timer[f"{o}_uregulert"] for o in SVERIGE}, index=tid)
    # Fylling: ENTSO-Es magasinstatistikk per område (normal = median per uke over årene som er hentet),
    # start = målt fylling ved årsskiftet. Mangler den: et norsk område med lignende magasin.
    fylling = vk.fylling_alle()[SVERIGE]
    normal = vk.normalfylling(fylling, tid)
    for_start = fylling.loc[:f"{aar}-01-01"].dropna()
    fylling0 = for_start.iloc[-1] if len(for_start) else normal.iloc[0]
    info = {"faktisk_produksjon_sverige": prod, "vannkraft_faktisk_sverige_TWh": vann_aar / 1e6,
            "fylling_maalt_sverige": fylling.loc[f"{aar - 1}-12-25":f"{aar}-12-31"],
            "forbruk_sverige_TWh": fb.sum().sum() / 1e6}
    return dict(forbruk=fb, vind=vind, annet=annet, tilsig_reg=reg, tilsig_ureg=ureg, effekt=effekt,
                magasin=magasin, fylling0=fylling0, normal=normal, info=info)


# Klimaendringer i tilsiget (følsomhetstest, verktoy/klima.py). Faktor på tilsiget per årstid (måneder), likt for
# alle områder (i Sverige bare fordelingen over året, se les_tilsig). «2050»: ca. 2031–2060 i et høyt utslippsscenario, fra 1991–2020:
#   vinter (des–feb) +34 %, høst (sep–nov) +12 % og sommer (jun–aug) −14 %: halvparten av endringene mot 2071–2100 i
#   Klima i Norge 2025 (+68, +24 og −27 %); våren (mar–mai) +21 % slik at tilsiget i Norge i alt øker med 5 % (NVE
#   2019: +4 % mot 2031–2060, RCP8.5; Klima i Norge 2025: +7 % avrenning mot midten av århundret). Snøsmeltingen
#   kommer tidligere og blir mindre. Områder med mye sommertilsig (nord) øker minst (NO4 ca. +2 %, NO1 ca. +6 %).
# Settes med miljøvariabelen KRAFTNORGE_KLIMA (så den følger med til prosessene som regner værårene).
KLIMA_SCENARIOER = {"2050": {12: 1.34, 1: 1.34, 2: 1.34, 3: 1.21, 4: 1.21, 5: 1.21, 6: 0.86, 7: 0.86, 8: 0.86,
                             9: 1.12, 10: 1.12, 11: 1.12}}
KLIMA = os.environ.get("KRAFTNORGE_KLIMA") or None


def les_tilsig():
    """Daglig tilsig (GWh) per område og type for alle værår (Norge og Sverige), skalert til dagens system, med
    klimaendringene i KLIMA hvis de er slått på."""
    dag = pd.read_csv(DATA / "vannkraft" / "tilsig_skalert_GWh_per_dag.csv", index_col=0, parse_dates=True)
    se = DATA / "vannkraft" / "tilsig_sverige_skalert_GWh_per_dag.csv"
    if se.exists():
        dag = dag.join(pd.read_csv(se, index_col=0, parse_dates=True))
    if KLIMA:
        f = dag.index.month.map(KLIMA_SCENARIOER[KLIMA]).values.astype(float)
        ny = dag.mul(f, axis=0)
        # Sverige: bare tilsiget over året endres (tidligere snøsmelting, mer om vinteren), ikke mengden per år;
        # faktorene er laget for Norge, og Sør-Sverige med mye vintertilsig ville ellers fått +14–18 %
        se = [k for k in dag.columns if k.startswith("SE")]
        ny[se] = ny[se] * (dag[se].sum() / ny[se].sum())
        dag = ny
    return dag


def tilsig_vaeraar(aar):
    """Daglig tilsig (GWh) per område og type for et værår (1991–2020) fra FRAM, skalert til dagens system."""
    dag = les_tilsig()
    dag = dag.loc[str(aar)]
    return dag[~((dag.index.month == 2) & (dag.index.day == 29))]  # 365 dager


_PROFILER = {}


def _fram_profiler(fil, navn):
    """Timeserier fra en FRAM-profilfil (h5), lest én gang per prosess."""
    if fil not in _PROFILER:
        with h5py.File(FRAM / fil) as h:
            idx = pd.to_datetime([x.decode() for x in h["common_index"][:]])
            _PROFILER[fil] = pd.DataFrame({k: h["vectors"][k][:] for k in h["vectors"]}, index=idx)
    return _PROFILER[fil][navn]


NORMALPERIODE = (1991, 2019)
# Hvor mye av FRAMs temperaturavvik i forbruket som brukes. FRAMs værårsprofiler gir 2010 (kaldt) 8 % mer forbruk
# enn normalt og en topp på 30 GW for Norge; i virkeligheten var 2010 ca. 4 % over normalt og rekorden er ca. 26 GW.
TEMPERATURFOLSOMHET = 0.5


def _paa_tidsakse(p, aar, tid):
    """Værårets timeserie lagt på tidsaksen «tid» (n × serier), med start på samme ukedag som «tid»."""
    aaret = p.loc[str(aar)]
    if len(aaret) == 0:
        raise ValueError(f"profilen har ikke værår {aar}")
    start = int(np.argmax((aaret.index.dayofweek == tid[0].dayofweek) & (aaret.index.hour == 0)))
    return aaret.values[(start + np.arange(len(tid))) % len(aaret)]


def _vaerprofil(fil, navn, aar, tid):
    """Profilen for et værår på tidsaksen «tid», delt på snittet over normalperioden (snitt 1)."""
    p = _fram_profiler(fil, navn)
    snitt = p.loc[str(NORMALPERIODE[0]):str(NORMALPERIODE[1])].mean().values
    return pd.DataFrame(_paa_tidsakse(p, aar, tid) / snitt, index=tid, columns=navn)


def _vaeravvik(fil, navn, aar, tid):
    """Værårets døgnsnitt delt på det normale døgnsnittet samme dag (snitt over normalperioden).
    Gir hvor mye kaldere/varmere (mer/mindre forbruk) hver dag er enn normalt, uten å endre formen."""
    p = _fram_profiler(fil, navn)
    dag = np.arange(len(tid)) // 24
    def dogn(x):
        return pd.DataFrame(x).groupby(dag).transform("mean").values
    normal = np.mean([dogn(_paa_tidsakse(p, a, tid)) for a in range(NORMALPERIODE[0], NORMALPERIODE[1] + 1)], axis=0)
    return pd.DataFrame(dogn(_paa_tidsakse(p, aar, tid)) / normal, index=tid, columns=navn)


def vaeraar(d, aar, startfylling="normal", vind=True, forbruk=True, aar_sverige=None):
    """Kopi av inndata med været fra et værår i FRAM i stedet for det historiske året:
      - tilsig (1991–2020): FRAMs tilsig, skalert til dagens system
      - vind (1951–2019, vind=True): grunnlagets vindproduksjon i snitt × værårets profil (snitt 1 over 1991–2019)
      - forbruk (1960–2020, forbruk=True): grunnlagets forbruk time for time × værårets avvik fra et normalt
        døgn (temperatur), dempet med TEMPERATURFOLSOMHET. FRAMs værårsprofiler har større sesongsving enn
        dagens forbruk (toppen i 2010 ville blitt 33 GW for Norge), så bare avviket brukes.
    Nivåene (energi per år i et normalår) er altså grunnlagets; værået gir variasjonen. Priser og kapasitet
    beholdes. startfylling: «normal» (normalfyllingen ved årets start, nøytralt for scenarioer), «aaret», eller en
    Series med fyllingsgrad per område (f.eks. fra slutten av forrige værår, se scenario.kjor_rekke).
    aar_sverige: tilsiget i Sverige fra et annet værår (følsomhetstest: Norge tørt, Sverige ikke); ellers samme år."""
    from copy import copy
    dag = tilsig_vaeraar(aar)
    i = np.minimum(d.tid.dayofyear.values, 365) - 1  # dagnummer i værårets 365 dager
    ny = copy(d)
    O = list(d.omraader)
    ny.tilsig_reg = pd.DataFrame({o: dag[f"{o}_regulerbart"].values[i] * 1000 / 24 for o in O}, index=d.tid)
    ny.tilsig_ureg = pd.DataFrame({o: dag[f"{o}_uregulert"].values[i] * 1000 / 24 for o in O}, index=d.tid)
    if aar_sverige is not None:
        se = tilsig_vaeraar(aar_sverige)
        for o in [o for o in O if o.startswith("SE")]:
            ny.tilsig_reg[o] = se[f"{o}_regulerbart"].values[i] * 1000 / 24
            ny.tilsig_ureg[o] = se[f"{o}_uregulert"].values[i] * 1000 / 24
    oppr = (d.info or {}).get("opprusting") if isinstance(d.info, dict) else None
    if oppr:  # opprusting og utvidelse (utbygging.bygg): mer regulert tilsig
        for o, f in oppr.items():
            ny.tilsig_reg[o] = ny.tilsig_reg[o] * f
    if vind:
        prof = _vaerprofil("db10_wind/Wind.Generators.profiles.h5", [f"{o}_wind_onshore_stock_profile" for o in O],
                           aar, d.tid)
        ny.vind = pd.DataFrame(prof.values * d.vind[O].mean().values, index=d.tid, columns=O)
    if forbruk:
        avvik = _vaeravvik("db50_demand/Demand.Consumers.profiles.weatheryears.h5",
                           [f"{o}_consumption_profile" for o in O], aar, d.tid)
        faktor = 1.0 + TEMPERATURFOLSOMHET * (avvik.values - 1.0)
        temp = (d.info or {}).get("temperatur") if isinstance(d.info, dict) else None
        grunn = d.forbruk[O].copy()
        if temp is not None:  # elbiler og bedre bygg (utbygging.bygg): tas ut og regnes på nytt med værårets temperatur
            grunn[temp["tillegg"].columns] = grunn[temp["tillegg"].columns] - temp["tillegg"].values
        ny.forbruk = pd.DataFrame(grunn.values * faktor, index=d.tid, columns=O)
        if temp is not None:
            from kraftnorge.utbygging import temperaturtillegg
            t = temperaturtillegg(ny.forbruk, temp["spes"])
            ny.forbruk[t.columns] = ny.forbruk[t.columns] + t
    sol = (d.info or {}).get("sol") if isinstance(d.info, dict) else None
    if sol:  # ny solkraft (utbygging.bygg): normalårets profil byttes med værårets
        from kraftnorge.utbygging import solprofil, solprofil_vaeraar
        ny.annet = d.annet.copy()
        n = len(d.tid)
        for o, twh in sol.items():
            ny.annet[o] = ny.annet[o] + (solprofil_vaeraar(d.tid, o, aar) - solprofil(d.tid, o)) * twh * 1e6 / n
    if isinstance(startfylling, pd.Series):  # f.eks. fyllingen ved slutten av forrige værår
        ny.fylling0 = startfylling[d.omraader].astype(float).copy()
    elif startfylling == "normal":
        ny.fylling0 = d.normal[d.omraader].iloc[0].copy()
    elif startfylling != "aaret":
        raise ValueError(f"ukjent startfylling: {startfylling}")
    ny.info = {**d.info, "vaeraar": aar}
    return ny


def lag(aar=2023, med_sverige=False, kapasitet="fram", maalfylling="median", kilde=None):
    """Inndata for ett år. med_sverige: SE1–SE4 er egne områder i modellen (ellers naboland med pris).
    kapasitet: «fram» (FRAM-kapasiteten hele året), «ntc» (handelskapasiteten som faktisk ble gitt til markedet,
    time for time, fra ENTSO-E; for å gjenskape historiske år) eller «ntc-snitt» (snittet av NTC over NTC_AAR for
    hver time i året; for scenarioer).
    maalfylling: fyllingen regelen trekker mot (feltet normal). «median» (historisk median per uke) eller «betinget» (forventet
    fylling gitt startfyllingen: avviket ved start avtar gradvis, se vannkraft.betinget_normal).
    kilde: grunnlaget for priser, produksjon, forbruk og utveksling: «entsoe» (standard, KILDE; kan publiseres med
    kildehenvisning) eller «energy-charts» (data/privat/, bare internt)."""
    tid = _tidsakse(aar)
    omraader = OMRAADER + (SVERIGE if med_sverige else [])
    kilde = kilde or KILDE
    priser = _tabell("priser", aar, tid, kilde)
    prod = _tabell("norge_produksjon", aar, tid, kilde)
    for k in ["Waste", "Other renewables", "Fossil gas", "Wind onshore", "Hydro Run-of-River", "Hydro water reservoir",
              "Hydro pumped storage"]:
        if k not in prod:
            prod[k] = 0.0

    # Forbruk: FRAMs profiler, skalert til faktisk norsk forbruk det året
    fb = forbruk_fram(aar, tid)
    fb *= prod["Load"].sum() / fb.sum().sum()

    # Vind: faktisk norsk vindproduksjon, fordelt etter kapasitet
    kap = vindkapasitet(aar)
    vind = pd.DataFrame({o: prod["Wind onshore"] * kap[o] / kap.sum() for o in OMRAADER}, index=tid)

    # Annen fast produksjon: gass etter FRAMs anlegg, avfall og annen fornybar etter forbruk
    gass = termisk_fordeling()
    rest = prod[["Waste", "Other renewables"]].sum(axis=1)
    andel_fb = fb.sum() / fb.sum().sum()
    annet = pd.DataFrame({o: prod["Fossil gas"] * gass[o] + rest * andel_fb[o] for o in OMRAADER}, index=tid)

    # Vannkraft
    par = vk.omraadeparametre()
    effekt = pd.Series({o: par[o]["effekt_MW"] for o in OMRAADER})
    magasin = pd.Series({o: par[o]["magasin_TWh"] * 1e6 for o in OMRAADER})
    fylling = vk.nve_fylling()
    fylling0 = fylling.loc[:f"{aar}-01-01"].iloc[-1]
    normal = vk.normalfylling(fylling, tid)
    reg, ureg, tilsig_uke = tilsig_fra_balanse(aar, tid, prod)

    linjer = linjer_fram(aar, omraader)
    nabo = sorted(set(linjer["til"]) - set(omraader))
    nabopriser = pd.DataFrame({n: priser[ERSTATNING.get(n, n)] for n in nabo}, index=tid)
    naboeksport = historisk_eksport(aar, tid, linjer, omraader, kilde)[nabo]

    info = {
        "aar": aar,
        "forbruk_TWh": fb.sum().sum() / 1e6,
        "vind_TWh": vind.sum().sum() / 1e6,
        "annet_TWh": annet.sum().sum() / 1e6,
        "tilsig_TWh": (reg.sum().sum() + ureg.sum().sum()) / 1e6,
        "vannkraft_faktisk_TWh": prod[["Hydro Run-of-River", "Hydro water reservoir", "Hydro pumped storage"]].sum().sum() / 1e6,
        "nettoeksport_faktisk_TWh": -prod["Cross border electricity trading"].sum() / 1e6,
        "tilsig_uke": tilsig_uke,
        "faktiske_priser": priser[omraader],
        "faktisk_produksjon": prod,
        "nve_fylling": fylling.loc[f"{aar - 1}-12-25":f"{aar}-12-31"],
    }
    info["eksport_faktisk_TWh"] = naboeksport.clip(lower=0).sum() / 1e6
    info["import_faktisk_TWh"] = -naboeksport.clip(upper=0).sum() / 1e6
    # Faktisk flyt Norge → Sverige (MW, positiv = eksport fra Norge), til kontroll
    info["norge_sverige_faktisk"] = -_tabell("utveksling", aar, tid, kilde)["Sweden"]
    # Faktisk eksport per land (MW, positiv = eksport), fra Norge og (om med) fra Sverige
    info["utveksling_faktisk"] = {"NO": -_tabell("utveksling", aar, tid, kilde)}
    info["kilde"] = kilde
    if med_sverige:
        info["utveksling_faktisk"]["SE"] = -_tabell("utveksling_sverige", aar, tid, kilde)
    if med_sverige:
        se = sverige(aar, tid, kilde)
        fb, vind, annet = pd.concat([fb, se["forbruk"]], axis=1), pd.concat([vind, se["vind"]], axis=1), pd.concat([annet, se["annet"]], axis=1)
        reg, ureg = pd.concat([reg, se["tilsig_reg"]], axis=1), pd.concat([ureg, se["tilsig_ureg"]], axis=1)
        effekt, magasin = pd.concat([effekt, se["effekt"]]), pd.concat([magasin, se["magasin"]])
        fylling0, normal = pd.concat([fylling0.rename(None), se["fylling0"].rename(None)]), pd.concat([normal, se["normal"]], axis=1)
        info.update(se["info"])
    kf = kt = None
    if kapasitet in ("ntc", "ntc-snitt"):
        kf, kt, mangler = ntc_entsoe(aar, tid, linjer, snitt=kapasitet == "ntc-snitt")
        info["ntc_mangler"] = mangler
        if mangler:
            print(f"NTC mangler for {', '.join(mangler)}: bruker FRAM-kapasiteten")
    elif kapasitet != "fram":
        raise ValueError(f"ukjent kapasitet: {kapasitet}")
    if maalfylling == "betinget":
        normal = vk.betinget_normal(normal, fylling0, tid)
    elif maalfylling != "median":
        raise ValueError(f"ukjent maalfylling: {maalfylling}")
    return Inndata(tid, fb, vind, annet, reg, ureg, effekt, magasin, fylling0, normal, linjer, nabopriser,
                   naboeksport, info, omraader, kf, kt)

"""
Fleksibelt forbruk: en del av forbruket i Norge som svarer på prisen.

Uten dette er alt forbruk fast, og modellen reagerer ca. 1,5–2 ganger for sterkt når kraftbalansen endres
(se notater/sammenligning_nve_statnett.md). I virkeligheten svarer deler av forbruket på prisen:

  - ned: industri som reduserer produksjonen når prisen er høy (og annet forbruk som kan utsettes),
  - opp: elkjeler, hydrogen og annet som bruker mer strøm når prisen er lav (i stedet for olje, gass eller bio).

Begge deler er trinn (MW) med en pris. Prisene er gitt som faktorer av scenarioets prisnivå på kontinentet
(d.info["prisnivaa"], satt av scenario.anvend), slik at forbruket svarer likt i krise, normal og lav. Uten
scenario brukes snittet av nabolandenes priser.

Trinnene ligger rundt dagens prisnivå i Norge, slik at forbruket er omtrent det samme som i dag uten utbygging,
men demper utslaget når kraftbalansen endres. Mengden (FLEKS_MW) er kalibrert mot NVE, se
notater/sammenligning_nve_statnett.md.

Forbruket fordeles på de norske områdene etter snittforbruket. Sverige har ikke fleksibelt forbruk i modellen.
Brukes av sonemodell.simuler (timeoppgjøret) og systemsdp.verdikurver (vannverdiene).
"""

import numpy as np

NORGE = ["NO1", "NO2", "NO3", "NO4", "NO5"]

# MW i Norge totalt for hver retning; 0 slår av fleksibelt forbruk. Kalibrert 6. desember 2026 (2023-været, scenario
# normal) mot NVE: 2500 MW gir +1,2 øre/kWh per TWh industri i sør (NVE ca. +1,0), −1,15 per TWh havvind i sør
# (NVE −1,0 til −1,2) og −1,9 i NO4 per TWh landvind i nord (NVE ca. −1,7). Uten: +1,8, −2,0 og −2,9.
# Uten utbygging flyttes ca. 3,5 TWh hver vei i løpet av året, og snittprisen endres under 1 %.
FLEKS_MW = {"ned": 2500.0, "opp": 2500.0}
# Prisen for hvert trinn som faktor av prisnivået på kontinentet; MW deles likt på trinnene. Trinnene ligger rundt
# dagens prisnivå i Norge (ca. 0,7 × kontinentet). Lenger unna (ned 1,0–1,5, opp 0,2–0,5) dempet de lite.
FAKTORER = {"ned": (0.8, 0.9, 1.0, 1.2), "opp": (0.65, 0.55, 0.45, 0.35)}
# Ekstra sparing når prisen blir svært høy (følsomhetstest, verktoy/torre_aar_folsomhet.py): (MW i Norge, EUR/MWh),
# faste priser uavhengig av scenarioet. Tom = av (standard).
KRISESPARING = []


def prisnivaa(d):
    p = d.info.get("prisnivaa") if isinstance(d.info, dict) else None
    return float(p) if p else float(d.nabopriser.mean().mean())


def trinn(d, prisfaktor=1.0):
    """Trinnene for inndata d. Returnerer (mw, pris, fortegn):
    mw: (antall områder i d.omraader, T) MW per område og trinn,
    pris: (T,) EUR/MWh, fortegn: (T,) +1 for ned (virker som produksjon), −1 for opp (ekstra forbruk).
    Tomme arrays hvis fleksibelt forbruk er slått av."""
    omr = [o for o in d.omraader if o in NORGE]
    if not omr or (FLEKS_MW["ned"] <= 0 and FLEKS_MW["opp"] <= 0):
        return np.zeros((len(d.omraader), 0)), np.zeros(0), np.zeros(0)
    snitt = d.forbruk[omr].mean()
    andel = np.array([snitt[o] / snitt.sum() if o in omr else 0.0 for o in d.omraader])
    p0 = prisnivaa(d) * prisfaktor
    mw, pris, fortegn = [], [], []
    for retning, tegn in [("ned", 1.0), ("opp", -1.0)]:
        f = FAKTORER[retning]
        for faktor in f:
            mw.append(andel * FLEKS_MW[retning] / len(f))
            pris.append(p0 * faktor)
            fortegn.append(tegn)
    for m, p in KRISESPARING:
        mw.append(andel * m)
        pris.append(float(p))
        fortegn.append(1.0)
    return np.array(mw).T, np.array(pris), np.array(fortegn)


def netto_forbruk(lam, mw_sum, pris, fortegn):
    """Ekstra forbruk (MW, negativt = redusert) i systemet for hver pris i lam (vektor), gitt trinnene summert over
    områdene (mw_sum). Ned-trinn reduserer når prisen er minst trinnets pris; opp-trinn bruker mer når prisen er
    høyst trinnets pris."""
    lam = np.asarray(lam, dtype=float)[:, None]
    aktiv = np.where(fortegn[None, :] > 0, lam >= pris[None, :], lam <= pris[None, :])
    return (aktiv * (-fortegn[None, :]) * mw_sum[None, :]).sum(axis=1)

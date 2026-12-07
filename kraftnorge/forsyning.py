"""
Forsyningssikkerhet i de verste timene: nøkkeltall for én kjøring (inndata d, resultat r fra sonemodell.simuler).

Årsprisen sier lite om de få timene der det er trangt. Her måles, for Norge, nord (NO3, NO4) og sør (NO1, NO2, NO5):

  - Udekket forbruk: forbruk modellen ikke klarte å dekke (prisen når PRISTAK). Det er rasjonering i modellen.
  - Margin uten import: egen produksjonsevne minus forbruket i den strammeste timen (GW). Egen produksjonsevne er
    vannkraft (turbinkapasiteten, høyst det som er igjen i magasinet), vind og annet (også kjernekraft) som faktisk
    blåser og går den timen, og fleksibelt forbruk som kan kobles ut (kraftnorge.fleks). Negativ: området er avhengig
    av import i den timen.
  - Margin med import: det samme pluss det som kan importeres på linjene inn til området den timen. Negativ: det
    holder ikke selv med full import, og noe forbruk må kobles ut. Importen forutsetter at naboene har kraft å selge.
  - Pris i de dyreste timene: høyeste timepris, snittet i de 100 dyreste timene, og timer med knapphetspris (over
    KNAPPHET × prisnivået i Europa i scenarioet: prisen er da godt over det Norge kan importere til, og det er
    knapt). Fordi vannverdiene stiger når magasinene tømmes, viser knappheten seg som pris lenge før forbruket ikke
    blir dekket.
  - Laveste fylling i magasinene: Norges knapphet er først og fremst energi (vann), ikke effekt.

Modellen regner en time for seg (med vannverdier for framtiden). Den har ikke reserver, feil på linjer eller
kraftverk, eller begrensninger i nettet inne i hvert område, så marginene er bedre enn i virkeligheten. De er best
til å sammenligne valg: hvor mye trangere blir de verste timene med et valg?
"""

import numpy as np
import pandas as pd

GRUPPER = {"Norge": ["NO1", "NO2", "NO3", "NO4", "NO5"], "nord": ["NO3", "NO4"], "sør": ["NO1", "NO2", "NO5"]}
KNAPPHET = 1.5  # knapphetspris: over 1,5 × prisnivået i Europa (krise 300, normal 120, lav 60 EUR/MWh)
DYRESTE = 100  # timer
UDEKKET_MIN = 1.0  # MW: mindre enn dette telles ikke (avrunding i LP-en)


def _importkapasitet(d, g):
    """MW som kan importeres til gruppen g per time (array, lengde antall timer)."""
    from kraftnorge.inndata import linjekapasitet
    fram, tilbake = linjekapasitet(d)
    inn = np.zeros(len(d.tid))
    for k, (fra, til) in enumerate(d.linjer[["fra", "til"]].values):
        if fra not in g and til in g:
            inn += fram[:, k]
        elif fra in g and til not in g:
            inn += tilbake[:, k]
    return inn


def timeserier(d, r):
    """Per time og gruppe: margin uten og med import (MW), udekket forbruk (MW) og forbruksvektet pris."""
    from kraftnorge import fleks
    mw, _, fortegn = fleks.trinn(d)
    fleks_ned = pd.Series(mw[:, fortegn > 0].sum(axis=1) if len(fortegn) else 0.0, index=d.omraader)
    magasin_mw = r.fylling[d.omraader].shift(1).fillna(d.fylling0[d.omraader]) * d.magasin[d.omraader]
    vann = np.minimum(d.effekt[d.omraader].values[None, :], magasin_mw.values + d.tilsig_ureg[d.omraader].values)
    vann = pd.DataFrame(vann, index=d.tid, columns=d.omraader)
    ut = {}
    for navn, g in GRUPPER.items():
        g = [o for o in g if o in d.omraader]
        egen = (vann[g] + d.vind[g] + d.annet[g]).sum(axis=1) + fleks_ned[g].sum() - d.forbruk[g].sum(axis=1)
        v = d.forbruk[g]
        ut[navn] = pd.DataFrame({
            "margin uten import": egen,
            "margin med import": egen + _importkapasitet(d, g),
            "udekket": r.udekket[g].sum(axis=1),
            "pris": (r.pris[g] * v).sum(axis=1) / v.sum(axis=1),
        }, index=d.tid)
    return ut


def nokkeltall(d, r):
    """Nøkkeltall for forsyningssikkerhet (dict), for nøkkeltall-tabellen i scenario.kjor_vaeraar(forsyning=True)."""
    from kraftnorge import fleks
    grense = KNAPPHET * fleks.prisnivaa(d)
    rad = {}
    for navn, t in timeserier(d, r).items():
        g = [o for o in GRUPPER[navn] if o in d.omraader]
        M = d.magasin[g]
        rad[f"Udekket forbruk {navn} (GWh)"] = t["udekket"].sum() / 1e3
        rad[f"Timer med udekket forbruk {navn}"] = int((t["udekket"] > UDEKKET_MIN).sum())
        rad[f"Laveste fylling {navn} (%)"] = 100 * float(((r.fylling[g] * M).sum(axis=1) / M.sum()).min())
        rad[f"Laveste margin uten import {navn} (GW)"] = t["margin uten import"].min() / 1e3
        rad[f"Laveste margin med import {navn} (GW)"] = t["margin med import"].min() / 1e3
        rad[f"Timer uten egen margin {navn}"] = int((t["margin uten import"] < 0).sum())
        rad[f"Høyeste timepris {navn} (EUR/MWh)"] = t["pris"].max()
        rad[f"De {DYRESTE} dyreste timene {navn} (EUR/MWh)"] = t["pris"].nlargest(DYRESTE).mean()
        rad[f"Timer med knapphetspris {navn}"] = int((t["pris"] > grense).sum())
    return rad

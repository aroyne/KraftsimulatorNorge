"""
Utbygging i Norge (og Sverige): ny vindkraft, nytt forbruk og nye kabler, valgt av brukeren.

bygg(d, vind=..., forbruk=..., kabler=...) gir en kopi av inndata med utbyggingen. Den kan brukes på to måter:

  - Utbyggingen er på plass i året som simuleres: simuler med bygg(d, ...). Vannverdiene regnes da også med det
    utbygde systemet i årene etter, så forventningen om lavere priser kommer med av seg selv.
  - Utbyggingen er ventet, men ikke på plass ennå (forventet=... i scenario.kjor og scenario.kjor_vaeraar):
    året som simuleres er dagens system, men årene etter i vannverdiberegningen (systemsdp.beregn(d_neste=...))
    har utbyggingen. Vann som spares til neste år møter da mer vindkraft, og vannverdien faller allerede nå.

Det er altså ikke en fast faktor på forventet pris (som neste_aar for kontinentet), men en forventning om et
annet kraftsystem. Hvor mye det trekker prisen ned, følger av modellen.
"""

from copy import copy

import numpy as np
import pandas as pd

# Nettforsterkning nord–sør: der handelskapasiteten (NTC) i 2023 var minst (NO3→NO1 175 MW, NO3→NO5 120 MW i snitt)
NETT_NORD_SOR = {("NO3", "NO4"): 1000, ("NO1", "NO3"): 1000, ("NO3", "NO5"): 500}


def bygg(d, vind=None, forbruk=None, kabler=None):
    """Kopi av inndata med utbygging.

    vind:    dict område → ny vindkraft (TWh/år). Fordeles over timene med områdets vindprofil i d
             (for værår følger den værårets profil, se inndata.vaeraar).
    forbruk: dict område → nytt forbruk (TWh/år), flatt over året (industri, hydrogen, datasentre).
             Negativt tall gir mindre forbruk.
    kabler:  dict (fra, til) → ny kapasitet (MW) på en forbindelse som finnes i d.linjer, i begge retninger.
    """
    ny = copy(d)
    n = len(d.tid)
    if vind:
        ny.vind = d.vind.copy()
        for o, twh in vind.items():
            profil = d.vind[o] / d.vind[o].mean() if d.vind[o].mean() > 0 else pd.Series(1.0, index=d.tid)
            ny.vind[o] = d.vind[o] + profil * twh * 1e6 / n
    if forbruk:
        ny.forbruk = d.forbruk.copy()
        for o, twh in forbruk.items():
            ny.forbruk[o] = d.forbruk[o] + twh * 1e6 / n
    if kabler:
        ny.linjer = d.linjer.copy()
        ny.kap_fram_t = None if d.kap_fram_t is None else d.kap_fram_t.copy()
        ny.kap_tilbake_t = None if d.kap_tilbake_t is None else d.kap_tilbake_t.copy()
        for (fra, til), mw in kabler.items():
            rad = ny.linjer.index[(ny.linjer["fra"] == fra) & (ny.linjer["til"] == til)]
            if len(rad) == 0:
                raise ValueError(f"fant ikke forbindelsen {fra}→{til} i linjene")
            k = rad[0]
            ny.linjer.loc[k, ["kap_fram", "kap_tilbake"]] += mw
            for t in (ny.kap_fram_t, ny.kap_tilbake_t):
                if t is not None:
                    t[k] = t[k] + mw
    ny.info = {**d.info, "utbygging": {"vind": vind, "forbruk": forbruk, "kabler": kabler}}
    return ny


def balanse(vind=None, forbruk=None):
    """Netto ny energi (TWh/år): ny vind − nytt forbruk."""
    return sum((vind or {}).values()) - sum((forbruk or {}).values())

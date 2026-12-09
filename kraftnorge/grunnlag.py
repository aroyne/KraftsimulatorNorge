"""
Kraftsystemet i 2030: dagens modell (2023) pluss endringene NVE og Statnett venter fram til 2030.

Kilder: NVE (2026) Status og utvikling i kraftsystemet 2025–2030 (rapport 17/2026) og Statnett (2025)
Kortsiktig markedsanalyse 2025–2030 (Medium/Basis). De er nesten enige:

  - Forbruket øker til ca. 157 TWh i 2030, mest datasentre (3 → 8 TWh), elektrifisering av sokkelen og Melkøya
    (3 TWh i NO4), transport og noe industri og hydrogen. Bygg går litt ned (−1,3 TWh).
  - Produksjonen øker bare ca. 4 TWh: vannkraft +3 (nye kraftverk, utvidelser, løpehjul; ca. 1 TWh av dette er
    klimaendringer) og sol +1 (til 1,7 TWh). Ingen ny vindkraft før 2030. Gasskraften på Melkøya (1,4 TWh) legges ned.
  - Kraftbalansen i et normalår faller fra ca. 22 TWh i 2023 (15 i 2025) til ca. 4–5 TWh i 2030: i Nord-Norge fra 9 til
    ca. 4,5, i Midt-Norge fra −3 til litt over −5, og i Sør-Norge fra ca. 10 til ca. 5 (tall for 2025 → 2030).

Slik er det lagt inn (utbygging.bygg, så valgene i simulatoren kan legges oppå):

  - Kraftbalansen per område skal falle like mye som hos NVE fra 2023 til 2030. Fallet 2023–2025 (ca. 7 TWh) er
    fordelt etter forbruket (det meste i sør); fallet 2025–2030 følger NVEs tall per region.
  - Vannkraft +2,3 TWh (opprusting, fordelt som valget «opprusting av vannkraft»; klimadelen er ikke med, se
    notater/klima_tilsig.md) og sol +1,4 TWh (fordelt som «solceller på tak»).
  - Vindkraften settes til normalårsnivået for dagens anlegg (15,5 TWh; 2023 ga 13,9 i modellen), fordelt som i dag.
  - Melkøya: at gasskraften (1,4 TWh) legges ned, er med i NVEs fall i NO4 og ligger her i det nye forbruket (samme
    virkning på kraftbalansen).
  - Resten av fallet i kraftbalansen er nytt forbruk, flatt over året (datasentre, sokkelen og industri er nesten
    flate; transport og bygg er små i sum). I Sør-Norge fordelt etter dagens forbruk.
  - Sverige, nettet, kablene og Europa er som i dagens modell (prisnivået velges i scenarioet). Statnetts
    nettforsterkninger før 2030 er ikke med.
"""

from kraftnorge import OMRAADER

# Fall i kraftbalansen i et normalår fra 2023 til 2030 (TWh), per region
FALL_2023_2025 = 7.0  # 22 → 15 TWh, fordelt etter forbruket
FALL_2025_2030 = {"sør": 5.0, "NO3": 2.3, "NO4": 4.5}  # NVE 17/2026: sør 10 → 5, NO3 −3 → −5,3, NO4 9 → 4,5
SOR = ["NO1", "NO2", "NO5"]
VANNKRAFT_TWH = 2.3
VANNKRAFT_FORDELING = {"NO1": 0.13, "NO2": 0.34, "NO3": 0.12, "NO4": 0.17, "NO5": 0.24}
SOL_TWH = 1.4
SOL_FORDELING = {"NO1": 0.40, "NO2": 0.25, "NO3": 0.13, "NO4": 0.09, "NO5": 0.13}
VIND_NORMALAAR_TWH = 15.5


def endringer_2030(d):
    """Endringene fra dagens modell til 2030 som argumenter til utbygging.bygg, og en tabell over dem (TWh/år)."""
    forbruk = d.forbruk[OMRAADER].sum() / 1e6
    fall = forbruk / forbruk.sum() * FALL_2023_2025
    for o in SOR:
        fall[o] += FALL_2025_2030["sør"] * forbruk[o] / forbruk[SOR].sum()
    fall["NO3"] += FALL_2025_2030["NO3"]
    fall["NO4"] += FALL_2025_2030["NO4"]
    vann = {o: VANNKRAFT_TWH * a for o, a in VANNKRAFT_FORDELING.items()}
    sol = {o: SOL_TWH * a for o, a in SOL_FORDELING.items()}
    vind_i_dag = d.vind[OMRAADER].sum() / 1e6
    vind = {o: (VIND_NORMALAAR_TWH - vind_i_dag.sum()) * vind_i_dag[o] / vind_i_dag.sum()
            for o in OMRAADER if vind_i_dag[o] > 0}
    # Nytt forbruk = fallet i kraftbalansen + ny produksjon i området (vann, sol og vind fyller noe av fallet)
    nytt = {o: fall[o] + vann.get(o, 0) + sol.get(o, 0) + vind.get(o, 0) for o in OMRAADER}
    tabell = {o: {"fall i kraftbalansen": fall[o], "vannkraft": vann.get(o, 0), "sol": sol.get(o, 0),
                  "vind (normalår)": vind.get(o, 0), "nytt forbruk": nytt[o]} for o in OMRAADER}
    return {"forbruk": nytt, "opprusting": vann, "sol": sol, "vind": vind}, tabell


def lag_2030(d):
    """Inndata for kraftsystemet i 2030 (se modulteksten)."""
    from kraftnorge import utbygging
    u, _ = endringer_2030(d)
    ny = utbygging.bygg(d, **u)
    ny.info = {**ny.info, "grunnlag": 2030}
    return ny

"""
Vannverdier for hele systemet med prisdannelse inne i SDP-en (forenklet EMPS).

Problemet med vannverdi.py: vannverdiene regnes fra en fast prisserie (fra en tidligere modellkjøring).
Når hele den nordiske vannkraften er i modellen, er det ingenting som binder prisnivået. I virkeligheten
bestemmes nivået av at tilsiget må brukes: holder produsentene igjen for mye vann, renner magasinene
over, og prisen faller mot null når eksportlinjene er fulle.

Her regnes prisen ut i SDP-en selv, for hver uke og hvert værår, fra tilbud og etterspørsel:

  - Alle modellområdene er slått sammen til ett magasin (systemet), med samlet turbinkapasitet.
  - Hver time: restforbruk r = forbruk − vind − annen fast produksjon − uregulert tilsig (værårets).
    Regulert vannkraft q dekker restforbruket og eksporten:  q = r + eksport.
  - Eksport til hvert naboland n følger prisfunksjonen i sonemodellen:
        pris_n = faktisk pris_n − β · (x_n − faktisk eksport_n),   −imp_n ≤ x_n ≤ eks_n
  - For en gitt systempris λ eksporterer systemet x_n(λ) til hvert land og produserer
        q(λ) = r + Σ x_n(λ), innenfor 0 ≤ q ≤ turbinkapasiteten.
    Ukas produksjon E(λ) = Σ q over timene. Vannet fordeles slik at prisen er lik i alle timer der
    vannkraften er marginal (som i EMPS), og verdien av å produsere E er W(E) = ∫ λ dE.
  - Med mye vann (vått år, vårflom) er eksportlinjene fulle og ekstra vann er verdt null. Det er dette
    som gir lave priser i et vått år, og som holder vannverdiene nede også før flommen kommer.

Resten er som i vannverdi.beregn: tilstand (systemfylling, tilsigsklasse), værårene 1991–2020 som
like sannsynlige tilsigsscenarier, baklengs over året, gjentatt til kurvene er sykliske.

Forenklinger:
  - Flaskehalser inne i systemet er ikke med i SDP-en (de er med i timemodellen).
  - Bare tilsiget varierer mellom værårene. Forbruk, vind og kontinentale priser er årets.
  - Snømagasinet er ikke en del av tilstanden (bare tilsigsklassen).

I sonemodellen brukes systemets vannverdi for hvert område, justert for om området er fullere eller
tommere enn systemet (i forhold til normalen):
    vannverdi_o = VV_system(uke, klasse, S_system) · exp(−[(f_o − normal_o) − (f_sys − normal_sys)] / σ)
der faktoren exp(…) holdes mellom 1/3 og 3 (sonemodell.MAKS_JUSTERING).
"""

import numpy as np
import pandas as pd

from kraftnorge.vannverdi import UKER, klasser, minstefylling, tilsigsscenarier

PRISTAK = 4000.0


def _uke(w, n):
    return slice(w * 168, (w + 1) * 168 if w < UKER - 1 else n)


def eksportgrenser(d):
    """Kapasitet ut og inn (MW) per naboland utenfor modellen, i samme rekkefølge som d.nabopriser."""
    ut = d.linjer[~d.linjer["til"].isin(d.omraader)]
    nabo = list(d.nabopriser.columns)
    eks = ut.groupby("til")["kap_fram"].sum().reindex(nabo).values
    imp = ut.groupby("til")["kap_tilbake"].sum().reindex(nabo).values
    return eks, imp


def verdikurver(d, ureg_uke, E_grid, beta, n_lam=300, prisfaktor=1.0):
    """W[w, E] (EUR) og λ[w, E] (EUR/MWh) for én tilsigsserie for uregulert tilsig.

    ureg_uke: (52) uregulert tilsig i systemet per uke (MWh), spredt jevnt over ukas timer.
    prisfaktor: skalerer de kontinentale prisene (prisnivået neste år).
    """
    n = len(d.tid)
    O = d.omraader
    fast = (d.forbruk[O] - d.vind[O] - d.annet[O]).sum(axis=1).values
    eff = float(d.effekt[O].sum())
    pc = d.nabopriser.values * prisfaktor
    x0 = d.naboeksport.values
    eks, imp = eksportgrenser(d)
    W = np.zeros((UKER, len(E_grid)))
    LAM = np.zeros((UKER, len(E_grid)))
    lam = np.concatenate([[PRISTAK], np.linspace(pc.max() + beta * (eks + imp).max(), 0.0, n_lam)])
    for w in range(UKER):
        h = _uke(w, n)
        ureg = ureg_uke[w] / (h.stop - h.start)
        r = fast[h] - ureg  # restforbruk som regulert vannkraft og handel må dekke (MW)
        # Eksport per land og time for hver λ:  (n_lam, timer, land)
        x = x0[h][None] + (pc[h][None] - lam[:, None, None]) / beta
        x = np.clip(x, -imp, eks).sum(axis=2)
        q = np.clip(r[None] + x, 0.0, eff)
        E = q.sum(axis=1)  # øker når λ faller
        # W(E) = ∫ λ dE langs kurven; under E(λ = pristak) er kraften verdt pristaket
        Wk = np.concatenate([[0.0], E[0] * PRISTAK + np.concatenate([[0.0], np.cumsum(0.5 * (lam[1:] + lam[:-1]) * np.diff(E))])])
        Ek = np.concatenate([[0.0], E])
        Ek, idx = np.unique(Ek, return_index=True)
        W[w] = np.interp(E_grid, Ek, Wk[idx])  # over E(λ = 0): flat (vannet har ingen verdi)
        LAM[w] = np.interp(E_grid, E, lam)
    return W, LAM


def beregn(d, beta=0.02, n_S=61, n_E=61, n_K=3, sykler=4, neste_aar=1.0, minfylling=None, logg=False):
    """Vannverdikurver for systemet. Returnerer dict med S, VV (52 × n_K × n_S), klasse (52), og
    forventet systempris per uke og klasse (for kontroll)."""
    O = d.omraader
    scen = tilsigsscenarier()
    reg = sum(scen[o]["reg"] for o in O)  # (år × 52), MWh
    ureg = sum(scen[o]["ureg"] for o in O)
    Y = reg.shape[0]
    Smaks = float(d.magasin[O].sum())
    S = np.linspace(0.0, Smaks, n_S)
    Emaks = float(d.effekt[O].sum()) * 168 * 1.2
    E_grid = np.linspace(0.0, Emaks, n_E)

    def kurver(faktor):
        return np.stack([verdikurver(d, ureg[y], E_grid, beta, prisfaktor=faktor)[0] for y in range(Y)])

    R_aaret = kurver(1.0)
    R_neste = R_aaret if neste_aar == 1.0 else kurver(neste_aar)
    if logg:
        print(f"  systemSDP: {len(O)} områder, magasin {Smaks / 1e6:.1f} TWh, tilsig {reg.sum() / Y / 1e6:.0f} + "
              f"{ureg.sum() / Y / 1e6:.0f} TWh/år (regulert + uregulert)", flush=True)

    smin = None
    if minfylling is not None:
        mf = minstefylling(minfylling, utenom=d.tid[0].year)
        smin = (mf[O] * d.magasin[O].values).sum(axis=1).values

    K, grenser = klasser(reg, n_K=n_K)
    V = np.zeros((n_K, n_S))
    for syklus in range(sykler):
        R = R_aaret if syklus == sykler - 1 else R_neste
        VV = np.zeros((UKER, n_K, n_S))
        for w in range(UKER - 1, -1, -1):
            dV = np.gradient(V, S, axis=1)
            Vny = np.zeros((n_K, n_S))
            for i in range(n_K):
                aar = np.where(K[:, w - 1] == i)[0]
                for y in aar:
                    tilgj = S + reg[y, w]
                    E = np.minimum(E_grid[None, :], tilgj[:, None])
                    if smin is not None:
                        E = np.minimum(E, np.maximum(tilgj - smin[w], 0.0)[:, None])
                    slutt = np.minimum(tilgj[:, None] - E, Smaks)
                    verdi = np.interp(E, E_grid, R[y, w]) + np.interp(slutt, S, V[K[y, w]])
                    Vny[i] += verdi.max(axis=1)
                    VV[w, i] += dV[K[y, w]]
                Vny[i] /= len(aar)
                VV[w, i] /= len(aar)
            V = Vny
        if syklus < sykler - 1:
            V = V - V.min()

    # Klassene i året som simuleres
    uke = np.minimum((d.tid.dayofyear.values - 1) // 7, UKER - 1)
    aaret = np.bincount(uke, weights=d.tilsig_reg[O].sum(axis=1).values, minlength=UKER)[None, :]
    Ka, _ = klasser(aaret, grenser)
    return {"S": S, "VV": np.maximum(VV, 0.0), "klasse": np.roll(Ka[0], 1), "omraader": list(O)}


def oppslag(tabell, uke, S_sys):
    w = min(uke, UKER - 1)
    return float(np.interp(S_sys, tabell["S"], tabell["VV"][w, tabell["klasse"][w]]))

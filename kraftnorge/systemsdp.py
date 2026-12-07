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
  - Som standard varierer bare tilsiget mellom værårene; forbruk, vind og kontinentale priser er årets.
    Med vaer= kan de også følge værået (se beregn og scenario.kjor_vaeraar).
  - Snømagasinet er ikke en del av tilstanden (bare tilsigsklassen).

I sonemodellen brukes systemets vannverdi for hvert område, justert for om området er fullere eller
tommere enn systemet (i forhold til normalen):
    vannverdi_o = VV_system(uke, klasse, S_system) · exp(−[(f_o − normal_o) − (f_sys − normal_sys)] / σ)
der faktoren exp(…) holdes mellom 1/5 og 5 (sonemodell.MAKS_JUSTERING_SYSTEM).
"""

import numpy as np
import pandas as pd

from kraftnorge.utbygging import opprustingsfaktor
from kraftnorge.vannverdi import UKER, klasser, minstefylling, tilsigsscenarier

PRISTAK = 4000.0
# Myk nedre grense på magasinet: vann under grensen (kvantil av NVEs historiske fylling per uke, 0 = laveste) koster
# MYK_STRAFF × prisnivået (snittet av nabolandenes pris) per MWh i SDP-en. None eller 0: ingen straff.
# Standard: halvparten av laveste historiske fylling, straff 1 (demper tørre år; se notater/systemsdp.md).
MYK_KVANTIL = 0.0
MYK_SKALA = 0.5  # grensen er MYK_SKALA × kvantilen (0,5: halvparten av laveste historiske fylling)
MYK_STRAFF = 1.0


def _uke(w, n):
    return slice(w * 168, (w + 1) * 168 if w < UKER - 1 else n)


def _kap_per_nabo(d, omr=None):
    """Kapasitet ut og inn (MW per time, n × naboland) fra områdene «omr» (standard: alle) til hvert
    naboland utenfor modellen, i samme rekkefølge som d.nabopriser. Følger d.kap_fram_t (FRAM eller NTC)."""
    from kraftnorge.inndata import linjekapasitet
    kf, kt = linjekapasitet(d)
    nabo = list(d.nabopriser.columns)
    eks = np.zeros((len(d.tid), len(nabo)))
    imp = np.zeros_like(eks)
    for k, r in d.linjer.iterrows():
        if r["til"] in nabo and (omr is None or r["fra"] in omr):
            j = nabo.index(r["til"])
            eks[:, j] += kf[:, k]
            imp[:, j] += kt[:, k]
    return eks, imp


def eksportgrenser(d):
    """Kapasitet ut og inn (MW per time, n × naboland) for hele modellen."""
    return _kap_per_nabo(d)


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
    # Fleksibelt forbruk (kraftnorge.fleks): ekstra forbruk for hver λ, likt i alle timer
    from kraftnorge import fleks
    fl_mw, fl_pris, fl_tegn = fleks.trinn(d, prisfaktor)
    fl = fleks.netto_forbruk(lam, fl_mw.sum(axis=0), fl_pris, fl_tegn) if len(fl_pris) else np.zeros(len(lam))
    for w in range(UKER):
        h = _uke(w, n)
        ureg = ureg_uke[w] / (h.stop - h.start)
        r = fast[h] - ureg  # restforbruk som regulert vannkraft og handel må dekke (MW)
        # Eksport per land og time for hver λ:  (n_lam, timer, land)
        x = x0[h][None] + (pc[h][None] - lam[:, None, None]) / beta
        x = np.clip(x, -imp[h], eks[h]).sum(axis=2)
        q = np.clip(r[None] + x + fl[:, None], 0.0, eff)
        E = q.sum(axis=1)  # øker når λ faller
        # W(E) = ∫ λ dE langs kurven; under E(λ = pristak) er kraften verdt pristaket
        Wk = np.concatenate([[0.0], E[0] * PRISTAK + np.concatenate([[0.0], np.cumsum(0.5 * (lam[1:] + lam[:-1]) * np.diff(E))])])
        Ek = np.concatenate([[0.0], E])
        Ek, idx = np.unique(Ek, return_index=True)
        W[w] = np.interp(E_grid, Ek, Wk[idx])  # over E(λ = 0): flat (vannet har ingen verdi)
        LAM[w] = np.interp(E_grid, E, lam)
    return W, LAM


def beregn(d, beta=0.02, n_S=61, n_E=61, n_K=3, sykler=4, neste_aar=1.0, minfylling=None, vaer=None,
           d_neste=None, vaer_neste=None, myk=None, logg=False):
    """Vannverdikurver for systemet. Returnerer dict med S, VV (52 × n_K × n_S), klasse (52), og
    forventet systempris per uke og klasse (for kontroll).
    vaer: dict værår → inndata for det året (f.eks. kontinentpriser, vind og forbruk fra værået). Da regnes
    verdikurven for hvert tilsigsscenario med været fra samme år, og vannverdien i en tilsigsklasse får med
    at tørre år også pleier å være dyre på kontinentet. Mangler et år, brukes d.
    d_neste, vaer_neste: systemet i årene etter (f.eks. med ventet utbygging, se kraftnorge/utbygging.py). Standard:
    samme som i år. Magasin og turbiner må være de samme som i d.
    neste_aar: prisnivået på kontinentet i årene etter, i forhold til dette (1: syklisk). «nabo»: nabolandenes
    pris de siste 8 ukene delt på de første 8 (2022: 1,6–1,9, 2023: 0,75–0,8; se notater/systemsdp.md).
    minfylling: kvantil av NVEs historiske fylling per uke som hard nedre grense (produksjon under den er ikke lov).
    myk: straff (× prisnivået, EUR/MWh) for vann under grensen MYK_KVANTIL i stedet; standard MYK_STRAFF."""
    O = d.omraader
    if neste_aar == "nabo":
        p = d.nabopriser.mean(axis=1)
        neste_aar = float(p.iloc[-8 * 168:].mean() / p.iloc[:8 * 168].mean())
    scen = tilsigsscenarier()
    scenaar = list(range(1991, 2021))  # samme år som tilsigsscenarier()
    reg = sum(scen[o]["reg"] * opprustingsfaktor(d.info, o) for o in O)  # (år × 52), MWh
    ureg = sum(scen[o]["ureg"] for o in O)
    Y = reg.shape[0]
    Smaks = float(d.magasin[O].sum())
    S = np.linspace(0.0, Smaks, n_S)
    Emaks = float(d.effekt[O].sum()) * 168 * 1.2
    E_grid = np.linspace(0.0, Emaks, n_E)

    def kurver(faktor, dd, vv):
        return np.stack([verdikurver((vv or {}).get(scenaar[y], dd), ureg[y], E_grid, beta, prisfaktor=faktor)[0]
                         for y in range(Y)])

    R_aaret = kurver(1.0, d, vaer)
    if d_neste is None and neste_aar == 1.0:
        R_neste = R_aaret
    elif d_neste is None:
        R_neste = kurver(neste_aar, d, vaer)
    else:
        R_neste = kurver(neste_aar, d_neste, vaer_neste)
    if logg:
        print(f"  systemSDP: {len(O)} områder, magasin {Smaks / 1e6:.1f} TWh, tilsig {reg.sum() / Y / 1e6:.0f} + "
              f"{ureg.sum() / Y / 1e6:.0f} TWh/år (regulert + uregulert)", flush=True)

    smin = straff = None
    myk = MYK_STRAFF if myk is None else myk
    if minfylling is not None or myk:
        mf = minstefylling(MYK_KVANTIL if minfylling is None else minfylling, utenom=d.tid[0].year)
        smin = (mf[O] * d.magasin[O].values).sum(axis=1).values
    if minfylling is None and myk:
        smin = MYK_SKALA * smin
        straff = myk * float(d.nabopriser.values.mean())
        if logg:
            print(f"  myk nedre grense: {straff:.0f} EUR/MWh under {100 * smin.min() / Smaks:.0f}–"
                  f"{100 * smin.max() / Smaks:.0f} % fylling", flush=True)

    K, grenser = klasser(reg, n_K=n_K)
    VV = _baklengs(R_aaret, R_neste, reg, K, S, E_grid, Smaks, n_K, sykler, smin, straff)

    tab = {"S": S, "VV": np.maximum(VV, 0.0), "omraader": list(O), "grenser": grenser}
    return med_klasse(tab, d)


def med_klasse(tab, d):
    """Tabellen med tilsigsklassen (tørt/normalt/vått) per uke for året i d. Vannverdiene avhenger ikke av
    året som simuleres, bare klassene gjør; for flere værår holder det å regne tabellen én gang."""
    O = tab["omraader"]
    uke = np.minimum((d.tid.dayofyear.values - 1) // 7, UKER - 1)
    aaret = np.bincount(uke, weights=d.tilsig_reg[O].sum(axis=1).values, minlength=UKER)[None, :]
    Ka, _ = klasser(aaret, tab["grenser"])
    return {**tab, "klasse": np.roll(Ka[0], 1)}


def _baklengs(R_aaret, R_neste, reg, K, S, E_grid, Smaks, n_K, sykler, smin=None, straff=None):
    """Baklengs SDP over året for ett magasin, gjentatt til kurvene er sykliske. R: (år × 52 × n_E) verdikurver.
    smin (52): nedre grense, hard (straff=None) eller myk (straff EUR/MWh for vann under den).
    Returnerer VV (52 × n_K × n_S)."""
    n_S = len(S)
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
                    if smin is not None and straff is None:
                        E = np.minimum(E, np.maximum(tilgj - smin[w], 0.0)[:, None])
                    slutt = np.minimum(tilgj[:, None] - E, Smaks)
                    verdi = np.interp(E, E_grid, R[y, w]) + np.interp(slutt, S, V[K[y, w]])
                    if straff is not None:
                        verdi = verdi - straff * np.maximum(smin[w] - slutt, 0.0)
                    Vny[i] += verdi.max(axis=1)
                    VV[w, i] += dV[K[y, w]]
                Vny[i] /= len(aar)
                VV[w, i] /= len(aar)
            V = Vny
        if syklus < sykler - 1:
            V = V - V.min()
    return VV


def oppslag(tabell, uke, S_sys):
    w = min(uke, UKER - 1)
    return float(np.interp(S_sys, tabell["S"], tabell["VV"][w, tabell["klasse"][w]]))


# ---------------------------------------------------------------------------------------------------
# To magasiner: nord og sør
# ---------------------------------------------------------------------------------------------------
#
# Med ett samlet magasin ser ikke SDP-en at vannet i nord er «fanget» bak flaskehalsene. Her deles
# systemet i to regioner med hvert sitt magasin, sin egen prisdannelse og en overføringsgrense mellom dem.
#
# Ukas verdi for produksjon (E_nord, E_sør):
#     W(E_nord, E_sør) = maks over τ  [ W_nord(E_nord − τ) + W_sør(E_sør + τ) ]
# der τ er energien som går fra nord til sør i løpet av uka (−C_sn·timer ≤ τ ≤ C_ns·timer), og W_R er
# regionens verdikurve (som i verdikurver), med sitt eget forbruk og sine egne utenlandsforbindelser.
# I W_R kan «vannkraften» være negativ ned til −C_ut (regionen sender kraft til den andre regionen, f.eks.
# vind- eller flomoverskudd i nord) og større enn turbinkapasiteten med inntil C_inn (kraft fra den andre
# regionen dekker forbruket). Overføringen fordeles dermed fritt på ukas timer innenfor kapasiteten.
#
# SDP-en har tilstand (fylling nord, fylling sør, tilsigsklasse for hele systemet) og gir to vannverdier:
# ∂V/∂S_nord og ∂V/∂S_sør.

NORD = ["NO3", "NO4", "SE1", "SE2"]


def standardregioner(d):
    nord = [o for o in d.omraader if o in NORD]
    sor = [o for o in d.omraader if o not in NORD]
    return {"nord": nord, "sør": sor}


def overforing(d, nord, sor):
    """Kapasitet (MW per time) fra nord til sør og fra sør til nord, summert over linjene mellom regionene."""
    from kraftnorge.inndata import linjekapasitet
    kf, kt = linjekapasitet(d)
    c_ns = np.zeros(len(d.tid))
    c_sn = np.zeros(len(d.tid))
    for k, r in d.linjer.iterrows():
        if r["fra"] in nord and r["til"] in sor:
            c_ns, c_sn = c_ns + kf[:, k], c_sn + kt[:, k]
        elif r["fra"] in sor and r["til"] in nord:
            c_ns, c_sn = c_ns + kt[:, k], c_sn + kf[:, k]
    return c_ns, c_sn


def region_naboer(d, omr):
    """Utenlandsforbindelser for en region: (pris, faktisk eksport, eks, imp) for nabolandene regionen har
    linjer til. Har flere regioner linjer til samme land (Finland), deles den faktiske eksporten etter
    kapasiteten i den retningen flyten går."""
    alle_nabo = list(d.nabopriser.columns)
    alle_eks, alle_imp = _kap_per_nabo(d)
    eks, imp = _kap_per_nabo(d, omr)
    nabo = [n for n in alle_nabo if any((d.linjer["fra"].isin(omr)) & (d.linjer["til"] == n))]
    if not nabo:
        z = np.zeros((len(d.tid), 0))
        return z, z, z, z
    j = [alle_nabo.index(n) for n in nabo]
    eks, imp, alle_eks, alle_imp = eks[:, j], imp[:, j], alle_eks[:, j], alle_imp[:, j]
    x0 = d.naboeksport[nabo].values
    andel_ut = np.divide(eks, alle_eks, out=np.zeros_like(eks), where=alle_eks > 0)
    andel_inn = np.divide(imp, alle_imp, out=np.zeros_like(imp), where=alle_imp > 0)
    x0 = np.where(x0 >= 0, x0 * andel_ut, x0 * andel_inn)
    return d.nabopriser[nabo].values, x0, eks, imp


def _region_kurver(fast, pc, x0, eks, imp, q_lo, q_hi, ureg_uke, E_grid, beta, n_lam=200):
    """W[w, E] for én region og én tilsigsserie. q_lo ≤ q ≤ q_hi per time (arrays, se forklaringen over).
    E_grid må dekke [Σ q_lo, Σ q_hi] for hver uke; under E(λ = pristak) er kraften verdt pristaket.
    eks, imp: kapasitet per time og naboland (n × land)."""
    n = len(fast)
    q_lo, q_hi = np.broadcast_to(q_lo, (n,)), np.broadcast_to(q_hi, (n,))
    W = np.zeros((UKER, len(E_grid)))
    topp = (pc.max() + beta * (eks + imp).max()) if pc.shape[1] else 500.0
    lam = np.concatenate([[PRISTAK], np.linspace(topp, 0.0, n_lam)])
    for w in range(UKER):
        h = _uke(w, n)
        timer = h.stop - h.start
        r = fast[h] - ureg_uke[w] / timer
        if pc.shape[1]:
            x = np.clip(x0[h][None] + (pc[h][None] - lam[:, None, None]) / beta, -imp[h], eks[h]).sum(axis=2)
        else:
            x = np.zeros((len(lam), timer))
        q = np.clip(r[None] + x, q_lo[h], q_hi[h])
        E = q.sum(axis=1)
        E_lo = q_lo[h].sum()
        Wk = np.concatenate([[0.0], (E[0] - E_lo) * PRISTAK
                             + np.concatenate([[0.0], np.cumsum(0.5 * (lam[1:] + lam[:-1]) * np.diff(E))])])
        Ek = np.concatenate([[E_lo], E])
        Ek, idx = np.unique(Ek, return_index=True)
        Wk = Wk[idx]
        W[w] = np.interp(E_grid, Ek, Wk, left=-1e12)  # under E_lo: umulig
    return W


def _bilin(V, S1, S2, x1, x2):
    """Bilineær interpolasjon i V (n1 × n2) på jevne rutenett S1, S2. x1, x2: arrays med samme form."""
    d1, d2 = S1[1] - S1[0], S2[1] - S2[0]
    f1 = np.clip((x1 - S1[0]) / d1, 0, len(S1) - 1 - 1e-9)
    f2 = np.clip((x2 - S2[0]) / d2, 0, len(S2) - 1 - 1e-9)
    i1, i2 = f1.astype(int), f2.astype(int)
    a1, a2 = f1 - i1, f2 - i2
    return ((1 - a1) * (1 - a2) * V[i1, i2] + a1 * (1 - a2) * V[i1 + 1, i2]
            + (1 - a1) * a2 * V[i1, i2 + 1] + a1 * a2 * V[i1 + 1, i2 + 1])


def beregn2(d, regioner=None, beta=0.02, n_S=21, n_E=21, n_tau=31, n_K=3, sykler=4, logg=False):
    """Vannverdier for to regioner (nord og sør). Returnerer dict med regionene, S-rutenett,
    VV (52 × n_K × n_S × n_S × 2: vannverdi i nord og sør) og klassene i året som simuleres."""
    import time
    t0 = time.time()
    reg_ = regioner or standardregioner(d)
    navn = list(reg_)
    omr = [reg_[k] for k in navn]
    scen = tilsigsscenarier()
    n = len(d.tid)
    c_ns, c_sn = overforing(d, *omr)
    tilsig = [sum(scen[o]["reg"] * opprustingsfaktor(d.info, o) for o in R) for R in omr]  # (år × 52) per region
    ureg = [sum(scen[o]["ureg"] for o in R) for R in omr]
    Y = tilsig[0].shape[0]
    Smaks = [float(d.magasin[R].sum()) for R in omr]
    eff = [float(d.effekt[R].sum()) for R in omr]
    S = [np.linspace(0, Sm, n_S) for Sm in Smaks]
    maks_t = n - (UKER - 1) * 168  # lengste uke (siste)
    # Overføring: nord sender (q_lo = −c_ns) og tar imot (q_hi + c_sn); sør motsatt. Per time.
    q_lo = [-c_ns, -c_sn]
    q_hi = [eff[0] + c_sn, eff[1] + c_ns]
    Wgrid = [np.linspace(q_lo[i].min() * maks_t, q_hi[i].max() * maks_t, 4 * n_E) for i in range(2)]
    Edec = [np.linspace(0, eff[i] * maks_t, n_E) for i in range(2)]  # beslutning: regionens vannkraft
    if logg:
        print(f"  systemSDP, to regioner: {', '.join(f'{k} {Sm / 1e6:.0f} TWh' for k, Sm in zip(navn, Smaks))}; "
              f"overføring {navn[0]}→{navn[1]} {c_ns.mean():.0f} MW, tilbake {c_sn.mean():.0f} MW (snitt)", flush=True)

    # Ukas verdi W2[y, w, iN, iS]
    fast = [(d.forbruk[R] - d.vind[R] - d.annet[R]).sum(axis=1).values for R in omr]
    nab = [region_naboer(d, R) for R in omr]
    W2 = np.zeros((Y, UKER, n_E, n_E))
    for y in range(Y):
        WR = [_region_kurver(fast[i], *nab[i], q_lo[i], q_hi[i], ureg[i][y], Wgrid[i], beta) for i in range(2)]
        for w in range(UKER):
            h = _uke(w, n)
            tau = np.linspace(-c_sn[h].sum(), c_ns[h].sum(), n_tau)
            a = np.interp(Edec[0][:, None] - tau[None], Wgrid[0], WR[0][w], left=-1e12)  # (nE, nτ)
            b = np.interp(Edec[1][:, None] + tau[None], Wgrid[1], WR[1][w], left=-1e12)
            W2[y, w] = (a[:, None, :] + b[None, :, :]).max(axis=2)
    if logg:
        print(f"  ukeverdier ferdig ({time.time() - t0:.0f} s)", flush=True)

    # SDP
    K, grenser = klasser(tilsig[0] + tilsig[1], n_K=n_K)
    SN, SS = np.meshgrid(S[0], S[1], indexing="ij")  # tilstander (nS × nS)
    V = np.zeros((n_K, n_S, n_S))
    for syklus in range(sykler):
        VV = np.zeros((UKER, n_K, n_S, n_S, 2))
        for w in range(UKER - 1, -1, -1):
            dV = np.stack([np.gradient(V, S[0], axis=1), np.gradient(V, S[1], axis=2)], axis=-1)
            Vny = np.zeros((n_K, n_S, n_S))
            for i in range(n_K):
                aar = np.where(K[:, w - 1] == i)[0]
                for y in aar:
                    tN = SN + tilsig[0][y, w]
                    tS = SS + tilsig[1][y, w]
                    # (tilstand nN, nS) × (beslutning eN, eS)
                    EN = Edec[0][None, None, :, None]
                    ES = Edec[1][None, None, None, :]
                    ok = (EN <= tN[:, :, None, None]) & (ES <= tS[:, :, None, None])
                    sN = np.minimum(tN[:, :, None, None] - EN, Smaks[0])
                    sS = np.minimum(tS[:, :, None, None] - ES, Smaks[1])
                    verdi = W2[y, w][None, None] + _bilin(V[K[y, w]], S[0], S[1], sN, sS)
                    verdi = np.where(ok, verdi, -np.inf)
                    Vny[i] += verdi.reshape(n_S, n_S, -1).max(axis=2)
                    VV[w, i] += dV[K[y, w]]
                Vny[i] /= len(aar)
                VV[w, i] /= len(aar)
            V = Vny
        if syklus < sykler - 1:
            V = V - V.max()
        if logg:
            print(f"  syklus {syklus + 1} ferdig ({time.time() - t0:.0f} s)", flush=True)

    uke = np.minimum((d.tid.dayofyear.values - 1) // 7, UKER - 1)
    O = omr[0] + omr[1]
    aaret = np.bincount(uke, weights=d.tilsig_reg[O].sum(axis=1).values, minlength=UKER)[None, :]
    Ka, _ = klasser(aaret, grenser)
    return {"regioner": omr, "navn": navn, "S": S, "VV": np.maximum(VV, 0.0), "klasse": np.roll(Ka[0], 1)}


# ---------------------------------------------------------------------------------------------------
# SDP for sør, med nord som «naboland»
# ---------------------------------------------------------------------------------------------------
#
# Med ett magasin blandes vann som er stengt inne i nord med knapt vann i sør (2022: systemets vannverdi
# ca. 85 EUR/MWh, NO2 211). To magasiner med en ukesgrense for overføring hjalp ikke (grensen binder sjelden).
# Her får sør sitt eget magasin, og nord behandles som et naboland: med prisfunksjon rundt nordens pris og
# flyten mot sør i en referansekjøring, og med NTC time for time på linjene mellom nord og sør. Sør ser da
# flaskehalsen time for time, som mot kontinentet.

def beregn_sor(d, ref, beta=0.02, n_S=61, n_E=61, n_K=3, sykler=4, nord=None, logg=False):
    """Vannverdikurver for sør (områdene som ikke er i «nord», standard NORD). ref: resultat fra en kjøring
    av sonemodellen (pris og flyt), som gir nordens pris og flyten mellom nord og sør. Returnerer en tabell
    som beregn, med «omraader» = sør; brukes i sonemodell.simuler(systemverdi=[...])."""
    nord = [o for o in d.omraader if o in (nord or NORD)]
    sor = [o for o in d.omraader if o not in nord]
    n = len(d.tid)
    fast = (d.forbruk[sor] - d.vind[sor] - d.annet[sor]).sum(axis=1).values
    pc, x0, eks, imp = region_naboer(d, sor)
    # Nord som naboland: sør «eksporterer» x til nord (negativ: import fra nord)
    c_ns, c_sn = overforing(d, nord, sor)
    x_ns = np.zeros(n)
    for _, r in d.linjer.iterrows():
        k = f"{r['fra']}→{r['til']}"
        if r["fra"] in nord and r["til"] in sor:
            x_ns += ref.flyt[k].values
        elif r["fra"] in sor and r["til"] in nord:
            x_ns -= ref.flyt[k].values
    v = d.forbruk[nord]
    p_nord = ((ref.pris[nord] * v).sum(axis=1) / v.sum(axis=1)).values
    pc = np.column_stack([pc, p_nord])
    x0 = np.column_stack([x0, -x_ns])
    eks = np.column_stack([eks, c_sn])
    imp = np.column_stack([imp, c_ns])

    scen = tilsigsscenarier()
    reg = sum(scen[o]["reg"] * opprustingsfaktor(d.info, o) for o in sor)
    ureg = sum(scen[o]["ureg"] for o in sor)
    Y = reg.shape[0]
    Smaks = float(d.magasin[sor].sum())
    eff = float(d.effekt[sor].sum())
    S = np.linspace(0.0, Smaks, n_S)
    E_grid = np.linspace(0.0, eff * 168 * 1.2, n_E)
    R = np.stack([_region_kurver(fast, pc, x0, eks, imp, 0.0, eff, ureg[y], E_grid, beta) for y in range(Y)])
    R = np.maximum(R, 0.0)  # E_grid starter i 0 = q_lo · timer
    if logg:
        print(f"  SDP for sør: {sor}, magasin {Smaks / 1e6:.1f} TWh, nord som naboland ({nord}), "
              f"overføring nord→sør snitt {c_ns.mean():.0f} MW", flush=True)
    K, grenser = klasser(reg, n_K=n_K)
    VV = _baklengs(R, R, reg, K, S, E_grid, Smaks, n_K, sykler)
    uke = np.minimum((d.tid.dayofyear.values - 1) // 7, UKER - 1)
    aaret = np.bincount(uke, weights=d.tilsig_reg[sor].sum(axis=1).values, minlength=UKER)[None, :]
    Ka, _ = klasser(aaret, grenser)
    return {"S": S, "VV": np.maximum(VV, 0.0), "klasse": np.roll(Ka[0], 1), "omraader": sor}


def nord_og_sor(d, beta=0.02, iterasjoner=1, logg=False):
    """Vannverdier med ett magasin for hele systemet (brukes i nord) og et eget magasin for sør med nord som
    naboland (beregn_sor). Referansekjøringen for nordens pris og flyt er systemSDP-en med ett magasin.
    Returnerer listen som sonemodell.simuler(systemverdi=...) tar."""
    from kraftnorge import sonemodell as sm
    tab_sys = beregn(d, beta=beta, logg=logg)
    nord = [o for o in d.omraader if o in NORD]
    liste = [{**tab_sys, "brukes_for": nord}]
    ref = sm.simuler(d, beta=beta, systemverdi=tab_sys)
    for _ in range(iterasjoner):
        tab_sor = beregn_sor(d, ref, beta=beta, logg=logg)
        liste = [{**tab_sys, "brukes_for": nord}, tab_sor]
        ref = sm.simuler(d, beta=beta, systemverdi=liste)
    return liste


def vannverdi_regioner(tabell, uke, S_reg):
    """Vannverdi (EUR/MWh) per region for en uke og fylling per region (MWh).
    Virker både for ett magasin (beregn) og to (beregn2)."""
    w = min(uke, UKER - 1)
    k = tabell["klasse"][w]
    if "regioner" not in tabell:
        return np.array([float(np.interp(S_reg[0], tabell["S"], tabell["VV"][w, k]))])
    S1, S2 = tabell["S"]
    x1, x2 = np.array([S_reg[0]]), np.array([S_reg[1]])
    return np.array([float(_bilin(tabell["VV"][w, k, :, :, j], S1, S2, x1, x2)[0]) for j in range(2)])

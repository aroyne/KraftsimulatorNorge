"""
Sonemodell for Norge: NO1–NO5 med utveksling, time for time.

Hver time klareres markedet som et lite LP-problem (minimer kostnaden for å dekke forbruket):

  - Vind, uregulert vannkraft og annen fast produksjon byr inn til (nesten) null.
    Det som ikke kan brukes, går tapt (avkorting / flomtap).
  - Regulert vannkraft byr inn til vannverdien:
        vannverdi = referansepris × exp(−(fylling − normalfylling) / σ),  faktoren exp(…) mellom 1/3 og 3
    der referanseprisen er forventet pris i området de neste ukene (se simuler_iterativt). Lav fylling → vannet er mer verdt → mindre produksjon nå.
  - Nabolandene har en prisfunksjon rundt det som faktisk skjedde den timen:
        pris = faktisk pris − β × (eksport fra Norge − faktisk eksport)
    Eksporterer Norge mer enn i virkeligheten, faller prisen der; importerer Norge mer, stiger den.
    Med samme flyt som i virkeligheten får nabolandet sin faktiske pris.
  - Mellom de norske områdene begrenser overføringskapasiteten (NTC) flyten.
  - Prisen i hvert område er skyggeprisen på kraftbalansen (hva én MWh mer forbruk ville kostet).

Regulert vannkraft og uregulert vannkraft deler turbinkapasiteten (effekt).
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import linprog


PRISTAK = 4000.0  # EUR/MWh: kostnad for udekket forbruk (som Nord Pool)
HORISONT_UKER = 4  # hvor langt fram vannkraftprodusentene ser når de verdsetter vannet (testet 4–52)
SIGMA = 0.1  # følsomhet for avvik fra normal fylling (testet 0,05–0,4)
BETA = 0.02  # EUR/MWh per MW: prisendring i nabolandet per MW ekstra eksport (testet 0–0,1)
# Vannverdien er høyst MAKS_JUSTERING ganger (og minst 1/MAKS_JUSTERING av) referansen: forventet pris
# (regelen med normalfylling) eller systemets vannverdi (systemsdp). Uten tak kan et lite magasin som er
# langt fra normalkurven (f.eks. SE4) få vannverdier på flere tusen EUR/MWh.
MAKS_JUSTERING = 3.0
# Med systemSDP (ett magasin) er systemets vannverdi et snitt av vann som er stengt inne i nord og knapt vann i sør.
# I 2022 måtte sør løftes 3–5 ganger over systemets vannverdi (NO2 211 EUR/MWh, systemet ca. 85). Taket 3 bandt fra
# juli til oktober; 5 gir snitt avvik i månedspris 52,6 mot 56,2 (Sverige, NTC) og endrer ingenting i 2023.
MAKS_JUSTERING_SYSTEM = 5.0
# Budkurve: regulert vannkraft i hvert område byr inn i BUDTRINN like store deler, til vannverdien ×
# exp(BUDSPREDNING × z) (z: normalfordelte kvantiler; 0,5 gir 0,52–1,93 × vannverdien). Etterligner at
# kraftverkene har ulike vannverdier. Testet mot 2023 og 2022 (0,5–0,7 best), se notater/kapasitet_ntc.md.
# Med vannverdier fra systemSDP flyttes hele budkurven opp med BUDSENTRERING_SYSTEM. Uten den bruker budkurven mer vann
# enn SDP-ens egen politikk (de billigste delene produserer i timer med lav pris), og et normalt år ender ca. 6
# prosentpoeng lavere enn det startet. Med ett bud treffer timemodellen politikken. Kalibrert på 1993, 1999 og 2014
# i normalscenarioet: ×1,2 gir 61,9 %, ×1,3 gir 64,0 %, politikken 63,4 % (start 63 %). Se notater/scenarioer.md.
BUDSENTRERING_SYSTEM = 1.27
BUDTRINN = 5
BUDSPREDNING = 0.5


def forventning(p, uker=HORISONT_UKER):
    """Forventet pris: snittet av prisen de neste «uker» ukene (framoverskuende glidende snitt).

    Mot slutten av året kortes vinduet inn (for en årssimulering finnes ikke prisene etter året).
    """
    h = uker * 7 * 24
    return p[::-1].rolling(h, min_periods=1).mean()[::-1]


@dataclass
class Resultat:
    pris: pd.DataFrame
    vann_reg: pd.DataFrame
    vann_ureg: pd.DataFrame
    vind_annet: pd.DataFrame
    udekket: pd.DataFrame
    fylling: pd.DataFrame
    vannverdi: pd.DataFrame
    flyt: pd.DataFrame  # MW, positiv i retning fra → til
    flomtap: pd.DataFrame  # MW
    avkortet: pd.DataFrame  # MW (vind/uregulert/annet som ikke ble brukt)
    nabopris: pd.DataFrame  # EUR/MWh i nabolandene etter Norges handel
    fleks: pd.DataFrame = None  # MW ekstra forbruk fra fleksibelt forbruk (negativt = redusert), se kraftnorge.fleks
    lagring: pd.DataFrame = None  # MW netto fra pumpekraft og batterier (positivt = leverer), se utbygging.bygg
    batteri: pd.DataFrame = None  # MWh lagret i batteriene ved slutten av timen


def referansepris(d, uker=HORISONT_UKER):
    """Forventet pris utenfor Norge: kapasitetsvektet snitt av nabolandene, framoverskuende snitt."""
    ut = d.linjer[~d.linjer["til"].isin(d.omraader)]
    vekt = ut.groupby("til")["kap_fram"].sum()
    p = (d.nabopriser[vekt.index] * vekt).sum(axis=1) / vekt.sum()
    return forventning(p, uker)


def felles_pris(pris, d, grupper):
    """Forbruksvektet pris per time innenfor hver gruppe av områder; hvert område får gruppens pris."""
    ut = pd.DataFrame(index=pris.index, columns=d.omraader, dtype=float)
    for g in grupper:
        v = d.forbruk[g]
        p = (pris[g] * v).sum(axis=1) / v.sum(axis=1)
        for o in g:
            ut[o] = p
    return ut


def simuler_iterativt(d, sigma=SIGMA, beta=BETA, uker=HORISONT_UKER, alfa=0.0, iterasjoner=6, demping=0.5,
                      forventning_fra="region", logg=False, **kw):
    """Vannverdiene bygger på forventet pris i hvert område. Forventningen hentes fra modellen selv:

    1. Første runde: alle områder forventer nabolandenes pris (referansepris).
    2. Deretter: forventningen er det simulerte framoverskuende snittet fra forrige runde
       (dempet: ny = demping × gammel + (1 − demping) × simulert).
    Gjentas til forventningene og resultatet henger sammen.

    forventning_fra: hvilken simulert pris forventningen bygger på.
        "egen":   områdets egen pris. Et område som er nesten isolert (NO3 med NTC) forsterker seg selv:
                  prisen inneholder allerede knappheten, og fyllingsjusteringen legger den til en gang til.
        "region": forbruksvektet pris i regionen (nord: NO3, NO4, SE1, SE2; sør: resten). Standard: litt bedre
                  enn "egen" for 2023 i alle variantene, men løser ikke januar i NO3 (se notater/kapasitet_ntc.md).
        "system": forbruksvektet pris i hele modellen.
    alfa: andel av forventningen som hentes fra nabolandenes framtidige priser (anker mot Europa).
    kw: sendes videre til simuler (f.eks. budtrinn, budspredning).
    """
    p0 = referansepris(d, uker)
    pref = pd.DataFrame({o: p0 for o in d.omraader}, index=d.tid)
    if forventning_fra == "system":
        grupper = [list(d.omraader)]
    elif forventning_fra == "region":
        from kraftnorge.systemsdp import standardregioner
        grupper = [g for g in standardregioner(d).values() if g]
    elif forventning_fra != "egen":
        raise ValueError(f"ukjent forventning_fra: {forventning_fra}")
    for i in range(iterasjoner):
        res = simuler(d, sigma=sigma, beta=beta, pref=pref, **kw)
        res.pref = pref  # forventningen som ga dette resultatet (trengs for å gjenta kjøringen)
        p = res.pris.clip(lower=0)
        if forventning_fra != "egen":
            p = felles_pris(p, d, grupper)
        sim = forventning(p, uker)
        endring = float((sim - pref).abs().mean().mean())
        if logg:
            print(f"  runde {i + 1}: snittpris {res.pris.mean().round(1).to_dict()}, endring i forventning {endring:.1f}")
        sim = (1 - alfa) * sim + alfa * pd.DataFrame({o: p0 for o in d.omraader}, index=d.tid)
        pref = demping * pref + (1 - demping) * sim
    return res


def simuler(d, sigma=SIGMA, beta=BETA, vannverdi_min=1.0, pref=None, segmenter=12, vannverdier=None, laast=None,
            systemverdi=None, budtrinn=BUDTRINN, budspredning=BUDSPREDNING, budsentrering=None):
    """Ett år, time for time.

    pref: forventet pris per område (DataFrame) eller None (nabolandenes referansepris for alle).
    beta: hvor mye prisen i et naboland endres per MW ekstra eksport fra Norge (EUR/MWh per MW),
          regnet fra den faktiske flyten den timen. beta = 0: nabolandene er uendelig store markeder.
    vannverdier: vannverdikurver fra kraftnorge.vannverdi (område → (S, VV)). Brukes i stedet for
          regelen med normalfylling når de er gitt.
    laast: område → regulert produksjon (MW per time) som må produseres (byr til −50 EUR/MWh,
          uten hensyn til magasinet).
          Brukes til å måle hvordan prisen svarer på områdets produksjon (vannverdi.prisrespons).
    systemverdi: vannverdikurver fra kraftnorge.systemsdp (beregn: ett magasin, beregn2: nord og sør,
          eller en liste av tabeller fra nord_og_sor: ett magasin for nord, et eget for sør).
          Hvert område byr inn til vannverdien i sin region, justert for om det er fullere eller tommere
          enn regionen (se systemsdp).
    sigma: tall, eller per område (Series) eller per time og område (DataFrame).
    budtrinn, budspredning: regulert vannkraft i hvert område byr inn i «budtrinn» like store deler, til
          vannverdien × exp(budspredning × z), der z er normalfordelte kvantiler. Etterligner at
          kraftverkene i et område har ulike vannverdier. budtrinn = 1: én vannverdi for hele området (før).
    budsentrering: hele budkurven ganges med dette (standard BUDSENTRERING_SYSTEM med systemverdi, ellers 1).
    """
    n = len(d.tid)
    Z = len(d.omraader)
    zi = {o: i for i, o in enumerate(d.omraader)}
    L = d.linjer
    nl = len(L)
    nabo = list(d.nabopriser.columns)
    N, K = len(nabo), segmenter

    # Variabler: [reg (Z·B), ureg (Z), vind+annet (Z), udekket (Z), flyt (nl), nabosegmenter (N·K)]
    B = budtrinn
    from scipy.stats import norm as _normal
    budfaktor = np.exp(budspredning * _normal.ppf((np.arange(B) + 0.5) / B)) if B > 1 else np.ones(1)
    if budsentrering is None:  # standard: sentrering bare med systemSDP og budkurve
        budsentrering = BUDSENTRERING_SYSTEM if (systemverdi is not None and B > 1) else 1.0
    budfaktor = budfaktor * budsentrering
    ZB = Z * B
    i_reg, i_ureg, i_fast, i_udekket, i_flyt = 0, ZB, ZB + Z, ZB + 2 * Z, ZB + 3 * Z
    i_seg = ZB + 3 * Z + nl
    # Fleksibelt forbruk (kraftnorge.fleks): Z·T variabler til slutt, ned-trinn som produksjon, opp-trinn som forbruk
    from kraftnorge import fleks as _fleks
    fl_mw, fl_pris, fl_tegn = _fleks.trinn(d)
    T_fl = len(fl_pris)
    i_fl = i_seg + N * K
    i_lag = i_fl + Z * T_fl
    # Lagring (utbygging.bygg(pumpe=..., batteri=...)): 3·Z variabler til slutt (pumpe, lade, utlade), bare når den
    # finnes. Pumpekraft legger η × pumpet energi i magasinet og verdsettes med vannverdien; batteriene med snittprisen
    # i området det siste døgnet (justert for hvor fulle de er). Vannverdiene (systemsdp) tar ikke hensyn til lagringen.
    lag = (d.info or {}).get("lagring") if isinstance(d.info, dict) else None
    lag = lag or {}
    med_lag = bool(lag.get("pumpe") or lag.get("batteri"))
    if med_lag:
        from kraftnorge import utbygging as _ub
        P_pumpe = np.array([float(lag.get("pumpe", {}).get(o, 0.0)) for o in d.omraader])
        P_bat = np.array([float(lag.get("batteri", {}).get(o, 0.0)) for o in d.omraader])
        E_bat = P_bat * _ub.BATTERI_TIMER
        eta_p, rot_b = _ub.PUMPE_VIRKNING, np.sqrt(_ub.BATTERI_VIRKNING)
        i_pu, i_la, i_ul = i_lag, i_lag + Z, i_lag + 2 * Z
    nv = i_lag + (3 * Z if med_lag else 0)

    # Likninger: kraftbalanse per område (Z) og per naboland (N):
    #   område: produksjon + udekket + inn − ut = forbruk
    #   naboland: eksport fra Norge (sum av flyt på forbindelsene) = x_min + sum av segmenter
    A_eq = np.zeros((Z + N, nv))
    for z in range(Z):
        A_eq[z, i_reg + z * B:i_reg + (z + 1) * B] = 1.0
        A_eq[z, i_ureg + z] = A_eq[z, i_fast + z] = A_eq[z, i_udekket + z] = 1.0
    for k, r in L.iterrows():
        A_eq[zi[r["fra"]], i_flyt + k] = -1.0
        if r["til"] in zi:
            A_eq[zi[r["til"]], i_flyt + k] = 1.0
        else:
            A_eq[Z + nabo.index(r["til"]), i_flyt + k] = 1.0
    ut_l = L[~L["til"].isin(d.omraader)]
    x_min = -ut_l.groupby("til")["kap_tilbake"].sum().reindex(nabo).values
    x_max = ut_l.groupby("til")["kap_fram"].sum().reindex(nabo).values
    bredde = (x_max - x_min) / K
    midt = x_min[:, None] + bredde[:, None] * (np.arange(K)[None, :] + 0.5)  # N × K
    for j in range(N):
        A_eq[Z + j, i_seg + j * K:i_seg + (j + 1) * K] = -1.0
    for z in range(Z):
        A_eq[z, i_fl + z * T_fl:i_fl + (z + 1) * T_fl] = fl_tegn
    if med_lag:
        for z in range(Z):
            A_eq[z, i_pu + z] = A_eq[z, i_la + z] = -1.0
            A_eq[z, i_ul + z] = 1.0
    # Turbinkapasitet: reg + ureg ≤ effekt
    A_ub = np.zeros((Z, nv))
    for z in range(Z):
        A_ub[z, i_reg + z * B:i_reg + (z + 1) * B] = 1.0
        A_ub[z, i_ureg + z] = 1.0
    b_ub = d.effekt[d.omraader].values.astype(float)

    lav = np.zeros(nv)
    hoy = np.zeros(nv)
    from kraftnorge.inndata import linjekapasitet
    kap_fram_t, kap_tilbake_t = linjekapasitet(d)  # time for time (FRAM eller NTC)
    hoy[i_seg:i_fl] = np.repeat(bredde, K)
    c = np.zeros(nv)
    c[i_ureg:i_ureg + Z] = -0.02  # bruk uregulert vann før det renner over
    c[i_fast:i_fast + Z] = -0.01
    c[i_udekket:i_udekket + Z] = PRISTAK
    if T_fl:
        hoy[i_fl:i_lag] = fl_mw.ravel()
        c[i_fl:i_lag] = np.tile(fl_tegn * fl_pris, Z)  # ned koster trinnets pris; opp betaler trinnets pris

    if pref is None:
        p0 = referansepris(d)
        pref = pd.DataFrame({o: p0 for o in d.omraader}, index=d.tid)
    pref = pref[d.omraader].values
    if isinstance(sigma, pd.DataFrame):
        sig = sigma[d.omraader].values
    elif isinstance(sigma, pd.Series):
        sig = np.broadcast_to(sigma[d.omraader].values.astype(float), (n, Z))
    else:
        sig = np.full((n, Z), float(sigma))
    ph = d.nabopriser[nabo].values
    xh = d.naboeksport[nabo].values
    fb = d.forbruk[d.omraader].values
    fast = (d.vind + d.annet)[d.omraader].values
    treg = d.tilsig_reg[d.omraader].values
    tureg = d.tilsig_ureg[d.omraader].values
    norm = d.normal[d.omraader].values
    Mmaks = d.magasin[d.omraader].values.astype(float)
    M = d.fylling0[d.omraader].values * Mmaks
    if vannverdier is not None:
        uke = np.minimum((d.tid.dayofyear.values - 1) // 7, 51)
        tabeller = [vannverdier[o] for o in d.omraader]
    flere = isinstance(systemverdi, list)
    if flere:
        # Flere tabeller (systemsdp.nord_og_sor): hver tabell har sitt magasin («omraader») og brukes for
        # områdene i «brukes_for» (standard: de samme). Justeringen regnes relativt til tabellens magasin.
        from kraftnorge.systemsdp import oppslag
        uke = np.minimum((d.tid.dayofyear.values - 1) // 7, 51)
        G = [np.array([o in T["omraader"] for o in d.omraader]) for T in systemverdi]
        ti = np.array([next(j for j, T in enumerate(systemverdi) if o in T.get("brukes_for", T["omraader"]))
                       for o in d.omraader])  # tabell per område
        Mtab = np.array([Mmaks[g].sum() for g in G])
        norm_tab = np.stack([(norm[:, g] * Mmaks[g]).sum(axis=1) / Mtab[j] for j, g in enumerate(G)], axis=1)
    elif systemverdi is not None:
        from kraftnorge.systemsdp import vannverdi_regioner
        uke = np.minimum((d.tid.dayofyear.values - 1) // 7, 51)
        reg_liste = systemverdi.get("regioner", [list(d.omraader)])
        ri = np.array([next(j for j, R in enumerate(reg_liste) if o in R) for o in d.omraader])  # region per område
        Mreg = np.array([Mmaks[ri == j].sum() for j in range(len(reg_liste))])
        norm_reg = np.stack([(norm[:, ri == j] * Mmaks[ri == j]).sum(axis=1) / Mreg[j] for j in range(len(reg_liste))], axis=1)
    b_eq = np.zeros(Z + N)
    b_eq[Z:] = x_min

    ut = {k: np.zeros((n, Z)) for k in ["pris", "reg", "ureg", "fast", "udekket", "fylling", "vv", "flom", "avk"]}
    ut_flyt = np.zeros((n, nl))
    ut_nabo = np.zeros((n, N))
    ut_fleks = np.zeros((n, Z))
    ut_lag = np.zeros((n, Z))
    ut_bat = np.zeros((n, Z))
    if med_lag:
        S_bat = 0.5 * E_bat
        bud_snitt, bud_min = float(np.mean(budfaktor)), float(np.min(budfaktor))
    for t in range(n):
        M = M + treg[t]
        flom = np.maximum(M - Mmaks, 0.0)
        M = M - flom
        f = M / Mmaks
        if flere:
            S_tab = np.array([M[g].sum() for g in G])
            v_tab = np.array([oppslag(T, uke[t], S_tab[j]) for j, T in enumerate(systemverdi)])
            f_tab = S_tab / Mtab
            avvik = np.clip(-((f - norm[t]) - (f_tab - norm_tab[t])[ti]) / sig[t],
                            -np.log(MAKS_JUSTERING_SYSTEM), np.log(MAKS_JUSTERING_SYSTEM))
            vv = np.maximum(v_tab[ti] * np.exp(avvik), vannverdi_min)
        elif systemverdi is not None:
            S_reg = np.array([M[ri == j].sum() for j in range(len(Mreg))])
            v0 = vannverdi_regioner(systemverdi, uke[t], S_reg)[ri]
            f_reg = (S_reg / Mreg)[ri]
            avvik = np.clip(-((f - norm[t]) - (f_reg - norm_reg[t][ri])) / sig[t],
                            -np.log(MAKS_JUSTERING_SYSTEM), np.log(MAKS_JUSTERING_SYSTEM))
            vv = np.maximum(v0 * np.exp(avvik), vannverdi_min)
        elif vannverdier is None:
            avvik = np.clip(-(f - norm[t]) / sig[t], -np.log(MAKS_JUSTERING), np.log(MAKS_JUSTERING))
            vv = np.maximum(pref[t] * np.exp(avvik), vannverdi_min)
        else:
            vv = np.array([max(np.interp(M[z], S_, VV_[uke[t], kl[uke[t]]]), vannverdi_min)
                           for z, (S_, VV_, kl) in enumerate(tabeller)])

        c[i_reg:i_reg + ZB] = (vv[:, None] * budfaktor[None, :]).ravel()
        # Eksport til et naboland gir inntekt lik nabolandets pris, som faller med økende eksport
        c[i_seg:i_fl] = -(ph[t][:, None] - beta * (midt - xh[t][:, None])).ravel()
        hoy[i_reg:i_reg + ZB] = np.repeat(np.minimum(d.effekt[d.omraader].values, M) / B, B)
        if laast is not None:
            for o, q in laast.items():  # byr inn til −50 EUR/MWh: produseres hvis kraften kan brukes
                j = i_reg + zi[o] * B
                hoy[j:j + B] = q[t] / B
                c[j:j + B] = -50.0
        lav[i_flyt:i_seg] = -kap_tilbake_t[t]
        hoy[i_flyt:i_seg] = kap_fram_t[t]
        hoy[i_ureg:i_ureg + Z] = tureg[t]
        hoy[i_fast:i_fast + Z] = fast[t]
        hoy[i_udekket:i_udekket + Z] = fb[t]
        b_eq[:Z] = fb[t]
        if med_lag:
            # Pumpe: får η × vannverdien for vannet som pumpes opp, høyst til magasinet er fullt. Verdsatt med det
            # laveste budet i området, så det ikke pumpes mens vannkraft i samme område selger billigere (da ville
            # det vært bedre å la den vannkraften stå): det pumpes bare når det er overskudd
            hoy[i_pu:i_pu + Z] = np.minimum(P_pumpe, np.maximum(Mmaks - M, 0.0) / eta_p)
            c[i_pu:i_pu + Z] = -eta_p * vv * bud_min
            # Batteri: verdien av lagret energi er snittprisen siste døgn, høyere når batteriet er nesten tomt
            v24 = ut["pris"][max(0, t - 24):t].mean(axis=0) if t > 0 else vv * bud_snitt
            fyll_b = np.divide(S_bat, E_bat, out=np.full(Z, 0.5), where=E_bat > 0)
            v_bat = np.maximum(v24, 1.0) * (1.0 + 0.3 * (0.5 - fyll_b))
            hoy[i_la:i_la + Z] = np.minimum(P_bat, np.maximum(E_bat - S_bat, 0.0) / rot_b)
            hoy[i_ul:i_ul + Z] = np.minimum(P_bat, S_bat * rot_b)
            c[i_la:i_la + Z] = -rot_b * v_bat
            c[i_ul:i_ul + Z] = v_bat / rot_b
        res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=list(zip(lav, hoy)), method="highs")
        if res.status != 0:
            raise RuntimeError(f"LP feilet i time {t}: {res.message}")
        x = res.x
        reg = x[i_reg:i_reg + ZB].reshape(Z, B).sum(axis=1)
        M = M - reg
        if med_lag:
            pu, la, ul = x[i_pu:i_pu + Z], x[i_la:i_la + Z], x[i_ul:i_ul + Z]
            M = M + eta_p * pu
            S_bat = S_bat + rot_b * la - ul / rot_b
            ut_lag[t] = ul - la - pu
            ut_bat[t] = S_bat
        ut["pris"][t] = res.eqlin.marginals[:Z]
        ut["reg"][t] = reg
        ut["ureg"][t] = x[i_ureg:i_ureg + Z]
        ut["fast"][t] = x[i_fast:i_fast + Z]
        ut["udekket"][t] = x[i_udekket:i_udekket + Z]
        ut["fylling"][t] = M / Mmaks
        ut["vv"][t] = vv
        ut["flom"][t] = flom + (tureg[t] - x[i_ureg:i_ureg + Z])
        ut["avk"][t] = fast[t] - x[i_fast:i_fast + Z]
        ut_flyt[t] = x[i_flyt:i_seg]
        eks = x_min + x[i_seg:i_fl].reshape(N, K).sum(axis=1)
        ut_nabo[t] = ph[t] - beta * (eks - xh[t])
        if T_fl:
            ut_fleks[t] = -(x[i_fl:i_lag].reshape(Z, T_fl) * fl_tegn[None, :]).sum(axis=1)

    df = lambda a: pd.DataFrame(a, index=d.tid, columns=d.omraader)  # noqa: E731
    navn = [f"{r['fra']}→{r['til']}" for _, r in L.iterrows()]
    return Resultat(df(ut["pris"]), df(ut["reg"]), df(ut["ureg"]), df(ut["fast"]), df(ut["udekket"]),
                    df(ut["fylling"]), df(ut["vv"]), pd.DataFrame(ut_flyt, index=d.tid, columns=navn),
                    df(ut["flom"]), df(ut["avk"]), pd.DataFrame(ut_nabo, index=d.tid, columns=nabo), df(ut_fleks),
                    df(ut_lag) if med_lag else None, df(ut_bat) if med_lag else None)


def simuler_sdp(d, beta=BETA, iterasjoner=1, demping=0.5, start=None, logg=False, minfylling=0.1, prisrespons=True,
                neste_aar=1.0, **sdp):
    """Sonemodellen med vannverdikurver fra SDP (kraftnorge.vannverdi). Eksperimentell.

    Vannverdiene regnes ut fra områdenes timepriser, og prisene kommer fra modellen:
      1. Startpriser: fra en kjøring med regelen med normalfylling (eller «start»).
      2. Regn ut vannverdikurver fra prisene, kjør modellen med kurvene.
      3. (iterasjoner > 1) Nye priser = demping × gamle + (1 − demping) × simulerte. Gjenta.
    Flere iterasjoner gjør det verre for 2023: prisene og vannverdiene flater ut mot hverandre
    (se notater/vannverdier.md). Derfor er standard én runde.
    minfylling: kvantil av NVEs historiske fylling per uke som brukes som nedre grense (None = ingen).
    prisrespons: kraftverkene ser at prisen faller når de produserer mer (vannverdi.prisrespons),
          i stedet for å være pristakere. «start» må da være et resultat fra simuler_iterativt.
    neste_aar: prisnivået neste år i forhold til dette (se vannverdi.beregn). «nabo»: nabolandenes
          pris de siste 8 ukene delt på de første 8 (for historiske år der prisene endret seg mye).
          For scenarioer over mange værår: 1 (syklisk).
    Returnerer (resultat, vannverdikurver).
    """
    from kraftnorge import vannverdi

    ref = start if start is not None else simuler_iterativt(d, beta=beta)
    pris = ref.pris if hasattr(ref, "pris") else ref
    respons = vannverdi.prisrespons(d, ref, beta=beta, logg=logg) if prisrespons else None
    if neste_aar == "nabo":
        p = referansepris(d, uker=1)
        neste_aar = float(p.iloc[-8 * 168:].mean() / p.iloc[:8 * 168].mean())
        if logg:
            print(f"  prisnivå neste år: {neste_aar:.2f} × dette året (fra nabolandene)")
    for i in range(iterasjoner):
        tabeller = vannverdi.beregn_alle(d, pris, minfylling=minfylling, respons=respons, neste_aar=neste_aar, **sdp)
        res = simuler(d, beta=beta, vannverdier=tabeller)
        endring = float((res.pris - pris).abs().mean().mean())
        if logg:
            print(f"  SDP-runde {i + 1}: snittpris {res.pris.mean().round(1).to_dict()}, endring {endring:.1f}", flush=True)
        pris = demping * pris + (1 - demping) * res.pris
    return res, tabeller


def nettoeksport(res, d, land="NO"):
    """Nettoeksport (MW per time) fra et land («NO» eller «SE»): flyt på forbindelsene ut av landet."""
    s = 0
    for _, r in d.linjer.iterrows():
        inne_fra, inne_til = r["fra"].startswith(land), r["til"].startswith(land)
        if inne_fra != inne_til:
            s = s + (1 if inne_fra else -1) * res.flyt[f"{r['fra']}→{r['til']}"]
    return s

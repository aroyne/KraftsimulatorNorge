"""
Vannverdikurver per prisområde med stokastisk dynamisk programmering (SDP).

Vannverdien er hva én MWh ekstra i magasinet er verdt: hvor mye mer kraftverkene kan tjene på
den senere. Den avhenger av uke og fylling. Et nesten fullt magasin om høsten har lav vannverdi
(vannet kan snart renne over), et nesten tomt magasin om vinteren har høy.

Metode (forenklet utgave av det EMPS/ProdRisk gjør):
  - Ett magasin per område, ukentlige steg, fyllingen delt i n nivåer.
  - Usikkert tilsig: hver uke kan tilsiget være som i hvert av værårene 1991–2020 (like sannsynlige).
  - Verdi i en uke: med prisrespons (standard i simuler_sdp) fordeles vannet slik at prisen blir lik
    i timene det produseres, og verdien er arealet under priskurven (se velferdskurver). Uten:
    vannet produseres i timene med høyest pris, innenfor turbinkapasiteten
    (det uregulerte tilsiget bruker en del av den). Prisene er områdets timepriser fra en
    modellkjøring; kraftverkene regnes som pristakere.
  - Baklengs gjennom året:  V_uke(S) = snitt over tilsig [ maks over produksjon E:
        inntekt(E) + V_neste(S + tilsig − E − flomtap) ]
  - Året gjentas til kurvene ikke endrer seg (sykliske vannverdier: slutten av året henger
    sammen med starten av neste).
  - Vannverdi(uke, S) = dV_neste/dS (EUR/MWh).

  - Tilsigsklasse (tørt/normalt/vått, fra tilsiget de siste ukene) er en del av tilstanden, slik
    at tørre og våte perioder henger sammen fra uke til uke (se beregn).

Forenklinger: snømagasinet er ikke med (klassen ser bare tilsiget som har kommet), og prisen er
uavhengig av tilsiget (et vått år gir i virkeligheten lavere priser).
"""

import numpy as np
import pandas as pd

from kraftnorge import DATA, OMRAADER, SVERIGE

UKER = 52
VINDU = 4  # uker tilsig som bestemmer tilsigsklassen


def tilsigsscenarier(fra=1991, til=2020):
    """Ukentlig tilsig (MWh) per område og type: dict område → {'reg': (år × 52), 'ureg': (år × 52)}."""
    dag = pd.read_csv(DATA / "vannkraft" / "tilsig_skalert_GWh_per_dag.csv", index_col=0, parse_dates=True)
    se = DATA / "vannkraft" / "tilsig_sverige_skalert_GWh_per_dag.csv"
    if se.exists():
        dag = dag.join(pd.read_csv(se, index_col=0, parse_dates=True))
    dag = dag.loc[f"{fra}":f"{til}"]
    uke = np.minimum((dag.index.dayofyear - 1) // 7, UKER - 1)  # dag 365 (og 366) havner i uke 52
    ut = {}
    for o in OMRAADER + SVERIGE:
        if f"{o}_regulerbart" not in dag:
            continue
        r = {}
        for t, kol in [("reg", f"{o}_regulerbart"), ("ureg", f"{o}_uregulert")]:
            s = dag[kol].groupby([dag.index.year, uke]).sum().unstack() * 1000  # MWh
            r[t] = s.values
        ut[o] = r
    return ut


def inntektskurver(pris, kap_reg, E_grid):
    """Inntekt (EUR) for å produsere E MWh regulert kraft i hver uke.

    pris: timepriser (8760, eller lengre; bare de første 52 ukene brukes)
    kap_reg: tilgjengelig turbinkapasitet for regulert kraft per time (MW)
    Produksjonen legges i de dyreste timene først. Returnerer (52 × len(E_grid)).
    """
    R = np.zeros((UKER, len(E_grid)))
    for w in range(UKER):
        h = slice(w * 168, (w + 1) * 168 if w < UKER - 1 else len(pris))
        p, k = np.asarray(pris[h]), np.asarray(kap_reg[h])
        rekkef = np.argsort(-p)
        p, k = p[rekkef], np.maximum(k[rekkef], 0.0)
        kumE = np.concatenate([[0.0], np.cumsum(k)])
        kumR = np.concatenate([[0.0], np.cumsum(k * p)])
        R[w] = np.interp(E_grid, kumE, kumR)  # over maks: flat (kan ikke produsere mer)
    return R


def klasser(tilsig, grenser=None, n_K=3, vindu=VINDU):
    """Tilsigsklasse (0 = tørt … n_K−1 = vått) per år og uke, fra tilsiget de siste «vindu» ukene.

    tilsig: (år × 52). Grensene (52 × n_K−1) er kvantiler over værårene; gis de, brukes de.
    Ukene før uke «vindu» tar med slutten av samme år (sirkulært).
    """
    A = sum(np.roll(tilsig, k, axis=1) for k in range(vindu))
    if grenser is None:
        grenser = np.quantile(A, np.arange(1, n_K) / n_K, axis=0).T  # (52 × n_K−1)
    K = np.array([[np.searchsorted(grenser[w], A[y, w]) for w in range(UKER)] for y in range(A.shape[0])])
    return K, grenser


def velferdskurver(pris, kap_reg, E_grid, q0, g_opp, g_ned, n_lam=400):
    """Som inntektskurver, men prisen svarer på produksjonen (kraftverkene er ikke pristakere).

    For hver time er prisen en knekt linje rundt referansen (q0, p0):
        p(q) = p0 − g_opp·(q − q0)  for q > q0,     p(q) = p0 + g_ned·(q0 − q)  for q < q0.
    Ukas produksjon E fordeles slik at prisen blir lik i alle timer der kraftverkene produserer
    (det samme som EMPS gjør), og verdien er arealet under priskurven (samfunnsøkonomisk
    overskudd): W(E) = Σ_timer ∫₀^q p(x) dx. Den deriverte av W er prisen vannet selges til.
    """
    R = np.zeros((UKER, len(E_grid)))
    for w in range(UKER):
        h = slice(w * 168, (w + 1) * 168 if w < UKER - 1 else len(pris))
        p0, k = np.asarray(pris[h], float), np.maximum(np.asarray(kap_reg[h], float), 0.0)
        q0h = np.clip(np.asarray(q0[h], float), 0, k)
        go, gn = np.asarray(g_opp[h], float), np.asarray(g_ned[h], float)
        # λ = felles pris; fra så høy at ingen produserer til så lav at alle går fullt
        lam_hoy = np.max(p0 + gn * q0h) + 1
        lam_lav = np.min(p0 - go * (k - q0h)) - 1
        lam = np.linspace(lam_hoy, lam_lav, n_lam)[:, None]
        q = np.where(lam <= p0, q0h + (p0 - lam) / go, q0h - (lam - p0) / gn)
        q = np.clip(q, 0.0, k)
        under = (p0 + gn * q0h) * np.minimum(q, q0h) - gn * np.minimum(q, q0h) ** 2 / 2
        over = np.maximum(q - q0h, 0.0)
        W = under + p0 * over - go * over ** 2 / 2
        E, W = q.sum(axis=1), W.sum(axis=1)
        R[w] = np.interp(E_grid, E, W)  # E øker med fallende λ; over maks: flat
    return R


def prisrespons(d, ref, andel=0.15, beta=None, logg=False, andre_laast=False):
    """Hvor mye prisen i hvert område endres når områdets regulerte produksjon endres.

    Kjører sonemodellen med områdets regulerte produksjon låst til referansen ± andel × effekt
    (de andre områdene og nabolandene svarer som i modellen). Gir per time stigningstallet opp
    og ned (EUR/MWh per MW). Når eksportlinjene er fulle (f.eks. sommernatt), faller prisen mye.
    andre_laast: de andre områdenes regulerte vannkraft låses på referansen. Da måles prisen som
          møter området når resten av vannkraften ikke kan svare samme time (slik hvert område ser
          det i SDP-en, der de andre områdene ikke er med). Uten låsing tar de andre områdene opp
          endringen, og prisen ser nesten flat ut, særlig når mange områder er med i modellen.
    ref: resultat fra sonemodell.simuler_iterativt (med ref.pref).
    Returnerer dict område → (q0, g_opp, g_ned), arrays per time.
    """
    from kraftnorge import sonemodell as sm

    kw = {} if beta is None else {"beta": beta}
    ut = {}
    for o in d.omraader:
        q0 = ref.vann_reg[o].values
        eff = float(d.effekt[o])
        dq = andel * eff
        q_opp, q_ned = np.minimum(q0 + dq, eff), np.maximum(q0 - dq, 0.0)
        andre = {a: ref.vann_reg[a].values for a in d.omraader if a != o} if andre_laast else {}
        p_opp = sm.simuler(d, pref=ref.pref, laast={**andre, o: q_opp}, **kw).pris[o].values
        p_ned = sm.simuler(d, pref=ref.pref, laast={**andre, o: q_ned}, **kw).pris[o].values
        p0 = sm.simuler(d, pref=ref.pref, laast={**andre, o: q0}, **kw).pris[o].values if andre_laast else ref.pris[o].values
        p_opp = np.maximum(p_opp, 0.0)  # −50 betyr bare at kraften ikke får avsetning: regn prisen som 0
        # Nevneren minst en fjerdedel av endringen: der referansen er nær 0 (eller full effekt) kan
        # produksjonen knapt endres den veien, og stigningstallet blir støy
        # Glatt over ett døgn: skyggeprisene enkelttimer er hakkete
        glatt = lambda x: pd.Series(x).rolling(24, center=True, min_periods=1).mean().values  # noqa: E731
        g_opp = glatt(np.maximum(p0 - p_opp, 0) / np.maximum(q_opp - q0, dq / 4))
        g_ned = glatt(np.maximum(p_ned - p0, 0) / np.maximum(q0 - q_ned, dq / 4))
        g_opp, g_ned = np.clip(g_opp, 1e-3, 1.0), np.clip(g_ned, 1e-3, 1.0)
        ut[o] = (q0, g_opp, g_ned)
        if logg:
            print(f"  prisrespons {o}: ±{dq:.0f} MW gir i snitt −{np.mean(p0 - p_opp):.1f} / +{np.mean(p_ned - p0):.1f} EUR/MWh "
                  f"(stigning opp {np.median(g_opp) * 1000:.1f}, ned {np.median(g_ned) * 1000:.1f} EUR/MWh per GW, median)", flush=True)
    return ut


def beregn(pris, kap_reg, magasin_MWh, tilsig_reg, n_S=41, n_E=41, n_K=3, sykler=4, smin=None, respons=None,
           neste_aar=1.0):
    """Vannverdier (EUR/MWh) for ett område. Returnerer (S_grid, VV, grenser), VV: (52 × n_K × n_S).

    tilsig_reg: (år × 52) ukentlig regulert tilsig (MWh).
    Tilstanden er (fylling, tilsigsklasse forrige uke). Klassen fanger opp at tørre og våte
    perioder varer: hvis tilsiget har vært lavt, er det trolig lavt også neste uke. Uten dette
    jevner tørre og våte uker seg ut over året, og modellen ser nesten ingen risiko for et tørrår.
    Hvert værår brukes som det er, slik at sammenhengen mellom tilsig og neste klasse er ekte.
    smin: (52) laveste tillatte fylling (MWh) ved slutten av hver uke, eller None.
    respons: (q0, g_opp, g_ned) fra prisrespons, eller None (pristaker).
    neste_aar: prisnivået neste år i forhold til dette (1 = samme år igjen, syklisk). For et
          historisk år som ikke ligner det neste (2023: ut av energikrisen) gir < 1 at vannet
          ikke spares til en vinter med krisepriser som ikke kommer.
    """
    S = np.linspace(0.0, magasin_MWh, n_S)
    Emaks = np.array([np.sum(np.maximum(kap_reg[w * 168:(w + 1) * 168], 0)) for w in range(UKER)])
    E_grid = np.linspace(0.0, Emaks.max(), n_E)
    def kurver(p):
        if respons is None:
            return inntektskurver(p, kap_reg, E_grid)
        q0, go, gn = respons
        return velferdskurver(p, kap_reg, E_grid, q0, go * 1.0, gn * 1.0)

    R_neste = kurver(np.asarray(pris) * neste_aar)  # brukes i de sykliske rundene (framtidige år)
    R_aaret = kurver(np.asarray(pris)) if neste_aar != 1.0 else R_neste
    K, grenser = klasser(tilsig_reg, n_K=n_K)
    V = np.zeros((n_K, n_S))  # verdien ved slutten av uka, gitt klassen den uka
    VV = np.zeros((UKER, n_K, n_S))
    for syklus in range(sykler):
        R = R_aaret if syklus == sykler - 1 else R_neste  # siste runde baklengs = året som simuleres
        for w in range(UKER - 1, -1, -1):
            dV = np.gradient(V, S, axis=1)
            Vny = np.zeros((n_K, n_S))
            for i in range(n_K):
                aar = np.where(K[:, w - 1] == i)[0]  # år i klasse i uka før (w − 1 = −1 er uke 51)
                for y in aar:
                    tilgj = S + tilsig_reg[y, w]
                    E = np.minimum(E_grid[None, :], tilgj[:, None])
                    if smin is not None:
                        E = np.minimum(E, np.maximum(tilgj - smin[w], 0.0)[:, None])
                    slutt = np.minimum(tilgj[:, None] - E, magasin_MWh)
                    verdi = np.interp(E, E_grid, R[w]) + np.interp(slutt, S, V[K[y, w]])
                    Vny[i] += verdi.max(axis=1)
                    VV[w, i] += dV[K[y, w]]
                Vny[i] /= len(aar)
                VV[w, i] /= len(aar)
            V = Vny
        if syklus < sykler - 1:
            V = V - V.min()  # bare forskjeller betyr noe; hindrer at tallene vokser
        VV_siste = VV.copy()
        VV[:] = 0.0
    return S, np.maximum(VV_siste, 0.0), grenser


def minstefylling(kvantil=0.0, utenom=None):
    """Kvantil av NVEs fyllingsgrad per uke (0–51) og område, over alle år unntatt «utenom»."""
    from kraftnorge.vannkraft import FYLLING_PROXY, nve_fylling
    f = nve_fylling()
    for o, p in FYLLING_PROXY.items():  # svenske områder: foreløpig et norsk område med lignende magasin
        f[o] = f[p]
    if utenom is not None:
        f = f[f.index.year != utenom]
    uke = np.minimum((f.index.dayofyear - 1) // 7, UKER - 1)
    return f.groupby(uke).quantile(kvantil).reindex(range(UKER)).interpolate().bfill().ffill()


def beregn_alle(d, pris, n_S=41, n_E=41, n_K=3, sykler=4, minfylling=None, respons=None, neste_aar=1.0):
    """Vannverdikurver for alle områder. pris: DataFrame med timepriser per område (8760).

    Returnerer dict område → (S, VV, klasse), der klasse[w] er tilsigsklassen uka før uke w
    i året som simuleres (fra d.tilsig_reg), slik at sonemodellen kan slå opp riktig kurve.
    minfylling: None, eller kvantil (f.eks. 0.0 = laveste) av NVEs historiske fylling per uke, som
    brukes som nedre grense for magasinet. Samlet magasin per område kan i praksis ikke tømmes helt
    (enkeltmagasiner, manøvreringsreglement, sikkerhetsmargin mot sen snøsmelting).
    """
    scen = tilsigsscenarier()
    uke = np.minimum((d.tid.dayofyear.values - 1) // 7, UKER - 1)
    tabeller = {}
    for o in d.omraader:
        # Turbinkapasitet for regulert kraft: effekt minus normalt uregulert tilsig den uka
        ureg_MW = np.repeat(scen[o]["ureg"].mean(axis=0) / 168, 168)
        ureg_MW = np.concatenate([ureg_MW, np.full(len(pris) - len(ureg_MW), ureg_MW[-1])])[:len(pris)]
        kap = d.effekt[o] - ureg_MW
        smin = None
        if minfylling is not None:
            smin = minstefylling(minfylling, utenom=d.tid[0].year)[o].values * d.magasin[o]
        S, VV, grenser = beregn(pris[o].values, kap, d.magasin[o], scen[o]["reg"], n_S, n_E, n_K, sykler, smin,
                                respons[o] if respons is not None else None,
                                neste_aar[o] if isinstance(neste_aar, dict) else neste_aar)
        # Tilsigsklassene i simuleringsåret (forrige ukes klasse gjelder i uke w)
        aaret = np.bincount(uke, weights=d.tilsig_reg[o].values, minlength=UKER)[None, :]
        K, _ = klasser(aaret, grenser)
        tabeller[o] = (S, VV, np.roll(K[0], 1))
    return tabeller


def oppslag(tabell, uke, fylling_MWh):
    """Vannverdi for en uke (0–51) og fylling (MWh) i året som simuleres."""
    S, VV, klasse = tabell
    w = min(uke, UKER - 1)
    return float(np.interp(fylling_MWh, S, VV[w, klasse[w]]))

"""Kraftsimulator for Norge – nettapp (Shiny for Python), første utkast.

For beslutningstakere på lavt nivå (f.eks. lokalpolitikere): hva skjer med strømprisen der du bor hvis det bygges ny
kraftproduksjon eller ny industri i Norge? Appen blar i forhåndsberegnede modellkjøringer
(verktoy/forhandsberegn.py), fordi modellen selv er for treg til å kjøre mens man venter.

Kjører lokalt med   shiny run apper/simulator/app.py
og i nettleseren (uten server) etter   python apper/bygg.py
"""

import json
import math
from html import escape
from pathlib import Path

import pandas as pd
from shiny import App, reactive, render, ui

# Lokalt ligger dataene i data/resultater/simulator/; i den ferdigbygde appen i data/ ved siden av app.py.
_her = Path(__file__).resolve().parent
DATA = _her / "data" if (_her / "data").exists() else _her.parent.parent / "data" / "resultater" / "simulator"

NOKKEL = ["scenario", "produksjon", "produksjon TWh", "industri", "industri TWh", "nytt nett"]
PRISER = ["pris NO1", "pris NO2", "pris NO3", "pris NO4", "pris NO5", "pris Norge", "pris kontinent"]


def slank(aar, uker):
    """Gir hver kombinasjon av valg et nummer (komb) og beholder bare kolonnene appen bruker i ukeseriene.
    Den bygde appen (apper/bygg.py) får dataene slik, så de blir mindre å laste ned og raskere å lese i nettleseren."""
    k = aar[NOKKEL].drop_duplicates().reset_index(drop=True).rename_axis("komb").reset_index()
    return aar.merge(k, on=NOKKEL), uker.merge(k, on=NOKKEL)[["komb", "værår", "uke", *PRISER]]


AAR = pd.read_csv(DATA / "aar.csv")
UKER = pd.read_csv(DATA / "uker.csv.gz")
if "komb" not in UKER:  # hele resultatfilene (lokalt)
    AAR, UKER = slank(AAR, UKER)
# Oppslag: valgene → kombinasjonens nummer → tabellene for den (i stedet for å filtrere hele tabellen ved hvert klikk)
KOMB = {(s, p, int(pt), i, int(it), n): k for k, s, p, pt, i, it, n in AAR[["komb", *NOKKEL]].drop_duplicates().itertuples(index=False)}
TABELL = {"aar": {k: d for k, d in AAR.groupby("komb")}, "uker": {k: d for k, d in UKER.groupby("komb")}}
TOM = {"aar": AAR.iloc[:0], "uker": UKER.iloc[:0]}
VALG = json.loads((DATA / "valg.json").read_text(encoding="utf-8"))
# Tilsig per værår (TWh); værårene vises fra tørrest til våtest
TILSIG = pd.Series({int(a): v for a, v in VALG.get("tilsig Norge TWh", {}).items()}, dtype=float)

KURS = 11.5  # NOK per EUR, fast
ORE = KURS / 10  # EUR/MWh → øre/kWh
TORT, VAATT = 1996, 2015

OMRAADER = {
    "Norge": "Hele Norge",
    "NO1": "Øst (NO1)",
    "NO2": "Sør (NO2)",
    "NO3": "Midt (NO3)",
    "NO4": "Nord (NO4)",
    "NO5": "Vest (NO5)",
}
STED = {"Norge": "i hele Norge", "NO1": "i Øst-Norge", "NO2": "i Sør-Norge", "NO3": "i Midt-Norge",
        "NO4": "i Nord-Norge", "NO5": "i Vest-Norge"}
SCENARIOER = {
    "lav": "Lave priser: mye fornybar kraft, ingen kriser",
    "normal": "Normale priser, som i 2023",
    "krise": "Krise: høye priser, som under energikrisen",
}
VAER = {"alle": "Alle værår (1991–2019)", "typisk": "Et typisk år", "tort": f"Et tørt år ({TORT})",
        "vaatt": f"Et vått år ({VAATT})"}

BLAA, GRAA, ROED = "#2a6f97", "#9a9893", "#c0392b"


def kolonne(omr):
    return "Norge (EUR/MWh)" if omr == "Norge" else omr


def ukekolonne(omr):
    return f"pris {omr}"


def velg(hva, scen, prod, prod_twh, ind, ind_twh, nett="nei"):
    """Tabellen («aar» eller «uker») for én kombinasjon av valg; tom hvis den ikke er beregnet."""
    k = KOMB.get((scen, prod, prod_twh, ind, ind_twh, nett))
    return TOM[hva] if k is None else TABELL[hva][k]


# ---- Figurer som SVG ----
# Figurene tegnes som SVG-tekst i stedet for med matplotlib: det er mye raskere i nettleseren (Python kjører der som
# WebAssembly, og matplotlib er tungt å kjøre ved hvert klikk), og appen blir mindre å laste ned.
B, ML, MR, MT, MB = 900, 58, 12, 30, 30  # bredde og marger (piksler i viewBox)
TEKST = "#52514e"


def _akse(maks):
    """Pen øvre grense og steg for y-aksen (ca. 5 streker)."""
    maks = max(maks, 1e-9)
    raa = maks / 5
    mag = 10 ** math.floor(math.log10(raa))
    steg = next(m * mag for m in (1, 2, 2.5, 5, 10) if raa <= m * mag)
    return math.ceil(maks / steg) * steg, steg


def _svg(h, innhold, tittel):
    return ui.HTML(f'<svg viewBox="0 0 {B} {h}" width="100%" role="img" aria-label="{escape(tittel)}" '
                   f'style="font-family:inherit;font-size:12px;display:block">{"".join(innhold)}</svg>')


def _ramme(h, ymaks, steg, ytekst, mb=MB):
    """Rutenett, y-akse med tall og aksetekst (mb: marg nederst). Returnerer (deler, y(v))."""
    y = lambda v: MT + (1 - v / ymaks) * (h - MT - mb)  # noqa: E731
    deler = []
    for i in range(int(round(ymaks / steg)) + 1):
        v = i * steg
        deler.append(f'<line x1="{ML}" x2="{B - MR}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="#e6e5e2"/>'
                     f'<text x="{ML - 6}" y="{y(v) + 4:.1f}" text-anchor="end" fill="{TEKST}">{v:g}</text>')
    deler.append(f'<text transform="translate(14 {(MT + h - mb) / 2:.0f}) rotate(-90)" text-anchor="middle" '
                 f'fill="{TEKST}">{escape(ytekst)}</text>')
    return deler, y


def _forklaring(elementer, x0=ML + 8, ypos=14):
    """Tegnforklaring på én linje øverst: (navn, farge, type) med type «linje», «stiplet» eller «boks»."""
    deler, x = [], x0
    for navn, farge, typ in elementer:
        if typ == "boks":
            deler.append(f'<rect x="{x}" y="{ypos - 8}" width="14" height="9" fill="{farge}"/>')
        else:
            strek = ' stroke-dasharray="5 4"' if typ == "stiplet" else ""
            deler.append(f'<line x1="{x}" x2="{x + 18}" y1="{ypos - 4}" y2="{ypos - 4}" stroke="{farge}" '
                         f'stroke-width="2.5"{strek}/>')
        deler.append(f'<text x="{x + 24}" y="{ypos}" fill="{TEKST}">{escape(navn)}</text>')
        x += 24 + 7 * len(navn) + 22
    return deler


def svg_ukepris(serier, baand, h=330, undertittel=""):
    """Ukespris gjennom året. serier: [(navn, verdier (52), farge, bredde, stiplet)]; baand: [(nedre, øvre, farge)]."""
    alle = [v for _, s, *_ in serier for v in s] + [v for lo, hi, _ in baand for v in hi]
    ymaks, steg = _akse(max(v for v in alle if v == v))
    deler, y = _ramme(h, ymaks, steg, "øre/kWh (ukesnitt)")
    x = lambda i: ML + i / 51 * (B - ML - MR)  # noqa: E731
    for uke, mnd in zip([0, 9, 17, 26, 35, 43], ["jan", "mar", "mai", "jul", "sep", "nov"]):
        deler.append(f'<text x="{x(uke):.1f}" y="{h - MB + 18}" text-anchor="middle" fill="{TEKST}">{mnd}</text>')
    for lo, hi, farge in baand:
        pkt = [f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(hi)] + \
              [f"{x(i):.1f},{y(v):.1f}" for i, v in reversed(list(enumerate(lo)))]
        deler.append(f'<polygon points="{" ".join(pkt)}" fill="{farge}" fill-opacity="0.15" stroke="none"/>')
    for navn, s, farge, bredde, stiplet in serier:
        pkt = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(s) if v == v)
        strek = ' stroke-dasharray="5 4"' if stiplet else ""
        deler.append(f'<polyline points="{pkt}" fill="none" stroke="{farge}" stroke-width="{bredde}"{strek} '
                     f'stroke-linejoin="round"><title>{escape(navn)}</title></polyline>')
    deler.append(f'<line x1="{ML}" x2="{B - MR}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{TEKST}"/>')
    deler += _forklaring([(n, f, "stiplet" if st else "linje") for n, _, f, _, st in serier])
    if undertittel:
        deler.append(f'<text x="{B - MR}" y="14" text-anchor="end" fill="{TEKST}" font-size="11">'
                     f'{escape(undertittel)}</text>')
    return _svg(h, deler, "Strømprisen gjennom året")


def svg_vaeraar(aar, serier, h=280, xtekst=""):
    """Søyler per værår. aar: liste med år; serier: [(navn, verdier, farge)] (én eller to)."""
    mb = MB + 14 if xtekst else MB
    ymaks, steg = _akse(max(v for _, s, _ in serier for v in s if v == v))
    deler, y = _ramme(h, ymaks, steg, "øre/kWh (årssnitt)", mb)
    n, m = len(aar), len(serier)
    gb = (B - ML - MR) / n
    sb = gb * (0.4 if m == 2 else 0.7)
    for j, (navn, s, farge) in enumerate(serier):
        for i, (a, v) in enumerate(zip(aar, s)):
            if v != v:
                continue
            x0 = ML + i * gb + (gb - m * sb) / 2 + j * sb
            deler.append(f'<rect x="{x0:.1f}" y="{y(v):.1f}" width="{sb:.1f}" height="{y(0) - y(v):.1f}" '
                         f'fill="{farge}"><title>{a}: {v:.0f} øre/kWh ({escape(navn.lower())})</title></rect>')
    for i, a in enumerate(aar):
        deler.append(f'<text x="{ML + (i + 0.5) * gb:.1f}" y="{h - mb + 14}" text-anchor="middle" fill="{TEKST}" '
                     f'font-size="10">{str(a)[2:]}</text>')
    deler.append(f'<line x1="{ML}" x2="{B - MR}" y1="{y(0):.1f}" y2="{y(0):.1f}" stroke="{TEKST}"/>')
    if xtekst:
        deler.append(f'<text x="{(ML + B - MR) / 2:.0f}" y="{h - 4}" text-anchor="middle" fill="{TEKST}" '
                     f'font-size="11">{escape(xtekst)}</text>')
    if m == 2:
        deler += _forklaring([(nv, f, "boks") for nv, _, f in serier])
    return _svg(h, deler, "Strømprisen i hvert værår")


def typisk_aar(tab, omr):
    """Værået med pris nærmest medianen uten utbygging."""
    p = tab.set_index("værår")[kolonne(omr)]
    return int((p - p.median()).abs().idxmin())


app_ui = ui.page_sidebar(
    ui.sidebar(
        ui.input_radio_buttons("scenario", "Prisene i Europa", SCENARIOER, selected="normal"),
        ui.tags.hr(),
        ui.input_radio_buttons("produksjon", "Ny kraftproduksjon i Norge",
                               {"ingen": "Ingen", "vind på land i nord": "Vindkraft på land i Midt- og Nord-Norge",
                                "havvind i sør": "Havvind i Sør-Norge",
                                "kjernekraft i Midt-Norge": "Kjernekraft i Midt-Norge",
                                "kjernekraft på Østlandet": "Kjernekraft på Østlandet"}),
        ui.input_radio_buttons("produksjon_twh", None, {"10": "10 TWh/år", "20": "20 TWh/år"}, inline=True),
        ui.input_radio_buttons("industri", "Ny industri i Norge",
                               {"ingen": "Ingen", "i nord": "I Midt- og Nord-Norge", "i sør": "I Øst- og Sør-Norge"}),
        ui.input_radio_buttons("industri_twh", None, {"10": "10 TWh/år", "20": "20 TWh/år"}, inline=True),
        ui.input_radio_buttons("nett", "Bygges det nytt strømnett samtidig?",
                               {"nei": "Nei, dagens nett", "ja": "Ja, sterkere nett mellom nord og sør, og nye kabler "
                                                                 "til utlandet for den nye kraften"}),
        ui.tags.hr(),
        ui.input_select("omraade", "Hvor bor du?", OMRAADER, selected="Norge"),
        ui.input_radio_buttons("vaer", "Været", VAER, selected="alle"),
        ui.tags.p("10 TWh er omtrent 7 % av forbruket i Norge, eller strømmen til ca. 600 000 boliger.",
                  style="color:#52514e;font-size:0.85em"),
        width=330,
    ),
    ui.output_ui("tall"),
    ui.card(ui.card_header("Strømprisen gjennom året"), ui.output_ui("figur_aar")),
    ui.card(ui.card_header("Strømprisen i hvert værår"), ui.output_ui("figur_vaeraar")),
    ui.card(ui.card_header("Hvorfor blir det slik?"), ui.output_ui("forklaring")),
    ui.tags.p(
        "Modellresultater, ikke prognoser. Prisene er engrospriser (uten nettleie, avgifter og påslag), regnet om med "
        f"{KURS:g} kr per euro. Grunnlag: NVE (FRAM), ENTSO-E og SSB. Første utkast.",
        style="color:#9a9893;font-size:0.8em"),
    title="Kraftsimulator for Norge: hva skjer med strømprisen?",
    fillable=False,
)


def server(input, output, session):
    @reactive.calc
    def valg():
        prod, ind = input.produksjon(), input.industri()
        return (input.scenario(), prod, 0 if prod == "ingen" else int(input.produksjon_twh()),
                ind, 0 if ind == "ingen" else int(input.industri_twh()), input.nett())

    @reactive.calc
    def aar_med():
        return velg("aar", *valg())

    @reactive.calc
    def aar_uten():
        return velg("aar", input.scenario(), "ingen", 0, "ingen", 0)

    @reactive.calc
    def utbygd():
        v = valg()
        return v[1] != "ingen" or v[3] != "ingen" or v[5] == "ja"

    @reactive.calc
    def vaeraar():
        """Værår som vises: None for alle, ellers ett år."""
        v = input.vaer()
        if v == "alle":
            return None
        if v == "tort":
            return TORT
        if v == "vaatt":
            return VAATT
        return typisk_aar(aar_uten(), input.omraade())

    def snitt(tab, omr):
        p = tab[kolonne(omr)]
        aar = vaeraar()
        return float(p.median() if aar is None else tab.set_index("værår").loc[aar, kolonne(omr)]) * ORE

    @render.ui
    def tall():
        med, uten = aar_med(), aar_uten()
        if med.empty:
            return ui.div(ui.tags.p("Denne kombinasjonen er ikke beregnet ennå.", style=f"color:{ROED}"))
        omr = input.omraade()
        p_med, p_uten = snitt(med, omr), snitt(uten, omr)
        endring = p_med - p_uten
        hvor = "hele Norge" if omr == "Norge" else OMRAADER[omr]
        aar = vaeraar()
        naar = "i et vanlig år (median over værårene)" if aar is None else f"i værået {aar}"
        kort = [ui.value_box(f"Strømpris, {hvor}", f"{p_med:.0f} øre/kWh", naar)]
        if utbygd():
            tegn = "+" if endring >= 0 else "−"
            kort.append(ui.value_box("Endring fra i dag", f"{tegn}{abs(endring):.0f} øre/kWh",
                                     f"{100 * endring / p_uten:+.0f} % (uten utbyggingen: {p_uten:.0f} øre/kWh)"))
        eks = med["Nettoeksport Norge (TWh)"]
        e = float(eks.median() if aar is None else med.set_index("værår").loc[aar, "Nettoeksport Norge (TWh)"])
        kort.append(ui.value_box("Norge eksporterer", f"{e:.0f} TWh", "netto i året"))
        return ui.layout_columns(*kort)

    @render.ui
    def figur_aar():
        k = ukekolonne(input.omraade())
        u_med = velg("uker", *valg())
        u_uten = velg("uker", input.scenario(), "ingen", 0, "ingen", 0)
        if u_med.empty:
            return ui.p("")
        aar = vaeraar()
        serier, baand = [], []
        for df, farge, navn, bredde in [(u_uten, GRAA, "Uten utbyggingen", 1.8), (u_med, BLAA, "Med utbyggingen", 2.6)]:
            if not utbygd() and farge == BLAA:
                continue
            if aar is None:
                q = df.groupby("uke")[k].quantile([0.1, 0.5, 0.9]).unstack() * ORE
                baand.append((q[0.1].tolist(), q[0.9].tolist(), farge))
                serier.append((navn, q[0.5].tolist(), farge, bredde, False))
            else:
                serier.append((navn, (df[df["værår"] == aar].set_index("uke")[k] * ORE).tolist(), farge, bredde, False))
        kont = u_uten.groupby("uke")["pris kontinent"].median() if aar is None else \
            u_uten[u_uten["værår"] == aar].set_index("uke")["pris kontinent"]
        serier.append(("Europa (Tyskland, Danmark …)", (kont * ORE).tolist(), GRAA, 1.2, True))
        return svg_ukepris(serier, baand, undertittel="Median over værårene; skyggen viser 8 av 10 år"
                           if aar is None else f"Værår {aar}")

    @render.ui
    def figur_vaeraar():
        k = kolonne(input.omraade())
        med, uten = aar_med(), aar_uten()
        if med.empty:
            return ui.p("")
        p_uten = uten.set_index("værår")[k] * ORE
        p_med = med.set_index("værår")[k] * ORE
        if not TILSIG.empty:
            p_uten = p_uten.reindex(TILSIG.reindex(p_uten.index).sort_values().index)
        serier = [("Uten utbyggingen", p_uten.tolist(), GRAA), ("Med utbyggingen", p_med.reindex(p_uten.index).tolist(), BLAA)] \
            if utbygd() else [("Pris", p_uten.tolist(), BLAA)]
        return svg_vaeraar(list(p_uten.index), serier,
                           xtekst="Værår, fra det tørreste (lite nedbør og snø) til det våteste" if not TILSIG.empty else "")

    @render.ui
    def forklaring():
        s, prod, pt, ind, it, nett = valg()
        med, uten = aar_med(), aar_uten()
        if med.empty:
            return ui.p("")
        tekst = []
        omr = input.omraade()
        p_nord = med[["NO3", "NO4"]].mean(axis=1).median() * ORE
        p_sor = med[["NO1", "NO2", "NO5"]].mean(axis=1).median() * ORE
        if s == "krise":
            tekst.append("Prisene i Europa er høye. Norge selger kraft til Europa, så prisene her blir også høye, men "
                         "lavere enn i Europa fordi vi har mye billig vannkraft.")
        elif s == "lav":
            tekst.append("Prisene i Europa er lave. Da blir prisene i Norge også lave.")
        else:
            tekst.append("Prisene i Norge følger prisene i Europa, men ligger lavere fordi vi har mye vannkraft.")
        if prod.startswith("kjernekraft"):
            sted = prod.removeprefix("kjernekraft ")
            gw = pt / 7.9  # ca. 90 % brukstid
            tekst.append(f"{pt} TWh kjernekraft {sted} er ca. {f'{gw:.1f}'.replace('.', ',')} GW (en stor reaktor er ca. 1–1,6 GW, en liten "
                         "modulær reaktor ca. 0,3 GW). Den produserer jevnt hele året, unntatt revisjon om sommeren, også når det er "
                         "lite vind og lite vann. "
                         + ("Med nytt nett og en ny kabel til utlandet kan overskuddet selges til Europa, og prisen "
                            "faller lite." if nett == "ja" else
                            "Overskuddet må selges, men kablene til utlandet og nettet mellom nord og sør er fulle i "
                            "mange timer. Da faller prisen, mest der kraften produseres."))
        elif prod != "ingen":
            sted = "i Midt- og Nord-Norge" if "nord" in prod else "i Sør-Norge"
            if nett == "ja":
                tekst.append(f"{pt} TWh ny vindkraft {sted} gir mer kraft enn vi bruker. Med nytt nett og en ny kabel "
                             "til utlandet kan overskuddet selges til Europa, og prisen faller lite.")
            else:
                tekst.append(f"{pt} TWh ny vindkraft {sted} gir mer kraft enn vi bruker. Overskuddet må selges, men "
                             "kablene til utlandet og nettet mellom nord og sør er fulle i mange timer. Da faller "
                             "prisen, mest der kraften produseres.")
        if ind != "ingen":
            sted = "i Midt- og Nord-Norge" if ind == "i nord" else "i Øst- og Sør-Norge"
            tekst.append(f"{it} TWh ny industri {sted} bruker mer strøm. Da blir det mindre å selge, og prisen stiger, "
                         + ("men nettet sprer økningen over hele landet." if nett == "ja"
                            else "mest der industrien ligger, fordi nettet bare kan frakte en del av kraften dit."))
        if prod != "ingen" or ind != "ingen":
            tekst.append(f"Prisen er nå ca. {p_nord:.0f} øre/kWh i Midt- og Nord-Norge og {p_sor:.0f} øre/kWh i Sør- "
                         "og Vest-Norge (median over værårene).")
        if prod != "ingen" or ind != "ingen":
            annen = velg("aar", s, prod, pt, ind, it, "nei" if nett == "ja" else "ja")
            if not annen.empty:
                p_annen = annen[kolonne(omr)].median() * ORE
                hvor = STED[omr]
                tekst.append(f"Nettet betyr mye: {'uten' if nett == 'ja' else 'med'} nytt nett ville prisen {hvor} "
                             f"vært ca. {p_annen:.0f} øre/kWh i et vanlig år, mot {med[kolonne(omr)].median() * ORE:.0f} "
                             f"{'med' if nett == 'ja' else 'uten'}.")
        p = med.set_index("værår")[kolonne(omr)] * ORE
        tekst.append(f"Været betyr mye: i et tørt år som {TORT} blir prisen {p[TORT]:.0f} øre/kWh, i et vått år som "
                     f"{VAATT} {p[VAATT]:.0f} øre/kWh. I tørre år er det lite vann i magasinene, og vannet blir "
                     "mer verdt.")
        return ui.div(*[ui.p(t) for t in tekst])


app = App(app_ui, server)

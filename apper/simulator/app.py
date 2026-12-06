"""Kraftsimulator for Norge – nettapp (Shiny for Python), første utkast.

For beslutningstakere på lavt nivå (f.eks. lokalpolitikere): hva skjer med strømprisen der du bor hvis det bygges ny
kraftproduksjon eller ny industri i Norge? Appen blar i forhåndsberegnede modellkjøringer
(verktoy/forhandsberegn.py), fordi modellen selv er for treg til å kjøre mens man venter.

Kjører lokalt med   shiny run apper/simulator/app.py
og i nettleseren (uten server) etter   python apper/bygg.py
"""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from shiny import App, reactive, render, ui  # noqa: E402

# Lokalt ligger dataene i data/resultater/simulator/; i den ferdigbygde appen i data/ ved siden av app.py.
_her = Path(__file__).resolve().parent
DATA = _her / "data" if (_her / "data").exists() else _her.parent.parent / "data" / "resultater" / "simulator"

AAR = pd.read_csv(DATA / "aar.csv")
UKER = pd.read_csv(DATA / "uker.csv.gz")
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


def velg(df, scen, prod, prod_twh, ind, ind_twh, nett="nei"):
    return df[(df["scenario"] == scen) & (df["produksjon"] == prod) & (df["produksjon TWh"] == prod_twh)
              & (df["industri"] == ind) & (df["industri TWh"] == ind_twh) & (df["nytt nett"] == nett)]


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
                                "havvind i sør": "Havvind i Sør-Norge"}),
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
    ui.card(ui.card_header("Strømprisen gjennom året"), ui.output_plot("figur_aar", height="340px")),
    ui.card(ui.card_header("Strømprisen i hvert værår"), ui.output_plot("figur_vaeraar", height="260px")),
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
        return velg(AAR, *valg())

    @reactive.calc
    def aar_uten():
        return velg(AAR, input.scenario(), "ingen", 0, "ingen", 0)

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

    @render.plot
    def figur_aar():
        omr = input.omraade()
        k = ukekolonne(omr)
        fig, ax = plt.subplots(figsize=(10, 3.4))
        u_med = velg(UKER, *valg())
        u_uten = velg(UKER, input.scenario(), "ingen", 0, "ingen", 0)
        if u_med.empty:
            return fig
        aar = vaeraar()
        uke = range(52)
        for df, farge, navn, bredde in [(u_uten, GRAA, "Uten utbyggingen", 1.6), (u_med, BLAA, "Med utbyggingen", 2.4)]:
            if not utbygd() and farge == BLAA:
                continue
            if aar is None:
                q = df.groupby("uke")[k].quantile([0.1, 0.5, 0.9]).unstack() * ORE
                ax.fill_between(uke, q[0.1], q[0.9], color=farge, alpha=0.15, lw=0)
                ax.plot(uke, q[0.5], color=farge, lw=bredde, label=navn)
            else:
                s = df[df["værår"] == aar].set_index("uke")[k] * ORE
                ax.plot(s.index, s.values, color=farge, lw=bredde, label=navn)
        kont = u_uten.groupby("uke")["pris kontinent"].median() if aar is None else \
            u_uten[u_uten["værår"] == aar].set_index("uke")["pris kontinent"]
        ax.plot(kont.index, kont.values * ORE, color=GRAA, ls="--", lw=1, label="Europa (Tyskland, Danmark …)")
        ax.set_xticks([0, 9, 17, 26, 35, 43], ["jan", "mar", "mai", "jul", "sep", "nov"])
        ax.set_ylabel("øre/kWh (ukesnitt)")
        ax.set_ylim(bottom=0)
        ax.spines[["top", "right"]].set_visible(False)
        ax.legend(frameon=False, fontsize=8, ncol=3, loc="upper center")
        if aar is None:
            ax.set_title("Median over værårene; skyggen viser 8 av 10 år", fontsize=9, loc="left", color="#52514e")
        fig.tight_layout()
        return fig

    @render.plot
    def figur_vaeraar():
        omr = input.omraade()
        k = kolonne(omr)
        med, uten = aar_med(), aar_uten()
        fig, ax = plt.subplots(figsize=(10, 2.6))
        if med.empty:
            return fig
        p_uten = uten.set_index("værår")[k] * ORE
        p_med = med.set_index("værår")[k] * ORE
        if not TILSIG.empty:
            p_uten = p_uten.reindex(TILSIG.reindex(p_uten.index).sort_values().index)
        x = range(len(p_uten))
        if utbygd():
            ax.bar([i - 0.2 for i in x], p_uten.values, 0.4, color=GRAA, label="Uten utbyggingen")
            ax.bar([i + 0.2 for i in x], p_med.reindex(p_uten.index).values, 0.4, color=BLAA, label="Med utbyggingen")
            ax.legend(frameon=False, fontsize=8)
        else:
            ax.bar(x, p_uten.values, 0.7, color=BLAA)
        ax.set_xticks(list(x), [str(a)[2:] for a in p_uten.index], fontsize=7)
        if not TILSIG.empty:
            ax.set_xlabel("Værår, fra det tørreste (lite nedbør og snø) til det våteste", fontsize=8, color="#52514e")
        ax.set_ylabel("øre/kWh (årssnitt)")
        ax.spines[["top", "right"]].set_visible(False)
        fig.tight_layout()
        return fig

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
        if prod != "ingen":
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
            annen = velg(AAR, s, prod, pt, ind, it, "nei" if nett == "ja" else "ja")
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

"""Figur: regulerbart og uregulert tilsig per prisområde gjennom året (snitt 1991–2020, TWh per måned)."""
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd

ROT = Path(__file__).resolve().parent.parent
dag = pd.read_csv(ROT / "data/vannkraft/tilsig_GWh_per_dag_regulerbart_uregulert.csv", index_col=0, parse_dates=True)
dag = dag.loc["1991":"2020"]
mnd = dag.groupby(dag.index.month).sum() / 30 / 1000  # TWh per måned, snittår

fig, akser = plt.subplots(1, 5, figsize=(15, 3.4), sharey=True)
navn = "JFMAMJJASOND"
for ax, o in zip(akser, ["NO1", "NO2", "NO3", "NO4", "NO5"]):
    ax.bar(range(12), mnd[f"{o}_regulerbart"], color="#2a6f97", label="Regulerbart")
    ax.bar(range(12), mnd[f"{o}_uregulert"], bottom=mnd[f"{o}_regulerbart"], color="#9ecae1", label="Uregulert")
    ax.set_title(o)
    ax.set_xticks(range(12), list(navn))
    ax.spines[["top", "right"]].set_visible(False)
akser[0].set_ylabel("TWh per måned")
akser[0].legend(frameon=False, loc="upper left")
fig.suptitle("Tilsig gjennom året, snitt 1991–2020 (FRAM-datasettet, magasin ≥ 5 % av årstilsig regnes som regulerende)", fontsize=10)
fig.tight_layout()
fig.savefig(ROT / "notater/figurer/tilsig_sesong.png", dpi=130)

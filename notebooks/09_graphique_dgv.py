"""Graphique : full revaluation contre approximations delta et delta-gamma-vega."""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from riskengine.config import load_config
from riskengine.portfolio.book import option_positions
from riskengine.risk.sensitivities import book_sensitivities, option_book_value

DATE = pd.Timestamp("2020-03-02")
BETA_VOL = 1.0  # -10 % sur l'indice -> +10 points de vol

cfg = load_config("config/portfolio.yaml")
data = pd.read_parquet("data/processed/market_data.parquet")
pos = option_positions(cfg, data)
mult, surf = cfg["options"]["multiplier"], cfg["vol_surface"]
pos_jour = pos[pos["date"] == DATE]
S, v, r, q = data.loc[DATE, ["index_level", "atm_vol", "rate", "div_yield"]]
sens = book_sensitivities(pos, data, DATE, mult, surf)

chocs = np.linspace(-0.30, 0.20, 51)
full, dgv, delta = [], [], []
for c in chocs:
    dS, dvol = c * S, max(-BETA_VOL * c, -v + 0.05)
    full.append(option_book_value(pos_jour, DATE, S + dS, v + dvol, r, q, mult, surf)
                - sens["valeur"])
    delta.append(sens["delta"] * dS)
    dgv.append(delta[-1] + 0.5 * sens["gamma"] * dS**2 + sens["vega"] * dvol)

# Palette validée (bleu, orange, aqua) ; le texte reste en encre neutre
ENCRE, ENCRE_2, GRILLE = "#191919", "#666666", "#e6e6e6"
series = [
    ("Full revaluation", full, "#257de0", "-"),
    ("Delta-gamma-vega", dgv, "#f47230", "--"),
    ("Delta seul", delta, "#00b894", ":"),
]

fig, ax = plt.subplots(figsize=(9, 5.5), dpi=150)
x = chocs * 100
for nom, y, couleur, style in series:
    y_k = np.array(y) / 1000
    ax.plot(x, y_k, color=couleur, linestyle=style, linewidth=2, label=nom)
    ax.annotate(nom, (x[0], y_k[0]), xytext=(-8, 0), textcoords="offset points",
                color=ENCRE, fontsize=9, va="center", ha="right")

ax.set_xlim(-42, 22)
ax.axhline(0, color=ENCRE_2, linewidth=0.8)
ax.axvline(0, color=GRILLE, linewidth=0.8)
ax.grid(axis="y", color=GRILLE, linewidth=0.8)
for cote in ("top", "right"):
    ax.spines[cote].set_visible(False)
for cote in ("left", "bottom"):
    ax.spines[cote].set_color(GRILLE)
ax.tick_params(colors=ENCRE_2, labelsize=9)
ax.set_xlabel("Choc sur l'Euro Stoxx 50 (%), avec +1 point de vol par -1 %", color=ENCRE_2)
ax.set_ylabel("P&L du book d'options (milliers d'EUR)", color=ENCRE_2)
ax.set_title(f"Book vendeur de vol au {DATE:%d/%m/%Y} : le delta-gamma-vega décroche "
             "sur les gros chocs", color=ENCRE, fontsize=11, loc="left")
ax.legend(frameon=False, fontsize=9, labelcolor=ENCRE, loc="lower right")

erreur = (np.array(dgv) - np.array(full))[0] / abs(full[0])
fig.tight_layout(rect=(0, 0.04, 1, 1))
fig.text(0.01, 0.01, f"À -30 % : erreur du DGV de {erreur:+.0%} par rapport à la full revaluation. "
         "Surface de vol paramétrique (skew + structure par terme).", color=ENCRE_2, fontsize=8)
Path("figures").mkdir(exist_ok=True)
fig.savefig("figures/full_reval_vs_dgv.png", facecolor="white")
print("Enregistré : figures/full_reval_vs_dgv.png")
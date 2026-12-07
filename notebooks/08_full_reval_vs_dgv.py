"""Full revaluation contre approximation delta-gamma-vega, sur une grille de chocs."""

import numpy as np
import pandas as pd

from riskengine.config import load_config
from riskengine.portfolio.book import option_positions
from riskengine.risk.sensitivities import book_sensitivities, option_book_value

DATE = pd.Timestamp("2020-03-02")   # dernier roll avant le krach
BETA_VOL = 1.0                      # choc de vol lié au spot : -10 % sur l'indice -> +10 points de vol

cfg = load_config("config/portfolio.yaml")
data = pd.read_parquet("data/processed/market_data.parquet")
pos = option_positions(cfg, data)
mult, surf = cfg["options"]["multiplier"], cfg["vol_surface"]

pos_jour = pos[pos["date"] == DATE]
S, v, r, q = data.loc[DATE, ["index_level", "atm_vol", "rate", "div_yield"]]
sens = book_sensitivities(pos, data, DATE, mult, surf)

lignes = []
for choc in [-0.30, -0.20, -0.10, -0.05, 0.0, 0.05, 0.10, 0.20]:
    dS = choc * S
    dvol = max(-BETA_VOL * choc, -v + 0.05)    # la vol monte quand l'indice baisse
    full = option_book_value(pos_jour, DATE, S + dS, v + dvol, r, q, mult, surf) - sens["valeur"]
    delta = sens["delta"] * dS
    gamma = 0.5 * sens["gamma"] * dS**2
    vega = sens["vega"] * dvol
    lignes.append({"choc_indice": choc, "choc_vol_pts": 100 * dvol, "full_reval": full,
                   "delta": delta, "delta_gamma": delta + gamma,
                   "delta_gamma_vega": delta + gamma + vega})

table = pd.DataFrame(lignes).set_index("choc_indice")
table["erreur_dgv"] = table["delta_gamma_vega"] - table["full_reval"]
print(f"Book d'options au {DATE.date()} : indice {S:.0f}, vol ATM {v:.1%}")
print(table.round(0).to_string())
print()
print("Erreur max de l'approximation DGV :", f"{np.abs(table['erreur_dgv']).max():,.0f} EUR")
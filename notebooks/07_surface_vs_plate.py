"""Risque de modèle : P&L de mars 2020 avec vol plate contre surface de vol."""

import pandas as pd

from riskengine.config import load_config
from riskengine.portfolio.book import option_positions
from riskengine.portfolio.pnl import daily_pnl

cfg = load_config("config/portfolio.yaml")
data = pd.read_parquet("data/processed/market_data.parquet")
pos = option_positions(cfg, data)

plate = daily_pnl(cfg, data, pos)
surface = daily_pnl(cfg, data, pos, surface=cfg["vol_surface"])

options = [p["id"] for p in cfg["options"]["positions"]]
comparaison = pd.DataFrame({
    "vol_plate": plate.loc["2020-03", options].sum(),
    "surface": surface.loc["2020-03", options].sum(),
})
comparaison.loc["TOTAL options"] = comparaison.sum()
comparaison["ecart"] = comparaison["surface"] - comparaison["vol_plate"]
print("P&L des options en mars 2020 (EUR)")
print(comparaison.round(0))
print()
print(f"Écart-type du P&L total : plate {plate['total'].std():,.0f} | surface {surface['total'].std():,.0f}")
print(f"Pire jour : plate {plate['total'].min():,.0f} | surface {surface['total'].min():,.0f}")
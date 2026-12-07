"""Valorisation quotidienne du book et P&L jour par jour."""

import numpy as np
import pandas as pd

from riskengine.pricing.black_scholes import price
from riskengine.pricing.vol_surface import surface_vol

MARCHE = ["index_level", "atm_vol", "rate", "div_yield"]


def option_values(pos: pd.DataFrame, data: pd.DataFrame, multiplier: float,
                  horizon: int = 0, surface: dict | None = None) -> pd.DataFrame:
    """Valeur en EUR des options détenues à t, valorisées avec le marché de t + horizon.

    horizon=0 : valeur du book au jour t.
    horizon=1 : valeur du même book (positions figées) au jour de cotation suivant.
    surface : paramètres de la surface de vol (None = vol ATM plate pour tous les strikes).
    Renvoie un tableau : une ligne par date t, une colonne par option.
    """
    dates = pd.Series(data.index, index=data.index).shift(-horizon)
    marche = data[MARCHE].shift(-horizon)

    m = marche.reindex(pos["date"]).to_numpy()
    date_valo = dates.reindex(pos["date"]).to_numpy()
    T = (pos["expiry"].to_numpy() - date_valo) / np.timedelta64(365, "D")

    S, K, r, q = m[:, 0], pos["strike"].to_numpy(), m[:, 2], m[:, 3]
    sigma = m[:, 1] if surface is None else surface_vol(m[:, 1], S, K, T, r, q, **surface)

    prix = price(S=S, K=K, T=T, r=r, sigma=sigma, q=q, option=pos["type"].to_numpy())
    valeur = prix * pos["contracts"].to_numpy() * multiplier

    table = pd.DataFrame({"date": pos["date"], "id": pos["id"], "valeur": valeur})
    return table.pivot(index="date", columns="id", values="valeur")


def daily_pnl(cfg: dict, data: pd.DataFrame, pos: pd.DataFrame,
              surface: dict | None = None) -> pd.DataFrame:
    """P&L de t à t+1 du portefeuille détenu à t, par ligne et au total (en EUR)."""
    multiplicateur = cfg["options"]["multiplier"]
    pnl_options = (option_values(pos, data, multiplicateur, horizon=1, surface=surface)
                   - option_values(pos, data, multiplicateur, horizon=0, surface=surface))

    tickers = [e["ticker"] for e in cfg["equities"]]
    notionnels = pd.Series({e["ticker"]: e["notional_eur"] for e in cfg["equities"]})
    rendements = data[tickers].shift(-1) / data[tickers] - 1
    pnl_actions = rendements * notionnels

    pnl = pd.concat([pnl_actions, pnl_options], axis=1)
    pnl["total"] = pnl.sum(axis=1)
    return pnl.iloc[:-1]  # le dernier jour n'a pas de lendemain
"""Sensibilités du book d'options par revalorisation (bump and reprice)."""

import numpy as np
import pandas as pd

from riskengine.pricing.black_scholes import price
from riskengine.pricing.vol_surface import surface_vol


def option_book_value(pos_jour: pd.DataFrame, date, S, atm_vol, r, q,
                      multiplier: float, surface: dict | None = None) -> float:
    """Valeur en EUR des options détenues un jour donné, pour un marché (éventuellement choqué)."""
    T = ((pos_jour["expiry"] - pd.Timestamp(date)) / pd.Timedelta(days=365)).to_numpy()
    K = pos_jour["strike"].to_numpy()
    sigma = atm_vol if surface is None else surface_vol(atm_vol, S, K, T, r, q, **surface)
    prix = price(S, K, T, r, sigma, q, option=pos_jour["type"].to_numpy())
    return float(np.sum(prix * pos_jour["contracts"].to_numpy() * multiplier))


def book_sensitivities(pos: pd.DataFrame, data: pd.DataFrame, date, multiplier: float,
                       surface: dict | None = None, h_s: float = 0.01,
                       h_v: float = 0.01) -> dict:
    """Delta, gamma et vega du book d'options à une date, par différences finies.

    Renvoie aussi les sensibilités en EUR, lisibles directement :
    - delta_1pct : P&L pour +1 % sur l'indice (effet linéaire) ;
    - gamma_1pct : terme de convexité pour un mouvement de 1 %, 1/2 Γ (ΔS)² ;
    - vega_1pt   : P&L pour +1 point de vol ATM.
    """
    date = pd.Timestamp(date)
    pos_jour = pos[pos["date"] == date]
    S, v, r, q = data.loc[date, ["index_level", "atm_vol", "rate", "div_yield"]]

    def valeur(S_, v_):
        return option_book_value(pos_jour, date, S_, v_, r, q, multiplier, surface)

    v0 = valeur(S, v)
    haut, bas = valeur(S * (1 + h_s), v), valeur(S * (1 - h_s), v)
    delta = (haut - bas) / (2 * h_s * S)
    gamma = (haut - 2 * v0 + bas) / (h_s * S) ** 2
    vega = (valeur(S, v + h_v) - valeur(S, v - h_v)) / (2 * h_v)

    return {
        "valeur": v0, "delta": delta, "gamma": gamma, "vega": vega,
        "delta_1pct": delta * S * 0.01,
        "gamma_1pct": 0.5 * gamma * (0.01 * S) ** 2,
        "vega_1pt": vega * 0.01,
    }
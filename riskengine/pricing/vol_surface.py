"""Surface de volatilité paramétrique : structure par terme + skew.

On ne dispose que d'une vol ATM à 30 jours (VSTOXX ou proxy). La surface en déduit
une vol pour chaque (strike, maturité) :

    sigma_atm(T)  = sigma_lt + (sigma_30j - sigma_lt) * exp(-kappa * (T - 30/365))
    sigma(K, T)   = sigma_atm(T) - skew * ln(K / F) / sqrt(T)

- structure par terme : les maturités longues reviennent vers une vol de long terme
  sigma_lt, à la vitesse kappa (en crise, la vol 6 mois monte moins que la vol 1 mois) ;
- skew : un strike sous le forward F = S e^{(r-q)T} a une vol plus élevée ;
  la division par sqrt(T) rend le skew plus marqué sur les maturités courtes.
"""

import numpy as np

T_REF = 30 / 365  # maturité de la vol ATM observée (VSTOXX : 30 jours)


def atm_term_structure(atm_30j, T, sigma_lt, kappa):
    """Vol ATM à la maturité T, à partir de la vol ATM 30 jours."""
    T = np.maximum(np.asarray(T, dtype=float), 1e-10)
    return sigma_lt + (atm_30j - sigma_lt) * np.exp(-kappa * (T - T_REF))


def surface_vol(atm_30j, S, K, T, r, q, sigma_lt=0.22, kappa=1.5, skew=0.10,
                vol_min=0.05):
    """Vol implicite paramétrique pour un strike K et une maturité T (en années)."""
    T = np.maximum(np.asarray(T, dtype=float), 1e-10)
    forward = S * np.exp((r - q) * T)
    atm = atm_term_structure(atm_30j, T, sigma_lt, kappa)
    vol = atm - skew * np.log(K / forward) / np.sqrt(T)
    return np.maximum(vol, vol_min)
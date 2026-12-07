"""Tests de la surface de volatilité paramétrique."""

import numpy as np
import pytest

from riskengine.pricing.vol_surface import T_REF, surface_vol

PARAMS = {"sigma_lt": 0.22, "kappa": 1.5, "skew": 0.10}


def test_atm_30j_retrouve_la_vol_observee():
    forward_strike = 100 * np.exp((0.02 - 0.03) * T_REF)  # K = F : à la monnaie forward
    vol = surface_vol(0.35, 100, forward_strike, T_REF, 0.02, 0.03, **PARAMS)
    assert vol == pytest.approx(0.35)


def test_skew_put_plus_cher_que_call():
    vols = surface_vol(0.20, 100, np.array([90.0, 100.0, 110.0]), 0.25, 0.0, 0.0, **PARAMS)
    assert vols[0] > vols[1] > vols[2]


def test_structure_par_terme_en_crise():
    # vol courte à 60 % : la vol 6 mois doit être plus basse, mais au-dessus du long terme
    T = np.array([T_REF, 0.5, 1.0])
    vols = surface_vol(0.60, 100, 100 * np.exp(0.0 * T), T, 0.0, 0.0, **PARAMS)
    assert vols[0] > vols[1] > vols[2] > PARAMS["sigma_lt"]


def test_vol_plancher():
    vol = surface_vol(0.06, 100, 300, 0.05, 0.0, 0.0, **PARAMS)
    assert vol == pytest.approx(0.05)
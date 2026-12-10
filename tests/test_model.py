"""Quant model: z-scores, 1/N combination, Platt scaling, sign gate, Brier, probability bounds."""
import numpy as np
import pandas as pd
import pytest

from desk import config as C
from desk.quant.model import (
    Calibration,
    QuantEngine,
    _fast_scores,
    brier,
    combine,
    combine_z,
    fit_platt,
    gate_signals,
    signed_z,
    zscore,
)


def test_zscore_edge_cases():
    assert (zscore(pd.Series([2.0, 2.0, 2.0])) == 0).all()               # constant column -> zeros
    z = zscore(pd.Series([1.0, np.nan, 3.0]))
    assert np.isnan(z.iloc[1]) and np.isclose(z.iloc[0], -z.iloc[2])
    assert zscore(pd.Series(np.r_[np.zeros(99), 1e6])).max() <= 3       # clipped at 3


def test_combine_is_equal_weight_and_halves_loser_momentum():
    sig = pd.DataFrame({"mom_6m": [1.0, -1.0], "idio_vol": [0.0, 0.0]}, index=["X", "Y"])
    score, contrib = combine(sig)
    z = zscore(sig["mom_6m"])
    assert np.isclose(contrib.loc["X", "mom_6m"] * 2, z["X"])            # n = 2 signals
    assert np.isclose(contrib.loc["Y", "mom_6m"] * 2, z["Y"] * C.LOSER_MOMENTUM_WEIGHT)
    assert np.isclose(score["X"], contrib.loc["X"].sum())


def test_negative_sign_signals_are_flipped():
    sig = pd.DataFrame({"idio_vol": [0.01, 0.05]}, index=["calm", "jumpy"])
    score, _ = combine(sig)
    assert score["calm"] > score["jumpy"]


def test_fast_scores_match_pandas_version(tiny):
    eng = QuantEngine(tiny)
    sig, _ = eng.signals_at(tiny.close.index[350])
    z = signed_z(sig)
    active = {"mom_6m", "near_high", "sue", "idio_vol"}
    fast = _fast_scores(z.to_numpy(), list(z.columns), active)
    np.testing.assert_allclose(fast, combine_z(z, active)[0].to_numpy())


def test_fit_platt_recovers_a_known_slope():
    rng = np.random.default_rng(1)
    x = rng.normal(size=20000)
    y = (rng.uniform(size=x.size) < 1 / (1 + np.exp(-(1.5 * x - 0.3)))).astype(float)
    a, b = fit_platt(x, y, l2=0)
    assert abs(a - 1.5) < 0.1 and abs(b + 0.3) < 0.1


def test_brier_known_values():
    assert brier([0.5, 0.5], [0, 1]) == 0.25
    assert brier([1, 0], [1, 0]) == 0.0
    assert np.isclose(brier([0.7], [0]), 0.49)


def test_gate_drops_a_reliably_wrong_signal_only():
    assert "bad" not in gate_signals({"bad": [-0.2, -0.25, -0.15, -0.3]})
    assert "noisy" in gate_signals({"noisy": [-0.2, 0.3, -0.1, 0.2]})
    assert "young" in gate_signals({"young": [-0.3, -0.3]})               # too few dates to judge
    assert "nan" in gate_signals({"nan": [np.nan, np.nan, np.nan]})


@pytest.mark.parametrize("seed", range(5))
def test_probabilities_always_inside_the_safety_band(seed):
    rng = np.random.default_rng(seed)
    cal = Calibration(a=rng.uniform(-20, 20), b=rng.uniform(-5, 5), lam=rng.uniform(0, 1))
    p = cal.apply(pd.Series(rng.normal(0, 10, 100)))
    assert p.between(C.PROB_FLOOR, C.PROB_CEIL).all()


def test_fit_and_forecast_on_tiny(tiny):
    eng = QuantEngine(tiny)
    report = eng.fit()
    assert 0 <= report.brier_model <= 0.3 and 0 <= report.lam <= 1
    f, _ = eng.forecast()
    assert list(f.columns[:4]) == ["company_id", "sector", "score", "p_quant"]
    assert f["p_quant"].between(C.PROB_FLOOR, C.PROB_CEIL).all()
    assert len(f) == 6


def test_signals_are_memoised(tiny):
    eng = QuantEngine(tiny)
    d = tiny.close.index[300]
    assert eng.signals_at(d)[0] is eng.signals_at(d)[0]


def test_mock_backtest_beats_coin_flip(result):
    bt = result.backtest
    assert bt["brier_model"] <= 0.25 and bt["n_forecasts"] > 1000
    p = result.forecasts["p_final"]
    assert p.between(C.PROB_FLOOR, C.PROB_CEIL).all()
    assert (p.sub(result.forecasts["p_quant"]).abs() <= C.MAX_EVENT_ADJUSTMENT + 1e-9).all()


def test_rbi_effect_is_one_rule_for_backtest_and_forecast(tiny):
    """The RBI event effect is never part of the calibrated score, and forecast() publishes exactly the
    probability the backtest path (probabilities) produces, effect included."""
    eng = QuantEngine(tiny)
    eng.fit()
    assert "macro" not in (eng.active or set())
    at = tiny.as_of
    out, _ = eng.forecast(at)
    p, _, _ = eng.probabilities(at)
    assert np.allclose(out.set_index("company_id")["p_quant"], p.round(4).reindex(out["company_id"]))
    assert (out["macro_effect"].abs() <= C.MAX_MACRO_ADJUSTMENT + 1e-9).all()


def test_points_is_singular_for_one():
    from desk.explain.i18n import points
    assert points(0.01) == "+1 percentage point" and points(-0.01) == "-1 percentage point"
    assert points(0.03) == "+3 percentage points"

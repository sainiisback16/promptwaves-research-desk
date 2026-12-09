"""Calibrators and forecast scoring: Venn-Abers validity properties, isotonic monotonicity,
proper scoring rules, Murphy decomposition, Diebold-Mariano sign."""
import numpy as np
import pytest

from desk.quant import scoring as S
from desk.quant.calibration import fit_calibrator, venn_abers_interval


@pytest.fixture
def sample():
    rng = np.random.default_rng(0)
    s = rng.normal(size=600)
    y = (rng.uniform(size=600) < 1 / (1 + np.exp(-1.5 * s))).astype(float)
    return s, y


@pytest.mark.parametrize("method", ["platt", "isotonic", "venn_abers"])
def test_calibrators_are_monotone_probabilities(sample, method):
    s, y = sample
    f = fit_calibrator(method, s, y)
    grid = np.linspace(-3, 3, 41)
    p = f(grid)
    assert ((p >= 0) & (p <= 1)).all()
    assert (np.diff(p) >= -1e-9).all()
    assert p[-1] - p[0] > 0.5  # learned the strong slope


def test_venn_abers_interval_brackets_and_shrinks_with_data(sample):
    s, y = sample
    p0, p1 = venn_abers_interval(s, y, np.array([-1.0, 0.0, 1.0]))
    assert (p0 <= p1 + 1e-12).all()
    q0, q1 = venn_abers_interval(s[:60], y[:60], np.array([0.0]))
    assert (p1 - p0)[1] < (q1 - q0)[0]  # more calibration data -> narrower interval


def test_unknown_calibrator_is_rejected(sample):
    with pytest.raises(ValueError):
        fit_calibrator("magic", *sample)


def test_scoring_rules_and_murphy_identity():
    rng = np.random.default_rng(1)
    p = np.round(rng.uniform(0.2, 0.8, 2000), 1)  # few distinct values -> identity is exact
    y = (rng.uniform(size=2000) < p).astype(float)
    m = S.murphy(p, y)
    assert abs(m["reliability"] - m["resolution"] + m["uncertainty"] - S.brier(p, y)) < 1e-3
    assert S.brier(np.full(10, 0.5), np.ones(10)) == 0.25
    assert S.log_loss(np.full(4, 0.5), np.array([0, 1, 0, 1])) == pytest.approx(np.log(2))
    assert S.ece(y, y) == 0.0
    assert S.brier_skill(y, y, np.full_like(y, 0.5)) == 1.0
    with pytest.raises(ValueError):
        S.brier([0.5], [1, 0])


def test_diebold_mariano_prefers_the_better_forecaster():
    rng = np.random.default_rng(2)
    y = rng.integers(0, 2, 1000).astype(float)
    good = np.clip(y * 0.6 + 0.2 + rng.normal(0, 0.05, 1000), 0, 1)
    bad = np.full(1000, 0.5)
    g = np.repeat(np.arange(50), 20)
    res = S.diebold_mariano((good - y) ** 2, (bad - y) ** 2, g)
    assert res["t_stat"] < -5 and res["clusters"] == 50

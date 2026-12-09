"""Performance statistics for the paper portfolio, with the overfitting corrections from
Bailey & Lopez de Prado.

    sharpe            mean / sd of period returns, annualised by sqrt(periods per year)
    max_drawdown      largest peak-to-trough fall of the compounded curve
    cvar              expected loss in the worst alpha tail (Rockafellar & Uryasev 2000)
    psr               Probabilistic Sharpe Ratio: P(true Sharpe > benchmark), corrected for
                      sample length, skewness and kurtosis (Bailey & Lopez de Prado 2012)
    deflated_sharpe   PSR against the Sharpe you would expect from the best of N tries
                      under no skill (Bailey & Lopez de Prado 2014)

Standard library only (statistics.NormalDist), so no SciPy dependency here.
"""
from __future__ import annotations

from statistics import NormalDist

import numpy as np

EULER_GAMMA = 0.5772156649015329
_N = NormalDist()


def sharpe(x, periods_per_year: float) -> float:
    x = np.asarray(x, float)
    sd = x.std(ddof=1) if len(x) > 1 else 0.0
    return float(x.mean() / sd * np.sqrt(periods_per_year)) if sd > 0 else 0.0


def max_drawdown(x) -> float:
    curve = np.cumprod(1 + np.asarray(x, float))
    if not len(curve):
        return 0.0
    peak = np.maximum.accumulate(np.concatenate([[1.0], curve]))[1:]
    return float((1 - curve / peak).max())


def cvar(x, alpha: float = 0.95) -> float:
    """Average loss (as a positive number) in the worst (1 - alpha) share of periods."""
    x = np.sort(np.asarray(x, float))
    k = max(1, int(np.ceil((1 - alpha) * len(x))))
    return float(-x[:k].mean()) if len(x) else 0.0


def _moments(x: np.ndarray) -> tuple[float, float]:
    sd = x.std()
    if sd == 0:
        return 0.0, 3.0
    z = (x - x.mean()) / sd
    return float(np.mean(z ** 3)), float(np.mean(z ** 4))


def psr(x, sr_benchmark: float = 0.0) -> float:
    """Probabilistic Sharpe Ratio (per-period Sharpe units, not annualised)."""
    x = np.asarray(x, float)
    n = len(x)
    if n < 3 or x.std(ddof=1) == 0:
        return 0.5
    sr = x.mean() / x.std(ddof=1)
    skew, kurt = _moments(x)
    denom = 1 - skew * sr + (kurt - 1) / 4 * sr ** 2
    if denom <= 0:
        return 0.5
    return float(_N.cdf((sr - sr_benchmark) * np.sqrt(n - 1) / np.sqrt(denom)))


def expected_max_sharpe(n_trials: int, sr_variance: float) -> float:
    """Sharpe the best of `n_trials` unskilled strategies reaches by luck (False Strategy Theorem)."""
    if n_trials <= 1 or sr_variance <= 0:
        return 0.0
    a = _N.inv_cdf(1 - 1 / n_trials)
    b = _N.inv_cdf(1 - 1 / (n_trials * np.e))
    return float(np.sqrt(sr_variance) * ((1 - EULER_GAMMA) * a + EULER_GAMMA * b))


def deflated_sharpe(x, n_trials: int, sr_variance: float | None = None) -> float:
    """PSR against the luck benchmark of `n_trials` variants. If the variance of the trials'
    Sharpe ratios is unknown, use the sampling variance of one Sharpe estimate (1/(n-1))."""
    x = np.asarray(x, float)
    var = sr_variance if sr_variance is not None else 1 / max(len(x) - 1, 1)
    return psr(x, expected_max_sharpe(n_trials, var))


def summary(x, periods_per_year: float, n_trials: int = 1) -> dict:
    x = np.asarray(x, float)
    return {"periods": int(len(x)),
            "total_return": float(np.prod(1 + x) - 1) if len(x) else 0.0,
            "sharpe": sharpe(x, periods_per_year),
            "max_drawdown": max_drawdown(x),
            "cvar_95": cvar(x, 0.95),
            "psr": psr(x),
            "deflated_sharpe": deflated_sharpe(x, n_trials)}

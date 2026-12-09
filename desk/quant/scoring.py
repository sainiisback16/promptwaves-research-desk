"""Proper scoring rules and calibration diagnostics for probability forecasts.

    brier            mean (p - y)^2                                   (Brier 1950)
    murphy           Brier = reliability - resolution + uncertainty   (Murphy 1973)
    log_loss         -mean(y log p + (1-y) log(1-p))                  (Good 1952)
    ece              expected calibration error, equal-mass bins      (Naeini et al. 2015)
    brier_skill      1 - Brier / Brier(reference)

All functions take plain arrays and are used by the backtest report and by `bench/`.
"""
from __future__ import annotations

import numpy as np

EPS = 1e-6


def _arrays(p, y) -> tuple[np.ndarray, np.ndarray]:
    p, y = np.asarray(p, float).ravel(), np.asarray(y, float).ravel()
    if p.shape != y.shape:
        raise ValueError("p and y must have the same length")
    return p, y


def brier(p, y) -> float:
    p, y = _arrays(p, y)
    return float(np.mean((p - y) ** 2))


def log_loss(p, y) -> float:
    p, y = _arrays(p, y)
    p = np.clip(p, EPS, 1 - EPS)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def brier_skill(p, y, reference) -> float:
    """1 = perfect, 0 = no better than the reference forecast, < 0 = worse."""
    ref = brier(reference, y)
    return float(1 - brier(p, y) / ref) if ref > 0 else 0.0


def _equal_mass_bins(p: np.ndarray, n_bins: int) -> np.ndarray:
    """Bin index per forecast; ties stay together so a bin never splits identical forecasts."""
    edges = np.quantile(p, np.linspace(0, 1, n_bins + 1)[1:-1])
    return np.searchsorted(edges, p, side="right")


def murphy(p, y, n_bins: int = 10) -> dict:
    """Murphy (1973) decomposition over equal-mass bins.

    reliability  how far each bin's average forecast is from its hit rate (lower is better)
    resolution   how far the bins' hit rates spread from the base rate (higher is better)
    uncertainty  base_rate * (1 - base_rate): what a forecaster cannot control
    The identity Brier = REL - RES + UNC is exact when forecasts within a bin are equal;
    `within_bin` is the remainder from binning continuous forecasts.
    """
    p, y = _arrays(p, y)
    bins = _equal_mass_bins(p, n_bins)
    base = y.mean()
    rel = res = 0.0
    for b in np.unique(bins):
        m = bins == b
        w = m.mean()
        rel += w * (p[m].mean() - y[m].mean()) ** 2
        res += w * (y[m].mean() - base) ** 2
    unc = base * (1 - base)
    total = brier(p, y)
    return {"reliability": float(rel), "resolution": float(res), "uncertainty": float(unc),
            "within_bin": float(total - (rel - res + unc))}


def ece(p, y, n_bins: int = 10) -> float:
    """Expected calibration error: weighted mean |avg forecast - hit rate| over equal-mass bins."""
    p, y = _arrays(p, y)
    bins = _equal_mass_bins(p, n_bins)
    return float(sum((bins == b).mean() * abs(p[bins == b].mean() - y[bins == b].mean())
                     for b in np.unique(bins)))


def summary(p, y, reference=None) -> dict:
    p, y = _arrays(p, y)
    ref = np.full_like(p, 0.5) if reference is None else np.asarray(reference, float)
    out = {"n": int(len(p)), "brier": brier(p, y), "log_loss": log_loss(p, y), "ece": ece(p, y),
           "brier_skill_vs_reference": brier_skill(p, y, ref), "base_rate": float(y.mean()),
           "forecast_sd": float(p.std())}
    out.update({f"murphy_{k}": v for k, v in murphy(p, y).items()})
    return out


def diebold_mariano(loss_a, loss_b, groups) -> dict:
    """Diebold & Mariano (1995) test of equal predictive accuracy for paired losses.

    Forecasts made on the same date are cross-sectionally correlated, so losses are first
    averaged within each date (cluster) and the test runs on the per-date differences.
    Negative t: forecaster A has lower loss. |t| > 2 is roughly 5% significance."""
    a, b, g = np.asarray(loss_a, float), np.asarray(loss_b, float), np.asarray(groups)
    diffs = np.array([np.mean(a[g == k] - b[g == k]) for k in np.unique(g)])
    n = len(diffs)
    sd = diffs.std(ddof=1) if n > 1 else 0.0
    t = float(diffs.mean() / (sd / np.sqrt(n))) if sd > 0 else 0.0
    return {"mean_diff": float(diffs.mean()), "t_stat": t, "clusters": int(n)}

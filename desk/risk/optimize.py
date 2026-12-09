"""Risk-optimised alternatives to the paper portfolio's sizing rule, benchmarked in bench/portfolio.py.

Both keep the rule's universe, limits and *expected edge*, and only ask for less risk:

    minimise   risk(w)
    subject to mu'w >= mu'w_rule          at least the rule's expected 4-week relative return
               0 <= w_i <= MAX_POSITION   long-only, position cap
               sum_sector w <= MAX_SECTOR
               sum w <= 1 - MIN_CASH

    mu_i = sigma_i,h * Phi^-1(p_i)        if a stock's 4-week relative return is roughly normal
                                          with sd sigma_i,h, P(beat) = p_i implies this mean

    "min_var_lw"  risk = w' S w, S = Ledoit & Wolf (2004) shrinkage covariance of daily returns
                  (sample covariance pulled toward a scaled identity, optimal shrinkage intensity)
    "min_cvar"    risk = CVaR_95 of historical 4-week portfolio returns, as the linear programme of
                  Rockafellar & Uryasev (2000), solved with HiGHS (scipy.optimize.linprog)
"""
from __future__ import annotations

from statistics import NormalDist

import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize

from desk import config as C
from desk.data.loader import Dataset
from desk.risk import portfolio as P

LOOKBACK_DAYS = 252
CVAR_ALPHA = 0.95


def ledoit_wolf(x: np.ndarray) -> tuple[np.ndarray, float]:
    """Ledoit-Wolf (2004) shrinkage of the sample covariance of `x` (rows = observations)
    toward mu*I. Returns (covariance, shrinkage intensity in [0, 1])."""
    x = x - x.mean(axis=0)
    n, p = x.shape
    s = x.T @ x / n
    mu = np.trace(s) / p
    target = mu * np.eye(p)
    d2 = np.sum((s - target) ** 2)
    b2 = sum(np.sum((np.outer(r, r) - s) ** 2) for r in x) / n ** 2
    shrink = float(min(1.0, b2 / d2)) if d2 > 0 else 1.0
    return shrink * target + (1 - shrink) * s, shrink


def _history(ds: Dataset, ids: list[str], at: pd.Timestamp | None) -> pd.DataFrame:
    close = ds.close if at is None else ds.close.loc[:at]
    return close[ids].iloc[-(LOOKBACK_DAYS + 1):]


def _expected_edge(p: pd.Series, daily_vol: pd.Series) -> pd.Series:
    inv = NormalDist().inv_cdf
    sigma_h = daily_vol * np.sqrt(C.HORIZON_DAYS)
    return sigma_h * p.clip(0.01, 0.99).map(inv)


def _constraints(ids: list[str], sectors: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """Rows A, bounds b for A w <= b: one row per sector cap, one for the invested budget."""
    rows, b = [], []
    for sector in sorted(set(sectors)):
        rows.append([1.0 if sectors[i] == sector else 0.0 for i in ids])
        b.append(C.MAX_SECTOR)
    rows.append([1.0] * len(ids))
    b.append(1 - C.MIN_CASH)
    return np.array(rows), np.array(b)


def build_optimised(forecasts: pd.DataFrame, ds: Dataset, prob_col: str = "p_final",
                    at: pd.Timestamp | None = None, risk: str = "min_cvar") -> pd.DataFrame:
    rule = P.build(forecasts, ds, prob_col=prob_col, at=at)
    f = forecasts.set_index("company_id")
    eligible = [c for c in f.index if f.loc[c, prob_col] >= C.MIN_PROB_TO_HOLD]
    if len(rule) == 0 or len(eligible) < 2:
        return rule
    vol = P.daily_vol(ds, at).reindex(eligible)
    eligible = [c for c in eligible if np.isfinite(vol[c]) and vol[c] > 0]
    if len(eligible) < 2:
        return rule
    vol = vol[eligible]
    mu = _expected_edge(f.loc[eligible, prob_col].astype(float), vol).to_numpy()
    w_rule = rule.set_index("company_id")["weight"].reindex(eligible).fillna(0.0).to_numpy()
    floor = float(mu @ w_rule)
    sectors = f.loc[eligible, "sector"]
    A, b = _constraints(eligible, sectors)
    A = np.vstack([A, -mu])
    b = np.append(b, -floor)
    bounds = [(0.0, C.MAX_POSITION)] * len(eligible)
    prices = _history(ds, eligible, at)
    if risk == "min_var_lw":
        w = _min_variance(prices, A, b, bounds, w_rule)
    elif risk == "min_cvar":
        w = _min_cvar(prices, A, b, bounds)
    else:
        raise ValueError(f"unknown risk model: {risk}")
    if w is None:
        return rule
    w = np.where(w < 1e-4, 0.0, w)
    out = pd.DataFrame({"company_id": eligible, "sector": sectors.values, "weight": np.round(w, 4),
                        "p": f.loc[eligible, prob_col].values, "daily_vol": vol.round(4).values})
    return out[out["weight"] > 0].sort_values("weight", ascending=False).reset_index(drop=True)


def _min_variance(prices: pd.DataFrame, A, b, bounds, w0) -> np.ndarray | None:
    rets = prices.pct_change().dropna().to_numpy()
    if len(rets) < 20:
        return None
    cov, _ = ledoit_wolf(rets)
    cons = [{"type": "ineq", "fun": lambda w: b - A @ w, "jac": lambda w: -A}]
    res = minimize(lambda w: w @ cov @ w, w0, jac=lambda w: 2 * cov @ w, bounds=bounds, constraints=cons,
                   method="SLSQP", options={"maxiter": 200, "ftol": 1e-12})
    return res.x if res.success and np.all(A @ res.x <= b + 1e-6) else None


def _min_cvar(prices: pd.DataFrame, A, b, bounds) -> np.ndarray | None:
    """Rockafellar-Uryasev: min zeta + 1/((1-a)S) sum u_s, u_s >= -r_s'w - zeta, u_s >= 0."""
    arr = prices.to_numpy()
    h = C.HORIZON_DAYS
    if len(arr) <= h + 20:
        return None
    scen = arr[h:] / arr[:-h] - 1            # overlapping 4-week returns, one row per scenario
    s, n = scen.shape
    # variables: [w (n), zeta (1), u (s)]
    c = np.concatenate([np.zeros(n), [1.0], np.full(s, 1 / ((1 - CVAR_ALPHA) * s))])
    loss_rows = np.hstack([-scen, -np.ones((s, 1)), -np.eye(s)])          # -r'w - zeta - u <= 0
    lim_rows = np.hstack([A, np.zeros((A.shape[0], 1 + s))])
    A_ub = np.vstack([loss_rows, lim_rows])
    b_ub = np.concatenate([np.zeros(s), b])
    var_bounds = list(bounds) + [(None, None)] + [(0.0, None)] * s
    res = linprog(c, A_ub=A_ub, b_ub=b_ub, bounds=var_bounds, method="highs")
    return res.x[:n] if res.status == 0 else None

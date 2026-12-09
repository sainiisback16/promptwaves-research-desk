"""Stress tests for the paper portfolio: named shocks + Monte Carlo.

Monte Carlo resamples real 20-day windows of the dataset's own daily returns
(block bootstrap keeps cross-stock correlation and fat tails), so it needs no
assumed drift: it measures risk, not expected return.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from desk import config as C
from desk.data.loader import Dataset
from desk.quant.features import sector_rbi_sensitivity

N_PATHS = 3000


def _betas(ds: Dataset, ids: list[str]) -> pd.Series:
    r = ds.close[ids].pct_change().iloc[-252:]
    m = ds.index_close.pct_change().reindex(r.index)
    return r.apply(lambda col: col.cov(m) / m.var())


def run(port: pd.DataFrame, ds: Dataset, seed: int = 11) -> dict:
    if port.empty:
        return {"scenarios": {}, "monte_carlo": {}, "breach": False}
    w = port.set_index("company_id")["weight"]
    sectors = port.set_index("company_id")["sector"]
    betas = _betas(ds, list(w.index))
    sens = sector_rbi_sensitivity(ds, before=ds.as_of + pd.Timedelta(days=1))
    largest = port.groupby("sector")["weight"].sum().idxmax()
    scenarios = {
        "RBI surprise hike +25bp": float((w * sectors.map(sens).fillna(0)).sum()),
        "RBI surprise hike +50bp": float((w * sectors.map(sens).fillna(0) * 2).sum()),
        "Market falls 10%": float((w * betas * -0.10).sum()),
        f"Largest sector ({largest}) falls 20%": float(-0.20 * w[sectors == largest].sum()),
    }
    rets = ds.close[list(w.index)].pct_change().dropna().to_numpy()
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, len(rets) - C.HORIZON_DAYS, N_PATHS)
    weights = w.to_numpy()
    path_ret, path_dd = [], []
    for s in starts:
        daily = rets[s:s + C.HORIZON_DAYS] @ weights
        curve = np.cumprod(1 + daily)
        path_ret.append(curve[-1] - 1)
        path_dd.append(float((1 - curve / np.maximum.accumulate(curve)).max()))
    pr, pdd = np.array(path_ret), np.array(path_dd)
    var95 = float(-np.quantile(pr, 0.05))
    mc = {
        "paths": N_PATHS,
        "var_95": round(var95, 4),
        "expected_shortfall_95": round(float(-pr[pr <= -var95].mean()), 4),
        "prob_drawdown_over_10pct": round(float((pdd > 0.10).mean()), 4),
        "median_max_drawdown": round(float(np.median(pdd)), 4),
    }
    worst = min(scenarios.values())
    return {"scenarios": {k: round(v, 4) for k, v in scenarios.items()}, "monte_carlo": mc,
            "breach": bool(-worst > C.MAX_DRAWDOWN_LIMIT or mc["expected_shortfall_95"] > C.MAX_DRAWDOWN_LIMIT)}

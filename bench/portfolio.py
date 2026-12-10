"""Criterion: portfolio Sharpe / drawdown (15%).

Strictly walk-forward policy backtest on every seed; pooled period returns give the
Sharpe, drawdown, CVaR and the deflated Sharpe ratio (Bailey & Lopez de Prado 2014),
where `n_trials` counts the portfolio variants tried in this project (honest multiple-testing)."""
from __future__ import annotations

import numpy as np

from bench import data
from desk import config as C
from desk.quant.model import QuantEngine
from desk.risk import metrics as M
from desk.risk import portfolio as P

N_TRIALS = 5  # sizing variants tried: rule, min_var_lw, min_cvar, core min-variance, core_satellite


def evaluate(seeds=data.SEEDS, builder=None, engines: dict | None = None) -> dict:
    per_seed, rets, active = {}, [], []
    periods = 252 / C.HORIZON_DAYS
    for seed in seeds:
        eng = (engines or {}).get(seed) or QuantEngine(data.visible(seed))
        if eng.calibration is None:
            eng.fit()
        pol = P.backtest_policy(eng, builder=builder)
        r, m = np.array(pol["returns"]), np.array(pol["index_returns"])
        per_seed[seed] = {"sharpe": M.sharpe(r, periods), "max_drawdown": M.max_drawdown(r),
                          "information_ratio": M.sharpe(r - m, periods), "turnover": pol["avg_turnover"]}
        rets.append(r)
        active.append(r - m)
    r, a = np.concatenate(rets), np.concatenate(active)
    out = M.summary(r, periods, n_trials=N_TRIALS)
    out["information_ratio"] = M.sharpe(a, periods)
    out["mean_seed_max_drawdown"] = float(np.mean([v["max_drawdown"] for v in per_seed.values()]))
    out["mean_turnover"] = float(np.mean([v["turnover"] for v in per_seed.values()]))
    return {"pooled": out, "per_seed": per_seed}


def compare_methods(methods=("rule", "core_satellite", "min_var_lw", "min_cvar"), seeds=data.SEEDS) -> dict:
    engines = {}
    for s in seeds:
        engines[s] = QuantEngine(data.visible(s))
        engines[s].fit()
    return {m: evaluate(seeds, builder=P.sizer_for(m), engines=engines)["pooled"] for m in methods}

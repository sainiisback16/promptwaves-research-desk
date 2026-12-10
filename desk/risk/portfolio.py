"""Paper portfolio (requirement 06). Long-only, cash allowed, hard limits, no real trades.

"rule" (satellite only):
weight_i  proportional to  (p_i - 0.5) / vol_i       bigger edge, calmer stock -> bigger weight
then:  cap each position at MAX_POSITION, each sector at MAX_SECTOR, keep >= MIN_CASH.
Excess from caps stays in cash (conservative by design).

"core_satellite" (default): the rule's high-conviction picks (satellite), and whatever budget they
leave is spread equally (1/N) over every stock the desk does not expect to lag (core). With no
edge anywhere this is a diversified 1/N basket, not all cash. 1/N is hard to beat out of sample
(DeMiguel, Garlappi & Uppal 2009); on the live NSE walk-forward it beat cash, the rule alone, a
Ledoit-Wolf minimum-variance core and the NIFTY 50 (BENCHMARKS.md).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from desk import config as C
from desk.data.loader import STATIC, Dataset
from desk.risk import metrics as M

if TYPE_CHECKING:
    from desk.quant.model import QuantEngine


def daily_vol(ds: Dataset, at: pd.Timestamp | None = None) -> pd.Series:
    """Std of daily returns over the last VOL_WINDOW_DAYS up to `at` (returns computed once)."""
    rets = ds.memo(STATIC + "daily_returns", lambda: ds.close.pct_change())
    rets = rets if at is None else rets.loc[:at]
    return rets.iloc[-C.VOL_WINDOW_DAYS:].std()


def build(forecasts: pd.DataFrame, ds: Dataset, prob_col: str = "p_final",
          at: pd.Timestamp | None = None) -> pd.DataFrame:
    f = forecasts.set_index("company_id")
    vol = daily_vol(ds, at).reindex(f.index)
    edge = (f[prob_col] - 0.5).where(f[prob_col] >= C.MIN_PROB_TO_HOLD, 0.0)
    raw = (edge / vol).fillna(0.0).clip(lower=0)
    if raw.sum() == 0:
        return pd.DataFrame(columns=["company_id", "sector", "weight", "p", "daily_vol"])
    w = raw / raw.sum() * (1 - C.MIN_CASH)
    w = w.clip(upper=C.MAX_POSITION)
    sectors = f["sector"]
    for sector, total in w.groupby(sectors).sum().items():
        if total > C.MAX_SECTOR:
            w[sectors == sector] *= C.MAX_SECTOR / total
    out = pd.DataFrame({"sector": sectors, "weight": w.round(4), "p": f[prob_col], "daily_vol": vol.round(4)})
    out = out[out["weight"] > 0].sort_values("weight", ascending=False)
    return out.reset_index()


def build_core_satellite(forecasts: pd.DataFrame, ds: Dataset, prob_col: str = "p_final",
                         at: pd.Timestamp | None = None) -> pd.DataFrame:
    sat = build(forecasts, ds, prob_col=prob_col, at=at).set_index("company_id")["weight"] if len(forecasts) else None
    f = forecasts.set_index("company_id")
    w = pd.Series(0.0, index=f.index)
    if sat is not None and len(sat):
        w[sat.index] = sat
    core = f.index[f[prob_col] > 1 - C.MIN_PROB_TO_HOLD]          # not expected to lag
    left = (1 - C.MIN_CASH) - w.sum()
    if len(core) and left > 0:
        w[core] += left / len(core)
    w = w.clip(upper=C.MAX_POSITION)
    sectors = f["sector"]
    for sector, total in w.groupby(sectors).sum().items():
        if total > C.MAX_SECTOR:
            w[sectors == sector] *= C.MAX_SECTOR / total
    vol = daily_vol(ds, at).reindex(f.index)
    out = pd.DataFrame({"sector": sectors, "weight": w.round(4), "p": f[prob_col], "daily_vol": vol.round(4)})
    out = out[out["weight"] > 0].sort_values("weight", ascending=False)
    return out.reset_index()


def sizer_for(method: str | None = None):
    """The sizing function for `method` (default config.PORTFOLIO_METHOD)."""
    method = method or C.PORTFOLIO_METHOD
    if method == "rule":
        return build
    if method == "core_satellite":
        return build_core_satellite
    from functools import partial

    from desk.risk.optimize import build_optimised
    return partial(build_optimised, risk=method)


def check_limits(port: pd.DataFrame) -> dict:
    sector = port.groupby("sector")["weight"].sum() if len(port) else pd.Series(dtype=float)
    return {
        "max_position": float(port["weight"].max()) if len(port) else 0.0,
        "max_sector": float(sector.max()) if len(sector) else 0.0,
        "cash": round(1 - float(port["weight"].sum()), 4),
        "position_limit_ok": bool((port["weight"] <= C.MAX_POSITION + 1e-9).all()),
        "sector_limit_ok": bool((sector <= C.MAX_SECTOR + 1e-9).all()),
        "cash_ok": bool(1 - port["weight"].sum() >= C.MIN_CASH - 1e-9),
    }


def drawdown_multiplier(equity: list[float], limit: float = C.MAX_DRAWDOWN_LIMIT,
                        lookback: int = C.DRAWDOWN_LOOKBACK_PERIODS) -> float:
    """Exposure scale under a drawdown limit (Grossman & Zhou 1993): invest in proportion to the
    distance from the floor, 1 - drawdown/limit, so the portfolio de-risks as it approaches the
    limit. The peak is the trailing one-year high, so exposure can rebuild after a recovery."""
    if not equity:
        return 1.0
    window = equity[-lookback:] + ([1.0] if len(equity) <= lookback else [])
    peak = max(window)
    dd = 1 - equity[-1] / peak
    return float(np.clip(1 - dd / limit, 0.0, 1.0))


def backtest_policy(engine: QuantEngine, builder=None, in_sample: bool = False,
                    drawdown_control: bool | None = None) -> dict:
    """Walk the rebalance dates, hold each portfolio for HORIZON days, compare with the index.

    Default: strictly walk-forward. At each date the probabilities come from a calibration
    fitted on earlier dates only (engine.oos), and volatility uses prices up to that date, so
    the result is an honest out-of-sample record of the policy. `in_sample=True` reproduces
    the older illustration that used the final calibration everywhere."""
    ds = engine.ds
    builder = builder or sizer_for()
    if engine.calibration is None:
        engine.fit()
    dates = engine.backtest_dates() if in_sample else sorted(engine.oos)
    control = C.DRAWDOWN_CONTROL if drawdown_control is None else drawdown_control
    port_ret, idx_ret, dates_used, turnover, scale = [], [], [], [], []
    equity: list[float] = []
    prev = pd.Series(dtype=float)
    for d in dates:
        p = engine.probabilities(d)[0] if in_sample else engine.oos[d]
        f = pd.DataFrame({"company_id": p.index, "p_final": p.values,
                          "sector": [ds.sector_of(c) for c in p.index]})
        port = builder(f, ds, at=d)
        w = port.set_index("company_id")["weight"] if len(port) else pd.Series(dtype=float)
        k = drawdown_multiplier(equity) if control else 1.0   # uses returns up to d only
        w = w * k
        scale.append(round(k, 3))
        i = ds.close.index.get_loc(d)
        end = ds.close.index[i + C.HORIZON_DAYS]
        stock_ret = ds.close.loc[end] / ds.close.loc[d] - 1
        port_ret.append(float((w * stock_ret.reindex(w.index)).sum()) if len(w) else 0.0)
        idx_ret.append(float(ds.index_close.loc[end] / ds.index_close.loc[d] - 1))
        turnover.append(float(w.sub(prev, fill_value=0.0).abs().sum() / 2))
        prev = w
        equity.append((equity[-1] if equity else 1.0) * (1 + port_ret[-1]))
        dates_used.append(str(d.date()))
    r, m = np.array(port_ret), np.array(idx_ret)
    periods = 252 / C.HORIZON_DAYS

    def stats(x):
        s = M.summary(x, periods)
        return {"total_return": round(s["total_return"], 4), "sharpe": round(s["sharpe"], 2),
                "max_drawdown": round(s["max_drawdown"], 4), "cvar_95": round(s["cvar_95"], 4)}

    active = r - m
    return {"periods": len(r), "walk_forward": not in_sample, "portfolio": stats(r), "index": stats(m),
            "information_ratio": round(M.sharpe(active, periods), 2),
            "avg_turnover": round(float(np.mean(turnover)) if turnover else 0.0, 4),
            "drawdown_control": control, "exposure_scale": scale,
            "returns": [round(float(x), 6) for x in r], "index_returns": [round(float(x), 6) for x in m],
            "dates": dates_used}

"""Paper portfolio (requirement 06). Long-only, cash allowed, hard limits, no real trades.

weight_i  proportional to  (p_i - 0.5) / vol_i       bigger edge, calmer stock -> bigger weight
then:  cap each position at MAX_POSITION, each sector at MAX_SECTOR, keep >= MIN_CASH.
Excess from caps stays in cash (conservative by design).
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from desk import config as C
from desk.data.loader import STATIC, Dataset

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


def backtest_policy(engine: QuantEngine) -> dict:
    """Walk the same rebalance dates as the forecast backtest, hold for HORIZON days,
    compare with the index. Probabilities use the engine's final calibration, so this
    is an in-sample illustration of the policy, not a sealed-outcome score."""
    ds = engine.ds
    rel_ret, idx_ret, dates_used = [], [], []
    for d in engine.backtest_dates():  # signals are memoised by the engine during fit
        p, _, _ = engine.probabilities(d)
        f = pd.DataFrame({"company_id": p.index, "p_final": p.values,
                          "sector": [ds.sector_of(c) for c in p.index]})
        port = build(f, ds, at=d)
        i = ds.close.index.get_loc(d)
        end = ds.close.index[i + C.HORIZON_DAYS]
        stock_ret = ds.close.loc[end] / ds.close.loc[d] - 1
        r_port = float((port.set_index("company_id")["weight"] * stock_ret.reindex(port["company_id"]).values).sum()) \
            if len(port) else 0.0
        r_idx = float(ds.index_close.loc[end] / ds.index_close.loc[d] - 1)
        rel_ret.append(r_port)
        idx_ret.append(r_idx)
        dates_used.append(str(d.date()))
    r, m = np.array(rel_ret), np.array(idx_ret)
    periods = 252 / C.HORIZON_DAYS

    def stats(x):
        curve = np.cumprod(1 + x)
        dd = 1 - curve / np.maximum.accumulate(curve)
        sharpe = x.mean() / x.std(ddof=1) * np.sqrt(periods) if x.std(ddof=1) > 0 else 0.0
        return {"total_return": round(float(curve[-1] - 1), 4), "sharpe": round(float(sharpe), 2),
                "max_drawdown": round(float(dd.max()), 4)}

    return {"periods": len(r), "portfolio": stats(r), "index": stats(m), "dates": dates_used}

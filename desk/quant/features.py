"""Numeric signals, computed point-in-time from the dataset only.

Every panel is a DataFrame (rows = trading dates, columns = company_id) whose value
at row t uses information available at the close of day t, never later.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from desk import config as C
from desk.data.loader import Dataset

# +1: higher value -> more likely to beat the index; -1: the opposite.
SIGNS = {
    "mom_6m": +1,        # 6-month market-adjusted momentum (India: 3-6m formation works)
    "mom_3m": +1,        # 3-month momentum
    "rev_1m": -1,        # 1-month reversal
    "sector_mom_1m": +1, # industry momentum is strongest at 1 month (Moskowitz & Grinblatt 1999)
    "near_high": +1,     # price / 52-week high (George & Hwang 2004)
    "idio_vol": -1,      # high idiosyncratic volatility -> low returns (Ang et al. 2006)
    "sue": +1,           # post-earnings drift (Bernard & Thomas 1989)
    "macro": +1,         # expected drift from the latest RBI surprise (sector event study)
}
MOMENTUM_SIGNALS = {"mom_6m", "mom_3m"}

PLAIN_NAMES = {
    "mom_6m": "strong price trend vs the market over 6 months",
    "mom_3m": "price trend vs the market over 3 months",
    "rev_1m": "last month's move (big recent jumps often cool off)",
    "sector_mom_1m": "its sector's recent performance",
    "near_high": "how close it trades to its 52-week high",
    "idio_vol": "how jumpy the stock is (jumpier stocks tend to lag)",
    "sue": "the latest earnings surprise (markets under-react to earnings at first)",
    "macro": "the latest RBI decision and how its sector usually reacts",
}


def relative_log_price(ds: Dataset) -> pd.DataFrame:
    """log(stock) - log(index): its changes are market-adjusted returns."""
    idx = ds.index_close.reindex(ds.close.index)
    return np.log(ds.close).sub(np.log(idx), axis=0)


def price_panels(ds: Dataset) -> dict[str, pd.DataFrame]:
    close = ds.close
    rel = relative_log_price(ds)
    daily_rel = rel.diff()
    sectors = ds.companies.set_index("company_id")["sector"].reindex(close.columns)
    rev = rel - rel.shift(C.REVERSAL_DAYS)
    sector_mom = rev.T.groupby(sectors).transform("mean").T
    return {
        "mom_6m": rel - rel.shift(C.MOM_LONG_DAYS),
        "mom_3m": rel - rel.shift(C.MOM_SHORT_DAYS),
        "rev_1m": rev,
        "sector_mom_1m": sector_mom,
        "near_high": close / close.rolling(C.HIGH_WINDOW_DAYS, min_periods=60).max(),
        "idio_vol": daily_rel.rolling(C.VOL_WINDOW_DAYS, min_periods=20).std(),
    }


def sue_table(ds: Dataset) -> pd.DataFrame:
    """Standardised unexpected earnings per announcement (Bernard & Thomas 1989).

    Forecast = same quarter last year plus the average past seasonal change
    (seasonal random walk with drift); SUE = forecast error / std of past errors.
    """
    rows = []
    for cid, g in ds.earnings.sort_values("announce_date").groupby("company_id"):
        eps = g["eps"].to_numpy()
        diffs = eps[4:] - eps[:-4]
        for k in range(len(diffs)):
            past = diffs[:k]
            if len(past) < 4:
                continue
            sd = past.std(ddof=1)
            if sd <= 0:
                continue
            sue = (diffs[k] - past.mean()) / sd
            rows.append(dict(company_id=cid, announce_date=g["announce_date"].iloc[k + 4], sue=sue))
    return pd.DataFrame(rows, columns=["company_id", "announce_date", "sue"])


def sue_panel(ds: Dataset) -> pd.DataFrame:
    """SUE carried forward from each announcement, faded with time and bumped when
    the next announcement is likely inside the forecast window."""
    dates = ds.close.index
    out = pd.DataFrame(np.nan, index=dates, columns=ds.close.columns)
    table = sue_table(ds)
    for cid, g in table.groupby("company_id"):
        if cid not in out.columns:
            continue
        values = np.full(len(dates), np.nan)
        for _, row in g.iterrows():
            start = dates.searchsorted(row["announce_date"])
            if start >= len(dates):
                continue
            since = np.arange(len(dates) - start)
            fade = np.clip((C.SUE_FADE_END_DAYS - since) / (C.SUE_FADE_END_DAYS - C.SUE_FULL_WEIGHT_DAYS), 0, 1)
            fade[since <= C.SUE_FULL_WEIGHT_DAYS] = 1.0
            next_in_window = (C.QUARTER_DAYS - since <= C.HORIZON_DAYS) & (since < C.QUARTER_DAYS)
            weight = fade * np.where(next_in_window, C.SUE_NEXT_ANNOUNCEMENT_BUMP, 1.0)
            values[start:] = row["sue"] * weight
        out[cid] = values
    return out


def sector_rbi_sensitivity(ds: Dataset, before: pd.Timestamp) -> pd.Series:
    """Event study: average market-adjusted sector return over the HORIZON after past
    RBI surprises, per +25bp of surprise. Uses only events whose window closed before `before`.
    Shrunk toward zero by n/(n+2) because we only see a handful of events."""
    rel = relative_log_price(ds)
    dates = rel.index
    sectors = ds.companies.set_index("company_id")["sector"]
    samples: dict[str, list[float]] = {s: [] for s in sectors.unique()}
    ev = ds.macro_events
    ev = ev[(ev["event"] == "rbi_policy") & (ev["rate_change_bps"] != ev["expected_bps"])]
    for _, e in ev.iterrows():
        i = dates.searchsorted(e["date"])
        if i == 0 or i + C.HORIZON_DAYS >= len(dates) or dates[i + C.HORIZON_DAYS] >= before:
            continue
        surprise = (e["rate_change_bps"] - e["expected_bps"]) / 25
        move = rel.iloc[i + C.HORIZON_DAYS] - rel.iloc[i - 1]
        for sector, m in move.groupby(sectors.reindex(move.index)).mean().items():
            samples[sector].append(m / surprise)
    out = {}
    for s, xs in samples.items():
        n = len(xs)
        out[s] = float(np.mean(xs)) * n / (n + 2) if n else 0.0
    return pd.Series(out)


def macro_exposure(ds: Dataset, at: pd.Timestamp) -> tuple[pd.Series, dict | None]:
    """Expected remaining drift from an RBI surprise announced in the last HORIZON days.
    Returns (per-company exposure, description of the event or None)."""
    dates = ds.close.index
    ev = ds.macro_events[(ds.macro_events["event"] == "rbi_policy") & (ds.macro_events["date"] <= at)]
    zero = pd.Series(0.0, index=ds.close.columns)
    if ev.empty:
        return zero, None
    last = ev.sort_values("date").iloc[-1]
    surprise = (last["rate_change_bps"] - last["expected_bps"]) / 25
    days_since = int(dates.searchsorted(at) - dates.searchsorted(last["date"]))
    if surprise == 0 or days_since >= C.HORIZON_DAYS:
        return zero, None
    sens = sector_rbi_sensitivity(ds, before=last["date"])
    remaining = 1 - days_since / C.HORIZON_DAYS
    sectors = ds.companies.set_index("company_id")["sector"].reindex(ds.close.columns)
    exposure = sectors.map(sens).fillna(0.0) * surprise * remaining
    info = dict(doc_id=last["doc_id"], date=str(pd.Timestamp(last["date"]).date()),
                surprise_bps=int(last["rate_change_bps"] - last["expected_bps"]),
                sector_sensitivity=sens.round(4).to_dict())
    return exposure.astype(float), info


def forward_beat(ds: Dataset) -> pd.DataFrame:
    """Label for the backtest: 1 if the stock beats the index over the next HORIZON days."""
    rel = relative_log_price(ds)
    fwd = rel.shift(-C.HORIZON_DAYS) - rel
    return (fwd > 0).astype(float).where(fwd.notna())

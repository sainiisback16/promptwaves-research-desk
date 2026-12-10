"""Numeric signals, computed point-in-time from the dataset only.

Every panel is a DataFrame (rows = trading dates, columns = company_id) whose value
at row t uses information available at the close of day t, never later.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from desk import config as C
from desk.data.loader import STATIC, Dataset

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
    "mom_6m": "price trend vs the market over 6 months",
    "mom_3m": "price trend vs the market over 3 months",
    "rev_1m": "last month's move (big recent jumps often cool off)",
    "sector_mom_1m": "its sector's recent performance",
    "near_high": "how close it trades to its 52-week high",
    "idio_vol": "how jumpy the stock is (jumpier stocks tend to lag)",
    "sue": "the latest earnings surprise (markets under-react to earnings at first)",
    "macro": "the latest RBI decision and how its sector usually reacts",
}


def relative_log_price(ds: Dataset) -> pd.DataFrame:
    """log(stock) - log(index): its changes are market-adjusted returns (computed once per dataset)."""
    return ds.rel_log_price


def price_panels(ds: Dataset) -> dict[str, pd.DataFrame]:
    """Price-based signal panels. Computed once per dataset and shared with live-item copies."""
    return dict(ds.memo(STATIC + "price_panels", lambda: _price_panels(ds)))


def _price_panels(ds: Dataset) -> dict[str, pd.DataFrame]:
    close = ds.close
    rel = ds.rel_log_price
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
        announce = g["announce_date"].to_numpy()
        diffs = eps[4:] - eps[:-4]
        for k in range(len(diffs)):
            past = diffs[:k]
            if len(past) < 4:
                continue
            sd = past.std(ddof=1)
            if sd <= 0:
                continue
            rows.append((cid, announce[k + 4], (diffs[k] - past.mean()) / sd))
    return pd.DataFrame(rows, columns=["company_id", "announce_date", "sue"])


def _sue_weights(n: int) -> np.ndarray:
    """Weight of an earnings surprise `since` days after it was announced (0..n-1)."""
    since = np.arange(n)
    fade = np.clip((C.SUE_FADE_END_DAYS - since) / (C.SUE_FADE_END_DAYS - C.SUE_FULL_WEIGHT_DAYS), 0, 1)
    fade[since <= C.SUE_FULL_WEIGHT_DAYS] = 1.0
    next_in_window = (C.QUARTER_DAYS - since <= C.HORIZON_DAYS) & (since < C.QUARTER_DAYS)
    return fade * np.where(next_in_window, C.SUE_NEXT_ANNOUNCEMENT_BUMP, 1.0)


def sue_panel(ds: Dataset) -> pd.DataFrame:
    """SUE carried forward from each announcement, faded with time and bumped when
    the next announcement is likely inside the forecast window."""
    return ds.memo(STATIC + "sue_panel", lambda: _sue_panel(ds))


def _sue_panel(ds: Dataset) -> pd.DataFrame:
    dates = ds.close.index
    weights = _sue_weights(len(dates))
    values = np.full((len(dates), len(ds.close.columns)), np.nan)
    col = {c: j for j, c in enumerate(ds.close.columns)}
    table = sue_table(ds).sort_values("announce_date", kind="stable")
    for cid, announce, sue in table.itertuples(index=False):
        j = col.get(cid)
        start = dates.searchsorted(announce)
        if j is None or start >= len(dates):
            continue
        values[start:, j] = sue * weights[: len(dates) - start]
    return pd.DataFrame(values, index=dates, columns=ds.close.columns)


def rbi_event_moves(ds: Dataset) -> list[tuple[pd.Timestamp, pd.Series]]:
    """For every past RBI surprise: (date its HORIZON window closes, sector move per +25bp).

    Computed once per dataset (it depends on macro_events, so a live RBI item gets a fresh copy)."""
    def compute() -> list[tuple[pd.Timestamp, pd.Series]]:
        rel = ds.rel_log_price
        dates = rel.index
        sectors = ds.companies.set_index("company_id")["sector"]
        ev = ds.macro_events
        ev = ev[(ev["event"] == "rbi_policy") & (ev["rate_change_bps"] != ev["expected_bps"])]
        out = []
        for e in ev.itertuples(index=False):
            i = dates.searchsorted(e.date)
            if i == 0 or i + C.HORIZON_DAYS >= len(dates):
                continue
            surprise = (e.rate_change_bps - e.expected_bps) / 25
            move = rel.iloc[i + C.HORIZON_DAYS] - rel.iloc[i - 1]
            out.append((dates[i + C.HORIZON_DAYS], move.groupby(sectors.reindex(move.index)).mean() / surprise))
        return out
    return ds.memo("rbi_event_moves", compute)


def past_rbi_surprises(ds: Dataset, before: pd.Timestamp) -> int:
    """How many past RBI surprises the event study can use at `before` (windows already closed)."""
    return sum(1 for window_end, _ in rbi_event_moves(ds) if window_end < before)


def sector_rbi_sensitivity(ds: Dataset, before: pd.Timestamp) -> pd.Series:
    """Event study: average market-adjusted sector return over the HORIZON after past
    RBI surprises, per +25bp of surprise. Uses only events whose window closed before `before`.
    Shrunk toward zero by n/(n+2) because we only see a handful of events."""
    samples: dict[str, list[float]] = {s: [] for s in ds.companies["sector"].unique()}
    for window_end, by_sector in rbi_event_moves(ds):
        if window_end >= before:
            continue
        for sector, m in by_sector.items():
            samples[sector].append(m)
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
                n_past_surprises=past_rbi_surprises(ds, last["date"]),
                sector_sensitivity=sens.round(4).to_dict())
    return exposure.astype(float), info


def macro_effect(ds: Dataset, at: pd.Timestamp, exposure: pd.Series) -> pd.Series:
    """Probability shift implied by the RBI event study, kept out of the statistical calibration.

    If a stock's 4-week return relative to the index is roughly normal with mean mu (the sector's
    measured reaction to this surprise, `exposure`) and standard deviation sigma (its own past year),
    then P(beat) = Phi(mu / sigma). The shift Phi(mu / sigma) - 0.5 is capped at MAX_MACRO_ADJUSTMENT.
    Why separate: the calibrator is fitted on all dates, and RBI surprises are a handful of them, so it
    shrinks a real, measured event effect to nothing along with the noisy price signals."""
    moves = ds.rel_log_price.loc[:at].diff(C.HORIZON_DAYS).tail(252)
    sigma = moves.std().replace(0, np.nan).reindex(exposure.index)
    z = (exposure / sigma).replace([np.inf, -np.inf], np.nan).fillna(0.0)
    cap = C.MAX_MACRO_ADJUSTMENT
    return pd.Series(np.clip(norm.cdf(z.to_numpy(dtype=float)) - 0.5, -cap, cap), index=exposure.index)


def forward_beat(ds: Dataset) -> pd.DataFrame:
    """Label for the backtest: 1 if the stock beats the index over the next HORIZON days."""
    fwd = forward_relative_return(ds)
    return (fwd > 0).astype(float).where(fwd.notna())


def forward_relative_return(ds: Dataset) -> pd.DataFrame:
    """Market-adjusted log return over the next HORIZON days (backtest labels only, never a signal)."""
    return ds.memo(STATIC + "fwd_rel", lambda: ds.rel_log_price.shift(-C.HORIZON_DAYS) - ds.rel_log_price)

"""Quant engine: signals -> equal-weight score -> calibrated probability.

    score   = mean_k( sign_k * z_k )         1/N combination (Rapach, Strauss & Zhou 2010)
    p_raw   = sigmoid(a * score + b)         Platt scaling, fitted walk-forward
    p       = 0.5 + lam * (p_raw - 0.5)      shrink toward 0.5; lam minimises walk-forward Brier

No LLM is involved anywhere in this module, so every number is reproducible and backtestable.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from desk import config as C
from desk.data.loader import Dataset
from desk.quant import features as F

MIN_FIT_DATES = 6
LAMBDA_GRID = np.round(np.arange(0.0, 1.01, 0.05), 2)


def zscore(x: pd.Series) -> pd.Series:
    x = x.astype(float)
    sd = x.std()
    if not np.isfinite(sd) or sd == 0:
        return x * 0.0
    return ((x - x.mean()) / sd).clip(-3, 3)


def gate_signals(ics: dict[str, list[float]]) -> set[str]:
    """Keep a literature signal unless this dataset's own past says its sign is wrong.

    A signal is dropped only when its mean information coefficient (rank correlation
    with the next 4-week market-adjusted return, sign applied) is negative with a
    t-stat below -1 over at least 3 past dates. Otherwise the prior from the
    papers stands. This guards 1/N against one mis-signed signal dragging it down.
    """
    active = set()
    for name, values in ics.items():
        v = np.array([x for x in values if np.isfinite(x)])
        if len(v) >= 3 and v.std(ddof=1) > 0:
            t = v.mean() / (v.std(ddof=1) / np.sqrt(len(v)))
            if t < -1:
                continue
        active.add(name)
    return active


def combine(signals: pd.DataFrame, active: set[str] | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """Equal-weight combination of signed, z-scored signals (rows = companies)."""
    contrib = pd.DataFrame(index=signals.index)
    for name, sign in F.SIGNS.items():
        if name not in signals or (active is not None and name not in active):
            continue
        z = sign * zscore(signals[name])
        if name in F.MOMENTUM_SIGNALS:  # winner-driven momentum in India
            z = z.where(z >= 0, z * C.LOSER_MOMENTUM_WEIGHT)
        contrib[name] = z
    n = contrib.notna().sum(axis=1).replace(0, np.nan)
    score = contrib.sum(axis=1, min_count=1) / n
    return score.fillna(0.0), contrib.div(n, axis=0)


def _sigmoid(x):
    return 1 / (1 + np.exp(-x))


def fit_platt(scores: np.ndarray, labels: np.ndarray, l2: float = 1e-2) -> tuple[float, float]:
    """Logistic regression of label on score (Newton's method, tiny ridge for stability)."""
    a, b = 0.0, 0.0
    for _ in range(50):
        p = _sigmoid(a * scores + b)
        w = p * (1 - p)
        g = np.array([np.sum((p - labels) * scores) + l2 * a, np.sum(p - labels)])
        H = np.array([[np.sum(w * scores ** 2) + l2, np.sum(w * scores)],
                      [np.sum(w * scores), np.sum(w) + 1e-9]])
        step = np.linalg.solve(H, g)
        a, b = a - step[0], b - step[1]
        if np.abs(step).max() < 1e-8:
            break
    return float(a), float(b)


def brier(p, y) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


@dataclass
class Calibration:
    a: float
    b: float
    lam: float

    def apply(self, score: pd.Series) -> pd.Series:
        p = 0.5 + self.lam * (_sigmoid(self.a * score + self.b) - 0.5)
        return p.clip(C.PROB_FLOOR, C.PROB_CEIL)


@dataclass
class BacktestReport:
    dates: list
    brier_model: float
    brier_coinflip: float
    brier_base_rate: float
    n_forecasts: int
    lam: float
    signal_ic: dict
    active_signals: list = field(default_factory=list)
    calibration_table: list = field(default_factory=list)

    @property
    def skill_vs_coinflip(self) -> float:
        return 1 - self.brier_model / self.brier_coinflip


class QuantEngine:
    def __init__(self, ds: Dataset):
        self.ds = ds
        self.panels = F.price_panels(ds)
        self.panels["sue"] = F.sue_panel(ds)
        self.labels = F.forward_beat(ds)
        self.calibration: Calibration | None = None
        self.active: set[str] | None = None
        self.report: BacktestReport | None = None

    # ---- point-in-time signals -------------------------------------------
    def signals_at(self, date: pd.Timestamp) -> tuple[pd.DataFrame, dict | None]:
        sig = pd.DataFrame({name: panel.loc[date] for name, panel in self.panels.items()})
        exposure, macro_info = F.macro_exposure(self.ds, date)
        sig["macro"] = exposure if macro_info else np.nan
        return sig, macro_info

    def backtest_dates(self) -> list[pd.Timestamp]:
        dates = self.ds.close.index
        last = len(dates) - 1 - C.HORIZON_DAYS
        return [dates[i] for i in range(C.MIN_HISTORY_DAYS, last + 1, C.REBALANCE_EVERY)]

    # ---- walk-forward backtest + calibration ------------------------------
    def fit(self) -> BacktestReport:
        dates = self.backtest_dates()
        rel = F.relative_log_price(self.ds)
        fwd_ret = rel.shift(-C.HORIZON_DAYS) - rel
        sigs, labels, ics = [], [], {k: [] for k in F.SIGNS}
        for d in dates:
            sig, _ = self.signals_at(d)
            y = self.labels.loc[d]
            ok = y.notna()
            sigs.append(sig[ok])
            labels.append(y[ok].to_numpy())
            for name, sign in F.SIGNS.items():
                good = name in sig and sig[name].notna().sum() > 5 and sig[name].std() > 0
                ics[name].append(sign * sig[name].rank().corr(fwd_ret.loc[d].rank()) if good else np.nan)

        def scores_for(idx: range, active: set[str]) -> list[np.ndarray]:
            return [combine(sigs[i], active)[0].to_numpy() for i in idx]

        wf_p, wf_y, base_p = [], [], []
        for k in range(MIN_FIT_DATES, len(dates)):
            active = gate_signals({n: v[:k] for n, v in ics.items()})
            past = scores_for(range(k), active)
            a, b = fit_platt(np.concatenate(past), np.concatenate(labels[:k]))
            wf_p.append(_sigmoid(a * scores_for(range(k, k + 1), active)[0] + b))
            wf_y.append(labels[k])
            base_p.append(np.full(len(labels[k]), np.concatenate(labels[:k]).mean()))
        wf_p, wf_y, base_p = map(np.concatenate, (wf_p, wf_y, base_p))

        lam = min(LAMBDA_GRID, key=lambda l: brier(0.5 + l * (wf_p - 0.5), wf_y))
        final_p = np.clip(0.5 + lam * (wf_p - 0.5), C.PROB_FLOOR, C.PROB_CEIL)
        self.active = gate_signals(ics)
        a, b = fit_platt(np.concatenate(scores_for(range(len(dates)), self.active)), np.concatenate(labels))
        self.calibration = Calibration(a, b, float(lam))

        bins = np.linspace(C.PROB_FLOOR, C.PROB_CEIL, 6)
        table = []
        for lo, hi in zip(bins[:-1], bins[1:]):
            m = (final_p >= lo) & (final_p < hi)
            if m.sum():
                table.append(dict(bin=f"{lo:.2f}-{hi:.2f}", n=int(m.sum()),
                                  mean_forecast=round(float(final_p[m].mean()), 3),
                                  hit_rate=round(float(wf_y[m].mean()), 3)))
        self.report = BacktestReport(
            dates=[str(d.date()) for d in dates],
            brier_model=round(brier(final_p, wf_y), 4),
            brier_coinflip=0.25,
            brier_base_rate=round(brier(base_p, wf_y), 4),
            n_forecasts=int(len(wf_y)),
            lam=float(lam),
            signal_ic={k: round(float(np.nanmean(v)), 4) for k, v in ics.items() if np.isfinite(v).any()},
            active_signals=sorted(self.active),
            calibration_table=table,
        )
        return self.report

    # ---- forecast at T -----------------------------------------------------
    def forecast(self, at: pd.Timestamp | None = None) -> tuple[pd.DataFrame, dict | None]:
        if self.calibration is None:
            self.fit()
        at = at or self.ds.as_of
        sig, macro_info = self.signals_at(at)
        score, contrib = combine(sig, self.active)
        p = self.calibration.apply(score)
        out = pd.DataFrame({"company_id": score.index, "sector": [self.ds.sector_of(c) for c in score.index],
                            "score": score.round(4).values, "p_quant": p.round(4).values})
        out["drivers"] = [contrib.loc[c].dropna().round(4).to_dict() for c in score.index]
        out["signals"] = [sig.loc[c].dropna().round(4).to_dict() for c in score.index]
        return out.reset_index(drop=True), macro_info

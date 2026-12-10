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
from desk.quant.calibration import fit_calibrator, fit_platt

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


def signed_z(signals: pd.DataFrame) -> pd.DataFrame:
    """Every available signal z-scored across companies, sign applied, loser momentum halved.

    Columns follow `F.SIGNS` order. This is the expensive part of `combine`, and it does
    not depend on which signals are active, so the backtest computes it once per date.
    """
    out = {}
    for name, sign in F.SIGNS.items():
        if name not in signals:
            continue
        z = sign * zscore(signals[name])
        if name in F.MOMENTUM_SIGNALS:  # winner-driven momentum in India
            z = z.where(z >= 0, z * C.LOSER_MOMENTUM_WEIGHT)
        out[name] = z
    return pd.DataFrame(out, index=signals.index)


def combine_z(z: pd.DataFrame, active: set[str] | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """Equal-weight average of the active columns of a `signed_z` frame."""
    contrib = z if active is None else z[[c for c in z.columns if c in active]]
    n = contrib.notna().sum(axis=1).replace(0, np.nan)
    score = contrib.sum(axis=1, min_count=1) / n
    return score.fillna(0.0), contrib.div(n, axis=0)


def combine(signals: pd.DataFrame, active: set[str] | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """Equal-weight combination of signed, z-scored signals (rows = companies)."""
    return combine_z(signed_z(signals), active)


def _fast_scores(z: np.ndarray, cols: list[str], active: set[str]) -> np.ndarray:
    """NumPy version of `combine_z(...)[0]` for the walk-forward loop (same arithmetic)."""
    keep = [j for j, c in enumerate(cols) if c in active]
    sub = z[:, keep]
    n = np.sum(~np.isnan(sub), axis=1)
    total = np.nansum(sub, axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        score = total / np.where(n > 0, n, np.nan)
    return np.nan_to_num(score, nan=0.0)


def _sigmoid(x):
    return 1 / (1 + np.exp(-x))


def brier(p, y) -> float:
    p, y = np.asarray(p, float), np.asarray(y, float)
    return float(np.mean((p - y) ** 2))


@dataclass
class Calibration:
    a: float
    b: float
    lam: float
    method: str = "platt"
    fn: object = field(default=None, repr=False, compare=False)

    @classmethod
    def fitted(cls, method: str, scores: np.ndarray, labels: np.ndarray, lam: float) -> Calibration:
        a, b = fit_platt(scores, labels)
        fn = None if method == "platt" else fit_calibrator(method, scores, labels)
        return cls(a, b, lam, method, fn)

    def raw(self, score) -> np.ndarray:
        s = np.asarray(score, float)
        return self.fn(s) if callable(self.fn) else _sigmoid(self.a * s + self.b)

    def apply_array(self, score) -> np.ndarray:
        """NumPy version of `apply` (same arithmetic) for hot loops."""
        return np.clip(0.5 + self.lam * (self.raw(score) - 0.5), C.PROB_FLOOR, C.PROB_CEIL)

    def apply(self, score: pd.Series) -> pd.Series:
        p = 0.5 + self.lam * (pd.Series(self.raw(score), index=score.index) - 0.5)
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
    def __init__(self, ds: Dataset, method: str | None = None):
        self.ds = ds
        self.method = method or C.CALIBRATION_METHOD
        self.oos: dict[pd.Timestamp, pd.Series] = {}
        self.oos_y: dict[pd.Timestamp, np.ndarray] = {}
        self.wf: tuple[np.ndarray, np.ndarray, np.ndarray] | None = None
        self._ids: list[list[str]] = []
        self.panels = F.price_panels(ds)
        self.panels["sue"] = F.sue_panel(ds)
        self.labels = F.forward_beat(ds)
        self.calibration: Calibration | None = None
        self.active: set[str] | None = None
        self.report: BacktestReport | None = None
        self._signals: dict[pd.Timestamp, tuple[pd.DataFrame, dict | None]] = {}

    # ---- point-in-time signals -------------------------------------------
    def signals_at(self, date: pd.Timestamp) -> tuple[pd.DataFrame, dict | None]:
        """All signals for every company using only data up to `date` (memoised per date)."""
        if date not in self._signals:
            sig = pd.DataFrame({name: panel.loc[date] for name, panel in self.panels.items()})
            exposure, macro_info = F.macro_exposure(self.ds, date)
            sig["macro"] = exposure if macro_info else np.nan
            self._signals[date] = (sig, macro_info)
        return self._signals[date]

    def backtest_dates(self) -> list[pd.Timestamp]:
        dates = self.ds.close.index
        last = len(dates) - 1 - C.HORIZON_DAYS
        return [dates[i] for i in range(C.MIN_HISTORY_DAYS, last + 1, C.REBALANCE_EVERY)]

    # ---- walk-forward backtest + calibration ------------------------------
    def _collect(self, dates: list[pd.Timestamp]) -> tuple[list[np.ndarray], list[np.ndarray], dict, list[str]]:
        """Per date: signed z-scores and labels of companies with a known outcome, plus each
        signal's information coefficient (rank correlation with the forward return)."""
        fwd_ret = F.forward_relative_return(self.ds)
        zs, labels = [], []
        self._ids = []
        self._macro_eff: list[np.ndarray] = []
        ics: dict[str, list[float]] = {k: [] for k in F.SIGNS}
        cols: list[str] = []
        for d in dates:
            sig, info = self.signals_at(d)
            y = self.labels.loc[d]
            ok = y.notna()
            z = signed_z(sig[ok])
            cols = list(z.columns)
            zs.append(z.to_numpy())
            labels.append(y[ok].to_numpy())
            self._ids.append(list(z.index))
            self._macro_eff.append(self._macro_effect_at(d, sig, info).reindex(z.index).to_numpy())
            fwd_rank = fwd_ret.loc[d].rank()
            for name, sign in F.SIGNS.items():
                good = name in sig and sig[name].notna().sum() > 5 and sig[name].std() > 0
                ics[name].append(sign * sig[name].rank().corr(fwd_rank) if good else np.nan)
        return zs, labels, ics, cols

    def _walk_forward(self, zs: list[np.ndarray], labels: list[np.ndarray], ics: dict[str, list[float]],
                      cols: list[str]) -> tuple[list[np.ndarray], list[np.ndarray], list[np.ndarray]]:
        """Refit the sign gate and the calibrator at every date using only earlier dates.
        Returns per-date lists (raw calibrated p, labels, base-rate p), dates MIN_FIT_DATES onward."""
        wf_p, wf_y, base_p = [], [], []
        for k in range(MIN_FIT_DATES, len(zs)):
            active = gate_signals({n: v[:k] for n, v in ics.items()}) - {"macro"}
            past = np.concatenate([_fast_scores(zs[i], cols, active) for i in range(k)])
            past_y = np.concatenate(labels[:k])
            cal = fit_calibrator(self.method, past, past_y)
            wf_p.append(cal(_fast_scores(zs[k], cols, active)))
            wf_y.append(labels[k])
            base_p.append(np.full(len(labels[k]), past_y.mean()))
        return wf_p, wf_y, base_p

    @staticmethod
    def _rolling_lambda(wf_p: list[np.ndarray], wf_y: list[np.ndarray]) -> list[float]:
        """Shrinkage chosen at each date from earlier walk-forward forecasts only (strictly
        out-of-sample). With no history the forecast is shrunk all the way to 0.5."""
        lams = []
        for k in range(len(wf_p)):
            if k < 2:
                lams.append(0.0)
                continue
            p, y = np.concatenate(wf_p[:k]), np.concatenate(wf_y[:k])
            lams.append(float(min(LAMBDA_GRID, key=lambda l: brier(0.5 + l * (p - 0.5), y))))
        return lams

    @staticmethod
    def _calibration_table(p: np.ndarray, y: np.ndarray) -> list[dict]:
        bins = np.linspace(C.PROB_FLOOR, C.PROB_CEIL, 6)
        table = []
        for lo, hi in zip(bins[:-1], bins[1:], strict=True):
            m = (p >= lo) & (p < hi)
            if m.sum():
                table.append(dict(bin=f"{lo:.2f}-{hi:.2f}", n=int(m.sum()),
                                  mean_forecast=round(float(p[m].mean()), 3),
                                  hit_rate=round(float(y[m].mean()), 3)))
        return table

    def fit(self) -> BacktestReport:
        dates = self.backtest_dates()
        zs, labels, ics, cols = self._collect(dates)
        wf_list, wf_y_list, base_list = self._walk_forward(zs, labels, ics, cols)
        wf_p, wf_y, base_p = np.concatenate(wf_list), np.concatenate(wf_y_list), np.concatenate(base_list)

        # The RBI event effect is a fixed rule (features.macro_effect), added after the shrinkage so
        # the backtest scores exactly what forecast() publishes.
        eff_list = self._macro_eff[MIN_FIT_DATES:]
        eff = np.concatenate(eff_list)
        lam = min(LAMBDA_GRID, key=lambda l: brier(0.5 + l * (wf_p - 0.5), wf_y))
        final_p = np.clip(0.5 + lam * (wf_p - 0.5) + eff, C.PROB_FLOOR, C.PROB_CEIL)
        # Strictly out-of-sample version (shrinkage also chosen from the past only): used by the
        # benchmark and the walk-forward portfolio backtest, so neither sees the future.
        lams = self._rolling_lambda(wf_list, wf_y_list)
        oos_dates = dates[MIN_FIT_DATES:]
        self.oos = {
            d: pd.Series(np.clip(0.5 + lk * (pk - 0.5) + ek, C.PROB_FLOOR, C.PROB_CEIL), index=ids)
            for d, lk, pk, ek, ids in zip(oos_dates, lams, wf_list, eff_list, self._ids[MIN_FIT_DATES:],
                                          strict=True)}
        self.oos_y = dict(zip(oos_dates, wf_y_list, strict=True))
        self.wf = (final_p, wf_y, base_p)
        self.active = gate_signals(ics) - {"macro"}
        all_scores = np.concatenate([_fast_scores(z, cols, self.active) for z in zs])
        self.calibration = Calibration.fitted(self.method, all_scores, np.concatenate(labels), float(lam))
        self.report = BacktestReport(
            dates=[str(d.date()) for d in dates],
            brier_model=round(brier(final_p, wf_y), 4),
            brier_coinflip=0.25,
            brier_base_rate=round(brier(base_p, wf_y), 4),
            n_forecasts=int(len(wf_y)),
            lam=float(lam),
            signal_ic={k: round(float(np.nanmean(v)), 4) for k, v in ics.items() if np.isfinite(v).any()},
            active_signals=sorted(self.active),
            calibration_table=self._calibration_table(final_p, wf_y),
        )
        return self.report

    # ---- forecast at T -----------------------------------------------------
    def probabilities(self, at: pd.Timestamp) -> tuple[pd.Series, pd.Series, pd.DataFrame]:
        """(calibrated probability, raw score, per-signal contributions) for every company at `at`."""
        if self.calibration is None:
            self.fit()
        calibration = self.calibration
        if calibration is None:  # pragma: no cover  fit() always sets it
            raise RuntimeError("calibration failed")
        sig, info = self.signals_at(at)
        score, contrib = combine(sig, self.active)
        effect = self._macro_effect_at(at, sig, info).reindex(score.index).fillna(0.0)
        p = (calibration.apply(score) + effect).clip(C.PROB_FLOOR, C.PROB_CEIL)
        return p, score, contrib

    def _macro_effect_at(self, at: pd.Timestamp, sig: pd.DataFrame, info: dict | None) -> pd.Series:
        """Probability shift from a recent RBI surprise (zero when there is none). A fixed rule from
        the sector event study, kept outside the calibrated score: see features.macro_effect."""
        if not info:
            return pd.Series(0.0, index=sig.index)
        return F.macro_effect(self.ds, at, sig["macro"]).reindex(sig.index).fillna(0.0)

    def forecast(self, at: pd.Timestamp | None = None) -> tuple[pd.DataFrame, dict | None]:
        at = at or self.ds.as_of
        p, score, contrib = self.probabilities(at)
        sig, macro_info = self.signals_at(at)
        effect = self._macro_effect_at(at, sig, macro_info)
        ids = list(score.index)
        out = pd.DataFrame({"company_id": ids, "sector": [self.ds.sector_of(c) for c in ids],
                            "score": score.round(4).values, "p_quant": p.round(4).values})
        out["macro_effect"] = effect.reindex(ids).fillna(0.0).round(4).values
        out["drivers"] = [contrib.loc[c].dropna().round(4).to_dict() for c in ids]
        out["signals"] = [sig.loc[c].dropna().round(4).to_dict() for c in ids]
        return out.reset_index(drop=True), macro_info

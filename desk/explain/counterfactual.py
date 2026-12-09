"""Counterfactual explanations: "what would have to change for this view to flip?"

Wachter, Mittelstadt & Russell (2017) argue that the most useful explanation of an automated
decision is the smallest change to the inputs that would change it. Our quant score is a plain
average of signed z-scores, so the counterfactual is exact, not approximated:

    p_final = clip(cal(score) + news_adjustment)     score = (1/n) * sum_k z_k
    flip    : find score* with cal(score*) + news_adjustment = 50%  (bisection, any calibrator)
    signal  : the signal now pushing hardest toward the lean would have to move by n * (score* - score)
    news    : each day of verified opposite news moves p by EVENT_STEP, capped at MAX_EVENT_ADJUSTMENT

Shown in plain words on every card (English and Hindi), next to the frequency "about N in 10"
(Gigerenzer & Hoffrage 1995) and, in the app, a 100-dot icon array (Galesic et al. 2009).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from desk import config as C
from desk.agents.debate import EVENT_STEP
from desk.quant.features import MOMENTUM_SIGNALS
from desk.quant.model import Calibration

Z_LIMIT = 3.0  # z-scores are clipped at +/-3, so a larger move is not possible for one signal


@dataclass(frozen=True)
class Flip:
    lean: int                     # +1 positive, -1 negative, 0 none
    margin: float                 # |p_final - 0.5|
    quant_can_flip: bool          # False when the calibration cannot reach 50% (e.g. fully shrunk)
    signal: str | None = None     # signal pushing hardest toward the lean
    z_now: float = 0.0            # its signed z-score now (sign applied, before averaging)
    z_needed: float = 0.0         # value at which the lean flips, other things equal
    one_signal_enough: bool = False
    news_days_needed: int | None = None   # days of verified opposite news that would flip it; None = cannot


def _p(cal: Calibration, score: float, adj: float) -> float:
    q = float(cal.apply_array(np.array([score]))[0])
    return min(C.PROB_CEIL, max(C.PROB_FLOOR, q + adj))


def flip_score(cal: Calibration, adj: float, lo: float = -Z_LIMIT, hi: float = Z_LIMIT) -> float | None:
    """Score at which p_final crosses 50%, or None if it never does inside [lo, hi]."""
    f_lo, f_hi = _p(cal, lo, adj) - 0.5, _p(cal, hi, adj) - 0.5
    if f_lo == f_hi or f_lo * f_hi > 0:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        f_mid = _p(cal, mid, adj) - 0.5
        if (f_mid > 0) == (f_hi > 0):
            hi, f_hi = mid, f_mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def _raw(name: str, effective: float) -> float:
    """Invert the loser-momentum half weight: effective = raw if raw >= 0 else w * raw."""
    return effective / C.LOSER_MOMENTUM_WEIGHT if name in MOMENTUM_SIGNALS and effective < 0 else effective


def compute(p_final: float, adjustment: float, score: float, contrib: dict[str, float],
            cal: Calibration, targets: dict[float, float | None] | None = None) -> Flip:
    """`targets` caches flip scores by news adjustment (the same for most companies)."""
    p_final, adjustment, score = float(p_final), float(adjustment), float(score)
    lean = int(p_final > 0.5) - int(p_final < 0.5)
    margin = abs(p_final - 0.5)
    news_room = C.MAX_EVENT_ADJUSTMENT + lean * adjustment       # how far news could still push against the lean
    news_days = math.ceil(margin / EVENT_STEP - 1e-9) if lean and margin < news_room else None
    if not lean:
        return Flip(0, 0.0, True, news_days_needed=None)
    key = round(adjustment, 6)
    if targets is None or key not in targets:
        found = flip_score(cal, adjustment)
        if targets is not None:
            targets[key] = found
    target = targets[key] if targets is not None else found
    if target is None or not contrib:
        return Flip(lean, margin, False, news_days_needed=news_days)
    n = len(contrib)
    toward = {k: v for k, v in contrib.items() if v * lean > 0}
    name = max(toward, key=lambda k: abs(toward[k])) if toward else max(contrib, key=lambda k: abs(contrib[k]))
    eff_now = contrib[name] * n
    z_now = _raw(name, eff_now)
    z_needed = _raw(name, eff_now + (target - score) * n)
    return Flip(lean, margin, True, name, round(z_now, 2), round(z_needed, 2), abs(z_needed) <= Z_LIMIT,
                news_days)

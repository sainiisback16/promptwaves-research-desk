"""Score -> probability calibrators, compared in `bench/forecast.py`.

    platt        logistic regression on the score (Platt 1999); 2 parameters, smooth, can
                 extrapolate wrongly if the score-probability link is not logistic
    isotonic     monotone step function fitted by pool-adjacent-violators (Zadrozny & Elkan 2002);
                 flexible, overfits small samples
    venn_abers   inductive Venn-Abers predictor (Vovk & Petej 2014; Vovk et al. 2015): two
                 isotonic fits, with the test point added once as a 0 and once as a 1, give an
                 interval [p0, p1] that is guaranteed well calibrated under exchangeability;
                 merged into one number with p1 / (1 - p0 + p1) (minimax for log loss)

The isotonic step uses SciPy's compiled PAVA (scipy.optimize.isotonic_regression).
"""
from __future__ import annotations

from collections.abc import Callable

import numpy as np
from scipy.optimize import isotonic_regression

Calibrator = Callable[[np.ndarray], np.ndarray]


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


def platt(scores: np.ndarray, labels: np.ndarray) -> Calibrator:
    a, b = fit_platt(scores, labels)
    return lambda s: _sigmoid(a * np.asarray(s, float) + b)


def isotonic(scores: np.ndarray, labels: np.ndarray) -> Calibrator:
    order = np.argsort(scores, kind="stable")
    x = np.asarray(scores, float)[order]
    fitted = isotonic_regression(np.asarray(labels, float)[order]).x
    return lambda s: np.interp(np.asarray(s, float), x, fitted)


def venn_abers_interval(cal_scores: np.ndarray, cal_labels: np.ndarray,
                        test_scores: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(p0, p1) for every test score. Points sharing an insertion position share the result."""
    order = np.argsort(cal_scores, kind="stable")
    s = np.asarray(cal_scores, float)[order]
    y = np.asarray(cal_labels, float)[order]
    test = np.asarray(test_scores, float)
    pos = np.searchsorted(s, test, side="right")
    p0, p1 = np.empty(len(test)), np.empty(len(test))
    for k in np.unique(pos):
        out = []
        for label in (0.0, 1.0):
            seq = np.concatenate([y[:k], [label], y[k:]])
            out.append(isotonic_regression(seq).x[k])
        p0[pos == k], p1[pos == k] = out
    return p0, p1


def venn_abers(scores: np.ndarray, labels: np.ndarray) -> Calibrator:
    cal_s, cal_y = np.asarray(scores, float).copy(), np.asarray(labels, float).copy()

    def apply(s: np.ndarray) -> np.ndarray:
        p0, p1 = venn_abers_interval(cal_s, cal_y, np.atleast_1d(np.asarray(s, float)))
        return p1 / (1 - p0 + p1)
    return apply


METHODS: dict[str, Callable[[np.ndarray, np.ndarray], Calibrator]] = {
    "platt": platt, "isotonic": isotonic, "venn_abers": venn_abers}


def fit_calibrator(method: str, scores: np.ndarray, labels: np.ndarray) -> Calibrator:
    if method not in METHODS:
        raise ValueError(f"unknown calibration method: {method}")
    return METHODS[method](np.asarray(scores, float), np.asarray(labels, float))

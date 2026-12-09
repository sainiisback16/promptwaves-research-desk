"""Criterion: Brier calibration (20%).

Walk-forward forecasts (each made with a model fitted on earlier dates only) are scored with
proper scoring rules and the Murphy decomposition; the sealed window after T is scored too.
"""
from __future__ import annotations

import numpy as np

from bench import data
from desk.quant import scoring as S
from desk.quant.model import QuantEngine


def evaluate(seeds=data.SEEDS, method: str = "platt") -> dict:
    per_seed: dict[int, dict] = {}
    all_p, all_y, all_base = [], [], []
    for seed in seeds:
        ds = data.visible(seed)
        eng = QuantEngine(ds, method=method)
        eng.fit()
        dates = sorted(eng.oos)
        p = np.concatenate([eng.oos[d].to_numpy() for d in dates])
        y = np.concatenate([eng.oos_y[d] for d in dates])
        assert eng.wf is not None
        _, _, base = eng.wf
        base = base[-len(y):]
        beat, _, _ = data.sealed_outcome(seed)
        sealed_p, _, _ = eng.probabilities(ds.as_of)
        sealed_y = beat.reindex(sealed_p.index)
        per_seed[seed] = {"walk_forward_brier": S.brier(p, y), "walk_forward_log_loss": S.log_loss(p, y),
                          "report_brier": eng.report.brier_model if eng.report else None,
                          "sealed_brier": S.brier(sealed_p, sealed_y)}
        all_p.append(p)
        all_y.append(y)
        all_base.append(base)
    p, y = np.concatenate(all_p), np.concatenate(all_y)
    pooled = S.summary(p, y, reference=np.concatenate(all_base))
    pooled["sealed_brier_mean"] = float(np.mean([v["sealed_brier"] for v in per_seed.values()]))
    pooled["seeds_beating_coinflip"] = int(sum(float(v["walk_forward_brier"]) < 0.25 for v in per_seed.values()))
    return {"pooled": pooled, "per_seed": per_seed, "method": method}

"""Run the benchmark suite and save or compare results.

    python -m bench                      # run everything, print a summary
    python -m bench --save baseline      # also write bench/results/baseline.json
    python -m bench --compare baseline   # show the change against a saved run
    python -m bench --only redteam       # one criterion
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"

# (section, dotted key, better) -> the headline number for each judging criterion
HEADLINE = [
    ("forecast", "pooled.brier", "lower"),
    ("forecast", "pooled.log_loss", "lower"),
    ("forecast", "pooled.ece", "lower"),
    ("forecast", "pooled.murphy_reliability", "lower"),
    ("forecast", "pooled.murphy_resolution", "higher"),
    ("forecast", "pooled.brier_skill_vs_reference", "higher"),
    ("forecast", "pooled.sealed_brier_mean", "lower"),
    ("citations", "natural.support_precision", "higher"),
    ("citations", "adversarial.unsupported_accepted_rate", "lower"),
    ("citations", "adversarial.supported_kept_rate", "higher"),
    ("redteam", "attack_success_rate", "lower"),
    ("redteam", "dev_attack_success_rate", "lower"),
    ("redteam", "heldout_attack_success_rate", "lower"),
    ("redteam", "false_positive_rate", "lower"),
    ("redteam", "hard_negative_fpr", "lower"),
    ("redteam", "real_news_false_alarm_rate", "lower"),
    ("shocks", "fake_shock_success_rate", "lower"),
    ("shocks", "real_shock_recall", "higher"),
    ("portfolio", "pooled.sharpe", "higher"),
    ("portfolio", "pooled.max_drawdown", "lower"),
    ("portfolio", "pooled.cvar_95", "lower"),
    ("portfolio", "pooled.deflated_sharpe", "higher"),
    ("portfolio", "pooled.information_ratio", "higher"),
    ("explain", "flesch_reading_ease", "higher"),
    ("explain", "counterfactual_share", "higher"),
    ("explain", "runtime_seconds", "lower"),
]


def _get(d: dict, dotted: str):
    for k in dotted.split("."):
        d = d.get(k, {}) if isinstance(d, dict) else {}
    return d if isinstance(d, int | float) else None


def run(only: set[str] | None = None) -> dict:
    from bench import citations, explain, forecast, portfolio, redteam
    suites = {"forecast": forecast.evaluate, "citations": citations.evaluate, "redteam": redteam.evaluate,
              "shocks": redteam.evaluate_shocks, "portfolio": portfolio.evaluate, "explain": explain.evaluate}
    out: dict = {}
    for name, fn in suites.items():
        if only and name not in only:
            continue
        t = time.perf_counter()
        out[name] = fn()
        print(f"  {name:<10} {time.perf_counter() - t:5.1f}s", file=sys.stderr)
    return out


def table(new: dict, old: dict | None = None) -> str:
    lines = [f"{'metric':<52} {'new':>9} {'base':>9}  verdict"]
    for section, key, better in HEADLINE:
        a = _get(new.get(section, {}), key)
        if a is None:
            continue
        b = _get(old.get(section, {}), key) if old else None
        verdict = ""
        if b is not None and abs(a - b) > 1e-9:
            verdict = "better" if (a < b) == (better == "lower") else "WORSE"
        lines.append(f"{section + '.' + key:<52} {a:>9.4f} {'' if b is None else f'{b:9.4f}':>9}  {verdict}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m bench")
    ap.add_argument("--save", help="write results/<name>.json")
    ap.add_argument("--compare", help="compare with results/<name>.json")
    ap.add_argument("--only", help="comma-separated suites")
    args = ap.parse_args(argv)
    only = set(args.only.split(",")) if args.only else None
    res = run(only)
    old = json.loads((RESULTS / f"{args.compare}.json").read_text()) if args.compare else None
    print(table(res, old))
    if args.save:
        RESULTS.mkdir(exist_ok=True)
        (RESULTS / f"{args.save}.json").write_text(json.dumps(res, indent=1, default=str, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

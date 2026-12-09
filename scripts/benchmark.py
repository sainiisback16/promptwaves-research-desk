"""Time and memory benchmark for every stage of the desk (offline mode, no API calls).

    python scripts/benchmark.py            # prints a Markdown table
    python scripts/benchmark.py --json     # machine-readable

Peak memory is measured with `tracemalloc` (Python allocations, incl. numpy/pandas buffers).
Results are recorded in PERFORMANCE.md.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import tracemalloc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from desk.data.loader import load  # noqa: E402
from desk.firewall.rumour import screen_all  # noqa: E402
from desk.pipeline import Desk, make_live_item  # noqa: E402
from desk.quant.model import QuantEngine  # noqa: E402
from desk.risk import portfolio as P  # noqa: E402

RBI_HIKE = ("The Monetary Policy Committee decided to increase the policy repo rate by 25 basis points. "
            "Markets had expected a change of 0 basis points.")


def measure(fn, memory: bool):
    """Time with tracing off (tracing slows Python ~3x), then optionally re-run traced for peak memory."""
    t0 = time.perf_counter()
    out = fn()
    dt = time.perf_counter() - t0
    if not memory:
        return out, dt, float("nan")
    tracemalloc.start()
    fn()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return out, dt, peak / 2**20


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="mock")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--no-memory", action="store_true", help="skip the traced pass (faster)")
    args = ap.parse_args()
    rows = []

    def stage(name, fn, memory=not args.no_memory):
        out, dt, mb = measure(fn, memory)
        rows.append({"stage": name, "seconds": round(dt, 3), "peak_mb": round(mb, 1)})
        return out

    ds = stage("load dataset", lambda: load(args.data))
    eng = stage("features (all signal panels)", lambda: QuantEngine(ds))
    stage("walk-forward fit + calibration", eng.fit, memory=False)
    stage("forecast at T", eng.forecast)
    stage("firewall (all documents)", lambda: screen_all(ds))
    desk = Desk(ds, engine=eng)
    res = stage("research + debate + portfolio + stress", lambda: desk.run(policy_backtest=False))
    stage("policy backtest", lambda: P.backtest_policy(eng), memory=False)

    def shock():
        doc, macro = make_live_item(ds, RBI_HIKE, None, "RBI", "regulator", "macro", 1)
        new = desk.rebased(ds.with_documents([doc], macro))
        q, _ = new.engine.forecast()
        return new.run(companies=list(q["company_id"][:5]), policy_backtest=False)
    stage("live Market Shock re-run (RBI hike)", shock)

    def full():
        d2 = load(args.data)
        return Desk(d2).run()
    stage("FULL offline run (fresh, end to end)", full)

    if args.json:
        print(json.dumps(rows, indent=1))
        return
    print("| Stage | Time (s) | Peak memory (MB) |\n|---|---|---|")
    for r in rows:
        print(f"| {r['stage']} | {r['seconds']} | {r['peak_mb']} |")
    print(f"\nfacts={len(res.store.facts)} positions={len(res.portfolio)}")


if __name__ == "__main__":
    main()

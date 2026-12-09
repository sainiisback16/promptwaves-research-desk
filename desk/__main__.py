"""CLI:  python -m desk run [--data mock] [--llm offline|gemini]"""
from __future__ import annotations

import argparse
import os
import time

from desk.data.loader import load
from desk.pipeline import Desk, write_outputs


def main() -> None:
    ap = argparse.ArgumentParser(prog="desk")
    sub = ap.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="run the full desk and write outputs/")
    run.add_argument("--data", default=os.getenv("DESK_DATA", "mock"))
    run.add_argument("--llm", default=None, help="offline (default) or gemini")
    args = ap.parse_args()
    if args.llm:
        os.environ["DESK_LLM"] = args.llm
    t0 = time.time()
    ds = load(args.data)
    desk = Desk(ds)
    res = desk.run()
    write_outputs(res, ds)
    bt = res.backtest
    print(f"dataset={ds.name} T={ds.as_of.date()} companies={len(ds.company_ids)} llm={res.llm}")
    print(f"walk-forward Brier {bt['brier_model']} (coin flip 0.25, base rate {bt['brier_base_rate']}) "
          f"over {bt['n_forecasts']} forecasts")
    print(f"portfolio: {len(res.portfolio)} positions, cash {res.limits['cash']:.0%}; "
          f"facts cited: {len(res.store.facts)}; LLM calls {desk.llm.calls}, cache hits {desk.llm.cache_hits}")
    print(f"wrote outputs/ in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()

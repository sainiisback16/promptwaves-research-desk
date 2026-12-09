"""Score outputs/forecasts.csv and outputs/portfolio.csv against the sealed future.

Only for the mock dataset (data/mock_future holds the 40 days after T). With the official
dataset the organisers hold the sealed weeks; this script shows how we would be judged.

    python scripts/score_sealed.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from desk import config as C  # noqa: E402
from desk.data.loader import load  # noqa: E402


def main() -> None:
    seen, future = load("mock"), load("mock_future")
    T = seen.as_of
    dates = future.close.index
    end = dates[dates.searchsorted(T) + C.HORIZON_DAYS]
    stock = future.close.loc[end] / future.close.loc[T] - 1
    index = future.index_close.loc[end] / future.index_close.loc[T] - 1
    beat = (stock > index).astype(float)
    f = pd.read_csv(ROOT / "outputs" / "forecasts.csv").set_index("company_id")
    y = beat.reindex(f.index)
    brier = float(np.mean((f["p_final"] - y) ** 2))
    print(f"Sealed window: {T.date()} -> {end.date()}  ({C.HORIZON_DAYS} trading days)")
    print(f"Brier (final p): {brier:.4f}   coin flip: 0.2500   hit rate of 'beat index': {y.mean():.2f}")
    port = pd.read_csv(ROOT / "outputs" / "portfolio.csv")
    if len(port):
        r = float((port["weight"] * stock.reindex(port["company_id"]).values).sum())
        print(f"Paper portfolio return: {r:+.2%}   index: {index:+.2%}")


if __name__ == "__main__":
    main()

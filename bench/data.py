"""Benchmark datasets: the shipped mock (seed 7) plus extra seeds of the same generator.

Several seeds stop us tuning to one synthetic market: a method has to win on most of them.
Generated on first use into bench/.data/ (git-ignored), about a second per seed.
"""
from __future__ import annotations

import contextlib
import io
from functools import lru_cache
from pathlib import Path

import pandas as pd

from desk import config as C
from desk.data.loader import Dataset, load

ROOT = Path(__file__).resolve().parent
DATA_ROOT = ROOT / ".data"
SEEDS = (7, 11, 23, 42, 101)


def _ensure(seed: int) -> tuple[str, Path]:
    if seed == 7:
        return "mock", C.DATA_DIR
    name = f"seed{seed}"
    if not (DATA_ROOT / name / "prices.csv").is_file():
        from scripts.make_mock_data import main as make
        with contextlib.redirect_stdout(io.StringIO()):
            make(DATA_ROOT, seed=seed, name=name)
    return name, DATA_ROOT


@lru_cache(maxsize=16)
def visible(seed: int) -> Dataset:
    name, root = _ensure(seed)
    return load(name, root)


@lru_cache(maxsize=16)
def sealed_outcome(seed: int) -> tuple[pd.Series, pd.Series, float]:
    """(beat-the-index label, stock return, index return) over the HORIZON after T."""
    name, root = _ensure(seed)
    seen, future = visible(seed), load(f"{name}_future", root)
    T = seen.as_of
    dates = future.close.index
    end = dates[dates.searchsorted(T) + C.HORIZON_DAYS]
    stock = future.close.loc[end] / future.close.loc[T] - 1
    index = float(future.index_close.loc[end] / future.index_close.loc[T] - 1)
    return (stock > index).astype(float), stock, index

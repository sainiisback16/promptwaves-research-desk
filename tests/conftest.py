"""Shared fixtures.

* `tiny` - a 6-company, 400-day dataset built in memory in milliseconds, for fast unit tests.
* `ds`, `desk`, `result` - the full mock dataset (50 companies), for integration tests.

No test touches the network: the LLM runs offline or through `FakeProvider`.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("DESK_DATA", "mock")  # tests use the synthetic dataset unless they say otherwise

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from desk.data.loader import Dataset, load  # noqa: E402
from desk.pipeline import Desk  # noqa: E402
from tests.factories import make_tiny  # noqa: E402


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    """Every test runs offline unless it injects its own provider."""
    monkeypatch.setenv("DESK_LLM", "offline")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


@pytest.fixture
def tiny() -> Dataset:
    return make_tiny()


@pytest.fixture(scope="session")
def ds():
    if not (ROOT / "data" / "mock").exists():
        from scripts.make_mock_data import main
        main()
    return load("mock")


@pytest.fixture(scope="session")
def desk(ds):
    d = Desk(ds)
    d.engine.fit()
    return d


@pytest.fixture(scope="session")
def result(desk):
    return desk.run(policy_backtest=False)

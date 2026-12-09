import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from desk.data.loader import load  # noqa: E402
from desk.pipeline import Desk  # noqa: E402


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

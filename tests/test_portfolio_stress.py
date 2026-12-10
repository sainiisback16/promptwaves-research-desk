"""Paper portfolio limits and stress tests."""
import numpy as np
import pandas as pd

from desk import config as C
from desk.quant.model import MIN_FIT_DATES
from desk.risk import portfolio as P
from desk.risk import stress


def _forecasts(tiny, probs):
    return pd.DataFrame({"company_id": tiny.company_ids, "sector": [tiny.sector_of(c) for c in tiny.company_ids],
                         "p_final": probs})


def test_limits_hold_even_when_everything_looks_great(tiny):
    port = P.build(_forecasts(tiny, [0.75] * 6), tiny)
    lim = P.check_limits(port)
    assert lim["position_limit_ok"] and lim["sector_limit_ok"] and lim["cash_ok"]
    assert port.groupby("sector")["weight"].sum().max() <= C.MAX_SECTOR + 1e-9


def test_no_edge_means_all_cash(tiny):
    port = P.build(_forecasts(tiny, [0.5] * 6), tiny)
    assert port.empty and P.check_limits(port)["cash"] == 1.0
    assert stress.run(port, tiny) == {"scenarios": {}, "monte_carlo": {}, "breach": False}


def test_only_confident_names_are_held(tiny):
    port = P.build(_forecasts(tiny, [0.52, 0.60, 0.40, 0.55, 0.50, 0.53]), tiny)
    assert set(port["company_id"]) == {"B02", "B04", "B06"}


def test_monte_carlo_is_reproducible_and_vectorised():
    rng = np.random.default_rng(0)
    rets = rng.normal(0, 0.01, (300, 3))
    w = np.array([0.3, 0.3, 0.3])
    r1, d1 = stress.monte_carlo(rets, w, seed=5, n_paths=500)
    r2, d2 = stress.monte_carlo(rets, w, seed=5, n_paths=500)
    np.testing.assert_array_equal(r1, r2)
    assert r1.shape == (500,) and (d1 >= 0).all() and (d1 <= 1).all()
    # same as a slow path-by-path loop
    starts = np.random.default_rng(5).integers(0, len(rets) - C.HORIZON_DAYS, 500)
    slow = [np.prod(1 + rets[s:s + C.HORIZON_DAYS] @ w) - 1 for s in starts]
    np.testing.assert_allclose(r1, slow)


def test_stress_scenarios_on_a_hand_built_portfolio(tiny):
    port = pd.DataFrame({"company_id": ["B01", "B04"], "sector": ["Banking", "IT"], "weight": [0.1, 0.1],
                         "p": [0.6, 0.6], "daily_vol": [0.01, 0.01]})
    st = stress.run(port, tiny)
    assert np.isclose(st["scenarios"]["Largest sector (Banking) falls 20%"], -0.02)
    assert st["monte_carlo"]["paths"] == stress.N_PATHS and not st["breach"]


def test_mock_portfolio_limits_and_policy(result, desk):
    lim = result.limits
    assert lim["position_limit_ok"] and lim["sector_limit_ok"] and lim["cash_ok"]
    pol = P.backtest_policy(desk.engine)
    # Walk-forward: only dates after the first MIN_FIT_DATES have an out-of-sample forecast.
    assert pol["walk_forward"] and pol["periods"] == len(desk.engine.backtest_dates()) - MIN_FIT_DATES
    assert set(pol["portfolio"]) == {"total_return", "sharpe", "max_drawdown", "cvar_95"}
    first = desk.engine.oos[min(desk.engine.oos)]
    assert (first == 0.5).all()  # no past forecasts yet -> fully shrunk -> no position
    ins = P.backtest_policy(desk.engine, in_sample=True)
    assert ins["periods"] == len(desk.engine.backtest_dates()) and not ins["walk_forward"]


def test_core_satellite_keeps_limits_and_never_sits_idle_without_an_edge():
    import pandas as pd

    from desk import config as C
    from desk.risk import portfolio as P
    ids = [f"S{i:02d}" for i in range(12)]
    sectors = ["A", "B", "C", "D"] * 3
    flat = pd.DataFrame({"company_id": ids, "sector": sectors, "p_final": [0.5] * 12})

    class DS:  # only what daily_vol needs
        pass
    ds = DS()
    ds.close = pd.DataFrame(100.0 + pd.DataFrame(range(80)).to_numpy().repeat(12, axis=1) * 0.1, columns=ids)
    ds.memo = lambda key, fn: fn()
    port = P.build_core_satellite(flat, ds)
    lim = P.check_limits(port)
    assert len(port) == 12 and lim["position_limit_ok"] and lim["sector_limit_ok"] and lim["cash_ok"]
    assert abs(port["weight"].sum() - (1 - C.MIN_CASH)) < 1e-3
    lagging = flat.assign(p_final=[0.40] + [0.5] * 11)
    assert "S00" not in set(P.build_core_satellite(lagging, ds)["company_id"])


def test_drawdown_multiplier_scales_exposure_down_as_the_portfolio_falls():
    from desk.risk.portfolio import drawdown_multiplier
    assert drawdown_multiplier([]) == 1.0
    assert drawdown_multiplier([1.05, 1.10]) == 1.0                       # at a new high
    assert abs(drawdown_multiplier([1.0, 0.95], limit=0.15) - (1 - 0.05 / 0.15)) < 1e-9
    assert drawdown_multiplier([1.0, 0.80], limit=0.15) == 0.0             # beyond the limit: all cash
    assert drawdown_multiplier([2.0] + [1.0] * 13, limit=0.15, lookback=13) == 1.0  # old peak forgotten

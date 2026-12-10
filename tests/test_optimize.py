"""Portfolio optimisers: Ledoit-Wolf shrinkage and the CVaR / min-variance builders keep every limit."""
import numpy as np
import pytest

from desk import config as C
from desk.risk import optimize as O
from desk.risk import portfolio as P


def test_ledoit_wolf_is_well_conditioned_and_shrinks_more_with_less_data():
    rng = np.random.default_rng(0)
    factor = rng.normal(size=(2000, 1))
    big = 0.8 * factor + 0.6 * rng.normal(size=(2000, 20))   # strongly correlated: identity is a poor target
    small = big[:25]
    cov_big, s_big = O.ledoit_wolf(big)
    cov_small, s_small = O.ledoit_wolf(small)
    assert 0 <= s_big < s_small <= 1
    assert np.linalg.eigvalsh(cov_small).min() > 0          # sample cov of 25 x 20 is near-singular
    assert np.allclose(cov_big, cov_big.T)


@pytest.mark.parametrize("risk", ["min_var_lw", "min_cvar"])
def test_optimised_portfolio_keeps_limits_and_the_rules_edge(result, ds, risk):
    f = result.forecasts.copy()
    f["p_final"] = np.linspace(0.45, 0.70, len(f))            # enough names above the holding threshold
    rule = P.build(f, ds)
    opt = O.build_optimised(f, ds, risk=risk)
    lim = P.check_limits(opt)
    assert lim["position_limit_ok"] and lim["sector_limit_ok"] and lim["cash_ok"]
    vol = P.daily_vol(ds)
    p = f.set_index("company_id")["p_final"]

    def edge(port):
        w = port.set_index("company_id")["weight"]
        return float((O._expected_edge(p[w.index], vol[w.index]) * w).sum())
    assert edge(opt) >= edge(rule) - 1e-3


def test_optimiser_falls_back_to_rule_without_enough_names(result, ds):
    f = result.forecasts.copy()
    f["p_final"] = 0.5
    assert O.build_optimised(f, ds).empty
    with pytest.raises(ValueError):
        f["p_final"] = np.linspace(0.45, 0.70, len(f))
        O.build_optimised(f, ds, risk="magic")


def test_sizer_for_defaults_to_config():
    assert P.sizer_for() is P.build_core_satellite and C.PORTFOLIO_METHOD == "core_satellite"
    assert P.sizer_for("rule") is P.build
    assert P.sizer_for("min_cvar").keywords == {"risk": "min_cvar"}

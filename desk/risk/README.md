# desk/risk/
Purpose:  Paper portfolio with hard limits, stress tests and a policy backtest.
In / Out: forecasts (p_final) -> weights, limit checks, scenario losses, Monte Carlo risk, Sharpe/drawdown
Rules:    Long-only, paper only. Weight ∝ (p - 0.5)/volatility for p >= 0.53; position <= 10%,
          sector <= 30%, cash >= 10%. If a stress loss exceeds 15%, exposure is halved.
Scores:   Req 06 manages risk · Portfolio: Sharpe, drawdown (15%)
Tests:    `tests/test_portfolio_stress.py`

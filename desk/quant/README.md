# desk/quant/
Purpose:  Turns numbers into P(company beats the index over the next 20 trading days). No LLM.
In / Out: `Dataset` -> forecast table (p_quant, signals, per-signal contributions) + backtest report
Rules:    Point-in-time only (row t uses data up to t). Signals and signs in `features.SIGNS`, each with
          its paper. Equal-weight combination, Platt calibration, shrink toward 0.5, clip to [0.25, 0.75].
          A signal is dropped only if the dataset's own past says its sign is wrong (t < -1).
Speed:    Panels are computed once per dataset; signals memoised per date; the walk-forward fit z-scores each
          date once and combines in NumPy (see PERFORMANCE.md).
Scores:   Req 03 forecasts · Brier calibration (20%)
Bench:    `python -m bench --only forecast`; `bench.forecast.compare_methods()` tests Platt vs isotonic vs
          Venn-Abers (`calibration.py`) with a date-clustered Diebold-Mariano test (`scoring.py`)
Tests:    `tests/test_features.py` (incl. no-look-ahead), `tests/test_model.py`

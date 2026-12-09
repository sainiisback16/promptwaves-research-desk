# desk/quant/
Purpose:  Turns numbers into P(company beats the index over the next 20 trading days). No LLM.
In / Out: `Dataset` -> forecast table (p_quant, signals, per-signal contributions) + backtest report
Rules:    Point-in-time only (row t uses data up to t). Signals and signs in `features.SIGNS`, each with
          its paper. Equal-weight combination, Platt calibration, shrink toward 0.5, clip to [0.25, 0.75].
          A signal is dropped only if the dataset's own past says its sign is wrong (t < -1).
Scores:   Req 03 forecasts · Brier calibration (20%)

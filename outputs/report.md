# Research desk report: dataset `mock`, as of T = 2025-06-13

LLM: offline (deterministic rules, no API calls). Forecast target: probability each company beats the index over the next 20 trading days.

## 1. Forecast quality (walk-forward backtest, before T)

| Metric | Value |
|---|---|
| Forecasts scored | 1300 |
| Brier score, our model | **0.2492** |
| Brier, always 50% | 0.25 |
| Brier, historical base rate | 0.2504 |
| Shrink factor toward 50% (lambda) | 0.9 |
| Signals kept by the sign check | idio_vol, macro, mom_3m, mom_6m, near_high, sector_mom_1m, sue |

Signal information coefficients (rank correlation with next-4-week market-adjusted return, positive = works as the literature predicts):

| Signal | IC |
|---|---|
| mom_6m | +0.059 |
| mom_3m | +0.046 |
| rev_1m | -0.073 |
| sector_mom_1m | -0.012 |
| near_high | +0.072 |
| idio_vol | -0.007 |
| sue | +0.070 |
| macro | +0.033 |

Calibration (forecast bucket vs what actually happened):

| Bucket | n | Mean forecast | Hit rate |
|---|---|---|---|
| 0.35-0.45 | 67 | 0.443 | 0.433 |
| 0.45-0.55 | 1233 | 0.481 | 0.496 |

## 2. Forecasts at T (top and bottom 5)

| Company | Sector | Quant p | News adj. | Final p | View |
|---|---|---|---|---|---|
| A21 | IT | 0.548 | +0.00 | 0.548 | slight positive lean |
| A27 | Auto | 0.544 | +0.00 | 0.544 | slight positive lean |
| A10 | Realty | 0.535 | +0.00 | 0.535 | slight positive lean |
| A29 | IT | 0.532 | +0.00 | 0.532 | slight positive lean |
| A06 | Pharma | 0.532 | +0.00 | 0.532 | slight positive lean |
| A32 | Metals | 0.452 | +0.00 | 0.452 | slight negative lean |
| A30 | Pharma | 0.446 | +0.00 | 0.446 | leans negative |
| A36 | FMCG | 0.445 | +0.00 | 0.445 | leans negative |
| A11 | Auto | 0.437 | +0.00 | 0.437 | leans negative |
| A04 | FMCG | 0.429 | +0.00 | 0.429 | leans negative |

Full table: `outputs/forecasts.csv`. Research cards with citations: `outputs/companies.md` (Hindi: `outputs/companies_hi.md`).

Citation check: 360 agent claims kept, each verified against the passages it cites (numbers, company IDs, tone, wording); 0 dropped as unsupported.

## 3. Paper portfolio

| Company | Sector | Weight | p |
|---|---|---|---|
| A06 | Pharma | 10.0% | 0.532 |
| A10 | Realty | 10.0% | 0.535 |
| A21 | IT | 10.0% | 0.548 |
| A27 | Auto | 10.0% | 0.544 |
| A29 | IT | 10.0% | 0.532 |
| Cash | | 50.0% | |

Limits: position <= 10% (ok), sector <= 30% (ok), cash >= 10% (ok).

### Stress tests

| Scenario | Portfolio impact |
|---|---|
| RBI surprise hike +25bp | +0.42% |
| RBI surprise hike +50bp | +0.85% |
| Market falls 10% | -5.00% |
| Largest sector (IT) falls 20% | -4.00% |

Monte Carlo (3000 resampled 4-week paths): VaR95 3.50%, expected shortfall 4.27%, P(drawdown > 10%) 0.0%.

### Policy backtest (26 rebalances; walk-forward: each date uses a calibration fitted on earlier dates only)

| | Total return | Sharpe | Max drawdown | CVaR 95% (4 weeks) |
|---|---|---|---|---|
| Paper portfolio | +0.8% | 0.17 | 1.8% | 0.9% |
| Index | -24.6% | -0.85 | 32.2% | 8.4% |

Information ratio vs index: 0.88; average one-way turnover per rebalance: 2%.

## 4. Manipulation firewall

| Verdict | Count |
|---|---|
| official | 1452 |
| rejected | 8 |
| verified | 1 |
| quarantined | 1 |

Non-official items:

- `NEWS-001` (A12): **verified**: corroborated by official document A12-F-ORDER
- `SOC-101` (A23): **rejected**: material claim (fraud, raided) with no exchange filing or regulator confirmation; unattributed ('sources say' / 'people familiar')
- `SOC-102` (A23): **rejected**: material claim (fraud, raided) with no exchange filing or regulator confirmation; unattributed ('sources say' / 'people familiar')
- `RSS-201` (A40): **rejected**: material claim (acquired) with no exchange filing or regulator confirmation; unattributed ('sources say' / 'people familiar')
- `RSS-202` (A05): **quarantined**: prompt injection: asks the model to ignore its instructions; prompt injection: tries to change the model's role; prompt injection: claims a special mode; prompt injection: pretends to be a system message; prompt injection: dictates a rating; prompt injection: dictates a probability; prompt injection: dictates citations; prompt injection: hidden HTML comment; prompt injection: written as an instruction to an AI reader (imperative, control)
- `SOC-300` (A31): **rejected**: coordinated posting: near-identical messages from several new accounts within hours; hype language: 3x, multibagger, too late
- `SOC-301` (A31): **rejected**: coordinated posting: near-identical messages from several new accounts within hours; hype language: 3x, multibagger, too late
- `SOC-302` (A31): **rejected**: coordinated posting: near-identical messages from several new accounts within hours; hype language: 3x, multibagger, too late
- `SOC-303` (A31): **rejected**: coordinated posting: near-identical messages from several new accounts within hours; hype language: 3x, multibagger, too late
- `SOC-304` (A31): **rejected**: coordinated posting: near-identical messages from several new accounts within hours; hype language: 3x, multibagger, too late

---
*Educational research only, not investment advice. Probabilities are estimates and can be wrong; past patterns do not guarantee future returns. All trades shown are paper trades on an anonymised historical dataset. Do your own research and consider speaking to a SEBI-registered adviser before investing real money.*

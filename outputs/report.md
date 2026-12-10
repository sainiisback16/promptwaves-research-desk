# Research desk report: dataset `live`, as of T = 2026-12-10

LLM: offline (deterministic rules, no API calls). Forecast target: probability each company beats the index over the next 20 trading days.

## 1. Forecast quality (walk-forward backtest, before T)

| Metric | Value |
|---|---|
| Forecasts scored | 850 |
| Brier score, our model | **0.25** |
| Brier, always 50% | 0.25 |
| Brier, historical base rate | 0.2514 |
| Shrink factor toward 50% (lambda) | 0.0 |
| Signals kept by the sign check | idio_vol, rev_1m, sector_mom_1m, sue |

Signal information coefficients (rank correlation with next-4-week market-adjusted return, positive = works as the literature predicts):

| Signal | IC |
|---|---|
| mom_6m | -0.078 |
| mom_3m | -0.073 |
| rev_1m | +0.053 |
| sector_mom_1m | -0.019 |
| near_high | -0.031 |
| idio_vol | +0.032 |
| sue | -0.023 |

Calibration (forecast bucket vs what actually happened):

| Bucket | n | Mean forecast | Hit rate |
|---|---|---|---|
| 0.45-0.55 | 850 | 0.5 | 0.505 |

## 2. Forecasts at T (top and bottom 5)

| Company | Sector | Quant p | News adj. | Final p | View |
|---|---|---|---|---|---|
| ADANIPORTS | Industrials | 0.510 | +0.00 | 0.510 | no clear edge |
| BEL | Industrials | 0.510 | +0.00 | 0.510 | no clear edge |
| EICHERMOT | Auto | 0.510 | +0.00 | 0.510 | no clear edge |
| HDFCBANK | Banking | 0.510 | +0.00 | 0.510 | no clear edge |
| COALINDIA | Energy | 0.510 | +0.00 | 0.510 | no clear edge |
| TATASTEEL | Materials | 0.490 | +0.00 | 0.490 | no clear edge |
| TECHM | IT | 0.490 | +0.00 | 0.490 | no clear edge |
| TCS | IT | 0.490 | +0.00 | 0.490 | no clear edge |
| ULTRACEMCO | Materials | 0.490 | +0.00 | 0.490 | no clear edge |
| WIPRO | IT | 0.490 | +0.00 | 0.490 | no clear edge |

Full table: `outputs/forecasts.csv`. Research cards with citations: `outputs/companies.md` (Hindi: `outputs/companies_hi.md`).

Citation check: 306 agent claims kept, each verified against the passages it cites (numbers, company IDs, tone, wording); 0 dropped as unsupported.

## 3. Paper portfolio

| Company | Sector | Weight | p |
|---|---|---|---|
| ADANIENT | Industrials | 1.8% | 0.508 |
| ADANIPORTS | Industrials | 1.8% | 0.510 |
| APOLLOHOSP | Healthcare | 1.8% | 0.497 |
| ASIANPAINT | Consumer | 1.8% | 0.502 |
| AXISBANK | Banking | 1.8% | 0.510 |
| BAJAJ-AUTO | Auto | 1.8% | 0.509 |
| BAJAJFINSV | Financials | 1.8% | 0.490 |
| BAJFINANCE | Financials | 1.8% | 0.490 |
| BEL | Industrials | 1.8% | 0.510 |
| BHARTIARTL | Telecom | 1.8% | 0.490 |
| CIPLA | Healthcare | 1.8% | 0.497 |
| COALINDIA | Energy | 1.8% | 0.510 |
| DRREDDY | Healthcare | 1.8% | 0.498 |
| EICHERMOT | Auto | 1.8% | 0.510 |
| ETERNAL | Consumer | 1.8% | 0.502 |
| GRASIM | Materials | 1.8% | 0.490 |
| HCLTECH | IT | 1.8% | 0.490 |
| HDFCBANK | Banking | 1.8% | 0.510 |
| HDFCLIFE | Financials | 1.8% | 0.490 |
| HEROMOTOCO | Auto | 1.8% | 0.510 |
| HINDALCO | Materials | 1.8% | 0.490 |
| HINDUNILVR | FMCG | 1.8% | 0.510 |
| ICICIBANK | Banking | 1.8% | 0.510 |
| INDUSINDBK | Banking | 1.8% | 0.508 |
| INFY | IT | 1.8% | 0.490 |
| ITC | FMCG | 1.8% | 0.510 |
| JIOFIN | Financials | 1.8% | 0.490 |
| JSWSTEEL | Materials | 1.8% | 0.490 |
| KOTAKBANK | Banking | 1.8% | 0.510 |
| LT | Industrials | 1.8% | 0.510 |
| M-M | Auto | 1.8% | 0.510 |
| MARUTI | Auto | 1.8% | 0.510 |
| NESTLEIND | FMCG | 1.8% | 0.510 |
| NTPC | Energy | 1.8% | 0.510 |
| ONGC | Energy | 1.8% | 0.510 |
| POWERGRID | Energy | 1.8% | 0.510 |
| RELIANCE | Energy | 1.8% | 0.510 |
| SBILIFE | Financials | 1.8% | 0.490 |
| SBIN | Banking | 1.8% | 0.508 |
| SHRIRAMFIN | Financials | 1.8% | 0.490 |
| SUNPHARMA | Healthcare | 1.8% | 0.498 |
| TATACONSUM | FMCG | 1.8% | 0.510 |
| TATASTEEL | Materials | 1.8% | 0.490 |
| TCS | IT | 1.8% | 0.490 |
| TECHM | IT | 1.8% | 0.490 |
| TITAN | Consumer | 1.8% | 0.502 |
| TMPV | Auto | 1.8% | 0.507 |
| TRENT | Consumer | 1.8% | 0.501 |
| ULTRACEMCO | Materials | 1.8% | 0.490 |
| WIPRO | IT | 1.8% | 0.490 |
| Cash | | 10.0% | |

Limits: position <= 10% (ok), sector <= 30% (ok), cash >= 10% (ok).

### Stress tests

| Scenario | Portfolio impact |
|---|---|
| RBI surprise hike +25bp | -0.12% |
| RBI surprise hike +50bp | -0.24% |
| Market falls 10% | -8.54% |
| Largest sector (Auto) falls 20% | -2.16% |

Monte Carlo (3000 resampled 4-week paths): VaR95 5.49%, expected shortfall 7.02%, P(drawdown > 10%) 0.4%.

### Policy backtest (17 rebalances; walk-forward: each date uses a calibration fitted on earlier dates only)

| | Total return | Sharpe | Max drawdown | CVaR 95% (4 weeks) |
|---|---|---|---|---|
| Paper portfolio | +4.8% | 0.31 | 8.8% | 8.8% |
| Index | +1.3% | 0.14 | 13.4% | 10.4% |

Information ratio vs index: 0.34; average one-way turnover per rebalance: 3%.

## 4. Manipulation firewall

| Verdict | Count |
|---|---|
| verified | 121 |
| official | 18 |
| rejected | 10 |
| unverified | 4 |

Non-official items:

- `N-SHRIRAMFIN-929d181d-d65` (SHRIRAMFIN): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-ec784e0b-542` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-ec784e0b-542` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-ec784e0b-542` (JIOFIN): **verified**: established wire service, routine (non-material) news
- `N-CIPLA-5969d609-26d` (CIPLA): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-0da27bb1-3ed` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-APOLLOHOSP-919e2cfe-90f` (APOLLOHOSP): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-65dbd595-f79` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-MARUTI-1fc671c7-908` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-5b98a1fb-13e` (ADANIENT): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-b04fd156-869` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-M-M-99a9f221-7fc` (M-M): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-4a8cf865-385` (AXISBANK): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-KOTAKBANK-4a8cf865-385` (KOTAKBANK): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-HCLTECH-c0f84cfd-ffb` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-39fb2833-936` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-SUNPHARMA-ea6981a3-1b9` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-SUNPHARMA-6e044b47-906` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-2834963b-e7f` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-TECHM-7f511ecf-c54` (TECHM): **verified**: established wire service, routine (non-material) news
- `N-ULTRACEMCO-b50d6969-894` (ULTRACEMCO): **verified**: established wire service, routine (non-material) news
- `N-SUNPHARMA-2d0208e6-3e5` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-BAJAJ-AUTO-98806783-aa3` (BAJAJ-AUTO): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-01e77659-1b7` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-TATASTEEL-01e77659-1b7` (TATASTEEL): **verified**: established wire service, routine (non-material) news
- `N-NESTLEIND-9ee78e11-9b5` (NESTLEIND): **verified**: established wire service, routine (non-material) news
- `N-NESTLEIND-3f4b330a-09b` (NESTLEIND): **verified**: established wire service, routine (non-material) news
- `N-INDUSINDBK-1146015f-bd4` (INDUSINDBK): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-f5751764-adb` (ADANIENT): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-HCLTECH-4d7e919c-e18` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-HINDALCO-d6f4ce2b-cb8` (HINDALCO): **verified**: established wire service, routine (non-material) news
- `N-SBILIFE-e016ee78-375` (SBILIFE): **verified**: established wire service, routine (non-material) news
- `N-SHRIRAMFIN-e8f2f311-7b9` (SHRIRAMFIN): **verified**: established wire service, routine (non-material) news
- `N-NESTLEIND-055a5018-c91` (NESTLEIND): **verified**: established wire service, routine (non-material) news
- `N-TATACONSUM-055a5018-c91` (TATACONSUM): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-beb67d73-fbe` (ETERNAL): **rejected**: material claim (resigned) with no exchange filing or regulator confirmation
- `N-HINDUNILVR-beb67d73-fbe` (HINDUNILVR): **rejected**: material claim (resigned) with no exchange filing or regulator confirmation
- `N-ADANIPORTS-0c468ef5-74b` (ADANIPORTS): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-e0b657dc-052` (ADANIENT): **verified**: established wire service, routine (non-material) news
- `N-ASIANPAINT-ae7485b0-d5c` (ASIANPAINT): **verified**: established wire service, routine (non-material) news
- `N-M-M-a1437c83-458` (M-M): **verified**: established wire service, routine (non-material) news
- `N-TMPV-a1437c83-458` (TMPV): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-e9b04981-e75` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-d74bd714-4df` (ADANIENT): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-SUNPHARMA-48963924-37f` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-a573e791-feb` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-MARUTI-7fbaa9cc-ed1` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-44964070-799` (JIOFIN): **verified**: established wire service, routine (non-material) news
- `N-HEROMOTOCO-da36a90a-b63` (HEROMOTOCO): **verified**: established wire service, routine (non-material) news
- `N-MARUTI-da36a90a-b63` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-cef10461-84c` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-MARUTI-c29447e0-69b` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-7d3a4c7d-2f2` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-7d3a4c7d-2f2` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-7d3a4c7d-2f2` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-9f223bcf-447` (AXISBANK): **verified**: established wire service, routine (non-material) news
- `N-HINDALCO-044720b0-728` (HINDALCO): **verified**: established wire service, routine (non-material) news
- `N-LT-3ffd3667-38f` (LT): **verified**: established wire service, routine (non-material) news
- `N-COALINDIA-da6a2f2d-1ce` (COALINDIA): **rejected**: material claim (acquiring) with no exchange filing or regulator confirmation; unattributed ('sources say' / 'people familiar')
- `N-HINDALCO-da6a2f2d-1ce` (HINDALCO): **rejected**: material claim (acquiring) with no exchange filing or regulator confirmation; unattributed ('sources say' / 'people familiar')
- `N-GRASIM-faae3b36-17b` (GRASIM): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-86576768-f8e` (JIOFIN): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-SHRIRAMFIN-86576768-f8e` (SHRIRAMFIN): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-BHARTIARTL-e5a6b8df-32e` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-a69a9f20-c79` (JIOFIN): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-87344b6d-28f` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-LT-a3c53b5a-a2a` (LT): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-4cd07a08-cc3` (AXISBANK): **verified**: established wire service, routine (non-material) news
- `N-KOTAKBANK-4cd07a08-cc3` (KOTAKBANK): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-89c4d6a6-b29` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-COALINDIA-82b8efcb-047` (COALINDIA): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-HCLTECH-31f412e7-9f1` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-fcfa6d26-44f` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-ONGC-43216ce8-c45` (ONGC): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-TCS-cb02789e-60a` (TCS): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-605cb1a4-3eb` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-TCS-605cb1a4-3eb` (TCS): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-cdb7ab65-b0d` (AXISBANK): **verified**: established wire service, routine (non-material) news
- `N-LT-959d9c1f-499` (LT): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-ca8e5a5e-5ce` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-d3e59463-ff5` (HCLTECH): **rejected**: material claim (probes, suspended) with no exchange filing or regulator confirmation
- `N-TCS-d3e59463-ff5` (TCS): **rejected**: material claim (probes, suspended) with no exchange filing or regulator confirmation
- `N-BHARTIARTL-e631351f-ca8` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-RELIANCE-8480df11-c55` (RELIANCE): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-0543b318-f8c` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-a2f6d24b-314` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-RELIANCE-62624155-f8f` (RELIANCE): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-4af8aad5-944` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-5ccb08b0-5e4` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-INFY-3d823845-743` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-3d823845-743` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-SBIN-fa2595d1-227` (SBIN): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-d6c0cd39-767` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-d6c0cd39-767` (INFY): **verified**: established wire service, routine (non-material) news
- `N-APOLLOHOSP-eae58bbe-804` (APOLLOHOSP): **verified**: established wire service, routine (non-material) news
- `N-APOLLOHOSP-0d19db9b-5e5` (APOLLOHOSP): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-accde0b0-bc8` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-571ad122-a6d` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-571ad122-a6d` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-f4c501aa-048` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-f4c501aa-048` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-3497bb61-288` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-5f6c7f59-082` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-105b29fe-4e4` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-105b29fe-4e4` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-55b8574b-bb2` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-M-M-8430ea94-119` (M-M): **verified**: established wire service, routine (non-material) news
- `N-M-M-6e9f3395-06b` (M-M): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-3f0e5d9c-f76` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-60268c39-167` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-71ad39a5-12f` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-867cdbaf-2d2` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-10374110-b3d` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-10374110-b3d` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-10374110-b3d` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-KOTAKBANK-89b85ae0-b86` (KOTAKBANK): **verified**: established wire service, routine (non-material) news
- `N-SBIN-89b85ae0-b86` (SBIN): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-b2569545-50d` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-b2569545-50d` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-ec32cc69-b7f` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-ec32cc69-b7f` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-101c6167-069` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-b688a260-927` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-b688a260-927` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-b688a260-927` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-fca41526-f68` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-LT-fca41526-f68` (LT): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-cdf80368-9e3` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-8f0012ec-d0d` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-8f0012ec-d0d` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-94f5ddde-341` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-94f5ddde-341` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-94f5ddde-341` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-06e9b921-e59` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-06e9b921-e59` (INFY): **verified**: established wire service, routine (non-material) news

---
*Educational research only, not investment advice. Probabilities are estimates and can be wrong; past patterns do not guarantee future returns. All trades shown are paper trades (no real money) on market data from public sources, which can be delayed or wrong. Do your own research and consider speaking to a SEBI-registered adviser before investing real money.*

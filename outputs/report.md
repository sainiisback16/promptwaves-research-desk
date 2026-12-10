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
| Signals kept by the sign check | idio_vol, macro, rev_1m, sector_mom_1m, sue |

Signal information coefficients (rank correlation with next-4-week market-adjusted return, positive = works as the literature predicts):

| Signal | IC |
|---|---|
| mom_6m | -0.078 |
| mom_3m | -0.073 |
| rev_1m | +0.053 |
| sector_mom_1m | -0.019 |
| near_high | -0.031 |
| idio_vol | +0.032 |
| sue | -0.020 |

Calibration (forecast bucket vs what actually happened):

| Bucket | n | Mean forecast | Hit rate |
|---|---|---|---|
| 0.45-0.55 | 850 | 0.5 | 0.505 |

## 2. Forecasts at T (top and bottom 5)

| Company | Sector | Quant p | News adj. | Final p | View |
|---|---|---|---|---|---|
| ADANIENT | Industrials | 0.500 | +0.00 | 0.500 | no clear edge |
| ADANIPORTS | Industrials | 0.500 | +0.00 | 0.500 | no clear edge |
| APOLLOHOSP | Healthcare | 0.500 | +0.00 | 0.500 | no clear edge |
| ASIANPAINT | Consumer | 0.500 | +0.00 | 0.500 | no clear edge |
| AXISBANK | Banking | 0.500 | +0.00 | 0.500 | no clear edge |
| TITAN | Consumer | 0.500 | +0.00 | 0.500 | no clear edge |
| TMPV | Auto | 0.500 | +0.00 | 0.500 | no clear edge |
| TRENT | Consumer | 0.500 | +0.00 | 0.500 | no clear edge |
| ULTRACEMCO | Materials | 0.500 | +0.00 | 0.500 | no clear edge |
| WIPRO | IT | 0.500 | +0.00 | 0.500 | no clear edge |

Full table: `outputs/forecasts.csv`. Research cards with citations: `outputs/companies.md` (Hindi: `outputs/companies_hi.md`).

Citation check: 346 agent claims kept, each verified against the passages it cites (numbers, company IDs, tone, wording); 0 dropped as unsupported.

## 3. Paper portfolio

| Company | Sector | Weight | p |
|---|---|---|---|
| ADANIENT | Industrials | 1.8% | 0.500 |
| ADANIPORTS | Industrials | 1.8% | 0.500 |
| APOLLOHOSP | Healthcare | 1.8% | 0.500 |
| ASIANPAINT | Consumer | 1.8% | 0.500 |
| AXISBANK | Banking | 1.8% | 0.500 |
| BAJAJ-AUTO | Auto | 1.8% | 0.500 |
| BAJAJFINSV | Financials | 1.8% | 0.500 |
| BAJFINANCE | Financials | 1.8% | 0.500 |
| BEL | Industrials | 1.8% | 0.500 |
| BHARTIARTL | Telecom | 1.8% | 0.500 |
| CIPLA | Healthcare | 1.8% | 0.500 |
| COALINDIA | Energy | 1.8% | 0.500 |
| DRREDDY | Healthcare | 1.8% | 0.500 |
| EICHERMOT | Auto | 1.8% | 0.500 |
| ETERNAL | Consumer | 1.8% | 0.500 |
| GRASIM | Materials | 1.8% | 0.500 |
| HCLTECH | IT | 1.8% | 0.500 |
| HDFCBANK | Banking | 1.8% | 0.500 |
| HDFCLIFE | Financials | 1.8% | 0.500 |
| HEROMOTOCO | Auto | 1.8% | 0.500 |
| HINDALCO | Materials | 1.8% | 0.500 |
| HINDUNILVR | FMCG | 1.8% | 0.500 |
| ICICIBANK | Banking | 1.8% | 0.500 |
| INDUSINDBK | Banking | 1.8% | 0.500 |
| INFY | IT | 1.8% | 0.500 |
| ITC | FMCG | 1.8% | 0.500 |
| JIOFIN | Financials | 1.8% | 0.500 |
| JSWSTEEL | Materials | 1.8% | 0.500 |
| KOTAKBANK | Banking | 1.8% | 0.500 |
| LT | Industrials | 1.8% | 0.500 |
| M-M | Auto | 1.8% | 0.500 |
| MARUTI | Auto | 1.8% | 0.500 |
| NESTLEIND | FMCG | 1.8% | 0.500 |
| NTPC | Energy | 1.8% | 0.500 |
| ONGC | Energy | 1.8% | 0.500 |
| POWERGRID | Energy | 1.8% | 0.500 |
| RELIANCE | Energy | 1.8% | 0.500 |
| SBILIFE | Financials | 1.8% | 0.500 |
| SBIN | Banking | 1.8% | 0.500 |
| SHRIRAMFIN | Financials | 1.8% | 0.500 |
| SUNPHARMA | Healthcare | 1.8% | 0.500 |
| TATACONSUM | FMCG | 1.8% | 0.500 |
| TATASTEEL | Materials | 1.8% | 0.500 |
| TCS | IT | 1.8% | 0.500 |
| TECHM | IT | 1.8% | 0.500 |
| TITAN | Consumer | 1.8% | 0.500 |
| TMPV | Auto | 1.8% | 0.500 |
| TRENT | Consumer | 1.8% | 0.500 |
| ULTRACEMCO | Materials | 1.8% | 0.500 |
| WIPRO | IT | 1.8% | 0.500 |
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
| unverified | 411 |
| verified | 109 |
| rejected | 49 |
| official | 16 |
| quarantined | 2 |

Non-official items:

- `N-HINDUNILVR-cb66374b-e75` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-929d181d-d65` (SHRIRAMFIN): **verified**: established wire service, routine (non-material) news
- `N-SHRIRAMFIN-d1487ad5-3df` (SHRIRAMFIN): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-SHRIRAMFIN-b6da6330-8bb` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-087c2804-644` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJAJ-AUTO-69effb03-636` (BAJAJ-AUTO): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCLIFE-34b3515b-2ed` (HDFCLIFE): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-89af39ab-791` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-96c45ef0-1d0` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-17a4287e-fd6` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-ULTRACEMCO-03ab1df6-ebc` (ULTRACEMCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-b88545e1-528` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-BEL-870022db-355` (BEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-c3ed6ee3-bf2` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-57b6d3ef-db1` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-HEROMOTOCO-86c706f6-821` (HEROMOTOCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJFINANCE-c8bf3c00-2ce` (BAJFINANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-4c9c6c7e-e2d` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-d7113ea2-de9` (TATASTEEL): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-TITAN-0c4cb823-cde` (TITAN): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-GRASIM-2cb7ec66-ee4` (GRASIM): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-7010859d-22c` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-d00cf6eb-0a3` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-365ad5b8-743` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDALCO-cdce4436-660` (HINDALCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-EICHERMOT-d662a071-f9a` (EICHERMOT): **unverified**: low-trust source (rss) and no official corroboration
- `N-BEL-62ef6c96-6d9` (BEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-52549d93-f43` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-b9e1f98f-806` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-54fd7cc4-b5f` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJFINANCE-ec784e0b-542` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-ec784e0b-542` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-ec784e0b-542` (JIOFIN): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-d285ce45-81c` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-134b7527-cb3` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-3b8729e7-db8` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-ef7105f0-24d` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-JIOFIN-8fd5dca2-7ee` (JIOFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-JIOFIN-f79b9cba-89c` (JIOFIN): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-ETERNAL-4bde1a57-5b5` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-5969d609-26d` (CIPLA): **verified**: established wire service, routine (non-material) news
- `N-KOTAKBANK-3685f7f7-243` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-a5c5b619-523` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-0e4041d1-bb7` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-ETERNAL-0dce1b1b-883` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-dd0d7f0f-d29` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-JIOFIN-bf11a327-d84` (JIOFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-JIOFIN-8d4a7ab1-d94` (JIOFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-8bf75220-f81` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDALCO-58bec8b0-8d0` (HINDALCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-BEL-16829458-de6` (BEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-16829458-de6` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCLIFE-f2de6253-a77` (HDFCLIFE): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-57c0bae0-716` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-JIOFIN-cc5ced15-92c` (JIOFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-0da27bb1-3ed` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-e0260222-918` (ETERNAL): **rejected**: material claim (penalty) with no exchange filing or regulator confirmation
- `N-INDUSINDBK-783a2784-cbc` (INDUSINDBK): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-413e4215-3b3` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-f5d889a7-669` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-18968041-71d` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-9fc5a5d1-9e4` (SUNPHARMA): **rejected**: material claim (acquisition) with no exchange filing or regulator confirmation
- `N-SUNPHARMA-e5912e66-6d0` (SUNPHARMA): **rejected**: material claim (acquire, acquiring) with no exchange filing or regulator confirmation
- `N-SUNPHARMA-bd449d02-bac` (SUNPHARMA): **rejected**: material claim (acquire, merger) with no exchange filing or regulator confirmation
- `N-AXISBANK-61bd90f8-c27` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-c20ae98c-50a` (SUNPHARMA): **rejected**: material claim (merger) with no exchange filing or regulator confirmation
- `N-ULTRACEMCO-fe2ad61a-1c0` (ULTRACEMCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-c9d57216-1c3` (CIPLA): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-86d62897-819` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-35af29e7-dba` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-c1e0adfd-c28` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-73b0633f-637` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-7059cb01-293` (CIPLA): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-f0c8c548-3b8` (CIPLA): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-f3e338e2-a4e` (CIPLA): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-5c8630f5-342` (SUNPHARMA): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-KOTAKBANK-b22287f8-83b` (KOTAKBANK): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-SUNPHARMA-afe258f3-418` (SUNPHARMA): **rejected**: material claim (acquired, delisted) with no exchange filing or regulator confirmation
- `N-BHARTIARTL-e5ba1eb6-5a0` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-TITAN-569fcafb-c7e` (TITAN): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-0f5b2d52-911` (CIPLA): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-7ec0b905-be4` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-2e8d369f-478` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-093fdca0-ce2` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-1935ba1d-580` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-04fcff45-580` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-BEL-b1b61309-a26` (BEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-5b0c8fb5-d1d` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-EICHERMOT-5f18d98a-9f9` (EICHERMOT): **unverified**: low-trust source (rss) and no official corroboration
- `N-APOLLOHOSP-db882b49-9e5` (APOLLOHOSP): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-c6610bb7-789` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDALCO-a6a3458d-7f9` (HINDALCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-26eb3ffc-467` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-52781c16-96a` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-APOLLOHOSP-919e2cfe-90f` (APOLLOHOSP): **verified**: established wire service, routine (non-material) news
- `N-ASIANPAINT-1e604930-1c4` (ASIANPAINT): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIPORTS-70b2dffc-b44` (ADANIPORTS): **rejected**: material claim (fraud) with no exchange filing or regulator confirmation
- `N-DRREDDY-65dbd595-f79` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-APOLLOHOSP-103b14f6-3c6` (APOLLOHOSP): **unverified**: low-trust source (rss) and no official corroboration
- `N-APOLLOHOSP-002160f9-dba` (APOLLOHOSP): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATACONSUM-3f6e54bf-29b` (TATACONSUM): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-1fc671c7-908` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-5b98a1fb-13e` (ADANIENT): **verified**: established wire service, routine (non-material) news
- `N-M-M-0da63f25-a9d` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-b04fd156-869` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-M-M-99a9f221-7fc` (M-M): **verified**: established wire service, routine (non-material) news
- `N-SUNPHARMA-a0470692-ef0` (SUNPHARMA): **rejected**: material claim (acquire, acquisition) with no exchange filing or regulator confirmation
- `N-AXISBANK-4a8cf865-385` (AXISBANK): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-KOTAKBANK-4a8cf865-385` (KOTAKBANK): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-M-M-23479b20-877` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-fa813034-29b` (HCLTECH): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-ef32a3e8-d1f` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-32862a8a-b1f` (HCLTECH): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-1349ee51-b26` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-1e2163e8-ffe` (KOTAKBANK): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-KOTAKBANK-074946dd-6cf` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-2fb3aa45-586` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-c0f84cfd-ffb` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-39fb2833-936` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-M-M-060c88ea-7e8` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATACONSUM-0bd08957-c8d` (TATACONSUM): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-ea6981a3-1b9` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-0fa3b91b-e04` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-GRASIM-1230f0b3-406` (GRASIM): **rejected**: material claim (acquisition) with no exchange filing or regulator confirmation
- `N-SUNPHARMA-6e044b47-906` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-2834963b-e7f` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-TECHM-7f511ecf-c54` (TECHM): **verified**: established wire service, routine (non-material) news
- `N-KOTAKBANK-5924db17-a16` (KOTAKBANK): **rejected**: material claim (acquisitions) with no exchange filing or regulator confirmation
- `N-AXISBANK-19cb8e03-3dd` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ULTRACEMCO-b50d6969-894` (ULTRACEMCO): **verified**: established wire service, routine (non-material) news
- `N-M-M-2bf77194-4ee` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-2d0208e6-3e5` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-BAJAJ-AUTO-98806783-aa3` (BAJAJ-AUTO): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-01e77659-1b7` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-TATASTEEL-01e77659-1b7` (TATASTEEL): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-74937a74-6a8` (AXISBANK): **rejected**: material claim (merger) with no exchange filing or regulator confirmation
- `N-NESTLEIND-9ee78e11-9b5` (NESTLEIND): **verified**: established wire service, routine (non-material) news
- `N-NESTLEIND-3f4b330a-09b` (NESTLEIND): **verified**: established wire service, routine (non-material) news
- `N-HEROMOTOCO-d0859302-305` (HEROMOTOCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-INDUSINDBK-1146015f-bd4` (INDUSINDBK): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-a71c28e8-4a6` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-010b1898-f9f` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-INDUSINDBK-3520f68a-a55` (INDUSINDBK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-f5751764-adb` (ADANIENT): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-DRREDDY-d6acb566-528` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-ca0fdad6-38a` (SUNPHARMA): **rejected**: material claim (merger) with no exchange filing or regulator confirmation
- `N-HCLTECH-4d7e919c-e18` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-HINDALCO-d6f4ce2b-cb8` (HINDALCO): **verified**: established wire service, routine (non-material) news
- `N-EICHERMOT-2b5ef8ec-9a7` (EICHERMOT): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBILIFE-e016ee78-375` (SBILIFE): **verified**: established wire service, routine (non-material) news
- `N-HINDALCO-3497fd6e-6db` (HINDALCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-e8f2f311-7b9` (SHRIRAMFIN): **verified**: established wire service, routine (non-material) news
- `N-NESTLEIND-055a5018-c91` (NESTLEIND): **verified**: established wire service, routine (non-material) news
- `N-TATACONSUM-055a5018-c91` (TATACONSUM): **verified**: established wire service, routine (non-material) news
- `N-SBILIFE-2549a95a-275` (SBILIFE): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATACONSUM-cc3d867c-c32` (TATACONSUM): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-c9c95974-906` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-BEL-0f5b7a21-4d2` (BEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-6e33c5be-24b` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-beb67d73-fbe` (ETERNAL): **rejected**: material claim (resigned) with no exchange filing or regulator confirmation
- `N-HINDUNILVR-beb67d73-fbe` (HINDUNILVR): **rejected**: material claim (resigned) with no exchange filing or regulator confirmation
- `N-LT-bfd02f10-184` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-b3ae42cb-06a` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-de702dd4-787` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-15bf9fbf-22d` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-395ff35d-c21` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIPORTS-0c468ef5-74b` (ADANIPORTS): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-e0b657dc-052` (ADANIENT): **verified**: established wire service, routine (non-material) news
- `N-ASIANPAINT-ae7485b0-d5c` (ASIANPAINT): **verified**: established wire service, routine (non-material) news
- `N-EICHERMOT-4f8a511b-256` (EICHERMOT): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-a1437c83-458` (M-M): **verified**: established wire service, routine (non-material) news
- `N-TMPV-a1437c83-458` (TMPV): **verified**: established wire service, routine (non-material) news
- `N-LT-8f490d73-459` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJFINANCE-e9b04981-e75` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-LT-61d3dd25-af7` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-61d3dd25-af7` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJFINANCE-28a444f4-cc8` (BAJFINANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-ASIANPAINT-550f8e57-8f2` (ASIANPAINT): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-d74bd714-4df` (ADANIENT): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-NTPC-7a4b772c-d98` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-7682764c-398` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-48963924-37f` (SUNPHARMA): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-a573e791-feb` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-MARUTI-7fbaa9cc-ed1` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-ae8e8ed6-5b2` (BAJFINANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJAJFINSV-ae8e8ed6-5b2` (BAJAJFINSV): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-2cf5c837-ba6` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-2cf5c837-ba6` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-e97b5b9f-3e3` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-955fd023-4ec` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-406019cd-30a` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-JIOFIN-44964070-799` (JIOFIN): **verified**: established wire service, routine (non-material) news
- `N-HEROMOTOCO-da36a90a-b63` (HEROMOTOCO): **verified**: established wire service, routine (non-material) news
- `N-MARUTI-da36a90a-b63` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-LT-d3e93e40-acf` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-0f448926-561` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJAJ-AUTO-2d6a0320-716` (BAJAJ-AUTO): **unverified**: low-trust source (rss) and no official corroboration
- `N-HEROMOTOCO-58305332-f50` (HEROMOTOCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-cef10461-84c` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-MARUTI-c29447e0-69b` (MARUTI): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-cc6f848d-b6d` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJFINANCE-7d3a4c7d-2f2` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-7d3a4c7d-2f2` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-7d3a4c7d-2f2` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-9f223bcf-447` (AXISBANK): **verified**: established wire service, routine (non-material) news
- `N-HINDALCO-044720b0-728` (HINDALCO): **verified**: established wire service, routine (non-material) news
- `N-LT-3ffd3667-38f` (LT): **verified**: established wire service, routine (non-material) news
- `N-HEROMOTOCO-546af89d-c74` (HEROMOTOCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-POWERGRID-97f633cc-81e` (POWERGRID): **unverified**: low-trust source (rss) and no official corroboration; hype language: 3x
- `N-HINDALCO-f3cd8d2d-5e7` (HINDALCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-TITAN-dab18319-a02` (TITAN): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-d7e55983-d52` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-COALINDIA-da6a2f2d-1ce` (COALINDIA): **rejected**: material claim (acquiring) with no exchange filing or regulator confirmation; unattributed ('sources say' / 'people familiar')
- `N-HINDALCO-da6a2f2d-1ce` (HINDALCO): **rejected**: material claim (acquiring) with no exchange filing or regulator confirmation; unattributed ('sources say' / 'people familiar')
- `N-MARUTI-007b2ca2-3d7` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-COALINDIA-e11418af-3d6` (COALINDIA): **rejected**: material claim (acquiring) with no exchange filing or regulator confirmation
- `N-HINDALCO-e11418af-3d6` (HINDALCO): **rejected**: material claim (acquiring) with no exchange filing or regulator confirmation
- `N-GRASIM-faae3b36-17b` (GRASIM): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-86576768-f8e` (JIOFIN): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-SHRIRAMFIN-86576768-f8e` (SHRIRAMFIN): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-GRASIM-9248be7b-4a5` (GRASIM): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-e5a6b8df-32e` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-a69a9f20-c79` (JIOFIN): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-87344b6d-28f` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-LT-a3c53b5a-a2a` (LT): **verified**: established wire service, routine (non-material) news
- `N-JIOFIN-6ae4c209-d13` (JIOFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-JIOFIN-3a6a3faa-360` (JIOFIN): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-JIOFIN-c4519b28-15f` (JIOFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-APOLLOHOSP-0777a667-5d8` (APOLLOHOSP): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-b57c0ba6-7cf` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-9a5e2569-93d` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-0a93cde1-cef` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-b7c18f21-d53` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-370905db-7da` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-31bc8a0b-b84` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-f695b6fc-2a9` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-4cd07a08-cc3` (AXISBANK): **verified**: established wire service, routine (non-material) news
- `N-KOTAKBANK-4cd07a08-cc3` (KOTAKBANK): **verified**: established wire service, routine (non-material) news
- `N-M-M-f126fd34-63c` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-89c4d6a6-b29` (ETERNAL): **verified**: established wire service, routine (non-material) news
- `N-COALINDIA-82b8efcb-047` (COALINDIA): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-HCLTECH-31f412e7-9f1` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-fcfa6d26-44f` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-TECHM-7275c649-e3a` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-58fc397a-4eb` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-2d438ccc-508` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-2d438ccc-508` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-f6a9dc32-64e` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-a04293dc-cc4` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-5d8158c9-5a1` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-c196421e-7e1` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-2f4550b3-d1e` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-05c276c4-836` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-4dcd93fb-951` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-GRASIM-0483d8e3-536` (GRASIM): **rejected**: material claim (acquisition) with no exchange filing or regulator confirmation
- `N-TECHM-83159ff9-671` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-c7075245-66b` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-812cb897-2c4` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-cc836883-144` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-d60f7fbc-fe0` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-INDUSINDBK-90845353-046` (INDUSINDBK): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-d120120f-fb3` (TECHM): **unverified**: low-trust source (rss) and no official corroboration; hype language: rocket
- `N-TECHM-57466a94-c1b` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-05100ead-f05` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-c09a3d69-007` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-43216ce8-c45` (ONGC): **unverified**: low-trust source (wire) and no official corroboration; unattributed ('sources say' / 'people familiar')
- `N-TCS-1f9be33d-a93` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-c3a69140-da7` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-193e465f-fbe` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-9b6ff233-052` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-701ecddc-0a3` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-dc98208f-9f3` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-dc98208f-9f3` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-04241ee2-fd1` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-04241ee2-fd1` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-bb816f2a-088` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-bb816f2a-088` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-a9969986-631` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-a9969986-631` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-4a8ffcab-637` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-4a8ffcab-637` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-129a67f9-29d` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-129a67f9-29d` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-b63ee377-706` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-ac1d070c-858` (CIPLA): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-9b6944e5-caf` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-cb02789e-60a` (TCS): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-605cb1a4-3eb` (HCLTECH): **verified**: established wire service, routine (non-material) news
- `N-TCS-605cb1a4-3eb` (TCS): **verified**: established wire service, routine (non-material) news
- `N-KOTAKBANK-700fdbdb-b5d` (KOTAKBANK): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-LT-01929d22-c9b` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-e685d705-896` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-c5bb0cf8-4af` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-7b254c37-9fb` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-db9ae7e8-383` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-87d00dcc-43a` (HCLTECH): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-c30d0634-2c7` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIPORTS-a7ccfbde-08b` (ADANIPORTS): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-fbf294c3-4d9` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATACONSUM-ff1a99b1-503` (TATACONSUM): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-97658696-5cf` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJAJFINSV-be17cde0-c0b` (BAJAJFINSV): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-19eb541d-5e0` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-36bf7552-a47` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-19d445dc-45a` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATACONSUM-19d445dc-45a` (TATACONSUM): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJAJFINSV-364f06bd-261` (BAJAJFINSV): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-d03eb08b-699` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-COALINDIA-fa3a5297-f66` (COALINDIA): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-d48e75f4-7ef` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-BEL-b8a4f87c-6f4` (BEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-ab8ce108-fd2` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-ab8ce108-fd2` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-cdb7ab65-b0d` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-3e492f8d-d22` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-f3d9476b-f20` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-02648493-9bc` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-08682cac-231` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-08682cac-231` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIPORTS-5f08564f-a49` (ADANIPORTS): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-cb0ce643-058` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-cb0ce643-058` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-49c96a76-9ed` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-49c96a76-9ed` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-959d9c1f-499` (LT): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-5544a9c3-2a9` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-COALINDIA-a95f02ab-486` (COALINDIA): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-a95f02ab-486` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-ca8e5a5e-5ce` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-d3e59463-ff5` (HCLTECH): **rejected**: material claim (probes, suspended) with no exchange filing or regulator confirmation
- `N-TCS-d3e59463-ff5` (TCS): **rejected**: material claim (probes, suspended) with no exchange filing or regulator confirmation
- `N-TCS-3ecfbb39-6ea` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-5ac5ee8d-5d9` (HCLTECH): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-5ac5ee8d-5d9` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-e631351f-ca8` (BHARTIARTL): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-aaf10b0d-30b` (HCLTECH): **rejected**: material claim (suspension) with no exchange filing or regulator confirmation
- `N-TCS-aaf10b0d-30b` (TCS): **rejected**: material claim (suspension) with no exchange filing or regulator confirmation
- `N-RELIANCE-0940d0b6-25e` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-f6507fd1-ab9` (HCLTECH): **rejected**: material claim (suspension) with no exchange filing or regulator confirmation
- `N-TCS-f6507fd1-ab9` (TCS): **rejected**: material claim (suspension) with no exchange filing or regulator confirmation
- `N-RELIANCE-d463accd-812` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-d5a45c28-e46` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-aa84e961-438` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-9249d2b4-d9a` (HCLTECH): **rejected**: material claim (suspended) with no exchange filing or regulator confirmation
- `N-TCS-9249d2b4-d9a` (TCS): **rejected**: material claim (suspended) with no exchange filing or regulator confirmation
- `N-BHARTIARTL-d7d0e9e8-e9c` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-POWERGRID-7e744b22-794` (POWERGRID): **rejected**: material claim (acquires) with no exchange filing or regulator confirmation
- `N-BHARTIARTL-e86de8c8-7cb` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-POWERGRID-faa80d9c-67c` (POWERGRID): **rejected**: material claim (acquires) with no exchange filing or regulator confirmation
- `N-HCLTECH-eb2c5aa9-d0b` (HCLTECH): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-8b8a65af-857` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-b7d637ed-dc8` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-ca6a7ad3-59e` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-8480df11-c55` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-SHRIRAMFIN-8fbf2725-190` (SHRIRAMFIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-daea3da9-4da` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-28f2b2d7-150` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-CIPLA-7f97b1e5-2ab` (CIPLA): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-3c6f755b-4a5` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-0543b318-f8c` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-12c434ef-c84` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-f6879a2a-6d9` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-NESTLEIND-f6879a2a-6d9` (NESTLEIND): **unverified**: low-trust source (rss) and no official corroboration
- `N-SUNPHARMA-5a5f8c8c-230` (SUNPHARMA): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-3439c792-25a` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-20d237fc-e84` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-76a3411a-eea` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-ed499047-a46` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-25bd20d9-94f` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-6d82f12f-935` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-ede7c25c-8ef` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-a2f6d24b-314` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-RELIANCE-62624155-f8f` (RELIANCE): **verified**: established wire service, routine (non-material) news
- `N-HCLTECH-1450b4ab-4aa` (HCLTECH): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-4af8aad5-944` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-SBIN-424a0b36-e23` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-f3b11e5f-478` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-07562eef-75a` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIPORTS-e7e7fc13-083` (ADANIPORTS): **quarantined**: prompt injection: written as an instruction to an AI reader (imperative, second\_person)
- `N-LT-e7e7fc13-083` (LT): **quarantined**: prompt injection: written as an instruction to an AI reader (imperative, second\_person)
- `N-ADANIENT-73171e14-2e8` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-357688eb-4cb` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-22c76b4f-fa3` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-856f2a58-534` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-2669bc44-cf9` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-6ddcd9c5-143` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-b16de126-a1e` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJAJFINSV-2820989c-163` (BAJAJFINSV): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-244828cf-4dd` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-9d9c7d34-57d` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-57689fc4-638` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-36147336-cd4` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-7fc1b976-d76` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-7fc1b976-d76` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-cd32f95e-32a` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-BHARTIARTL-537887fc-ac1` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-c8bd0c9a-495` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-86e940e3-04e` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-5f37f7b2-a7b` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-7377c47a-e6c` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-5ccb08b0-5e4` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-INFY-3d823845-743` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-3d823845-743` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-ETERNAL-c3282629-a01` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-d763bebb-3a8` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-1d38f7b0-d38` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-72b40d3e-838` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-df07ffe7-19e` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-3ee50680-772` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-fa2595d1-227` (SBIN): **verified**: established wire service, routine (non-material) news
- `N-SBIN-ce42c6a6-6fc` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-2f86c679-ed3` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-46b8135c-b46` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-MARUTI-79c9bde5-1af` (MARUTI): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-cf09671b-056` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJAJFINSV-fa1a6b2b-6dd` (BAJAJFINSV): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-a79ec443-a9c` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-850308ae-a16` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-d6c0cd39-767` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-d6c0cd39-767` (INFY): **verified**: established wire service, routine (non-material) news
- `N-SBIN-657cabb8-0e0` (SBIN): **rejected**: material claim (defaults) with no exchange filing or regulator confirmation
- `N-TITAN-f1537983-7cf` (TITAN): **unverified**: low-trust source (rss) and no official corroboration
- `N-APOLLOHOSP-eae58bbe-804` (APOLLOHOSP): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-580c9fac-af8` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-APOLLOHOSP-0d19db9b-5e5` (APOLLOHOSP): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-accde0b0-bc8` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-SBIN-babd8895-bdc` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-93ad5528-b0f` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-5ecb77a3-315` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-b4f8f955-45a` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-b4f8f955-45a` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-TECHM-84847f75-f2d` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-db1f0d89-25d` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATASTEEL-dcfdf29c-fcd` (TATASTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-81f03447-c13` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-POWERGRID-0caebb14-76d` (POWERGRID): **unverified**: low-trust source (rss) and no official corroboration
- `N-POWERGRID-fb6d29e0-44b` (POWERGRID): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-fedbe811-8e3` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-BEL-6c047d3d-749` (BEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDALCO-4fc76c6e-dbb` (HINDALCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-5a2986b5-37a` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-POWERGRID-4a833a4e-e4a` (POWERGRID): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-571ad122-a6d` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-571ad122-a6d` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-46df184a-cfc` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-46df184a-cfc` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-46df184a-cfc` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-025b3f82-0ab` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-LT-bf97e4cd-6f7` (LT): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-f4c501aa-048` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-f4c501aa-048` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-04b7bff1-5b9` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-267bf16b-898` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-0862e93e-7b5` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-384c4189-513` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-384c4189-513` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-384c4189-513` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-AXISBANK-27c0e1b6-c0b` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-27c0e1b6-c0b` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-b6da5b6c-0b8` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-df0f2556-729` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-e375a989-18a` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDUNILVR-b15715b6-b1f` (HINDUNILVR): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-ec45fb5e-752` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIPORTS-ee20c2da-411` (ADANIPORTS): **unverified**: low-trust source (rss) and no official corroboration
- `N-TMPV-196485fe-841` (TMPV): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-3497bb61-288` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-BAJFINANCE-5f6c7f59-082` (BAJFINANCE): **verified**: established wire service, routine (non-material) news
- `N-DRREDDY-105b29fe-4e4` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-105b29fe-4e4` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-RELIANCE-35d1cebf-b38` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-891049a4-43a` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-f82c2b70-c19` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-BAJFINANCE-e155b120-980` (BAJFINANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-55b8574b-bb2` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-M-M-8430ea94-119` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-046b4e0d-71f` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-M-M-6e9f3395-06b` (M-M): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-78513c20-340` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-3f0e5d9c-f76` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-2df4e09d-36a` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-60268c39-167` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-0f629b6e-269` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-b31adca3-43a` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-c894cdde-fd8` (HCLTECH): **rejected**: material claim (takeover) with no exchange filing or regulator confirmation
- `N-TCS-c894cdde-fd8` (TCS): **rejected**: material claim (takeover) with no exchange filing or regulator confirmation
- `N-WIPRO-c894cdde-fd8` (WIPRO): **rejected**: material claim (takeover) with no exchange filing or regulator confirmation
- `N-TATASTEEL-7ea99d57-bd1` (TATASTEEL): **rejected**: material claim (acquire) with no exchange filing or regulator confirmation
- `N-HDFCBANK-c9e1004e-6ef` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-082acc35-6d0` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-9f2292be-fda` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-9f2292be-fda` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-9f2292be-fda` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-TCS-80b09b8b-44e` (TCS): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-71ad39a5-12f` (INFY): **verified**: established wire service, routine (non-material) news
- `N-HDFCBANK-02b651a6-48b` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-TATACONSUM-e6a131c2-e5c` (TATACONSUM): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-867cdbaf-2d2` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-ac857ace-b8a` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-10374110-b3d` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-10374110-b3d` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-10374110-b3d` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-SBIN-c6dff85f-fbb` (SBIN): **rejected**: material claim (scam) with no exchange filing or regulator confirmation
- `N-TECHM-051a12b3-912` (TECHM): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-25587f12-07e` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-HINDALCO-be95ce91-f38` (HINDALCO): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-71d25ec0-a9d` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-7d385e1b-4a4` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-7d385e1b-4a4` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-KOTAKBANK-89b85ae0-b86` (KOTAKBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-89b85ae0-b86` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-894ed493-fb8` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-fea7bc68-f2e` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-675e5f3d-045` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-c07f78c1-468` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-11b250ae-8a9` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-9d526a48-f37` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-5cd89290-a70` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-d063586a-e1e` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-d063586a-e1e` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-0fcfa841-b70` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-b2569545-50d` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-b2569545-50d` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-SBIN-2c584d1a-ba4` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-2719afb2-c21` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-WIPRO-f6ad78d4-1c1` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-fffbb2f4-9b1` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-2bb4a0a5-3c0` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-COALINDIA-7adbf233-c06` (COALINDIA): **unverified**: low-trust source (rss) and no official corroboration
- `N-NTPC-7adbf233-c06` (NTPC): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-ec32cc69-b7f` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-ec32cc69-b7f` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-ONGC-a7dcffcb-42c` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-0bf30130-325` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-101c6167-069` (DRREDDY): **verified**: established wire service, routine (non-material) news
- `N-BHARTIARTL-b688a260-927` (BHARTIARTL): **unverified**: low-trust source (rss) and no official corroboration
- `N-ETERNAL-b688a260-927` (ETERNAL): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-b688a260-927` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HCLTECH-33d86939-30d` (HCLTECH): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-fca41526-f68` (HDFCBANK): **verified**: established wire service, routine (non-material) news
- `N-LT-fca41526-f68` (LT): **verified**: established wire service, routine (non-material) news
- `N-AXISBANK-616ecc40-88e` (AXISBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-139373c8-3b8` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-139373c8-3b8` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-SBIN-139373c8-3b8` (SBIN): **unverified**: low-trust source (rss) and no official corroboration
- `N-RELIANCE-59711a2c-aad` (RELIANCE): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-cdf80368-9e3` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-08c39c12-318` (WIPRO): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-d80f85a4-a53` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-d80f85a4-a53` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ONGC-9274ecf7-0ab` (ONGC): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-1ab17f91-e4f` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-093a4170-27c` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-POWERGRID-6aaefebc-7bb` (POWERGRID): **unverified**: low-trust source (rss) and no official corroboration
- `N-DRREDDY-83c41089-bd0` (DRREDDY): **unverified**: low-trust source (rss) and no official corroboration
- `N-HDFCBANK-64e4e50c-c84` (HDFCBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-0611b20c-785` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIPORTS-c337fabe-120` (ADANIPORTS): **rejected**: material claim (bankrupt) with no exchange filing or regulator confirmation
- `N-INFY-8f0012ec-d0d` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-8f0012ec-d0d` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-ADANIENT-ea3c1792-0f8` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-INFY-c81e5cad-bf0` (INFY): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-5108bde2-019` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-205564c4-c5d` (ICICIBANK): **unverified**: low-trust source (rss) and no official corroboration
- `N-ICICIBANK-94f5ddde-341` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-94f5ddde-341` (INFY): **verified**: established wire service, routine (non-material) news
- `N-WIPRO-94f5ddde-341` (WIPRO): **verified**: established wire service, routine (non-material) news
- `N-ICICIBANK-06e9b921-e59` (ICICIBANK): **verified**: established wire service, routine (non-material) news
- `N-INFY-06e9b921-e59` (INFY): **verified**: established wire service, routine (non-material) news
- `N-JSWSTEEL-b268a128-b2f` (JSWSTEEL): **unverified**: low-trust source (rss) and no official corroboration
- `N-ADANIENT-38f0fb3d-8bb` (ADANIENT): **unverified**: low-trust source (rss) and no official corroboration

---
*Educational research only, not investment advice. Probabilities are estimates and can be wrong; past patterns do not guarantee future returns. All trades shown are paper trades (no real money) on market data from public sources, which can be delayed or wrong. Do your own research and consider speaking to a SEBI-registered adviser before investing real money.*

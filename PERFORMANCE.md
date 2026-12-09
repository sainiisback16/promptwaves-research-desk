# Performance

Measured with `python scripts/benchmark.py` (offline mode, 50 companies, 900 trading days,
~1,500 documents, single CPU core of a cloud container). Time is wall-clock without tracing;
peak memory is a second, traced pass (`tracemalloc`, Python + NumPy/pandas buffers).

## Before vs after (Round 1 resubmission)

| Stage | Before (s) | After (s) | Speed-up | What changed |
|---|---|---|---|---|
| Load dataset | 0.055 | 0.059 | — | + schema validation, still ~0.06 s |
| Features (all signal panels) | 0.087 | 0.039 | 2.2× | `sue_panel` without `iterrows`; relative prices computed once (E1, E7) |
| **Walk-forward fit + calibration** | **6.913** | **0.501** | **13.8×** | z-scores computed once per date and combined in NumPy instead of ~540 pandas recombinations (E3); RBI event moves computed once (E2); signals memoised (E8) |
| Forecast at T | 0.063 | 0.032 | 2.0× | memoised signals |
| Firewall (all documents) | 0.040 | 0.042 | — | official documents indexed by company; coordinated-post scan stops when the 6 h window closes (E4, E5) |
| Research + debate + portfolio + stress | 0.211 | 0.184 | 1.1× | Monte Carlo vectorised (E6) |
| Policy backtest | 1.286 | 0.517 | 2.5× | reuses the signals computed during fit; daily returns computed once (E8) |
| **Live Market Shock re-run** | **0.433** | **0.174** | **2.5×** | price panels shared with the live copy, only macro/news recomputed (E9) |
| **Full offline run, end to end** | **7.407** | **1.324** | **5.6×** | all of the above |

Peak memory of a full run: 8.1 MB → 10.1 MB. The extra ~2 MB holds the caches (relative prices,
forward returns, daily returns, per-date signals) that buy the 5.6× speed-up; a deliberate trade.
Every output file (`forecasts.csv`, `portfolio.csv`, `evidence.json`, `firewall.json`,
`backtest.json`, `report.md`) was compared byte for byte before and after: **identical**.

## Other efficiency measures
* **LLM calls (E11):** one fact-extraction call per company instead of one per document (~6× fewer),
  a per-run budget (`DESK_LLM_MAX_CALLS`, default 200), and a disk cache keyed by model + prompt.
  Offline mode makes zero calls.
* **App (E12):** the base run is cached once per server; identical Market Shock inputs replay from a
  per-session cache; only the named company (or the 5 most-moved companies for a market-wide item)
  is re-researched.
* **Mock generator (E13):** inner loop vectorised across companies, same seed and byte-identical data.
* **Memory (E10):** documents use `__slots__`; no intermediate copies of the price matrix are kept.
* **Light mode:** `python -m desk run --light` skips the policy backtest (about 0.5 s less).

## Final build: the price of a stronger firewall
The obfuscation-resistant injection scanner (`BENCHMARKS.md` §1) checks several canonical views of each
text, about 0.45 ms per document on a cold cache instead of about 0.05 ms. A full offline run went from
0.83 s to about 1.0–1.2 s. Verdicts are cached by text, so a live Market Shock re-run pays only for the new
item. Counterfactuals cost about 10 ms in total: the flip score is solved once per news adjustment with a
NumPy calibration path, which replaced a pandas loop that had cost 6 s. All firewall quantifiers are bounded
(ReDoS fuzz: worst case 0.12 s on 20,000 characters).

## Complexity
| Step | Before | After |
|---|---|---|
| Walk-forward fit over D dates | O(D²) pandas combines | O(D) z-scores + O(D²) NumPy means (microseconds each) |
| Corroboration over N documents | O(N²) | O(N · k), k = official documents of the same company |
| Coordinated posts per company (P posts) | O(P²) | O(P · w), w = posts inside the 6 h window |
| Monte Carlo (M paths × H days) | Python loop over M | one array operation |

Reproduce: `python scripts/benchmark.py` (add `--no-memory` for a faster timing-only run, `--json` for CI).

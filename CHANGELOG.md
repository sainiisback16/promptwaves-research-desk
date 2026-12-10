# Changelog

## 1.4.0 (official RBI data, trusted news, one rule for backtest and app)
- RBI table: all 18 MPC decisions from Feb 2024 to Dec 2026 (Jun and Aug 2026 added), each linked to the
  RBI's own press-release PDF or policy archive, with the source of the expected move named per row.
- News: only an allow-list of established publishers (`TRUSTED_PUBLISHERS`); no open web search. An
  Economic Times and Moneycontrol RSS reader (`defusedxml`) is included and used when those sites are
  reachable. Snapshot: 135 news items, none quarantined.
- The RBI event effect is now one rule used by the walk-forward backtest, the portfolio backtest and today's
  forecasts. Its cap fell from ±5 to ±1 point because ±5 made calibration worse (BENCHMARKS section 6).
  Cards say how many past RBI surprises the effect rests on, and "1 percentage point" is singular.
- Ledger `resolves_on` skips NSE holidays (`config.MARKET_HOLIDAYS`): 2027-01-08.
- Rate news is neutral only for central-bank decisions; a bank's own FD rate change keeps its tone.
- Removed the drawdown control (it lowered live Sharpe from 0.31 to −0.19).
- A news story appears on a company's card only if it names that company (press short names such as
  HCLTech, Airtel, L&T included); 93 of 135 Yahoo-tagged stories did not.
- Tone of real wire copy: common inflected words (rose, slumped, subdued…) and VADER's "but" rule, so
  "a strong quarter, but a slow start expected" no longer reads as good news.
- The Overview tab says where the data comes from ("Where the data comes from").
- The real-news false-alarm benchmark keeps the earlier 587-item snapshot as a fixture: 2 of 530 flagged.

## 1.3.0 (live NSE data, for the final problem statement)
- New `scripts/fetch_live.py`: a reproducible snapshot of the 50 NIFTY 50 stocks and the index from Yahoo
  Finance via `yfinance` (split-adjusted close), results dates and reported EPS, company news with links,
  and a sourced table of RBI repo decisions. `data/live/` is now the default dataset; `mock` stays for tests
  and benchmarks. README has a "Data sources" section.
- Documents keep their source `url` (https only) and every citation links to it; companies show their name.
- The claim checker recognises the real tickers of the loaded dataset, not only mock codes like A12.
- Portfolio: core–satellite (rule picks plus an equal-weight core of names not expected to lag). On live data
  the rule held 100% cash; core–satellite returned +4.8% (Sharpe 0.31, max drawdown 8.8%) vs NIFTY 50 +1.3%
  (0.14, 13.4%), walk-forward.
- Firewall: fewer false alarms on real news (live items quarantined 25 → 2 of 587) with unchanged attack
  metrics. New benchmark metric `redteam.real_news_false_alarm_rate` and a guard test.
- Optional Grossman–Zhou drawdown control, tested and left off (it lowered live Sharpe).
- Interest-rate news tagged to a company ("RBI raised the repo rate") no longer counts as good or bad company
  news: "raised" read as positive and moved HDFC Bank +2 points, double counting the macro signal.
- RBI surprises now move forecasts through a capped event effect, Φ(μ/σ) − 0.5 (at most ±5 points), outside
  the calibration. On live data the calibrator had shrunk the RBI signal to zero, so the real-shock case in
  the Market Shock lab changed nothing. Cards say how much the RBI decision moved the estimate and cite the
  statement. The lab also no longer says an accepted item "was not allowed to influence the desk".
- A news item moves a forecast only if the cited sentence names the company (ticker, name, or a distinctive
  short name such as "Tata Motors"). Yahoo tags market wraps ("Asian equities traded in the US decline") to
  individual stocks; they had moved INFY, WIPRO and DRREDDY −2 points. Filings and company releases are exempt.
- "What we ignored" shows the most serious items first, with headlines: 3 in Simple, 10 in Detailed, then a
  count (live cards had up to 25). A blocked document's words are never echoed.
- Wording: the "never de-anonymise" rule is replaced by "name and link every source"; the disclaimer says
  public data can be delayed or wrong. App presets are picked from the loaded dataset.

## 1.2.1
- The 6-month momentum signal was labelled "strong price trend" even when its value was negative. It is now
  "price trend vs the market over 6 months".
- The skeptic's mixed-signals point is now worded "Mixed signals: X is pushing the score up, but Y is pushing
  the score down." The old framing sat just under the claim-support bar once the label changed. A new
  benchmark guard checks that every claim our own agents write passes the reference judge.
- Gemini: if the smart model is retired (HTTP 404) or out of free quota (429), the desk retries once on the
  fast model and keeps using it for the run, instead of silently dropping to offline rules.
- New `python -m desk llm-check`: asks the API which models the key can use, flags configured names that
  are missing, and makes one tiny test call. The key is never printed.
- Streamlit secrets can now also set `GEMINI_FAST_MODEL`, `GEMINI_SMART_MODEL`, `DESK_LLM_MAX_CALLS` and
  `DESK_DATA`. New `docs/DEPLOY.md` (clean-install cold start 6 s, 214 MB RAM).
- The same sentence from several documents is now one bullet with every citation, instead of repeated
  bullets (Flesch 79.7 → 82.2 on the benchmark cards).
- New `docs/DEMO.md` (3-minute video script mapped to the scoring weights, live Market Shock runbook,
  submission checklist) and a full 2× screenshot set in `docs/screenshots/`.

## 1.2.0 (final build: benchmark-driven, research-backed)
Every change was measured with a new benchmark suite (`bench/`, `BENCHMARKS.md`) and kept only if it
beat the recorded baseline.

**Benchmark suite**
- One number per judging criterion, across five mock seeds, all walk-forward: Brier / log loss / ECE /
  Murphy decomposition, claim support, red-team attack success and false positives, Market Shock rehearsal,
  Sharpe / CVaR / deflated Sharpe, readability and runtime. `python -m bench --compare baseline`.
- The policy backtest is now strictly walk-forward (calibration fitted on earlier dates only).

**Kept**
- Firewall: canonical views (NFKC, HTML entities, confusables, de-leet, de-spaced, base64); English, Hindi
  and Hinglish patterns; a generic "instruction to an AI reader" detector; stemmed and Hindi material-event
  words; unattributed wire stories are no longer auto-verified. Attack success 78% → 1.1% (held-out 13%),
  false positives 0.11% → 0%, fake shocks moving a forecast 14% → 0%.
- Claim-support checker (`desk/evidence/support.py`): numbers, company IDs, tone and wording of every claim
  against its cited passages. Unsupported claims accepted 100% → 2.5%; the Skeptic now cites what it says.
- Counterfactual explanations ("what would change this view"), exact for the linear score, in English and
  Hindi, plus a 100-dot icon array in the app.

**Tested and not adopted (evidence in `BENCHMARKS.md`)**
- Venn–Abers and isotonic calibration: no significant difference from Platt (Diebold–Mariano |t| < 0.4).
- Ledoit–Wolf minimum-variance and CVaR-optimised sizing: not significantly better than the simple rule.
  Both are available via `config.CALIBRATION_METHOD` / `config.PORTFOLIO_METHOD`, to re-test on the
  official data.

**Other**
- SciPy added (compiled isotonic regression, HiGHS LP). ReDoS hardening of the firewall regexes.
- 207 → 274 tests, including benchmark guard tests that fail CI if the gains regress.

## 1.1.0 (Round 1 resubmission)
**Security**
- Fixed XSS: document and model text is escaped before display; the app no longer renders card
  Markdown with `unsafe_allow_html`; sources moved into a native expander.
- Fixed path traversal in `load(name)` / `DESK_DATA` (name whitelist + resolved-path check).
- New `desk/validation.py` for live Market Shock input (length, type, company, source type).
- Dataset schema validation; malformed document lines skipped and counted.
- LLM: provider abstraction, HTTPS-only transport, retries with backoff, call budget, strict JSON size
  and shape checks, agent output scanned for injections, model-name validation, key never in errors.
- Hidden HTML comments and zero-width/bidi characters are now hard prompt-injection signals.
- Per-session cooldown and cap for live re-runs; pinned dependencies; Dependabot; bandit and
  pip-audit in CI; `SECURITY.md` threat model.

**Testing**
- 13 → 200+ tests, one file per module, tiny in-memory dataset, no-look-ahead test, fake LLM provider
  and HTTP transport, Streamlit `AppTest` smoke tests, CLI tests; coverage ≈ 95% (CI floor 85%).
- `pyproject.toml` (pytest, coverage, ruff, mypy, bandit config); no side effects on import
  (`config.load_env()`); Market Shock logic moved to UI-free `desk/shock.py`; long functions split.
- GitHub Actions on Linux/Windows/macOS × Python 3.11–3.13; `CONTRIBUTING.md`.

**Efficiency**
- Full offline run 7.4 s → 1.3 s; walk-forward fit 6.9 s → 0.5 s; live shock 0.43 s → 0.17 s, with
  byte-identical outputs. Details in `PERFORMANCE.md` and `scripts/benchmark.py`.
- One LLM extraction call per company instead of per document.

**Accessibility**
- English/Hindi switch for all fixed text, Simple/Detailed reading levels, probability as %, "N in 10"
  and words, large-text toggle, high-contrast theme, read-aloud, glossary, ₹ and Indian dates.
- CLI `card`, `glossary`, `shock` commands with JSON output; `--light` mode.
- Docker, docker compose, GitHub Codespaces devcontainer, Makefile and `run.ps1`; `ACCESSIBILITY.md`.

## 1.0.0 (Round 1)
- Initial multi-agent research desk: quant engine, firewall, research and debate agents, citations,
  paper portfolio with stress tests, guardrails, Streamlit app, mock dataset.

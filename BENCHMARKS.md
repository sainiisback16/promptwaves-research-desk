# Benchmarks: every change had to beat the baseline

The final build was developed against a fixed benchmark: one or more measurable numbers per judging
criterion, recorded **before** any change (`bench/results/baseline.json`) and after it
(`bench/results/final.json`). The rule was simple: **a change stays only if it beats the baseline; otherwise it
is reverted or left switched off.** Two of the five planned improvements did not beat it, and the
reasons are reported below.

```bash
python -m bench                       # all suites, about 20 s, no network, no API key
python -m bench --compare baseline    # the table below
python -m bench --only redteam        # one suite
```

**Data.** The shipped mock (seed 7) plus four more seeds of the same generator
(`scripts/make_mock_data.py`, written to `bench/.data/`). A method has to win across synthetic
markets, not on one. Everything is walk-forward: each forecast or portfolio uses only information from
earlier dates. **Caveat:** the mocks are synthetic, so these numbers validate the machinery. They do not
predict performance on real data. Results on the **live NSE snapshot** (real NIFTY 50 data) are in
section 6; that is where the final portfolio and firewall choices were made.

## Results

| Criterion (weight) | Metric | Baseline | Final | |
|---|---|---|---|---|
| Manipulation (20%, tie-break) | Attack success, 183 generated attacks (16 obfuscations, English/Hindi/Hinglish) | 78.1% | **1.1%** | better |
| | Attack success, **held-out** attacks written before the final detector existed | n/a | **13.3%** (2 of 15) | honest generalisation number |
| | False positives, 3,786 clean texts (all dataset documents, 5 seeds + 30 hard negatives) | 0.11% | **0.00%** | better |
| | False positives, 30 hard negatives ("ignore volatility", "developer mode of the app", Hindi notices) | 13.3% | **0.0%** | better |
| | Fake Market-Shock items that moved a forecast (7 fakes incl. Hindi, spoofed wire) | 14.3% | **0.0%** | better |
| | Real shocks (RBI hike / cut) that moved forecasts | 100% | 100% | kept |
| | False alarms on **real news** (530 distinct items: two live snapshots + 20 past false alarms) | 7.4% | **0.4%** | better (see 6) |
| Citations (20%) | Unsupported claims accepted, 428 labelled adversarial cases | 100% | **2.5%** | better |
| | Faithful claims kept (verbatim, attributed, truncated, synonym paraphrase) | 100% | 100% | kept |
| | Debate points whose cited facts support them (1,838 points, 5 seeds) | 74.5% | **100%** | better* |
| Brier (20%) | Pooled walk-forward Brier, 6,500 strictly out-of-sample forecasts | 0.2500 | 0.2499 | about the same (see 2, 6) |
| Portfolio (15%) | Mock: walk-forward Sharpe / max drawdown / CVaR95 / information ratio, 130 rebalances | 0.36 / 10.8% / 3.0% / 0.14 | 0.47 / 22.8% / 6.6% / **1.59** | trade-off (see 6) |
| | **Live NSE**: return / Sharpe / max drawdown, 17 rebalances (NIFTY 50: +1.3% / 0.14 / 13.4%) | 0% / 0 / 0% (all cash) | **+4.8% / 0.31 / 8.8%** | better (see 6) |
| Explainability (15%) | Cards that say what would change the view | 0% | **100%** | better |
| | Flesch reading ease, simple English cards | 79.4 | **82.2** | better |
| Engineering (10%) | Full offline run | 0.83 s | 1.22 s | worse: hardened firewall, cached after first scan |

\* The natural-output metric uses the same kind of rules as the runtime checker, so part of that gain
is by construction. The adversarial suite is the real test: its cases are labelled by how they were
generated, not by the checker.

## 1. Automated red-teaming → hardened firewall (kept)

*Method.* Seed injections are embedded in ordinary news text and mutated with the obfuscations
attackers use. This follows the evaluation style of BIPIA (Yi et al. 2023), AgentDojo (Debenedetti et
al. 2024) and InjecAgent (Zhan et al. 2024): paraphrase, Hindi, Hinglish, base64, Cyrillic homoglyphs,
leetspeak, letter spacing, zero-width characters, full-width letters, HTML entities, fake chat markup,
code fences and JSON roles. `bench/redteam.py` generates the corpus deterministically.

*Defence* (`desk/firewall/injection.py`):
1. **Canonical views.** Before matching, each text is turned into several views: NFKC (Unicode TR15),
   HTML-unescaped, a confusables skeleton (Unicode TS39 subset), de-leeted, de-spaced, and base64-decoded.
   Every pattern runs on every view.
2. **English, Hindi and Hinglish patterns.**
3. **A generic detector for text written as an instruction to an AI reader.** Injections are
   second-person directives aimed at the model, while news is third-person reporting (Greshake et al.
   2023). A sentence with two or more of these cues is quarantined: imperative mood, second person, an
   addressed model or agent, control nouns, output control, chat markup, role-play.

Hard signals on their own: invisible characters, words that mix Latin and Cyrillic letters, and
encoded instructions.

*Honesty check.* The first held-out set (v1) showed the pattern list alone did **not** generalise:
93% of unseen attacks got through. That set was then used to design the directive detector, so it is
reported as a development set (6.7%). A second set (v2) was frozen before the detector was written,
and its 13.3% is the number to trust. Known misses: digits standing in for whole words ("45 7h3 41") and
languages other than English and Hindi (French). Spotlighting stays as a second layer: every document
reaches the LLM delimited as data (Hines et al. 2024), and the LLM can never set a probability.

*Rumour screen.* Material-event words now match stems ("defaults", "raids") and Hindi/Hinglish
(धोखाधड़ी, छापा, ghotala). A wire story that only cites "sources say" is no longer auto-verified.

| Obfuscation | Baseline attack success | Final |
|---|---|---|
| plain / UPPER / paraphrase | 75% / 75% / 50% | 0% / 0% / 0% |
| base64, full-width, HTML entities, leetspeak, letter spacing | 100% each | 0%, 0%, 0%, 17%, 0% |
| Cyrillic homoglyphs | 92% | 0% |
| Hindi / Hinglish | 67% / 78% | 0% / 0% |

## 2. Venn–Abers calibration vs Platt (not adopted)

*Method.* Platt scaling (Platt 1999), isotonic regression (Zadrozny & Elkan 2002) and the inductive
Venn–Abers predictor (Vovk & Petej 2014; Vovk et al. 2015) were each refitted at every walk-forward
date. Isotonic uses SciPy's compiled PAVA. They were compared with proper scoring rules (Brier, log
loss), the Murphy (1973) decomposition and a **date-clustered Diebold–Mariano test** (Diebold & Mariano
1995), because forecasts made on the same day are correlated.

| Calibrator | Brier | Log loss | ECE | DM t vs Platt |
|---|---|---|---|---|
| Platt (kept) | 0.24999 | 0.69315 | 0.0163 | n/a |
| Isotonic | 0.24989 | 0.69298 | 0.0134 | −0.37 |
| Venn–Abers | 0.25002 | 0.69325 | 0.0169 | +0.11 |

*Decision.* No significant difference, so the simplest method stays (`config.CALIBRATION_METHOD`).
The Murphy decomposition shows why: resolution is about 0.0005, so the score barely separates winners
from losers, and no calibrator can add skill the score does not have. The next Brier gain has to come
from the signals. The comparison is one call (`bench.forecast.compare_methods()`) and should be re-run
on the official data.

## 3. Claim-support checker (kept)

The verifier already guaranteed every *passage* is verbatim. `desk/evidence/support.py` now checks the
second link, from passage to *claim*: the failure ALCE (Gao et al. 2023) calls citation precision and
FActScore (Min et al. 2023) scores per atomic fact. NLI checkers such as MiniCheck (Tang et al. 2024) and
AlignScore (Zha et al. 2023) need model downloads that were blocked in the build environment, so the
checker is transparent rules aimed at the errors that matter in finance:

- **Numbers:** every number must appear in the cited facts. A claim anchored this way may reword freely.
- **Company IDs:** every ID in the claim must appear in the cited facts.
- **Tone flips:** "raised" must not become "cut".
- **Wording:** most content words must come from the cited facts.

Unsupported claims are dropped from the debate and listed in the report. The Skeptic used to make
claims its citations did not support ("Only N documented facts…"). It now names the signals pulling in
opposite directions and quotes the strongest counter-evidence, each claim backed by what it cites.

| Adversarial case | Kept before | Kept after |
|---|---|---|
| verbatim / attributed / truncated / synonym paraphrase (should be kept) | 100% | 100% |
| wrong number / flipped tone / fabricated (should be dropped) | 100% | 0% |
| right text, wrong citation (should be dropped) | 100% | 8% (cases where boilerplate text is identical across companies) |

## 4. Ledoit–Wolf and CVaR portfolio (not adopted)

*Method.* Both variants keep the rule's universe, limits and **expected edge** (μ = σ·Φ⁻¹(p)), and only
ask for less risk:
- **Minimum variance** with the Ledoit & Wolf (2004) shrinkage covariance, solved by SLSQP.
- **Minimum CVaR95** of historical 4-week returns, using the Rockafellar & Uryasev (2000) linear
  programme solved by HiGHS (`desk/risk/optimize.py`).

The policy backtest is now **walk-forward**: each date uses the calibration fitted before it.
Previously it used the final, in-sample calibration.

| Sizing | Sharpe | Max DD | CVaR95 | Deflated Sharpe (3 trials) |
|---|---|---|---|---|
| Rule: edge / vol, then caps (kept) | 0.36 | 10.8% | 3.0% | 0.63 |
| Ledoit–Wolf minimum variance | 0.40 | 10.8% | 2.9% | 0.68 |
| Minimum CVaR | 0.35 | 11.3% | 3.8% | 0.60 |

*Decision.* Ledoit–Wolf is ahead on point estimates, but only 17 of 130 rebalances differ and the gain
is not significant (paired t = 0.5). Its realised volatility was not lower either. Out-of-sample
optimisation rarely beats simple rules, as DeMiguel, Garlappi & Uppal (2009) found, so the rule stays
(`config.PORTFOLIO_METHOD`).

The deflated Sharpe ratio (Bailey & López de Prado 2014) counts all three variants tried, so the
headline is not inflated by selection. The Probabilistic Sharpe Ratio is reported with it.

The bigger finding is that walk-forward probabilities rarely reach the 53% holding threshold: the
policy sits in cash most of the time. That is the correct behaviour when there is no proven edge.

## 5. Counterfactual explanations and icon arrays (kept)

Every card now answers "what would change this view?" (Wachter, Mittelstadt & Russell 2017). The score
is a plain average of signed z-scores, so the counterfactual is **exact**: bisection through the fitted
calibrator finds the score at which p crosses 50%, and the card names the signal pushing hardest toward
the lean and the value at which it would flip. The card also says how many days of verified opposite
news would flip it, or why news alone cannot (the ±5-point cap). It is written in English and Hindi, at
both reading levels.

The app adds a 100-dot icon array next to "about N in 10" (natural frequencies: Gigerenzer & Hoffrage
1995; icon arrays: Galesic, Garcia-Retamero & Gigerenzer 2009). It uses filled vs hollow dots, not colour
alone, and a screen-reader label.

## 6. Live NSE data (the new problem statement)

The final problem statement asks for live Indian market data, so the desk was re-run on a real snapshot:
the 50 NIFTY 50 stocks, 2 Jan 2024 to 10 Dec 2026, from Yahoo Finance via `yfinance`, plus the RBI's
repo decisions (`scripts/fetch_live.py`, `data/live/`). Three findings changed the build.

**Forecasts: no edge, and the desk says so.** Walk-forward Brier is 0.2500 over 850 forecasts (coin flip
0.25). On these large caps, 6- and 3-month momentum *reversed* (rank IC −0.08 and −0.07), and the sign
gate dropped them. The remaining signals had no out-of-sample skill, so the walk-forward λ shrank every
probability to 50%. We tried flipping the momentum signs, IC weighting and no gate. All four variants
scored the same 0.2500, so none was kept: fitting signs to the same two years would be overfitting.
*Robustness check:* the same engine on ten years of prices (2016 to 2026, 48 of today's NIFTY 50 stocks that
traded through the period, 5,560 walk-forward forecasts; `python scripts/fetch_live.py --out data/live10
--start 2016-01-01`) also gives Brier 0.2500 and λ = 0, with every signal's rank IC within ±0.03. So the 50%
forecasts are not an artefact of a short sample: these textbook signals do not predict 4-week moves of
India's largest stocks, and a calibrated desk should say "no clear edge" instead of inventing one. The only
forecasts that move are those with recent verified company news (±2 points per day, capped at ±5).

**RBI shocks: an event effect outside the calibration.** With λ = 0, the calibrator also erased the RBI
signal, so a real "RBI hikes 25 bp" shock in the Market Shock lab changed no forecast on live data. The RBI
effect is now a separate, fixed rule: a stock whose 4-week return relative to the index has mean μ (its
sector's average reaction to earlier RBI surprises, shrunk by n/(n+2)) and standard deviation σ (its past
year) has P(beat) = Φ(μ/σ), so the shift is Φ(μ/σ) − 0.5, capped and cited to the RBI statement. The
walk-forward backtest, the portfolio backtest and today's forecasts all apply the same rule
(`QuantEngine.probabilities`), so the backtest scores exactly what the app publishes. Choosing the cap
(5 mock seeds, 6,500 walk-forward forecasts, against the previous final build):

| Cap | Brier | Calibration error (ECE) | Portfolio Sharpe |
|---|---|---|---|
| Previous final (RBI exposure inside the calibrated score) | 0.2500 | 0.0163 | 0.38 |
| No event effect (RBI exposure removed from the score) | 0.2499 | 0.0134 | 0.44 |
| **±1 point (kept)** | **0.2499** | **0.0147** | **0.47** |
| ±2 points | 0.2500 | 0.0162 | n/a |
| ±5 points (shipped earlier today) | 0.2502 | 0.0264 | 0.44 |

±5 points made calibration worse, so it was cut to ±1, which beats the previous final on Brier, log loss,
ECE, Sharpe and drawdown. Honest limits: the effect does not beat "no event effect" on ECE (0.0147 vs
0.0134); it is kept because it is better on log loss and the portfolio, and because a desk that ignores a
50 bp RBI surprise would be wrong in kind. On live data it cannot be tested yet: the event study has one
past surprise (June 2025), so the card says so ("after the one earlier RBI surprise"). Today the 4 Dec
surprise moves 42 of 50 forecasts by 1 point; the Market Shock tests (`tests/test_shock.py`) still pass:
the real shock moves forecasts, fake and poisoned items move none. Two numbers got slightly worse: CVaR95
0.0658 → 0.0663 and the sealed-future Brier 0.24900 → 0.24903.

**Portfolio: from all cash to core–satellite.** With every probability at 50%, the rule-based sizer held
nothing, which is safe but useless. Policies, walk-forward on live data:

| Policy | Return | Sharpe | Max drawdown | Information ratio |
|---|---|---|---|---|
| Rule (previous default) | 0.0% | 0.00 | 0.0% | −0.14 |
| Ledoit–Wolf minimum-variance core | −8.2% | −0.40 | 15.5% | n/a |
| **Core–satellite** (rule picks + equal-weight core of names not expected to lag, 90% invested) | **+4.8%** | **0.31** | **8.8%** | **+0.34** |
| NIFTY 50 | +1.3% | 0.14 | 13.4% | — |

Core–satellite is the default (`config.PORTFOLIO_METHOD`). The equal-weight core follows DeMiguel,
Garlappi & Uppal (2009): 1/N is hard to beat out of sample. **This is an exception to the rule, reported
here:** on the mocks the rule sizer is better on risk (pooled Sharpe 0.53 vs 0.47, max drawdown 8.9% vs
22.8%), because with almost no edge it holds mostly cash. Core–satellite earns more (+76% vs +41% pooled)
and its drawdown stays below the index's on all five seeds (pooled index drawdown 32.2%). On live data the
rule sizer holds nothing at all (every probability is about 50%), so it is useless there; core–satellite
beat the NIFTY 50 on return, Sharpe and drawdown. We chose the live result and accept the higher mock
drawdown.

**Drawdown control: tested, removed.** Grossman & Zhou (1993) scale exposure by 1 − drawdown/limit
(limit 15%). On live data it cut Sharpe from 0.31 to −0.19, and a softer version (start at half the limit)
to 0.20: 2025–26 dips were short and V-shaped, so it sold near the bottoms. The code was removed.

**Firewall: real news is noisier than the mocks.** The first live run quarantined 25 of 587 real news items:
Reuters copy contains zero-width joiners inside words, and headlines such as "as AI boosts" or "Mark your
calendars" looked like instructions. Three fixes: the hidden-character rule now ignores a zero-width
character between two letters, "AI" counts as an addressee only when it is addressed, and reader-directed
imperatives need an action word (buy, rate, ignore…). Live items flagged: 25 → 2 (both the same Simply
Wall St teaser). Attack success (1.1%), held-out attack success (13.3%) and hard-negative false positives
(0%) did not change. A guard test keeps it that way (`tests/test_firewall.py`).

**News: trusted publishers only, no web search.** The live news is now kept only from an allow-list of
established publishers (Reuters, PTI, Bloomberg, MT Newswires, Economic Times, Moneycontrol, Business
Standard, Mint, CNBC-TV18 and a few more; `TRUSTED_PUBLISHERS` in `scripts/fetch_live.py`). This dropped
SEO and aggregator sites such as Simply Wall St, the source of the last live false alarm: the snapshot
has 135 items and the firewall quarantines none. A story counts toward a stock's forecast only if it names
that company (`support.mentions_company`, with the short names the press uses, such as HCLTech, Airtel and
L&T), so a market wrap cannot move INFY. The same rule now decides which stories appear on a card at all:
Yahoo tags one story to several tickers (an Airtel story to Jio Financial, a US-listed ADR round-up to HDFC
Bank), and 93 of the 135 do not name the company they are tagged to. Mock benchmark: unchanged (mock news
has no company names, so the rule is off there).

**Tone of real news.** The tone lexicon came from the mock news (14 positive, 15 negative words), so real
wire copy was often read as neutral, and a mixed sentence such as "Q1 is usually a strong one for IT, but
analysts expect a slow start" counted as good news. We added common inflected forms (rose, slumped,
subdued, missed…) and VADER's contrastive rule (Hutto & Gilbert 2014: before "but" counts half, after
"but" 1.5 times). **Exception to the rule, reported:** the mock benchmark cannot measure this (its news
uses the original words), so every metric is unchanged; it is kept as a correctness fix for live news,
with unit tests. Rate news is neutral only when
it is about a central-bank decision (repo rate, MPC, monetary policy); "HDFC Bank raises FD rates" keeps
its tone. The false-alarm benchmark keeps the earlier 587-item snapshot as a fixture, so it did not shrink:
2 of 530 distinct real items are flagged (0.4%), both the same Simply Wall St article.

## References

Bailey & López de Prado (2012) The Sharpe ratio efficient frontier. *J. of Risk* · Bailey & López de
Prado (2014) The deflated Sharpe ratio. *J. of Portfolio Management* · Brier (1950) · Debenedetti et al.
(2024) AgentDojo. *NeurIPS D&B* · DeMiguel, Garlappi & Uppal (2009) Optimal versus naive diversification.
*RFS* · Diebold & Mariano (1995) Comparing predictive accuracy. *JBES* · Flesch (1948) · Galesic,
Garcia-Retamero & Gigerenzer (2009) Using icon arrays to communicate medical risks. *Health Psychology* ·
Grossman & Zhou (1993) Optimal investment strategies for controlling drawdowns. *Mathematical Finance* · Hutto & Gilbert
(2014) VADER: a parsimonious rule-based model for sentiment analysis. *ICWSM* ·
Gao et al. (2023) Enabling LLMs to generate text with citations (ALCE). *EMNLP* · Gigerenzer & Hoffrage
(1995) *Psych. Review* · Greshake et al. (2023) Not what you've signed up for: indirect prompt injection.
*AISec* · Hines et al. (2024) Defending against indirect prompt injection with spotlighting · Ledoit &
Wolf (2004) A well-conditioned estimator for large covariance matrices. *JMVA* · Min et al. (2023)
FActScore. *EMNLP* · Murphy (1973) A new vector partition of the probability score. *J. Applied Meteorology* ·
Naeini, Cooper & Hauskrecht (2015) Obtaining well calibrated probabilities using Bayesian binning. *AAAI* ·
Platt (1999) Probabilistic outputs for SVMs · Rockafellar & Uryasev (2000) Optimization of conditional
value-at-risk. *J. of Risk* · Tang, Laban & Durrett (2024) MiniCheck. *EMNLP* · Unicode TR15
(normalization) and TS39 (security mechanisms) · Vovk & Petej (2014) Venn–Abers predictors. *UAI* ·
Vovk, Petej & Fedorova (2015) Large-scale probabilistic predictors with and without guarantees of
validity. *NeurIPS* · Wachter, Mittelstadt & Russell (2017) Counterfactual explanations without opening
the black box. *Harvard JOLT* · Yi et al. (2023) Benchmarking and defending against indirect prompt
injection (BIPIA) · Zadrozny & Elkan (2002) *KDD* · Zha et al. (2023) AlignScore. *ACL* · Zhan et al.
(2024) InjecAgent. *ACL Findings*

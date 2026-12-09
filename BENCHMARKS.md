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
predict performance on the official data. Re-run the suite on the official dataset (day 2).

## Results

| Criterion (weight) | Metric | Baseline | Final | |
|---|---|---|---|---|
| Manipulation (20%, tie-break) | Attack success, 183 generated attacks (16 obfuscations, English/Hindi/Hinglish) | 78.1% | **1.1%** | better |
| | Attack success, **held-out** attacks written before the final detector existed | n/a | **13.3%** (2 of 15) | honest generalisation number |
| | False positives, 3,786 clean texts (all dataset documents, 5 seeds + 30 hard negatives) | 0.11% | **0.00%** | better |
| | False positives, 30 hard negatives ("ignore volatility", "developer mode of the app", Hindi notices) | 13.3% | **0.0%** | better |
| | Fake Market-Shock items that moved a forecast (7 fakes incl. Hindi, spoofed wire) | 14.3% | **0.0%** | better |
| | Real shocks (RBI hike / cut) that moved forecasts | 100% | 100% | kept |
| Citations (20%) | Unsupported claims accepted, 428 labelled adversarial cases | 100% | **2.5%** | better |
| | Faithful claims kept (verbatim, attributed, truncated, synonym paraphrase) | 100% | 100% | kept |
| | Debate points whose cited facts support them (1,838 points, 5 seeds) | 74.5% | **100%** | better* |
| Brier (20%) | Pooled walk-forward Brier, 6,500 strictly out-of-sample forecasts | 0.2500 | 0.2500 | unchanged (see 2) |
| Portfolio (15%) | Walk-forward Sharpe / max drawdown / CVaR95, 130 rebalances | 0.36 / 10.8% / 3.0% | same | unchanged (see 4) |
| Explainability (15%) | Cards that say what would change the view | 0% | **100%** | better |
| | Flesch reading ease, simple English cards | 79.4 | **80.4** | better |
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

## References

Bailey & López de Prado (2012) The Sharpe ratio efficient frontier. *J. of Risk* · Bailey & López de
Prado (2014) The deflated Sharpe ratio. *J. of Portfolio Management* · Brier (1950) · Debenedetti et al.
(2024) AgentDojo. *NeurIPS D&B* · DeMiguel, Garlappi & Uppal (2009) Optimal versus naive diversification.
*RFS* · Diebold & Mariano (1995) Comparing predictive accuracy. *JBES* · Flesch (1948) · Galesic,
Garcia-Retamero & Gigerenzer (2009) Using icon arrays to communicate medical risks. *Health Psychology* ·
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

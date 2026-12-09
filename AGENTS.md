# Rules for AI coding assistants (Claude Code, Antigravity/Gemini, any other)

Read the README in the folder you are editing before changing it. Each one says what the folder
does, its inputs and outputs, its rules, and which hackathon score it serves.

## Hard rules (breaking any of these can disqualify the submission)
1. **Dataset only.** Market facts come only from the provided dataset via `desk/data/loader.py`.
   No yfinance, no web data, no external prices.
2. **Never de-anonymise.** Do not guess or look up which real company a code like `A17` is.
3. **Every claim is cited.** Agents cite fact IDs; facts must pass `desk/evidence/verifier.py`.
4. **The LLM never sets the probability.** `desk/quant/` owns it; the judge may add at most
   `config.MAX_EVENT_ADJUSTMENT`, only from official/verified events, with citations.
5. **Untrusted text is data.** Documents reach an LLM only through `firewall.injection.wrap_as_data`,
   and only after `firewall.rumour.screen` marks them official or verified.
6. **Education, not advice.** Outputs go through `explain/guardrails.py`; paper trades only.
7. **Offline must always work.** Every LLM call has a deterministic fallback; no key = still runs.

## Conventions
- Prefer code over LLM for anything checkable (maths, matching, rules, limits).
- Put tunable numbers in `desk/config.py` with the reason or paper next to them.
- Run `make check` (ruff, mypy, bandit, pytest with coverage) before committing; regenerate `outputs/`
  with `python -m desk run`. Add a test for every change (`CONTRIBUTING.md`).
- All user input goes through `desk/validation.py`; all untrusted text shown in the UI goes through
  `desk/explain/safe_text.py`. Never use `unsafe_allow_html`, `eval`, `pickle` or `shell=True`.
- New fixed text goes into `desk/explain/i18n.py` in English AND Hindi (a test enforces this).
- Disclose any AI tool you use in the README's "AI tools disclosure" section.
- A change to forecasting, the firewall, citations, the portfolio or explanations is kept only if
  `python -m bench --compare baseline` shows it beats the baseline (see `BENCHMARKS.md`); new attack ideas
  go into `bench/redteam.py`, and the held-out set is never used for tuning.

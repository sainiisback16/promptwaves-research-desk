# Accessibility: useful for diverse users and environments

Target user: a first-time investor in India who may read Hindi better than English, may use a phone,
may have low vision, may rely on a keyboard or screen reader, and may have no API key, no GPU and a
slow connection.

## Diverse users

| Need | What the desk does | Where |
|---|---|---|
| Language | Full **English / हिन्दी** switch for every fixed text: interface, research cards, glossary, disclaimer. No API needed (offline templates). Quoted evidence stays in its original language, with a note, so citations remain verifiable. Hindi cards are also written to `outputs/companies_hi.md` | `desk/explain/i18n.py` |
| Reading level | **Simple** (default: short card, 2 reasons per side, no jargon) or **Detailed** (adds "how the number was built" table, quant vs news split, calibration data) | sidebar; `company_card(level=...)` |
| Numeracy | Every probability is shown four ways: **54%**, **"about 5 in 10"**, a word (**"slight positive lean"**) and, in the app, a **100-dot icon array** (filled vs hollow, not colour; screen-reader label "out of 100 cases like this, about 54 would beat the market"), following Gigerenzer & Hoffrage (1995) and Galesic et al. (2009). Money as ₹ with Indian grouping (₹10,00,000); dates as 13 Jun 2025 | `i18n.in_ten`, `explainer.icon_array_html`, `fmt_inr`, `fmt_date` |
| Understanding the "why" | Every card says **what would change this view**: the signal that would have to turn, and how many days of verified news would flip it, or that news alone cannot (Wachter et al. 2017). Simple level in words, Detailed level with numbers, English and Hindi | `desk/explain/counterfactual.py` |
| Colour blindness | Meaning never depends on colour or an icon alone: every verdict, limit status and lean has a text label | app, `VERDICT_LABELS` |
| Low vision | High-contrast theme (text 18.9:1, buttons 7.6:1; WCAG AAA/AA, checked by a test); **Large text** toggle (body 14 → 20 px, headings unchanged) | `.streamlit/config.toml`, `tests/test_accessibility.py` |
| Blind / screen-reader users | Real headings, a caption before every table describing it, labelled form fields, text summaries instead of charts (e.g. Monte Carlo explained in a sentence), no content hidden in images | app |
| Low literacy / prefers listening | **Read aloud** button on each research card using the browser's built-in speech (Hindi voice `hi-IN`, English `en-IN`); free, offline, nothing leaves the device. Also covers the handbook's voice bonus | `app/streamlit_app.py` |
| New to finance | **Glossary** tab (12 terms, English + Hindi): probability, index, Brier score, calibration, momentum, drawdown, paper trading, repo rate, prompt injection… | `i18n.GLOSSARY`, `python -m desk glossary --lang hi` |
| Keyboard only | All controls reachable with Tab; tabs switch with arrow keys; forms submit with Enter (verified with Playwright) | — |

## Diverse environments

| Environment | Support |
|---|---|
| No API key / no internet | Default mode is fully offline and deterministic; the LLM is optional |
| Windows, macOS, Linux; Python 3.11–3.13 | CI runs the full test suite on all 9 combinations |
| Nothing installed | **GitHub Codespaces** (`.devcontainer/`): open in the browser and the app starts |
| Docker | `docker compose up` → http://localhost:8501 |
| Windows without make | `run.ps1` (`.\run.ps1 app`, `.\run.ps1 test`) |
| Low-spec machine | 3 runtime dependencies, no GPU, full run ≈ 1.3 s and ≈ 10 MB peak memory (`PERFORMANCE.md`); `--light` skips the policy backtest |
| No browser / scripts and integrations | CLI: `python -m desk card HDFCBANK --lang hi --level simple`, `--format json`; `python -m desk shock ...`; all outputs also as CSV, JSON and Markdown in `outputs/` |
| Phone | Layout checked at 390 px width: no horizontal scrolling, tabs scroll, tables fit (screenshot in `docs/screenshots/`) |

## How it was checked
* **Automated** (`tests/test_accessibility.py`, `tests/test_app.py`): theme contrast ratios, every
  interface string has a Hindi version with the same placeholders, every signal has a Hindi name,
  rupee/date formats, the app renders in both languages and both reading levels without errors.
* **Browser (Playwright, Chromium):** phone width 390 px (no horizontal overflow), keyboard-only
  navigation (Tab reaches every control; arrow keys + Enter open the Market Shock tab), large-text
  toggle (body 14 → 20 px), Hindi card rendering.

## Known gaps
* Streamlit controls some widget markup (e.g. the data-grid), so its screen-reader support for
  table cells is limited; every table therefore has a caption and the key numbers are repeated in text.
* Agent-written sentences and firewall reasons are in English; card headings, headlines, probabilities
  and explanations are bilingual. More Indian languages can be added as a column in `i18n.py`.
* Read-aloud depends on the voices installed in the user's browser/OS.

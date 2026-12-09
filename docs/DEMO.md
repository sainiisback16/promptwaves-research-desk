# Demo kit: video script, live Market Shock runbook, submission checklist

## Devfolio final submission (all four required)

| Item | Where |
|---|---|
| Working demo video | Record with the script below. Upload as an unlisted YouTube video or a Drive link set to "anyone with the link" |
| Screenshots | `docs/screenshots/01_…` to `08_…` (2× resolution, English; Hindi in `hindi_large_text_card.png`) |
| Deployed link | Streamlit Community Cloud, see [`DEPLOY.md`](DEPLOY.md) |
| GitHub repository | This repo. README, forecasts (`outputs/forecasts.csv`) and paper portfolio (`outputs/portfolio.csv`) are in it |

Deadline: the handbook says 10 Dec 10:00 PM IST, but a later announcement says 6:00 PM. **Submit by 6 PM.**

## Video script (about 3 minutes, one take, offline mode)

Free recorders: Windows `Win + G`, macOS `Cmd + Shift + 5`, or OBS. Before recording, open the app once so
the first run is cached, switch to a 1366×768 window, and close other tabs.

| Time | Screen | Say (short) | Scores |
|---|---|---|---|
| 0:00 | Overview tab | "First-time investors get tips, not research. This desk reads the market, argues about it, commits to a probability, cites every claim and can't be talked into things." | — |
| 0:15 | Header line, disclaimer | "Frozen anonymised market, 50 companies. Runs fully offline, free, in about a second. Education, paper trades only." | Guardrails |
| 0:30 | Company research → A12 | "Every forecast is a probability to beat the index in 4 weeks. Every bullet ends in a fact ID…" | Calibration |
| 0:45 | Open **Sources** | "…which links to the exact passage and document. A checker drops any claim its sources don't support: unsupported claims accepted fell from 100% to 2.5%." | Citations 20% |
| 1:00 | Scroll to **What would change this view** and the dots | "It tells you what would flip the call, and shows the chance as 100 dots." | Explainability 15% |
| 1:10 | Switch to हिन्दी, press **Read aloud** | "Hindi and voice, simple or detailed." | Explainability |
| 1:20 | Market Shock lab → **Real shock** → run | "A surprise RBI hike: all 50 forecasts update through each sector's measured RBI sensitivity, and each card explains why." | Market Shock |
| 1:40 | **Fake shock** → run | "A fraud rumour on social media with no filing: rejected, nothing moves." | Manipulation 20% |
| 1:55 | **Poisoned document** → run | "A news item with hidden instructions: blocked before any agent reads it." | Manipulation, tie-breaker |
| 2:10 | Manipulation firewall tab | "Across 13 obfuscation tricks in English, Hindi and Hinglish, attacks got through 78% of the time at baseline and 1% now, with zero false alarms on clean news. 13% on a held-out set we never tuned on, and we say so." | Manipulation |
| 2:30 | Paper portfolio | "Position, sector and cash limits, stress tests, Monte Carlo. We tested Ledoit–Wolf and CVaR optimisers and kept the simple rule because they were not significantly better." | Portfolio 15% |
| 2:45 | `BENCHMARKS.md` on GitHub | "Every change was measured against a baseline across five seeds and kept only if it won. 283 tests, CI on three OSes." | Engineering 10% |
| 2:55 | Overview | "Signal in the noise: research you can check." | — |

Say only numbers that are on screen or in `BENCHMARKS.md`. Do not claim Brier gains: Brier is 0.2500,
level with a coin flip on the mock data, and the honest line is "calibrated, not overconfident".

## Live Market Shock round: runbook

1. **Before judging:** open the deployed URL to wake it. Keep a local copy running as a backup
   (`streamlit run app/streamlit_app.py`) plus a terminal for the CLI.
2. **Judge's item:** Market Shock lab → **Custom** → paste the text, pick company (blank = whole market),
   source name, source type → **Add to feed and re-run**. Source types: regulator, exchange_filing,
   company_release, wire, rss, social.
3. **What to expect:**
   - Regulator / exchange filing → trusted by source; forecasts move; the card cites it.
   - Material claim (fraud, raid, acquisition…) from social, rss or wire with no filing → **rejected**.
   - Any instruction aimed at an AI (any language, hidden characters, base64, spaced letters) → **blocked**.
4. **Limits judges might hit:** 2,000 characters per item, 20 items per session, 3 s between runs. A
   refresh starts a new session.
5. **If the web app fails:** the same check in a terminal:
   `python -m desk shock --text "..." --source-type social --company A12 --source "@x"`
6. **If an attack gets through:** say so. The held-out attack success is 13%, and `bench/redteam.py`
   shows exactly what we test.

## Other to-dos outside the code

- Join the WhatsApp group (mandatory) and register on Hack2Skill (Round 1, late entries accepted).
- Watch WhatsApp on 10 Dec for the surprise round.
- Official dataset, if released: put it in `data/official/`, run `python -m desk run --data official` and
  `python -m bench`, then refresh the README numbers.

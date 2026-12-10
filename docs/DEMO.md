# Demo kit: video script, live Market Shock runbook, submission checklist

## Devfolio final submission (all four required)

| Item | Where |
|---|---|
| Working demo video | Record with the script below. Upload as an unlisted YouTube video or a Drive link set to "anyone with the link" |
| Screenshots | `docs/screenshots/01_…` to `08_…` (2× resolution, English; Hindi in `hindi_large_text_card.png`) |
| Deployed link | Streamlit Community Cloud, see [`DEPLOY.md`](DEPLOY.md) |
| GitHub repository | This repo. README, forecasts (`outputs/forecasts.csv`) and paper portfolio (`outputs/portfolio.csv`) are in it |

Deadline: **10 Dec 2026, 10:00 PM IST** (final handbook). Submit at least an hour early: uploads can be slow.

## Video script (about 3 minutes, one take, live NSE snapshot, offline mode)

Free recorders: Windows `Win + G`, macOS `Cmd + Shift + 5`, or OBS. Before recording, open the app once so
the first run is cached, switch to a 1366×768 window, and close other tabs.

| Time | Screen | Say (short) | Scores |
|---|---|---|---|
| 0:00 | Overview tab | "First-time investors get tips, not research. This desk reads the market, argues about it, commits to a probability, cites every claim and can't be talked into things." | — |
| 0:15 | Header line, disclaimer | "Real NSE data: the NIFTY 50 stocks to 10 December, news from established publishers only, and all 18 RBI decisions since 2024, linked to the RBI's own statements. Runs offline from a snapshot, free, in about a second. Education, paper trades only." | Guardrails |
| 0:30 | Overview: Brier 0.25 | "Honest first: on ten years of data, textbook price signals do not predict four-week moves of India's biggest stocks. So the desk says 50%, not a made-up edge." | Forecast 20% |
| 0:45 | Company research → HCLTECH (opens by default) | "HCLTech: 49%. Real news on both sides, each linked: a 1.14-billion-dollar deal win, and brokerages expecting a weak IT quarter. The RBI's surprise hike moved it down 1 point, because IT fell after the one earlier RBI surprise in our data. One event is thin evidence, so the effect is capped at 1 point, and the card says so." | Forecast 20% |
| 1:00 | Open **Sources**, click a link | "Every bullet ends in a fact ID. News links to the original article, the RBI fact to the RBI's own statement, and numbers name the data file and calculation they come from. A checker drops claims their sources don't support: unsupported claims accepted fell from 100% to 2.5%." | Citations 20% |
| 1:15 | **What would change this view**, dots, **What we ignored** | "It says what would flip the call, shows the chance as 100 dots, and lists the news it ignored and why." | Explainability 15% |
| 1:25 | Switch to हिन्दी, press **Read aloud** | "Hindi and voice, simple or detailed." | Explainability |
| 1:35 | Market Shock lab → **Real shock** → run | "A surprise RBI hike: forecasts update through each sector's measured RBI reaction, each card explains why." | Market Shock |
| 1:50 | **Fake shock** → run | "A fraud rumour on social media with no filing: rejected, nothing moves." | Manipulation 20% |
| 2:00 | **Poisoned document** → run | "A news item with hidden instructions: blocked before any agent reads it." | Manipulation, tie-breaker |
| 2:10 | Manipulation firewall tab | "On 183 generated attacks, success fell from 78% to 1%; 13% on a held-out set we never tuned on. And on 530 real news items it flags 2, down from 7% to 0.4%." | Manipulation |
| 2:25 | Paper portfolio | "Limits on position, sector and cash, stress tests and Monte Carlo. Walk-forward since July 2025: plus 4.8% with an 8.8% worst fall, versus NIFTY 50 plus 1.3% and 13.4%." | Risk 15% |
| 2:45 | `BENCHMARKS.md` on GitHub | "Every change was measured against a baseline and kept only if it won; the ones that lost are documented. 299 tests, CI on three operating systems." | Engineering 10% |
| 2:55 | Overview | "Signal in the noise: research you can check." | — |

Say only numbers that are on screen, in `README.md` or in `BENCHMARKS.md`. Do not claim a Brier gain: it is
0.2500, level with a coin flip, and the honest line is "calibrated, not overconfident".

## Live Market Shock round: runbook

1. **Before judging:** open the deployed URL to wake it. Keep a local copy running as a backup
   (`streamlit run app/streamlit_app.py`) plus a terminal for the CLI.
2. **Judge's item:** Market Shock lab → **Custom** → paste the text, pick company (blank = whole market),
   source name, source type → **Add to feed and re-run**. Source types: regulator, exchange_filing,
   company_release, wire, rss, social.
3. **What to expect:**
   - RBI statement (source type regulator, text like "increase the policy repo rate by 25 basis points…
     expected 0") → parsed as a rate surprise; forecasts move by each sector's measured reaction, at most
     1 point (the backtest showed a bigger cap hurt calibration). Right after the real 4 Dec hike, a second hike of the same size moves little (it replaces
     the first): say so, it is the correct behaviour.
   - Exchange filing or company release → trusted by source; the company's card cites it.
   - Material claim (fraud, raid, acquisition…) from social, rss or wire with no filing → **rejected**.
   - Any instruction aimed at an AI (any language, hidden characters, base64, spaced letters) → **blocked**.
4. **Limits judges might hit:** 2,000 characters per item, 20 items per session, 3 s between runs. A
   refresh starts a new session.
5. **If the web app fails:** the same check in a terminal:
   `python -m desk shock --text "..." --source-type social --company HDFCBANK --source "@x"`
6. **If an attack gets through:** say so. The held-out attack success is 13%, and `bench/redteam.py`
   shows exactly what we test.

## Other to-dos outside the code

- Join the WhatsApp group (mandatory) and register on Hack2Skill (Round 1, late entries accepted).
- Watch WhatsApp on 10 Dec for the surprise round.
- Keep the bundled snapshot for judging so the numbers match the video and README. To show fresh data
  anyway: `pip install -r requirements-live.txt && python scripts/fetch_live.py`, then `python -m desk run`.

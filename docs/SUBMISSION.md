# Devfolio submission: copy-paste text

Fields and limits are from Devfolio's submission guide for `promptwaves` (name and tagline at most 50
characters, 1 to 6 screenshots, up to 5 links, 1 to 10 technologies).

## Name (19 characters)

Signal in the Noise

## Tagline (44 characters)

AI research you can check: cited, calibrated

## Technologies

Python · Streamlit · pandas · NumPy · SciPy · yfinance · pytest · Docker · GitHub Actions · Gemini API (optional)

## Links

1. Live app: *(your Streamlit Cloud URL)*
2. GitHub: https://github.com/sainiisback16/promptwaves-research-desk
3. Benchmarks: https://github.com/sainiisback16/promptwaves-research-desk/blob/main/BENCHMARKS.md
4. Demo video: *(your video URL; also goes in the video field)*

## Screenshots (pick 6 from `docs/screenshots/`)

`01_overview.png`, `02_company_card_top.png`, `03_counterfactual_icon_array.png`, `04_portfolio.png`,
`05_firewall.png`, `07_shock_fake.png`

## The problem it solves

First-time investors in India get tips, not research: confident calls with no probability, no sources,
and no defence against the rumours and fake "breaking news" that move retail money.

**Signal in the Noise** is a multi-agent research desk for the 50 NIFTY 50 stocks, built on live Indian
market data (Yahoo Finance prices, results and news from established publishers, and every RBI policy
decision since 2024 linked to the RBI's own statement). For each company it:

- **Commits to a probability** that the stock beats the market over 4 weeks, calibrated on a strict
  walk-forward backtest. When the evidence is weak it says "no clear edge" instead of inventing one:
  on 850 live forecasts (and 5,560 over ten years) textbook signals had no edge, and the desk reports that.
- **Cites every claim.** Each bullet ends in a fact ID that points to the exact passage: news links to the
  article, the RBI fact to the RBI statement, numbers to the data and calculation. A checker drops claims
  their sources do not support (unsupported claims accepted: 100% → 2.5% on 428 adversarial cases).
- **Cannot be talked into things.** A firewall blocks hidden instructions (English, Hindi, Hinglish, hidden
  characters, base64) and rejects material rumours with no exchange filing. Attack success: 78% → 1.1%
  on 183 generated attacks, 13% on a held-out set we never tuned on; 0.4% false alarms on 530 real news items.
- **Runs a risk-managed paper portfolio** with position, sector and cash limits, stress tests and Monte
  Carlo. Walk-forward since July 2025: +4.8% (worst fall 8.8%) vs NIFTY 50 +1.3% (13.4%).
- **Explains itself** in plain English or Hindi, simple or detailed, with read-aloud, icon arrays ("5 in 10")
  and "what would change this view".
- **Market Shock lab:** paste any news item (RBI statement, filing, rumour, poisoned document) and see
  what the desk does with it, and why.

Every change was benchmarked against a baseline and kept only if it won; the ones that lost are reported
in `BENCHMARKS.md`. It runs offline, free, in about a second; an LLM (Gemini) is optional.
Education only, paper trades only, not investment advice.

## Challenges we ran into

- **The problem statement changed to live data.** We had built on the organisers' mock dataset, so we
  wrote a reproducible Yahoo Finance snapshot (`scripts/fetch_live.py`) and re-ran every test and benchmark
  on real NSE data.
- **Real data has no easy edge.** Momentum, reversal and earnings signals scored a Brier of 0.250 on two
  years and on ten years of NIFTY 50 data: a coin flip. Instead of tuning until the backtest looked good
  (overfitting), the calibrator shrinks forecasts to 50% and the cards say so.
- **The RBI shock moved nothing.** That honest calibration also erased the RBI signal. We added a separate
  event-study effect (how each sector reacted to past RBI surprises) and backtested it. A ±5-point cap made
  calibration worse, so we cut it to ±1 point, and the card says it rests on one past surprise.
- **Real news broke our firewall.** Reuters copy contains zero-width characters inside words, and headlines
  like "as AI boosts" looked like instructions. False alarms went from 25 to 2 without weakening attack
  detection, with a guard test so it stays that way.
- **News tagged to the wrong company.** Yahoo tags one story to many tickers (an Airtel story to Jio
  Financial). A story now counts only if it names the company, using the short names the press uses.
- **Blocked sources.** Our build machine could not reach the Economic Times, Moneycontrol or RBI sites, so
  the RBI table was entered by hand from official RBI press releases, with the source of each expectation
  named per row. An ET/Moneycontrol RSS reader is included and works where those sites are reachable.

## AI tools used

Claude Code (Anthropic) helped design, research, code, test and document the project. At runtime the desk
uses no model by default; Google Gemini is optional. Declared in the README.

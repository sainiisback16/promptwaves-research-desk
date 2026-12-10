# Deploy: Streamlit Community Cloud (free)

Measured on a clean Python 3.12 install of `requirements.txt` only: first full render in **6 s**,
**214 MB** RAM, all six tabs load with no browser errors. Data ships in the repo (`data/live/`, the NSE snapshot), so
nothing else needs uploading.

## Steps (about 10 minutes)

1. Go to share.streamlit.io and sign in with GitHub.
2. **Create app**, then **Deploy a public app from GitHub**.
3. Fill in:
   - Repository: `sainiisback16/promptwaves-research-desk`
   - Branch: `main`
   - Main file path: `app/streamlit_app.py`
   - App URL: pick a short subdomain, e.g. `signal-in-the-noise`
4. Open **Advanced settings**:
   - Python version: **3.12** (tested in CI; 3.11 and 3.13 also pass)
   - Secrets: leave empty for offline mode (deterministic, zero API calls, always works), or paste:

     ```toml
     DESK_LLM = "gemini"
     GEMINI_API_KEY = "paste-your-key-here"
     DESK_LLM_MAX_CALLS = "60"        # protects the free-tier daily quota
     # Only if `python -m desk llm-check` says a default model is not available:
     # GEMINI_FAST_MODEL = "..."
     # GEMINI_SMART_MODEL = "..."
     ```

     Secrets stay in Streamlit's settings, never in the repo (`.streamlit/secrets.toml` and `.env` are
     git-ignored).
5. Click **Deploy**. The first build installs NumPy, pandas, SciPy and Streamlit (a few minutes).

## Before judging

- Check the key and model names on your own machine first:
  `GEMINI_API_KEY=... python -m desk llm-check`. It lists the models the key can use and makes one tiny
  call. If the smart model is gone or out of free quota, the desk falls back to the fast model by itself;
  if the fast model is gone, it falls back to offline rules, so the app never breaks.
- Free apps go to sleep when nobody visits. Open the URL yourself shortly before judging to wake it.
- Click through: Overview, Company research (card, dot picture, "What would change this view"),
  Paper portfolio, Firewall, Market Shock lab (all three presets), Glossary.
- Add the URL at the top of the README and in the Devfolio submission.

## Data

The app uses the live NSE snapshot in `data/live/` by default (it is in the repo, so the cloud app needs no
network access to Yahoo Finance). `DESK_DATA = "mock"` in the secrets switches to the synthetic dataset. To
refresh the snapshot, run `pip install -r requirements-live.txt && python scripts/fetch_live.py` locally,
then commit `data/live/` and `outputs/`.

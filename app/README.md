# app/
Purpose:  Streamlit UI: overview, research cards, portfolio, firewall log, Market Shock lab.
In / Out: runs `desk.pipeline.Desk` -> interactive pages; the lab injects a feed item and re-runs live.
Rules:    No logic here beyond presentation; everything goes through `desk/`. Keys come from
          Streamlit secrets or env, never from the UI.
Safety:   Card text is escaped in `desk/explain`; no `unsafe_allow_html` for content; live input goes through
          `desk.validation`; per-session cooldown and cap on re-runs.
Access:   English/हिन्दी, Simple/Detailed, large text, read-aloud, glossary, captions on every table.
Scores:   Explainability & UX (15%) · rule "judges can add an item to the feed and re-run live"
Tests:    `tests/test_app.py` (Streamlit AppTest)

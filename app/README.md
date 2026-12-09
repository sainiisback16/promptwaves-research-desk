# app/
Purpose:  Streamlit UI: overview, research cards, portfolio, firewall log, Market Shock lab.
In / Out: runs `desk.pipeline.Desk` -> interactive pages; the lab injects a feed item and re-runs live.
Rules:    No logic here beyond presentation; everything goes through `desk/`. Keys come from
          Streamlit secrets or env, never from the UI.
Scores:   Explainability & UX (15%) · rule "judges can add an item to the feed and re-run live"

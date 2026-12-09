# desk/explain/
Purpose:  Plain-language research cards for a first-time investor, plus guardrails.
In / Out: Verdict + evidence store -> markdown card (English or Hindi, simple or detailed) with [Fact ID] citations
Files:    `explainer.py` cards · `i18n.py` all fixed text in English + Hindi, ₹ and date formats, glossary ·
          `safe_text.py` escapes untrusted text (no XSS) · `guardrails.py` advice rewriting + disclaimers
Rules:    Every claim keeps its fact IDs; full sources listed. `guardrails.sanitize` rewrites advice or
          return-promising language; every output carries the disclaimer. Education, not advice.
Scores:   Req 07 explains simply, Req 08 guardrails · Explainability & UX (15%)
Bench:    `python -m bench --only explain` (reading ease, counterfactual coverage);
          `counterfactual.py` answers "what would change this view" exactly
Tests:    `tests/test_explain_guardrails.py`, `tests/test_accessibility.py`

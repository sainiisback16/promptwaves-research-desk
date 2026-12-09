# tests/
Purpose:  Proves the guarantees: honest probabilities, no look-ahead, verbatim citations, traps caught,
          limits held, guardrails enforced, untrusted input validated and escaped, the three Market Shock
          cases (real hike, fake fraud, poisoned doc), and the app/CLI working in English and Hindi.
Run:      `python -m pytest` (all, ~15 s) · `python -m pytest -m "not integration"` (fast, ~5 s) ·
          `python -m pytest --cov` (coverage, CI fails under 85%)
Layout:   one file per module (`test_<module>.py`). `factories.make_tiny()` builds a 6-company,
          400-day dataset in memory (fixture `tiny`); `ds` / `desk` / `result` use the full mock
          dataset and are marked `integration`. No test touches the network (`FakeProvider`, fake transport).

# desk/data/
Purpose:  The ONLY code that reads dataset files. Returns a `Dataset` object.
In / Out: `data/<name>/*.csv|jsonl` -> `Dataset` (prices, index, earnings, macro events, documents)
Rules:    Never read files anywhere else. Never add external market data. To use the official
          dataset, adapt `load()` here; nothing else should change.
Safety:   Dataset names are whitelisted and must resolve inside `data/` (no path traversal). Every file is
          schema-checked; malformed document lines are skipped and counted. `with_documents` never
          modifies the original and shares price-derived caches (fast live re-runs).
Scores:   Foundation for every requirement. Guards the "no external data / no de-anonymisation" rule.
Tests:    `tests/test_loader.py`

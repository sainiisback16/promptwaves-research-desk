# desk/data/
Purpose:  The ONLY code that reads dataset files. Returns a `Dataset` object.
In / Out: `data/<name>/*.csv|jsonl` -> `Dataset` (prices, index, earnings, macro events, documents)
Rules:    Never read files anywhere else. Live data arrives only as a snapshot written by
          `scripts/fetch_live.py`; a new format is adapted in `load()` here, nothing else should change.
Safety:   Dataset names are whitelisted and must resolve inside `data/` (no path traversal). Every file is
          schema-checked; malformed document lines are skipped and counted. `with_documents` never
          modifies the original and shares price-derived caches (fast live re-runs).
Scores:   Foundation for every requirement. Guards the "one reproducible snapshot" rule.
Tests:    `tests/test_loader.py`

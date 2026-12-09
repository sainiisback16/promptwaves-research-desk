# scripts/
Purpose:  `make_mock_data.py` builds the synthetic Time Machine Market (plus a sealed future);
          `score_sealed.py` scores our outputs against that sealed future, like the judges will.
          `benchmark.py` times every stage and measures peak memory (results in PERFORMANCE.md).
Rules:    The mock plants documented effects (momentum, earnings drift, RBI sensitivity) and the
          handbook's traps. It exists only until the official dataset is wired into the loader.

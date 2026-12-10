# Contributing

## Setup
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python scripts/make_mock_data.py                        # only if data/mock is missing
```

## Before every commit
```bash
ruff check .                                   # lint (style, bugs, security rules)
python -m pytest -q                            # ~200 tests, ~15 s
python -m pytest -q -m "not integration"       # fast tests only, ~5 s
python -m pytest --cov                         # coverage, must stay >= 85%
mypy                                           # types
bandit -r desk app scripts -c pyproject.toml   # security scan
python -m desk run                             # regenerate outputs/ if behaviour changed
```
`make check` (or `.\run.ps1 check` on Windows) runs all of these. CI runs them on every push and
pull request on Linux, Windows and macOS with Python 3.11–3.13.

## Layout
Each folder has a README (purpose, inputs/outputs, rules, tests). Read it before editing.
`AGENTS.md` lists the hard rules (loaded dataset only, name every source, cite everything, the LLM never
sets the probability, untrusted text is data, education not advice, offline always works).

## Tests
* One test file per module (`tests/test_<module>.py`).
* Unit tests use the tiny in-memory dataset `tiny` (fixture) built by `tests/factories.py`:
  6 companies, 400 days, planted traps, built in milliseconds.
* Tests that need the full 50-company mock dataset or the Streamlit app are marked
  `@pytest.mark.integration`.
* No test may touch the network: use `FakeProvider` for the LLM and a fake `transport` for HTTP.

## How to add a signal
1. Compute it point-in-time in `desk/quant/features.py` (value at row t uses data up to t only).
2. Add its expected sign to `SIGNS` and a plain-English name to `PLAIN_NAMES`, plus a Hindi name in
   `desk/explain/i18n.py::SIGNAL_NAMES_HI` (a test fails if you forget).
3. Put any tunable number in `desk/config.py` with the paper that justifies it.
4. Add tests in `tests/test_features.py`: a hand-computed value and inclusion in the no-look-ahead test.
```python
def test_my_signal_matches_hand_computation(tiny):
    panel = F.price_panels(tiny)["my_signal"]
    assert np.isclose(panel["B01"].iloc[350], <value computed by hand>)
```
5. Run the benchmark (`python scripts/benchmark.py`) and the backtest (`python -m desk run`); report
   the Brier change in your pull request.

## How to add a firewall rule
1. Injection patterns: `desk/firewall/injection.py::PATTERNS` (add to `HARD` only if one hit alone is
   never benign). Rumour rules: `desk/firewall/rumour.py`.
2. Add a positive case to `INJECTIONS` and make sure the 20 clean finance sentences in `CLEAN` still
   pass (`tests/test_firewall.py`): false positives hide real news from users.

## How to add a language
Add a column (e.g. `"ta"`) to every entry in `desk/explain/i18n.py` and to `LANGS`; the tests check
that every string has every placeholder.

## Pull requests
Small, focused, with tests. Describe what changed, why, and the before/after numbers if it touches
forecasting or performance. Update `CHANGELOG.md`.

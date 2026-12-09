# Changelog

## 1.1.0 (Round 1 resubmission)
**Security**
- Fixed XSS: document and model text is escaped before display; the app no longer renders card
  Markdown with `unsafe_allow_html`; sources moved into a native expander.
- Fixed path traversal in `load(name)` / `DESK_DATA` (name whitelist + resolved-path check).
- New `desk/validation.py` for live Market Shock input (length, type, company, source type).
- Dataset schema validation; malformed document lines skipped and counted.
- LLM: provider abstraction, HTTPS-only transport, retries with backoff, call budget, strict JSON size
  and shape checks, agent output scanned for injections, model-name validation, key never in errors.
- Hidden HTML comments and zero-width/bidi characters are now hard prompt-injection signals.
- Per-session cooldown and cap for live re-runs; pinned dependencies; Dependabot; bandit and
  pip-audit in CI; `SECURITY.md` threat model.

**Testing**
- 13 → 200+ tests, one file per module, tiny in-memory dataset, no-look-ahead test, fake LLM provider
  and HTTP transport, Streamlit `AppTest` smoke tests, CLI tests; coverage ≈ 95% (CI floor 85%).
- `pyproject.toml` (pytest, coverage, ruff, mypy, bandit config); no side effects on import
  (`config.load_env()`); Market Shock logic moved to UI-free `desk/shock.py`; long functions split.
- GitHub Actions on Linux/Windows/macOS × Python 3.11–3.13; `CONTRIBUTING.md`.

**Efficiency**
- Full offline run 7.4 s → 1.3 s; walk-forward fit 6.9 s → 0.5 s; live shock 0.43 s → 0.17 s, with
  byte-identical outputs. Details in `PERFORMANCE.md` and `scripts/benchmark.py`.
- One LLM extraction call per company instead of per document.

**Accessibility**
- English/Hindi switch for all fixed text, Simple/Detailed reading levels, probability as %, "N in 10"
  and words, large-text toggle, high-contrast theme, read-aloud, glossary, ₹ and Indian dates.
- CLI `card`, `glossary`, `shock` commands with JSON output; `--light` mode.
- Docker, docker compose, GitHub Codespaces devcontainer, Makefile and `run.ps1`; `ACCESSIBILITY.md`.

## 1.0.0 (Round 1)
- Initial multi-agent research desk: quant engine, firewall, research and debate agents, citations,
  paper portfolio with stress tests, guardrails, Streamlit app, mock dataset.

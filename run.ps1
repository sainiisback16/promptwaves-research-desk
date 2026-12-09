# Windows helper (no make needed):  .\run.ps1 install | app | run | test | check | bench
param([string]$Task = "app")
$ErrorActionPreference = "Stop"
switch ($Task) {
  "install" { python -m pip install -r requirements-dev.txt }
  "app"     { streamlit run app/streamlit_app.py }
  "run"     { python -m desk run }
  "test"    { python -m pytest -q }
  "check"   { ruff check .; mypy; bandit -q -r desk app scripts -c pyproject.toml; python -m pytest --cov -q }
  "bench"   { python scripts/benchmark.py }
  default   { Write-Host "Usage: .\run.ps1 install|app|run|test|check|bench" }
}

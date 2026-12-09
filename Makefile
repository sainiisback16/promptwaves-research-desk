# make install | app | run | test | test-fast | check | bench | docker
PY ?= python

install:
	$(PY) -m pip install -r requirements-dev.txt

app:
	streamlit run app/streamlit_app.py

run:
	$(PY) -m desk run

test:
	$(PY) -m pytest -q

test-fast:
	$(PY) -m pytest -q -m "not integration"

check:
	ruff check .
	mypy
	bandit -q -r desk app scripts bench -c pyproject.toml
	$(PY) -m pytest --cov -q

bench:
	$(PY) scripts/benchmark.py

docker:
	docker compose up --build

.PHONY: install app run test test-fast check bench docker

PYTHON ?= python

.PHONY: install lint format-check typecheck test build verify

install:
	$(PYTHON) -m pip install -e ".[dev]"

lint:
	$(PYTHON) -m ruff check .

format-check:
	$(PYTHON) -m ruff format --check .

typecheck:
	$(PYTHON) -m mypy src

test:
	$(PYTHON) -m pytest -q

build:
	$(PYTHON) -m build

verify:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	$(PYTHON) -m mypy src
	$(PYTHON) -m pytest -q --cov=src --cov-report=term-missing --cov-fail-under=80
	$(PYTHON) -m build


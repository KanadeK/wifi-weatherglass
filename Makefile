PYTHON ?= python

.PHONY: install lint format-check typecheck test build demo screenshot verify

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

demo:
	$(PYTHON) scripts/generate_demo.py

screenshot:
	$(PYTHON) scripts/capture_screenshot.py

verify:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .
	$(PYTHON) -m mypy src
	$(PYTHON) -m pytest -q --cov=src --cov-report=term-missing --cov-fail-under=80
	$(PYTHON) -m build

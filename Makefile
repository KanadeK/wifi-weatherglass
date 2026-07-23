PYTHON ?= python

.PHONY: install lint format-check typecheck test build demo screenshot package release-check verify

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

package:
	$(PYTHON) scripts/package_release.py

release-check:
	$(PYTHON) scripts/release_check.py

verify:
	$(PYTHON) scripts/verify.py

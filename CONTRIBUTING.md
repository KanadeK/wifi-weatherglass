# Contributing

Thank you for improving WiFi Weatherglass.

## Development setup

1. Use Python 3.12.
2. Create and activate a virtual environment.
3. Run `python -m pip install -e ".[dev]"`.
4. Run `python -m ruff format .` before submitting changes.
5. Run `scripts/verify.ps1` on Windows or `make verify` where GNU Make is available.

Changes to scoring rules must include unit tests and an update to the scoring documentation.
Changes to adapters must preserve the rule that only the current connection is observed.

## Pull requests

Keep each pull request focused. Describe the user impact, privacy impact, tests run, and any
platform assumptions. Do not include secrets, real SSIDs, BSSIDs, IP addresses, or packet
captures in fixtures.


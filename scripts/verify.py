"""Cross-platform repository verification entry point."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str]) -> None:
    print(f"\n[{label}] {' '.join(command)}", flush=True)
    environment = os.environ.copy()
    environment["PYTHONUTF8"] = "1"
    subprocess.run(
        command,
        cwd=ROOT,
        env=environment,
        check=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--skip-build",
        action="store_true",
        help="Skip the isolated wheel/sdist build when an upstream step already built them.",
    )
    args = parser.parse_args()

    python = sys.executable
    run("lint", [python, "-m", "ruff", "check", "."])
    run("format", [python, "-m", "ruff", "format", "--check", "."])
    run("types", [python, "-m", "mypy", "src"])
    run("demo", [python, "scripts/generate_demo.py"])
    run("demo-drift", ["git", "diff", "--exit-code", "--", "site"])
    with tempfile.TemporaryDirectory(prefix="wifi-weatherglass-pytest-") as pytest_temp:
        run(
            "tests",
            [
                python,
                "-m",
                "pytest",
                "-q",
                "-p",
                "no:cacheprovider",
                "--basetemp",
                pytest_temp,
                "--cov=src",
                "--cov-report=term-missing",
                "--cov-report=xml",
                "--cov-fail-under=80",
            ],
        )
    if not args.skip_build:
        run("build", [python, "-m", "build"])
    print("\nAll verification gates passed.", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

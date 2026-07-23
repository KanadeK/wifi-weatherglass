import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-m", "wifi_weatherglass.cli", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def test_cli_analyzes_real_csv_to_json() -> None:
    completed = run_cli(
        "analyze",
        "examples/stable.csv",
        "--format",
        "json",
    )

    assert completed.returncode == 0
    document = json.loads(completed.stdout)
    report = document["reports"][0]
    assert report["weather"]["level"] == "clear"
    assert report["metrics"]["sample_count"] == 12
    assert "Synthetic Stable Lab" not in completed.stdout
    assert completed.stderr == ""


def test_cli_demo_generates_all_real_reports(tmp_path: Path) -> None:
    output = tmp_path / "demo"

    completed = run_cli("demo", "--output-dir", str(output))

    assert completed.returncode == 0
    assert sorted(path.name for path in output.iterdir()) == [
        "congested.json",
        "congested.md",
        "roaming.json",
        "roaming.md",
        "stable.json",
        "stable.md",
    ]
    assert (
        json.loads((output / "roaming.json").read_text(encoding="utf-8"))["reports"][0]["weather"][
            "level"
        ]
        == "storm"
    )


def test_cli_reports_missing_file_without_traceback() -> None:
    completed = run_cli("analyze", "examples/does-not-exist.csv")

    assert completed.returncode == 2
    assert "CSV file does not exist" in completed.stderr
    assert "Traceback" not in completed.stderr

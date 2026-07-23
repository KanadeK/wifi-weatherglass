import json
from pathlib import Path

import pytest

from wifi_weatherglass.adapters.csv_adapter import CSVAdapter
from wifi_weatherglass.domain.models import ConnectionSample
from wifi_weatherglass.services.analysis import AnalysisService
from wifi_weatherglass.services.reporting import (
    bundle_to_json,
    bundle_to_markdown,
    samples_to_csv,
    write_text_report,
)


def test_json_and_markdown_exports_are_real_and_pseudonymous(
    stable_samples: list[ConnectionSample],
) -> None:
    bundle = AnalysisService().analyze(stable_samples, salt="report-test")

    json_text = bundle_to_json(bundle)
    markdown = bundle_to_markdown(bundle)
    document = json.loads(json_text)

    assert document["schema_version"] == "1.0"
    assert document["reports"][0]["weather"]["level"] == "clear"
    assert "# WiFi Weatherglass report: all" in markdown
    assert "Score components" in markdown
    assert "Network and access-point identifiers are pseudonymized" in markdown
    for raw_value in ("SyntheticLab", "ap-a"):
        assert raw_value not in json_text
        assert raw_value not in markdown


def test_csv_export_round_trips_sanitized_samples(
    stable_samples: list[ConnectionSample],
) -> None:
    exported = samples_to_csv(stable_samples, salt="csv-test")
    loaded = CSVAdapter.from_text(exported)

    assert len(loaded) == len(stable_samples)
    assert loaded[0].signal_dbm == stable_samples[0].signal_dbm
    assert loaded[0].network_id.startswith("network-")
    assert loaded[0].access_point_id.startswith("ap-")
    assert "SyntheticLab" not in exported
    assert "ap-a" not in exported


def test_write_text_report_creates_parent_and_redacts_secret(tmp_path: Path) -> None:
    destination = tmp_path / "nested" / "report.md"

    write_text_report(destination, "Authorization: Bearer secret-value\nsafe")

    content = destination.read_text(encoding="utf-8")
    assert destination.is_file()
    assert "secret-value" not in content
    assert "[redacted]" in content
    assert content.endswith("\nsafe")


def test_write_text_report_propagates_permission_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    destination = tmp_path / "denied" / "report.md"

    def deny_write(
        _path: Path,
        _content: str,
        *,
        encoding: str,
        newline: str,
    ) -> int:
        raise PermissionError("write denied")

    monkeypatch.setattr(Path, "write_text", deny_write)

    with pytest.raises(PermissionError, match="write denied"):
        write_text_report(destination, "report")

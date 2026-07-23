from pathlib import Path

import pytest

from wifi_weatherglass import cli
from wifi_weatherglass.adapters.system_adapter import SystemAdapterError


def test_cli_reports_permission_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def deny_write(
        _path: Path,
        _content: str,
        *,
        encoding: str,
        newline: str,
    ) -> int:
        raise PermissionError("access denied")

    monkeypatch.setattr(Path, "write_text", deny_write)
    result = cli.main(
        [
            "analyze",
            "examples/stable.csv",
            "--output",
            str(tmp_path / "report.md"),
        ]
    )

    assert result == 2
    assert "access denied" in capsys.readouterr().err


def test_cli_reports_collection_network_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    class BrokenAdapter:
        def collect_sample(self, **_kwargs: object) -> object:
            raise SystemAdapterError("probe failed")

    monkeypatch.setattr(cli, "SystemAdapter", BrokenAdapter)
    result = cli.main(
        [
            "collect",
            "--probe-target",
            "192.0.2.1",
            "--output",
            str(tmp_path / "samples.csv"),
            "--count",
            "1",
            "--interval",
            "0",
        ]
    )

    assert result == 2
    assert "probe failed" in capsys.readouterr().err

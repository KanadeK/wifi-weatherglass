from datetime import UTC

import pytest

from wifi_weatherglass.adapters.csv_adapter import CSVAdapter, CSVInputError
from wifi_weatherglass.domain.models import SampleSource

HEADER = (
    "timestamp,signal_dbm,latency_ms,packet_loss_pct,"
    "channel_utilization_pct,channel,network_id,access_point_id,interface_name\n"
)


def test_csv_adapter_parses_valid_timezone_aware_rows() -> None:
    text = HEADER + "2026-01-15T08:00:00Z,-52,14.5,0,22,36,Synthetic Lab,synthetic-ap-a,fixture0\n"

    samples = CSVAdapter.from_text(text, source=SampleSource.FIXTURE)

    assert len(samples) == 1
    assert samples[0].timestamp.tzinfo is UTC
    assert samples[0].signal_dbm == -52
    assert samples[0].channel == 36
    assert samples[0].source is SampleSource.FIXTURE


def test_csv_adapter_preserves_missing_optional_congestion() -> None:
    text = (
        HEADER + "2026-01-15T08:00:00+00:00,-52,14.5,0,,36,Synthetic Lab,synthetic-ap-a,fixture0\n"
    )

    samples = CSVAdapter.from_text(text)

    assert samples[0].channel_utilization_pct is None


def test_csv_adapter_rejects_missing_columns() -> None:
    with pytest.raises(CSVInputError, match="missing required column"):
        CSVAdapter.from_text("timestamp,signal_dbm\n2026-01-01T00:00:00Z,-50\n")


def test_csv_adapter_rejects_invalid_rows_without_echoing_values() -> None:
    private_value = "My Private Network"
    text = HEADER + f"not-a-time,-52,14.5,0,22,36,{private_value},synthetic-ap-a,fixture0\n"

    with pytest.raises(CSVInputError) as error:
        CSVAdapter.from_text(text)

    assert "row 2" in str(error.value)
    assert private_value not in str(error.value)


def test_csv_adapter_rejects_empty_data() -> None:
    with pytest.raises(CSVInputError, match="at least one"):
        CSVAdapter.from_text(HEADER)


def test_csv_adapter_enforces_size_limit() -> None:
    oversized = "x" * (CSVAdapter.MAX_BYTES + 1)

    with pytest.raises(CSVInputError, match="size limit"):
        CSVAdapter.from_text(oversized)


def test_csv_adapter_rejects_missing_file(tmp_path) -> None:
    with pytest.raises(CSVInputError, match="does not exist"):
        CSVAdapter.from_path(tmp_path / "missing.csv")


def test_csv_adapter_rejects_non_utf8_bytes() -> None:
    with pytest.raises(CSVInputError, match="UTF-8"):
        CSVAdapter.from_bytes(b"\xff\xfe\xfa")


def test_csv_adapter_reads_utf8_bom_bytes() -> None:
    payload = (
        "\ufeff" + HEADER + "2026-01-15T08:00:00Z,-52,14.5,0,22,36,"
        "Synthetic Lab,synthetic-ap-a,fixture0\n"
    ).encode()

    samples = CSVAdapter.from_bytes(payload, source=SampleSource.FIXTURE)

    assert len(samples) == 1
    assert samples[0].network_id == "Synthetic Lab"

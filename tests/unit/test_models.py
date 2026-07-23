from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from wifi_weatherglass.domain.models import ConnectionSample, SampleSource


def sample_payload() -> dict[str, object]:
    return {
        "timestamp": datetime(2026, 1, 1, tzinfo=UTC),
        "signal_dbm": -55.0,
        "latency_ms": 15.0,
        "packet_loss_pct": 0.0,
        "channel_utilization_pct": 25.0,
        "network_id": "SyntheticLab",
        "access_point_id": "ap-a",
        "interface_name": "fixture0",
        "source": SampleSource.FIXTURE,
    }


def test_sample_rejects_naive_timestamp() -> None:
    payload = sample_payload()
    payload["timestamp"] = datetime(2026, 1, 1)

    with pytest.raises(ValidationError, match="timezone"):
        ConnectionSample.model_validate(payload)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("signal_dbm", -121),
        ("signal_dbm", 1),
        ("latency_ms", -1),
        ("packet_loss_pct", 101),
        ("channel_utilization_pct", -1),
    ],
)
def test_sample_rejects_out_of_range_metrics(field: str, value: float) -> None:
    payload = sample_payload()
    payload[field] = value

    with pytest.raises(ValidationError):
        ConnectionSample.model_validate(payload)


def test_sample_is_immutable() -> None:
    sample = ConnectionSample.model_validate(sample_payload())

    with pytest.raises(ValidationError):
        sample.signal_dbm = -70

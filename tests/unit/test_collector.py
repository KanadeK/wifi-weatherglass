from collections.abc import Callable
from datetime import UTC, datetime

import pytest

from wifi_weatherglass.adapters.system_adapter import SystemAdapterError
from wifi_weatherglass.domain.models import ConnectionSample, SampleSource
from wifi_weatherglass.services.collector import collect_samples

NOW = datetime(2026, 2, 2, 8, 30, tzinfo=UTC)


class RecordingAdapter:
    def __init__(self) -> None:
        self.calls: list[tuple[str, int, datetime]] = []

    def collect_sample(
        self,
        *,
        probe_target: str,
        probes: int,
        now: Callable[[], datetime],
    ) -> ConnectionSample:
        timestamp = now()
        self.calls.append((probe_target, probes, timestamp))
        return ConnectionSample(
            timestamp=timestamp,
            signal_dbm=-50,
            latency_ms=12,
            packet_loss_pct=0,
            channel_utilization_pct=None,
            channel=36,
            network_id="CurrentNetwork",
            access_point_id="current-ap",
            interface_name="wlan0",
            source=SampleSource.SYSTEM,
        )


class FailingAdapter:
    def collect_sample(self, **_kwargs: object) -> ConnectionSample:
        raise SystemAdapterError("ping returned no successful replies")


def test_collection_uses_injected_clock_and_sleep() -> None:
    adapter = RecordingAdapter()
    sleeps: list[float] = []

    samples = collect_samples(
        adapter,  # type: ignore[arg-type]
        probe_target="192.0.2.1",
        count=3,
        interval_seconds=2.5,
        probes=2,
        clock=lambda: NOW,
        sleeper=sleeps.append,
    )

    assert len(samples) == 3
    assert adapter.calls == [("192.0.2.1", 2, NOW)] * 3
    assert sleeps == [2.5, 2.5]


@pytest.mark.parametrize(
    ("count", "interval"),
    [(0, 1), (10_001, 1), (1, -0.1), (1, 3_601)],
)
def test_collection_rejects_unbounded_requests(count: int, interval: float) -> None:
    with pytest.raises(ValueError):
        collect_samples(
            RecordingAdapter(),  # type: ignore[arg-type]
            probe_target="192.0.2.1",
            count=count,
            interval_seconds=interval,
        )


def test_collection_propagates_network_failure() -> None:
    with pytest.raises(SystemAdapterError, match="no successful replies"):
        collect_samples(
            FailingAdapter(),  # type: ignore[arg-type]
            probe_target="192.0.2.1",
            count=1,
            interval_seconds=0,
        )

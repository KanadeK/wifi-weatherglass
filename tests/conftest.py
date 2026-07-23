from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

import pytest

from wifi_weatherglass.domain.models import ConnectionSample, SampleSource


def make_samples(
    *,
    signals: Sequence[float],
    latencies: Sequence[float],
    losses: Sequence[float],
    congestion: Sequence[float | None],
    access_points: Sequence[str],
    start: datetime | None = None,
) -> list[ConnectionSample]:
    count = len(signals)
    assert all(len(values) == count for values in (latencies, losses, congestion, access_points))
    started = start or datetime(2026, 1, 15, 8, 0, tzinfo=UTC)
    return [
        ConnectionSample(
            timestamp=started + timedelta(minutes=index * 5),
            signal_dbm=signals[index],
            latency_ms=latencies[index],
            packet_loss_pct=losses[index],
            channel_utilization_pct=congestion[index],
            network_id="SyntheticLab",
            access_point_id=access_points[index],
            interface_name="fixture0",
            source=SampleSource.FIXTURE,
        )
        for index in range(count)
    ]


@pytest.fixture
def stable_samples() -> list[ConnectionSample]:
    return make_samples(
        signals=[-50, -51, -49, -50, -52, -50],
        latencies=[12, 14, 13, 15, 13, 14],
        losses=[0, 0, 0, 0, 0, 0],
        congestion=[18, 20, 19, 21, 20, 18],
        access_points=["ap-a"] * 6,
    )


@pytest.fixture
def congested_samples() -> list[ConnectionSample]:
    return make_samples(
        signals=[-59, -61, -60, -62, -60, -61],
        latencies=[42, 78, 51, 92, 58, 84],
        losses=[2, 4, 3, 5, 4, 3],
        congestion=[82, 88, 91, 86, 84, 89],
        access_points=["ap-a"] * 6,
    )


@pytest.fixture
def roaming_samples() -> list[ConnectionSample]:
    return make_samples(
        signals=[-55, -78, -61, -84, -58, -80],
        latencies=[24, 145, 38, 220, 42, 175],
        losses=[0, 9, 2, 14, 3, 11],
        congestion=[44, 58, 49, 61, 52, 57],
        access_points=["ap-a", "ap-b", "ap-b", "ap-a", "ap-c", "ap-c"],
    )

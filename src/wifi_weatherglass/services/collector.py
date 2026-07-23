"""Repeated system sampling with injectable time and sleeping."""

import time
from collections.abc import Callable
from datetime import UTC, datetime

from wifi_weatherglass.adapters.system_adapter import SystemAdapter
from wifi_weatherglass.domain.models import ConnectionSample

Sleeper = Callable[[float], None]
Clock = Callable[[], datetime]


def _utc_now() -> datetime:
    return datetime.now(UTC)


def collect_samples(
    adapter: SystemAdapter,
    *,
    probe_target: str,
    count: int,
    interval_seconds: float,
    probes: int = 4,
    clock: Clock = _utc_now,
    sleeper: Sleeper = time.sleep,
) -> list[ConnectionSample]:
    """Collect a bounded series from one explicit target."""

    if not 1 <= count <= 10_000:
        raise ValueError("sample count must be between 1 and 10000")
    if not 0 <= interval_seconds <= 3_600:
        raise ValueError("sample interval must be between 0 and 3600 seconds")

    samples: list[ConnectionSample] = []
    for index in range(count):
        samples.append(
            adapter.collect_sample(
                probe_target=probe_target,
                probes=probes,
                now=clock,
            )
        )
        if index < count - 1:
            sleeper(interval_seconds)
    return samples

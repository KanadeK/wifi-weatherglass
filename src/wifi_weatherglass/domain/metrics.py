"""Pure aggregate metric calculations."""

from itertools import pairwise
from math import ceil
from statistics import fmean, pstdev

from wifi_weatherglass.domain.models import ConnectionSample, MetricSummary


def _clamp(value: float, lower: float = 0.0, upper: float = 100.0) -> float:
    return max(lower, min(upper, value))


def _nearest_rank(values: list[float], percentile: float) -> float:
    ordered = sorted(values)
    rank = max(1, ceil(percentile * len(ordered)))
    return ordered[rank - 1]


def calculate_metrics(samples: list[ConnectionSample]) -> MetricSummary:
    """Aggregate sorted samples without performing I/O."""

    if not samples:
        raise ValueError("at least one connection sample is required")

    ordered = sorted(samples, key=lambda sample: sample.timestamp)
    signals = [sample.signal_dbm for sample in ordered]
    latencies = [sample.latency_ms for sample in ordered]
    losses = [sample.packet_loss_pct for sample in ordered]
    congestion = [
        sample.channel_utilization_pct
        for sample in ordered
        if sample.channel_utilization_pct is not None
    ]

    signal_stddev = pstdev(signals) if len(signals) > 1 else 0.0
    signal_jumps = [abs(current - previous) for previous, current in pairwise(signals)]
    jump_ratio = sum(jump > 8 for jump in signal_jumps) / len(signal_jumps) if signal_jumps else 0.0
    stability = _clamp(100.0 - signal_stddev * 6.0 - jump_ratio * 30.0)

    latency_deltas = [abs(current - previous) for previous, current in pairwise(latencies)]
    jitter = fmean(latency_deltas) if latency_deltas else 0.0

    roaming_events = sum(
        current.access_point_id != previous.access_point_id
        for previous, current in pairwise(ordered)
    )

    return MetricSummary(
        sample_count=len(ordered),
        started_at=ordered[0].timestamp,
        ended_at=ordered[-1].timestamp,
        signal_mean_dbm=round(fmean(signals), 2),
        signal_min_dbm=round(min(signals), 2),
        signal_stddev_db=round(signal_stddev, 2),
        signal_stability_score=round(stability, 2),
        latency_mean_ms=round(fmean(latencies), 2),
        latency_p95_ms=round(_nearest_rank(latencies, 0.95), 2),
        latency_jitter_ms=round(jitter, 2),
        packet_loss_pct=round(fmean(losses), 2),
        channel_utilization_pct=round(fmean(congestion), 2) if congestion else None,
        roaming_events=roaming_events,
    )

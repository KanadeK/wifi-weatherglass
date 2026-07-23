"""Threshold-based anomaly timeline generation."""

from wifi_weatherglass.domain.models import (
    AnomalyEvent,
    AnomalyKind,
    AnomalySeverity,
    ConnectionSample,
)


def detect_anomalies(samples: list[ConnectionSample]) -> list[AnomalyEvent]:
    """Return chronologically sorted threshold crossings and roam events."""

    ordered = sorted(samples, key=lambda sample: sample.timestamp)
    events: list[AnomalyEvent] = []
    previous: ConnectionSample | None = None

    for sample in ordered:
        if sample.signal_dbm < -75:
            events.append(
                AnomalyEvent(
                    timestamp=sample.timestamp,
                    kind=AnomalyKind.WEAK_SIGNAL,
                    severity=(
                        AnomalySeverity.CRITICAL
                        if sample.signal_dbm < -85
                        else AnomalySeverity.WARNING
                    ),
                    observed=sample.signal_dbm,
                    threshold=-75,
                    message=f"Signal fell below -75 dBm ({sample.signal_dbm:.1f} dBm).",
                )
            )
        if sample.latency_ms > 100:
            events.append(
                AnomalyEvent(
                    timestamp=sample.timestamp,
                    kind=AnomalyKind.HIGH_LATENCY,
                    severity=(
                        AnomalySeverity.CRITICAL
                        if sample.latency_ms > 250
                        else AnomalySeverity.WARNING
                    ),
                    observed=sample.latency_ms,
                    threshold=100,
                    message=f"Latency exceeded 100 ms ({sample.latency_ms:.1f} ms).",
                )
            )
        if sample.packet_loss_pct > 2:
            events.append(
                AnomalyEvent(
                    timestamp=sample.timestamp,
                    kind=AnomalyKind.PACKET_LOSS,
                    severity=(
                        AnomalySeverity.CRITICAL
                        if sample.packet_loss_pct > 10
                        else AnomalySeverity.WARNING
                    ),
                    observed=sample.packet_loss_pct,
                    threshold=2,
                    message=(f"Packet loss exceeded 2% ({sample.packet_loss_pct:.1f}%)."),
                )
            )
        if sample.channel_utilization_pct is not None and sample.channel_utilization_pct > 75:
            events.append(
                AnomalyEvent(
                    timestamp=sample.timestamp,
                    kind=AnomalyKind.CONGESTION,
                    severity=(
                        AnomalySeverity.CRITICAL
                        if sample.channel_utilization_pct > 90
                        else AnomalySeverity.WARNING
                    ),
                    observed=sample.channel_utilization_pct,
                    threshold=75,
                    message=(
                        f"Channel utilization exceeded 75% ({sample.channel_utilization_pct:.1f}%)."
                    ),
                )
            )
        if previous is not None and sample.access_point_id != previous.access_point_id:
            events.append(
                AnomalyEvent(
                    timestamp=sample.timestamp,
                    kind=AnomalyKind.ROAM,
                    severity=AnomalySeverity.WARNING,
                    observed=1,
                    threshold=0,
                    message="The connected access point changed between samples.",
                )
            )
        previous = sample

    return sorted(events, key=lambda event: (event.timestamp, event.kind.value))

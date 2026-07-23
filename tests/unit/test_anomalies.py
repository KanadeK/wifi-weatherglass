from wifi_weatherglass.domain.anomalies import detect_anomalies
from wifi_weatherglass.domain.models import AnomalyKind


def test_anomaly_timeline_records_failures_and_roams(roaming_samples) -> None:
    anomalies = detect_anomalies(roaming_samples)
    kinds = {event.kind for event in anomalies}

    assert AnomalyKind.WEAK_SIGNAL in kinds
    assert AnomalyKind.HIGH_LATENCY in kinds
    assert AnomalyKind.PACKET_LOSS in kinds
    assert AnomalyKind.ROAM in kinds
    assert [event.timestamp for event in anomalies] == sorted(
        event.timestamp for event in anomalies
    )


def test_stable_samples_have_no_anomalies(stable_samples) -> None:
    assert detect_anomalies(stable_samples) == []

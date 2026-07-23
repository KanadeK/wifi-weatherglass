import pytest

from wifi_weatherglass.domain.metrics import calculate_metrics


def test_calculate_metrics_tracks_jitter_stability_and_roaming(
    roaming_samples,
) -> None:
    metrics = calculate_metrics(roaming_samples)

    assert metrics.sample_count == 6
    assert metrics.signal_mean_dbm == pytest.approx(-69.33, abs=0.01)
    assert metrics.signal_stability_score < 35
    assert metrics.latency_jitter_ms == pytest.approx(144.2, abs=0.1)
    assert metrics.packet_loss_pct == pytest.approx(6.5)
    assert metrics.channel_utilization_pct == pytest.approx(53.5)
    assert metrics.roaming_events == 3


def test_calculate_metrics_rejects_empty_input() -> None:
    with pytest.raises(ValueError, match="at least one"):
        calculate_metrics([])


def test_missing_congestion_remains_explicit(stable_samples) -> None:
    without_congestion = [
        sample.model_copy(update={"channel_utilization_pct": None}) for sample in stable_samples
    ]

    metrics = calculate_metrics(without_congestion)

    assert metrics.channel_utilization_pct is None

"""Transparent weather mapping and recommendations."""

from wifi_weatherglass.domain.models import (
    MetricSummary,
    WeatherAssessment,
    WeatherLevel,
)

WEIGHTS: dict[str, float] = {
    "signal": 0.20,
    "stability": 0.20,
    "latency": 0.15,
    "jitter": 0.15,
    "packet_loss": 0.15,
    "congestion": 0.10,
    "roaming": 0.05,
}


def _clamp(value: float) -> float:
    return max(0.0, min(100.0, value))


def _signal_score(dbm: float) -> float:
    return _clamp((dbm + 90.0) / 45.0 * 100.0)


def _latency_score(latency_ms: float) -> float:
    if latency_ms <= 25.0:
        return 100.0
    return _clamp(100.0 - (latency_ms - 25.0) * 1.25)


def _jitter_score(jitter_ms: float) -> float:
    if jitter_ms <= 5.0:
        return 100.0
    return _clamp(100.0 - (jitter_ms - 5.0) * 4.0)


def _weather_level(score: float) -> tuple[WeatherLevel, str]:
    if score >= 85:
        return WeatherLevel.CLEAR, "Clear"
    if score >= 70:
        return WeatherLevel.FAIR, "Fair"
    if score >= 50:
        return WeatherLevel.CLOUDY, "Cloudy"
    return WeatherLevel.STORM, "Storm"


def assess_weather(metrics: MetricSummary) -> WeatherAssessment:
    """Convert a metric summary into an auditable weighted score."""

    raw = {
        "signal": round(_signal_score(metrics.signal_mean_dbm), 2),
        "stability": round(metrics.signal_stability_score, 2),
        "latency": round(_latency_score(metrics.latency_mean_ms), 2),
        "jitter": round(_jitter_score(metrics.latency_jitter_ms), 2),
        "packet_loss": round(_clamp(100.0 - metrics.packet_loss_pct * 12.5), 2),
        "congestion": round(
            70.0
            if metrics.channel_utilization_pct is None
            else _clamp(100.0 - metrics.channel_utilization_pct),
            2,
        ),
        "roaming": round(_clamp(100.0 - metrics.roaming_events * 25.0), 2),
    }
    weighted = {name: round(raw[name] * weight, 2) for name, weight in WEIGHTS.items()}
    score = sum(weighted.values())
    level, label = _weather_level(score)
    missing_congestion = metrics.channel_utilization_pct is None
    rationale = [
        f"Weighted score {score:.2f}/100 maps to {label.lower()}.",
        (
            "Channel utilization was unavailable, so congestion used a neutral 70/100."
            if missing_congestion
            else "Channel utilization contributed directly to the congestion component."
        ),
        (
            f"{metrics.roaming_events} access-point transition(s) were detected "
            "between consecutive samples."
        ),
    ]
    return WeatherAssessment(
        level=level,
        label=label,
        score=score,
        raw_components=raw,
        weighted_components=weighted,
        rationale=rationale,
    )


def make_recommendations(metrics: MetricSummary) -> list[str]:
    """Produce deterministic actions tied to measured thresholds."""

    recommendations: list[str] = []
    if metrics.signal_mean_dbm < -70 or metrics.signal_min_dbm < -80:
        recommendations.append(
            "Improve line of sight to the access point or move it away from dense obstacles."
        )
    if metrics.signal_stability_score < 70:
        recommendations.append(
            "Check for intermittent interference and compare the 2.4 GHz and 5/6 GHz bands."
        )
    if metrics.packet_loss_pct > 2:
        recommendations.append(
            "Packet loss is elevated; inspect the access-point uplink and pause heavy transfers."
        )
    if metrics.latency_mean_ms > 60 or metrics.latency_jitter_ms > 20:
        recommendations.append(
            "Latency or jitter is elevated; review queueing, QoS, and concurrent upload traffic."
        )
    if metrics.channel_utilization_pct is not None and metrics.channel_utilization_pct > 70:
        recommendations.append(
            "Channel utilization is high; use the router's own channel survey before changing it."
        )
    if metrics.roaming_events > 0:
        recommendations.append(
            "Roaming occurred; align access-point security, channel width, and handoff settings."
        )
    if not recommendations:
        recommendations.append(
            "No urgent change is indicated; keep collecting samples to establish a baseline."
        )
    return recommendations

from wifi_weatherglass.domain.metrics import calculate_metrics
from wifi_weatherglass.domain.models import WeatherLevel
from wifi_weatherglass.domain.weather import assess_weather, make_recommendations


def test_three_scenarios_receive_distinct_expected_weather(
    stable_samples,
    congested_samples,
    roaming_samples,
) -> None:
    stable = assess_weather(calculate_metrics(stable_samples))
    congested = assess_weather(calculate_metrics(congested_samples))
    roaming = assess_weather(calculate_metrics(roaming_samples))

    assert stable.level is WeatherLevel.CLEAR
    assert congested.level is WeatherLevel.CLOUDY
    assert roaming.level is WeatherLevel.STORM
    assert stable.score > congested.score > roaming.score


def test_breakdown_is_auditable_and_sums_to_score(stable_samples) -> None:
    assessment = assess_weather(calculate_metrics(stable_samples))

    weighted_total = sum(assessment.weighted_components.values())

    assert weighted_total == assessment.score
    assert set(assessment.raw_components) == {
        "signal",
        "stability",
        "latency",
        "jitter",
        "packet_loss",
        "congestion",
        "roaming",
    }
    assert assessment.rationale


def test_recommendations_explain_problem_metrics(roaming_samples) -> None:
    metrics = calculate_metrics(roaming_samples)

    recommendations = make_recommendations(metrics)

    assert any("roaming" in item.lower() for item in recommendations)
    assert any("packet loss" in item.lower() for item in recommendations)
    assert any("latency" in item.lower() or "jitter" in item.lower() for item in recommendations)

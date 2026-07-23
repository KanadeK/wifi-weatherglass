"""Pure domain models and calculations."""

from wifi_weatherglass.domain.metrics import calculate_metrics
from wifi_weatherglass.domain.models import (
    AnalysisBundle,
    AnalysisReport,
    AnomalyEvent,
    AnomalyKind,
    ConnectionSample,
    MetricSummary,
    ReportPeriod,
    SampleSource,
    WeatherAssessment,
    WeatherLevel,
)
from wifi_weatherglass.domain.weather import assess_weather, make_recommendations

__all__ = [
    "AnalysisBundle",
    "AnalysisReport",
    "AnomalyEvent",
    "AnomalyKind",
    "ConnectionSample",
    "MetricSummary",
    "ReportPeriod",
    "SampleSource",
    "WeatherAssessment",
    "WeatherLevel",
    "assess_weather",
    "calculate_metrics",
    "make_recommendations",
]

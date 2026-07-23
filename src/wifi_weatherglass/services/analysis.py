"""Use-case orchestration for sanitized period reports."""

from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, datetime

from wifi_weatherglass.domain.anomalies import detect_anomalies
from wifi_weatherglass.domain.metrics import calculate_metrics
from wifi_weatherglass.domain.models import (
    AnalysisBundle,
    AnalysisReport,
    ConnectionSample,
    ReportPeriod,
)
from wifi_weatherglass.domain.privacy import sanitize_sample
from wifi_weatherglass.domain.weather import assess_weather, make_recommendations

Clock = Callable[[], datetime]
DEFAULT_REPORT_SALT = "wifi-weatherglass-report"


class AnalysisError(ValueError):
    """Raised when samples cannot form a coherent report."""


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _period_key(timestamp: datetime, period: ReportPeriod) -> str:
    utc_timestamp = timestamp.astimezone(UTC)
    if period is ReportPeriod.DAILY:
        return utc_timestamp.date().isoformat()
    if period is ReportPeriod.WEEKLY:
        iso_year, iso_week, _ = utc_timestamp.isocalendar()
        return f"{iso_year}-W{iso_week:02d}"
    return "all"


class AnalysisService:
    """Build daily, weekly, or whole-input reports from validated samples."""

    def __init__(self, *, clock: Clock = _utc_now) -> None:
        self._clock = clock

    def analyze(
        self,
        samples: list[ConnectionSample],
        *,
        period: ReportPeriod = ReportPeriod.ALL,
        salt: str = DEFAULT_REPORT_SALT,
    ) -> AnalysisBundle:
        """Analyze samples and return a serializable report bundle."""

        if not samples:
            raise AnalysisError("at least one connection sample is required")
        if len({sample.network_id for sample in samples}) != 1:
            raise AnalysisError("one report cannot combine multiple network identifiers")
        if not salt:
            raise AnalysisError("report salt must not be empty")

        generated_at = self._clock()
        if generated_at.tzinfo is None or generated_at.utcoffset() is None:
            raise AnalysisError("analysis clock must return a timezone-aware timestamp")

        ordered = sorted(samples, key=lambda sample: sample.timestamp)
        grouped: dict[str, list[ConnectionSample]] = defaultdict(list)
        for sample in ordered:
            grouped[_period_key(sample.timestamp, period)].append(sample)

        reports = [
            self._build_report(
                group,
                period=period,
                period_key=key,
                generated_at=generated_at,
                salt=salt,
            )
            for key, group in sorted(grouped.items())
        ]
        return AnalysisBundle(
            generated_at=generated_at,
            period=period,
            reports=reports,
        )

    @staticmethod
    def _build_report(
        samples: list[ConnectionSample],
        *,
        period: ReportPeriod,
        period_key: str,
        generated_at: datetime,
        salt: str,
    ) -> AnalysisReport:
        sanitized = [sanitize_sample(sample, salt=salt) for sample in samples]
        metrics = calculate_metrics(sanitized)
        return AnalysisReport(
            generated_at=generated_at,
            period=period,
            period_key=period_key,
            network_id=sanitized[0].network_id,
            metrics=metrics,
            weather=assess_weather(metrics),
            recommendations=make_recommendations(metrics),
            anomalies=detect_anomalies(sanitized),
            samples=sanitized,
        )

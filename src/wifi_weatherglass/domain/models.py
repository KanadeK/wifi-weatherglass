"""Validated immutable domain models."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SampleSource(StrEnum):
    """Origin of a connection sample."""

    CSV = "csv"
    SYSTEM = "system"
    FIXTURE = "fixture"


class ReportPeriod(StrEnum):
    """Supported calendar aggregation periods."""

    ALL = "all"
    DAILY = "daily"
    WEEKLY = "weekly"


class WeatherLevel(StrEnum):
    """Human-readable connection states ordered from best to worst."""

    CLEAR = "clear"
    FAIR = "fair"
    CLOUDY = "cloudy"
    STORM = "storm"


class AnomalyKind(StrEnum):
    """Kinds of events included in the anomaly timeline."""

    WEAK_SIGNAL = "weak_signal"
    HIGH_LATENCY = "high_latency"
    PACKET_LOSS = "packet_loss"
    CONGESTION = "congestion"
    ROAM = "roam"


class AnomalySeverity(StrEnum):
    """Severity used to prioritize anomaly events."""

    WARNING = "warning"
    CRITICAL = "critical"


class DomainModel(BaseModel):
    """Shared strict, immutable model settings."""

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        str_strip_whitespace=True,
        use_enum_values=False,
    )


class ConnectionSample(DomainModel):
    """One observation of the currently connected wireless network."""

    timestamp: datetime
    signal_dbm: float = Field(ge=-120, le=0)
    latency_ms: float = Field(ge=0, le=60_000)
    packet_loss_pct: float = Field(ge=0, le=100)
    channel_utilization_pct: float | None = Field(default=None, ge=0, le=100)
    channel: int | None = Field(default=None, ge=1, le=233)
    network_id: str = Field(min_length=1, max_length=128)
    access_point_id: str = Field(min_length=1, max_length=128)
    interface_name: str = Field(min_length=1, max_length=128)
    source: SampleSource

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_include_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("timestamp must include a timezone")
        return value


class MetricSummary(DomainModel):
    """Aggregate connection metrics for one report window."""

    sample_count: int = Field(ge=1)
    started_at: datetime
    ended_at: datetime
    signal_mean_dbm: float
    signal_min_dbm: float
    signal_stddev_db: float = Field(ge=0)
    signal_stability_score: float = Field(ge=0, le=100)
    latency_mean_ms: float = Field(ge=0)
    latency_p95_ms: float = Field(ge=0)
    latency_jitter_ms: float = Field(ge=0)
    packet_loss_pct: float = Field(ge=0, le=100)
    channel_utilization_pct: float | None = Field(default=None, ge=0, le=100)
    roaming_events: int = Field(ge=0)


class WeatherAssessment(DomainModel):
    """A weather label plus every score component used to produce it."""

    level: WeatherLevel
    label: str
    score: float = Field(ge=0, le=100)
    raw_components: dict[str, float]
    weighted_components: dict[str, float]
    rationale: list[str]


class AnomalyEvent(DomainModel):
    """One threshold crossing or access-point transition."""

    timestamp: datetime
    kind: AnomalyKind
    severity: AnomalySeverity
    observed: float
    threshold: float
    message: str


class AnalysisReport(DomainModel):
    """Complete sanitized output shared by all user interfaces."""

    schema_version: str = "1.0"
    generated_at: datetime
    period: ReportPeriod
    period_key: str
    network_id: str
    metrics: MetricSummary
    weather: WeatherAssessment
    recommendations: list[str]
    anomalies: list[AnomalyEvent]
    samples: list[ConnectionSample]


class AnalysisBundle(DomainModel):
    """One or more calendar reports produced from a single input."""

    schema_version: str = "1.0"
    generated_at: datetime
    period: ReportPeriod
    reports: list[AnalysisReport] = Field(min_length=1)

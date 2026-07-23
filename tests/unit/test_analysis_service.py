from datetime import UTC, datetime, timedelta

import pytest

from wifi_weatherglass.domain.models import ConnectionSample, ReportPeriod
from wifi_weatherglass.services.analysis import AnalysisError, AnalysisService

GENERATED_AT = datetime(2026, 2, 1, 12, 0, tzinfo=UTC)


def test_analysis_sorts_and_pseudonymizes_samples(
    stable_samples: list[ConnectionSample],
) -> None:
    reversed_samples = list(reversed(stable_samples))

    bundle = AnalysisService(clock=lambda: GENERATED_AT).analyze(
        reversed_samples,
        salt="unit-test-salt",
    )

    report = bundle.reports[0]
    assert bundle.generated_at == GENERATED_AT
    assert report.generated_at == GENERATED_AT
    assert [sample.timestamp for sample in report.samples] == sorted(
        sample.timestamp for sample in stable_samples
    )
    assert report.network_id.startswith("network-")
    assert all(sample.access_point_id.startswith("ap-") for sample in report.samples)
    serialized = bundle.model_dump_json()
    assert "SyntheticLab" not in serialized
    assert "ap-a" not in serialized


def test_daily_reports_use_utc_calendar_boundaries(
    stable_samples: list[ConnectionSample],
) -> None:
    samples = [
        stable_samples[0].model_copy(
            update={"timestamp": datetime(2026, 1, 31, 23, 55, tzinfo=UTC)}
        ),
        stable_samples[1].model_copy(update={"timestamp": datetime(2026, 2, 1, 0, 5, tzinfo=UTC)}),
    ]

    bundle = AnalysisService(clock=lambda: GENERATED_AT).analyze(
        samples,
        period=ReportPeriod.DAILY,
    )

    assert [report.period_key for report in bundle.reports] == [
        "2026-01-31",
        "2026-02-01",
    ]
    assert [report.metrics.sample_count for report in bundle.reports] == [1, 1]


def test_weekly_reports_use_iso_weeks(
    stable_samples: list[ConnectionSample],
) -> None:
    samples = [
        stable_samples[0].model_copy(
            update={"timestamp": datetime(2025, 12, 28, 22, 0, tzinfo=UTC)}
        ),
        stable_samples[1].model_copy(
            update={"timestamp": datetime(2025, 12, 29, 1, 0, tzinfo=UTC)}
        ),
    ]

    bundle = AnalysisService(clock=lambda: GENERATED_AT).analyze(
        samples,
        period=ReportPeriod.WEEKLY,
    )

    assert [report.period_key for report in bundle.reports] == [
        "2025-W52",
        "2026-W01",
    ]


@pytest.mark.parametrize(
    ("samples", "salt", "clock", "message"),
    [
        ([], "salt", lambda: GENERATED_AT, "at least one"),
        (None, "", lambda: GENERATED_AT, "salt"),
        (None, "salt", lambda: datetime(2026, 1, 1), "timezone-aware"),
    ],
)
def test_analysis_rejects_invalid_bundle_inputs(
    stable_samples: list[ConnectionSample],
    samples: list[ConnectionSample] | None,
    salt: str,
    clock: object,
    message: str,
) -> None:
    selected = stable_samples if samples is None else samples

    with pytest.raises(AnalysisError, match=message):
        AnalysisService(clock=clock).analyze(selected, salt=salt)  # type: ignore[arg-type]


def test_analysis_rejects_multiple_networks(
    stable_samples: list[ConnectionSample],
) -> None:
    other = stable_samples[0].model_copy(
        update={
            "timestamp": stable_samples[-1].timestamp + timedelta(minutes=5),
            "network_id": "AnotherLab",
        }
    )

    with pytest.raises(AnalysisError, match="multiple network"):
        AnalysisService(clock=lambda: GENERATED_AT).analyze([*stable_samples, other])

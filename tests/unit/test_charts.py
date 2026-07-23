from wifi_weatherglass.domain.models import ConnectionSample
from wifi_weatherglass.services.analysis import AnalysisService
from wifi_weatherglass.services.charts import (
    build_connection_figure,
    build_quality_figure,
    build_score_figure,
)


def test_connection_chart_uses_report_values(
    stable_samples: list[ConnectionSample],
) -> None:
    report = AnalysisService().analyze(stable_samples).reports[0]

    figure = build_connection_figure(report)

    assert [trace.name for trace in figure.data] == ["Signal", "Latency"]
    assert list(figure.data[0].y) == [sample.signal_dbm for sample in report.samples]
    assert list(figure.data[1].y) == [sample.latency_ms for sample in report.samples]


def test_quality_chart_omits_unavailable_congestion(
    stable_samples: list[ConnectionSample],
) -> None:
    samples = [
        sample.model_copy(update={"channel_utilization_pct": None}) for sample in stable_samples
    ]
    report = AnalysisService().analyze(samples).reports[0]

    figure = build_quality_figure(report)

    assert [trace.name for trace in figure.data] == ["Packet loss"]


def test_score_chart_contains_every_component(
    stable_samples: list[ConnectionSample],
) -> None:
    report = AnalysisService().analyze(stable_samples).reports[0]

    figure = build_score_figure(report)

    assert len(figure.data) == 1
    assert list(figure.data[0].x) == list(report.weather.raw_components.values())
    assert len(figure.layout.shapes) == len(report.weather.raw_components)

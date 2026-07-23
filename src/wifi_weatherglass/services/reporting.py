"""JSON, Markdown, and CSV serialization."""

import csv
from io import StringIO
from pathlib import Path

from wifi_weatherglass.domain.models import (
    AnalysisBundle,
    AnalysisReport,
    ConnectionSample,
)
from wifi_weatherglass.domain.privacy import redact_text, sanitize_sample


def bundle_to_json(bundle: AnalysisBundle) -> str:
    """Serialize a report bundle as stable, indented JSON."""

    return bundle.model_dump_json(indent=2)


def _metric_rows(report: AnalysisReport) -> list[tuple[str, str]]:
    metrics = report.metrics
    congestion = (
        "unavailable"
        if metrics.channel_utilization_pct is None
        else f"{metrics.channel_utilization_pct:.2f}%"
    )
    return [
        ("Samples", str(metrics.sample_count)),
        ("Mean signal", f"{metrics.signal_mean_dbm:.2f} dBm"),
        ("Signal stability", f"{metrics.signal_stability_score:.2f}/100"),
        ("Mean latency", f"{metrics.latency_mean_ms:.2f} ms"),
        ("P95 latency", f"{metrics.latency_p95_ms:.2f} ms"),
        ("Jitter", f"{metrics.latency_jitter_ms:.2f} ms"),
        ("Packet loss", f"{metrics.packet_loss_pct:.2f}%"),
        ("Channel utilization", congestion),
        ("Roaming events", str(metrics.roaming_events)),
    ]


def report_to_markdown(report: AnalysisReport) -> str:
    """Render one report without including raw network identifiers."""

    lines = [
        f"# WiFi Weatherglass report: {report.period_key}",
        "",
        f"- Generated: {report.generated_at.isoformat()}",
        f"- Network: `{report.network_id}`",
        f"- Weather: **{report.weather.label}**",
        f"- Score: **{report.weather.score:.2f}/100**",
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "| --- | ---: |",
    ]
    lines.extend(f"| {name} | {value} |" for name, value in _metric_rows(report))
    lines.extend(
        [
            "",
            "## Score components",
            "",
            "| Component | Raw score | Weighted contribution |",
            "| --- | ---: | ---: |",
        ]
    )
    for name in report.weather.raw_components:
        lines.append(
            f"| {name.replace('_', ' ').title()} | "
            f"{report.weather.raw_components[name]:.2f} | "
            f"{report.weather.weighted_components[name]:.2f} |"
        )

    lines.extend(["", "## Recommendations", ""])
    lines.extend(f"- {item}" for item in report.recommendations)
    lines.extend(["", "## Anomaly timeline", ""])
    if report.anomalies:
        lines.extend(
            [
                "| Time | Severity | Event | Observation |",
                "| --- | --- | --- | ---: |",
            ]
        )
        lines.extend(
            (
                f"| {event.timestamp.isoformat()} | {event.severity.value} | "
                f"{event.kind.value.replace('_', ' ')} | {event.observed:.2f} |"
            )
            for event in report.anomalies
        )
    else:
        lines.append("No threshold anomalies were detected in this period.")
    lines.extend(
        [
            "",
            "## Privacy boundary",
            "",
            "Network and access-point identifiers are pseudonymized. "
            "The report contains no nearby-device scan or packet payload.",
            "",
        ]
    )
    return redact_text("\n".join(lines))


def bundle_to_markdown(bundle: AnalysisBundle) -> str:
    """Render every calendar bucket in a bundle."""

    return "\n\n".join(report_to_markdown(report) for report in bundle.reports)


def write_text_report(path: Path, content: str) -> None:
    """Write a report, creating only its requested parent path."""

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(redact_text(content), encoding="utf-8", newline="\n")


def samples_to_csv(
    samples: list[ConnectionSample],
    *,
    salt: str,
) -> str:
    """Serialize samples after identifier pseudonymization."""

    output = StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(
        [
            "timestamp",
            "signal_dbm",
            "latency_ms",
            "packet_loss_pct",
            "channel_utilization_pct",
            "channel",
            "network_id",
            "access_point_id",
            "interface_name",
        ]
    )
    for raw_sample in samples:
        sample = sanitize_sample(raw_sample, salt=salt)
        writer.writerow(
            [
                sample.timestamp.isoformat().replace("+00:00", "Z"),
                sample.signal_dbm,
                sample.latency_ms,
                sample.packet_loss_pct,
                ("" if sample.channel_utilization_pct is None else sample.channel_utilization_pct),
                "" if sample.channel is None else sample.channel,
                sample.network_id,
                sample.access_point_id,
                sample.interface_name,
            ]
        )
    return output.getvalue()

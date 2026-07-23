"""Streamlit interface backed by the real analysis service."""

from __future__ import annotations

from hashlib import sha256
from html import escape
from importlib.resources import files

import streamlit as st

from wifi_weatherglass.adapters.csv_adapter import CSVAdapter, CSVInputError
from wifi_weatherglass.domain.models import AnalysisBundle, ReportPeriod
from wifi_weatherglass.services.analysis import AnalysisError, AnalysisService
from wifi_weatherglass.services.charts import (
    build_connection_figure,
    build_quality_figure,
    build_score_figure,
)
from wifi_weatherglass.services.reporting import (
    bundle_to_json,
    bundle_to_markdown,
)
from wifi_weatherglass.services.samples import load_fixture

SOURCE_LABELS = {
    "Stable baseline": "stable",
    "Congested evening": "congested",
    "Roaming instability": "roaming",
    "Upload CSV": "upload",
}


def _query_value(name: str) -> str | None:
    value = st.query_params.get(name)
    return value if isinstance(value, str) else None


def _default_source_label() -> str:
    requested = _query_value("sample")
    for label, value in SOURCE_LABELS.items():
        if value == requested and value != "upload":
            return label
    return next(iter(SOURCE_LABELS))


def _default_period() -> ReportPeriod:
    requested = _query_value("period")
    try:
        return ReportPeriod(requested) if requested is not None else ReportPeriod.ALL
    except ValueError:
        return ReportPeriod.ALL


def _stylesheet() -> str:
    return files("wifi_weatherglass").joinpath("assets/styles.css").read_text(encoding="utf-8")


def _source_identity(
    source_name: str,
    period: ReportPeriod,
    uploaded: bytes | None,
) -> str:
    payload_hash = sha256(uploaded).hexdigest() if uploaded is not None else "fixture"
    return f"{source_name}:{period.value}:{payload_hash}"


def _render_masthead() -> None:
    st.markdown(
        """
        <section class="wg-masthead" aria-labelledby="wg-title">
          <div>
            <p class="wg-kicker">Current-link weather</p>
            <h1 id="wg-title">See what your Wi-Fi feels like.</h1>
          </div>
          <p>Read signal, latency, loss and roaming as one private local report.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )


def _render_weather(bundle: AnalysisBundle, report_index: int) -> None:
    report = bundle.reports[report_index]
    st.markdown(
        (
            '<section class="wg-weather" aria-label="Wireless weather summary">'
            "<div>"
            f'<p class="wg-weather-label">{escape(report.weather.label)}</p>'
            f'<p class="wg-weather-meta">{escape(report.period_key)} | '
            f"{escape(report.network_id)}</p>"
            "</div>"
            f'<div class="wg-score" aria-label="Score {report.weather.score:.2f} '
            f'out of 100">{report.weather.score:.2f}</div>'
            "</section>"
        ),
        unsafe_allow_html=True,
    )

    metrics = report.metrics
    first_row = st.columns(3)
    first_row[0].metric("Mean signal", f"{metrics.signal_mean_dbm:.1f} dBm")
    first_row[1].metric("Signal stability", f"{metrics.signal_stability_score:.1f}/100")
    first_row[2].metric("Mean latency", f"{metrics.latency_mean_ms:.1f} ms")
    second_row = st.columns(3)
    second_row[0].metric("Jitter", f"{metrics.latency_jitter_ms:.1f} ms")
    second_row[1].metric("Packet loss", f"{metrics.packet_loss_pct:.1f}%")
    second_row[2].metric("Roaming events", str(metrics.roaming_events))

    overview, timeline, scoring, export = st.tabs(
        ["Overview", "Anomaly timeline", "Scoring", "Export"]
    )
    with overview:
        st.subheader("Connection over time")
        st.plotly_chart(
            build_connection_figure(report),
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
        )
        st.plotly_chart(
            build_quality_figure(report),
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
        )
        st.subheader("Recommended actions")
        for recommendation in report.recommendations:
            st.markdown(f"- {recommendation}")

    with timeline:
        st.subheader("Threshold events")
        if report.anomalies:
            st.dataframe(
                [
                    {
                        "time": event.timestamp.isoformat(),
                        "severity": event.severity.value,
                        "event": event.kind.value.replace("_", " "),
                        "observed": event.observed,
                        "threshold": event.threshold,
                    }
                    for event in report.anomalies
                ],
                width="stretch",
                hide_index=True,
            )
        else:
            st.success("No threshold anomalies were detected in this period.")

    with scoring:
        st.subheader("Auditable score")
        st.caption(
            "The final score is the sum of weighted component contributions. "
            "No model or remote service is involved."
        )
        st.plotly_chart(
            build_score_figure(report),
            width="stretch",
            config={"displayModeBar": False, "responsive": True},
        )
        st.dataframe(
            [
                {
                    "component": name.replace("_", " "),
                    "raw score": value,
                    "weighted contribution": report.weather.weighted_components[name],
                }
                for name, value in report.weather.raw_components.items()
            ],
            width="stretch",
            hide_index=True,
        )

    with export:
        st.subheader("Download this analysis")
        st.caption("Exports contain pseudonymous identifiers and no nearby-device information.")
        json_column, markdown_column = st.columns(2)
        json_column.download_button(
            "Download JSON",
            bundle_to_json(bundle),
            file_name="wifi-weatherglass-report.json",
            mime="application/json",
            use_container_width=True,
        )
        markdown_column.download_button(
            "Download Markdown",
            bundle_to_markdown(bundle),
            file_name="wifi-weatherglass-report.md",
            mime="text/markdown",
            use_container_width=True,
        )


def main() -> None:
    """Render the complete Streamlit application."""

    st.set_page_config(
        page_title="WiFi Weatherglass",
        layout="wide",
        initial_sidebar_state="auto",
    )
    st.markdown(f"<style>{_stylesheet()}</style>", unsafe_allow_html=True)
    _render_masthead()

    st.sidebar.header("Build a report")
    source_label = st.sidebar.selectbox(
        "Data source",
        list(SOURCE_LABELS),
        index=list(SOURCE_LABELS).index(_default_source_label()),
        help="Packaged examples are synthetic and work without network access.",
    )
    source_name = SOURCE_LABELS[source_label]
    uploaded_file = None
    if source_name == "upload":
        uploaded_file = st.sidebar.file_uploader(
            "Connection metrics CSV",
            type=["csv"],
            help="Maximum 5 MiB. Network identifiers are masked in report output.",
        )
    period_values = [candidate.value for candidate in ReportPeriod]
    default_period = _default_period()
    period = ReportPeriod(
        st.sidebar.radio(
            "Report period",
            period_values,
            index=period_values.index(default_period.value),
            horizontal=False,
            format_func=lambda value: value.title(),
        )
    )
    analyze_clicked = st.sidebar.button(
        "Analyze connection",
        type="primary",
        use_container_width=True,
    )
    st.sidebar.caption("Local analysis only. System collection never enumerates nearby clients.")

    uploaded_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
    identity = _source_identity(source_name, period, uploaded_bytes)
    if st.session_state.get("wg_identity") != identity:
        st.session_state.pop("wg_bundle", None)
        st.session_state["wg_identity"] = identity

    autorun = _query_value("autorun") == "1" and source_name != "upload"
    autorun_pending = autorun and st.session_state.get("wg_autorun_identity") != identity
    if analyze_clicked or autorun_pending:
        if autorun_pending:
            st.session_state["wg_autorun_identity"] = identity
        try:
            if source_name == "upload":
                if uploaded_bytes is None:
                    raise CSVInputError("choose a CSV file before analyzing")
                samples = CSVAdapter.from_bytes(uploaded_bytes)
            else:
                samples = load_fixture(source_name)
            with st.spinner("Calculating wireless weather..."):
                st.session_state["wg_bundle"] = AnalysisService().analyze(
                    samples,
                    period=period,
                )
        except (CSVInputError, AnalysisError, ValueError) as error:
            st.error(str(error))

    bundle = st.session_state.get("wg_bundle")
    if not isinstance(bundle, AnalysisBundle):
        st.markdown(
            (
                '<div class="wg-empty">'
                "<strong>Choose a source, then analyze.</strong><br>"
                "The bundled fixtures make the full workflow available offline."
                "</div>"
            ),
            unsafe_allow_html=True,
        )
        return

    report_index = 0
    if len(bundle.reports) > 1:
        selected_key = st.selectbox(
            "Calendar bucket",
            [report.period_key for report in bundle.reports],
        )
        report_index = next(
            index
            for index, report in enumerate(bundle.reports)
            if report.period_key == selected_key
        )
    _render_weather(bundle, report_index)


if __name__ == "__main__":
    main()

"""Plotly figures built only from analyzed report data."""

from plotly import graph_objects as go  # type: ignore[import-untyped]
from plotly.subplots import make_subplots  # type: ignore[import-untyped]

from wifi_weatherglass.domain.models import AnalysisReport

_ACCENT = "#0f766e"
_SECONDARY = "#c2410c"
_MUTED = "#64748b"


def build_connection_figure(report: AnalysisReport) -> go.Figure:
    """Create a signal and latency timeline with separate axes."""

    timestamps = [sample.timestamp for sample in report.samples]
    figure = make_subplots(specs=[[{"secondary_y": True}]])
    figure.add_trace(
        go.Scatter(
            x=timestamps,
            y=[sample.signal_dbm for sample in report.samples],
            name="Signal",
            mode="lines+markers",
            line={"color": _ACCENT, "width": 3},
            marker={"size": 6},
            hovertemplate="%{x}<br>%{y:.1f} dBm<extra>Signal</extra>",
        ),
        secondary_y=False,
    )
    figure.add_trace(
        go.Scatter(
            x=timestamps,
            y=[sample.latency_ms for sample in report.samples],
            name="Latency",
            mode="lines+markers",
            line={"color": _SECONDARY, "width": 2},
            marker={"size": 5},
            hovertemplate="%{x}<br>%{y:.1f} ms<extra>Latency</extra>",
        ),
        secondary_y=True,
    )
    figure.update_layout(
        height=390,
        margin={"l": 20, "r": 20, "t": 28, "b": 20},
        legend={"orientation": "h", "y": 1.12, "x": 0},
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": _MUTED},
    )
    figure.update_xaxes(showgrid=False, title=None)
    figure.update_yaxes(
        title_text="Signal (dBm)",
        gridcolor="rgba(100,116,139,0.16)",
        secondary_y=False,
    )
    figure.update_yaxes(
        title_text="Latency (ms)",
        showgrid=False,
        rangemode="tozero",
        secondary_y=True,
    )
    return figure


def build_quality_figure(report: AnalysisReport) -> go.Figure:
    """Create a loss and channel-utilization timeline."""

    figure = go.Figure()
    timestamps = [sample.timestamp for sample in report.samples]
    figure.add_trace(
        go.Scatter(
            x=timestamps,
            y=[sample.packet_loss_pct for sample in report.samples],
            name="Packet loss",
            mode="lines+markers",
            line={"color": _SECONDARY, "width": 2},
            marker={"size": 5},
            hovertemplate="%{x}<br>%{y:.1f}%<extra>Packet loss</extra>",
        )
    )
    if any(sample.channel_utilization_pct is not None for sample in report.samples):
        figure.add_trace(
            go.Scatter(
                x=timestamps,
                y=[sample.channel_utilization_pct for sample in report.samples],
                name="Channel utilization",
                mode="lines+markers",
                connectgaps=False,
                line={"color": _ACCENT, "width": 2},
                marker={"size": 5},
                hovertemplate=("%{x}<br>%{y:.1f}%<extra>Channel utilization</extra>"),
            )
        )
    figure.update_layout(
        height=330,
        margin={"l": 20, "r": 20, "t": 28, "b": 20},
        legend={"orientation": "h", "y": 1.14, "x": 0},
        hovermode="x unified",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": _MUTED},
        yaxis={
            "title": "Percent",
            "range": [0, 100],
            "gridcolor": "rgba(100,116,139,0.16)",
        },
        xaxis={"showgrid": False},
    )
    return figure


def build_score_figure(report: AnalysisReport) -> go.Figure:
    """Show component scores as an accessible dot plot."""

    components = list(report.weather.raw_components)
    values = [report.weather.raw_components[name] for name in components]
    labels = [name.replace("_", " ").title() for name in components]
    figure = go.Figure(
        go.Scatter(
            x=values,
            y=labels,
            mode="markers",
            marker={"color": _ACCENT, "size": 13, "line": {"width": 0}},
            hovertemplate="%{y}: %{x:.2f}/100<extra></extra>",
        )
    )
    for label, value in zip(labels, values, strict=True):
        figure.add_shape(
            type="line",
            x0=0,
            x1=value,
            y0=label,
            y1=label,
            line={"color": "rgba(15,118,110,0.28)", "width": 2},
            layer="below",
        )
    figure.update_layout(
        height=360,
        margin={"l": 20, "r": 20, "t": 20, "b": 30},
        showlegend=False,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Arial, sans-serif", "color": _MUTED},
        xaxis={
            "title": "Raw component score",
            "range": [0, 100],
            "gridcolor": "rgba(100,116,139,0.14)",
        },
        yaxis={"title": None},
    )
    return figure

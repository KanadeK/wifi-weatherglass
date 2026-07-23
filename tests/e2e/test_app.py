from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[2] / "src" / "wifi_weatherglass" / "app.py"


def test_streamlit_congested_workflow_exposes_real_results() -> None:
    app = AppTest.from_file(str(APP)).run(timeout=30)

    assert not app.exception
    assert app.selectbox[0].value == "Stable baseline"
    app.selectbox[0].select("Congested evening").run(timeout=30)
    app.button[0].click().run(timeout=30)

    assert not app.exception
    assert [(metric.label, metric.value) for metric in app.metric] == [
        ("Mean signal", "-60.7 dBm"),
        ("Signal stability", "92.9/100"),
        ("Mean latency", "69.6 ms"),
        ("Jitter", "31.1 ms"),
        ("Packet loss", "3.8%"),
        ("Roaming events", "0"),
    ]
    assert any("Cloudy" in markdown.value for markdown in app.markdown)
    assert [tab.label for tab in app.tabs] == [
        "Overview",
        "Anomaly timeline",
        "Scoring",
        "Export",
    ]


def test_streamlit_requires_file_for_upload_workflow() -> None:
    app = AppTest.from_file(str(APP)).run(timeout=30)
    app.selectbox[0].select("Upload CSV").run(timeout=30)
    app.button[0].click().run(timeout=30)

    assert not app.exception
    assert len(app.error) == 1
    assert "choose a CSV file" in app.error[0].value


def test_streamlit_shareable_query_runs_requested_fixture() -> None:
    app = AppTest.from_file(str(APP))
    app.query_params["sample"] = "roaming"
    app.query_params["period"] = "weekly"
    app.query_params["autorun"] = "1"
    app.run(timeout=30)

    assert not app.exception
    assert app.selectbox[0].value == "Roaming instability"
    assert app.radio[0].value == "weekly"
    assert any("Storm" in markdown.value for markdown in app.markdown)
    assert ("Roaming events", "7") in [(metric.label, metric.value) for metric in app.metric]


def test_mobile_sidebar_regression_uses_adaptive_state() -> None:
    source = APP.read_text(encoding="utf-8")
    styles = APP.with_name("assets").joinpath("styles.css").read_text(encoding="utf-8")

    assert 'initial_sidebar_state="auto"' in source
    assert "@media (max-width: 767px)" in styles
    assert ":focus-visible" in styles
    assert "prefers-reduced-motion" in styles

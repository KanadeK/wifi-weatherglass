import json
import struct
from pathlib import Path

ROOT = Path(__file__).parents[2]


def test_static_demo_contains_calculated_fixture_results() -> None:
    index = (ROOT / "site" / "index.html").read_text(encoding="utf-8")

    assert index.count('class="card"') == 3
    for scenario, weather, score in (
        ("stable", "Clear", "94.62"),
        ("congested", "Cloudy", "52.48"),
        ("roaming", "Storm", "16.59"),
    ):
        report_path = ROOT / "site" / "reports" / f"{scenario}.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))["reports"][0]
        assert report["weather"]["level"] == weather.casefold()
        assert report["weather"]["score"] == float(score)
        assert scenario in index
        assert weather in index
        assert score in index


def test_static_demo_is_responsive_and_accessible() -> None:
    index = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    styles = (ROOT / "site" / "styles.css").read_text(encoding="utf-8")

    assert '<meta name="viewport"' in index
    assert 'aria-label="Signal strength over time"' in index
    assert "@media (max-width: 820px)" in styles
    assert ":focus-visible" in styles
    assert "prefers-reduced-motion" in styles


def test_dashboard_screenshot_has_expected_dimensions_and_payload() -> None:
    screenshot = (ROOT / "docs" / "assets" / "dashboard.png").read_bytes()

    assert screenshot.startswith(b"\x89PNG\r\n\x1a\n")
    width, height = struct.unpack(">II", screenshot[16:24])
    assert (width, height) == (1600, 1050)
    assert len(screenshot) > 100_000

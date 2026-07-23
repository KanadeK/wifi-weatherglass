"""Generate the deterministic, data-backed GitHub Pages demo."""

from __future__ import annotations

from datetime import UTC, datetime
from html import escape
from pathlib import Path

from wifi_weatherglass.services.analysis import AnalysisService
from wifi_weatherglass.services.samples import FIXTURE_NAMES, load_fixture

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
FIXED_GENERATED_AT = datetime(2026, 1, 20, 12, 0, tzinfo=UTC)

STYLES = """
:root {
  --ink: #142033;
  --muted: #58677a;
  --line: #d7e0e8;
  --paper: #f6f8fa;
  --surface: #ffffff;
  --teal: #0f766e;
  --teal-dark: #115e59;
  --storm: #a43f27;
  --radius: 18px;
  color-scheme: light;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI",
    sans-serif;
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  color: var(--ink);
  background: var(--paper);
}
a { color: var(--teal-dark); }
a:focus-visible {
  outline: 3px solid rgb(13 148 136 / 45%);
  outline-offset: 3px;
}
.shell { width: min(1160px, calc(100% - 2rem)); margin: 0 auto; }
.site-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 1.15rem 0;
  border-bottom: 1px solid var(--line);
}
.brand { color: var(--ink); font-weight: 800; text-decoration: none; letter-spacing: -0.03em; }
.nav-link { font-size: 0.92rem; font-weight: 700; text-decoration: none; }
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(17rem, 0.7fr);
  gap: 3rem;
  padding: 5rem 0 4rem;
  align-items: end;
}
.eyebrow {
  margin: 0 0 1rem;
  color: var(--teal);
  font-size: 0.78rem;
  font-weight: 800;
  letter-spacing: 0.14em;
  text-transform: uppercase;
}
h1 {
  max-width: 12ch;
  margin: 0;
  font-size: clamp(3.1rem, 8vw, 6.5rem);
  line-height: 0.9;
  letter-spacing: -0.07em;
}
.lede {
  margin: 0;
  color: var(--muted);
  font-size: 1.12rem;
  line-height: 1.7;
}
.notice {
  padding: 0.8rem 1rem;
  border-left: 4px solid var(--teal);
  background: #e8f5f3;
  font-size: 0.9rem;
  line-height: 1.55;
}
.section { padding: 3.5rem 0; border-top: 1px solid var(--line); }
.section-head {
  display: flex;
  justify-content: space-between;
  gap: 2rem;
  margin-bottom: 1.75rem;
  align-items: end;
}
h2 { margin: 0; font-size: clamp(2rem, 4vw, 3.4rem); letter-spacing: -0.05em; }
.section-head p { max-width: 42rem; margin: 0; color: var(--muted); line-height: 1.6; }
.cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.card {
  overflow: hidden;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--surface);
}
.card-top { padding: 1.25rem 1.25rem 1rem; }
.scenario { margin: 0 0 0.35rem; color: var(--muted); font-size: 0.78rem; font-weight: 800;
  letter-spacing: 0.09em; text-transform: uppercase; }
.weather-row { display: flex; justify-content: space-between; gap: 1rem; align-items: baseline; }
.weather { margin: 0; font-size: 1.8rem; letter-spacing: -0.04em; }
.score { color: var(--teal-dark); font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 1.25rem; font-weight: 800; }
.spark { display: block; width: 100%; height: auto; margin-top: 1.25rem; }
.metrics { display: grid; grid-template-columns: 1fr 1fr; border-top: 1px solid var(--line); }
.metric {
  padding: 0.85rem 1rem;
  border-right: 1px solid var(--line);
  border-bottom: 1px solid var(--line);
}
.metric:nth-child(even) { border-right: 0; }
.metric:nth-last-child(-n + 2) { border-bottom: 0; }
.metric dt { color: var(--muted); font-size: 0.72rem; }
.metric dd { margin: 0.2rem 0 0; font-family: ui-monospace, SFMono-Regular, Consolas, monospace;
  font-size: 0.94rem; font-weight: 700; }
.matrix-wrap { overflow-x: auto; border: 1px solid var(--line); border-radius: var(--radius); }
table { width: 100%; border-collapse: collapse; background: var(--surface); }
th, td {
  padding: 0.95rem 1rem;
  border-bottom: 1px solid var(--line);
  text-align: left;
  white-space: nowrap;
}
th { color: var(--muted); font-size: 0.73rem; letter-spacing: 0.06em; text-transform: uppercase; }
tbody tr:last-child td { border-bottom: 0; }
.score-grid { display: grid; grid-template-columns: 0.8fr 1.2fr; gap: 2rem; }
.formula { padding: 1.5rem; border-radius: var(--radius); background: #142033; color: #f8fafc; }
.formula strong { display: block; margin-bottom: 0.65rem; color: #99f6e4; letter-spacing: 0.08em;
  text-transform: uppercase; }
.formula code { color: #fff; font-size: 1rem; line-height: 1.65; white-space: normal; }
.bars { display: grid; gap: 0.75rem; }
.bar-row { display: grid; grid-template-columns: 7rem 1fr 3rem; gap: 0.75rem; align-items: center; }
.bar-label, .bar-value { font-size: 0.82rem; font-weight: 700; }
.track { height: 0.55rem; overflow: hidden; border-radius: 99px; background: #dce5e8; }
.fill { height: 100%; border-radius: inherit; background: var(--teal); }
.privacy-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 1rem; }
.privacy-item {
  padding: 1.35rem;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--surface);
}
.privacy-item h3 { margin: 0 0 0.55rem; }
.privacy-item p { margin: 0; color: var(--muted); line-height: 1.6; }
footer { padding: 2rem 0 3rem; color: var(--muted); font-size: 0.84rem; }

@media (max-width: 820px) {
  .hero, .score-grid { grid-template-columns: 1fr; }
  .hero { gap: 1.5rem; padding: 3.5rem 0; }
  .cards, .privacy-grid { grid-template-columns: 1fr; }
  .section-head { display: block; }
  .section-head p { margin-top: 0.8rem; }
}

@media (prefers-reduced-motion: reduce) {
  html { scroll-behavior: auto; }
}
""".strip()


def sparkline(values: list[float]) -> str:
    width, height, padding = 520, 118, 10
    minimum, maximum = min(values), max(values)
    spread = maximum - minimum or 1
    points = []
    for index, value in enumerate(values):
        x = padding + index * (width - padding * 2) / max(1, len(values) - 1)
        y = padding + (maximum - value) * (height - padding * 2) / spread
        points.append(f"{x:.1f},{y:.1f}")
    return (
        '<svg class="spark" viewBox="0 0 520 118" role="img" '
        'aria-label="Signal strength over time">'
        '<path d="M10 108 H510" stroke="#d7e0e8" fill="none"/>'
        f'<polyline points="{" ".join(points)}" fill="none" stroke="#0f766e" '
        'stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/>'
        "</svg>"
    )


def result_card(name: str, report: object) -> str:
    metrics = report.metrics
    weather = report.weather
    metrics_html = "".join(
        f'<div class="metric"><dt>{escape(label)}</dt><dd>{escape(value)}</dd></div>'
        for label, value in (
            ("Mean signal", f"{metrics.signal_mean_dbm:.1f} dBm"),
            ("Latency", f"{metrics.latency_mean_ms:.1f} ms"),
            ("Packet loss", f"{metrics.packet_loss_pct:.1f}%"),
            ("Roaming", str(metrics.roaming_events)),
        )
    )
    return (
        '<article class="card">'
        '<div class="card-top">'
        f'<p class="scenario">{escape(name)}</p>'
        '<div class="weather-row">'
        f'<h3 class="weather">{escape(weather.label)}</h3>'
        f'<span class="score">{weather.score:.2f}</span>'
        "</div>"
        f"{sparkline([sample.signal_dbm for sample in report.samples])}"
        "</div>"
        f'<dl class="metrics">{metrics_html}</dl>'
        "</article>"
    )


def build_page(reports: dict[str, object]) -> str:
    cards = "".join(result_card(name, report) for name, report in reports.items())
    rows = "".join(
        "<tr>"
        f"<td>{escape(name.title())}</td>"
        f"<td>{escape(report.weather.label)}</td>"
        f"<td>{report.weather.score:.2f}</td>"
        f"<td>{report.metrics.signal_stability_score:.2f}</td>"
        f"<td>{report.metrics.latency_jitter_ms:.2f} ms</td>"
        f"<td>{report.metrics.packet_loss_pct:.2f}%</td>"
        f"<td>{report.metrics.roaming_events}</td>"
        "</tr>"
        for name, report in reports.items()
    )
    stable = reports["stable"]
    bars = "".join(
        '<div class="bar-row">'
        f'<span class="bar-label">{escape(name.replace("_", " ").title())}</span>'
        f'<div class="track"><div class="fill" style="width:{value:.2f}%"></div></div>'
        f'<span class="bar-value">{value:.0f}</span>'
        "</div>"
        for name, value in stable.weather.raw_components.items()
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Deterministic WiFi Weatherglass sample reports.">
  <title>WiFi Weatherglass — sample reports</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <header class="shell site-header">
    <a class="brand" href="./">WiFi Weatherglass</a>
    <a class="nav-link" href="https://github.com/KanadeK/wifi-weatherglass">Source on GitHub</a>
  </header>
  <main>
    <section class="shell hero">
      <div>
        <p class="eyebrow">Deterministic offline demo</p>
        <h1>Wireless quality, made legible.</h1>
      </div>
      <div>
        <p class="lede">Signal, latency, packet loss, congestion, and roaming become one
          auditable weather report. No device scan. No cloud upload.</p>
        <p class="notice">Every value below was calculated by v0.1.0 from the synthetic CSV
          fixtures committed with the repository.</p>
      </div>
    </section>
    <section class="section">
      <div class="shell">
        <div class="section-head">
          <h2>Three conditions, three outcomes.</h2>
          <p>The fixtures use the same schema and scoring code as CSV uploads, the CLI, API,
            and Streamlit application.</p>
        </div>
        <div class="cards">{cards}</div>
      </div>
    </section>
    <section class="section">
      <div class="shell">
        <div class="section-head">
          <h2>Comparable evidence.</h2>
          <p>Scores are derived from report metrics, not labels embedded in the fixtures.</p>
        </div>
        <div class="matrix-wrap">
          <table>
            <thead><tr><th>Scenario</th><th>Weather</th><th>Score</th>
              <th>Stability</th><th>Jitter</th><th>Loss</th><th>Roams</th></tr></thead>
            <tbody>{rows}</tbody>
          </table>
        </div>
      </div>
    </section>
    <section class="section">
      <div class="shell score-grid">
        <div class="formula">
          <strong>Transparent score</strong>
          <code>20% signal + 20% stability + 15% latency + 15% jitter +
            15% packet loss + 10% congestion + 5% roaming</code>
        </div>
        <div>
          <p class="eyebrow">Stable fixture components</p>
          <div class="bars">{bars}</div>
        </div>
      </div>
    </section>
    <section class="section">
      <div class="shell">
        <div class="section-head"><h2>A narrow privacy boundary.</h2></div>
        <div class="privacy-grid">
          <article class="privacy-item"><h3>Current link only</h3>
            <p>The system adapter reads the connected interface. It does not enumerate clients
              or nearby networks.</p></article>
          <article class="privacy-item"><h3>Pseudonymous output</h3>
            <p>SSID and BSSID values are converted to salted SHA-256-derived labels before
              reports are serialized.</p></article>
          <article class="privacy-item"><h3>Offline by default</h3>
            <p>CSV analysis and all three fixtures require no external API, administrator
              permission, or telemetry service.</p></article>
        </div>
      </div>
    </section>
  </main>
  <footer class="shell">Generated from repository fixtures by <code>scripts/generate_demo.py</code>.
    Licensed under MIT.</footer>
</body>
</html>
"""


def main() -> int:
    service = AnalysisService(clock=lambda: FIXED_GENERATED_AT)
    bundles = {
        name: service.analyze(load_fixture(name), salt="static-demo") for name in FIXTURE_NAMES
    }
    reports = {name: bundle.reports[0] for name, bundle in bundles.items()}
    (SITE / "reports").mkdir(parents=True, exist_ok=True)
    (SITE / "index.html").write_text(
        build_page(reports),
        encoding="utf-8",
        newline="\n",
    )
    (SITE / "styles.css").write_text(STYLES + "\n", encoding="utf-8", newline="\n")
    for name, bundle in bundles.items():
        (SITE / "reports" / f"{name}.json").write_text(
            bundle.model_dump_json(indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
    print(f"Generated data-backed demo at {SITE / 'index.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

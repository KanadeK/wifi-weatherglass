# WiFi Weatherglass

[![CI](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/ci.yml)
[![Security](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/security.yml/badge.svg)](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/security.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/wifi-weatherglass)](https://github.com/KanadeK/wifi-weatherglass/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-0f766e.svg)](LICENSE)

[简体中文](README.zh-CN.md) · [Static demo](https://kanadek.github.io/wifi-weatherglass/) ·
[Release notes](CHANGELOG.md)

Turn passive metrics from the Wi-Fi network you are already using into a clear, auditable
wireless-weather report. WiFi Weatherglass combines signal stability, latency, jitter, packet
loss, channel congestion, and roaming without scanning nearby devices or uploading your data.

![WiFi Weatherglass showing a real Cloudy analysis generated from the bundled congested CSV](docs/assets/dashboard.png)

- **Understand the link:** one transparent `0–100` score maps to Clear, Fair, Cloudy, or Storm.
- **Keep the boundary narrow:** analyze local CSV or the current connection; never enumerate
  nearby clients.
- **Reproduce everything offline:** three CC0 fixtures drive the CLI, API, UI, tests, and demo.

Status: **v0.1.0**. A public-repository sample scan found no same-name, highly isomorphic active
project; see [the dated comparison](docs/COMPETITOR_SCAN.md). This is not a claim of global
uniqueness.

## Quick start

Requires Python 3.12.

```bash
git clone https://github.com/KanadeK/wifi-weatherglass.git
cd wifi-weatherglass
python -m venv .venv
python -m pip install -e .
wifi-weatherglass serve
```

Open `http://127.0.0.1:8501`, choose a fixture or upload a CSV, then select **Analyze
connection**. To prove the core workflow without starting a server:

```bash
wifi-weatherglass analyze examples/stable.csv --format markdown
```

The real bundled input produces:

| Scenario | Samples | Weather | Score |
| --- | ---: | --- | ---: |
| Stable baseline | 12 | Clear | 94.62 |
| Congested evening | 12 | Cloudy | 52.48 |
| Roaming instability | 12 | Storm | 16.59 |

The values above are calculated by the current domain code, not stored as expected labels.

## What it does

- Strictly imports UTF-8 CSV with timezone-aware timestamps and bounded size/row counts.
- Reads the currently connected interface on Windows (`netsh`), Linux (`iw`), or macOS
  (`airport`) and probes one explicit host with a bounded `ping`.
- Calculates mean/minimum signal, signal stability, mean/P95 latency, jitter, packet loss,
  channel utilization, and access-point transitions.
- Produces daily, ISO-weekly, or whole-input reports plus threshold-based anomaly timelines.
- Shows every raw component and weighted contribution behind the weather score.
- Exports pseudonymous JSON, Markdown, and CSV.
- Exposes the same core through a CLI, FastAPI, Streamlit, and deterministic static demo.

## Deliberate non-goals

WiFi Weatherglass is not a spectrum analyzer, packet sniffer, LAN inventory, speed-test
service, router configurator, or cloud monitoring platform. It does not enable monitor mode,
scan neighboring SSIDs, inspect payloads, discover clients or ports, modify radio settings, or
promise to diagnose every ISP problem.

## Use the CLI

List the offline fixtures:

```bash
wifi-weatherglass samples
```

Analyze a file and choose a calendar grouping:

```bash
wifi-weatherglass analyze measurements.csv --period daily --format json --output report.json
```

Generate all deterministic demo reports:

```bash
wifi-weatherglass demo --output-dir demo-output
```

Collect the current link and a bounded probe to a host you control or trust:

```bash
wifi-weatherglass collect \
  --probe-target 192.168.1.1 \
  --count 12 \
  --interval 5 \
  --output current-link.csv
```

Collection reads only the current connection. The probe target accepts a hostname or IP-shaped
value and is passed to the operating system as an argument array without a shell.

## Use the Streamlit interface

```bash
wifi-weatherglass serve --host 127.0.0.1 --port 8501
```

The UI supports bundled fixtures, CSV upload, all/daily/weekly grouping, Plotly timelines,
anomaly tables, auditable score components, and JSON/Markdown downloads. A deterministic state
can be shared locally with:

```text
http://127.0.0.1:8501/?sample=congested&period=all&autorun=1
```

The responsive sidebar collapses on small screens. Controls have visible keyboard focus, and
reduced-motion preferences are respected.

## Use the API

```bash
wifi-weatherglass api --host 127.0.0.1 --port 8000
```

Endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Versioned process health |
| `GET` | `/api/v1/samples` | Calculated fixture summaries |
| `GET` | `/api/v1/samples/{name}?period=weekly` | Full fixture analysis |
| `POST` | `/api/v1/analyze?period=all` | Analyze a raw UTF-8 CSV request body |

Example:

```bash
curl --data-binary @examples/stable.csv \
  -H "Content-Type: text/csv" \
  "http://127.0.0.1:8000/api/v1/analyze?period=all"
```

The API does not persist request bodies.

## CSV schema

```csv
timestamp,signal_dbm,latency_ms,packet_loss_pct,channel_utilization_pct,channel,network_id,access_point_id,interface_name
2026-01-15T08:00:00Z,-50,12,0,18,36,Home WiFi,00:11:22:33:44:55,wlan0
```

All nine columns are required; `channel_utilization_pct` and `channel` may be blank. Timestamps
must include a timezone. Signal is dBm, latency is milliseconds, and loss/utilization are
percentages. A single report cannot mix network identifiers.

The committed fixtures are synthetic, contain no household or office measurements, and are
dedicated under [CC0 1.0](examples/DATA_LICENSE.md).

## How scoring works

The score is the sum of seven bounded raw components:

```text
20% signal + 20% stability + 15% latency + 15% jitter
+ 15% packet loss + 10% congestion + 5% roaming
```

Thresholds are `Clear ≥ 85`, `Fair ≥ 70`, `Cloudy ≥ 50`, and `Storm < 50`. Missing channel
utilization receives a documented neutral `70/100` congestion component; it is never invented
from another metric. Exact transforms, recommendation thresholds, and anomaly rules are in
[Architecture](docs/ARCHITECTURE.md).

## Architecture

```text
CSV / current-link commands
            │
        adapters
            │
     analysis service
            │
 metrics → weather → anomalies → privacy
            │
 CLI / FastAPI / Streamlit / static reports
```

The domain package is deterministic and imports no UI, subprocess, filesystem, network, or
wall-clock service. Adapters own effects; services orchestrate; user-entry layers stay thin.
See [Architecture](docs/ARCHITECTURE.md) for dependency rules and platform behavior.

## Privacy and security

- Raw SSID/network and BSSID/access-point identifiers are replaced with salted, truncated
  SHA-256 labels before serialization.
- CSV analysis needs no administrator privileges and makes no external request.
- Current-link collection runs argument-array commands with timeouts and one explicit ping
  target.
- Input is limited to 5 MiB and 100,000 rows, with strict Pydantic validation.
- Common credentials, Bearer tokens, MAC addresses, and IPv4 shapes are redacted from text
  reports.
- There is no telemetry, account, database, cookie, or cloud retention layer.

Pseudonymization is not encryption: someone who knows the salt and likely identifier can test a
guess. Use a private salt when correlating reports, and do not publish sensitive raw input. Read
the full [privacy and threat model](docs/PRIVACY_AND_SECURITY.md) and report vulnerabilities as
described in [SECURITY.md](SECURITY.md).

## Development and verification

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m pytest -q --cov=src --cov-report=term-missing --cov-fail-under=80
python -m build
```

On systems with `make`:

```bash
make verify
make demo
make package
make release-check
```

Windows equivalents live in `scripts/*.ps1`. The suite includes domain unit tests, real-file
integration tests, CLI/API/Streamlit E2E paths, privacy and error branches, and regressions.
The recorded benchmark is in [BENCHMARK.md](docs/BENCHMARK.md).

To regenerate public artifacts:

```bash
python scripts/generate_demo.py
python scripts/capture_screenshot.py --scenario congested
```

The screenshot script waits for a real weather result and Plotly chart before capture. It uses
an installed Chrome/Edge/Chromium executable and does not substitute a concept mockup.

## Roadmap

The next milestone may add an optional local history store, comparison between user-selected
time windows, and configurable local notifications. These remain outside v0.1.0; the current
release intentionally has no background daemon or cloud synchronization.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md), open a focused issue, and keep the privacy boundary
explicit. Pull requests must pass formatting, lint, strict typing, all tests, coverage, build,
dependency audit, and secret scan.

## FAQ

### Does it scan nearby Wi-Fi networks or clients?

No. System adapters read only the interface you are already connected to. CSV mode needs no
radio access at all.

### Why can channel utilization be unavailable?

Common current-link commands do not expose a reliable cross-platform utilization value.
WiFi Weatherglass reports it as unavailable and applies the documented neutral component.

### Do I need administrator privileges?

No for the complete CSV, fixture, CLI, API, and Streamlit workflow. System collection only
needs the normal platform commands to be available and permitted for the current user.

### Is the weather score an internet speed score?

No. It summarizes the supplied Wi-Fi/link observations and latency probe. Throughput, upstream
routing, DNS, and the remote service may affect experience without appearing in these metrics.

### Can I compare identifiers across reports?

Yes, if you provide the same private salt. The default salt is convenient for local reports but
should not be treated as a secret.

## License

Source code is [MIT licensed](LICENSE). Bundled synthetic CSV fixtures are
[CC0 1.0](examples/DATA_LICENSE.md).

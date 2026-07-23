# Architecture and scoring

WiFi Weatherglass keeps deterministic domain rules separate from operating-system and
presentation effects. The same validated `AnalysisBundle` drives the CLI, FastAPI, Streamlit,
Markdown/JSON export, and static demo.

## Dependency direction

```text
CSV or current-connection command
              │
           adapters
              │
       analysis service
              │
 metrics → weather → anomalies → privacy
              │
 CLI / FastAPI / Streamlit / reports / static demo
```

- `domain/` owns immutable Pydantic models, pure calculations, weather mapping, anomaly
  detection, and identifier pseudonymization.
- `adapters/` owns strict CSV parsing plus read-only platform command execution/parsing.
- `services/` owns period grouping, collection orchestration, serialization, fixture loading,
  and Plotly figures.
- `cli.py`, `api.py`, and `app.py` translate user actions into service calls.

The domain layer imports no UI framework, subprocess, filesystem, network service, database,
or wall clock. Calendar grouping receives an injected clock. Platform commands and sleep are
injectable boundaries in tests.

## Input contract

`ConnectionSample` requires:

- a timezone-aware timestamp;
- signal between `-120` and `0` dBm;
- latency between `0` and `60,000` ms;
- packet loss between `0` and `100%`;
- optional channel utilization between `0` and `100%`;
- optional channel `1–233`;
- non-empty network, access-point, and interface identifiers.

CSV input is limited to 5 MiB and 100,000 rows. All nine headers must exist. A report rejects
mixed network identifiers rather than silently combining unrelated connections.

## Aggregate metrics

Samples are sorted by timestamp before calculation.

| Metric | Rule |
| --- | --- |
| Mean/minimum signal | Arithmetic mean and minimum dBm |
| Signal standard deviation | Population standard deviation |
| Signal jump ratio | Share of consecutive changes greater than 8 dB |
| Signal stability | `clamp(100 - stddev × 6 - jump_ratio × 30)` |
| P95 latency | Nearest-rank percentile |
| Jitter | Mean absolute difference between consecutive latency values |
| Packet loss | Arithmetic mean of sample percentages |
| Channel utilization | Mean of available values; unavailable if none exist |
| Roaming events | Count of consecutive access-point identifier changes |

## Weather score

Every raw component is clamped to `0–100`.

| Component | Weight | Raw score |
| --- | ---: | --- |
| Signal | 20% | `clamp((mean_dBm + 90) / 45 × 100)` |
| Stability | 20% | Signal stability metric |
| Latency | 15% | `100` through 25 ms, then minus `1.25` per additional ms |
| Jitter | 15% | `100` through 5 ms, then minus `4` per additional ms |
| Packet loss | 15% | `clamp(100 - loss_pct × 12.5)` |
| Congestion | 10% | `clamp(100 - utilization_pct)`; neutral `70` if unavailable |
| Roaming | 5% | `clamp(100 - roaming_events × 25)` |

The final score is the sum of `raw × weight`, rounded component by component to two decimal
places. The mapping is:

| Score | Weather |
| ---: | --- |
| `85–100` | Clear |
| `70–84.99` | Fair |
| `50–69.99` | Cloudy |
| `< 50` | Storm |

The report contains both raw and weighted dictionaries, so a consumer can reproduce the exact
sum. No statistical model, remote API, or hidden rule participates.

## Recommendation rules

Recommendations are deterministic and can return more than one action:

- signal mean below `-70 dBm` or minimum below `-80 dBm`;
- stability below `70`;
- packet loss above `2%`;
- mean latency above `60 ms` or jitter above `20 ms`;
- available channel utilization above `70%`;
- one or more roaming events.

If none apply, the report recommends continued baseline collection.

## Anomaly timeline

| Event | Warning threshold | Critical threshold |
| --- | ---: | ---: |
| Weak signal | below `-75 dBm` | below `-85 dBm` |
| High latency | above `100 ms` | above `250 ms` |
| Packet loss | above `2%` | above `10%` |
| Congestion | above `75%` | above `90%` |
| Roam | any access-point transition | not separately escalated |

Events are sorted by timestamp and event kind. Daily reports use UTC calendar dates; weekly
reports use ISO year/week keys.

## Platform adapters

| Platform | Current-link command | Notes |
| --- | --- | --- |
| Windows | `netsh wlan show interfaces` | English and Chinese field names are parsed |
| Linux | `iw dev`, then `iw dev <interface> link` | Reads only the connected link |
| macOS | `networksetup`, then `airport -I` | Requires the system airport utility |

Every platform uses a bounded `ping` to exactly one validated target. Commands are argument
arrays with `shell=False`, timeouts, return-code checks, and sanitized errors. The adapter does
not invoke scan commands.

## Failure behavior

Invalid CSV, unavailable commands, disconnected/down interfaces, failed probes, mixed
networks, naive clocks, and unwritable output paths fail explicitly. CLI failures return code
`2` without a traceback; API input failures return structured `4xx` responses; Streamlit keeps
the previous safe state and shows the error.

## Test seams

- Clock and salt are injected into analysis.
- Command runner and platform name are injected into system adapters.
- Sleeper and clock are injected into repeated collection.
- Fixtures are package resources and byte-equal to `examples/*.csv`.
- Entry-point tests exercise subprocess CLI, ASGI HTTP, and Streamlit widget state.

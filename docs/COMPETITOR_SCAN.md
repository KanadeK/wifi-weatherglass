# Public repository sample scan

Scan date: 2026-07-23

## Method

The scan used the authenticated GitHub CLI account `KanadeK` and these public-repository
queries:

- exact name: `"WiFi Weatherglass" in:name`
- exact slug: `wifi-weatherglass in:name`
- adjacent terms: `wifi analyzer`, `wifi monitor`, `wifi signal strength`,
  `internet latency monitor`, and `packet loss dashboard`

The exact-name and exact-slug searches returned no repositories. The target repository
`KanadeK/wifi-weatherglass` did not exist when checked. Stars and update timestamps below are
a point-in-time snapshot, not a ranking or endorsement.

## Ten relevant repositories

| Repository | Stars | Updated (UTC) | Main capability | Overlap and boundary |
| --- | ---: | --- | --- | --- |
| [nolze/tiny-wifi-analyzer](https://github.com/nolze/tiny-wifi-analyzer) | 308 | 2026-07-17 | macOS channel and signal scanner with chart/CSV export | Strong visualization overlap, but it scans surrounding SSIDs and focuses on channel plots rather than longitudinal connection quality. |
| [benmwebb/wifi-heatmap](https://github.com/benmwebb/wifi-heatmap) | 35 | 2025-05-18 | macOS floor-plan signal survey and heatmap | Shares signal sampling and CSV, but requires a physical survey and nearby-network sampling instead of passive current-connection reports. |
| [s7jones/Wifi-Signal-Plotter](https://github.com/s7jones/Wifi-Signal-Plotter) | 24 | 2024-09-02 | Windows/Linux signal comparison between adapters | Shares cross-platform signal charts; does not combine latency, loss, congestion, roaming, recommendations, or period reports. |
| [tcsenpai/sigmon](https://github.com/tcsenpai/sigmon) | 15 | 2025-10-06 | Linux terminal signal monitor using `iw` | Shares continuous current-signal monitoring, but remains Linux-specific and signal-centric. |
| [korsumaki/wifi-radar](https://github.com/korsumaki/wifi-radar) | 19 | 2026-07-09 | Android access-point scan and signal map | Shares understandable visual mapping, but deliberately scans access points and targets spatial mapping. |
| [robertdavidgraham/wifi-mon](https://github.com/robertdavidgraham/wifi-mon) | 69 | 2026-06-27 | Browser interface over monitor-mode packet capture | Shares a web view, but requires privileged monitor mode and inspects surrounding traffic, outside this project's privacy boundary. |
| [DanMcInerney/wifi-monitor](https://github.com/DanMcInerney/wifi-monitor) | 154 | 2026-07-21 | Lists local IPs sending the most 802.11 packets | Shares the monitoring label only; it enumerates devices and packets, which WiFi Weatherglass explicitly avoids. |
| [andrewdavidmackenzie/pingr](https://github.com/andrewdavidmackenzie/pingr) | 6 | 2026-05-18 | Remote probe plus cloud service for connection status and qualitative metrics | Shares quality summaries and alerts, but depends on deployed probes/cloud reporting rather than local offline analysis. |
| [pwittchen/NetworkEvents](https://github.com/pwittchen/NetworkEvents) | 450 | 2026-04-25 | Archived Android library for connectivity and signal-change events | Shares event semantics useful for roaming analysis, but is a deprecated mobile library rather than an end-user reporting tool. |
| [AppsInception/network-analyzer](https://github.com/AppsInception/network-analyzer) | 21 | 2026-06-12 | Mobile suite for Wi-Fi scanning, LAN discovery, ports, speed, and DNS tools | Broad diagnostic overlap, but its scope includes device discovery and active scanning rather than privacy-bounded weather reports. |

## Differentiation decision

No sampled active project was both identically named and more than roughly 70% aligned with
the proposed MVP. The original name and slug are retained.

WiFi Weatherglass is intentionally narrower than scanner suites and broader than signal-only
plotters:

1. It observes the current connection or explicit CSV input and never enumerates nearby
   clients.
2. It combines signal stability, latency, jitter, loss, congestion, and roaming into a
   documented score with traceable recommendations.
3. It produces local daily/weekly summaries and anomaly timelines, with deterministic fixtures
   for offline use and teaching.
4. It masks network identifiers in reports and requires no administrator privileges for the
   complete CSV workflow.

The README may state only that this sample scan found no same-name, highly isomorphic active
project. It must not claim global uniqueness.


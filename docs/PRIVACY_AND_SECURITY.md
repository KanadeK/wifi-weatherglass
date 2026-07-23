# Privacy and security boundaries

WiFi Weatherglass is local-first and deliberately narrower than a Wi-Fi scanner. This document
describes what v0.1.0 reads, transforms, retains, and does not attempt to protect against.

## Data it accepts

A connection sample may contain:

- timestamp;
- signal strength;
- latency and packet loss;
- optional channel utilization and channel number;
- network/SSID identifier;
- access-point/BSSID identifier;
- interface name.

CSV mode reads only the file selected by the user. System mode reads the current connected
interface and sends a bounded ICMP echo through the operating-system `ping` command to one
explicit target.

## Data it never seeks

The application does not:

- enumerate nearby SSIDs, LAN clients, Bluetooth devices, or open ports;
- enable monitor/promiscuous mode or capture packet payloads;
- inspect DNS queries, browser history, credentials, cookies, or environment variables;
- modify router, interface, firewall, or radio configuration;
- call a telemetry, analytics, advertising, account, or cloud-storage service.

The static GitHub Pages demo contains only the synthetic fixtures committed to the repository.

## Processing and retention

CSV, CLI, API, and Streamlit analysis happen in process. The API does not store request bodies.
The Streamlit app keeps the current report in its in-memory session state. Files are written
only when the user chooses an output path or activates a download.

There is no database or background daemon in v0.1.0. Operating-system command behavior and
shell history are outside the application's retention boundary.

## Identifier pseudonymization

Before a report is constructed:

```text
network label = "network-" + SHA256(salt + NUL + raw_network)[0:12]
access point  = "ap-"      + SHA256(salt + NUL + raw_access_point)[0:12]
```

Already pseudonymous labels are recognized only when the full prefix plus 12 lowercase
hexadecimal characters match. A raw value such as `ap-a` is therefore still hashed. This
prevents the prefix-confusion regression covered by the privacy test suite.

Pseudonymization is deterministic, not encryption. An attacker who knows the salt and a small
set of likely identifiers can test guesses. Use a private, high-entropy salt when reports must
be correlated, and do not publish the original CSV.

## Text redaction

Before text files are written, the exporter redacts:

- `token`, `api_key`, `password`, or `secret` assignments;
- `Authorization: Bearer` values;
- common MAC-address shapes;
- IPv4-address shapes.

Redaction is defense in depth, not a general data-loss-prevention engine. Free-form notes are
not part of the current schema.

## Command boundary

- `shell=False`; every executable and argument is a separate string.
- Probe targets must match a conservative hostname/IP-character allowlist and cannot begin
  with `-`.
- Probe count is limited to `1–20`.
- Sample count is limited to `1–10,000`; interval is limited to `0–3,600` seconds.
- Commands time out and non-zero status is an error.
- `psutil` confirms the selected current interface exists and is up.

CSV mode remains fully usable if platform commands or permissions are unavailable.

## Input and resource limits

- CSV body: at most 5 MiB.
- CSV rows: at most 100,000.
- Strict required headers and UTF-8 decoding.
- Pydantic forbids unknown model fields and out-of-range values.
- API checks `Content-Length` when present and rechecks the actual byte body in the adapter.

## Threat model

The controls are intended to reduce accidental disclosure, command injection, unexpected
network enumeration, oversized-input abuse, and identifier leakage in ordinary local use.
They do not protect a machine already controlled by malicious software, an untrusted Python
environment, a hostile local administrator, or a user who intentionally uploads raw reports
elsewhere.

## Reporting a vulnerability

Do not include real SSIDs, BSSIDs, credentials, or household data in a public issue. Follow
the private reporting instructions in [SECURITY.md](../SECURITY.md).

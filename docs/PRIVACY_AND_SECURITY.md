# Privacy and security boundaries

## Collected data

The application accepts connection samples containing timestamps, signal, latency, packet
loss, optional channel utilization, and a pseudonymous access-point identifier. The system
adapter reads only the currently connected wireless interface and uses a small gateway ping
when latency measurement is requested.

## Deliberate non-goals

WiFi Weatherglass does not:

- enumerate LAN clients or nearby SSIDs;
- enable monitor mode or capture packets;
- inspect DNS queries, browsing history, payloads, or passwords;
- call a cloud analytics service;
- require administrator privileges for CSV analysis.

## Identifier handling

Raw SSIDs and BSSIDs are transformed into short SHA-256-derived labels before entering reports.
Users can supply a private salt when they need stable labels across runs. Reports redact
credential-shaped strings and never include command environment variables.

## Command safety

Platform commands use argument arrays without a shell. The adapter enforces a timeout, checks
exit codes, and parses only expected current-interface fields. CSV input has a size limit and
strict numeric/time validation.


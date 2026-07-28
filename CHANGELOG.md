# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

No unreleased changes.

## [0.1.0] - 2026-07-28

### Added

- Deterministic signal, latency, jitter, packet-loss, congestion, and roaming analysis.
- Transparent Clear/Fair/Cloudy/Storm scoring with raw and weighted components.
- Strict CSV input, current-link adapters for Windows/Linux/macOS, and bounded probe collection.
- Daily and ISO-weekly reports, anomaly timelines, recommendations, and pseudonymous exports.
- CLI, FastAPI, responsive Streamlit, and data-backed static Pages interfaces.
- Three CC0 offline fixtures for stable, congested, and roaming conditions.
- English and Simplified Chinese guides, a real product screenshot, benchmark, and threat model.
- Unit, integration, and CLI/API/Streamlit E2E coverage with an 80% enforced floor.
- Linux quality CI, Windows/macOS smoke tests, dependency and secret audit, Pages deployment,
  and tag-triggered Release automation.
- Wheel, sdist, demo reports, platform collector wrappers, static demo, and SHA-256 release
  assets.

### Security

- Network and access-point identifiers are pseudonymized before report construction.
- Text exports redact credential assignments, Bearer values, MAC addresses, and IPv4 shapes.
- A regression test prevents raw short identifiers such as `ap-a` from bypassing hashing.
- Platform commands use argument arrays, bounded values, timeouts, and no shell.

[Unreleased]: https://github.com/KanadeK/wifi-weatherglass/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/KanadeK/wifi-weatherglass/releases/tag/v0.1.0

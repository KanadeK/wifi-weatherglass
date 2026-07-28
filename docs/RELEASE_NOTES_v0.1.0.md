# WiFi Weatherglass v0.1.0

The first public release turns passive current-link or CSV measurements into a transparent
wireless-weather report.

## Highlights

- Clear/Fair/Cloudy/Storm assessment from seven documented weighted components.
- Daily, ISO-weekly, or whole-input reports with anomaly timelines and recommendations.
- Shared CLI, local FastAPI, responsive Streamlit, and deterministic Pages demo.
- Windows, Linux, and macOS current-link parsers plus a platform-independent CSV workflow.
- Salted pseudonymous network/access-point labels and defense-in-depth text redaction.
- Three public-domain synthetic fixtures with reproducible scores: 94.62, 52.48, and 16.59.

## Verification baseline

- Python 3.12.
- 87 automated tests before the release-preparation commit.
- 88.57% total line/branch coverage in that run; core domain modules were 97–100%.
- Strict Ruff and mypy gates.
- Strict `pip-audit` result: no known vulnerabilities in the lock at verification time.
- Real Chromium screenshot and responsive browser checks.

The final tag workflow reruns the complete gate, so GitHub Actions is the authoritative release
count and status.

## Known limitations

- Common platform current-link commands do not expose reliable cross-platform channel
  utilization. When absent, the score uses the documented neutral congestion component.
- System collection depends on `netsh`, `iw`, or the macOS airport utility plus permitted ICMP
  echo to the selected target. CSV mode remains complete when these are unavailable.
- Platform parsing covers the committed English/Chinese Windows forms and standard
  Linux/macOS output; unusual localized or vendor-modified command text may be rejected.
- The API has no authentication layer and binds to `127.0.0.1` by default. Do not expose it to
  an untrusted network without an appropriate reverse proxy and access controls.
- v0.1.0 has no persistent history database, background daemon, alert delivery, or cloud sync.
- GitHub Pages is a read-only demonstration of the synthetic fixtures, not the live Streamlit
  application.

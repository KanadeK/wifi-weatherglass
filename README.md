# WiFi Weatherglass

WiFi Weatherglass turns metrics from the network you are already connected to into an
auditable wireless-weather report. It is local-first, supports deterministic CSV analysis,
and does not enumerate nearby devices.

The first public release is `v0.1.0`. See [README.zh-CN.md](README.zh-CN.md) for Chinese
documentation.

## Development

Requires Python 3.12.

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m mypy src
python -m pytest -q
```

The complete user guide, screenshots, and runnable examples are maintained with the product
milestones and validated before release.

## Privacy boundary

WiFi Weatherglass observes only the current connection or user-supplied CSV data. It does not
scan nearby clients, enumerate open ports, collect passwords, or upload reports.

## License

[MIT](LICENSE)


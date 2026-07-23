"""Measure deterministic analysis throughput on the bundled fixtures."""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from wifi_weatherglass.services.analysis import AnalysisService
from wifi_weatherglass.services.reporting import bundle_to_json
from wifi_weatherglass.services.samples import FIXTURE_NAMES, load_fixture


def fixed_clock() -> datetime:
    return datetime(2026, 1, 20, tzinfo=UTC)


def percentile(values: list[float], fraction: float) -> float:
    ordered = sorted(values)
    index = min(len(ordered) - 1, round((len(ordered) - 1) * fraction))
    return ordered[index]


def run_benchmark(iterations: int) -> dict[str, object]:
    if iterations < 10:
        raise ValueError("iterations must be at least 10")

    service = AnalysisService(clock=fixed_clock)
    scenarios: dict[str, object] = {}
    for name in FIXTURE_NAMES:
        samples = load_fixture(name)
        timings: list[float] = []
        for _ in range(iterations):
            started = time.perf_counter()
            bundle_to_json(service.analyze(samples))
            timings.append((time.perf_counter() - started) * 1_000)
        scenarios[name] = {
            "samples": len(samples),
            "iterations": iterations,
            "median_ms": round(statistics.median(timings), 3),
            "p95_ms": round(percentile(timings, 0.95), 3),
        }
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor() or "not reported",
        "scenarios": scenarios,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=500)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        result = run_benchmark(args.iterations)
    except ValueError as error:
        parser.error(str(error))
    content = json.dumps(result, indent=2)
    if args.output is None:
        print(content)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content + "\n", encoding="utf-8", newline="\n")
        print(f"Wrote benchmark to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

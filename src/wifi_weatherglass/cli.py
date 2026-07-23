"""Command-line entry point for analysis, collection, and local servers."""

from __future__ import annotations

import argparse
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

from wifi_weatherglass.adapters.csv_adapter import CSVAdapter, CSVInputError
from wifi_weatherglass.adapters.system_adapter import SystemAdapter, SystemAdapterError
from wifi_weatherglass.domain.models import ReportPeriod
from wifi_weatherglass.services.analysis import (
    DEFAULT_REPORT_SALT,
    AnalysisError,
    AnalysisService,
)
from wifi_weatherglass.services.collector import collect_samples
from wifi_weatherglass.services.reporting import (
    bundle_to_json,
    bundle_to_markdown,
    samples_to_csv,
    write_text_report,
)
from wifi_weatherglass.services.samples import FIXTURE_NAMES, load_fixture


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="wifi-weatherglass",
        description=("Turn current-link or CSV metrics into a private wireless weather report."),
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser("analyze", help="Analyze a connection-metrics CSV.")
    analyze.add_argument("csv", type=Path, help="UTF-8 CSV path.")
    analyze.add_argument(
        "--period",
        choices=[period.value for period in ReportPeriod],
        default=ReportPeriod.ALL.value,
    )
    analyze.add_argument(
        "--format",
        choices=["json", "markdown"],
        default="markdown",
        dest="output_format",
    )
    analyze.add_argument("--output", type=Path)
    analyze.add_argument("--salt", default=DEFAULT_REPORT_SALT)

    samples = subparsers.add_parser(
        "samples",
        help="Show outcomes for the packaged synthetic datasets.",
    )
    samples.add_argument(
        "--format",
        choices=["table", "json"],
        default="table",
        dest="output_format",
    )

    demo = subparsers.add_parser(
        "demo",
        help="Generate real offline reports for all packaged fixtures.",
    )
    demo.add_argument("--output-dir", type=Path, default=Path("demo-output"))

    collect = subparsers.add_parser(
        "collect",
        help="Collect the current link plus bounded probes to one target.",
    )
    collect.add_argument("--probe-target", required=True)
    collect.add_argument("--output", type=Path, required=True)
    collect.add_argument("--count", type=int, default=12)
    collect.add_argument("--interval", type=float, default=5.0)
    collect.add_argument("--probes", type=int, default=4)
    collect.add_argument("--salt", default=DEFAULT_REPORT_SALT)

    serve = subparsers.add_parser("serve", help="Run the local Streamlit interface.")
    serve.add_argument("--port", type=int, default=8501)
    serve.add_argument("--host", default="127.0.0.1")

    api = subparsers.add_parser("api", help="Run the local FastAPI service.")
    api.add_argument("--port", type=int, default=8000)
    api.add_argument("--host", default="127.0.0.1")
    return parser


def _print_or_write(content: str, output: Path | None) -> None:
    if output is None:
        print(content)
    else:
        write_text_report(output, content)
        print(f"Wrote {output}")


def _analyze(args: argparse.Namespace) -> int:
    samples = CSVAdapter.from_path(args.csv)
    bundle = AnalysisService().analyze(
        samples,
        period=ReportPeriod(args.period),
        salt=args.salt,
    )
    content = bundle_to_json(bundle) if args.output_format == "json" else bundle_to_markdown(bundle)
    _print_or_write(content, args.output)
    return 0


def _samples(args: argparse.Namespace) -> int:
    service = AnalysisService()
    rows: list[dict[str, object]] = []
    for name in FIXTURE_NAMES:
        report = service.analyze(load_fixture(name)).reports[0]
        rows.append(
            {
                "name": name,
                "weather": report.weather.level.value,
                "score": report.weather.score,
                "samples": report.metrics.sample_count,
            }
        )
    if args.output_format == "json":
        import json

        print(json.dumps(rows, indent=2))
    else:
        print("scenario\tweather\tscore\tsamples")
        for row in rows:
            print(f"{row['name']}\t{row['weather']}\t{row['score']:.2f}\t{row['samples']}")
    return 0


def _demo(args: argparse.Namespace) -> int:
    args.output_dir.mkdir(parents=True, exist_ok=True)
    service = AnalysisService()
    for name in FIXTURE_NAMES:
        bundle = service.analyze(load_fixture(name))
        write_text_report(
            args.output_dir / f"{name}.md",
            bundle_to_markdown(bundle),
        )
        write_text_report(
            args.output_dir / f"{name}.json",
            bundle_to_json(bundle),
        )
        report = bundle.reports[0]
        print(f"{name}: {report.weather.level.value} ({report.weather.score:.2f})")
    print(f"Wrote reproducible reports to {args.output_dir}")
    return 0


def _collect(args: argparse.Namespace) -> int:
    samples = collect_samples(
        SystemAdapter(),
        probe_target=args.probe_target,
        count=args.count,
        interval_seconds=args.interval,
        probes=args.probes,
    )
    write_text_report(
        args.output,
        samples_to_csv(samples, salt=args.salt),
    )
    print(f"Wrote {len(samples)} pseudonymous samples to {args.output}")
    return 0


def _serve(args: argparse.Namespace) -> int:
    app_path = Path(__file__).with_name("app.py")
    completed = subprocess.run(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            str(app_path),
            "--server.address",
            args.host,
            "--server.port",
            str(args.port),
        ],
        check=False,
    )
    return completed.returncode


def _api(args: argparse.Namespace) -> int:
    import uvicorn

    uvicorn.run(
        "wifi_weatherglass.api:app",
        host=args.host,
        port=args.port,
        reload=False,
    )
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Dispatch a CLI command and return a process-compatible exit code."""

    parser = _parser()
    args = parser.parse_args(argv)
    handlers = {
        "analyze": _analyze,
        "samples": _samples,
        "demo": _demo,
        "collect": _collect,
        "serve": _serve,
        "api": _api,
    }
    try:
        return handlers[args.command](args)
    except (
        AnalysisError,
        CSVInputError,
        SystemAdapterError,
        OSError,
        ValueError,
    ) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

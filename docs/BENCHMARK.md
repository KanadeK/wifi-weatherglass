# Benchmark

This benchmark measures one complete in-process analysis plus JSON serialization. It uses the
three 12-row synthetic fixtures, an injected fixed clock, and no network, filesystem, UI, or
sleep.

## Recorded run

- Date: 2026-07-24
- Python: 3.12.13
- Platform: Windows 11 (`10.0.26200`)
- Processor: not reported by the runtime
- Iterations: 500 per fixture

| Fixture | Rows | Median | P95 |
| --- | ---: | ---: | ---: |
| Stable | 12 | 0.325 ms | 0.638 ms |
| Congested | 12 | 0.473 ms | 0.918 ms |
| Roaming | 12 | 0.780 ms | 1.499 ms |

All P95 results are below 2 ms on the recorded machine. This is evidence for the bundled sample
scale, not a universal latency guarantee. Streamlit startup and operating-system `ping` are
intentionally excluded because they measure framework/process/network conditions rather than
the deterministic core.

The machine-readable output is [benchmark-result.json](benchmark-result.json).

## Reproduce

```bash
python scripts/benchmark.py --iterations 500 --output docs/benchmark-result.json
```

No random input is used. When comparing changes, run on the same machine and Python build.

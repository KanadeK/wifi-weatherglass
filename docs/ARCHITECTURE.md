# Architecture

WiFi Weatherglass separates deterministic domain rules from operating-system and presentation
concerns.

```text
CSV or current-connection command
            |
         adapters
            |
     analysis service
            |
  metrics -> weather -> anomalies
            |
 CLI / FastAPI / Streamlit / reports
```

- `domain/` owns validated models, pure calculations, weather mapping, anomaly detection, and
  identifier masking.
- `adapters/` owns CSV parsing and read-only platform command parsing.
- `services/` orchestrates analysis and report generation.
- `cli.py`, `api.py`, and `app.py` are thin user-entry layers.

The domain layer does not import Streamlit, FastAPI, subprocess, filesystems, clocks, or
network services. Time-sensitive grouping receives an explicit clock or timezone. Adapter
commands are injected in tests.


"""Strict CSV input adapter."""

import csv
from datetime import datetime
from io import StringIO
from pathlib import Path

from pydantic import ValidationError

from wifi_weatherglass.domain.models import ConnectionSample, SampleSource


class CSVInputError(ValueError):
    """Raised when a CSV cannot be safely interpreted."""


class CSVAdapter:
    """Load validated connection samples without exposing row values in errors."""

    MAX_BYTES = 5 * 1024 * 1024
    MAX_ROWS = 100_000
    REQUIRED_FIELDS = frozenset(
        {
            "timestamp",
            "signal_dbm",
            "latency_ms",
            "packet_loss_pct",
            "channel_utilization_pct",
            "channel",
            "network_id",
            "access_point_id",
            "interface_name",
        }
    )

    @classmethod
    def from_path(
        cls,
        path: Path,
        *,
        source: SampleSource = SampleSource.CSV,
    ) -> list[ConnectionSample]:
        """Load samples from a UTF-8 CSV file."""

        try:
            if not path.is_file():
                raise CSVInputError(f"CSV file does not exist: {path}")
            if path.stat().st_size > cls.MAX_BYTES:
                raise CSVInputError("CSV exceeds the 5 MiB size limit")
            text = path.read_text(encoding="utf-8-sig")
        except CSVInputError:
            raise
        except (OSError, UnicodeError) as error:
            raise CSVInputError("CSV could not be read as UTF-8") from error
        return cls.from_text(text, source=source)

    @classmethod
    def from_bytes(
        cls,
        payload: bytes,
        *,
        source: SampleSource = SampleSource.CSV,
    ) -> list[ConnectionSample]:
        """Load samples from a byte payload with the same file limits."""

        if len(payload) > cls.MAX_BYTES:
            raise CSVInputError("CSV exceeds the 5 MiB size limit")
        try:
            text = payload.decode("utf-8-sig")
        except UnicodeDecodeError as error:
            raise CSVInputError("CSV could not be read as UTF-8") from error
        return cls.from_text(text, source=source)

    @classmethod
    def from_text(
        cls,
        text: str,
        *,
        source: SampleSource = SampleSource.CSV,
    ) -> list[ConnectionSample]:
        """Load samples from text using strict headers and Pydantic validation."""

        if len(text.encode("utf-8")) > cls.MAX_BYTES:
            raise CSVInputError("CSV exceeds the 5 MiB size limit")

        try:
            reader = csv.DictReader(StringIO(text, newline=""))
            fields = set(reader.fieldnames or [])
            missing = sorted(cls.REQUIRED_FIELDS - fields)
            if missing:
                joined = ", ".join(missing)
                raise CSVInputError(f"CSV is missing required column(s): {joined}")

            samples: list[ConnectionSample] = []
            for row_number, row in enumerate(reader, start=2):
                if len(samples) >= cls.MAX_ROWS:
                    raise CSVInputError("CSV exceeds the 100000 row limit")
                try:
                    timestamp_text = row["timestamp"].strip()
                    timestamp = datetime.fromisoformat(
                        timestamp_text[:-1] + "+00:00"
                        if timestamp_text.endswith(("Z", "z"))
                        else timestamp_text
                    )
                    congestion_text = row["channel_utilization_pct"].strip()
                    channel_text = row["channel"].strip()
                    samples.append(
                        ConnectionSample(
                            timestamp=timestamp,
                            signal_dbm=float(row["signal_dbm"]),
                            latency_ms=float(row["latency_ms"]),
                            packet_loss_pct=float(row["packet_loss_pct"]),
                            channel_utilization_pct=(
                                float(congestion_text) if congestion_text else None
                            ),
                            channel=int(channel_text) if channel_text else None,
                            network_id=row["network_id"],
                            access_point_id=row["access_point_id"],
                            interface_name=row["interface_name"],
                            source=source,
                        )
                    )
                except (KeyError, TypeError, ValueError, ValidationError) as error:
                    raise CSVInputError(f"CSV row {row_number} contains invalid data") from error
        except csv.Error as error:
            raise CSVInputError("CSV syntax is invalid") from error

        if not samples:
            raise CSVInputError("CSV must contain at least one data row")
        return samples

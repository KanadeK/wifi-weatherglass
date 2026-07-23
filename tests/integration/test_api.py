import asyncio
from pathlib import Path
from typing import Any

import httpx

from wifi_weatherglass.adapters.csv_adapter import CSVAdapter
from wifi_weatherglass.api import app

ROOT = Path(__file__).parents[2]


def request(
    method: str,
    path: str,
    **kwargs: Any,
) -> httpx.Response:
    async def send() -> httpx.Response:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport,
            base_url="http://testserver",
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


def test_health_and_sample_catalog_use_running_domain_logic() -> None:
    health = request("GET", "/health")
    samples = request("GET", "/api/v1/samples")

    assert health.status_code == 200
    assert health.json() == {"status": "ok", "version": "0.1.0"}
    assert samples.status_code == 200
    assert [item["weather"] for item in samples.json()] == [
        "clear",
        "cloudy",
        "storm",
    ]


def test_csv_upload_returns_sanitized_analysis() -> None:
    raw = (ROOT / "examples" / "stable.csv").read_bytes()

    response = request(
        "POST",
        "/api/v1/analyze?period=all",
        content=raw,
        headers={"content-type": "text/csv"},
    )

    assert response.status_code == 200
    body = response.text
    document = response.json()
    assert document["reports"][0]["weather"]["level"] == "clear"
    assert document["reports"][0]["metrics"]["sample_count"] == 12
    assert "Synthetic Stable Lab" not in body
    assert "synthetic-ap-a" not in body


def test_sample_endpoint_and_error_responses() -> None:
    sample = request("GET", "/api/v1/samples/roaming?period=weekly")
    missing = request("GET", "/api/v1/samples/not-a-sample")
    malformed = request("POST", "/api/v1/analyze", content=b"not,csv\n1,2")

    assert sample.status_code == 200
    assert sample.json()["period"] == "weekly"
    assert sample.json()["reports"][0]["weather"]["level"] == "storm"
    assert missing.status_code == 404
    assert "unknown fixture" in missing.json()["detail"]
    assert malformed.status_code == 422
    assert "missing required" in malformed.json()["detail"]


def test_api_rejects_oversized_and_invalid_content_length() -> None:
    oversized = request(
        "POST",
        "/api/v1/analyze",
        content=b"",
        headers={"content-length": str(CSVAdapter.MAX_BYTES + 1)},
    )
    invalid = request(
        "POST",
        "/api/v1/analyze",
        content=b"",
        headers={"content-length": "invalid"},
    )

    assert oversized.status_code == 413
    assert invalid.status_code == 400

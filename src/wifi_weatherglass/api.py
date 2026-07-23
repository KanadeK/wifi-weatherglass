"""FastAPI surface for deterministic CSV analysis."""

from typing import Annotated

from fastapi import FastAPI, HTTPException, Query, Request, status
from pydantic import BaseModel, ConfigDict

from wifi_weatherglass import __version__
from wifi_weatherglass.adapters.csv_adapter import CSVAdapter, CSVInputError
from wifi_weatherglass.domain.models import AnalysisBundle, ReportPeriod
from wifi_weatherglass.services.analysis import AnalysisError, AnalysisService
from wifi_weatherglass.services.samples import FIXTURE_NAMES, load_fixture

app = FastAPI(
    title="WiFi Weatherglass API",
    version=__version__,
    description=("Local-first CSV analysis for signal, latency, loss, congestion, and roaming."),
)


class FixtureSummary(BaseModel):
    """Public metadata derived from one packaged sample."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str
    samples: int
    weather: str
    score: float


@app.get("/health")
def health() -> dict[str, str]:
    """Return process health and the running package version."""

    return {"status": "ok", "version": __version__}


@app.get("/api/v1/samples", response_model=list[FixtureSummary])
def sample_summaries() -> list[FixtureSummary]:
    """List packaged fixtures with results calculated by the domain service."""

    service = AnalysisService()
    summaries: list[FixtureSummary] = []
    for name in FIXTURE_NAMES:
        bundle = service.analyze(load_fixture(name))
        report = bundle.reports[0]
        summaries.append(
            FixtureSummary(
                name=name,
                samples=report.metrics.sample_count,
                weather=report.weather.level.value,
                score=report.weather.score,
            )
        )
    return summaries


@app.get("/api/v1/samples/{name}", response_model=AnalysisBundle)
def analyze_sample(
    name: str,
    period: Annotated[ReportPeriod, Query()] = ReportPeriod.ALL,
) -> AnalysisBundle:
    """Analyze one deterministic packaged fixture."""

    try:
        return AnalysisService().analyze(load_fixture(name), period=period)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error


@app.post("/api/v1/analyze", response_model=AnalysisBundle)
async def analyze_csv(
    request: Request,
    period: Annotated[ReportPeriod, Query()] = ReportPeriod.ALL,
) -> AnalysisBundle:
    """Analyze a UTF-8 CSV request body without retaining it."""

    content_length = request.headers.get("content-length")
    if content_length is not None:
        try:
            if int(content_length) > CSVAdapter.MAX_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail="CSV exceeds the 5 MiB size limit",
                )
        except ValueError as error:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Content-Length must be an integer",
            ) from error

    payload = await request.body()
    try:
        samples = CSVAdapter.from_bytes(payload)
        return AnalysisService().analyze(samples, period=period)
    except (CSVInputError, AnalysisError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(error),
        ) from error


def main() -> None:
    """Run the development API server."""

    import uvicorn

    uvicorn.run(
        "wifi_weatherglass.api:app",
        host="127.0.0.1",
        port=8000,
        reload=False,
    )

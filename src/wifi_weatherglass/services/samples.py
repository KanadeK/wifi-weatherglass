"""Deterministic packaged fixtures."""

from importlib.resources import files

from wifi_weatherglass.adapters.csv_adapter import CSVAdapter
from wifi_weatherglass.domain.models import ConnectionSample, SampleSource

FIXTURE_NAMES = ("stable", "congested", "roaming")


def load_fixture(name: str) -> list[ConnectionSample]:
    """Load one packaged fixture by its public name."""

    if name not in FIXTURE_NAMES:
        choices = ", ".join(FIXTURE_NAMES)
        raise ValueError(f"unknown fixture '{name}'; expected one of: {choices}")
    resource = files("wifi_weatherglass.fixtures").joinpath(f"{name}.csv")
    return CSVAdapter.from_text(
        resource.read_text(encoding="utf-8"),
        source=SampleSource.FIXTURE,
    )

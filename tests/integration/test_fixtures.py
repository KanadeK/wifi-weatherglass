from importlib.resources import files
from pathlib import Path

import pytest

from wifi_weatherglass.adapters.csv_adapter import CSVAdapter
from wifi_weatherglass.services.analysis import AnalysisService
from wifi_weatherglass.services.samples import FIXTURE_NAMES, load_fixture

ROOT = Path(__file__).parents[2]


@pytest.mark.parametrize("name", FIXTURE_NAMES)
def test_packaged_fixture_matches_repository_example(name: str) -> None:
    packaged = files("wifi_weatherglass.fixtures").joinpath(f"{name}.csv").read_bytes()
    example = (ROOT / "examples" / f"{name}.csv").read_bytes()

    assert packaged == example
    assert len(CSVAdapter.from_bytes(packaged)) == 12


def test_fixture_outcomes_are_distinct_and_rule_consistent() -> None:
    service = AnalysisService()
    outcomes = {name: service.analyze(load_fixture(name)).reports[0] for name in FIXTURE_NAMES}

    assert outcomes["stable"].weather.level.value == "clear"
    assert outcomes["congested"].weather.level.value == "cloudy"
    assert outcomes["roaming"].weather.level.value == "storm"
    assert (
        outcomes["stable"].weather.score
        > outcomes["congested"].weather.score
        > outcomes["roaming"].weather.score
    )
    assert outcomes["roaming"].metrics.roaming_events >= 3


def test_unknown_fixture_is_rejected() -> None:
    with pytest.raises(ValueError, match="unknown fixture"):
        load_fixture("../private")

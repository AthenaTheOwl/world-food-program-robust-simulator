"""Only the domestic freight component changes in the Syria diesel replay."""
import pytest

from core.scenario import Scenario
from reports.syria_diesel import CASE, replay, reprice_domestic_routes, solve


def test_domestic_scope_and_identical_coverage():
    original = Scenario.load(str(CASE))
    domestic = ("Aleppo", "Ar Raqqa")
    border = ("Gaziantep", "Ar Raqqa")
    before = original.get_transport_cost(*domestic)
    stressed = reprice_domestic_routes(original, 0.5)
    assert stressed.get_transport_cost(*domestic) == pytest.approx(before * 1.2)
    assert stressed.get_transport_cost(*border) == original.get_transport_cost(*border)
    assert original.get_transport_cost(*domestic) == before
    baseline = solve(original)
    result = replay(original, baseline, 0.5)
    assert result["fixed_daily_cost"] == pytest.approx(31697.04, abs=0.10)
    assert result["reoptimized_daily_cost"] == pytest.approx(31696.73, abs=0.10)
    assert result["unserved_person_equivalents"] == pytest.approx(0, abs=0.01)

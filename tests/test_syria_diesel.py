"""Only the domestic freight component changes in the Syria diesel replay."""
import pytest

from core.scenario import Scenario
from reports.syria_diesel import CASE, replay, reprice_domestic_routes, solve
from reports.syria_diesel import switching_economics


def test_one_time_cost_and_duration_reverse_the_replanning_decision():
    row = {"fixed_daily_cost": 1000, "reoptimized_daily_cost": 900}
    assert switching_economics(row, 250, 2) == (3, -50)
    assert switching_economics(row, 250, 3) == (3, 50)
    row["reoptimized_daily_cost"] = 1000
    assert switching_economics(row, 250, 7) == (None, -250)
    assert switching_economics(row, 0, 7) == (0, 0)


def test_hosted_entry_keeps_the_decision_visible_when_the_freight_share_changes():
    from pathlib import Path
    from streamlit.testing.v1 import AppTest

    entry = Path(__file__).resolve().parents[1] / "streamlit_app.py"
    app = AppTest.from_file(str(entry), default_timeout=120).run()
    assert not app.exception
    assert any(metric.value == "-$247.83" for metric in app.metric)
    next(s for s in app.select_slider if s.label == "Assumed diesel share of domestic freight").set_value(100).run()
    assert not app.exception
    assert any("582.51" in metric.value for metric in app.metric)
    assert any("after 3 full days" in entry.value for entry in app.markdown)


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

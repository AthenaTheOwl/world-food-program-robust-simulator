from pathlib import Path

import pytest

from core.scenario import Scenario
from models.solver_utils import SolutionResult
from ui.components.ops_brief import generate_ops_brief


@pytest.mark.parametrize(("baseline_cost", "expected_delta"), [
    (30000, "+$1,046 (+3.5%)"),
    (32000, "-$954 (-3.0%)"),
    (0, "+$31,046"),
])
def test_downloaded_brief_preserves_person_cost_and_baseline_delta(baseline_cost, expected_delta):
    path = Path(__file__).resolve().parents[1] / "data/examples/syria_wfp"
    scenario = Scenario.load(path)
    plan = SolutionResult(status="optimal", total_cost=31046.32, cost_per_person=0.4032)
    baseline = SolutionResult(status="optimal", total_cost=baseline_cost)
    brief = generate_ops_brief(scenario, plan, sol_baseline=baseline)
    assert "- **Per person:** $0.40/day" in brief
    assert f"- **vs baseline:** {expected_delta}\n" in brief

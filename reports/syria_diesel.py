"""Replay WFP's September diesel observation on the historical Syria case."""

from dataclasses import replace
from pathlib import Path

from core.scenario import Scenario
from models.nominal_lp import NominalLP
from models.solver_utils import extract_solution

SOURCE = "https://docs.wfp.org/api/documents/WFP-0000176818/download/#page=1"
DIESEL_CHANGE = 0.40
CASE = Path(__file__).resolve().parents[1] / "data/examples/syria_wfp"


def reprice_domestic_routes(scenario: Scenario, fuel_share: float) -> Scenario:
    """Vary only the assumed diesel component of a domestic Syrian freight tariff."""
    if not 0 <= fuel_share <= 1:
        raise ValueError("fuel share must be between zero and one")
    syrian_nodes = scenario.nodes.loc[
        scenario.nodes["country"] == "Syrian Arab Republic", "node_id"
    ]
    edges = scenario.edges.copy()
    domestic = edges["source"].isin(syrian_nodes) & edges["target"].isin(syrian_nodes)
    edges.loc[domestic, "transport_cost_per_ton"] *= 1 + DIESEL_CHANGE * fuel_share
    return replace(scenario, edges=edges)


def solve(scenario: Scenario):
    model = NominalLP(scenario)
    status = model.solve()
    if status != "optimal":
        raise RuntimeError(f"diesel replay solve returned {status}")
    return extract_solution(model)


def replay(scenario: Scenario, baseline, fuel_share: float) -> dict:
    stressed = reprice_domestic_routes(scenario, fuel_share)
    revised = solve(stressed)
    fixed_cost = baseline.total_cost + sum(
        tons * (stressed.get_transport_cost(a, b) - scenario.get_transport_cost(a, b))
        for (a, b), tons in baseline.transportation.items()
    )
    return {
        "diesel_share": fuel_share,
        "fixed_daily_cost": fixed_cost,
        "reoptimized_daily_cost": revised.total_cost,
        "unserved_person_equivalents": revised.unserved_demand,
    }


if __name__ == "__main__":
    case = Scenario.load(str(CASE))
    baseline = solve(case)
    print(f"2021 Syria exercise, nominal baseline USD {baseline.total_cost:,.2f}/day")
    print(f"WFP September 2026 diesel change +40%. Source: {SOURCE}")
    print("Assumed freight diesel share | original plan repriced | reoptimized | unserved equivalents")
    for share in (0.0, 0.25, 0.5, 1.0):
        row = replay(case, baseline, share)
        print(f"{share:>5.0%} | {row['fixed_daily_cost']:>10,.2f} | "
              f"{row['reoptimized_daily_cost']:>10,.2f} | {row['unserved_person_equivalents']:.1f}")

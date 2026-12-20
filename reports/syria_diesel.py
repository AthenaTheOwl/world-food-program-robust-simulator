"""Replay WFP's September diesel observation on the historical Syria case."""

import argparse
import math
from dataclasses import replace
from decimal import Decimal, ROUND_CEILING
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


def switching_economics(result: dict, switch_cost: float, days: int) -> tuple[int | None, Decimal]:
    """Compare whole days at unchanged stressed rates using daily costs in cents."""
    if not math.isfinite(switch_cost) or switch_cost < 0 or days < 1:
        raise ValueError("Use a nonnegative switching cost and at least one day.")
    fixed = Decimal(f"{result['fixed_daily_cost']:.2f}")
    revised = Decimal(f"{result['reoptimized_daily_cost']:.2f}")
    saving = fixed - revised
    cost = Decimal(f"{switch_cost:.2f}")
    if cost == 0:
        break_even = 0
    elif saving > 0:
        break_even = int((cost / saving).to_integral_value(rounding=ROUND_CEILING))
    else:
        break_even = None
    return break_even, days * saving - cost


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--switch-cost", type=float, default=250, help="Illustrative one-time replanning cost, USD")
    parser.add_argument("--days", type=int, default=7, help="Days the assumed freight rates persist")
    args = parser.parse_args()
    if not math.isfinite(args.switch_cost) or args.switch_cost < 0 or args.days < 1:
        parser.error("Use a nonnegative switching cost and at least one day.")
    case = Scenario.load(str(CASE))
    baseline = solve(case)
    print(f"2021 Syria exercise, nominal baseline USD {baseline.total_cost:,.2f}/day")
    print(f"WFP September 2026 diesel change +40%. Source: {SOURCE}")
    print(f"Assumed one-time cost USD {args.switch_cost:,.2f}; freight rates persist {args.days} days.")
    print("Assumed freight diesel share | original plan repriced | reoptimized | unserved equivalents | break-even days | net savings (USD)")
    for share in (0.0, 0.25, 0.5, 1.0):
        row = replay(case, baseline, share)
        break_even, net = switching_economics(row, args.switch_cost, args.days)
        print(f"{share:>5.0%} | {row['fixed_daily_cost']:>10,.2f} | "
              f"{row['reoptimized_daily_cost']:>10,.2f} | {row['unserved_person_equivalents']:.1f} | "
              f"{break_even if break_even is not None else 'never'} | {net:+,.2f}")

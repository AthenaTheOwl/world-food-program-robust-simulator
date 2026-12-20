# World Food Program robust simulator

77,000 people need food. The nominal plan costs $31,046 a day. The 95% protected plan costs $35,565. The adaptive contract comes in at $28,201. That is the argument in three invoices. Part of the last one is a 10% contract discount rather than flexibility; the scorecard separates the two.

## What it does

This Streamlit app walks through a food-relief planning problem under uncertainty: what to buy, where to source it, how to ship it, and what breaks when prices spike, routes close, or the budget gets cut.

The pre-loaded scenario is a 2021 Syria food-assistance teaching case.

## A fuel shock in the same network

When is it worth changing the plan? Set the one-time cost and the number of days the rates persist in **Price Risk**. At a $250 changeover cost and seven days, the revised plan costs $247.83 more if fuel makes up half the domestic freight tariff. If fuel makes up the entire tariff, switching saves $582.51 and covers its cost on day three. Each model plan serves the same demand. Reproduce the comparison with `python -m reports.syria_diesel --switch-cost 250 --days 7`.

WFP reported a **40% diesel-price increase in September 2026** in Syria. Suppose diesel represents half the cost of domestic Syrian freight. That makes those freight rates 20% higher on the teaching network. Keeping the original plan then costs $31,697.04/day. Reoptimizing costs $31,696.73/day, recovering just $0.31 of the $650.72 increase. If the whole domestic freight tariff moves with diesel, the saving grows to $118.93/day. All three plans meet the same modeled demand. For a planner using this exercise, the fuel share deserves a better estimate before spending time on rerouting. [WFP October brief, p. 1](https://docs.wfp.org/api/documents/WFP-0000176818/download/#page=1)

Run `python -m reports.syria_diesel` for all four sensitivities, or use **Price Risk** on the guided overview. The measured input is the diesel-price change. The freight shares, routes and costs belong to the exercise.

## Seven rooms

| Room | Question | Method |
|---|---|---|
| 1. The problem | What does the supply network look like? | Data visualization |
| 2. The optimal plan | Cheapest way to feed everyone? | Linear program |
| 3. The budget cut | What happens when money runs out? | Budget-constrained LP |
| 4. The price risk | How volatile are regional and international prices? | Uncertainty modeling |
| 5. The protected plan | How much extra to spend for 95% safety? | Second-order cone program |
| 6. The stress test | Does the theory hold under 5,000 shocks? | Monte Carlo |
| 7. The contracts | Can contracts plus flexibility beat a static plan? | Two-stage stochastic program |

## What came back

| Metric | Value |
|---|---|
| Nominal cost | `$31,046 / day` |
| 95% protected cost | `$35,565 / day`, `+15%` |
| Two-stage adaptive, 10% contract discount | `$28,201 / day` |
| Budget `$6k` to nutrition | `19.3%` coverage, `62,119` person-equivalents of unmet need (every person gets the same partial ration) |
| Unserved demand, every full-coverage plan | `0` people |
| Monte Carlo calibration | `50.8% / 90.1% / 95.1%` |

### Discount versus recourse

Same network, nutrition targets and 20 price draws in every cell. A fixed plan commits spot buys, routes and rations before prices are known; a recourse plan adjusts them per draw. Expected cost per day:

| Plan | No discount | 10% contract discount |
|---|---|---|
| Fixed | `$30,593` | `$28,638` |
| Recourse | `$29,129` | `$28,201` |

- Value of recourse: `$1,465 / day` without the discount, `$437 / day` with it.
- Value of the discount: `$1,956 / day` for the fixed plan, `$928 / day` with recourse.
- Interaction: `$1,028 / day`. The two overlap, so they do not add.
- Unserved demand is `0` in all four cells by construction: the cells use the undisrupted network, and nutrition and delivery are hard constraints. The disrupted-route cells in the method update remain proposed.

The fixed, no-discount cell sits below the nominal plan because it is priced at the 20 sampled draws rather than at nominal prices; compare within the table. The affine adaptive model (`adaptive@0.95`) costs `$28,665` with the discount and `$31,046` without it, the same as the nominal plan, so its saving over the nominal plan is the discount alone.

Regenerate with `python -m reports.scorecard`; rows land in `reports/scorecard.jsonl`.

## Quick start

```bash
git clone https://github.com/AthenaTheOwl/world-food-program-robust-simulator.git
cd world-food-program-robust-simulator
pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501`. The Syria scenario loads itself.

## Modeling notes

Hybrid nodes, such as local markets, can both procure food and serve local demand. The model enforces:

```text
procurement + inflow = outflow + local_delivery
```

Without that balance, a demand node can look served while no food reaches it.

International suppliers carry +/-5% price volatility. Regional suppliers carry +/-30%, with cross-commodity correlation inside each market.

The adaptive comparison combines discounted contracts with scenario-specific recourse. The contract discount is an explicit parameter (`contract_discount`, the fraction of nominal price paid for contracts; `1.0` means no discount), and every scorecard row records it. The two-by-two above applies it to both plans or to neither. `cost_delta` is always measured against the undiscounted nominal plan, so for a discounted row compare it with its no-discount twin or read it within the two-by-two.

## Live demo

Deploy with Streamlit Cloud using:

```text
streamlit_app.py
```

Local run:

```bash
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

## Floorplan

```text
app.py
config.py
requirements.txt
core/
  scenario.py
  validators.py
models/
  base_model.py
  nominal_lp.py
  budget_constrained.py
  robust_socp.py
  adaptive_robust.py
  two_stage_recourse.py
  multi_period.py
  solver_utils.py
simulation/
  monte_carlo.py
ui/
  pages/
  components/
  theme.py
data/examples/syria_wfp/
tests/
```

## Connects to

- `dispatch-optimizer` for the operational dispatch layer after allocation decisions.
- `Robust-Facility-Location` for facility and network placement under uncertain demand.
- `proof-gate-runner` for turning model sanity checks into reusable CI gates.

## References

- MIT 15.094 homework 3 (2021), Syria WFP food assistance.
- Bertsimas and Tsitsiklis, *Introduction to Linear Optimization*.
- Boyd and Vandenberghe, *Convex Optimization*.
- Bertsimas, Sim, and Zhang, *Robust Optimization*.

## Method update

[October method update: Separate the contract discount from the value of adaptation](docs/discount-versus-recourse.md).

## License

MIT.

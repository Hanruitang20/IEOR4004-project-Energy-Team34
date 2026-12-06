# Existing network only (no new investment)

Command, from the repository root:

```bash
python run_gurobi.py --no-investment --output-dir results/no_investment
```

`--no-investment` sets the budget to $0, so no municipal ports or curbside sites can be added. Everything else matches the recommended plan: the same projected demand (982,519.84 kWh/week, five-year horizon), 0.5-mile radius, capacities, equity weight (λ = 1) and evaluation. Only the existing public network serves demand.

Result: 462,736.64 kWh/week served, 47.10% of projected demand. The 1,121 high-shortage tracts receive 0% because, by definition, they have no existing public Level 2 capacity within 0.5 mile.

Solver note: this folder was produced on December 5, 2026 with the HiGHS solver (SciPy) through a gurobipy-compatible test harness, because Gurobi was not available in that environment; `summary.json` records this in its `solver` field. With every investment variable fixed at zero the model is a linear program, so its optimal value does not depend on the solver. Re-running the command above with Gurobi should give the same energy served.

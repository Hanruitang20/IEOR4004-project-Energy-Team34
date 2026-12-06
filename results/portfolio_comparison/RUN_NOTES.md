# Portfolio comparison for the final recommendation

This folder scores the candidate investment plans under identical inputs and evaluation, as requested for Milestone 6. The report recommends the **115-site plan**.

| Folder | Investment plan taken from | How that plan was found | Role in report |
| --- | --- | --- | --- |
| `portfolio_eval_cap115/` | `results/resident_curbside_15m_cap115/` | 115-site cap, 0.01% MIP gap | **Recommended plan** |
| `portfolio_eval_123/` | `results/sensitivity_resident/reference/` | 150-site cap, 0.01% gap, 600 s per stage (Gurobi 13.0.3) | Higher-service alternative; Section 6 reference |
| `portfolio_eval_115/` | `results/resident_curbside_15m_cap150/` | 150-site cap, 0.5% gap, 120 s per stage | Earlier draft run (Milestone 5), kept for the record |

Commands, from the repository root:

```bash
python run_gurobi.py --no-investment --output-dir results/no_investment
python run_gurobi.py --fixed-portfolio results/resident_curbside_15m_cap115 --output-dir results/portfolio_comparison/portfolio_eval_cap115
python run_gurobi.py --fixed-portfolio results/sensitivity_resident/reference --output-dir results/portfolio_comparison/portfolio_eval_123
python compare_portfolios.py
```

`--fixed-portfolio` fixes every investment decision to the plan in that folder and re-optimizes only the energy flows with the same demand, radius, capacities, costs and equity weight, so all plans are scored by the same exact flow optimization. `compare_portfolios.py` adds the existing-network baseline and writes `comparison_table.csv` and `comparison_table.md`.

| | Existing network only | Recommended 115-site plan | 123-site plan |
| --- | ---: | ---: | ---: |
| Investment | $0 | $11,987,331 | $12,754,897 |
| Energy served (kWh/week) | 462,736.64 | 664,652.94 | 665,451.43 |
| Citywide service rate | 47.10% | 67.65% | 67.73% |
| High-shortage tracts | 0.00% | 39.18% | 39.35% |

Trade-off: the 123-site plan costs $767,566 more and serves 798.49 kWh/week more (+0.081 percentage points citywide, +0.17 points in high-shortage tracts), about $961 per additional weekly kWh. The team recommends the 115-site plan for its lower cost; the 123-site plan is the most service the model finds within the $15M budget and remains the reference for the Section 6 sensitivity runs. Neither plan's sites have been checked for construction feasibility, so the lower cost does not imply easier construction.

The earlier 0.5%-gap plan (`portfolio_eval_115/`) also has 115 sites but serves less (664,583.76 kWh/week, 67.64%) for $11,974,897; it was superseded by the 115-cap run at the tighter tolerance.

Solver note: these evaluation folders were produced on December 5, 2026 with the HiGHS solver (SciPy) through a gurobipy-compatible test harness, because Gurobi was not available in that environment; see the `solver` field in each `summary.json`. With the investments fixed, each run is a linear program whose optimal value does not depend on the solver. The 123-site evaluation reproduces the Gurobi value recorded in `results/sensitivity_resident/reference/` (665,451.47 kWh/week) to within 0.04 kWh/week.

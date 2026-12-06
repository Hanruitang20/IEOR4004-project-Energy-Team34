# Recommended plan: 115-site curbside cap

This is the plan recommended in the final report. It uses the same inputs as the main model (`config/tract_resident_curbside_15m_cap150.json`: $15M budget, 0.5-mile radius, λ = 1, $100,000 per four-port curbside site) except that at most **115** new curbside sites may be built.

Command, from the repository root:

```bash
python run_gurobi.py --curbside-max-sites 115 --mip-gap 0.0001 --time-limit-seconds 600 --output-dir results/resident_curbside_15m_cap115
python make_report_figures.py results/resident_curbside_15m_cap115 --baseline results/no_investment
```

Result: 11 municipal facilities with 43 added ports ($487,331) and 115 curbside sites with 460 ports ($11,500,000); total $11,987,331, leaving $3,012,669 of the $15M budget. Energy served 664,652.94 of 982,519.84 kWh/week (67.65%); high-shortage tracts 39.18%. All feasibility checks pass. Section 5 figures and statistics are in `figures/`.

Why 115 sites: the team chose the lower-cost plan. Compared with the 123-site plan found with the standard 150-site cap (`results/sensitivity_resident/reference/`), it saves $767,566 and serves 798.49 kWh/week less (0.081 percentage points citywide, 0.17 points in high-shortage tracts). See `results/portfolio_comparison/`.

Solver note: a teammate first ran this case with Gurobi (0.01% gap, 600 s per stage) and obtained the same plan cost ($11,987,331), 43 municipal ports, 115 sites and 664,652.94 kWh/week; that run's output folder was not added to the repository. The files in this folder were produced on December 5, 2026 with the HiGHS solver (SciPy) through a gurobipy-compatible test harness, because Gurobi was not available in that environment; it used a 0.01% gap and a 1,500-second limit per stage (Stage 1 gap 0.0097%, Stage 2 gap 0.0069%, both OPTIMAL). The two runs agree on cost and on energy served to within 0.01 kWh/week. Because many plans lie within the tolerance, a Gurobi rerun may pick a few different curbside sites at the same cost.

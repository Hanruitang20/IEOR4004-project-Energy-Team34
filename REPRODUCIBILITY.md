# Reproducing the Results

This guide explains how to re-run our code and reproduce every number, table and figure in the final report, *Public Level 2 EV Charging Location Planning in New York City* (IEOR 4004, Team 34). It assumes no prior knowledge of the project. If you only want to see the recorded outputs without solving anything, skip to [Recorded outputs](#recorded-outputs).

Repository: <https://github.com/Hanruitang20/IEOR4004-project-Energy-Team34>

## What you will reproduce

| Report item | Command (Step) | Output file |
| --- | --- | --- |
| Model size in Sections 2–3 (2,285 demand tracts, 1,274 supply sites, 11,771 accessible pairs) | Step 5 | first line printed in the terminal |
| Section 4 solver table and recommended plan (67.65% served, $11,987,331 invested, 11 facilities + 115 curbside sites) | Step 5 | `outputs/recommended/summary.json` |
| Section 4 comparison: existing network only vs. the recommended 115-site plan and the 123-site plan | Step 6 | `results/portfolio_comparison/comparison_table.md` |
| Section 5 Figures (shortage groups, boroughs, map) and every number in the Section 4–5 text | Step 7 | `outputs/recommended/figures/` (three PNG files and `report_statistics.json`) |
| Section 6 sensitivity tables | Step 8 | `results/sensitivity_resident/sensitivity_comparison.csv` |
| Section 6 figures (budget, curbside cost, equity weight, radius) | Step 8 | `results/sensitivity_resident/figures/` |
| Comparison numbers quoted in the text (parking-only plan, tract-point candidates) | Step 9 | `outputs/parking_only_15m/`, `outputs/tract_point_candidates/` |

Expected time: data preparation plus one model run takes at most about 20 minutes, because each of the two optimization stages has a 600-second limit. The full sensitivity analysis (20 scenarios including radius) can take several hours in the worst case; most scenarios finish well before their limits.

## Step 1. Requirements

- **Python 3.11 or later.** (The pipeline and tests also run on 3.10.)
- **Gurobi 12 or 13 with a full license.** The model has thousands of variables, so the free pip license ("size-limited", 2,000 variables) **will not work**. Free academic licenses are available at <https://www.gurobi.com/academia/academic-program-and-licenses/>: use a *Named-User Academic* license on your own computer, or a *WLS Academic* license for Google Colab. Our recorded results used Gurobi 13.0.3.
- About 200 MB of disk space. All input data are in the repository, and no internet access is needed to run the model.

## Step 2. Get the code

```bash
git clone https://github.com/Hanruitang20/IEOR4004-project-Energy-Team34.git
cd IEOR4004-project-Energy-Team34
```

**Code version.** The report was produced from the version of the repository tagged `milestone6` (GitHub: **Releases → milestone6**). To use exactly that version, run `git checkout milestone6` after cloning, or download the ZIP from that release. Later commits may change the code or documentation.

Without git: on the GitHub page choose **Code → Download ZIP**, unzip it, and open a terminal in the unzipped folder. Every command below is run from this folder, the one that contains `run_gurobi.py`.

## Step 3. Create the Python environment

With Conda:

```bash
conda create -n ieor4004 python=3.11 pip
conda activate ieor4004
python -m pip install -r requirements.txt
```

Or with a virtual environment:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

`requirements.txt` installs pandas, numpy, openpyxl, geopy, gurobipy and matplotlib.

## Step 4. Check the license and the pipeline

```bash
python -c "import gurobipy as gp; print(gp.gurobi.version()); gp.Model().dispose()"
python -m unittest discover -s tests
```

The first command should print a version such as `(13, 0, 3)` without a license error. Put your `gurobi.lic` file in your home folder (or follow Gurobi's instructions); never copy it into the repository. The second command should end with `OK` (21 tests; one may be reported as skipped).

On macOS, if Python reports `invalid user locale`, put `LC_ALL=C` in front of each command.

## Step 5. Reproduce the recommended plan (Sections 4–5)

```bash
python run_gurobi.py --curbside-max-sites 115 --mip-gap 0.0001 --time-limit-seconds 600 --output-dir outputs/recommended
```

`run_gurobi.py` loads `config/tract_resident_curbside_15m_cap150.json`, which holds every assumption in Section 2 ($15M budget, 0.5-mile radius, λ = 1, $100,000 per four-port curbside site, and so on). The flags set the recommended plan's 115-site curbside cap (the configuration's default cap is 150) and the solver tolerance used in the report: a 0.01% MIP gap and 600 seconds per stage. The program prepares the data, then solves two stages: Stage 1 maximizes equity-weighted energy served, and Stage 2 minimizes cost while keeping Stage 1's value.

The terminal should end with values close to these:

| Quantity | Expected value |
| --- | --- |
| Prepared model | 2285 demand points, 1274 supply sites, 11771 accessible pairs |
| Solver status | OPTIMAL (both stages) |
| Selected municipal sites / added ports | 11 / 43 |
| Selected curbside sites / ports | 115 / 460 |
| Service rate | 67.65% (664,653 kWh/week of 982,520) |
| Investment cost | $11,987,331 (unused budget $3,012,669) |
| Sanity checks pass | True |

The output folder contains `summary.json` (totals, solver status and gaps), `sanity_checks.json` (budget, capacity, demand and distance checks), `municipal_candidate_solution.csv` and `curbside_candidate_solution.csv` (filter `selected = 1` for the plan), `demand_service_solution.csv` (served and unmet demand by tract) and `site_utilization.csv`.

**If your numbers differ slightly:** the problem has many near-optimal plans in which nearby curbside pins can be swapped. A different Gurobi version, operating system or thread count can return a different plan within the 0.01% tolerance. The service rate should agree to within about 0.01 percentage point; site counts and cost may differ by a few sites. Check that `all_checks_pass` is `true` in `sanity_checks.json`.

**The higher-service 123-site plan** (the Section 6 reference) comes from the same command without the cap flag: `python run_gurobi.py --mip-gap 0.0001 --time-limit-seconds 600 --output-dir outputs/plan_123`. Expected: 10 facilities with 41 ports, 123 curbside sites, 67.73% served, $12,754,897.

The faster default, `python run_gurobi.py` (150-site cap, 0.5% gap, 120 seconds per stage), finishes in a few minutes. Its recorded result is an earlier 115-site plan (67.64%, `results/resident_curbside_15m_cap150/`), useful only as a quick check.

## Step 6. Compare the plans with the existing network (Section 4)

```bash
python run_gurobi.py --no-investment --output-dir results/no_investment
python run_gurobi.py --fixed-portfolio results/sensitivity_resident/reference --output-dir results/portfolio_comparison/portfolio_eval_123
python run_gurobi.py --fixed-portfolio results/resident_curbside_15m_cap115 --output-dir results/portfolio_comparison/portfolio_eval_cap115
python compare_portfolios.py
```

- `--no-investment` sets the budget to $0, so only the existing public network serves demand. Demand year, radius, capacities and equity weight stay the same as in the recommended plan.
- `--fixed-portfolio` keeps the investment plan saved in an earlier output folder and re-optimizes only the energy flows. Both candidate plans are therefore scored in exactly the same way, even though they were found with different MIP-gap settings.
- `compare_portfolios.py` writes the Section 4 table to `results/portfolio_comparison/comparison_table.md` (and `.csv`).

Each of these runs takes seconds, because with the investments fixed the model is a linear program. Expected values:

| Metric | Existing network only | 115-site plan (recommended) | 123-site plan |
| --- | ---: | ---: | ---: |
| Installation investment | $0 | $11,987,331 | $12,754,897 |
| Energy served (kWh/week) | 462,736.64 | 664,652.94 | 665,451.43 |
| Citywide service rate | 47.10% | 67.65% | 67.73% |
| High-shortage tracts (1,121) | 0.00% | 39.18% | 39.35% |

The 123-site plan costs $767,566 more than the recommended plan and serves 798.49 kWh/week more (+0.081 percentage points citywide).

## Step 7. Reproduce the Section 5 figures and statistics

```bash
python make_report_figures.py outputs/recommended --baseline results/no_investment
```

`--baseline` adds grey "existing network only" bars beside the plan in Figures 1 and 2. This writes to `outputs/recommended/figures/`:

- `fig1_shortage_groups.png`: share of projected demand served in high-, partial- and low-shortage tracts (existing network 0.0%, 30.5%, 92.6%; recommended plan 39.2%, 32.7%, 96.0%)
- `fig2_boroughs.png`: share served by borough (Staten Island 9.5% to 25.5%; Manhattan 94.7% to 99.4%)
- `fig3_map.png`: map of the 11 selected municipal facilities and 115 curbside sites
- `report_statistics.json`: every number quoted in Sections 4–5, including curbside sites by borough, the share of unmet demand in high-shortage tracts (90%), and the 644 high-shortage tracts with no resident-suggested candidate within 0.5 mile (96% of that group's unmet demand)

Running `python make_report_figures.py --baseline results/no_investment` without a results folder draws the same figures from the recorded plan in `results/resident_curbside_15m_cap115/` (written to its `figures/` folder), without needing Gurobi.

## Step 8. Reproduce the sensitivity analysis (Section 6)

```bash
cp -r results/sensitivity_resident results/sensitivity_resident_recorded   # optional backup
python run_resident_sensitivity.py --include-radius
python plot_resident_sensitivity.py results/sensitivity_resident
```

`run_resident_sensitivity.py` re-solves the reference case and changes one input at a time, using the same 0.01% gap and 600 seconds per stage:

| Section | Parameter | Values tested (reference in bold) |
| --- | --- | --- |
| 6.2 | Budget | $3.75M, $7.5M, $10M, **$15M**, $20M |
| 6.3 | Curbside cost per four-port site | $50k, $75k, **$100k**, $125k, $150k |
| 6.4 | Projected demand | 80%, **100%**, 120%, 150% |
| 6.4 | Curbside capacity factor | 40%, **60%**, 80% |
| 6.5 | Equity weight λ | 0, **1**, 2, 5 |
| 6.6 | Service radius | 0.25, **0.5**, 0.75, 1.0 mile |

Each scenario gets its own folder (for example `results/sensitivity_resident/budget_10m/`) holding its `config.json` and full outputs. The combined table is `sensitivity_comparison.csv`, which gives service rate, investment, unused budget, sites and ports, high-shortage and other-tract service, and solver status for every scenario. The plotting script writes `fig3_budget.png`, `fig4_curbside_cost_ports.png`, `fig5_equity_weight.png` and `fig6_radius.png` to `figures/`; these are the Section 6 figures in report order. (The file names come from an earlier draft; their order matches the report.)

Useful options:

- `python run_resident_sensitivity.py --only budget` runs one group (`budget`, `curbside_cost`, `demand`, `capacity`, `equity`, `radius`).
- `python run_resident_sensitivity.py --summarize-only` rebuilds the comparison table from existing folders without solving.

Two notes from our recorded run: demand scenarios keep the reference shortage scores fixed, while radius scenarios recompute them; high-shortage service is always measured on the same 1,121 reference tracts. The $125,000/site scenario fails the strict post-solve capacity check by about 0.00002 kWh/week, a numerical tolerance issue that we report rather than hide.

## Step 9. Optional comparison runs quoted in the text

**Parking-only plan.** The report compares the plan with investing only in municipal parking:

```bash
python run_model.py --config config/tract_case.json --budget-usd 15000000 --output-dir outputs/parking_only_15m
```

Expected: 14 facilities, 55 ports, $601,935 invested, 490,981 kWh/week served (49.97%), and 5.14% of demand served in tracts with no existing charging within 0.5 mile. Installation limits at the 40 facilities, not the budget, stop further investment, so the result is the same at $3.75M (`results/tract_case/`).

**Tract-point curbside candidates (Limitations section).** To test how much the candidate list limits the plan, this run replaces the 487 resident-suggested pins with one synthetic curbside candidate at the representative point of each of the 1,121 tracts that have no existing charging within 0.5 mile, keeping the $15M budget and 150-site cap:

```bash
python run_model.py --config config/tract_point_curbside_15m_cap150.json --output-dir outputs/tract_point_candidates
```

Expected: about 87% of projected demand served (our check: 86.9%, 144 curbside sites, 14 municipal facilities, $14.97M). This is a what-if bound, not a plan, because tract points are not screened street locations. Unlike the main run, this one uses most of the budget, which shows that the resident candidate list, not the money, limits the main plan.

## Recorded outputs

All results used in the report are checked into the repository:

| Folder | Contents |
| --- | --- |
| `results/resident_curbside_15m_cap115/` | **Recommended plan** (Sections 4–5): 115-site cap, 0.01% gap; figures in `figures/` |
| `results/sensitivity_resident/reference/` | Higher-service 123-site plan and Section 6 reference, 0.01% gap, Gurobi 13.0.3 |
| `results/no_investment/` | Existing network only, no new investment (Section 4 baseline) |
| `results/portfolio_comparison/` | Both plans scored the same way, and the Section 4 comparison table |
| `results/sensitivity_resident/<scenario>/` and `sensitivity_comparison.csv` | Section 6 scenarios |
| `results/sensitivity_resident/RUN_NOTES.md` | Solver version, settings and numerical notes for Section 6 |
| `results/resident_curbside_15m_cap150/` | Earlier 0.5%-gap run (Milestone 5 draft), kept for the record (67.64%) |
| `results/tract_case/`, `results/base_case/` | Parking-only tract and ZIP baselines |

**Recorded results versus your fresh runs.** The folders above are the snapshot used in the report; the commands in Steps 5–9 write fresh results, either to `outputs/` (ignored by Git) or over the recorded folders named in the command. Copy a recorded folder first if you want to keep it. The recorded recommended-plan, no-investment and portfolio-comparison folders were solved with the open-source HiGHS solver, because Gurobi was unavailable when they were made (see each `RUN_NOTES.md` and the `solver` field in `summary.json`). The no-investment and comparison runs are linear programs, so Gurobi returns the same values; for the recommended plan, a teammate's Gurobi run gave the same cost and the same energy served to within 0.01 kWh/week.

## Input data

All inputs are in `data/`. No step downloads new data.

| File | What it is | Source |
| --- | --- | --- |
| `dmv_electric_zip_summary_2026.csv` | Registered electric vehicles by ZIP code | NYS DMV vehicle registrations (data.ny.gov) |
| `hud_zip_tract_crosswalk.csv` | ZIP-to-census-tract residential address ratios | HUD–USPS ZIP crosswalk, 2026 Q2 (rebuild with `download_hud_crosswalk.py`) |
| `nyc_public_operational_l2.csv` | Existing public Level 2 stations and port counts | AFDC / NYSERDA station inventory |
| `NYC_Municipal_Parking_Locations.xlsx`, `municipal_facilities_geocoded.csv` | 40 municipal facilities, spaces, hours and coordinates | NYC DOT municipal parking facilities |
| `resident_curbside_candidates_2026-11-18.csv` | 487 screened resident-suggested curbside pins | NYC DOT public feedback map; screening in `docs/RESIDENT_CURBSIDE_DATA.md` |
| `data/reference/` | Cost benchmarks (ICCT 2019), borough boundaries, raw snapshots | See `docs/COST_PARAMETERS.md` |

Every modeling assumption, with its source, is listed in `docs/INPUT_ASSUMPTIONS.md` and `docs/COST_PARAMETERS.md`. The mathematical model is described in `docs/RESIDENT_CURBSIDE_MODEL.md` and implemented in `src/optimization.py` (variables, constraints and both stages) and `src/data_preparation.py` (demand, capacities and accessible pairs).

## Running on Google Colab instead

Open `notebooks/Run_Current_Model.ipynb` in Colab and run the cells in order. It clones the repository, installs the packages and runs `run_gurobi.py`. Colab needs a **WLS Academic** license: add `GRB_WLSACCESSID`, `GRB_WLSSECRET` and `GRB_LICENSEID` as Colab Secrets (key icon in the left sidebar) and never paste them into a cell. To reproduce the report's run, add the flags from Step 5 to the `run_gurobi.py` cell.

## Troubleshooting

| Message | Fix |
| --- | --- |
| `Model too large for size-limited license` | You are using the free pip license; install a full academic license (Step 1). |
| `No Gurobi license found` | Check where `gurobi.lic` is, or set `GRB_LICENSE_FILE` to its path. |
| `ModuleNotFoundError: src` | Run commands from the repository root folder. |
| Results differ by a few sites | Expected; see the note in Step 5. Compare the service rate and `sanity_checks.json`. |
| Run stops at the time limit | Stage status will read `TIME_LIMIT`; the reported gap in `summary.json` shows how close it is. Re-run on a faster machine or with a longer `--time-limit-seconds`. |

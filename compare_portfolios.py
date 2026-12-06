"""Build the Section 4 results table: existing network vs. investment portfolios.

Usage (from the repository root):
    python compare_portfolios.py

Every column is read from a model output folder, and every folder must come
from the same inputs (demand, radius, capacities, costs, equity weight).  The
default compares:
    Existing network only          results/no_investment/
    Recommended 115-site plan      results/portfolio_comparison/portfolio_eval_cap115/
    Higher-service 123-site plan   results/portfolio_comparison/portfolio_eval_123/
The two plan folders fix the investment plans found with a 115-site cap
(results/resident_curbside_15m_cap115/) and with the standard 150-site cap
(results/sensitivity_resident/reference/), both at a 0.01% MIP gap, and
re-optimize only the energy flows, so both plans are scored the same way.
"High-shortage tracts" are the tracts with no existing public Level 2
capacity within the service radius (shortage score 1).  Other folders can be
passed as LABEL=FOLDER arguments; the first is the baseline.

Writes results/portfolio_comparison/comparison_table.csv and .md.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DEFAULT = [
    ("Existing network only", ROOT / "results" / "no_investment"),
    ("Recommended 115-site plan", ROOT / "results" / "portfolio_comparison" / "portfolio_eval_cap115"),
    ("Higher-service 123-site plan", ROOT / "results" / "portfolio_comparison" / "portfolio_eval_123"),
]
OUT = ROOT / "results" / "portfolio_comparison"


def plan_search(s: dict) -> dict[str, str]:
    """Solver settings and gaps of the run that chose the investment plan."""
    source = s.get("fixed_portfolio_dir")
    if not source:
        return {"Plan chosen by": "this run", "Plan search MIP-gap setting / gaps (Stage 1 / 2)": "n/a"}
    src = json.loads(((ROOT / source) if not Path(source).is_absolute() else Path(source)).joinpath("summary.json").read_text())
    cfg_file = ((ROOT / source) if not Path(source).is_absolute() else Path(source)) / "config.json"
    setting = src.get("solver_settings", {}).get("mip_gap")
    if setting is None and cfg_file.exists():
        setting = json.loads(cfg_file.read_text()).get("mip_gap")
    setting_txt = f"{setting:.2%}" if setting is not None else "see RUN_NOTES.md"
    return {
        "Plan chosen by": source,
        "Plan search MIP-gap setting / gaps (Stage 1 / 2)":
            f"{setting_txt} / {src['primary_mip_gap']:.4%} / {src['final_mip_gap']:.4%}",
    }


def metrics(folder: Path) -> dict[str, object]:
    s = json.loads((folder / "summary.json").read_text())
    d = pd.read_csv(folder / "demand_service_solution.csv")
    high = d["equity_shortage_score"] >= 1 - 1e-12
    checks = json.loads((folder / "sanity_checks.json").read_text())
    return {
        "Installation investment ($)": s["investment_cost_usd"],
        "Unused budget ($)": s["budget_slack_usd"],
        "Municipal facilities / added ports": f"{s['selected_municipal_sites']} / {s['additional_ports']}",
        "Curbside sites / ports": f"{s.get('selected_curbside_sites', 0)} / {s.get('curbside_ports', 0)}",
        "Energy served (kWh/week)": round(s["total_served_kwh"], 2),
        "Citywide service rate (%)": round(s["total_served_kwh"] / s["projected_demand_kwh"] * 100, 3),
        "High-shortage service rate (%)": round(
            d.loc[high, "served_kwh"].sum() / d.loc[high, "projected_demand_kwh"].sum() * 100, 3),
        "Other tracts service rate (%)": round(
            d.loc[~high, "served_kwh"].sum() / d.loc[~high, "projected_demand_kwh"].sum() * 100, 3),
        "Projected demand (kWh/week)": round(s["projected_demand_kwh"], 2),
        **plan_search(s),
        "Stage 1 / Stage 2 status": f"{s['primary_solver_status']} / {s['solver_status']}",
        "Stage 1 / Stage 2 MIP gap": f"{s['primary_mip_gap']:.2e} / {s['final_mip_gap']:.2e}",
        "All feasibility checks pass": checks["all_checks_pass"],
        "Solver": s.get("solver"),
        "Output folder": str(folder.relative_to(ROOT)) if folder.is_relative_to(ROOT) else str(folder),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("cases", nargs="*", help="LABEL=FOLDER; the first case is the baseline")
    args = parser.parse_args()
    cases = [(c.split("=", 1)[0], Path(c.split("=", 1)[1]).resolve()) for c in args.cases] or DEFAULT

    table = pd.DataFrame({label: metrics(folder) for label, folder in cases})
    demand = table.loc["Projected demand (kWh/week)"].astype(float)
    if demand.max() - demand.min() > 1e-6 * demand.max():
        raise ValueError("Cases use different projected demand; they cannot share one table")

    base = cases[0][0]
    for label, _ in cases[1:]:
        col = f"{label} vs {base}"
        table[col] = ""
        for row, unit in [("Installation investment ($)", ""), ("Energy served (kWh/week)", ""),
                          ("Citywide service rate (%)", " pts"), ("High-shortage service rate (%)", " pts"),
                          ("Other tracts service rate (%)", " pts")]:
            diff = float(table.at[row, label]) - float(table.at[row, base])
            table.at[row, col] = f"{diff:+,.3f}{unit}" if unit else f"{diff:+,.2f}"
    if len(cases) >= 3:
        a, b = cases[1][0], cases[2][0]
        extra_cost = float(table.at["Installation investment ($)", b]) - float(table.at["Installation investment ($)", a])
        extra_kwh = float(table.at["Energy served (kWh/week)", b]) - float(table.at["Energy served (kWh/week)", a])
        note = (f"{b} vs {a}: {extra_cost:+,.0f} $ for {extra_kwh:+,.2f} kWh/week "
                f"({extra_cost / extra_kwh:,.0f} $ per additional weekly kWh)" if extra_kwh else "")
    else:
        note = ""

    OUT.mkdir(parents=True, exist_ok=True)
    table.to_csv(OUT / "comparison_table.csv")
    lines = ["| Metric | " + " | ".join(table.columns) + " |", "|---" * (len(table.columns) + 1) + "|"]
    for row, values in table.iterrows():
        cells = [f"{v:,.2f}" if isinstance(v, float) else str(v) for v in values]
        lines.append(f"| {row} | " + " | ".join(cells) + " |")
    if note:
        lines += ["", note]
    (OUT / "comparison_table.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nWritten to {OUT}")


if __name__ == "__main__":
    main()

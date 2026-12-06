"""Run the IEOR 4004 Milestone 4 base-case model."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.data_preparation import prepare_model_data
from src.optimization import solve_with_gurobi, write_solution


def main() -> None:
    project_root = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config", type=Path, default=project_root / "config" / "base_case.json"
    )
    parser.add_argument(
        "--output-dir", type=Path, default=project_root / "results" / "base_case"
    )
    parser.add_argument("--budget-usd", type=float)
    parser.add_argument("--equity-lambda", type=float)
    parser.add_argument("--service-radius-miles", type=float)
    parser.add_argument("--annual-growth-rate", type=float)
    parser.add_argument("--planning-horizon-years", type=int)
    parser.add_argument("--mip-gap", type=float, help="relative MIP gap per stage, e.g. 0.0001")
    parser.add_argument("--time-limit-seconds", type=float, help="time limit per stage")
    parser.add_argument("--curbside-max-sites", type=int, help="maximum number of new curbside sites")
    parser.add_argument(
        "--fixed-portfolio", type=Path,
        help="output folder of an earlier run; its investment plan is fixed and only flows are optimized",
    )
    parser.add_argument(
        "--no-investment", action="store_true",
        help="existing network only: sets the budget to $0 so no ports or sites are added",
    )
    args = parser.parse_args()
    if args.no_investment and (args.budget_usd or args.fixed_portfolio):
        parser.error("--no-investment cannot be combined with --budget-usd or --fixed-portfolio")

    overrides = {
        key: value
        for key, value in {
            "equity_lambda": args.equity_lambda,
            "service_radius_miles": args.service_radius_miles,
            "annual_demand_growth_rate": args.annual_growth_rate,
            "planning_horizon_years": args.planning_horizon_years,
            "mip_gap": args.mip_gap,
            "time_limit_seconds": args.time_limit_seconds,
            "curbside_max_sites": args.curbside_max_sites,
            "fixed_portfolio_dir": str(args.fixed_portfolio.resolve()) if args.fixed_portfolio else None,
            "budget_usd": 0.0 if args.no_investment else args.budget_usd,
        }.items()
        if value is not None
    }
    data = prepare_model_data(project_root, args.config, overrides=overrides)
    print(
        f"Prepared {len(data.demand)} demand points, {len(data.sites)} supply sites, "
        f"and {len(data.accessible_pairs)} accessible pairs."
    )
    if len(data.excluded_candidates):
        print(f"Excluded {len(data.excluded_candidates)} municipal candidates after geocode checks.")
    solution = solve_with_gurobi(data)
    write_solution(solution, args.output_dir)
    print(f"Solver status: {solution.summary['solver_status']}")
    print(f"Selected municipal sites: {solution.summary['selected_municipal_sites']}")
    print(f"Additional municipal ports: {solution.summary['additional_ports']}")
    if solution.curbside is not None:
        print(f"Selected curbside sites: {solution.summary['selected_curbside_sites']}")
        print(f"Additional curbside ports: {solution.summary['curbside_ports']}")
        print(f"Service rate: {solution.summary['service_rate']:.2%}")
    print(f"Investment cost: ${solution.summary['investment_cost_usd']:,.0f}")
    print(f"Total served: {solution.summary['total_served_kwh']:,.0f} kWh/week")
    print(f"Sanity checks pass: {solution.sanity_checks['all_checks_pass']}")
    print(f"Results written to {args.output_dir}")


if __name__ == "__main__":
    main()

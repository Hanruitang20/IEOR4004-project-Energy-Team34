"""Draw the Section 5 report figures and print the Section 4-5 statistics.

Usage:
    python make_report_figures.py                                   # report reference run
    python make_report_figures.py results/resident_curbside_15m_cap150
    python make_report_figures.py outputs/current_model --out outputs/current_model/figures
    python make_report_figures.py --baseline results/no_investment   # adds existing-network bars

The default input is results/resident_curbside_15m_cap115/, the plan
recommended in the final report (115-site cap, 0.01% MIP gap). Figures are written to
<input>/figures/ unless --out is given:
    fig1_shortage_groups.png  share of demand served by baseline shortage group
    fig2_boroughs.png         share of demand served by borough
    fig3_map.png              selected municipal and curbside sites
With --baseline, Figures 1 and 2 show the existing network (no new investment)
beside the plan, so the improvement from investing can be read directly.
A JSON file report_statistics.json with every number quoted in Sections 4-5 is
written next to the figures and printed to the terminal.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent
DEFAULT_RESULTS = ROOT / "results" / "resident_curbside_15m_cap115"
BOROUGHS = ROOT / "data" / "reference" / "nyc_borough_boundaries_2026-11-18.geojson"
BORO_MAP = {"Bronx County": "Bronx", "Kings County": "Brooklyn", "New York County": "Manhattan",
            "Queens County": "Queens", "Richmond County": "Staten Island"}
BORO_ORDER = ["Bronx", "Brooklyn", "Manhattan", "Queens", "Staten Island"]
GROUP_ORDER = ["High shortage", "Partial shortage", "Low shortage"]
EARTH_RADIUS_MILES = 3958.7613


def rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT))
    except ValueError:
        return str(path)


def rate(df: pd.DataFrame) -> float:
    return float(df["served_kwh"].sum() / df["projected_demand_kwh"].sum() * 100)


def haversine_any_within(lat1, lon1, lat2, lon2, radius):
    """For each point 1, whether any point 2 lies within `radius` miles."""
    p1, l1 = np.radians(lat1)[:, None], np.radians(lon1)[:, None]
    p2, l2 = np.radians(lat2)[None, :], np.radians(lon2)[None, :]
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin((l2 - l1) / 2) ** 2
    return (2 * EARTH_RADIUS_MILES * np.arcsin(np.sqrt(a)) <= radius).any(axis=1)


def bar_chart(labels, values, color, path, size, baseline=None):
    fig, ax = plt.subplots(figsize=size)
    pos = np.arange(len(labels))
    if baseline is None:
        bars = [(pos, values, color, None)]
        width = 0.58
    else:
        width = 0.38
        bars = [(pos - width / 2 - 0.01, baseline, "#b9b8b3", "Existing network only"),
                (pos + width / 2 + 0.01, values, color, "With recommended plan")]
    for xs, vals, col, label in bars:
        ax.bar(xs, vals, width=width, color=col, label=label)
        for xi, v in zip(xs, vals):
            ax.text(xi, v + 1.2, f"{v:.1f}%", ha="center", va="bottom", fontsize=9.5 if baseline else 10.5)
    ax.set_xticks(pos)
    ax.set_xticklabels(labels)
    if baseline is not None:
        ax.legend(frameon=False, fontsize=9, loc="upper left", ncol=2, bbox_to_anchor=(0, 1.13))
    ax.set_ylim(0, 108)
    ax.set_yticks(range(0, 101, 20))
    ax.set_ylabel("Projected weekly demand served (%)")
    ax.yaxis.grid(True, color="#eeeeee")
    ax.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def draw_map(geo, high, curb, muni, budget_m, path):
    fig, ax = plt.subplots(figsize=(8.6, 7.6))
    for feature in geo["features"]:
        geom = feature["geometry"]
        polygons = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        for poly in polygons:
            ring = np.array(poly[0])
            ax.fill(ring[:, 0], ring[:, 1], facecolor="#f2f2ef", edgecolor="#999999",
                    linewidth=0.6, zorder=1)
    label_pos = {"Bronx": (-73.865, 40.862), "Manhattan": (-73.98, 40.782),
                 "Queens": (-73.80, 40.731), "Brooklyn": (-73.95, 40.640),
                 "Staten Island": (-74.17, 40.582)}
    for name, (x, y) in label_pos.items():
        ax.text(x, y, name, fontsize=10, fontweight="bold", color="#555555", ha="center", zorder=5,
                bbox=dict(facecolor="white", edgecolor="none", alpha=0.6, pad=1))
    ax.scatter(high.longitude, high.latitude, s=5, color="#e3c07a", alpha=0.6, zorder=2,
               label=f"High-shortage tract representative point ({len(high):,})")
    ax.scatter(curb.longitude, curb.latitude, s=16, color="#3a78b5", edgecolor="white",
               linewidth=0.3, zorder=3, label=f"Selected curbside site ({len(curb)})")
    ax.scatter(muni.longitude, muni.latitude, s=70, marker="^", color="#d6493a", edgecolor="white",
               linewidth=0.5, zorder=4, label=f"Selected municipal facility ({len(muni)})")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_aspect(1 / np.cos(np.radians(40.7)))
    ax.grid(color="#eeeeee", linewidth=0.6)
    ax.set_axisbelow(True)
    handles, labels = ax.get_legend_handles_labels()
    ax.legend(handles[::-1], labels[::-1], loc="lower left", fontsize=9.5, frameon=True)
    ax.set_title(f"Selected charging locations under the ${budget_m:g} million plan",
                 fontweight="bold", fontsize=13)
    fig.text(0.1, 0.012, "Curbside markers are screened resident-suggested locations, not verified "
             "construction sites.\nBorough outlines: NYC borough GeoJSON.", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path, facecolor="white")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", nargs="?", type=Path, default=DEFAULT_RESULTS)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--baseline", type=Path, help="output folder of the no-investment run")
    args = parser.parse_args()
    res = args.results
    out = args.out or res / "figures"
    out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "figure.dpi": 200})

    summary = json.loads((res / "summary.json").read_text())
    d = pd.read_csv(res / "demand_service_solution.csv")
    municipal = pd.read_csv(res / "municipal_candidate_solution.csv")
    curbside = pd.read_csv(res / "curbside_candidate_solution.csv")
    muni = municipal.loc[municipal["selected"].astype(int).eq(1)]
    curb = curbside.loc[curbside["selected"].astype(int).eq(1)]

    g = d["equity_shortage_score"]
    d["group"] = np.where(g >= 1 - 1e-12, "High shortage",
                          np.where(g > 1e-12, "Partial shortage", "Low shortage"))
    d["borough"] = d["county_name"].map(BORO_MAP)
    unmet = d["projected_demand_kwh"] - d["served_kwh"]
    high_mask = d["group"].eq("High shortage")

    group_rates = [rate(d[d["group"].eq(k)]) for k in GROUP_ORDER]
    boro_rates = [rate(d[d["borough"].eq(b)]) for b in BORO_ORDER]
    base_groups = base_boros = None
    if args.baseline:
        b = pd.read_csv(args.baseline / "demand_service_solution.csv").set_index("demand_id")
        if not b.index.equals(d.set_index("demand_id").index):
            raise ValueError("Baseline and plan use different demand points")
        b["group"] = d.set_index("demand_id")["group"]   # same reference shortage groups
        b["borough"] = b["county_name"].map(BORO_MAP)
        base_groups = [rate(b[b["group"].eq(k)]) for k in GROUP_ORDER]
        base_boros = [rate(b[b["borough"].eq(x)]) for x in BORO_ORDER]
    bar_chart(GROUP_ORDER, group_rates, "#cf7142", out / "fig1_shortage_groups.png", (6.7, 3.3), base_groups)
    bar_chart(BORO_ORDER, boro_rates, "#4575b4", out / "fig2_boroughs.png", (8.0, 3.3), base_boros)
    draw_map(json.loads(BOROUGHS.read_text()), d[high_mask], curb, muni,
             summary["budget_usd"] / 1e6, out / "fig3_map.png")

    radius = summary.get("service_radius_miles")
    if radius is None and (res / "config.json").exists():
        radius = json.loads((res / "config.json").read_text()).get("service_radius_miles")
    radius = float(radius if radius is not None else 0.5)
    has_candidate = haversine_any_within(d["latitude"].values, d["longitude"].values,
                                         curbside["latitude"].values, curbside["longitude"].values, radius)
    no_capacity = d["accessible_existing_supply_kwh"].le(1e-9)
    curb_cost = float(curb["investment_cost_usd"].sum())
    stats = {
        "results_folder": rel(res),
        "solver": summary.get("solver"),
        "stage1_status_gap": [summary.get("primary_solver_status"), summary.get("primary_mip_gap")],
        "stage2_status_gap": [summary.get("solver_status"), summary.get("final_mip_gap")],
        "service_rate_pct": round(summary["total_served_kwh"] / summary["projected_demand_kwh"] * 100, 2),
        "served_kwh_per_week": round(summary["total_served_kwh"], 2),
        "projected_demand_kwh_per_week": round(summary["projected_demand_kwh"], 2),
        "investment_usd": summary["investment_cost_usd"],
        "municipal_investment_usd": summary["investment_cost_usd"] - curb_cost,
        "curbside_investment_usd": curb_cost,
        "unused_budget_usd": summary["budget_slack_usd"],
        "municipal_sites": int(len(muni)),
        "municipal_added_ports": int(muni["additional_ports"].sum()),
        "curbside_sites": int(len(curb)),
        "curbside_ports": int(curb["additional_ports"].sum()) if "additional_ports" in curb else None,
        "curbside_sites_by_borough": curb["county_name"].map(BORO_MAP).value_counts().to_dict(),
        "service_rate_by_shortage_group_pct": {k: round(v, 2) for k, v in zip(GROUP_ORDER, group_rates)},
        "tracts_by_shortage_group": d["group"].value_counts().to_dict(),
        "service_rate_by_borough_pct": {k: round(v, 2) for k, v in zip(BORO_ORDER, boro_rates)},
        "high_shortage_share_of_unmet_pct": round(unmet[high_mask].sum() / unmet.sum() * 100, 2),
        "no_existing_capacity_tracts": int(no_capacity.sum()),
        "no_existing_capacity_service_rate_pct": round(rate(d[no_capacity]), 2),
        "high_shortage_tracts_without_candidate": int((high_mask & ~has_candidate).sum()),
        "their_share_of_high_shortage_unmet_pct": round(
            unmet[high_mask & ~has_candidate].sum() / unmet[high_mask].sum() * 100, 2),
    }
    if args.baseline:
        bs = json.loads((args.baseline / "summary.json").read_text())
        stats["existing_network_only"] = {
            "results_folder": rel(args.baseline),
            "service_rate_pct": round(bs["total_served_kwh"] / bs["projected_demand_kwh"] * 100, 2),
            "served_kwh_per_week": round(bs["total_served_kwh"], 2),
            "service_rate_by_shortage_group_pct": {k: round(v, 2) for k, v in zip(GROUP_ORDER, base_groups)},
            "service_rate_by_borough_pct": {k: round(v, 2) for k, v in zip(BORO_ORDER, base_boros)},
        }
    (out / "report_statistics.json").write_text(json.dumps(stats, indent=2, default=str))
    print(json.dumps(stats, indent=2, default=str))
    print(f"Figures and statistics written to {rel(out)}")


if __name__ == "__main__":
    main()

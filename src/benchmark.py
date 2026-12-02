"""SQL-driven BRSR ESG benchmarking analytics and chart generation."""

from __future__ import annotations

from pathlib import Path
import sqlite3
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def run_benchmark_sql(db_path: Path, sql_path: Path) -> pd.DataFrame:
    sql_text = sql_path.read_text(encoding="utf-8")
    conn = sqlite3.connect(db_path)
    try:
        return pd.read_sql_query(sql_text, conn)
    finally:
        conn.close()


def build_sector_summary(benchmark_df: pd.DataFrame) -> pd.DataFrame:
    summary = (
        benchmark_df.groupby("sector", as_index=False)
        .agg(
            companies=("ticker", "count"),
            total_revenue_cr=("revenue_inr_cr", "sum"),
            total_ghg_mtco2e=("total_ghg_tco2e", lambda s: round(s.sum() / 1e6, 3)),
            avg_emissions_intensity=("emissions_intensity_tco2e_per_cr", "mean"),
            avg_yoy_intensity_reduction_pct=("yoy_intensity_reduction_pct", "mean"),
            avg_waste_recycled_pct=("waste_recycled_pct", "mean"),
            avg_composite_score=("composite_esg_score", "mean"),
        )
        .sort_values("avg_emissions_intensity", ascending=False)
    )
    numeric_cols = [
        "avg_emissions_intensity",
        "avg_yoy_intensity_reduction_pct",
        "avg_waste_recycled_pct",
        "avg_composite_score",
    ]
    summary[numeric_cols] = summary[numeric_cols].round(2)
    return summary


def plot_benchmark_chart(benchmark_df: pd.DataFrame, output_path: Path) -> Path:
    """Export 2-panel benchmark figure: log-scale emissions intensity and decarbonization vs circularity."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    ordered = benchmark_df.sort_values("emissions_intensity_tco2e_per_cr", ascending=True)

    sectors = sorted(benchmark_df["sector"].unique())
    palette = plt.cm.tab10(np.linspace(0, 0.85, len(sectors)))
    color_map = dict(zip(sectors, palette))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), dpi=150)

    bars = ax1.barh(
        ordered["ticker"],
        ordered["emissions_intensity_tco2e_per_cr"],
        color=[color_map[s] for s in ordered["sector"]],
        edgecolor="#222222",
        linewidth=0.5,
    )
    ax1.set_xscale("log")
    ax1.set_xlabel("Scope 1+2 Intensity (tCO2e / INR Crore, log scale)", fontsize=9.5)
    ax1.set_title("FY2024-25 Carbon Intensity by Issuer", fontsize=11, fontweight="bold")
    ax1.grid(axis="x", linestyle="--", alpha=0.45)
    for bar, val in zip(bars, ordered["emissions_intensity_tco2e_per_cr"]):
        ax1.text(val * 1.08, bar.get_y() + bar.get_height() / 2, f"{val:,.1f}", va="center", fontsize=8)
    ax1.set_xlim(right=ordered["emissions_intensity_tco2e_per_cr"].max() * 2.2)

    for sector in sectors:
        sub = benchmark_df[benchmark_df["sector"] == sector]
        ax2.scatter(
            sub["yoy_intensity_reduction_pct"],
            sub["waste_recycled_pct"],
            s=110,
            color=color_map[sector],
            label=sector,
            edgecolors="#1f1f1f",
            linewidth=0.7,
        )
        for _, row in sub.iterrows():
            ax2.annotate(
                row["ticker"],
                (row["yoy_intensity_reduction_pct"], row["waste_recycled_pct"]),
                xytext=(4, 4),
                textcoords="offset points",
                fontsize=7.8,
            )

    ax2.set_xlabel("YoY Emissions Intensity Reduction (%)", fontsize=9.5)
    ax2.set_ylabel("Waste Recycled Share (%)", fontsize=9.5)
    ax2.set_title("Decarbonization Pace vs. Waste Circularity", fontsize=11, fontweight="bold")
    ax2.grid(True, linestyle="--", alpha=0.45)
    ax2.legend(title="Sector", fontsize=8, title_fontsize=8.5, loc="lower right")

    fig.suptitle("SEBI BRSR Core Nifty-Peer ESG Benchmark (FY2024-25)", fontsize=12.5, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(output_path)
    plt.close(fig)
    return output_path

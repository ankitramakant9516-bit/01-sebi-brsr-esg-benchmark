"""End-to-end CLI runner: generate sample BRSR PDFs -> parse to SQLite -> run SQL benchmark."""

from __future__ import annotations

from pathlib import Path
from src.sample_brsr_pdfs import generate_all_sample_pdfs
from src.parser import ingest_pdfs_to_sqlite
from src.benchmark import run_benchmark_sql, build_sector_summary, plot_benchmark_chart


def run_pipeline(base_dir: Path | None = None) -> dict[str, object]:
    root = base_dir or Path(__file__).resolve().parent
    pdf_dir = root / "data" / "sample_pdfs"
    db_path = root / "data" / "brsr.db"
    sql_path = root / "sql" / "esg_benchmarks.sql"
    outputs_dir = root / "outputs"
    outputs_dir.mkdir(parents=True, exist_ok=True)

    pdfs = generate_all_sample_pdfs(pdf_dir)
    parsed_df = ingest_pdfs_to_sqlite(pdf_dir, db_path)
    parsed_df.to_csv(root / "data" / "brsr_parsed.csv", index=False)

    benchmark_df = run_benchmark_sql(db_path, sql_path)
    sector_df = build_sector_summary(benchmark_df)

    benchmark_csv = outputs_dir / "esg_benchmark_summary.csv"
    sector_csv = outputs_dir / "sector_summary.csv"
    chart_png = outputs_dir / "brsr_sector_benchmark.png"

    benchmark_df.to_csv(benchmark_csv, index=False)
    sector_df.to_csv(sector_csv, index=False)
    plot_benchmark_chart(benchmark_df, chart_png)

    return {
        "pdf_count": len(pdfs),
        "parsed_rows": len(parsed_df),
        "benchmark_df": benchmark_df,
        "sector_df": sector_df,
        "benchmark_csv": benchmark_csv,
        "sector_csv": sector_csv,
        "chart_png": chart_png,
    }


def main() -> None:
    res = run_pipeline()
    bdf = res["benchmark_df"]
    sdf = res["sector_df"]

    total_ghg_mt = bdf["total_ghg_tco2e"].sum() / 1e6
    total_rev_cr = bdf["revenue_inr_cr"].sum()
    weighted_intensity = bdf["total_ghg_tco2e"].sum() / total_rev_cr
    top_issuer = bdf.sort_values("overall_esg_rank").iloc[0]

    print(f"PDFs parsed: {res['pdf_count']} ({res['parsed_rows']} annual issuer records in data/brsr.db)")
    print(f"FY2024-25 Universe Scope 1+2 GHG: {total_ghg_mt:.2f} MtCO2e across INR {total_rev_cr:,.0f} Cr revenue")
    print(f"Revenue-weighted Carbon Intensity: {weighted_intensity:.2f} tCO2e / INR Cr")
    print(f"Mean YoY Intensity Reduction: {bdf['yoy_intensity_reduction_pct'].mean():.2f}% | Mean Waste Recycled: {bdf['waste_recycled_pct'].mean():.2f}%")
    print(f"Top Composite ESG Issuer: {top_issuer['company_name']} ({top_issuer['ticker']}) - Score {top_issuer['composite_esg_score']:.1f}")
    print("\n--- Sector Summary (FY2024-25) ---")
    print(sdf.to_string(index=False))
    print("\n--- Issuer Leaderboard (FY2024-25) ---")
    cols = [
        "overall_esg_rank",
        "ticker",
        "sector",
        "sector_carbon_rank",
        "emissions_intensity_tco2e_per_cr",
        "yoy_intensity_reduction_pct",
        "waste_recycled_pct",
        "composite_esg_score",
    ]
    print(bdf.sort_values("overall_esg_rank")[cols].to_string(index=False))


if __name__ == "__main__":
    main()

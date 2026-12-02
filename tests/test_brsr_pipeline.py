"""Verification suite for SEBI BRSR PDF generation, PyMuPDF parsing, and SQL benchmarking."""

from __future__ import annotations

from pathlib import Path
import pytest

from src.sample_brsr_pdfs import BENCHMARK_COMPANIES, generate_all_sample_pdfs
from src.parser import ingest_pdfs_to_sqlite, parse_brsr_pdf, parse_brsr_pdf_bytes
from src.benchmark import run_benchmark_sql, build_sector_summary


ROOT = Path(__file__).resolve().parent.parent
SQL_PATH = ROOT / "sql" / "esg_benchmarks.sql"


def test_pdf_generation_and_exact_extraction(tmp_path: Path) -> None:
    pdfs = generate_all_sample_pdfs(tmp_path / "pdfs")
    assert len(pdfs) == 12

    target = BENCHMARK_COMPANIES[0]
    parsed = parse_brsr_pdf(tmp_path / "pdfs" / f"{target.ticker}_BRSR_FY2024_25.pdf")
    assert len(parsed) == 2

    fy25 = next(r for r in parsed if r["fiscal_year"] == "FY2024-25")
    fy24 = next(r for r in parsed if r["fiscal_year"] == "FY2023-24")

    assert fy25["ticker"] == target.ticker
    assert fy25["sector"] == target.sector
    assert fy25["revenue_inr_cr"] == pytest.approx(target.fy25_revenue_cr, rel=1e-4)
    assert fy25["scope1_tco2e"] == pytest.approx(target.fy25_scope1_tco2e, rel=1e-4)
    assert fy25["scope2_tco2e"] == pytest.approx(target.fy25_scope2_tco2e, rel=1e-4)
    assert fy24["scope1_tco2e"] == pytest.approx(target.fy24_scope1_tco2e, rel=1e-4)


def test_bytes_parser_matches_file_parser(tmp_path: Path) -> None:
    pdfs = generate_all_sample_pdfs(tmp_path / "pdfs")
    sample_pdf = pdfs[3]
    from_file = parse_brsr_pdf(sample_pdf)
    from_bytes = parse_brsr_pdf_bytes(sample_pdf.read_bytes(), sample_pdf.name)
    assert from_file == from_bytes


def test_sqlite_ingestion_and_sql_window_ranks(tmp_path: Path) -> None:
    pdf_dir = tmp_path / "pdfs"
    db_path = tmp_path / "brsr.db"
    generate_all_sample_pdfs(pdf_dir)

    # Re-ingest twice to verify UNIQUE(ticker, fiscal_year) upsert idempotency.
    ingest_pdfs_to_sqlite(pdf_dir, db_path)
    df_ingested = ingest_pdfs_to_sqlite(pdf_dir, db_path)
    assert len(df_ingested) == 24

    bench = run_benchmark_sql(db_path, SQL_PATH)
    assert len(bench) == 12
    assert bench["sector"].nunique() == 6

    # Within every sector, rank 1 must correspond to the minimum emissions intensity.
    for _, grp in bench.groupby("sector"):
        rank1 = grp[grp["sector_carbon_rank"] == 1].iloc[0]
        assert rank1["emissions_intensity_tco2e_per_cr"] == grp["emissions_intensity_tco2e_per_cr"].min()

    # Verify YoY reduction formula against ground truth for Bengaluru Digital Systems.
    blr = next(c for c in BENCHMARK_COMPANIES if c.ticker == "BLRDIGIT")
    expected_yoy_ghg = (
        ((blr.fy24_scope1_tco2e + blr.fy24_scope2_tco2e) - (blr.fy25_scope1_tco2e + blr.fy25_scope2_tco2e))
        / (blr.fy24_scope1_tco2e + blr.fy24_scope2_tco2e)
        * 100.0
    )
    row = bench[bench["ticker"] == "BLRDIGIT"].iloc[0]
    assert row["yoy_ghg_reduction_pct"] == pytest.approx(expected_yoy_ghg, abs=0.05)

    sector_summary = build_sector_summary(bench)
    assert len(sector_summary) == 6
    assert sector_summary["total_ghg_mtco2e"].sum() > 150.0

"""Streamlit Cloud dashboard for SEBI BRSR Core PDF extraction and peer benchmarking."""

from __future__ import annotations

from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

from main import run_pipeline
from src.benchmark import build_sector_summary, run_benchmark_sql
from src.parser import parse_brsr_pdf_bytes


ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "brsr.db"
SQL_PATH = ROOT / "sql" / "esg_benchmarks.sql"


@st.cache_data(show_spinner=False)
def load_benchmark_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    if not DB_PATH.exists():
        run_pipeline(ROOT)
    bdf = run_benchmark_sql(DB_PATH, SQL_PATH)
    sdf = build_sector_summary(bdf)
    return bdf, sdf


def main() -> None:
    st.set_page_config(page_title="SEBI BRSR Core ESG Benchmark", layout="wide")
    st.title("SEBI BRSR Core PDF Parser & Nifty-Peer ESG Benchmark")
    st.caption(
        "Automated PyMuPDF extraction of SEBI BRSR Core disclosures into SQLite with CTE/window-function peer benchmarking."
    )

    benchmark_df, sector_df = load_benchmark_data()

    st.sidebar.header("Benchmark Controls")
    sectors = sorted(benchmark_df["sector"].unique())
    selected_sectors = st.sidebar.multiselect("Filter Sectors", sectors, default=sectors)
    uploaded_pdf = st.sidebar.file_uploader("Upload BRSR Core PDF", type=["pdf"])

    filtered = benchmark_df[benchmark_df["sector"].isin(selected_sectors)].copy()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Issuers Tracked", f"{len(filtered)}")
    c2.metric("Total Scope 1+2 GHG", f"{filtered['total_ghg_tco2e'].sum() / 1e6:.2f} MtCO2e")
    c3.metric("Mean YoY Intensity Cut", f"{filtered['yoy_intensity_reduction_pct'].mean():.2f}%")
    c4.metric("Mean Waste Recycled", f"{filtered['waste_recycled_pct'].mean():.2f}%")

    tab_board, tab_charts, tab_upload = st.tabs(
        ["Peer Leaderboard", "Carbon & Circularity Analytics", "Upload & Parse BRSR PDF"]
    )

    with tab_board:
        st.subheader("FY2024-25 Issuer Benchmark (SQL Window-Function Rankings)")
        display_cols = [
            "overall_esg_rank",
            "company_name",
            "ticker",
            "sector",
            "sector_carbon_rank",
            "revenue_inr_cr",
            "total_ghg_tco2e",
            "emissions_intensity_tco2e_per_cr",
            "vs_sector_avg_pct",
            "yoy_intensity_reduction_pct",
            "waste_recycled_pct",
            "composite_esg_score",
        ]
        st.dataframe(
            filtered.sort_values("overall_esg_rank")[display_cols],
            use_container_width=True,
            hide_index=True,
        )
        st.subheader("Sector Rollup")
        st.dataframe(
            sector_df[sector_df["sector"].isin(selected_sectors)],
            use_container_width=True,
            hide_index=True,
        )

    with tab_charts:
        col_left, col_right = st.columns(2)
        with col_left:
            fig_bar = px.bar(
                filtered.sort_values("emissions_intensity_tco2e_per_cr", ascending=True),
                x="emissions_intensity_tco2e_per_cr",
                y="ticker",
                color="sector",
                orientation="h",
                log_x=True,
                hover_data=["company_name", "sector_carbon_rank", "vs_sector_avg_pct"],
                labels={
                    "emissions_intensity_tco2e_per_cr": "Scope 1+2 Intensity (tCO2e / INR Cr, log)",
                    "ticker": "Issuer",
                },
                title="Carbon Intensity Across Peer Universe",
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        with col_right:
            fig_scatter = px.scatter(
                filtered,
                x="yoy_intensity_reduction_pct",
                y="waste_recycled_pct",
                size="revenue_inr_cr",
                color="sector",
                text="ticker",
                hover_data=["company_name", "composite_esg_score"],
                labels={
                    "yoy_intensity_reduction_pct": "YoY Intensity Reduction (%)",
                    "waste_recycled_pct": "Waste Recycled (%)",
                },
                title="Decarbonization Momentum vs. Waste Circularity",
            )
            fig_scatter.update_traces(textposition="top center")
            st.plotly_chart(fig_scatter, use_container_width=True)

    with tab_upload:
        st.subheader("Live BRSR Core PDF Extractor")
        if uploaded_pdf is None:
            st.info(
                "Upload any generated sample PDF from `data/sample_pdfs/` or a custom BRSR Core PDF via the sidebar."
            )
        else:
            extracted_rows = parse_brsr_pdf_bytes(uploaded_pdf.read(), uploaded_pdf.name)
            extracted_df = pd.DataFrame(extracted_rows)
            st.dataframe(extracted_df, use_container_width=True, hide_index=True)

            latest = extracted_df[extracted_df["fiscal_year"] == "FY2024-25"].iloc[0]
            if pd.notna(latest["revenue_inr_cr"]) and pd.notna(latest["scope1_tco2e"]) and pd.notna(latest["scope2_tco2e"]):
                custom_intensity = (latest["scope1_tco2e"] + latest["scope2_tco2e"]) / latest["revenue_inr_cr"]
                sector_peers = benchmark_df[benchmark_df["sector"] == latest["sector"]]
                if not sector_peers.empty:
                    peer_avg = sector_peers["emissions_intensity_tco2e_per_cr"].mean()
                    delta_pct = ((peer_avg - custom_intensity) / peer_avg) * 100.0
                    st.metric(
                        f"Extracted Intensity vs. {latest['sector']} Sector Mean ({peer_avg:.2f} tCO2e/Cr)",
                        f"{custom_intensity:.2f} tCO2e / INR Cr",
                        delta=f"{delta_pct:+.2f}% better than sector average",
                    )


if __name__ == "__main__":
    main()

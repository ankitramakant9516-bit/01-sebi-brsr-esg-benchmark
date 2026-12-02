# SEBI BRSR Core PDF Parser & Nifty-Peer ESG Benchmark

Automated extraction and SQL peer-benchmarking pipeline for Indian Business Responsibility and Sustainability Report (BRSR Core) disclosures aligned with SEBI Circular `SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122`.

## Engineering Scope

- **Structured PDF Generation & Parsing**: `src/sample_brsr_pdfs.py` synthesizes 12 structured BRSR Core Annex-I PDF filings spanning six NSE-heavy sectors (Steel, Cement, Power, Chemicals, Auto, IT) with comparative FY2023-24 and FY2024-25 metrics. `src/parser.py` extracts turnover, Scope 1 & Scope 2 GHG emissions, total energy, water consumption, and waste recycling via `pymupdf` (`fitz`) and compiled regex rules, upserting normalized annual rows into SQLite (`data/brsr.db`).
- **Analytical SQL Benchmarking**: `sql/esg_benchmarks.sql` uses multi-stage CTEs and SQLite window functions (`LAG()`, `RANK() OVER (PARTITION BY sector ...)`, `AVG() OVER (PARTITION BY sector)`, and `PERCENT_RANK()`) to compute revenue-normalized carbon intensity (`tCO2e / INR Cr`), YoY emissions and intensity reduction, sector-relative spreads, and a composite ESG efficiency score (45% carbon percentile + 30% YoY decarbonization percentile + 25% waste circularity).
- **Interactive Dashboard**: `app.py` (Streamlit + Plotly) provides interactive sector filtering, peer ranking inspection, and live upload-and-benchmark support for custom BRSR Core PDFs.

## Data Transparency

The 12 issuer PDFs under `data/sample_pdfs/` are **synthetic benchmark disclosures** using non-real corporate names (`BHARATSTL`, `VINDHYACEM`, `INDPOWER`, etc.). Sector revenue scales, Scope 1+2 emission intensities (`tCO2e / INR Crore`), energy intensities, and circularity ratios are calibrated to published FY2023-24/FY2024-25 Nifty-100 BRSR sector norms and CEA CO2 Baseline Database grid emission factors.

## Computed Benchmark Results (`python main.py`)

Running `python main.py` parses all 12 PDFs (24 annual records) into `data/brsr.db` and exports `outputs/esg_benchmark_summary.csv`, `outputs/sector_summary.csv`, and `outputs/brsr_sector_benchmark.png`.

- **FY2024-25 Universe Scope 1+2 GHG**: `182.74 MtCO2e` across `INR 615,900 Cr` combined revenue
- **Revenue-Weighted Carbon Intensity**: `296.70 tCO2e / INR Cr`
- **Mean YoY Intensity Reduction**: `15.91%` | **Mean Waste Recycled**: `92.71%`
- **Top Composite ESG Issuer**: `Bengaluru Digital Systems Ltd (BLRDIGIT)` — Composite Score `98.9` (`1.95 tCO2e / INR Cr`, `25.85%` YoY intensity cut, `95.5%` waste recycled)

### Sector Rollup (FY2024-25)

| Sector | Issuers | Total Revenue (INR Cr) | Scope 1+2 GHG (MtCO2e) | Avg Carbon Intensity (tCO2e/Cr) | Avg YoY Intensity Cut (%) | Avg Waste Recycled (%) | Avg Composite Score |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Power | 2 | 103,000.0 | 71.980 | 653.46 | 13.54 | 91.00 | 41.85 |
| Cement | 2 | 76,850.0 | 45.540 | 576.96 | 10.91 | 96.75 | 37.20 |
| Steel | 2 | 132,000.0 | 57.680 | 421.93 | 10.52 | 94.50 | 45.45 |
| Chemicals | 2 | 42,650.0 | 5.760 | 130.88 | 17.17 | 88.50 | 66.45 |
| Auto | 2 | 119,900.0 | 1.445 | 12.72 | 19.07 | 92.25 | 78.30 |
| IT | 2 | 141,500.0 | 0.334 | 2.56 | 24.28 | 93.25 | 94.90 |

### Repository Structure

```text
01-sebi-brsr-esg-benchmark/
|-- data/
|   |-- sample_pdfs/            # 12 reproducible BRSR Core disclosure PDFs
|   |-- brsr.db                 # SQLite analytical database (24 issuer-year rows)
|   `-- brsr_parsed.csv         # Flat parsed disclosure export
|-- sql/
|   `-- esg_benchmarks.sql      # CTE + window-function peer benchmarking query
|-- src/
|   |-- sample_brsr_pdfs.py     # PyMuPDF synthetic BRSR Core generator
|   |-- parser.py               # PDF text extractor, regex parser & SQLite loader
|   `-- benchmark.py            # SQL execution, sector aggregation & chart export
|-- outputs/
|   |-- esg_benchmark_summary.csv
|   |-- sector_summary.csv
|   `-- brsr_sector_benchmark.png
|-- tests/
|   `-- test_brsr_pipeline.py
|-- main.py                     # Headless CLI pipeline runner
|-- app.py                      # Streamlit + Plotly peer benchmark & PDF uploader
|-- pytest.ini
`-- requirements.txt
```

## Quickstart

```bash
pip install -r requirements.txt
python main.py
pytest -q
streamlit run app.py
```

## Author

Ankit Prajapati (`ankitramakant9516-bit`) — M.Tech Sustainable Energy Engineering, IIT Kanpur.

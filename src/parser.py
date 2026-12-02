"""Extract SEBI BRSR Core KPIs from PDF disclosures via PyMuPDF and load into SQLite."""

from __future__ import annotations

from pathlib import Path
import re
import sqlite3
from typing import Any
import pandas as pd
import pymupdf


_META_PATTERNS: dict[str, re.Pattern[str]] = {
    "company_name": re.compile(r"Company\s+Name\s*:\s*(.+)", re.IGNORECASE),
    "ticker": re.compile(r"(?:NSE\s+)?Ticker\s*:\s*([A-Z0-9_-]+)", re.IGNORECASE),
    "cin": re.compile(r"Corporate\s+Identity\s+Number\s*\(CIN\)\s*:\s*([A-Z0-9]+)", re.IGNORECASE),
    "sector": re.compile(r"(?:Industry\s+)?Sector\s*:\s*([A-Za-z &/-]+)", re.IGNORECASE),
}

_NUM = r"([0-9][0-9,]*(?:\.[0-9]+)?)"

# Each pattern captures (FY25_value, FY24_value) from either pipe-delimited or whitespace tabular lines.
_METRIC_PATTERNS: dict[str, re.Pattern[str]] = {
    "revenue_inr_cr": re.compile(
        rf"Turnover\s*/\s*Revenue.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
    "scope1_tco2e": re.compile(
        rf"Total\s+Scope\s*1\s+Emissions.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
    "scope2_tco2e": re.compile(
        rf"Total\s+Scope\s*2\s+Emissions.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
    "energy_gj": re.compile(
        rf"Total\s+Energy\s+Consumption.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
    "water_kl": re.compile(
        rf"Total\s+Water\s+Consumption.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
    "waste_generated_mt": re.compile(
        rf"Total\s+Waste\s+Generated.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
    "waste_recycled_mt": re.compile(
        rf"Total\s+Waste\s+Recycled.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
    "waste_recycled_pct": re.compile(
        rf"Waste\s+Recycled\s+Share.*?FY25\s*:\s*{_NUM}.*?FY24\s*:\s*{_NUM}",
        re.IGNORECASE,
    ),
}

# Fallback regexes for third-party BRSR PDFs that present single-year values without FY25/FY24 tags.
_SINGLE_YEAR_FALLBACKS: dict[str, re.Pattern[str]] = {
    "revenue_inr_cr": re.compile(rf"(?:Turnover|Revenue)[^\n0-9]{{0,40}}{_NUM}", re.IGNORECASE),
    "scope1_tco2e": re.compile(rf"Scope\s*1[^\n0-9]{{0,45}}{_NUM}", re.IGNORECASE),
    "scope2_tco2e": re.compile(rf"Scope\s*2[^\n0-9]{{0,45}}{_NUM}", re.IGNORECASE),
    "energy_gj": re.compile(rf"Total\s+Energy\s+Consum(?:ed|ption)[^\n0-9]{{0,40}}{_NUM}", re.IGNORECASE),
    "water_kl": re.compile(rf"Total\s+Water\s+Consumption[^\n0-9]{{0,40}}{_NUM}", re.IGNORECASE),
    "waste_generated_mt": re.compile(rf"Total\s+Waste\s+Generated[^\n0-9]{{0,40}}{_NUM}", re.IGNORECASE),
    "waste_recycled_mt": re.compile(rf"Waste\s+Recycled[^\n0-9]{{0,40}}{_NUM}", re.IGNORECASE),
}


def _to_float(token: str) -> float:
    return float(token.replace(",", "").strip())


def extract_text_from_pdf(pdf_source: Path | bytes) -> str:
    if isinstance(pdf_source, bytes):
        doc = pymupdf.open(stream=pdf_source, filetype="pdf")
    else:
        doc = pymupdf.open(pdf_source)
    try:
        return "\n".join(page.get_text("text") for page in doc)
    finally:
        doc.close()


def parse_brsr_text(raw_text: str, source_name: str = "uploaded.pdf") -> list[dict[str, Any]]:
    """Parse extracted BRSR PDF text into normalized annual records (FY2023-24 & FY2024-25)."""
    meta: dict[str, str] = {}
    for field, pattern in _META_PATTERNS.items():
        match = pattern.search(raw_text)
        meta[field] = match.group(1).strip() if match else ""

    if not meta["company_name"]:
        meta["company_name"] = Path(source_name).stem.replace("_", " ")
    if not meta["ticker"]:
        meta["ticker"] = re.sub(r"[^A-Z0-9]", "", Path(source_name).stem.upper())[:12] or "CUSTOM"
    if not meta["sector"]:
        meta["sector"] = "Unclassified"

    fy25: dict[str, Any] = {**meta, "fiscal_year": "FY2024-25", "source_file": source_name}
    fy24: dict[str, Any] = {**meta, "fiscal_year": "FY2023-24", "source_file": source_name}
    has_fy24 = False

    for metric, pattern in _METRIC_PATTERNS.items():
        match = pattern.search(raw_text)
        if match:
            fy25[metric] = _to_float(match.group(1))
            fy24[metric] = _to_float(match.group(2))
            has_fy24 = True
        else:
            fb = _SINGLE_YEAR_FALLBACKS.get(metric)
            fb_match = fb.search(raw_text) if fb else None
            fy25[metric] = _to_float(fb_match.group(1)) if fb_match else None
            fy24[metric] = None

    records = [fy25]
    if has_fy24:
        records.insert(0, fy24)

    for rec in records:
        gen = rec.get("waste_generated_mt")
        recy = rec.get("waste_recycled_mt")
        if rec.get("waste_recycled_pct") is None and gen and recy is not None and gen > 0:
            rec["waste_recycled_pct"] = round((recy / gen) * 100.0, 2)
        rev = rec.get("revenue_inr_cr")
        eng = rec.get("energy_gj")
        rec["energy_intensity_gj_per_cr"] = round(eng / rev, 3) if (eng is not None and rev and rev > 0) else None

    return records


def parse_brsr_pdf(pdf_path: Path) -> list[dict[str, Any]]:
    text = extract_text_from_pdf(pdf_path)
    return parse_brsr_text(text, source_name=pdf_path.name)


def parse_brsr_pdf_bytes(pdf_bytes: bytes, filename: str = "uploaded_brsr.pdf") -> list[dict[str, Any]]:
    text = extract_text_from_pdf(pdf_bytes)
    return parse_brsr_text(text, source_name=filename)


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS brsr_disclosures (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT NOT NULL,
            ticker TEXT NOT NULL,
            cin TEXT,
            sector TEXT NOT NULL,
            fiscal_year TEXT NOT NULL,
            revenue_inr_cr REAL NOT NULL,
            scope1_tco2e REAL NOT NULL,
            scope2_tco2e REAL NOT NULL,
            energy_gj REAL NOT NULL,
            energy_intensity_gj_per_cr REAL,
            water_kl REAL NOT NULL,
            waste_generated_mt REAL NOT NULL,
            waste_recycled_mt REAL NOT NULL,
            waste_recycled_pct REAL NOT NULL,
            source_file TEXT,
            UNIQUE(ticker, fiscal_year)
        )
        """
    )
    conn.commit()
    return conn


def ingest_pdfs_to_sqlite(pdf_dir: Path, db_path: Path) -> pd.DataFrame:
    """Parse all BRSR PDFs in pdf_dir and upsert into SQLite brsr_disclosures table."""
    pdf_files = sorted(pdf_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"No PDF files found in {pdf_dir}")

    all_records: list[dict[str, Any]] = []
    for pdf_path in pdf_files:
        all_records.extend(parse_brsr_pdf(pdf_path))

    conn = init_db(db_path)
    try:
        conn.executemany(
            """
            INSERT INTO brsr_disclosures (
                company_name, ticker, cin, sector, fiscal_year,
                revenue_inr_cr, scope1_tco2e, scope2_tco2e,
                energy_gj, energy_intensity_gj_per_cr, water_kl,
                waste_generated_mt, waste_recycled_mt, waste_recycled_pct, source_file
            ) VALUES (
                :company_name, :ticker, :cin, :sector, :fiscal_year,
                :revenue_inr_cr, :scope1_tco2e, :scope2_tco2e,
                :energy_gj, :energy_intensity_gj_per_cr, :water_kl,
                :waste_generated_mt, :waste_recycled_mt, :waste_recycled_pct, :source_file
            )
            ON CONFLICT(ticker, fiscal_year) DO UPDATE SET
                company_name = excluded.company_name,
                cin = excluded.cin,
                sector = excluded.sector,
                revenue_inr_cr = excluded.revenue_inr_cr,
                scope1_tco2e = excluded.scope1_tco2e,
                scope2_tco2e = excluded.scope2_tco2e,
                energy_gj = excluded.energy_gj,
                energy_intensity_gj_per_cr = excluded.energy_intensity_gj_per_cr,
                water_kl = excluded.water_kl,
                waste_generated_mt = excluded.waste_generated_mt,
                waste_recycled_mt = excluded.waste_recycled_mt,
                waste_recycled_pct = excluded.waste_recycled_pct,
                source_file = excluded.source_file
            """,
            all_records,
        )
        conn.commit()
    finally:
        conn.close()

    return pd.DataFrame(all_records)

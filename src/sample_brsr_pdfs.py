"""Generate synthetic SEBI BRSR Core PDF disclosures for 12 NSE-peer issuers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import pymupdf


@dataclass(frozen=True)
class CompanyBRSRRecord:
    company_name: str
    ticker: str
    cin: str
    sector: str
    fy24_revenue_cr: float
    fy25_revenue_cr: float
    fy24_scope1_tco2e: float
    fy25_scope1_tco2e: float
    fy24_scope2_tco2e: float
    fy25_scope2_tco2e: float
    fy24_energy_gj: float
    fy25_energy_gj: float
    fy24_water_kl: float
    fy25_water_kl: float
    fy24_waste_gen_mt: float
    fy25_waste_gen_mt: float
    fy24_waste_rec_mt: float
    fy25_waste_rec_mt: float


# Synthetic benchmark issuers calibrated to Indian Nifty-100 sector BRSR intensity ranges.
BENCHMARK_COMPANIES: tuple[CompanyBRSRRecord, ...] = (
    CompanyBRSRRecord(
        company_name="Bharat Integrated Steel Ltd",
        ticker="BHARATSTL",
        cin="L27100MH1982PLC028411",
        sector="Steel",
        fy24_revenue_cr=78400.0,
        fy25_revenue_cr=82150.0,
        fy24_scope1_tco2e=36850000.0,
        fy25_scope1_tco2e=35920000.0,
        fy24_scope2_tco2e=4120000.0,
        fy25_scope2_tco2e=3790000.0,
        fy24_energy_gj=412000000.0,
        fy25_energy_gj=405600000.0,
        fy24_water_kl=58400000.0,
        fy25_water_kl=55900000.0,
        fy24_waste_gen_mt=6850000.0,
        fy25_waste_gen_mt=6910000.0,
        fy24_waste_rec_mt=6240000.0,
        fy25_waste_rec_mt=6426300.0,
    ),
    CompanyBRSRRecord(
        company_name="Deccan Specialty Alloys Ltd",
        ticker="DECCANALL",
        cin="L27310KA1994PLC016220",
        sector="Steel",
        fy24_revenue_cr=46200.0,
        fy25_revenue_cr=49850.0,
        fy24_scope1_tco2e=15420000.0,
        fy25_scope1_tco2e=14760000.0,
        fy24_scope2_tco2e=3840000.0,
        fy25_scope2_tco2e=3210000.0,
        fy24_energy_gj=208000000.0,
        fy25_energy_gj=201500000.0,
        fy24_water_kl=29600000.0,
        fy25_water_kl=27950000.0,
        fy24_waste_gen_mt=3420000.0,
        fy25_waste_gen_mt=3510000.0,
        fy24_waste_rec_mt=3215000.0,
        fy25_waste_rec_mt=3369600.0,
    ),
    CompanyBRSRRecord(
        company_name="Vindhya Portland Cement Ltd",
        ticker="VINDHYACEM",
        cin="L26940GJ1988PLC011534",
        sector="Cement",
        fy24_revenue_cr=44600.0,
        fy25_revenue_cr=47900.0,
        fy24_scope1_tco2e=29400000.0,
        fy25_scope1_tco2e=28950000.0,
        fy24_scope2_tco2e=1980000.0,
        fy25_scope2_tco2e=1720000.0,
        fy24_energy_gj=156400000.0,
        fy25_energy_gj=153800000.0,
        fy24_water_kl=18400000.0,
        fy25_water_kl=17450000.0,
        fy24_waste_gen_mt=1480000.0,
        fy25_waste_gen_mt=1520000.0,
        fy24_waste_rec_mt=1391200.0,
        fy25_waste_rec_mt=1459200.0,
    ),
    CompanyBRSRRecord(
        company_name="Saurashtra Green Cement Ltd",
        ticker="SAURASCEM",
        cin="L26942RJ1991PLC006198",
        sector="Cement",
        fy24_revenue_cr=26800.0,
        fy25_revenue_cr=28950.0,
        fy24_scope1_tco2e=14650000.0,
        fy25_scope1_tco2e=13980000.0,
        fy24_scope2_tco2e=1140000.0,
        fy25_scope2_tco2e=890000.0,
        fy24_energy_gj=84200000.0,
        fy25_energy_gj=81100000.0,
        fy24_water_kl=9600000.0,
        fy25_water_kl=8850000.0,
        fy24_waste_gen_mt=890000.0,
        fy25_waste_gen_mt=915000.0,
        fy24_waste_rec_mt=854400.0,
        fy25_waste_rec_mt=892125.0,
    ),
    CompanyBRSRRecord(
        company_name="Indraprastha Thermal & Grid Power Corp",
        ticker="INDPOWER",
        cin="L40101DL1979PLC009845",
        sector="Power",
        fy24_revenue_cr=61200.0,
        fy25_revenue_cr=64800.0,
        fy24_scope1_tco2e=54800000.0,
        fy25_scope1_tco2e=53150000.0,
        fy24_scope2_tco2e=620000.0,
        fy25_scope2_tco2e=580000.0,
        fy24_energy_gj=589000000.0,
        fy25_energy_gj=576400000.0,
        fy24_water_kl=142000000.0,
        fy25_water_kl=135800000.0,
        fy24_waste_gen_mt=12600000.0,
        fy25_waste_gen_mt=12450000.0,
        fy24_waste_rec_mt=10584000.0,
        fy25_waste_rec_mt=10956000.0,
    ),
    CompanyBRSRRecord(
        company_name="Western Hybrid Utilities Ltd",
        ticker="WESTUTIL",
        cin="L40109MH1986PLC039712",
        sector="Power",
        fy24_revenue_cr=34500.0,
        fy25_revenue_cr=38200.0,
        fy24_scope1_tco2e=19850000.0,
        fy25_scope1_tco2e=17920000.0,
        fy24_scope2_tco2e=410000.0,
        fy25_scope2_tco2e=330000.0,
        fy24_energy_gj=248000000.0,
        fy25_energy_gj=239500000.0,
        fy24_water_kl=52400000.0,
        fy25_water_kl=47900000.0,
        fy24_waste_gen_mt=4120000.0,
        fy25_waste_gen_mt=3980000.0,
        fy24_waste_rec_mt=3790400.0,
        fy25_waste_rec_mt=3741200.0,
    ),
    CompanyBRSRRecord(
        company_name="Bengaluru Digital Systems Ltd",
        ticker="BLRDIGIT",
        cin="L72200KA1996PLC021044",
        sector="IT",
        fy24_revenue_cr=88400.0,
        fy25_revenue_cr=94600.0,
        fy24_scope1_tco2e=18400.0,
        fy25_scope1_tco2e=15900.0,
        fy24_scope2_tco2e=214000.0,
        fy25_scope2_tco2e=168500.0,
        fy24_energy_gj=2460000.0,
        fy25_energy_gj=2410000.0,
        fy24_water_kl=3180000.0,
        fy25_water_kl=2960000.0,
        fy24_waste_gen_mt=14800.0,
        fy25_waste_gen_mt=15100.0,
        fy24_waste_rec_mt=13764.0,
        fy25_waste_rec_mt=14420.5,
    ),
    CompanyBRSRRecord(
        company_name="Hyderabad Cloud Platforms Ltd",
        ticker="HYDCLOUD",
        cin="L72900TG2001PLC036819",
        sector="IT",
        fy24_revenue_cr=42800.0,
        fy25_revenue_cr=46900.0,
        fy24_scope1_tco2e=14200.0,
        fy25_scope1_tco2e=12850.0,
        fy24_scope2_tco2e=162000.0,
        fy25_scope2_tco2e=136400.0,
        fy24_energy_gj=1580000.0,
        fy25_energy_gj=1595000.0,
        fy24_water_kl=1940000.0,
        fy25_water_kl=1845000.0,
        fy24_waste_gen_mt=8600.0,
        fy25_waste_gen_mt=8950.0,
        fy24_waste_rec_mt=7654.0,
        fy25_waste_rec_mt=8144.5,
    ),
    CompanyBRSRRecord(
        company_name="Pune Mobility Motors Ltd",
        ticker="PUNEMOTO",
        cin="L34100MH1974PLC017488",
        sector="Auto",
        fy24_revenue_cr=71500.0,
        fy25_revenue_cr=77800.0,
        fy24_scope1_tco2e=218000.0,
        fy25_scope1_tco2e=196500.0,
        fy24_scope2_tco2e=742000.0,
        fy25_scope2_tco2e=618000.0,
        fy24_energy_gj=7850000.0,
        fy25_energy_gj=7620000.0,
        fy24_water_kl=6840000.0,
        fy25_water_kl=6310000.0,
        fy24_waste_gen_mt=245000.0,
        fy25_waste_gen_mt=256000.0,
        fy24_waste_rec_mt=225400.0,
        fy25_waste_rec_mt=241920.0,
    ),
    CompanyBRSRRecord(
        company_name="Chennai Auto Dynamics Ltd",
        ticker="CHNAUTO",
        cin="L34300TN1985PLC012194",
        sector="Auto",
        fy24_revenue_cr=39400.0,
        fy25_revenue_cr=42100.0,
        fy24_scope1_tco2e=165000.0,
        fy25_scope1_tco2e=154200.0,
        fy24_scope2_tco2e=538000.0,
        fy25_scope2_tco2e=476000.0,
        fy24_energy_gj=5120000.0,
        fy25_energy_gj=5040000.0,
        fy24_water_kl=4380000.0,
        fy25_water_kl=4150000.0,
        fy24_waste_gen_mt=148000.0,
        fy25_waste_gen_mt=152000.0,
        fy24_waste_rec_mt=130240.0,
        fy25_waste_rec_mt=136800.0,
    ),
    CompanyBRSRRecord(
        company_name="Gujarat Fluorochem Industries Ltd",
        ticker="GUJFLUORO",
        cin="L24110GJ1989PLC012473",
        sector="Chemicals",
        fy24_revenue_cr=23600.0,
        fy25_revenue_cr=25400.0,
        fy24_scope1_tco2e=2980000.0,
        fy25_scope1_tco2e=2760000.0,
        fy24_scope2_tco2e=1290000.0,
        fy25_scope2_tco2e=1120000.0,
        fy24_energy_gj=34600000.0,
        fy25_energy_gj=33400000.0,
        fy24_water_kl=16200000.0,
        fy25_water_kl=15100000.0,
        fy24_waste_gen_mt=415000.0,
        fy25_waste_gen_mt=422000.0,
        fy24_waste_rec_mt=344450.0,
        fy25_waste_rec_mt=362920.0,
    ),
    CompanyBRSRRecord(
        company_name="Konkan Specialty Chemicals Ltd",
        ticker="KONKANCHEM",
        cin="L24230MH1993PLC071904",
        sector="Chemicals",
        fy24_revenue_cr=15800.0,
        fy25_revenue_cr=17250.0,
        fy24_scope1_tco2e=1480000.0,
        fy25_scope1_tco2e=1345000.0,
        fy24_scope2_tco2e=640000.0,
        fy25_scope2_tco2e=535000.0,
        fy24_energy_gj=18900000.0,
        fy25_energy_gj=18150000.0,
        fy24_water_kl=9100000.0,
        fy25_water_kl=8420000.0,
        fy24_waste_gen_mt=228000.0,
        fy25_waste_gen_mt=234000.0,
        fy24_waste_rec_mt=200640.0,
        fy25_waste_rec_mt=212940.0,
    ),
)


def _fmt(value: float, decimals: int = 2) -> str:
    return f"{value:,.{decimals}f}"


def render_brsr_pdf(record: CompanyBRSRRecord, output_path: Path) -> Path:
    """Render a structured SEBI BRSR Core disclosure PDF using PyMuPDF."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)  # A4 portrait

    fy25_waste_pct = (record.fy25_waste_rec_mt / record.fy25_waste_gen_mt) * 100.0
    fy24_waste_pct = (record.fy24_waste_rec_mt / record.fy24_waste_gen_mt) * 100.0
    fy25_energy_int = record.fy25_energy_gj / record.fy25_revenue_cr
    fy24_energy_int = record.fy24_energy_gj / record.fy24_revenue_cr

    page.draw_rect(pymupdf.Rect(36, 36, 559, 98), color=(0.1, 0.22, 0.36), fill=(0.1, 0.22, 0.36))
    page.insert_text((48, 60), "BUSINESS RESPONSIBILITY AND SUSTAINABILITY REPORT (BRSR CORE)", fontsize=11.5, fontname="helv", color=(1, 1, 1))
    page.insert_text((48, 78), "Annexure I - SEBI Circular SEBI/HO/CFD/CFD-SEC-2/P/CIR/2023/122 (Synthetic Peer Benchmark Filing)", fontsize=8.2, fontname="helv", color=(0.85, 0.9, 0.96))

    y = 122
    meta_lines = [
        f"Company Name: {record.company_name}",
        f"NSE Ticker: {record.ticker}",
        f"Corporate Identity Number (CIN): {record.cin}",
        f"Industry Sector: {record.sector}",
        "Financial Year Reported: FY2024-25 (with comparative FY2023-24)",
    ]
    for line in meta_lines:
        page.insert_text((42, y), line, fontsize=9.8, fontname="helv", color=(0.12, 0.12, 0.12))
        y += 17

    y += 10
    page.draw_line((36, y), (559, y), color=(0.2, 0.3, 0.45), width=1.0)
    y += 18
    page.insert_text((42, y), "SECTION A & PRINCIPLE 6 - BRSR CORE ATTRIBUTES (ASSURED METRICS)", fontsize=10.5, fontname="hebo", color=(0.1, 0.22, 0.36))
    y += 18

    # Column header band
    page.draw_rect(pymupdf.Rect(36, y - 11, 559, y + 9), color=(0.88, 0.91, 0.95), fill=(0.88, 0.91, 0.95))
    page.insert_text((42, y + 2), "BRSR Core Parameter (Unit)", fontsize=9.0, fontname="hebo")
    page.insert_text((325, y + 2), "FY2024-25", fontsize=9.0, fontname="hebo")
    page.insert_text((445, y + 2), "FY2023-24", fontsize=9.0, fontname="hebo")
    y += 22

    rows = [
        ("Turnover / Revenue (INR Crore)", _fmt(record.fy25_revenue_cr, 2), _fmt(record.fy24_revenue_cr, 2)),
        ("Total Scope 1 Emissions (tCO2e)", _fmt(record.fy25_scope1_tco2e, 1), _fmt(record.fy24_scope1_tco2e, 1)),
        ("Total Scope 2 Emissions (tCO2e)", _fmt(record.fy25_scope2_tco2e, 1), _fmt(record.fy24_scope2_tco2e, 1)),
        ("Total Energy Consumption (GJ)", _fmt(record.fy25_energy_gj, 1), _fmt(record.fy24_energy_gj, 1)),
        ("Energy Intensity per Rupee of Turnover (GJ / INR Cr)", _fmt(fy25_energy_int, 2), _fmt(fy24_energy_int, 2)),
        ("Total Water Consumption (kL)", _fmt(record.fy25_water_kl, 1), _fmt(record.fy24_water_kl, 1)),
        ("Total Waste Generated (MT)", _fmt(record.fy25_waste_gen_mt, 1), _fmt(record.fy24_waste_gen_mt, 1)),
        ("Total Waste Recycled / Re-used (MT)", _fmt(record.fy25_waste_rec_mt, 1), _fmt(record.fy24_waste_rec_mt, 1)),
        ("Waste Recycled Share (%)", _fmt(fy25_waste_pct, 2), _fmt(fy24_waste_pct, 2)),
    ]

    for idx, (label, val_25, val_24) in enumerate(rows):
        if idx % 2 == 1:
            page.draw_rect(pymupdf.Rect(36, y - 12, 559, y + 8), color=(0.96, 0.97, 0.99), fill=(0.96, 0.97, 0.99))
        # Single-line structured encoding ensures deterministic extraction across PDF text layouts.
        page.insert_text((42, y), f"{label} | FY25: {val_25} | FY24: {val_24}", fontsize=8.8, fontname="helv", color=(0.1, 0.1, 0.1))
        y += 22

    y += 18
    page.draw_line((36, y), (559, y), color=(0.75, 0.78, 0.82), width=0.6)
    y += 16
    notes = [
        "Assurance Boundary: Standalone and Indian operating subsidiaries under operational control.",
        "GHG Methodology: IPCC 2006 Guidelines & CEA CO2 Baseline Database Version 19.0 for India grid electricity.",
        "Note: Synthetic company disclosure created for reproducible SEBI BRSR Core benchmarking analytics.",
    ]
    for note in notes:
        page.insert_text((42, y), note, fontsize=8.0, fontname="helv", color=(0.35, 0.35, 0.35))
        y += 14

    doc.save(output_path)
    doc.close()
    return output_path


def generate_all_sample_pdfs(output_dir: Path) -> list[Path]:
    """Generate sample BRSR Core PDFs for all 12 benchmark companies."""
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for rec in BENCHMARK_COMPANIES:
        pdf_path = output_dir / f"{rec.ticker}_BRSR_FY2024_25.pdf"
        paths.append(render_brsr_pdf(rec, pdf_path))
    return paths


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    generated = generate_all_sample_pdfs(root / "data" / "sample_pdfs")
    print(f"Generated {len(generated)} BRSR Core PDFs in {root / 'data' / 'sample_pdfs'}")

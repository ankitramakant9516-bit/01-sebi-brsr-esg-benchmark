-- SEBI BRSR Core Nifty-Peer ESG Benchmarking Query
-- Computes Scope 1+2 emissions intensity (tCO2e / INR Crore revenue), YoY decarbonization %,
-- within-sector peer ranks, cross-universe percentile scores, and composite ESG efficiency score.

WITH annual_metrics AS (
    SELECT
        company_name,
        ticker,
        sector,
        fiscal_year,
        revenue_inr_cr,
        scope1_tco2e,
        scope2_tco2e,
        (scope1_tco2e + scope2_tco2e) AS total_ghg_tco2e,
        (scope1_tco2e + scope2_tco2e) / NULLIF(revenue_inr_cr, 0) AS emissions_intensity_tco2e_per_cr,
        energy_gj,
        energy_gj / NULLIF(revenue_inr_cr, 0) AS energy_intensity_gj_per_cr,
        water_kl,
        water_kl / NULLIF(revenue_inr_cr, 0) AS water_intensity_kl_per_cr,
        waste_generated_mt,
        waste_recycled_mt,
        waste_recycled_pct
    FROM brsr_disclosures
),
yoy_lag AS (
    SELECT
        *,
        LAG(total_ghg_tco2e) OVER (
            PARTITION BY ticker
            ORDER BY fiscal_year ASC
        ) AS prev_total_ghg_tco2e,
        LAG(emissions_intensity_tco2e_per_cr) OVER (
            PARTITION BY ticker
            ORDER BY fiscal_year ASC
        ) AS prev_emissions_intensity
    FROM annual_metrics
),
latest_fy AS (
    SELECT
        company_name,
        ticker,
        sector,
        fiscal_year,
        ROUND(revenue_inr_cr, 2) AS revenue_inr_cr,
        ROUND(scope1_tco2e, 1) AS scope1_tco2e,
        ROUND(scope2_tco2e, 1) AS scope2_tco2e,
        ROUND(total_ghg_tco2e, 1) AS total_ghg_tco2e,
        ROUND(emissions_intensity_tco2e_per_cr, 2) AS emissions_intensity_tco2e_per_cr,
        ROUND(energy_intensity_gj_per_cr, 2) AS energy_intensity_gj_per_cr,
        ROUND(water_intensity_kl_per_cr, 2) AS water_intensity_kl_per_cr,
        ROUND(waste_recycled_pct, 2) AS waste_recycled_pct,
        -- Positive value denotes YoY emissions reduction (decarbonization).
        ROUND(
            ((prev_total_ghg_tco2e - total_ghg_tco2e) / NULLIF(prev_total_ghg_tco2e, 0)) * 100.0,
            2
        ) AS yoy_ghg_reduction_pct,
        ROUND(
            ((prev_emissions_intensity - emissions_intensity_tco2e_per_cr) / NULLIF(prev_emissions_intensity, 0)) * 100.0,
            2
        ) AS yoy_intensity_reduction_pct
    FROM yoy_lag
    WHERE fiscal_year = (SELECT MAX(fiscal_year) FROM brsr_disclosures)
),
scored AS (
    SELECT
        *,
        ROUND(AVG(emissions_intensity_tco2e_per_cr) OVER (PARTITION BY sector), 2) AS sector_avg_intensity,
        RANK() OVER (
            PARTITION BY sector
            ORDER BY emissions_intensity_tco2e_per_cr ASC
        ) AS sector_carbon_rank,
        -- Higher percentile indicates lower carbon intensity across the 12-company universe.
        ROUND(
            PERCENT_RANK() OVER (ORDER BY emissions_intensity_tco2e_per_cr DESC) * 100.0,
            1
        ) AS carbon_percentile_score,
        ROUND(
            PERCENT_RANK() OVER (ORDER BY yoy_intensity_reduction_pct ASC) * 100.0,
            1
        ) AS decarb_percentile_score
    FROM latest_fy
)
SELECT
    company_name,
    ticker,
    sector,
    fiscal_year,
    revenue_inr_cr,
    scope1_tco2e,
    scope2_tco2e,
    total_ghg_tco2e,
    emissions_intensity_tco2e_per_cr,
    sector_avg_intensity,
    ROUND(
        ((sector_avg_intensity - emissions_intensity_tco2e_per_cr) / NULLIF(sector_avg_intensity, 0)) * 100.0,
        2
    ) AS vs_sector_avg_pct,
    energy_intensity_gj_per_cr,
    water_intensity_kl_per_cr,
    waste_recycled_pct,
    yoy_ghg_reduction_pct,
    yoy_intensity_reduction_pct,
    sector_carbon_rank,
    carbon_percentile_score,
    -- Composite BRSR Core Efficiency Score: 45% relative carbon standing, 30% YoY decarbonization pace, 25% waste circularity.
    ROUND(
        0.45 * carbon_percentile_score
        + 0.30 * decarb_percentile_score
        + 0.25 * waste_recycled_pct,
        1
    ) AS composite_esg_score,
    RANK() OVER (
        ORDER BY (
            0.45 * carbon_percentile_score
            + 0.30 * decarb_percentile_score
            + 0.25 * waste_recycled_pct
        ) DESC
    ) AS overall_esg_rank
FROM scored
ORDER BY sector ASC, sector_carbon_rank ASC;

"""Versioned Indian tax regime configurations.

Each FY entry contains both old and new regime slabs, standard deductions,
rebate limits, surcharge thresholds, and capital gains rates.
Updated annually based on Union Budget.
"""

TAX_CONFIGS = {
    2025: {  # FY 2025-26 (Budget 2025)
        "new_regime": {
            "slabs": [
                (0, 400000, 0),
                (400000, 800000, 5),
                (800000, 1200000, 10),
                (1200000, 1600000, 15),
                (1600000, 2000000, 20),
                (2000000, 2400000, 25),
                (2400000, float("inf"), 30),
            ],
            "standard_deduction": 75000,
            "rebate_limit": 1200000,      # Section 87A: no tax if taxable <= 12L
            "rebate_max": 60000,           # Max rebate amount
            "cess_rate": 0.04,
            "surcharge": [
                (5000000, 10000000, 0.10),
                (10000000, 20000000, 0.15),
                (20000000, 50000000, 0.25),
                (50000000, float("inf"), 0.25),  # Marginal relief applies
            ],
            "deductions_allowed": False,   # No 80C/80D etc in new regime
            "nps_80ccd_2_allowed": True,   # Employer NPS allowed in new regime
        },
        "old_regime": {
            "slabs": [
                (0, 250000, 0),
                (250000, 500000, 5),
                (500000, 1000000, 20),
                (1000000, float("inf"), 30),
            ],
            "standard_deduction": 50000,
            "rebate_limit": 500000,
            "rebate_max": 12500,
            "cess_rate": 0.04,
            "surcharge": [
                (5000000, 10000000, 0.10),
                (10000000, 20000000, 0.15),
                (20000000, 50000000, 0.25),
                (50000000, float("inf"), 0.37),
            ],
            "deductions_allowed": True,
            "section_80c_limit": 150000,
            "section_80ccd_1b_limit": 50000,
            "section_80d_limit_self": 25000,
            "section_80d_limit_parents": 50000,
            "section_24b_limit_self_occupied": 200000,
            "hra_exempt": True,
        },
        "capital_gains": {
            "equity_ltcg_rate": 12.5,
            "equity_ltcg_exemption": 125000,
            "equity_stcg_rate": 20,
            "debt_ltcg_rate": 12.5,
            "debt_stcg_rate": "slab",    # Taxed at slab rate
            "real_estate_ltcg_rate": 12.5,
            "crypto_rate": 30,
            "crypto_surcharge_cap": 0.15,
            "stt_applicable_types": ["stock", "mutual_fund", "reit", "invit"],
        },
    },
    2024: {  # FY 2024-25 (Budget 2024)
        "new_regime": {
            "slabs": [
                (0, 300000, 0),
                (300000, 700000, 5),
                (700000, 1000000, 10),
                (1000000, 1200000, 15),
                (1200000, 1500000, 20),
                (1500000, float("inf"), 30),
            ],
            "standard_deduction": 75000,
            "rebate_limit": 700000,
            "rebate_max": 25000,
            "cess_rate": 0.04,
            "surcharge": [
                (5000000, 10000000, 0.10),
                (10000000, 20000000, 0.15),
                (20000000, 50000000, 0.25),
                (50000000, float("inf"), 0.25),
            ],
            "deductions_allowed": False,
            "nps_80ccd_2_allowed": True,
        },
        "old_regime": {
            "slabs": [
                (0, 250000, 0),
                (250000, 500000, 5),
                (500000, 1000000, 20),
                (1000000, float("inf"), 30),
            ],
            "standard_deduction": 50000,
            "rebate_limit": 500000,
            "rebate_max": 12500,
            "cess_rate": 0.04,
            "surcharge": [
                (5000000, 10000000, 0.10),
                (10000000, 20000000, 0.15),
                (20000000, 50000000, 0.25),
                (50000000, float("inf"), 0.37),
            ],
            "deductions_allowed": True,
            "section_80c_limit": 150000,
            "section_80ccd_1b_limit": 50000,
            "section_80d_limit_self": 25000,
            "section_80d_limit_parents": 50000,
            "section_24b_limit_self_occupied": 200000,
            "hra_exempt": True,
        },
        "capital_gains": {
            "equity_ltcg_rate": 10,
            "equity_ltcg_exemption": 100000,
            "equity_stcg_rate": 15,
            "debt_ltcg_rate": 20,
            "debt_stcg_rate": "slab",
            "real_estate_ltcg_rate": 20,
            "crypto_rate": 30,
            "crypto_surcharge_cap": 0.15,
            "stt_applicable_types": ["stock", "mutual_fund", "reit", "invit"],
        },
    },
}


def get_config(financial_year: int = 2025) -> dict:
    """Get tax config for a financial year, falling back to latest."""
    return TAX_CONFIGS.get(financial_year, TAX_CONFIGS[max(TAX_CONFIGS.keys())])

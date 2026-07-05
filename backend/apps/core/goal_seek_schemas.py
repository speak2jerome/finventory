"""Goal-seek scenario definitions mapping instrument types to applicable scenarios."""

INVESTMENT_GOAL_SEEK_SCENARIOS = {
    "stock": ["reach_target"],
    "mutual_fund": ["reach_corpus", "time_to_target"],
    "sip": ["reach_corpus", "step_up_projection", "time_to_target"],
    "fixed_deposit": ["reverse_deposit", "rate_change"],
    "recurring_deposit": ["reverse_deposit", "rate_change"],
    "ppf": ["maximize_80c", "contribution_projection"],
    "epf": ["contribution_projection"],
    "nps": ["maximize_80c", "contribution_projection"],
    "ssy": ["maximize_80c", "contribution_projection"],
    "scss": ["maximize_80c", "contribution_projection"],
    "nsc": ["maximize_80c"],
    "kvp": [],
    "sgb": ["reach_target"],
    "digital_gold": ["reach_target"],
    "real_estate": ["target_yield", "break_even"],
    "ulip": ["contribution_projection"],
    "corporate_bond": [],
    "govt_bond": [],
    "reit": ["reach_target"],
    "invit": ["reach_target"],
    "p2p_lending": [],
    "crypto": ["reach_target"],
}

LIABILITY_GOAL_SEEK_SCENARIOS = {
    "home_loan": ["close_by_date", "extra_payment", "lump_sum_prepay", "restructure_emi"],
    "lap": ["close_by_date", "extra_payment", "lump_sum_prepay", "restructure_emi"],
    "vehicle_loan": ["close_by_date", "extra_payment", "lump_sum_prepay"],
    "education_loan": ["close_by_date", "extra_payment", "lump_sum_prepay"],
    "personal_loan": ["close_by_date", "extra_payment", "lump_sum_prepay", "restructure_emi"],
    "gold_loan": ["close_by_date", "extra_payment"],
    "credit_card": ["payoff_in_months", "payoff_with_amount"],
    "bnpl": ["payoff_in_months", "payoff_with_amount"],
    "loan_against_securities": ["close_by_date", "extra_payment"],
    "informal": [],
    "other": [],
}

GOAL_SEEK_SCENARIO_DEFS = {
    # Loan scenarios
    "close_by_date": {
        "label": "Close by Target Date",
        "description": "Calculate additional monthly payment needed to close by a specific date",
        "inputs": [
            {"name": "target_months", "type": "integer", "label": "Target Months from Now", "required": True, "min": 1},
        ],
        "can_create_goal": True,
        "result_labels": {
            "new_emi": "New EMI Required",
            "additional_monthly": "Additional Monthly Payment",
            "total_extra_outflow": "Total Extra Outflow",
            "interest_saved": "Interest Saved",
        },
    },
    "extra_payment": {
        "label": "Extra Monthly Payment",
        "description": "See impact of additional monthly payment on tenure and interest",
        "inputs": [
            {"name": "extra_amount", "type": "decimal", "label": "Extra Monthly Amount (₹)", "required": True, "min": 1},
        ],
        "can_create_goal": True,
        "result_labels": {
            "new_tenure_months": "New Tenure (months)",
            "months_saved": "Months Saved",
            "years_saved": "Years Saved",
            "interest_saved": "Interest Saved",
            "interest_saved_pct": "Interest Saved (%)",
        },
    },
    "lump_sum_prepay": {
        "label": "Lump Sum Prepayment",
        "description": "Impact of a one-time prepayment on your loan",
        "inputs": [
            {"name": "prepay_amount", "type": "decimal", "label": "Prepayment Amount (₹)", "required": True, "min": 1},
            {"name": "strategy", "type": "select", "label": "Strategy", "required": True, "options": [
                {"value": "reduce_tenure", "label": "Reduce Tenure (keep EMI)"},
                {"value": "reduce_emi", "label": "Reduce EMI (keep tenure)"},
            ]},
        ],
        "can_create_goal": False,
        "result_labels": {
            "new_balance": "Balance After Prepayment",
            "months_saved": "Months Saved",
            "new_emi": "New EMI",
            "interest_saved": "Interest Saved",
        },
    },
    "restructure_emi": {
        "label": "Restructure EMI",
        "description": "What happens if you change your EMI amount?",
        "inputs": [
            {"name": "desired_emi", "type": "decimal", "label": "Desired EMI (₹)", "required": True, "min": 1},
        ],
        "can_create_goal": True,
        "result_labels": {
            "new_tenure_months": "New Tenure (months)",
            "new_tenure_years": "New Tenure (years)",
            "total_interest": "Total Interest",
            "total_payment": "Total Payment",
        },
    },
    # Credit card scenarios
    "payoff_in_months": {
        "label": "Pay Off in X Months",
        "description": "Monthly payment needed to clear balance in target months",
        "inputs": [
            {"name": "target_months", "type": "integer", "label": "Target Months", "required": True, "min": 1},
        ],
        "can_create_goal": True,
        "result_labels": {
            "monthly_payment": "Monthly Payment Required",
            "total_interest": "Total Interest",
            "total_payment": "Total Payment",
        },
    },
    "payoff_with_amount": {
        "label": "Pay Fixed Amount Monthly",
        "description": "How long to clear balance at a fixed monthly payment",
        "inputs": [
            {"name": "monthly_payment", "type": "decimal", "label": "Monthly Payment (₹)", "required": True, "min": 1},
        ],
        "can_create_goal": True,
        "result_labels": {
            "months_to_payoff": "Months to Payoff",
            "years_to_payoff": "Years to Payoff",
            "total_interest": "Total Interest",
        },
    },
    # SIP/MF scenarios
    "reach_corpus": {
        "label": "Reach Target Corpus",
        "description": "Monthly SIP needed to reach your target corpus by a specific date",
        "inputs": [
            {"name": "target_corpus", "type": "decimal", "label": "Target Corpus (₹)", "required": True, "min": 1},
            {"name": "target_months", "type": "integer", "label": "Months from Now", "required": True, "min": 1},
            {"name": "expected_return", "type": "decimal", "label": "Expected Annual Return (%)", "required": False, "default": 12},
        ],
        "can_create_goal": True,
        "result_labels": {
            "monthly_sip_needed": "Monthly SIP Needed",
            "total_sip_investment": "Total SIP Investment",
            "corpus_from_existing": "Growth from Existing",
            "corpus_from_new_sips": "From New SIPs",
        },
    },
    "step_up_projection": {
        "label": "Step-Up SIP Projection",
        "description": "Projected corpus with annual SIP increase",
        "inputs": [
            {"name": "step_up_pct", "type": "decimal", "label": "Annual Step-Up (%)", "required": True, "min": 1, "max": 50},
            {"name": "months", "type": "integer", "label": "Months", "required": True, "min": 1},
            {"name": "expected_return", "type": "decimal", "label": "Expected Annual Return (%)", "required": False, "default": 12},
        ],
        "can_create_goal": False,
        "result_labels": {
            "projected_corpus": "Projected Corpus",
            "total_invested": "Total Invested",
            "wealth_gain": "Wealth Gain",
            "final_monthly_sip": "Final Monthly SIP",
        },
    },
    "time_to_target": {
        "label": "Time to Reach Target",
        "description": "How long until your investment reaches the target amount",
        "inputs": [
            {"name": "target_amount", "type": "decimal", "label": "Target Amount (₹)", "required": True, "min": 1},
            {"name": "expected_return", "type": "decimal", "label": "Expected Annual Return (%)", "required": False, "default": 12},
        ],
        "can_create_goal": True,
        "result_labels": {
            "months_to_target": "Months to Target",
            "years_to_target": "Years to Target",
            "estimated_date": "Estimated Date",
            "total_invested": "Total Invested",
        },
    },
    # Deposit scenarios
    "reverse_deposit": {
        "label": "Required Deposit for Target",
        "description": "How much to deposit to get a specific maturity amount",
        "inputs": [
            {"name": "target_maturity", "type": "decimal", "label": "Target Maturity Amount (₹)", "required": True, "min": 1},
            {"name": "tenure_months", "type": "integer", "label": "Tenure (months)", "required": False},
        ],
        "can_create_goal": False,
        "result_labels": {
            "required_deposit": "Required Deposit",
            "interest_earned": "Interest Earned",
            "effective_rate": "Effective Rate (%)",
        },
    },
    "rate_change": {
        "label": "Interest Rate Change Impact",
        "description": "What happens to your maturity if the interest rate changes",
        "inputs": [
            {"name": "new_rate", "type": "decimal", "label": "New Interest Rate (%)", "required": True, "min": 0},
        ],
        "can_create_goal": False,
        "result_labels": {
            "current_maturity": "Current Maturity",
            "new_maturity": "New Maturity",
            "change_amount": "Change in Amount",
            "change_pct": "Change (%)",
        },
    },
    # Tax saving scenarios
    "maximize_80c": {
        "label": "Maximize Section 80C",
        "description": "How much more to invest to fill your 80C deduction limit",
        "inputs": [
            {"name": "current_fy_80c", "type": "decimal", "label": "Total 80C Investments This FY (₹)", "required": False, "default": 0},
        ],
        "can_create_goal": True,
        "result_labels": {
            "remaining_space": "Remaining 80C Space",
            "tax_saved_at_30pct": "Tax Saved (30% slab)",
            "tax_saved_at_20pct": "Tax Saved (20% slab)",
        },
    },
    "contribution_projection": {
        "label": "Increased Contribution Projection",
        "description": "Compare corpus at current vs increased annual contribution",
        "inputs": [
            {"name": "new_annual_contribution", "type": "decimal", "label": "New Annual Contribution (₹)", "required": True, "min": 1},
            {"name": "years", "type": "integer", "label": "Years", "required": False, "default": 15},
        ],
        "can_create_goal": True,
        "result_labels": {
            "corpus_at_current": "Corpus (Current Contribution)",
            "corpus_at_new": "Corpus (New Contribution)",
            "additional_corpus": "Additional Corpus Gain",
            "total_extra_invested": "Total Extra Invested",
        },
    },
    # Real estate scenarios
    "target_yield": {
        "label": "Target Rental Yield",
        "description": "Required monthly rent to achieve your target yield",
        "inputs": [
            {"name": "target_yield_pct", "type": "decimal", "label": "Target Yield (%)", "required": True, "min": 0.1},
        ],
        "can_create_goal": False,
        "result_labels": {
            "required_monthly_rental": "Required Monthly Rent",
            "current_monthly_rental": "Current Monthly Rent",
            "increase_needed": "Increase Needed",
            "increase_pct": "Increase (%)",
        },
    },
    "break_even": {
        "label": "Break-Even Analysis",
        "description": "Years to recover your total investment",
        "inputs": [
            {"name": "appreciation_rate", "type": "decimal", "label": "Annual Appreciation (%)", "required": False, "default": 8},
        ],
        "can_create_goal": False,
        "result_labels": {
            "years_to_breakeven": "Years to Break Even",
            "total_rental_earned": "Total Rental Earned",
            "capital_appreciation": "Capital Appreciation",
            "property_value_at_breakeven": "Property Value at Break-Even",
        },
    },
    # Portfolio scenarios
    "reach_target": {
        "label": "Reach Target Value",
        "description": "Additional investment needed to reach your target portfolio value",
        "inputs": [
            {"name": "target_value", "type": "decimal", "label": "Target Value (₹)", "required": True, "min": 1},
            {"name": "years", "type": "integer", "label": "Years", "required": True, "min": 1},
            {"name": "expected_return", "type": "decimal", "label": "Expected Annual Return (%)", "required": False, "default": 12},
        ],
        "can_create_goal": True,
        "result_labels": {
            "additional_lump_sum": "Additional Lump Sum Needed",
            "monthly_sip_needed": "Monthly SIP Needed",
            "projected_from_existing": "Growth from Existing",
            "gap_to_fill": "Gap to Fill",
        },
    },
}


def get_scenarios_for_instrument(model_type, instrument_type):
    """Return scenario definitions applicable to the given instrument type."""
    if model_type == "investment":
        scenario_keys = INVESTMENT_GOAL_SEEK_SCENARIOS.get(instrument_type, [])
    elif model_type == "liability":
        scenario_keys = LIABILITY_GOAL_SEEK_SCENARIOS.get(instrument_type, [])
    else:
        return []

    return [
        {"key": key, **GOAL_SEEK_SCENARIO_DEFS[key]}
        for key in scenario_keys
        if key in GOAL_SEEK_SCENARIO_DEFS
    ]

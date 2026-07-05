"""
Metadata schema registry for instrument-specific fields.

Each schema maps field_name -> field_definition. Field definitions:
    type: "decimal" | "string" | "date" | "integer" | "boolean" | "choice"
    required: bool (default False)
    default: value (optional)
    label: str (human-readable label)
    help_text: str (optional)
    choices: list (for choice type)
    min: number (for decimal/integer)
    max: number (for decimal/integer)
"""

# ---------------------------------------------------------------------------
# Investment metadata schemas (keyed by InvestmentType values)
# ---------------------------------------------------------------------------

INVESTMENT_SCHEMAS = {
    "stock": {
        "ticker_symbol": {"type": "string", "required": False, "label": "Ticker/BSE/NSE Code"},
        "exchange": {"type": "choice", "choices": ["BSE", "NSE", "OTHER"], "default": "NSE", "label": "Exchange"},
        "sector": {"type": "string", "required": False, "label": "Sector"},
        "quantity": {"type": "decimal", "required": True, "min": 0, "label": "Quantity"},
        "avg_buy_price": {"type": "decimal", "required": True, "min": 0, "label": "Avg Buy Price"},
        "current_price": {"type": "decimal", "required": False, "min": 0, "label": "Current Price"},
        "demat_account": {"type": "string", "required": False, "label": "Demat Account"},
        "holding_type": {"type": "choice", "choices": ["delivery", "intraday"], "default": "delivery", "label": "Holding Type"},
    },
    "mutual_fund": {
        "fund_house": {"type": "string", "required": False, "label": "Fund House"},
        "scheme_name": {"type": "string", "required": False, "label": "Scheme Name"},
        "folio_number": {"type": "string", "required": False, "label": "Folio Number"},
        "fund_category": {"type": "choice", "choices": ["equity", "debt", "hybrid", "solution_oriented", "other"], "label": "Fund Category"},
        "nav": {"type": "decimal", "required": False, "min": 0, "label": "Current NAV"},
        "units": {"type": "decimal", "required": True, "min": 0, "label": "Units"},
        "purchase_nav": {"type": "decimal", "required": False, "min": 0, "label": "Purchase NAV"},
        "is_direct": {"type": "boolean", "default": True, "label": "Direct Plan"},
        "is_growth": {"type": "boolean", "default": True, "label": "Growth Option"},
    },
    "sip": {
        "fund_house": {"type": "string", "required": False, "label": "Fund House"},
        "scheme_name": {"type": "string", "required": False, "label": "Scheme Name"},
        "folio_number": {"type": "string", "required": False, "label": "Folio Number"},
        "fund_category": {"type": "choice", "choices": ["equity", "debt", "hybrid", "solution_oriented", "other"], "label": "Fund Category"},
        "sip_amount": {"type": "decimal", "required": True, "min": 100, "label": "SIP Amount"},
        "sip_date": {"type": "integer", "required": True, "min": 1, "max": 28, "label": "SIP Date (day of month)"},
        "total_installments": {"type": "integer", "required": False, "min": 1, "label": "Total Installments"},
        "completed_installments": {"type": "integer", "default": 0, "min": 0, "label": "Completed Installments"},
        "units_accumulated": {"type": "decimal", "default": 0, "min": 0, "label": "Units Accumulated"},
        "nav": {"type": "decimal", "required": False, "min": 0, "label": "Current NAV"},
        "step_up_pct": {"type": "decimal", "required": False, "min": 0, "max": 100, "label": "Annual Step-Up %"},
    },
    "fixed_deposit": {
        "bank_name": {"type": "string", "required": False, "label": "Bank Name"},
        "fd_number": {"type": "string", "required": False, "label": "FD Number"},
        "deposit_amount": {"type": "decimal", "required": True, "min": 0, "label": "Deposit Amount"},
        "interest_rate": {"type": "decimal", "required": True, "min": 0, "max": 25, "label": "Interest Rate %"},
        "compounding_frequency": {"type": "choice", "choices": ["monthly", "quarterly", "semi_annual", "annual"], "default": "quarterly", "label": "Compounding Frequency"},
        "tenure_months": {"type": "integer", "required": True, "min": 1, "label": "Tenure (months)"},
        "maturity_date": {"type": "date", "required": False, "label": "Maturity Date"},
        "maturity_amount": {"type": "decimal", "required": False, "min": 0, "label": "Maturity Amount"},
        "is_tax_saver": {"type": "boolean", "default": False, "label": "Tax Saver FD (5yr lock-in)"},
        "auto_renew": {"type": "boolean", "default": False, "label": "Auto Renew"},
        "is_cumulative": {"type": "boolean", "default": True, "label": "Cumulative"},
    },
    "recurring_deposit": {
        "bank_name": {"type": "string", "required": False, "label": "Bank Name"},
        "rd_number": {"type": "string", "required": False, "label": "RD Number"},
        "monthly_deposit": {"type": "decimal", "required": True, "min": 0, "label": "Monthly Deposit"},
        "interest_rate": {"type": "decimal", "required": True, "min": 0, "max": 25, "label": "Interest Rate %"},
        "tenure_months": {"type": "integer", "required": True, "min": 1, "label": "Tenure (months)"},
        "maturity_date": {"type": "date", "required": False, "label": "Maturity Date"},
        "maturity_amount": {"type": "decimal", "required": False, "min": 0, "label": "Maturity Amount"},
        "installments_paid": {"type": "integer", "default": 0, "min": 0, "label": "Installments Paid"},
    },
    "ppf": {
        "account_number": {"type": "string", "required": False, "label": "Account Number"},
        "bank_name": {"type": "string", "required": False, "label": "Bank/Post Office"},
        "financial_year_contribution": {"type": "decimal", "default": 0, "min": 0, "max": 150000, "label": "Current FY Contribution"},
        "opening_balance": {"type": "decimal", "default": 0, "min": 0, "label": "Opening Balance"},
        "interest_rate": {"type": "decimal", "default": 7.1, "min": 0, "label": "Interest Rate %"},
        "maturity_date": {"type": "date", "required": False, "label": "Maturity Date"},
        "year_of_opening": {"type": "integer", "required": False, "label": "Year of Opening"},
        "extension_blocks": {"type": "integer", "default": 0, "min": 0, "label": "Extension Blocks (5yr each)"},
    },
    "epf": {
        "uan": {"type": "string", "required": False, "label": "UAN Number"},
        "employer_name": {"type": "string", "required": False, "label": "Employer Name"},
        "employee_contribution_rate": {"type": "decimal", "default": 12, "min": 0, "max": 100, "label": "Employee Contribution %"},
        "employer_contribution_rate": {"type": "decimal", "default": 3.67, "min": 0, "max": 100, "label": "Employer EPF %"},
        "basic_salary": {"type": "decimal", "required": False, "min": 0, "label": "Basic Salary"},
        "interest_rate": {"type": "decimal", "default": 8.25, "min": 0, "label": "Interest Rate %"},
        "total_employee_share": {"type": "decimal", "default": 0, "min": 0, "label": "Total Employee Share"},
        "total_employer_share": {"type": "decimal", "default": 0, "min": 0, "label": "Total Employer Share"},
    },
    "nps": {
        "pran": {"type": "string", "required": False, "label": "PRAN Number"},
        "tier": {"type": "choice", "choices": ["tier1", "tier2"], "default": "tier1", "label": "Tier"},
        "fund_manager": {"type": "string", "required": False, "label": "Fund Manager"},
        "allocation": {"type": "string", "required": False, "label": "E:C:G:A Ratio"},
        "employer_contribution": {"type": "decimal", "default": 0, "min": 0, "label": "Employer Contribution"},
        "employee_contribution": {"type": "decimal", "default": 0, "min": 0, "label": "Employee Contribution"},
    },
    "ssy": {
        "account_number": {"type": "string", "required": False, "label": "Account Number"},
        "beneficiary_name": {"type": "string", "required": True, "label": "Girl Child Name"},
        "beneficiary_dob": {"type": "date", "required": True, "label": "Date of Birth"},
        "interest_rate": {"type": "decimal", "default": 8.2, "min": 0, "label": "Interest Rate %"},
        "financial_year_contribution": {"type": "decimal", "default": 0, "min": 250, "max": 150000, "label": "Current FY Contribution"},
        "year_of_opening": {"type": "integer", "required": False, "label": "Year of Opening"},
    },
    "scss": {
        "account_number": {"type": "string", "required": False, "label": "Account Number"},
        "bank_name": {"type": "string", "required": False, "label": "Bank Name"},
        "deposit_amount": {"type": "decimal", "required": True, "min": 0, "max": 3000000, "label": "Deposit Amount"},
        "interest_rate": {"type": "decimal", "default": 8.2, "min": 0, "label": "Interest Rate %"},
        "quarterly_interest": {"type": "decimal", "required": False, "min": 0, "label": "Quarterly Interest"},
        "maturity_date": {"type": "date", "required": False, "label": "Maturity Date"},
    },
    "nsc": {
        "certificate_number": {"type": "string", "required": False, "label": "Certificate Number"},
        "deposit_amount": {"type": "decimal", "required": True, "min": 0, "label": "Deposit Amount"},
        "interest_rate": {"type": "decimal", "default": 7.7, "min": 0, "label": "Interest Rate %"},
        "maturity_date": {"type": "date", "required": False, "label": "Maturity Date"},
        "maturity_amount": {"type": "decimal", "required": False, "min": 0, "label": "Maturity Amount"},
    },
    "kvp": {
        "certificate_number": {"type": "string", "required": False, "label": "Certificate Number"},
        "deposit_amount": {"type": "decimal", "required": True, "min": 0, "label": "Deposit Amount"},
        "doubling_period_months": {"type": "integer", "default": 115, "min": 1, "label": "Doubling Period (months)"},
        "maturity_amount": {"type": "decimal", "required": False, "min": 0, "label": "Maturity Amount"},
        "maturity_date": {"type": "date", "required": False, "label": "Maturity Date"},
    },
    "sgb": {
        "series": {"type": "string", "required": False, "label": "SGB Series"},
        "units_grams": {"type": "decimal", "required": True, "min": 0, "label": "Units (grams)"},
        "issue_price": {"type": "decimal", "required": True, "min": 0, "label": "Issue Price per gram"},
        "current_gold_price": {"type": "decimal", "required": False, "min": 0, "label": "Current Gold Price per gram"},
        "interest_rate": {"type": "decimal", "default": 2.5, "min": 0, "label": "Annual Interest %"},
        "maturity_date": {"type": "date", "required": False, "label": "Maturity Date"},
        "demat_held": {"type": "boolean", "default": True, "label": "Held in Demat"},
    },
    "digital_gold": {
        "provider": {"type": "choice", "choices": ["augmont", "safegold", "mmtc_pamp", "other"], "label": "Provider"},
        "grams": {"type": "decimal", "required": True, "min": 0, "label": "Grams"},
        "avg_buy_price_per_gram": {"type": "decimal", "required": True, "min": 0, "label": "Avg Buy Price/gram"},
        "current_price_per_gram": {"type": "decimal", "required": False, "min": 0, "label": "Current Price/gram"},
        "vault_location": {"type": "string", "required": False, "label": "Vault Location"},
    },
    "real_estate": {
        "property_type": {"type": "choice", "choices": ["residential", "commercial", "land", "reit_unit"], "required": True, "label": "Property Type"},
        "address": {"type": "string", "required": False, "label": "Address"},
        "area_sqft": {"type": "decimal", "required": False, "min": 0, "label": "Area (sq ft)"},
        "purchase_price": {"type": "decimal", "required": True, "min": 0, "label": "Purchase Price"},
        "current_market_value": {"type": "decimal", "required": False, "min": 0, "label": "Current Market Value"},
        "stamp_duty_paid": {"type": "decimal", "default": 0, "min": 0, "label": "Stamp Duty Paid"},
        "registration_charges": {"type": "decimal", "default": 0, "min": 0, "label": "Registration Charges"},
        "loan_linked": {"type": "boolean", "default": False, "label": "Loan Linked"},
        "rental_income_monthly": {"type": "decimal", "default": 0, "min": 0, "label": "Monthly Rental Income"},
        "property_tax_annual": {"type": "decimal", "default": 0, "min": 0, "label": "Annual Property Tax"},
        "maintenance_monthly": {"type": "decimal", "default": 0, "min": 0, "label": "Monthly Maintenance"},
        "is_self_occupied": {"type": "boolean", "default": False, "label": "Self Occupied"},
    },
    "ulip": {
        "insurer": {"type": "string", "required": False, "label": "Insurer"},
        "policy_number": {"type": "string", "required": False, "label": "Policy Number"},
        "sum_assured": {"type": "decimal", "required": True, "min": 0, "label": "Sum Assured"},
        "premium_amount": {"type": "decimal", "required": True, "min": 0, "label": "Premium Amount"},
        "premium_frequency": {"type": "choice", "choices": ["monthly", "quarterly", "semi_annual", "annual"], "label": "Premium Frequency"},
        "fund_value": {"type": "decimal", "required": False, "min": 0, "label": "Fund Value"},
        "lock_in_years": {"type": "integer", "default": 5, "min": 0, "label": "Lock-in Period (years)"},
        "mortality_charges": {"type": "decimal", "default": 0, "min": 0, "label": "Mortality Charges"},
        "fund_allocation": {"type": "string", "required": False, "label": "Equity:Debt Ratio"},
    },
    "corporate_bond": {
        "issuer": {"type": "string", "required": True, "label": "Issuer"},
        "isin": {"type": "string", "required": False, "label": "ISIN"},
        "face_value": {"type": "decimal", "required": True, "min": 0, "label": "Face Value"},
        "coupon_rate": {"type": "decimal", "required": True, "min": 0, "label": "Coupon Rate %"},
        "coupon_frequency": {"type": "choice", "choices": ["monthly", "quarterly", "semi_annual", "annual"], "label": "Coupon Frequency"},
        "purchase_price": {"type": "decimal", "required": True, "min": 0, "label": "Purchase Price"},
        "current_market_price": {"type": "decimal", "required": False, "min": 0, "label": "Current Market Price"},
        "maturity_date": {"type": "date", "required": True, "label": "Maturity Date"},
        "credit_rating": {"type": "string", "required": False, "label": "Credit Rating"},
        "is_tax_free": {"type": "boolean", "default": False, "label": "Tax-Free Bond"},
        "units": {"type": "integer", "default": 1, "min": 1, "label": "Units"},
    },
    "govt_bond": {
        "issuer": {"type": "string", "required": False, "default": "Government of India", "label": "Issuer"},
        "isin": {"type": "string", "required": False, "label": "ISIN"},
        "face_value": {"type": "decimal", "required": True, "min": 0, "label": "Face Value"},
        "coupon_rate": {"type": "decimal", "required": True, "min": 0, "label": "Coupon Rate %"},
        "coupon_frequency": {"type": "choice", "choices": ["semi_annual", "annual"], "default": "semi_annual", "label": "Coupon Frequency"},
        "purchase_price": {"type": "decimal", "required": True, "min": 0, "label": "Purchase Price"},
        "current_market_price": {"type": "decimal", "required": False, "min": 0, "label": "Current Market Price"},
        "maturity_date": {"type": "date", "required": True, "label": "Maturity Date"},
        "is_tax_free": {"type": "boolean", "default": False, "label": "Tax-Free Bond"},
        "units": {"type": "integer", "default": 1, "min": 1, "label": "Units"},
    },
    "reit": {
        "units": {"type": "decimal", "required": True, "min": 0, "label": "Units"},
        "avg_buy_price": {"type": "decimal", "required": True, "min": 0, "label": "Avg Buy Price"},
        "current_price": {"type": "decimal", "required": False, "min": 0, "label": "Current Price"},
        "distribution_yield": {"type": "decimal", "required": False, "min": 0, "label": "Annual Distribution Yield %"},
        "exchange": {"type": "choice", "choices": ["BSE", "NSE"], "label": "Exchange"},
    },
    "invit": {
        "units": {"type": "decimal", "required": True, "min": 0, "label": "Units"},
        "avg_buy_price": {"type": "decimal", "required": True, "min": 0, "label": "Avg Buy Price"},
        "current_price": {"type": "decimal", "required": False, "min": 0, "label": "Current Price"},
        "distribution_yield": {"type": "decimal", "required": False, "min": 0, "label": "Annual Distribution Yield %"},
        "exchange": {"type": "choice", "choices": ["BSE", "NSE"], "label": "Exchange"},
    },
    "p2p_lending": {
        "platform": {"type": "string", "required": True, "label": "Platform"},
        "borrower_count": {"type": "integer", "required": False, "min": 0, "label": "Borrower Count"},
        "expected_return_rate": {"type": "decimal", "required": False, "min": 0, "label": "Expected Return %"},
        "tenure_months": {"type": "integer", "required": False, "min": 1, "label": "Tenure (months)"},
        "principal_deployed": {"type": "decimal", "required": True, "min": 0, "label": "Principal Deployed"},
        "interest_earned": {"type": "decimal", "default": 0, "min": 0, "label": "Interest Earned"},
        "defaults_amount": {"type": "decimal", "default": 0, "min": 0, "label": "Defaults Amount"},
    },
    "crypto": {
        "coin_symbol": {"type": "string", "required": True, "label": "Symbol (BTC, ETH, etc.)"},
        "exchange": {"type": "string", "required": False, "label": "Exchange"},
        "quantity": {"type": "decimal", "required": True, "min": 0, "label": "Quantity"},
        "avg_buy_price": {"type": "decimal", "required": True, "min": 0, "label": "Avg Buy Price"},
        "current_price": {"type": "decimal", "required": False, "min": 0, "label": "Current Price"},
        "wallet_type": {"type": "choice", "choices": ["exchange", "hot_wallet", "cold_wallet"], "label": "Wallet Type"},
    },
}


# ---------------------------------------------------------------------------
# Liability metadata schemas (keyed by LiabilityType values)
# ---------------------------------------------------------------------------

LIABILITY_SCHEMAS = {
    "home_loan": {
        "property_address": {"type": "string", "required": False, "label": "Property Address"},
        "property_type": {"type": "choice", "choices": ["residential", "commercial"], "label": "Property Type"},
        "is_self_occupied": {"type": "boolean", "default": True, "label": "Self Occupied"},
        "co_borrower": {"type": "string", "required": False, "label": "Co-Borrower"},
        "loan_account_number": {"type": "string", "required": False, "label": "Loan Account Number"},
        "is_floating_rate": {"type": "boolean", "default": True, "label": "Floating Rate"},
        "benchmark_rate": {"type": "choice", "choices": ["repo_linked", "mclr", "bplr", "fixed"], "default": "repo_linked", "label": "Benchmark Rate"},
        "spread_rate": {"type": "decimal", "required": False, "min": 0, "label": "Spread/Markup %"},
        "sanction_amount": {"type": "decimal", "required": False, "min": 0, "label": "Sanction Amount"},
        "disbursed_amount": {"type": "decimal", "required": False, "min": 0, "label": "Disbursed Amount"},
        "possession_date": {"type": "date", "required": False, "label": "Possession Date"},
        "is_under_construction": {"type": "boolean", "default": False, "label": "Under Construction"},
        "pre_emi_interest": {"type": "decimal", "default": 0, "min": 0, "label": "Pre-EMI Interest Paid"},
        "prepayment_penalty_pct": {"type": "decimal", "default": 0, "min": 0, "max": 100, "label": "Prepayment Penalty %"},
        "foreclosure_processing_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Foreclosure Processing Fee"},
    },
    "lap": {
        "property_address": {"type": "string", "required": False, "label": "Property Address"},
        "property_value": {"type": "decimal", "required": False, "min": 0, "label": "Property Value"},
        "ltv_ratio": {"type": "decimal", "required": False, "min": 0, "max": 100, "label": "LTV %"},
        "loan_account_number": {"type": "string", "required": False, "label": "Loan Account Number"},
        "is_floating_rate": {"type": "boolean", "default": True, "label": "Floating Rate"},
        "purpose": {"type": "choice", "choices": ["business", "personal", "education", "medical", "other"], "label": "Purpose"},
        "prepayment_penalty_pct": {"type": "decimal", "default": 0, "min": 0, "max": 100, "label": "Prepayment Penalty %"},
        "foreclosure_processing_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Foreclosure Processing Fee"},
    },
    "vehicle_loan": {
        "vehicle_type": {"type": "choice", "choices": ["two_wheeler", "car", "commercial"], "required": True, "label": "Vehicle Type"},
        "vehicle_make": {"type": "string", "required": False, "label": "Vehicle Make"},
        "vehicle_model": {"type": "string", "required": False, "label": "Vehicle Model"},
        "registration_number": {"type": "string", "required": False, "label": "Registration Number"},
        "is_new": {"type": "boolean", "default": True, "label": "New Vehicle"},
        "loan_account_number": {"type": "string", "required": False, "label": "Loan Account Number"},
        "dealer_name": {"type": "string", "required": False, "label": "Dealer Name"},
        "down_payment": {"type": "decimal", "default": 0, "min": 0, "label": "Down Payment"},
        "is_ev": {"type": "boolean", "default": False, "label": "Electric Vehicle"},
        "prepayment_penalty_pct": {"type": "decimal", "default": 0, "min": 0, "max": 100, "label": "Prepayment Penalty %"},
        "foreclosure_processing_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Foreclosure Processing Fee"},
    },
    "education_loan": {
        "institution": {"type": "string", "required": False, "label": "Institution"},
        "course": {"type": "string", "required": False, "label": "Course"},
        "student_name": {"type": "string", "required": False, "label": "Student Name"},
        "is_domestic": {"type": "boolean", "default": True, "label": "Domestic Institution"},
        "moratorium_months": {"type": "integer", "default": 12, "min": 0, "label": "Moratorium Period (months)"},
        "moratorium_end_date": {"type": "date", "required": False, "label": "Moratorium End Date"},
        "loan_account_number": {"type": "string", "required": False, "label": "Loan Account Number"},
        "is_collateral_free": {"type": "boolean", "default": False, "label": "Collateral Free"},
        "prepayment_penalty_pct": {"type": "decimal", "default": 0, "min": 0, "max": 100, "label": "Prepayment Penalty %"},
        "foreclosure_processing_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Foreclosure Processing Fee"},
    },
    "personal_loan": {
        "purpose": {"type": "string", "required": False, "label": "Purpose"},
        "loan_account_number": {"type": "string", "required": False, "label": "Loan Account Number"},
        "processing_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Processing Fee"},
        "prepayment_penalty_pct": {"type": "decimal", "default": 0, "min": 0, "max": 100, "label": "Prepayment Penalty %"},
        "foreclosure_processing_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Foreclosure Processing Fee"},
        "is_top_up": {"type": "boolean", "default": False, "label": "Top-up Loan"},
    },
    "gold_loan": {
        "gold_weight_grams": {"type": "decimal", "required": True, "min": 0, "label": "Gold Weight (grams)"},
        "gold_purity": {"type": "choice", "choices": ["24k", "22k", "18k"], "label": "Gold Purity"},
        "pledged_value": {"type": "decimal", "required": False, "min": 0, "label": "Pledged Value"},
        "ltv_ratio": {"type": "decimal", "required": False, "min": 0, "max": 100, "label": "LTV %"},
        "loan_account_number": {"type": "string", "required": False, "label": "Loan Account Number"},
        "is_bullet_repayment": {"type": "boolean", "default": False, "label": "Bullet Repayment"},
    },
    "credit_card": {
        "card_issuer": {"type": "string", "required": False, "label": "Card Issuer"},
        "card_last_four": {"type": "string", "required": False, "label": "Card Last 4 Digits"},
        "credit_limit": {"type": "decimal", "required": False, "min": 0, "label": "Credit Limit"},
        "minimum_payment_pct": {"type": "decimal", "default": 5, "min": 0, "max": 100, "label": "Minimum Payment %"},
        "billing_cycle_date": {"type": "integer", "required": False, "min": 1, "max": 28, "label": "Billing Cycle Date"},
        "annual_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Annual Fee"},
        "has_emi_conversion": {"type": "boolean", "default": False, "label": "Has EMI Conversion"},
    },
    "bnpl": {
        "provider": {"type": "string", "required": True, "label": "Provider"},
        "merchant": {"type": "string", "required": False, "label": "Merchant"},
        "total_installments": {"type": "integer", "required": True, "min": 1, "label": "Total Installments"},
        "installments_paid": {"type": "integer", "default": 0, "min": 0, "label": "Installments Paid"},
        "installment_amount": {"type": "decimal", "required": True, "min": 0, "label": "Installment Amount"},
        "has_interest": {"type": "boolean", "default": False, "label": "Has Interest"},
        "late_fee": {"type": "decimal", "default": 0, "min": 0, "label": "Late Fee"},
    },
    "loan_against_securities": {
        "pledged_securities": {"type": "string", "required": False, "label": "Pledged Securities"},
        "pledged_value": {"type": "decimal", "required": False, "min": 0, "label": "Pledged Value"},
        "ltv_ratio": {"type": "decimal", "required": False, "min": 0, "max": 100, "label": "LTV %"},
        "margin_call_threshold": {"type": "decimal", "required": False, "min": 0, "max": 100, "label": "Margin Call Threshold %"},
        "loan_account_number": {"type": "string", "required": False, "label": "Loan Account Number"},
        "is_overdraft": {"type": "boolean", "default": False, "label": "Overdraft Facility"},
    },
    "informal": {
        "lender_relationship": {"type": "string", "required": False, "label": "Relationship"},
        "has_written_agreement": {"type": "boolean", "default": False, "label": "Written Agreement"},
        "repayment_terms": {"type": "string", "required": False, "label": "Repayment Terms"},
    },
    "other": {},
}


# ---------------------------------------------------------------------------
# Goal metadata schemas (keyed by GoalType values)
# ---------------------------------------------------------------------------

GOAL_SCHEMAS = {
    "emergency_fund": {
        "months_of_expenses": {"type": "integer", "default": 6, "min": 1, "max": 24, "label": "Target Months of Expenses"},
        "monthly_expense_estimate": {"type": "decimal", "required": False, "min": 0, "label": "Monthly Expense Estimate"},
        "auto_calculate_target": {"type": "boolean", "default": True, "label": "Auto-calculate from expense data"},
    },
    "retirement": {
        "target_age": {"type": "integer", "required": True, "min": 30, "max": 100, "label": "Target Retirement Age"},
        "current_age": {"type": "integer", "required": True, "min": 18, "max": 100, "label": "Current Age"},
        "desired_monthly_income": {"type": "decimal", "required": True, "min": 0, "label": "Desired Monthly Income (today's value)"},
        "expected_inflation": {"type": "decimal", "default": 6, "min": 0, "max": 20, "label": "Expected Inflation %"},
        "expected_return_pre": {"type": "decimal", "default": 12, "min": 0, "max": 30, "label": "Expected Return % (pre-retirement)"},
        "expected_return_post": {"type": "decimal", "default": 8, "min": 0, "max": 20, "label": "Expected Return % (post-retirement)"},
        "life_expectancy": {"type": "integer", "default": 85, "min": 50, "max": 120, "label": "Life Expectancy"},
        "existing_retirement_corpus": {"type": "decimal", "default": 0, "min": 0, "label": "Existing Retirement Corpus"},
    },
    "child_education": {
        "child_name": {"type": "string", "required": True, "label": "Child Name"},
        "child_dob": {"type": "date", "required": False, "label": "Child Date of Birth"},
        "education_type": {"type": "choice", "choices": ["school", "undergraduate", "postgraduate", "abroad"], "label": "Education Type"},
        "target_year": {"type": "integer", "required": False, "label": "Target Year"},
        "estimated_cost_today": {"type": "decimal", "required": False, "min": 0, "label": "Estimated Cost (today's value)"},
        "education_inflation": {"type": "decimal", "default": 10, "min": 0, "max": 25, "label": "Education Inflation %"},
    },
    "home_purchase": {
        "target_property_value": {"type": "decimal", "required": False, "min": 0, "label": "Expected Property Value"},
        "down_payment_pct": {"type": "decimal", "default": 20, "min": 0, "max": 100, "label": "Down Payment %"},
        "property_inflation": {"type": "decimal", "default": 8, "min": 0, "max": 25, "label": "Expected Annual Appreciation %"},
        "target_location": {"type": "string", "required": False, "label": "Target Location"},
    },
    "vehicle_purchase": {
        "vehicle_type": {"type": "choice", "choices": ["two_wheeler", "car", "commercial"], "label": "Vehicle Type"},
        "target_vehicle": {"type": "string", "required": False, "label": "Target Vehicle"},
        "expected_price": {"type": "decimal", "required": False, "min": 0, "label": "Expected Price"},
        "down_payment_pct": {"type": "decimal", "default": 20, "min": 0, "max": 100, "label": "Down Payment %"},
        "price_inflation": {"type": "decimal", "default": 5, "min": 0, "max": 20, "label": "Price Inflation %"},
    },
    "wedding": {
        "for_whom": {"type": "string", "required": False, "label": "For Whom"},
        "estimated_guests": {"type": "integer", "required": False, "min": 0, "label": "Estimated Guests"},
        "estimated_cost_today": {"type": "decimal", "required": False, "min": 0, "label": "Estimated Cost (today's value)"},
        "cost_inflation": {"type": "decimal", "default": 8, "min": 0, "max": 25, "label": "Cost Inflation %"},
    },
    "vacation": {
        "destination": {"type": "string", "required": False, "label": "Destination"},
        "travel_month": {"type": "string", "required": False, "label": "Travel Month"},
        "travelers_count": {"type": "integer", "default": 1, "min": 1, "label": "Travelers"},
        "estimated_cost": {"type": "decimal", "required": False, "min": 0, "label": "Estimated Cost"},
    },
    "debt_freedom": {
        "strategy": {"type": "choice", "choices": ["avalanche", "snowball"], "default": "avalanche", "label": "Payoff Strategy"},
        "extra_monthly_payment": {"type": "decimal", "default": 0, "min": 0, "label": "Extra Monthly Payment"},
    },
    "custom": {},
}


# ---------------------------------------------------------------------------
# Recurring rule metadata schemas (keyed by RecurringCategory values)
# ---------------------------------------------------------------------------

RECURRING_SCHEMAS = {
    "salary": {
        "employer_name": {"type": "string", "required": False, "label": "Employer Name"},
        "basic_salary": {"type": "decimal", "required": False, "min": 0, "label": "Basic Salary"},
        "hra": {"type": "decimal", "required": False, "min": 0, "label": "HRA"},
        "special_allowance": {"type": "decimal", "required": False, "min": 0, "label": "Special Allowance"},
        "pf_deduction": {"type": "decimal", "required": False, "min": 0, "label": "PF Deduction"},
        "professional_tax": {"type": "decimal", "required": False, "min": 0, "label": "Professional Tax"},
        "tds": {"type": "decimal", "required": False, "min": 0, "label": "TDS"},
    },
    "rent": {
        "landlord_name": {"type": "string", "required": False, "label": "Landlord Name"},
        "property_address": {"type": "string", "required": False, "label": "Property Address"},
        "hra_exemption_claimed": {"type": "boolean", "default": False, "label": "HRA Exemption Claimed"},
    },
    "emi": {
        "linked_liability_id": {"type": "string", "required": False, "label": "Linked Liability"},
        "auto_record_payment": {"type": "boolean", "default": True, "label": "Auto-record Payment"},
    },
    "sip": {
        "linked_investment_id": {"type": "string", "required": False, "label": "Linked Investment"},
        "auto_record_buy": {"type": "boolean", "default": True, "label": "Auto-record Buy"},
    },
    "insurance_premium": {
        "insurer": {"type": "string", "required": False, "label": "Insurer"},
        "policy_number": {"type": "string", "required": False, "label": "Policy Number"},
        "policy_type": {"type": "choice", "choices": ["term_life", "health", "motor", "home", "ulip", "endowment", "other"], "label": "Policy Type"},
        "sum_assured": {"type": "decimal", "required": False, "min": 0, "label": "Sum Assured"},
        "tax_section": {"type": "choice", "choices": ["80C", "80D", "none"], "default": "none", "label": "Tax Section"},
    },
    "utility": {},
    "subscription": {},
    "freelance": {
        "client_name": {"type": "string", "required": False, "label": "Primary Client"},
        "profession_type": {"type": "string", "required": False, "label": "Profession"},
        "gst_registered": {"type": "boolean", "default": False, "label": "GST Registered"},
        "presumptive_44ada": {"type": "boolean", "default": True, "label": "Presumptive Tax (Sec 44ADA)"},
        "tds_rate": {"type": "decimal", "default": 10, "min": 0, "max": 100, "label": "TDS Rate %"},
        "tds_amount": {"type": "decimal", "default": 0, "min": 0, "label": "Monthly TDS Deducted"},
    },
    "business_income": {
        "business_name": {"type": "string", "required": False, "label": "Business Name"},
        "presumptive_44ad": {"type": "boolean", "default": True, "label": "Presumptive Tax (Sec 44AD)"},
        "digital_receipts": {"type": "boolean", "default": False, "label": "Digital Receipts (6% rate)"},
        "presumptive_pct": {"type": "decimal", "default": 8, "min": 0, "max": 100, "label": "Presumptive Income %"},
        "tds_amount": {"type": "decimal", "default": 0, "min": 0, "label": "Monthly TDS Deducted"},
    },
    "rental_income": {
        "property_address": {"type": "string", "required": False, "label": "Property Address"},
        "municipal_tax_annual": {"type": "decimal", "default": 0, "min": 0, "label": "Annual Municipal Tax"},
        "home_loan_interest": {"type": "decimal", "default": 0, "min": 0, "label": "Annual Home Loan Interest (Sec 24b)"},
        "is_let_out": {"type": "boolean", "default": True, "label": "Let Out Property"},
        "co_owner_share_pct": {"type": "decimal", "default": 100, "min": 0, "max": 100, "label": "Your Share %"},
        "tds_amount": {"type": "decimal", "default": 0, "min": 0, "label": "Monthly TDS Deducted"},
    },
    "dividend_income": {
        "source_company": {"type": "string", "required": False, "label": "Source Company/Fund"},
        "interest_to_earn": {"type": "decimal", "default": 0, "min": 0, "label": "Interest Expense to Earn Dividends"},
        "tds_amount": {"type": "decimal", "default": 0, "min": 0, "label": "TDS Deducted"},
    },
    "interest_income": {
        "source_type": {"type": "choice", "choices": ["fd", "rd", "savings", "bonds", "deposits", "other"], "default": "fd", "label": "Source Type"},
        "institution_name": {"type": "string", "required": False, "label": "Institution Name"},
        "is_senior_citizen": {"type": "boolean", "default": False, "label": "Senior Citizen (higher TDS threshold)"},
        "tds_amount": {"type": "decimal", "default": 0, "min": 0, "label": "TDS Deducted"},
    },
    "capital_gains": {
        "asset_type": {"type": "choice", "choices": ["equity", "debt", "real_estate", "gold", "crypto", "other"], "required": True, "label": "Asset Type"},
        "holding_period_months": {"type": "integer", "required": False, "min": 0, "label": "Holding Period (months)"},
        "tds_amount": {"type": "decimal", "default": 0, "min": 0, "label": "TDS Deducted"},
    },
    "pension": {
        "pension_type": {"type": "choice", "choices": ["employer", "nps", "annuity"], "default": "employer", "label": "Pension Type"},
        "employer_name": {"type": "string", "required": False, "label": "Employer/Provider"},
        "commuted_amount": {"type": "decimal", "default": 0, "min": 0, "label": "Commuted Pension (lump sum)"},
        "tds_amount": {"type": "decimal", "default": 0, "min": 0, "label": "Monthly TDS Deducted"},
    },
    "tax_payment": {
        "linked_income_rule_id": {"type": "string", "required": False, "label": "Linked Income Rule"},
        "tax_strategy": {"type": "choice", "choices": ["monthly", "quarterly", "annual"], "default": "monthly", "label": "Payment Strategy"},
        "annual_tax": {"type": "decimal", "default": 0, "min": 0, "label": "Annual Tax Liability"},
        "tds_accounted": {"type": "decimal", "default": 0, "min": 0, "label": "TDS Already Accounted"},
        "remaining_tax": {"type": "decimal", "default": 0, "min": 0, "label": "Remaining Tax"},
        "regime": {"type": "choice", "choices": ["new", "old"], "default": "new", "label": "Tax Regime"},
        "financial_year": {"type": "integer", "default": 2025, "label": "Financial Year"},
    },
    "maintenance": {},
    "other": {},
}


# ---------------------------------------------------------------------------
# Closure reason mappings (keyed by instrument type)
# ---------------------------------------------------------------------------

INVESTMENT_CLOSURE_REASONS = {
    "stock": ["sold", "transferred", "corporate_action", "delisted", "default", "other"],
    "mutual_fund": ["redeemed", "switched", "transferred", "other"],
    "sip": ["sip_completed", "sip_stopped", "redeemed", "switched", "other"],
    "fixed_deposit": ["matured", "redeemed", "auto_renewed", "other"],
    "recurring_deposit": ["matured", "redeemed", "other"],
    "ppf": ["matured", "redeemed", "other"],
    "epf": ["matured", "redeemed", "transferred", "other"],
    "nps": ["matured", "redeemed", "other"],
    "ssy": ["matured", "redeemed", "other"],
    "scss": ["matured", "redeemed", "other"],
    "nsc": ["matured", "redeemed", "other"],
    "kvp": ["matured", "redeemed", "other"],
    "sgb": ["matured", "sold", "redeemed", "other"],
    "digital_gold": ["sold", "converted", "other"],
    "real_estate": ["sold", "transferred", "other"],
    "ulip": ["matured", "surrendered", "other"],
    "corporate_bond": ["matured", "sold", "default", "other"],
    "govt_bond": ["matured", "sold", "other"],
    "reit": ["sold", "delisted", "transferred", "other"],
    "invit": ["sold", "delisted", "transferred", "other"],
    "p2p_lending": ["matured", "default", "other"],
    "crypto": ["sold", "transferred", "lost_access", "converted", "other"],
}

LIABILITY_CLOSURE_REASONS = {
    "home_loan": ["fully_paid", "foreclosure", "balance_transfer", "written_off", "default", "other"],
    "lap": ["fully_paid", "foreclosure", "balance_transfer", "written_off", "default", "other"],
    "vehicle_loan": ["fully_paid", "foreclosure", "balance_transfer", "collateral_sold", "default", "other"],
    "education_loan": ["fully_paid", "foreclosure", "written_off", "default", "other"],
    "personal_loan": ["fully_paid", "foreclosure", "balance_transfer", "written_off", "settled", "default", "other"],
    "gold_loan": ["fully_paid", "foreclosure", "collateral_sold", "default", "other"],
    "credit_card": ["fully_paid", "card_cancelled", "balance_transfer", "settled", "other"],
    "bnpl": ["fully_paid", "settled", "other"],
    "loan_against_securities": ["fully_paid", "collateral_sold", "default", "other"],
    "informal": ["fully_paid", "forgiven", "settled", "other"],
    "other": ["fully_paid", "other"],
}


def get_closure_reasons(model_type: str, instrument_type: str) -> list:
    """Return applicable closure reasons for a given instrument type."""
    if model_type == "investment":
        return INVESTMENT_CLOSURE_REASONS.get(instrument_type, ["other"])
    elif model_type == "liability":
        return LIABILITY_CLOSURE_REASONS.get(instrument_type, ["other"])
    return ["other"]


# ---------------------------------------------------------------------------
# Top-level accessor
# ---------------------------------------------------------------------------

_REGISTRY = {
    "investment": INVESTMENT_SCHEMAS,
    "liability": LIABILITY_SCHEMAS,
    "goal": GOAL_SCHEMAS,
    "recurring": RECURRING_SCHEMAS,
}


def get_schema(model_type: str, instrument_type: str) -> dict:
    """Return the metadata schema for a given model type and instrument type.

    Returns an empty dict if no schema is defined (metadata is free-form).
    """
    schemas = _REGISTRY.get(model_type, {})
    return schemas.get(instrument_type, {})

"""Investment calculation engines — type-specific returns, projections, and P&L."""
import math
from datetime import date, timedelta
from decimal import Decimal

try:
    from pyxirr import xirr as _pyxirr_xirr
except ImportError:
    _pyxirr_xirr = None


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------

def _d(val, fallback="0") -> Decimal:
    """Coerce to Decimal safely."""
    if val is None:
        return Decimal(fallback)
    return Decimal(str(val))


def _f(val, fallback=0.0) -> float:
    if val is None:
        return fallback
    return float(val)


# ---------------------------------------------------------------------------
# Stock / Equity
# ---------------------------------------------------------------------------

def calculate_stock_pnl(metadata: dict, principal: Decimal, current_value: Decimal, start_date: date | None = None) -> dict:
    qty = _d(metadata.get("quantity"), "1")
    avg_buy = _d(metadata.get("avg_buy_price"), "0")
    cur_price = _d(metadata.get("current_price"))

    invested = avg_buy * qty
    current = cur_price * qty if cur_price > 0 else current_value
    pnl = current - invested
    pnl_pct = float(pnl / invested * 100) if invested > 0 else 0.0

    result = {
        "invested": str(invested),
        "current_value": str(current),
        "pnl": str(pnl),
        "pnl_pct": round(pnl_pct, 2),
    }

    if start_date:
        days_held = (date.today() - start_date).days
        if days_held > 0 and invested > 0:
            years = days_held / 365.25
            cagr = (float(current / invested) ** (1 / years) - 1) * 100 if years > 0 else 0
            result["cagr"] = round(cagr, 2)
            result["days_held"] = days_held

    return result


# ---------------------------------------------------------------------------
# Mutual Fund (lump sum) — CAGR
# ---------------------------------------------------------------------------

def calculate_mf_returns(metadata: dict, principal: Decimal, current_value: Decimal, start_date: date | None = None) -> dict:
    units = _d(metadata.get("units"), "0")
    nav = _d(metadata.get("nav"), "0")
    purchase_nav = _d(metadata.get("purchase_nav"), "0")

    current = units * nav if nav > 0 else current_value
    invested = units * purchase_nav if purchase_nav > 0 else principal
    pnl = current - invested
    pnl_pct = float(pnl / invested * 100) if invested > 0 else 0.0

    result = {
        "invested": str(invested),
        "current_value": str(current),
        "pnl": str(pnl),
        "pnl_pct": round(pnl_pct, 2),
    }

    if start_date and invested > 0 and current > 0:
        years = (date.today() - start_date).days / 365.25
        if years > 0:
            cagr = (float(current / invested) ** (1 / years) - 1) * 100
            result["cagr"] = round(cagr, 2)

    return result


# ---------------------------------------------------------------------------
# SIP — XIRR (requires pyxirr)
# ---------------------------------------------------------------------------

def calculate_sip_xirr(transactions_data: list[dict]) -> dict | None:
    """Calculate XIRR from a list of SIP transactions.

    Each entry: {"date": date, "amount": Decimal, "action": "buy"|"sell"|"dividend"}
    Plus a final entry with the current value as a positive cashflow.
    """
    if _pyxirr_xirr is None:
        return None

    if len(transactions_data) < 2:
        return None

    dates = []
    amounts = []
    for t in transactions_data:
        dates.append(t["date"])
        # Outflows (buys) are negative, inflows (sells/dividends/current value) positive
        if t.get("action") == "buy":
            amounts.append(-float(t["amount"]))
        else:
            amounts.append(float(t["amount"]))

    try:
        rate = _pyxirr_xirr(dates, amounts)
        if rate is not None:
            return {"xirr": round(rate * 100, 2)}
    except Exception:
        pass
    return None


def calculate_sip_projection(metadata: dict) -> dict:
    """Project SIP corpus using future value of annuity formula."""
    sip_amount = _f(metadata.get("sip_amount"), 0)
    total_installments = metadata.get("total_installments")
    completed = metadata.get("completed_installments", 0) or 0
    step_up = _f(metadata.get("step_up_pct"), 0) / 100

    if not total_installments or sip_amount <= 0:
        return {}

    remaining = max(0, total_installments - completed)
    # Assume 12% annual return for projection
    monthly_rate = 0.12 / 12
    corpus = 0.0
    current_sip = sip_amount

    for month in range(1, remaining + 1):
        if step_up > 0 and month > 1 and (month - 1) % 12 == 0:
            current_sip *= (1 + step_up)
        corpus = (corpus + current_sip) * (1 + monthly_rate)

    return {
        "projected_corpus": round(corpus, 2),
        "remaining_installments": remaining,
        "total_investment": round(sip_amount * remaining, 2),
    }


# ---------------------------------------------------------------------------
# Fixed Deposit — Compound Interest
# ---------------------------------------------------------------------------

def calculate_fd_maturity(metadata: dict) -> dict:
    deposit = _f(metadata.get("deposit_amount"), 0)
    rate = _f(metadata.get("interest_rate"), 0) / 100
    tenure_months = metadata.get("tenure_months", 0) or 0

    freq_map = {"monthly": 12, "quarterly": 4, "semi_annual": 2, "annual": 1}
    compounding = metadata.get("compounding_frequency", "quarterly")
    n = freq_map.get(compounding, 4)
    t = tenure_months / 12

    if deposit <= 0 or rate <= 0 or t <= 0:
        return {}

    is_cumulative = metadata.get("is_cumulative", True)
    if is_cumulative:
        maturity = deposit * ((1 + rate / n) ** (n * t))
    else:
        # Non-cumulative: interest paid out periodically
        maturity = deposit  # Principal returned at maturity
        total_interest = deposit * rate * t  # Simple interest approximation for payout
        return {
            "maturity_amount": round(maturity, 2),
            "total_interest": round(total_interest, 2),
            "periodic_interest": round(total_interest / (tenure_months / (12 / n)), 2) if n > 0 else 0,
        }

    total_interest = maturity - deposit
    return {
        "maturity_amount": round(maturity, 2),
        "total_interest": round(total_interest, 2),
    }


# ---------------------------------------------------------------------------
# Recurring Deposit
# ---------------------------------------------------------------------------

def calculate_rd_maturity(metadata: dict) -> dict:
    monthly_deposit = _f(metadata.get("monthly_deposit"), 0)
    rate = _f(metadata.get("interest_rate"), 0) / 100
    tenure_months = metadata.get("tenure_months", 0) or 0

    if monthly_deposit <= 0 or rate <= 0 or tenure_months <= 0:
        return {}

    # Each installment earns interest for remaining months (quarterly compounding)
    quarterly_rate = rate / 4
    total = 0.0
    for i in range(tenure_months):
        remaining_months = tenure_months - i
        remaining_quarters = remaining_months / 3
        total += monthly_deposit * ((1 + quarterly_rate) ** remaining_quarters)

    total_invested = monthly_deposit * tenure_months
    return {
        "maturity_amount": round(total, 2),
        "total_invested": round(total_invested, 2),
        "total_interest": round(total - total_invested, 2),
    }


# ---------------------------------------------------------------------------
# PPF Projection
# ---------------------------------------------------------------------------

def calculate_ppf_projection(metadata: dict, current_balance: Decimal) -> dict:
    rate = _f(metadata.get("interest_rate"), 7.1) / 100
    year_of_opening = metadata.get("year_of_opening")
    extension_blocks = metadata.get("extension_blocks", 0) or 0

    balance = float(current_balance)
    annual_contribution = _f(metadata.get("financial_year_contribution"), 0)

    if not year_of_opening:
        return {"current_balance": round(balance, 2)}

    total_years = 15 + (extension_blocks * 5)
    current_year = date.today().year
    years_completed = current_year - year_of_opening
    years_remaining = max(0, total_years - years_completed)

    # Project forward
    projected_balance = balance
    for _ in range(years_remaining):
        projected_balance = (projected_balance + annual_contribution) * (1 + rate)

    return {
        "current_balance": round(balance, 2),
        "projected_maturity": round(projected_balance, 2),
        "years_remaining": years_remaining,
        "maturity_year": current_year + years_remaining,
    }


# ---------------------------------------------------------------------------
# SGB Returns
# ---------------------------------------------------------------------------

def calculate_sgb_returns(metadata: dict, start_date: date | None = None) -> dict:
    units_grams = _f(metadata.get("units_grams"), 0)
    issue_price = _f(metadata.get("issue_price"), 0)
    current_gold_price = _f(metadata.get("current_gold_price"), 0)
    interest_rate = _f(metadata.get("interest_rate"), 2.5) / 100

    if units_grams <= 0 or issue_price <= 0:
        return {}

    invested = units_grams * issue_price
    current = units_grams * current_gold_price if current_gold_price > 0 else invested

    # Annual coupon income
    annual_coupon = invested * interest_rate

    years_held = 0.0
    if start_date:
        years_held = (date.today() - start_date).days / 365.25

    total_coupon_earned = annual_coupon * years_held if years_held > 0 else 0
    capital_gain = current - invested
    total_return = capital_gain + total_coupon_earned

    return {
        "invested": round(invested, 2),
        "current_value": round(current, 2),
        "capital_gain": round(capital_gain, 2),
        "annual_coupon": round(annual_coupon, 2),
        "total_coupon_earned": round(total_coupon_earned, 2),
        "total_return": round(total_return, 2),
    }


# ---------------------------------------------------------------------------
# Real Estate
# ---------------------------------------------------------------------------

def calculate_real_estate_yield(metadata: dict) -> dict:
    purchase_price = _f(metadata.get("purchase_price"), 0)
    current_value = _f(metadata.get("current_market_value"), 0)
    rental_monthly = _f(metadata.get("rental_income_monthly"), 0)
    property_tax = _f(metadata.get("property_tax_annual"), 0)
    maintenance = _f(metadata.get("maintenance_monthly"), 0)

    if current_value <= 0:
        current_value = purchase_price

    annual_rent = rental_monthly * 12
    annual_expenses = property_tax + (maintenance * 12)
    net_rental = annual_rent - annual_expenses
    gross_yield = (annual_rent / current_value * 100) if current_value > 0 else 0
    net_yield = (net_rental / current_value * 100) if current_value > 0 else 0
    capital_appreciation = current_value - purchase_price

    return {
        "current_value": round(current_value, 2),
        "annual_rental_income": round(annual_rent, 2),
        "annual_expenses": round(annual_expenses, 2),
        "net_rental_income": round(net_rental, 2),
        "gross_yield_pct": round(gross_yield, 2),
        "net_yield_pct": round(net_yield, 2),
        "capital_appreciation": round(capital_appreciation, 2),
    }


# ---------------------------------------------------------------------------
# Bond YTM
# ---------------------------------------------------------------------------

def calculate_bond_ytm(metadata: dict) -> dict:
    face_value = _f(metadata.get("face_value"), 0)
    coupon_rate = _f(metadata.get("coupon_rate"), 0) / 100
    purchase_price = _f(metadata.get("purchase_price"), 0)
    units = metadata.get("units", 1) or 1

    freq_map = {"monthly": 12, "quarterly": 4, "semi_annual": 2, "annual": 1}
    coupon_freq = metadata.get("coupon_frequency", "semi_annual")
    payments_per_year = freq_map.get(coupon_freq, 2)

    maturity_date_str = metadata.get("maturity_date")
    if not maturity_date_str or face_value <= 0 or purchase_price <= 0:
        return {}

    try:
        mat_date = date.fromisoformat(str(maturity_date_str))
    except (ValueError, TypeError):
        return {}

    years_to_maturity = max(0.01, (mat_date - date.today()).days / 365.25)
    coupon_payment = face_value * coupon_rate / payments_per_year
    total_periods = int(years_to_maturity * payments_per_year)

    # Approximate YTM using the approximation formula
    annual_coupon = face_value * coupon_rate
    ytm_approx = (annual_coupon + (face_value - purchase_price) / years_to_maturity) / ((face_value + purchase_price) / 2)

    return {
        "annual_coupon": round(annual_coupon * units, 2),
        "coupon_payment": round(coupon_payment * units, 2),
        "total_periods": total_periods,
        "ytm_approx_pct": round(ytm_approx * 100, 2),
        "years_to_maturity": round(years_to_maturity, 1),
    }


# ---------------------------------------------------------------------------
# Crypto P&L
# ---------------------------------------------------------------------------

def calculate_crypto_pnl(metadata: dict) -> dict:
    quantity = _f(metadata.get("quantity"), 0)
    avg_buy = _f(metadata.get("avg_buy_price"), 0)
    current = _f(metadata.get("current_price"), 0)

    if quantity <= 0 or avg_buy <= 0:
        return {}

    invested = quantity * avg_buy
    current_value = quantity * current if current > 0 else invested
    pnl = current_value - invested
    pnl_pct = (pnl / invested * 100) if invested > 0 else 0
    tax_at_30 = max(0, pnl * 0.30)

    return {
        "invested": round(invested, 2),
        "current_value": round(current_value, 2),
        "pnl": round(pnl, 2),
        "pnl_pct": round(pnl_pct, 2),
        "estimated_tax": round(tax_at_30, 2),
    }


# ---------------------------------------------------------------------------
# Dispatcher: get calculations for any investment type
# ---------------------------------------------------------------------------

def get_investment_calculations(holding) -> dict:
    """Return type-specific calculations for an InvestmentHolding instance."""
    metadata = holding.metadata or {}
    inv_type = holding.investment_type

    if inv_type == "stock":
        return calculate_stock_pnl(metadata, holding.principal_amount, holding.current_value, holding.start_date)
    elif inv_type == "mutual_fund":
        return calculate_mf_returns(metadata, holding.principal_amount, holding.current_value, holding.start_date)
    elif inv_type == "sip":
        result = calculate_sip_projection(metadata)
        # XIRR requires transaction history — caller should pass separately
        return result
    elif inv_type == "fixed_deposit":
        return calculate_fd_maturity(metadata)
    elif inv_type == "recurring_deposit":
        return calculate_rd_maturity(metadata)
    elif inv_type == "ppf":
        return calculate_ppf_projection(metadata, holding.current_value)
    elif inv_type == "sgb":
        return calculate_sgb_returns(metadata, holding.start_date)
    elif inv_type == "real_estate":
        return calculate_real_estate_yield(metadata)
    elif inv_type in ("corporate_bond", "govt_bond"):
        return calculate_bond_ytm(metadata)
    elif inv_type == "crypto":
        return calculate_crypto_pnl(metadata)
    elif inv_type in ("reit", "invit"):
        return calculate_stock_pnl(metadata, holding.principal_amount, holding.current_value, holding.start_date)
    elif inv_type == "digital_gold":
        grams = _f(metadata.get("grams"), 0)
        avg_buy = _f(metadata.get("avg_buy_price_per_gram"), 0)
        cur_price = _f(metadata.get("current_price_per_gram"), 0)
        if grams > 0 and avg_buy > 0:
            invested = grams * avg_buy
            current = grams * cur_price if cur_price > 0 else float(holding.current_value)
            return {
                "invested": round(invested, 2),
                "current_value": round(current, 2),
                "pnl": round(current - invested, 2),
                "pnl_pct": round((current - invested) / invested * 100, 2) if invested > 0 else 0,
            }
    elif inv_type in ("epf", "nps", "ssy", "scss", "nsc", "kvp", "ulip", "p2p_lending"):
        # Basic P&L for these types
        pnl = holding.current_value - holding.principal_amount
        pnl_pct = float(pnl / holding.principal_amount * 100) if holding.principal_amount > 0 else 0
        return {
            "invested": str(holding.principal_amount),
            "current_value": str(holding.current_value),
            "pnl": str(pnl),
            "pnl_pct": round(pnl_pct, 2),
        }

    return {}

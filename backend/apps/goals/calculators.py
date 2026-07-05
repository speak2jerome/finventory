"""Goal calculation engines — retirement corpus, future costs, debt freedom plan."""
import math
from datetime import date
from decimal import Decimal


def _f(val, fallback=0.0) -> float:
    if val is None:
        return fallback
    return float(val)


# ---------------------------------------------------------------------------
# Retirement Corpus Calculator
# ---------------------------------------------------------------------------

def calculate_retirement_corpus(metadata: dict) -> dict:
    """Calculate the corpus needed for retirement and monthly SIP required."""
    target_age = metadata.get("target_age")
    current_age = metadata.get("current_age")
    desired_monthly = _f(metadata.get("desired_monthly_income"), 0)
    inflation = _f(metadata.get("expected_inflation"), 6) / 100
    return_pre = _f(metadata.get("expected_return_pre"), 12) / 100
    return_post = _f(metadata.get("expected_return_post"), 8) / 100
    life_expectancy = metadata.get("life_expectancy", 85) or 85
    existing_corpus = _f(metadata.get("existing_retirement_corpus"), 0)

    if not target_age or not current_age or desired_monthly <= 0:
        return {}

    years_to_retire = target_age - current_age
    retirement_years = life_expectancy - target_age

    if years_to_retire <= 0 or retirement_years <= 0:
        return {}

    # Inflation-adjusted monthly need at retirement
    future_monthly = desired_monthly * ((1 + inflation) ** years_to_retire)
    future_annual = future_monthly * 12

    # Corpus needed: PV of annuity for retirement_years at post-retirement real return
    real_return_post = (1 + return_post) / (1 + inflation) - 1
    if real_return_post > 0:
        corpus_needed = future_annual * (1 - (1 + real_return_post) ** (-retirement_years)) / real_return_post
    else:
        corpus_needed = future_annual * retirement_years

    # Gap after accounting for existing corpus grown to retirement
    existing_at_retirement = existing_corpus * ((1 + return_pre) ** years_to_retire)
    gap = max(0, corpus_needed - existing_at_retirement)

    # Monthly SIP needed to bridge the gap
    monthly_rate = return_pre / 12
    total_months = years_to_retire * 12
    if monthly_rate > 0 and total_months > 0:
        monthly_sip = gap * monthly_rate / (((1 + monthly_rate) ** total_months) - 1)
    else:
        monthly_sip = gap / total_months if total_months > 0 else 0

    return {
        "corpus_needed": round(corpus_needed, 2),
        "future_monthly_need": round(future_monthly, 2),
        "existing_at_retirement": round(existing_at_retirement, 2),
        "gap": round(gap, 2),
        "monthly_sip_needed": round(monthly_sip, 2),
        "years_to_retire": years_to_retire,
    }


# ---------------------------------------------------------------------------
# Future Cost Calculator (Education, Wedding, etc.)
# ---------------------------------------------------------------------------

def calculate_future_cost(
    current_cost: float,
    inflation_rate: float,
    years: int,
) -> dict:
    """Calculate the inflated future cost and monthly savings needed."""
    if current_cost <= 0 or years <= 0:
        return {}

    rate = inflation_rate / 100
    future_cost = current_cost * ((1 + rate) ** years)

    return {
        "future_cost": round(future_cost, 2),
        "inflation_impact": round(future_cost - current_cost, 2),
    }


def calculate_monthly_savings_needed(
    target: float,
    current: float,
    months: int,
    expected_annual_return: float = 0,
) -> dict:
    """Calculate monthly savings needed to reach target using PMT formula."""
    gap = target - current
    if gap <= 0:
        return {"monthly_savings": 0, "already_achieved": True}
    if months <= 0:
        return {"monthly_savings": round(gap, 2), "warning": "No time remaining."}

    monthly_rate = expected_annual_return / 100 / 12
    if monthly_rate > 0:
        monthly = gap * monthly_rate / (((1 + monthly_rate) ** months) - 1)
    else:
        monthly = gap / months

    return {
        "monthly_savings": round(monthly, 2),
        "total_to_save": round(gap, 2),
        "months_remaining": months,
    }


# ---------------------------------------------------------------------------
# Debt Freedom Plan (Avalanche / Snowball)
# ---------------------------------------------------------------------------

def calculate_debt_freedom_plan(
    liabilities: list[dict],
    strategy: str = "avalanche",
    extra_monthly: float = 0,
) -> dict:
    """Project debt payoff timeline using avalanche or snowball strategy.

    liabilities: list of dicts with keys:
        name, current_balance, interest_rate, emi_amount
    """
    if not liabilities:
        return {}

    # Sort by strategy
    debts = []
    for lib in liabilities:
        bal = _f(lib.get("current_balance"), 0)
        rate = _f(lib.get("interest_rate"), 0)
        emi = _f(lib.get("emi_amount"), 0)
        if bal > 0 and emi > 0:
            debts.append({
                "name": lib.get("name", ""),
                "balance": bal,
                "rate": rate,
                "emi": emi,
                "original_balance": bal,
            })

    if not debts:
        return {}

    if strategy == "avalanche":
        # Highest interest rate first
        debts.sort(key=lambda d: d["rate"], reverse=True)
    else:
        # Snowball: lowest balance first
        debts.sort(key=lambda d: d["balance"])

    total_original = sum(d["original_balance"] for d in debts)
    total_emi = sum(d["emi"] for d in debts)
    months = 0
    total_interest_paid = 0.0
    payoff_order = []
    max_months = 600

    while any(d["balance"] > 0 for d in debts) and months < max_months:
        months += 1
        extra_remaining = extra_monthly

        for debt in debts:
            if debt["balance"] <= 0:
                continue

            monthly_rate = debt["rate"] / 100 / 12
            interest = debt["balance"] * monthly_rate
            total_interest_paid += interest

            payment = debt["emi"]
            # Apply extra to the priority debt
            if extra_remaining > 0 and debt is next(
                (d for d in debts if d["balance"] > 0), None
            ):
                payment += extra_remaining
                extra_remaining = 0

            principal = payment - interest
            debt["balance"] = max(0, debt["balance"] - principal)

            if debt["balance"] <= 0 and debt["name"] not in [p["name"] for p in payoff_order]:
                payoff_order.append({
                    "name": debt["name"],
                    "paid_off_month": months,
                })

    return {
        "total_months": months,
        "total_interest_paid": round(total_interest_paid, 2),
        "total_emi_per_month": round(total_emi + extra_monthly, 2),
        "payoff_order": payoff_order,
        "strategy": strategy,
    }


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def get_goal_calculations(goal) -> dict:
    """Return type-specific calculations for a Goal instance."""
    metadata = goal.metadata or {}
    goal_type = getattr(goal, "goal_type", "custom")

    result = {}

    if goal_type == "retirement":
        result = calculate_retirement_corpus(metadata)

    elif goal_type == "child_education":
        cost_today = _f(metadata.get("estimated_cost_today"), 0)
        inflation = _f(metadata.get("education_inflation"), 10)
        target_year = metadata.get("target_year")
        if cost_today > 0 and target_year:
            years = target_year - date.today().year
            if years > 0:
                result = calculate_future_cost(cost_today, inflation, years)

    elif goal_type == "home_purchase":
        prop_value = _f(metadata.get("target_property_value"), 0)
        dp_pct = _f(metadata.get("down_payment_pct"), 20)
        inflation = _f(metadata.get("property_inflation"), 8)
        if prop_value > 0 and goal.target_date:
            years = (goal.target_date - date.today()).days / 365.25
            if years > 0:
                future = calculate_future_cost(prop_value, inflation, int(years))
                future_val = future.get("future_cost", prop_value)
                result = {
                    **future,
                    "down_payment_needed": round(future_val * dp_pct / 100, 2),
                    "loan_amount": round(future_val * (100 - dp_pct) / 100, 2),
                }

    elif goal_type == "wedding":
        cost_today = _f(metadata.get("estimated_cost_today"), 0)
        inflation = _f(metadata.get("cost_inflation"), 8)
        if cost_today > 0 and goal.target_date:
            years = (goal.target_date - date.today()).days / 365.25
            if years > 0:
                result = calculate_future_cost(cost_today, inflation, int(years))

    elif goal_type == "vehicle_purchase":
        price = _f(metadata.get("expected_price"), 0)
        dp_pct = _f(metadata.get("down_payment_pct"), 20)
        inflation = _f(metadata.get("price_inflation"), 5)
        if price > 0 and goal.target_date:
            years = (goal.target_date - date.today()).days / 365.25
            if years > 0:
                future = calculate_future_cost(price, inflation, int(years))
                future_val = future.get("future_cost", price)
                result = {
                    **future,
                    "down_payment_needed": round(future_val * dp_pct / 100, 2),
                }

    # Monthly savings needed (common for all goal types)
    if goal.target_date and goal.target_amount > 0:
        months_left = max(0, (goal.target_date.year - date.today().year) * 12 +
                         (goal.target_date.month - date.today().month))
        if months_left > 0:
            savings_info = calculate_monthly_savings_needed(
                float(goal.target_amount),
                float(goal.current_amount),
                months_left,
                expected_annual_return=10,
            )
            result["savings_plan"] = savings_info

    return result

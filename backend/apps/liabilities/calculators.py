"""Liability calculation engines — amortization, payoff projections, tax benefits."""
import math
from datetime import date
from decimal import Decimal


def _f(val, fallback=0.0) -> float:
    if val is None:
        return fallback
    return float(val)


def _d(val, fallback="0") -> Decimal:
    if val is None:
        return Decimal(fallback)
    return Decimal(str(val))


# ---------------------------------------------------------------------------
# Amortization Schedule
# ---------------------------------------------------------------------------

def generate_amortization_schedule(
    principal: float,
    annual_rate: float,
    tenure_months: int,
    emi: float | None = None,
) -> list[dict]:
    """Generate month-by-month amortization schedule.

    Returns list of dicts:
        month, opening_balance, emi, principal_component, interest_component,
        closing_balance, cumulative_interest
    """
    if principal <= 0 or tenure_months <= 0:
        return []

    monthly_rate = annual_rate / 100 / 12

    # Calculate EMI if not provided
    if emi is None or emi <= 0:
        if monthly_rate > 0:
            emi = principal * monthly_rate * ((1 + monthly_rate) ** tenure_months) / (
                ((1 + monthly_rate) ** tenure_months) - 1
            )
        else:
            emi = principal / tenure_months

    schedule = []
    balance = principal
    cumulative_interest = 0.0

    for month in range(1, tenure_months + 1):
        interest = balance * monthly_rate
        principal_component = emi - interest

        # Last month adjustment
        if month == tenure_months or principal_component >= balance:
            principal_component = balance
            emi_actual = principal_component + interest
        else:
            emi_actual = emi

        closing = balance - principal_component
        cumulative_interest += interest

        schedule.append({
            "month": month,
            "opening_balance": round(balance, 2),
            "emi": round(emi_actual, 2),
            "principal": round(principal_component, 2),
            "interest": round(interest, 2),
            "closing_balance": round(max(0, closing), 2),
            "cumulative_interest": round(cumulative_interest, 2),
        })

        balance = max(0, closing)
        if balance <= 0:
            break

    return schedule


# ---------------------------------------------------------------------------
# Prepayment Impact
# ---------------------------------------------------------------------------

def calculate_prepayment_impact(
    current_balance: float,
    annual_rate: float,
    remaining_months: int,
    emi: float,
    prepay_amount: float,
    strategy: str = "reduce_tenure",
) -> dict:
    """Calculate the impact of a prepayment.

    strategy: "reduce_tenure" or "reduce_emi"
    """
    if current_balance <= 0 or emi <= 0 or remaining_months <= 0:
        return {}

    monthly_rate = annual_rate / 100 / 12
    new_balance = current_balance - prepay_amount

    if new_balance <= 0:
        return {
            "new_balance": 0,
            "months_saved": remaining_months,
            "interest_saved": round(emi * remaining_months - current_balance, 2),
        }

    if strategy == "reduce_tenure":
        # Keep EMI same, reduce tenure
        if monthly_rate > 0 and emi > new_balance * monthly_rate:
            new_tenure = math.ceil(
                -math.log(1 - (new_balance * monthly_rate / emi)) / math.log(1 + monthly_rate)
            )
        else:
            new_tenure = math.ceil(new_balance / emi) if emi > 0 else remaining_months

        months_saved = remaining_months - new_tenure
        old_total_payment = emi * remaining_months
        new_total_payment = emi * new_tenure + prepay_amount
        interest_saved = old_total_payment - new_total_payment

        return {
            "new_balance": round(new_balance, 2),
            "new_tenure_months": new_tenure,
            "months_saved": months_saved,
            "interest_saved": round(max(0, interest_saved), 2),
            "emi_unchanged": round(emi, 2),
        }
    else:
        # Reduce EMI, keep tenure
        if monthly_rate > 0:
            new_emi = new_balance * monthly_rate * ((1 + monthly_rate) ** remaining_months) / (
                ((1 + monthly_rate) ** remaining_months) - 1
            )
        else:
            new_emi = new_balance / remaining_months

        emi_reduction = emi - new_emi
        old_total = emi * remaining_months
        new_total = new_emi * remaining_months + prepay_amount
        interest_saved = old_total - new_total

        return {
            "new_balance": round(new_balance, 2),
            "new_emi": round(new_emi, 2),
            "emi_reduction": round(emi_reduction, 2),
            "interest_saved": round(max(0, interest_saved), 2),
            "tenure_unchanged": remaining_months,
        }


# ---------------------------------------------------------------------------
# Credit Card Payoff
# ---------------------------------------------------------------------------

def calculate_credit_card_payoff(
    balance: float,
    monthly_rate_pct: float,
    min_payment_pct: float = 5,
) -> dict:
    """Calculate months to pay off credit card at minimum payment vs full."""
    if balance <= 0:
        return {}

    monthly_rate = monthly_rate_pct / 100 if monthly_rate_pct > 1 else monthly_rate_pct
    min_pmt_rate = min_payment_pct / 100

    # Minimum payment projection
    bal = balance
    months = 0
    total_paid = 0.0
    max_months = 600  # cap at 50 years

    while bal > 0 and months < max_months:
        interest = bal * monthly_rate
        payment = max(bal * min_pmt_rate, 100)  # Min ₹100 or % of balance
        payment = min(payment, bal + interest)
        principal = payment - interest

        if principal <= 0:
            # Payment doesn't cover interest — infinite payoff
            return {
                "months_at_minimum": None,
                "total_at_minimum": None,
                "warning": "Minimum payment does not cover monthly interest.",
            }

        bal -= principal
        total_paid += payment
        months += 1

    return {
        "months_at_minimum": months,
        "total_at_minimum": round(total_paid, 2),
        "total_interest_at_minimum": round(total_paid - balance, 2),
    }


# ---------------------------------------------------------------------------
# Effective Interest Rate
# ---------------------------------------------------------------------------

def calculate_effective_rate(
    principal: float,
    emi: float,
    tenure_months: int,
    processing_fee: float = 0,
) -> dict:
    """Calculate effective interest rate including processing fee."""
    if principal <= 0 or emi <= 0 or tenure_months <= 0:
        return {}

    total_paid = emi * tenure_months
    total_interest = total_paid - principal
    total_cost = total_interest + processing_fee

    # Flat rate
    flat_rate = (total_interest / principal / (tenure_months / 12)) * 100

    # Effective rate (approximate using Newton's method)
    # We solve for r: P = EMI * [1 - (1+r)^-n] / r
    effective_rate = _solve_for_rate(principal - processing_fee, emi, tenure_months)

    return {
        "total_interest": round(total_interest, 2),
        "total_cost": round(total_cost, 2),
        "flat_rate_pct": round(flat_rate, 2),
        "effective_annual_rate_pct": round(effective_rate * 12 * 100, 2) if effective_rate else None,
    }


def _solve_for_rate(pv: float, pmt: float, n: int, guess: float = 0.01) -> float | None:
    """Newton-Raphson to find monthly rate from PV, PMT, N."""
    rate = guess / 12
    for _ in range(100):
        if rate <= 0:
            rate = 0.0001
        factor = (1 + rate) ** n
        f_val = pmt * (1 - 1 / factor) / rate - pv
        df_val = (pmt / rate) * (n / (factor * (1 + rate)) - (1 - 1 / factor) / rate)
        if abs(df_val) < 1e-12:
            break
        new_rate = rate - f_val / df_val
        if abs(new_rate - rate) < 1e-10:
            return new_rate
        rate = new_rate
    return rate if rate > 0 else None


# ---------------------------------------------------------------------------
# Tax Benefits
# ---------------------------------------------------------------------------

def get_liability_tax_benefit(liability) -> dict:
    """Return applicable tax deductions for a liability."""
    metadata = liability.metadata or {}
    liability_type = liability.liability_type
    benefits = []

    if liability_type == "home_loan":
        is_self_occupied = metadata.get("is_self_occupied", True)
        # Section 80C — principal repayment (max ₹1.5L)
        benefits.append({
            "section": "80C",
            "description": "Principal repayment",
            "max_deduction": 150000,
        })
        # Section 24(b) — interest
        if is_self_occupied:
            benefits.append({
                "section": "24(b)",
                "description": "Home loan interest (self-occupied)",
                "max_deduction": 200000,
            })
        else:
            benefits.append({
                "section": "24(b)",
                "description": "Home loan interest (let-out)",
                "max_deduction": None,  # No limit for let-out
            })

        # Pre-EMI interest
        pre_emi = metadata.get("pre_emi_interest", 0)
        if pre_emi and float(pre_emi) > 0:
            benefits.append({
                "section": "24(b)",
                "description": "Pre-EMI interest (1/5th for 5 years from possession)",
                "annual_deduction": round(float(pre_emi) / 5, 2),
            })

    elif liability_type == "education_loan":
        benefits.append({
            "section": "80E",
            "description": "Education loan interest (no upper limit, 8 years)",
            "max_deduction": None,
        })

    elif liability_type == "vehicle_loan":
        is_ev = metadata.get("is_ev", False)
        if is_ev:
            benefits.append({
                "section": "80EEB",
                "description": "EV loan interest",
                "max_deduction": 150000,
            })

    return {"tax_benefits": benefits}


# ---------------------------------------------------------------------------
# Foreclosure Charges
# ---------------------------------------------------------------------------

def calculate_foreclosure_charges(liability):
    """Calculate foreclosure charges breakdown by liability type."""
    from apps.liabilities.models import LiabilityPayment
    from datetime import date

    metadata = liability.metadata or {}
    balance = float(liability.current_balance)
    rate = float(liability.interest_rate)

    # Accrued interest since last payment
    last_payment = LiabilityPayment.objects.filter(liability=liability).order_by('-date').first()
    if last_payment:
        days_since = (date.today() - last_payment.date).days
    else:
        days_since = (date.today() - liability.start_date).days if liability.start_date else 30
    accrued_interest = round(balance * (rate / 100 / 365) * days_since, 2)

    penalty_pct = float(metadata.get("prepayment_penalty_pct", 0))
    prepayment_penalty = round(balance * penalty_pct / 100, 2)
    processing_fee = float(metadata.get("foreclosure_processing_fee", 0))

    # GST on charges (18%)
    taxable = prepayment_penalty + processing_fee
    gst = round(taxable * 0.18, 2)

    other_charges = []
    lt = liability.liability_type
    if lt == "gold_loan":
        vault = float(metadata.get("vault_charges", 0))
        if vault:
            other_charges.append({"name": "Vault/Locker Charges", "amount": vault})
    elif lt == "credit_card":
        if metadata.get("has_emi_conversion"):
            other_charges.append({"name": "EMI Conversion GST", "amount": round(accrued_interest * 0.18, 2)})

    total = round(balance + accrued_interest + prepayment_penalty + processing_fee + gst + sum(c["amount"] for c in other_charges), 2)

    return {
        "outstanding_principal": round(balance, 2),
        "accrued_interest": accrued_interest,
        "prepayment_penalty": prepayment_penalty,
        "prepayment_penalty_pct": penalty_pct,
        "processing_fee": processing_fee,
        "gst": gst,
        "other_charges": other_charges,
        "total_foreclosure_amount": total,
    }


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def get_liability_calculations(liability) -> dict:
    """Return type-specific calculations for a Liability instance."""
    result = {}
    metadata = liability.metadata or {}

    # Amortization for standard loans
    if liability.liability_type in (
        "home_loan", "lap", "vehicle_loan", "education_loan",
        "personal_loan",
    ):
        if liability.current_balance > 0 and liability.tenure_months:
            emi = float(liability.emi_amount) if liability.emi_amount else None
            schedule = generate_amortization_schedule(
                float(liability.current_balance),
                float(liability.interest_rate),
                liability.tenure_months,
                emi,
            )
            if schedule:
                result["amortization_summary"] = {
                    "total_interest": schedule[-1]["cumulative_interest"],
                    "total_payment": round(sum(r["emi"] for r in schedule), 2),
                    "months_remaining": len(schedule),
                }
                # Only include first 12 months in the response to keep it light
                result["amortization_next_12"] = schedule[:12]

    # Credit card payoff projection
    elif liability.liability_type == "credit_card":
        monthly_rate = float(liability.interest_rate) / 12
        min_pmt = metadata.get("minimum_payment_pct", 5)
        result["payoff_projection"] = calculate_credit_card_payoff(
            float(liability.current_balance),
            monthly_rate,
            float(min_pmt),
        )

    # Tax benefits
    tax = get_liability_tax_benefit(liability)
    if tax.get("tax_benefits"):
        result["tax_benefits"] = tax["tax_benefits"]

    return result

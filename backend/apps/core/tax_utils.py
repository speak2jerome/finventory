"""Tax deduction aggregation and capital gains classification (India)."""
from datetime import date
from decimal import Decimal

from dateutil.relativedelta import relativedelta


def _d(val, fallback="0") -> Decimal:
    if val is None:
        return Decimal(fallback)
    return Decimal(str(val))


def _fy_interest_principal_split(liability, financial_year: int) -> tuple[Decimal, Decimal]:
    """Compute interest + principal for a liability across a specific FY using
    the deterministic amortization schedule.

    Returns ``(interest, principal)`` as Decimals. Returns ``(0, 0)`` if the
    liability lacks the required fields (start_date, EMI, rate, tenure) or if
    the FY window doesn't overlap with the loan's schedule.

    FY window is April 1 of ``financial_year`` to March 31 of ``financial_year + 1``.
    """
    from apps.liabilities.calculators import generate_amortization_schedule

    if (
        not liability.emi_amount
        or not liability.interest_rate
        or not liability.start_date
        or not liability.tenure_months
    ):
        return Decimal("0"), Decimal("0")

    schedule = generate_amortization_schedule(
        principal=float(liability.original_amount or 0),
        annual_rate=float(liability.interest_rate),
        tenure_months=int(liability.tenure_months),
        emi=float(liability.emi_amount),
    )
    if not schedule:
        return Decimal("0"), Decimal("0")

    fy_start = date(financial_year, 4, 1)
    fy_end = date(financial_year + 1, 3, 31)

    total_interest = Decimal("0")
    total_principal = Decimal("0")
    start_date = liability.start_date
    for row in schedule:
        # row['month'] is 1-indexed
        month_date = start_date + relativedelta(months=int(row["month"]) - 1)
        if fy_start <= month_date <= fy_end:
            total_interest += Decimal(str(row["interest"]))
            total_principal += Decimal(str(row["principal"]))
    return total_interest, total_principal


# ---------------------------------------------------------------------------
# Tax Deduction Tracker
# ---------------------------------------------------------------------------

def get_tax_deductions(user, financial_year: int | None = None) -> dict:
    """Aggregate all tax-saving instruments for a user.

    financial_year: e.g. 2025 means FY 2025-26.
    """
    from apps.investments.models import InvestmentHolding
    from apps.liabilities.models import Liability

    if financial_year is None:
        today = date.today()
        financial_year = today.year if today.month >= 4 else today.year - 1

    sections = {
        "80C": {
            "limit": Decimal("150000"),
            "items": [],
            "total": Decimal("0"),
        },
        "80CCD_1B": {
            "limit": Decimal("50000"),
            "items": [],
            "total": Decimal("0"),
        },
        "80D": {
            "limit": Decimal("75000"),  # 25K self + 50K parents (senior)
            "items": [],
            "total": Decimal("0"),
        },
        "80E": {
            "limit": None,  # No upper limit
            "items": [],
            "total": Decimal("0"),
        },
        "24B": {
            "limit": Decimal("200000"),  # Self-occupied; unlimited for let-out
            "items": [],
            "total": Decimal("0"),
        },
    }

    # --- 80C: PPF, EPF, ELSS, Tax-Saver FD, SCSS, NSC, SSY, ULIP, Home loan principal ---
    _80c_types = {
        "ppf": "PPF Contribution",
        "epf": "EPF Employee Contribution",
        "scss": "SCSS Deposit",
        "nsc": "NSC Investment",
        "ssy": "SSY Contribution",
    }

    holdings = InvestmentHolding.objects.filter(
        user=user, is_deleted=False,
    )

    for holding in holdings:
        inv_type = holding.investment_type
        metadata = holding.metadata or {}

        if inv_type in _80c_types:
            # Use financial_year_contribution if available, else principal
            amount = _d(metadata.get("financial_year_contribution")) or holding.principal_amount
            if amount > 0:
                sections["80C"]["items"].append({
                    "source": _80c_types[inv_type],
                    "name": holding.name,
                    "amount": str(amount),
                })
                sections["80C"]["total"] += amount

        elif inv_type == "fixed_deposit" and metadata.get("is_tax_saver"):
            amount = _d(metadata.get("deposit_amount")) or holding.principal_amount
            sections["80C"]["items"].append({
                "source": "Tax Saver FD",
                "name": holding.name,
                "amount": str(amount),
            })
            sections["80C"]["total"] += amount

        elif inv_type == "mutual_fund":
            # ELSS check — fund_category == "equity" is a rough proxy
            # In practice the user marks it; we accept it as 80C
            pass

        elif inv_type == "ulip":
            premium = _d(metadata.get("premium_amount"))
            sum_assured = _d(metadata.get("sum_assured"))
            # 80C applies if premium < 10% of sum assured
            if premium > 0 and (sum_assured <= 0 or premium <= sum_assured * Decimal("0.10")):
                sections["80C"]["items"].append({
                    "source": "ULIP Premium",
                    "name": holding.name,
                    "amount": str(premium),
                })
                sections["80C"]["total"] += premium

        elif inv_type == "nps":
            tier = metadata.get("tier", "tier1")
            employee_contrib = _d(metadata.get("employee_contribution"))
            if tier == "tier1" and employee_contrib > 0:
                # 80CCD(1) goes within 80C limit
                sections["80C"]["items"].append({
                    "source": "NPS Tier-1 (80CCD(1))",
                    "name": holding.name,
                    "amount": str(employee_contrib),
                })
                sections["80C"]["total"] += employee_contrib

                # 80CCD(1B) — additional ₹50K
                additional = min(employee_contrib, Decimal("50000"))
                sections["80CCD_1B"]["items"].append({
                    "source": "NPS Additional (80CCD(1B))",
                    "name": holding.name,
                    "amount": str(additional),
                })
                sections["80CCD_1B"]["total"] += additional

    # --- Liabilities: Home loan (80C principal + 24B interest), Education (80E) ---
    liabilities = Liability.objects.filter(
        user=user, is_active=True, is_deleted=False,
    )

    for liability in liabilities:
        metadata = liability.metadata or {}

        if liability.liability_type == "home_loan":
            # Use deterministic amortization for the requested FY instead of
            # approximating with a single-month snapshot. This is accurate for
            # all loan ages and avoids off-by-years drift.
            annual_interest, annual_principal = _fy_interest_principal_split(
                liability, financial_year,
            )
            if annual_principal > 0 or annual_interest > 0:
                sections["80C"]["items"].append({
                    "source": "Home Loan Principal",
                    "name": liability.name,
                    "amount": str(annual_principal.quantize(Decimal("0.01"))),
                })
                sections["80C"]["total"] += annual_principal

                # 24(b): interest
                is_self = metadata.get("is_self_occupied", True)
                sections["24B"]["items"].append({
                    "source": "Home Loan Interest" + (" (self-occupied)" if is_self else " (let-out)"),
                    "name": liability.name,
                    "amount": str(annual_interest.quantize(Decimal("0.01"))),
                })
                sections["24B"]["total"] += annual_interest

                if not is_self:
                    # No limit for let-out property
                    sections["24B"]["limit"] = None

        elif liability.liability_type == "education_loan":
            if liability.emi_amount and liability.emi_amount > 0:
                monthly_rate = float(liability.interest_rate) / 100 / 12
                interest_portion = float(liability.current_balance) * monthly_rate
                annual_interest = Decimal(str(round(interest_portion * 12, 2)))
                sections["80E"]["items"].append({
                    "source": "Education Loan Interest",
                    "name": liability.name,
                    "amount": str(annual_interest),
                })
                sections["80E"]["total"] += annual_interest

    # --- Compute remaining for each section ---
    for section_key, section in sections.items():
        section["total"] = str(section["total"])
        if section["limit"] is not None:
            remaining = max(Decimal("0"), section["limit"] - Decimal(section["total"]))
            section["remaining"] = str(remaining)
            section["limit"] = str(section["limit"])
        else:
            section["remaining"] = None
            section["limit"] = None

    return sections


# ---------------------------------------------------------------------------
# Capital Gains Classification
# ---------------------------------------------------------------------------

# LTCG thresholds by asset class (months)
_LTCG_THRESHOLDS = {
    # Equity & equity MF: > 12 months
    "stock": 12, "mutual_fund": 12, "sip": 12, "reit": 12, "invit": 12,
    # Debt, bonds, gold, real estate: > 24 months
    "corporate_bond": 12, "govt_bond": 12,
    "digital_gold": 24, "sgb": 24, "real_estate": 24,
    # These don't have standard CG treatment
    "ppf": None, "epf": None, "nps": None, "ssy": None,
    "scss": None, "nsc": None, "kvp": None, "ulip": None,
    # Crypto — flat 30%
    "crypto": None,
    # Others
    "fixed_deposit": None, "recurring_deposit": None, "p2p_lending": None,
}

# Tax rates
_EQUITY_LTCG_RATE = 12.5   # Above ₹1.25L exemption
_EQUITY_STCG_RATE = 20.0
_OTHER_LTCG_RATE = 12.5
_CRYPTO_FLAT_RATE = 30.0
_EQUITY_LTCG_EXEMPTION = 125000  # ₹1.25 Lakh


def classify_capital_gain(
    investment_type: str,
    holding_period_months: int,
    gain_amount: float,
) -> dict:
    """Classify a capital gain as LTCG/STCG with applicable tax rate."""

    # Crypto — always 30% flat
    if investment_type == "crypto":
        tax = max(0, gain_amount) * _CRYPTO_FLAT_RATE / 100
        return {
            "classification": "flat_30",
            "tax_rate": _CRYPTO_FLAT_RATE,
            "taxable_amount": round(max(0, gain_amount), 2),
            "estimated_tax": round(tax, 2),
            "note": "Flat 30% tax on crypto gains. No indexation or set-off allowed.",
        }

    threshold = _LTCG_THRESHOLDS.get(investment_type)
    if threshold is None:
        return {
            "classification": "exempt_or_na",
            "note": f"Capital gains tax not applicable for {investment_type}.",
        }

    is_equity = investment_type in ("stock", "mutual_fund", "sip", "reit", "invit")

    if holding_period_months > threshold:
        # LTCG
        if is_equity:
            taxable = max(0, gain_amount - _EQUITY_LTCG_EXEMPTION)
            tax = taxable * _EQUITY_LTCG_RATE / 100
            return {
                "classification": "LTCG",
                "tax_rate": _EQUITY_LTCG_RATE,
                "exemption": _EQUITY_LTCG_EXEMPTION,
                "taxable_amount": round(taxable, 2),
                "estimated_tax": round(tax, 2),
            }
        else:
            tax = max(0, gain_amount) * _OTHER_LTCG_RATE / 100
            return {
                "classification": "LTCG",
                "tax_rate": _OTHER_LTCG_RATE,
                "taxable_amount": round(max(0, gain_amount), 2),
                "estimated_tax": round(tax, 2),
            }
    else:
        # STCG
        if is_equity:
            tax = max(0, gain_amount) * _EQUITY_STCG_RATE / 100
            return {
                "classification": "STCG",
                "tax_rate": _EQUITY_STCG_RATE,
                "taxable_amount": round(max(0, gain_amount), 2),
                "estimated_tax": round(tax, 2),
            }
        else:
            return {
                "classification": "STCG",
                "tax_rate": None,  # At slab rate
                "taxable_amount": round(max(0, gain_amount), 2),
                "note": "Taxed at income tax slab rate.",
            }

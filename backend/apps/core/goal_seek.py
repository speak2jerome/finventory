"""Goal-seek calculators for what-if financial scenarios."""
import math
from datetime import date
from decimal import Decimal


class LoanGoalSeek:
    """Goal-seek for amortized loans (home, vehicle, education, personal, LAP, gold)."""

    @staticmethod
    def close_by_date(current_balance, annual_rate, current_emi, target_months):
        """How much additional monthly payment to close loan by target date?"""
        if target_months <= 0 or current_balance <= 0:
            return {"error": "Invalid inputs"}
        r = annual_rate / 100 / 12
        if r == 0:
            new_emi = current_balance / target_months
        else:
            new_emi = current_balance * r * (1 + r) ** target_months / ((1 + r) ** target_months - 1)
        additional = max(0, new_emi - current_emi)

        # Interest saved vs original trajectory
        if r > 0 and current_emi > current_balance * r:
            original_months = math.ceil(-math.log(1 - current_balance * r / current_emi) / math.log(1 + r))
        else:
            original_months = target_months
        original_total = current_emi * original_months
        new_total = new_emi * target_months
        interest_saved = max(0, original_total - new_total)

        return {
            "new_emi": round(new_emi, 2),
            "additional_monthly": round(additional, 2),
            "total_extra_outflow": round(additional * target_months, 2),
            "interest_saved": round(interest_saved, 2),
            "target_months": target_months,
        }

    @staticmethod
    def extra_monthly_payment(current_balance, annual_rate, remaining_months, current_emi, extra_amount):
        """Impact of paying extra each month on tenure and interest."""
        if extra_amount <= 0 or current_balance <= 0:
            return {"error": "Invalid inputs"}
        r = annual_rate / 100 / 12
        new_payment = current_emi + extra_amount

        if r == 0:
            new_months = math.ceil(current_balance / new_payment)
        elif new_payment <= current_balance * r:
            return {"error": "Extra payment insufficient to cover interest"}
        else:
            new_months = math.ceil(-math.log(1 - current_balance * r / new_payment) / math.log(1 + r))

        months_saved = remaining_months - new_months
        original_interest = current_emi * remaining_months - current_balance
        new_interest = new_payment * new_months - current_balance
        interest_saved = original_interest - new_interest

        return {
            "new_tenure_months": new_months,
            "months_saved": max(0, months_saved),
            "years_saved": round(max(0, months_saved) / 12, 1),
            "interest_saved": round(max(0, interest_saved), 2),
            "interest_saved_pct": round(max(0, interest_saved) / max(1, original_interest) * 100, 1),
        }

    @staticmethod
    def lump_sum_prepayment(current_balance, annual_rate, remaining_months, current_emi, prepay_amount, strategy="reduce_tenure"):
        """Impact of a lump sum prepayment."""
        if prepay_amount <= 0 or prepay_amount > current_balance:
            return {"error": "Invalid prepayment amount"}
        r = annual_rate / 100 / 12
        new_balance = current_balance - prepay_amount

        if new_balance <= 0:
            return {"new_balance": 0, "months_saved": remaining_months, "interest_saved": round(current_emi * remaining_months - current_balance, 2)}

        if strategy == "reduce_tenure":
            if r == 0:
                new_months = math.ceil(new_balance / current_emi)
            elif current_emi <= new_balance * r:
                return {"error": "EMI cannot service remaining balance"}
            else:
                new_months = math.ceil(-math.log(1 - new_balance * r / current_emi) / math.log(1 + r))
            months_saved = remaining_months - new_months
            interest_saved = (current_emi * remaining_months) - (current_emi * new_months + prepay_amount)
            return {
                "new_balance": round(new_balance, 2),
                "new_tenure_months": new_months,
                "months_saved": max(0, months_saved),
                "years_saved": round(max(0, months_saved) / 12, 1),
                "interest_saved": round(max(0, interest_saved), 2),
                "strategy": "reduce_tenure",
            }
        else:  # reduce_emi
            if r == 0:
                new_emi = new_balance / remaining_months
            else:
                new_emi = new_balance * r * (1 + r) ** remaining_months / ((1 + r) ** remaining_months - 1)
            emi_reduction = current_emi - new_emi
            interest_saved = (current_emi * remaining_months) - (new_emi * remaining_months + prepay_amount)
            return {
                "new_balance": round(new_balance, 2),
                "new_emi": round(new_emi, 2),
                "emi_reduction": round(emi_reduction, 2),
                "interest_saved": round(max(0, interest_saved), 2),
                "strategy": "reduce_emi",
            }

    @staticmethod
    def schedule_with_overrides(liability, overrides):
        """Generate a complete 3-segment schedule with what-if parameters."""
        from apps.core.schedule_engine import LiabilityScheduleEngine
        engine = LiabilityScheduleEngine(liability)
        return engine.generate(overrides=overrides)

    @staticmethod
    def restructure_emi(current_balance, annual_rate, desired_emi):
        """What tenure if EMI changes to desired amount?"""
        if desired_emi <= 0 or current_balance <= 0:
            return {"error": "Invalid inputs"}
        r = annual_rate / 100 / 12
        if r == 0:
            new_tenure = math.ceil(current_balance / desired_emi)
        elif desired_emi <= current_balance * r:
            return {"error": "EMI too low to cover interest"}
        else:
            new_tenure = math.ceil(-math.log(1 - current_balance * r / desired_emi) / math.log(1 + r))

        total_interest = desired_emi * new_tenure - current_balance
        return {
            "new_tenure_months": new_tenure,
            "new_tenure_years": round(new_tenure / 12, 1),
            "total_interest": round(total_interest, 2),
            "total_payment": round(desired_emi * new_tenure, 2),
        }


class CreditCardGoalSeek:
    """Goal-seek for revolving credit (credit card, BNPL)."""

    @staticmethod
    def payoff_in_months(balance, annual_rate, target_months):
        """Monthly payment needed to clear balance in X months."""
        if target_months <= 0 or balance <= 0:
            return {"error": "Invalid inputs"}
        r = annual_rate / 100 / 12
        if r == 0:
            payment = balance / target_months
        else:
            payment = balance * r * (1 + r) ** target_months / ((1 + r) ** target_months - 1)
        total_interest = payment * target_months - balance
        return {
            "monthly_payment": round(payment, 2),
            "total_interest": round(total_interest, 2),
            "total_payment": round(payment * target_months, 2),
        }

    @staticmethod
    def payoff_with_amount(balance, annual_rate, monthly_payment):
        """How many months to clear balance with fixed monthly payment."""
        if monthly_payment <= 0 or balance <= 0:
            return {"error": "Invalid inputs"}
        r = annual_rate / 100 / 12
        if r > 0 and monthly_payment <= balance * r:
            return {"error": "Payment does not cover monthly interest"}

        months = 0
        remaining = balance
        total_interest = 0
        while remaining > 0 and months < 600:
            interest = remaining * r
            total_interest += interest
            principal = min(monthly_payment - interest, remaining)
            remaining -= principal
            months += 1

        return {
            "months_to_payoff": months,
            "years_to_payoff": round(months / 12, 1),
            "total_interest": round(total_interest, 2),
            "total_payment": round(balance + total_interest, 2),
        }


class SIPGoalSeek:
    """Goal-seek for SIP and mutual fund investments."""

    @staticmethod
    def reach_corpus_by_date(target_corpus, months, current_value, expected_annual_return):
        """Monthly SIP needed to reach target corpus by date."""
        if months <= 0 or target_corpus <= 0:
            return {"error": "Invalid inputs"}
        r = expected_annual_return / 100 / 12

        fv_existing = current_value * (1 + r) ** months if r > 0 else current_value
        gap = target_corpus - fv_existing

        if gap <= 0:
            return {
                "monthly_sip_needed": 0,
                "message": "Current investments will exceed target",
                "projected_from_existing": round(fv_existing, 2),
            }

        if r == 0:
            sip = gap / months
        else:
            sip = gap * r / ((1 + r) ** months - 1)

        return {
            "monthly_sip_needed": round(sip, 2),
            "total_sip_investment": round(sip * months, 2),
            "corpus_from_existing": round(fv_existing, 2),
            "corpus_from_new_sips": round(gap, 2),
            "expected_return_rate": expected_annual_return,
        }

    @staticmethod
    def step_up_projection(current_sip, step_up_pct, months_remaining, expected_annual_return, current_value=0):
        """Projected corpus with annual step-up in SIP."""
        if months_remaining <= 0:
            return {"error": "Invalid inputs"}
        r = expected_annual_return / 100 / 12
        corpus = current_value
        sip = current_sip
        total_invested = 0

        for month in range(1, months_remaining + 1):
            if month > 1 and (month - 1) % 12 == 0:
                sip *= (1 + step_up_pct / 100)
            corpus = (corpus + sip) * (1 + r)
            total_invested += sip

        return {
            "projected_corpus": round(corpus, 2),
            "total_invested": round(total_invested, 2),
            "wealth_gain": round(corpus - total_invested, 2),
            "final_monthly_sip": round(sip, 2),
        }

    @staticmethod
    def time_to_target(current_sip, current_value, target_amount, expected_annual_return):
        """Estimated months to reach target amount."""
        if target_amount <= 0 or (current_sip <= 0 and current_value <= 0):
            return {"error": "Invalid inputs"}
        r = expected_annual_return / 100 / 12
        corpus = current_value
        months = 0

        while corpus < target_amount and months < 600:
            corpus = (corpus + current_sip) * (1 + r)
            months += 1

        if months >= 600:
            return {"error": "Target unreachable in 50 years"}

        target_date = date.today()
        target_date = date(target_date.year + months // 12, ((target_date.month - 1 + months % 12) % 12) + 1, 1)

        return {
            "months_to_target": months,
            "years_to_target": round(months / 12, 1),
            "estimated_date": target_date.isoformat(),
            "total_invested": round(current_sip * months + current_value, 2),
        }


class DepositGoalSeek:
    """Goal-seek for fixed and recurring deposits."""

    FREQ_MAP = {"monthly": 12, "quarterly": 4, "semi_annual": 2, "annual": 1}

    @staticmethod
    def reverse_fd(target_maturity, annual_rate, tenure_months, compounding_freq="quarterly"):
        """How much to deposit to get target maturity amount."""
        if target_maturity <= 0 or tenure_months <= 0:
            return {"error": "Invalid inputs"}
        n = DepositGoalSeek.FREQ_MAP.get(compounding_freq, 4)
        r = annual_rate / 100
        t = tenure_months / 12
        deposit = target_maturity / (1 + r / n) ** (n * t)
        return {
            "required_deposit": round(deposit, 2),
            "interest_earned": round(target_maturity - deposit, 2),
            "effective_rate": round((target_maturity / deposit - 1) * 100, 2),
        }

    @staticmethod
    def rate_change_impact(deposit, current_rate, new_rate, tenure_months, compounding_freq="quarterly"):
        """Impact of interest rate change on FD maturity."""
        if deposit <= 0 or tenure_months <= 0:
            return {"error": "Invalid inputs"}
        n = DepositGoalSeek.FREQ_MAP.get(compounding_freq, 4)
        t = tenure_months / 12
        current_maturity = deposit * (1 + current_rate / 100 / n) ** (n * t)
        new_maturity = deposit * (1 + new_rate / 100 / n) ** (n * t)
        change = new_maturity - current_maturity
        return {
            "current_maturity": round(current_maturity, 2),
            "new_maturity": round(new_maturity, 2),
            "change_amount": round(change, 2),
            "change_pct": round(change / current_maturity * 100, 2) if current_maturity else 0,
        }


class TaxSavingGoalSeek:
    """Goal-seek for tax-saving instruments (PPF, NPS, SSY, SCSS, NSC, EPF)."""

    @staticmethod
    def maximize_80c(current_fy_investments):
        """How much more to invest to maximize Section 80C deduction."""
        limit = 150000
        remaining = max(0, limit - current_fy_investments)
        tax_saved_30 = round(remaining * 0.3, 2)
        tax_saved_20 = round(remaining * 0.2, 2)
        return {
            "section_80c_limit": limit,
            "current_fy_invested": round(current_fy_investments, 2),
            "remaining_space": round(remaining, 2),
            "tax_saved_at_30pct": tax_saved_30,
            "tax_saved_at_20pct": tax_saved_20,
        }

    @staticmethod
    def contribution_projection(current_balance, current_annual, new_annual, annual_rate, years_remaining):
        """Compare corpus at current vs increased contribution."""
        if years_remaining <= 0:
            return {"error": "Invalid inputs"}
        r = annual_rate / 100

        corpus_current = current_balance
        corpus_new = current_balance
        for _ in range(years_remaining):
            corpus_current = (corpus_current + current_annual) * (1 + r)
            corpus_new = (corpus_new + new_annual) * (1 + r)

        return {
            "corpus_at_current": round(corpus_current, 2),
            "corpus_at_new": round(corpus_new, 2),
            "additional_corpus": round(corpus_new - corpus_current, 2),
            "extra_annual_investment": round(new_annual - current_annual, 2),
            "total_extra_invested": round((new_annual - current_annual) * years_remaining, 2),
        }


class RealEstateGoalSeek:
    """Goal-seek for real estate investments."""

    @staticmethod
    def target_yield(market_value, target_yield_pct, annual_expenses=0, current_monthly_rental=0):
        """Required rental income for target yield."""
        if market_value <= 0:
            return {"error": "Invalid inputs"}
        required_annual = market_value * target_yield_pct / 100 + annual_expenses
        required_monthly = required_annual / 12
        increase_needed = required_monthly - current_monthly_rental
        return {
            "required_monthly_rental": round(required_monthly, 2),
            "current_monthly_rental": round(current_monthly_rental, 2),
            "increase_needed": round(max(0, increase_needed), 2),
            "increase_pct": round(increase_needed / max(1, current_monthly_rental) * 100, 1) if current_monthly_rental > 0 else None,
        }

    @staticmethod
    def break_even(purchase_price, annual_appreciation_pct, monthly_rental=0, annual_expenses=0):
        """Years to recover total investment cost."""
        if purchase_price <= 0:
            return {"error": "Invalid inputs"}
        annual_net_rental = monthly_rental * 12 - annual_expenses
        cumulative = 0
        value = purchase_price
        for year in range(1, 51):
            value *= (1 + annual_appreciation_pct / 100)
            capital_gain = value - purchase_price
            cumulative += annual_net_rental
            total_return = capital_gain + cumulative
            if total_return >= purchase_price:
                return {
                    "years_to_breakeven": year,
                    "total_rental_earned": round(cumulative, 2),
                    "capital_appreciation": round(capital_gain, 2),
                    "property_value_at_breakeven": round(value, 2),
                }
        return {"error": "Break-even not achieved in 50 years"}


class PortfolioGoalSeek:
    """Goal-seek for stocks, crypto, REITs, InvITs, digital gold, SGB."""

    @staticmethod
    def reach_target(current_value, target_value, expected_annual_return, years):
        """Additional investment needed to reach target portfolio value."""
        if target_value <= 0 or years <= 0:
            return {"error": "Invalid inputs"}
        r = expected_annual_return / 100
        months = int(years * 12)
        r_monthly = r / 12

        fv_existing = current_value * (1 + r) ** years
        gap = target_value - fv_existing

        if gap <= 0:
            return {
                "additional_needed": 0,
                "monthly_sip_needed": 0,
                "message": "Current holdings will exceed target",
                "projected_from_existing": round(fv_existing, 2),
            }

        lump_sum = gap / (1 + r) ** years
        if r_monthly > 0:
            monthly_sip = gap * r_monthly / ((1 + r_monthly) ** months - 1)
        else:
            monthly_sip = gap / months

        return {
            "additional_lump_sum": round(lump_sum, 2),
            "monthly_sip_needed": round(monthly_sip, 2),
            "projected_from_existing": round(fv_existing, 2),
            "gap_to_fill": round(gap, 2),
        }


# Dispatcher: routes instrument type to the right calculator
def run_goal_seek(instrument_type, scenario, instrument_data, params):
    """Run a goal-seek scenario for a given instrument."""
    # This is called by the API views. instrument_data contains current values from the DB.
    # params contains user-provided goal-seek inputs.

    calculators = {
        # Loan scenarios
        "close_by_date": lambda: LoanGoalSeek.close_by_date(
            current_balance=instrument_data["current_balance"],
            annual_rate=instrument_data["interest_rate"],
            current_emi=instrument_data.get("emi_amount", 0),
            target_months=params["target_months"],
        ),
        "extra_payment": lambda: LoanGoalSeek.extra_monthly_payment(
            current_balance=instrument_data["current_balance"],
            annual_rate=instrument_data["interest_rate"],
            remaining_months=instrument_data.get("remaining_months", 0),
            current_emi=instrument_data.get("emi_amount", 0),
            extra_amount=params["extra_amount"],
        ),
        "lump_sum_prepay": lambda: LoanGoalSeek.lump_sum_prepayment(
            current_balance=instrument_data["current_balance"],
            annual_rate=instrument_data["interest_rate"],
            remaining_months=instrument_data.get("remaining_months", 0),
            current_emi=instrument_data.get("emi_amount", 0),
            prepay_amount=params["prepay_amount"],
            strategy=params.get("strategy", "reduce_tenure"),
        ),
        "restructure_emi": lambda: LoanGoalSeek.restructure_emi(
            current_balance=instrument_data["current_balance"],
            annual_rate=instrument_data["interest_rate"],
            desired_emi=params["desired_emi"],
        ),
        # Credit card scenarios
        "payoff_in_months": lambda: CreditCardGoalSeek.payoff_in_months(
            balance=instrument_data["current_balance"],
            annual_rate=instrument_data["interest_rate"],
            target_months=params["target_months"],
        ),
        "payoff_with_amount": lambda: CreditCardGoalSeek.payoff_with_amount(
            balance=instrument_data["current_balance"],
            annual_rate=instrument_data["interest_rate"],
            monthly_payment=params["monthly_payment"],
        ),
        # SIP scenarios
        "reach_corpus": lambda: SIPGoalSeek.reach_corpus_by_date(
            target_corpus=params["target_corpus"],
            months=params["target_months"],
            current_value=instrument_data.get("current_value", 0),
            expected_annual_return=params.get("expected_return", instrument_data.get("expected_return_rate", 12)),
        ),
        "step_up_projection": lambda: SIPGoalSeek.step_up_projection(
            current_sip=instrument_data.get("sip_amount", instrument_data.get("recurring_amount", 0)),
            step_up_pct=params["step_up_pct"],
            months_remaining=params["months"],
            expected_annual_return=params.get("expected_return", 12),
            current_value=instrument_data.get("current_value", 0),
        ),
        "time_to_target": lambda: SIPGoalSeek.time_to_target(
            current_sip=instrument_data.get("sip_amount", instrument_data.get("recurring_amount", 0)),
            current_value=instrument_data.get("current_value", 0),
            target_amount=params["target_amount"],
            expected_annual_return=params.get("expected_return", 12),
        ),
        # Deposit scenarios
        "reverse_deposit": lambda: DepositGoalSeek.reverse_fd(
            target_maturity=params["target_maturity"],
            annual_rate=instrument_data.get("interest_rate", instrument_data.get("metadata", {}).get("interest_rate", 7)),
            tenure_months=params.get("tenure_months", instrument_data.get("metadata", {}).get("tenure_months", 12)),
            compounding_freq=instrument_data.get("metadata", {}).get("compounding_frequency", "quarterly"),
        ),
        "rate_change": lambda: DepositGoalSeek.rate_change_impact(
            deposit=instrument_data.get("metadata", {}).get("deposit_amount", instrument_data.get("principal_amount", 0)),
            current_rate=instrument_data.get("metadata", {}).get("interest_rate", 7),
            new_rate=params["new_rate"],
            tenure_months=instrument_data.get("metadata", {}).get("tenure_months", 12),
            compounding_freq=instrument_data.get("metadata", {}).get("compounding_frequency", "quarterly"),
        ),
        # Tax saving scenarios
        "maximize_80c": lambda: TaxSavingGoalSeek.maximize_80c(
            current_fy_investments=params.get("current_fy_80c", instrument_data.get("metadata", {}).get("financial_year_contribution", 0)),
        ),
        "contribution_projection": lambda: TaxSavingGoalSeek.contribution_projection(
            current_balance=instrument_data.get("current_value", 0),
            current_annual=instrument_data.get("metadata", {}).get("financial_year_contribution", 0),
            new_annual=params["new_annual_contribution"],
            annual_rate=instrument_data.get("metadata", {}).get("interest_rate", 7.1),
            years_remaining=params.get("years", 15),
        ),
        # Real estate scenarios
        "target_yield": lambda: RealEstateGoalSeek.target_yield(
            market_value=instrument_data.get("metadata", {}).get("current_market_value", instrument_data.get("current_value", 0)),
            target_yield_pct=params["target_yield_pct"],
            annual_expenses=instrument_data.get("metadata", {}).get("property_tax_annual", 0) + instrument_data.get("metadata", {}).get("maintenance_monthly", 0) * 12,
            current_monthly_rental=instrument_data.get("metadata", {}).get("rental_income_monthly", 0),
        ),
        "break_even": lambda: RealEstateGoalSeek.break_even(
            purchase_price=instrument_data.get("metadata", {}).get("purchase_price", instrument_data.get("principal_amount", 0)),
            annual_appreciation_pct=params.get("appreciation_rate", 8),
            monthly_rental=instrument_data.get("metadata", {}).get("rental_income_monthly", 0),
            annual_expenses=instrument_data.get("metadata", {}).get("property_tax_annual", 0) + instrument_data.get("metadata", {}).get("maintenance_monthly", 0) * 12,
        ),
        # Portfolio scenarios
        "reach_target": lambda: PortfolioGoalSeek.reach_target(
            current_value=instrument_data.get("current_value", 0),
            target_value=params["target_value"],
            expected_annual_return=params.get("expected_return", 12),
            years=params["years"],
        ),
    }

    calc = calculators.get(scenario)
    if not calc:
        return {"error": f"Unknown scenario: {scenario}"}

    try:
        return calc()
    except (ValueError, ZeroDivisionError, KeyError) as e:
        return {"error": str(e)}

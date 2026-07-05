"""
Hybrid Schedule Engine -- lazily generates 3-segment financial schedules.

Segments:
1. Simulated (LSD -> ARSD): Reconstructed from deterministic assumptions
2. Actual (ARSD -> Latest): Real recorded payments
3. Projected (Latest -> End): Forward projection from current state

Each row: {month_num, date, opening_balance, emi, principal, interest,
           closing_balance, source, cumulative_interest, cumulative_principal,
           adjustment, flags}
"""
from __future__ import annotations

from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from decimal import Decimal
import math


class LiabilityScheduleEngine:
    """Generates a 3-segment repayment schedule for a Liability."""

    RECONCILIATION_THRESHOLD = 100  # INR

    def __init__(self, liability):
        from apps.liabilities.models import LiabilityPayment

        self.liability = liability
        self.payments = list(
            LiabilityPayment.objects.filter(
                liability=liability
            ).order_by("date")
        )
        self.lsd = liability.start_date  # Loan Start Date
        self.arsd = (
            self.payments[0].date if self.payments else None
        )  # App Record Start Date

    def generate(self, overrides=None):
        """Generate full 3-segment schedule.

        overrides: {
            custom_emi: float,
            custom_rate: float,
            extra_monthly: float,
            lump_sum_prepayments: [{date: str, amount: float}, ...],
        }
        """
        overrides = overrides or {}

        original_principal = float(self.liability.original_amount)
        rate = overrides.get(
            "custom_rate", float(self.liability.interest_rate)
        )
        tenure = self.liability.tenure_months or 240
        emi = overrides.get("custom_emi")
        if emi is None:
            emi = (
                float(self.liability.emi_amount)
                if self.liability.emi_amount
                else None
            )
        extra_monthly = overrides.get("extra_monthly", 0)

        # Calculate EMI if not provided
        if not emi or emi <= 0:
            monthly_rate = rate / 100 / 12
            if monthly_rate > 0:
                emi = (
                    original_principal
                    * monthly_rate
                    * ((1 + monthly_rate) ** tenure)
                    / (((1 + monthly_rate) ** tenure) - 1)
                )
            else:
                emi = original_principal / tenure if tenure > 0 else 0

        schedule = []
        reconciliation = None
        month_num = 0
        cumulative_interest = 0.0
        cumulative_principal = 0.0

        # --- SEGMENT 1: Simulated (LSD -> ARSD) ---
        simulated_rows = []
        if self.lsd:
            sim_balance = original_principal
            sim_monthly_rate = rate / 100 / 12
            sim_end = self.arsd or date.today()

            current_date = self.lsd
            while current_date < sim_end and sim_balance > 0:
                month_num += 1
                interest = sim_balance * sim_monthly_rate
                principal_comp = emi - interest

                if principal_comp >= sim_balance:
                    principal_comp = sim_balance
                    actual_emi = principal_comp + interest
                else:
                    actual_emi = emi

                closing = max(0, sim_balance - principal_comp)
                cumulative_interest += interest
                cumulative_principal += principal_comp

                simulated_rows.append(
                    {
                        "month_num": month_num,
                        "date": current_date.isoformat(),
                        "opening_balance": round(sim_balance, 2),
                        "emi": round(actual_emi, 2),
                        "principal": round(principal_comp, 2),
                        "interest": round(interest, 2),
                        "closing_balance": round(closing, 2),
                        "source": "simulated",
                        "cumulative_interest": round(cumulative_interest, 2),
                        "cumulative_principal": round(
                            cumulative_principal, 2
                        ),
                        "adjustment": None,
                        "flags": [],
                    }
                )

                sim_balance = closing
                current_date += relativedelta(months=1)

        schedule.extend(simulated_rows)

        # --- RECONCILIATION at ARSD ---
        if simulated_rows and self.payments:
            simulated_closing = simulated_rows[-1]["closing_balance"]
            # Reconstruct actual opening: sum all actual principal payments + current_balance
            total_actual_principal = sum(
                float(p.principal_amount) for p in self.payments
            )
            actual_opening = (
                float(self.liability.current_balance) + total_actual_principal
            )

            diff = round(simulated_closing - actual_opening, 2)
            if abs(diff) > self.RECONCILIATION_THRESHOLD:
                reason = (
                    "Balance mismatch at transition. Possible charges, fees, "
                    "rate changes, or pre-EMI interest not captured."
                )
                reconciliation = {
                    "simulated_closing": round(simulated_closing, 2),
                    "actual_opening": round(actual_opening, 2),
                    "adjustment": round(diff, 2),
                    "reason": reason,
                }

        # --- SEGMENT 2: Actual (recorded payments) ---
        actual_rows = []
        if self.payments:
            if simulated_rows:
                running_balance = simulated_rows[-1]["closing_balance"]
                if reconciliation:
                    running_balance = reconciliation["actual_opening"]
            else:
                running_balance = original_principal

            prev_date = self.arsd
            expected_emi = emi

            for payment in self.payments:
                month_num += 1
                p_principal = float(payment.principal_amount)
                p_interest = float(payment.interest_amount)
                p_amount = float(payment.amount)
                p_date = payment.date

                # Detect gaps (missing months)
                if prev_date:
                    months_gap = (p_date.year - prev_date.year) * 12 + (
                        p_date.month - prev_date.month
                    )
                    if months_gap > 1:
                        for gap_i in range(1, months_gap):
                            gap_date = prev_date + relativedelta(
                                months=gap_i
                            )
                            schedule.append(
                                {
                                    "month_num": month_num,
                                    "date": gap_date.isoformat(),
                                    "opening_balance": round(
                                        running_balance, 2
                                    ),
                                    "emi": 0,
                                    "principal": 0,
                                    "interest": 0,
                                    "closing_balance": round(
                                        running_balance, 2
                                    ),
                                    "source": "actual",
                                    "cumulative_interest": round(
                                        cumulative_interest, 2
                                    ),
                                    "cumulative_principal": round(
                                        cumulative_principal, 2
                                    ),
                                    "adjustment": None,
                                    "flags": ["missing_emi"],
                                }
                            )
                            month_num += 1

                # Detect flags
                flags = []
                if p_amount > 0 and abs(p_amount - expected_emi) > 100:
                    if p_amount > expected_emi * 1.5:
                        flags.append("prepayment")
                    elif p_amount < expected_emi * 0.8:
                        flags.append("partial_payment")

                closing = max(0, running_balance - p_principal)
                cumulative_interest += p_interest
                cumulative_principal += p_principal

                actual_rows.append(
                    {
                        "month_num": month_num,
                        "date": p_date.isoformat(),
                        "opening_balance": round(running_balance, 2),
                        "emi": round(p_amount, 2),
                        "principal": round(p_principal, 2),
                        "interest": round(p_interest, 2),
                        "closing_balance": round(closing, 2),
                        "source": "actual",
                        "cumulative_interest": round(cumulative_interest, 2),
                        "cumulative_principal": round(
                            cumulative_principal, 2
                        ),
                        "adjustment": None,
                        "flags": flags,
                    }
                )

                running_balance = closing
                prev_date = p_date

        schedule.extend(actual_rows)

        # --- SEGMENT 3: Projected (remaining to payoff) ---
        projected_rows = []
        if schedule:
            proj_balance = schedule[-1]["closing_balance"]
        else:
            proj_balance = original_principal

        if proj_balance > 0 and emi > 0:
            proj_rate = rate / 100 / 12
            proj_emi = emi + extra_monthly

            if schedule:
                last_date_str = schedule[-1]["date"]
                last_date = date.fromisoformat(last_date_str)
            else:
                last_date = self.lsd or date.today()

            # Parse lump sum prepayments
            lump_sums = {}
            for ls in overrides.get("lump_sum_prepayments", []):
                ls_date = ls.get("date", "")
                ls_amount = float(ls.get("amount", 0))
                if ls_date and ls_amount > 0:
                    lump_sums[ls_date] = ls_amount

            max_projected = 600  # safety cap
            proj_count = 0
            while proj_balance > 0 and proj_count < max_projected:
                proj_count += 1
                month_num += 1
                proj_date = last_date + relativedelta(months=proj_count)

                interest = proj_balance * proj_rate
                principal_comp = proj_emi - interest

                # Apply lump sum if scheduled for this month
                ls_key = proj_date.isoformat()[:7]  # YYYY-MM
                lump = sum(
                    v for k, v in lump_sums.items() if k.startswith(ls_key)
                )
                if lump > 0:
                    principal_comp += lump

                if principal_comp >= proj_balance:
                    principal_comp = proj_balance
                    actual_emi = principal_comp + interest
                else:
                    actual_emi = proj_emi + lump

                closing = max(0, proj_balance - principal_comp)
                cumulative_interest += interest
                cumulative_principal += principal_comp

                flags = []
                if lump > 0:
                    flags.append("prepayment")

                projected_rows.append(
                    {
                        "month_num": month_num,
                        "date": proj_date.isoformat(),
                        "opening_balance": round(proj_balance, 2),
                        "emi": round(actual_emi, 2),
                        "principal": round(principal_comp, 2),
                        "interest": round(interest, 2),
                        "closing_balance": round(closing, 2),
                        "source": "projected",
                        "cumulative_interest": round(cumulative_interest, 2),
                        "cumulative_principal": round(
                            cumulative_principal, 2
                        ),
                        "adjustment": None,
                        "flags": flags,
                    }
                )

                proj_balance = closing

        schedule.extend(projected_rows)

        # --- SUMMARY ---
        summary = {
            "total_paid": round(
                cumulative_principal + cumulative_interest, 2
            ),
            "total_interest": round(cumulative_interest, 2),
            "total_principal": round(cumulative_principal, 2),
            "months_simulated": len(simulated_rows),
            "months_actual": len(actual_rows),
            "months_projected": len(projected_rows),
            "months_total": len(schedule),
            "anomalies_count": sum(1 for r in schedule if r["flags"]),
            "projected_payoff_date": (
                projected_rows[-1]["date"] if projected_rows else None
            ),
            "original_amount": round(original_principal, 2),
            "current_balance": round(
                float(self.liability.current_balance), 2
            ),
            "emi": round(emi, 2),
            "interest_rate": rate,
        }

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": reconciliation,
        }

    def generate_simulation(self, timeline_changes):
        """Generate a what-if simulation schedule based on timeline changes.

        Args:
            timeline_changes: list of dicts, each with:
                - date (str): ISO date when the change takes effect
                - emi (float, optional): new EMI amount from this date
                - rate (float, optional): new interest rate from this date
                - lump_sum (float, optional): one-time principal payment at this date
        Returns:
            dict with schedule, summary, comparison, and timeline_changes
        """
        # Sort changes by date
        timeline_changes = sorted(timeline_changes, key=lambda c: c.get("date", ""))

        # Generate original baseline
        baseline = self.generate()
        baseline_summary = baseline["summary"]
        baseline_schedule = baseline["schedule"]

        # Original values
        original_emi = float(self.liability.emi_amount) if self.liability.emi_amount else 0
        original_rate = float(self.liability.interest_rate)
        original_amount = float(self.liability.original_amount)

        # Determine starting point for simulation
        if self.payments:
            sim_balance = float(self.liability.current_balance)
            last_payment_date = self.payments[-1].date
            sim_start = last_payment_date + relativedelta(months=1)
        else:
            sim_balance = original_amount
            sim_start = self.lsd or date.today()

        # Build a map of change dates for quick lookup
        # Each change date -> {emi, rate, lump_sum}
        change_map = {}
        for change in timeline_changes:
            c_date = change.get("date", "")
            if c_date:
                key = c_date[:7]  # YYYY-MM
                if key not in change_map:
                    change_map[key] = {"emi": None, "rate": None, "lump_sum": 0}
                if "emi" in change and change["emi"] is not None:
                    change_map[key]["emi"] = float(change["emi"])
                if "rate" in change and change["rate"] is not None:
                    change_map[key]["rate"] = float(change["rate"])
                if "lump_sum" in change and change["lump_sum"] is not None:
                    change_map[key]["lump_sum"] += float(change["lump_sum"])

        # Run simulation month-by-month
        effective_emi = original_emi
        effective_rate = original_rate
        sim_schedule = []
        month_num = 0
        sim_cumulative_interest = 0.0
        sim_cumulative_principal = 0.0
        max_months = 600

        current_date = sim_start

        while sim_balance > 0 and month_num < max_months:
            month_num += 1
            month_key = current_date.isoformat()[:7]

            # Check if any timeline change takes effect this month
            if month_key in change_map:
                cm = change_map[month_key]
                if cm["emi"] is not None:
                    effective_emi = cm["emi"]
                if cm["rate"] is not None:
                    effective_rate = cm["rate"]

            monthly_rate = effective_rate / 100 / 12
            interest = sim_balance * monthly_rate
            principal_comp = effective_emi - interest

            # Apply lump sum as one-time principal payment
            lump_sum = change_map.get(month_key, {}).get("lump_sum", 0) or 0

            if lump_sum > 0:
                principal_comp += lump_sum

            if principal_comp >= sim_balance:
                principal_comp = sim_balance
                actual_emi = principal_comp + interest
            else:
                actual_emi = effective_emi + lump_sum

            closing = max(0, sim_balance - principal_comp)
            sim_cumulative_interest += interest
            sim_cumulative_principal += principal_comp

            flags = []
            if lump_sum > 0:
                flags.append("lump_sum_payment")

            sim_schedule.append({
                "month_num": month_num,
                "date": current_date.isoformat(),
                "opening_balance": round(sim_balance, 2),
                "emi": round(actual_emi, 2),
                "principal": round(principal_comp, 2),
                "interest": round(interest, 2),
                "closing_balance": round(closing, 2),
                "source": "simulated_what_if",
                "cumulative_interest": round(sim_cumulative_interest, 2),
                "cumulative_principal": round(sim_cumulative_principal, 2),
                "adjustment": None,
                "flags": flags,
            })

            sim_balance = closing
            current_date += relativedelta(months=1)

        # Build simulation summary
        sim_months = len(sim_schedule)
        sim_payoff_date = sim_schedule[-1]["date"] if sim_schedule else None

        sim_summary = {
            "total_paid": round(sim_cumulative_principal + sim_cumulative_interest, 2),
            "total_interest": round(sim_cumulative_interest, 2),
            "total_principal": round(sim_cumulative_principal, 2),
            "months_total": sim_months,
            "projected_payoff_date": sim_payoff_date,
            "starting_balance": round(
                float(self.liability.current_balance) if self.payments else original_amount, 2
            ),
        }

        # Build comparison — use total months for apples-to-apples
        baseline_months = baseline_summary.get("months_total", 0)
        baseline_interest = baseline_summary.get("total_interest", 0)

        comparison = {
            "original_payoff_date": baseline_summary.get("projected_payoff_date"),
            "simulated_payoff_date": sim_payoff_date,
            "original_total_interest": round(baseline_interest, 2),
            "simulated_total_interest": round(sim_cumulative_interest, 2),
            "interest_saved": round(baseline_interest - sim_cumulative_interest, 2),
            "months_saved": baseline_months - sim_months,
            "original_months": baseline_months,
            "simulated_months": sim_months,
        }

        return {
            "schedule": sim_schedule,
            "summary": sim_summary,
            "comparison": comparison,
            "timeline_changes": timeline_changes,
        }


# ---------------------------------------------------------------------------
# Investment Schedule Engine
# ---------------------------------------------------------------------------


class InvestmentScheduleEngine:
    """Generates type-specific 3-segment schedule for an InvestmentHolding."""

    def __init__(self, holding):
        from apps.investments.models import InvestmentTransaction

        self.holding = holding
        self.transactions = list(
            InvestmentTransaction.objects.filter(
                holding=holding
            ).order_by("date")
        )
        self.lsd = holding.start_date
        self.arsd = (
            self.transactions[0].date if self.transactions else None
        )

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------

    def generate(self, overrides=None):
        overrides = overrides or {}
        handlers = {
            "sip": self._generate_sip,
            "fixed_deposit": self._generate_fd,
            "recurring_deposit": self._generate_rd,
            "ppf": self._generate_ppf,
            "stock": self._generate_market,
            "mutual_fund": self._generate_market,
            "crypto": self._generate_market,
            "digital_gold": self._generate_market,
            "reit": self._generate_market,
            "invit": self._generate_market,
            "corporate_bond": self._generate_bond,
            "govt_bond": self._generate_bond,
            "sgb": self._generate_bond,
        }
        handler = handlers.get(
            self.holding.investment_type, self._generate_generic
        )
        return handler(overrides)

    # ------------------------------------------------------------------
    # Simulation (what-if)
    # ------------------------------------------------------------------

    def generate_simulation(self, timeline_changes):
        """Generate what-if simulation for any investment type."""
        # Sort changes by date
        timeline_changes = sorted(timeline_changes, key=lambda c: c.get("date", ""))

        inv_type = self.holding.investment_type
        handlers = {
            "sip": self._simulate_sip,
            "recurring_deposit": self._simulate_rd,
            "fixed_deposit": self._simulate_fd,
            "ppf": self._simulate_ppf,
            "corporate_bond": self._simulate_bond,
            "govt_bond": self._simulate_bond,
            "sgb": self._simulate_bond,
            "stock": self._simulate_market,
            "mutual_fund": self._simulate_market,
            "crypto": self._simulate_market,
            "digital_gold": self._simulate_market,
            "reit": self._simulate_market,
            "invit": self._simulate_market,
        }
        handler = handlers.get(inv_type)
        if not handler:
            return {"error": f"Simulation is not available for {inv_type} instruments. Schedule view is available."}
        return handler(timeline_changes)

    def _simulate_sip(self, timeline_changes):
        """Run SIP what-if simulation."""
        baseline = self.generate()
        baseline_summary = baseline["summary"]
        h = self.holding
        default_return_rate = 12.0  # 12% annual default

        sip_amount = float(self._safe_meta(h, "sip_amount", h.principal_amount))
        total_installments = int(self._safe_meta(h, "total_installments", 0))
        step_up_pct = float(self._safe_meta(h, "step_up_pct", 0))

        # Build change map
        change_map = {}
        for change in timeline_changes:
            c_date = change.get("date", "")
            if c_date:
                key = c_date[:7]
                if key not in change_map:
                    change_map[key] = {"sip_amount": None, "step_up_pct": None, "lump_sum": 0}
                if "sip_amount" in change and change["sip_amount"] is not None:
                    change_map[key]["sip_amount"] = float(change["sip_amount"])
                if "step_up_pct" in change and change["step_up_pct"] is not None:
                    change_map[key]["step_up_pct"] = float(change["step_up_pct"])
                if "lump_sum" in change and change["lump_sum"] is not None:
                    change_map[key]["lump_sum"] += float(change["lump_sum"])

        # Determine starting point
        if self.transactions:
            last_txn_date = self.transactions[-1].date
            sim_start = last_txn_date + relativedelta(months=1)
            completed = len(baseline["schedule"])
        else:
            sim_start = self.lsd or date.today()
            completed = 0

        remaining = max(0, total_installments - completed) if total_installments > 0 else 120
        monthly_return_rate = default_return_rate / 100 / 12

        effective_sip = sip_amount
        effective_step_up = step_up_pct
        year_marker = sim_start.year

        sim_schedule = []
        cumulative_invested = float(h.principal_amount)
        # Estimate current corpus value
        corpus = float(h.current_value)

        for i in range(remaining):
            current_date = sim_start + relativedelta(months=i)
            month_key = current_date.isoformat()[:7]

            # Apply timeline changes
            if month_key in change_map:
                cm = change_map[month_key]
                if cm["sip_amount"] is not None:
                    effective_sip = cm["sip_amount"]
                if cm["step_up_pct"] is not None:
                    effective_step_up = cm["step_up_pct"]

            # Annual step-up
            if (
                effective_step_up > 0
                and current_date.year > year_marker
                and current_date.month == (self.lsd or date.today()).month
            ):
                effective_sip *= 1 + effective_step_up / 100
                year_marker = current_date.year

            # Monthly return on existing corpus
            monthly_return = corpus * monthly_return_rate
            corpus += monthly_return

            # Add SIP installment
            corpus += effective_sip
            cumulative_invested += effective_sip

            # Add lump sum
            lump_sum = change_map.get(month_key, {}).get("lump_sum", 0) or 0
            if lump_sum > 0:
                corpus += lump_sum
                cumulative_invested += lump_sum

            flags = []
            if lump_sum > 0:
                flags.append("lump_sum_investment")

            sim_schedule.append({
                "month_num": i + 1,
                "date": current_date.isoformat(),
                "installment": round(effective_sip, 2),
                "lump_sum": round(lump_sum, 2),
                "monthly_return": round(monthly_return, 2),
                "cumulative_invested": round(cumulative_invested, 2),
                "corpus_value": round(corpus, 2),
                "source": "simulated_what_if",
                "flags": flags,
            })

        sim_maturity_value = round(corpus, 2)
        sim_total_invested = round(cumulative_invested, 2)

        baseline_maturity = baseline_summary.get(
            "maturity_value",
            baseline_summary.get("current_value", 0),
        )
        baseline_invested = baseline_summary.get(
            "total_invested",
            float(h.principal_amount),
        )

        sim_summary = {
            "total_invested": sim_total_invested,
            "maturity_value": sim_maturity_value,
            "total_returns": round(sim_maturity_value - sim_total_invested, 2),
            "return_pct": round(
                ((sim_maturity_value - sim_total_invested) / sim_total_invested * 100)
                if sim_total_invested > 0 else 0, 2
            ),
            "months_total": len(sim_schedule),
            "assumed_annual_return_pct": default_return_rate,
        }

        comparison = {
            "original_maturity_value": round(baseline_maturity, 2),
            "simulated_maturity_value": sim_maturity_value,
            "original_total_invested": round(baseline_invested, 2),
            "simulated_total_invested": sim_total_invested,
            "additional_corpus": round(sim_maturity_value - baseline_maturity, 2),
            "original_months": baseline_summary.get("months_total", 0),
            "simulated_months": len(sim_schedule),
        }

        return {
            "schedule": sim_schedule,
            "summary": sim_summary,
            "comparison": comparison,
            "timeline_changes": timeline_changes,
        }

    def _simulate_rd(self, timeline_changes):
        """Run RD what-if simulation."""
        baseline = self.generate()
        baseline_summary = baseline["summary"]
        h = self.holding
        monthly_deposit = float(self._safe_meta(h, "monthly_deposit", h.principal_amount))
        rate = float(self._safe_meta(h, "interest_rate", 0))
        tenure_months = int(self._safe_meta(h, "tenure_months", 12))

        # Build change map
        change_map = {}
        for change in timeline_changes:
            c_date = change.get("date", "")
            if c_date:
                key = c_date[:7]
                if key not in change_map:
                    change_map[key] = {"sip_amount": None, "lump_sum": 0}
                if "sip_amount" in change and change["sip_amount"] is not None:
                    change_map[key]["sip_amount"] = float(change["sip_amount"])
                if "lump_sum" in change and change["lump_sum"] is not None:
                    change_map[key]["lump_sum"] += float(change["lump_sum"])

        monthly_rate = rate / 100 / 12
        sim_start = self.lsd or date.today()

        effective_deposit = monthly_deposit
        sim_schedule = []
        cumulative_deposit = 0.0
        cumulative_balance = 0.0

        for i in range(tenure_months):
            current_date = sim_start + relativedelta(months=i)
            month_key = current_date.isoformat()[:7]

            if month_key in change_map:
                cm = change_map[month_key]
                if cm["sip_amount"] is not None:
                    effective_deposit = cm["sip_amount"]

            interest = cumulative_balance * monthly_rate
            cumulative_deposit += effective_deposit
            cumulative_balance += effective_deposit + interest

            lump_sum = change_map.get(month_key, {}).get("lump_sum", 0) or 0
            if lump_sum > 0:
                cumulative_deposit += lump_sum
                cumulative_balance += lump_sum

            flags = []
            if lump_sum > 0:
                flags.append("lump_sum_deposit")

            sim_schedule.append({
                "month_num": i + 1,
                "date": current_date.isoformat(),
                "deposit": round(effective_deposit, 2),
                "lump_sum": round(lump_sum, 2),
                "interest": round(interest, 2),
                "cumulative_deposit": round(cumulative_deposit, 2),
                "cumulative_balance": round(cumulative_balance, 2),
                "source": "simulated_what_if",
                "flags": flags,
            })

        sim_maturity = round(cumulative_balance, 2)
        baseline_maturity = baseline_summary.get("maturity_value", 0)

        sim_summary = {
            "total_deposits": round(cumulative_deposit, 2),
            "maturity_value": sim_maturity,
            "total_interest_earned": round(cumulative_balance - cumulative_deposit, 2),
            "months_total": len(sim_schedule),
        }

        comparison = {
            "original_maturity_value": round(baseline_maturity, 2),
            "simulated_maturity_value": sim_maturity,
            "additional_corpus": round(sim_maturity - baseline_maturity, 2),
            "original_months": baseline_summary.get("months_total", 0),
            "simulated_months": len(sim_schedule),
        }

        return {
            "schedule": sim_schedule,
            "summary": sim_summary,
            "comparison": comparison,
            "timeline_changes": timeline_changes,
        }

    def _simulate_fd(self, timeline_changes):
        """Simulate FD with rate changes and partial withdrawals."""
        metadata = self.holding.metadata or {}
        deposit = float(metadata.get("deposit_amount", 0) or self.holding.principal_amount or 0)
        rate = float(metadata.get("interest_rate", 0) or self.holding.expected_return_rate or 0) / 100
        tenure_months = int(metadata.get("tenure_months", 0) or 0)
        freq_map = {"monthly": 12, "quarterly": 4, "semi_annual": 2, "annual": 1}
        compounding = metadata.get("compounding_frequency", "quarterly")
        n = freq_map.get(compounding, 4)

        if deposit <= 0 or rate <= 0 or tenure_months <= 0:
            return {"error": "FD requires deposit_amount, interest_rate, and tenure_months in metadata."}

        # Parse timeline changes into period-keyed map
        change_map = {}
        for c in timeline_changes:
            change_map[c.get("date", "")] = c

        # Generate original schedule for comparison
        original = self._generate_fd({})
        orig_maturity = original.get("summary", {}).get("maturity_amount", deposit)

        # Simulate with changes
        start = self.holding.start_date or date.today()
        periods = int(tenure_months / (12 / n))
        period_months = 12 / n
        balance = deposit
        current_rate = rate
        schedule = []

        for p in range(1, periods + 1):
            period_date = start + relativedelta(months=int(p * period_months))
            period_key = period_date.strftime("%Y-%m")

            # Check for changes in this period
            for change_date, change in change_map.items():
                if change_date and change_date[:7] <= period_key:
                    if "interest_rate" in change and change["interest_rate"]:
                        current_rate = float(change["interest_rate"]) / 100
                    if "lump_sum" in change and change["lump_sum"]:
                        ls = float(change["lump_sum"])
                        balance += ls  # Positive = additional, negative = withdrawal

            interest = balance * (current_rate / n)
            balance += interest

            schedule.append({
                "period": p,
                "date": period_date.isoformat(),
                "opening_balance": round(balance - interest, 2),
                "interest_accrued": round(interest, 2),
                "closing_balance": round(balance, 2),
                "effective_rate": round(current_rate * 100, 2),
                "source": "simulated_what_if",
                "flags": [],
            })

        sim_maturity = round(balance, 2)
        return {
            "schedule": schedule,
            "summary": {
                "maturity_amount": sim_maturity,
                "total_interest": round(sim_maturity - deposit, 2),
                "deposit_amount": round(deposit, 2),
            },
            "comparison": {
                "original_maturity_value": round(orig_maturity, 2),
                "simulated_maturity_value": sim_maturity,
                "additional_corpus": round(sim_maturity - orig_maturity, 2),
                "original_total_invested": round(deposit, 2),
                "simulated_total_invested": round(deposit, 2),
            },
            "timeline_changes": timeline_changes,
        }

    def _simulate_ppf(self, timeline_changes):
        """Simulate PPF with contribution and rate changes."""
        metadata = self.holding.metadata or {}
        yearly_contribution = float(metadata.get("financial_year_contribution", 0) or 0)
        rate = float(metadata.get("interest_rate", 7.1) or 7.1) / 100
        opening_balance = float(metadata.get("opening_balance", 0) or self.holding.principal_amount or 0)
        extension_blocks = int(metadata.get("extension_blocks", 0) or 0)
        total_years = 15 + (extension_blocks * 5)

        if yearly_contribution <= 0 and opening_balance <= 0:
            return {"error": "PPF requires either opening_balance or financial_year_contribution."}

        # Parse changes by year
        change_map = {}
        for c in timeline_changes:
            d = c.get("date", "")
            if d:
                year = int(d[:4])
                change_map[year] = c

        # Original for comparison
        original = self._generate_ppf({})
        orig_corpus = original.get("summary", {}).get("projected_corpus", opening_balance)

        # Simulate
        balance = opening_balance
        current_rate = rate
        current_contribution = yearly_contribution
        start_year = (self.holding.start_date or date.today()).year
        schedule = []

        for y in range(1, total_years + 1):
            fy_start = start_year + y - 1
            if fy_start in change_map:
                c = change_map[fy_start]
                if "interest_rate" in c and c["interest_rate"]:
                    current_rate = float(c["interest_rate"]) / 100
                if "emi_amount" in c and c["emi_amount"]:  # emi_amount repurposed as contribution
                    current_contribution = float(c["emi_amount"])

            interest = (balance + current_contribution) * current_rate
            balance = balance + current_contribution + interest

            schedule.append({
                "year": y,
                "financial_year": f"FY {fy_start}-{str(fy_start+1)[-2:]}",
                "contribution": round(current_contribution, 2),
                "interest": round(interest, 2),
                "closing_balance": round(balance, 2),
                "effective_rate": round(current_rate * 100, 2),
                "source": "simulated_what_if",
                "flags": [],
            })

        sim_corpus = round(balance, 2)
        total_contributed = round(current_contribution * total_years, 2)
        return {
            "schedule": schedule,
            "summary": {
                "projected_corpus": sim_corpus,
                "total_contribution": total_contributed,
                "total_interest": round(sim_corpus - total_contributed - opening_balance, 2),
            },
            "comparison": {
                "original_maturity_value": round(orig_corpus, 2),
                "simulated_maturity_value": sim_corpus,
                "additional_corpus": round(sim_corpus - orig_corpus, 2),
                "original_total_invested": round(yearly_contribution * total_years, 2),
                "simulated_total_invested": total_contributed,
            },
            "timeline_changes": timeline_changes,
        }

    def _simulate_bond(self, timeline_changes):
        """Simulate bond with coupon rate changes and early redemption."""
        metadata = self.holding.metadata or {}
        face_value = float(metadata.get("face_value", 0) or 0)
        coupon_rate = float(metadata.get("coupon_rate", 0) or 0) / 100
        freq_map = {"monthly": 12, "quarterly": 4, "semi_annual": 2, "annual": 1}
        frequency = metadata.get("coupon_frequency", "semi_annual")
        n = freq_map.get(frequency, 2)
        units = int(metadata.get("units", 1) or 1)
        purchase_price = float(metadata.get("purchase_price", face_value) or face_value)

        maturity_str = metadata.get("maturity_date")
        start = self.holding.start_date or date.today()
        if maturity_str:
            maturity_date = date.fromisoformat(str(maturity_str))
        else:
            tenure = int(metadata.get("tenure_months", 60) or 60)
            maturity_date = start + relativedelta(months=tenure)

        if face_value <= 0 or coupon_rate <= 0:
            return {"error": "Bond requires face_value and coupon_rate in metadata."}

        # Parse changes
        change_map = {}
        early_exit = None
        for c in timeline_changes:
            d = c.get("date", "")
            if d:
                change_map[d[:7]] = c
                if c.get("lump_sum"):  # lump_sum > 0 means early redemption
                    early_exit = date.fromisoformat(d)

        # Original for comparison
        original = self._generate_bond({})
        orig_coupons = original.get("summary", {}).get("total_coupon_income", 0)

        # Simulate
        current_rate = coupon_rate
        total_face = face_value * units
        period_months = int(12 / n)
        current_date = start
        schedule = []
        total_coupons = 0
        period = 0

        while current_date < (early_exit or maturity_date):
            current_date += relativedelta(months=period_months)
            if current_date > (early_exit or maturity_date):
                break
            period += 1
            period_key = current_date.strftime("%Y-%m")

            if period_key in change_map:
                c = change_map[period_key]
                if "interest_rate" in c and c["interest_rate"]:
                    current_rate = float(c["interest_rate"]) / 100

            coupon = total_face * current_rate / n
            total_coupons += coupon

            schedule.append({
                "period": period,
                "coupon_date": current_date.isoformat(),
                "coupon_rate": round(current_rate * 100, 2),
                "coupon_amount": round(coupon, 2),
                "cumulative_coupons": round(total_coupons, 2),
                "source": "simulated_what_if",
                "flags": ["early_redemption"] if early_exit and current_date >= early_exit else [],
            })

        return {
            "schedule": schedule,
            "summary": {
                "total_coupon_income": round(total_coupons, 2),
                "purchase_cost": round(purchase_price * units, 2),
                "face_value_total": round(total_face, 2),
            },
            "comparison": {
                "original_maturity_value": round(orig_coupons + total_face, 2),
                "simulated_maturity_value": round(total_coupons + total_face, 2),
                "additional_corpus": round(total_coupons - orig_coupons, 2),
                "original_total_invested": round(purchase_price * units, 2),
                "simulated_total_invested": round(purchase_price * units, 2),
            },
            "timeline_changes": timeline_changes,
        }

    def _simulate_market(self, timeline_changes):
        """Simulate market instruments with price scenarios."""
        metadata = self.holding.metadata or {}
        quantity = float(metadata.get("quantity", 0) or metadata.get("units", 0) or metadata.get("grams", 0) or 0)
        avg_price = float(metadata.get("avg_buy_price", 0) or metadata.get("avg_buy_price_per_gram", 0) or metadata.get("purchase_nav", 0) or 0)
        current_price = float(metadata.get("current_price", 0) or metadata.get("current_price_per_gram", 0) or metadata.get("nav", 0) or avg_price)

        if quantity <= 0 or avg_price <= 0:
            return {"error": f"Market simulation requires quantity and avg_buy_price in metadata."}

        invested = quantity * avg_price
        current_value = quantity * current_price

        # Parse scenarios from timeline_changes
        scenarios = []
        for c in timeline_changes:
            target_price = float(c.get("interest_rate", 0) or 0)  # Repurpose interest_rate as target_price
            additional_buy = float(c.get("emi_amount", 0) or 0)  # Repurpose emi_amount as additional investment
            sell_qty = float(c.get("lump_sum", 0) or 0)  # Repurpose lump_sum as sell quantity

            new_qty = quantity + (additional_buy / target_price if target_price > 0 and additional_buy > 0 else 0)
            new_qty = max(0, new_qty - sell_qty)
            new_invested = invested + additional_buy
            if target_price > 0:
                new_value = new_qty * target_price
            else:
                new_value = new_qty * current_price

            pnl = new_value - new_invested
            pnl_pct = (pnl / new_invested * 100) if new_invested > 0 else 0

            scenarios.append({
                "date": c.get("date", ""),
                "target_price": round(target_price, 2),
                "additional_investment": round(additional_buy, 2),
                "sell_quantity": round(sell_qty, 4),
                "resulting_quantity": round(new_qty, 4),
                "resulting_value": round(new_value, 2),
                "total_invested": round(new_invested, 2),
                "pnl": round(pnl, 2),
                "pnl_pct": round(pnl_pct, 2),
                "source": "simulated_what_if",
                "flags": [],
            })

        # Use last scenario as the primary simulation result
        last = scenarios[-1] if scenarios else {}
        return {
            "schedule": scenarios,
            "summary": {
                "current_quantity": round(quantity, 4),
                "current_price": round(current_price, 2),
                "current_value": round(current_value, 2),
                "total_invested": round(invested, 2),
            },
            "comparison": {
                "original_maturity_value": round(current_value, 2),
                "simulated_maturity_value": round(last.get("resulting_value", current_value), 2),
                "additional_corpus": round(last.get("pnl", 0) - (current_value - invested), 2),
                "original_total_invested": round(invested, 2),
                "simulated_total_invested": round(last.get("total_invested", invested), 2),
            },
            "timeline_changes": timeline_changes,
        }

    # ------------------------------------------------------------------
    # Shared helpers
    # ------------------------------------------------------------------

    def _build_summary(self):
        invested = float(self.holding.principal_amount)
        current = float(self.holding.current_value)
        returns = current - invested
        return {
            "total_invested": round(invested, 2),
            "current_value": round(current, 2),
            "returns": round(returns, 2),
            "return_pct": round(
                (returns / invested * 100) if invested > 0 else 0, 2
            ),
        }

    @staticmethod
    def _safe_meta(holding, key, default=None):
        """Safely read from holding.metadata dict."""
        meta = getattr(holding, "metadata", None) or {}
        return meta.get(key, default)

    # ------------------------------------------------------------------
    # SIP
    # ------------------------------------------------------------------

    def _generate_sip(self, overrides):
        """
        SIP schedule with simulated / actual / projected segments.

        metadata keys: sip_amount, sip_date, total_installments,
                       completed_installments, step_up_pct
        """
        h = self.holding
        sip_amount = float(
            overrides.get(
                "sip_amount",
                self._safe_meta(h, "sip_amount", h.principal_amount),
            )
        )
        total_installments = int(
            overrides.get(
                "total_installments",
                self._safe_meta(h, "total_installments", 0),
            )
        )
        step_up_pct = float(
            overrides.get(
                "step_up_pct", self._safe_meta(h, "step_up_pct", 0)
            )
        )

        schedule = []
        month_num = 0
        cumulative_invested = 0.0
        cumulative_units = 0.0

        # --- SEGMENT 1: Simulated (LSD -> ARSD) ---
        simulated_rows = []
        if self.lsd:
            sim_end = self.arsd or date.today()
            current_date = self.lsd
            yearly_sip = sip_amount
            year_marker = self.lsd.year

            while current_date < sim_end:
                month_num += 1

                # Annual step-up
                if (
                    step_up_pct > 0
                    and current_date.year > year_marker
                    and current_date.month == self.lsd.month
                ):
                    yearly_sip *= 1 + step_up_pct / 100
                    year_marker = current_date.year

                cumulative_invested += yearly_sip

                simulated_rows.append(
                    {
                        "month_num": month_num,
                        "date": current_date.isoformat(),
                        "installment": round(yearly_sip, 2),
                        "units": None,
                        "nav": None,
                        "cumulative_invested": round(
                            cumulative_invested, 2
                        ),
                        "cumulative_units": None,
                        "source": "simulated",
                        "flags": [],
                    }
                )

                current_date += relativedelta(months=1)

        schedule.extend(simulated_rows)

        # --- RECONCILIATION ---
        reconciliation = None
        if simulated_rows and self.transactions:
            expected_count = len(simulated_rows)
            # Count actual buy transactions up to ARSD
            actual_before_arsd = sum(
                1
                for t in self.transactions
                if t.date <= self.arsd
                and getattr(t, "transaction_type", "") in ("buy", "invest")
            )
            if expected_count != actual_before_arsd:
                reconciliation = {
                    "expected_installments": expected_count,
                    "actual_installments_before_arsd": actual_before_arsd,
                    "difference": expected_count - actual_before_arsd,
                    "reason": (
                        "Mismatch between simulated installment count "
                        "and actual transactions before record start date."
                    ),
                }

        # --- SEGMENT 2: Actual (transactions) ---
        actual_rows = []
        for txn in self.transactions:
            month_num += 1
            t_amount = float(txn.amount)
            t_units = float(getattr(txn, "units", 0) or 0)
            t_nav = float(getattr(txn, "price_per_unit", 0) or 0)
            t_type = getattr(txn, "transaction_type", "buy")

            if t_type in ("buy", "invest"):
                cumulative_invested += t_amount
                cumulative_units += t_units
            elif t_type in ("sell", "redeem"):
                cumulative_units -= t_units

            flags = []
            if t_type in ("sell", "redeem"):
                flags.append("redemption")

            actual_rows.append(
                {
                    "month_num": month_num,
                    "date": txn.date.isoformat(),
                    "installment": round(t_amount, 2),
                    "units": round(t_units, 4),
                    "nav": round(t_nav, 4),
                    "cumulative_invested": round(cumulative_invested, 2),
                    "cumulative_units": round(cumulative_units, 4),
                    "source": "actual",
                    "flags": flags,
                }
            )

        schedule.extend(actual_rows)

        # --- SEGMENT 3: Projected (remaining installments) ---
        projected_rows = []
        if total_installments > 0:
            completed = len(simulated_rows) + len(actual_rows)
            remaining = max(0, total_installments - completed)

            if remaining > 0:
                if schedule:
                    last_date = date.fromisoformat(schedule[-1]["date"])
                else:
                    last_date = self.lsd or date.today()

                proj_sip = sip_amount
                # Carry forward step-up from where simulated/actual left off
                if step_up_pct > 0 and simulated_rows:
                    years_elapsed = (
                        last_date.year - self.lsd.year
                    )
                    proj_sip = sip_amount * (
                        (1 + step_up_pct / 100) ** years_elapsed
                    )

                proj_year_marker = last_date.year

                for i in range(1, remaining + 1):
                    month_num += 1
                    proj_date = last_date + relativedelta(months=i)

                    # Annual step-up
                    if (
                        step_up_pct > 0
                        and proj_date.year > proj_year_marker
                    ):
                        proj_sip *= 1 + step_up_pct / 100
                        proj_year_marker = proj_date.year

                    cumulative_invested += proj_sip

                    projected_rows.append(
                        {
                            "month_num": month_num,
                            "date": proj_date.isoformat(),
                            "installment": round(proj_sip, 2),
                            "units": None,
                            "nav": None,
                            "cumulative_invested": round(
                                cumulative_invested, 2
                            ),
                            "cumulative_units": None,
                            "source": "projected",
                            "flags": [],
                        }
                    )

        schedule.extend(projected_rows)

        summary = self._build_summary()
        summary.update(
            {
                "months_simulated": len(simulated_rows),
                "months_actual": len(actual_rows),
                "months_projected": len(projected_rows),
                "months_total": len(schedule),
                "sip_amount": round(sip_amount, 2),
                "total_installments": total_installments,
                "step_up_pct": step_up_pct,
            }
        )

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": reconciliation,
        }

    # ------------------------------------------------------------------
    # Fixed Deposit
    # ------------------------------------------------------------------

    def _generate_fd(self, overrides):
        """
        FD schedule: compounding periods from start to maturity.
        No actual segment -- FDs have no intermediate transactions.
        """
        h = self.holding
        deposit_amount = float(
            overrides.get(
                "deposit_amount",
                self._safe_meta(h, "deposit_amount", h.principal_amount or 0),
            )
        )
        rate = float(
            overrides.get(
                "interest_rate",
                self._safe_meta(h, "interest_rate", 0),
            )
        )
        tenure_months = int(
            overrides.get(
                "tenure_months",
                self._safe_meta(h, "tenure_months", 12),
            )
        )
        compounding_freq = overrides.get(
            "compounding_frequency",
            self._safe_meta(h, "compounding_frequency", "quarterly"),
        )
        is_cumulative = overrides.get(
            "is_cumulative",
            self._safe_meta(h, "is_cumulative", True),
        )

        # Periods per year based on compounding frequency
        freq_map = {
            "monthly": 12,
            "quarterly": 4,
            "half_yearly": 2,
            "yearly": 1,
        }
        periods_per_year = freq_map.get(compounding_freq, 4)
        months_per_period = 12 // periods_per_year

        total_periods = max(
            1, math.ceil(tenure_months / months_per_period)
        )
        rate_per_period = rate / 100 / periods_per_year

        schedule = []
        today = date.today()
        start = self.lsd or today
        maturity_date = start + relativedelta(months=tenure_months)

        balance = deposit_amount
        period_num = 0

        for p in range(total_periods):
            period_num += 1
            period_date = start + relativedelta(
                months=p * months_per_period
            )
            interest = balance * rate_per_period

            if is_cumulative:
                closing = balance + interest
            else:
                # Non-cumulative: interest paid out, balance unchanged
                closing = balance

            source = "simulated" if period_date < today else "projected"

            schedule.append(
                {
                    "period": period_num,
                    "date": period_date.isoformat(),
                    "opening_balance": round(balance, 2),
                    "interest_accrued": round(interest, 2),
                    "closing_balance": round(closing, 2),
                    "source": source,
                }
            )

            if is_cumulative:
                balance = closing

        # Reconciliation: mark the split point
        simulated_count = sum(
            1 for r in schedule if r["source"] == "simulated"
        )
        projected_count = sum(
            1 for r in schedule if r["source"] == "projected"
        )

        reconciliation = None
        if simulated_count > 0 and projected_count > 0:
            reconciliation = {
                "split_date": today.isoformat(),
                "balance_at_split": round(balance, 2),
                "reason": "Simulated up to today, projected thereafter.",
            }

        maturity_value = schedule[-1]["closing_balance"] if schedule else deposit_amount
        total_interest = maturity_value - deposit_amount

        summary = self._build_summary()
        summary.update(
            {
                "deposit_amount": round(deposit_amount, 2),
                "interest_rate": rate,
                "tenure_months": tenure_months,
                "compounding_frequency": compounding_freq,
                "is_cumulative": is_cumulative,
                "maturity_date": maturity_date.isoformat(),
                "maturity_value": round(maturity_value, 2),
                "total_interest_earned": round(total_interest, 2),
                "periods_simulated": simulated_count,
                "periods_projected": projected_count,
                "periods_total": len(schedule),
            }
        )

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": reconciliation,
        }

    # ------------------------------------------------------------------
    # Recurring Deposit
    # ------------------------------------------------------------------

    def _generate_rd(self, overrides):
        """
        RD schedule: monthly deposits with cumulative balance + interest.
        """
        h = self.holding
        monthly_deposit = float(
            overrides.get(
                "monthly_deposit",
                self._safe_meta(
                    h, "monthly_deposit", h.principal_amount
                ),
            )
        )
        rate = float(
            overrides.get(
                "interest_rate",
                self._safe_meta(h, "interest_rate", 0),
            )
        )
        tenure_months = int(
            overrides.get(
                "tenure_months",
                self._safe_meta(h, "tenure_months", 12),
            )
        )

        monthly_rate = rate / 100 / 12
        start = self.lsd or date.today()
        today = date.today()
        sim_end = self.arsd or today

        schedule = []
        month_num = 0
        cumulative_deposit = 0.0
        cumulative_balance = 0.0

        # --- SEGMENT 1: Simulated (LSD -> ARSD or today) ---
        simulated_rows = []
        current_date = start
        while (
            current_date < sim_end
            and month_num < tenure_months
        ):
            month_num += 1
            cumulative_deposit += monthly_deposit
            interest = cumulative_balance * monthly_rate
            cumulative_balance += monthly_deposit + interest

            simulated_rows.append(
                {
                    "month_num": month_num,
                    "date": current_date.isoformat(),
                    "deposit": round(monthly_deposit, 2),
                    "interest": round(interest, 2),
                    "cumulative_deposit": round(cumulative_deposit, 2),
                    "cumulative_balance": round(cumulative_balance, 2),
                    "source": "simulated",
                    "flags": [],
                }
            )
            current_date += relativedelta(months=1)

        schedule.extend(simulated_rows)

        # --- SEGMENT 2: Actual (transactions) ---
        actual_rows = []
        for txn in self.transactions:
            if month_num >= tenure_months:
                break
            month_num += 1
            t_amount = float(txn.amount)
            t_interest = float(
                getattr(txn, "interest_amount", 0) or 0
            )

            cumulative_deposit += t_amount
            cumulative_balance += t_amount + t_interest

            flags = []
            if abs(t_amount - monthly_deposit) > 10:
                flags.append("irregular_deposit")

            actual_rows.append(
                {
                    "month_num": month_num,
                    "date": txn.date.isoformat(),
                    "deposit": round(t_amount, 2),
                    "interest": round(t_interest, 2),
                    "cumulative_deposit": round(cumulative_deposit, 2),
                    "cumulative_balance": round(cumulative_balance, 2),
                    "source": "actual",
                    "flags": flags,
                }
            )

        schedule.extend(actual_rows)

        # --- SEGMENT 3: Projected (remaining months) ---
        projected_rows = []
        remaining = tenure_months - month_num
        if remaining > 0:
            if schedule:
                last_date = date.fromisoformat(schedule[-1]["date"])
            else:
                last_date = start

            for i in range(1, remaining + 1):
                month_num += 1
                proj_date = last_date + relativedelta(months=i)
                interest = cumulative_balance * monthly_rate
                cumulative_deposit += monthly_deposit
                cumulative_balance += monthly_deposit + interest

                projected_rows.append(
                    {
                        "month_num": month_num,
                        "date": proj_date.isoformat(),
                        "deposit": round(monthly_deposit, 2),
                        "interest": round(interest, 2),
                        "cumulative_deposit": round(
                            cumulative_deposit, 2
                        ),
                        "cumulative_balance": round(
                            cumulative_balance, 2
                        ),
                        "source": "projected",
                        "flags": [],
                    }
                )

        schedule.extend(projected_rows)

        maturity_date = start + relativedelta(months=tenure_months)
        total_interest = cumulative_balance - cumulative_deposit

        summary = self._build_summary()
        summary.update(
            {
                "monthly_deposit": round(monthly_deposit, 2),
                "interest_rate": rate,
                "tenure_months": tenure_months,
                "maturity_date": maturity_date.isoformat(),
                "maturity_value": round(cumulative_balance, 2),
                "total_deposits": round(cumulative_deposit, 2),
                "total_interest_earned": round(total_interest, 2),
                "months_simulated": len(simulated_rows),
                "months_actual": len(actual_rows),
                "months_projected": len(projected_rows),
                "months_total": len(schedule),
            }
        )

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": None,
        }

    # ------------------------------------------------------------------
    # PPF
    # ------------------------------------------------------------------

    def _generate_ppf(self, overrides):
        """
        PPF yearly schedule from year of opening.
        Interest calculated on minimum balance between 5th of month-end
        but simplified here to yearly compounding at 7.1% (or overridden rate).
        """
        h = self.holding
        rate = float(
            overrides.get(
                "interest_rate",
                self._safe_meta(h, "interest_rate", 7.1),
            )
        )
        yearly_contribution = float(
            overrides.get(
                "yearly_contribution",
                self._safe_meta(
                    h, "yearly_contribution", h.principal_amount
                ),
            )
        )
        total_years = int(
            overrides.get(
                "total_years",
                self._safe_meta(h, "total_years", 15),
            )
        )

        start = self.lsd or date.today()
        today = date.today()

        # Determine the financial year of opening
        # Indian FY: Apr-Mar. FY 2024-25 starts April 2024.
        start_fy_year = (
            start.year if start.month >= 4 else start.year - 1
        )

        schedule = []
        balance = 0.0

        # Group actual transactions by financial year
        txn_by_fy = {}
        for txn in self.transactions:
            fy = txn.date.year if txn.date.month >= 4 else txn.date.year - 1
            txn_by_fy.setdefault(fy, []).append(txn)

        for yr_idx in range(total_years):
            fy_start_year = start_fy_year + yr_idx
            fy_label = f"{fy_start_year}-{str(fy_start_year + 1)[-2:]}"
            fy_date = date(fy_start_year, 4, 1)

            # Determine source
            fy_end = date(fy_start_year + 1, 3, 31)
            if fy_end < today and fy_start_year not in txn_by_fy:
                source = "simulated"
                contribution = yearly_contribution
            elif fy_start_year in txn_by_fy:
                source = "actual"
                contribution = sum(
                    float(t.amount) for t in txn_by_fy[fy_start_year]
                )
            else:
                source = "projected"
                contribution = yearly_contribution

            balance += contribution
            interest = balance * (rate / 100)
            balance += interest

            schedule.append(
                {
                    "year": yr_idx + 1,
                    "financial_year": fy_label,
                    "date": fy_date.isoformat(),
                    "contribution": round(contribution, 2),
                    "interest": round(interest, 2),
                    "closing_balance": round(balance, 2),
                    "source": source,
                }
            )

        total_contributions = sum(r["contribution"] for r in schedule)
        total_interest = sum(r["interest"] for r in schedule)

        summary = self._build_summary()
        summary.update(
            {
                "interest_rate": rate,
                "yearly_contribution": round(yearly_contribution, 2),
                "total_years": total_years,
                "maturity_date": date(
                    start_fy_year + total_years, 3, 31
                ).isoformat(),
                "maturity_value": round(balance, 2),
                "total_contributions": round(total_contributions, 2),
                "total_interest_earned": round(total_interest, 2),
                "years_simulated": sum(
                    1 for r in schedule if r["source"] == "simulated"
                ),
                "years_actual": sum(
                    1 for r in schedule if r["source"] == "actual"
                ),
                "years_projected": sum(
                    1 for r in schedule if r["source"] == "projected"
                ),
            }
        )

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": None,
        }

    # ------------------------------------------------------------------
    # Market instruments (stock, mutual_fund, crypto, etc.)
    # ------------------------------------------------------------------

    def _generate_market(self, overrides):
        """
        Pure transaction log with running totals.
        No simulated/projected for event-driven instruments.
        """
        schedule = []
        running_units = 0.0
        running_invested = 0.0

        for txn in self.transactions:
            t_amount = float(txn.amount)
            t_units = float(getattr(txn, "units", 0) or 0)
            t_price = float(getattr(txn, "price_per_unit", 0) or 0)
            t_type = getattr(txn, "transaction_type", "buy")

            if t_type in ("buy", "invest"):
                running_units += t_units
                running_invested += t_amount
            elif t_type in ("sell", "redeem"):
                running_units -= t_units
                # Partial cost basis reduction (average cost)
                if running_units > 0 and t_units > 0:
                    avg_cost = running_invested / (
                        running_units + t_units
                    )
                    running_invested -= avg_cost * t_units
                else:
                    running_invested = 0.0
            elif t_type == "dividend":
                pass  # dividend doesn't change units or invested

            schedule.append(
                {
                    "date": txn.date.isoformat(),
                    "action": t_type,
                    "amount": round(t_amount, 2),
                    "units": round(t_units, 4),
                    "price_per_unit": round(t_price, 4),
                    "running_units": round(running_units, 4),
                    "running_invested": round(running_invested, 2),
                    "source": "actual",
                }
            )

        summary = self._build_summary()
        summary.update(
            {
                "total_transactions": len(schedule),
                "current_units": round(running_units, 4),
                "avg_cost_per_unit": round(
                    running_invested / running_units
                    if running_units > 0
                    else 0,
                    4,
                ),
            }
        )

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": None,
        }

    # ------------------------------------------------------------------
    # Bonds (corporate_bond, govt_bond, sgb)
    # ------------------------------------------------------------------

    def _generate_bond(self, overrides):
        """
        Coupon schedule: simulated past coupons, actual dividend
        transactions, projected future coupons + principal redemption.
        """
        h = self.holding
        face_value = float(
            overrides.get(
                "face_value",
                self._safe_meta(h, "face_value", h.principal_amount),
            )
        )
        coupon_rate = float(
            overrides.get(
                "coupon_rate",
                self._safe_meta(
                    h, "coupon_rate", getattr(h, "interest_rate", 0) or 0
                ),
            )
        )
        frequency = overrides.get(
            "coupon_frequency",
            self._safe_meta(h, "coupon_frequency", "half_yearly"),
        )
        tenure_months = int(
            overrides.get(
                "tenure_months",
                self._safe_meta(h, "tenure_months", 120),
            )
        )

        freq_map = {
            "monthly": 12,
            "quarterly": 4,
            "half_yearly": 2,
            "yearly": 1,
        }
        coupons_per_year = freq_map.get(frequency, 2)
        months_per_coupon = 12 // coupons_per_year
        coupon_amount = face_value * (coupon_rate / 100) / coupons_per_year

        start = self.lsd or date.today()
        today = date.today()
        maturity_date = start + relativedelta(months=tenure_months)
        total_coupons = max(
            1, math.ceil(tenure_months / months_per_coupon)
        )

        # Index actual dividend/coupon transactions by approximate date
        actual_dates = set()
        actual_txn_map = {}
        for txn in self.transactions:
            t_type = getattr(txn, "transaction_type", "")
            if t_type in ("dividend", "coupon", "interest"):
                key = txn.date.isoformat()[:7]
                actual_dates.add(key)
                actual_txn_map[key] = float(txn.amount)

        schedule = []
        period_num = 0

        for c in range(total_coupons):
            period_num += 1
            coupon_date = start + relativedelta(
                months=(c + 1) * months_per_coupon
            )
            coupon_key = coupon_date.isoformat()[:7]

            if coupon_key in actual_dates:
                source = "actual"
                amount = actual_txn_map[coupon_key]
            elif coupon_date <= today:
                source = "simulated"
                amount = coupon_amount
            else:
                source = "projected"
                amount = coupon_amount

            schedule.append(
                {
                    "period": period_num,
                    "coupon_date": coupon_date.isoformat(),
                    "coupon_amount": round(amount, 2),
                    "source": source,
                }
            )

        # Add principal redemption at maturity
        if maturity_date > today:
            schedule.append(
                {
                    "period": period_num + 1,
                    "coupon_date": maturity_date.isoformat(),
                    "coupon_amount": round(face_value, 2),
                    "source": "projected",
                }
            )

        total_coupon_income = sum(
            r["coupon_amount"]
            for r in schedule
            if r["coupon_date"] != maturity_date.isoformat()
            or r["source"] != "projected"
        )
        # Exclude maturity redemption from coupon income
        coupon_only = [
            r
            for r in schedule
            if not (
                r["period"] == period_num + 1
                and r["source"] == "projected"
            )
        ]
        total_coupon_income = sum(r["coupon_amount"] for r in coupon_only)

        summary = self._build_summary()
        summary.update(
            {
                "face_value": round(face_value, 2),
                "coupon_rate": coupon_rate,
                "coupon_frequency": frequency,
                "coupon_amount_per_period": round(coupon_amount, 2),
                "tenure_months": tenure_months,
                "maturity_date": maturity_date.isoformat(),
                "total_coupon_income": round(total_coupon_income, 2),
                "periods_simulated": sum(
                    1 for r in schedule if r["source"] == "simulated"
                ),
                "periods_actual": sum(
                    1 for r in schedule if r["source"] == "actual"
                ),
                "periods_projected": sum(
                    1 for r in schedule if r["source"] == "projected"
                ),
                "periods_total": len(schedule),
            }
        )

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": None,
        }

    # ------------------------------------------------------------------
    # Generic fallback
    # ------------------------------------------------------------------

    def _generate_generic(self, overrides):
        """
        Fallback: return the raw transaction log.
        """
        schedule = []
        for txn in self.transactions:
            t_type = getattr(txn, "transaction_type", "unknown")
            schedule.append(
                {
                    "date": txn.date.isoformat(),
                    "action": t_type,
                    "amount": round(float(txn.amount), 2),
                    "source": "actual",
                }
            )

        summary = self._build_summary()
        summary.update(
            {
                "total_transactions": len(schedule),
            }
        )

        return {
            "schedule": schedule,
            "summary": summary,
            "reconciliation": None,
        }

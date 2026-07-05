"""India-focused tax calculation service with versioned regimes."""
from .tax_configs import get_config


class TaxService:
    def __init__(self, financial_year: int = 2025, regime: str = "new"):
        self.fy = financial_year
        self.regime = regime
        self.config = get_config(financial_year)
        self.regime_config = self.config.get(f"{regime}_regime", self.config["new_regime"])

    def _compute_slab_tax(self, taxable_income: float) -> float:
        """Apply tax slabs to taxable income."""
        tax = 0.0
        for lower, upper, rate in self.regime_config["slabs"]:
            if taxable_income <= lower:
                break
            taxable_in_slab = min(taxable_income, upper) - lower
            tax += taxable_in_slab * rate / 100
        return round(tax, 2)

    def _apply_surcharge(self, tax: float, taxable_income: float) -> float:
        """Apply surcharge based on income level.

        Bracket tuples are (lower_exclusive_of_prev_bracket, upper_inclusive, rate).
        We match the first bracket where ``lower <= taxable_income <= upper``
        (inclusive on both ends of a bracket) so that boundary values at
        ₹50L / ₹1Cr / ₹2Cr / ₹5Cr get the correct surcharge.
        """
        brackets = self.regime_config.get("surcharge", [])
        surcharge_rate = 0
        for lower, upper, rate in brackets:
            if lower <= taxable_income <= upper:
                surcharge_rate = rate
                break
        else:
            # Income above the highest bracket — apply the last rate.
            if brackets and taxable_income > brackets[-1][1]:
                surcharge_rate = brackets[-1][2]
        return round(tax * surcharge_rate, 2)

    def _apply_cess(self, tax_plus_surcharge: float) -> float:
        """Apply Health & Education Cess."""
        return round(tax_plus_surcharge * self.regime_config["cess_rate"], 2)

    def calculate_income_tax(self, gross_income: float, deductions: dict | None = None) -> dict:
        """
        Calculate income tax for given gross income.

        deductions: {
            "80c": float,          # PPF, ELSS, etc. (max 1.5L)
            "80ccd_1b": float,     # NPS additional (max 50K)
            "80d": float,          # Health insurance (max 75K)
            "80e": float,          # Education loan interest (no limit)
            "24b": float,          # Home loan interest (max 2L self-occupied)
            "hra": float,          # HRA exemption
            "other": float,        # Other deductions
        }
        """
        deductions = deductions or {}

        # Standard deduction
        std_deduction = self.regime_config.get("standard_deduction", 0)
        taxable = max(0, gross_income - std_deduction)

        # Apply deductions (only in old regime)
        total_deductions = 0
        deduction_details = {}
        if self.regime_config.get("deductions_allowed"):
            for section, amount in deductions.items():
                if section == "80c":
                    allowed = min(float(amount), self.regime_config.get("section_80c_limit", 150000))
                elif section == "80ccd_1b":
                    allowed = min(float(amount), self.regime_config.get("section_80ccd_1b_limit", 50000))
                elif section == "80d":
                    max_80d = self.regime_config.get("section_80d_limit_self", 25000) + self.regime_config.get("section_80d_limit_parents", 50000)
                    allowed = min(float(amount), max_80d)
                elif section == "24b":
                    allowed = min(float(amount), self.regime_config.get("section_24b_limit_self_occupied", 200000))
                elif section == "hra":
                    allowed = float(amount)  # HRA exemption calculated externally
                else:
                    allowed = float(amount)

                deduction_details[section] = round(allowed, 2)
                total_deductions += allowed

            taxable = max(0, taxable - total_deductions)

        # Slab tax
        slab_tax = self._compute_slab_tax(taxable)

        # Rebate u/s 87A
        rebate = 0
        rebate_limit = self.regime_config.get("rebate_limit", 0)
        rebate_max = self.regime_config.get("rebate_max", 0)
        if taxable <= rebate_limit:
            rebate = min(slab_tax, rebate_max)

        tax_after_rebate = max(0, slab_tax - rebate)

        # Surcharge
        surcharge = self._apply_surcharge(tax_after_rebate, taxable)

        # Cess
        cess = self._apply_cess(tax_after_rebate + surcharge)

        total_tax = round(tax_after_rebate + surcharge + cess, 2)
        effective_rate = round((total_tax / gross_income * 100) if gross_income > 0 else 0, 2)

        return {
            "gross_income": round(gross_income, 2),
            "standard_deduction": std_deduction,
            "total_deductions": round(total_deductions, 2),
            "deduction_details": deduction_details,
            "taxable_income": round(taxable, 2),
            "slab_tax": slab_tax,
            "rebate_87a": rebate,
            "tax_after_rebate": tax_after_rebate,
            "surcharge": surcharge,
            "cess": cess,
            "total_tax": total_tax,
            "effective_rate_pct": effective_rate,
            "regime": self.regime,
            "financial_year": self.fy,
        }

    def calculate_salary_tax(self, salary_components: dict) -> dict:
        """
        Calculate tax from salary components.

        salary_components: {
            "basic_salary": float (annual),
            "hra": float (annual),
            "special_allowance": float (annual),
            "pf_deduction": float (annual employee share),
            "professional_tax": float (annual),
            "tds": float (annual TDS already deducted),
            "rent_paid": float (annual, for HRA exemption calc),
            "is_metro": bool (for HRA: 50% vs 40% of basic),
        }
        """
        basic = float(salary_components.get("basic_salary", 0))
        hra_received = float(salary_components.get("hra", 0))
        special = float(salary_components.get("special_allowance", 0))
        pf = float(salary_components.get("pf_deduction", 0))
        pt = float(salary_components.get("professional_tax", 0))
        tds = float(salary_components.get("tds", 0))
        rent = float(salary_components.get("rent_paid", 0))
        is_metro = salary_components.get("is_metro", True)

        gross = basic + hra_received + special

        # HRA exemption (only old regime)
        hra_exempt = 0
        if self.regime == "old" and rent > 0 and hra_received > 0:
            hra_50_40 = basic * (0.5 if is_metro else 0.4)
            rent_minus_10 = max(0, rent - 0.1 * basic)
            hra_exempt = min(hra_received, hra_50_40, rent_minus_10)

        deductions = {}
        if self.regime == "old":
            deductions["80c"] = min(pf, 150000)  # PF counts under 80C
            if pt > 0:
                deductions["other"] = pt
            if hra_exempt > 0:
                deductions["hra"] = hra_exempt

        tax_result = self.calculate_income_tax(gross, deductions)

        monthly_gross = round(gross / 12, 2)
        monthly_tax = round(tax_result["total_tax"] / 12, 2)
        monthly_pf = round(pf / 12, 2)
        monthly_pt = round(pt / 12, 2)
        monthly_net = round(monthly_gross - monthly_tax - monthly_pf - monthly_pt, 2)

        return {
            **tax_result,
            "salary_breakdown": {
                "annual_gross": round(gross, 2),
                "annual_pf": round(pf, 2),
                "annual_pt": round(pt, 2),
                "annual_hra_exempt": round(hra_exempt, 2),
                "annual_net": round(gross - tax_result["total_tax"] - pf - pt, 2),
                "monthly_gross": monthly_gross,
                "monthly_tax": monthly_tax,
                "monthly_pf": monthly_pf,
                "monthly_pt": monthly_pt,
                "monthly_net": monthly_net,
            },
            "tds_already_paid": round(tds, 2),
            "remaining_tax": round(max(0, tax_result["total_tax"] - tds), 2),
        }

    def compare_regimes(self, gross_income: float, deductions: dict | None = None) -> dict:
        """Compare tax under old and new regimes."""
        old_svc = TaxService(self.fy, "old")
        new_svc = TaxService(self.fy, "new")

        old_result = old_svc.calculate_income_tax(gross_income, deductions)
        new_result = new_svc.calculate_income_tax(gross_income)  # New regime: no deductions

        old_tax = old_result["total_tax"]
        new_tax = new_result["total_tax"]

        return {
            "old_regime": old_result,
            "new_regime": new_result,
            "recommended": "old" if old_tax < new_tax else "new",
            "savings": round(abs(old_tax - new_tax), 2),
        }

    def calculate_income_type_tax(
        self,
        income_type: str,
        annual_income: float,
        metadata: dict | None = None,
        deductions: dict | None = None,
    ) -> dict:
        """Calculate tax for a specific income type with type-specific rules."""
        metadata = metadata or {}
        deductions = deductions or {}
        tds_paid = float(metadata.get("tds_amount", 0)) * 12  # Monthly TDS * 12

        if income_type in ("salary", "pension"):
            # Delegate to salary calculator if components available
            components = {
                "basic_salary": float(metadata.get("basic_salary", 0)) * 12,
                "hra": float(metadata.get("hra", 0)) * 12,
                "special_allowance": float(metadata.get("special_allowance", 0)) * 12,
                "pf_deduction": float(metadata.get("pf_deduction", 0)) * 12,
                "professional_tax": float(metadata.get("professional_tax", 0)) * 12,
                "tds": tds_paid,
                "rent_paid": float(metadata.get("rent_paid", 0)) * 12,
                "is_metro": metadata.get("is_metro", True),
            }
            if components["basic_salary"] > 0:
                result = self.calculate_salary_tax(components)
            else:
                result = self.calculate_income_tax(annual_income, deductions)
                result["tds_already_paid"] = tds_paid

        elif income_type == "freelance":
            is_presumptive = metadata.get("presumptive_44ada", True)
            if is_presumptive:
                taxable_income = annual_income * 0.5  # 50% of gross under 44ADA
            else:
                taxable_income = annual_income
            result = self.calculate_income_tax(taxable_income, deductions)
            result["presumptive_income"] = round(taxable_income, 2)
            result["tds_already_paid"] = tds_paid

        elif income_type == "business_income":
            is_presumptive = metadata.get("presumptive_44ad", True)
            is_digital = metadata.get("digital_receipts", False)
            pct = 6 if is_digital else float(metadata.get("presumptive_pct", 8))
            if is_presumptive:
                taxable_income = annual_income * pct / 100
            else:
                taxable_income = annual_income
            result = self.calculate_income_tax(taxable_income, deductions)
            result["presumptive_income"] = round(taxable_income, 2)
            result["presumptive_rate"] = pct
            result["tds_already_paid"] = tds_paid

        elif income_type == "rental_income":
            municipal_tax = float(metadata.get("municipal_tax_annual", 0))
            loan_interest = float(metadata.get("home_loan_interest", 0))
            is_let_out = metadata.get("is_let_out", True)
            share_pct = float(metadata.get("co_owner_share_pct", 100)) / 100

            gross_rental = annual_income * share_pct
            nav = gross_rental - municipal_tax  # Net Annual Value
            std_deduction_30 = nav * 0.3  # 30% standard deduction
            taxable_hp = nav - std_deduction_30

            # Section 24b: interest deduction
            if is_let_out:
                taxable_hp -= loan_interest  # Unlimited for let-out
            else:
                taxable_hp -= min(loan_interest, 200000)  # 2L cap for self-occupied

            taxable_hp = max(0, taxable_hp)
            result = self.calculate_income_tax(taxable_hp, deductions)
            result["nav"] = round(nav, 2)
            result["standard_deduction_30pct"] = round(std_deduction_30, 2)
            result["section_24b_deduction"] = round(
                min(loan_interest, 200000) if not is_let_out else loan_interest, 2
            )
            result["tds_already_paid"] = tds_paid

        elif income_type == "dividend_income":
            interest_expense = float(metadata.get("interest_to_earn", 0))
            deduction_20pct = min(interest_expense, annual_income * 0.2)  # Max 20% of dividend
            taxable = annual_income - deduction_20pct
            result = self.calculate_income_tax(taxable, deductions)
            result["interest_deduction"] = round(deduction_20pct, 2)
            result["tds_already_paid"] = tds_paid

        elif income_type == "interest_income":
            # Full amount at slab rate
            result = self.calculate_income_tax(annual_income, deductions)
            result["tds_already_paid"] = tds_paid
            # 80TTA deduction for savings interest (up to 10K) is handled in deductions

        elif income_type == "capital_gains":
            from apps.core.tax_utils import classify_capital_gain
            asset_type = metadata.get("asset_type", "equity")
            # Map generic asset_type to investment_type keys expected by classify_capital_gain
            cg_type_map = {
                "equity": "stock", "debt": "corporate_bond",
                "real_estate": "real_estate", "gold": "sgb", "crypto": "crypto",
            }
            cg_investment_type = cg_type_map.get(asset_type, asset_type)
            holding_months = int(metadata.get("holding_period_months", 0))
            cg_result = classify_capital_gain(cg_investment_type, holding_months, annual_income)
            result = {
                "gross_income": annual_income,
                "taxable_income": cg_result.get("taxable_amount", annual_income),
                "total_tax": round(cg_result.get("estimated_tax", 0), 2),
                "effective_rate_pct": round(cg_result.get("tax_rate", 0) or 0, 2),
                "gain_type": cg_result.get("classification", ""),
                "tax_rate": cg_result.get("tax_rate", 0),
                "exemption": round(cg_result.get("exemption", 0), 2),
                "regime": self.regime,
                "financial_year": self.fy,
                "special_rate": True,
            }
            result["tds_already_paid"] = tds_paid
        else:
            result = self.calculate_income_tax(annual_income, deductions)
            result["tds_already_paid"] = tds_paid

        # Common: remaining tax calculation
        total_tax = result.get("total_tax", 0)
        remaining = max(0, total_tax - result.get("tds_already_paid", 0))
        result["remaining_tax"] = round(remaining, 2)
        result["monthly_tax"] = round(remaining / 12, 2)
        result["quarterly_tax"] = round(remaining / 4, 2)
        result["income_type"] = income_type
        result["income_head"] = {
            "salary": "Salary", "pension": "Salary",
            "freelance": "Business & Profession", "business_income": "Business & Profession",
            "rental_income": "House Property",
            "dividend_income": "Other Sources", "interest_income": "Other Sources",
            "capital_gains": "Capital Gains",
        }.get(income_type, "Other Sources")

        return result

    def calculate_advance_tax_schedule(
        self,
        total_tax: float,
        tds_paid: float,
        strategy: str = "monthly",
        financial_year: int = 2025,
    ) -> dict:
        """Calculate advance tax payment schedule."""
        from datetime import date

        remaining = max(0, total_tax - tds_paid)

        if remaining <= 0:
            return {
                "remaining_tax": 0,
                "strategy": strategy,
                "payments": [],
                "per_payment_amount": 0,
                "note": "TDS covers full tax liability. No additional payments needed.",
            }

        fy_start_year = financial_year  # FY 2025 = Apr 2025 to Mar 2026

        if strategy == "monthly":
            per_payment = round(remaining / 12, 2)
            today = date.today()
            # Start from 1st of next month
            if today.month == 12:
                first = date(today.year + 1, 1, 1)
            else:
                first = date(today.year, today.month + 1, 1)

            return {
                "remaining_tax": round(remaining, 2),
                "strategy": "monthly",
                "per_payment_amount": per_payment,
                "frequency": "monthly",
                "first_payment_date": first.isoformat(),
                "total_payments": 12,
                "payments": [{"date": first.isoformat(), "amount": per_payment}],
            }

        elif strategy == "quarterly":
            # Indian advance tax schedule: 15 Jun, 15 Sep, 15 Dec, 15 Mar
            # Cumulative: 15%, 45%, 75%, 100%
            dates = [
                date(fy_start_year, 6, 15),
                date(fy_start_year, 9, 15),
                date(fy_start_year, 12, 15),
                date(fy_start_year + 1, 3, 15),
            ]
            incremental_pcts = [0.15, 0.30, 0.30, 0.25]

            # Filter out past dates
            today = date.today()
            future_payments = []
            remaining_pct = 0
            for d, pct in zip(dates, incremental_pcts):
                if d > today:
                    future_payments.append({
                        "date": d.isoformat(),
                        "amount": round(remaining * pct, 2),
                        "pct": pct * 100,
                    })
                    remaining_pct += pct

            if not future_payments:
                return {
                    "remaining_tax": round(remaining, 2),
                    "strategy": "quarterly",
                    "payments": [],
                    "per_payment_amount": round(remaining, 2),
                    "note": "All advance tax dates have passed. Pay full remaining at filing.",
                }

            # Redistribute to cover remaining among future dates
            per_payment = round(remaining / len(future_payments), 2)

            return {
                "remaining_tax": round(remaining, 2),
                "strategy": "quarterly",
                "per_payment_amount": per_payment,
                "frequency": "quarterly",
                "first_payment_date": future_payments[0]["date"],
                "total_payments": len(future_payments),
                "payments": future_payments,
            }

        else:  # annual
            return {
                "remaining_tax": round(remaining, 2),
                "strategy": "annual",
                "per_payment_amount": round(remaining, 2),
                "frequency": "annual",
                "first_payment_date": date(fy_start_year + 1, 3, 15).isoformat(),
                "total_payments": 1,
                "payments": [{
                    "date": date(fy_start_year + 1, 3, 15).isoformat(),
                    "amount": round(remaining, 2),
                }],
                "note": "Single payment before March 15. Consider quarterly to avoid interest u/s 234C.",
            }

    def get_slabs(self) -> list:
        """Return formatted slab info."""
        slabs = []
        for lower, upper, rate in self.regime_config["slabs"]:
            slabs.append({
                "from": lower,
                "to": upper if upper != float("inf") else None,
                "rate": rate,
            })
        return slabs

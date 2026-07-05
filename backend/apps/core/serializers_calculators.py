"""Input serializers for standalone calculator endpoints."""
from rest_framework import serializers


class FDMaturitySerializer(serializers.Serializer):
    deposit_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=25)
    tenure_months = serializers.IntegerField(min_value=1)
    compounding_frequency = serializers.ChoiceField(
        choices=["monthly", "quarterly", "semi_annual", "annual"],
        default="quarterly",
    )
    is_cumulative = serializers.BooleanField(default=True)


class SIPProjectionSerializer(serializers.Serializer):
    sip_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=100)
    total_installments = serializers.IntegerField(min_value=1, max_value=600)
    completed_installments = serializers.IntegerField(min_value=0, default=0, required=False)
    step_up_pct = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=100, required=False, default=0,
    )


class RDMaturitySerializer(serializers.Serializer):
    monthly_deposit = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    interest_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=25)
    tenure_months = serializers.IntegerField(min_value=1)


class PPFProjectionSerializer(serializers.Serializer):
    annual_contribution = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=0)
    current_balance = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=0, default=0)
    interest_rate = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=25, required=False, default=7.1,
    )
    year_of_opening = serializers.IntegerField(min_value=1968, required=False)
    extension_blocks = serializers.IntegerField(min_value=0, default=0, required=False)


class BondYTMSerializer(serializers.Serializer):
    face_value = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    coupon_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100)
    purchase_price = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    maturity_date = serializers.DateField()
    units = serializers.IntegerField(min_value=1, default=1, required=False)
    coupon_frequency = serializers.ChoiceField(
        choices=["monthly", "quarterly", "semi_annual", "annual"],
        default="semi_annual",
        required=False,
    )


class AmortizationSerializer(serializers.Serializer):
    principal = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    annual_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=50)
    tenure_months = serializers.IntegerField(min_value=1, max_value=600)
    emi = serializers.DecimalField(
        max_digits=15, decimal_places=2, min_value=0, required=False, default=None,
    )


class PrepaymentImpactSerializer(serializers.Serializer):
    current_balance = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    annual_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=50)
    remaining_months = serializers.IntegerField(min_value=1, max_value=600)
    emi = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    prepay_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    strategy = serializers.ChoiceField(
        choices=["reduce_tenure", "reduce_emi"],
        default="reduce_tenure",
        required=False,
    )


class CCPayoffSerializer(serializers.Serializer):
    balance = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    monthly_rate_pct = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=10)
    min_payment_pct = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=100, required=False, default=5,
    )


class RetirementCorpusSerializer(serializers.Serializer):
    current_age = serializers.IntegerField(min_value=18, max_value=80)
    target_age = serializers.IntegerField(min_value=30, max_value=90)
    desired_monthly_income = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    expected_inflation = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=30, required=False, default=6,
    )
    expected_return_pre = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=50, required=False, default=12,
    )
    expected_return_post = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=50, required=False, default=8,
    )
    life_expectancy = serializers.IntegerField(min_value=50, max_value=100, required=False, default=85)
    existing_retirement_corpus = serializers.DecimalField(
        max_digits=15, decimal_places=2, min_value=0, required=False, default=0,
    )


class FutureCostSerializer(serializers.Serializer):
    current_cost = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    inflation_rate = serializers.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=30)
    years = serializers.IntegerField(min_value=1, max_value=50)


class MonthlySavingsSerializer(serializers.Serializer):
    target_amount = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=1)
    current_savings = serializers.DecimalField(max_digits=15, decimal_places=2, min_value=0, default=0)
    months = serializers.IntegerField(min_value=1, max_value=600)
    expected_annual_return = serializers.DecimalField(
        max_digits=5, decimal_places=2, min_value=0, max_value=50, required=False, default=0,
    )

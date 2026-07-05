"""URL routes for standalone calculator endpoints."""
from django.urls import path

from apps.core.views_calculators import (
    FDMaturityView,
    SIPProjectionView,
    RDMaturityView,
    PPFProjectionView,
    BondYTMView,
    AmortizationView,
    PrepaymentImpactView,
    CCPayoffView,
    RetirementCorpusView,
    FutureCostView,
    MonthlySavingsView,
)
from apps.core.views_tax import IncomeTaxCalculateView

urlpatterns = [
    path("fd-maturity/", FDMaturityView.as_view()),
    path("sip-projection/", SIPProjectionView.as_view()),
    path("rd-maturity/", RDMaturityView.as_view()),
    path("ppf-projection/", PPFProjectionView.as_view()),
    path("bond-ytm/", BondYTMView.as_view()),
    path("amortization/", AmortizationView.as_view()),
    path("prepayment-impact/", PrepaymentImpactView.as_view()),
    path("cc-payoff/", CCPayoffView.as_view()),
    path("retirement-corpus/", RetirementCorpusView.as_view()),
    path("future-cost/", FutureCostView.as_view()),
    path("monthly-savings/", MonthlySavingsView.as_view()),
    path("income-tax/", IncomeTaxCalculateView.as_view(), name="calculator-income-tax"),
]

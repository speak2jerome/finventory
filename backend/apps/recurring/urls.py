"""Recurring URL patterns."""
from django.urls import path

from apps.recurring.views import (
    ApproveInstanceView,
    GenerateRecurringView,
    RecurringInstanceListView,
    RecurringRuleCancelView,
    RecurringRuleDetailView,
    RecurringRuleListCreateView,
    RecurringRulePauseView,
    RecurringRuleResumeView,
    SkipInstanceView,
    TaxIntegratedIncomeView,
    UpcomingInstancesView,
)

urlpatterns = [
    path("", RecurringRuleListCreateView.as_view(), name="recurring-list-create"),
    path("<uuid:pk>/", RecurringRuleDetailView.as_view(), name="recurring-detail"),
    path("<uuid:pk>/pause/", RecurringRulePauseView.as_view(), name="recurring-pause"),
    path("<uuid:pk>/resume/", RecurringRuleResumeView.as_view(), name="recurring-resume"),
    path("<uuid:pk>/cancel/", RecurringRuleCancelView.as_view(), name="recurring-cancel"),
    path("<uuid:rule_id>/instances/", RecurringInstanceListView.as_view(), name="recurring-instances"),
    path("instances/upcoming/", UpcomingInstancesView.as_view(), name="recurring-upcoming"),
    path("instances/<uuid:pk>/approve/", ApproveInstanceView.as_view(), name="recurring-approve"),
    path("instances/<uuid:pk>/skip/", SkipInstanceView.as_view(), name="recurring-skip"),
    path("generate/", GenerateRecurringView.as_view(), name="recurring-generate"),
    path("tax-integration/", TaxIntegratedIncomeView.as_view(), name="tax-integration"),
]

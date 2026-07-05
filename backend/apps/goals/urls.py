"""Goal URL patterns."""
from django.urls import path

from apps.goals.views import (
    CreateGoalFromSeekView,
    GoalAbandonView,
    GoalContributionsView,
    GoalContributeView,
    GoalDetailView,
    GoalListCreateView,
    GoalProgressView,
)

urlpatterns = [
    path("from-goal-seek/", CreateGoalFromSeekView.as_view(), name="goal-from-seek"),
    path("", GoalListCreateView.as_view(), name="goal-list-create"),
    path("<uuid:pk>/", GoalDetailView.as_view(), name="goal-detail"),
    path("<uuid:pk>/contribute/", GoalContributeView.as_view(), name="goal-contribute"),
    path("<uuid:pk>/contributions/", GoalContributionsView.as_view(), name="goal-contributions"),
    path("<uuid:pk>/progress/", GoalProgressView.as_view(), name="goal-progress"),
    path("<uuid:pk>/abandon/", GoalAbandonView.as_view(), name="goal-abandon"),
]

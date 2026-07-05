"""Admin portal URL patterns."""
from django.urls import path

from apps.admin_portal.views import (
    AdminCreateUserView,
    AdminDashboardView,
    AdminFeatureListView,
    AdminGroupCreateView,
    AdminGroupDetailView,
    AdminGroupListView,
    AdminResetPasswordView,
    AdminUserDetailView,
    AdminUserListView,
    AdminUserOverviewView,
    AdminUserSessionsView,
    AdminUserUpdateView,
)

urlpatterns = [
    path("dashboard/", AdminDashboardView.as_view(), name="admin-dashboard"),
    path("users/", AdminUserListView.as_view(), name="admin-users"),
    path("users/create/", AdminCreateUserView.as_view(), name="admin-user-create"),
    path("users/<uuid:pk>/", AdminUserDetailView.as_view(), name="admin-user-detail"),
    path("users/<uuid:pk>/overview/", AdminUserOverviewView.as_view(), name="admin-user-overview"),
    path("users/<uuid:pk>/update/", AdminUserUpdateView.as_view(), name="admin-user-update"),
    path("users/<uuid:pk>/reset-password/", AdminResetPasswordView.as_view(), name="admin-user-reset-password"),
    path("users/<uuid:pk>/sessions/", AdminUserSessionsView.as_view(), name="admin-user-sessions"),
    path("groups/", AdminGroupListView.as_view(), name="admin-group-list"),
    path("groups/create/", AdminGroupCreateView.as_view(), name="admin-group-create"),
    path("groups/<uuid:pk>/", AdminGroupDetailView.as_view(), name="admin-group-detail"),
    path("features/", AdminFeatureListView.as_view(), name="admin-feature-list"),
]

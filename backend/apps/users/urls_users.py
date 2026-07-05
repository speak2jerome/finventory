"""User URL patterns."""
from django.urls import path

from apps.users.views import (
    ChangePasswordConfirmOTPView,
    ChangePasswordRequestOTPView,
    ChangePasswordView,
    LogoutOtherSessionsView,
    ProfileView,
    UserFeaturesView,
    UserSessionListView,
)

urlpatterns = [
    path("me/", ProfileView.as_view(), name="user-profile"),

    # Legacy old-password change (still wired for backward compat)
    path("me/change-password/", ChangePasswordView.as_view(), name="user-change-password"),

    # OTP-based change password (new canonical flow)
    path(
        "me/change-password/request-otp/",
        ChangePasswordRequestOTPView.as_view(),
        name="user-change-password-request-otp",
    ),
    path(
        "me/change-password/confirm/",
        ChangePasswordConfirmOTPView.as_view(),
        name="user-change-password-confirm",
    ),

    path("me/sessions/", UserSessionListView.as_view(), name="user-sessions"),
    path("me/sessions/logout-others/", LogoutOtherSessionsView.as_view(), name="user-logout-others"),
    path("me/features/", UserFeaturesView.as_view(), name="user-features"),
]

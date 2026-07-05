"""Auth URL patterns."""
from django.urls import path

from apps.users.views import (
    LoginView,
    LogoutView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    RefreshTokenView,
    SignupCompleteView,
    SignupStartView,
    SignupVerifyOTPView,
)

urlpatterns = [
    # 3-step signup: start (send OTP) → verify (check OTP) → complete (set password)
    path("signup/start/", SignupStartView.as_view(), name="auth-signup-start"),
    path("signup/verify/", SignupVerifyOTPView.as_view(), name="auth-signup-verify"),
    path("signup/complete/", SignupCompleteView.as_view(), name="auth-signup-complete"),

    path("login/", LoginView.as_view(), name="auth-login"),
    path("logout/", LogoutView.as_view(), name="auth-logout"),
    path("token/refresh/", RefreshTokenView.as_view(), name="auth-token-refresh"),
    path(
        "password/reset/request/",
        PasswordResetRequestView.as_view(),
        name="auth-password-reset-request",
    ),
    path(
        "password/reset/confirm/",
        PasswordResetConfirmView.as_view(),
        name="auth-password-reset-confirm",
    ),
]

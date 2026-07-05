"""User serializers."""
import jwt

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.core.feature_permissions import get_user_features
from apps.core.utils import get_client_ip
from apps.users.models import UserSession

User = get_user_model()


class UserGroupBriefSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    name = serializers.CharField()
    slug = serializers.SlugField()


class UserProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(read_only=True)
    user_group = UserGroupBriefSerializer(read_only=True)
    terms_accepted = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name", "full_name",
            "role", "default_currency", "timezone", "onboarding_completed",
            "must_change_password", "user_group", "terms_accepted",
            "created_at",
        ]
        read_only_fields = [
            "id", "email", "role", "created_at",
            "must_change_password", "user_group", "terms_accepted",
        ]

    def get_terms_accepted(self, obj) -> bool:
        from apps.users.services import TermsService
        return TermsService.has_accepted_current(obj)


class ChangePasswordSerializer(serializers.Serializer):
    """Legacy old-password-based change. Kept for backward compat with
    callers that still expect ``POST /users/me/change-password/`` —
    the new OTP-based flow lives at ``/users/me/change-password/...``.
    """
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value


class ChangePasswordConfirmOTPSerializer(serializers.Serializer):
    """Step 2 of the OTP-based password change for a signed-in user."""
    otp = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={"invalid": "OTP must be exactly 6 digits."},
    )
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError(
                {"new_password_confirm": "Passwords do not match."}
            )
        attrs.pop("new_password_confirm")
        return attrs


class SignupStartSerializer(serializers.Serializer):
    """Public input for POST /auth/signup/start/."""
    email = serializers.EmailField()
    first_name = serializers.CharField(max_length=100)
    last_name = serializers.CharField(max_length=100)


class SignupVerifySerializer(serializers.Serializer):
    """Public input for POST /auth/signup/verify/."""
    email = serializers.EmailField()
    otp = serializers.RegexField(
        regex=r"^\d{6}$",
        error_messages={"invalid": "OTP must be exactly 6 digits."},
    )


class SignupCompleteSerializer(serializers.Serializer):
    """Public input for POST /auth/signup/complete/."""
    verification_token = serializers.CharField(max_length=80)
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value

    def validate(self, attrs):
        if attrs["password"] != attrs["password_confirm"]:
            raise serializers.ValidationError(
                {"password_confirm": "Passwords do not match."}
            )
        attrs.pop("password_confirm")
        return attrs


class AcceptTermsSerializer(serializers.Serializer):
    """Input for POST /legal/terms/accept/.

    The client posts back the version it just rendered to the user.
    The service rejects any version that doesn't match the current
    server-side version (so a stale tab can't accept old text on
    behalf of a user who never saw it).
    """
    version = serializers.CharField(max_length=32)


class PasswordResetRequestSerializer(serializers.Serializer):
    """Public input for POST /auth/password/reset/request/."""
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """Public input for POST /auth/password/reset/confirm/."""
    token = serializers.CharField(max_length=64)
    new_password = serializers.CharField(write_only=True, min_length=8)
    new_password_confirm = serializers.CharField(write_only=True, min_length=8)

    def validate_new_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as e:
            raise serializers.ValidationError(e.messages)
        return value

    def validate(self, attrs):
        if attrs["new_password"] != attrs["new_password_confirm"]:
            raise serializers.ValidationError(
                {"new_password_confirm": "Passwords do not match."}
            )
        attrs.pop("new_password_confirm")
        return attrs


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Adds role/email/features to JWT claims and layers brute-force
    protection, new-device notifications, and session-limit handling
    on top of SimpleJWT's default username/password authentication.

    Flow:
        1. Reject the request immediately if the account is locked.
        2. Try to authenticate normally. On AuthenticationFailed,
           bump ``LoginAttemptService`` counters and re-raise with
           a richer ``code=`` and ``detail=`` so the frontend can
           render attempts-remaining or "locked" messaging.
        3. On success, clear the failure counter, detect new
           device fingerprints (and email the user), then handle
           the per-user session limit.
        4. The session-limit handler returns a *409 Conflict* with
           the eviction details when the user has too many active
           sessions and hasn't passed ``confirm_session_evict=true``.
           Once the user confirms, this serializer kicks the oldest
           session and continues normally.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        token["email"] = user.email
        token["must_change_password"] = user.must_change_password
        token["features"] = sorted(get_user_features(user))
        return token

    def validate(self, attrs):
        from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
        from apps.users.services import LoginAttemptService
        from apps.core.email_service import send_new_device_login_email

        request = self.context.get("request")
        request_email = (attrs.get("email") or "").strip().lower()
        confirm_evict = False
        if request is not None:
            confirm_evict = bool(request.data.get("confirm_session_evict"))

        # ---- 1. Pre-auth lockout check ----------------------------------
        # Look up the user before authenticating so we can reject locked
        # accounts without revealing whether the password was correct.
        candidate = User.objects.filter(email__iexact=request_email).first()
        if LoginAttemptService.is_locked(candidate):
            raise PermissionDenied({
                "detail": LoginAttemptService.lockout_message(candidate),
                "code": "account_locked",
            })

        # ---- 2. Authenticate (catch failures to bump counter) -----------
        try:
            data = super().validate(attrs)
        except AuthenticationFailed:
            result = LoginAttemptService.register_failure(candidate)
            if result["locked"]:
                raise PermissionDenied({
                    "detail": LoginAttemptService.lockout_message(candidate),
                    "code": "account_locked",
                })
            remaining = result["remaining"]
            raise AuthenticationFailed({
                "detail": (
                    "Incorrect email or password."
                    if remaining == LoginAttemptService.MAX_ATTEMPTS
                    else f"Incorrect email or password. {remaining} "
                    f"attempt{'s' if remaining != 1 else ''} remaining "
                    "before your account is locked."
                ),
                "code": "invalid_credentials",
                "remaining_attempts": remaining,
            })

        # ---- 3. Successful auth path ------------------------------------
        # Clear any leftover failure counters from previous wrong attempts.
        LoginAttemptService.clear(self.user)

        # Extract device info / IP
        device_info = ""
        ip_address = None
        if request:
            device_info = request.META.get("HTTP_USER_AGENT", "")[:500]
            ip_address = get_client_ip(request)
        device_hash = UserSession.fingerprint(device_info)

        # ---- 3a. Session limit guard ------------------------------------
        # If this login would push the user above the configured concurrent
        # session limit, refuse the request with a 409 (Conflict) and tell
        # the client which session would be evicted. The frontend shows a
        # confirmation modal; on confirm it re-submits the same login with
        # ``confirm_session_evict: true`` and we proceed to evict.
        max_sessions = getattr(settings, "MAX_SESSIONS_PER_USER", 2)
        existing_active = UserSession.objects.filter(
            user=self.user, is_active=True
        ).order_by("created_at")
        existing_count = existing_active.count()
        if existing_count >= max_sessions:
            if not confirm_evict:
                # Bail out: do NOT issue tokens or create the session row.
                from rest_framework.exceptions import APIException

                class SessionLimitExceeded(APIException):
                    status_code = 409
                    default_code = "session_limit_exceeded"

                oldest = existing_active.first()
                raise SessionLimitExceeded({
                    "detail": (
                        f"You're already signed in on {existing_count} "
                        f"device{'s' if existing_count != 1 else ''}. "
                        "Signing in here will sign out the oldest one."
                    ),
                    "code": "session_limit_exceeded",
                    "active_sessions": existing_count,
                    "max_sessions": max_sessions,
                    "oldest_device": (oldest.device_info or "Unknown device") if oldest else "",
                    "oldest_ip": str(oldest.ip_address) if oldest and oldest.ip_address else "",
                })
            # Confirmed eviction — kick the oldest now so the new
            # session fits under the cap once it's created below.
            oldest = existing_active.first()
            if oldest:
                oldest.is_active = False
                oldest.save(update_fields=["is_active", "updated_at"])
                try:
                    from rest_framework_simplejwt.token_blacklist.models import (
                        BlacklistedToken,
                        OutstandingToken,
                    )
                    outstanding = OutstandingToken.objects.filter(
                        jti=oldest.refresh_token_jti
                    ).first()
                    if outstanding:
                        BlacklistedToken.objects.get_or_create(token=outstanding)
                except Exception:
                    pass

        # ---- 3b. New device detection -----------------------------------
        # If we have NEVER seen this device-fingerprint hash for this
        # user before (across all sessions, including inactive ones),
        # email the user a new-sign-in notification. We deliberately
        # check across inactive sessions too so re-using a previously
        # used browser doesn't generate spurious notifications.
        device_seen = UserSession.objects.filter(
            user=self.user, device_fingerprint_hash=device_hash,
        ).exists()
        if not device_seen:
            # Best effort — never block login on email failure.
            try:
                send_new_device_login_email(
                    self.user, ip=ip_address, user_agent=device_info,
                )
            except Exception:
                pass

        # ---- 3c. Create the new session row -----------------------------
        refresh_payload = jwt.decode(
            data["refresh"], options={"verify_signature": False},
        )
        jti = refresh_payload.get("jti", "")
        UserSession.objects.create(
            user=self.user,
            refresh_token_jti=jti,
            device_info=device_info,
            ip_address=ip_address,
            device_fingerprint_hash=device_hash,
        )

        # ---- 4. Response payload ----------------------------------------
        data["user"] = UserProfileSerializer(self.user).data
        data["must_change_password"] = self.user.must_change_password
        data["features"] = sorted(get_user_features(self.user))
        return data


class AdminUserSerializer(serializers.ModelSerializer):
    """Admin-only serializer with additional fields."""

    full_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = [
            "id", "email", "first_name", "last_name", "full_name",
            "role", "is_active", "default_currency", "timezone",
            "onboarding_completed", "created_at", "last_login",
        ]
        read_only_fields = ["id", "email", "created_at", "last_login"]

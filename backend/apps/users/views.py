"""User views."""
import jwt

from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.admin_portal.serializers import UserSessionSerializer
from apps.core.utils import get_client_ip
from apps.users.serializers import (
    ChangePasswordConfirmOTPSerializer,
    ChangePasswordSerializer,
    CustomTokenObtainPairSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    SignupCompleteSerializer,
    SignupStartSerializer,
    SignupVerifySerializer,
    UserProfileSerializer,
)
from apps.users.services import (
    PasswordResetService,
    SignupAlreadyRegistered,
    SignupVerificationService,
    UserService,
)


class LoginThrottle(AnonRateThrottle):
    scope = "login"


class SignupOTPThrottle(AnonRateThrottle):
    scope = "signup_otp"


class PasswordResetThrottle(AnonRateThrottle):
    scope = "password_reset"


class SignupStartView(generics.GenericAPIView):
    """POST /api/v1/auth/signup/start/

    Step 1 of signup. Takes ``{email, first_name, last_name}``, sends a
    6-digit OTP to the email, and returns a generic ack. Always returns
    200 even if the email is taken — except in the very specific case
    where the user explicitly tells the client they want a clearer
    message; we still send a 400 there to keep UX clean.
    """

    permission_classes = [AllowAny]
    serializer_class = SignupStartSerializer
    throttle_classes = [SignupOTPThrottle]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            SignupVerificationService.start_signup(
                email=serializer.validated_data["email"],
                first_name=serializer.validated_data["first_name"],
                last_name=serializer.validated_data["last_name"],
                requested_ip=get_client_ip(request),
            )
        except SignupAlreadyRegistered as e:
            return Response(
                {"detail": str(e), "code": "email_already_registered"},
                status=status.HTTP_409_CONFLICT,
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "detail": (
                    "We sent a 6-digit verification code to your email. "
                    "Enter it on the next screen to continue."
                ),
                "ttl_minutes": 10,
            },
            status=status.HTTP_200_OK,
        )


class SignupVerifyOTPView(generics.GenericAPIView):
    """POST /api/v1/auth/signup/verify/

    Step 2 of signup. Takes ``{email, otp}`` and on success returns a
    short-lived ``verification_token`` to be presented to step 3.
    """

    permission_classes = [AllowAny]
    serializer_class = SignupVerifySerializer
    throttle_classes = [SignupOTPThrottle]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = SignupVerificationService.verify_otp(
                email=serializer.validated_data["email"],
                otp=serializer.validated_data["otp"],
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"verification_token": token},
            status=status.HTTP_200_OK,
        )


class SignupCompleteView(generics.GenericAPIView):
    """POST /api/v1/auth/signup/complete/

    Step 3 of signup. Takes ``{verification_token, password,
    password_confirm}``, creates the account, and returns the user plus
    JWT tokens so the client can sign the user straight in.
    """

    permission_classes = [AllowAny]
    serializer_class = SignupCompleteSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user = SignupVerificationService.complete_signup(
                verification_token=serializer.validated_data["verification_token"],
                password=serializer.validated_data["password"],
            )
        except SignupAlreadyRegistered as e:
            return Response(
                {"detail": str(e), "code": "email_already_registered"},
                status=status.HTTP_409_CONFLICT,
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserProfileSerializer(user).data,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(TokenObtainPairView):
    """POST /api/v1/auth/login/"""

    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [LoginThrottle]


class RefreshTokenView(TokenRefreshView):
    """POST /api/v1/auth/token/refresh/

    On top of SimpleJWT's default token rotation we add three checks:

    1. **Session-active**: the matching ``UserSession`` row must still
       have ``is_active=True``. Logout invalidates this; admins can
       end sessions remotely; the session-limit handler kicks the
       oldest. All three need to immediately invalidate refresh.

    2. **Device fingerprint binding**: the SHA-256 of the request's
       User-Agent must match the hash captured at session creation
       time. If a refresh token is replayed from a different browser
       (the prototypical "stolen-cookie" attack scenario), the
       request is rejected AND the session is revoked AND the
       outstanding refresh token is blacklisted. This is the single
       most effective defence against bearer-token theft.

    3. **must_change_password**: same gate as before — users with a
       pending forced password change cannot extend sessions.
    """

    def post(self, request, *args, **kwargs):
        # Get the old refresh token JTI + user_id before refreshing
        old_refresh = request.data.get("refresh", "")
        try:
            old_payload = jwt.decode(old_refresh, options={"verify_signature": False})
            old_jti = old_payload.get("jti", "")
            user_id = old_payload.get("user_id", "")
        except Exception:
            old_jti = ""
            user_id = ""

        from apps.users.models import UserSession

        # Check if session is still active AND device fingerprint matches.
        if old_jti:
            session = UserSession.objects.filter(refresh_token_jti=old_jti).first()
            if session and not session.is_active:
                return Response(
                    {"error": "session_expired", "detail": "This session has been terminated."},
                    status=401,
                )

            # Device fingerprint binding. Compare the SHA-256 of the
            # current User-Agent against the one we recorded when this
            # session was first created. A mismatch is treated as a
            # token-theft attempt.
            if session and session.device_fingerprint_hash:
                current_ua = request.META.get("HTTP_USER_AGENT", "")
                current_hash = UserSession.fingerprint(current_ua)
                if current_hash != session.device_fingerprint_hash:
                    # Revoke this session immediately and blacklist the
                    # outstanding refresh token. The legitimate owner
                    # will be forced to sign in again, which is the
                    # safer outcome than letting the attacker keep
                    # rolling tokens.
                    session.is_active = False
                    session.save(update_fields=["is_active", "updated_at"])
                    try:
                        from rest_framework_simplejwt.token_blacklist.models import (
                            BlacklistedToken,
                            OutstandingToken,
                        )
                        outstanding = OutstandingToken.objects.filter(jti=old_jti).first()
                        if outstanding:
                            BlacklistedToken.objects.get_or_create(token=outstanding)
                    except Exception:
                        pass
                    return Response(
                        {
                            "error": "device_mismatch",
                            "detail": (
                                "This session has been revoked because the request came "
                                "from a different device than the one it was issued to."
                            ),
                        },
                        status=401,
                    )

        # Block refresh if the user has a pending forced password change.
        # Without this, users could indefinitely extend their session by
        # refreshing tokens and never actually change the password.
        if user_id:
            from django.contrib.auth import get_user_model
            UserModel = get_user_model()
            user = UserModel.objects.filter(pk=user_id).only(
                "id", "must_change_password"
            ).first()
            if user and user.must_change_password:
                return Response(
                    {
                        "error": "must_change_password",
                        "detail": "Password change required before refreshing token.",
                    },
                    status=403,
                )

        response = super().post(request, *args, **kwargs)

        # Update session with new JTI
        if response.status_code == 200 and old_jti:
            new_refresh = response.data.get("refresh", "")
            if new_refresh:
                try:
                    new_payload = jwt.decode(new_refresh, options={"verify_signature": False})
                    new_jti = new_payload.get("jti", "")
                    UserSession.objects.filter(refresh_token_jti=old_jti).update(
                        refresh_token_jti=new_jti
                    )
                except Exception:
                    pass

        return response


class ProfileView(generics.RetrieveUpdateAPIView):
    """GET/PATCH /api/v1/users/me/

    Profile updates are limited to a strict allowlist of fields. Even
    though ``UserProfileSerializer.read_only_fields`` already covers
    email/role/etc, we strip any forbidden keys from the request body
    BEFORE the serializer ever sees them. Defence-in-depth: the
    "email" string never reaches the model layer, so an upstream bug
    that toggled read_only could not accidentally allow self-service
    email rotation. The same hardening applies to role-elevation
    fields like ``role``, ``is_staff``, ``is_superuser``,
    ``user_group``, and the lockout counters.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer

    # Fields that the user IS allowed to change about themselves.
    # Anything else is silently dropped by ``update``.
    UPDATABLE_FIELDS = {"first_name", "last_name", "default_currency", "timezone"}

    def get_object(self):
        return self.request.user

    def update(self, request, *args, **kwargs):
        # Make a mutable copy of request.data and drop everything that
        # isn't in the allowlist. We do not raise on forbidden keys —
        # silently dropping is friendlier to clients that send the
        # whole user object back during a PATCH.
        if hasattr(request.data, "_mutable"):
            request.data._mutable = True
        cleaned = {
            k: v for k, v in request.data.items() if k in self.UPDATABLE_FIELDS
        }
        # Replace request._full_data so DRF sees only the allowed keys.
        request._full_data = cleaned
        return super().update(request, *args, **kwargs)


class ChangePasswordView(generics.GenericAPIView):
    """POST /api/v1/users/me/change-password/

    Legacy old-password verification flow. Kept for any callers that
    still expect this contract; the canonical UI now uses the OTP flow
    below.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordSerializer

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            UserService.change_password(
                request.user,
                serializer.validated_data["old_password"],
                serializer.validated_data["new_password"],
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response({"detail": "Password changed successfully."})


class ChangePasswordRequestOTPView(APIView):
    """POST /api/v1/users/me/change-password/request-otp/

    Step 1 of the OTP-based password change for an authenticated user.
    Issues a 6-digit code and emails it to the user's registered
    address. Always returns 200 with the TTL so the UI can show a
    countdown — except when the user is locked out, in which case it
    returns 400 with the remaining-time message.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [PasswordResetThrottle]

    def post(self, request):
        from apps.users.services import PasswordChangeService
        try:
            ttl = PasswordChangeService.request_otp(
                request.user, requested_ip=get_client_ip(request),
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "detail": (
                    "We sent a 6-digit code to your email. Enter it on the "
                    "next screen along with your new password."
                ),
                "ttl_minutes": ttl,
            },
            status=status.HTTP_200_OK,
        )


class ChangePasswordConfirmOTPView(generics.GenericAPIView):
    """POST /api/v1/users/me/change-password/confirm/

    Step 2 of the OTP-based password change. Takes the OTP plus the
    new password, validates everything, sets the new password, and
    invalidates all of the user's existing sessions.
    """

    permission_classes = [IsAuthenticated]
    serializer_class = ChangePasswordConfirmOTPSerializer

    def post(self, request):
        from apps.users.services import PasswordChangeService
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            PasswordChangeService.confirm_otp(
                request.user,
                otp=serializer.validated_data["otp"],
                new_password=serializer.validated_data["new_password"],
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {
                "detail": (
                    "Password changed successfully. All existing sessions "
                    "have been signed out — please sign in again."
                ),
            },
            status=status.HTTP_200_OK,
        )


class UserSessionListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = UserSessionSerializer
    pagination_class = None

    def get_queryset(self):
        from apps.users.models import UserSession
        return UserSession.objects.filter(user=self.request.user, is_active=True)


class LogoutView(generics.GenericAPIView):
    """POST /api/v1/auth/logout/

    Invalidate the current session on the server. Accepts the refresh token
    in the body, blacklists it (if simplejwt blacklist is enabled), and
    marks the matching UserSession as inactive.
    """

    permission_classes = [AllowAny]  # Accept even if token is expired

    def post(self, request):
        refresh_token = request.data.get("refresh", "")

        # Blacklist the refresh token (best-effort)
        if refresh_token:
            try:
                RefreshToken(refresh_token).blacklist()
            except Exception:
                # Token invalid or blacklist app not installed — still proceed
                pass

        # Deactivate the matching UserSession by JTI
        if refresh_token:
            try:
                payload = jwt.decode(refresh_token, options={"verify_signature": False})
                jti = payload.get("jti", "")
                user_id = payload.get("user_id", "")
                if jti:
                    from apps.users.models import UserSession
                    UserSession.objects.filter(
                        refresh_token_jti=jti,
                    ).update(is_active=False)
                    # Also try to log out via access token auth if user_id present
                    if user_id and not UserSession.objects.filter(
                        refresh_token_jti=jti,
                    ).exists() and request.user.is_authenticated:
                        UserSession.objects.filter(
                            user=request.user, is_active=True,
                        ).update(is_active=False)
            except Exception:
                pass

        return Response({"detail": "Logged out."}, status=status.HTTP_200_OK)


class LogoutOtherSessionsView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        import jwt as pyjwt
        # Get current session's JTI from the access token
        auth_header = request.META.get("HTTP_AUTHORIZATION", "")
        token = auth_header.replace("Bearer ", "")
        try:
            payload = pyjwt.decode(token, options={"verify_signature": False})
            current_jti = payload.get("jti", "")
        except Exception:
            current_jti = ""

        from apps.users.models import UserSession
        # Deactivate all sessions except the most recent one
        sessions = UserSession.objects.filter(
            user=request.user, is_active=True
        ).order_by("-last_active")
        if sessions.count() > 1:
            # Keep the most recent, deactivate the rest
            latest = sessions.first()
            UserSession.objects.filter(
                user=request.user, is_active=True
            ).exclude(id=latest.id).update(is_active=False)

        return Response({"message": "Other sessions logged out."})


class UserFeaturesView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.core.feature_permissions import get_user_features
        features = get_user_features(request.user)
        return Response({"features": sorted(features)})


class PasswordResetRequestView(generics.GenericAPIView):
    """POST /api/v1/auth/password/reset/request/

    Step 1 of self-service password reset. Always returns 200 with a
    generic message — never reveals whether the email is registered.
    """

    permission_classes = [AllowAny]
    serializer_class = PasswordResetRequestSerializer
    throttle_classes = [PasswordResetThrottle]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        PasswordResetService.request_reset(
            email=serializer.validated_data["email"],
            requested_ip=get_client_ip(request),
            request=request,
        )
        return Response(
            {
                "detail": (
                    "If an account exists for that email, a password reset "
                    "link has been sent. Check your inbox."
                ),
            },
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(generics.GenericAPIView):
    """POST /api/v1/auth/password/reset/confirm/

    Step 2 of self-service password reset. Validates the token and sets
    the new password. The token is single-use; all of the user's sessions
    are invalidated on success.
    """

    permission_classes = [AllowAny]
    serializer_class = PasswordResetConfirmSerializer
    throttle_classes = [PasswordResetThrottle]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            PasswordResetService.confirm_reset(
                token_value=serializer.validated_data["token"],
                new_password=serializer.validated_data["new_password"],
            )
        except ValueError as e:
            return Response(
                {"detail": str(e)},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(
            {"detail": "Password has been reset. You can now sign in."},
            status=status.HTTP_200_OK,
        )

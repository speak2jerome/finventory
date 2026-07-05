"""User business logic."""
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone

User = get_user_model()


class SignupAlreadyRegistered(ValueError):
    """Raised when an email already belongs to a registered user."""


class LoginAttemptService:
    """Brute-force protection for the login endpoint.

    Tracks failed login attempts on the User row. After ``MAX_ATTEMPTS``
    consecutive failures the account is locked and the user is emailed
    a notice telling them to reset their password to unlock.

    The unlock path is intentionally limited to the password reset
    flow — no admin override is exposed in the UI — so an attacker who
    has briefly compromised an admin account can't simply un-lock the
    real owner.
    """

    MAX_ATTEMPTS = 3

    @staticmethod
    def is_locked(user) -> bool:
        return user is not None and user.login_locked_at is not None

    @classmethod
    def lockout_message(cls, user) -> str:
        """User-facing message returned by the login endpoint when an
        account is locked. Deliberately doesn't reveal *when* the
        account was locked — just that it is."""
        return (
            "Your account has been locked for security after too many "
            "failed sign-in attempts. We've emailed you a link to reset "
            "your password. Resetting your password will unlock the account."
        )

    @classmethod
    def remaining_attempts(cls, user) -> int:
        if user is None:
            return cls.MAX_ATTEMPTS
        return max(0, cls.MAX_ATTEMPTS - (user.failed_login_attempts or 0))

    @classmethod
    def register_failure(cls, user) -> dict:
        """Bump the failure counter and lock if we've hit the threshold.

        Returns a dict with ``locked`` and ``remaining`` so the caller
        can decide what error to surface to the user.
        """
        if user is None:
            return {"locked": False, "remaining": cls.MAX_ATTEMPTS}
        user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
        update_fields = ["failed_login_attempts", "updated_at"]
        locked_now = False
        if user.failed_login_attempts >= cls.MAX_ATTEMPTS and user.login_locked_at is None:
            user.login_locked_at = timezone.now()
            user.login_locked_reason = (
                f"Locked after {user.failed_login_attempts} failed login attempts"
            )
            update_fields += ["login_locked_at", "login_locked_reason"]
            locked_now = True
        user.save(update_fields=update_fields)

        if locked_now:
            from apps.core.email_service import send_account_locked_email
            send_account_locked_email(user, attempts=user.failed_login_attempts)

        return {
            "locked": locked_now or user.login_locked_at is not None,
            "remaining": max(0, cls.MAX_ATTEMPTS - user.failed_login_attempts),
        }

    @staticmethod
    def clear(user) -> None:
        """Reset the failure counter and unlock the account.

        Called from two places:
          1. ``CustomTokenObtainPairSerializer`` after a successful login
          2. ``PasswordResetService.confirm_reset`` after a successful
             self-service password reset (this is the only path that
             can unlock a locked account)
        """
        if user is None:
            return
        if not (user.failed_login_attempts or user.login_locked_at):
            return
        user.failed_login_attempts = 0
        user.login_locked_at = None
        user.login_locked_reason = ""
        user.save(update_fields=[
            "failed_login_attempts",
            "login_locked_at",
            "login_locked_reason",
            "updated_at",
        ])


class PasswordChangeService:
    """OTP-protected password change for an authenticated user.

    Step 1 — ``request_otp(user)``:
        Issues a 6-digit OTP, hashes it, emails it. Refuses to issue
        a new OTP if the user is currently in a lockout window from
        too many wrong attempts.

    Step 2 — ``confirm_otp(user, otp, new_password)``:
        Locates the user's most recent unused OTP record, verifies
        the hash, validates the new password, sets it, burns the
        record, and invalidates all of the user's existing sessions
        so other devices are forced to re-authenticate.
    """

    @staticmethod
    def request_otp(user, *, requested_ip: str | None = None) -> int:
        """Issue and email a new password-change OTP. Returns the TTL
        in minutes so the caller can show it in the UI.

        Raises ``ValueError`` if the user is currently locked out.
        """
        from apps.users.models import PasswordChangeOTP
        from apps.core.email_service import send_password_change_otp_email

        lockout = PasswordChangeOTP.get_active_lockout(user)
        if lockout is not None:
            seconds_left = (lockout.locked_until - timezone.now()).total_seconds()
            minutes_left = max(1, int(seconds_left // 60) + 1)
            raise ValueError(
                f"Too many incorrect attempts. Please try again in "
                f"{minutes_left} minute{'s' if minutes_left != 1 else ''}."
            )

        record, code = PasswordChangeOTP.issue(user=user, requested_ip=requested_ip)
        send_password_change_otp_email(
            user, code, ttl_minutes=PasswordChangeOTP.OTP_TTL_MINUTES,
        )
        return PasswordChangeOTP.OTP_TTL_MINUTES

    @staticmethod
    def confirm_otp(user, *, otp: str, new_password: str) -> None:
        """Validate the OTP, validate the new password, set it, and
        invalidate sessions.

        Raises ``ValueError`` on any failure.
        """
        from apps.users.models import PasswordChangeOTP, UserSession

        normalized_otp = (otp or "").strip()
        if not normalized_otp.isdigit() or len(normalized_otp) != 6:
            raise ValueError("OTP must be 6 digits.")

        record = (
            PasswordChangeOTP.objects
            .filter(user=user, used_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if record is None:
            raise ValueError("No password change request found. Please start over.")

        if not record.is_valid():
            if record.is_locked() or record.attempts >= record.MAX_ATTEMPTS:
                raise ValueError(
                    f"Too many incorrect attempts. Please try again in "
                    f"{record.LOCKOUT_MINUTES} minutes."
                )
            raise ValueError("This code has expired. Please request a new one.")

        if record.otp_hash != PasswordChangeOTP.hash_otp(normalized_otp):
            record.register_attempt()
            if record.attempts >= record.MAX_ATTEMPTS:
                raise ValueError(
                    f"Too many incorrect attempts. Please try again in "
                    f"{record.LOCKOUT_MINUTES} minutes."
                )
            remaining = record.MAX_ATTEMPTS - record.attempts
            raise ValueError(
                f"Incorrect code. {remaining} attempt{'s' if remaining != 1 else ''} remaining."
            )

        # Validate new password against Django's configured validators.
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as e:
            raise ValueError(e.messages)

        # Atomic: set password, mark OTP used, invalidate sessions.
        with transaction.atomic():
            user.set_password(new_password)
            user.must_change_password = False
            user.password_changed_at = timezone.now()
            user.save(update_fields=[
                "password", "must_change_password", "password_changed_at", "updated_at",
            ])
            record.mark_used()
            UserSession.objects.filter(user=user, is_active=True).update(is_active=False)

        # Best-effort: blacklist outstanding refresh tokens.
        try:
            from rest_framework_simplejwt.token_blacklist.models import (
                BlacklistedToken, OutstandingToken,
            )
            for ot in OutstandingToken.objects.filter(user=user):
                BlacklistedToken.objects.get_or_create(token=ot)
        except Exception:
            pass


class TermsService:
    """Records the user's acceptance of the current Terms of Service.

    The legal text and ``CURRENT_TERMS_VERSION`` are defined in
    ``apps/users/legal_content.py``. ``accept_terms`` validates that
    the user is accepting the current version (not a stale one fetched
    by an old client) and stamps the user record.

    Acceptance is intentionally one-shot per Account: once
    ``terms_accepted_at`` is set we never re-prompt during a normal
    login. If we ever bump the version, ``has_accepted_current`` will
    return False for users who only accepted an older version, which
    callers can use to gate access.
    """

    @staticmethod
    def has_accepted_current(user) -> bool:
        """True if the user has accepted the **current** version."""
        from apps.users.legal_content import CURRENT_TERMS_VERSION
        return (
            user.terms_accepted_at is not None
            and user.terms_version_accepted == CURRENT_TERMS_VERSION
        )

    @staticmethod
    def accept_terms(user, *, version: str, ip: str | None = None):
        """Record acceptance of the current Terms.

        Raises ``ValueError`` if ``version`` doesn't match the current
        version (which means the client is stale and should be
        refreshed). Returns the updated User instance.
        """
        from apps.users.legal_content import CURRENT_TERMS_VERSION

        if not version:
            raise ValueError("Terms version is required.")
        if version != CURRENT_TERMS_VERSION:
            raise ValueError(
                "These Terms have been updated. Please refresh the page "
                "and review the current version before accepting."
            )

        user.terms_accepted_at = timezone.now()
        user.terms_version_accepted = version
        user.terms_accepted_ip = ip
        user.save(update_fields=[
            "terms_accepted_at",
            "terms_version_accepted",
            "terms_accepted_ip",
            "updated_at",
        ])
        return user


def send_welcome_if_needed(user) -> None:
    """Send the welcome greeting on the user's first authentication.

    Idempotent: stamps ``welcome_email_sent_at`` *before* sending so that
    a delivery failure cannot trigger a re-send loop. Safe to call from
    both the signup-complete path (auto-login) and the login serializer
    (for users who existed before this feature was added).
    """
    if user.welcome_email_sent_at is not None:
        return
    user.welcome_email_sent_at = timezone.now()
    user.save(update_fields=["welcome_email_sent_at", "updated_at"])
    from apps.core.email_service import send_welcome_email
    send_welcome_email(user)

# Only these fields are allowed during registration to prevent privilege escalation
_REGISTER_ALLOWED_FIELDS = {"email", "password", "first_name", "last_name", "default_currency"}


class UserService:
    @staticmethod
    def register_user(email: str, password: str, first_name: str,
                      last_name: str, **kwargs) -> "User":
        """Create a new standard user."""
        # Whitelist kwargs to prevent privilege escalation (e.g. role, is_superuser)
        safe_kwargs = {k: v for k, v in kwargs.items() if k in _REGISTER_ALLOWED_FIELDS}

        # Validate password strength using Django's configured validators
        try:
            validate_password(password)
        except DjangoValidationError as e:
            raise ValueError(e.messages)

        user = User.objects.create_user(
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
            **safe_kwargs,
        )
        # Seed default categories for the new user
        from apps.categories.services import CategoryService
        CategoryService.seed_default_categories(user)

        # NOTE: the welcome email is sent on first successful login,
        # not at registration. See ``CustomTokenObtainPairSerializer``.
        return user

    @staticmethod
    def update_profile(user, **validated_data):
        """Partial update of user profile fields."""
        for attr, value in validated_data.items():
            setattr(user, attr, value)
        user.save(update_fields=list(validated_data.keys()) + ["updated_at"])
        return user

    @staticmethod
    def change_password(user, old_password: str, new_password: str):
        """Validate old password and set new one."""
        if not user.check_password(old_password):
            raise ValueError("Current password is incorrect.")

        # Validate new password strength using Django's configured validators
        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as e:
            raise ValueError(e.messages)

        user.set_password(new_password)
        user.must_change_password = False
        user.password_changed_at = timezone.now()
        user.save(update_fields=["password", "must_change_password", "password_changed_at", "updated_at"])

        # Invalidate all existing sessions and refresh tokens so that other
        # devices are forced to re-login. Protects against stolen token reuse.
        from apps.users.models import UserSession
        UserSession.objects.filter(user=user, is_active=True).update(is_active=False)

        # Blacklist any outstanding refresh tokens if simplejwt blacklist app is configured.
        try:
            from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken
            outstanding = OutstandingToken.objects.filter(user=user)
            for token in outstanding:
                BlacklistedToken.objects.get_or_create(token=token)
        except Exception:
            # Blacklist app not installed — UserSession invalidation still applies.
            pass


class PasswordResetService:
    """Self-service password reset (forgot-password) flow.

    Two-step:
        1. ``request_reset(email)`` — find user, issue token, email it.
           Always silent: never reveals whether the email is registered.
        2. ``confirm_reset(token, new_password)`` — validate, set password,
           burn the token, and invalidate all sessions.
    """

    @staticmethod
    def request_reset(
        email: str, *, requested_ip: str | None = None, request=None,
    ) -> None:
        """Issue a reset token and email it to ``email``.

        Always returns None (never raises) so callers cannot distinguish
        between "user exists" and "user does not exist" by timing or
        return value. This prevents email enumeration.

        ``request`` is threaded through to the email helper so the
        reset URL is built from the actual frontend the user is on
        (see ``apps.core.email_service.resolve_frontend_origin``).
        """
        from apps.users.models import PasswordResetToken
        from apps.core.email_service import send_password_reset_email

        normalized = (email or "").strip().lower()
        if not normalized:
            return

        user = User.objects.filter(email__iexact=normalized, is_active=True).first()
        if user is None:
            return

        token = PasswordResetToken.issue(user, requested_ip=requested_ip)
        send_password_reset_email(user, token.token, request=request)

    @staticmethod
    @transaction.atomic
    def confirm_reset(token_value: str, new_password: str) -> "User":
        """Validate the token and set a new password.

        Raises ``ValueError`` if the token is missing, expired, already
        used, or if the new password fails validation. On success, the
        token is marked used, all of the user's sessions are invalidated,
        and the user instance is returned.
        """
        from apps.users.models import PasswordResetToken, UserSession

        if not token_value:
            raise ValueError("Reset token is required.")

        token = (
            PasswordResetToken.objects
            .select_related("user")
            .filter(token=token_value)
            .first()
        )
        if token is None or not token.is_valid():
            raise ValueError("This reset link is invalid or has expired.")

        user = token.user
        if not user.is_active:
            raise ValueError("This account is no longer active.")

        try:
            validate_password(new_password, user=user)
        except DjangoValidationError as e:
            raise ValueError(e.messages)

        user.set_password(new_password)
        user.must_change_password = False
        user.password_changed_at = timezone.now()
        user.save(update_fields=[
            "password", "must_change_password", "password_changed_at", "updated_at",
        ])

        token.mark_used()

        # Successful password reset clears any login lockout. This is
        # the ONLY path that can unlock a locked account — see
        # ``LoginAttemptService.lockout_message`` for the rationale.
        LoginAttemptService.clear(user)

        # Invalidate all existing sessions so other devices are forced
        # to re-authenticate with the new password.
        UserSession.objects.filter(user=user, is_active=True).update(is_active=False)

        try:
            from rest_framework_simplejwt.token_blacklist.models import (
                BlacklistedToken, OutstandingToken,
            )
            outstanding = OutstandingToken.objects.filter(user=user)
            for outstanding_token in outstanding:
                BlacklistedToken.objects.get_or_create(token=outstanding_token)
        except Exception:
            pass

        return user


class SignupVerificationService:
    """3-step signup with email OTP verification.

    Step 1 — ``start_signup(email, first_name, last_name)``:
        Issues a 6-digit code and emails it. The plaintext code is never
        persisted, only its hash. If the email is already registered the
        method raises ``SignupAlreadyRegistered``.

    Step 2 — ``verify_otp(email, otp)``:
        Locates the most recent active OTP record for the email, checks
        the hash, and on success returns a short-lived ``verification_token``
        the client uses for step 3. Wrong attempts are counted; after
        ``EmailVerificationOTP.MAX_ATTEMPTS`` the record is locked and a
        new code must be requested.

    Step 3 — ``complete_signup(verification_token, password)``:
        Validates the token, validates the password, creates the user,
        and burns the OTP. Returns the new ``User``. The view layer is
        responsible for issuing JWTs and signing the user in.
    """

    @staticmethod
    def start_signup(
        *,
        email: str,
        first_name: str,
        last_name: str,
        requested_ip: str | None = None,
    ) -> None:
        """Step 1: issue an OTP and email it. Returns nothing.

        Raises ``SignupAlreadyRegistered`` if the email already belongs
        to an existing user. Raises ``ValueError`` with a remaining-time
        message if the email is currently locked out from too many
        wrong OTP attempts.
        """
        from django.utils import timezone as _tz
        from apps.users.models import EmailVerificationOTP
        from apps.core.email_service import send_signup_otp_email

        normalized = (email or "").strip().lower()
        if not normalized:
            raise ValueError("Email is required.")

        if User.objects.filter(email__iexact=normalized).exists():
            raise SignupAlreadyRegistered(
                "An account with this email already exists. Try signing in instead."
            )

        # Refuse to issue a new OTP while a previous record for this
        # email is still inside its lockout window.
        lockout = EmailVerificationOTP.get_active_lockout(normalized)
        if lockout is not None:
            seconds_left = (lockout.locked_until - _tz.now()).total_seconds()
            minutes_left = max(1, int(seconds_left // 60) + 1)
            raise ValueError(
                f"Too many incorrect attempts. Please try again in "
                f"{minutes_left} minute{'s' if minutes_left != 1 else ''}."
            )

        record, code = EmailVerificationOTP.issue(
            email=normalized,
            first_name=first_name or "",
            last_name=last_name or "",
            requested_ip=requested_ip,
        )
        send_signup_otp_email(record, code)

    @staticmethod
    def verify_otp(*, email: str, otp: str) -> str:
        """Step 2: validate the OTP and return a verification token.

        Raises ``ValueError`` on any failure (no record, expired, locked,
        wrong code). Returns a string token to be presented to step 3.

        NOTE: deliberately NOT wrapped in ``@transaction.atomic`` —
        ``register_attempt`` must commit even when the request itself
        fails, otherwise the lockout counter would always reset to zero
        on the next call.
        """
        from apps.users.models import EmailVerificationOTP

        normalized_email = (email or "").strip().lower()
        normalized_otp = (otp or "").strip()

        if not normalized_email or not normalized_otp:
            raise ValueError("Email and OTP are required.")
        if not normalized_otp.isdigit() or len(normalized_otp) != 6:
            raise ValueError("OTP must be 6 digits.")

        record = (
            EmailVerificationOTP.objects
            .filter(email=normalized_email, used_at__isnull=True, verified_at__isnull=True)
            .order_by("-created_at")
            .first()
        )
        if record is None:
            raise ValueError("No verification request found. Please start over.")

        if not record.is_otp_valid():
            # Could be: expired, used, verified already, or locked.
            if record.is_locked():
                raise ValueError(
                    f"Too many incorrect attempts. Please try again in "
                    f"{EmailVerificationOTP.LOCKOUT_MINUTES} minutes."
                )
            if record.attempts >= record.MAX_ATTEMPTS:
                raise ValueError(
                    f"Too many incorrect attempts. Please try again in "
                    f"{EmailVerificationOTP.LOCKOUT_MINUTES} minutes."
                )
            raise ValueError("This code has expired. Please request a new one.")

        if record.otp_hash != EmailVerificationOTP.hash_otp(normalized_otp):
            record.register_attempt()
            if record.attempts >= record.MAX_ATTEMPTS:
                # The attempt that just tipped us over the edge — the
                # record is now locked for LOCKOUT_MINUTES.
                raise ValueError(
                    f"Too many incorrect attempts. Please try again in "
                    f"{EmailVerificationOTP.LOCKOUT_MINUTES} minutes."
                )
            remaining = EmailVerificationOTP.MAX_ATTEMPTS - record.attempts
            raise ValueError(
                f"Incorrect code. {remaining} attempt{'s' if remaining != 1 else ''} remaining."
            )

        return record.mark_verified()

    @staticmethod
    @transaction.atomic
    def complete_signup(
        *,
        verification_token: str,
        password: str,
    ) -> "User":
        """Step 3: create the user and burn the OTP.

        Raises ``ValueError`` if the token is missing/expired/used or if
        the password fails validation. Returns the new User on success.
        """
        from apps.users.models import EmailVerificationOTP

        if not verification_token:
            raise ValueError("Verification token is required.")

        record = (
            EmailVerificationOTP.objects
            .select_for_update()
            .filter(verification_token=verification_token)
            .first()
        )
        if record is None or not record.is_token_valid():
            raise ValueError("This signup session has expired. Please start over.")

        # Race-condition guard: someone else might have grabbed this email
        # between step 1 and step 3 (very rare but possible).
        if User.objects.filter(email__iexact=record.email).exists():
            record.mark_used()
            raise SignupAlreadyRegistered(
                "An account with this email already exists. Try signing in instead."
            )

        # Build a temporary user for password validation context.
        provisional = User(
            email=record.email,
            first_name=record.first_name,
            last_name=record.last_name,
        )
        try:
            validate_password(password, user=provisional)
        except DjangoValidationError as e:
            raise ValueError(e.messages)

        user = UserService.register_user(
            email=record.email,
            password=password,
            first_name=record.first_name,
            last_name=record.last_name,
        )
        record.mark_used()
        # Fire the welcome greeting now that the account is live. The
        # user is about to be auto-logged-in by the view layer, so this
        # mirrors what the login serializer does for returning users.
        send_welcome_if_needed(user)
        return user

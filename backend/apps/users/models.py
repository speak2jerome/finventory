"""User models."""
import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin
from django.db import models
from django.utils import timezone as tz

from apps.core.enums import UserRole
from apps.core.models import BaseModel
from apps.users.managers import UserManager


class FeaturePermission(BaseModel):
    """A toggleable feature/capability in the system."""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    category = models.CharField(max_length=50, db_index=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "feature_permissions"
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.category}/{self.code}"


class UserGroup(BaseModel):
    """Admin-manageable user groups with feature-based access control."""
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    description = models.TextField(blank=True, default="")
    features = models.ManyToManyField(FeaturePermission, blank=True, related_name="groups")
    is_default = models.BooleanField(default=False)
    priority = models.IntegerField(default=0)

    class Meta:
        db_table = "user_groups"
        ordering = ["-priority", "name"]

    def __str__(self):
        return self.name


class UserSession(BaseModel):
    """Tracks active JWT refresh token sessions per user."""
    user = models.ForeignKey("User", on_delete=models.CASCADE, related_name="sessions")
    refresh_token_jti = models.CharField(max_length=255, unique=True, db_index=True)
    device_info = models.CharField(max_length=500, blank=True, default="")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    last_active = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    # Hash of the user-agent string captured at session creation.
    # Used by the refresh-token endpoint to detect token theft: if a
    # stolen refresh token is replayed from a browser with a different
    # UA fingerprint, the refresh is rejected and the session is
    # revoked. UA isn't a perfect identifier (browser updates change
    # it), but it raises the cost of a stolen-token attack significantly.
    device_fingerprint_hash = models.CharField(max_length=64, blank=True, default="", db_index=True)

    class Meta:
        db_table = "user_sessions"
        ordering = ["-last_active"]

    def __str__(self):
        return f"{self.user.email} - {'active' if self.is_active else 'inactive'}"

    @staticmethod
    def fingerprint(user_agent: str) -> str:
        """SHA-256 hex of the user-agent. Stable across the same
        browser/OS combination but different across major UA changes."""
        import hashlib
        return hashlib.sha256((user_agent or "").encode("utf-8")).hexdigest()


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    """Custom user with email-based authentication."""

    email = models.EmailField(max_length=254, unique=True, db_index=True)
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.STANDARD_USER,
        db_index=True,
    )
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    default_currency = models.CharField(max_length=3, default="INR")
    timezone = models.CharField(max_length=50, default="Asia/Kolkata")
    onboarding_completed = models.BooleanField(default=False)
    user_group = models.ForeignKey(
        "UserGroup", null=True, blank=True, on_delete=models.SET_NULL, related_name="users"
    )
    must_change_password = models.BooleanField(default=False)
    password_changed_at = models.DateTimeField(default=tz.now)
    welcome_email_sent_at = models.DateTimeField(null=True, blank=True)

    # Terms of Service / EULA acceptance — recorded once per Account.
    # ``terms_accepted_at`` being NULL means the user has never accepted
    # the current version and must do so before they reach the dashboard.
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    terms_version_accepted = models.CharField(max_length=32, blank=True, default="")
    terms_accepted_ip = models.GenericIPAddressField(null=True, blank=True)

    # Brute-force protection. ``failed_login_attempts`` is incremented
    # on every wrong-password login attempt and reset on success or
    # password reset. After the configured threshold the account is
    # marked locked (``login_locked_at`` is stamped) and the user must
    # complete the self-service password reset flow to unlock.
    failed_login_attempts = models.PositiveSmallIntegerField(default=0)
    login_locked_at = models.DateTimeField(null=True, blank=True)
    login_locked_reason = models.CharField(max_length=255, blank=True, default="")

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        db_table = "users"
        indexes = [
            models.Index(fields=["email"]),
            models.Index(fields=["role"]),
        ]

    def __str__(self):
        return self.email

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class PasswordResetToken(BaseModel):
    """One-time token for self-service password reset.

    Issued when a user requests "forgot my password". The token is sent
    to the user's email and must be presented (within TTL) to set a new
    password. Tokens are single-use: ``used_at`` is stamped on success
    and the token is rejected on subsequent attempts.
    """

    user = models.ForeignKey(
        "User", on_delete=models.CASCADE, related_name="password_reset_tokens"
    )
    token = models.CharField(max_length=64, unique=True, db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "password_reset_tokens"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "used_at"]),
        ]

    def __str__(self):
        return f"PasswordResetToken({self.user.email}, used={self.used_at is not None})"

    @classmethod
    def issue(cls, user, *, requested_ip: str | None = None) -> "PasswordResetToken":
        """Create a new token for ``user`` with TTL from settings."""
        ttl_minutes = getattr(settings, "PASSWORD_RESET_TOKEN_TTL_MINUTES", 60)
        return cls.objects.create(
            user=user,
            token=secrets.token_urlsafe(48),
            expires_at=tz.now() + timedelta(minutes=ttl_minutes),
            requested_ip=requested_ip,
        )

    def is_valid(self) -> bool:
        """True if the token has not been used and has not expired."""
        return self.used_at is None and self.expires_at > tz.now()

    def mark_used(self) -> None:
        self.used_at = tz.now()
        self.save(update_fields=["used_at", "updated_at"])


class EmailVerificationOTP(BaseModel):
    """One-time email verification code for the signup wizard.

    Lifecycle:
        1. ``issue(email, first_name, last_name)`` — Step 1 of signup.
           A 6-digit code is generated, hashed, and emailed. The plaintext
           code is returned to the caller for the email body and never
           stored.
        2. ``verify(email, otp)`` — Step 2. Increments ``attempts`` on
           every check; locks the record after ``MAX_ATTEMPTS`` wrong
           guesses. On success, ``verified_at`` is stamped and a fresh
           ``verification_token`` is issued.
        3. ``consume(verification_token)`` — Step 3. Validates that the
           token exists, has not been used, and has not expired, then
           ``mark_used()`` is called atomically with user creation.

    Hashing: only the SHA-256 hex of the code is persisted, so a database
    leak does not reveal the codes that have been mailed out.
    """

    OTP_TTL_MINUTES = 10
    VERIFICATION_TOKEN_TTL_MINUTES = 30
    MAX_ATTEMPTS = 3
    LOCKOUT_MINUTES = 30

    email = models.EmailField(max_length=254, db_index=True)
    otp_hash = models.CharField(max_length=64)  # sha256 hex
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True, db_index=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    verification_token = models.CharField(
        max_length=64, null=True, blank=True, unique=True, db_index=True,
    )
    verification_token_expires_at = models.DateTimeField(null=True, blank=True)
    used_at = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "email_verification_otps"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email", "used_at"]),
        ]

    def __str__(self):
        return f"EmailVerificationOTP({self.email}, used={self.used_at is not None})"

    # ------------------------------------------------------------ helpers

    @staticmethod
    def hash_otp(otp: str) -> str:
        """SHA-256 hex of a 6-digit OTP. Same input → same hash."""
        return hashlib.sha256(otp.encode("utf-8")).hexdigest()

    @classmethod
    def generate_code(cls) -> str:
        """Return a fresh 6-digit code as a string (zero-padded)."""
        return f"{secrets.randbelow(1_000_000):06d}"

    # ------------------------------------------------------------ lifecycle

    @classmethod
    def issue(
        cls,
        *,
        email: str,
        first_name: str,
        last_name: str,
        requested_ip: str | None = None,
    ) -> tuple["EmailVerificationOTP", str]:
        """Create a new OTP record and return ``(record, plaintext_code)``.

        The plaintext code is only returned for the email body — it is
        never persisted, only its hash.
        """
        code = cls.generate_code()
        record = cls.objects.create(
            email=email.strip().lower(),
            first_name=first_name.strip(),
            last_name=last_name.strip(),
            otp_hash=cls.hash_otp(code),
            expires_at=tz.now() + timedelta(minutes=cls.OTP_TTL_MINUTES),
            requested_ip=requested_ip,
        )
        return record, code

    @classmethod
    def get_active_lockout(cls, email: str) -> "EmailVerificationOTP | None":
        """Return the latest record whose lockout is still in effect for
        this email, or None. Used by ``start_signup`` to refuse new OTP
        requests during the cooldown window."""
        return (
            cls.objects.filter(
                email=email.strip().lower(),
                locked_until__isnull=False,
                locked_until__gt=tz.now(),
            )
            .order_by("-locked_until")
            .first()
        )

    def is_locked(self) -> bool:
        """True if this record is currently inside its lockout window."""
        return self.locked_until is not None and self.locked_until > tz.now()

    def is_otp_valid(self) -> bool:
        """True if the OTP is still pending verification (not used, not
        expired, attempts left, no token issued yet, not locked)."""
        return (
            self.used_at is None
            and self.verified_at is None
            and not self.is_locked()
            and self.expires_at > tz.now()
            and self.attempts < self.MAX_ATTEMPTS
        )

    def is_token_valid(self) -> bool:
        """True if a verification_token has been issued and is still
        usable for completing signup."""
        return (
            self.used_at is None
            and self.verified_at is not None
            and self.verification_token is not None
            and self.verification_token_expires_at is not None
            and self.verification_token_expires_at > tz.now()
        )

    def register_attempt(self) -> None:
        """Bump the failed-attempts counter, and lock the record if the
        max has been reached. Once locked the user must wait
        ``LOCKOUT_MINUTES`` before requesting a new OTP for this email."""
        self.attempts = (self.attempts or 0) + 1
        update_fields = ["attempts", "updated_at"]
        if self.attempts >= self.MAX_ATTEMPTS:
            self.locked_until = tz.now() + timedelta(minutes=self.LOCKOUT_MINUTES)
            update_fields.append("locked_until")
        self.save(update_fields=update_fields)

    def mark_verified(self) -> str:
        """Stamp ``verified_at``, issue a fresh verification token, and
        return the token. The token is what the client uses to complete
        signup in step 3."""
        self.verified_at = tz.now()
        self.verification_token = secrets.token_urlsafe(48)
        self.verification_token_expires_at = (
            tz.now() + timedelta(minutes=self.VERIFICATION_TOKEN_TTL_MINUTES)
        )
        self.save(update_fields=[
            "verified_at",
            "verification_token",
            "verification_token_expires_at",
            "updated_at",
        ])
        return self.verification_token

    def mark_used(self) -> None:
        self.used_at = tz.now()
        self.save(update_fields=["used_at", "updated_at"])


class PasswordChangeOTP(BaseModel):
    """One-time code for an authenticated user changing their password.

    Lifecycle:
        1. Authenticated user clicks "change password" → backend issues
           a 6-digit code, hashes it, emails it. The plaintext is never
           stored.
        2. User enters the code + new password → backend verifies the
           hash, sets the new password, and burns the record.

    Why a separate model from ``EmailVerificationOTP``?
        - Strongly typed by user FK (the signup OTP only knows the email
          string, since the user doesn't exist yet).
        - Different rate limits and TTLs make sense for the two flows.
        - Audit log can scope clearly to "password change" events.
    """

    OTP_TTL_MINUTES = 10
    MAX_ATTEMPTS = 3
    LOCKOUT_MINUTES = 30

    user = models.ForeignKey(
        "User", on_delete=models.CASCADE, related_name="password_change_otps"
    )
    otp_hash = models.CharField(max_length=64)  # sha256 hex
    expires_at = models.DateTimeField(db_index=True)
    attempts = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True, db_index=True)
    used_at = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        db_table = "password_change_otps"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "used_at"]),
        ]

    def __str__(self):
        return f"PasswordChangeOTP({self.user_id}, used={self.used_at is not None})"

    @staticmethod
    def hash_otp(otp: str) -> str:
        return hashlib.sha256(otp.encode("utf-8")).hexdigest()

    @classmethod
    def generate_code(cls) -> str:
        return f"{secrets.randbelow(1_000_000):06d}"

    @classmethod
    def get_active_lockout(cls, user) -> "PasswordChangeOTP | None":
        """Return the latest record whose lockout window is still in
        effect for this user, or None."""
        return (
            cls.objects.filter(
                user=user,
                locked_until__isnull=False,
                locked_until__gt=tz.now(),
            )
            .order_by("-locked_until")
            .first()
        )

    @classmethod
    def issue(cls, *, user, requested_ip: str | None = None) -> tuple["PasswordChangeOTP", str]:
        """Create a new record and return ``(record, plaintext_code)``.

        The caller emails the plaintext to the user. We never persist
        the plaintext — only its hash.
        """
        code = cls.generate_code()
        record = cls.objects.create(
            user=user,
            otp_hash=cls.hash_otp(code),
            expires_at=tz.now() + timedelta(minutes=cls.OTP_TTL_MINUTES),
            requested_ip=requested_ip,
        )
        return record, code

    def is_locked(self) -> bool:
        return self.locked_until is not None and self.locked_until > tz.now()

    def is_valid(self) -> bool:
        return (
            self.used_at is None
            and not self.is_locked()
            and self.expires_at > tz.now()
            and self.attempts < self.MAX_ATTEMPTS
        )

    def register_attempt(self) -> None:
        """Bump the failed-attempts counter and lock on max."""
        self.attempts = (self.attempts or 0) + 1
        update_fields = ["attempts", "updated_at"]
        if self.attempts >= self.MAX_ATTEMPTS:
            self.locked_until = tz.now() + timedelta(minutes=self.LOCKOUT_MINUTES)
            update_fields.append("locked_until")
        self.save(update_fields=update_fields)

    def mark_used(self) -> None:
        self.used_at = tz.now()
        self.save(update_fields=["used_at", "updated_at"])

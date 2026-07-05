"""Custom password validators for strong password policy."""
from django.core.exceptions import ValidationError


class UppercaseValidator:
    def validate(self, password, user=None):
        if not any(c.isupper() for c in password):
            raise ValidationError(
                "Password must contain at least one uppercase letter.",
                code="password_no_upper",
            )

    def get_help_text(self):
        return "Your password must contain at least one uppercase letter."


class LowercaseValidator:
    def validate(self, password, user=None):
        if not any(c.islower() for c in password):
            raise ValidationError(
                "Password must contain at least one lowercase letter.",
                code="password_no_lower",
            )

    def get_help_text(self):
        return "Your password must contain at least one lowercase letter."


class DigitValidator:
    def validate(self, password, user=None):
        if not any(c.isdigit() for c in password):
            raise ValidationError(
                "Password must contain at least one digit.",
                code="password_no_digit",
            )

    def get_help_text(self):
        return "Your password must contain at least one digit."


class SpecialCharacterValidator:
    SPECIAL_CHARS = "!@#$%^&*()_+-=[]{}|;':\",./<>?"

    def validate(self, password, user=None):
        if not any(c in self.SPECIAL_CHARS for c in password):
            raise ValidationError(
                "Password must contain at least one special character (!@#$%^&* etc.).",
                code="password_no_special",
            )

    def get_help_text(self):
        return "Your password must contain at least one special character (!@#$%^&* etc.)."

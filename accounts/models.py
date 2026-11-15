"""Custom user model with role-based access.

This model MUST be created before the first database migration, because
Django does not support changing AUTH_USER_MODEL after migrations exist.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Platform user with one of four roles."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "System Administrator"
        FARMER = "FARMER", "Farmer"
        BUYER = "BUYER", "Buyer"
        OFFICER = "OFFICER", "Cooperative Officer"

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.FARMER,
        help_text="The user's role on the platform.",
    )
    email = models.EmailField(
        unique=True,
        help_text="A unique email address, used for account verification.",
    )
    phone_number = models.CharField(
        max_length=20,
        blank=True,
        help_text="Phone number in Ugandan format, e.g. +256771234567.",
    )
    is_verified = models.BooleanField(
        default=False,
        help_text="Indicates the account has been verified.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["role"]),
            models.Index(fields=["email"]),
        ]

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"

    # ------------------------------------------------------------------
    # Role helpers used by permission decorators and templates
    # ------------------------------------------------------------------
    @property
    def is_farmer(self) -> bool:
        return self.role == self.Role.FARMER

    @property
    def is_buyer(self) -> bool:
        return self.role == self.Role.BUYER

    @property
    def is_officer(self) -> bool:
        return self.role == self.Role.OFFICER

    @property
    def is_admin_role(self) -> bool:
        return self.role == self.Role.ADMIN

    @property
    def dashboard_url(self) -> str:
        """Return the dashboard URL for this user's role."""
        from django.urls import reverse

        mapping = {
            self.Role.FARMER: "accounts:farmer_dashboard",
            self.Role.BUYER: "accounts:buyer_dashboard",
            self.Role.OFFICER: "accounts:cooperative_dashboard",
            self.Role.ADMIN: "accounts:admin_dashboard",
        }
        return reverse(mapping.get(self.role, "home"))


class LoginAttempt(models.Model):
    """One recorded login attempt (feeds the brute-force throttle).

    Rows are written by ``accounts.throttling`` around every login
    POST; the view consults them *before* running any password check.
    """

    identifier = models.CharField(
        max_length=254,
        help_text="Username or email as typed (lower-cased).",
    )
    ip_address = models.GenericIPAddressField()
    successful = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(
                fields=["identifier", "ip_address", "successful",
                        "-created_at"],
                name="login_attempt_lookup",
            ),
        ]

    def __str__(self):
        state = "ok" if self.successful else "failed"
        return f"{self.identifier} from {self.ip_address} ({state})"

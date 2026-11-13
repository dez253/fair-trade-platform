"""Cooperatives, officers and memberships (Module 2)."""
from django.db import models

from farmers.models import UGANDA_DISTRICTS


class Cooperative(models.Model):
    """A registered farmer cooperative."""

    name = models.CharField(max_length=150, unique=True)
    registration_number = models.CharField(
        max_length=50, unique=True, help_text="Official registration number."
    )
    district = models.CharField(
        max_length=50,
        choices=[(d, d) for d in UGANDA_DISTRICTS],
        default="Mukono",
    )
    sub_county = models.CharField(max_length=80, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    description = models.TextField(
        blank=True, help_text="What the cooperative does."
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def member_count(self):
        return self.memberships.filter(status=CooperativeMembership.Status.ACTIVE).count()

    @property
    def officer_users(self):
        return [a.user for a in self.officer_assignments.select_related("user")]


class CooperativeOfficer(models.Model):
    """Assignment of a user account as officer of a cooperative."""

    user = models.ForeignKey(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="officer_assignments",
    )
    cooperative = models.ForeignKey(
        Cooperative,
        on_delete=models.CASCADE,
        related_name="officer_assignments",
    )
    title = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "cooperative"], name="unique_officer_assignment"
            )
        ]

    def __str__(self):
        return f"{self.user.username} — {self.cooperative.name}"


class CooperativeMembership(models.Model):
    """A farmer's membership request/record in a cooperative.

    Status lifecycle: PENDING → ACTIVE (approved) or REJECTED.
    A farmer can hold only one ACTIVE membership at a time.
    """

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        ACTIVE = "ACTIVE", "Active"
        REJECTED = "REJECTED", "Rejected"

    cooperative = models.ForeignKey(
        Cooperative,
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    farmer = models.ForeignKey(
        "farmers.Farmer",
        on_delete=models.CASCADE,
        related_name="memberships",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    requested_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    decided_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="membership_decisions",
    )
    notes = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["-requested_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["farmer"],
                condition=models.Q(status="ACTIVE"),
                name="one_active_membership_per_farmer",
            ),
            models.UniqueConstraint(
                fields=["farmer", "cooperative"],
                condition=models.Q(status="PENDING"),
                name="one_pending_request_per_pair",
            ),
        ]

    def __str__(self):
        return (
            f"{self.farmer} → {self.cooperative.name} ({self.get_status_display()})"
        )

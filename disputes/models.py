"""Dispute management (Module 13).

Either side of a trade can raise a dispute about a real order (quality,
late delivery, quantity, payment). Disputes are visible to the
cooperative officers responsible for the listing and to platform
admins, who resolve them with a written resolution. The party that
raised a dispute may withdraw it while it is still open.

Only one dispute per order may be OPEN at a time (enforced with a
partial unique constraint, so the guarantee holds even under
concurrency).
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from orders.models import Order


class Dispute(models.Model):
    """A complaint raised by a participant about one order."""

    class Category(models.TextChoices):
        QUALITY = "QUALITY", "Quality of produce"
        LATE_DELIVERY = "LATE_DELIVERY", "Late or missing delivery"
        QUANTITY = "QUANTITY", "Quantity shortfall / overage"
        PAYMENT = "PAYMENT", "Payment problem"
        OTHER = "OTHER", "Other"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        RESOLVED = "RESOLVED", "Resolved"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="disputes",
    )
    raised_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="disputes_raised",
    )
    category = models.CharField(
        max_length=32,
        choices=Category.choices,
        default=Category.OTHER,
    )
    description = models.TextField(
        help_text="What went wrong, with dates/quantities where possible.",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.OPEN,
    )
    resolution = models.TextField(
        blank=True,
        help_text="Decision recorded by the officer or admin.",
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="disputes_resolved",
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["order"],
                condition=Q(status="OPEN"),
                name="one_open_dispute_per_order",
            ),
        ]

    def __str__(self):
        return (
            f"Dispute #{self.pk} {self.get_category_display()} "
            f"({self.order.order_number}) — {self.status}"
        )

    # ------------------------------------------------------------------
    def clean(self):
        super().clean()
        if self.order_id:
            if self.status == self.Status.OPEN:
                existing = (
                    Dispute.objects.filter(
                        order=self.order, status=self.Status.OPEN
                    )
                    .exclude(pk=self.pk or 0)
                    .exists()
                )
                if existing:
                    raise ValidationError(
                        "This order already has an open dispute."
                    )
            if self.raised_by_id:
                self._check_participant()

    def _check_participant(self):
        listing = self.order.listing
        allowed = {listing.farmer.user_id, self.order.buyer_id}
        if listing.cooperative_id:
            allowed |= set(
                listing.cooperative.officer_assignments.values_list(
                    "user_id", flat=True
                )
            )
        if self.raised_by_id not in allowed:
            raise ValidationError(
                "Only participants of this order may raise a dispute."
            )

    def is_open(self):
        return self.status == self.Status.OPEN

    # ------------------------------------------------------------------
    def resolve(self, user, resolution):
        """Record an officer/admin decision (OPEN → RESOLVED)."""
        if self.status != self.Status.OPEN:
            raise ValueError("Only an open dispute can be resolved.")
        resolution = (resolution or "").strip()
        if len(resolution) < 5:
            raise ValueError(
                "Please record a resolution of at least a short sentence."
            )
        self.status = self.Status.RESOLVED
        self.resolution = resolution
        self.resolved_by = user
        self.resolved_at = timezone.now()
        self.save(
            update_fields=[
                "status",
                "resolution",
                "resolved_by",
                "resolved_at",
                "updated_at",
            ]
        )

    def withdraw(self, user):
        """The raising party closes their own dispute (OPEN → WITHDRAWN)."""
        if self.status != self.Status.OPEN:
            raise ValueError("Only an open dispute can be withdrawn.")
        if user.pk != self.raised_by_id:
            raise ValueError(
                "Only the party who raised the dispute may withdraw it."
            )
        self.status = self.Status.WITHDRAWN
        self.save(update_fields=["status", "updated_at"])

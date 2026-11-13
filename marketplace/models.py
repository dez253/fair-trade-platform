"""Produce listings for the marketplace (Module 4)."""
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class ProduceListing(models.Model):
    """A quantity of produce offered for sale by a farmer.

    Status lifecycle:
        PENDING  — awaiting cooperative officer approval
        APPROVED — visible in the public marketplace
        REJECTED — refused by an officer (with notes)
        SOLD     — marked as sold out
        EXPIRED  — past its available_until date
        WITHDRAWN— removed by the farmer or officer
    """

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending approval"
        APPROVED = "APPROVED", "Live"
        REJECTED = "REJECTED", "Rejected"
        SOLD = "SOLD", "Sold out"
        EXPIRED = "EXPIRED", "Expired"
        WITHDRAWN = "WITHDRAWN", "Withdrawn"

    class Grade(models.TextChoices):
        A = "A", "Grade A (premium)"
        B = "B", "Grade B (standard)"
        C = "C", "Grade C (fair)"

    farmer = models.ForeignKey(
        "farmers.Farmer",
        on_delete=models.CASCADE,
        related_name="listings",
    )
    cooperative = models.ForeignKey(
        "cooperatives.Cooperative",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="listings",
        help_text="Cooperative at the time of listing (snapshot).",
    )
    commodity = models.ForeignKey(
        "commodities.Commodity",
        on_delete=models.PROTECT,
        related_name="listings",
    )
    unit = models.ForeignKey(
        "commodities.Unit",
        on_delete=models.PROTECT,
        related_name="listings",
    )
    quantity_available = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Quantity available for sale.",
    )
    price_per_unit = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        help_text="Price per unit in Uganda Shillings (UGX).",
    )
    quality_grade = models.CharField(
        max_length=1, choices=Grade.choices, default=Grade.A
    )
    harvest_date = models.DateField()
    available_until = models.DateField(
        help_text="Listing expires after this date."
    )
    description = models.TextField(blank=True)
    image = models.ImageField(
        upload_to="listings/%Y/%m/", blank=True, null=True
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    reviewed_by = models.ForeignKey(
        "accounts.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_listings",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "available_until"]),
            models.Index(fields=["commodity", "status"]),
        ]

    def __str__(self):
        return (
            f"{self.commodity.name} {self.quantity_available} "
            f"{self.unit.symbol} by {self.farmer}"
        )

    # ------------------------------------------------------------------
    # State helpers
    # ------------------------------------------------------------------
    @property
    def is_expired(self):
        return self.available_until < timezone.localdate()

    @property
    def is_publicly_visible(self):
        """Approved, unexpired and still in stock."""
        return (
            self.status == self.Status.APPROVED
            and not self.is_expired
            and self.quantity_available > 0
        )

    @property
    def total_value_ugx(self):
        """Total value of the listed quantity in UGX."""
        return self.quantity_available * self.price_per_unit

    # ------------------------------------------------------------------
    # Workflow transitions (used by views, guarded against bad states)
    # ------------------------------------------------------------------
    def approve(self, user):
        if self.status != self.Status.PENDING:
            raise ValueError("Only pending listings can be approved.")
        self.status = self.Status.APPROVED
        self.reviewed_by = user
        self.reviewed_at = timezone.now()
        self.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])

    def reject(self, user, notes=""):
        if self.status != self.Status.PENDING:
            raise ValueError("Only pending listings can be rejected.")
        self.status = self.Status.REJECTED
        self.reviewed_by = user
        self.reviewed_at = timezone.now()
        self.review_notes = notes
        self.save(
            update_fields=[
                "status",
                "reviewed_by",
                "reviewed_at",
                "review_notes",
                "updated_at",
            ]
        )

    def withdraw(self):
        if self.status not in (self.Status.APPROVED, self.Status.PENDING):
            raise ValueError("Only live or pending listings can be withdrawn.")
        self.status = self.Status.WITHDRAWN
        self.save(update_fields=["status", "updated_at"])

    def mark_sold(self):
        if self.status != self.Status.APPROVED:
            raise ValueError("Only live listings can be marked sold.")
        self.status = self.Status.SOLD
        self.save(update_fields=["status", "updated_at"])

    def clean(self):
        super().clean()
        if self.quantity_available is not None and self.quantity_available <= 0:
            raise ValidationError({"quantity_available": "Quantity must be greater than zero."})
        if self.price_per_unit is not None and self.price_per_unit <= 0:
            raise ValidationError({"price_per_unit": "Price must be greater than zero."})
        if (
            self.harvest_date
            and self.available_until
            and self.available_until < self.harvest_date
        ):
            raise ValidationError(
                {"available_until": "Available-until must be on or after the harvest date."}
            )

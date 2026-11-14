"""Produce traceability batches and chain-of-custody events (Modules 11-12).

A ``TraceBatch`` is one harvested lot of produce followed through the
platform: who grew it, which cooperative stands behind it, which
listing/order it belongs to, and an append-only timeline of
``TraceEvent`` rows (harvested -> inspected -> packed -> listed ->
dispatched -> received).

Every batch carries two generated identifiers:

* ``batch_code``  — human readable reference printed on labels,
                    e.g. ``FTB-261114-A3F9C2``.
* ``trace_token`` — an unguessable token that unlocks the *public*
                    trace page ``/trace/<token>/`` so a buyer can scan
                    a QR code and verify provenance without an account.

Honesty rules:
- The public page shows provenance only — never prices, buyer
  identities, contact details or order numbers.
- Events are append-only facts recorded by platform participants;
  they are not laboratory or government certificates.
"""
import secrets
from datetime import datetime, time

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from commodities.models import Commodity, Unit


def _generate_batch_code():
    """Unique human-readable reference, e.g. FTB-261114-A3F9C2."""
    while True:
        code = f"FTB-{timezone.now():%y%m%d}-{secrets.token_hex(3).upper()}"
        if not TraceBatch.objects.filter(batch_code=code).exists():
            return code


class TraceBatch(models.Model):
    """One traced harvest lot."""

    class Grade(models.TextChoices):
        A = "A", "Grade A (premium)"
        B = "B", "Grade B (standard)"
        C = "C", "Grade C (fair)"

    batch_code = models.CharField(max_length=20, unique=True, editable=False)
    trace_token = models.CharField(max_length=40, unique=True, editable=False)
    farmer = models.ForeignKey(
        "farmers.Farmer",
        on_delete=models.PROTECT,
        related_name="batches",
        help_text="Growing farmer (trace records are never deleted lightly).",
    )
    cooperative = models.ForeignKey(
        "cooperatives.Cooperative",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches",
        help_text="Cooperative at the time of harvest (snapshot).",
    )
    commodity = models.ForeignKey(
        Commodity, on_delete=models.PROTECT, related_name="batches"
    )
    unit = models.ForeignKey(
        Unit, on_delete=models.PROTECT, related_name="batches"
    )
    listing = models.ForeignKey(
        "marketplace.ProduceListing",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches",
        help_text="Marketplace listing this batch was offered through.",
    )
    order = models.ForeignKey(
        "orders.Order",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches",
        help_text="Order this batch fulfilled (if any).",
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Batch quantity in the unit below.",
    )
    harvest_date = models.DateField()
    quality_grade = models.CharField(
        max_length=1, choices=Grade.choices, default=Grade.A
    )
    notes = models.TextField(
        blank=True,
        help_text="Optional handling notes (storage, drying, transport).",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="batches_created",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["farmer", "harvest_date"]),
            models.Index(fields=["commodity", "harvest_date"]),
        ]

    def __str__(self):
        return f"{self.batch_code} — {self.quantity} {self.unit.symbol}"

    def save(self, *args, **kwargs):
        if not self.batch_code:
            self.batch_code = _generate_batch_code()
        if not self.trace_token:
            self.trace_token = secrets.token_urlsafe(16)
        if not self.unit_id and self.commodity_id:
            # Fall back to the commodity's standard unit (or the linked
            # listing's unit) so a batch is always measurable.
            if self.listing_id:
                self.unit = self.listing.unit
            else:
                self.unit = self.commodity.default_unit
        if not self.cooperative_id and self.farmer_id:
            self.cooperative = self.farmer.cooperative
        creating = self._state.adding
        super().save(*args, **kwargs)
        if creating:
            self._record_harvest_event()

    def _record_harvest_event(self):
        """The first event is always the harvest itself."""
        if self.events.filter(event_type=TraceEvent.Type.HARVESTED).exists():
            return
        harvested_at = timezone.make_aware(
            datetime.combine(self.harvest_date, time(12, 0))
        )
        # Never stamp a future moment for a past-dated harvest.
        if harvested_at > timezone.now():
            harvested_at = timezone.now()
        farmer = self.farmer
        location = ", ".join(
            part for part in (farmer.parish or farmer.sub_county, farmer.district)
            if part
        )
        TraceEvent.objects.create(
            batch=self,
            event_type=TraceEvent.Type.HARVESTED,
            occurred_at=harvested_at,
            description="Harvested in the field.",
            location=location,
            recorded_by=self.created_by,
        )

    def clean(self):
        super().clean()
        if self.quantity is not None and self.quantity <= 0:
            raise ValidationError(
                {"quantity": "Quantity must be greater than zero."}
            )
        if self.harvest_date and self.harvest_date > timezone.localdate():
            raise ValidationError(
                {"harvest_date": "Harvest date cannot be in the future."}
            )
        if (
            self.listing_id
            and self.commodity_id
            and self.listing.commodity_id != self.commodity_id
        ):
            raise ValidationError(
                {
                    "commodity": (
                        f"This listing offers {self.listing.commodity.name}, "
                        f"not {self.commodity.name}."
                    )
                }
            )
        if self.order_id:
            order = self.order
            if order.status not in (
                order.Status.ACCEPTED,
                order.Status.COMPLETED,
            ):
                raise ValidationError(
                    {
                        "order": (
                            "Only accepted or completed orders can be "
                            "linked to a batch."
                        )
                    }
                )
            if self.listing_id and self.listing_id != order.listing_id:
                raise ValidationError(
                    {"listing": "Listing does not match the linked order."}
                )
            if self.commodity_id and order.listing.commodity_id != self.commodity_id:
                raise ValidationError(
                    {
                        "commodity": (
                            "Commodity does not match the linked order's "
                            "listing."
                        )
                    }
                )

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @property
    def latest_event(self):
        """Most recent event by date, or None."""
        return self.events.order_by("-occurred_at", "-id").first()

    @property
    def trace_path(self):
        """URL path of the public trace page."""
        return f"/trace/{self.trace_token}/"


class TraceEvent(models.Model):
    """One append-only chain-of-custody fact on a batch."""

    class Type(models.TextChoices):
        HARVESTED = "HARVESTED", "Harvested"
        INSPECTED = "INSPECTED", "Quality inspected"
        PACKED = "PACKED", "Packed & stored"
        LISTED = "LISTED", "Listed on marketplace"
        DISPATCHED = "DISPATCHED", "Dispatched to buyer"
        RECEIVED = "RECEIVED", "Received by buyer"

    batch = models.ForeignKey(
        TraceBatch, on_delete=models.CASCADE, related_name="events"
    )
    event_type = models.CharField(max_length=12, choices=Type.choices)
    occurred_at = models.DateTimeField()
    description = models.TextField(blank=True)
    location = models.CharField(max_length=120, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="trace_events_recorded",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["occurred_at", "id"]
        indexes = [models.Index(fields=["batch", "occurred_at"])]

    def __str__(self):
        return f"{self.get_event_type_display()} — {self.batch.batch_code}"

    def clean(self):
        super().clean()
        if self.occurred_at and self.occurred_at > timezone.now():
            raise ValidationError(
                {"occurred_at": "An event cannot occur in the future."}
            )
        if (
            self.batch_id
            and self.occurred_at
            and self.batch.harvest_date
            and self.occurred_at.date() < self.batch.harvest_date
        ):
            raise ValidationError(
                {
                    "occurred_at": (
                        "An event cannot be dated before the harvest date."
                    )
                }
            )

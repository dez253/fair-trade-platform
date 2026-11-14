"""Orders, payments and delivery tracking (Modules 8-10).

Trade flow on the platform:

    Order    — a buyer places an order on a live listing; the unit
               price is frozen at order time so later listing edits
               cannot change an agreed deal.
    Payment  — the buyer records payment attempts; the seller side
               (farmer, cooperative officer or admin) confirms or
               rejects them. Only confirmed payments count towards the
               order total.
    Delivery — created automatically when an order is accepted; the
               seller dispatches, the buyer confirms receipt.

Every state change runs through a guarded model method, so invalid
transitions raise ``ValueError`` instead of silently corrupting data.
Stock is committed when an order is accepted (and restored if an
accepted order is later cancelled).
"""
import secrets
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils import timezone

from marketplace.models import ProduceListing


def _generate_order_number():
    """Unique human-readable reference, e.g. FT-261114-A3F9C2."""
    while True:
        code = f"FT-{timezone.now():%y%m%d}-{secrets.token_hex(3).upper()}"
        if not Order.objects.filter(order_number=code).exists():
            return code


class Order(models.Model):
    """An order placed by a buyer against one produce listing."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Awaiting decision"
        ACCEPTED = "ACCEPTED", "Accepted"
        DECLINED = "DECLINED", "Declined"
        CANCELLED = "CANCELLED", "Cancelled"
        COMPLETED = "COMPLETED", "Completed"

    TERMINAL = (Status.DECLINED, Status.CANCELLED, Status.COMPLETED)

    order_number = models.CharField(max_length=20, unique=True, editable=False)
    buyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="orders_placed",
        help_text="Buying user (trade records are never deleted lightly).",
    )
    listing = models.ForeignKey(
        ProduceListing,
        on_delete=models.PROTECT,
        related_name="orders",
    )
    quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Quantity ordered (in the listing's unit).",
    )
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        help_text="Price per unit in UGX, frozen when the order was placed.",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    notes = models.TextField(
        blank=True, help_text="Optional message from the buyer to the seller."
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders_decided",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_notes = models.TextField(blank=True)
    completed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="orders_completed",
    )
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status", "created_at"]),
            models.Index(fields=["buyer", "status"]),
        ]

    def __str__(self):
        return f"{self.order_number} — {self.quantity} @ {self.unit_price} UGX"

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = _generate_order_number()
        super().save(*args, **kwargs)

    def clean(self):
        super().clean()
        if self.quantity is not None and self.quantity <= 0:
            raise ValidationError(
                {"quantity": "Quantity must be greater than zero."}
            )
        if self.unit_price is not None and self.unit_price <= 0:
            raise ValidationError(
                {"unit_price": "Unit price must be greater than zero."}
            )

    # ------------------------------------------------------------------
    # Money helpers (confirmed payments only)
    # ------------------------------------------------------------------
    @property
    def total_ugx(self):
        """Order total in UGX (quantity x frozen unit price)."""
        return self.quantity * self.unit_price

    @property
    def amount_paid(self):
        confirmed = self.payments.filter(
            status=Payment.Status.CONFIRMED
        ).aggregate(total=models.Sum("amount"))["total"]
        return confirmed or Decimal("0")

    @property
    def balance_due(self):
        balance = self.total_ugx - self.amount_paid
        return balance if balance > 0 else Decimal("0")

    @property
    def is_fully_paid(self):
        return self.balance_due == 0

    # ------------------------------------------------------------------
    # State transitions
    # ------------------------------------------------------------------
    def accept(self, user):
        """Accept the order: commit stock and open the delivery record."""
        if self.status != self.Status.PENDING:
            raise ValueError("Only awaiting orders can be accepted.")
        with transaction.atomic():
            listing = ProduceListing.objects.select_for_update().get(
                pk=self.listing_id
            )
            if not listing.is_publicly_visible:
                raise ValueError("This listing is no longer available for sale.")
            if listing.quantity_available < self.quantity:
                available = format(listing.quantity_available.normalize(), "f")
                raise ValueError(
                    f"Only {available} {listing.unit.symbol} remain "
                    "on this listing."
                )
            listing.quantity_available -= self.quantity
            fields = ["quantity_available", "updated_at"]
            if listing.quantity_available == 0:
                listing.status = ProduceListing.Status.SOLD
                fields.append("status")
            listing.save(update_fields=fields)

            self.status = self.Status.ACCEPTED
            self.decided_by = user
            self.decided_at = timezone.now()
            self.save(
                update_fields=[
                    "status", "decided_by", "decided_at", "updated_at"
                ]
            )
            Delivery.objects.get_or_create(order=self)

    def decline(self, user, notes=""):
        """Refuse the order (stock was never committed)."""
        if self.status != self.Status.PENDING:
            raise ValueError("Only awaiting orders can be declined.")
        self.status = self.Status.DECLINED
        self.decided_by = user
        self.decided_at = timezone.now()
        self.decision_notes = notes
        self.save(
            update_fields=[
                "status", "decided_by", "decided_at", "decision_notes",
                "updated_at",
            ]
        )

    def cancel(self, user, notes=""):
        """Cancel an awaiting or accepted order.

        Cancelling an accepted order returns its quantity to the listing
        (and un-sells it if stock becomes available again).
        """
        if self.status not in (self.Status.PENDING, self.Status.ACCEPTED):
            raise ValueError(
                "Only awaiting or accepted orders can be cancelled."
            )
        was_accepted = self.status == self.Status.ACCEPTED
        with transaction.atomic():
            if was_accepted:
                listing = ProduceListing.objects.select_for_update().get(
                    pk=self.listing_id
                )
                listing.quantity_available += self.quantity
                fields = ["quantity_available", "updated_at"]
                if listing.status == ProduceListing.Status.SOLD:
                    listing.status = (
                        ProduceListing.Status.EXPIRED
                        if listing.is_expired
                        else ProduceListing.Status.APPROVED
                    )
                    fields.append("status")
                listing.save(update_fields=fields)

            self.status = self.Status.CANCELLED
            self.decided_by = user
            self.decided_at = timezone.now()
            self.decision_notes = notes
            self.save(
                update_fields=[
                    "status", "decided_by", "decided_at", "decision_notes",
                    "updated_at",
                ]
            )

    def complete(self, user):
        """Finish the deal: requires full payment and confirmed receipt."""
        if self.status != self.Status.ACCEPTED:
            raise ValueError("Only accepted orders can be completed.")
        if not self.is_fully_paid:
            raise ValueError(
                "Payment has not been confirmed in full yet "
                f"({self.balance_due:,.0f} UGX still due)."
            )
        delivery = Delivery.objects.filter(order=self).first()
        if delivery is None or delivery.status != Delivery.Status.RECEIVED:
            raise ValueError(
                "Delivery has not been confirmed as received yet."
            )
        self.status = self.Status.COMPLETED
        self.completed_by = user
        self.completed_at = timezone.now()
        self.save(
            update_fields=[
                "status", "completed_by", "completed_at", "updated_at"
            ]
        )


class Payment(models.Model):
    """One payment attempt against an order."""

    class Status(models.TextChoices):
        PENDING = "PENDING", "Awaiting confirmation"
        CONFIRMED = "CONFIRMED", "Confirmed"
        REJECTED = "REJECTED", "Rejected"

    class Method(models.TextChoices):
        MOBILE_MONEY = "MOBILE_MONEY", "Mobile money"
        CASH = "CASH", "Cash"
        BANK_TRANSFER = "BANK_TRANSFER", "Bank transfer"

    order = models.ForeignKey(
        Order, on_delete=models.PROTECT, related_name="payments"
    )
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        help_text="Amount paid in Uganda Shillings (UGX).",
    )
    method = models.CharField(max_length=20, choices=Method.choices)
    reference = models.CharField(
        max_length=60,
        blank=True,
        help_text="Transaction ID or receipt number (optional).",
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.PENDING
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments_recorded",
    )
    recorded_at = models.DateTimeField(auto_now_add=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments_decided",
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-recorded_at"]

    def __str__(self):
        return f"{self.amount} UGX ({self.get_method_display()}) — {self.status}"

    def clean(self):
        super().clean()
        if self.amount is not None and self.amount <= 0:
            raise ValidationError(
                {"amount": "Amount must be greater than zero."}
            )

    def confirm(self, user, notes=""):
        if self.status != self.Status.PENDING:
            raise ValueError("Only awaiting payments can be confirmed.")
        self.status = self.Status.CONFIRMED
        self.decided_by = user
        self.decided_at = timezone.now()
        self.decision_notes = notes
        self.save(
            update_fields=[
                "status", "decided_by", "decided_at", "decision_notes"
            ]
        )

    def reject(self, user, notes=""):
        if self.status != self.Status.PENDING:
            raise ValueError("Only awaiting payments can be rejected.")
        self.status = self.Status.REJECTED
        self.decided_by = user
        self.decided_at = timezone.now()
        self.decision_notes = notes
        self.save(
            update_fields=[
                "status", "decided_by", "decided_at", "decision_notes"
            ]
        )


class Delivery(models.Model):
    """Delivery record for one order (created on acceptance)."""

    class Status(models.TextChoices):
        AWAITING = "AWAITING", "Awaiting dispatch"
        DISPATCHED = "DISPATCHED", "Dispatched"
        RECEIVED = "RECEIVED", "Received"

    order = models.OneToOneField(
        Order, on_delete=models.CASCADE, related_name="delivery"
    )
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.AWAITING
    )
    notes = models.TextField(
        blank=True, help_text="Dispatch notes (transport, date, condition)."
    )
    dispatched_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deliveries_dispatched",
    )
    dispatched_at = models.DateTimeField(null=True, blank=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deliveries_received",
    )
    received_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Delivery for {self.order.order_number} — {self.status}"

    def dispatch(self, user, notes=""):
        if self.status != self.Status.AWAITING:
            raise ValueError("Only awaiting deliveries can be dispatched.")
        self.status = self.Status.DISPATCHED
        self.dispatched_by = user
        self.dispatched_at = timezone.now()
        if notes:
            self.notes = notes
        self.save(
            update_fields=[
                "status", "notes", "dispatched_by", "dispatched_at",
                "updated_at",
            ]
        )

    def receive(self, user):
        if self.status != self.Status.DISPATCHED:
            raise ValueError("Only dispatched deliveries can be received.")
        self.status = self.Status.RECEIVED
        self.received_by = user
        self.received_at = timezone.now()
        self.save(
            update_fields=[
                "status", "received_by", "received_at", "updated_at"
            ]
        )

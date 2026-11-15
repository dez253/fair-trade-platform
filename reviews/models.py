"""Two-sided order reviews (Module 14).

Once an order is COMPLETED both sides may leave exactly one review of
the other party: the buyer reviews the seller side (farmer / their
cooperative) and the farmer or officer reviews the buyer. Ratings are
publicly aggregated on the farmer profile and on listing pages, but a
review can only ever exist against a real completed order, so no one
can self-promote with fake feedback.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from orders.models import Order


class Review(models.Model):
    """One rating + comment written by a participant of a completed order."""

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews_written",
    )
    # The user being reviewed (the author's opposite side of the order).
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="reviews_received",
        null=True,
        blank=True,
        help_text="User being reviewed (set automatically).",
    )
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="1 (poor) to 5 (excellent).",
    )
    comment = models.TextField(
        max_length=2000,
        help_text="What went well or badly in this trade.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["order", "author"],
                name="unique_review_per_order_author",
            ),
        ]

    def __str__(self):
        return (
            f"{self.author.username} → {self.rating}★ "
            f"({self.order.order_number})"
        )

    # ------------------------------------------------------------------
    def clean(self):
        super().clean()
        if self.order_id and self.author_id:
            self._check_completed_order()
            self._check_participant()

    def _check_completed_order(self):
        if self.order.status != Order.Status.COMPLETED:
            raise ValidationError(
                "Reviews can only be left once the order is completed."
            )

    def _check_participant(self):
        """Only the buyer or the seller side may review this order."""
        listing = self.order.listing
        seller_ids = {listing.farmer.user_id}
        if listing.cooperative_id:
            seller_ids.update(
                listing.cooperative.officer_assignments.values_list(
                    "user_id", flat=True
                )
            )
        allowed = seller_ids | {self.order.buyer_id}
        if self.author_id not in allowed:
            raise ValidationError(
                "Only participants of this order may review it."
            )

    def resolve_recipient(self):
        """Set ``recipient`` to the author's opposite side of the deal."""
        listing = self.order.listing
        if self.author_id == self.order.buyer_id:
            # Buyer reviews the listing farmer (the named seller).
            self.recipient = listing.farmer.user
        else:
            self.recipient = self.order.buyer

    def save(self, *args, **kwargs):
        if self.recipient_id is None and self.order_id and self.author_id:
            self.resolve_recipient()
        super().save(*args, **kwargs)

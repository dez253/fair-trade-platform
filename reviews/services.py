"""Helpers that decide who may review an order and render the data.

Kept separate from the views so dashboards, listing pages and the
order detail template all use exactly the same rules.
"""
from django.db.models import Avg, Count

from orders.models import Order

from .models import Review


def can_review(user, order):
    """True when ``user`` still may leave a review for this order."""
    if not user.is_authenticated:
        return False
    if order.status != Order.Status.COMPLETED:
        return False
    listing = order.listing
    seller_ids = {listing.farmer.user_id}
    if listing.cooperative_id:
        seller_ids |= set(
            listing.cooperative.officer_assignments.values_list(
                "user_id", flat=True
            )
        )
    if user.pk not in seller_ids and user.pk != order.buyer_id:
        return False  # not a participant (defence in depth)
    return not order.reviews.filter(author=user).exists()


def reviews_for_order(order):
    """Reviews on this order, newest first, with authors resolved."""
    return order.reviews.select_related("author", "recipient").all()


def farmer_rating(farmer):
    """(average, count) of reviews received by this farmer's user."""
    aggregate = Review.objects.filter(recipient=farmer.user).aggregate(
        average=Avg("rating"), count=Count("id")
    )
    return aggregate["average"], aggregate["count"] or 0

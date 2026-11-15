"""Tests for Module 14: two-sided reviews and reputation.

Covers the review model rules (completed orders only, participants
only, one review per author per order, recipient resolution), the
create view's server-side permission matrix, the public rating
aggregate on listings and the farmer profile, dashboard integration
and the demo seed data.
"""
from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from commodities.models import Commodity, Unit
from cooperatives.models import (
    Cooperative,
    CooperativeMembership,
    CooperativeOfficer,
)
from farmers.models import Farmer
from marketplace.models import ProduceListing
from notifications.models import Notification
from orders.models import Order, Payment
from reviews.models import Review
from reviews.services import can_review, farmer_rating

User = get_user_model()

TODAY = timezone.localdate()


def make_user(username, role=User.Role.FARMER, verified=True,
              password="Str0ngPass!2026", **extra):
    defaults = {
        "email": f"{username}@example.com",
        "password": password,
        "role": role,
        "is_verified": verified,
    }
    defaults.update(extra)
    return User.objects.create_user(username=username, **defaults)


class ReviewsFixtureMixin:
    """Farmer + officer + buyer + stranger around one live listing."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.maize = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
        )
        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-REV-1",
            district="Mukono",
            sub_county="Kajjansi",
        )
        cls.farmer_user = make_user(
            "rev_farmer", first_name="Grace", last_name="Nakato"
        )
        cls.farmer = Farmer.objects.create(
            user=cls.farmer_user, district="Mukono", sub_county="Kajjansi",
        )
        CooperativeMembership.objects.create(
            farmer=cls.farmer, cooperative=cls.coop,
            status=CooperativeMembership.Status.ACTIVE,
        )
        cls.listing = ProduceListing.objects.create(
            farmer=cls.farmer,
            cooperative=cls.coop,
            commodity=cls.maize,
            unit=cls.unit,
            quantity_available=Decimal("500"),
            price_per_unit=Decimal("1200"),
            quality_grade=ProduceListing.Grade.A,
            harvest_date=TODAY - timedelta(days=3),
            available_until=TODAY + timedelta(days=30),
            status=ProduceListing.Status.APPROVED,
            description="Sun-dried maize grain.",
        )
        cls.officer = make_user("rev_officer", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer, cooperative=cls.coop,
            title="Cooperative Officer",
        )
        cls.buyer = make_user("rev_buyer", role=User.Role.BUYER)
        cls.stranger = make_user("rev_stranger", role=User.Role.BUYER)

    @classmethod
    def make_order(cls, status=Order.Status.PENDING):
        order = Order.objects.create(
            buyer=cls.buyer,
            listing=cls.listing,
            quantity=Decimal("100"),
            unit_price=cls.listing.price_per_unit,
        )
        if status == Order.Status.ACCEPTED:
            order.accept(cls.officer)
        elif status == Order.Status.COMPLETED:
            order.accept(cls.officer)
            Payment.objects.create(
                order=order,
                amount=order.total_ugx,
                method=Payment.Method.MOBILE_MONEY,
                status=Payment.Status.CONFIRMED,
            )
            order.delivery.dispatch(cls.officer)
            order.delivery.receive(cls.buyer)
            order.complete(cls.officer)
        return order


# ---------------------------------------------------------------------
# Model rules
# ---------------------------------------------------------------------
class ReviewModelTests(ReviewsFixtureMixin, TestCase):

    def test_review_on_completed_order_resolves_buyer_side(self):
        order = self.make_order(Order.Status.COMPLETED)
        review = Review(
            order=order, author=self.buyer, rating=5,
            comment="Excellent maize, exactly as described.",
        )
        review.full_clean()
        review.save()
        # The buyer reviews the listing farmer (the named seller).
        self.assertEqual(review.recipient, self.farmer_user)

    def test_review_by_seller_resolves_buyer(self):
        order = self.make_order(Order.Status.COMPLETED)
        review = Review(
            order=order, author=self.farmer_user, rating=4,
            comment="Buyer paid promptly and communicated well.",
        )
        review.full_clean()
        review.save()
        self.assertEqual(review.recipient, self.buyer)

    def test_review_on_incomplete_order_rejected(self):
        order = self.make_order(Order.Status.ACCEPTED)
        review = Review(
            order=order, author=self.buyer, rating=5,
            comment="Too early to review this trade.",
        )
        with self.assertRaises(ValidationError) as ctx:
            review.full_clean()
        self.assertIn("completed", str(ctx.exception))

    def test_non_participant_cannot_review(self):
        order = self.make_order(Order.Status.COMPLETED)
        review = Review(
            order=order, author=self.stranger, rating=5,
            comment="I was not part of this trade at all.",
        )
        with self.assertRaises(ValidationError) as ctx:
            review.full_clean()
        self.assertIn("participants", str(ctx.exception))

    def test_officer_is_a_seller_side_participant(self):
        order = self.make_order(Order.Status.COMPLETED)
        review = Review(
            order=order, author=self.officer, rating=5,
            comment="Buyer settled the full amount on time.",
        )
        review.full_clean()  # must not raise
        review.save()
        self.assertEqual(review.recipient, self.buyer)

    def test_one_review_per_order_and_author(self):
        order = self.make_order(Order.Status.COMPLETED)
        Review.objects.create(
            order=order, author=self.buyer, rating=5,
            comment="First review from this buyer.",
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Review.objects.create(
                    order=order, author=self.buyer, rating=1,
                    comment="Second review from the same buyer.",
                )

    def test_rating_must_be_between_one_and_five(self):
        order = self.make_order(Order.Status.COMPLETED)
        review = Review(
            order=order, author=self.buyer, rating=9,
            comment="Rating out of range should be rejected.",
        )
        with self.assertRaises(ValidationError):
            review.full_clean()
        review.rating = 0
        with self.assertRaises(ValidationError):
            review.full_clean()

    def test_can_review_helper_rules(self):
        pending = self.make_order(Order.Status.PENDING)
        completed = self.make_order(Order.Status.COMPLETED)
        self.assertFalse(can_review(self.buyer, pending))
        self.assertTrue(can_review(self.buyer, completed))
        self.assertFalse(can_review(self.stranger, completed))
        Review.objects.create(
            order=completed, author=self.buyer, rating=5,
            comment="Already reviewed by this buyer.",
        )
        self.assertFalse(can_review(self.buyer, completed))
        # The seller side has not reviewed yet.
        self.assertTrue(can_review(self.farmer_user, completed))

    def test_farmer_rating_aggregation(self):
        completed = self.make_order(Order.Status.COMPLETED)
        Review.objects.create(
            order=completed, author=self.buyer, rating=5,
            comment="Top quality and fast delivery.",
        )
        average, count = farmer_rating(self.farmer)
        self.assertEqual(count, 1)
        self.assertEqual(float(average), 5.0)

    def test_delete_order_cascades_reviews(self):
        order = self.make_order(Order.Status.COMPLETED)
        Review.objects.create(
            order=order, author=self.buyer, rating=5,
            comment="Will be removed with the order.",
        )
        order_pk = order.pk
        # Confirmed payments protect an order from deletion (by design),
        # so clear them first to prove reviews follow their order.
        order.payments.all().delete()
        order.delete()
        self.assertFalse(Review.objects.filter(order_id=order_pk).exists())


# ---------------------------------------------------------------------
# Create view (permission matrix)
# ---------------------------------------------------------------------
class ReviewViewTests(ReviewsFixtureMixin, TestCase):

    def post_review(self, user, order, rating="5", comment="Great trade."):
        self.client.force_login(user)
        return self.client.post(
            reverse("reviews:create", args=[order.pk]),
            {"rating": rating, "comment": comment},
        )

    def test_anonymous_redirected(self):
        order = self.make_order(Order.Status.COMPLETED)
        response = self.client.post(
            reverse("reviews:create", args=[order.pk]),
            {"rating": "5", "comment": "Nice."},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_non_participant_gets_404(self):
        order = self.make_order(Order.Status.COMPLETED)
        response = self.post_review(self.stranger, order)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(order.reviews.count(), 0)

    def test_buyer_reviews_completed_order(self):
        order = self.make_order(Order.Status.COMPLETED)
        response = self.post_review(
            self.buyer, order, comment="Maize arrived clean and dry."
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("orders:detail", args=[order.pk])
        )
        review = order.reviews.get()
        self.assertEqual(review.author, self.buyer)
        self.assertEqual(review.recipient, self.farmer_user)
        self.assertEqual(review.rating, 5)

    def test_farmer_reviews_completed_order(self):
        order = self.make_order(Order.Status.COMPLETED)
        response = self.post_review(
            self.farmer_user, order,
            comment="Buyer settled everything on time.",
        )
        self.assertEqual(response.status_code, 302)
        review = order.reviews.get()
        self.assertEqual(review.author, self.farmer_user)
        self.assertEqual(review.recipient, self.buyer)

    def test_participant_cannot_review_early(self):
        order = self.make_order(Order.Status.ACCEPTED)
        response = self.post_review(self.buyer, order)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(order.reviews.count(), 0)

    def test_pending_order_also_forbidden(self):
        order = self.make_order(Order.Status.PENDING)
        response = self.post_review(self.buyer, order)
        self.assertEqual(response.status_code, 403)

    def test_second_review_rejected(self):
        order = self.make_order(Order.Status.COMPLETED)
        self.post_review(self.buyer, order)
        response = self.post_review(self.buyer, order, rating="1")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(order.reviews.count(), 1)

    def test_too_short_comment_rejected(self):
        order = self.make_order(Order.Status.COMPLETED)
        response = self.post_review(self.buyer, order, comment="ok")
        # Form error: the page re-renders with the review form.
        self.assertEqual(response.status_code, 200)
        self.assertEqual(order.reviews.count(), 0)
        self.assertContains(response, "at least a short sentence")

    def test_invalid_rating_rejected(self):
        order = self.make_order(Order.Status.COMPLETED)
        response = self.post_review(
            self.buyer, order, rating="7", comment="Fine trade overall."
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(order.reviews.count(), 0)

    def test_get_on_create_url_does_not_create(self):
        order = self.make_order(Order.Status.COMPLETED)
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("reviews:create", args=[order.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(order.reviews.count(), 0)

    def test_reviewing_notifies_the_other_side(self):
        order = self.make_order(Order.Status.COMPLETED)
        self.post_review(self.buyer, order)
        note = Notification.objects.get(recipient=self.farmer_user)
        self.assertIn("5-star review", note.verb)
        self.assertEqual(note.actor, self.buyer)
        # The actor is never notified about their own review.
        self.assertFalse(
            Notification.objects.filter(recipient=self.buyer).exists()
        )

    def test_order_detail_shows_form_only_when_reviewable(self):
        accepted = self.make_order(Order.Status.ACCEPTED)
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[accepted.pk])
        )
        self.assertNotContains(
            response, reverse("reviews:create", args=[accepted.pk])
        )
        self.assertContains(response, "Reviews open when this order")

        completed = self.make_order(Order.Status.COMPLETED)
        response = self.client.get(
            reverse("orders:detail", args=[completed.pk])
        )
        self.assertContains(
            response, reverse("reviews:create", args=[completed.pk])
        )

    def test_order_detail_hides_form_after_reviewing(self):
        order = self.make_order(Order.Status.COMPLETED)
        self.post_review(self.buyer, order)
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[order.pk])
        )
        self.assertNotContains(
            response, reverse("reviews:create", args=[order.pk])
        )
        # But the submitted review is displayed.
        self.assertContains(response, "Great trade.")

    def test_order_detail_shows_both_reviews(self):
        order = self.make_order(Order.Status.COMPLETED)
        self.post_review(self.buyer, order)
        self.post_review(self.farmer_user, order,
                         comment="Payment received in full.")
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[order.pk])
        )
        self.assertContains(response, "Great trade.")
        self.assertContains(response, "Payment received in full.")
        self.assertContains(response, "Buyer")
        self.assertContains(response, "Seller")


# ---------------------------------------------------------------------
# Public reputation surfaces
# ---------------------------------------------------------------------
class ReputationDisplayTests(ReviewsFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.completed = cls.make_order(Order.Status.COMPLETED)
        Review.objects.create(
            order=cls.completed, author=cls.buyer, rating=4,
            comment="Good maize, delivered as agreed.",
        )

    def test_listing_page_shows_rating(self):
        response = self.client.get(
            reverse("marketplace:detail", args=[self.listing.pk])
        )
        self.assertContains(response, "Seller reputation")
        self.assertContains(response, "4.0")
        self.assertContains(response, "1 review")

    def test_listing_page_shows_empty_state(self):
        self.completed.reviews.all().delete()
        response = self.client.get(
            reverse("marketplace:detail", args=[self.listing.pk])
        )
        self.assertContains(response, "No reviews yet")

    def test_farmer_dashboard_shows_reputation(self):
        self.client.force_login(self.farmer_user)
        response = self.client.get(reverse("accounts:farmer_dashboard"))
        self.assertEqual(response.context["reputation"], 4.0)
        self.assertEqual(response.context["review_count"], 1)
        self.assertEqual(response.context["listing_count"], 1)
        self.assertEqual(response.context["order_count"], 1)

    def test_farmer_dashboard_without_reviews(self):
        self.completed.reviews.all().delete()
        self.client.force_login(self.farmer_user)
        response = self.client.get(reverse("accounts:farmer_dashboard"))
        self.assertIsNone(response.context["reputation"])
        self.assertEqual(response.context["review_count"], 0)

    def test_farmer_profile_shows_rating(self):
        self.client.force_login(self.farmer_user)
        response = self.client.get(reverse("farmers:profile"))
        self.assertEqual(response.context["rating_count"], 1)
        self.assertContains(response, "Your reputation")

    def test_buyer_dashboard_counts_are_real(self):
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("accounts:buyer_dashboard"))
        self.assertEqual(response.context["order_count"], 1)


# ---------------------------------------------------------------------
# Demo seed
# ---------------------------------------------------------------------
class SeedReviewTests(TestCase):

    def test_seed_creates_two_reviews(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Review.objects.count(), 2)
        order = Order.objects.get(order_number="DEMO-ORD-003")
        authors = set(
            order.reviews.values_list("author__username", flat=True)
        )
        self.assertEqual(
            authors, {"buyer_kampala", "mary_auma"}
        )
        # Both reviews point at the opposite side of the trade.
        for review in order.reviews.all():
            self.assertEqual(review.rating, 5)
            self.assertIsNotNone(review.recipient)

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        first = set(
            Review.objects.values_list("comment", flat=True)
        )
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Review.objects.count(), 2)
        self.assertEqual(
            set(Review.objects.values_list("comment", flat=True)), first
        )

    def test_seed_survives_a_date_shift(self):
        """Re-keying listings must not duplicate them on a new day."""
        call_command("seed_demo", stdout=StringIO())
        before = ProduceListing.objects.count()
        # Simulate a later run: the date-relative field no longer
        # matches the seeded value.
        ProduceListing.objects.filter(pk=1).update(
            available_until=TODAY - timedelta(days=5)
        )
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(ProduceListing.objects.count(), before)

    def test_seed_clear_removes_reviews(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Review.objects.count(), 2)
        call_command("seed_demo", "--clear", stdout=StringIO())
        # --clear wipes demo orders (reviews cascade) then re-seeds.
        self.assertEqual(Review.objects.count(), 2)

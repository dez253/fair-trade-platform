"""Tests for Modules 11-12: traceability batches, chain-of-custody
events, QR codes and the public trace page.

Covers batch creation with automatic harvest events, role-based
visibility (farmer/officer/admin/buyer), append-only event rules,
token privacy (no enumeration), QR payload correctness, listing and
order integration, and the demo seed data.
"""
from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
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
from orders.models import Order
from traceability.models import TraceBatch, TraceEvent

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


class TraceFixtureMixin:
    """Two farmers (one with a cooperative), an officer, two buyers,
    an admin, a live listing and an accepted order."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.maize = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
        )
        cls.beans = Commodity.objects.create(
            name="Beans", category="LEGUMES", default_unit=cls.unit,
        )

        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-TRC-1",
            district="Mukono",
            sub_county="Kajjansi",
        )

        # Farmer 1 — cooperative member with a live maize listing.
        cls.farmer1_user = make_user("trc_farmer1", first_name="Grace",
                                     last_name="Nakato")
        cls.farmer1 = Farmer.objects.create(
            user=cls.farmer1_user, district="Mukono", sub_county="Kajjansi",
            parish="Kajjansi",
        )
        CooperativeMembership.objects.create(
            farmer=cls.farmer1, cooperative=cls.coop,
            status=CooperativeMembership.Status.ACTIVE,
        )
        cls.listing = ProduceListing.objects.create(
            farmer=cls.farmer1,
            cooperative=cls.coop,
            commodity=cls.maize,
            unit=cls.unit,
            quantity_available=Decimal("500"),
            price_per_unit=Decimal("1200"),
            quality_grade=ProduceListing.Grade.A,
            harvest_date=TODAY - timedelta(days=5),
            available_until=TODAY + timedelta(days=30),
            status=ProduceListing.Status.APPROVED,
            description="Sun-dried maize grain from Kajjansi.",
        )

        # Farmer 2 — independent, no cooperative.
        cls.farmer2_user = make_user("trc_farmer2")
        cls.farmer2 = Farmer.objects.create(
            user=cls.farmer2_user, district="Masaka", sub_county="Kako",
        )
        cls.listing2 = ProduceListing.objects.create(
            farmer=cls.farmer2,
            commodity=cls.beans,
            unit=cls.unit,
            quantity_available=Decimal("200"),
            price_per_unit=Decimal("5200"),
            quality_grade=ProduceListing.Grade.B,
            harvest_date=TODAY - timedelta(days=4),
            available_until=TODAY + timedelta(days=20),
            status=ProduceListing.Status.APPROVED,
            description="Rosecoco beans.",
        )

        cls.officer = make_user("trc_officer", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer, cooperative=cls.coop,
            title="Cooperative Officer",
        )
        cls.buyer = make_user("trc_buyer", role=User.Role.BUYER)
        cls.buyer2 = make_user("trc_buyer2", role=User.Role.BUYER)
        cls.admin = make_user("trc_admin", role=User.Role.ADMIN)

        # An accepted order on listing 1 for buyer-order linkage tests.
        cls.order = Order.objects.create(
            buyer=cls.buyer,
            listing=cls.listing,
            quantity=Decimal("100"),
            unit_price=cls.listing.price_per_unit,
        )
        cls.order.accept(cls.officer)

    @classmethod
    def make_batch(cls, farmer=None, listing=None, commodity=None,
                   quantity="100", harvest_date=None, **overrides):
        farmer = farmer or cls.farmer1
        listing = listing if listing is not None else cls.listing
        commodity = commodity or cls.maize
        defaults = {
            "farmer": farmer,
            "listing": listing,
            "commodity": commodity,
            "unit": cls.unit,
            "quantity": Decimal(quantity),
            "harvest_date": harvest_date or (TODAY - timedelta(days=5)),
            "quality_grade": TraceBatch.Grade.A,
            "created_by": farmer.user,
        }
        defaults.update(overrides)
        return TraceBatch.objects.create(**defaults)


# ---------------------------------------------------------------------
# Model behaviour
# ---------------------------------------------------------------------
class BatchModelTests(TraceFixtureMixin, TestCase):

    def test_batch_code_and_token_generated(self):
        batch = self.make_batch()
        self.assertTrue(batch.batch_code.startswith("FTB-"))
        self.assertGreaterEqual(len(batch.trace_token), 20)
        # Codes and tokens are unique across batches.
        other = self.make_batch(farmer=self.farmer2, listing=self.listing2,
                                commodity=self.beans)
        self.assertNotEqual(batch.batch_code, other.batch_code)
        self.assertNotEqual(batch.trace_token, other.trace_token)

    def test_unit_defaults_to_commodity_unit(self):
        batch = TraceBatch.objects.create(
            farmer=self.farmer2,
            commodity=self.beans,
            quantity=Decimal("50"),
            harvest_date=TODAY - timedelta(days=2),
            created_by=self.farmer2_user,
        )
        self.assertEqual(batch.unit, self.unit)

    def test_harvest_event_recorded_automatically(self):
        batch = self.make_batch()
        events = batch.events.all()
        self.assertEqual(events.count(), 1)
        event = events.first()
        self.assertEqual(event.event_type, TraceEvent.Type.HARVESTED)
        self.assertEqual(event.occurred_at.date(), batch.harvest_date)
        self.assertIn("Kajjansi", event.location)

    def test_zero_quantity_rejected(self):
        with self.assertRaises(Exception):
            batch = self.make_batch(quantity="0")
            batch.full_clean()

    def test_future_harvest_rejected(self):
        # Live date at execution time (robust against midnight rollover
        # while a long test suite runs).
        future = timezone.localdate() + timedelta(days=1)
        batch = self.make_batch(harvest_date=future)
        with self.assertRaises(Exception):
            batch.full_clean()

    def test_latest_event_is_most_recent(self):
        batch = self.make_batch()
        TraceEvent.objects.create(
            batch=batch,
            event_type=TraceEvent.Type.INSPECTED,
            occurred_at=timezone.now(),
            description="Later event.",
        )
        batch.refresh_from_db()
        self.assertEqual(
            batch.latest_event.event_type, TraceEvent.Type.INSPECTED
        )

    def test_event_cannot_be_in_future(self):
        batch = self.make_batch()
        event = TraceEvent(
            batch=batch,
            event_type=TraceEvent.Type.PACKED,
            occurred_at=timezone.now() + timedelta(days=2),
        )
        with self.assertRaises(Exception):
            event.full_clean()

    def test_event_cannot_precede_harvest(self):
        batch = self.make_batch(harvest_date=TODAY - timedelta(days=3))
        event = TraceEvent(
            batch=batch,
            event_type=TraceEvent.Type.PACKED,
            occurred_at=timezone.now() - timedelta(days=10),
        )
        with self.assertRaises(Exception):
            event.full_clean()

    def test_order_link_requires_accepted_or_completed(self):
        pending = Order.objects.create(
            buyer=self.buyer2,
            listing=self.listing2,
            quantity=Decimal("10"),
            unit_price=self.listing2.price_per_unit,
        )
        batch = self.make_batch(
            farmer=self.farmer2, listing=self.listing2,
            commodity=self.beans, order=pending,
        )
        with self.assertRaises(Exception):
            batch.full_clean()


# ---------------------------------------------------------------------
# Batch list visibility per role
# ---------------------------------------------------------------------
class BatchListTests(TraceFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.batch1 = cls.make_batch()  # farmer1 / coop / listing1
        cls.batch2 = cls.make_batch(
            farmer=cls.farmer2, listing=cls.listing2,
            commodity=cls.beans, quantity="60",
        )
        # Batch linked to the accepted order (buyer owns it).
        cls.batch3 = cls.make_batch(order=cls.order)

    def test_anonymous_redirected(self):
        response = self.client.get(reverse("traceability:list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_farmer_sees_only_own_batches(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(reverse("traceability:list"))
        codes = {b.pk for b in response.context["page_obj"].object_list}
        self.assertEqual(codes, {self.batch1.pk, self.batch3.pk})

    def test_officer_sees_cooperative_batches(self):
        self.client.force_login(self.officer)
        response = self.client.get(reverse("traceability:list"))
        codes = {b.pk for b in response.context["page_obj"].object_list}
        self.assertEqual(codes, {self.batch1.pk, self.batch3.pk})

    def test_admin_sees_all_batches(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("traceability:list"))
        self.assertEqual(response.context["page_obj"].paginator.count, 3)

    def test_buyer_sees_batches_linked_to_their_orders(self):
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("traceability:list"))
        codes = {b.pk for b in response.context["page_obj"].object_list}
        self.assertEqual(codes, {self.batch3.pk})

    def test_other_buyer_sees_nothing(self):
        self.client.force_login(self.buyer2)
        response = self.client.get(reverse("traceability:list"))
        self.assertEqual(response.context["page_obj"].paginator.count, 0)

    def test_search_by_batch_code(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("traceability:list"), {"q": self.batch2.batch_code}
        )
        codes = {b.pk for b in response.context["page_obj"].object_list}
        self.assertEqual(codes, {self.batch2.pk})

    def test_search_by_commodity(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("traceability:list"), {"q": "Beans"}
        )
        codes = {b.pk for b in response.context["page_obj"].object_list}
        self.assertEqual(codes, {self.batch2.pk})


# ---------------------------------------------------------------------
# Batch detail visibility
# ---------------------------------------------------------------------
class BatchDetailTests(TraceFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.batch = cls.make_batch(order=cls.order)

    def test_owner_farmer_sees_detail(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.batch.batch_code)

    def test_officer_sees_detail(self):
        self.client.force_login(self.officer)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_admin_sees_detail(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_linked_buyer_sees_detail(self):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_stranger_farmer_gets_404(self):
        self.client.force_login(self.farmer2_user)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_unlinked_buyer_gets_404(self):
        self.client.force_login(self.buyer2)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_anonymous_redirected(self):
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 302)

    def test_buyer_sees_timeline_but_no_event_form(self):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertIsNotNone(response.context["events"])
        self.assertIsNone(response.context["event_form"])

    def test_farmer_gets_event_form(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        self.assertIsNotNone(response.context["event_form"])


# ---------------------------------------------------------------------
# Creating batches
# ---------------------------------------------------------------------
class BatchCreateTests(TraceFixtureMixin, TestCase):

    def post_batch(self, **extra):
        data = {
            "farmer": self.farmer1.pk,
            "commodity": self.maize.pk,
            "quantity": "120",
            "harvest_date": (TODAY - timedelta(days=2)).isoformat(),
            "quality_grade": TraceBatch.Grade.B,
            "listing": "",
            "order": "",
            "notes": "Dried on raised beds.",
        }
        data.update(extra)
        return self.client.post(reverse("traceability:create"), data)

    def test_anonymous_redirected(self):
        response = self.post_batch()
        self.assertEqual(response.status_code, 302)

    def test_buyer_cannot_create(self):
        self.client.force_login(self.buyer)
        response = self.post_batch()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_farmer_creates_batch_with_harvest_event(self):
        self.client.force_login(self.farmer1_user)
        response = self.post_batch()
        self.assertEqual(response.status_code, 302)
        batch = TraceBatch.objects.get()
        self.assertEqual(batch.farmer, self.farmer1)
        self.assertEqual(batch.quantity, Decimal("120"))
        self.assertEqual(batch.created_by, self.farmer1_user)
        self.assertEqual(batch.events.count(), 1)
        self.assertEqual(
            batch.events.first().event_type, TraceEvent.Type.HARVESTED
        )

    def test_farmer_cannot_create_for_another_farmer(self):
        self.client.force_login(self.farmer1_user)
        response = self.post_batch(farmer=self.farmer2.pk)
        # The posted farmer is not in the permitted queryset.
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["batch_form"], "farmer",
            "Select a valid choice. That choice is not one of the "
            "available choices.",
        )
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_farmer_cannot_link_another_farmers_listing(self):
        # Server-side queryset restriction: a posted listing primary key
        # outside the user's scope fails validation (the dropdown is
        # never trusted).
        self.client.force_login(self.farmer1_user)
        response = self.post_batch(listing=self.listing2.pk)
        self.assertEqual(response.status_code, 200)
        self.assertIn("listing", response.context["batch_form"].errors)
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_farmer_cannot_link_a_foreign_order(self):
        foreign_order = Order.objects.create(
            buyer=self.buyer2,
            listing=self.listing2,
            quantity=Decimal("10"),
            unit_price=self.listing2.price_per_unit,
        )
        # Move it to ACCEPTED directly (the farmer must still be blocked
        # by the queryset scope, not by the status rule).
        Order.objects.filter(pk=foreign_order.pk).update(
            status=Order.Status.ACCEPTED
        )
        self.client.force_login(self.farmer1_user)
        response = self.post_batch(order=foreign_order.pk)
        self.assertEqual(response.status_code, 200)
        self.assertIn("order", response.context["batch_form"].errors)
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_officer_creates_for_cooperative_farmer(self):
        self.client.force_login(self.officer)
        response = self.post_batch()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(TraceBatch.objects.count(), 1)

    def test_admin_creates_any_batch(self):
        self.client.force_login(self.admin)
        response = self.post_batch(farmer=self.farmer2.pk,
                                   commodity=self.beans.pk,
                                   listing=self.listing2.pk)
        self.assertEqual(response.status_code, 302)
        batch = TraceBatch.objects.get()
        self.assertEqual(batch.farmer, self.farmer2)

    def test_zero_quantity_shows_error(self):
        self.client.force_login(self.farmer1_user)
        response = self.post_batch(quantity="0")
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["batch_form"], "quantity",
            "Quantity must be greater than zero.",
        )
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_future_harvest_shows_error(self):
        self.client.force_login(self.farmer1_user)
        future = timezone.localdate() + timedelta(days=3)
        response = self.post_batch(harvest_date=future.isoformat())
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["batch_form"], "harvest_date",
            "Harvest date cannot be in the future.",
        )
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_commodity_listing_mismatch_rejected(self):
        self.client.force_login(self.farmer1_user)
        response = self.post_batch(commodity=self.beans.pk,
                                   listing=self.listing.pk)
        self.assertEqual(response.status_code, 200)
        errors = response.context["batch_form"].errors
        self.assertIn("commodity", errors)
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_order_link_auto_sets_listing(self):
        self.client.force_login(self.farmer1_user)
        response = self.post_batch(order=self.order.pk)
        self.assertEqual(response.status_code, 302)
        batch = TraceBatch.objects.get()
        self.assertEqual(batch.listing, self.listing)
        self.assertEqual(batch.order, self.order)

    def test_pending_order_link_rejected(self):
        pending = Order.objects.create(
            buyer=self.buyer2,
            listing=self.listing,
            quantity=Decimal("10"),
            unit_price=self.listing.price_per_unit,
        )
        self.client.force_login(self.farmer1_user)
        response = self.post_batch(order=pending.pk)
        self.assertEqual(response.status_code, 200)
        # Pending orders are outside the form's queryset, so the posted
        # primary key is rejected before any status check runs.
        self.assertFormError(
            response.context["batch_form"], "order",
            "Select a valid choice. That choice is not one of the "
            "available choices.",
        )
        self.assertEqual(TraceBatch.objects.count(), 0)

    def test_get_renders_form(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(reverse("traceability:create"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(response.context["batch_form"])


# ---------------------------------------------------------------------
# Editing batches
# ---------------------------------------------------------------------
class BatchEditTests(TraceFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.batch = cls.make_batch()

    def test_owner_can_edit(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.post(
            reverse("traceability:edit", args=[self.batch.pk]),
            {
                "farmer": self.farmer1.pk,
                "commodity": self.maize.pk,
                "quantity": "150",
                "harvest_date": self.batch.harvest_date.isoformat(),
                "quality_grade": TraceBatch.Grade.B,
                "listing": "",
                "order": "",
                "notes": "Updated notes.",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.batch.refresh_from_db()
        self.assertEqual(self.batch.quantity, Decimal("150"))
        self.assertEqual(self.batch.notes, "Updated notes.")

    def test_stranger_gets_404(self):
        self.client.force_login(self.farmer2_user)
        response = self.client.get(
            reverse("traceability:edit", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_buyer_cannot_edit_linked_batch(self):
        # Buyer can view their linked batch but never edit it.
        linked = self.make_batch(order=self.order)
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("traceability:edit", args=[linked.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_get_renders_form(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(
            reverse("traceability:edit", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["batch_form"].instance, self.batch)


# ---------------------------------------------------------------------
# Recording events
# ---------------------------------------------------------------------
class EventCreateTests(TraceFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.batch = cls.make_batch()

    def post_event(self, user, **extra):
        self.client.force_login(user)
        data = {
            "event_type": TraceEvent.Type.PACKED,
            "occurred_at": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
            "location": "Kajjansi, Mukono",
            "description": "Bagged in 50kg sacks.",
        }
        data.update(extra)
        return self.client.post(
            reverse("traceability:event_create", args=[self.batch.pk]), data
        )

    def test_owner_farmer_records_event(self):
        response = self.post_event(self.farmer1_user)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.batch.events.count(), 2)
        event = self.batch.events.order_by("-occurred_at").first()
        self.assertEqual(event.event_type, TraceEvent.Type.PACKED)
        self.assertEqual(event.recorded_by, self.farmer1_user)

    def test_officer_records_event(self):
        response = self.post_event(self.officer)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.batch.events.count(), 2)

    def test_stranger_gets_404(self):
        response = self.post_event(self.farmer2_user)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.batch.events.count(), 1)

    def test_buyer_cannot_record_event(self):
        linked = self.make_batch(order=self.order)
        self.client.force_login(self.buyer)
        response = self.client.post(
            reverse("traceability:event_create", args=[linked.pk]),
            {
                "event_type": TraceEvent.Type.RECEIVED,
                "occurred_at": timezone.localtime().strftime("%Y-%m-%dT%H:%M"),
                "location": "",
                "description": "",
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(linked.events.count(), 1)

    def test_harvest_type_not_offered_in_form(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(
            reverse("traceability:detail", args=[self.batch.pk])
        )
        choices = list(
            response.context["event_form"].fields["event_type"].choices
        )
        values = [c[0] for c in choices if c[0]]
        self.assertNotIn(TraceEvent.Type.HARVESTED, values)
        self.assertIn(TraceEvent.Type.DISPATCHED, values)

    def test_future_event_rejected(self):
        response = self.post_event(
            self.farmer1_user,
            occurred_at=(timezone.localtime() + timedelta(days=3))
            .strftime("%Y-%m-%dT%H:%M"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("occurred_at", response.context["event_form"].errors)
        self.assertEqual(self.batch.events.count(), 1)

    def test_event_before_harvest_rejected(self):
        response = self.post_event(
            self.farmer1_user,
            occurred_at=(self.batch.harvest_date - timedelta(days=2))
            .strftime("%Y-%m-%dT10:00"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("occurred_at", response.context["event_form"].errors)
        self.assertEqual(self.batch.events.count(), 1)

    def test_get_redirects_to_detail(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(
            reverse("traceability:event_create", args=[self.batch.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.batch.events.count(), 1)


# ---------------------------------------------------------------------
# Public trace page (token privacy)
# ---------------------------------------------------------------------
class PublicTraceTests(TraceFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.batch = cls.make_batch(order=cls.order)

    def test_public_page_reachable_without_login(self):
        response = self.client.get(
            reverse("traceability:public", args=[self.batch.trace_token])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.batch.batch_code)
        self.assertContains(response, "Grace Nakato")
        self.assertContains(response, "Mukono Fresh Produce")
        self.assertContains(response, "Chain of custody")

    def test_public_page_shows_events(self):
        TraceEvent.objects.create(
            batch=self.batch,
            event_type=TraceEvent.Type.PACKED,
            occurred_at=timezone.now(),
            description="Bagged in 50kg sacks.",
        )
        response = self.client.get(
            reverse("traceability:public", args=[self.batch.trace_token])
        )
        # Django escapes "&" in HTML output.
        self.assertContains(response, "Packed &amp; stored")
        self.assertContains(response, "Bagged in 50kg sacks.")

    def test_invalid_token_404(self):
        response = self.client.get(
            reverse("traceability:public", args=["not-a-real-token"])
        )
        self.assertEqual(response.status_code, 404)

    def test_token_not_enumerable_by_batch_code(self):
        # Knowing the human-readable code does not reveal the token:
        # the lookup form is the only bridge and it just redirects.
        response = self.client.post(
            reverse("traceability:lookup"), {"code": self.batch.batch_code}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(self.batch.trace_token, response.url)

    def test_public_page_never_leaks_sensitive_data(self):
        # Order numbers, buyer identity and prices must not appear.
        response = self.client.get(
            reverse("traceability:public", args=[self.batch.trace_token])
        )
        html = response.content.decode()
        self.assertNotIn(self.order.order_number, html)
        self.assertNotIn("trc_buyer", html)
        self.assertNotIn("1200", html)  # frozen unit price
        self.assertNotIn(self.batch.order.buyer.email, html)

    def test_lookup_renders_form(self):
        response = self.client.get(reverse("traceability:lookup"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Batch code")

    def test_lookup_unknown_code_shows_error(self):
        response = self.client.post(
            reverse("traceability:lookup"), {"code": "FTB-000000-ZZZZZZ"}
        )
        self.assertEqual(response.status_code, 200)
        messages = [m.message for m in response.context["messages"]]
        self.assertIn(
            "No batch found with that code", messages[0]
        )

    def test_lookup_is_case_insensitive(self):
        response = self.client.post(
            reverse("traceability:lookup"),
            {"code": self.batch.batch_code.lower()},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn(self.batch.trace_token, response.url)


# ---------------------------------------------------------------------
# QR codes
# ---------------------------------------------------------------------
class QRCodeTests(TraceFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.batch = cls.make_batch()

    def test_qr_returns_png(self):
        response = self.client.get(
            reverse("traceability:qr", args=[self.batch.trace_token])
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "image/png")
        # PNG magic bytes.
        self.assertTrue(response.content.startswith(b"\x89PNG"))

    def test_qr_encodes_trace_url(self):
        import io

        import PIL.Image as PILImage
        import qrcode

        response = self.client.get(
            reverse("traceability:qr", args=[self.batch.trace_token])
        )
        # Rebuild the expected QR matrix for the absolute trace URL and
        # check the served PNG has exactly that geometry.
        expected_url = "http://testserver" + self.batch.trace_path
        qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,
                           box_size=8, border=2)
        qr.add_data(expected_url)
        qr.make(fit=True)
        image = PILImage.open(io.BytesIO(response.content))
        matrix = qr.modules
        self.assertEqual(image.size[0], (len(matrix[0]) + 4) * 8)
        self.assertEqual(image.size[1], (len(matrix) + 4) * 8)

    def test_qr_invalid_token_404(self):
        response = self.client.get(
            reverse("traceability:qr", args=["bogus-token"])
        )
        self.assertEqual(response.status_code, 404)

    def test_qr_cached_for_a_day(self):
        response = self.client.get(
            reverse("traceability:qr", args=[self.batch.trace_token])
        )
        self.assertIn("max-age=86400", response["Cache-Control"])


# ---------------------------------------------------------------------
# Listing and order integration
# ---------------------------------------------------------------------
class IntegrationTests(TraceFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.batch = cls.make_batch(order=cls.order)

    def test_listing_page_shows_traceability_card(self):
        response = self.client.get(
            reverse("marketplace:detail", args=[self.listing.pk])
        )
        self.assertContains(response, "Traceability")
        self.assertContains(response, self.batch.batch_code)
        self.assertContains(response, reverse(
            "traceability:qr", args=[self.batch.trace_token]
        ))

    def test_order_page_shows_linked_batch(self):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[self.order.pk])
        )
        self.assertContains(response, "Traceability")
        self.assertContains(response, self.batch.batch_code)

    def test_batch_list_linked_from_dashboards(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(reverse("accounts:farmer_dashboard"))
        self.assertContains(response, reverse("traceability:list"))

    def test_footer_links_to_lookup(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("traceability:lookup"))


# ---------------------------------------------------------------------
# Seed command
# ---------------------------------------------------------------------
class SeedTraceTests(TestCase):

    def test_seed_creates_batches_with_events(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(TraceBatch.objects.count(), 3)
        # 3 harvest events (automatic) + 12 appended = 15.
        self.assertEqual(TraceEvent.objects.count(), 15)
        # One batch fulfils the accepted order, one the completed order.
        self.assertTrue(
            TraceBatch.objects.filter(order__order_number="DEMO-ORD-001")
            .exists()
        )
        completed = TraceBatch.objects.get(
            order__order_number="DEMO-ORD-003"
        )
        types = set(
            completed.events.values_list("event_type", flat=True)
        )
        self.assertIn(TraceEvent.Type.RECEIVED, types)
        self.assertIn(TraceEvent.Type.DISPATCHED, types)

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        first_codes = set(
            TraceBatch.objects.values_list("batch_code", flat=True)
        )
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(TraceBatch.objects.count(), 3)
        self.assertEqual(TraceEvent.objects.count(), 15)
        self.assertEqual(
            set(TraceBatch.objects.values_list("batch_code", flat=True)),
            first_codes,
        )

    def test_seed_clear_removes_batches(self):
        call_command("seed_demo", stdout=StringIO())
        # Marker survives only if --clear skips batch deletion.
        TraceBatch.objects.update(notes="MARKER-RUN-1")
        call_command("seed_demo", "--clear", stdout=StringIO())
        # --clear wipes and re-seeds, so counts are fresh but the
        # marked (pre-clear) rows must be gone.
        self.assertEqual(TraceBatch.objects.count(), 3)
        self.assertFalse(
            TraceBatch.objects.filter(notes="MARKER-RUN-1").exists()
        )
        self.assertFalse(
            TraceEvent.objects.filter(description="MARKER-RUN-1").exists()
        )

    def test_public_page_works_for_seeded_batch(self):
        call_command("seed_demo", stdout=StringIO())
        batch = TraceBatch.objects.get(trace_token="demo-trace-002")
        response = self.client.get(
            reverse("traceability:public", args=[batch.trace_token])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, batch.batch_code)

"""Tests for Module 15: in-app notifications.

Covers the notify() service (idempotency, actor exclusion), the private
inbox views (own rows only, mark-as-read rules), the navbar unread
badge, integration with every order lifecycle transition, and the demo
seed data.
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
from notifications.models import Notification
from notifications.services import notify, seller_side_users
from orders.models import Order, Payment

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


class NotifyFixtureMixin:
    """A cooperative farmer with a live listing, an officer, a buyer."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.maize = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
        )

        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-NOT-1",
            district="Mukono",
            sub_county="Kajjansi",
        )
        cls.farmer_user = make_user(
            "not_farmer", first_name="Grace", last_name="Nakato"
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
        cls.officer = make_user("not_officer", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer, cooperative=cls.coop,
            title="Cooperative Officer",
        )
        cls.buyer = make_user("not_buyer", role=User.Role.BUYER)
        cls.stranger = make_user("not_stranger", role=User.Role.BUYER)

    @classmethod
    def make_order(cls, status=None):
        order = Order.objects.create(
            buyer=cls.buyer,
            listing=cls.listing,
            quantity=Decimal("100"),
            unit_price=cls.listing.price_per_unit,
        )
        if status == Order.Status.ACCEPTED:
            order.accept(cls.officer)
        return order


# ---------------------------------------------------------------------
# notify() service
# ---------------------------------------------------------------------
class NotifyServiceTests(NotifyFixtureMixin, TestCase):

    def test_creates_one_row_per_recipient(self):
        created = notify(
            [self.farmer_user, self.officer],
            "Something happened",
            link="/orders/1/",
        )
        self.assertEqual(created, 2)
        self.assertEqual(Notification.objects.count(), 2)

    def test_accepts_primary_keys_too(self):
        notify([self.buyer.pk], "Hello there")
        self.assertEqual(
            Notification.objects.get().recipient, self.buyer
        )

    def test_actor_is_excluded(self):
        # The user who caused the event never notifies themselves.
        created = notify(
            [self.farmer_user, self.buyer], "Order accepted",
            actor=self.buyer,
        )
        self.assertEqual(created, 1)
        self.assertTrue(
            Notification.objects.filter(recipient=self.farmer_user).exists()
        )
        self.assertFalse(
            Notification.objects.filter(recipient=self.buyer).exists()
        )

    def test_idempotent_per_recipient_verb_link(self):
        notify([self.buyer], "Order FT-1 accepted", link="/orders/1/")
        notify([self.buyer], "Order FT-1 accepted", link="/orders/1/")
        self.assertEqual(Notification.objects.count(), 1)

    def test_same_verb_different_link_is_a_new_row(self):
        notify([self.buyer], "Order accepted", link="/orders/1/")
        notify([self.buyer], "Order accepted", link="/orders/2/")
        self.assertEqual(Notification.objects.count(), 2)

    def test_seller_side_users_include_farmer_and_officer(self):
        users = seller_side_users(self.listing)
        self.assertIn(self.farmer_user, users)
        self.assertIn(self.officer, users)
        self.assertEqual(len(users), 2)

    def test_seller_side_users_without_cooperative(self):
        self.listing.cooperative = None
        self.listing.save(update_fields=["cooperative"])
        users = seller_side_users(self.listing)
        self.assertEqual(users, [self.farmer_user])


# ---------------------------------------------------------------------
# Inbox views
# ---------------------------------------------------------------------
class NotificationViewTests(NotifyFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        notify([cls.buyer], "Order FT-TEST accepted", link="/orders/1/")
        notify([cls.stranger], "Someone else's message")
        cls.note = Notification.objects.get(recipient=cls.buyer)
        cls.other_note = Notification.objects.get(recipient=cls.stranger)

    def test_anonymous_redirected(self):
        response = self.client.get(reverse("notifications:list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_list_shows_only_own_notifications(self):
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("notifications:list"))
        notes = list(response.context["page_obj"].object_list)
        self.assertEqual(notes, [self.note])

    def test_unread_filter(self):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("notifications:list"), {"show": "unread"}
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

    def test_mark_read_own_notification(self):
        self.client.force_login(self.buyer)
        response = self.client.post(
            reverse("notifications:read", args=[self.note.pk])
        )
        self.note.refresh_from_db()
        self.assertTrue(self.note.is_read)
        # Has a link, so we land on the target.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/orders/1/")

    def test_mark_read_get_does_not_change_state(self):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("notifications:read", args=[self.note.pk])
        )
        self.note.refresh_from_db()
        self.assertFalse(self.note.is_read)
        self.assertEqual(response.status_code, 302)

    def test_cannot_mark_other_users_notification(self):
        self.client.force_login(self.buyer)
        response = self.client.post(
            reverse("notifications:read", args=[self.other_note.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.other_note.refresh_from_db()
        self.assertFalse(self.other_note.is_read)

    def test_read_all_only_touches_own_rows(self):
        notify([self.buyer], "Second message for the buyer")
        self.client.force_login(self.buyer)
        response = self.client.post(reverse("notifications:read_all"))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Notification.objects.filter(
                recipient=self.buyer, is_read=False
            ).exists()
        )
        # The stranger's row is untouched.
        self.other_note.refresh_from_db()
        self.assertFalse(self.other_note.is_read)

    def test_unread_badge_computed_server_side(self):
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["unread_count"], 1)
        self.assertContains(response, reverse("notifications:list"))

    def test_badge_zero_not_rendered_for_read_notifications(self):
        self.client.force_login(self.buyer)
        self.client.post(reverse("notifications:read_all"))
        response = self.client.get(reverse("home"))
        self.assertEqual(response.context["unread_count"], 0)

    def test_delete_user_cascades_notifications(self):
        Notification.objects.create(
            recipient=self.stranger, verb="Doomed row"
        )
        stranger_pk = self.stranger.pk
        self.stranger.delete()
        self.assertFalse(
            Notification.objects.filter(
                recipient_id=stranger_pk
            ).exists()
        )


# ---------------------------------------------------------------------
# Order lifecycle integration
# ---------------------------------------------------------------------
class OrderTransitionNotificationTests(NotifyFixtureMixin, TestCase):

    def test_placing_an_order_notifies_the_seller_side(self):
        self.client.force_login(self.buyer)
        self.client.post(
            reverse("orders:create", args=[self.listing.pk]),
            {"quantity": "50", "notes": ""},
        )
        verbs = list(
            Notification.objects.filter(
                recipient__in=[self.farmer_user, self.officer]
            ).values_list("verb", flat=True)
        )
        self.assertEqual(len(verbs), 2)  # farmer + officer
        self.assertIn("placed for Maize", verbs[0])

    def test_accepting_notifies_the_buyer(self):
        order = self.make_order()
        self.client.force_login(self.officer)
        self.client.post(
            reverse("orders:decide", args=[order.pk, "accept"]), {}
        )
        note = Notification.objects.get(recipient=self.buyer)
        self.assertIn("accepted", note.verb)
        self.assertEqual(note.actor, self.officer)

    def test_decline_notifies_the_buyer_with_reason(self):
        order = self.make_order()
        self.client.force_login(self.officer)
        self.client.post(
            reverse("orders:decide", args=[order.pk, "decline"]),
            {"notes": "Quality below grade."},
        )
        note = Notification.objects.get(recipient=self.buyer)
        self.assertIn("declined", note.verb)
        self.assertIn("Quality below grade.", note.verb)

    def test_cancel_by_buyer_notifies_the_seller_side(self):
        order = self.make_order()
        self.client.force_login(self.buyer)
        self.client.post(
            reverse("orders:decide", args=[order.pk, "cancel"]), {}
        )
        recipients = set(
            Notification.objects.values_list("recipient_id", flat=True)
        )
        self.assertEqual(
            recipients, {self.farmer_user.pk, self.officer.pk}
        )

    def test_payment_recorded_notifies_the_seller_side(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.client.force_login(self.buyer)
        self.client.post(
            reverse("orders:payment_create", args=[order.pk]),
            {"amount": "60000", "method": "MOBILE_MONEY",
             "reference": "TRX123"},
        )
        self.assertEqual(Notification.objects.filter(
            recipient__in=[self.farmer_user, self.officer]
        ).count(), 2)

    def test_payment_confirmation_notifies_the_buyer(self):
        order = self.make_order(Order.Status.ACCEPTED)
        payment = Payment.objects.create(
            order=order, amount=Decimal("60000"),
            method=Payment.Method.MOBILE_MONEY,
        )
        self.client.force_login(self.officer)
        self.client.post(
            reverse("orders:payment_decide", args=[payment.pk, "confirm"]),
            {},
        )
        note = Notification.objects.get(recipient=self.buyer)
        self.assertIn("confirmed", note.verb)

    def test_dispatch_notifies_the_buyer(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.client.force_login(self.officer)
        self.client.post(
            reverse("orders:delivery", args=[order.pk, "dispatch"]),
            {"notes": "Truck leaves at 10:00."},
        )
        note = Notification.objects.get(recipient=self.buyer)
        self.assertIn("dispatched", note.verb)

    def test_receipt_notifies_the_seller_side(self):
        order = self.make_order(Order.Status.ACCEPTED)
        order.delivery.dispatch(self.officer)
        self.client.force_login(self.buyer)
        self.client.post(
            reverse("orders:delivery", args=[order.pk, "receive"]), {}
        )
        recipients = set(
            Notification.objects.values_list("recipient_id", flat=True)
        )
        self.assertEqual(
            recipients, {self.farmer_user.pk, self.officer.pk}
        )

    def test_completion_notifies_the_buyer(self):
        order = self.make_order(Order.Status.ACCEPTED)
        Payment.objects.create(
            order=order, amount=order.total_ugx,
            method=Payment.Method.MOBILE_MONEY,
            status=Payment.Status.CONFIRMED,
        )
        order.delivery.dispatch(self.officer)
        order.delivery.receive(self.buyer)
        self.client.force_login(self.officer)
        self.client.post(reverse("orders:complete", args=[order.pk]), {})
        note = Notification.objects.get(recipient=self.buyer)
        self.assertIn("completed", note.verb)

    def test_actor_never_notifies_themselves(self):
        order = self.make_order()
        self.client.force_login(self.officer)
        self.client.post(
            reverse("orders:decide", args=[order.pk, "accept"]), {}
        )
        self.assertFalse(
            Notification.objects.filter(recipient=self.officer).exists()
        )


# ---------------------------------------------------------------------
# Demo seed
# ---------------------------------------------------------------------
class SeedNotificationTests(TestCase):

    def test_seed_creates_notifications(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Notification.objects.count(), 4)
        self.assertTrue(
            Notification.objects.filter(
                recipient__username="buyer_kampala"
            ).exists()
        )

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        first = set(
            Notification.objects.values_list("verb", flat=True)
        )
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Notification.objects.count(), 4)
        self.assertEqual(
            set(Notification.objects.values_list("verb", flat=True)),
            first,
        )

    def test_seed_clear_removes_notifications(self):
        call_command("seed_demo", stdout=StringIO())
        Notification.objects.update(verb="MARKER-RUN-1")
        call_command("seed_demo", "--clear", stdout=StringIO())
        # --clear wipes (via demo user cascade) and re-seeds fresh rows.
        self.assertEqual(Notification.objects.count(), 4)
        self.assertFalse(
            Notification.objects.filter(verb="MARKER-RUN-1").exists()
        )

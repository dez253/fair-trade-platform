"""Tests for Module 13: dispute management.

Covers the dispute model rules (one open dispute per order, participant
validation, resolve/withdraw state machine), the view permission matrix
(404 for strangers, 403 for wrong actions), officer/admin scoping of
the queue, notifications, dashboard counts and the demo seed data.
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
from disputes.models import Dispute
from farmers.models import Farmer
from marketplace.models import ProduceListing
from notifications.models import Notification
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


class DisputesFixtureMixin:
    """Farmer + officer + buyer + unrelated users around one listing."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.maize = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
        )
        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-DSP-1",
            district="Mukono",
            sub_county="Kajjansi",
        )
        cls.farmer_user = make_user(
            "dsp_farmer", first_name="Grace", last_name="Nakato"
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
        cls.officer = make_user("dsp_officer", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer, cooperative=cls.coop,
            title="Cooperative Officer",
        )
        # An officer of a *different* cooperative: not a resolver here.
        cls.other_coop = Cooperative.objects.create(
            name="Masaka Growers",
            registration_number="REG-DSP-2",
            district="Masaka",
            sub_county="Kako",
        )
        cls.other_officer = make_user(
            "dsp_other_officer", role=User.Role.OFFICER
        )
        CooperativeOfficer.objects.create(
            user=cls.other_officer, cooperative=cls.other_coop,
            title="Cooperative Officer",
        )
        cls.buyer = make_user("dsp_buyer", role=User.Role.BUYER)
        cls.stranger = make_user("dsp_stranger", role=User.Role.BUYER)
        cls.admin = make_user("dsp_admin", role=User.Role.ADMIN)

    @classmethod
    def make_order(cls, status=Order.Status.PENDING):
        order = Order.objects.create(
            buyer=cls.buyer,
            listing=cls.listing,
            quantity=Decimal("100"),
            unit_price=cls.listing.price_per_unit,
        )
        if status in (Order.Status.ACCEPTED, Order.Status.COMPLETED):
            order.accept(cls.officer)
        if status == Order.Status.COMPLETED:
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
class DisputeModelTests(DisputesFixtureMixin, TestCase):

    def make_dispute(self, order, raiser=None, **extra):
        defaults = {
            "category": Dispute.Category.QUALITY,
            "description": "The maize arrived damp and smelled musty.",
        }
        defaults.update(extra)
        return Dispute.objects.create(
            order=order, raised_by=raiser or self.buyer, **defaults
        )

    def test_stranger_cannot_raise(self):
        order = self.make_order(Order.Status.ACCEPTED)
        dispute = Dispute(
            order=order, raised_by=self.stranger,
            description="I was not involved in this trade at all.",
        )
        with self.assertRaises(ValidationError) as ctx:
            dispute.full_clean()
        self.assertIn("participants", str(ctx.exception))

    def test_farmer_and_buyer_may_raise(self):
        order = self.make_order(Order.Status.ACCEPTED)
        Dispute(
            order=order, raised_by=self.buyer,
            description="Quantity short by 5 kg on dispatch.",
        ).full_clean()
        Dispute(
            order=order, raised_by=self.farmer_user,
            description="Buyer has not confirmed the delivery.",
        ).full_clean()

    def test_one_open_dispute_per_order(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.make_dispute(order)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_dispute(
                    order,
                    category=Dispute.Category.PAYMENT,
                    description="A second open dispute on the same order.",
                )

    def test_resolved_dispute_frees_the_slot(self):
        order = self.make_order(Order.Status.ACCEPTED)
        first = self.make_dispute(order)
        first.resolve(self.officer, "Reweighed and confirmed at 100 kg.")
        second = self.make_dispute(
            order, category=Dispute.Category.PAYMENT,
            description="Payment was recorded against the wrong order.",
        )
        self.assertEqual(Dispute.objects.filter(order=order).count(), 2)
        self.assertEqual(second.status, Dispute.Status.OPEN)

    def test_clean_rejects_second_open_dispute(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.make_dispute(order)
        duplicate = Dispute(
            order=order, raised_by=self.farmer_user,
            description="Farmer-side complaint about the same order.",
        )
        with self.assertRaises(ValidationError) as ctx:
            duplicate.full_clean()
        self.assertIn("already has an open dispute", str(ctx.exception))

    def test_resolve_sets_decision_fields(self):
        order = self.make_order(Order.Status.ACCEPTED)
        dispute = self.make_dispute(order)
        dispute.resolve(self.officer, "Cooperative re-weighed: 100 kg.")
        dispute.refresh_from_db()
        self.assertEqual(dispute.status, Dispute.Status.RESOLVED)
        self.assertEqual(dispute.resolved_by, self.officer)
        self.assertIsNotNone(dispute.resolved_at)
        self.assertIn("100 kg", dispute.resolution)

    def test_resolve_requires_a_real_resolution(self):
        order = self.make_order(Order.Status.ACCEPTED)
        dispute = self.make_dispute(order)
        with self.assertRaises(ValueError):
            dispute.resolve(self.officer, "  ")

    def test_resolve_only_on_open_disputes(self):
        order = self.make_order(Order.Status.ACCEPTED)
        dispute = self.make_dispute(order)
        dispute.withdraw(self.buyer)
        with self.assertRaises(ValueError):
            dispute.resolve(self.officer, "Too late, already withdrawn.")

    def test_withdraw_only_by_the_raiser(self):
        order = self.make_order(Order.Status.ACCEPTED)
        dispute = self.make_dispute(order)
        with self.assertRaises(ValueError):
            dispute.withdraw(self.officer)
        dispute.withdraw(self.buyer)
        dispute.refresh_from_db()
        self.assertEqual(dispute.status, Dispute.Status.WITHDRAWN)

    def test_delete_order_cascades_disputes(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.make_dispute(order)
        order_pk = order.pk
        order.delete()
        self.assertFalse(
            Dispute.objects.filter(order_id=order_pk).exists()
        )


# ---------------------------------------------------------------------
# Raising disputes
# ---------------------------------------------------------------------
class DisputeCreateTests(DisputesFixtureMixin, TestCase):

    def post_dispute(self, user, order, **extra):
        data = {
            "category": Dispute.Category.QUALITY,
            "description": "Grade A maize arrived with stones mixed in.",
        }
        data.update(extra)
        self.client.force_login(user)
        return self.client.post(
            reverse("disputes:create", args=[order.pk]), data
        )

    def test_anonymous_redirected(self):
        order = self.make_order(Order.Status.ACCEPTED)
        response = self.client.post(
            reverse("disputes:create", args=[order.pk]),
            {"category": "QUALITY", "description": "Something went wrong."},
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_non_participant_gets_404(self):
        order = self.make_order(Order.Status.ACCEPTED)
        response = self.post_dispute(self.stranger, order)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(order.disputes.count(), 0)

    def test_buyer_raises_on_accepted_order(self):
        order = self.make_order(Order.Status.ACCEPTED)
        response = self.post_dispute(self.buyer, order)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("orders:detail", args=[order.pk])
        )
        dispute = order.disputes.get()
        self.assertEqual(dispute.raised_by, self.buyer)
        self.assertEqual(dispute.status, Dispute.Status.OPEN)

    def test_farmer_raises_on_completed_order(self):
        order = self.make_order(Order.Status.COMPLETED)
        response = self.post_dispute(
            self.farmer_user, order,
            description="Buyer has not released the payment balance.",
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(order.disputes.get().raised_by, self.farmer_user)

    def test_officer_may_raise_as_seller_side(self):
        order = self.make_order(Order.Status.ACCEPTED)
        response = self.post_dispute(
            self.officer, order,
            description="Buyer stopped responding after dispatch.",
        )
        self.assertEqual(response.status_code, 302)

    def test_pending_order_rejected(self):
        order = self.make_order(Order.Status.PENDING)
        response = self.post_dispute(self.buyer, order)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(order.disputes.count(), 0)

    def test_cancelled_order_rejected(self):
        order = self.make_order(Order.Status.ACCEPTED)
        order.cancel(self.buyer, "Buyer backed out.")
        response = self.post_dispute(self.buyer, order)
        self.assertEqual(response.status_code, 403)

    def test_second_open_dispute_rejected(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.post_dispute(self.buyer, order)
        response = self.post_dispute(
            self.farmer_user, order,
            description="Farmer-side complaint about the same deal.",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(order.disputes.count(), 1)

    def test_too_short_description_rejected(self):
        order = self.make_order(Order.Status.ACCEPTED)
        response = self.post_dispute(
            self.buyer, order, description="bad"
        )
        # No dispute row is written; we land back on the order page.
        self.assertEqual(response.status_code, 302)
        self.assertEqual(order.disputes.count(), 0)

    def test_raising_notifies_the_other_side(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.post_dispute(self.buyer, order)
        recipients = set(
            Notification.objects.values_list("recipient_id", flat=True)
        )
        self.assertEqual(
            recipients,
            {self.farmer_user.pk, self.officer.pk},
        )

    def test_order_detail_offers_the_form(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[order.pk])
        )
        self.assertContains(
            response, reverse("disputes:create", args=[order.pk])
        )

    def test_order_detail_hides_form_for_pending_orders(self):
        order = self.make_order(Order.Status.PENDING)
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[order.pk])
        )
        self.assertNotContains(
            response, reverse("disputes:create", args=[order.pk])
        )

    def test_order_detail_hides_form_when_open_dispute_exists(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.post_dispute(self.buyer, order)
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[order.pk])
        )
        self.assertNotContains(
            response, reverse("disputes:create", args=[order.pk])
        )
        self.assertContains(response, "Grade A maize arrived with stones")


# ---------------------------------------------------------------------
# Resolving and withdrawing
# ---------------------------------------------------------------------
class DisputeDecisionTests(DisputesFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.make_order(Order.Status.ACCEPTED)
        cls.dispute = Dispute.objects.create(
            order=cls.order,
            raised_by=cls.buyer,
            category=Dispute.Category.QUANTITY,
            description="Dispatch note says 95 kg against 100 kg ordered.",
        )

    def test_officer_of_the_cooperative_resolves(self):
        self.client.force_login(self.officer)
        response = self.client.post(
            reverse("disputes:resolve", args=[self.dispute.pk]),
            {"resolution": "Re-weighed at the weighbridge: 100 kg."},
        )
        self.assertEqual(response.status_code, 302)
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.RESOLVED)
        self.assertEqual(self.dispute.resolved_by, self.officer)

    def test_admin_resolves(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("disputes:resolve", args=[self.dispute.pk]),
            {"resolution": "Admin decision: refund 5,000 UGX to buyer."},
        )
        self.assertEqual(response.status_code, 302)
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.RESOLVED)

    def test_officer_of_another_cooperative_gets_404(self):
        # Unrelated to this dispute, so its existence is not revealed.
        self.client.force_login(self.other_officer)
        response = self.client.post(
            reverse("disputes:resolve", args=[self.dispute.pk]),
            {"resolution": "Not my cooperative, but here is a decision."},
        )
        self.assertEqual(response.status_code, 404)
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.OPEN)

    def test_buyer_cannot_resolve(self):
        self.client.force_login(self.buyer)
        response = self.client.post(
            reverse("disputes:resolve", args=[self.dispute.pk]),
            {"resolution": "I declare myself the winner."},
        )
        self.assertEqual(response.status_code, 403)
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.OPEN)

    def test_stranger_gets_404_on_resolve(self):
        self.client.force_login(self.stranger)
        response = self.client.post(
            reverse("disputes:resolve", args=[self.dispute.pk]),
            {"resolution": "Random stranger tries to decide this."},
        )
        self.assertEqual(response.status_code, 404)

    def test_empty_resolution_rejected(self):
        self.client.force_login(self.officer)
        response = self.client.post(
            reverse("disputes:resolve", args=[self.dispute.pk]),
            {"resolution": "no"},
        )
        self.assertEqual(response.status_code, 302)
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.OPEN)

    def test_resolving_twice_reports_an_error(self):
        self.client.force_login(self.officer)
        url = reverse("disputes:resolve", args=[self.dispute.pk])
        self.client.post(
            url, {"resolution": "First decision, recorded properly."}
        )
        response = self.client.post(
            url, {"resolution": "Second decision should not apply."},
            follow=True,
        )
        messages = [m.message for m in response.context["messages"]]
        self.assertIn(
            "Only an open dispute can be resolved.", messages
        )
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.resolution,
                         "First decision, recorded properly.")

    def test_resolution_notifies_both_parties(self):
        self.client.force_login(self.officer)
        self.client.post(
            reverse("disputes:resolve", args=[self.dispute.pk]),
            {"resolution": "Re-weighed at the weighbridge: 100 kg."},
        )
        recipients = set(
            Notification.objects.values_list("recipient_id", flat=True)
        )
        self.assertIn(self.buyer.pk, recipients)
        self.assertIn(self.farmer_user.pk, recipients)
        self.assertNotIn(self.officer.pk, recipients)

    def test_raiser_withdraws(self):
        self.client.force_login(self.buyer)
        response = self.client.post(
            reverse("disputes:withdraw", args=[self.dispute.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.WITHDRAWN)

    def test_officer_cannot_withdraw(self):
        self.client.force_login(self.officer)
        response = self.client.post(
            reverse("disputes:withdraw", args=[self.dispute.pk])
        )
        self.assertEqual(response.status_code, 403)
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.OPEN)

    def test_withdraw_twice_reports_an_error(self):
        self.client.force_login(self.buyer)
        url = reverse("disputes:withdraw", args=[self.dispute.pk])
        self.client.post(url)
        response = self.client.post(url, follow=True)
        messages = [m.message for m in response.context["messages"]]
        self.assertIn("Only an open dispute can be withdrawn.", messages)

    def test_get_requests_do_not_change_state(self):
        self.client.force_login(self.officer)
        self.client.get(
            reverse("disputes:resolve", args=[self.dispute.pk])
        )
        self.dispute.refresh_from_db()
        self.assertEqual(self.dispute.status, Dispute.Status.OPEN)


# ---------------------------------------------------------------------
# Officer / admin queue
# ---------------------------------------------------------------------
class DisputeListTests(DisputesFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.make_order(Order.Status.ACCEPTED)
        cls.mine = Dispute.objects.create(
            order=cls.order, raised_by=cls.buyer,
            description="My cooperative's dispute on an accepted order.",
        )
        # A dispute on another cooperative's order (admin sees it).
        other_listing = ProduceListing.objects.create(
            farmer=cls.farmer,
            cooperative=cls.other_coop,
            commodity=cls.maize,
            unit=cls.unit,
            quantity_available=Decimal("50"),
            price_per_unit=Decimal("1100"),
            quality_grade=ProduceListing.Grade.B,
            harvest_date=TODAY - timedelta(days=2),
            available_until=TODAY + timedelta(days=20),
            status=ProduceListing.Status.APPROVED,
            description="Another cooperative's maize lot.",
        )
        other_order = Order.objects.create(
            buyer=cls.stranger,
            listing=other_listing,
            quantity=Decimal("10"),
            unit_price=other_listing.price_per_unit,
        )
        other_order.accept(cls.other_officer)
        cls.theirs = Dispute.objects.create(
            order=other_order, raised_by=cls.stranger,
            description="A dispute belonging to the other cooperative.",
        )

    def test_farmer_role_denied(self):
        self.client.force_login(self.farmer_user)
        response = self.client.get(reverse("disputes:list"))
        self.assertEqual(response.status_code, 403)

    def test_buyer_role_denied(self):
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("disputes:list"))
        self.assertEqual(response.status_code, 403)

    def test_officer_sees_only_own_cooperative(self):
        self.client.force_login(self.officer)
        response = self.client.get(reverse("disputes:list"))
        disputes = list(response.context["page_obj"].object_list)
        self.assertEqual(disputes, [self.mine])

    def test_other_officer_sees_theirs(self):
        self.client.force_login(self.other_officer)
        response = self.client.get(reverse("disputes:list"))
        disputes = list(response.context["page_obj"].object_list)
        self.assertEqual(disputes, [self.theirs])

    def test_admin_sees_everything(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("disputes:list"))
        self.assertEqual(
            response.context["page_obj"].paginator.count, 2
        )

    def test_status_filter(self):
        self.mine.resolve(self.officer, "Reweighed and confirmed.")
        self.client.force_login(self.officer)
        open_page = self.client.get(
            reverse("disputes:list"), {"status": "OPEN"}
        )
        self.assertEqual(open_page.context["page_obj"].paginator.count, 0)
        resolved_page = self.client.get(
            reverse("disputes:list"), {"status": "RESOLVED"}
        )
        self.assertEqual(resolved_page.context["page_obj"].paginator.count, 1)

    def test_unknown_status_falls_back_to_open(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("disputes:list"), {"status": "WHATEVER"}
        )
        self.assertEqual(response.context["status"], "OPEN")

    def test_status_row_counts_are_scoped(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("disputes:list"))
        rows = dict(
            (value, count) for value, _label, count
            in response.context["status_rows"]
        )
        self.assertEqual(rows["OPEN"], 2)

    def test_resolve_action_links_to_the_order(self):
        self.client.force_login(self.officer)
        response = self.client.get(reverse("disputes:list"))
        self.assertContains(
            response, reverse("orders:detail", args=[self.order.pk])
        )


# ---------------------------------------------------------------------
# Dashboard integration + seed
# ---------------------------------------------------------------------
class DisputeDashboardTests(DisputesFixtureMixin, TestCase):

    def test_buyer_dashboard_counts_open_disputes(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.client.force_login(self.buyer)
        response = self.client.get(reverse("accounts:buyer_dashboard"))
        self.assertEqual(response.context["dispute_count"], 0)
        Dispute.objects.create(
            order=order, raised_by=self.buyer,
            description="Counted on the buyer dashboard.",
        )
        response = self.client.get(reverse("accounts:buyer_dashboard"))
        self.assertEqual(response.context["dispute_count"], 1)

    def test_admin_dashboard_counts_open_disputes(self):
        order = self.make_order(Order.Status.ACCEPTED)
        self.client.force_login(self.admin)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.context["open_dispute_count"], 0)
        Dispute.objects.create(
            order=order, raised_by=self.buyer,
            description="Counted on the admin dashboard.",
        )
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.context["open_dispute_count"], 1)


class SeedDisputeTests(TestCase):

    def test_seed_creates_one_resolved_dispute(self):
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Dispute.objects.count(), 1)
        dispute = Dispute.objects.get()
        self.assertEqual(dispute.status, Dispute.Status.RESOLVED)
        self.assertEqual(dispute.order.order_number, "DEMO-ORD-001")
        self.assertEqual(dispute.category, Dispute.Category.QUANTITY)
        self.assertIsNotNone(dispute.resolved_by)
        self.assertTrue(dispute.resolution)

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Dispute.objects.count(), 1)

    def test_seed_clear_removes_disputes(self):
        call_command("seed_demo", stdout=StringIO())
        call_command("seed_demo", "--clear", stdout=StringIO())
        # Cascade with the demo orders, then re-seeded fresh.
        self.assertEqual(Dispute.objects.count(), 1)

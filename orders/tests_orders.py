"""Tests for Modules 8-10: orders, payments and delivery.

Covers the full trade lifecycle (place → accept/decline → pay →
dispatch → receive → complete), stock commitment and restoration,
server-side role enforcement for every action, money validation, and
the demo seed data.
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
from orders.models import Delivery, Order, Payment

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


class OrdersFixtureMixin:
    """Two farmers with listings, their officers, two buyers, an admin."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.unit_bunch = Unit.objects.create(name="Bunch", symbol="bunch")
        cls.maize = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
        )
        cls.beans = Commodity.objects.create(
            name="Beans", category="LEGUMES", default_unit=cls.unit,
        )

        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-ORD-1",
            district="Mukono",
            sub_county="Kajjansi",
        )
        cls.coop2 = Cooperative.objects.create(
            name="Kayunga Maize Group",
            registration_number="REG-ORD-2",
            district="Kayunga",
        )

        # Farmer 1 (Mukono / coop) with a live maize listing.
        cls.farmer1_user = make_user("ord_farmer1", first_name="Grace",
                                     last_name="Nakato")
        cls.farmer1 = Farmer.objects.create(
            user=cls.farmer1_user, district="Mukono", sub_county="Kajjansi",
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
            harvest_date=TODAY - timedelta(days=3),
            available_until=TODAY + timedelta(days=30),
            status=ProduceListing.Status.APPROVED,
            description="Sun-dried maize grain from Kajjansi, well sorted.",
        )

        # Farmer 2 (Kayunga / coop2) with a live beans listing.
        cls.farmer2_user = make_user("ord_farmer2")
        cls.farmer2 = Farmer.objects.create(
            user=cls.farmer2_user, district="Kayunga",
            sub_county="Kayunga Town Council",
        )
        CooperativeMembership.objects.create(
            farmer=cls.farmer2, cooperative=cls.coop2,
            status=CooperativeMembership.Status.ACTIVE,
        )
        cls.listing2 = ProduceListing.objects.create(
            farmer=cls.farmer2,
            cooperative=cls.coop2,
            commodity=cls.beans,
            unit=cls.unit,
            quantity_available=Decimal("300"),
            price_per_unit=Decimal("5200"),
            quality_grade=ProduceListing.Grade.B,
            harvest_date=TODAY - timedelta(days=4),
            available_until=TODAY + timedelta(days=25),
            status=ProduceListing.Status.APPROVED,
            description="Rosecoco beans, hand-picked.",
        )

        cls.officer1 = make_user("ord_officer1", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer1, cooperative=cls.coop,
            title="Cooperative Officer",
        )
        cls.officer2 = make_user("ord_officer2", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer2, cooperative=cls.coop2,
        )

        cls.buyer1 = make_user("ord_buyer1", role=User.Role.BUYER,
                               first_name="Ronald", last_name="Ssemakula")
        cls.buyer2 = make_user("ord_buyer2", role=User.Role.BUYER)
        cls.admin = make_user("ord_admin", role=User.Role.ADMIN)

    @classmethod
    def make_order(cls, quantity="100", listing=None, buyer=None, **overrides):
        listing = listing or cls.listing
        buyer = buyer or cls.buyer1
        defaults = {
            "buyer": buyer,
            "listing": listing,
            "quantity": Decimal(quantity),
            "unit_price": listing.price_per_unit,
        }
        defaults.update(overrides)
        return Order.objects.create(**defaults)

    # Convenience: a full trade up to a given point.
    @classmethod
    def accepted_order(cls, **kwargs):
        order = cls.make_order(**kwargs)
        order.accept(cls.officer1)
        return order

    @classmethod
    def full_flow_order(cls):
        """Accepted + paid + dispatched + received (ready to complete)."""
        order = cls.accepted_order()
        payment = Payment.objects.create(
            order=order,
            amount=order.total_ugx,
            method=Payment.Method.MOBILE_MONEY,
            reference="TEST-MMO-1",
            recorded_by=cls.buyer1,
        )
        payment.confirm(cls.officer1)
        order.delivery.dispatch(cls.officer1, "Transport arranged.")
        order.delivery.receive(cls.buyer1)
        return order


# ---------------------------------------------------------------------
# Placing an order
# ---------------------------------------------------------------------
class OrderCreateTests(OrdersFixtureMixin, TestCase):

    def post_order(self, listing=None, quantity="100", **extra):
        data = {"quantity": quantity, "notes": ""}
        data.update(extra)
        return self.client.post(
            reverse("orders:create", args=[(listing or self.listing).pk]),
            data,
        )

    def test_anonymous_redirected_to_login(self):
        response = self.post_order()
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_farmer_cannot_order(self):
        self.client.force_login(self.farmer1_user)
        response = self.post_order()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Order.objects.count(), 0)

    def test_officer_cannot_order(self):
        self.client.force_login(self.officer1)
        response = self.post_order()
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Order.objects.count(), 0)

    def test_buyer_places_order_with_frozen_price(self):
        self.client.force_login(self.buyer1)
        response = self.post_order(quantity="150", notes="Collect Monday.")
        self.assertEqual(response.status_code, 302)
        order = Order.objects.get()
        self.assertEqual(order.buyer, self.buyer1)
        self.assertEqual(order.listing, self.listing)
        self.assertEqual(order.quantity, Decimal("150"))
        self.assertEqual(order.unit_price, Decimal("1200"))
        self.assertEqual(order.total_ugx, Decimal("180000"))
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertTrue(order.order_number.startswith("FT-"))

    def test_order_price_is_frozen_against_later_edits(self):
        self.client.force_login(self.buyer1)
        self.post_order(quantity="100")
        # Farmer raises the listing price after the order was placed.
        self.listing.price_per_unit = Decimal("1500")
        self.listing.save(update_fields=["price_per_unit"])
        order = Order.objects.get()
        self.assertEqual(order.unit_price, Decimal("1200"))
        self.assertEqual(order.total_ugx, Decimal("120000"))

    def test_quantity_above_stock_rejected(self):
        self.client.force_login(self.buyer1)
        response = self.post_order(quantity="600")
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["order_form"], "quantity",
            "Only 500 kg are available on this listing.",
        )
        self.assertEqual(Order.objects.count(), 0)

    def test_zero_quantity_rejected(self):
        self.client.force_login(self.buyer1)
        response = self.post_order(quantity="0")
        self.assertFormError(
            response.context["order_form"], "quantity",
            "Quantity must be greater than zero.",
        )
        self.assertEqual(Order.objects.count(), 0)

    def test_exact_stock_quantity_allowed(self):
        self.client.force_login(self.buyer1)
        response = self.post_order(quantity="500")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 1)

    def test_pending_listing_cannot_be_ordered(self):
        self.listing.status = ProduceListing.Status.PENDING
        self.listing.save(update_fields=["status"])
        self.client.force_login(self.buyer1)
        response = self.post_order()
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 0)

    def test_expired_listing_cannot_be_ordered(self):
        self.listing.available_until = TODAY - timedelta(days=1)
        self.listing.save(update_fields=["available_until"])
        self.client.force_login(self.buyer1)
        self.post_order()
        self.assertEqual(Order.objects.count(), 0)

    def test_buyer_cannot_order_own_listing(self):
        # A buyer-role user who somehow owns the listing.
        buyer_farmer_user = make_user("ord_own_farmer", role=User.Role.BUYER)
        farmer = Farmer.objects.create(
            user=buyer_farmer_user, district="Mukono",
            sub_county="Kajjansi",
        )
        listing = ProduceListing.objects.create(
            farmer=farmer, cooperative=self.coop, commodity=self.maize,
            unit=self.unit, quantity_available=Decimal("100"),
            price_per_unit=Decimal("1000"),
            harvest_date=TODAY - timedelta(days=2),
            available_until=TODAY + timedelta(days=10),
            status=ProduceListing.Status.APPROVED,
        )
        self.client.force_login(buyer_farmer_user)
        response = self.post_order(listing=listing)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Order.objects.count(), 0)

    def test_get_renders_listing_not_order(self):
        self.client.force_login(self.buyer1)
        response = self.client.get(reverse("orders:create", args=[self.listing.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertIn(f"/marketplace/listing/{self.listing.pk}/", response.url)


# ---------------------------------------------------------------------
# Order list (role-branched visibility)
# ---------------------------------------------------------------------
class OrderListTests(OrdersFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order1 = cls.make_order(buyer=cls.buyer1, listing=cls.listing)
        cls.order2 = cls.make_order(
            buyer=cls.buyer2, listing=cls.listing2, quantity="50"
        )
        cls.order3 = cls.make_order(
            buyer=cls.buyer2, listing=cls.listing, quantity="20",
            status=Order.Status.DECLINED,
        )

    def test_anonymous_redirected(self):
        response = self.client.get(reverse("orders:list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_buyer_sees_only_own_orders(self):
        self.client.force_login(self.buyer1)
        response = self.client.get(reverse("orders:list"))
        orders = list(response.context["page_obj"].object_list)
        self.assertEqual(orders, [self.order1])

    def test_farmer_sees_orders_on_own_listings(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(reverse("orders:list"))
        numbers = {o.pk for o in response.context["page_obj"].object_list}
        self.assertEqual(numbers, {self.order1.pk, self.order3.pk})

    def test_officer_sees_cooperative_orders(self):
        self.client.force_login(self.officer1)
        response = self.client.get(reverse("orders:list"))
        numbers = {o.pk for o in response.context["page_obj"].object_list}
        self.assertEqual(numbers, {self.order1.pk, self.order3.pk})

    def test_other_officer_sees_nothing(self):
        self.client.force_login(self.officer2)
        response = self.client.get(reverse("orders:list"))
        self.assertEqual(response.context["page_obj"].paginator.count, 1)
        # The one visible order is against coop2's own listing.
        self.assertEqual(
            response.context["page_obj"].object_list[0], self.order2
        )

    def test_admin_sees_all_orders(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("orders:list"))
        self.assertEqual(response.context["page_obj"].paginator.count, 3)

    def test_status_filter(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("orders:list"), {"status": "DECLINED"}
        )
        orders = list(response.context["page_obj"].object_list)
        self.assertEqual(orders, [self.order3])
        self.assertEqual(response.context["active_status"], "DECLINED")

    def test_status_counts_include_all_states(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("orders:list"))
        counts = response.context["counts"]
        self.assertEqual(counts["all"], 3)
        self.assertEqual(counts[Order.Status.PENDING], 2)
        self.assertEqual(counts[Order.Status.DECLINED], 1)

    def test_invalid_status_filter_ignored(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("orders:list"), {"status": "BOGUS"}
        )
        self.assertEqual(response.context["active_status"], "")
        self.assertEqual(response.context["page_obj"].paginator.count, 3)


# ---------------------------------------------------------------------
# Order detail visibility
# ---------------------------------------------------------------------
class OrderDetailTests(OrdersFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.make_order(buyer=cls.buyer1, listing=cls.listing)

    def test_buyer_sees_own_order(self):
        self.client.force_login(self.buyer1)
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.order.order_number)

    def test_seller_farmer_sees_order(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertEqual(response.status_code, 200)

    def test_cooperative_officer_sees_order(self):
        self.client.force_login(self.officer1)
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertEqual(response.status_code, 200)

    def test_stranger_farmer_gets_404(self):
        self.client.force_login(self.farmer2_user)
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_coop_officer_gets_404(self):
        self.client.force_login(self.officer2)
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_buyer_gets_404(self):
        self.client.force_login(self.buyer2)
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertEqual(response.status_code, 404)

    def test_anonymous_redirected(self):
        response = self.client.get(reverse("orders:detail", args=[self.order.pk]))
        self.assertEqual(response.status_code, 302)

    def test_listing_page_shows_order_form_to_buyer(self):
        self.client.force_login(self.buyer1)
        response = self.client.get(
            reverse("marketplace:detail", args=[self.listing.pk])
        )
        self.assertIsNotNone(response.context.get("order_form"))
        self.assertContains(response, "Place an order")

    def test_listing_page_hides_order_form_from_owner(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(
            reverse("marketplace:detail", args=[self.listing.pk])
        )
        self.assertIsNone(response.context.get("order_form"))

    def test_listing_page_prompts_anonymous_visitors(self):
        response = self.client.get(
            reverse("marketplace:detail", args=[self.listing.pk])
        )
        self.assertTrue(response.context.get("order_prompt"))


# ---------------------------------------------------------------------
# Accept / decline
# ---------------------------------------------------------------------
class AcceptDeclineTests(OrdersFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.make_order(buyer=cls.buyer1, listing=cls.listing,
                                   quantity="100")

    def decide(self, user, action, order=None, notes=""):
        self.client.force_login(user)
        return self.client.post(
            reverse("orders:decide", args=[(order or self.order).pk, action]),
            {"notes": notes},
            follow=True,
        )

    def messages_of(self, response):
        return [m.message for m in response.context["messages"]]

    def test_officer_accepts_and_stock_is_committed(self):
        response = self.decide(self.officer1, "accept")
        self.order.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)
        self.assertEqual(self.order.decided_by, self.officer1)
        self.assertIsNotNone(self.order.decided_at)
        self.assertEqual(self.listing.quantity_available, Decimal("400"))
        delivery = Delivery.objects.get(order=self.order)
        self.assertEqual(delivery.status, Delivery.Status.AWAITING)

    def test_farmer_owner_can_accept(self):
        response = self.decide(self.farmer1_user, "accept")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)
        self.assertEqual(self.order.decided_by, self.farmer1_user)

    def test_admin_can_accept(self):
        response = self.decide(self.admin, "accept")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)

    def test_buyer_cannot_accept(self):
        response = self.decide(self.buyer1, "accept")
        self.assertEqual(response.status_code, 403)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)

    def test_stranger_farmer_gets_404_on_decide(self):
        response = self.decide(self.farmer2_user, "accept")
        self.assertEqual(response.status_code, 404)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)

    def test_other_coop_officer_gets_404_on_decide(self):
        response = self.decide(self.officer2, "accept")
        self.assertEqual(response.status_code, 404)

    def test_cannot_accept_twice(self):
        self.decide(self.officer1, "accept")
        response = self.decide(self.officer1, "accept")
        self.assertIn(
            "Only awaiting orders can be accepted.", self.messages_of(response)
        )
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity_available, Decimal("400"))

    def test_accept_rejected_when_stock_insufficient(self):
        # Another buyer already took most of the stock.
        self.listing.quantity_available = Decimal("60")
        self.listing.save(update_fields=["quantity_available"])
        response = self.decide(self.officer1, "accept")
        self.assertIn("Only 60 kg remain", self.messages_of(response)[0])
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)

    def test_accept_rejected_when_listing_withdrawn(self):
        self.listing.withdraw()
        response = self.decide(self.officer1, "accept")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)
        self.assertEqual(Delivery.objects.count(), 0)

    def test_accept_depleting_stock_marks_listing_sold(self):
        order = self.make_order(quantity="500")
        self.decide(self.officer1, "accept", order=order)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity_available, Decimal("0"))
        self.assertEqual(self.listing.status, ProduceListing.Status.SOLD)

    def test_decline_leaves_stock_untouched(self):
        response = self.decide(
            self.officer1, "decline", notes="Grade photos missing."
        )
        self.order.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.DECLINED)
        self.assertEqual(self.order.decision_notes, "Grade photos missing.")
        self.assertEqual(self.listing.quantity_available, Decimal("500"))
        self.assertEqual(Delivery.objects.count(), 0)

    def test_decline_requires_post(self):
        self.client.force_login(self.officer1)
        response = self.client.get(
            reverse("orders:decide", args=[self.order.pk, "decline"])
        )
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)


# ---------------------------------------------------------------------
# Cancellation and stock restoration
# ---------------------------------------------------------------------
class CancelTests(OrdersFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.make_order(buyer=cls.buyer1, listing=cls.listing,
                                   quantity="100")

    def post(self, user, action, order=None, notes=""):
        self.client.force_login(user)
        return self.client.post(
            reverse("orders:decide", args=[(order or self.order).pk, action]),
            {"notes": notes},
            follow=True,
        )

    def messages_of(self, response):
        return [m.message for m in response.context["messages"]]

    def test_buyer_cancels_pending_order(self):
        response = self.post(self.buyer1, "cancel", notes="Found closer.")
        self.order.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        self.assertEqual(self.order.decision_notes, "Found closer.")
        # Stock was never committed for a pending order.
        self.assertEqual(self.listing.quantity_available, Decimal("500"))

    def test_buyer_cannot_cancel_accepted_order(self):
        self.order.accept(self.officer1)
        response = self.post(self.buyer1, "cancel")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)
        self.assertIn("awaiting the seller's decision", self.messages_of(response)[0])

    def test_seller_cancels_accepted_order_and_stock_returns(self):
        self.order.accept(self.officer1)
        self.post(self.farmer1_user, "cancel", notes="Crop damaged.")
        self.order.refresh_from_db()
        self.listing.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.CANCELLED)
        self.assertEqual(self.listing.quantity_available, Decimal("500"))

    def test_cancel_depleted_order_unsells_listing(self):
        order = self.make_order(quantity="500")
        order.accept(self.officer1)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, ProduceListing.Status.SOLD)
        self.post(self.farmer1_user, "cancel", order=order)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.quantity_available, Decimal("500"))
        self.assertEqual(self.listing.status, ProduceListing.Status.APPROVED)

    def test_cancel_expired_sold_listing_marks_expired(self):
        order = self.make_order(quantity="500")
        order.accept(self.officer1)
        # Listing expires between acceptance and cancellation.
        self.listing.available_until = TODAY - timedelta(days=1)
        self.listing.save(update_fields=["available_until"])
        self.post(self.farmer1_user, "cancel", order=order)
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.status, ProduceListing.Status.EXPIRED)
        self.assertEqual(self.listing.quantity_available, Decimal("500"))

    def test_completed_order_cannot_be_cancelled(self):
        order = self.full_flow_order()
        order.complete(self.officer1)
        response = self.post(self.farmer1_user, "cancel", order=order)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.COMPLETED)
        self.assertIn("Only awaiting or accepted orders", self.messages_of(response)[0])

    def test_stranger_cannot_cancel(self):
        response = self.post(self.farmer2_user, "cancel")
        self.assertEqual(response.status_code, 404)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PENDING)


# ---------------------------------------------------------------------
# Payments
# ---------------------------------------------------------------------
class PaymentTests(OrdersFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.accepted_order(quantity="100")  # total 120,000

    def pay(self, amount, method=Payment.Method.MOBILE_MONEY, reference=""):
        self.client.force_login(self.buyer1)
        return self.client.post(
            reverse("orders:payment_create", args=[self.order.pk]),
            {"amount": amount, "method": method, "reference": reference},
        )

    def messages_of(self, response):
        return [m.message for m in response.context["messages"]]

    def test_buyer_records_payment(self):
        response = self.pay("120000", reference="MMO-789")
        self.assertEqual(response.status_code, 302)
        payment = Payment.objects.get()
        self.assertEqual(payment.amount, Decimal("120000"))
        self.assertEqual(payment.method, Payment.Method.MOBILE_MONEY)
        self.assertEqual(payment.reference, "MMO-789")
        self.assertEqual(payment.recorded_by, self.buyer1)
        self.assertEqual(payment.status, Payment.Status.PENDING)
        self.order.refresh_from_db()
        # Pending payments never count towards the total.
        self.assertEqual(self.order.amount_paid, Decimal("0"))

    def test_partial_payment_allowed(self):
        self.pay("60000")
        payment = Payment.objects.get()
        self.assertEqual(payment.amount, Decimal("60000"))
        payment.confirm(self.officer1)
        self.order.refresh_from_db()
        self.assertEqual(self.order.amount_paid, Decimal("60000"))
        self.assertEqual(self.order.balance_due, Decimal("60000"))

    def test_overpayment_rejected(self):
        response = self.pay("150000")
        self.assertEqual(response.status_code, 200)
        self.assertFormError(
            response.context["payment_form"], "amount",
            "Amount exceeds the outstanding balance of 120,000 UGX.",
        )
        self.assertEqual(Payment.objects.count(), 0)

    def test_zero_amount_rejected(self):
        response = self.pay("0")
        self.assertFormError(
            response.context["payment_form"], "amount",
            "Amount must be greater than zero.",
        )
        self.assertEqual(Payment.objects.count(), 0)

    def test_payment_only_on_accepted_order(self):
        order = self.make_order()  # still pending
        self.client.force_login(self.buyer1)
        response = self.client.post(
            reverse("orders:payment_create", args=[order.pk]),
            {"amount": "1000", "method": Payment.Method.CASH},
            follow=True,
        )
        self.assertIn(
            "Payments can only be recorded for accepted orders.",
            self.messages_of(response),
        )
        self.assertEqual(Payment.objects.count(), 0)

    def test_buyer_cannot_pay_someone_elses_order(self):
        other_order = self.make_order(
            buyer=self.buyer2, listing=self.listing2, quantity="50"
        )
        self.client.force_login(self.buyer1)
        response = self.client.post(
            reverse("orders:payment_create", args=[other_order.pk]),
            {"amount": "1000", "method": Payment.Method.CASH},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Payment.objects.count(), 0)

    def test_officer_confirms_payment(self):
        self.pay("120000")
        payment = Payment.objects.get()
        self.client.force_login(self.officer1)
        response = self.client.post(
            reverse("orders:payment_decide", args=[payment.pk, "confirm"]),
            {"notes": "Checked."},
            follow=True,
        )
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.CONFIRMED)
        self.assertEqual(payment.decided_by, self.officer1)
        self.assertEqual(self.order.amount_paid, Decimal("120000"))
        self.assertTrue(self.order.is_fully_paid)

    def test_farmer_confirms_payment(self):
        self.pay("120000")
        payment = Payment.objects.get()
        self.client.force_login(self.farmer1_user)
        self.client.post(
            reverse("orders:payment_decide", args=[payment.pk, "confirm"]),
            {"notes": ""},
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.CONFIRMED)

    def test_buyer_cannot_confirm_payment(self):
        self.pay("120000")
        payment = Payment.objects.get()
        self.client.force_login(self.buyer1)
        response = self.client.post(
            reverse("orders:payment_decide", args=[payment.pk, "confirm"]),
            {"notes": ""},
        )
        self.assertEqual(response.status_code, 403)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)

    def test_stranger_officer_gets_404_on_payment(self):
        self.pay("120000")
        payment = Payment.objects.get()
        self.client.force_login(self.officer2)
        response = self.client.post(
            reverse("orders:payment_decide", args=[payment.pk, "confirm"]),
            {"notes": ""},
        )
        self.assertEqual(response.status_code, 404)

    def test_rejected_payment_does_not_count(self):
        self.pay("120000")
        payment = Payment.objects.get()
        self.client.force_login(self.officer1)
        self.client.post(
            reverse("orders:payment_decide", args=[payment.pk, "reject"]),
            {"notes": "Receipt number invalid."},
        )
        payment.refresh_from_db()
        self.order.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.REJECTED)
        self.assertEqual(payment.decision_notes, "Receipt number invalid.")
        self.assertEqual(self.order.amount_paid, Decimal("0"))
        self.assertEqual(self.order.balance_due, Decimal("120000"))

    def test_payment_cannot_be_decided_twice(self):
        self.pay("120000")
        payment = Payment.objects.get()
        self.client.force_login(self.officer1)
        url = reverse("orders:payment_decide", args=[payment.pk, "confirm"])
        self.client.post(url, {"notes": ""})
        response = self.client.post(url, {"notes": ""}, follow=True)
        self.assertIn(
            "Only awaiting payments can be confirmed.",
            self.messages_of(response),
        )
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.CONFIRMED)

    def test_rejected_payment_frees_balance_for_new_payment(self):
        self.pay("120000")
        payment = Payment.objects.get()
        self.client.force_login(self.officer1)
        self.client.post(
            reverse("orders:payment_decide", args=[payment.pk, "reject"]),
            {"notes": "Wrong amount."},
        )
        self.pay("120000", reference="MMO-999")
        self.assertEqual(Payment.objects.count(), 2)

    def test_payment_get_redirects_to_detail(self):
        payment = Payment.objects.create(
            order=self.order, amount=Decimal("1000"),
            method=Payment.Method.CASH, recorded_by=self.buyer1,
        )
        self.client.force_login(self.officer1)
        response = self.client.get(
            reverse("orders:payment_decide", args=[payment.pk, "confirm"])
        )
        self.assertEqual(response.status_code, 302)
        payment.refresh_from_db()
        self.assertEqual(payment.status, Payment.Status.PENDING)


# ---------------------------------------------------------------------
# Delivery
# ---------------------------------------------------------------------
class DeliveryTests(OrdersFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.accepted_order(quantity="100")
        cls.delivery = cls.order.delivery

    def post_delivery(self, user, action, notes=""):
        self.client.force_login(user)
        return self.client.post(
            reverse("orders:delivery", args=[self.order.pk, action]),
            {"notes": notes},
            follow=True,
        )

    def messages_of(self, response):
        return [m.message for m in response.context["messages"]]

    def test_delivery_created_on_acceptance(self):
        self.assertEqual(self.delivery.status, Delivery.Status.AWAITING)

    def test_farmer_dispatches_with_notes(self):
        response = self.post_delivery(
            self.farmer1_user, "dispatch", notes="Picked up at 8am."
        )
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, Delivery.Status.DISPATCHED)
        self.assertEqual(self.delivery.dispatched_by, self.farmer1_user)
        self.assertEqual(self.delivery.notes, "Picked up at 8am.")
        self.assertIsNotNone(self.delivery.dispatched_at)

    def test_officer_dispatches(self):
        self.post_delivery(self.officer1, "dispatch")
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, Delivery.Status.DISPATCHED)

    def test_buyer_cannot_dispatch(self):
        response = self.post_delivery(self.buyer1, "dispatch")
        self.assertEqual(response.status_code, 403)
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, Delivery.Status.AWAITING)

    def test_receive_before_dispatch_rejected(self):
        response = self.post_delivery(self.buyer1, "receive")
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, Delivery.Status.AWAITING)
        self.assertIn(
            "Only dispatched deliveries can be received.",
            self.messages_of(response),
        )

    def test_buyer_confirms_receipt(self):
        self.delivery.dispatch(self.officer1)
        response = self.post_delivery(self.buyer1, "receive")
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, Delivery.Status.RECEIVED)
        self.assertEqual(self.delivery.received_by, self.buyer1)
        self.assertIsNotNone(self.delivery.received_at)

    def test_officer_cannot_confirm_receipt(self):
        self.delivery.dispatch(self.officer1)
        response = self.post_delivery(self.officer1, "receive")
        self.assertEqual(response.status_code, 403)
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, Delivery.Status.DISPATCHED)

    def test_admin_can_confirm_receipt(self):
        self.delivery.dispatch(self.officer1)
        self.post_delivery(self.admin, "receive")
        self.delivery.refresh_from_db()
        self.assertEqual(self.delivery.status, Delivery.Status.RECEIVED)

    def test_dispatch_on_pending_order_has_no_delivery(self):
        order = self.make_order(quantity="10")
        self.client.force_login(self.farmer1_user)
        response = self.client.post(
            reverse("orders:delivery", args=[order.pk, "dispatch"]),
            {"notes": ""},
            follow=True,
        )
        self.assertIn("no delivery record", self.messages_of(response)[0])


# ---------------------------------------------------------------------
# Completion
# ---------------------------------------------------------------------
class CompleteTests(OrdersFixtureMixin, TestCase):

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.order = cls.accepted_order(quantity="100")  # 120,000 UGX

    def post_complete(self, user, order=None):
        self.client.force_login(user)
        return self.client.post(
            reverse("orders:complete", args=[(order or self.order).pk]),
            {},
            follow=True,
        )

    def messages_of(self, response):
        return [m.message for m in response.context["messages"]]

    def test_complete_requires_full_payment(self):
        # Delivery received but nothing paid.
        self.order.delivery.dispatch(self.officer1)
        self.order.delivery.receive(self.buyer1)
        response = self.post_complete(self.officer1)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)
        self.assertIn("Payment has not been confirmed", self.messages_of(response)[0])

    def test_complete_requires_received_delivery(self):
        payment = Payment.objects.create(
            order=self.order, amount=self.order.total_ugx,
            method=Payment.Method.CASH, recorded_by=self.buyer1,
        )
        payment.confirm(self.officer1)
        response = self.post_complete(self.officer1)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)
        self.assertIn(
            "Delivery has not been confirmed as received",
            self.messages_of(response)[0],
        )

    def test_full_flow_completes_order(self):
        self.order.delivery.dispatch(self.officer1)
        self.order.delivery.receive(self.buyer1)
        payment = Payment.objects.create(
            order=self.order, amount=self.order.total_ugx,
            method=Payment.Method.MOBILE_MONEY, recorded_by=self.buyer1,
        )
        payment.confirm(self.officer1)
        response = self.post_complete(self.officer1)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.COMPLETED)
        self.assertEqual(self.order.completed_by, self.officer1)
        self.assertIsNotNone(self.order.completed_at)

    def test_buyer_cannot_complete(self):
        self.order.delivery.dispatch(self.officer1)
        self.order.delivery.receive(self.buyer1)
        payment = Payment.objects.create(
            order=self.order, amount=self.order.total_ugx,
            method=Payment.Method.CASH, recorded_by=self.buyer1,
        )
        payment.confirm(self.officer1)
        response = self.post_complete(self.buyer1)
        self.assertEqual(response.status_code, 403)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.ACCEPTED)

    def test_pending_order_cannot_complete(self):
        order = self.make_order(quantity="10")
        response = self.post_complete(self.officer1, order=order)
        order.refresh_from_db()
        self.assertEqual(order.status, Order.Status.PENDING)
        self.assertIn(
            "Only accepted orders can be completed.",
            self.messages_of(response),
        )

    def test_stranger_officer_cannot_complete(self):
        response = self.post_complete(self.officer2)
        self.assertEqual(response.status_code, 404)


# ---------------------------------------------------------------------
# Seed command and navigation
# ---------------------------------------------------------------------
class SeedOrderTests(TestCase):

    def test_seed_creates_orders_in_every_state(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        self.assertEqual(Order.objects.count(), 5)
        statuses = set(Order.objects.values_list("status", flat=True))
        self.assertEqual(
            statuses,
            {
                Order.Status.PENDING,
                Order.Status.ACCEPTED,
                Order.Status.COMPLETED,
                Order.Status.DECLINED,
                Order.Status.CANCELLED,
            },
        )
        self.assertEqual(Payment.objects.count(), 2)
        self.assertEqual(Delivery.objects.count(), 2)
        # The accepted order reserved stock; the pending one did not.
        accepted = Order.objects.get(status=Order.Status.ACCEPTED)
        self.assertEqual(
            accepted.listing.quantity_available, Decimal("400")
        )
        # The completed order is fully paid and received.
        completed = Order.objects.get(status=Order.Status.COMPLETED)
        self.assertTrue(completed.is_fully_paid)
        self.assertEqual(completed.delivery.status, Delivery.Status.RECEIVED)

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        first = Order.objects.get(order_number="DEMO-ORD-001")
        qty_after_first = first.listing.quantity_available
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(Order.objects.count(), 5)
        self.assertEqual(Payment.objects.count(), 2)
        first.listing.refresh_from_db()
        self.assertEqual(first.listing.quantity_available, qty_after_first)

    def test_seed_clear_removes_orders(self):
        call_command("seed_demo", stdout=StringIO())
        Order.objects.update(notes="MARKER-RUN-1")
        call_command("seed_demo", "--clear", stdout=StringIO())
        self.assertEqual(Order.objects.count(), 5)
        self.assertFalse(
            Order.objects.filter(notes="MARKER-RUN-1").exists()
        )


class NavigationTests(OrdersFixtureMixin, TestCase):

    def test_account_dropdown_links_to_orders(self):
        self.client.force_login(self.buyer1)
        response = self.client.get(reverse("home"))
        self.assertContains(response, reverse("orders:list"))

    def test_buyer_dashboard_links_to_orders(self):
        self.client.force_login(self.buyer1)
        response = self.client.get(reverse("accounts:buyer_dashboard"))
        self.assertContains(response, reverse("orders:list"))

    def test_farmer_dashboard_links_to_orders(self):
        self.client.force_login(self.farmer1_user)
        response = self.client.get(reverse("accounts:farmer_dashboard"))
        self.assertContains(response, reverse("orders:list"))

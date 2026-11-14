"""Tests for Modules 13-14: order contracts and summary reports.

Covers contract PDF generation and its permission matrix (participants
only, accepted/completed orders only), role-scoped summary figures,
period filtering, the summary PDF, and dashboard/template integration.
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
from orders.models import Order, Payment
from traceability.models import TraceBatch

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


class ReportsFixtureMixin:
    """Farmer + officer + buyer + admin around one live listing."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.maize = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
        )
        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-RPT-1",
            district="Mukono",
            sub_county="Kajjansi",
        )
        cls.farmer_user = make_user(
            "rpt_farmer", first_name="Grace", last_name="Nakato"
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
            quantity_available=Decimal("400"),
            price_per_unit=Decimal("1200"),
            quality_grade=ProduceListing.Grade.A,
            harvest_date=TODAY - timedelta(days=3),
            available_until=TODAY + timedelta(days=30),
            status=ProduceListing.Status.APPROVED,
            description="Sun-dried maize grain.",
        )
        cls.officer = make_user("rpt_officer", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer, cooperative=cls.coop,
            title="Cooperative Officer",
        )
        cls.buyer = make_user("rpt_buyer", role=User.Role.BUYER)
        cls.stranger = make_user("rpt_stranger", role=User.Role.BUYER)
        cls.admin = make_user("rpt_admin", role=User.Role.ADMIN)

        # An accepted, partly paid order — the contract subject.
        cls.order = Order.objects.create(
            buyer=cls.buyer,
            listing=cls.listing,
            quantity=Decimal("100"),
            unit_price=cls.listing.price_per_unit,
        )
        cls.order.accept(cls.officer)
        Payment.objects.create(
            order=cls.order,
            amount=Decimal("60000"),
            method=Payment.Method.MOBILE_MONEY,
            status=Payment.Status.CONFIRMED,
        )

        # A pending order (no contract yet).
        cls.pending = Order.objects.create(
            buyer=cls.buyer,
            listing=cls.listing,
            quantity=Decimal("10"),
            unit_price=cls.listing.price_per_unit,
        )


# ---------------------------------------------------------------------
# Order contract PDF
# ---------------------------------------------------------------------
class ContractTests(ReportsFixtureMixin, TestCase):

    def get_contract(self, user, order=None):
        self.client.force_login(user)
        return self.client.get(
            reverse("reports:contract", args=[(order or self.order).pk])
        )

    def test_anonymous_redirected(self):
        response = self.client.get(
            reverse("reports:contract", args=[self.order.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_stranger_gets_404(self):
        response = self.get_contract(self.stranger)
        self.assertEqual(response.status_code, 404)

    def test_buyer_downloads_pdf(self):
        response = self.get_contract(self.buyer)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"], "application/pdf"
        )
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn(
            f'attachment; filename="contract-{self.order.order_number}.pdf"',
            response["Content-Disposition"],
        )

    def test_seller_downloads_pdf(self):
        response = self.get_contract(self.farmer_user)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_officer_downloads_pdf(self):
        response = self.get_contract(self.officer)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF"))

    def test_pdf_contains_order_number_and_parties(self):
        response = self.get_contract(self.buyer)
        body = response.content
        # pageCompression=0 keeps text assertable.
        self.assertIn(self.order.order_number.encode(), body)
        self.assertIn(b"Produce Supply Contract", body)
        self.assertIn(b"Grace Nakato", body)
        self.assertIn(b"Mukono Fresh Produce", body)
        self.assertIn(b"120,000", body)  # order total: 100 x 1200

    def test_pdf_states_payment_position(self):
        response = self.get_contract(self.buyer)
        self.assertIn(b"60,000", response.content)  # paid = balance
        self.assertIn(b"120,000", response.content)  # order total
        self.assertIn(b"Partially paid", response.content)

    def test_pending_order_redirects_with_message(self):
        response = self.get_contract(self.buyer, order=self.pending)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("orders:detail", args=[self.pending.pk])
        )

    def test_declined_order_redirects(self):
        declined = Order.objects.create(
            buyer=self.stranger,
            listing=self.listing,
            quantity=Decimal("5"),
            unit_price=self.listing.price_per_unit,
        )
        declined.decline(self.officer, "No stock.")
        response = self.get_contract(self.stranger, order=declined)
        self.assertEqual(response.status_code, 302)

    def test_completed_order_still_downloadable(self):
        self.order.status = Order.Status.COMPLETED
        self.order.save(update_fields=["status"])
        response = self.get_contract(self.buyer)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.content.startswith(b"%PDF"))


# ---------------------------------------------------------------------
# Summary report (HTML)
# ---------------------------------------------------------------------
class SummaryPageTests(ReportsFixtureMixin, TestCase):

    def test_anonymous_redirected(self):
        response = self.client.get(reverse("reports:summary"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_farmer_sees_own_scope_only(self):
        # A second farmer with an order of their own.
        unit = self.unit
        commodity = Commodity.objects.create(
            name="Beans", category="LEGUMES", default_unit=unit
        )
        farmer2_user = make_user("rpt_farmer2")
        farmer2 = Farmer.objects.create(
            user=farmer2_user, district="Masaka", sub_county="Kako"
        )
        listing2 = ProduceListing.objects.create(
            farmer=farmer2,
            commodity=commodity,
            unit=unit,
            quantity_available=Decimal("90"),
            price_per_unit=Decimal("5000"),
            quality_grade=ProduceListing.Grade.B,
            harvest_date=TODAY - timedelta(days=2),
            available_until=TODAY + timedelta(days=20),
            status=ProduceListing.Status.APPROVED,
            description="Rosecoco beans.",
        )
        Order.objects.create(
            buyer=self.stranger,
            listing=listing2,
            quantity=Decimal("20"),
            unit_price=listing2.price_per_unit,
        )

        self.client.force_login(self.farmer_user)
        response = self.client.get(reverse("reports:summary"))
        # 2 orders touch our listing (accepted + pending), not farmer2's.
        self.assertEqual(response.context["order_total"], 2)
        self.assertEqual(response.context["scope_label"],
                         "My records as a farmer")

    def test_admin_sees_everything(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("reports:summary"))
        self.assertEqual(response.context["order_total"], 2)
        self.assertEqual(response.context["scope_label"],
                         "Platform-wide (all roles)")

    def test_buyer_scope_is_own_orders(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("reports:summary"))
        self.assertEqual(response.context["order_total"], 0)
        self.assertEqual(response.context["scope_label"],
                         "My purchases as a buyer")

    def test_officer_scope_is_cooperative(self):
        self.client.force_login(self.officer)
        response = self.client.get(reverse("reports:summary"))
        self.assertEqual(response.context["order_total"], 2)
        self.assertEqual(response.context["scope_label"],
                         "My cooperative(s)")

    def test_revenue_counts_confirmed_payments_only(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("reports:summary"))
        self.assertEqual(response.context["revenue_ugx"], 60000)

    def test_period_filter_excludes_older_orders(self):
        old_order = Order.objects.create(
            buyer=self.buyer,
            listing=self.listing,
            quantity=Decimal("7"),
            unit_price=self.listing.price_per_unit,
        )
        # Backdate it two months via queryset update.
        Order.objects.filter(pk=old_order.pk).update(
            created_at=timezone.now() - timedelta(days=60)
        )
        # Live dates so the window always contains "now" (robust against
        # a suite that runs across midnight).
        today = timezone.localdate()
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("reports:summary"),
            {"from": (today - timedelta(days=30)).isoformat(),
             "to": today.isoformat()},
        )
        self.assertEqual(response.context["order_total"], 2)
        self.assertEqual(response.context["order_value_ugx"], 132000)

    def test_invalid_date_shows_error(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("reports:summary"), {"from": "not-a-date"}
        )
        messages = [m.message for m in response.context["messages"]]
        self.assertIn(
            "Invalid start date — use yyyy-mm-dd.", messages
        )

    def test_from_after_to_shows_error(self):
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("reports:summary"),
            {"from": TODAY.isoformat(),
             "to": (TODAY - timedelta(days=10)).isoformat()},
        )
        messages = [m.message for m in response.context["messages"]]
        self.assertIn(
            "The start date cannot be after the end date.", messages
        )
        # Period was reset — full scope shown.
        self.assertEqual(response.context["order_total"], 2)

    def test_top_commodities_listed(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("reports:summary"))
        rows = response.context["top_commodities"]
        self.assertEqual(rows[0]["name"], "Maize")
        self.assertEqual(rows[0]["orders"], 2)
        self.assertEqual(rows[0]["value"], 132000)

    def test_dashboard_links_to_report(self):
        self.client.force_login(self.farmer_user)
        response = self.client.get(reverse("accounts:farmer_dashboard"))
        self.assertContains(response, reverse("reports:summary"))

    def test_order_detail_offers_contract_when_accepted(self):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[self.order.pk])
        )
        self.assertContains(
            response, reverse("reports:contract", args=[self.order.pk])
        )

    def test_order_detail_hides_contract_when_pending(self):
        self.client.force_login(self.buyer)
        response = self.client.get(
            reverse("orders:detail", args=[self.pending.pk])
        )
        self.assertNotContains(
            response, reverse("reports:contract", args=[self.pending.pk])
        )


# ---------------------------------------------------------------------
# Summary PDF
# ---------------------------------------------------------------------
class SummaryPdfTests(ReportsFixtureMixin, TestCase):

    def test_anonymous_redirected(self):
        response = self.client.get(reverse("reports:summary_pdf"))
        self.assertEqual(response.status_code, 302)

    def test_pdf_download(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("reports:summary_pdf"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response["Content-Type"], "application/pdf"
        )
        self.assertTrue(response.content.startswith(b"%PDF"))
        self.assertIn("attachment; filename=", response["Content-Disposition"])

    def test_pdf_matches_html_figures(self):
        self.client.force_login(self.admin)
        page = self.client.get(reverse("reports:summary"))
        pdf = self.client.get(reverse("reports:summary_pdf"))
        # Scope label (parentheses are escaped inside PDF strings) and
        # key figures appear in both.
        self.assertIn(
            page.context["scope_label"].split(" (")[0].encode(),
            pdf.content,
        )
        self.assertIn(b"132,000", pdf.content)  # order value

    def test_farmer_pdf_scoped(self):
        self.client.force_login(self.farmer_user)
        pdf = self.client.get(reverse("reports:summary_pdf"))
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.assertIn(b"My records as a farmer", pdf.content)

    def test_period_carried_into_pdf(self):
        self.client.force_login(self.admin)
        pdf = self.client.get(
            reverse("reports:summary_pdf"),
            {"from": (TODAY - timedelta(days=7)).isoformat(),
             "to": TODAY.isoformat()},
        )
        # dd/mm/yyyy stamp of the from-date inside the PDF.
        expected = (TODAY - timedelta(days=7)).strftime("%d/%m/%Y")
        self.assertIn(expected.encode(), pdf.content)


# ---------------------------------------------------------------------
# Seed integration
# ---------------------------------------------------------------------
class SeedReportFixturesTests(TestCase):

    def test_seed_produces_contractable_orders(self):
        call_command("seed_demo", stdout=StringIO())
        accepted = Order.objects.filter(
            order_number="DEMO-ORD-001"
        ).first()
        self.assertIsNotNone(accepted)
        self.assertEqual(accepted.status, Order.Status.ACCEPTED)
        # A traceability batch may be linked to it (contract mentions
        # traceable origin conceptually; data must exist end-to-end).
        self.assertTrue(
            TraceBatch.objects.filter(order=accepted).exists()
        )

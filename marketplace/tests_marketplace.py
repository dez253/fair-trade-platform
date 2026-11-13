"""Tests for Module 4: marketplace browsing, listing lifecycle and the
cooperative-officer approval workflow.

Covers public search/filters, listing creation permissions, state
transitions, and server-side role enforcement for officers.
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

User = get_user_model()

TODAY = timezone.localdate()

LISTING_FORM_DATA = {
    "quantity_available": "250",
    "price_per_unit": "1800",
    "quality_grade": "A",
    "harvest_date": (TODAY - timedelta(days=2)).isoformat(),
    "available_until": (TODAY + timedelta(days=30)).isoformat(),
    "description": "Test maize lot, well dried.",
}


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


class MarketplaceFixtureMixin:
    """Shared setup: unit, commodity, cooperative, farmer, officer."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.commodity = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
            description="Dry maize grain.",
        )
        cls.beans = Commodity.objects.create(
            name="Beans", category="LEGUMES", default_unit=cls.unit,
        )
        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce",
            registration_number="REG-TEST-1",
            district="Mukono",
            sub_county="Kajjansi",
        )
        cls.coop2 = Cooperative.objects.create(
            name="Kayunga Maize Group",
            registration_number="REG-TEST-2",
            district="Kayunga",
        )

        cls.farmer_user = make_user("farmer1", first_name="Grace",
                                    last_name="Nakato")
        cls.farmer = Farmer.objects.create(
            user=cls.farmer_user, district="Mukono", sub_county="Kajjansi",
        )
        CooperativeMembership.objects.create(
            farmer=cls.farmer, cooperative=cls.coop,
            status=CooperativeMembership.Status.ACTIVE,
        )

        cls.other_farmer_user = make_user("farmer2")
        cls.other_farmer = Farmer.objects.create(
            user=cls.other_farmer_user, district="Kayunga",
            sub_county="Kayunga Town Council",
        )
        CooperativeMembership.objects.create(
            farmer=cls.other_farmer, cooperative=cls.coop2,
            status=CooperativeMembership.Status.ACTIVE,
        )

        cls.officer_user = make_user("officer1", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer_user, cooperative=cls.coop,
            title="Cooperative Officer",
        )
        cls.officer2_user = make_user("officer2", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer2_user, cooperative=cls.coop2,
        )

        cls.buyer_user = make_user("buyer1", role=User.Role.BUYER)

    @classmethod
    def make_listing(cls, farmer, status=ProduceListing.Status.APPROVED,
                     commodity=None, unit=None, **overrides):
        active = farmer.memberships.filter(
            status=CooperativeMembership.Status.ACTIVE
        ).first()
        defaults = {
            "cooperative": active.cooperative if active else None,
            "commodity": commodity or cls.commodity,
            "unit": unit or cls.unit,
            "quantity_available": Decimal("100"),
            "price_per_unit": Decimal("1500"),
            "quality_grade": ProduceListing.Grade.A,
            "harvest_date": TODAY - timedelta(days=3),
            "available_until": TODAY + timedelta(days=30),
            "status": status,
            "description": "Sample produce for tests.",
        }
        defaults.update(overrides)
        return ProduceListing.objects.create(farmer=farmer, **defaults)


# ---------------------------------------------------------------------
# Public browsing and search
# ---------------------------------------------------------------------
class BrowseTests(MarketplaceFixtureMixin, TestCase):
    """Public marketplace: visibility, search, filters and sorting."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.live = cls.make_listing(
            cls.farmer, commodity=cls.commodity,
            price_per_unit=Decimal("1500"),
            description="Sweet maize from Kajjansi.",
        )
        cls.cheap = cls.make_listing(
            cls.farmer, commodity=cls.beans,
            price_per_unit=Decimal("5000"),
            quality_grade=ProduceListing.Grade.B,
            description="Rosecoco beans.",
        )
        # Not publicly visible:
        cls.pending = cls.make_listing(
            cls.farmer, status=ProduceListing.Status.PENDING,
        )
        cls.rejected = cls.make_listing(
            cls.farmer, status=ProduceListing.Status.REJECTED,
        )
        cls.sold = cls.make_listing(cls.farmer, status=ProduceListing.Status.SOLD)
        cls.expired = cls.make_listing(
            cls.other_farmer, status=ProduceListing.Status.APPROVED,
            harvest_date=TODAY - timedelta(days=60),
            available_until=TODAY - timedelta(days=1),
        )

    def test_browse_page_renders(self):
        response = self.client.get(reverse("marketplace:browse"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "marketplace/browse.html")

    def test_browse_shows_only_live_listings(self):
        response = self.client.get(reverse("marketplace:browse"))
        listings = list(response.context["page_obj"].object_list)
        self.assertIn(self.live, listings)
        self.assertIn(self.cheap, listings)
        self.assertNotIn(self.pending, listings)
        self.assertNotIn(self.rejected, listings)
        self.assertNotIn(self.sold, listings)
        self.assertNotIn(self.expired, listings)

    def test_browse_search_by_keyword(self):
        response = self.client.get(
            reverse("marketplace:browse"), {"q": "Rosecoco"}
        )
        listings = list(response.context["page_obj"].object_list)
        self.assertEqual(listings, [self.cheap])

    def test_browse_filter_by_commodity(self):
        response = self.client.get(
            reverse("marketplace:browse"), {"commodity": str(self.beans.pk)}
        )
        listings = list(response.context["page_obj"].object_list)
        self.assertEqual(listings, [self.cheap])

    def test_browse_filter_by_district(self):
        # other_farmer lives in Kayunga but their listing expired, so a
        # Kayunga search should return nothing while Mukono returns live.
        response = self.client.get(
            reverse("marketplace:browse"), {"district": "Mukono"}
        )
        listings = list(response.context["page_obj"].object_list)
        self.assertIn(self.live, listings)
        response = self.client.get(
            reverse("marketplace:browse"), {"district": "Kayunga"}
        )
        self.assertEqual(len(response.context["page_obj"].object_list), 0)

    def test_browse_filter_by_grade(self):
        response = self.client.get(
            reverse("marketplace:browse"), {"grade": "B"}
        )
        listings = list(response.context["page_obj"].object_list)
        self.assertEqual(listings, [self.cheap])

    def test_browse_price_range_filter(self):
        response = self.client.get(
            reverse("marketplace:browse"),
            {"price_min": "4000", "price_max": "6000"},
        )
        listings = list(response.context["page_obj"].object_list)
        self.assertEqual(listings, [self.cheap])

    def test_browse_sort_price_ascending(self):
        response = self.client.get(
            reverse("marketplace:browse"), {"sort": "price_asc"}
        )
        listings = list(response.context["page_obj"].object_list)
        self.assertEqual(listings[0], self.live)
        self.assertEqual(listings[1], self.cheap)

    def test_browse_empty_state_renders(self):
        response = self.client.get(
            reverse("marketplace:browse"), {"q": "no-such-produce-xyz"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["page_obj"].object_list), 0)
        self.assertContains(response, "No listings match your filters")


class ListingDetailTests(MarketplaceFixtureMixin, TestCase):
    """Detail page visibility rules for non-public listings."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.live = cls.make_listing(cls.farmer)
        cls.pending = cls.make_listing(
            cls.farmer, status=ProduceListing.Status.PENDING,
        )

    def test_live_listing_public(self):
        response = self.client.get(
            reverse("marketplace:detail", args=[self.live.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "marketplace/detail.html")

    def test_pending_listing_hidden_from_anonymous(self):
        response = self.client.get(
            reverse("marketplace:detail", args=[self.pending.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_pending_listing_hidden_from_stranger(self):
        self.client.login(username="buyer1", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:detail", args=[self.pending.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_pending_listing_visible_to_owner(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:detail", args=[self.pending.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_pending_listing_visible_to_cooperative_officer(self):
        self.client.login(username="officer1", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:detail", args=[self.pending.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_pending_listing_hidden_from_other_coop_officer(self):
        self.client.login(username="officer2", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:detail", args=[self.pending.pk])
        )
        self.assertEqual(response.status_code, 404)


# ---------------------------------------------------------------------
# Listing creation and management (farmer role)
# ---------------------------------------------------------------------
class ListingCreationTests(MarketplaceFixtureMixin, TestCase):
    """Creating listings: role, profile and membership gates."""

    def setUp(self):
        self.url = reverse("marketplace:listing_create")

    def test_requires_login(self):
        response = self.client.get(self.url)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={self.url}"
        )

    def test_rejects_non_farmer_role(self):
        self.client.login(username="buyer1", password="Str0ngPass!2026")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_redirects_farmers_without_profile_to_profile_page(self):
        # A user with FARMER role but no Farmer row yet.
        User.objects.create_user(
            username="noprofile", email="noprofile@example.com",
            password="Str0ngPass!2026", role=User.Role.FARMER,
            is_verified=True,
        )
        self.client.login(username="noprofile", password="Str0ngPass!2026")
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("farmers:profile"))

    def test_redirects_farmers_without_membership_to_join_page(self):
        user = make_user("lonelyfarmer")
        Farmer.objects.create(user=user, district="Mukono", sub_county="Wakisi")
        self.client.login(username="lonelyfarmer", password="Str0ngPass!2026")
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("cooperatives:join"))

    def test_get_renders_form_for_eligible_farmer(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "marketplace/listing_form.html")

    def test_post_creates_pending_listing_with_cooperative_snapshot(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        data = {
            **LISTING_FORM_DATA,
            "commodity": str(self.commodity.pk),
            "unit": str(self.unit.pk),
        }
        response = self.client.post(self.url, data)
        self.assertRedirects(response, reverse("marketplace:my_listings"))
        listing = ProduceListing.objects.get(
            commodity=self.commodity, farmer=self.farmer
        )
        self.assertEqual(listing.status, ProduceListing.Status.PENDING)
        self.assertEqual(listing.cooperative, self.coop)
        self.assertEqual(listing.price_per_unit, Decimal("1800"))
        self.assertFalse(listing.is_publicly_visible)

    def test_post_rejects_zero_quantity(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        data = {
            **LISTING_FORM_DATA,
            "commodity": str(self.commodity.pk),
            "unit": str(self.unit.pk),
            "quantity_available": "0",
        }
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Quantity must be greater than zero")
        self.assertEqual(
            ProduceListing.objects.filter(farmer=self.farmer).count(), 0
        )

    def test_post_rejects_available_before_harvest(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        data = {
            **LISTING_FORM_DATA,
            "commodity": str(self.commodity.pk),
            "unit": str(self.unit.pk),
            "harvest_date": TODAY.isoformat(),
            "available_until": (TODAY - timedelta(days=5)).isoformat(),
        }
        response = self.client.post(self.url, data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response, "Available-until must be on or after the harvest date"
        )


class MyListingsTests(MarketplaceFixtureMixin, TestCase):
    """'My listings' page: ownership isolation and role enforcement."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.mine = cls.make_listing(cls.farmer)
        cls.theirs = cls.make_listing(cls.other_farmer)

    def test_requires_login(self):
        response = self.client.get(reverse("marketplace:my_listings"))
        self.assertEqual(response.status_code, 302)

    def test_rejects_non_farmer_role(self):
        self.client.login(username="buyer1", password="Str0ngPass!2026")
        response = self.client.get(reverse("marketplace:my_listings"))
        self.assertEqual(response.status_code, 403)

    def test_shows_only_own_listings(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(reverse("marketplace:my_listings"))
        listings = list(response.context["listings"])
        self.assertIn(self.mine, listings)
        self.assertNotIn(self.theirs, listings)


class ListingEditWithdrawTests(MarketplaceFixtureMixin, TestCase):
    """Editing and withdrawing listings (owner-only, state-aware)."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.live = cls.make_listing(cls.farmer)
        cls.rejected = cls.make_listing(
            cls.farmer, status=ProduceListing.Status.REJECTED,
        )
        cls.sold = cls.make_listing(
            cls.farmer, status=ProduceListing.Status.SOLD,
        )
        cls.theirs = cls.make_listing(cls.other_farmer)

    def test_cannot_edit_other_farmers_listing(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:listing_edit", args=[self.theirs.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_edit_rejected_listing_returns_it_to_pending(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        data = {
            **LISTING_FORM_DATA,
            "commodity": str(self.commodity.pk),
            "unit": str(self.unit.pk),
            "description": "Reweighed and resubmitted.",
        }
        response = self.client.post(
            reverse("marketplace:listing_edit", args=[self.rejected.pk]), data
        )
        self.assertRedirects(response, reverse("marketplace:my_listings"))
        self.rejected.refresh_from_db()
        self.assertEqual(self.rejected.status, ProduceListing.Status.PENDING)

    def test_sold_listing_cannot_be_edited(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:listing_edit", args=[self.sold.pk])
        )
        self.assertRedirects(response, reverse("marketplace:my_listings"))
        response = self.client.post(
            reverse("marketplace:listing_edit", args=[self.sold.pk]),
            {
                **LISTING_FORM_DATA,
                "commodity": str(self.commodity.pk),
                "unit": str(self.unit.pk),
            },
        )
        self.assertRedirects(response, reverse("marketplace:my_listings"))
        self.sold.refresh_from_db()
        self.assertEqual(self.sold.status, ProduceListing.Status.SOLD)

    def test_withdraw_requires_post(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:listing_withdraw", args=[self.live.pk])
        )
        self.assertRedirects(response, reverse("marketplace:my_listings"))
        self.live.refresh_from_db()
        self.assertEqual(self.live.status, ProduceListing.Status.APPROVED)

    def test_withdraw_own_listing_via_post(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.post(
            reverse("marketplace:listing_withdraw", args=[self.live.pk])
        )
        self.assertRedirects(response, reverse("marketplace:my_listings"))
        self.live.refresh_from_db()
        self.assertEqual(self.live.status, ProduceListing.Status.WITHDRAWN)

    def test_cannot_withdraw_other_farmers_listing(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.post(
            reverse("marketplace:listing_withdraw", args=[self.theirs.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.theirs.refresh_from_db()
        self.assertEqual(self.theirs.status, ProduceListing.Status.APPROVED)


# ---------------------------------------------------------------------
# Officer approval workflow
# ---------------------------------------------------------------------
class ApprovalQueueTests(MarketplaceFixtureMixin, TestCase):
    """Officer queue: role gating and cooperative scoping."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.mine_pending = cls.make_listing(
            cls.farmer, status=ProduceListing.Status.PENDING,
        )
        cls.theirs_pending = cls.make_listing(
            cls.other_farmer, status=ProduceListing.Status.PENDING,
        )
        cls.mine_live = cls.make_listing(cls.farmer)

    def test_requires_login(self):
        response = self.client.get(reverse("marketplace:approval_queue"))
        self.assertEqual(response.status_code, 302)

    def test_rejects_farmer_role(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(reverse("marketplace:approval_queue"))
        self.assertEqual(response.status_code, 403)

    def test_officer_without_cooperative_gets_403(self):
        User.objects.create_user(
            username="loneofficer", email="lone@example.com",
            password="Str0ngPass!2026", role=User.Role.OFFICER,
            is_verified=True,
        )
        self.client.login(username="loneofficer", password="Str0ngPass!2026")
        response = self.client.get(reverse("marketplace:approval_queue"))
        self.assertEqual(response.status_code, 403)

    def test_queue_scoped_to_own_cooperative(self):
        self.client.login(username="officer1", password="Str0ngPass!2026")
        response = self.client.get(reverse("marketplace:approval_queue"))
        self.assertEqual(response.status_code, 200)
        pending = list(response.context["pending"])
        self.assertIn(self.mine_pending, pending)
        self.assertNotIn(self.theirs_pending, pending)
        self.assertNotIn(self.mine_live, pending)


class ListingDecisionTests(MarketplaceFixtureMixin, TestCase):
    """Approve/reject transitions and officer scoping."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.pending = cls.make_listing(
            cls.farmer, status=ProduceListing.Status.PENDING,
        )
        cls.theirs_pending = cls.make_listing(
            cls.other_farmer, status=ProduceListing.Status.PENDING,
        )

    def _decide(self, listing, action, user="officer1", **extra):
        self.client.login(username=user, password="Str0ngPass!2026")
        return self.client.post(
            reverse("marketplace:listing_decide", args=[listing.pk, action]),
            extra,
        )

    def test_approve_makes_listing_live(self):
        response = self._decide(self.pending, "approve")
        self.assertRedirects(response, reverse("marketplace:approval_queue"))
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, ProduceListing.Status.APPROVED)
        self.assertEqual(self.pending.reviewed_by, self.officer_user)
        self.assertIsNotNone(self.pending.reviewed_at)
        self.assertTrue(self.pending.is_publicly_visible)

    def test_reject_records_notes(self):
        response = self._decide(
            self.pending, "reject", notes="Quantity unverified."
        )
        self.assertRedirects(response, reverse("marketplace:approval_queue"))
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, ProduceListing.Status.REJECTED)
        self.assertEqual(self.pending.review_notes, "Quantity unverified.")
        self.assertEqual(self.pending.reviewed_by, self.officer_user)

    def test_decide_requires_post(self):
        self.client.login(username="officer1", password="Str0ngPass!2026")
        response = self.client.get(
            reverse("marketplace:listing_decide", args=[self.pending.pk, "approve"])
        )
        self.assertRedirects(response, reverse("marketplace:approval_queue"))
        self.pending.refresh_from_db()
        self.assertEqual(self.pending.status, ProduceListing.Status.PENDING)

    def test_officer_cannot_decide_other_coops_listing(self):
        response = self._decide(self.theirs_pending, "approve")
        self.assertEqual(response.status_code, 404)
        self.theirs_pending.refresh_from_db()
        self.assertEqual(
            self.theirs_pending.status, ProduceListing.Status.PENDING
        )

    def test_decide_rejects_non_pending_listing(self):
        live = self.make_listing(self.farmer)
        response = self._decide(live, "approve")
        self.assertEqual(response.status_code, 404)
        live.refresh_from_db()
        self.assertEqual(live.status, ProduceListing.Status.APPROVED)


# ---------------------------------------------------------------------
# Model-level workflow guards
# ---------------------------------------------------------------------
class ListingModelTests(MarketplaceFixtureMixin, TestCase):
    """State machine helpers refuse invalid transitions."""

    def test_approve_requires_pending(self):
        listing = self.make_listing(self.farmer)
        with self.assertRaises(ValueError):
            listing.approve(self.officer_user)

    def test_reject_requires_pending(self):
        listing = self.make_listing(
            self.farmer, status=ProduceListing.Status.SOLD,
        )
        with self.assertRaises(ValueError):
            listing.reject(self.officer_user, "nope")

    def test_withdraw_requires_pending_or_approved(self):
        listing = self.make_listing(
            self.farmer, status=ProduceListing.Status.SOLD,
        )
        with self.assertRaises(ValueError):
            listing.withdraw()

    def test_mark_sold_requires_approved(self):
        listing = self.make_listing(
            self.farmer, status=ProduceListing.Status.PENDING,
        )
        with self.assertRaises(ValueError):
            listing.mark_sold()
        listing.approve(self.officer_user)
        listing.mark_sold()
        listing.refresh_from_db()
        self.assertEqual(listing.status, ProduceListing.Status.SOLD)

    def test_total_value_ugx(self):
        listing = self.make_listing(
            self.farmer,
            quantity_available=Decimal("120"),
            price_per_unit=Decimal("2500"),
        )
        self.assertEqual(listing.total_value_ugx, Decimal("300000"))

    def test_is_expired_flag(self):
        listing = self.make_listing(
            self.farmer, available_until=TODAY - timedelta(days=1),
        )
        self.assertTrue(listing.is_expired)
        self.assertFalse(listing.is_publicly_visible)

    def test_zero_quantity_not_publicly_visible(self):
        listing = self.make_listing(
            self.farmer, quantity_available=Decimal("0"),
        )
        self.assertFalse(listing.is_publicly_visible)


# ---------------------------------------------------------------------
# Seed command
# ---------------------------------------------------------------------
class SeedCommandTests(TestCase):
    """manage.py seed_demo loads fictional data and is idempotent."""

    def test_seed_creates_expected_records(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        self.assertGreater(Unit.objects.count(), 0)
        self.assertGreater(Commodity.objects.count(), 0)
        self.assertEqual(
            Cooperative.objects.filter(
                registration_number__startswith="DEMO-COOP-"
            ).count(),
            5,
        )
        self.assertGreater(ProduceListing.objects.count(), 10)
        self.assertTrue(
            User.objects.filter(email__endswith="@demo.ftug.test").exists()
        )

    def test_seed_is_idempotent(self):
        call_command("seed_demo", stdout=StringIO())
        counts = (
            Unit.objects.count(),
            Commodity.objects.count(),
            Cooperative.objects.count(),
            Farmer.objects.count(),
            ProduceListing.objects.count(),
        )
        call_command("seed_demo", stdout=StringIO())
        self.assertEqual(
            counts,
            (
                Unit.objects.count(),
                Commodity.objects.count(),
                Cooperative.objects.count(),
                Farmer.objects.count(),
                ProduceListing.objects.count(),
            ),
        )

    def test_seed_creates_usable_officer_login(self):
        call_command("seed_demo", stdout=StringIO())
        officer = User.objects.get(username="officer_mukono")
        self.assertTrue(officer.check_password("FairTradeUG-demo"))
        self.assertTrue(officer.is_verified)
        self.assertTrue(
            officer.officer_assignments.filter(
                cooperative__district="Mukono"
            ).exists()
        )

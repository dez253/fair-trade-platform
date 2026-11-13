"""Tests for Module 2: farmer profiles.

Covers profile creation/editing, role enforcement (farmers only), and
the public-name / cooperative helper properties.
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from commodities.models import Commodity, Unit
from cooperatives.models import Cooperative, CooperativeMembership
from farmers.models import Farmer

User = get_user_model()

PASSWORD = "Str0ngPass!2026"


def make_user(username, role=User.Role.FARMER, **extra):
    defaults = {
        "email": f"{username}@example.com",
        "password": PASSWORD,
        "role": role,
        "is_verified": True,
    }
    defaults.update(extra)
    return User.objects.create_user(username=username, **defaults)


class FarmerProfileTests(TestCase):
    """Profile page access and editing."""

    def setUp(self):
        self.user = make_user("profilefarmer", first_name="Grace",
                              last_name="Nakato")
        self.url = reverse("farmers:profile")

    def test_requires_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_rejects_buyer_role(self):
        make_user("profilebuyer", role=User.Role.BUYER)
        self.client.login(username="profilebuyer", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_rejects_officer_role(self):
        make_user("profileofficer", role=User.Role.OFFICER)
        self.client.login(username="profileofficer", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_get_creates_and_renders_profile(self):
        self.client.login(username="profilefarmer", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "farmers/profile.html")
        self.assertTrue(Farmer.objects.filter(user=self.user).exists())

    def test_post_updates_profile(self):
        self.client.login(username="profilefarmer", password=PASSWORD)
        response = self.client.post(
            self.url,
            {
                "district": "Masaka",
                "sub_county": "Kako",
                "parish": "Kako",
                "land_size_acres": "4.50",
            },
        )
        self.assertRedirects(response, self.url)
        farmer = Farmer.objects.get(user=self.user)
        self.assertEqual(farmer.district, "Masaka")
        self.assertEqual(farmer.sub_county, "Kako")
        self.assertEqual(str(farmer.land_size_acres), "4.50")

    def test_post_rejects_negative_land_size(self):
        self.client.login(username="profilefarmer", password=PASSWORD)
        response = self.client.post(
            self.url,
            {
                "district": "Mukono",
                "sub_county": "Kajjansi",
                "land_size_acres": "-2",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Land size cannot be negative")

    def test_profile_shows_membership_requests(self):
        farmer = Farmer.objects.create(
            user=self.user, district="Mukono", sub_county="Kajjansi",
        )
        coop = Cooperative.objects.create(
            name="Test Cooperative", registration_number="REG-P-1",
            district="Mukono",
        )
        CooperativeMembership.objects.create(
            farmer=farmer, cooperative=coop,
            status=CooperativeMembership.Status.PENDING,
        )
        self.client.login(username="profilefarmer", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertContains(response, "Test Cooperative")
        self.assertContains(response, "Pending")


class FarmerPropertyTests(TestCase):
    """Model helper properties used by templates."""

    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.commodity = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
        )
        cls.user = make_user("propfarmer", first_name="Peter",
                             last_name="Muwonge")
        cls.farmer = Farmer.objects.create(
            user=cls.user, district="Mukono", sub_county="Wakisi",
        )
        cls.coop = Cooperative.objects.create(
            name="Property Coop", registration_number="REG-P-2",
            district="Mukono",
        )

    def test_public_name_prefers_full_name(self):
        self.assertEqual(self.farmer.public_name, "Peter Muwonge")

    def test_public_name_falls_back_to_username(self):
        user = make_user("plainfarmer")
        farmer = Farmer.objects.create(
            user=user, district="Mukono", sub_county="Wakisi",
        )
        self.assertEqual(farmer.public_name, "plainfarmer")

    def test_cooperative_is_none_without_membership(self):
        self.assertIsNone(self.farmer.cooperative)
        self.assertFalse(self.farmer.has_cooperative)

    def test_cooperative_reflects_active_membership_only(self):
        CooperativeMembership.objects.create(
            farmer=self.farmer, cooperative=self.coop,
            status=CooperativeMembership.Status.PENDING,
        )
        self.assertIsNone(self.farmer.cooperative)
        self.assertFalse(self.farmer.has_cooperative)

        membership = CooperativeMembership.objects.filter(
            farmer=self.farmer
        ).first()
        membership.status = CooperativeMembership.Status.ACTIVE
        membership.save(update_fields=["status"])
        self.farmer.refresh_from_db()
        self.assertEqual(self.farmer.cooperative, self.coop)
        self.assertTrue(self.farmer.has_cooperative)

    def test_primary_commodities_link(self):
        self.farmer.primary_commodities.add(self.commodity)
        self.assertIn(
            self.commodity, self.farmer.primary_commodities.all()
        )
        self.assertIn(
            self.farmer, self.commodity.interested_farmers.all()
        )

    def test_str_returns_public_name(self):
        self.assertEqual(str(self.farmer), "Peter Muwonge")

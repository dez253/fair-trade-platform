"""Tests for Module 3: commodity management.

Covers the public commodity list, admin-only CRUD/toggling, and the
role enforcement around commodity administration.
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from commodities.models import Commodity, Unit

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


class CommodityFixtureMixin:
    @classmethod
    def setUpTestData(cls):
        cls.unit = Unit.objects.create(name="Kilogram", symbol="kg")
        cls.bag = Unit.objects.create(name="Bag", symbol="bag")
        cls.maize = Commodity.objects.create(
            name="Maize", category="CEREALS", default_unit=cls.unit,
            description="Dry maize grain.",
        )
        cls.beans = Commodity.objects.create(
            name="Beans", category="LEGUMES", default_unit=cls.unit,
        )
        cls.retired = Commodity.objects.create(
            name="Retired Crop", category="OTHER", default_unit=cls.unit,
            is_active=False,
        )
        cls.admin_user = make_user("commadmin", role=User.Role.ADMIN)
        cls.farmer_user = make_user("commfarmer")
        cls.officer_user = make_user("commofficer", role=User.Role.OFFICER)


class PublicListTests(CommodityFixtureMixin, TestCase):
    """Anyone can browse the commodity catalogue."""

    def test_list_page_renders(self):
        response = self.client.get(reverse("commodities:list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commodities/list.html")

    def test_list_shows_active_commodities(self):
        response = self.client.get(reverse("commodities:list"))
        self.assertContains(response, self.maize.name)
        self.assertContains(response, self.beans.name)

    def test_list_hides_inactive_commodities(self):
        response = self.client.get(reverse("commodities:list"))
        self.assertNotContains(response, self.retired.name)


class CommodityManageTests(CommodityFixtureMixin, TestCase):
    """Admin-only commodity management views."""

    def test_manage_requires_login(self):
        response = self.client.get(reverse("commodities:manage"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_manage_rejects_farmer(self):
        self.client.login(username="commfarmer", password=PASSWORD)
        response = self.client.get(reverse("commodities:manage"))
        self.assertEqual(response.status_code, 403)

    def test_manage_rejects_officer(self):
        self.client.login(username="commofficer", password=PASSWORD)
        response = self.client.get(reverse("commodities:manage"))
        self.assertEqual(response.status_code, 403)

    def test_manage_renders_for_admin_including_inactive(self):
        self.client.login(username="commadmin", password=PASSWORD)
        response = self.client.get(reverse("commodities:manage"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commodities/manage.html")
        self.assertContains(response, self.retired.name)


class CommodityCreateEditTests(CommodityFixtureMixin, TestCase):
    """Creating and editing commodities (admin only)."""

    def test_create_get_renders_form(self):
        self.client.login(username="commadmin", password=PASSWORD)
        response = self.client.get(reverse("commodities:create"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "commodities/form.html")

    def test_create_commodity(self):
        self.client.login(username="commadmin", password=PASSWORD)
        response = self.client.post(
            reverse("commodities:create"),
            {
                "name": "Irish Potatoes",
                "category": "ROOTS",
                "default_unit": str(self.unit.pk),
                "description": "Fresh Irish potatoes.",
                "is_active": "on",
            },
        )
        self.assertRedirects(response, reverse("commodities:manage"))
        commodity = Commodity.objects.get(name="Irish Potatoes")
        self.assertEqual(commodity.category, "ROOTS")
        self.assertTrue(commodity.is_active)
        self.assertEqual(commodity.slug, "irish-potatoes")

    def test_create_generates_unique_slugs(self):
        self.client.login(username="commadmin", password=PASSWORD)
        for name in ("Maize Special", "Maize Special!"):
            self.client.post(
                reverse("commodities:create"),
                {
                    "name": name,
                    "category": "CEREALS",
                    "default_unit": str(self.unit.pk),
                    "is_active": "on",
                },
            )
        slugs = list(
            Commodity.objects.filter(
                name__in=["Maize Special", "Maize Special!"]
            ).values_list("slug", flat=True)
        )
        self.assertEqual(len(slugs), 2)
        self.assertEqual(len(set(slugs)), 2)

    def test_farmer_cannot_create_commodity(self):
        self.client.login(username="commfarmer", password=PASSWORD)
        response = self.client.post(
            reverse("commodities:create"),
            {
                "name": "Sneaky Crop",
                "category": "OTHER",
                "default_unit": str(self.unit.pk),
            },
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(Commodity.objects.filter(name="Sneaky Crop").exists())

    def test_edit_commodity(self):
        self.client.login(username="commadmin", password=PASSWORD)
        response = self.client.post(
            reverse("commodities:edit", args=[self.maize.pk]),
            {
                "name": "Maize (Grain)",
                "category": "CEREALS",
                "default_unit": str(self.unit.pk),
                "description": "Updated description.",
                "is_active": "on",
            },
        )
        self.assertRedirects(response, reverse("commodities:manage"))
        self.maize.refresh_from_db()
        self.assertEqual(self.maize.name, "Maize (Grain)")
        self.assertEqual(self.maize.description, "Updated description.")


class CommodityToggleTests(CommodityFixtureMixin, TestCase):
    """Activation toggling instead of deletion."""

    def setUp(self):
        self.url = reverse("commodities:toggle", args=[self.maize.pk])

    def test_toggle_requires_post(self):
        self.client.login(username="commadmin", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("commodities:manage"))
        self.maize.refresh_from_db()
        self.assertTrue(self.maize.is_active)

    def test_toggle_deactivates_and_reactivates(self):
        self.client.login(username="commadmin", password=PASSWORD)
        response = self.client.post(self.url)
        self.assertRedirects(response, reverse("commodities:manage"))
        self.maize.refresh_from_db()
        self.assertFalse(self.maize.is_active)
        # Deactivated commodity disappears from the public catalogue.
        public = self.client.get(reverse("commodities:list"))
        self.assertNotContains(public, "Maize")

        self.client.post(self.url)
        self.maize.refresh_from_db()
        self.assertTrue(self.maize.is_active)

    def test_farmer_cannot_toggle(self):
        self.client.login(username="commfarmer", password=PASSWORD)
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 403)
        self.maize.refresh_from_db()
        self.assertTrue(self.maize.is_active)

    def test_inactive_commodity_excluded_from_listing_form(self):
        """Deactivated commodities can't be chosen in new listings."""
        self.client.login(username="commadmin", password=PASSWORD)
        self.client.post(self.url)
        from marketplace.forms import ProduceListingForm

        form = ProduceListingForm()
        self.assertIn(self.beans, form.fields["commodity"].queryset)
        self.assertNotIn(self.maize, form.fields["commodity"].queryset)


class UnitModelTests(CommodityFixtureMixin, TestCase):
    """Unit display helpers."""

    def test_unit_str_includes_symbol(self):
        self.assertEqual(str(self.unit), "Kilogram (kg)")

    def test_commodity_str_is_name(self):
        self.assertEqual(str(self.maize), "Maize")

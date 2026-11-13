"""Smoke tests for Phase 1: project setup and base templates.

These tests verify that the project boots, the homepage renders, static
files resolve and the custom user model behaves as expected.
"""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class HomepageTests(TestCase):
    """The public homepage must render without authentication."""

    def test_homepage_returns_200(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)

    def test_homepage_uses_expected_template(self):
        response = self.client.get(reverse("home"))
        self.assertTemplateUsed(response, "home.html")
        self.assertTemplateUsed(response, "base.html")

    def test_homepage_contains_key_sections(self):
        response = self.client.get(reverse("home"))
        for section in ["marketplace", "prices", "how-it-works"]:
            self.assertContains(response, f'id="{section}"')

    def test_homepage_shows_ugx_currency(self):
        response = self.client.get(reverse("home"))
        self.assertContains(response, "UGX")


class ErrorPageTests(TestCase):
    """Custom error pages render correctly."""

    def test_404_page_renders(self):
        response = self.client.get("/this-page-does-not-exist/")
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")


class CustomUserModelTests(TestCase):
    """Verify the custom user model created before the first migration."""

    def test_create_user_with_role(self):
        user = User.objects.create_user(
            username="farmer1",
            email="farmer1@example.com",
            password="TestPass123!",
            role=User.Role.FARMER,
        )
        self.assertTrue(user.check_password("TestPass123!"))
        self.assertTrue(user.is_farmer)
        self.assertFalse(user.is_buyer)
        self.assertEqual(str(user), "farmer1 (Farmer)")

    def test_role_defaults_to_farmer(self):
        user = User.objects.create_user(
            username="defaultrole",
            email="default@example.com",
            password="TestPass123!",
        )
        self.assertEqual(user.role, User.Role.FARMER)

    def test_email_is_unique(self):
        User.objects.create_user(
            username="user_a",
            email="dup@example.com",
            password="TestPass123!",
        )
        with self.assertRaises(Exception):
            User.objects.create_user(
                username="user_b",
                email="dup@example.com",
                password="TestPass123!",
            )

    def test_role_helpers(self):
        buyer = User.objects.create_user(
            username="buyer1",
            email="buyer1@example.com",
            password="TestPass123!",
            role=User.Role.BUYER,
        )
        self.assertTrue(buyer.is_buyer)
        self.assertFalse(buyer.is_farmer)
        self.assertFalse(buyer.is_officer)
        self.assertFalse(buyer.is_admin_role)

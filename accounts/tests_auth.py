"""Tests for Module 1: authentication, roles, profiles and dashboards.

Covers registration, verification, login/logout, password reset,
role-based dashboard access and server-side permission enforcement.
"""
from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

VALID_REGISTER = {
    "username": "testfarmer",
    "first_name": "Test",
    "last_name": "Farmer",
    "email": "testfarmer@example.com",
    "phone_number": "+256771234567",
    "role": User.Role.FARMER,
    "password1": "Str0ngPass!2026",
    "password2": "Str0ngPass!2026",
    "terms": "on",
}


def make_user(username="demo", role=User.Role.FARMER, verified=True, **extra):
    defaults = {
        "email": f"{username}@example.com",
        "password": "Str0ngPass!2026",
        "role": role,
        "is_verified": verified,
    }
    defaults.update(extra)
    return User.objects.create_user(username=username, **defaults)


class RegistrationTests(TestCase):
    """Module 1: registration and account verification."""

    def test_register_page_renders(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/register.html")

    def test_register_creates_unverified_user(self):
        response = self.client.post(reverse("accounts:register"), VALID_REGISTER)
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="testfarmer")
        self.assertFalse(user.is_verified)
        self.assertEqual(user.role, User.Role.FARMER)
        self.assertEqual(user.email, "testfarmer@example.com")

    def test_register_hashes_password(self):
        self.client.post(reverse("accounts:register"), VALID_REGISTER)
        user = User.objects.get(username="testfarmer")
        self.assertTrue(user.check_password("Str0ngPass!2026"))
        self.assertNotIn("Str0ngPass!2026", user.password)

    def test_register_sends_verification_email(self):
        self.client.post(reverse("accounts:register"), VALID_REGISTER)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Verify your FairTradeUG account", mail.outbox[0].subject)
        self.assertIn("testfarmer@example.com", mail.outbox[0].to)

    def test_register_rejects_password_mismatch(self):
        data = VALID_REGISTER.copy()
        data["password2"] = "DifferentPass1!"
        response = self.client.post(reverse("accounts:register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "The two password fields didn")
        self.assertFalse(User.objects.filter(username="testfarmer").exists())

    def test_register_rejects_duplicate_email(self):
        make_user(username="existing", email="testfarmer@example.com")
        response = self.client.post(reverse("accounts:register"), VALID_REGISTER)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="testfarmer").exists())

    def test_register_rejects_invalid_phone(self):
        data = VALID_REGISTER.copy()
        data["phone_number"] = "12345"
        response = self.client.post(reverse("accounts:register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "valid Ugandan number")
        self.assertFalse(User.objects.filter(username="testfarmer").exists())

    def test_register_rejects_missing_terms(self):
        data = VALID_REGISTER.copy()
        data.pop("terms")
        response = self.client.post(reverse("accounts:register"), data)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username="testfarmer").exists())

    def test_verification_link_activates_account(self):
        self.client.post(reverse("accounts:register"), VALID_REGISTER)
        body = mail.outbox[0].body
        path = body.split("http://testserver", 1)[1].split()[0]
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(username="testfarmer")
        self.assertTrue(user.is_verified)

    def test_invalid_verification_link_fails(self):
        response = self.client.get(
            reverse("accounts:verify", args=["baduid", "badtoken"])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(User.objects.filter(username="testfarmer").exists())


class LoginTests(TestCase):
    """Module 1: login, logout and verification gating."""

    def setUp(self):
        self.user = make_user(username="farmer1")

    def test_login_page_renders(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/login.html")

    def test_login_with_username(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "farmer1", "password": "Str0ngPass!2026"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("accounts:farmer_dashboard"))

    def test_login_with_email(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "farmer1@example.com", "password": "Str0ngPass!2026"},
        )
        self.assertEqual(response.status_code, 302)

    def test_login_rejects_wrong_password(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "farmer1", "password": "WrongPass1!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_unverified_user_cannot_login(self):
        self.user.is_verified = False
        self.user.save()
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "farmer1", "password": "Str0ngPass!2026"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "not verified yet")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.get(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

    def test_logout_post_ends_session(self):
        self.client.login(username="farmer1", password="Str0ngPass!2026")
        response = self.client.post(reverse("accounts:logout"))
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("_auth_user_id", self.client.session)


class PasswordResetTests(TestCase):
    """Module 1: password reset flow."""

    def setUp(self):
        self.user = make_user(username="resetme")

    def test_reset_request_sends_email(self):
        response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": "resetme@example.com"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Reset your FairTradeUG password", mail.outbox[0].subject)

    def test_reset_unknown_email_sends_nothing(self):
        response = self.client.post(
            reverse("accounts:password_reset"),
            {"email": "nobody@example.com"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 0)

    def test_full_reset_flow_changes_password(self):
        self.client.post(
            reverse("accounts:password_reset"),
            {"email": "resetme@example.com"},
        )
        body = mail.outbox[0].body
        path = body.split("http://testserver", 1)[1].split()[0]
        # Step 1: confirm page sets a session marker.
        response = self.client.get(path)
        self.assertEqual(response.status_code, 302)
        # Step 2: submit the new password.
        response = self.client.post(
            response.url,
            {"new_password1": "N3wPass!Secure", "new_password2": "N3wPass!Secure"},
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("N3wPass!Secure"))


class DashboardAccessTests(TestCase):
    """Module 1: role-based dashboards and server-side enforcement."""

    def setUp(self):
        self.farmer = make_user(username="f1", role=User.Role.FARMER)
        self.buyer = make_user(username="b1", role=User.Role.BUYER)
        self.officer = make_user(username="o1", role=User.Role.OFFICER)
        self.admin = make_user(username="a1", role=User.Role.ADMIN)

    def _login(self, user):
        self.client.logout()
        self.client.login(username=user.username, password="Str0ngPass!2026")

    def test_anonymous_redirected_to_login(self):
        for name in (
            "accounts:farmer_dashboard",
            "accounts:buyer_dashboard",
            "accounts:cooperative_dashboard",
            "accounts:admin_dashboard",
        ):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn(reverse("accounts:login"), response.url, name)

    def test_farmer_sees_own_dashboard(self):
        self._login(self.farmer)
        response = self.client.get(reverse("accounts:farmer_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "farmer/dashboard.html")

    def test_farmer_forbidden_from_admin_dashboard(self):
        self._login(self.farmer)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_buyer_forbidden_from_farmer_dashboard(self):
        self._login(self.buyer)
        response = self.client.get(reverse("accounts:farmer_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_officer_forbidden_from_buyer_dashboard(self):
        self._login(self.officer)
        response = self.client.get(reverse("accounts:buyer_dashboard"))
        self.assertEqual(response.status_code, 403)

    def test_admin_sees_admin_dashboard(self):
        self._login(self.admin)
        response = self.client.get(reverse("accounts:admin_dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "admin/dashboard.html")
        # Real counts from the database (total users created in setUp).
        self.assertEqual(response.context["total_users"], 4)

    def test_role_redirect_lands_on_correct_dashboard(self):
        cases = [
            (self.farmer, "accounts:farmer_dashboard"),
            (self.buyer, "accounts:buyer_dashboard"),
            (self.officer, "accounts:cooperative_dashboard"),
            (self.admin, "accounts:admin_dashboard"),
        ]
        for user, expected in cases:
            self._login(user)
            response = self.client.get(reverse("accounts:redirect_by_role"))
            self.assertEqual(response.status_code, 302, user.username)
            self.assertEqual(response.url, reverse(expected), user.username)

    def test_profile_page_requires_login(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)


class ProfileTests(TestCase):
    """Module 1: profile management."""

    def setUp(self):
        self.user = make_user(username="pro1", first_name="Old", last_name="Name")
        self.client.login(username="pro1", password="Str0ngPass!2026")

    def test_profile_renders(self):
        response = self.client.get(reverse("accounts:profile"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "accounts/profile.html")

    def test_profile_update_saves(self):
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "New",
                "last_name": "Name",
                "email": "pro1@example.com",
                "phone_number": "0771234567",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "New")
        self.assertEqual(self.user.phone_number, "0771234567")

    def test_profile_rejects_invalid_phone(self):
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "New",
                "last_name": "Name",
                "email": "pro1@example.com",
                "phone_number": "not-a-phone",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "valid Ugandan number")

    def test_profile_cannot_take_other_users_email(self):
        make_user(username="other", email="taken@example.com")
        response = self.client.post(
            reverse("accounts:profile"),
            {
                "first_name": "New",
                "last_name": "Name",
                "email": "taken@example.com",
                "phone_number": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "already uses this email")

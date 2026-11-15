"""Tests for the login brute-force throttle and redirect safety.

Covers the attempt recorder, the per (identifier, IP) lockout rule,
the 429 response that blocks even correct passwords while locked, the
counter being cleared by a successful login, and the `?next=` open
redirect guard.
"""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils import timezone

from accounts import throttling
from accounts.models import LoginAttempt

User = get_user_model()


class ThrottleHelperTests(TestCase):
    """Unit tests for accounts.throttling."""

    def setUp(self):
        self.factory = RequestFactory()
        self.request = self.factory.post("/accounts/login/")

    def test_lockout_zero_below_the_limit(self):
        for _ in range(throttling.FAILURE_LIMIT - 1):
            throttling.record_attempt(
                self.request, "farmer1", successful=False
            )
        self.assertEqual(
            throttling.lockout_remaining(self.request, "farmer1"), 0
        )

    def test_lockout_engages_at_the_limit(self):
        for _ in range(throttling.FAILURE_LIMIT):
            throttling.record_attempt(
                self.request, "farmer1", successful=False
            )
        remaining = throttling.lockout_remaining(self.request, "farmer1")
        self.assertGreater(remaining, 0)
        self.assertLessEqual(remaining, throttling.WINDOW.total_seconds())

    def test_identifiers_are_normalized(self):
        self.assertEqual(
            throttling.normalize_identifier("  Farmer1@Example.COM "),
            "farmer1@example.com",
        )
        self.assertEqual(throttling.normalize_identifier(None), "")

    def test_lockout_is_scoped_to_identifier_and_ip(self):
        for _ in range(throttling.FAILURE_LIMIT):
            throttling.record_attempt(
                self.request, "victim", successful=False
            )
        self.assertGreater(
            throttling.lockout_remaining(self.request, "victim"), 0
        )
        # A different identifier from the same IP is unaffected.
        self.assertEqual(
            throttling.lockout_remaining(self.request, "someone_else"), 0
        )

    def test_success_clears_failures_for_that_pair(self):
        for _ in range(throttling.FAILURE_LIMIT - 1):
            throttling.record_attempt(
                self.request, "farmer1", successful=False
            )
        throttling.record_attempt(self.request, "farmer1", successful=True)
        self.assertEqual(
            LoginAttempt.objects.filter(
                identifier="farmer1", successful=False
            ).count(),
            0,
        )
        self.assertEqual(
            throttling.lockout_remaining(self.request, "farmer1"), 0
        )

    def test_old_attempts_are_pruned(self):
        stale = LoginAttempt.objects.create(
            identifier="old", ip_address="127.0.0.1", successful=False
        )
        LoginAttempt.objects.filter(pk=stale.pk).update(
            created_at=timezone.now() - timedelta(days=31)
        )
        throttling.record_attempt(
            self.request, "farmer1", successful=False
        )
        self.assertFalse(LoginAttempt.objects.filter(pk=stale.pk).exists())
        self.assertEqual(LoginAttempt.objects.count(), 1)


class LoginThrottleViewTests(TestCase):
    """The login view must refuse attempts once the limit is reached."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="throttle_farmer",
            email="throttle_farmer@example.com",
            password="Str0ngPass!2026",
            role=User.Role.FARMER,
            is_verified=True,
        )

    def attempt(self, username, password="WrongPass1!", next_qs=""):
        return self.client.post(
            reverse("accounts:login") + next_qs,
            {"username": username, "password": password},
        )

    def test_normal_login_still_works(self):
        response = self.attempt(
            "throttle_farmer", password="Str0ngPass!2026"
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            LoginAttempt.objects.filter(successful=True).count(), 1
        )

    def test_failed_attempts_are_recorded(self):
        self.attempt("THROTTLE_FARMER")
        attempt = LoginAttempt.objects.get()
        self.assertFalse(attempt.successful)
        # Stored lower-cased so the counter matches across casings.
        self.assertEqual(attempt.identifier, "throttle_farmer")
        self.assertEqual(attempt.ip_address, "127.0.0.1")

    def test_sixth_failure_is_locked_out(self):
        for _ in range(throttling.FAILURE_LIMIT):
            response = self.attempt("throttle_farmer")
            self.assertEqual(response.status_code, 200)
        response = self.attempt("throttle_farmer")
        self.assertEqual(response.status_code, 429)
        self.assertContains(
            response,
            "Too many failed login attempts",
            status_code=429,
        )
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_lockout_blocks_even_the_correct_password(self):
        for _ in range(throttling.FAILURE_LIMIT):
            self.attempt("throttle_farmer")
        response = self.attempt(
            "throttle_farmer", password="Str0ngPass!2026"
        )
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("_auth_user_id", self.client.session)
        # The lockout itself is not recorded as another attempt.
        self.assertEqual(
            LoginAttempt.objects.filter(successful=True).count(), 0
        )

    def test_other_identifiers_are_not_locked(self):
        User.objects.create_user(
            username="innocent_buyer",
            email="innocent_buyer@example.com",
            password="Str0ngPass!2026",
            role=User.Role.BUYER,
            is_verified=True,
        )
        for _ in range(throttling.FAILURE_LIMIT):
            self.attempt("throttle_farmer")
        response = self.attempt(
            "innocent_buyer", password="Str0ngPass!2026"
        )
        self.assertEqual(response.status_code, 302)

    def test_successful_login_clears_the_counter(self):
        for _ in range(throttling.FAILURE_LIMIT - 1):
            self.attempt("throttle_farmer")
        response = self.attempt(
            "throttle_farmer", password="Str0ngPass!2026"
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            LoginAttempt.objects.filter(
                identifier="throttle_farmer", successful=False
            ).count(),
            0,
        )
        # And the user can fail again without being locked out.
        self.client.logout()
        for _ in range(throttling.FAILURE_LIMIT - 1):
            response = self.attempt("throttle_farmer")
            self.assertEqual(response.status_code, 200)


class NextRedirectSafetyTests(TestCase):
    """`?next=` must never send a fresh login off-site."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="redirect_farmer",
            email="redirect_farmer@example.com",
            password="Str0ngPass!2026",
            role=User.Role.FARMER,
            is_verified=True,
        )

    def login_with_next(self, next_value):
        return self.client.post(
            reverse("accounts:login") + f"?next={next_value}",
            {"username": "redirect_farmer", "password": "Str0ngPass!2026"},
        )

    def test_off_site_next_is_ignored(self):
        response = self.login_with_next("https://evil.example.com/steal")
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("evil.example.com", response.url)
        self.assertEqual(response.url, self.user.dashboard_url)

    def test_protocol_relative_next_is_ignored(self):
        response = self.login_with_next("//evil.example.com/steal")
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("evil.example.com", response.url)

    def test_local_next_is_followed(self):
        response = self.login_with_next("/notifications/")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/notifications/")

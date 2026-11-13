"""Tests for Module 2: cooperative directory, membership workflow and
officer management views.

Covers the public directory, the join-request lifecycle
(PENDING -> ACTIVE/REJECTED), one-membership rules and server-side
role enforcement for cooperative officers.
"""
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from cooperatives.models import (
    Cooperative,
    CooperativeMembership,
    CooperativeOfficer,
)
from farmers.models import Farmer

User = get_user_model()

PASSWORD = "Str0ngPass!2026"


def make_user(username, role=User.Role.FARMER, verified=True, **extra):
    defaults = {
        "email": f"{username}@example.com",
        "password": PASSWORD,
        "role": role,
        "is_verified": verified,
    }
    defaults.update(extra)
    return User.objects.create_user(username=username, **defaults)


class CoopFixtureMixin:
    """Shared cooperative / farmer / officer fixtures."""

    @classmethod
    def setUpTestData(cls):
        cls.coop = Cooperative.objects.create(
            name="Mukono Fresh Produce Cooperative Society",
            registration_number="REG-COOP-001",
            district="Mukono",
            sub_county="Kajjansi",
            phone="+256771000111",
            email="office@mukono.example.com",
            description="Farmers trading maize and beans.",
            is_active=True,
        )
        cls.inactive_coop = Cooperative.objects.create(
            name="Retired Cooperative",
            registration_number="REG-COOP-002",
            district="Mukono",
            is_active=False,
        )
        cls.coop2 = Cooperative.objects.create(
            name="Kayunga Maize Producers Group",
            registration_number="REG-COOP-003",
            district="Kayunga",
        )

        cls.farmer_user = make_user("coopfarmer", first_name="Grace",
                                    last_name="Nakato")
        cls.farmer = Farmer.objects.create(
            user=cls.farmer_user, district="Mukono", sub_county="Kajjansi",
        )
        cls.officer_user = make_user("coopofficer", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer_user, cooperative=cls.coop,
            title="Secretary",
        )
        cls.officer2_user = make_user("coopofficer2", role=User.Role.OFFICER)
        CooperativeOfficer.objects.create(
            user=cls.officer2_user, cooperative=cls.coop2,
        )
        cls.buyer_user = make_user("coopbuyer", role=User.Role.BUYER)

    @classmethod
    def make_membership(cls, farmer, coop,
                        status=CooperativeMembership.Status.PENDING):
        return CooperativeMembership.objects.create(
            farmer=farmer, cooperative=coop, status=status,
        )


# ---------------------------------------------------------------------
# Public directory
# ---------------------------------------------------------------------
class CooperativeDirectoryTests(CoopFixtureMixin, TestCase):
    """Public list and detail pages."""

    def test_list_page_renders(self):
        response = self.client.get(reverse("cooperatives:list"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "cooperatives/list.html")
        self.assertContains(response, self.coop.name)
        self.assertContains(response, self.coop2.name)

    def test_list_hides_inactive_cooperatives(self):
        response = self.client.get(reverse("cooperatives:list"))
        self.assertNotContains(response, self.inactive_coop.name)

    def test_list_search_by_name(self):
        response = self.client.get(
            reverse("cooperatives:list"), {"q": "Kayunga"}
        )
        self.assertContains(response, self.coop2.name)
        self.assertNotContains(response, self.coop.name)

    def test_detail_page_renders(self):
        response = self.client.get(
            reverse("cooperatives:detail", args=[self.coop.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "cooperatives/detail.html")
        self.assertContains(response, self.coop.registration_number)

    def test_detail_404_for_inactive(self):
        response = self.client.get(
            reverse("cooperatives:detail", args=[self.inactive_coop.pk])
        )
        self.assertEqual(response.status_code, 404)

    def test_detail_does_not_leak_contact_details(self):
        response = self.client.get(
            reverse("cooperatives:detail", args=[self.coop.pk])
        )
        self.assertNotContains(response, self.coop.phone)
        self.assertNotContains(response, self.coop.email)


# ---------------------------------------------------------------------
# Joining (farmer side)
# ---------------------------------------------------------------------
class JoinCooperativeTests(CoopFixtureMixin, TestCase):
    """Membership request creation and duplicate prevention."""

    def setUp(self):
        self.url = reverse("cooperatives:join")

    def test_requires_login(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse("accounts:login"), response.url)

    def test_rejects_non_farmer_role(self):
        self.client.login(username="coopbuyer", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 403)

    def test_get_renders_form_with_available_cooperatives(self):
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "cooperatives/join.html")
        form = response.context["form"]
        self.assertIn(self.coop, form.fields["cooperative"].queryset)
        self.assertNotIn(self.inactive_coop,
                         form.fields["cooperative"].queryset)

    def test_post_creates_pending_membership(self):
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.post(
            self.url,
            {"cooperative": str(self.coop.pk), "message": "I grow maize."},
        )
        self.assertRedirects(response, reverse("farmers:profile"))
        membership = CooperativeMembership.objects.get(farmer=self.farmer)
        self.assertEqual(membership.status,
                         CooperativeMembership.Status.PENDING)
        self.assertEqual(membership.cooperative, self.coop)
        self.assertEqual(membership.notes, "I grow maize.")

    def test_duplicate_request_is_blocked(self):
        self.make_membership(self.farmer, self.coop)
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.post(
            self.url, {"cooperative": str(self.coop.pk)}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            CooperativeMembership.objects.filter(farmer=self.farmer).count(),
            1,
        )

    def test_member_with_active_membership_is_redirected(self):
        self.make_membership(
            self.farmer, self.coop,
            status=CooperativeMembership.Status.ACTIVE,
        )
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.get(self.url)
        self.assertRedirects(response, reverse("farmers:profile"))

    def test_inactive_cooperative_not_selectable(self):
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.post(
            self.url, {"cooperative": str(self.inactive_coop.pk)}
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            CooperativeMembership.objects.filter(
                cooperative=self.inactive_coop
            ).exists()
        )


# ---------------------------------------------------------------------
# Officer management
# ---------------------------------------------------------------------
class OfficerDashboardTests(CoopFixtureMixin, TestCase):
    """Officer dashboard: role gating and cooperative scoping."""

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.pending_member = cls.make_membership(cls.farmer, cls.coop)
        cls.other_farmer_user = make_user("otherfarmer")
        cls.other_farmer = Farmer.objects.create(
            user=cls.other_farmer_user, district="Kayunga",
            sub_county="Kayunga Town Council",
        )
        cls.pending_elsewhere = cls.make_membership(
            cls.other_farmer, cls.coop2
        )

    def test_requires_login(self):
        response = self.client.get(
            reverse("cooperatives:officer_dashboard")
        )
        self.assertEqual(response.status_code, 302)

    def test_rejects_farmer_role(self):
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.get(
            reverse("cooperatives:officer_dashboard")
        )
        self.assertEqual(response.status_code, 403)

    def test_officer_without_cooperative_gets_403(self):
        make_user("unassigned", role=User.Role.OFFICER)
        self.client.login(username="unassigned", password=PASSWORD)
        response = self.client.get(
            reverse("cooperatives:officer_dashboard")
        )
        self.assertEqual(response.status_code, 403)
        self.assertTemplateUsed(response, "cooperatives/officer_none.html")

    def test_dashboard_scoped_to_own_cooperative(self):
        self.client.login(username="coopofficer", password=PASSWORD)
        response = self.client.get(
            reverse("cooperatives:officer_dashboard")
        )
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(
            response, "cooperatives/officer_dashboard.html"
        )
        pending = list(response.context["pending_members"])
        self.assertIn(self.pending_member, pending)
        self.assertNotIn(self.pending_elsewhere, pending)
        self.assertEqual(response.context["cooperative"], self.coop)


class MembershipDecisionTests(CoopFixtureMixin, TestCase):
    """Approve / reject transitions for membership requests."""

    def setUp(self):
        self.membership = self.make_membership(self.farmer, self.coop)

    def _decide(self, action, user="coopofficer"):
        self.client.login(username=user, password=PASSWORD)
        return self.client.post(
            reverse(
                "cooperatives:decide_membership",
                args=[self.membership.pk, action],
            )
        )

    def test_approve_makes_membership_active(self):
        response = self._decide("approve")
        self.assertRedirects(
            response, reverse("cooperatives:officer_dashboard")
        )
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.status,
                         CooperativeMembership.Status.ACTIVE)
        self.assertEqual(self.membership.decided_by, self.officer_user)
        self.assertIsNotNone(self.membership.decided_at)

    def test_reject_marks_membership_rejected(self):
        response = self._decide("reject")
        self.assertRedirects(
            response, reverse("cooperatives:officer_dashboard")
        )
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.status,
                         CooperativeMembership.Status.REJECTED)
        self.assertEqual(self.membership.decided_by, self.officer_user)

    def test_decide_requires_post(self):
        self.client.login(username="coopofficer", password=PASSWORD)
        response = self.client.get(
            reverse(
                "cooperatives:decide_membership",
                args=[self.membership.pk, "approve"],
            )
        )
        self.assertRedirects(
            response, reverse("cooperatives:officer_dashboard")
        )
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.status,
                         CooperativeMembership.Status.PENDING)

    def test_officer_cannot_decide_other_cooperatives_request(self):
        other_farmer = Farmer.objects.create(
            user=make_user("thirdfarmer"),
            district="Kayunga",
            sub_county="Bbaale",
        )
        other_request = self.make_membership(other_farmer, self.coop2)
        self.client.login(username="coopofficer", password=PASSWORD)
        response = self.client.post(
            reverse(
                "cooperatives:decide_membership",
                args=[other_request.pk, "approve"],
            )
        )
        self.assertEqual(response.status_code, 404)
        other_request.refresh_from_db()
        self.assertEqual(other_request.status,
                         CooperativeMembership.Status.PENDING)

    def test_non_officer_gets_403(self):
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.post(
            reverse(
                "cooperatives:decide_membership",
                args=[self.membership.pk, "approve"],
            )
        )
        self.assertEqual(response.status_code, 403)
        self.membership.refresh_from_db()
        self.assertEqual(self.membership.status,
                         CooperativeMembership.Status.PENDING)

    def test_cannot_approve_farmer_active_elsewhere(self):
        # The farmer already holds an active membership elsewhere.
        other_coop_farmer = Farmer.objects.create(
            user=make_user("alreadyin"),
            district="Mukono",
            sub_county="Wakisi",
        )
        self.make_membership(
            other_coop_farmer, self.coop2,
            status=CooperativeMembership.Status.ACTIVE,
        )
        request2 = self.make_membership(other_coop_farmer, self.coop)
        self.client.login(username="coopofficer", password=PASSWORD)
        response = self.client.post(
            reverse(
                "cooperatives:decide_membership",
                args=[request2.pk, "approve"],
            )
        )
        self.assertRedirects(
            response, reverse("cooperatives:officer_dashboard")
        )
        request2.refresh_from_db()
        self.assertEqual(request2.status,
                         CooperativeMembership.Status.PENDING)

    def test_cannot_decide_already_decided_request(self):
        self.membership.status = CooperativeMembership.Status.ACTIVE
        self.membership.save(update_fields=["status"])
        response = self._decide("reject")
        self.assertEqual(response.status_code, 404)


class EditCooperativeTests(CoopFixtureMixin, TestCase):
    """Officers edit their own cooperative profile."""

    def test_get_renders_form(self):
        self.client.login(username="coopofficer", password=PASSWORD)
        response = self.client.get(reverse("cooperatives:edit"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "cooperatives/edit.html")

    def test_post_updates_cooperative(self):
        self.client.login(username="coopofficer", password=PASSWORD)
        response = self.client.post(
            reverse("cooperatives:edit"),
            {
                "name": self.coop.name,
                "registration_number": self.coop.registration_number,
                "district": "Mukono",
                "sub_county": "Kajjansi",
                "phone": "+256771000111",
                "email": "office@mukono.example.com",
                "description": "Updated description.",
                "is_active": "on",
            },
        )
        self.assertRedirects(
            response, reverse("cooperatives:officer_dashboard")
        )
        self.coop.refresh_from_db()
        self.assertEqual(self.coop.description, "Updated description.")

    def test_officer_without_cooperative_is_redirected(self):
        make_user("unassigned2", role=User.Role.OFFICER)
        self.client.login(username="unassigned2", password=PASSWORD)
        response = self.client.get(
            reverse("cooperatives:edit"), follow=False
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(
            response.url, reverse("cooperatives:officer_dashboard")
        )

    def test_farmer_gets_403(self):
        self.client.login(username="coopfarmer", password=PASSWORD)
        response = self.client.get(reverse("cooperatives:edit"))
        self.assertEqual(response.status_code, 403)


# ---------------------------------------------------------------------
# Model constraints
# ---------------------------------------------------------------------
class MembershipModelTests(CoopFixtureMixin, TestCase):
    """Partial unique constraints on memberships."""

    def test_one_active_membership_per_farmer(self):
        self.make_membership(
            self.farmer, self.coop,
            status=CooperativeMembership.Status.ACTIVE,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_membership(
                    self.farmer, self.coop2,
                    status=CooperativeMembership.Status.ACTIVE,
                )

    def test_one_pending_request_per_pair(self):
        self.make_membership(self.farmer, self.coop)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.make_membership(self.farmer, self.coop)

    def test_rejected_membership_does_not_block_new_request(self):
        self.make_membership(
            self.farmer, self.coop,
            status=CooperativeMembership.Status.REJECTED,
        )
        self.make_membership(self.farmer, self.coop)
        self.assertEqual(
            CooperativeMembership.objects.filter(farmer=self.farmer).count(),
            2,
        )

    def test_member_count_counts_only_active(self):
        self.make_membership(
            self.farmer, self.coop,
            status=CooperativeMembership.Status.ACTIVE,
        )
        pending_farmer = Farmer.objects.create(
            user=make_user("pendingcount"),
            district="Mukono",
            sub_county="Wakisi",
        )
        self.make_membership(pending_farmer, self.coop)
        self.assertEqual(self.coop.member_count, 1)

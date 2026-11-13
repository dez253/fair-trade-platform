"""Farmer profiles (Module 2).

A farmer profile links a user account to their farm location and
interests. Cooperative membership is modelled in the cooperatives app.
"""
from django.db import models

from commodities.models import Commodity

UGANDA_DISTRICTS = [
    "Buikwe",
    "Bukomansimbi",
    "Butambala",
    "Gomba",
    "Kayunga",
    "Kiira",
    "Luwero",
    "Lyantonde",
    "Masaka",
    "Mityana",
    "Mpigi",
    "Mukono",
    "Nakaseke",
    "Nakasongola",
    "Rakai",
    "Sembabule",
    "Wakiso",
]


class Farmer(models.Model):
    """Profile of a farmer user account."""

    user = models.OneToOneField(
        "accounts.User",
        on_delete=models.CASCADE,
        related_name="farmer_profile",
    )
    district = models.CharField(
        max_length=50,
        choices=[(d, d) for d in UGANDA_DISTRICTS],
        default="Mukono",
    )
    sub_county = models.CharField(
        max_length=80,
        help_text="e.g. Kajjansi, Wakisi, Nagojje.",
    )
    parish = models.CharField(max_length=80, blank=True)
    land_size_acres = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Approximate farmland size in acres (optional).",
    )
    primary_commodities = models.ManyToManyField(
        Commodity,
        blank=True,
        related_name="interested_farmers",
        help_text="Commodities you mainly grow.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user__username"]

    def __str__(self):
        return self.public_name

    @property
    def public_name(self):
        """Name shown on public pages (never contact details)."""
        full = self.user.get_full_name()
        return full or self.user.username

    @property
    def cooperative(self):
        """The farmer's active cooperative, or None."""
        membership = self.memberships.filter(status="ACTIVE").first()
        return membership.cooperative if membership else None

    @property
    def has_cooperative(self):
        return self.memberships.filter(status="ACTIVE").exists()

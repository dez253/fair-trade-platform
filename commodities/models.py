"""Commodities and measurement units (Module 3)."""
from django.db import models
from django.utils.text import slugify


class Unit(models.Model):
    """A measurement unit such as Kilogram (kg), Bag or Bunch."""

    name = models.CharField(max_length=50, unique=True)
    symbol = models.CharField(max_length=10, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.symbol})"


class Commodity(models.Model):
    """An agricultural commodity traded on the platform."""

    class Category(models.TextChoices):
        CEREALS = "CEREALS", "Cereals"
        LEGUMES = "LEGUMES", "Legumes"
        CASH_CROPS = "CASH_CROPS", "Cash Crops"
        FRUITS_VEG = "FRUITS_VEG", "Fruits & Vegetables"
        ROOTS = "ROOTS", "Roots & Tubers"
        OTHER = "OTHER", "Other"

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.OTHER
    )
    description = models.TextField(blank=True)
    default_unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="commodities",
        help_text="Unit used when listing this commodity.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Inactive commodities cannot be used in new listings.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)
            slug = base
            counter = 2
            while Commodity.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

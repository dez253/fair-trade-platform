"""Market intelligence: price records, fair-trade scoring and forecasting
(Modules 5-7).

- PriceRecord  — market price observations entered by officers/admins
- Forecast     — saved model predictions (price / quantity outlook)
"""
from django.conf import settings
from django.db import models
from django.utils import timezone

from commodities.models import Commodity, Unit
from farmers.models import UGANDA_DISTRICTS


class PriceRecord(models.Model):
    """One observed market price entry for a commodity.

    Records are entered by cooperative officers or administrators and
    are the only source of price/trend/prediction data on the platform.
    Nothing is ever auto-generated in production — demo values come from
    the seed command and are labelled as such.
    """

    commodity = models.ForeignKey(
        Commodity,
        on_delete=models.PROTECT,
        related_name="price_records",
    )
    district = models.CharField(
        max_length=50,
        choices=[(d, d) for d in UGANDA_DISTRICTS],
        default="Mukono",
    )
    market = models.CharField(
        max_length=120,
        blank=True,
        help_text="Market where the price was observed, e.g. Kajjansi market.",
    )
    unit = models.ForeignKey(
        Unit,
        on_delete=models.PROTECT,
        related_name="price_records",
    )
    price_per_unit = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        help_text="Price in Uganda Shillings (UGX) per unit.",
    )
    quantity_offered = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Units available at this price when recorded (optional).",
    )
    recorded_on = models.DateField(
        default=timezone.localdate,
        help_text="Date the price was observed (dd/mm/yyyy).",
    )
    notes = models.CharField(max_length=255, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="price_records_entered",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-recorded_on", "commodity__name"]
        indexes = [
            models.Index(fields=["commodity", "recorded_on"]),
            models.Index(fields=["district", "recorded_on"]),
        ]

    def __str__(self):
        return (
            f"{self.commodity.name}: {self.price_per_unit} UGX/"
            f"{self.unit.symbol} @ {self.district} ({self.recorded_on:%d/%m/%Y})"
        )


class Forecast(models.Model):
    """A saved prediction for one commodity + district + target month.

    Generated from historical PriceRecord data with scikit-learn.
    Predictions are estimates only, never live or guaranteed prices.
    """

    commodity = models.ForeignKey(
        Commodity,
        on_delete=models.PROTECT,
        related_name="forecasts",
    )
    district = models.CharField(
        max_length=50,
        choices=[(d, d) for d in UGANDA_DISTRICTS],
    )
    forecast_for = models.DateField(
        help_text="First day of the month being predicted.",
    )
    predicted_price = models.DecimalField(
        max_digits=12,
        decimal_places=0,
        help_text="Predicted average price per unit in UGX (estimate).",
    )
    predicted_quantity = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Predicted quantity offered (estimate, if enough data).",
    )
    method = models.CharField(max_length=60, default="LinearRegression")
    r2_score = models.FloatField(
        null=True, blank=True, help_text="Model fit on training records."
    )
    mae = models.FloatField(
        null=True, blank=True, help_text="Mean absolute error on training data."
    )
    n_records = models.PositiveIntegerField(
        help_text="Number of price records used for training."
    )
    trained_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="forecasts_trained",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-forecast_for", "commodity__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["commodity", "district", "forecast_for"],
                name="unique_forecast_per_pair_month",
            )
        ]
        indexes = [models.Index(fields=["forecast_for"])]

    def __str__(self):
        return (
            f"{self.commodity.name} @ {self.district}: "
            f"{self.predicted_price} UGX ({self.forecast_for:%m/%Y})"
        )

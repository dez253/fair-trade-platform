from django.contrib import admin

from .models import Forecast, PriceRecord


@admin.register(PriceRecord)
class PriceRecordAdmin(admin.ModelAdmin):
    list_display = (
        "commodity",
        "district",
        "price_per_unit",
        "unit",
        "quantity_offered",
        "recorded_on",
        "recorded_by",
    )
    list_filter = ("commodity", "district", "recorded_on")
    search_fields = ("commodity__name", "market", "notes")
    readonly_fields = ("created_at",)


@admin.register(Forecast)
class ForecastAdmin(admin.ModelAdmin):
    list_display = (
        "commodity",
        "district",
        "forecast_for",
        "predicted_price",
        "predicted_quantity",
        "method",
        "r2_score",
        "n_records",
        "created_at",
    )
    list_filter = ("method", "forecast_for", "district")
    search_fields = ("commodity__name",)
    readonly_fields = ("created_at", "r2_score", "mae", "n_records")

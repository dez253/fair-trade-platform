from django.contrib import admin

from .models import ProduceListing


@admin.register(ProduceListing)
class ProduceListingAdmin(admin.ModelAdmin):
    list_display = (
        "commodity",
        "farmer",
        "quantity_available",
        "unit",
        "price_per_unit",
        "quality_grade",
        "status",
        "available_until",
        "created_at",
    )
    list_filter = ("status", "quality_grade", "commodity")
    search_fields = ("farmer__user__username", "description")
    readonly_fields = ("reviewed_by", "reviewed_at", "created_at", "updated_at")

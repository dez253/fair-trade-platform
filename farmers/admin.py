from django.contrib import admin

from .models import Farmer


@admin.register(Farmer)
class FarmerAdmin(admin.ModelAdmin):
    list_display = ("user", "district", "sub_county", "land_size_acres", "created_at")
    list_filter = ("district",)
    search_fields = ("user__username", "user__email", "sub_county", "parish")
    filter_horizontal = ("primary_commodities",)

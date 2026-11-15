from django.contrib import admin

from .models import Dispute


@admin.register(Dispute)
class DisputeAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "category",
        "status",
        "raised_by",
        "resolved_by",
        "created_at",
    )
    list_filter = ("status", "category", "created_at")
    search_fields = (
        "description",
        "resolution",
        "order__order_number",
        "raised_by__username",
    )
    readonly_fields = ("created_at", "updated_at", "resolved_at")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            "order", "raised_by", "resolved_by"
        )

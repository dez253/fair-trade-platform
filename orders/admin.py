from django.contrib import admin

from .models import Delivery, Order, Payment


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    readonly_fields = ("recorded_at", "decided_by", "decided_at")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "buyer",
        "listing",
        "quantity",
        "unit_price",
        "status",
        "created_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("order_number", "buyer__username", "listing__commodity__name")
    readonly_fields = (
        "order_number",
        "decided_by",
        "decided_at",
        "completed_by",
        "completed_at",
        "created_at",
        "updated_at",
    )
    inlines = [PaymentInline]


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "amount",
        "method",
        "status",
        "recorded_by",
        "recorded_at",
        "decided_at",
    )
    list_filter = ("status", "method", "recorded_at")
    search_fields = ("order__order_number", "reference")
    readonly_fields = ("recorded_by", "recorded_at", "decided_by", "decided_at")


@admin.register(Delivery)
class DeliveryAdmin(admin.ModelAdmin):
    list_display = (
        "order",
        "status",
        "dispatched_at",
        "received_at",
        "updated_at",
    )
    list_filter = ("status",)
    search_fields = ("order__order_number",)
    readonly_fields = (
        "dispatched_by",
        "dispatched_at",
        "received_by",
        "received_at",
        "created_at",
        "updated_at",
    )

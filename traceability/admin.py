from django.contrib import admin

from .models import TraceBatch, TraceEvent


class TraceEventInline(admin.TabularInline):
    model = TraceEvent
    extra = 0
    readonly_fields = ("occurred_at", "recorded_by", "created_at")


@admin.register(TraceBatch)
class TraceBatchAdmin(admin.ModelAdmin):
    list_display = (
        "batch_code",
        "commodity",
        "farmer",
        "quantity",
        "quality_grade",
        "harvest_date",
        "created_at",
    )
    list_filter = ("commodity", "quality_grade", "harvest_date")
    search_fields = ("batch_code", "farmer__user__username", "commodity__name")
    readonly_fields = (
        "batch_code",
        "trace_token",
        "created_by",
        "created_at",
        "updated_at",
    )
    inlines = [TraceEventInline]


@admin.register(TraceEvent)
class TraceEventAdmin(admin.ModelAdmin):
    list_display = (
        "batch",
        "event_type",
        "occurred_at",
        "location",
        "recorded_by",
    )
    list_filter = ("event_type", "occurred_at")
    search_fields = ("batch__batch_code", "location")
    readonly_fields = ("recorded_by", "created_at")

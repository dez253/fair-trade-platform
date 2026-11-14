from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("recipient", "verb", "is_read", "actor", "created_at")
    list_filter = ("is_read", "created_at")
    search_fields = ("verb", "recipient__username")
    readonly_fields = ("created_at",)

from django.contrib import admin

from .models import Cooperative, CooperativeMembership, CooperativeOfficer


class OfficerInline(admin.TabularInline):
    model = CooperativeOfficer
    extra = 0


@admin.register(Cooperative)
class CooperativeAdmin(admin.ModelAdmin):
    list_display = ("name", "registration_number", "district", "is_active", "created_at")
    list_filter = ("district", "is_active")
    search_fields = ("name", "registration_number")
    inlines = [OfficerInline]


@admin.register(CooperativeMembership)
class CooperativeMembershipAdmin(admin.ModelAdmin):
    list_display = ("farmer", "cooperative", "status", "requested_at", "decided_at")
    list_filter = ("status", "cooperative")
    search_fields = ("farmer__user__username", "cooperative__name")
    readonly_fields = ("requested_at", "decided_at", "decided_by")


@admin.register(CooperativeOfficer)
class CooperativeOfficerAdmin(admin.ModelAdmin):
    list_display = ("user", "cooperative", "title", "created_at")
    search_fields = ("user__username", "cooperative__name")

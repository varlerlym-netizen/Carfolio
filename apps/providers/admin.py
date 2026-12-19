from django.contrib import admin

from .models import Provider, ProviderCapability, ProviderTransaction, RawProviderRecord


class ProviderCapabilityInline(admin.TabularInline):
    model = ProviderCapability
    extra = 0


@admin.register(Provider)
class ProviderAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "country", "cost_per_request", "status")
    list_filter = ("status", "country")
    search_fields = ("name", "code")
    inlines = [ProviderCapabilityInline]


@admin.register(ProviderCapability)
class ProviderCapabilityAdmin(admin.ModelAdmin):
    list_display = ("provider", "data_category", "priority")
    list_filter = ("data_category", "provider")


@admin.register(RawProviderRecord)
class RawProviderRecordAdmin(admin.ModelAdmin):
    list_display = ("provider", "vin", "request_type", "received_at")
    list_filter = ("provider",)
    search_fields = ("vin",)
    readonly_fields = ("payload", "received_at")


@admin.register(ProviderTransaction)
class ProviderTransactionAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "provider",
        "status",
        "provider_cost",
        "response_time_ms",
        "vehicle",
        "report_order",
    )
    list_filter = ("status", "provider", "created_at")
    search_fields = ("vehicle__vin",)
    date_hierarchy = "created_at"

from django.contrib import admin

from .models import Vehicle, VehicleSourceRecord


class VehicleSourceRecordInline(admin.TabularInline):
    model = VehicleSourceRecord
    extra = 0
    readonly_fields = (
        "provider",
        "data_type",
        "normalized",
        "confidence",
        "observed_at",
        "raw_record",
    )
    can_delete = False


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    list_display = ("vin", "plate", "make", "model", "year", "country", "updated_at")
    search_fields = ("vin", "plate", "make", "model")
    list_filter = ("make", "country")
    inlines = [VehicleSourceRecordInline]


@admin.register(VehicleSourceRecord)
class VehicleSourceRecordAdmin(admin.ModelAdmin):
    list_display = (
        "vehicle",
        "data_type",
        "provider",
        "confidence",
        "observed_at",
    )
    list_filter = ("data_type", "provider", "confidence")
    search_fields = ("vehicle__vin",)

from django.contrib import admin
from django.db.models import Sum
from django.utils.html import format_html

from .models import DataFeature, ReportOrder, ReportPlan, ReportPlanFeature


class ReportPlanFeatureInline(admin.TabularInline):
    model = ReportPlanFeature
    extra = 0


@admin.register(DataFeature)
class DataFeatureAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "required_data_categories")
    search_fields = ("name", "code")


@admin.register(ReportPlan)
class ReportPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "price", "is_active", "sort_order")
    list_filter = ("is_active",)
    inlines = [ReportPlanFeatureInline]


@admin.register(ReportPlanFeature)
class ReportPlanFeatureAdmin(admin.ModelAdmin):
    list_display = ("plan", "feature")
    list_filter = ("plan",)


@admin.register(ReportOrder)
class ReportOrderAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "created_at",
        "user",
        "vehicle",
        "plan",
        "status",
        "customer_price",
        "total_provider_cost",
        "contribution_display",
    )
    list_filter = ("status", "plan", "created_at")
    search_fields = ("vehicle__vin", "user__username", "user__email")
    date_hierarchy = "created_at"
    readonly_fields = ("contribution",)

    @admin.display(description="Contribution")
    def contribution_display(self, obj: ReportOrder):
        color = "green" if obj.contribution >= 0 else "red"
        return format_html(
            '<span style="color: {};">${}</span>', color, obj.contribution
        )

    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        qs = self.get_queryset(request).filter(status=ReportOrder.Status.COMPLETED)
        aggregates = qs.aggregate(
            revenue=Sum("customer_price"),
            costs=Sum("total_provider_cost"),
            margin=Sum("contribution"),
        )
        extra_context["economics"] = aggregates
        return super().changelist_view(request, extra_context=extra_context)

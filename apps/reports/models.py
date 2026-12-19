from decimal import Decimal

from django.conf import settings
from django.db import models


class DataFeature(models.Model):
    """Product feature Carfolio can show on a report (Feature layer)."""

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    required_data_categories = models.JSONField(
        default=list,
        help_text="List of ProviderCapability data_category values needed",
    )

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ReportPlan(models.Model):
    """Customer entitlement tier (Basic / Premium) with a fixed price."""

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "price"]

    def __str__(self) -> str:
        return f"{self.name} (${self.price})"


class ReportPlanFeature(models.Model):
    """Which features a report tier entitles the customer to see."""

    plan = models.ForeignKey(
        ReportPlan, on_delete=models.CASCADE, related_name="plan_features"
    )
    feature = models.ForeignKey(
        DataFeature, on_delete=models.CASCADE, related_name="plan_features"
    )

    class Meta:
        unique_together = ("plan", "feature")
        verbose_name = "report plan feature"

    def __str__(self) -> str:
        return f"{self.plan.code} → {self.feature.code}"


class ReportOrder(models.Model):
    """Paid (or mock-paid) order linking a user, vehicle, and plan."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="report_orders",
    )
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.PROTECT,
        related_name="report_orders",
    )
    plan = models.ForeignKey(
        ReportPlan, on_delete=models.PROTECT, related_name="orders"
    )
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.PENDING
    )
    customer_price = models.DecimalField(max_digits=10, decimal_places=2)
    total_provider_cost = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    contribution = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("0.00")
    )
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Order #{self.pk} {self.vehicle.vin} {self.plan.code}"

    def recalculate_contribution(self) -> None:
        self.contribution = self.customer_price - self.total_provider_cost

from django.db import models


class Provider(models.Model):
    """External data source Carfolio can purchase from."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        INACTIVE = "inactive", "Inactive"
        DEGRADED = "degraded", "Degraded"
        DOWN = "down", "Down"

    name = models.CharField(max_length=100)
    code = models.SlugField(unique=True, help_text="Stable adapter key, e.g. ntsa, qisj")
    country = models.CharField(max_length=64, blank=True)
    description = models.TextField(blank=True)
    cost_per_request = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ProviderCapability(models.Model):
    """What data categories a provider can supply (Capability layer)."""

    class DataCategory(models.TextChoices):
        IDENTITY = "identity", "Vehicle identity"
        REGISTRATION = "registration", "Registration"
        MILEAGE = "mileage", "Mileage"
        OWNERSHIP = "ownership", "Ownership"
        AUCTION = "auction", "Auction history"
        INSPECTION = "inspection", "Inspection"
        ACCIDENT = "accident", "Accident history"
        THEFT = "theft", "Theft status"

    provider = models.ForeignKey(
        Provider, on_delete=models.CASCADE, related_name="capabilities"
    )
    data_category = models.CharField(max_length=32, choices=DataCategory.choices)
    priority = models.PositiveSmallIntegerField(
        default=1, help_text="Lower number = preferred provider for this category"
    )

    class Meta:
        unique_together = ("provider", "data_category")
        ordering = ["data_category", "priority"]
        verbose_name_plural = "provider capabilities"

    def __str__(self) -> str:
        return f"{self.provider.code}:{self.data_category}"


class RawProviderRecord(models.Model):
    """Exact provider payload. Never overwrite — provenance source of truth."""

    provider = models.ForeignKey(
        Provider, on_delete=models.PROTECT, related_name="raw_records"
    )
    vin = models.CharField(max_length=32, db_index=True)
    request_type = models.CharField(max_length=64, default="search_vehicle")
    payload = models.JSONField()
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-received_at"]

    def __str__(self) -> str:
        return f"{self.provider.code} raw for {self.vin}"


class ProviderTransaction(models.Model):
    """Financial and operational ledger for each provider call or reuse."""

    class Status(models.TextChoices):
        SUCCESS = "success", "Success"
        REUSED = "reused", "Reused cached data"
        NO_DATA = "no_data", "No data"
        FAILED = "failed", "Failed"

    provider = models.ForeignKey(
        Provider, on_delete=models.PROTECT, related_name="transactions"
    )
    vehicle = models.ForeignKey(
        "vehicles.Vehicle",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="provider_transactions",
    )
    report_order = models.ForeignKey(
        "reports.ReportOrder",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="provider_transactions",
    )
    request_type = models.CharField(max_length=64, default="search_vehicle")
    status = models.CharField(max_length=20, choices=Status.choices)
    provider_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    response_time_ms = models.PositiveIntegerField(default=0)
    error_message = models.TextField(blank=True)
    raw_record = models.ForeignKey(
        RawProviderRecord,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="transactions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.provider.code} {self.status} @{self.created_at:%Y-%m-%d %H:%M}"

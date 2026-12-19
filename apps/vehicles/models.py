from django.db import models


class Vehicle(models.Model):
    """Canonical vehicle record owned by Carfolio (not provider-shaped)."""

    vin = models.CharField(max_length=32, unique=True, db_index=True)
    plate = models.CharField(max_length=32, blank=True)
    make = models.CharField(max_length=64, blank=True)
    model = models.CharField(max_length=64, blank=True)
    year = models.PositiveIntegerField(null=True, blank=True)
    country = models.CharField(max_length=64, blank=True, default="Kenya")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["vin"]

    def __str__(self) -> str:
        label = " ".join(filter(None, [str(self.year or ""), self.make, self.model])).strip()
        return f"{self.vin}" + (f" ({label})" if label else "")


class VehicleSourceRecord(models.Model):
    """Normalized observation from one provider for one data category."""

    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.CASCADE, related_name="source_records"
    )
    provider = models.ForeignKey(
        "providers.Provider",
        on_delete=models.PROTECT,
        related_name="source_records",
    )
    data_type = models.CharField(
        max_length=32,
        choices=[
            ("identity", "Vehicle identity"),
            ("registration", "Registration"),
            ("mileage", "Mileage"),
            ("ownership", "Ownership"),
            ("auction", "Auction history"),
            ("inspection", "Inspection"),
            ("accident", "Accident history"),
            ("theft", "Theft status"),
        ],
    )
    normalized = models.JSONField(
        help_text="Carfolio-normalized fields for this data type"
    )
    raw_record = models.ForeignKey(
        "providers.RawProviderRecord",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_records",
    )
    confidence = models.CharField(max_length=16, default="high")
    observed_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-observed_at"]
        indexes = [
            models.Index(fields=["vehicle", "data_type"]),
        ]

    def __str__(self) -> str:
        return f"{self.vehicle.vin} {self.data_type} via {self.provider.code}"

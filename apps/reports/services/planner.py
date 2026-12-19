"""Report acquisition planner.

Given a ReportPlan, determine required data categories, prefer existing
VehicleSourceRecords (reuse), and only call mock providers for missing data.
"""

from __future__ import annotations

import time
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.providers.adapters import get_adapter
from apps.providers.models import (
    Provider,
    ProviderCapability,
    ProviderTransaction,
    RawProviderRecord,
)
from apps.providers.normalizer import normalize
from apps.reports.models import ReportOrder, ReportPlan
from apps.vehicles.models import Vehicle, VehicleSourceRecord


class ReportPlanner:
    """Build an acquisition plan and execute provider calls / reuse."""

    def required_categories(self, plan: ReportPlan) -> set[str]:
        categories: set[str] = set()
        for pf in plan.plan_features.select_related("feature"):
            for cat in pf.feature.required_data_categories or []:
                categories.add(cat)
        return categories

    def providers_for_categories(self, categories: set[str]) -> list[Provider]:
        """Pick the preferred provider per missing category; return unique providers."""
        if not categories:
            return []
        ordered_ids: list[int] = []
        seen: set[int] = set()
        for category in sorted(categories):
            cap = (
                ProviderCapability.objects.filter(
                    data_category=category,
                    provider__status=Provider.Status.ACTIVE,
                )
                .order_by("priority", "provider_id")
                .select_related("provider")
                .first()
            )
            if cap and cap.provider_id not in seen:
                seen.add(cap.provider_id)
                ordered_ids.append(cap.provider_id)
        providers = {p.id: p for p in Provider.objects.filter(id__in=ordered_ids)}
        return [providers[i] for i in ordered_ids if i in providers]

    def existing_categories(self, vehicle: Vehicle) -> set[str]:
        return set(
            VehicleSourceRecord.objects.filter(vehicle=vehicle)
            .values_list("data_type", flat=True)
            .distinct()
        )

    def missing_categories(self, plan: ReportPlan, vehicle: Vehicle) -> set[str]:
        return self.required_categories(plan) - self.existing_categories(vehicle)

    @transaction.atomic
    def execute(self, order: ReportOrder) -> ReportOrder:
        """Acquire missing data, record ledger rows, finalize order economics."""
        vehicle = order.vehicle
        plan = order.plan
        required = self.required_categories(plan)
        existing = self.existing_categories(vehicle)
        missing = required - existing

        total_cost = Decimal("0.00")

        # Reuse ledger entries for categories already on file
        reused_providers = (
            VehicleSourceRecord.objects.filter(
                vehicle=vehicle, data_type__in=existing & required
            )
            .values_list("provider_id", flat=True)
            .distinct()
        )
        for provider in Provider.objects.filter(id__in=reused_providers):
            ProviderTransaction.objects.create(
                provider=provider,
                vehicle=vehicle,
                report_order=order,
                request_type="reuse_cached",
                status=ProviderTransaction.Status.REUSED,
                provider_cost=Decimal("0.00"),
                response_time_ms=0,
            )

        # Call providers that can fill remaining categories
        if missing:
            providers = self.providers_for_categories(missing)
            for provider in providers:
                provider_caps = set(
                    provider.capabilities.values_list("data_category", flat=True)
                )
                # Skip if this provider cannot help with anything still missing
                # (recompute missing after each successful call)
                still_missing = self.required_categories(plan) - self.existing_categories(
                    vehicle
                )
                if not (provider_caps & still_missing):
                    continue

                cost = self._purchase_from_provider(provider, vehicle, order)
                total_cost += cost

        order.total_provider_cost = total_cost
        order.recalculate_contribution()
        order.status = ReportOrder.Status.COMPLETED
        order.completed_at = timezone.now()
        order.save(
            update_fields=[
                "total_provider_cost",
                "contribution",
                "status",
                "completed_at",
            ]
        )
        self._refresh_vehicle_identity(vehicle)
        return order

    def _purchase_from_provider(
        self, provider: Provider, vehicle: Vehicle, order: ReportOrder
    ) -> Decimal:
        adapter = get_adapter(provider.code)
        started = time.perf_counter()
        try:
            payload = adapter.search_vehicle(vehicle.vin)
        except Exception as exc:  # noqa: BLE001 — ledger must record failures
            ProviderTransaction.objects.create(
                provider=provider,
                vehicle=vehicle,
                report_order=order,
                request_type="search_vehicle",
                status=ProviderTransaction.Status.FAILED,
                provider_cost=Decimal("0.00"),
                response_time_ms=int((time.perf_counter() - started) * 1000),
                error_message=str(exc),
            )
            return Decimal("0.00")

        elapsed_ms = int((time.perf_counter() - started) * 1000)

        if not payload.get("found"):
            ProviderTransaction.objects.create(
                provider=provider,
                vehicle=vehicle,
                report_order=order,
                request_type="search_vehicle",
                status=ProviderTransaction.Status.NO_DATA,
                provider_cost=Decimal("0.00"),
                response_time_ms=elapsed_ms,
            )
            return Decimal("0.00")

        raw = RawProviderRecord.objects.create(
            provider=provider,
            vin=vehicle.vin,
            request_type="search_vehicle",
            payload=payload,
        )

        for spec in normalize(provider.code, payload):
            VehicleSourceRecord.objects.create(
                vehicle=vehicle,
                provider=provider,
                data_type=spec["data_type"],
                normalized=spec["normalized"],
                raw_record=raw,
                confidence=spec.get("confidence", "high"),
                observed_at=spec["observed_at"],
            )

        cost = provider.cost_per_request
        ProviderTransaction.objects.create(
            provider=provider,
            vehicle=vehicle,
            report_order=order,
            request_type="search_vehicle",
            status=ProviderTransaction.Status.SUCCESS,
            provider_cost=cost,
            response_time_ms=elapsed_ms,
            raw_record=raw,
        )
        return cost

    def _refresh_vehicle_identity(self, vehicle: Vehicle) -> None:
        """Lift identity/registration into the canonical Vehicle row when known."""
        identity = (
            VehicleSourceRecord.objects.filter(vehicle=vehicle, data_type="identity")
            .order_by("-observed_at")
            .first()
        )
        registration = (
            VehicleSourceRecord.objects.filter(vehicle=vehicle, data_type="registration")
            .order_by("-observed_at")
            .first()
        )
        updated = False
        if identity:
            data = identity.normalized or {}
            for field in ("make", "model"):
                if data.get(field) and not getattr(vehicle, field):
                    setattr(vehicle, field, data[field])
                    updated = True
            if data.get("year") and not vehicle.year:
                vehicle.year = data["year"]
                updated = True
        if registration:
            data = registration.normalized or {}
            if data.get("plate") and not vehicle.plate:
                vehicle.plate = data["plate"]
                updated = True
            if data.get("country") and not vehicle.country:
                vehicle.country = data["country"]
                updated = True
        if updated:
            vehicle.save()

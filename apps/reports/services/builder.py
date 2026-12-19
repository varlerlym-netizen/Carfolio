"""Assemble a customer-facing report from entitled features + source records."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from apps.reports.models import ReportOrder
from apps.vehicles.models import VehicleSourceRecord


class ReportBuilder:
    """Render only features the order's plan entitles, with source attribution."""

    def build(self, order: ReportOrder) -> dict[str, Any]:
        vehicle = order.vehicle
        feature_codes = list(
            order.plan.plan_features.select_related("feature").values_list(
                "feature__code", flat=True
            )
        )
        feature_names = {
            pf.feature.code: pf.feature.name
            for pf in order.plan.plan_features.select_related("feature")
        }

        records = list(
            VehicleSourceRecord.objects.filter(vehicle=vehicle)
            .select_related("provider")
            .order_by("data_type", "-observed_at")
        )
        by_type: dict[str, list[VehicleSourceRecord]] = defaultdict(list)
        for rec in records:
            by_type[rec.data_type].append(rec)

        sections: list[dict[str, Any]] = []
        for code in feature_codes:
            section = self._build_section(code, feature_names.get(code, code), by_type)
            if section:
                sections.append(section)

        conflicts = []
        if "source_comparison" in feature_codes:
            conflicts = self.detect_mileage_conflicts(by_type.get("mileage", []))

        return {
            "order": order,
            "vehicle": vehicle,
            "plan": order.plan,
            "sections": sections,
            "conflicts": conflicts,
            "feature_codes": feature_codes,
        }

    def detect_mileage_conflicts(
        self, mileage_records: list[VehicleSourceRecord]
    ) -> list[dict[str, Any]]:
        """Surface differing mileage values across providers."""
        values: dict[int, list[VehicleSourceRecord]] = defaultdict(list)
        for rec in mileage_records:
            km = (rec.normalized or {}).get("mileage_km")
            if km is not None:
                values[int(km)].append(rec)
        if len(values) <= 1:
            return []
        readings = []
        for km, recs in sorted(values.items()):
            providers = sorted({r.provider.name for r in recs})
            readings.append({"mileage_km": km, "providers": providers})
        return [
            {
                "type": "mileage",
                "message": "Mileage discrepancy detected between historical sources.",
                "readings": readings,
            }
        ]

    def _build_section(
        self,
        feature_code: str,
        feature_name: str,
        by_type: dict[str, list[VehicleSourceRecord]],
    ) -> dict[str, Any] | None:
        mapping = {
            "vehicle_identity": "identity",
            "registration": "registration",
            "mileage": "mileage",
            "ownership": "ownership",
            "theft_check": "theft",
            "auction_history": "auction",
            "inspection": "inspection",
            "source_comparison": None,  # rendered via conflicts
        }
        data_type = mapping.get(feature_code)
        if feature_code == "source_comparison":
            return {
                "code": feature_code,
                "name": feature_name,
                "kind": "comparison",
                "sources": [],
            }
        if not data_type:
            return None

        sources = []
        for rec in by_type.get(data_type, []):
            sources.append(
                {
                    "provider": rec.provider.name,
                    "provider_code": rec.provider.code,
                    "observed_at": rec.observed_at,
                    "confidence": rec.confidence,
                    "data": rec.normalized,
                }
            )
        return {
            "code": feature_code,
            "name": feature_name,
            "kind": "data",
            "data_type": data_type,
            "sources": sources,
            "primary": sources[0] if sources else None,
        }

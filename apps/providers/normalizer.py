"""Turn raw provider payloads into normalized VehicleSourceRecord dicts.

Raw responses are never mutated. Each data category becomes a separate
normalized observation with source attribution.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _now() -> datetime:
    return datetime.now(timezone.utc)


def normalize_ntsa(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Map NTSA raw payload into source-record specs."""
    if not payload.get("found"):
        return []

    observed = _now()
    records: list[dict[str, Any]] = []
    reg = payload.get("registration") or {}

    records.append(
        {
            "data_type": "identity",
            "normalized": {
                "make": reg.get("make"),
                "model": reg.get("model"),
                "year": reg.get("year"),
                "vin": payload.get("vin"),
            },
            "confidence": "high",
            "observed_at": observed,
        }
    )
    records.append(
        {
            "data_type": "registration",
            "normalized": {
                "plate": reg.get("plate"),
                "status": reg.get("status"),
                "country": reg.get("country", "Kenya"),
            },
            "confidence": "high",
            "observed_at": observed,
        }
    )
    if "mileage_km" in payload:
        records.append(
            {
                "data_type": "mileage",
                "normalized": {"mileage_km": payload["mileage_km"], "unit": "km"},
                "confidence": "high",
                "observed_at": observed,
            }
        )
    if payload.get("ownership"):
        records.append(
            {
                "data_type": "ownership",
                "normalized": payload["ownership"],
                "confidence": "medium",
                "observed_at": observed,
            }
        )
    if payload.get("theft_status"):
        records.append(
            {
                "data_type": "theft",
                "normalized": {"status": payload["theft_status"]},
                "confidence": "high",
                "observed_at": observed,
            }
        )
    if payload.get("inspection"):
        records.append(
            {
                "data_type": "inspection",
                "normalized": payload["inspection"],
                "confidence": "medium",
                "observed_at": observed,
            }
        )
    return records


def normalize_qisj(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Map QISJ raw payload into source-record specs."""
    if not payload.get("found"):
        return []

    observed = _now()
    records: list[dict[str, Any]] = []
    identity = payload.get("identity") or {}

    records.append(
        {
            "data_type": "identity",
            "normalized": {
                "make": identity.get("make"),
                "model": identity.get("model"),
                "year": identity.get("year"),
                "vin": payload.get("vin"),
            },
            "confidence": "high",
            "observed_at": observed,
        }
    )
    if "mileage_km" in payload:
        records.append(
            {
                "data_type": "mileage",
                "normalized": {"mileage_km": payload["mileage_km"], "unit": "km"},
                "confidence": "high",
                "observed_at": observed,
            }
        )
    if payload.get("auction"):
        records.append(
            {
                "data_type": "auction",
                "normalized": payload["auction"],
                "confidence": "high",
                "observed_at": observed,
            }
        )
    if payload.get("inspection"):
        records.append(
            {
                "data_type": "inspection",
                "normalized": payload["inspection"],
                "confidence": "high",
                "observed_at": observed,
            }
        )
    return records


NORMALIZERS = {
    "ntsa": normalize_ntsa,
    "qisj": normalize_qisj,
}


def normalize(provider_code: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Dispatch to the correct normalizer for a provider code."""
    fn = NORMALIZERS.get(provider_code)
    if not fn:
        return []
    return fn(payload)

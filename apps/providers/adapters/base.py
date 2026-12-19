"""Shared provider adapter interface.

All adapters hide vendor-specific shapes and return a common raw dict
that the normalizer turns into VehicleSourceRecord rows.
"""

from __future__ import annotations

from typing import Protocol


class ProviderAdapter(Protocol):
    """Internal contract every provider connector implements."""

    code: str

    def search_vehicle(self, vin: str) -> dict:
        """Return raw provider payload for a VIN."""

    def health_check(self) -> str:
        """Return HEALTHY, DEGRADED, or DOWN."""


class AdapterNotFoundError(KeyError):
    pass

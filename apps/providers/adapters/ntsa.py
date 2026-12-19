"""Mock NTSA adapter — Kenyan registration / ownership / mileage."""

from __future__ import annotations

import time

from .fixtures import ntsa_payload


class MockNTSAAdapter:
    code = "ntsa"

    def search_vehicle(self, vin: str) -> dict:
        time.sleep(0.01)  # simulate latency without slowing tests much
        return ntsa_payload(vin.upper().strip())

    def health_check(self) -> str:
        return "HEALTHY"

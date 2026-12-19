"""Mock QISJ adapter — Japanese auction / inspection / mileage."""

from __future__ import annotations

import time

from .fixtures import qisj_payload


class MockQISJAdapter:
    code = "qisj"

    def search_vehicle(self, vin: str) -> dict:
        time.sleep(0.01)
        return qisj_payload(vin.upper().strip())

    def health_check(self) -> str:
        return "HEALTHY"

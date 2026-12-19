"""Deterministic mock payloads keyed by VIN.

Conflict demo VIN: JTDBR32E520019999
  - MockNTSA mileage: 145000
  - MockQISJ mileage: 132000
"""

from __future__ import annotations

# Shared demo VINs used by seed and adapters.
DEMO_VINS = {
    "JTDBR32E520012345": {
        "make": "Toyota",
        "model": "Corolla",
        "year": 2018,
        "plate": "KDG 123A",
    },
    "JTDBR32E520019999": {
        "make": "Toyota",
        "model": "Axio",
        "year": 2016,
        "plate": "KCA 999Z",
    },
    "WBA3A5C58CF123456": {
        "make": "BMW",
        "model": "320i",
        "year": 2015,
        "plate": "KDD 456B",
    },
    "JHLRD77874C012345": {
        "make": "Honda",
        "model": "Fit",
        "year": 2019,
        "plate": "KDE 789C",
    },
    "SALWA2EF4EA123456": {
        "make": "Land Rover",
        "model": "Range Rover Evoque",
        "year": 2014,
        "plate": "KDF 321D",
    },
}

CONFLICT_VIN = "JTDBR32E520019999"


def ntsa_payload(vin: str) -> dict:
    base = DEMO_VINS.get(vin)
    if not base:
        return {"found": False, "vin": vin}

    mileage = 145000 if vin == CONFLICT_VIN else 82000 + (hash(vin) % 40000)
    return {
        "found": True,
        "vin": vin,
        "source": "NTSA",
        "registration": {
            "plate": base["plate"],
            "make": base["make"],
            "model": base["model"],
            "year": base["year"],
            "status": "ACTIVE",
            "country": "Kenya",
        },
        "mileage_km": mileage,
        "ownership": {
            "owner_count": 2,
            "current_owner_type": "individual",
        },
        "theft_status": "CLEAR",
        "inspection": {
            "last_inspection": "2025-11-02",
            "result": "PASS",
        },
    }


def qisj_payload(vin: str) -> dict:
    base = DEMO_VINS.get(vin)
    if not base:
        return {"found": False, "vin": vin}

    mileage = 132000 if vin == CONFLICT_VIN else 79000 + (hash(vin) % 35000)
    return {
        "found": True,
        "vin": vin,
        "source": "QISJ",
        "identity": {
            "make": base["make"],
            "model": base["model"],
            "year": base["year"],
        },
        "mileage_km": mileage,
        "auction": {
            "auction_house": "USS Tokyo",
            "auction_date": "2023-04-18",
            "grade": 4.5,
            "starting_price_jpy": 850000,
        },
        "inspection": {
            "grade": "4.5",
            "exterior": "B",
            "interior": "A",
        },
        "export": {
            "export_country": "Kenya",
            "export_date": "2023-05-01",
        },
    }

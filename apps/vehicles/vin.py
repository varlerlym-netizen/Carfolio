"""VIN helpers for search and validation."""

from __future__ import annotations

import re

VIN_RE = re.compile(r"^[A-HJ-NPR-Z0-9]{11,17}$")


def normalize_vin(raw: str) -> str:
    return (raw or "").strip().upper().replace(" ", "")


def is_valid_vin(vin: str) -> bool:
    """Lightweight format check (length + charset). Not a full check-digit validator."""
    return bool(VIN_RE.match(vin))

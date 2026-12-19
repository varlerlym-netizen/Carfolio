"""Provider adapter registry."""

from __future__ import annotations

from .base import AdapterNotFoundError, ProviderAdapter
from .ntsa import MockNTSAAdapter
from .qisj import MockQISJAdapter

_ADAPTERS: dict[str, ProviderAdapter] = {
    MockNTSAAdapter.code: MockNTSAAdapter(),
    MockQISJAdapter.code: MockQISJAdapter(),
}


def get_adapter(code: str) -> ProviderAdapter:
    try:
        return _ADAPTERS[code]
    except KeyError as exc:
        raise AdapterNotFoundError(code) from exc


def all_adapters() -> dict[str, ProviderAdapter]:
    return dict(_ADAPTERS)


__all__ = [
    "AdapterNotFoundError",
    "ProviderAdapter",
    "MockNTSAAdapter",
    "MockQISJAdapter",
    "get_adapter",
    "all_adapters",
]

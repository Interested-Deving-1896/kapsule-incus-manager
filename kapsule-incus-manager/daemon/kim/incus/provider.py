"""Fail-closed compatibility checks for the IES runtime provider."""

from __future__ import annotations

from typing import Any

from ies_incus_runtime import get_provider_metadata

_REQUIRED_CAPABILITIES = frozenset(
    {
        "incus_connection",
        "instance_lifecycle",
        "instance_exec_and_files",
        "images",
        "networks_storage_profiles_projects",
        "events_and_operations",
        "host_capabilities",
    }
)
_EXPECTED_PROVIDER_ID = "ies-incus-runtime"
_EXPECTED_RUNTIME_API_MAJOR = 1


class ProviderCompatibilityError(RuntimeError):
    """Raised when the installed IES provider cannot satisfy KIM's contract."""


def validate_ies_provider() -> dict[str, Any]:
    """Validate provider identity, API major, and required capabilities."""
    metadata = get_provider_metadata()
    if not isinstance(metadata, dict):
        raise ProviderCompatibilityError("IES provider metadata must be an object")

    provider_id = metadata.get("provider_id")
    if provider_id != _EXPECTED_PROVIDER_ID:
        raise ProviderCompatibilityError(
            f"Unexpected IES provider identity: {provider_id!r}"
        )

    api_major = metadata.get("runtime_api_major")
    if api_major != _EXPECTED_RUNTIME_API_MAJOR:
        raise ProviderCompatibilityError(
            f"Unsupported IES runtime API major {api_major!r}; "
            f"KIM requires {_EXPECTED_RUNTIME_API_MAJOR}"
        )

    capabilities = metadata.get("capabilities")
    if not isinstance(capabilities, list) or not all(
        isinstance(item, str) for item in capabilities
    ):
        raise ProviderCompatibilityError("IES provider capabilities must be a string list")

    missing = sorted(_REQUIRED_CAPABILITIES - set(capabilities))
    if missing:
        raise ProviderCompatibilityError(
            "IES provider is missing required capabilities: " + ", ".join(missing)
        )

    return metadata

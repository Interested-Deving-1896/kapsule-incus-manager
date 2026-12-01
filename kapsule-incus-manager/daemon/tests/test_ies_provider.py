"""Startup compatibility tests for the IES provider boundary."""

import pytest

import kim.incus.provider as provider


def test_accepts_supported_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    metadata = {
        "provider_id": "ies-incus-runtime",
        "package_version": "0.1.3",
        "runtime_api_major": 1,
        "runtime_api_minor": 0,
        "capabilities": sorted(provider._REQUIRED_CAPABILITIES),
    }
    monkeypatch.setattr(provider, "get_provider_metadata", lambda: metadata)
    assert provider.validate_ies_provider() == metadata


def test_rejects_unknown_provider(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        provider,
        "get_provider_metadata",
        lambda: {"provider_id": "unexpected", "runtime_api_major": 1, "capabilities": []},
    )
    with pytest.raises(provider.ProviderCompatibilityError, match="identity"):
        provider.validate_ies_provider()


def test_rejects_unsupported_api_major(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        provider,
        "get_provider_metadata",
        lambda: {
            "provider_id": "ies-incus-runtime",
            "runtime_api_major": 2,
            "capabilities": sorted(provider._REQUIRED_CAPABILITIES),
        },
    )
    with pytest.raises(provider.ProviderCompatibilityError, match="major"):
        provider.validate_ies_provider()


def test_rejects_missing_required_capabilities(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        provider,
        "get_provider_metadata",
        lambda: {
            "provider_id": "ies-incus-runtime",
            "runtime_api_major": 1,
            "capabilities": ["incus_connection"],
        },
    )
    with pytest.raises(provider.ProviderCompatibilityError, match="missing required"):
        provider.validate_ies_provider()


def test_installed_ies_runtime_metadata_satisfies_kim_contract() -> None:
    metadata = provider.validate_ies_provider()
    assert metadata["provider_id"] == "ies-incus-runtime"
    assert metadata["package_version"] == "0.1.3"
    assert metadata["runtime_api_major"] == 1

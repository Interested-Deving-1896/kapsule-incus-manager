"""Tests for Waydroid methods exposed by the KIM D-Bus adapter."""

from __future__ import annotations

import asyncio
import json

from kim.api.dbus import service


def _with_event_loop(callback):
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return callback()
    finally:
        loop.close()
        asyncio.set_event_loop(None)


def test_list_waydroid_fleet_serializes_daemon_result(monkeypatch):
    async def fake_fleet(incus, project="", status_filter=""):
        assert project == "desktop"
        assert status_filter == "Running"
        return [{"name": "android-test", "status": "Running"}]

    monkeypatch.setattr(service.waydroid_provisioning, "fleet_list", fake_fleet)
    interface = service._KIMInterface(object())

    result = _with_event_loop(
        lambda: interface.ListWaydroidFleet("desktop", "Running")
    )

    assert json.loads(result) == [{"name": "android-test", "status": "Running"}]


def test_create_waydroid_container_passes_json_config(monkeypatch):
    expected = {
        "name": "android-test",
        "image_type": "GAPPS",
        "arch": "arm64",
        "gpu": True,
    }

    async def fake_create(incus, config):
        assert config == expected
        return {"operation": "/1.0/operations/abc", "status": "Operation created"}

    monkeypatch.setattr(
        service.waydroid_provisioning, "create_waydroid_container", fake_create
    )
    interface = service._KIMInterface(object())

    result = _with_event_loop(
        lambda: interface.CreateWaydroidContainer(json.dumps(expected))
    )

    assert json.loads(result)["status"] == "Operation created"

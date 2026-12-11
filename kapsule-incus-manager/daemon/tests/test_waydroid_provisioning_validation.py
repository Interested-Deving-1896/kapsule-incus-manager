"""Input validation tests for Waydroid provisioning."""

from __future__ import annotations

import asyncio

import pytest

from kim.provisioning import waydroid


class _UnexpectedIncusCall:
    async def create_instance(self, _payload):
        raise AssertionError("invalid configuration must be rejected before Incus access")


@pytest.mark.parametrize(
    ("config", "message"),
    [
        ({"name": "android", "image_type": "VANILLA; id"}, "image_type"),
        ({"name": "android", "image_type": "CUSTOM"}, "image_type"),
        ({"name": "android", "arch": "x86_64; id"}, "arch"),
        ({"name": "android", "arch": "i386"}, "arch"),
        ({"name": "android", "gpu": "false"}, "gpu"),
    ],
)
def test_create_waydroid_container_rejects_invalid_selectors(config, message):
    with pytest.raises(ValueError, match=message):
        asyncio.run(
            waydroid.create_waydroid_container(_UnexpectedIncusCall(), config)
        )

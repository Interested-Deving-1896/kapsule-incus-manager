"""Remote TLS configuration is forwarded intact to the IES provider."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from kim.api.dbus.service import _KIMInterface
from kim.api.rest import remotes


@pytest.mark.asyncio
async def test_rest_remote_add_passes_ca_bundle_to_ies(tmp_path, monkeypatch):
    monkeypatch.setattr(remotes, "_REMOTES_FILE", tmp_path / "remotes.json")
    incus = Mock()
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(incus=incus))
    )
    body = {
        "name": "private-incus",
        "url": "https://incus.example.test:8443",
        "tls_cert": "/etc/kim/client.crt",
        "tls_key": "/etc/kim/client.key",
        "tls_ca": "/etc/kim/private-ca.pem",
    }

    result = await remotes.add_remote(request, body)

    assert result == body
    incus.add_remote.assert_called_once_with(
        "private-incus",
        url=body["url"],
        tls_cert=body["tls_cert"],
        tls_key=body["tls_key"],
        tls_ca=body["tls_ca"],
    )


def test_dbus_remote_add_passes_ca_bundle_to_ies(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    incus = Mock()
    interface = _KIMInterface(incus)
    body = {
        "name": "private-incus",
        "url": "https://incus.example.test:8443",
        "tls_cert": "/etc/kim/client.crt",
        "tls_key": "/etc/kim/client.key",
        "tls_ca": "/etc/kim/private-ca.pem",
    }

    interface.AddRemote(json.dumps(body))

    incus.add_remote.assert_called_once_with(
        "private-incus",
        url=body["url"],
        tls_cert=body["tls_cert"],
        tls_key=body["tls_key"],
        tls_ca=body["tls_ca"],
    )

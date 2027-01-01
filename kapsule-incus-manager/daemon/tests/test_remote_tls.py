"""Remote TLS configuration is forwarded intact to the IES provider."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import HTTPException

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

    assert result == {key: value for key, value in body.items() if key != "tls_key"}
    assert "tls_key" not in result
    assert (tmp_path / "remotes.json").stat().st_mode & 0o777 == 0o600
    assert (tmp_path / "remotes.json").parent.stat().st_mode & 0o777 == 0o700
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
    incus.list_remote_names.return_value = ["private-incus"]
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


@pytest.mark.asyncio
async def test_rest_rejects_incomplete_client_credentials_before_persisting(
    tmp_path, monkeypatch
):
    remote_file = tmp_path / "remotes.json"
    monkeypatch.setattr(remotes, "_REMOTES_FILE", remote_file)
    incus = Mock()
    request = SimpleNamespace(
        app=SimpleNamespace(state=SimpleNamespace(incus=incus))
    )

    with pytest.raises(HTTPException) as error:
        await remotes.add_remote(
            request,
            {
                "name": "invalid-remote",
                "url": "https://incus.example.test:8443",
                "tls_cert": "/etc/kim/client.crt",
            },
        )

    assert error.value.status_code == 400
    assert not remote_file.exists()
    incus.add_remote.assert_not_called()


def test_dbus_rejects_incomplete_client_credentials_before_persisting(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    incus = Mock()
    interface = _KIMInterface(incus)

    with pytest.raises(ValueError, match="tls_cert and tls_key"):
        interface.AddRemote(
            json.dumps(
                {
                    "name": "invalid-remote",
                    "url": "https://incus.example.test:8443",
                    "tls_cert": "/etc/kim/client.crt",
                }
            )
        )

    assert not (tmp_path / ".config" / "kim" / "remotes.json").exists()
    incus.add_remote.assert_not_called()



@pytest.mark.asyncio
async def test_rest_remote_reads_never_disclose_private_key(tmp_path, monkeypatch):
    remote_file = tmp_path / "remotes.json"
    monkeypatch.setattr(remotes, "_REMOTES_FILE", remote_file)
    incus = Mock()
    incus.list_remote_names.return_value = ["private-incus"]
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(incus=incus)))
    body = {
        "name": "private-incus",
        "url": "https://incus.example.test:8443",
        "tls_cert": "/etc/kim/client.crt",
        "tls_key": "PRIVATE-KEY-MATERIAL",
    }
    await remotes.add_remote(request, body)
    listed = await remotes.list_remotes(request)
    fetched = await remotes.get_remote("private-incus")
    assert all("tls_key" not in item for item in listed)
    assert "tls_key" not in fetched


def test_dbus_remote_reads_never_disclose_private_key(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    incus = Mock()
    incus.list_remote_names.return_value = ["private-incus"]
    interface = _KIMInterface(incus)
    body = {
        "name": "private-incus",
        "url": "https://incus.example.test:8443",
        "tls_cert": "/etc/kim/client.crt",
        "tls_key": "PRIVATE-KEY-MATERIAL",
    }
    interface.AddRemote(json.dumps(body))
    listed = json.loads(interface.ListRemotes())
    fetched = json.loads(interface.GetRemote("private-incus"))
    assert all("tls_key" not in item for item in listed)
    assert "tls_key" not in fetched
    path = tmp_path / ".config" / "kim" / "remotes.json"
    assert path.stat().st_mode & 0o777 == 0o600
    assert path.parent.stat().st_mode & 0o777 == 0o700

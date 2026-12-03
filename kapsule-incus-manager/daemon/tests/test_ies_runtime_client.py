"""Offline conformance tests for KIM's opt-in IES adapter."""
from __future__ import annotations

import asyncio
import json
import os
from datetime import datetime, timedelta, timezone

import pytest

from kim.incus.ies_client import (
    IESClientError,
    IESRuntimeClient,
    canonical_digest,
    safe_projection,
)


def stamp(delta: timedelta) -> str:
    return (datetime.now(timezone.utc) + delta).isoformat().replace("+00:00", "Z")


class FakeReadback:
    _active = "local"

    def __init__(self, metadata: dict):
        self.metadata = metadata
        self.calls = []

    async def get_instance(self, name: str, project: str = ""):
        self.calls.append((name, project))
        return self.metadata


def metadata() -> dict:
    return {
        "name": "test-guest",
        "status": "Running",
        "status_code": 103,
        "type": "container",
        "architecture": "x86_64",
        "created_at": "2026-12-03T12:00:00Z",
        "config": {"user.password": "must-not-escape"},
        "volatile.eth0.host_name": "veth-test",
    }


async def serve(path, resource, options):
    provider_metadata = options.get("provider_metadata", metadata())

    async def handler(reader, writer):
        try:
            header = await reader.readuntil(b"\r\n\r\n")
            lines = header.decode("ascii").split("\r\n")
            method, route, _version = lines[0].split(" ", 2)
            headers = {}
            for line in lines[1:]:
                if ":" in line:
                    key, value = line.split(":", 1)
                    headers[key.lower()] = value.strip()
            length = int(headers.get("content-length", "0"))
            body = await reader.readexactly(length) if length else b""
            if route == "/.well-known/ies-runtime":
                response = {
                    "contract_version": "1.0.0",
                    "provider_id": "incus-local",
                    "provider_version": "0.1.0",
                    "service_state": "ready",
                    "capabilities_path": "/v1/capabilities",
                    "transports": [{
                        "kind": "unix-domain-socket-json",
                        "endpoint": str(path),
                        "peer_credentials_required": True,
                    }],
                    "issued_at": stamp(timedelta(seconds=-1)),
                    "expires_at": stamp(timedelta(minutes=4)),
                }
                if options.get("stale"):
                    response["expires_at"] = stamp(timedelta(seconds=-1))
            elif route == "/v1/capabilities":
                response = {
                    "contract_version": "1.0.0",
                    "provider_id": "incus-local",
                    "issued_at": stamp(timedelta(seconds=-1)),
                    "expires_at": stamp(timedelta(minutes=1)),
                    "capabilities": [{
                        "operation_id": "instances.inspect",
                        "state": "unknown" if options.get("unsupported") else "supported",
                        "scope": "ies.instances.inspect",
                    }],
                }
            elif route == "/v1/operations" and method == "POST":
                request = json.loads(body.decode("utf-8"))
                response = {
                    "contract_version": "1.0.0",
                    "request_id": request["request_id"],
                    "operation_id": "instances.inspect",
                    "state": "succeeded",
                    "result": safe_projection(provider_metadata),
                    "evidence": {
                        "provider_id": "incus-local",
                        "request_id": request["request_id"],
                        "operation_id": "instances.inspect",
                        "observed_at": stamp(timedelta(seconds=-1)),
                        "resource": {"kind": "instance", "reference": "default/test-guest"},
                        "result_digest": canonical_digest(provider_metadata),
                        "verification": {
                            "method": "incus-api-readback",
                            "verified_at": stamp(timedelta(seconds=-1)),
                        },
                    },
                }
            else:
                response = {"error": {"code": "NOT_FOUND"}}
            raw = json.dumps(response, separators=(",", ":")).encode("utf-8")
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\n"
                + f"Content-Length: {len(raw)}\r\nConnection: close\r\n\r\n".encode("ascii")
                + raw
            )
            await writer.drain()
        finally:
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_unix_server(handler, path=str(path))
    return server


async def invoke(tmp_path, options=None, expected_uid=None, readback_metadata=None):
    options = options or {}
    resource = FakeReadback(readback_metadata or metadata())
    path = tmp_path / "ies.sock"
    server = await serve(path, resource, options)
    client = IESRuntimeClient(
        str(path),
        os.getuid() if expected_uid is None else expected_uid,
        resource,
    )
    try:
        result = await client.inspect_instance("test-guest", "default")
        return result, resource
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_inspect_requires_discovery_and_independent_readback(tmp_path):
    result, readback = await invoke(tmp_path)
    assert result == safe_projection(metadata())
    assert "config" not in result
    assert "volatile.eth0.host_name" not in result
    assert readback.calls == [("test-guest", "default")]


@pytest.mark.asyncio
async def test_wrong_provider_uid_fails_before_readback(tmp_path):
    resource = FakeReadback(metadata())
    path = tmp_path / "ies.sock"
    server = await serve(path, resource, {})
    client = IESRuntimeClient(str(path), os.getuid() + 1, resource)
    try:
        with pytest.raises(IESClientError, match="UID"):
            await client.inspect_instance("test-guest")
        assert resource.calls == []
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_stale_descriptor_fails_closed(tmp_path):
    resource = FakeReadback(metadata())
    path = tmp_path / "ies.sock"
    server = await serve(path, resource, {"stale": True})
    client = IESRuntimeClient(str(path), os.getuid(), resource)
    try:
        with pytest.raises(IESClientError, match="not current"):
            await client.inspect_instance("test-guest")
        assert resource.calls == []
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_unknown_capability_fails_closed(tmp_path):
    resource = FakeReadback(metadata())
    path = tmp_path / "ies.sock"
    server = await serve(path, resource, {"unsupported": True})
    client = IESRuntimeClient(str(path), os.getuid(), resource)
    try:
        with pytest.raises(IESClientError, match="not explicitly supported"):
            await client.inspect_instance("test-guest")
        assert resource.calls == []
    finally:
        server.close()
        await server.wait_closed()


@pytest.mark.asyncio
async def test_digest_mismatch_fails_closed(tmp_path):
    changed = metadata()
    changed["status"] = "Stopped"
    with pytest.raises(IESClientError, match="digest"):
        await invoke(tmp_path, readback_metadata=changed)


@pytest.mark.asyncio
async def test_remote_kim_connection_is_not_used_for_ies(tmp_path):
    resource = FakeReadback(metadata())
    resource._active = "production-remote"
    path = tmp_path / "ies.sock"
    server = await serve(path, resource, {})
    client = IESRuntimeClient(str(path), os.getuid(), resource)
    try:
        with pytest.raises(IESClientError, match="local Incus connection"):
            await client.inspect_instance("test-guest")
        assert resource.calls == []
    finally:
        server.close()
        await server.wait_closed()


def test_canonical_digest_is_deterministic():
    value = {"b": 2, "a": 1}
    assert canonical_digest(value) == canonical_digest({"a": 1, "b": 2})

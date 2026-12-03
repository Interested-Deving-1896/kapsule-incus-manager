"""Opt-in, fail-closed consumer for IES Runtime Contract v1.

This adapter is deliberately separate from KIM's normal IncusClient path. It
supports only local instances.inspect and requires an independent local Incus
readback before returning a result to its caller.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import re
import socket
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any


CONTRACT_VERSION = "1.0.0"
PROVIDER_ID = "incus-local"
INSPECT_OPERATION = "instances.inspect"
INSPECT_SCOPE = "ies.instances.inspect"
SAFE_FIELDS = (
    "name", "status", "status_code", "type", "architecture",
    "created_at", "last_used_at",
)
MAX_BODY = 1024 * 1024
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,62}$")
DIGEST_RE = re.compile(r"^sha256:[0-9a-f]{64}$")


class IESClientError(RuntimeError):
    """IES discovery, transport, authorization, or conformance failure."""


def canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def safe_projection(metadata: dict[str, Any]) -> dict[str, Any]:
    return {key: metadata[key] for key in SAFE_FIELDS if key in metadata}


def _validate_window(
    issued_value: Any,
    expires_value: Any,
    field: str,
    now: datetime,
    max_age: timedelta,
) -> None:
    if not isinstance(issued_value, str) or not isinstance(expires_value, str):
        raise IESClientError(f"IES {field} timestamps are missing or malformed")
    try:
        issued = datetime.fromisoformat(issued_value.replace("Z", "+00:00"))
        expires = datetime.fromisoformat(expires_value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise IESClientError(f"IES {field} timestamps are malformed") from exc
    if issued.tzinfo is None or expires.tzinfo is None:
        raise IESClientError(f"IES {field} timestamps must include a timezone")
    if issued > now + timedelta(seconds=30) or expires <= now or expires <= issued:
        raise IESClientError(f"IES {field} evidence is not current")
    if expires - issued > max_age:
        raise IESClientError(f"IES {field} evidence exceeds its permitted lifetime")


def _validate_observation(value: Any, field: str, now: datetime, max_age: timedelta) -> None:
    if not isinstance(value, str):
        raise IESClientError(f"IES {field} evidence timestamp is missing")
    try:
        observed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise IESClientError(f"IES {field} evidence timestamp is malformed") from exc
    if observed.tzinfo is None or observed > now + timedelta(seconds=30):
        raise IESClientError(f"IES {field} evidence timestamp is invalid")
    if now - observed > max_age:
        raise IESClientError(f"IES {field} evidence is stale")


class IESRuntimeClient:
    """Async Unix-socket client; instantiate only after an explicit opt-in.

    expected_provider_uid is mandatory: the peer's kernel-reported UID is
    checked on every request. readback_client must be KIM's local IncusClient,
    not a remote connection. Existing KIM operations are never redirected.
    """

    def __init__(
        self,
        socket_path: str,
        expected_provider_uid: int,
        readback_client: Any,
        timeout: float = 5.0,
        expected_provider_id: str = PROVIDER_ID,
    ) -> None:
        if not isinstance(expected_provider_uid, int) or expected_provider_uid < 0:
            raise ValueError("expected_provider_uid must be a non-negative integer")
        if not socket_path or not isinstance(socket_path, str):
            raise ValueError("socket_path is required")
        if not 0 < timeout <= 30:
            raise ValueError("timeout must be greater than 0 and at most 30 seconds")
        self.socket_path = socket_path
        self.expected_provider_uid = expected_provider_uid
        self.readback_client = readback_client
        self.timeout = timeout
        self.expected_provider_id = expected_provider_id

    async def _request(self, method: str, path: str, payload: dict[str, Any] | None = None):
        if method not in {"GET", "POST"} or path not in {
            "/.well-known/ies-runtime", "/v1/capabilities", "/v1/operations"
        }:
            raise IESClientError("IES request target is not allowlisted")
        body = b"" if payload is None else json.dumps(
            payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        if len(body) > MAX_BODY:
            raise IESClientError("IES request exceeds the body limit")
        writer = None
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_unix_connection(self.socket_path), timeout=self.timeout
            )
            peer = writer.get_extra_info("socket")
            if peer is None or not hasattr(socket, "SO_PEERCRED"):
                raise IESClientError("Kernel peer credential verification is unavailable")
            credentials = peer.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12)
            import struct
            _pid, peer_uid, _gid = struct.unpack("3i", credentials)
            if peer_uid != self.expected_provider_uid:
                raise IESClientError("IES provider UID does not match configured trust")
            headers = [
                f"{method} {path} HTTP/1.1",
                "Host: ies-runtime",
                "Accept: application/json",
                "Connection: close",
            ]
            if method == "POST":
                headers.extend([
                    "Content-Type: application/json",
                    f"Content-Length: {len(body)}",
                ])
            writer.write(("\r\n".join(headers) + "\r\n\r\n").encode("ascii") + body)
            await asyncio.wait_for(writer.drain(), timeout=self.timeout)
            head = await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), timeout=self.timeout)
            if len(head) > 16384:
                raise IESClientError("IES response headers exceed the limit")
            lines = head.decode("iso-8859-1").split("\r\n")
            status_parts = lines[0].split(" ", 2)
            if len(status_parts) < 2 or not status_parts[0].startswith("HTTP/1."):
                raise IESClientError("IES returned an invalid HTTP status line")
            try:
                status = int(status_parts[1])
            except ValueError as exc:
                raise IESClientError("IES returned an invalid HTTP status") from exc
            response_headers = {}
            for line in lines[1:]:
                if not line:
                    continue
                if ":" not in line:
                    raise IESClientError("IES returned a malformed HTTP header")
                key, value = line.split(":", 1)
                response_headers[key.strip().lower()] = value.strip()
            if "transfer-encoding" in response_headers:
                raise IESClientError("IES chunked responses are not accepted")
            try:
                length = int(response_headers.get("content-length", "-1"))
            except ValueError as exc:
                raise IESClientError("IES response Content-Length is invalid") from exc
            if length < 0 or length > MAX_BODY:
                raise IESClientError("IES response length is missing or exceeds the limit")
            raw = await asyncio.wait_for(reader.readexactly(length), timeout=self.timeout)
            try:
                result = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise IESClientError("IES response is not valid UTF-8 JSON") from exc
            if not isinstance(result, dict):
                raise IESClientError("IES response must be a JSON object")
            if status < 200 or status >= 300:
                error = result.get("error", {})
                code = (
                    error.get("code", "IES_REQUEST_FAILED")
                    if isinstance(error, dict)
                    else "IES_REQUEST_FAILED"
                )
                raise IESClientError(f"IES request failed: {code}")
            return result
        except IESClientError:
            raise
        except (
            OSError,
            asyncio.TimeoutError,
            asyncio.IncompleteReadError,
            asyncio.LimitOverrunError,
        ) as exc:
            raise IESClientError("IES local transport is unavailable or incomplete") from exc
        finally:
            if writer is not None:
                writer.close()
                try:
                    await writer.wait_closed()
                except OSError:
                    pass

    async def _discover(self) -> None:
        now = datetime.now(UTC)
        descriptor = await self._request("GET", "/.well-known/ies-runtime")
        if descriptor.get("contract_version") != CONTRACT_VERSION:
            raise IESClientError("IES contract version is not exactly 1.0.0")
        if descriptor.get("provider_id") != self.expected_provider_id:
            raise IESClientError("IES provider identity does not match configured trust")
        if descriptor.get("service_state") != "ready":
            raise IESClientError("IES provider is not in the ready state")
        if descriptor.get("capabilities_path") != "/v1/capabilities":
            raise IESClientError("IES capabilities endpoint is not the v1 endpoint")
        transports = descriptor.get("transports")
        if not isinstance(transports, list) or len(transports) != 1:
            raise IESClientError("IES must advertise exactly one local transport")
        transport = transports[0]
        if not isinstance(transport, dict) or (
            transport.get("kind") != "unix-domain-socket-json"
            or transport.get("endpoint") != self.socket_path
            or transport.get("peer_credentials_required") is not True
        ):
            raise IESClientError("IES transport does not match the trusted local socket")
        _validate_window(
            descriptor.get("issued_at"),
            descriptor.get("expires_at"),
            "descriptor",
            now,
            timedelta(minutes=5),
        )

        capabilities = await self._request("GET", "/v1/capabilities")
        if capabilities.get("contract_version") != CONTRACT_VERSION:
            raise IESClientError("IES capability contract version is not exactly 1.0.0")
        if capabilities.get("provider_id") != self.expected_provider_id:
            raise IESClientError("IES capability provider identity mismatch")
        _validate_window(
            capabilities.get("issued_at"),
            capabilities.get("expires_at"),
            "capability",
            now,
            timedelta(minutes=2),
        )
        entries = capabilities.get("capabilities")
        if not isinstance(entries, list):
            raise IESClientError("IES capabilities inventory is malformed")
        matches = [item for item in entries if isinstance(item, dict)
                   and item.get("operation_id") == INSPECT_OPERATION]
        if len(matches) != 1 or matches[0].get("state") != "supported":
            raise IESClientError("IES instances.inspect is not explicitly supported")
        if matches[0].get("scope") != INSPECT_SCOPE:
            raise IESClientError("IES instances.inspect scope is not the expected scope")

    async def inspect_instance(self, name: str, project: str = "default") -> dict[str, Any]:
        if not isinstance(name, str) or not NAME_RE.fullmatch(name):
            raise ValueError("instance name is invalid")
        if not isinstance(project, str) or not NAME_RE.fullmatch(project):
            raise ValueError("project name is invalid")
        # Never use IES to inspect a KIM remote. The independent readback must
        # be against the local Incus socket selected by KIM's local connection.
        if getattr(self.readback_client, "_active", "local") != "local":
            raise IESClientError("IES inspection requires KIM's local Incus connection")
        await self._discover()
        request_id = str(uuid.uuid4())
        request = {
            "contract_version": CONTRACT_VERSION,
            "request_id": request_id,
            "operation_id": INSPECT_OPERATION,
            "target": {"project": project, "instance": name},
            "parameters": {},
            "timeout_ms": int(self.timeout * 1000),
            "idempotency_key": uuid.uuid4().hex,
        }
        response = await self._request("POST", "/v1/operations", request)
        if (
            response.get("contract_version") != CONTRACT_VERSION
            or response.get("request_id") != request_id
            or response.get("operation_id") != INSPECT_OPERATION
            or response.get("state") != "succeeded"
        ):
            raise IESClientError(
                "IES operation response does not conform to the requested operation"
            )
        evidence = response.get("evidence")
        result = response.get("result")
        if not isinstance(evidence, dict) or not isinstance(result, dict):
            raise IESClientError("IES success response is missing result or evidence")
        verification = evidence.get("verification")
        resource = evidence.get("resource")
        if (
            evidence.get("provider_id") != self.expected_provider_id
            or evidence.get("request_id") != request_id
            or evidence.get("operation_id") != INSPECT_OPERATION
            or not isinstance(verification, dict)
            or verification.get("method") != "incus-api-readback"
            or not isinstance(resource, dict)
            or resource.get("kind") != "instance"
            or resource.get("reference") != f"{project}/{name}"
        ):
            raise IESClientError("IES verification evidence is incomplete or mismatched")
        evidence_now = datetime.now(timezone.utc)
        _validate_observation(
            evidence.get("observed_at"), "observed_at", evidence_now, timedelta(minutes=2)
        )
        _validate_observation(
            verification.get("verified_at"), "verified_at", evidence_now, timedelta(minutes=2)
        )
        digest = evidence.get("result_digest")
        if not isinstance(digest, str) or not DIGEST_RE.fullmatch(digest):
            raise IESClientError("IES result digest is malformed")

        try:
            metadata = await self.readback_client.get_instance(name, project=project)
        except Exception as exc:
            raise IESClientError("Independent local Incus readback failed") from exc
        if not isinstance(metadata, dict) or canonical_digest(metadata) != digest:
            raise IESClientError("IES result digest does not match independent Incus readback")
        if result != safe_projection(metadata):
            raise IESClientError("IES safe result does not match independent Incus readback")
        return result

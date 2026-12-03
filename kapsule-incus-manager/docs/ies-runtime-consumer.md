# KIM IES Runtime Contract v1 consumer

KIM has an optional, isolated consumer for the Incus Engine Subsystem (IES)
Runtime Contract v1. It is a conformance adapter, not a replacement for KIM's
existing `IncusClient` and is not enabled by default.

## Current scope

- Exact contract version `1.0.0` only.
- Local Unix-domain-socket transport only.
- Kernel peer credentials checked against an explicitly configured provider UID
  on every request.
- Fresh descriptor and capability evidence required before each operation.
- Only `instances.inspect` is accepted, and only when the provider reports
  `supported` with scope `ies.instances.inspect`.
- The KIM local Incus client independently reads the same instance after the
  IES response. KIM verifies the provider's SHA-256 digest over the complete
  Incus metadata and compares the safe result projection before returning data.
- Remote KIM Incus connections are rejected by this adapter.

No image, instance lifecycle, network, storage, host, exec, provisioning, or
other mutating operation is routed through IES. Existing KIM operations keep
using the existing Incus client unchanged.

## Explicit opt-in

Instantiate `IESRuntimeClient` only from a future caller that explicitly
selects the IES inspection path and supplies:

1. The exact local IES socket path.
2. The provider service UID obtained from the reviewed local deployment policy.
3. KIM's local Incus client for independent readback.

Do not infer or guess the provider UID, weaken peer-credential checks, or
silently fall back to IES. If IES is absent, stale, incompatible, unauthorized,
degraded, or fails readback, the adapter raises `IESClientError`. The caller
must preserve the existing KIM Incus path or report the inspection as
unavailable; it must not treat the failed IES result as authoritative.

## Qualification boundary

The automated tests use an isolated fake Unix-socket provider and fake Incus
readback. They do not qualify a real Incus daemon, service account, socket
ownership, systemd unit, AppArmor/SELinux profile, SQLite retention policy, or
production host. Before operational use, review deployment ownership and
confinement, run a disposable real-Incus conformance test, and verify that the
provider and KIM readback use the same local Incus daemon.

The adapter does not implement remote HTTPS/JWT, multi-tenant policy, or
mutation support. Those require separate threat models, issuer/audience and
key-rotation policy, operation-specific authorization, lifecycle/idempotency
semantics, and independent readback.

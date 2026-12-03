# Incus Engine Subsystem integration

Kapsule Incus Manager (KIM) consumes the Incus runtime implementation published
by [Incus Engine Subsystem (IES)](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem).

## Dependency direction

`Incus-Engine-Subsystem (IES) -> KIM daemon -> REST / D-Bus -> web / desktop / CLI`

IES owns the shared Incus runtime transport and subsystem capability metadata.
KIM remains the application/control plane and owns user-facing workflows,
provisioning policy, REST, D-Bus, CLI, desktop, and web surfaces.

## Current runtime integration

- IES publishes `ies-incus-runtime` version `0.1.3` under `runtime/python`.
- KIM pins the package to immutable IES commit
  `80438b6f34f180c2a83a57c2bebca50a117cc948` in
  `kapsule-incus-manager/daemon/pyproject.toml`.
- The original async Incus client implementation was moved into the IES
  package. KIM retains `kim.incus.client` as a compatibility facade, so the
  daemon and provisioning plugins keep their existing imports.
- Before starting daemon services, KIM checks the provider identity, runtime
  API major version, and required capability set. A mismatch fails closed.
- CI installs the pinned upstream package, installs the KIM daemon project,
  compiles the daemon modules, and tests the compatibility facade and startup
  compatibility gates.

The machine-readable consumer declaration is `ies-consumer.yml`. The
provider-owned capability contract is maintained in the IES repository at
[`contracts/consumers/kapsule-incus-manager/v1/capabilities.yml`](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/blob/main/contracts/consumers/kapsule-incus-manager/v1/capabilities.yml).

## Remaining qualification gates

This is an initial runtime hand-off, not a declaration that every subsystem
capability is production-complete. The remaining work includes:

1. Operation-by-operation contract tests for request, response, and error
   semantics.
2. Incus server version and API-extension compatibility checks.
3. A stable client contract for the separate IES image-server component.
4. Platform-specific host capability providers beyond Incus' generic resource
   endpoint.
5. A reviewed remote TLS trust policy; the inherited client behavior must not
   be treated as hardened.
6. End-to-end parity evidence through KIM REST, D-Bus, CLI, desktop, and web
   surfaces.

## Non-negotiable boundaries

- IES must never depend on KIM.
- KIM and IES retain independent release cycles and repository ownership.
- KIM pins immutable IES commits or released versions; it must not follow a
  moving branch in production.
- No implicit source vendoring, divergent duplicate client, or Git submodule.
- KIM's daemon remains the single application control plane; frontends continue
  to consume its API.
- Provider capabilities are accepted only when advertised by IES and checked
  against KIM's required set.

## Completion criteria

The initial package hand-off and startup compatibility check are implemented.
The overall integration is complete only after the remaining qualification
gates above pass and the supported operations are verified end-to-end through
all KIM interfaces.

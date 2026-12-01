# Incus Engine Subsystem integration

Kapsule Incus Manager (KIM) is registered as a downstream consumer of
[Incus-Engine-Subsystem (IES)](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem).

## Intended architecture

`Incus-Engine-Subsystem (IES) -> KIM daemon -> REST / D-Bus -> web / desktop / CLI`

IES is the upstream authority for shared Incus subsystem capabilities,
component integration contracts, compatibility metadata, and the future
versioned runtime interface. KIM remains the application/control plane and
owns its user-facing workflows and presentation layers.

## Current state — contract-first

KIM currently implements its Incus REST client in
`daemon/kim/incus/client.py`. The IES repository currently provides an
architecture/component registry; it does not yet publish a stable runtime
SDK or service that KIM can safely depend on.

Accordingly, `ies-consumer.yml` declares the relationship and contract
version, but deliberately does not add a runtime package or Git submodule.
KIM remains fully operational using its existing client until IES publishes a
versioned provider artifact and the adapter migration is verified.

The provider-owned capability contract is located at
[`contracts/consumers/kapsule-incus-manager/v1/capabilities.yml`](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/blob/main/contracts/consumers/kapsule-incus-manager/v1/capabilities.yml).

## Migration plan

1. **Provider contract:** IES publishes stable operation schemas, capability
   discovery, supported Incus versions, host-platform metadata, and error
   semantics.
2. **KIM adapter boundary:** isolate the existing Incus client behind a
   provider-neutral interface without changing REST, D-Bus, CLI, or frontend
   behavior.
3. **IES provider:** implement and package the IES runtime adapter/artifact.
4. **Compatibility enforcement:** KIM checks provider version and required
   capabilities at startup and reports unsupported optional capabilities.
5. **Parity verification:** contract and integration tests compare the IES
   adapter with the existing implementation.
6. **Controlled cutover:** make IES the default provider only after parity
   tests pass; retain an explicit fallback during migration.

## Non-negotiable boundaries

- IES must never depend on KIM.
- KIM and IES retain independent release cycles and repository ownership.
- No unpinned branch dependency or implicit source vendoring.
- No duplicate implementation of shared engine capabilities once a stable IES
  provider exists.
- KIM's daemon remains the single application control plane; all frontends
  continue to consume its API.
- A registered component is not treated as an available runtime capability
  until its provider interface and compatibility are verified.

## Completion criteria

This first change establishes registration and a versioned contract, not the
runtime hand-off itself. Runtime completion requires a released IES artifact,
a KIM adapter using it, startup compatibility checks, contract tests, and
end-to-end parity across daemon, REST, D-Bus, CLI, desktop, and web surfaces.


## Runtime provider adoption (initial)

IES now publishes the Python runtime package at
`runtime/python` in the upstream repository. KIM pins the package to immutable
commit `2d785d4bd7beafec596e4fa03e777542aae4d91f` and retains the `kim.incus.client` import path as a
compatibility facade. The transport implementation is therefore upstream-owned
without forcing changes across KIM's daemon, plugins, REST, D-Bus, CLI, or UI
layers.

This is an initial provider adoption, not a declaration that every capability
in the broader contract is complete. The runtime package initially preserves
the existing KIM Incus client implementation and method surface. Follow-up work
must add capability discovery, explicit version negotiation, and contract
tests for each supported operation before removing fallback or claiming full
feature parity. The remote TLS policy also requires an explicit security review
before production hardening is considered complete.


## Current implementation status

The initial Python provider is now published in the IES integration branch at
`runtime/python`. KIM pins it by immutable commit in
`kapsule-incus-manager/daemon/pyproject.toml`. The historical
`kim.incus.client` import path is retained as a compatibility facade, and the
client regression tests now target the upstream runtime implementation.

This is the first runtime adoption slice. Startup capability negotiation,
operation-by-operation error/behavior contract tests, the image-server client
contract, platform-specific host probes, and REST/D-Bus/CLI/UI end-to-end
parity remain open gates.


## Startup provider negotiation

KIM now validates the installed IES provider before starting daemon services.
The check fails closed if the provider identity is unexpected, the runtime API
major is unsupported, or any required capability is absent. Successful
validation logs the provider package version and advertised capability set.
This is package-level capability negotiation; live Incus server compatibility
and per-operation error semantics remain separate tests.

# KDE Neon Editions integration

Kapsule Incus Manager (KIM) is the **guest lifecycle and orchestration provider** consumed by KDE Neon Editions. The dependency direction is:

`Incus-Engine-Subsystem (IES) -> KIM -> KDE Neon Editions`

IES remains the upstream authority for shared Incus engine contracts and capabilities. KIM owns the application-facing guest management API and orchestration. KDE Neon Editions consumes KIM for Incus guest provisioning, lifecycle, profiles, image/instance operations, and disposable integration testing.

## Scope and ownership

| Concern | Owner |
|---|---|
| Incus engine contracts and shared subsystem capabilities | IES |
| Guest/container/VM lifecycle and Incus control-plane API | KIM |
| KDE Neon edition package composition, ISO build, signing and publication | KDE Neon Editions |
| Edition-specific guest intent/profile selection and integration tests | KDE Neon Editions, expressed through KIM's supported API |

KIM does not become the KDE Neon ISO builder or package repository. KDE Neon Editions does not embed or fork KIM's Incus client, daemon, or provisioning implementation. KIM must not depend on KDE Neon Editions.

## Existing API surface and current limitations

KIM's canonical OpenAPI document is `kapsule-incus-manager/api/schema/openapi.yaml`. It currently declares API path `/api/v1` and OpenAPI specification version `0.1.0`; this is a pre-1.0 API and must not be treated as a stable external compatibility promise.

The OpenAPI server currently points to `http://127.0.0.1:8765`. That is a loopback/local-daemon interface, not a supported remote endpoint. The current contract does not establish authenticated remote transport or service discovery. Consequently, hosted build runners and separate machines must not attempt to consume KIM remotely until a secure authenticated transport and authorization model are implemented and tested.

## Runtime contract and safe activation

- KIM daemon and a reachable Incus server are prerequisites for guest operations.
- The consumer must pin the exact KIM API specification version and verify required capabilities before enabling KIM-backed actions.
- Remote consumption is unsupported until secure authenticated transport and authorization are defined.
- No KIM installation, Incus installation, host socket exposure, guest creation, or network/storage mutation is triggered by building or installing a KDE Neon edition.
- Image references, profile names, architecture, release, and resource limits must be explicit per test/deployment; do not guess image aliases.
- Destructive actions require explicit operator intent and must be restricted to uniquely named disposable test instances.
- Android/Waydroid, macOS, and Windows remain KIM-managed guest lanes where supported; they are not assumed to be KDE Neon Linux edition build targets.

## Edition mapping

KDE Neon Editions may select a guest intent for each maintained edition (User, Testing, Developer Stable, Developer Unstable). The mapping is declarative and does not imply that each edition has a published Incus image. A guest can be provisioned only after an explicit, validated image reference and compatible architecture are supplied.

## Qualification gates

1. Validate the consumer manifest against this provider contract.
2. Pin and verify the KIM OpenAPI specification version and required operations.
3. Define authenticated remote transport before any cross-host or hosted-runner integration.
4. Validate profile references against KIM's published profile library.
5. Run API contract tests against a local/mock KIM daemon without mutating a host.
6. Run live lifecycle tests only against an explicitly configured disposable Incus environment.
7. Record KIM revision, IES contract version, image fingerprint, architecture, test result, and cleanup result.
8. Enable a production/default workflow only after the above gates pass and the operator explicitly configures the target.

## Current implementation status

This integration is **contract-defined, not yet runtime-connected**. KIM's existing API and profile library provide the baseline management surface, but the pre-1.0 API, loopback-only server declaration, missing authenticated remote contract, absent KDE Neon client, and unqualified edition image references prevent safe unattended cross-project activation. Runtime wiring and disposable end-to-end tests remain required before calling KIM the active default execution provider.

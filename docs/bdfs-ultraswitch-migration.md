# BDFS / UltraSwitch migration experience in KIM

## Status

This document defines the KIM integration boundary for the staged migration work in [BDFS PR #261](https://github.com/Interested-Deving-1896/btrfs-dwarfs-framework/pull/261) and [IES PR #25](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/pull/25). It is a client-side architecture proposal, not an implemented migration workflow. KIM must not expose controls that imply a capability is available until the connected BDFS/IES services advertise and pass its conformance checks.

## Ownership and dependency direction

- **BDFS** discovers source installations, inventories user-selected content, creates snapshots and migration bundles, verifies integrity, and manages retention/recovery.
- **UltraSwitch** may provide a transport/format adapter after protocol, security and compatibility review. It is not the authority for source inventory or guest lifecycle.
- **IES** reports backend/guest capabilities, compatibility, provisioning/lifecycle operations and import results.
- **KIM** is the common user experience across Qt6/QML desktop, web and CLI. It orchestrates calls; it must not duplicate backup, migration or backend logic.
- **Debian, Ubuntu, Devuan and KDE Neon** entry points should package or launch the same KIM/API client rather than implement distro-specific migration paths.

The dependency is KIM → versioned BDFS/IES APIs. Avoid direct coupling to a particular Incus backend implementation or UltraSwitch prototype internals.

## Proposed user journey

1. **Discover** — enumerate source OS installations using read-only APIs and show what can be detected.
2. **Review** — present user data, application/package inventory, application data/settings, system configuration and hardware/boot metadata as separate selectable categories.
3. **Classify** — label each item restorable, transformable, export-only, unsupported or excluded, with a reason and destination compatibility.
4. **Choose destination** — display only IES guests/backends whose advertised capabilities satisfy the selected items.
5. **Preview** — show required storage, transformations, conflicts, excluded secrets, expected downtime and rollback/retention plan.
6. **Approve and back up** — require explicit confirmation before snapshot/bundle creation or transfer.
7. **Import** — invoke IES import adapters; never copy host executables blindly into a guest. Prefer native package-manager reinstall from trusted repositories.
8. **Verify** — show per-item restored/transformed/skipped/failed results and guest health checks.
9. **Retain** — preserve the source installation and verified backup until the user explicitly confirms the result and separately approves cleanup.

## UI/API contract

The client should consume versioned, machine-readable operations equivalent to:

- capabilities.list — backend, guest OS/version, architecture, container/VM mode, image/firmware, storage/network requirements, import/export features and limits.
- migration.discover — read-only source inventory.
- migration.plan — compatibility, classification, space estimate and transformation preview.
- migration.backup.create / migration.backup.verify — BDFS-owned backup lifecycle.
- guest.provision / guest.import — IES-owned guest operations, gated by explicit approval.
- migration.status / migration.report — progress and auditable outcomes.

These are logical operation names, not assertions that endpoints currently exist. The API owner must publish schemas, versioning, authentication/authorization, idempotency, error semantics and conformance tests before KIM binds to them.

## Safety and failure behavior

- Read-only discovery by default; no host replacement, repartitioning, source deletion or implicit guest overwrite.
- Encrypt bundles and transport; sign/version manifests; verify hashes before import; keep keys outside bundles.
- Exclude credentials/secrets by default. Validate paths, symlinks, hard links, ownership and metadata before restore.
- Require capacity checks, conflict policy, restore preview and rollback capability.
- Fail closed on unknown schema versions, unsupported architectures, missing capability declarations or failed integrity checks.
- Keep audit logs free of secrets and file contents.
- Never represent application inventory as proof that the application can run on a different OS or architecture.

## Delivery gates

1. BDFS publishes and tests a versioned migration-bundle schema.
2. IES publishes a capability schema and backend conformance suite, beginning with a mock backend.
3. A non-destructive user-data export/import vertical slice passes end-to-end tests on one explicitly supported Linux guest path.
4. KIM implements the journey above against the stable APIs, with parity tests for desktop/web/CLI.
5. Distro packages/launchers for Debian, Ubuntu, Devuan and KDE Neon consume that same client/API.
6. Additional Windows/macOS/Android/Linux sources and guests are enabled only after adapter-specific backup/restore and recovery tests.

## Current implementation boundary

The current BDFS PR adds a dry-run-first local-directory staging bridge only. The IES PR adds registry metadata and the cross-repository contract only. This KIM document does not add a working UI, API client, guest provisioning, data transfer or restore implementation. Those must be delivered and tested in later vertical-slice PRs before the feature is advertised as available.
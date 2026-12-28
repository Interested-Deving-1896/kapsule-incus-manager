# Calamares, UltraSwitch and KIM integration

## Role

Calamares is the KDE Neon installation-time orchestrator. KIM remains the guest-management control plane before and after installation. Calamares must not call Incus directly or embed BDFS/UltraSwitch migration logic.

## Shared contract

Use the IES [Desktop Migration Contract v1](https://github.com/Interested-Deving-1896/Incus-Engine-Subsystem/blob/feat/ultraswitch-ies-migration-contract/docs/desktop-migration-contract-v1.md) and its JSON Schema. The same messages must be used by Calamares, KIM's REST/D-Bus interfaces and the System Settings KCM. The schema defines messages; it does not claim these endpoints already exist.

## Installer-to-KIM flow

1. Calamares checks whether the local KIM/IES migration service is available and asks for capabilities.
2. It offers only supported source families, guest types and portability classes.
3. It requests a plan; BDFS/IES return actions, capacity estimate and warnings.
4. Calamares presents the exact plan and asks for explicit consent.
5. BDFS backup and verification happen before IES guest provisioning/import.
6. Calamares displays progress and a durable result/report reference.
7. After first boot, KIM resumes status and exposes guest lifecycle and recovery controls.

If service discovery, schema validation, authorization or verification fails, installation remains usable and migration is skipped. Installer success must not depend on migration succeeding.

## Security

- Installer module is optional and disabled by default until the API and backend conformance tests exist.
- No disk writes, partition changes, source cleanup, guest overwrite or restore without a separate user-confirmed action.
- Do not run privileged migration operations from the Calamares UI process; use a narrow privileged service with polkit authorization.
- Do not persist secrets or personal-data contents in Calamares logs.
- Keep source OS and verified backup intact until the user explicitly approves any later cleanup.

## KIM parity

KIM is the sole long-lived guest lifecycle owner. Once booted, QML, web and CLI clients use KIM's schema-first REST/D-Bus API. The installer is a temporary client, not a second implementation.

## Delivery status

This document defines an integration boundary only. It does not add a Calamares module, KIM API route, D-Bus method, UltraSwitch transfer engine or functional restore path. Those require implementation and tests against the shared schema.

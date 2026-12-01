[update-readmes]   Mode: rewrite — migrating to template structure...
# kapsule-incus-manager

[![AI agent ready](https://img.shields.io/badge/AI_agent-ready-2ea44f?style=flat-square)](https://github.com/Interested-Deving-1896/fork-sync-all/blob/main/DOCS/ai-agent-badges.md)
[![Open in Codex](https://img.shields.io/badge/Open_in-Codex-000000?style=flat-square&logo=openai&logoColor=white)](https://chatgpt.com/codex)
[![Open in Claude Code](https://img.shields.io/badge/Open_in-Claude_Code-d97757?style=flat-square&logo=anthropic&logoColor=white)](https://claude.ai/code)
[![Open in GitHub Copilot](https://img.shields.io/badge/Open_in-GitHub_Copilot-181717?style=flat-square)](https://github.com/copilot)
[![Open in Cursor](https://img.shields.io/badge/Open_in-Cursor-111111?style=flat-square)](https://cursor.com/agents)
[![Use with Gemini CLI](https://img.shields.io/badge/Use_with-Gemini_CLI-4285f4?style=flat-square&logo=googlegemini&logoColor=white)](https://github.com/google-gemini/gemini-cli)

<!-- AI:start:what-it-does -->
Kapsule Incus Manager (KIM) provides a unified management solution for Incus containers and virtual machines through a Qt6/QML desktop application, web interface, and CLI. Its daemon API is the shared control plane for guest lifecycle, provisioning, profiles, images, and operations.
<!-- AI:end:what-it-does -->

## Architecture

IES is the upstream authority for shared Incus engine contracts. KIM consumes IES and exposes the application-facing guest-management API to downstream consumers.

`Incus-Engine-Subsystem (IES) -> KIM daemon -> REST / D-Bus -> web / desktop / CLI`

KIM is also the intended primary guest lifecycle and orchestration provider for KDE Neon Editions. KDE Neon Editions consumes KIM; KIM does not depend on KDE Neon Editions. The relationship is contract-defined and runtime activation remains gated on compatibility and end-to-end tests.

See [IES integration](docs/ies-integration.md) and [KDE Neon Editions integration](docs/kde-neon-editions-integration.md).

## Install

```bash
git clone https://github.com/Interested-Deving-1896/kapsule-incus-manager.git
cd kapsule-incus-manager
```

## Usage

Use the supported KIM daemon API, CLI, or UI. See the OpenAPI definition at `kapsule-incus-manager/api/schema/openapi.yaml`.

## Configuration

Configure the KIM daemon and Incus connection explicitly. No downstream consumer integration automatically installs Incus, exposes a host socket, or creates guests.

## CI

The repository validates Python daemon/CLI code, profile YAML, the web UI, and QML/C++ builds through its CI workflow.

## Mirror chain

```
Interested-Deving-1896/kapsule-incus-manager -> OpenOS-Project-OSP/kapsule-incus-manager -> OpenOS-Project-Ecosystem-OOC/kapsule-incus-manager
```

## Resources

| File | Description |
|---|---|
| [IES consumer contract](ies-consumer.yml) | KIM's upstream IES relationship |
| [KDE Neon provider contract](kde-neon-integration.yml) | KIM's downstream guest lifecycle provider contract |
| [IES integration](docs/ies-integration.md) | IES/KIM ownership and migration boundary |
| [KDE Neon integration](docs/kde-neon-editions-integration.md) | KIM/KDE Neon consumer boundary and qualification gates |
| [OpenAPI schema](kapsule-incus-manager/api/schema/openapi.yaml) | Canonical daemon API |

## License

See the repository license files and SPDX metadata.

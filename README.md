# kapsule-incus-manager

[![AI agent ready](https://img.shields.io/badge/AI_agent-ready-2ea44f?style=flat-square)](https://github.com/Interested-Deving-1896/fork-sync-all/blob/main/DOCS/ai-agent-badges.md)
[![Open in Codex](https://img.shields.io/badge/Open_in-Codex-000000?style=flat-square&logo=openai&logoColor=white)](https://chatgpt.com/codex)
[![Open in Claude Code](https://img.shields.io/badge/Open_in-Claude_Code-d97757?style=flat-square&logo=anthropic&logoColor=white)](https://claude.ai/code)
[![Open in GitHub Copilot](https://img.shields.io/badge/Open_in-GitHub_Copilot-181717?style=flat-square&logo=githubcopilot&logoColor=white)](https://github.com/copilot)
[![Open in Cursor](https://img.shields.io/badge/Open_in-Cursor-111111?style=flat-square)](https://cursor.com/agents)
[![Use with Gemini CLI](https://img.shields.io/badge/Use_with-Gemini_CLI-4285f4?style=flat-square&logo=googlegemini&logoColor=white)](https://github.com/google-gemini/gemini-cli)
[![KDE Eco](https://img.shields.io/badge/KDE%20Eco-certified-brightgreen?logo=kde&logoColor=white&style=flat-square)](https://eco.kde.org/) [![Blue Angel](https://img.shields.io/badge/Blue%20Angel-DE--UZ%20215-0055a4?style=flat-square)](https://www.blauer-engel.de/en/certification/criteria)




<!-- AI:start:what-it-does -->
This project provides a unified management solution for Incus containers and virtual machines through a Qt6/QML desktop application, a web-based interface, and a command-line tool. It ensures feature parity across all interfaces, enabling developers and system administrators to efficiently manage Incus resources in diverse environments.
<!-- AI:end:what-it-does -->

## Architecture

<!-- AI:start:architecture -->
IES is the upstream authority for shared Incus engine contracts. KIM consumes IES and exposes the application-facing guest-management API to downstream consumers.

`Incus-Engine-Subsystem (IES) -> KIM daemon -> REST / D-Bus -> web / desktop / CLI`

KIM is the intended primary guest lifecycle and orchestration provider for KDE Neon Editions. KDE Neon Editions consumes KIM; KIM does not depend on KDE Neon Editions. The relationship is contract-defined and runtime activation remains gated on compatibility and end-to-end tests.

The proposed BDFS/UltraSwitch migration experience is specified in [docs/bdfs-ultraswitch-migration.md](docs/bdfs-ultraswitch-migration.md). It remains staged architecture only: the shared contracts and documentation do not yet constitute an authenticated migration API, interactive installer, guest import, or restore implementation.

See [IES integration](docs/ies-integration.md) and [KDE Neon Editions integration](docs/kde-neon-editions-integration.md).
<!-- AI:end:architecture -->

## Install

<!-- Add installation instructions here. This section is yours — the AI will not modify it. -->

```bash
git clone https://github.com/Interested-Deving-1896/kapsule-incus-manager.git
cd kapsule-incus-manager
```

## Usage

<!-- Add usage examples here. This section is yours — the AI will not modify it. -->

## Configuration

<!-- Document configuration options here. This section is yours — the AI will not modify it. -->

## CI

<!-- AI:start:ci -->
This repository includes the following per-repo workflows located in the `.github/workflows/` directory:

- **pr-automation.yml**: Automates pull request labeling and management. No secrets required.
- **rate-limit-status.yml**: Monitors API rate limits and logs usage. No secrets required.
- **rate-limit-rerun.yml**: Re-runs workflows when rate limits are reset. No secrets required.

Org-wide CI operations, including branch cleanup, dependency updates, and upstream syncs, are managed centrally by the [fork-sync-all](https://github.com/Interested-Deving-1896/fork-sync-all) control plane.

Run the README mobile-render regression tests with `bash scripts/tests/test-check-readme-render-mobile.sh`.
<!-- AI:end:ci -->

## Mirror chain

<!-- AI:start:mirror-chain -->
This repo is maintained in [`Interested-Deving-1896/kapsule-incus-manager`](https://github.com/Interested-Deving-1896/kapsule-incus-manager) and mirrored through:

```
Interested-Deving-1896/kapsule-incus-manager  ──►  OpenOS-Project-OSP/kapsule-incus-manager  ──►  OpenOS-Project-Ecosystem-OOC/kapsule-incus-manager
```

Changes flow downstream automatically via the hourly mirror chain in
[`fork-sync-all`](https://github.com/Interested-Deving-1896/fork-sync-all).
Direct commits to OSP or OOC are detected and opened as PRs back to `Interested-Deving-1896`.
<!-- AI:end:mirror-chain -->

## Contributors

<!-- AI:start:contributors -->
| Contributor | Commits |
|---|---|
| [@Interested-Deving-1896](https://github.com/Interested-Deving-1896) | 107 |
<!-- AI:end:contributors -->

## Origins

<!-- AI:start:origins -->

Original project — unified Incus container and VM management with Qt6/QML desktop UI, web UI, and CLI.

| Origin | Host | Fork in I-D-1896 |
|--------|------|-----------------|
| [lxc/incus](https://github.com/lxc/incus) | GitHub | ✅ |
<!-- AI:end:origins -->

## Resources

<!-- AI:start:resources -->
| File | Description |
|---|---|
| [dep-graph/origins.md](https://github.com/Interested-Deving-1896/kapsule-incus-manager/blob/main/dep-graph/origins.md) | Dependency graph (Markdown table) |
| [ies-consumer.yml](ies-consumer.yml) | KIM's upstream IES consumer contract |
| [kde-neon-integration.yml](kde-neon-integration.yml) | KIM's downstream guest lifecycle provider contract |
| [docs/ies-integration.md](docs/ies-integration.md) | IES/KIM ownership and migration boundary |
| [docs/kde-neon-editions-integration.md](docs/kde-neon-editions-integration.md) | KIM/KDE Neon consumer boundary and qualification gates |
| [docs/bdfs-ultraswitch-migration.md](docs/bdfs-ultraswitch-migration.md) | Staged migration architecture and safety gates |
<!-- AI:end:resources -->

## Accessibility

<!-- AI:start:accessibility -->
This repo uses automated accessibility auditing via `check-accessibility.yml`.

Checks include: CODEOWNERS ownership coverage, README screen-reader compatibility,
WCAG 2.1 AA HTML compliance, audio overview (espeak-ng), and Braille output (liblouis).




Run the [Check Accessibility](https://github.com/Interested-Deving-1896/kapsule-incus-manager/actions/workflows/check-accessibility.yml)
workflow to generate the first report and accessibility artifacts.
See the [W3C Web Content Accessibility Guidelines (WCAG)](https://www.w3.org/WAI/standards-guidelines/wcag/)
for the underlying accessibility reference.
<!-- AI:end:accessibility -->

## License

<!-- AI:start:license -->
<!-- License not detected — add a LICENSE file to this repo. -->
<!-- AI:end:license -->

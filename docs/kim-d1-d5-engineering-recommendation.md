# KIM D1–D5 engineering recommendation (proposal only)

**Status:** Engineering recommendation for maintainer review; none of D1–D5 is approved by this document.
**Applies to:** KIM local REST, WebSocket/SSE, D-Bus, and future desktop migration APIs.
**Safety:** Fail closed. No new privileged endpoint, migration operation, provider activation, or live-host change is authorized.

## Executive recommendation

Adopt a split-privilege architecture:

1. Run the desktop-facing KIM API as a per-user, unprivileged process.
2. Keep privileged Incus access behind a small, separately packaged broker with a narrow, explicit operation allowlist. Do not grant the general KIM API process broad `incus-admin` membership.
3. Authenticate local IPC using operating-system peer credentials; map the verified UID to one canonical KIM principal.
4. Route REST and D-Bus requests through one shared authorization policy. Transport adapters may authenticate and normalize identity, but may not implement separate permission rules.
5. Keep migration/restore and all other high-impact operations disabled until separately designed, reviewed, and tested.

This is the preferred target because it separates the browser/UI attack surface from Incus authority. It is not a claim that Incus currently offers a suitable narrow broker API; the broker's operation set and implementation must be proven against the supported Incus versions before adoption.

## D1 — service identity and privilege

**Recommended target:** Per-user KIM frontend plus a dedicated, non-login broker identity or narrowly privileged helper.

- The frontend runs with the logged-in user's UID/GID and no supplementary privileged groups.
- The frontend cannot open the Incus daemon socket directly.
- The broker exposes only individually enumerated operations and validates every argument independently.
- Do not add the frontend or broker to broad `incus-admin` by default. Treat any group that confers unrestricted Incus control as effectively privileged.
- Prefer a broker mechanism whose privilege is constrained by a reviewed operation allowlist and OS-enforced IPC permissions. If the supported Incus deployment cannot enforce that boundary, stop and document the limitation rather than silently broadening access.
- State/configuration ownership must match the selected identity. Do not write user-home state from a system service sandboxed with `ProtectHome=read-only`.

**Alternatives / trade-offs:**
- A pure per-user service is simpler and provides natural user isolation, but cannot perform system-wide Incus operations without an independently authorized helper.
- A dedicated system service can centralize operations but increases the consequence of API compromise and requires robust caller authentication and method-level authorization.
- Root or unrestricted `incus-admin` for the whole daemon is rejected as the default.

**Acceptance evidence:** Installed-unit inspection on every target; effective UID/GID/groups; socket access tests; filesystem write tests; sandbox verification; negative tests proving the frontend cannot access Incus directly and one user's frontend cannot act as another user.

## D2 — canonical local caller identity

**Recommended target:** Canonical principal `LocalUser(uid, user_namespace, session_id)`, with UID derived only from trusted OS credentials.

- For Unix-domain IPC, obtain peer credentials from the accepted socket (for Linux, verify peer UID/GID/PID using the platform's supported peer-credential API); never accept a UID supplied in JSON.
- For D-Bus, obtain the unique sender name and resolve its UID through trusted bus-daemon credentials. Do not trust a sender field in method arguments.
- Map both transports to the same canonical principal type and reject unresolved or ambiguous identities.
- For browser clients, use a per-user local broker/bootstrap flow that binds the browser session to the authenticated local user. Require strict origin allowlisting, CSRF protection, short-lived scoped sessions, rotation/revocation, and replay resistance. Do not expose a shared bearer secret to JavaScript or treat CORS as authentication.
- Do not add a TCP listener until the browser/session design has an independently reviewed threat model. Prefer local IPC for the first secure implementation.

**Alternatives / trade-offs:** A shared static token is simpler but does not provide per-user identity, safe revocation, or process isolation; reject it. Loopback-only HTTP is not an identity mechanism.

**Acceptance evidence:** Spoofed request UID rejected; second local UID denied; D-Bus sender identity verified independently of arguments; expired/revoked/replayed browser sessions denied; secrets absent from logs.

## D3 — listener and systemd lifecycle

**Recommended initial target:** Service-owned Unix-domain socket only; no TCP listener and no socket-activation declaration until inherited-FD support is implemented and tested.

- Have one component own socket creation, permissions, cleanup, and lifecycle.
- Place the socket in a per-user runtime directory with owner-only access; verify peer credentials after accept.
- Remove or disable any systemd socket unit that advertises a listener the service does not actually consume.
- If maintainers instead choose socket activation, implement correct inherited-FD consumption and test activation, restart, multiple descriptors, stale sockets, and failure recovery before enabling the unit.
- Do not retain a loopback TCP listener as a fallback.

**Trade-off:** Service-owned sockets are simpler for the initial per-user frontend. Socket activation can improve lifecycle management but is only safe when the application explicitly consumes and validates the activated descriptors.

**Acceptance evidence:** Unit/socket consistency tests, runtime directory ownership/mode tests, restart and stale-socket tests, no unexpected TCP bind, and end-to-end local peer-credential tests.

## D4 — D-Bus policy

**Recommended initial target:** Session bus for the per-user frontend only. Do not expose privileged Incus operations directly on the session bus.

- The frontend's D-Bus name/object/interface must be owned by the per-user process and limited to that user's non-privileged UI/session functions.
- Any privileged broker IPC is a separate interface with explicit sender UID verification and the same canonical principal mapping used by REST.
- If a system-bus service is later required, it needs a separate reviewed decision covering service identity, activation file, bus policy, allowed senders, object/interface ownership, and per-method authorization.
- Do not switch to the system bus merely to make the service discoverable, and do not assume session-bus membership authorizes privileged actions.

**Acceptance evidence:** Unauthorized sender denied; sender UID obtained from trusted bus credentials; name ownership and activation behavior tested; no privileged method exposed through the frontend interface.

## D5 — shared authorization policy

**Recommended target:** One pure, transport-neutral policy function:

`authorize(principal, operation, resource, context) -> decision`

- Deny by default. Unknown principal, operation, resource, or context is denied.
- Define operation capabilities individually; do not grant broad "Incus admin" or "manage everything" capabilities.
- REST, WebSocket, SSE, D-Bus, and broker adapters must call the same policy package. No adapter-specific bypasses.
- Authenticate transport identity before policy evaluation; authentication and authorization remain separate.
- Require authorization for reads as well as mutations, including event streams, file access, console/exec, remote management, snapshots, backups/restores, image and network/storage management.
- Migration/restore remains unregistered or unreachable when its feature gate is disabled. A test-only enablement must not alter production defaults.
- Record principal, operation, resource identifier, decision, and correlation ID without logging credentials or sensitive payloads.

**Acceptance evidence:** Parameterized REST/D-Bus parity matrix; unauthenticated and unauthorized read/write denial; resource-scoping tests; WebSocket/SSE authorization before accept/stream; deny-on-error behavior; migration-disabled route absence; secret-free audit tests.

## Implementation sequence

1. Maintainers review and approve/reject each D1–D5 choice; record the actual deployment targets and Incus authorization capabilities.
2. Build the frontend/broker boundary and identity plumbing without adding privileged operations.
3. Implement the shared policy and transport parity fixtures.
4. Resolve the current state-directory versus `ProtectHome` mismatch for the chosen service identity.
5. Replace shell-interpolated provisioning commands with typed validation and argv-based execution; add bounded schemas for high-impact inputs.
6. Only then consider read-only capability discovery and immutable plan preview.
7. Keep mutation, migration, restore, and provider qualification gated on independent security review and a verified disposable-VM execution environment.

## Explicit non-authorization

This proposal does not approve D1–D5, change any service identity, grant groups or capabilities, alter systemd/D-Bus policy, add or expose privileged routes, enable migration, perform live Incus operations, deploy packages, or qualify KIM as a provider. The existing fail-closed posture remains in force until maintainers explicitly approve the decisions and the implementation passes the required tests.

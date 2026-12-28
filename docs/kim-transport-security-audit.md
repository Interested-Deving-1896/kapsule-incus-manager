# KIM transport and privilege-boundary audit

**Status:** source-level design audit; not a deployment test, penetration test, or security approval.

**Audited source revision:** `fd6d3c89b8a6bf3581223040b517dec3520c0e07`.

## Findings

1. **The packaged service is privileged.** `kapsule-incus-manager/daemon/data/kim.service` declares a system service and adds `SupplementaryGroups=incus-admin`. The effective UID/GID, installed unit overrides, and actual Incus socket permissions must be established on a supported deployment before assigning trust to any local caller.
2. **The declared socket and server startup do not visibly agree.** `kim.socket` declares both `127.0.0.1:8765` and `%t/kim/kim.sock`, while `daemon/kim/main.py` starts Uvicorn with a host/port configuration and calls `server.serve()`; it does not consume systemd-activated file descriptors or visibly serve the declared Unix socket. The systemd socket lifecycle and listener ownership therefore need an explicit, tested design.
3. **The D-Bus transport is a session bus.** `daemon/kim/api/dbus/service.py` constructs `SessionMessageBus()` and publishes the broad Incus interface. The relationship between the system service, its session-bus connection, the intended user principal, and D-Bus policy is not established by the source.
4. **REST route registration has no visible common authentication boundary.** `daemon/kim/api/rest/app.py` adds CORS middleware and registers state-changing routers. CORS is a browser cross-origin policy, not caller authentication or authorization. Loopback binding alone is not an authenticated principal.

These observations describe repository source only. They do not establish the behaviour of an installed package, the effective privilege of a running daemon, or exploitability in a particular deployment.

## Required decisions before implementation

- Choose and document the supported daemon model: system service versus per-user service, exact effective UID/GID, supplementary groups, and Incus socket access.
- Choose one explicit local principal model for HTTP and D-Bus. Specify how the caller is authenticated, how the principal is mapped to authorization, and how browser clients obtain/hold credentials without exposing ambient privileged access.
- Reconcile systemd socket activation with Uvicorn startup. Either consume activated descriptors correctly or remove the socket unit and own listeners in the service; do not leave two competing listener models.
- Define whether the Unix socket is served, its directory creation/ownership, peer-credential checks, mode/group policy, and lifecycle.
- Define D-Bus bus type, service ownership, policy, sender identity checks, and method-level authorization. A session bus by itself is not a policy.
- Ensure both transports enforce the same authorization policy before any Incus operation. Do not assume transport reachability implies permission.

## Required negative and parity tests

Use fake Incus adapters and temporary local test principals; tests must not require a live Incus daemon or host privilege.

- Unauthenticated HTTP requests to read and mutate routes are denied.
- A different local user cannot use the privileged HTTP endpoint or Unix socket.
- An unauthorized D-Bus sender is denied for read and mutate methods.
- An authorized principal is restricted to explicitly granted capabilities.
- REST and D-Bus produce equivalent authorization decisions for the same principal and operation.
- Browser-origin, missing/invalid/expired credentials, replay, and credential-confusion cases are denied.
- No migration or restore method is registered or reachable while the feature flag is disabled.

## Migration implementation sequence

1. Resolve and test the transport/principal model above.
2. Add non-mutating capability discovery and immutable plan preview behind the authenticated boundary.
3. Bind explicit consent to a plan digest, principal, expiry, and single-use nonce.
4. Add mutation only after replay, cancellation, failure recovery, and audit semantics have fixture-backed tests and independent security review.
5. Keep migration disabled by default and non-blocking to OS installation.

No live migration endpoint, data transfer, restore, or production activation is authorized by this audit.

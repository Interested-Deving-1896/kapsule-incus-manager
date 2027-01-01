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


## Follow-up source inspection

The repository's default-branch paths are rooted under
`kapsule-incus-manager/` (the audit paths above name the same files relative to
that project directory). Follow-up inspection of the packaged source and
interface contract adds the following precision:

- `daemon/data/kim.service` has no `User=` or `Group=` directive. For a
  system service, systemd therefore starts it as root unless an installed
  override changes the identity. It also adds `SupplementaryGroups=incus-admin`.
  This is a source-level default, not confirmation of the effective identity
  on any installed host; inspect drop-ins and the running process before
  assigning a principal model.
- The service unit has `Requires=kim.socket`, but `daemon/kim/main.py`
  constructs Uvicorn with `host="127.0.0.1"` and `port=8765`, then calls
  `server.serve()`. No activated socket descriptors are passed to Uvicorn.
  The socket unit additionally declares a per-user runtime Unix socket
  (`%t/kim/kim.sock`), while the server startup has no visible Unix-socket
  listener. This is a concrete unit/application mismatch to resolve, not
  evidence that either socket is currently serving requests.
- `daemon/kim/api/dbus/service.py` publishes `_KIMInterface` on
  `SessionMessageBus()`. The XML interface
  `api/schema/dbus/org.KapsuleIncusManager.xml` describes broad Incus
  management methods, including instance create/delete, snapshot restore,
  network/storage/profile/project changes, file push, remote configuration,
  and provisioning. The service implementation delegates these methods to
  the Incus client without a visible per-caller authorization check in the
  inspected interface class. No policy or sender-identity enforcement was
  established by this inspection.
- The README describes a session-bus D-Bus client and loopback HTTP endpoint;
  the architecture document also describes session or system bus and socket
  activation. Those statements do not resolve the mismatch between the
  packaged unit, runtime implementation, and documented deployment model.

These additions strengthen the need to design the privilege boundary before
adding migration methods. In particular, do not simply change the bus to the
system bus, run the service as root, or expose the existing broad interface
through a new transport as a shortcut. The first implementation remains a
least-privilege, non-mutating capability/plan surface with explicit caller
identity and negative tests. Existing general Incus management APIs are a
separate security-hardening concern and must not be treated as safe merely
because migration is not yet implemented.


## Provisioning input audit — 2027-01-01

A follow-up review of the merged source at
757d4be38995ef0351dd7b5ac5ce1884b65840ef found additional input-handling
risks that are separate from the D1–D5 transport decisions:

- daemon/kim/provisioning/generic.py previously interpolated user_name,
  user_uid, user_gid, and home into cloud-init shell command strings. These
  values originate in request dictionaries; YAML serialization does not
  make shell interpolation safe.
- daemon/kim/provisioning/compose.py previously interpolated the caller's
  name into systemd unit paths, descriptions, and runcmd entries using an
  f-string-generated YAML document. Instance names therefore require strict
  validation before use as filenames and service identifiers.
- Provisioning routes accept untyped dictionaries and dispatch directly to
  Incus operations. Existing tests primarily assert successful mock calls
  and do not establish negative coverage for hostile input.
- Generic assembly hooks and Compose workloads are intentionally executable
  configuration. They must be treated as privileged code input and remain
  unavailable to unauthenticated callers; escaping cannot make an intentionally
  supplied hook or workload safe.

Recommended remediation: strict type/range/character validation, argument-vector
cloud-init commands for account and package operations, structured YAML
serialization for Compose cloud-init, explicit opt-in for passwordless sudo,
and negative tests. These are source-level findings, not proof of a live exploit
or of the effective host deployment policy.

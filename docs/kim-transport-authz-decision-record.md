# KIM local transport and authorization decision record

**Status:** Decision required; no transport or principal model is approved by this document.  
**Scope:** Local KIM REST and D-Bus access, including the future desktop migration API.  
**Security posture:** Fail closed. Migration remains unavailable and disabled by default.

## Why a decision is required

The source audit in [kim-transport-security-audit.md](kim-transport-security-audit.md) found that the packaged system service, declared systemd sockets, Uvicorn startup, session-bus D-Bus service, and documented client model do not currently establish one coherent caller identity or authorization boundary.

In particular:

- A loopback listener is not authentication.
- CORS is not authentication or authorization.
- A Unix socket pathname and mode alone do not define the authorized principal.
- A D-Bus session bus does not, by itself, establish authorization for privileged Incus operations.
- A system service without `User=`/ `Group=` runs with systemd's default service identity unless an installed override changes it; repository source cannot prove the effective identity of a deployed system.
- REST and D-Bus must not implement independent, divergent authorization rules.

Adding migration routes before resolving these points would extend an unverified privilege boundary.

## Decisions that must be recorded by the KIM maintainers

### D1. Service identity and privilege

Choose and document one supported deployment model:

1. **Per-user service:** each KIM instance runs as the logged-in user and can access only resources authorized to that user. Any privileged Incus operation must use a separately authorized narrow helper.
2. **System service:** a dedicated non-login service identity with explicitly enumerated groups, socket access, filesystem permissions, and a narrow privileged-operation boundary. Do not assume root or broad `incus-admin` membership is acceptable.
3. **Other model:** provide a concrete threat model and explain why it is safer and operationally supportable.

Record the effective UID/GID, supplementary groups, service sandboxing, Incus socket access, package overrides, and upgrade behavior. Verify the installed unit and running process on each supported packaging target.

### D2. Local caller identity

Choose a principal representation shared by REST and D-Bus. It must identify the actual local caller rather than infer identity from loopback reachability, browser origin, an untrusted request field, or possession of a globally shared ambient secret.

The decision must explain:

- How the caller is authenticated on each transport.
- How the transport identity maps to one canonical KIM principal.
- How authorization policy is evaluated for an operation and resource.
- How browser-based clients obtain, store, refresh, and revoke credentials without exposing privileged ambient access.
- How credentials are scoped, expired, rotated, and excluded from logs.
- How an unprivileged process cannot impersonate another local user.

Candidate mechanisms may include OS peer credentials for a local Unix socket, D-Bus sender credentials verified against the bus daemon, and a separately designed browser-to-local-service session/bootstrap flow. These are candidate building blocks, not an approved design; the final design must specify their binding and common authorization semantics.

### D3. REST listener and systemd lifecycle

Choose exactly one listener ownership model:

- Correctly consume systemd-activated file descriptors and test activation/restart behavior; or
- Let the service own its listeners and remove/adjust socket activation declarations so there is no misleading or competing socket unit.

For every listener, record address/path, protocol, permissions, owner/group, startup ordering, restart semantics, and exposure policy. If the Unix socket is retained, define runtime-directory creation, ownership, mode, peer credential verification, and cleanup. If it is not served, remove the declaration rather than implying availability.

### D4. D-Bus policy

Record whether the supported bus is session or system bus, the service name/object/interface ownership, policy files, caller identity source, sender-to-principal mapping, and method-level authorization. Do not switch to the system bus as a shortcut. Do not publish the broad existing Incus management interface to a new caller population without a separate authorization review.

### D5. One authorization policy

Both transports must call the same policy layer with a canonical principal, operation, resource, and context. The policy must be deny-by-default and capability-scoped. Transport authentication establishes who is calling; authorization independently decides what that caller may do.

Migration-specific operations must be separately feature-gated and unavailable when disabled. Existing general Incus management endpoints require their own hardening and must not be considered safe merely because migration endpoints are absent.

## Required fixture-backed acceptance tests

Use fake Incus/BDFS/IES adapters and temporary local principals. No live daemon, privileged host access, or user data is required.

| Area | Required negative/positive evidence |
|---|---|
| HTTP | Unauthenticated and malformed credentials are denied for reads and mutations; authenticated callers receive only explicitly granted capabilities. |
| Local identity | A second local user cannot access a privileged Unix/HTTP endpoint or impersonate the authorized principal. |
| D-Bus | Unauthorized senders are denied; sender identity is verified from trusted bus credentials rather than request arguments. |
| Parity | The same principal/operation/resource receives the same authorization decision over REST and D-Bus. |
| Browser boundary | Foreign origins, missing/invalid/expired sessions, CSRF-like requests, credential confusion, and replay attempts are denied. |
| Lifecycle | Socket activation/restart, stale socket cleanup, service restart, and permission changes are tested for the chosen model. |
| Migration gate | When disabled, migration/restore methods are not registered or reachable; enabling a test fixture does not enable production behavior. |
| Audit | Authorization decisions are attributable without logging credentials, secrets, or personal-data contents. |

## Safe implementation sequence after the decisions

1. Approve D1–D5 in a maintainer-reviewed architecture decision.
2. Implement the service/listener and identity plumbing without exposing new privileged operations.
3. Implement the shared deny-by-default authorization layer and transport parity tests.
4. Add read-only capability discovery and immutable plan preview behind the authenticated boundary.
5. Bind any later approval to the canonical principal, immutable plan digest, expiry, and single-use nonce.
6. Add mutation only after cancellation, replay, failure recovery, audit semantics, independent security review, and the disposable-VM gate are satisfied.

## Explicit non-goals

This record does not authorize changing the service to root, granting broad Incus privileges, switching bus type, enabling migration, adding data-moving methods, provisioning guests, transferring/restoring data, or changing production deployment policy. It does not claim a penetration test or deployment verification has occurred.

## Decision template

The maintainers should record, for each D1–D5:

- Selected option and rationale.
- Threats considered and rejected alternatives.
- Exact implementation/package files affected.
- Compatibility and migration plan for existing clients.
- Required tests and evidence.
- Reviewer and approval date.

Until those decisions are made and independently reviewed, retain the current fail-closed posture.

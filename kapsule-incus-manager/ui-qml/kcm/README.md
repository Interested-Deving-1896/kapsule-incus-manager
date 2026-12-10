# KDE System Settings integration

This optional KCM adds a native **Kapsule** module to KDE System Settings. It is a
thin client of the KIM session-bus service (\`org.KapsuleIncusManager\`) and uses
the same daemon that serves KIM's other frontends.

## Build

Enable the KCM explicitly when configuring \`ui-qml\`:

\`\`\`sh
cmake -S . -B build -DBUILD_KCM=ON
cmake --build build --target kcm_kapsule
\`\`\`

The optional target requires KDE Frameworks 6 KCMUtils and Kirigami development
packages. The default build remains unchanged when the option is off.

## Current scope

- Detects the KIM session-bus service.
- Lists Incus instances through the existing \`ListInstances\` D-Bus method.
- Starts and stops instances through \`ChangeInstanceState\`.
- Refreshes after KIM operation-completion signals.
- Does not implement destructive delete, force-stop, privileged configuration,
  or direct Incus access.

The KIM D-Bus XML currently has no Waydroid provisioning methods. The KIM daemon
has a Waydroid provisioning backend in its REST surface, but Android provisioning
and lifecycle controls are therefore shown as unavailable here until the D-Bus
contract and client expose them. This is an explicit feature-parity gap, not a
claim of complete ChromeOS parity.

The System Settings module is only a client. KIM remains the owner of container
and VM lifecycle, authorization, operations, and backend policy.

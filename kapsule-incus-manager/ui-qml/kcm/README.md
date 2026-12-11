# KDE System Settings integration

This optional KCM adds a native **Kapsule** module to KDE System Settings. It is a
thin client of the KIM session-bus service (`org.KapsuleIncusManager`) and uses
the same daemon that serves KIM's other frontends.

## Build

Enable the KCM explicitly when configuring `ui-qml`:

```sh
cmake -S . -B build -DBUILD_KCM=ON
cmake --build build --target kcm_kapsule
```

The optional target requires KDE Frameworks 6 KCMUtils and Kirigami development
packages. The default build remains unchanged when the option is off.

## Current scope

- Detects the KIM session-bus service.
- Lists Incus instances through the existing `ListInstances` D-Bus method.
- Starts and stops Linux containers and virtual machines through
  `ChangeInstanceState`.
- Lists Waydroid containers through the new `ListWaydroidFleet` D-Bus method.
- Creates Waydroid Android containers through the new
  `CreateWaydroidContainer` D-Bus method.
- Refreshes state after KIM operation-completion signals.
- Does not implement destructive delete, force-stop, privileged configuration,
  extension management, Android backup/restore, or direct Incus access.

The Waydroid methods delegate to KIM's existing provisioning backend. Generic
instance start/stop actions apply to Waydroid guests as well. More specialized
Android features (extensions, backup/restore, GPU/USB tuning and cloud sync)
remain follow-up work before claiming full ChromeOS feature parity.

The System Settings module is only a client. KIM remains the owner of guest
lifecycle, authorization, operations, and backend policy.

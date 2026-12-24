"""Compatibility import for the IES-owned Incus runtime.

KIM keeps this module path stable for its daemon and plugins while the actual
transport implementation is maintained by Incus Engine Subsystem.
"""

from ies_incus_runtime.client import IncusClient, IncusError, _RemoteConnection

__all__ = ["IncusClient", "IncusError"]

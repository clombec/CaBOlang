# SPDX-License-Identifier: AGPL-3.0-or-later
"""
kinds

The DUL record types, one module per group of CABO_DATA_CONTRACT.md. Only the
groups already in use are coded; the others come as connectors need them.
"""
from .devices import Device, DeviceKind, DeviceStatus, MediaFile, MediaKind

__all__ = ["Device", "DeviceKind", "DeviceStatus", "MediaFile", "MediaKind"]

# SPDX-License-Identifier: AGPL-3.0-or-later
"""
registry.py

The DUL types and actions this version of cabolang knows, by name, and the
reading helper that ignores what it does not know.

A type or action missing here is not an error: a newer connector may offer
it, and this reader simply leaves it aside (CABO_DATA_CONTRACT.md, section 0).
A cabinet's own types are named "x-<cabinet>.<type>" and read only by that
cabinet's modules.
"""
from collections.abc import Iterable
from typing import Any

from .base import DulRecord
from .kinds import Device, MediaFile

KINDS: dict[str, type[DulRecord]] = {
    "device": Device,
    "media_file": MediaFile,
}

# Action name -> what it does. Its parameters are described by the connector's
# manifest (ActionSpec), so a connector can add one without a new cabolang.
ACTIONS: dict[str, str] = {
    "media_file.read": "Read a media file or its thumbnail",
    "media_file.delete": "Delete a media file from its device",
    "media_file.copy_to": "Copy a media file to a folder",
    "device.clear": "Delete every media file of a device",
    "device.refresh": "Read a device again right away",
}

CUSTOM_PREFIX = "x-"


def is_custom(kind: str) -> bool:
    """Tell whether a type name is a cabinet's own ("x-<cabinet>.<type>").

    Args:
        kind: A DUL type name.

    Returns:
        True for a cabinet's own type.
    """
    return kind.startswith(CUSTOM_PREFIX)


def model_for(kind: str) -> type[DulRecord] | None:
    """Return the model of a DUL type, or None when this version lacks it.

    Args:
        kind: A DUL type name, e.g. "media_file".

    Returns:
        Its model class, or None for an unknown or custom type.
    """
    return KINDS.get(kind)


def parse_records(kind: str, rows: Iterable[dict[str, Any]]) -> list[DulRecord] | None:
    """Turn a connector's rows into DUL records.

    Unknown fields of a row are dropped. An unknown type gives None, to be
    ignored by the caller.

    Args:
        kind: The DUL type name of the rows.
        rows: The records as received (JSON objects).

    Returns:
        The validated records, or None if the type is unknown.

    Raises:
        pydantic.ValidationError: If a row breaks its type's rules (a
            required field missing, a wrong value): a connector bug.
    """
    model = model_for(kind)
    if model is None:
        return None
    return [model.model_validate(row) for row in rows]

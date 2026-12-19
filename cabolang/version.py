# SPDX-License-Identifier: AGPL-3.0-or-later
"""
version.py

The DUL version this package implements, and the compatibility rule between
a connector's DUL version and a reader's.

DUL versions are "MAJOR.MINOR.PATCH":
- PATCH: wording, documentation, fixes; nothing changes for anyone;
- MINOR: something added (a type, an optional field, an action); older
  readers ignore it;
- MAJOR: something renamed or removed; both sides must move together.
While MAJOR is 0 (draft), a MINOR change may still break, so MINOR must match.
"""
DUL_VERSION = "0.10.0"


def _parts(version: str) -> tuple[int, int, int]:
    major, minor, patch = (int(p) for p in version.split("."))
    return major, minor, patch


def is_compatible(connector_version: str, reader_version: str = DUL_VERSION) -> bool:
    """Tell whether a reader can use a connector speaking another DUL version.

    Args:
        connector_version: The DUL version of the connector's manifest.
        reader_version: The reader's DUL version. Defaults to this package's.

    Returns:
        True when both share the MAJOR version (and the MINOR one while the
        MAJOR is 0).

    Raises:
        ValueError: If a version is not "MAJOR.MINOR.PATCH".

    Example:
        >>> is_compatible("1.4.0", "1.2.3")
        True
    """
    try:
        connector, reader = _parts(connector_version), _parts(reader_version)
    except ValueError as exc:
        raise ValueError(
            f"not a MAJOR.MINOR.PATCH version: {connector_version!r} / {reader_version!r}"
        ) from exc
    if connector[0] != reader[0]:
        return False
    return connector[0] != 0 or connector[1] == reader[1]

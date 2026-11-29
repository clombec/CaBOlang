# SPDX-License-Identifier: AGPL-3.0-or-later
"""
errors.py

Errors a connector raises on reads, the same for every connector, so that
CaBO handles them without knowing the source software. Writes do not raise:
they answer an ActionResult (done / not_sent / unknown).
"""


class DulError(Exception):
    """Base of every DUL error."""


class SourceUnavailable(DulError):
    """The source cannot be reached: not configured, credentials refused,
    network down. Nothing was read."""


class SourceError(DulError):
    """The source answered, but not as expected (a page that cannot be read,
    a malformed answer). Nothing usable was read."""


class NotProvided(DulError):
    """The connector does not provide this type or action (see its manifest)."""


class RecordChanged(DulError):
    """A write was refused because the record changed in the source since it
    was read (the snapshot no longer matches). Nothing was sent.

    Attributes:
        fields: The fields that changed.
    """

    def __init__(self, message: str = "", fields: list[str] | None = None) -> None:
        super().__init__(message)
        self.fields = list(fields or [])

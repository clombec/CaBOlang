# SPDX-License-Identifier: AGPL-3.0-or-later
"""
actions.py

Writes in DUL: CaBO asks a connector to do a named action (send an SMS,
delete a photo…) and gets an ActionResult back.

A write succeeds only when its target confirms it. When it fails, the result
says whether anything left (CABO_DATA_CONTRACT.md, section 12):
- not_sent: nothing reached the target, the action can be sent again;
- unknown: it may have been applied; never send it again without checking.
"""
from enum import Enum
from typing import Any

from pydantic import Field

from .base import DulModel, NonEmptyText


class Outcome(str, Enum):
    """What happened to an action."""

    DONE = "done"
    NOT_SENT = "not_sent"
    UNKNOWN = "unknown"


class ActionRequest(DulModel):
    """One action CaBO asks a connector to do.

    Attributes:
        action: Its name, as listed in the connector's manifest
            (e.g. "media_file.delete").
        params: Its parameters, as described by the manifest's ActionSpec.
        snapshot: The record as CaBO last read it. When given, the connector
            refuses the action if the record changed since, and sends nothing.
    """

    action: NonEmptyText
    params: dict[str, Any] = Field(default_factory=dict)
    snapshot: dict[str, Any] | None = None


class ActionResult(DulModel):
    """The answer to an ActionRequest.

    Attributes:
        outcome: done, not_sent or unknown.
        message: Text for the user, in French, mostly on failure
            (e.g. "Appareil photo hors ligne").
        record_id: The id of the record created or changed, if any.
        data: Anything else the action returns.
    """

    outcome: Outcome
    message: str = ""
    record_id: str | None = None
    data: dict[str, Any] = Field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """Whether the action was done."""
        return self.outcome is Outcome.DONE

    @property
    def can_retry(self) -> bool:
        """Whether sending the action again is safe (nothing left)."""
        return self.outcome is Outcome.NOT_SENT

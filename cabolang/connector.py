# SPDX-License-Identifier: AGPL-3.0-or-later
"""
connector.py

The contract of a connector that runs inside CaBO's own process (such as
OrthoAParse's), and how CaBO finds it without importing it.

A connector package declares itself under the entry point group
"cabo.connectors" (pyproject.toml):

    [project.entry-points."cabo.connectors"]
    orthoadvance = "orthoaget.dul:OrthoAdvanceConnector"

CaBO loads it with load_connector() and only speaks DUL with it. A
connector reached over the network (CaBOme) offers the same operations as
HTTP routes instead.
"""
from abc import ABC, abstractmethod
from importlib.metadata import entry_points
from typing import Any

from .actions import ActionRequest, ActionResult
from .base import DulRecord
from .manifest import ConfigField, Health, Manifest

ENTRY_POINT_GROUP = "cabo.connectors"


class ConnectorSession(ABC):
    """One working session with the source: reads and actions share it.

    Used as a context manager; closing it ends the session with the source.
    """

    def __enter__(self) -> "ConnectorSession":
        return self

    def __exit__(self, *exc_info: Any) -> None:
        self.close()

    def close(self) -> None:
        """End the session with the source."""

    @abstractmethod
    def read(self, kind: str, **filters: Any) -> list[DulRecord]:
        """Return the source's records of one DUL type.

        Args:
            kind: A type of the manifest.
            **filters: Read filters among those the manifest lists for it.

        Returns:
            The records.

        Raises:
            cabolang.errors.NotProvided: If the type is not provided.
            cabolang.errors.SourceUnavailable: If the source cannot be reached.
            cabolang.errors.SourceError: If its answer cannot be read.
        """

    @abstractmethod
    def do(self, request: ActionRequest) -> ActionResult:
        """Do an action in the source.

        Args:
            request: The action and its parameters.

        Returns:
            What happened (done, not_sent or unknown); never raises for a
            failed write.

        Raises:
            cabolang.errors.NotProvided: If the action is not provided.
            cabolang.errors.RecordChanged: If the snapshot no longer matches.
        """


class Connector(ABC):
    """A connector running in CaBO's process."""

    @abstractmethod
    def manifest(self) -> Manifest:
        """Return its manifest: types, actions, settings, health."""

    @abstractmethod
    def open(self, **options: Any) -> ConnectorSession:
        """Open a working session with the source.

        Args:
            **options: Hints for this session; a connector ignores those it
                does not know (e.g. full_patient_data=True: load every
                patient's details, for a full refresh).

        Raises:
            cabolang.errors.SourceUnavailable: If the source cannot be reached.
        """

    def config_schema(self) -> list[ConfigField]:
        """Return the settings CaBO must show for it (none by default)."""
        return []

    def settings(self) -> dict[str, Any]:
        """Return its settings in use, secrets left out."""
        return {}

    def configure(self, values: dict[str, Any]) -> dict[str, Any]:
        """Check, apply and keep settings set from CaBO.

        Args:
            values: Settings keyed as in config_schema(); only those given change.

        Returns:
            Its settings in use afterwards, secrets left out.

        Raises:
            ValueError: If a value is refused (message in French).
        """
        raise ValueError("Ce connecteur n'a pas de réglages.")

    def health(self) -> Health:
        """Return its current state, cheaply (no request to the source)."""
        return Health()

    def check_connection(self) -> Health:
        """Contact the source and tell whether it answers (may take a while).

        Returns:
            Its state, with `until` when the connection has a known end.
            Defaults to health() for a connector with nothing to contact.
        """
        return self.health()

    def setup_logging(self) -> bool:
        """Install the connector's own log handlers on the root logger, if it has any.

        Returns:
            True if it did; False to let CaBO set up its logs itself.
        """
        return False

    def log_location(self) -> tuple[str, str] | None:
        """Return where the logs set up by setup_logging() are written.

        Returns:
            (folder, current file name), or None if it sets up no log file.
        """
        return None

    def backup_files(self) -> list[tuple[str, str]]:
        """Return the local files CaBO's backup should carry for it.

        Returns:
            (name in the archive, absolute path) pairs; secrets excluded.
        """
        return []

    def forget(self) -> list[str]:
        """Erase everything the connector keeps on this machine: its settings,
        caches and secrets (keyring), as when CaBO is reset to zero.

        The source itself is never touched. Afterwards the connector is not
        configured, as on a new machine. CaBO backs up first (backup_files).

        Returns:
            What was erased, in French, for CaBO's journal (no secret, no
            path holding personal data); empty if nothing was kept.

        Raises:
            OSError: If a file cannot be removed.
        """
        return []

    # ── A person's consent (OAuth), given once per machine from CaBO ────────

    def needs_authorization(self) -> bool:
        """Whether the source needs a person's consent before it can be read.

        Returns:
            True for a connector whose access a person grants in a browser
            (OAuth); False by default.
        """
        return False

    def authorization_start(self) -> str:
        """Start a consent: CaBO opens the returned address in a browser.

        A connector whose redirect address is on this machine may also wait
        for the browser's return there by itself (see authorization_finish).

        Returns:
            The consent page's address.

        Raises:
            ValueError: If it cannot start (e.g. settings missing; French message).
        """
        raise ValueError("Ce connecteur ne demande pas d'autorisation.")

    def authorization_finish(self, callback_url: str | None = None) -> Health:
        """Finish the consent started last.

        Args:
            callback_url: The address the browser reached after the consent,
                pasted by the person; None when the connector caught it
                itself (it then says whether it did).

        Returns:
            The state afterwards (OK once authorized).

        Raises:
            ValueError: If the consent failed or was not started (French
                message). The address holds a one-time code: never log it.
        """
        raise ValueError("Ce connecteur ne demande pas d'autorisation.")


def load_connector(name: str | None = None) -> Connector | None:
    """Return an instance of an installed in-process connector.

    Args:
        name: The entry point's name (e.g. "orthoadvance"). Defaults to the
            first one installed.

    Returns:
        The connector, or None if none (or not that one) is installed.
    """
    found = entry_points(group=ENTRY_POINT_GROUP)
    for entry in found:
        if name is None or entry.name == name:
            return entry.load()()
    return None

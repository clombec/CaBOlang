# SPDX-License-Identifier: AGPL-3.0-or-later
"""
manifest.py

How a connector introduces itself to CaBO: the manifest lists the DUL types it
provides (and which of their fields it fills), the actions it can do, the
settings it needs and its current health. CaBO shows a module only when the
connectors' manifests offer what the module needs.

The settings are described, not stored, here: CaBO draws a form from the
ConfigFields, sends the values back to the connector, which checks and keeps
them (CABO_DATA_CONTRACT.md, section 13).
"""
from enum import Enum
from typing import Any, Self

from pydantic import AwareDatetime, Field, model_validator

from .base import DulModel, NonEmptyText

# A connector id or a config key: lower case, digits, "_" and "-".
IDENTIFIER_PATTERN = r"^[a-z0-9][a-z0-9_-]*$"
# "MAJOR.MINOR.PATCH"
VERSION_PATTERN = r"^\d+\.\d+\.\d+$"


class ConfigFieldType(str, Enum):
    """How CaBO draws and checks one setting or action parameter."""

    TEXT = "text"
    URL = "url"
    HOST = "host"          # host name or IP address, optional ":port"
    FOLDER = "folder"      # a folder path on the connector's machine
    SECRET = "secret"      # never shown back nor stored by CaBO
    INT = "int"
    BOOL = "bool"
    CHOICE = "choice"
    MULTI_CHOICE = "multi_choice"
    LIST = "list"          # a list of texts, for action parameters (e.g. ids)


class Choice(DulModel):
    """One option of a choice field.

    Attributes:
        value: What is sent back to the connector.
        label: What CaBO shows, in French.
    """

    value: NonEmptyText
    label: NonEmptyText


class ConfigField(DulModel):
    """One setting of a connector, or one parameter of an action.

    Attributes:
        key: Name of the value sent back to the connector.
        label: Shown by CaBO, in French.
        type: How the value is drawn and checked.
        required: Whether a value must be given.
        default: The value proposed when none is set.
        help: A short explanation shown under the field, in French.
        choices: The options of a choice or multi_choice field.
        show_if: Show the field only when other fields have these values,
            e.g. {"photo_source": "folder"}.
    """

    key: str = Field(pattern=IDENTIFIER_PATTERN)
    label: NonEmptyText
    type: ConfigFieldType = ConfigFieldType.TEXT
    required: bool = False
    default: Any = None
    help: str = ""
    choices: list[Choice] = Field(default_factory=list)
    show_if: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check_choices(self) -> Self:
        is_choice = self.type in (ConfigFieldType.CHOICE, ConfigFieldType.MULTI_CHOICE)
        if is_choice and not self.choices:
            raise ValueError(f"field {self.key!r}: a {self.type.value} field needs choices")
        if not is_choice and self.choices:
            raise ValueError(f"field {self.key!r}: only choice fields have choices")
        if self.type is ConfigFieldType.SECRET and self.default is not None:
            raise ValueError(f"field {self.key!r}: a secret field has no default")
        return self


class Freshness(str, Enum):
    """How up to date a type's records are."""

    LIVE = "live"          # read from the source on each request
    NIGHTLY = "nightly"    # copied once a day by the connector


class KindSupport(DulModel):
    """What a connector provides for one DUL type.

    Attributes:
        fields: The type's fields it fills (the common id, updated_at and
            extra need not be listed). A field left out is "not provided":
            CaBO hides what depends on it. A listed field may still be empty
            on some records.
        filters: The read filters it accepts (e.g. "from", "to", "patient").
        freshness: live or nightly.
        match_keys: How CaBO tells that a record of this connector and one of
            another connector are the same thing, to merge them. Tried in
            order; each is a group of fields that must all be equal and
            filled. A field may name one key of a dict field, e.g.
            [["external_ids.logos"], ["last_name", "first_name", "birth_date"]].
            Empty: records of this type are never merged.
    """

    fields: list[NonEmptyText] = Field(default_factory=list)
    filters: list[NonEmptyText] = Field(default_factory=list)
    freshness: Freshness = Freshness.LIVE
    match_keys: list[list[NonEmptyText]] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_match_keys(self) -> Self:
        if any(not group for group in self.match_keys):
            raise ValueError("a match key group needs at least one field")
        return self


class ActionSpec(DulModel):
    """One action a connector can do.

    Attributes:
        name: Its DUL name, e.g. "media_file.delete".
        label: Shown by CaBO, in French.
        params: Its parameters, described like settings.
        idempotent: Whether doing it twice has the same effect as once.
    """

    name: NonEmptyText
    label: str = ""
    params: list[ConfigField] = Field(default_factory=list)
    idempotent: bool = False


class ConnectorCategory(str, Enum):
    """What kind of connector it is."""

    BUSINESS_SOFTWARE = "business_software"   # OrthoAParse, LogosParse…
    LOCAL = "local"                           # CaBOme
    MESSAGING = "messaging"                   # an SMS service
    MAIL = "mail"                             # SMTP / IMAP
    OTHER = "other"


class HealthStatus(str, Enum):
    """A connector's state, as shown by CaBO."""

    OK = "ok"
    WARNING = "warning"        # works, with something to look at
    ERROR = "error"            # does not work (e.g. credentials refused)
    NOT_CONFIGURED = "not_configured"


class Health(DulModel):
    """A connector's current state.

    Attributes:
        status: ok, warning, error or not_configured.
        message: Shown by CaBO, in French (e.g. "Appareil photo hors ligne").
        until: When this state ends, if known (e.g. a session's expiry).
    """

    status: HealthStatus = HealthStatus.OK
    message: str = ""
    until: AwareDatetime | None = None


class Manifest(DulModel):
    """How a connector introduces itself to CaBO.

    Attributes:
        connector_id: Stable id, e.g. "orthoadvance", "cabome".
        label: Shown by CaBO.
        category: What kind of connector it is.
        version: The connector's own version.
        dul_version: The DUL version it implements (cabolang.DUL_VERSION).
        machine: Name of the computer it runs on (one CaBOme per PC later).
        provides: DUL type name -> what it provides for it. A type unknown to
            the reader is ignored.
        actions: The actions it can do. What a connector can do is said by the
            actions it lists, never by a flag: e.g. only a connector able to
            create a gallery lists "gallery.create".
        config_schema: The settings CaBO must show for it.
        health: Its current state.
    """

    connector_id: str = Field(pattern=IDENTIFIER_PATTERN)
    label: NonEmptyText
    category: ConnectorCategory
    version: str = Field(pattern=VERSION_PATTERN)
    dul_version: str = Field(pattern=VERSION_PATTERN)
    machine: str = ""
    provides: dict[str, KindSupport] = Field(default_factory=dict)
    actions: list[ActionSpec] = Field(default_factory=list)
    config_schema: list[ConfigField] = Field(default_factory=list)
    health: Health = Field(default_factory=Health)

    @model_validator(mode="after")
    def _check_unique_names(self) -> Self:
        for what, names in (
            ("action", [a.name for a in self.actions]),
            ("config key", [f.key for f in self.config_schema]),
        ):
            duplicates = sorted({n for n in names if names.count(n) > 1})
            if duplicates:
                raise ValueError(f"duplicate {what}: {', '.join(duplicates)}")
        return self

    def action(self, name: str) -> ActionSpec | None:
        """Return the spec of one action, or None if the connector lacks it.

        Args:
            name: The action's DUL name.

        Returns:
            Its ActionSpec, or None.
        """
        return next((a for a in self.actions if a.name == name), None)

    def provides_field(self, kind: str, field: str) -> bool:
        """Tell whether the connector fills a field of a type.

        Args:
            kind: A DUL type name, e.g. "media_file".
            field: One of its fields.

        Returns:
            True if the type is provided and the field listed (the common
            id, updated_at and extra always are).
        """
        support = self.provides.get(kind)
        if support is None:
            return False
        return field in ("id", "updated_at", "extra") or field in support.fields

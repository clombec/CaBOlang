# SPDX-License-Identifier: AGPL-3.0-or-later
"""
base.py

Building blocks shared by every DUL type: the field types (money, minutes,
color…), the personal-data marker and the base record.

Rules applied here (see CABO_DATA_CONTRACT.md, section 0):
- every record has an opaque text `id`, an optional `updated_at` and a free
  `extra` dictionary;
- a field a reader does not know is ignored, never an error, so a newer
  connector can talk to an older CaBO;
- an optional field defaults to None: whether a connector fills it at all is
  said by its manifest, not by the record.
"""
from decimal import Decimal
from typing import Annotated, Any

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    StringConstraints,
)

PII_KEY = "pii"
IDENTITY_KEY = "identity"

# A required, non-blank text: an id, a label.
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
# An amount in euros, 2 decimals at most.
Money = Annotated[Decimal, Field(max_digits=12, decimal_places=2)]
# A duration in minutes.
Minutes = NonNegativeInt
# A color, "#rrggbb".
Color = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
# A link opening the record in its source software.
Url = Annotated[str, StringConstraints(min_length=1)]
# The id of another record of the same connector.
Ref = NonEmptyText
# Normalised tags, from the list known by CaBO (CABO_DATA_CONTRACT.md, 3.4).
Tags = list[NonEmptyText]


def pii(identity: bool = False, **kwargs: Any) -> Any:
    """Declare a field holding personal data (name, phone, free text…).

    CaBO keeps such fields out of anonymous statistics, logs and what it sends
    to an AI model.

    Args:
        identity: The field tells who the patient is (name, phone, email,
            address, birth date), not free text. Only the patient type should
            carry identity: other types refer to a patient by its id, and CaBO
            keeps identities in one encrypted place.
        **kwargs: Any other argument of pydantic's Field (default, description…).

    Returns:
        The pydantic field information, marked as personal data.

    Example:
        >>> class Patient(DulRecord):
        ...     last_name: str = pii()
    """
    extra = dict(kwargs.pop("json_schema_extra", None) or {})
    extra[PII_KEY] = True
    if identity:
        extra[IDENTITY_KEY] = True
    kwargs.setdefault("default", None)
    return Field(json_schema_extra=extra, **kwargs)


def pii_fields(model: type[BaseModel]) -> set[str]:
    """Return the names of a model's fields marked as personal data.

    Args:
        model: A DUL model class.

    Returns:
        The names of its fields declared with pii().
    """
    return {
        name for name, info in model.model_fields.items()
        if isinstance(info.json_schema_extra, dict) and info.json_schema_extra.get(PII_KEY)
    }


def identity_fields(model: type[BaseModel]) -> set[str]:
    """Return the names of a model's fields that tell who a patient is.

    Args:
        model: A DUL model class.

    Returns:
        The names of its fields declared with pii(identity=True).
    """
    return {
        name for name, info in model.model_fields.items()
        if isinstance(info.json_schema_extra, dict)
        and info.json_schema_extra.get(IDENTITY_KEY)
    }


class DulModel(BaseModel):
    """Base of every DUL model: unknown fields are ignored, never an error."""

    model_config = ConfigDict(extra="ignore", use_enum_values=False)


class DulRecord(DulModel):
    """Base of every DUL record type.

    Attributes:
        id: Opaque text, unique for one connector and one type. Never assumed
            to be a number.
        updated_at: When the record last changed in its source, if known.
        extra: Free room for what DUL does not declare yet. Generic CaBO
            modules never read it; a cabinet's own modules may.
    """

    id: NonEmptyText
    updated_at: AwareDatetime | None = None
    extra: dict[str, Any] = Field(default_factory=dict)


def declared_fields(model: type[DulRecord]) -> set[str]:
    """Return the fields a connector may list in its manifest for a type.

    The common fields (id, updated_at, extra) are always there and need no
    declaration.

    Args:
        model: A DUL record class.

    Returns:
        The names of its own fields.
    """
    return set(model.model_fields) - set(DulRecord.model_fields)

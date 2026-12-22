# SPDX-License-Identifier: AGPL-3.0-or-later
"""
cabolang

DUL (Dental Unified Language): the data standard shared by CaBO and its
connectors (OrthoAParse, LogosParse, CaBOme…). The human-readable
specification is CABO_DATA_CONTRACT.md; this package is its code.
"""
from importlib.metadata import PackageNotFoundError, version as _package_version

from .actions import ActionRequest, ActionResult, Outcome
from .base import DulModel, DulRecord, declared_fields, identity_fields, pii, pii_fields
from .connector import Connector, ConnectorSession, load_connector
from .errors import DulError, NotProvided, RecordChanged, SourceError, SourceUnavailable
from .manifest import (
    ActionSpec,
    Choice,
    ConfigField,
    ConfigFieldType,
    ConnectorCategory,
    Freshness,
    Health,
    HealthStatus,
    KindSupport,
    Manifest,
)
from .photos import PHOTO_FILE, PhotoFiled, PhotoPlace
from .registry import ACTIONS, KINDS, is_custom, model_for, parse_records
from .version import DUL_VERSION, is_compatible

try:
    __version__ = _package_version("cabolang")
except PackageNotFoundError:  # pragma: no cover - run from a source checkout
    __version__ = "0.0.0"

__all__ = [
    "ACTIONS", "ActionRequest", "ActionResult", "ActionSpec", "Choice", "ConfigField",
    "Connector", "ConnectorSession", "DulError", "NotProvided", "RecordChanged", "SourceError",
    "SourceUnavailable", "load_connector", "ConfigFieldType", "ConnectorCategory",
    "DUL_VERSION", "DulModel", "DulRecord",
    "Freshness", "Health", "HealthStatus", "KINDS", "KindSupport", "Manifest", "Outcome",
    "declared_fields", "is_compatible", "is_custom", "model_for", "parse_records", "pii",
    "identity_fields", "pii_fields", "PHOTO_FILE", "PhotoFiled", "PhotoPlace",
]

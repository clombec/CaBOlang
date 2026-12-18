# SPDX-License-Identifier: AGPL-3.0-or-later
"""
testing.py

Conformance checks every connector runs in its own tests, so that all of them
follow DUL the same way:

    from cabolang.testing import check_identity, check_manifest, check_records

    def test_manifest():
        assert check_manifest(connector.manifest()) == []

Each check returns the problems found, in English, as a list (empty when all
is right), rather than stopping at the first one.
"""
from collections.abc import Iterable
from typing import Any

from pydantic import ValidationError

from .base import declared_fields, identity_fields
from .manifest import Manifest
from .registry import is_custom, model_for
from .version import DUL_VERSION, is_compatible


def _as_manifest(manifest: Manifest | dict[str, Any]) -> tuple[Manifest | None, list[str]]:
    if isinstance(manifest, Manifest):
        return manifest, []
    try:
        return Manifest.model_validate(manifest), []
    except ValidationError as exc:
        return None, [f"manifest: {error['loc']}: {error['msg']}" for error in exc.errors()]


def check_manifest(manifest: Manifest | dict[str, Any]) -> list[str]:
    """Check a connector's manifest against this version of DUL.

    Checked: the manifest's own rules; its DUL version; for every provided
    type this version knows, that the listed fields exist, that the
    type's required fields are listed and that its match keys name listed
    fields; that every show_if names a setting.
    Types and actions this version does not know are allowed.

    Args:
        manifest: The manifest, as a Manifest or as received (JSON object).

    Returns:
        The problems found; empty when the manifest is right.
    """
    parsed, problems = _as_manifest(manifest)
    if parsed is None:
        return problems
    if not is_compatible(parsed.dul_version):
        problems.append(
            f"dul_version {parsed.dul_version} is not compatible with {DUL_VERSION}"
        )
    for kind, support in parsed.provides.items():
        model = model_for(kind)
        if model is None:
            continue
        own = declared_fields(model)
        unknown = sorted(set(support.fields) - own)
        if unknown:
            problems.append(f"{kind}: unknown fields listed: {', '.join(unknown)}")
        required = {name for name in own if model.model_fields[name].is_required()}
        missing = sorted(required - set(support.fields))
        if missing:
            problems.append(f"{kind}: required fields not listed: {', '.join(missing)}")
        for group in support.match_keys:
            for key in group:
                if key.split(".", 1)[0] not in support.fields:
                    problems.append(f"{kind}: match key {key!r} is not a listed field")
    keys = {field.key for field in parsed.config_schema}
    for field in parsed.config_schema:
        for key in sorted(set(field.show_if) - keys):
            problems.append(f"config {field.key}: show_if names unknown setting {key!r}")
    return problems


def check_records(kind: str, rows: Iterable[dict[str, Any]],
                  manifest: Manifest | dict[str, Any]) -> list[str]:
    """Check records a connector sends for one type against its manifest.

    Checked: every row follows the type's rules, and fills only the fields
    the manifest lists for the type (a listed field may be empty). A type
    this version does not know, or a cabinet's own type, is not checked.

    Args:
        kind: The DUL type name.
        rows: The records as the connector sends them (JSON objects).
        manifest: The connector's manifest.

    Returns:
        The problems found; empty when the records are right.
    """
    parsed, problems = _as_manifest(manifest)
    if parsed is None:
        return problems
    model = model_for(kind)
    if model is None or is_custom(kind):
        return []
    if kind not in parsed.provides:
        return [f"{kind}: records sent for a type the manifest does not provide"]
    listed = set(parsed.provides[kind].fields)
    for index, row in enumerate(rows):
        try:
            record = model.model_validate(row)
        except ValidationError as exc:
            problems.extend(
                f"{kind}[{index}]: {error['loc']}: {error['msg']}" for error in exc.errors()
            )
            continue
        filled = {name for name in declared_fields(model) if getattr(record, name) is not None}
        for name in sorted(filled - listed):
            problems.append(f"{kind}[{index}]: field {name!r} filled but not in the manifest")
    return problems


def check_identity(kind: str, rows: Iterable[dict[str, Any]]) -> list[str]:
    """Check that records of a type other than patient carry no identity.

    Only the patient type tells who a patient is (name, phone, email,
    address, birth date); other types refer to a patient by its id. Free text
    (notes) is personal data but not identity, and is not checked.

    Args:
        kind: The DUL type name.
        rows: The records as the connector sends them (JSON objects).

    Returns:
        The problems found; empty when the records are anonymous.
    """
    model = model_for(kind)
    if kind == "patient" or model is None:
        return []
    fields = sorted(identity_fields(model))
    return [f"{kind}[{index}]: identity field {name!r} filled outside patient"
            for index, row in enumerate(rows)
            for name in fields if row.get(name) not in (None, "")]

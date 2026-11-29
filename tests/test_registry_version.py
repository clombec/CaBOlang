# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_registry_version.py

Tests of the type registry, the reading helper and the version rule.
"""
import pytest
from pydantic import ValidationError

import cabolang
from cabolang import is_compatible, is_custom, model_for, parse_records
from cabolang.kinds import MediaFile


def test_known_and_unknown_types():
    assert model_for("media_file") is MediaFile
    assert model_for("sterilization_cycle") is None  # not coded yet
    assert model_for("x-cab1.proth_plan") is None


def test_custom_prefix():
    assert is_custom("x-cab1.proth_plan")
    assert not is_custom("media_file")


def test_parse_records_validates_and_drops_unknown_fields(photo_row):
    photo_row["exif"] = {"iso": 200}
    records = parse_records("media_file", [photo_row])
    assert isinstance(records[0], MediaFile)
    assert not hasattr(records[0], "exif")


def test_parse_records_ignores_unknown_types():
    assert parse_records("sterilization_cycle", [{"id": "1"}]) is None


def test_parse_records_raises_on_a_broken_row():
    with pytest.raises(ValidationError):
        parse_records("media_file", [{"id": "1"}])


@pytest.mark.parametrize("connector, reader, expected", [
    ("1.4.0", "1.2.3", True),    # newer minor: the reader ignores what it lacks
    ("1.0.0", "1.9.9", True),
    ("2.0.0", "1.9.9", False),   # major change
    ("0.1.5", "0.1.0", True),    # draft: same minor
    ("0.2.0", "0.1.0", False),   # draft: a minor change may break
])
def test_is_compatible(connector, reader, expected):
    assert is_compatible(connector, reader) is expected


def test_is_compatible_defaults_to_this_version():
    assert is_compatible(cabolang.DUL_VERSION)


@pytest.mark.parametrize("bad", ["1.0", "one.two.three", ""])
def test_is_compatible_refuses_malformed_versions(bad):
    with pytest.raises(ValueError):
        is_compatible(bad)

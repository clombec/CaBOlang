# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_base.py

Tests of the shared field types, the personal-data marker and the base record.
"""
from decimal import Decimal

import pytest
from pydantic import ValidationError

from cabolang.base import (
    Color,
    DulRecord,
    Minutes,
    Money,
    declared_fields,
    pii,
    pii_fields,
)


class Sample(DulRecord):
    """A record using every shared field type."""

    amount: Money | None = None
    duration: Minutes | None = None
    color: Color | None = None
    last_name: str | None = pii()


def test_id_is_required_and_not_blank():
    with pytest.raises(ValidationError):
        Sample()
    with pytest.raises(ValidationError):
        Sample(id="   ")


def test_id_is_text_even_when_numeric():
    assert Sample(id="3135").id == "3135"
    with pytest.raises(ValidationError):
        Sample(id=3135)  # strict about type: an id is never a number


def test_unknown_fields_are_ignored():
    record = Sample(id="1", field_from_the_future="x")
    assert not hasattr(record, "field_from_the_future")


def test_optional_fields_default_to_none_and_extra_to_empty():
    record = Sample(id="1")
    assert record.amount is None and record.last_name is None
    assert record.extra == {}
    assert Sample(id="2").extra is not record.extra


def test_money_keeps_two_decimals_at_most():
    assert Sample(id="1", amount="450.00").amount == Decimal("450.00")
    with pytest.raises(ValidationError):
        Sample(id="1", amount="450.001")


def test_minutes_are_non_negative():
    with pytest.raises(ValidationError):
        Sample(id="1", duration=-5)


@pytest.mark.parametrize("value", ["#8ef0f5", "#ABCDEF"])
def test_color_accepts_rrggbb(value):
    assert Sample(id="1", color=value).color == value


@pytest.mark.parametrize("value", ["8ef0f5", "#fff", "red", "#12345g"])
def test_color_refuses_other_forms(value):
    with pytest.raises(ValidationError):
        Sample(id="1", color=value)


def test_updated_at_needs_a_time_zone():
    with pytest.raises(ValidationError):
        Sample(id="1", updated_at="2026-11-29T10:00:00")
    assert Sample(id="1", updated_at="2026-11-29T10:00:00+01:00").updated_at.tzinfo


def test_pii_fields_are_listed():
    assert pii_fields(Sample) == {"last_name"}


def test_pii_marker_reaches_the_json_schema():
    schema = Sample.model_json_schema()
    assert schema["properties"]["last_name"]["pii"] is True
    assert "pii" not in schema["properties"]["color"]


def test_declared_fields_leave_out_the_common_ones():
    assert declared_fields(Sample) == {"amount", "duration", "color", "last_name"}

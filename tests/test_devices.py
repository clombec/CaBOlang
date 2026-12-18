# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_devices.py

Tests of the device and media file types.
"""
import pytest
from pydantic import ValidationError

from cabolang.kinds import Device, DeviceKind, DeviceStatus, MediaFile, MediaKind


def test_photo_row_is_valid(photo_row):
    photo = MediaFile.model_validate(photo_row)
    assert photo.media_kind is MediaKind.IMAGE
    assert photo.taken_at.utcoffset().total_seconds() == 3600


def test_media_file_needs_source_and_name():
    with pytest.raises(ValidationError):
        MediaFile(id="1", name="PICT0001.JPG")
    with pytest.raises(ValidationError):
        MediaFile(id="1", source="camera")


def test_media_file_optional_fields_default_to_none():
    photo = MediaFile(id="1", source="camera", name="PICT0001.JPG")
    assert photo.taken_at is None and photo.copied is None


def test_media_file_size_is_not_negative(photo_row):
    photo_row["size"] = -1
    with pytest.raises(ValidationError):
        MediaFile.model_validate(photo_row)


def test_media_file_date_needs_a_time_zone(photo_row):
    photo_row["taken_at"] = "2026-11-29T10:51:00"  # FAT dates have none: the connector adds it
    with pytest.raises(ValidationError):
        MediaFile.model_validate(photo_row)


def test_device_round_trip_through_json():
    device = Device(id="camera", label="Appareil photo", device_kind="camera",
                    status="offline", config_summary="192.168.240.50")
    again = Device.model_validate_json(device.model_dump_json())
    assert again == device
    assert again.device_kind is DeviceKind.CAMERA and again.status is DeviceStatus.OFFLINE


def test_unknown_device_kind_is_refused():
    with pytest.raises(ValidationError):
        Device(id="x", label="Grille-pain", device_kind="toaster", status="online")


def test_media_file_may_name_its_patient_and_link(photo_row):

    photo = MediaFile.model_validate({**photo_row, "patient": "186137",
                                      "url": "https://example.org/files/1"})
    assert photo.patient == "186137" and photo.url.endswith("/files/1")
    assert MediaFile.model_validate(photo_row).patient is None

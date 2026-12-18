# SPDX-License-Identifier: AGPL-3.0-or-later
"""
devices.py

DUL types of the cabinet's equipment, provided by CaBOme (the local
connector): the devices themselves and the files read from them, such as the
camera's photos (CABO_DATA_CONTRACT.md, sections 8 and 9).
"""
from enum import Enum

from pydantic import AwareDatetime, NonNegativeInt

from ..base import DulRecord, NonEmptyText, Ref, Url


class DeviceKind(str, Enum):
    """What a device is."""

    CAMERA = "camera"
    FOLDER = "folder"          # a local or network folder read as a source
    STERILIZER = "sterilizer"
    XRAY = "xray"
    SCANNER = "scanner"
    SENSOR = "sensor"
    PRINTER = "printer"
    OTHER = "other"


class DeviceStatus(str, Enum):
    """Whether a device can be reached."""

    ONLINE = "online"
    OFFLINE = "offline"        # e.g. the camera is switched off
    ERROR = "error"


class MediaKind(str, Enum):
    """What a media file holds."""

    IMAGE = "image"
    VIDEO = "video"
    RAW = "raw"                # a camera's raw image (CR2, NEF…)
    OTHER = "other"


class Device(DulRecord):
    """One device or source of the cabinet, as seen by a local connector.

    Attributes:
        label: Shown by CaBO, e.g. "Appareil photo".
        device_kind: What it is.
        status: Whether it can be reached now.
        last_seen: When it was last reached.
        config_summary: Short reminder of its settings, e.g. "192.168.240.50".
    """

    label: NonEmptyText
    device_kind: DeviceKind
    status: DeviceStatus
    last_seen: AwareDatetime | None = None
    config_summary: str | None = None


class MediaFile(DulRecord):
    """One file read from a device: a photo of the camera's card, a file of a
    watched folder…

    Its id is the connector's own and stays the same as long as the file
    does (a card recycling its file names gets new ids).

    Attributes:
        source: The device it comes from.
        name: File name, e.g. "PICT2821.JPG".
        path: Where it is on the device, e.g. "/DCIM/100__TSB/PICT2821.JPG".
        taken_at: When it was taken (or written, without better).
        size: Size in bytes.
        media_kind: What it holds.
        has_thumbnail: Whether a thumbnail can be read.
        copied: Whether the connector already copied it to its copy folder.
        patient: The patient it belongs to, when the source knows it (an id
            of the practice software's connector).
        url: A link to find the file again (e.g. in the patient's file).
    """

    source: Ref
    name: NonEmptyText
    path: str | None = None
    taken_at: AwareDatetime | None = None
    size: NonNegativeInt | None = None
    media_kind: MediaKind | None = None
    has_thumbnail: bool | None = None
    copied: bool | None = None
    patient: str | None = None
    url: Url | None = None

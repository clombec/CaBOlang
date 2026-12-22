# SPDX-License-Identifier: AGPL-3.0-or-later
"""
photos.py

Filing a patient's photo (DUL 0.11, action "photo.file"): the one action
CaBO uses to send a photo to the practice software, whatever the software.

CaBO gives the patient, the photo and the day it was taken; optionally a
label, a title for a new gallery and the id of one of the patient's
galleries. The connector files it by its own rule when no gallery is given
(OrthoAdvance: the gallery of that day, created and titled if there is none;
OralData: the act of that day, else the root of the record) and answers a
PhotoFiled in the ActionResult's data.

Params of "photo.file":
- patient: the patient's id (required);
- image: the photo's bytes (required);
- filename: its file name, with its extension (required);
- date: the day it was taken, ISO "YYYY-MM-DD" (required);
- label: the id of a photo_label, when the connector provides them;
- label_title: the label's name, for a connector that keeps it as text;
- title: the title of the gallery, used only when one is created;
- gallery: the id of one of the patient's galleries to put it in.
"""
from enum import Enum

from .base import DulModel

PHOTO_FILE = "photo.file"
PHOTO_FILE_PARAMS = ("patient", "image", "filename", "date", "label", "label_title", "title",
                     "gallery")


class PhotoPlace(str, Enum):
    """Where a filed photo went."""

    GALLERY = "gallery"  # a gallery (OrthoAdvance) or an act (OralData)
    FILE = "file"        # the root of the patient's record, in no gallery


class PhotoFiled(DulModel):
    """What "photo.file" answers, in the ActionResult's data.

    Attributes:
        photo: The photo's id in the software, if it gives one.
        place: Where it went.
        gallery: The gallery's id, when it went into one.
        gallery_title: The gallery's title, if known.
        gallery_url: The gallery's page (or the record's), if known.
        gallery_created: Whether this call created the gallery.
        label_applied: True when the label was applied, False when it could not
            be (the photo is filed anyway), None when no label was asked.
        title_applied: Same for the title of a created gallery.
    """

    photo: str | None = None
    place: PhotoPlace
    gallery: str | None = None
    gallery_title: str = ""
    gallery_url: str | None = None
    gallery_created: bool = False
    label_applied: bool | None = None
    title_applied: bool | None = None

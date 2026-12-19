# SPDX-License-Identifier: AGPL-3.0-or-later
"""
registry.py

The DUL types and actions this version of cabolang knows, by name, and the
reading helper that ignores what it does not know.

A type or action missing here is not an error: a newer connector may offer
it, and this reader simply leaves it aside (CABO_DATA_CONTRACT.md, section 0).
A cabinet's own types are named "x-<cabinet>.<type>" and read only by that
cabinet's modules.
"""
from collections.abc import Iterable
from typing import Any

from .base import DulRecord
from . import kinds

KINDS: dict[str, type[DulRecord]] = {
    # Local devices (CaBOme)
    "device": kinds.Device,
    "media_file": kinds.MediaFile,
    # Practice software
    "person": kinds.Person,
    "staff_group": kinds.StaffGroup,
    "task_list": kinds.TaskList,
    "patient": kinds.Patient,
    "slot_type": kinds.SlotType,
    "appointment_type": kinds.AppointmentType,
    "display_setting": kinds.DisplaySetting,
    "day_template": kinds.DayTemplate,
    "calendar_day": kinds.CalendarDay,
    "appointment": kinds.Appointment,
    "unresolved_appointment": kinds.UnresolvedAppointment,
    "planning_day": kinds.PlanningDay,
    "task_category": kinds.TaskCategory,
    "task": kinds.Task,
    "act_type": kinds.ActType,
    "patient_note": kinds.PatientNote,
    "daily_income": kinds.DailyIncome,
    "installment": kinds.Installment,
    "fee_note_form": kinds.FeeNoteForm,
    "photo_label": kinds.PhotoLabel,
    "photo_series": kinds.PhotoSeries,
    "gallery": kinds.Gallery,
    "native_stat": kinds.NativeStat,
}

# Action name -> what it does. Its parameters are described by the connector's
# manifest (ActionSpec), so a connector can add one without a new cabolang.
ACTIONS: dict[str, str] = {
    "media_file.read": "Read a media file or its thumbnail",
    "media_file.delete": "Delete a media file from its device",
    "media_file.copy_to": "Copy a media file to a folder",
    "device.clear": "Delete every media file of a device",
    "device.refresh": "Read a device again right away",
    "patient.refresh": "Read the patient list again from the source",
    "patient_note.add": "Add a note to a patient's file",
    "message.send_sms": "Send an SMS to a patient",
    "task.create": "Create a task (or a lab act) of a given kind",
    "task.complete": "Mark a task done (a lab act: with its completion form)",
    "task.completion_form": "Read what completing a task asks for (a lab act's form)",
    "task.reschedule": "Move a task to another day",
    "task.update_field": "Change one field of a task (e.g. a lab act's receive date)",
    "appointment.resolve_patient": "Tell the source which patient an appointment is for",
    "fee_note.generate": "Generate a fee note for some installments",
    "gallery.create": "Create a photo gallery in a patient's file",
    "gallery.rename": "Change a gallery's title",
    "gallery.add_photo": "Upload one photo into a gallery",
    "gallery.deposit_photo": (
        "Put a patient's photo in the gallery of its day; without one, the connector "
        "creates it if it lists gallery.create, else files the photo at the root of "
        "the patient's file. The result tells where it went"
    ),
    "photo.set_label": "Give a gallery photo its label",
}

CUSTOM_PREFIX = "x-"


def is_custom(kind: str) -> bool:
    """Tell whether a type name is a cabinet's own ("x-<cabinet>.<type>").

    Args:
        kind: A DUL type name.

    Returns:
        True for a cabinet's own type.
    """
    return kind.startswith(CUSTOM_PREFIX)


def model_for(kind: str) -> type[DulRecord] | None:
    """Return the model of a DUL type, or None when this version lacks it.

    Args:
        kind: A DUL type name, e.g. "media_file".

    Returns:
        Its model class, or None for an unknown or custom type.
    """
    return KINDS.get(kind)


def parse_records(kind: str, rows: Iterable[dict[str, Any]]) -> list[DulRecord] | None:
    """Turn a connector's rows into DUL records.

    Unknown fields of a row are dropped. An unknown type gives None, to be
    ignored by the caller.

    Args:
        kind: The DUL type name of the rows.
        rows: The records as received (JSON objects).

    Returns:
        The validated records, or None if the type is unknown.

    Raises:
        pydantic.ValidationError: If a row breaks its type's rules (a
            required field missing, a wrong value): a connector bug.
    """
    model = model_for(kind)
    if model is None:
        return None
    return [model.model_validate(row) for row in rows]

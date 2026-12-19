# SPDX-License-Identifier: AGPL-3.0-or-later
"""
practice.py

DUL types of the practice software's data (CABO_DATA_CONTRACT.md, sections 1
to 7 and 10): people, patients, the appointment book, tasks, money,
photo galleries and statistics.

Every type follows the DUL rules: opaque text ids, optional fields default to
empty, `extra` for what is not declared yet. Labels come from the source and
are shown as they are.
"""
import datetime as dt
from decimal import Decimal
from enum import Enum
from typing import Any

from pydantic import Field

from ..base import DulModel, DulRecord, Minutes, NonEmptyText, Ref, Tags, Url, pii

# ── People ───────────────────────────────────────────────────────────────────


class PersonRole(str, Enum):
    """What someone does for the practice (a person may have several roles)."""

    PRACTITIONER = "practitioner"
    ASSISTANT = "assistant"
    SECRETARY = "secretary"
    PROSTHETIST = "prosthetist"  # a laboratory too
    OTHER = "other"


class Person(DulRecord):
    """Someone who works for or with the practice: staff, or a prosthetist.

    Staff names are not patients' data: they are not identity fields.

    Attributes:
        display_name: As the software shows it.
        first_name, last_name: Names, when the software gives them.
        initials: e.g. "AB".
        roles: What they do (PersonRole).
        external: Outside the practice (a prosthetist, a laboratory).
        active: Still working with the practice, if known.
        color: Their color in the agenda.
    """

    display_name: NonEmptyText
    first_name: str | None = None
    last_name: str | None = None
    initials: str | None = None
    roles: list[PersonRole] = Field(default_factory=list)
    external: bool = False
    active: bool | None = None
    color: str | None = None


class StaffGroup(DulRecord):
    """A group tasks can be assigned to, e.g. "Secrétaires".

    Attributes:
        label: Its name.
        members: Its persons' ids, when known.
        roles: The roles it stands for, e.g. [secretary], when known.
    """

    label: NonEmptyText
    members: list[str] = Field(default_factory=list)
    roles: list[PersonRole] = Field(default_factory=list)


class TaskList(DulRecord):
    """A person's (or a group's) task list.

    Attributes:
        label: The list's name, e.g. the person's name.
        owner: The person it belongs to, if known.
        open_count: Number of open tasks.
    """

    label: str = pii()
    owner: Ref | None = None
    open_count: int | None = None


class Patient(DulRecord):
    """A patient.

    Attributes:
        display_name: As the software shows it.
        first_name, last_name: Names.
        mobile: The patient's own mobile phone.
        email: The patient's own email address.
        address: The patient's postal address, on one line.
        birth_date: Date of birth; with the names, a fallback to match a
            patient between two connectors.
        external_ids: The patient's ids in other software, by connector id,
            e.g. {"logos": "186137"}; what matches it between connectors.
        color: The patient's color.
        archive_delay: Months before archiving.
        stats_group: The statistics group's label (e.g. "traitement").
        coverage_type: Social coverage type (e.g. "CMU").
        url_file: Link to the patient's (administrative) file.
        url_clinical: Link to the patient's clinical file.
    """

    display_name: str | None = pii(identity=True)
    first_name: str | None = pii(identity=True)
    last_name: str | None = pii(identity=True)
    mobile: str | None = pii(identity=True)
    email: str | None = pii(identity=True)
    birth_date: dt.date | None = pii(identity=True)
    address: str | None = pii(identity=True)
    external_ids: dict[str, str] | None = None
    color: str | None = None
    archive_delay: int | None = None
    stats_group: str | None = None
    coverage_type: str | None = None
    url_file: Url | None = None
    url_clinical: str | None = None


# ── Appointment book ─────────────────────────────────────────────────────────


class Phase(DulModel):
    """A part of an appointment's time and who works then.

    Attributes:
        role: "practitioner", "assistant" or "other".
        offset: Minutes from the appointment's start.
        duration: Minutes.
    """

    role: NonEmptyText
    offset: Minutes
    duration: Minutes


class SlotType(DulRecord):
    """A slot type of the planning ("métatype"): its color and time split.

    Attributes:
        label: e.g. "E10", "CS50", "PAUSE".
        color: Its color.
        duration: Its length in minutes.
        phases: Its time split by role.
    """

    label: NonEmptyText
    color: str | None = None
    duration: Minutes | None = None
    phases: list[Phase] = Field(default_factory=list)


class AppointmentType(DulRecord):
    """An appointment type: what an appointment is for. Its id is the one
    appointments give. What it means to CaBO (impression, bilan…) is set in
    CaBO, by id, never in the connector.

    Attributes:
        label: e.g. "1ere CS".
        color: Its color.
        order: Its rank in the software's lists.
        duration: Its default length in minutes.
    """

    label: NonEmptyText
    color: str | None = None
    order: int | None = None
    duration: Minutes | None = None


class TemplateSlot(DulModel):
    """One slot of a day template.

    Attributes:
        chair: The chair's label.
        start: Start time.
        duration: Minutes.
        practitioner: The practitioner's id.
        slot_type: The slot type, inline (its label, color and phases).
    """

    chair: str | None = None
    start: dt.time
    duration: Minutes
    practitioner: str | None = None
    slot_type: SlotType | None = None


class DayTemplate(DulRecord):
    """A day template (journée type): the recurring slots of a kind of day.

    Attributes:
        label: Its name; its id too.
        slots: Its slots.
    """

    label: NonEmptyText
    slots: list[TemplateSlot] = Field(default_factory=list)


class CalendarDay(DulRecord):
    """One day of the practice software's yearly calendar.

    Attributes:
        date: The day.
        open: Whether the practice works that day.
        day_template: The day template's id (its label).
    """

    date: dt.date
    open: bool
    day_template: Ref | None = None


class Appointment(DulRecord):
    """An appointment, the same shape whatever the software.

    Attributes:
        date: Its day.
        start: Start time, if known.
        duration: Minutes.
        patient: The patient's id (empty for a break, a block or an uncertain
            patient).
        patient_display_name: The patient's name as shown, when no id is known.
        patient_candidates: The patients it may be, when the software could
            not tell (homonyms).
        practitioner: The practitioner's id (a person).
        chair: The chair's name.
        slot_type: The slot type's id, for software that has slots.
        appointment_type: The appointment type's id.
        practitioner_minutes: The practitioner's time, in minutes, if known.
        cancelled: Whether it was cancelled.
        url: Link to the appointment (or its path) in the software.
    """

    date: dt.date
    start: dt.time | None = None
    duration: Minutes | None = None
    patient: str | None = None
    patient_display_name: str | None = pii(identity=True)
    patient_candidates: list[str] = Field(default_factory=list)
    practitioner: str | None = None
    chair: str | None = None
    slot_type: str | None = None
    appointment_type: str | None = None
    practitioner_minutes: int | None = None
    cancelled: bool | None = None
    url: str | None = None


class DisplaySetting(DulRecord):
    """One named item of the software's display settings and its color (a slot
    type, an appointment type…), so CaBO shows things as the software does.

    Attributes:
        group: The list it belongs to, as the connector names it
            (e.g. "slot_types", "appointment_types"); new lists need no change.
        name: The item's name, as shown.
        color: Its color, as given.
    """

    group: NonEmptyText
    name: str
    color: str | None = None


class PlanningColumn(DulModel):
    """One column of a day's planning view.

    Attributes:
        key: Stable key: a known one (patient_id, patient, echeance,
            amount_due…) or the column's label.
        label: Its header, as the software shows it.
    """

    key: NonEmptyText
    label: str


class PlanningDay(DulRecord):
    """One day's planning view, with the columns the software is set to show.

    Attributes:
        date: The day (its id too, "YYYY-MM-DD").
        columns: Every column, in the software's order.
        rows: One per appointment: column key -> text.
        missing_columns: Required columns the software does not export.
        config_url: The software's page choosing the columns.
    """

    date: dt.date
    columns: list[PlanningColumn] = Field(default_factory=list)
    rows: list[dict[str, Any]] = Field(default_factory=list)
    missing_columns: list[PlanningColumn] = Field(default_factory=list)
    config_url: str | None = None


# ── Tasks ────────────────────────────────────────────────────────────────────


class TaskCategory(DulRecord):
    """A task category.

    Attributes:
        label: e.g. "Courrier à rédiger".
    """

    label: NonEmptyText


class Task(DulRecord):
    """A task of someone (a prosthetist act is a LabAct, not a task).

    Attributes:
        kind: The task's kind, as the connector names it ("task").
        patient: The patient's id, if about a patient.
        patient_name: The patient's name as shown.
        patient_url: Link to the patient's file.
        title: Its title (a lab act: the act's name).
        text: Its text.
        category: Its category's label.
        assigned_to: Who it is for: a person's or a staff group's id.
        assigned_to_name: Their name as shown (e.g. the prosthetist).
        due_date: When it is due.
        done: Whether it is done.
        is_major: Marked important.
        color: Its color.
        appointment: The linked appointment's id.
        appointment_at: When the linked appointment is.
        url: Link to the task in the software.
    """

    kind: NonEmptyText
    patient: str | None = None
    patient_name: str | None = pii(identity=True)
    patient_url: str | None = None
    title: str | None = None
    text: str | None = pii()
    category: str | None = None
    assigned_to: str | None = None
    assigned_to_name: str | None = None
    due_date: dt.date | None = None
    done: bool | None = None
    is_major: bool | None = None
    color: str | None = None
    appointment: str | None = None
    appointment_at: str | None = None
    url: str | None = None


class ActType(DulRecord):
    """A kind of prosthetist act that can be created (LabAct.act_type).

    Attributes:
        label: e.g. "Coll ind numérique".
        default_prosthetist: The person usually doing it, if the software says.
        active: Whether it can still be used (None when the software does not say).
    """

    label: NonEmptyText
    default_prosthetist: Ref | None = None
    active: bool | None = None


class LabAct(DulRecord):
    """A prosthetist (laboratory) act for a patient. Only the patient's id: the
    name is in the patient type.

    Attributes:
        patient: The patient's id.
        act_type: The act type's id.
        label: The act's name as shown (e.g. "Coll ind numérique").
        prosthetist: The prosthetist's id (a person).
        appointment: The linked appointment's id (the pose).
        appointment_at: When the linked appointment is.
        impression_at: When the impression was taken.
        send_date: When it goes to the laboratory.
        receive_date: When it comes back.
        lab_duration: The laboratory's time, in days.
        comment: Free text.
        done: Whether it is done (closed).
        url: Link to the act in the software.
    """

    patient: str | None = None
    act_type: str | None = None
    label: str | None = None
    prosthetist: str | None = None
    appointment: str | None = None
    appointment_at: dt.datetime | None = None
    impression_at: dt.datetime | None = None
    send_date: dt.date | None = None
    receive_date: dt.date | None = None
    lab_duration: int | None = Field(default=None, ge=0)
    comment: str | None = pii()
    done: bool | None = None
    url: str | None = None


class PatientNote(DulRecord):
    """A note of a patient's file.

    Attributes:
        patient: The patient's id.
        date: Its date.
        text: Its text.
        note_type: e.g. "secretariat".
    """

    patient: Ref
    date: dt.date | None = None
    text: str | None = pii()
    note_type: str | None = None


# ── Money ────────────────────────────────────────────────────────────────────


class DailyIncome(DulRecord):
    """What the practice received one day.

    Attributes:
        date: The day.
        amount: The total received.
    """

    date: dt.date
    amount: Decimal


class Installment(DulRecord):
    """A planned payment (échéance) of a patient.

    Attributes:
        patient: The patient's id ("" when the source gives none).
        due_date: When it is due.
        amount_remaining: What is left to pay.
        label: The act it pays, as shown (e.g. "1/2 semestre Métal (S1 (1))").
        number: e.g. "1/2".
        tags: Normalised tags (e.g. "semester").
    """

    patient: str | None = None
    due_date: dt.date | None = None
    amount_remaining: Decimal | None = None
    label: str | None = None
    number: str | None = None
    tags: Tags = Field(default_factory=list)


class FeeNoteForm(DulRecord):
    """What a fee note (note d'honoraires) can be made of, for one patient.

    Its id is the patient's id. Every list holds what the source offers;
    `installments` items: {id, label, number, amount (text as shown), date,
    patient, checked}; `recipients`, `models`, `responsables` and
    `delivery_types` items: {id, label}.

    Attributes:
        patient: The patient's id.
        installments: The installments left due.
        recipients: Who the note can be addressed to.
        models: The note models.
        responsables: Who can follow a reminder.
        delivery_types: How the note can be given.
        defaults: The form's prefilled values.
        patient_recipient: The recipient id addressing the patient themself.
    """

    patient: Ref
    patient_recipient: str | None = None
    installments: list[dict[str, Any]] = Field(default_factory=list)
    recipients: list[dict[str, Any]] = Field(default_factory=list)
    models: list[dict[str, Any]] = Field(default_factory=list)
    responsables: list[dict[str, Any]] = Field(default_factory=list)
    delivery_types: list[dict[str, Any]] = Field(default_factory=list)
    defaults: dict[str, Any] = Field(default_factory=dict)


# ── Photo galleries ──────────────────────────────────────────────────────────


class PhotoLabel(DulRecord):
    """A photo label (e.g. "Visage face"); its id is the source's.

    Attributes:
        label: As shown.
    """

    label: NonEmptyText


class PhotoSeries(DulRecord):
    """A gallery template: the photos to take, in order.

    Attributes:
        label: e.g. "Bilan".
        uuid: The source's other id for it, if any.
        labels: Its photo labels, in order: [{id, label, uuid}].
    """

    label: NonEmptyText
    uuid: str | None = None
    labels: list[dict[str, Any]] = Field(default_factory=list)


class Gallery(DulRecord):
    """A dated set of a patient's photos: an OrthoAdvance gallery, an
    OralData consultation…

    Attributes:
        patient: The patient's id.
        date: The day it belongs to; what "the gallery of the day" means.
        number: The gallery's number in the patient's file.
        uuid: The source's other id for it.
        title: Its title.
        url: Its page.
        created: When it was created, as shown (e.g. "15/11/2026 10h47").
        photo_count: Number of photos.
    """

    patient: Ref
    date: dt.date | None = None
    number: str | None = None
    uuid: str | None = None
    title: str | None = None
    url: str | None = None
    created: str | None = None
    photo_count: int | None = None


# ── Statistics ───────────────────────────────────────────────────────────────


class TreatmentStage(str, Enum):
    """A stage of an orthodontic treatment."""

    TREATMENT = "treatment"
    RETENTION = "retention"
    MONITORING = "monitoring"


class PatientStageCount(DulRecord):
    """How many patients were at one stage of their treatment during a month.

    Attributes:
        month: The month's first day.
        stage: The stage (TreatmentStage).
        step: The rank within the stage, if any: the semester of treatment
            (1, 2…; empty for beyond the last one counted), the retention
            phase (1, 2).
        count: The number of patients.
    """

    month: dt.date
    stage: TreatmentStage
    step: int | None = Field(default=None, ge=1)
    count: int = Field(ge=0)


__all__ = [
    "ActType", "Appointment", "AppointmentType", "CalendarDay", "DailyIncome", "DayTemplate",
    "DisplaySetting", "FeeNoteForm", "Gallery", "Installment", "LabAct", "Patient",
    "PatientNote", "PatientStageCount", "Person", "PersonRole", "Phase", "PhotoLabel",
    "PhotoSeries",
    "PlanningColumn", "PlanningDay", "SlotType", "StaffGroup", "Task", "TaskCategory",
    "TaskList", "TemplateSlot", "TreatmentStage",
]

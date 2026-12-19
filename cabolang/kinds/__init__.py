# SPDX-License-Identifier: AGPL-3.0-or-later
"""
kinds

The DUL record types, one module per group of CABO_DATA_CONTRACT.md. Only the
groups already in use are coded; the others come as connectors need them.
"""
from .devices import Device, DeviceKind, DeviceStatus, MediaFile, MediaKind
from .practice import (
    ActType,
    Appointment,
    AppointmentType,
    CalendarDay,
    DailyIncome,
    DayTemplate,
    DisplaySetting,
    FeeNoteForm,
    Gallery,
    Installment,
    LabAct,
    Patient,
    PatientNote,
    PatientStageCount,
    Person,
    PersonRole,
    Phase,
    PhotoLabel,
    PhotoSeries,
    PlanningColumn,
    PlanningDay,
    SlotType,
    StaffGroup,
    Task,
    TaskCategory,
    TaskList,
    TemplateSlot,
    TreatmentStage,
)

__all__ = [
    "ActType", "Appointment", "AppointmentType", "CalendarDay", "DailyIncome", "DayTemplate",
    "Device", "DeviceKind", "DeviceStatus", "DisplaySetting", "FeeNoteForm", "Gallery",
    "Installment", "LabAct", "MediaFile", "MediaKind", "Patient", "PatientNote", "PatientStageCount",
    "Person", "PersonRole", "Phase", "PhotoLabel", "PhotoSeries", "PlanningColumn",
    "PlanningDay", "SlotType", "StaffGroup", "Task", "TaskCategory", "TaskList", "TemplateSlot",
    "TreatmentStage",
]

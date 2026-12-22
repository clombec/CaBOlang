# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_practice_kinds.py

Tests of the practice software's DUL types.
"""
from datetime import date, time
from decimal import Decimal

import pytest
from pydantic import ValidationError

from cabolang import KINDS, parse_records, pii_fields
from cabolang.registry import ACTIONS
from cabolang.kinds import (
    Appointment,
    AppointmentType,
    DayTemplate,
    FeeNoteForm,
    Gallery,
    Installment,
    LabAct,
    Patient,
    PatientStageCount,
    SlotType,
    Task,
    TreatmentStage,
)
from cabolang.schema import build_schemas


def test_every_practice_kind_is_registered_and_exported_as_schema():
    schemas = build_schemas()
    for kind in ("patient", "appointment", "task", "installment",
                 "patient_stage_count", "gallery", "fee_note_form", "day_template"):
        assert kind in KINDS and kind in schemas


def test_patient_names_are_personal_data():
    assert {"display_name", "first_name", "last_name", "mobile"} <= pii_fields(Patient)
    assert "color" not in pii_fields(Patient)


def test_appointment_minimal_and_full():
    assert Appointment(id="1", date="2026-12-01").start is None
    rdv = Appointment(id="2", date="2026-12-01", start="09:15", duration=20, patient="3135",
                      slot_type="P55", appointment_type="28", practitioner_minutes=10)
    assert rdv.start == time(9, 15) and rdv.date == date(2026, 12, 1)
    assert rdv.patient_candidates == []


def test_appointment_with_uncertain_patient():
    rdv = Appointment(id="3", date="2026-12-01", patient_candidates=["12", "34"])
    assert rdv.patient is None and rdv.patient_candidates == ["12", "34"]
    assert "patient_candidates" not in pii_fields(Appointment)


def test_appointment_type_order_and_duration():
    kind = AppointmentType(id="28", label="Bilan", order=3, duration=45)
    assert (kind.order, kind.duration) == (3, 45)
    with pytest.raises(ValidationError):
        AppointmentType(id="1", label="X", duration=-5)


def test_slot_type_phases():
    slot = SlotType(id="64", label="C20", duration=20,
                    phases=[{"role": "assistant", "offset": 0, "duration": 5},
                            {"role": "practitioner", "offset": 5, "duration": 10}])
    assert slot.phases[1].role == "practitioner"
    with pytest.raises(ValidationError):
        SlotType(id="1", label="X", phases=[{"role": "assistant", "offset": -1, "duration": 5}])


def test_day_template_slots():
    template = DayTemplate(id="A", label="A", slots=[
        {"chair": "F1", "start": "08:00", "duration": 30, "practitioner": "/users/7",
         "slot_type": {"id": "1", "label": "P20"}}])
    assert template.slots[0].slot_type.label == "P20"


def test_installment_amount_is_decimal():
    assert Installment(id="1", amount_remaining="120.50").amount_remaining == Decimal("120.50")


def test_task_kind_is_required():
    assert Task(id="1", kind="task", title="Rappeler").title == "Rappeler"
    with pytest.raises(ValidationError):
        Task(id="1")  # its kind is required


def test_lab_act():
    act = LabAct(id="/medical/prothesiste/ab", patient="3135", act_type="12",
                 label="Coll ind numérique", prosthetist="prosthetist-4",
                 send_date="2026-12-01", impression_at="2026-11-20T14:30:00", lab_duration=7)
    assert act.send_date == date(2026, 12, 1) and act.receive_date is None
    assert "comment" in pii_fields(LabAct) and "patient" not in pii_fields(LabAct)
    with pytest.raises(ValidationError):
        LabAct(id="x", lab_duration=-1)


def test_parse_records_of_a_practice_kind():
    [income] = parse_records("daily_income", [{"id": "2026-12-01", "date": "2026-12-01",
                                               "amount": "1250.00"}])
    assert income.amount == Decimal("1250.00")


def test_patient_contact_and_ids_from_dul_0_3():
    patient = Patient(id="186137", last_name="Test", email="test@example.org",
                      birth_date="2012-03-04", external_ids={"oraldata": "od-1"},
                      url="https://example.org/patients/186137")
    assert patient.birth_date == date(2012, 3, 4)
    assert patient.external_ids == {"oraldata": "od-1"}
    assert {"email", "birth_date"} <= pii_fields(Patient)
    assert Patient(id="1").external_ids is None


def test_gallery_has_its_day():
    assert Gallery(id="g1", patient="1", date="2026-12-18").date == date(2026, 12, 18)
    assert Gallery(id="g2", patient="1").date is None


def test_photo_file_is_the_only_photo_action():
    from cabolang import PHOTO_FILE, PhotoFiled, PhotoPlace

    assert PHOTO_FILE in ACTIONS
    for gone in ("gallery.create", "gallery.rename", "gallery.add_photo",
                 "gallery.deposit_photo", "photo.set_label"):
        assert gone not in ACTIONS
    filed = PhotoFiled.model_validate({"photo": "p1", "place": "gallery", "gallery": "g1",
                                       "gallery_created": True, "label_applied": False})
    assert filed.place is PhotoPlace.GALLERY and filed.title_applied is None
    assert PhotoFiled(place="file").model_dump(mode="json")["place"] == "file"


def test_persons_and_staff_groups_from_dul_0_4():
    from cabolang import identity_fields
    from cabolang.kinds import Person, PersonRole, StaffGroup

    lab = Person(id="12", display_name="Labo Test", initials="LT",
                 roles=["prosthetist"], external=True)
    assert lab.roles == [PersonRole.PROSTHETIST] and lab.external
    doctor = Person(id="7", display_name="Dr Test", roles=["practitioner"])
    assert doctor.external is False
    with pytest.raises(ValidationError):
        Person(id="8", display_name="X", roles=["lab"])  # a laboratory is a prosthetist
    group = StaffGroup(id="secretaires", label="Secrétaires", roles=["secretary"])
    assert group.members == []
    assert identity_fields(Person) == set()  # staff names are not patients' data
    assert "partner" not in KINDS and {"person", "staff_group"} <= set(KINDS)


def test_patient_stage_count():
    count = PatientStageCount(id="t1", month="2026-06-01", stage="treatment", step=1, count=12)
    assert count.stage is TreatmentStage.TREATMENT and count.month == date(2026, 6, 1)
    assert PatientStageCount(id="m", month="2026-06-01", stage="monitoring", count=0).step is None
    for bad in ({"step": 0}, {"count": -1}, {"stage": "semestre"}):
        with pytest.raises(ValidationError):
            PatientStageCount(**{"id": "x", "month": "2026-06-01", "stage": "treatment",
                                 "count": 1, **bad})


def test_a_task_names_nobody():
    task = Task(id="1", kind="task", patient="3135", assigned_to="7")
    assert "patient_name" not in Task.model_fields and "assigned_to_name" not in Task.model_fields
    assert task.patient == "3135"


def test_fee_note_form_is_typed():
    form = FeeNoteForm(id="7", patient="7", installments=[{"id": "/e/1", "amount": "450,00"}],
                       recipients=[{"id": "/users/7", "label": "Le patient"}])
    assert form.installments[0].amount == "450,00" and form.installments[0].checked is False
    assert form.recipients[0].label == "Le patient"


def test_gallery_created_is_a_datetime():
    gallery = Gallery(id="/users/1/galleries/3", patient="1", created="2026-11-15T10:47:00")
    assert gallery.created.hour == 10 and "number" not in Gallery.model_fields

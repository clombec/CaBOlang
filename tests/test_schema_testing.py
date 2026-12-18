# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_schema_testing.py

Tests of the JSON Schema export and of the conformance checks given to
connectors.
"""
import json

from cabolang import DUL_VERSION
from cabolang.schema import build_schemas, main
from cabolang.testing import check_identity, check_manifest, check_records


def test_every_type_and_message_has_a_schema():
    schemas = build_schemas()
    assert {"device", "media_file", "manifest", "action_request", "action_result"} \
        <= set(schemas)
    media = schemas["media_file"]
    assert media["x-dul-version"] == DUL_VERSION
    assert media["$id"] == f"dul/{DUL_VERSION}/media_file.json"
    assert set(media["required"]) == {"id", "source", "name"}


def test_main_writes_one_json_file_per_schema(tmp_path):
    main([str(tmp_path / "out")])
    files = sorted(p.name for p in (tmp_path / "out").glob("*.json"))
    assert "media_file.json" in files and "manifest.json" in files
    data = json.loads((tmp_path / "out" / "device.json").read_text(encoding="utf-8"))
    assert data["title"] == "Device"


def test_camera_manifest_conforms(camera_manifest):
    assert check_manifest(camera_manifest) == []


def test_check_manifest_reports_invalid_manifest(camera_manifest):
    del camera_manifest["label"]
    problems = check_manifest(camera_manifest)
    assert problems and "label" in problems[0]


def test_check_manifest_reports_incompatible_version(camera_manifest):
    camera_manifest["dul_version"] = "9.0.0"
    assert any("not compatible" in p for p in check_manifest(camera_manifest))


def test_check_manifest_reports_unknown_and_missing_fields(camera_manifest):
    camera_manifest["provides"]["media_file"]["fields"] = ["source", "colour"]
    problems = check_manifest(camera_manifest)
    assert "media_file: unknown fields listed: colour" in problems
    assert "media_file: required fields not listed: name" in problems


def test_check_manifest_accepts_unknown_types_and_actions(camera_manifest):
    camera_manifest["provides"]["x-cab1.autoclave_log"] = {"fields": ["anything"]}
    camera_manifest["actions"].append({"name": "x-cab1.beep"})
    assert check_manifest(camera_manifest) == []


def test_check_manifest_reports_bad_show_if(camera_manifest):
    camera_manifest["config_schema"][1]["show_if"] = {"source": "card"}
    assert check_manifest(camera_manifest) == [
        "config photo_address: show_if names unknown setting 'source'"
    ]


def test_records_conform(camera_manifest, photo_row):
    assert check_records("media_file", [photo_row], camera_manifest) == []


def test_check_records_reports_undeclared_filled_field(camera_manifest):
    device = {"id": "camera", "label": "Appareil photo", "device_kind": "camera",
              "status": "online", "config_summary": "192.168.240.50"}
    assert check_records("device", [device], camera_manifest) == [
        "device[0]: field 'config_summary' filled but not in the manifest"
    ]


def test_check_records_accepts_a_listed_field_left_empty(camera_manifest, photo_row):
    photo_row["taken_at"] = None
    assert check_records("media_file", [photo_row], camera_manifest) == []


def test_check_records_reports_broken_rows(camera_manifest, photo_row):
    del photo_row["name"]
    problems = check_records("media_file", [photo_row], camera_manifest)
    assert len(problems) == 1 and problems[0].startswith("media_file[0]")


def test_check_records_reports_type_not_provided(camera_manifest):
    camera_manifest["provides"].pop("device")
    row = {"id": "c", "label": "x", "device_kind": "camera", "status": "online"}
    assert check_records("device", [row], camera_manifest) == [
        "device: records sent for a type the manifest does not provide"
    ]


def test_check_records_skips_unknown_types(camera_manifest):
    assert check_records("x-cab1.autoclave_log", [{"weird": 1}], camera_manifest) == []


def test_check_manifest_accepts_match_keys_on_listed_fields(camera_manifest):
    camera_manifest["provides"]["patient"] = {
        "fields": ["last_name", "first_name", "birth_date", "external_ids"],
        "match_keys": [["external_ids.logos"], ["last_name", "first_name", "birth_date"]],
    }
    assert check_manifest(camera_manifest) == []


def test_check_manifest_reports_match_key_not_listed(camera_manifest):
    camera_manifest["provides"]["patient"] = {
        "fields": ["last_name"], "match_keys": [["external_ids.oraldata"]],
    }
    assert check_manifest(camera_manifest) == [
        "patient: match key 'external_ids.oraldata' is not a listed field"]


def test_identity_only_in_patient():
    rows = [{"id": "1", "date": "2027-03-23", "patient": "42"},
            {"id": "2", "date": "2027-03-23", "patient_display_name": "NOM Prénom"}]
    assert check_identity("appointment", rows) == [
        "appointment[1]: identity field 'patient_display_name' filled outside patient"]
    assert check_identity("patient", [{"id": "1", "last_name": "NOM"}]) == []
    # Free text is personal data, not identity.
    assert check_identity("patient_note", [{"id": "1", "patient": "1", "text": "x"}]) == []
    assert check_identity("not_a_kind", [{"last_name": "x"}]) == []


def test_identity_fields_of_patient():
    from cabolang import identity_fields, pii_fields
    from cabolang.kinds.practice import Patient, PatientNote

    assert identity_fields(Patient) == {"display_name", "first_name", "last_name", "mobile",
                                        "email", "birth_date", "address"}
    assert identity_fields(PatientNote) == set() and pii_fields(PatientNote) == {"text"}

# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_manifest.py

Tests of the manifest, its settings description and the action messages.
"""
import pytest
from pydantic import ValidationError

from cabolang import (
    ActionResult,
    ConfigField,
    ConfigFieldType,
    HealthStatus,
    Manifest,
    Outcome,
)


def test_camera_manifest_is_valid(camera_manifest):
    manifest = Manifest.model_validate(camera_manifest)
    assert manifest.connector_id == "cabome"
    assert manifest.health.status is HealthStatus.WARNING
    assert manifest.config_schema[0].type is ConfigFieldType.CHOICE


def test_manifest_ignores_unknown_entries(camera_manifest):
    camera_manifest["task_kinds"] = [{"label": "Tâche"}]  # not in this DUL version yet
    assert Manifest.model_validate(camera_manifest).connector_id == "cabome"


@pytest.mark.parametrize("connector_id", ["CaBOme", "cab ome", "", "-cabome"])
def test_connector_id_is_a_lowercase_identifier(camera_manifest, connector_id):
    camera_manifest["connector_id"] = connector_id
    with pytest.raises(ValidationError):
        Manifest.model_validate(camera_manifest)


@pytest.mark.parametrize("version", ["1.0", "v1.0.0", "1.0.0-beta"])
def test_versions_are_major_minor_patch(camera_manifest, version):
    camera_manifest["dul_version"] = version
    with pytest.raises(ValidationError):
        Manifest.model_validate(camera_manifest)


def test_duplicate_action_names_are_refused(camera_manifest):
    camera_manifest["actions"].append({"name": "device.clear"})
    with pytest.raises(ValidationError, match="duplicate action: device.clear"):
        Manifest.model_validate(camera_manifest)


def test_duplicate_config_keys_are_refused(camera_manifest):
    camera_manifest["config_schema"].append({"key": "copy_folder", "label": "Bis"})
    with pytest.raises(ValidationError, match="duplicate config key: copy_folder"):
        Manifest.model_validate(camera_manifest)


def test_action_lookup(camera_manifest):
    manifest = Manifest.model_validate(camera_manifest)
    assert manifest.action("media_file.read").idempotent is True
    assert manifest.action("document.print") is None


def test_provides_field(camera_manifest):
    manifest = Manifest.model_validate(camera_manifest)
    assert manifest.provides_field("media_file", "taken_at")
    assert manifest.provides_field("media_file", "id")
    assert not manifest.provides_field("device", "config_summary")  # not listed
    assert not manifest.provides_field("appointment", "date")       # not provided


def test_choice_field_needs_choices():
    with pytest.raises(ValidationError, match="needs choices"):
        ConfigField(key="mode", label="Mode", type="choice")


def test_only_choice_fields_have_choices():
    with pytest.raises(ValidationError, match="only choice fields"):
        ConfigField(key="name", label="Nom", choices=[{"value": "a", "label": "A"}])


def test_secret_field_has_no_default():
    with pytest.raises(ValidationError, match="no default"):
        ConfigField(key="password", label="Mot de passe", type="secret", default="x")


def test_action_result_flags():
    assert ActionResult(outcome="done").ok
    not_sent = ActionResult(outcome=Outcome.NOT_SENT, message="Appareil photo hors ligne")
    assert not not_sent.ok and not_sent.can_retry
    unknown = ActionResult(outcome="unknown")
    assert not unknown.ok and not unknown.can_retry


def test_action_result_outcome_is_checked():
    with pytest.raises(ValidationError):
        ActionResult(outcome="maybe")


def test_match_keys_default_to_none_and_refuse_an_empty_group(camera_manifest):
    manifest = Manifest.model_validate(camera_manifest)
    assert manifest.provides["media_file"].match_keys == []
    camera_manifest["provides"]["media_file"]["match_keys"] = [[]]
    with pytest.raises(ValidationError):
        Manifest.model_validate(camera_manifest)

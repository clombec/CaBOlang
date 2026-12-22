# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_cli.py

Tests of the connector test tool (python -m cabolang), with a stand-in
connector found through a stand-in entry point.
"""
import json

import pytest

from cabolang import DUL_VERSION, KindSupport, Manifest
from cabolang import cli
from cabolang.connector import Connector, ConnectorSession
from cabolang.kinds.practice import Patient


class _Session(ConnectorSession):
    seen: dict = {}

    def read(self, kind, **filters):
        _Session.seen = {"kind": kind, **filters}
        return [Patient(id=str(n), display_name=f"P{n}", last_name=f"N{n}") for n in range(3)]

    def do(self, request):
        raise NotImplementedError


class _Connector(Connector):
    def manifest(self):
        return Manifest(
            connector_id="fake", label="Fake", category="other", version="1.0.0",
            dul_version=DUL_VERSION,
            provides={"patient": KindSupport(fields=["display_name"], filters=["from", "to"],
                                             match_keys=[["external_ids.logos"]])})

    def open(self, **options):
        return _Session()


class _Entry:
    name = "fake"

    def load(self):
        return _Connector


@pytest.fixture(autouse=True)
def fake_installed(monkeypatch):
    monkeypatch.setattr(cli, "entry_points", lambda group: [_Entry()])


def test_connectors_listed_with_their_state(capsys):
    assert cli.main(["connecteurs"]) == 0
    assert capsys.readouterr().out.split() == ["fake", "ok"]


def test_unknown_connector_refused():
    with pytest.raises(SystemExit, match="inconnu"):
        cli.main(["manifeste", "other"])


def test_manifest_as_json(capsys):
    cli.main(["manifeste", "fake"])
    assert json.loads(capsys.readouterr().out)["provides"]["patient"]["filters"] == ["from", "to"]


def test_manifest_as_a_page(tmp_path):
    page = tmp_path / "docs" / "API.md"
    cli.main(["manifeste", "fake", "--markdown", str(page)])
    text = page.read_text(encoding="utf-8")
    assert "### `patient`" in text and "`external_ids.logos`" in text
    assert "## Actions" in text and "Aucune." in text


def test_read_writes_the_selected_records(tmp_path):
    cli.main(["lire", "fake", "patient", "--du", "2026-12-01", "--filtre", "open=true",
              "--filtre", "patient=12", "--limite", "2", "--champs", "last_name",
              "--sortie", str(tmp_path)])
    assert _Session.seen == {"kind": "patient", "from": "2026-12-01", "open": True,
                             "patient": "12"}
    data = json.loads((tmp_path / "fake_patient.json").read_text(encoding="utf-8"))
    assert data["total"] == 3
    assert data["records"] == [{"id": "0", "last_name": "N0"}, {"id": "1", "last_name": "N1"}]


def test_a_filter_needs_a_key_and_a_value(tmp_path):
    with pytest.raises(SystemExit, match="clé=valeur"):
        cli.main(["lire", "fake", "patient", "--filtre", "open", "--sortie", str(tmp_path)])

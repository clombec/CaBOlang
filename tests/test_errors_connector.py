# SPDX-License-Identifier: AGPL-3.0-or-later
"""
test_errors_connector.py

Tests of the shared errors and of the in-process connector contract.
"""
import pytest

from cabolang import DUL_VERSION, ActionRequest, ActionResult, Manifest, Outcome
from cabolang.connector import Connector, ConnectorSession, load_connector
from cabolang.errors import DulError, NotProvided, RecordChanged, SourceError, SourceUnavailable


def test_errors_share_a_base():
    for error in (SourceUnavailable, SourceError, NotProvided, RecordChanged):
        assert issubclass(error, DulError)
    assert RecordChanged("changed", fields=["comment"]).fields == ["comment"]


class _Session(ConnectorSession):
    closed = False

    def read(self, kind, **filters):
        raise NotProvided(kind)

    def do(self, request):
        return ActionResult(outcome=Outcome.NOT_SENT)

    def close(self):
        _Session.closed = True


class _Connector(Connector):
    def manifest(self):
        return Manifest(connector_id="fake", label="Fake", category="other",
                        version="1.0.0", dul_version=DUL_VERSION)

    def open(self, **options):
        return _Session()


def test_connector_defaults_and_session_context():
    connector = _Connector()
    assert connector.config_schema() == [] and connector.settings() == {}
    assert connector.backup_files() == [] and connector.health().status.value == "ok"
    assert connector.forget() == []
    assert connector.setup_logging() is False and connector.log_location() is None
    assert connector.check_connection().status.value == "ok"
    with pytest.raises(ValueError):
        connector.configure({"x": 1})
    assert connector.needs_authorization() is False
    with pytest.raises(ValueError):
        connector.authorization_start()
    with pytest.raises(ValueError):
        connector.authorization_finish("http://127.0.0.1/callback?code=x")
    with connector.open() as session:
        assert session.do(ActionRequest(action="x")).outcome is Outcome.NOT_SENT
    assert _Session.closed


def test_load_connector_finds_nothing_unknown():
    assert load_connector("no-such-connector") is None

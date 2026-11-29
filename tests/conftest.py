# SPDX-License-Identifier: AGPL-3.0-or-later
"""
conftest.py

Shared test data: the manifest CaBOme would send for today's camera, and a
photo as it would list it. Invented values, no real data.
"""
import pytest

from cabolang import DUL_VERSION


@pytest.fixture
def camera_manifest() -> dict:
    """CaBOme's manifest with its camera brick, as JSON."""
    return {
        "connector_id": "cabome",
        "label": "CaBOme",
        "category": "local",
        "version": "0.1.0",
        "dul_version": DUL_VERSION,
        "machine": "SERVEUR-CAB",
        "provides": {
            "device": {"fields": ["label", "device_kind", "status", "last_seen"]},
            "media_file": {
                "fields": ["source", "name", "path", "taken_at", "size", "media_kind",
                           "has_thumbnail", "copied"],
                "filters": ["source"],
            },
        },
        "actions": [
            {"name": "media_file.read", "label": "Lire une photo",
             "params": [{"key": "thumbnail", "label": "Miniature", "type": "bool"}],
             "idempotent": True},
            {"name": "media_file.delete", "label": "Supprimer une photo"},
            {"name": "device.clear", "label": "Vider la carte"},
        ],
        "config_schema": [
            {"key": "photo_source", "label": "Source des photos", "type": "choice",
             "required": True, "default": "card",
             "choices": [{"value": "card", "label": "Carte Wi-Fi (adresse)"},
                         {"value": "folder", "label": "Dossier local ou réseau"}]},
            {"key": "photo_address", "label": "Adresse de la carte", "type": "host",
             "default": "192.168.240.50", "show_if": {"photo_source": "card"}},
            {"key": "photo_folder", "label": "Dossier", "type": "folder",
             "show_if": {"photo_source": "folder"}},
            {"key": "copy_folder", "label": "Dossier de copie", "type": "folder",
             "default": "N:\\Photos"},
        ],
        "health": {"status": "warning", "message": "Appareil photo hors ligne"},
    }


@pytest.fixture
def photo_row() -> dict:
    """One photo of the camera's card, as CaBOme would send it."""
    return {
        "id": "card-0001",
        "source": "camera",
        "name": "PICT2821.JPG",
        "path": "/DCIM/100__TSB/PICT2821.JPG",
        "taken_at": "2026-11-29T10:51:00+01:00",
        "size": 2483112,
        "media_kind": "image",
        "has_thumbnail": True,
        "copied": False,
    }

# SPDX-License-Identifier: AGPL-3.0-or-later
"""
schema.py

Exports DUL as JSON Schema, one file per type plus the manifest and the
action messages, so that a connector written in any language can follow it.

Usage:
    python -m cabolang.schema <output folder>
"""
import argparse
import json
import logging
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from .actions import ActionRequest, ActionResult
from .manifest import Manifest
from .registry import KINDS
from .version import DUL_VERSION

SCHEMA_DIALECT = "https://json-schema.org/draft/2020-12/schema"
# Messages that are not record types, exported next to them.
MESSAGES: dict[str, type[BaseModel]] = {
    "manifest": Manifest,
    "action_request": ActionRequest,
    "action_result": ActionResult,
}


def _schema(name: str, model: type[BaseModel]) -> dict[str, Any]:
    schema = model.model_json_schema()
    schema["$schema"] = SCHEMA_DIALECT
    schema["$id"] = f"dul/{DUL_VERSION}/{name}.json"
    schema["x-dul-version"] = DUL_VERSION
    return schema


def build_schemas() -> dict[str, dict[str, Any]]:
    """Return the JSON Schema of every DUL type and message.

    Personal-data fields carry `"pii": true`.

    Returns:
        Name (e.g. "media_file", "manifest") -> its JSON Schema.
    """
    return {name: _schema(name, model) for name, model in {**KINDS, **MESSAGES}.items()}


def write_schemas(folder: Path) -> list[Path]:
    """Write every DUL JSON Schema into a folder, one "<name>.json" each.

    Args:
        folder: Where to write them; created if missing.

    Returns:
        The files written.

    Raises:
        OSError: If the folder or a file cannot be written.
    """
    folder.mkdir(parents=True, exist_ok=True)
    written = []
    for name, schema in build_schemas().items():
        path = folder / f"{name}.json"
        path.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> None:
    """Command line entry point: write the schemas into the given folder.

    Args:
        argv: The arguments, without the program name. Defaults to sys.argv.
    """
    parser = argparse.ArgumentParser(description="Export DUL as JSON Schema files.")
    parser.add_argument("folder", type=Path, help="output folder")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    written = write_schemas(args.folder)
    logging.info("DUL %s: %d schemas written to %s", DUL_VERSION, len(written), args.folder)


if __name__ == "__main__":
    main()

# SPDX-License-Identifier: AGPL-3.0-or-later
"""
cli.py

Test tool shared by every connector: list the installed connectors, show a
connector's manifest (its API: types, fields, filters, actions, settings)
and read one DUL type to a JSON file, as CaBO would get it.

The connectors use their own saved settings (those CaBO set up, on the same
account; their *_HOME variables point them to a test copy). What `lire`
writes can hold personal data: it stays on this machine.

Usage:
    python -m cabolang connecteurs
    python -m cabolang manifeste <connector> [--markdown docs/API.md]
    python -m cabolang lire <connector> <type> [--du AAAA-MM-JJ] [--au AAAA-MM-JJ]
        [--filtre clé=valeur ...] [--limite N] [--champs a,b] [--sortie dossier]
"""
import argparse
import json
import sys
from datetime import datetime
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any

from .connector import ENTRY_POINT_GROUP, Connector
from .manifest import Manifest

DEFAULT_OUTPUT_DIR = Path("outdata")
FILTER_WORDS = {"true": True, "false": False}


def installed_names() -> list[str]:
    """The ids of the installed in-process connectors, sorted."""
    return sorted({entry.name for entry in entry_points(group=ENTRY_POINT_GROUP)})


def build(name: str) -> Connector:
    """An instance of one installed connector.

    Args:
        name: Its entry point name, e.g. "logos".

    Raises:
        SystemExit: If it is not installed (message in French).
    """
    for entry in entry_points(group=ENTRY_POINT_GROUP):
        if entry.name == name:
            return entry.load()()
    raise SystemExit(f"Connecteur inconnu : {name}. Installés : {', '.join(installed_names())}")


def parse_filters(args: argparse.Namespace) -> dict[str, Any]:
    """The read filters from --du, --au and each --filtre clé=valeur.

    "true" and "false" become booleans; every other value stays text.

    Raises:
        SystemExit: If a --filtre has no "=".
    """
    filters: dict[str, Any] = {}
    if args.du:
        filters["from"] = args.du
    if args.au:
        filters["to"] = args.au
    for item in args.filtre or []:
        key, sep, value = item.partition("=")
        if not sep or not key.strip():
            raise SystemExit(f"Filtre à écrire clé=valeur : {item}")
        filters[key.strip()] = FILTER_WORDS.get(value.strip().lower(), value.strip())
    return filters


def select(rows: list[dict[str, Any]], fields: str | None,
           limit: int | None) -> list[dict[str, Any]]:
    """The first `limit` rows, keeping only `fields` (comma-separated) and the id."""
    if limit is not None:
        rows = rows[:limit]
    if not fields:
        return rows
    wanted = {"id", *(f.strip() for f in fields.split(",") if f.strip())}
    return [{k: v for k, v in row.items() if k in wanted} for row in rows]


def manifest_markdown(manifest: Manifest) -> str:
    """A readable page of a connector's manifest: its API for CaBO.

    Args:
        manifest: The connector's manifest.

    Returns:
        The page, in Markdown (French).
    """
    lines = [
        f"# API du connecteur {manifest.label} (`{manifest.connector_id}`)",
        "",
        "Page générée par `python -m cabolang manifeste "
        f"{manifest.connector_id} --markdown docs/API.md` : ne pas modifier à la main.",
        "Ce que le connecteur déclare peut dépendre de ses réglages sur la machine qui "
        "la génère (par exemple un dossier facultatif non réglé).",
        "",
        f"- Catégorie : {manifest.category.value}",
        f"- Version du connecteur : {manifest.version}",
        f"- Version DUL : {manifest.dul_version}",
        "",
        "## Types fournis",
        "",
    ]
    if not manifest.provides:
        lines.append("Aucun.")
    for kind in sorted(manifest.provides):
        support = manifest.provides[kind]
        lines += [f"### `{kind}`", "",
                  f"- Fraîcheur : {support.freshness.value}",
                  "- Filtres : " + (", ".join(f"`{f}`" for f in support.filters) or "aucun"),
                  "- Champs : " + (", ".join(f"`{f}`" for f in support.fields) or "aucun")]
        if support.match_keys:
            groups = " ; puis ".join(" + ".join(f"`{f}`" for f in group)
                                     for group in support.match_keys)
            lines.append(f"- Rapprochement avec un autre connecteur : {groups}")
        lines.append("")
    lines += ["## Actions", ""]
    if not manifest.actions:
        lines.append("Aucune.")
    for action in manifest.actions:
        params = ", ".join(f"`{p.key}`" for p in action.params)
        lines.append(f"- `{action.name}`" + (f" : {params}" if params else ""))
    lines += ["", "## Réglages", ""]
    if not manifest.config_schema:
        lines.append("Aucun.")
    for field in manifest.config_schema:
        need = "obligatoire" if field.required else "facultatif"
        lines.append(f"- `{field.key}` ({field.type.value}, {need}) : {field.label}")
    return "\n".join(lines).rstrip() + "\n"


def cmd_connectors(args: argparse.Namespace) -> int:
    """Print each installed connector and its state."""
    names = installed_names()
    if not names:
        print("Aucun connecteur installé.")
    for name in names:
        health = build(name).health()
        print(f"{name:<14} {health.status.value:<15} {health.message}")
    return 0


def cmd_manifest(args: argparse.Namespace) -> int:
    """Print a connector's manifest as JSON, or write it as a Markdown page."""
    manifest = build(args.connecteur).manifest()
    if args.markdown:
        path = Path(args.markdown)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(manifest_markdown(manifest), encoding="utf-8")
        print(f"Écrit : {path}")
    else:
        print(json.dumps(manifest.model_dump(mode="json"), ensure_ascii=False, indent=2))
    return 0


def cmd_read(args: argparse.Namespace) -> int:
    """Read one DUL type and write it to <sortie>/<connector>_<type>.json."""
    connector = build(args.connecteur)
    filters = parse_filters(args)
    with connector.open() as session:
        records = session.read(args.type, **filters)
    rows = select([r.model_dump(mode="json") for r in records], args.champs, args.limite)
    out_dir = Path(args.sortie)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{args.connecteur}_{args.type}.json"
    payload = {"connector": args.connecteur, "type": args.type, "filters": filters,
               "read_at": datetime.now().astimezone().isoformat(timespec="seconds"),
               "total": len(records), "records": rows}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(records)} enregistrement(s), {len(rows)} écrit(s) dans {path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """The command line parser."""
    parser = argparse.ArgumentParser(
        prog="python -m cabolang", description="Tester un connecteur DUL.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("connecteurs", help="les connecteurs installés et leur état"
                   ).set_defaults(func=cmd_connectors)
    manifest = sub.add_parser("manifeste", help="l'API d'un connecteur (son manifeste)")
    manifest.add_argument("connecteur")
    manifest.add_argument("--markdown", metavar="FICHIER",
                          help="écrire une page lisible au lieu du JSON")
    manifest.set_defaults(func=cmd_manifest)
    read = sub.add_parser("lire", help="lire un type de données vers un fichier JSON")
    read.add_argument("connecteur")
    read.add_argument("type", help="un type DUL, par exemple appointment, patient")
    read.add_argument("--du", help="début de période (AAAA-MM-JJ), filtre from")
    read.add_argument("--au", help="fin de période (AAAA-MM-JJ), filtre to")
    read.add_argument("--filtre", action="append", metavar="CLÉ=VALEUR",
                      help="autre filtre, répétable (ex. patient=123)")
    read.add_argument("--limite", type=int, help="nombre d'enregistrements écrits")
    read.add_argument("--champs", help="champs gardés, séparés par des virgules (l'id toujours)")
    read.add_argument("--sortie", default=str(DEFAULT_OUTPUT_DIR),
                      help="dossier du fichier JSON (défaut : outdata)")
    read.set_defaults(func=cmd_read)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the command line.

    Args:
        argv: The arguments (defaults to sys.argv[1:]).

    Returns:
        The exit code.
    """
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = build_parser().parse_args(argv)
    return args.func(args)

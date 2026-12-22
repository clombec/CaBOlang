# CaBOlang

**DUL (Dental Unified Language)** is the data standard shared by CaBO, the
dental practice dashboard, and its connectors: OrthoAParse (OrthoAdvance),
LogosParse (Logosw), CaBOme (the practice's local devices: camera, folders,
printers…).

Every connector translates its own data into DUL, and CaBO reads DUL only: it
no longer needs to know which practice software the data comes from. CaBOlang
is the code of the standard: it holds definitions only, no logic.

## What is in it

| Module | Content |
|---|---|
| `cabolang.base` | Field types (money, minutes, color…), personal-data marker, base record |
| `cabolang.kinds` | The record types: so far `device` and `media_file` |
| `cabolang.manifest` | How a connector introduces itself: types provided, actions, settings, health |
| `cabolang.actions` | Write requests and their result: `done`, `not_sent`, `unknown` |
| `cabolang.registry` | Known types and actions by name; unknown ones are ignored |
| `cabolang.version` | `DUL_VERSION` and the compatibility rule |
| `cabolang.schema` | JSON Schema export, for connectors written in any language |
| `cabolang.testing` | Conformance checks each connector runs in its own tests |

The full specification of the data (every planned type and field) is
`CABO_DATA_CONTRACT.md`, kept at the root of the workspace for now.

## Rules in short

- A field or type a reader does not know is **ignored**, never an error.
- An optional field defaults to empty. Whether a connector fills it at all is
  said by its **manifest**: "not provided" hides a feature, "empty" shows an
  empty value.
- Ids are opaque **text**, never assumed to be numbers.
- Every record has an `extra` dictionary for what DUL does not declare yet.
- A practice's own types are named `x-<practice>.<type>`.

## Example

```python
from cabolang import parse_records
from cabolang.testing import check_manifest

photos = parse_records("media_file", rows_from_cabome)   # validated records
assert check_manifest(manifest_from_cabome) == []        # in a connector's tests
```

## JSON Schema

```bash
python -m cabolang.schema schemas/
```

writes one `<type>.json` per type and message; personal-data fields carry
`"pii": true`.

## Testing a connector

```bash
python -m cabolang connecteurs                     # installed connectors, their state
python -m cabolang manifeste logos                 # its API (manifest), as JSON
python -m cabolang manifeste logos --markdown docs/API.md   # the same, as a page
python -m cabolang lire logos appointment --du 2026-12-01 --au 2026-12-07
python -m cabolang lire oraldata patient --limite 5 --champs external_ids
```

`lire` writes `outdata/<connector>_<type>.json` (`--sortie` for another folder),
as CaBO gets it, with the connector's own saved settings (its `*_HOME`
variable points it to a test copy). That file can hold personal data: it stays
on the machine. Each connector keeps its generated `docs/API.md`.

## Development

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev]"
.venv\Scripts\python -m pytest
git config core.hooksPath .githooks   # blocks accidental pushes to prod
```

## Versions

Two numbers: the package version (`pyproject.toml`, tagged `vX.Y.Z` on prod)
and the DUL version (`cabolang.DUL_VERSION`). A DUL minor version adds things
older readers ignore; a major version breaks. While the major version is 0,
the minor version must match.

## License

AGPL-3.0-or-later, see `LICENSE`.

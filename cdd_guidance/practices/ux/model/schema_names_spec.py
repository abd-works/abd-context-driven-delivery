"""The UX schema names what its files hold: every key a UX map kept in this repository writes, on the map and on each
record of it, is a name the schema declares for that record's type, or for a type its ``is:`` chain reaches. The person,
2026-12-15: the schema's names follow the files, with no mapping between them, so a link a file writes and the
relation a tool edits are called the same."""

import json
import subprocess
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

from harness.guidance.schema import Schema

_REPOSITORY = Path(__file__).resolve().parents[4]
_SCHEMA = Path(__file__).with_name("schema.yaml")
# A record's type as the files write it, and the schema key a type is declared under when it is not the type's name with
# its first letter small.
_KEYS = {"UxContext": "uxContext"}


def _ux_maps() -> dict[str, dict]:
    """Each UX map the repository keeps, by its path: a JSON document holding a list of screens at its top."""
    listed = subprocess.run(["git", "ls-files", "--", "*.json", ":!.sessions"], cwd=_REPOSITORY, capture_output=True,
                            text=True, check=True).stdout.split()
    maps = {}
    for path in (path for path in listed if (_REPOSITORY / path).is_file()):
        text = (_REPOSITORY / path).read_text(encoding="utf-8")
        if '"screens"' not in text:
            continue
        held = json.loads(text)
        if isinstance(held, dict) and isinstance(held.get("screens"), list):
            maps[path] = held
    return maps


def _declared(schema: Schema, key: str) -> set[str]:
    """The names the schema declares for the type of key, and for each type its ``is:`` chain reaches."""
    kind = schema.types.get(key)
    if kind is None:
        return set()
    return {name for name, _ in kind.fields} | _declared(schema, kind.supertype)


def _undeclared(schema: Schema, path: str, held: object, key: str = "map") -> list[str]:
    """Each key of held, the map or a record of it, that its type does not declare, as path, type and key."""
    if isinstance(held, list):
        return [found for each in held for found in _undeclared(schema, path, each, "")]
    if not isinstance(held, dict):
        return []
    typed = key or (_KEYS.get(held["type"], held["type"][:1].lower() + held["type"][1:]) if isinstance(held.get("type"), str) else "")
    own = [f"{path} {typed}.{name}" for name in held if typed and name != "type" and name not in _declared(schema, typed)]
    return own + [found for value in held.values() for found in _undeclared(schema, path, value, "")]


with description("the UX schema's names"):
    with before.all:
        self.schema = Schema.load(_SCHEMA)
        self.maps = _ux_maps()

    with it("should find the UX maps the repository keeps"):
        expect(len(self.maps) >= 3).to(equal(True))

    with it("should declare every key each map writes, on the map and on each record, for the record's type"):
        expect(sorted({found for path, held in self.maps.items() for found in _undeclared(self.schema, path, held)})).to(equal([]))

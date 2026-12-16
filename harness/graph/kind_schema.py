"""KindSchema. What the schema of a kind of node's practice declares of the types the kind edits, read as the kind's class
is declared, before any practice or graph is open: the practice's ``model/schema.yaml`` is found beside the kind's
module, so a kind's tools are made from the schema as its other declarations make theirs (*DeclaredTools*)."""

from __future__ import annotations

from functools import cache
from pathlib import Path

from harness.annotations.class_folder import class_folder
from harness.guidance.node_tools import edited_types
from harness.guidance.schema import Schema

# Where a practice keeps its schema, under its own folder.
_SCHEMA = Path("model") / "schema.yaml"


class KindSchema:
    """*KindSchema* is the schema of the practice a kind of node belongs to, the one beside the nearest of its classes
    written in a practice's folder, and what it declares of the types the kind edits (``edited_types``); an empty one
    for a kind written in no practice's folder."""

    def __init__(self, kind: type) -> None:
        self._kind = kind
        self._schema = next((schema for base in kind.__mro__[:-1] if (schema := _schema_beside(class_folder(base))) is not None), Schema(""))

    def written(self) -> dict[str, str]:
        """How the files of the types the kind edits write each relationship as links, as the ``written:`` blocks of
        those types and of each type their ``is:`` chains reach in the schema say (``SchemaType.written``), the nearer
        type's first: the relationships its link tools edit. A relationship the kind marks as one no tool of its edits
        (``facts_not_edited``) is left out, as a background is a Given in the schema but links no class itself: its
        givens do."""
        types, found = self._schema.types, {}
        for key in edited_types(self._kind):
            seen: set[str] = set()
            while key in types and key not in seen:
                seen.add(key)
                for relation, written in types[key].written.items():
                    found.setdefault(relation, written)
                key = types[key].supertype
        left = {mark for base in self._kind.__mro__ for mark in vars(base).get("facts_not_edited", {})}
        return {relation: written for relation, written in found.items() if relation not in left}


@cache
def _schema_beside(folder: Path) -> Schema | None:
    """The schema of the practice whose folder holds folder: the nearest ``model/schema.yaml`` above it; none when no
    folder above holds one."""
    for each in (folder, *folder.parents):
        if (each / _SCHEMA).is_file():
            return Schema.load(each / _SCHEMA)
    return None

"""One practice ``model/schema.yaml`` (or an overlay's ``rules.yaml``), read into its types.

The files are not strict YAML: a schema opens with a bare ``[epic]`` line naming its top
collection, and a field value may be a ``[a | b]`` list. This class is the one reader of that
format, so the graph's edges, rules, and fidelities all see the same types and fields.

A type is a key alone on its line, at the top level (``epic:``) or listed under the type that
owns it (``  - entityRoot:``). Every other ``name: value`` line under it is a field of that type,
written plain (``  uses?: [module]``) or listed (``  - root: entityRoot``). The ``rules:`` and
``where:`` blocks under a type hold its rule slugs and its constraints, not fields; its ``written:``
block says how the type's files write a relationship as links (``SchemaType.written``).

A field that names another type may end with its cardinality, the count of nodes at the far end for one node of the
type (``  - operations: cddAgenticOperation [1..*]``), and any field may end with a comment that says what it means
(``    # owns: the operations written on it``). Neither is part of the field's value.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

_TOP_TYPE = re.compile(r"^([A-Za-z]\w*):\s*$")
_LISTED_TYPE = re.compile(r"^\s+-\s+([A-Za-z]\w*):\s*$")
_FIELD = re.compile(r"^(\s+)(?:-\s+)?([A-Za-z]\w*)(\??):\s*(.*?)\s*$")
_BULLET = re.compile(r"^\s+-\s+(\S+)\s*$")
_BLOCKS = {"rules", "where", "written"}
# One line of a ``written:`` block: a relationship and how the type's files write it.
_WRITTEN = re.compile(r"^\s+-\s+([A-Za-z]\w*):\s*(\S.*?)\s*$")
# A reference to another schema type: a key of the same schema (``route``) or ``practice.type`` (``ddd.entityRoot``).
_REFERENCE = re.compile(r"^[A-Za-z]\w*(?:\.[A-Za-z]\w*)?$")
# Fields that describe the type itself rather than relate it to another type: what it is, the fidelity that creates it,
# the folder of its parent its nodes sit in (``path: increments``), its name, and what its nodes are named by
# (``named_by: place``, a step named by its place in its scenario rather than by its words).
_DESCRIBING = frozenset({"is", "fidelity", "path", "name", "named_by"})
# The back-edge every child list records to its owner: a relationship, but none a node is required to have.
_BACK_EDGE = "belongsTo"
# Field values that name a value type rather than another schema type.
VALUE_TYPES = frozenset({"string", "number", "boolean", "dotPath"})
# The comment a field's line ends with, after its value: ``#`` with a space before it, outside a quoted value.
_MEANING = re.compile(r'^((?:[^"#]|"[^"]*")*?)\s+#\s*(.*)$')
# The cardinality a field's value ends with: ``[1]``, ``[0..1]``, ``[1..*]``, ``[0..*]``.
_CARDINALITY = re.compile(r"^(.*?)\s*\[(\d+(?:\.\.(?:\d+|\*))?)\]$")
# One of the words a fact is a choice of, as the schema quotes it.
_QUOTED = re.compile(r'^"[^"]*"$')
# A word of a field's value, which names a type unless it is a value type.
_WORD = re.compile(r"[A-Za-z]\w*")


@dataclass(frozen=True)
class SchemaRelationship:
    """One field of a schema type that relates a node of the type to others: its name, its value as written, and
    whether it is written optional (``name?:``), with the cardinality and the meaning its line ends with when it
    writes them. The graph's edges, its required relationships, how
    many nodes each may lead to, and a pattern's added edge kinds all read the fields of a type through these."""

    name: str
    written: str
    optional: bool
    cardinality: str = ""
    meaning: str = ""

    @property
    def at_least(self) -> int:
        """The fewest nodes its cardinality allows; none needed when it writes no cardinality."""
        return int(self.cardinality.split("..")[0]) if self.cardinality else 0

    @property
    def at_most(self) -> int | None:
        """The most nodes its cardinality allows; unbounded (none) for a star, and when it writes no cardinality."""
        last = self.cardinality.split("..")[-1]
        return int(last) if last.isdigit() else None

    @property
    def targets(self) -> tuple[str, ...]:
        """Each word of the value that names a type, value types left out; none for a quoted value. ``ddd.entityRoot``
        names ``ddd`` and ``entityRoot``."""
        if '"' in self.written:
            return ()
        return tuple(word for word in _WORD.findall(self.written.strip()) if word not in VALUE_TYPES)

    @property
    def references(self) -> tuple[str, ...]:
        """The schema types the value names, one (``route``), ``practice.type`` (``ddd.entityRoot``), or each of a list
        (``[a | b]``); none when any part of it is a value type, a quoted value, or no type."""
        parts = tuple(part.strip() for part in self.written.strip().strip("[]").split("|"))
        if not self.written.strip() or any(part in VALUE_TYPES or not _REFERENCE.match(part) for part in parts):
            return ()
        return parts

    @property
    def choices(self) -> tuple[str, ...]:
        """The values a fact written as a choice of quoted words can have: ``"user" | "system"``; none for any other."""
        written = [each.strip() for each in self.written.split("|")]
        return tuple(each[1:-1] for each in written) if len(written) > 1 and all(_QUOTED.match(each) for each in written) else ()

    @property
    def leads_to_one(self) -> bool:
        """Whether a node of the type has at most one node of it: written alone (``root: entityRoot``), or as the types
        one node may have (``judges: entity | valueObject``). One written as a list (``consumers: [aggregate]``) leads to
        any number; so does one that names no type, which leads to no node. One that writes a cardinality leads to one
        when that allows one at most, however its value is written."""
        if self.cardinality:
            return bool(self.targets) and self.at_most == 1
        return bool(self.targets) and not self.written.strip().startswith("[")

    @property
    def is_required(self) -> bool:
        """Whether a node of the type must have it: written not optional, naming only other schema types, and not the
        back-edge of a child list. A field a value such as a string satisfies is no relationship to require, and one
        whose cardinality allows no node (``[0..*]``) is none either."""
        if self.cardinality and self.at_least == 0:
            return False
        return not self.optional and self.name != _BACK_EDGE and bool(self.references)


class SchemaType:
    """One type a schema declares: its fields in the order written, which of them are optional (written ``name?:``),
    the relationships among them (every field with a value that does not describe the type itself), and its rule
    slugs."""

    def __init__(self, key: str) -> None:
        self.key = key
        self.fields: list[tuple[str, str]] = []
        self.optional: set[str] = set()
        self.relationships: list[SchemaRelationship] = []
        self.rules: list[str] = []
        # What each field means, for the fields whose line ends with a comment saying so.
        self.meanings: dict[str, str] = {}
        # How the type's files write each relationship its ``written:`` block names: the field that holds its links
        # (``domain_terms``), or the writer a practice's reading names for links no field alone holds, with that field
        # (``DomainTermLinks(domain_terms)``). The graph's link edits and removals write the relationship through it.
        self.written: dict[str, str] = {}

    def field(self, name: str) -> str:
        """The first value written for ``name``; empty when the type does not name it."""
        return next((value for field, value in self.fields if field == name), "")

    def add_field(self, name: str, value: str, optional: bool) -> None:
        """Add the field written ``name: value`` (``name?:`` when optional), and the relationship it is when it has a
        value that does not describe the type itself. The comment and the cardinality the line ends with are kept apart
        from the value, as the field's meaning and the relationship's cardinality."""
        commented = _MEANING.match(value)
        value, meaning = (commented.group(1).strip(), commented.group(2).strip()) if commented else (value, "")
        counted = _CARDINALITY.match(value)
        value, cardinality = (counted.group(1), counted.group(2)) if counted else (value, "")
        self.fields.append((name, value))
        if meaning:
            self.meanings.setdefault(name, meaning)
        if optional:
            self.optional.add(name)
        if value and name not in _DESCRIBING:
            self.relationships.append(SchemaRelationship(name, value, optional, cardinality, meaning))

    @property
    def required_relationships(self) -> dict[str, tuple[str, ...]]:
        """Each relationship a node of this type must have (``SchemaRelationship.is_required``), with the types it may
        lead to (``route`` or ``ddd.entityRoot``); the first written when one is written twice."""
        found: dict[str, tuple[str, ...]] = {}
        for relationship in self.relationships:
            if relationship.is_required:
                found.setdefault(relationship.name, relationship.references)
        return found

    @property
    def folder(self) -> str:
        """The folder of its parent a node of this type sits in, as a level of its path (``path: increments``); none
        when the type writes no path, or writes a template of where a pattern's code for it goes
        (``path: "{boundedContext}/{aggregate}/"``), which names a place in the code, not a part of the node's identity."""
        written = self.field("path")
        return "" if "{" in written or written.startswith('"') else written

    @property
    def fidelity(self) -> str:
        """The fidelity that creates this type."""
        return self.field("fidelity")

    @property
    def supertype(self) -> str:
        """The type named on ``is:``: a key in the same schema, a Clean Engineering token, or ``practice.type``."""
        return self.field("is")


class Schema:
    """The types one schema file declares, keyed by their schema key, in the order written, and the file's own text,
    which tells an action the shape its output conforms to. A practice holds the one its ``model/schema.yaml`` holds."""

    # Each schema file read in this process, by its path, so a file is read once however many practices load it.
    _loaded: ClassVar[dict[Path, Schema]] = {}

    def __init__(self, text: str) -> None:
        self.types: dict[str, SchemaType] = {}
        self._read(text)

    @classmethod
    def load(cls, path: Path) -> Schema:
        """The schema at ``path``; an empty schema when there is no file. Each file is read once per process."""
        path = Path(path)
        if path not in cls._loaded:
            cls._loaded[path] = cls(path.read_text(encoding="utf-8") if path.is_file() else "")
        return cls._loaded[path]

    def guide(self) -> str:
        """What tells an action to conform its output to this schema; none for an empty schema."""
        if not self.text:
            return ""
        return f"Guide this action so the output conforms to this schema.\n\n{self.text}"

    def _fidelities(self) -> dict[str, str]:
        """Each type key mapped to the fidelity that creates it, for the types that name one."""
        return {key: kind.fidelity for key, kind in self.types.items() if kind.fidelity}

    def node_fidelities(self, order: list[str]) -> dict[str, list[str]]:
        """Each type key with the fidelity that creates it and every one after it in order, the fidelities of the
        practice from lowest to highest: a node a low fidelity creates also belongs to the higher ones, which build it
        out rather than replace it. A type whose fidelity is not in order is left out."""
        created = self._fidelities()
        return {node: order[order.index(fidelity):] for node, fidelity in created.items() if fidelity in order}


    def rules(self) -> dict[str, tuple[str, ...]]:
        """Each type key mapped to the rule slugs its ``rules:`` block lists, for the types that have one."""
        return {key: tuple(kind.rules) for key, kind in self.types.items() if kind.rules}

    def _read(self, text: str) -> None:
        """Read text into its types, keeping the text itself, which tells an action the shape to conform to."""
        self.text = text.strip()
        current: SchemaType | None = None
        block = ""
        block_indent = -1
        for line in text.splitlines():
            header = _TOP_TYPE.match(line) or _LISTED_TYPE.match(line)
            if header and header.group(1) not in _BLOCKS:
                current = self.types.setdefault(header.group(1), SchemaType(header.group(1)))
                block = ""
                continue
            if current is None or not line.strip() or line.lstrip().startswith("#"):
                continue
            indent = len(line) - len(line.lstrip())
            if block and indent > block_indent:
                self._read_block_item(current, block, line)
                continue
            block = self._read_field(current, line)
            block_indent = indent

    def _read_field(self, current: SchemaType, line: str) -> str:
        """Read one ``name: value`` line of current into its fields; the name of the ``rules:`` or ``where:`` block the
        line opens, else none."""
        field = _FIELD.match(line)
        if field is None:
            return ""
        name, value = field.group(2), field.group(4)
        if name in _BLOCKS and not value:
            return name
        current.add_field(name, value, bool(field.group(3)))
        return ""

    def _read_block_item(self, current: SchemaType, block: str, line: str) -> None:
        if block == "written":
            written = _WRITTEN.match(line)
            if written is not None:
                current.written.setdefault(written.group(1), written.group(2))
            return
        bullet = _BULLET.match(line)
        if block == "rules" and bullet is not None and bullet.group(1) not in current.rules:
            current.rules.append(bullet.group(1))

"""DeclaredLinks. How the knowledge graph keeps each relationship a practice's ``model/schema.yaml`` declares between its
nodes and others, which says what a removal, a move or a rename of the node at either end does to the edge: the placing
of a child under its parent (``PLACING``), which goes with the child; the back record of a link the node at the other
end writes (``BACK``), which goes with that link; one worked out from the source (``DERIVED``), such as the operations a
step's test calls, which goes with the node and comes back on the next read only if the source still names it; or a link
the source node's own format writes (``WRITTEN``), which the schema's ``written:`` block of its type, or the kind of node
that loads it, writes through its writer for the relationship (``PersistentNode.link_fields``). The schema says which relationship an edge is, the kind says how its
format writes it, so every practice is kept one way, and a relationship that is none of these is named (``unkept``)."""

from __future__ import annotations

from collections import ChainMap
from collections.abc import Iterable
from functools import cached_property
from typing import TYPE_CHECKING

from harness.graph.node_links import WrittenLinks, links_written_as
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.graph.schema_edges import SchemaKey

if TYPE_CHECKING:
    from harness.graph.persistent_node import PersistentNode
    from harness.guidance.guidance import PracticeGuidance
    from harness.guidance.schema import SchemaRelationship

PLACING, BACK, DERIVED, WRITTEN = "placing", "back", "derived", "written"
# The back-edge to the node a child is under.
_PARENT = "belongsTo"
# How a kind marks a fact it leaves to the reading of the source (``PersistentNode.facts_not_edited``).
_DERIVED_MARK = "derived:"


class DeclaredLinks:
    """How the graph keeps each relationship the schemas of practices declare (``how_kept``), and those none keeps
    (``unkept``), each practice's kinds of node answering for the types they load."""

    def __init__(self, practices: Iterable[PracticeGuidance]) -> None:
        self._practices = list(practices)

    def how_kept(self, practice: PracticeGuidance, key: str, relationship: SchemaRelationship) -> str:
        """How the graph keeps relationship of practice's schema type key: ``PLACING``, ``WRITTEN``, ``DERIVED`` or
        ``BACK``; empty when it is none of them."""
        if self._places(practice, key, relationship):
            return PLACING
        return self._own_keeping(practice, key, relationship.name) or (BACK if self._records_back(practice, key, relationship) else "")

    def unkept(self, practice: PracticeGuidance) -> list[str]:
        """Each relationship of practice's schema between its nodes and others that the graph keeps in none of the four
        ways, as ``type.relationship``: a link its format writes that no kind writes, so a removal at its other end could
        not take it out."""
        return [f"{key}.{relationship.name}" for key, kind in practice.schema.types.items() for relationship in kind.relationships
                if relationship.targets and not self.how_kept(practice, key, relationship)]

    def _own_keeping(self, practice: PracticeGuidance, key: str, relation: str) -> str:
        """``WRITTEN`` when a kind that loads key writes relation, ``DERIVED`` when one says it leaves it to the reading;
        empty when neither."""
        if relation in self._written_by_schema(practice, key):
            return WRITTEN
        loading = _kinds_loading(practice, key)
        if any(relation in _writers_of(kind) for kind in loading):
            return WRITTEN
        marks = (_marks_of(kind).get(mark, "") for kind in loading for mark in (relation, f"{key}.{relation}"))
        return DERIVED if any(mark.startswith(_DERIVED_MARK) for mark in marks) else ""

    def _places(self, practice: PracticeGuidance, key: str, relationship: SchemaRelationship) -> bool:
        """Whether relationship places a child under a node of key: the back-edge to its parent, a child list, or the
        list of a type whose nodes belong under key that no child list of key holds already."""
        name = relationship.name
        if name == _PARENT or NODE_TYPE_TABLES.is_child_list(name):
            return True
        kind = practice.schema.types[key]
        held = {target for each in kind.relationships if NODE_TYPE_TABLES.is_child_list(each.name) for target in each.targets}
        targets = [target for target in relationship.references if "." not in target]
        return bool(targets) and all(target not in held and key in self._parents_of(practice, target) for target in targets)

    def _parents_of(self, practice: PracticeGuidance, key: str) -> tuple[str, ...]:
        """The schema keys a node of the type key belongs to, as it or the nearest type its ``is:`` chain names says."""
        types, seen = practice.schema.types, set()
        while key in types and key not in seen:
            seen.add(key)
            named = next((each.references for each in types[key].relationships if each.name == _PARENT), ())
            if named:
                return named
            key = types[key].supertype
        return ()

    def _records_back(self, practice: PracticeGuidance, key: str, relationship: SchemaRelationship) -> bool:
        """Whether relationship is the back record of a link the node at its other end keeps: a writer of another kind
        records it back (``WrittenLinks.back``), or another type it leads to declares a relationship to key, or to a type
        key is or that is key, which that type's kinds write or leave to the reading."""
        if relationship.name in self._backs_written:
            return True
        family = self._family(practice, key)
        for target in relationship.targets:
            for other, other_key, kind in self._types_named(target):
                if other is practice and other_key in family:
                    continue  # a type's own links to its kind, as a class's base and its dependencies, are no back of each other
                if any(each.name != relationship.name and family & set(each.targets) and self._own_keeping(other, other_key, each.name) for each in kind.relationships):
                    return True
        return False

    def _written_by_schema(self, practice: PracticeGuidance, key: str) -> dict[str, str]:
        """The relationships the ``written:`` blocks of key and of each type its ``is:`` chain reaches say how the files
        write (``SchemaType.written``)."""
        types, seen, found = practice.schema.types, set(), {}
        while key in types and key not in seen:
            seen.add(key)
            found = {**types[key].written, **found}
            key = types[key].supertype
        return found

    @cached_property
    def _backs_written(self) -> frozenset[str]:
        """Every relation a writer of any practice's kinds records back on the node it links to."""
        kinds = (links for practice in self._practices for kind in _kinds_of(practice) for links in _writers_of(kind).values())
        return frozenset(links.back for links in (*kinds, *self._schema_writers) if links.back)

    @property
    def _schema_writers(self) -> list[WrittenLinks]:
        """The writer of each relationship the ``written:`` blocks of any practice's schema name."""
        return [links_written_as(relation, written, practice.reading.writers_named)
                for practice in self._practices for kind in practice.schema.types.values() for relation, written in kind.written.items()]

    def _family(self, practice: PracticeGuidance, key: str) -> set[str]:
        """key, each type its ``is:`` chain names in practice, and each type whose chain reaches key: a link to a When is
        a link to a step."""
        types = practice.schema.types
        found = {key}
        changed = True
        while changed:
            more = {types[each].supertype for each in found if each in types and types[each].supertype in types}
            more |= {sub for sub, kind in types.items() if kind.supertype in found}
            changed = not more <= found
            found |= more
        return found

    def _types_named(self, target: str) -> list[tuple[PracticeGuidance, str, object]]:
        """Each schema type of any practice that target, a key or ``practice.key``, names."""
        practice_key, _, key = target.rpartition(".")
        return [(practice, key, practice.schema.types[key]) for practice in self._practices
                if key in practice.schema.types and practice_key in ("", practice.key)]


def _writers_of(kind: type[PersistentNode]) -> dict:
    """How kind's formats write each relationship it writes as links, whichever tool sets it."""
    return {**kind.editable_links, **kind.links_written_elsewhere}


def _kinds_of(practice: PracticeGuidance) -> list[type[PersistentNode]]:
    return [kind for kind in practice.node_tools.toolset_classes() if hasattr(kind, "editable_links")]


def _kinds_loading(practice: PracticeGuidance, key: str) -> list[type[PersistentNode]]:
    """The kinds of node of practice whose tools load a node of the schema type key."""
    node_types = SchemaKey(key).node_types
    return [kind for kind in _kinds_of(practice) if any(kind.loads_type(node_type) for node_type in node_types)]


def _marks_of(kind: type[PersistentNode]) -> ChainMap[str, str]:
    """The facts kind says no tool edits, with why, its base classes' under its own."""
    return ChainMap(*(vars(base)["facts_not_edited"] for base in kind.__mro__ if "facts_not_edited" in vars(base)))

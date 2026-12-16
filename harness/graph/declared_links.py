"""DeclaredLinks. How the knowledge graph keeps each relationship a practice's ``model/schema.yaml`` declares between its
nodes and others, which says what a removal, a move or a rename of the node at either end does to the edge: the placing
of a child under its parent (``PLACING``), which goes with the child; the back record of a link the node at the other
end writes (``BACK``), which goes with that link; one worked out from the source (``DERIVED``), such as the operations a
step's test calls, which goes with the node and comes back on the next read only if the source still names it; or a link
the source node's own format writes (``WRITTEN``), which the schema's ``written:`` block of its type writes through its
writer for the relationship (``PersistentNode.link_fields``). The schema says which relationship an edge is and how its
format writes it, so every practice is kept one way, and a relationship that is none of these is named (``unkept``). An
edge a read of files makes between two nodes of the practices is held to the same: its kind is a relationship the schema
of its parent's type declares, leading to a type that relationship names, and kept one of the four ways, or it places
its child where a child list of the parent's type names it (``unkept_edges``)."""

from __future__ import annotations

from collections import ChainMap
from collections.abc import Callable, Iterable
from functools import cached_property
from typing import TYPE_CHECKING

from harness.graph.node_links import WrittenLinks, links_written_as
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.graph.schema_edges import SchemaKey

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node
    from harness.graph.persistent_node import PersistentNode
    from harness.graph.schema_rules import PracticeSchema
    from harness.guidance.guidance import PracticeGuidance
    from harness.guidance.schema import SchemaRelationship

PLACING, BACK, DERIVED, WRITTEN = "placing", "back", "derived", "written"
# The back-edge to the node a child is under.
_PARENT = "belongsTo"
# How a kind marks a fact it leaves to the reading of the source (``PersistentNode.facts_not_edited``).
_DERIVED_MARK = "derived:"
# The edge the graph records from a node of a practice that extends another to the node of the extended practice it is,
# as a DDD entity is a Clean Engineering class: one thing read by two practices, not a link a file writes.
_IS_A = "isA"
# The edge the graph records from a node to each part it owns, whose child list the parent's schema type names.
_OWNS = "owns"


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

    def unkept_edges(self, graph: Graph) -> list[str]:
        """Each kind of edge graph holds between two nodes of its practices that no schema declares on its parent's type,
        that leads to a type the relationship does not name, or that none of the four ways keeps, once each, as
        ``practice: Parent kind Child`` by the practice of the parent: a link a file writes that a removal at its other
        end could not take out. An edge to or from a node no schema declares, such as a file's or a practice's root, is
        the graph's own and is left out."""
        edges = (edge for practice in graph.practices.opened.values() for edge in practice.reading.in_graph.edge_index.of())
        return sorted({found for found in (self._unkept_edge(graph, edge) for edge in edges) if found})

    def _unkept_edge(self, graph: Graph, edge: Edge) -> str:
        """edge as ``practice: Parent kind Child`` when its parent's schema keeps it in no way (``unkept_edges``); empty
        when it is kept, or is the graph's own."""
        parent, child = _practice_of(graph, edge.parent), _practice_of(graph, edge.child)
        if parent is None or child is None or edge.kind == _IS_A:
            return ""
        child_types = _types_it_is(child, edge.child.type)
        if edge.kind == _OWNS:
            kept = any(self._leads_to(parent, edge.parent.type, name, child_types) for name in self._child_lists)
        else:
            kept = self._leads_to(parent, edge.parent.type, edge.kind, child_types) and bool(self._edge_kept(parent, edge.parent.type, edge.kind))
        return "" if kept else f"{parent.key}: {edge.parent.type} {edge.kind} {edge.child.type}"

    def _edge_kept(self, practice: PracticeGuidance, node_type: str, relation: str) -> str:
        """How the graph keeps relation of a node of node_type, as the schema type declaring it says (``how_kept``);
        empty when none declares it."""
        declared = _declared(practice, node_type, relation)
        return self.how_kept(*declared) if declared is not None else ""

    def _leads_to(self, practice: PracticeGuidance, node_type: str, relation: str, child_types: set[str]) -> bool:
        """Whether relation, as declared for a node of node_type, names a type of child_types."""
        declared = _declared(practice, node_type, relation)
        named = declared[2].targets if declared is not None else ()
        return any(set(SchemaKey(target.rpartition(".")[2]).node_types) & child_types for target in named)

    @cached_property
    def _child_lists(self) -> frozenset[str]:
        """Every relationship name a schema of the practices declares that is a child list."""
        return frozenset(each.name for practice in self._practices for kind in practice.schema.types.values()
                         for each in kind.relationships if NODE_TYPE_TABLES.is_child_list(each.name))

    def _own_keeping(self, practice: PracticeGuidance, key: str, relation: str) -> str:
        """``WRITTEN`` when the ``written:`` block of key, or of a type its ``is:`` chain reaches, writes relation,
        ``DERIVED`` when a kind that loads key says it leaves it to the reading; empty when neither."""
        if relation in practice.node_tools.written_blocks.of(key):
            return WRITTEN
        marks = (_marks_of(kind).get(mark, "") for kind, keys in _kinds_loading(practice, key) for mark in keys(relation))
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

    @cached_property
    def _backs_written(self) -> frozenset[str]:
        """Every relation a writer of any practice's kinds records back on the node it links to."""
        return frozenset(links.back for links in self._schema_writers if links.back)

    @property
    def _schema_writers(self) -> list[WrittenLinks]:
        """The writer of each relationship the ``written:`` blocks of any practice's schema, and of the patterns' that add
        to it, name (*WrittenBlocks*)."""
        return [links_written_as(relation, written, practice.reading.writers_named)
                for practice in self._practices for key in practice.schema.types for relation, written in practice.node_tools.written_blocks.of(key).items()]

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


def _practice_of(graph: Graph, node: Node) -> PracticeGuidance | None:
    """The practice open on graph whose schema declares node's type; none for a node of the graph's own, such as a
    file's."""
    key = SchemaKey.from_node_type(node.type).key
    return next((practice for practice in graph.practices.opened.values() if key in practice.schema.types or node.type in _schema(practice).types), None)


def _declared(practice: PracticeGuidance, node_type: str, relation: str) -> tuple[PracticeGuidance, str, SchemaRelationship] | None:
    """The practice, the schema type key and the relationship that declare relation for a node of node_type: the type
    of practice's schema declaring it (``PracticeSchema.declaring``), or, for a type anchored in the practice practice
    extends, that practice's; none when none declares it."""
    schema = _schema(practice)
    declared = schema.declaring(node_type, relation)
    if declared is not None:
        return practice, declared.key, next(each for each in declared.relationships if each.name == relation)
    anchor, extended = schema.anchor_type(node_type), practice.working_set.extended
    return _declared(extended, anchor, relation) if anchor and extended is not None and anchor != node_type else None


def _types_it_is(practice: PracticeGuidance, node_type: str) -> set[str]:
    """Every node type a relationship may name a node of node_type by: the types it is in practice's schema, and in
    the extended practice's, as a node of the schema key it is read as (a ``Given`` is a ``Step``), each also by its key
    capitalised."""
    named = SchemaKey(SchemaKey.from_node_type(node_type).key).node_type
    found = {each for asked in (node_type, named) for each in _schema(practice).types_it_is(asked)}
    return {name for each in found for name in (each, *SchemaKey(SchemaKey.from_node_type(each).key).node_types)}


def _schema(practice: PracticeGuidance) -> PracticeSchema:
    """practice's schema as its part of the graph keeps it, with the patterns the graph applies."""
    return practice.reading.in_graph.rule_run.schema


def _kinds_loading(practice: PracticeGuidance, key: str) -> list[tuple[type[PersistentNode], Callable[[str], tuple[str, ...]]]]:
    """The kinds of node of practice whose tools edit a node of the schema type key, each with the marks it keys a
    relation of key by: a kind that loads such a node marks it by the relation alone or as ``type.relation``; one that
    edits it as a part of its own nodes (``part_types``), as a class edits its operations, as ``type.relation`` only,
    since a bare mark there is of its own type."""
    node_types = SchemaKey(key).node_types
    found: list[tuple[type[PersistentNode], Callable[[str], tuple[str, ...]]]] = []
    for kind in practice.node_tools.toolset_classes():
        if hasattr(kind, "loads_type") and any(kind.loads_type(node_type) for node_type in node_types):
            found.append((kind, lambda relation: (relation, f"{key}.{relation}")))
        elif key in getattr(kind, "part_types", ()):
            found.append((kind, lambda relation: (f"{key}.{relation}",)))
    return found


def _marks_of(kind: type[PersistentNode]) -> ChainMap[str, str]:
    """The facts kind says no tool edits, with why, its base classes' under its own."""
    return ChainMap(*(vars(base)["facts_not_edited"] for base in kind.__mro__ if "facts_not_edited" in vars(base)))

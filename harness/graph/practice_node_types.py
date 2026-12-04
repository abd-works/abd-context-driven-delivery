"""The node types of one practice as the graph's shared tables ask them: the part of a practice's reading that answers
which relationships a node's evidence decides and whether one holds, and which of its types a session's stories scope;
and the tables every graph reads, joined from what each practice and pattern registered with the process says of its
own types."""
from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from harness.graph.model_node import ModelNode


class PracticeNodeTypes:
    """What one practice says of its node types to the graph: the schema keys whose node type is not the key
    capitalised (``schema_node_types``), the relationships its model objects record as child lists (``child_lists``),
    where each of its edge kinds' groups sits under a node in the explorer tree (``edge_order``), the relationships whose
    edges a node's evidence decides, such as a step that ``invokes`` the operation its source calls
    (``evidence_kinds``), whether one holds between two nodes (``links``), and the types whose nodes a session's stories
    scope (``scope_types``), what a person reads each of its types as (``display_labels``), which a validate of a session working on some stories leaves out when they lie outside
    those stories. A practice's reading holds one (``PracticeReading.types``), and a pattern gives the tables its
    own (``NodeTypeTables.read_types``); a practice that names none takes this, which adds nothing to the tables, decides no relationship
    by evidence and scopes nothing by stories. Every other relationship a schema names is the nodes the owner holds in
    the list named for it."""

    schema_node_types: dict[str, str] = {}
    """Schema keys whose node type is not the key capitalised, such as ``class`` for ``OoadClass``, in the order the
    reverse lookup reads them: the first key naming a node type is the one it is written as."""

    child_lists: frozenset[str] = frozenset()
    """The relationships a model object of the practice records itself as one of its child lists."""

    edge_order: dict[str, int] = {}
    """Where each edge kind of the practice has its group under a node in the explorer tree, lowest first. ``graph.json``
    saves the number on each edge, so a kind keeps its number, and two practices that name one kind give it the same."""

    evidence_kinds: frozenset[str] = frozenset()
    """The relationships a node of the practice is linked by from its evidence: its source text, the names it calls,
    and its type hints."""

    display_labels: dict[str, str] = {}
    """What a person reads each node type of the practice as, where its own name does not read as words, such as
    ``Class`` for ``OoadClass`` and ``Bounded context`` for ``BoundedContext``. Every view draws a node's kind by it,
    sent with the node (``Node.type_label``), so no view keeps its own list."""

    scope_types: frozenset[str] = frozenset()
    """The node types a session that names its stories scopes: a node of one of these that lies outside every story the
    session names is another increment's work."""

    def links(self, owner: ModelNode, kind: str, target: ModelNode) -> bool:
        """Whether owner, one of the practice's nodes, is linked to target by kind, one of ``evidence_kinds``, as its
        evidence shows; never, unless the practice says."""
        return False


class GraphNodeTypes(PracticeNodeTypes):
    """The edge kinds the graph records itself, whichever practices it holds: a practice's root (``root``), what a node
    owns (``owns``), a folder's relative (``relative``), and the back-edge of every child list (``belongsTo``)."""

    child_lists = frozenset({"belongsTo"})
    edge_order = {"relative": 1, "root": 1, "owns": 2, "belongsTo": 5}


class NodeTypeTablesDisagree(ValueError):
    """Two practices or patterns give one edge kind two places in the explorer tree, one schema key two node types, or
    one node type two labels.
    A saved graph keeps each edge's place, so the tables refuse rather than choose one."""

    def __init__(self, table: str, name: str, held: object, given: object) -> None:
        super().__init__(f"{table} gives {name!r} both {held!r} and {given!r}; give it one, in every practice and pattern that names it")
        self.name = name


class NodeTypeSource(Protocol):
    """What gives the tables the node types of one kind of thing the process registers, such as its practices: the node
    types of what is registered now, which the tables compare with those they last joined, to join again only when
    they change."""

    def node_types(self) -> tuple[PracticeNodeTypes, ...]: ...


class NodeTypeTables:
    """The node type tables every graph reads: the edge kinds the graph records itself (*GraphNodeTypes*), joined with
    what each source gives them (``read_from``). The framework names no practice and no pattern: the module that keeps
    the practices' readings gives the registered practices' node types when it is imported, and a pattern gives its own
    when its module is (``read_types``), so these tables import neither. The tables
    are joined again whenever what a source has registered changes. The process holds one (``NODE_TYPE_TABLES``); a
    caller that joins others makes its own with its sources, as a spec does."""

    def __init__(self, *sources: NodeTypeSource) -> None:
        self._sources: list[NodeTypeSource] = list(sources)
        self._joined_for: tuple[PracticeNodeTypes, ...] | None = None
        self._schema_node_types: dict[str, str] = {}
        self._child_lists: frozenset[str] = frozenset()
        self._edge_order: dict[str, int] = {}
        self._display_labels: dict[str, str] = {}

    def read_from(self, source: NodeTypeSource) -> None:
        """Join source's node types into the tables from now on."""
        self._sources.append(source)
        self._joined_for = None

    def read_types(self, types: PracticeNodeTypes) -> None:
        """Join types, which no registry gives, into the tables from now on: a pattern gives its own when its module is
        imported, as it registers itself then."""
        self.read_from(_GivenTypes(types))

    def node_type_of(self, key: str) -> str | None:
        """The node type a schema key names when it is not the key capitalised; none when it is."""
        self._join()
        return self._schema_node_types.get(key)

    def key_of(self, node_type: str) -> str | None:
        """The first schema key that names node_type; none when node_type is a key capitalised."""
        self._join()
        return next((key for key, named in self._schema_node_types.items() if named == node_type), None)

    def label_of(self, node_type: str) -> str:
        """What a person reads node_type as: the label the practice or pattern that names it gives it, else its own
        name."""
        self._join()
        return self._display_labels.get(node_type, node_type)

    def is_child_list(self, kind: str) -> bool:
        """Whether kind is a relationship a model object records itself as one of its child lists."""
        self._join()
        return kind in self._child_lists

    def order_of(self, kind: str) -> int | None:
        """Where kind's group sits under a node in the explorer tree; none for a kind no practice or pattern places."""
        self._join()
        return self._edge_order.get(kind)

    def _join(self) -> None:
        """Join the tables of every source's node types, when they differ from those the last join read."""
        given = tuple(types for source in self._sources for types in source.node_types())
        if given == self._joined_for:
            return
        self._schema_node_types, child_lists, self._edge_order, self._display_labels = {}, set(), {}, {}
        for part in (GraphNodeTypes(), *given):
            self._take(part, child_lists)
        self._child_lists = frozenset(child_lists)
        self._joined_for = given

    def _take(self, part: PracticeNodeTypes, child_lists: set[str]) -> None:
        """Add what part says to the tables being joined; *NodeTypeTablesDisagree* when it places a kind or names a key
        otherwise than a part before it."""
        for key, node_type in part.schema_node_types.items():
            if self._schema_node_types.setdefault(key, node_type) != node_type:
                raise NodeTypeTablesDisagree("the schema keys", key, self._schema_node_types[key], node_type)
        for kind, order in part.edge_order.items():
            if self._edge_order.setdefault(kind, order) != order:
                raise NodeTypeTablesDisagree("the edge order", kind, self._edge_order[kind], order)
        for node_type, label in part.display_labels.items():
            if self._display_labels.setdefault(node_type, label) != label:
                raise NodeTypeTablesDisagree("the display labels", node_type, self._display_labels[node_type], label)
        child_lists.update(part.child_lists)


class _GivenTypes:
    """One part's node types, given to the tables as they are."""

    def __init__(self, types: PracticeNodeTypes) -> None:
        self._types = types

    def node_types(self) -> tuple[PracticeNodeTypes, ...]:
        return (self._types,)


NODE_TYPE_TABLES = NodeTypeTables()
"""The process's one set of node type tables, joined from the practices and patterns registered with it."""

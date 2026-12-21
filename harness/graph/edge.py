"""Edges: one kind of edge between two nodes, where its group sits under a node in the explorer tree, and one edge.

The graph, the schema edges between model objects, and every practice's reader record edges through these, so they
sit below all of them."""

from __future__ import annotations

import json

from typing import TYPE_CHECKING, Callable, Generic, Iterable, NotRequired, TypedDict, TypeVar

from harness.graph.edges_of_kind import EdgesOfKind
from harness.graph.nodes_touched import NodesTouched
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.installation.data_class import attribute_data, data_field

if TYPE_CHECKING:
    from harness.graph.graph import Node

# What an edge joins: two nodes on a graph, or, in a saved graph, the ids of those nodes.
End = TypeVar("End")
# What an edge keeps about the relationship it records, by name, each a list of plain words, such as how one class
# reaches the class it depends on (``reached``) and the members it reaches it through (``through``).
EdgeFacts = dict[str, list[str]]
# The fact an edge keeps of where its parent's file names its child: each line, counted from 1 and written as words like
# every fact, such as the lines an operation calls another on. Any kind of edge whose parent names its child on lines of
# its file keeps it under this one name, so a view places the child on those lines whatever the kind.
NAMED_ON_FACT = "named_on"


class EdgeRecord(TypedDict):
    """An edge as ``graph.json`` writes it: the ids of its ends, its EdgeType's fields, and its facts when it keeps any."""

    parent: str
    child: str
    kind: str
    order: int
    display: str
    facts: NotRequired[EdgeFacts]


# How an edge's nodes are shown under its parent: as children (``direct``) or under a child named for the kind.
Display = str
# The display of an edge from one of a node's parts to others of that node's parts it gathers, such as a class's
# concept to the members that serve it: the tree shows each gathered part under the part that gathers it, and no longer
# straight under the node. The parts stay the node's own, with every other edge that reaches them.
GATHERED: Display = "gathered"

# A kind no practice or pattern places (``NodeTypeTables.order_of``): a child sits with the owned children, a relationship
# after them.
_DIRECT_KIND_ORDER = 2
_RELATIONSHIP_KIND_ORDER = 7
# Kinds no one filters by: belongsTo is the back-edge of every child list, and scopes and holds (a markdown file's File
# node to each node read from it) are left out of the explorer tree.
_NOT_OFFERED = frozenset({"belongsTo", "scopes", "holds"})


class EdgeType:
    """One kind of edge: its name, where its group sits under a node in the explorer tree, and whether its nodes are
    shown as children (``direct``) or under a child named for the kind (``grouped``, ``relationship``)."""

    def __init__(self, kind: str, order: int, display: Display) -> None:
        self.kind = kind
        self.order = order
        self.display = display

    @property
    def is_offered(self) -> bool:
        """Whether a person filters the explorer by this kind."""
        return self.kind not in _NOT_OFFERED

    @classmethod
    def from_kind(cls, kind: str, display: Display = "direct") -> EdgeType:
        """The edge type of kind, at the place the practice or pattern that names it gives it (``NODE_TYPE_TABLES``),
        or after its display's other kinds, the one every edge of that kind, place and display shares, as a saved
        record's (``from_record``): a refresh of 360 files made one for each edge its readers recorded, 260,000 of a
        few dozen types (card d8e1a081e014). ``graph.json`` saves the place on each edge, so every loader and model reads
        it through here."""
        order = NODE_TYPE_TABLES.order_of(kind)
        if order is None:
            order = _DIRECT_KIND_ORDER if display == "direct" else _RELATIONSHIP_KIND_ORDER
        return _shared_type(kind, order, display)

    @classmethod
    def from_record(cls, record: EdgeRecord) -> EdgeType:
        """The type of the kind, place and display a saved edge record names, the one every record naming them shares:
        a restore of this repository's graph reads 400,000 edges of a few dozen types, and made a type for each (card
        2f5349326f11)."""
        return _shared_type(str(record["kind"]), int(record.get("order") or 0), str(record.get("display") or "direct"))


# The type of each kind, place and display an edge is recorded with, or a saved edge record names, made once: no edge
# changes the type it holds.
_TYPES_RECORDED: dict[tuple[str, int, str], EdgeType] = {}


def _shared_type(kind: str, order: int, display: str) -> EdgeType:
    """The one type of kind, order and display every edge holding them shares, made the first time it is asked."""
    written = (kind, order, display)
    edge_type = _TYPES_RECORDED.get(written)
    if edge_type is None:
        edge_type = _TYPES_RECORDED[written] = EdgeType(kind, order, display)
    return edge_type


class FactsKeptThroughEdge(TypeError):
    """A fact was put straight on the facts of an edge that keeps none, which every such edge shares
    (``Edge.facts``): an edge takes its first facts through ``keep_facts``."""

    def __init__(self, name: str) -> None:
        super().__init__(f"An edge that keeps no facts takes {name!r} through keep_facts, not on the facts it shares.")
        self.name = name


class _NoFacts(dict):
    """The facts of an edge that keeps none, one empty mapping every such edge shares: nearly all of a graph's 450,000
    edges keep no fact, and an empty dictionary of each one's own held 29 MB (card aef258b862b9). Read as any edge's
    facts; taking a fact off it takes nothing; putting one on refuses, since it would land on every such edge."""

    def __setitem__(self, name: str, values: list[str]) -> None:
        raise FactsKeptThroughEdge(name)

    def setdefault(self, name: str, values: list[str] | None = None) -> list[str]:
        raise FactsKeptThroughEdge(name)

    def update(self, *facts: object, **named: object) -> None:
        if any(facts) or named:
            raise FactsKeptThroughEdge(", ".join(named) or "facts")


_NO_FACTS = _NoFacts()


class Edge(Generic[End]):
    """One edge: the EdgeType of its kind, which says where its group sits and how its nodes show, the two ends it
    joins, and the facts it keeps about the relationship, which a rule reads as it reads a node's. On a graph the ends
    are nodes; a saved graph keeps the same edge with the ids of its nodes (``saved``), which a restore turns back into
    nodes.

    Its fields are fixed (``__slots__``), with no dictionary of its own: a graph holds 450,000 edges, and a dictionary
    of fields for each held about 35 MB beside the edges themselves (card aef258b862b9). ``place`` is its place among
    its kind's edges in the index that holds it (*EdgesOfKind*); no edge is held anywhere else."""

    __slots__ = ("type", "parent", "child", "_facts", "place")

    def __init__(self, type: EdgeType, parent: End, child: End, facts: EdgeFacts | None = None) -> None:
        self.type = type
        self.parent = parent
        self.child = child
        self._facts: EdgeFacts | None = None
        self.place = 0
        if facts:
            self.keep_facts(facts)

    @property
    def facts(self) -> EdgeFacts:
        """What the edge keeps about the relationship, by name; the one empty mapping every edge keeping none shares."""
        facts = self._facts
        return _NO_FACTS if facts is None else facts

    @classmethod
    def from_record(cls, record: EdgeRecord) -> Edge[str]:
        """The edge a saved record keeps, its ends by their ids, of the type every record of the same kind, place and
        display shares (``EdgeType.from_record``)."""
        return Edge(EdgeType.from_record(record), str(record["parent"]), str(record["child"]), record.get("facts"))

    def compared_as(self) -> tuple:
        """What tells the edge apart when a refresh compares edges: its ends by their identities, its kind and its facts.
        An edge between nodes a refresh read again under the same identities, with the same facts, is the edge it was
        (card 2f5349326f11). The facts are a tuple of each name with its values, since nearly every edge holds none and
        writing each edge's facts as text took seconds on a large graph (card 60058fc5eccd); a fact holding a value no
        tuple can hold is compared as its text."""
        return (self.parent.node_id, self.type.kind, self.child.node_id, self.facts_compared)

    @property
    def facts_compared(self) -> tuple:
        """What tells the edge's facts apart from another's: each name, in order, with its values; empty for none."""
        return _facts_key(self.facts) if self.facts else ()

    def keep_facts(self, facts: EdgeFacts) -> None:
        """Add each value of facts to the fact of its name, once and in the order they come: one class reaching another
        in two ways keeps both. A value is looked for among those kept by a set, not along the list, since a fact can
        hold thousands of values, such as every line one class names another on (card 60058fc5eccd)."""
        if not facts:
            return
        if self._facts is None:
            self._facts = {}
        for name, values in facts.items():
            kept = self._facts.get(name)
            if kept is None:
                self._facts[name] = list(dict.fromkeys(values))
                continue
            held = set(kept)
            for value in dict.fromkeys(values):
                if value not in held:
                    held.add(value)
                    kept.append(value)

    @property
    def named_on(self) -> list[int]:
        """The lines of its parent's file that name its child, in order; none when the edge keeps no such lines."""
        return sorted({int(line) for line in self.facts.get(NAMED_ON_FACT, [])})

    @property
    @data_field
    def kind(self) -> str:
        return self.type.kind

    @property
    @data_field
    def display(self) -> Display:
        return self.type.display

    @property
    @data_field(key="parent")
    def parent_id(self) -> str:
        """The id of the node it leaves: what a view is sent, and what a saved graph keeps, for the edge's parent."""
        return self.parent if isinstance(self.parent, str) else self.parent.node_id

    @property
    @data_field(key="child")
    def child_id(self) -> str:
        """The id of the node it reaches."""
        return self.child if isinstance(self.child, str) else self.child.node_id

    _facts_data = attribute_data("facts", EdgeFacts)

    @property
    def saved(self) -> Edge[str]:
        """This edge of a graph as a saved graph keeps it, by the ids of its nodes."""
        return Edge(self.type, self.parent.node_id, self.child.node_id, self.facts)

    @property
    def key(self) -> tuple[str, str, str]:
        """What tells this saved edge apart from another of the practice's: its kind and the ids of its ends."""
        return (self.type.kind, self.parent, self.child)

    @property
    def record(self) -> EdgeRecord:
        """This saved edge as ``graph.json`` writes it; an edge that keeps no fact writes none."""
        written: EdgeRecord = {"parent": self.parent, "child": self.child, "kind": self.type.kind, "order": self.type.order, "display": self.type.display}
        if self.facts:
            written["facts"] = {name: list(values) for name, values in self.facts.items()}
        return written


# The most edge changes a refresh's log holds; past it every edge is compared, as a whole read changes them all.
_LOGGED_AT_MOST = 1_000_000
# The displays of the edges that place a node in its tree, and so give it its path (``placing_edge``).
_PLACING = ("direct", "grouped")
# The changes a log of edges holds: an edge that came, as recorded or with new facts, and one that went.
CAME = "came"
WENT = "went"


def _facts_key(facts: dict) -> tuple:
    """facts as a value that compares equal only to the same facts: each name, in order, with its values."""
    try:
        key = tuple(sorted((name, tuple(values)) for name, values in facts.items()))
        hash(key)
        return key
    except TypeError:
        return (json.dumps(facts, sort_keys=True, default=str),)


class EdgeIndex:
    """The edges one practice holds, by kind, with the EdgeType of each kind, and the indexes a build reads them by:
    the edges of each kind leaving each parent, and those reaching each child, which together keep an edge from being
    recorded twice, and the parent a direct edge hangs each child under. Every change to the edges goes through here, so the
    indexes change with them, and each change is counted through changed, the count of changes to what the graph
    holds. A change to a direct edge also calls placed, since a direct edge places a node in its tree and so gives it
    its path: with the child a new edge places, or with none when an edge dropped or moved may have changed any node's
    place; and moved_among_siblings with each node whose parent stays but whose place among its siblings changed, as
    the siblings after one let go of, whose path changes only when it is named by its place. A practice's part of the
    graph makes one and keeps it (``in_graph.edge_index``)."""

    def __init__(self, changed: Callable[[], None], placed: Callable[[Node | None], None], moved_among_siblings: Callable[[Node], None]) -> None:
        self._changed = changed
        self._placed = placed
        self._moved_among_siblings = moved_among_siblings
        self._edges: dict[str, EdgesOfKind] = {}
        self.types: dict[str, EdgeType] = {}
        self._from_parent: dict[str, dict[int, list[Edge]]] = {}
        # The edges of every kind reaching each child, so an edit finds a node's edges without reading every edge.
        self._to_child: dict[int, list[Edge]] = {}
        self._direct_edges: dict[int, Edge[Node]] | None = None
        # Each node whose leaving edges came, went or moved, for each reader that keeps what it read of them: the
        # explorer tree places again only those nodes, and a part of the compared facts reads only their calls again.
        self.parents_touched = NodesTouched()
        # Each edge that came or went, or whose facts changed, while a refresh is checked (``keep_log``), as the change,
        # the edge's key and the edge, in the order they came; none when no log is kept or it ran past its cap.
        self._log: list[tuple[str, tuple, Edge]] | None = None
        self._logging = False

    def of(self, kind: str | None = None) -> list[Edge]:
        """Every edge held, or only those of kind, in the order they were recorded."""
        if kind is not None:
            return self._edges[kind].in_order() if kind in self._edges else []
        return [edge for group in self._edges.values() for edge in group.in_order()]

    @property
    def kinds(self) -> list[str]:
        """Each kind of edge held, in the order their first edges were recorded."""
        return list(self._edges)

    def holds_edge(self, edge: Edge) -> bool:
        """Whether edge itself, not another between the same nodes, is held: one dropped since a caller kept it is not."""
        return any(held is edge for held in self._from_parent.get(edge.kind, {}).get(id(edge.parent), []))

    def offer(self, edge_type: EdgeType) -> None:
        """Offer a kind of edge in the explorer's filter, before any edge of it is recorded."""
        self.types[edge_type.kind] = edge_type

    def record(self, edge_type: EdgeType, parent: Node, child: Node, facts: EdgeFacts | None = None) -> bool:
        """Record an edge of edge_type from parent to child, once, keeping facts on it; whether it was new. An edge
        recorded again keeps the facts given now beside those it kept. The first edge of a kind sets where its kind
        sits."""
        added = self._added(edge_type, parent, child, facts)
        if added is None:
            return False
        self._changed()
        if added and edge_type.display in _PLACING:
            self._placed(child)
        return added

    def record_all(self, edges: Iterable[tuple[EdgeType, Node, Node, EdgeFacts | None]]) -> None:
        """Record each of edges, its type, parent, child and facts, as ``record`` does, counting one change for them all
        and forgetting every node's path once, not once an edge: a restore of this repository's saved graph records
        396 000 edges, and counting each, and forgetting the paths under each child it placed, took 2 s of the cdd
        server's start (#207)."""
        changed = placed = False
        for edge_type, parent, child, facts in edges:
            added = self._added(edge_type, parent, child, facts)
            if added is not None:
                changed = True
                placed = placed or (added and edge_type.display in _PLACING)
        if changed:
            self._changed()
        if placed:
            self._placed(None)

    def restored_all(self, edges: list[tuple[EdgeType, Node, Node, EdgeFacts | None]]) -> None:
        """Record each of edges a saved graph keeps, as ``record_all`` does, without looking for one held between its
        ends first: a save lists each edge its parent's practice holds once (``SavedFiles.kept_edges``), a restore
        records it on that practice again, and saved graphs are never merged, as git ignores them, so a restore of this
        repository found none of its 421,000 edges held, and looking cost about 0.4 s of every restore (card
        bdf717056bba)."""
        if not edges:
            return
        for edge_type, parent, child, facts in edges:
            self._held_new(edge_type, parent, child, facts)
        self._changed()
        if any(edge_type.display in _PLACING for edge_type, _parent, _child, _facts in edges):
            self._placed(None)

    def _added(self, edge_type: EdgeType, parent: Node, child: Node, facts: EdgeFacts | None) -> bool | None:
        """Hold an edge of edge_type from parent to child in every index, or keep facts on the one held: true for a new
        edge, false for facts kept on one held, none when nothing changed."""
        held = self._held_between(edge_type.kind, parent, child)
        if held is not None:
            if not facts:
                return None
            self._logged(WENT, held)
            held.keep_facts(facts)
            self._logged(CAME, held)
            self._touch(held)
            return False
        self._held_new(edge_type, parent, child, facts)
        return True

    def _held_new(self, edge_type: EdgeType, parent: Node, child: Node, facts: EdgeFacts | None) -> None:
        """Hold a new edge of edge_type from parent to child, keeping facts, in every index."""
        kind = edge_type.kind
        parent_id, child_id = id(parent), id(child)
        if kind not in self.types:
            self.types[kind] = edge_type
        edge = Edge(edge_type, parent, child, facts)
        # Each index looked up once and set only when missing: a restore records 400,000 edges here (card 2f5349326f11).
        of_kind = self._edges.get(kind)
        if of_kind is None:
            of_kind = self._edges[kind] = EdgesOfKind()
        of_kind.append(edge)
        leaving = self._from_parent.get(kind)
        if leaving is None:
            leaving = self._from_parent[kind] = {}
        from_parent = leaving.get(parent_id)
        if from_parent is None:
            leaving[parent_id] = [edge]
        else:
            from_parent.append(edge)
        to_child = self._to_child.get(child_id)
        if to_child is None:
            self._to_child[child_id] = [edge]
        else:
            to_child.append(edge)
        if self.parents_touched.is_followed:
            self._touch(edge)
        if self._log is not None:
            self._logged(CAME, edge)
        if edge_type.display == "direct" and self._direct_edges is not None and child_id not in self._direct_edges:
            self._direct_edges[child_id] = edge

    def _held_between(self, kind: str, parent: Node, child: Node) -> Edge | None:
        """The edge of kind this index holds from parent to child; none when it holds none. Looked for along the shorter
        of parent's edges of kind and the edges reaching child, which the index keeps anyway: a set of every edge's two
        ends beside them held 75 MB of main's graph, more than the edges themselves (card aef258b862b9)."""
        leaving = self._from_parent.get(kind, {}).get(id(parent))
        reaching = self._to_child.get(id(child)) if leaving else None
        if not reaching:
            return None
        if len(leaving) <= len(reaching):
            return next((edge for edge in leaving if edge.child is child), None)
        return next((edge for edge in reaching if edge.parent is parent and edge.type.kind == kind), None)

    def keep_log(self) -> None:
        """Start a log of each edge that comes or goes, or whose facts change, which a refresh's rule reach takes once
        the refresh has read its files: keying every edge before and after a refresh to compare them took 2 s of a
        one-file refresh on this repository (card 2f5349326f11). A log started again forgets what it held."""
        self._log = []
        self._logging = True

    def take_log(self) -> list[tuple[str, tuple, Edge]] | None:
        """The log kept since ``keep_log``, ending it; none when no log was kept, or the edges changed past what a log
        holds, as when every edge went, so every edge is to be compared."""
        log = self._log if self._logging else None
        self._log = None
        self._logging = False
        return log

    def logged_so_far(self) -> list[tuple[str, tuple, Edge]] | None:
        """The log kept since ``keep_log``, as ``take_log`` answers it, still kept: a reading asks what its refresh
        changed so far before the refresh is checked."""
        return self._log if self._logging else None

    def _logged(self, change: str, edge: Edge) -> None:
        log = self._log
        if log is None:
            return
        log.append((change, edge.compared_as(), edge))
        if len(log) > _LOGGED_AT_MOST:
            self._log = None

    def _touch(self, edge: Edge) -> None:
        """Note that edge's parent changed its leaving edges, and for a gathered edge the node above it too, whose part's
        gathered members the tree places under that part rather than under itself."""
        if not self.parents_touched.is_followed:
            return
        self.parents_touched.note(edge.parent)
        if edge.display == GATHERED:
            above = self.direct_parent(edge.parent)
            if above is not None:
                self.parents_touched.note(above)

    def drop(self, dropped: Callable[[Edge], bool]) -> list[Edge]:
        """Drop each edge that dropped says to, reading every edge to ask it; answer the edges dropped. An edit that
        drops the edges of nodes it holds drops them by node (``drop_touching``), reading no other edge."""
        self._changed()
        removed = [edge for edge in self.of() if dropped(edge)]
        self._taken_out(removed)
        return removed

    def drop_touching_where(self, ids: set[int], dropped: Callable[[Edge], bool]) -> list[Edge]:
        """Drop each edge leaving or reaching a node whose ``id`` is among ids that dropped says to, found by node,
        reading no other edge; answer the edges dropped, asked and dropped in the order they
        were recorded, as ``drop`` asks them. A refresh forgets the nodes of the files it reads again so: asking every
        edge of the graph whether it touches one took a tenth of a second of a one-file check on this repository (card
        2f5349326f11)."""
        return self.drop_edges([edge for edge in self._recorded_order(self._touching(ids)) if dropped(edge)])

    def drop_touching(self, nodes: Iterable[Node]) -> list[Edge]:
        """Drop every edge leaving or reaching one of nodes, found by node, reading no other edge (#203); answer the
        edges dropped, in the order they were recorded."""
        return self.drop_edges(self._recorded_order(self._touching({id(node) for node in nodes})))

    def _touching(self, ids: set[int]) -> list[Edge]:
        """Each edge leaving or reaching a node whose ``id`` is among ids, once."""
        found = {id(edge): edge for key in ids for edge in self._to_child.get(key, [])}
        for by_parent in self._from_parent.values():
            for key in ids:
                found.update((id(edge), edge) for edge in by_parent.get(key, []))
        return list(found.values())

    def _recorded_order(self, edges: list[Edge]) -> list[Edge]:
        """Edges, each one held here, in the order they were recorded: by its kind's place among the kinds, then by its
        own among its kind's edges."""
        kinds = {kind: place for place, kind in enumerate(self._edges)}
        return sorted(edges, key=lambda edge: (kinds[edge.kind], edge.place))

    def drop_edges(self, edges: list[Edge]) -> list[Edge]:
        """Drop edges, each one this index holds, as a caller found them by their nodes (``from_parent``, ``leaving``),
        reading no other edge; answer them."""
        self._changed()
        self._taken_out(edges)
        return edges

    def _taken_out(self, removed: list[Edge]) -> None:
        """Take removed out of every index, each child that lost its direct edge given its next one, and the places of
        the nodes it changed forgotten: each child of a direct edge, and its siblings of that kind after it, whose
        place among them it changed."""
        moved_places = self._unindexed(removed)
        direct_children = {id(edge.child): edge.child for edge in removed if edge.display == "direct"}
        for child in direct_children.values():
            self._direct_edge_found_again(child)
        placed = {**direct_children, **{id(edge.child): edge.child for edge in removed if edge.display in _PLACING}}
        moved_places.update(placed)
        for key, node in moved_places.items():
            if key in placed:
                self._placed(node)
            else:
                self._moved_among_siblings(node)

    def _unindexed(self, removed: list[Edge]) -> dict[int, Node]:
        """Take removed out of their kinds' lists, the parents' and the children's edges; the nodes whose
        place that changed, by ``id``, in order: for a direct edge its child and the siblings of its kind after it. Each
        parent's edges of a kind, and each child's edges, are looked through once for all of removed: taking them out
        one at a time looked through them once for each, and a refresh dropping the 10,000 parts of one node
        held the server thread taking it for 3.6 s, which every other call of the cdd server waited behind (#215, #216)."""
        leaving: dict[tuple[str, int], set[int]] = {}
        reaching: dict[int, set[int]] = {}
        for edge in removed:
            self._edges[edge.kind].take_out(edge)
            self._touch(edge)
            self._logged(WENT, edge)
            leaving.setdefault((edge.kind, id(edge.parent)), set()).add(id(edge))
            reaching.setdefault(id(edge.child), set()).add(id(edge))
        for child_key, gone in reaching.items():
            self._to_child[child_key] = [held for held in self._to_child.get(child_key, []) if id(held) not in gone]
        return self._left_by_parents(leaving)

    def _left_by_parents(self, leaving: dict[tuple[str, int], set[int]]) -> dict[int, Node]:
        """Take the edges whose ``id`` leaving names out of each parent's edges of their kind, which leaving keys by the
        kind and the parent's ``id``; the nodes whose place that changed, by ``id``, in order: for a direct kind each
        child of the parent's edges from the first taken out on, the children taken out among them."""
        moved: dict[int, Node] = {}
        for (kind, parent_key), gone in leaving.items():
            siblings = self._from_parent[kind].get(parent_key, [])
            first = next((at for at, held in enumerate(siblings) if id(held) in gone), len(siblings))
            if first < len(siblings) and siblings[first].display == "direct":
                moved.update((id(held.child), held.child) for held in siblings[first:])
            siblings[:] = [held for held in siblings if id(held) not in gone]
            if not siblings:
                self._from_parent[kind].pop(parent_key, None)
        return moved

    def _direct_edge_found_again(self, child: Node) -> None:
        """Give child its first direct edge again, among those still reaching it, once one of its direct edges changed:
        the first by its kind's place among the kinds, then by its place among its kind's edges."""
        if self._direct_edges is None:
            return
        reaching = [edge for edge in self._to_child.get(id(child), []) if edge.display == "direct"]
        if not reaching:
            self._direct_edges.pop(id(child), None)
            return
        self._direct_edges[id(child)] = self._recorded_order(reaching)[0]

    def take_facts_off(self, edge: Edge, names: Iterable[str]) -> None:
        """Take the facts of names off edge, which keeps its place and its other facts, noted as any change of an edge is:
        a reader that keeps what edges say (``parents_touched``), and a refresh's log, see it."""
        self._logged(WENT, edge)
        for name in names:
            edge.facts.pop(name, None)
        self._logged(CAME, edge)
        self._touch(edge)
        self._changed()

    def lead_all(self, leads: list[tuple[Edge, Node]]) -> list[Edge]:
        """Lead each edge of leads, which this index holds, to its child instead, in its place among its kind's edges and
        its parent's, with its facts; answer the edges that lead there, in the order of leads. A refresh leads each edge
        into a node it read again to the node read under the same identity (``PracticeLoading.carry_edges``), so the
        edges a parent holds keep their order, which a rule that follows the first of them reads. When parent already
        holds an edge of its kind to child, edge is dropped and its facts are kept beside that one's."""
        led_all: list[Edge] = []
        for edge, child in leads:
            kind, parent = edge.kind, edge.parent
            if self._held_between(kind, parent, child) is not None:
                self.drop_edges([edge])
                self.record(edge.type, parent, child, edge.facts or None)
                led_all.append(self._held_between(kind, parent, child))
                continue
            led_all.append(self._led(edge, child))
        if leads:
            self._changed()
        return led_all

    def _led(self, edge: Edge, child: Node) -> Edge:
        """Lead edge to child in its place."""
        kind, parent = edge.kind, edge.parent
        led = Edge(edge.type, parent, child, edge.facts)
        self._touch(edge)
        self._logged(WENT, edge)
        self._edges[kind].put_in_place_of(edge, led)
        siblings = self._from_parent[kind][id(parent)]
        siblings[next(index for index, held in enumerate(siblings) if held is edge)] = led
        reaching = [held for held in self._to_child.get(id(edge.child), []) if held is not edge]
        if reaching:
            self._to_child[id(edge.child)] = reaching
        else:
            self._to_child.pop(id(edge.child), None)
        self._to_child.setdefault(id(child), []).append(led)
        self._touch(led)
        self._logged(CAME, led)
        if led.display == "direct":
            self._direct_edge_found_again(edge.child)
            if self._direct_edges is not None:
                self._direct_edges.setdefault(id(child), led)
            self._placed(child)
        elif led.display in _PLACING:
            self._placed(child)
        return led

    def move_before(self, kind: str, child: Node, other: Node) -> bool:
        """Move the edge of kind leading to child to just before the edge of kind leading to other, under other's
        parent, keeping its facts, as a node moved before another in its file is read; whether either edge was there."""
        moved, before = self._first_of_kind_to(kind, child), self._first_of_kind_to(kind, other)
        if moved is None or before is None or moved is before:
            return False
        self._moved(moved, before.parent, lambda edges, edge: edges.insert_before(edge, before), lambda siblings: siblings.index(before))
        return True

    def move_last_under(self, kind: str, child: Node, parent: Node) -> bool:
        """Move the edge of kind leading to child to just after the last edge of kind leaving parent, under parent,
        keeping its facts, as a node moved after every sibling its edge kind holds is read; whether child's edge was
        there."""
        moved = self._first_of_kind_to(kind, child)
        if moved is None:
            return False
        last = next((edge for edge in reversed(self._from_parent[kind].get(id(parent), [])) if edge is not moved), None)
        self._moved(moved, parent, lambda edges, edge: edges.append(edge) if last is None else edges.insert_after(edge, last), len)
        return True

    def _moved(self, moved: Edge, parent: Node, put_in_kind: Callable[[EdgesOfKind, Edge], None], at_under_parent: Callable[[list[Edge]], int]) -> None:
        """Put a new edge from parent to moved's child, keeping moved's facts, in moved's place: where put_in_kind puts it
        among the edges of its kind and at at_under_parent among parent's, once moved is taken out of both; the places of the
        two parents' children forgotten."""
        kind, child = moved.kind, moved.child
        edge = Edge(moved.type, parent, child, moved.facts)
        changed = list(self._unindexed([moved]).values())
        put_in_kind(self._edges[kind], edge)
        siblings = self._from_parent[kind].setdefault(id(parent), [])
        siblings.insert(at_under_parent(siblings), edge)
        self._to_child.setdefault(id(child), []).append(edge)
        self._touch(edge)
        self._logged(CAME, edge)
        if edge.display == "direct":
            self._direct_edge_found_again(child)
            for node in {id(node): node for node in [*changed, *(held.child for held in siblings)]}.values():
                if node is child:
                    self._placed(node)
                else:
                    self._moved_among_siblings(node)
        elif edge.display in _PLACING:
            self._placed(child)
        self._changed()

    def _first_of_kind_to(self, kind: str, child: Node) -> Edge | None:
        """The first edge of kind reaching child, by its place among its kind's edges."""
        reaching = [edge for edge in self._to_child.get(id(child), []) if edge.kind == kind]
        return min(reaching, key=lambda edge: edge.place, default=None)

    def reaching(self, child: Node) -> list[Edge]:
        """The edges of every kind reaching child, in the order they were recorded."""
        return list(self._to_child.get(id(child), []))

    def from_parent(self, kind: str, parent: Node) -> list[Edge]:
        """The edges of kind leaving parent, in the order they were recorded."""
        return list(self._from_parent.get(kind, {}).get(id(parent), []))

    def leaving_by_kind(self, parent: Node) -> dict[str, list[Edge]]:
        """The edges leaving parent by kind, each kind's in the order they were recorded, only the kinds that have one:
        what a node's place in the explorer tree reads once, rather than asking kind by kind (card 60058fc5eccd)."""
        key = id(parent)
        return {kind: edges for kind, by_parent in self._from_parent.items() if (edges := by_parent.get(key))}

    def leaving(self, parent: Node) -> list[Edge]:
        """The edges of every kind leaving parent, each kind's in the order they were recorded."""
        return [edge for by_parent in self._from_parent.values() for edge in by_parent.get(id(parent), [])]

    def direct_children(self, parent: Node) -> list[Node]:
        """The nodes the direct edges leaving parent hang under it, of every kind, in the order each kind was recorded."""
        return [
            edge.child
            for kind, by_parent in self._from_parent.items()
            if self.types[kind].display == "direct"
            for edge in by_parent.get(id(parent), [])
        ]

    def placed_children(self, parent: Node) -> list[Node]:
        """The nodes an edge leaving parent may place under it, and so give their paths (``placing_edge``): those its
        direct edges hang, and those of its own practice its grouped edges hold, as a class's properties."""
        return [edge.child for edge in self.leaving(parent) if edge.display == "direct" or (edge.display == "grouped" and edge.child.practice is parent.practice)]

    def direct_parent(self, child: Node) -> Node | None:
        """The node the first direct edge to child hangs it under; none when no direct edge leads to it."""
        edge = self.direct_edge(child)
        return edge.parent if edge is not None else None

    def belongs_to(self, child: Node) -> Node | None:
        """The node child belongs to: the node its first direct edge hangs it under, else the node of its own file that
        the first edge reaching it, of a kind the explorer offers, leads from, as an operation's hasParameter leads to its
        parameter; none when neither does. Read from the edges alone, so it is the same whether the explorer tree is
        placed or not."""
        direct = self.direct_parent(child)
        if direct is not None:
            return direct
        file = child.source.file if child.source is not None else None
        for edge in self.reaching(child):
            parent = edge.parent
            if edge.type.is_offered and parent.source is not None and parent.source.file == file:
                return parent
        return None

    def direct_edge(self, child: Node) -> Edge[Node] | None:
        """The first direct edge to child, which hangs it under its parent and says by its kind which of the parent's
        children it is among; none when no direct edge leads to it."""
        if self._direct_edges is None:
            self._direct_edges = {}
            for edge in self.of():
                if edge.display == "direct":
                    self._direct_edges.setdefault(id(edge.child), edge)
        return self._direct_edges.get(id(child))

    def placing_edge(self, child: Node) -> Edge[Node] | None:
        """The edge that places child in its tree, and so gives it its path: its first direct edge, else the first
        grouped edge reaching it, as a class's properties edge hangs a property under its class in a group of their
        own; none when neither does, and none by a grouped edge from another practice's node, such as a class an
        example demonstrates. A property placed by no edge had its bare name for its path, the same for every
        class that had one, so no tool found it under its class (card 19075971dc24)."""
        direct = self.direct_edge(child)
        if direct is not None:
            return direct
        return next((edge for edge in self._to_child.get(id(child), []) if edge.display == "grouped" and edge.parent.practice is child.practice), None)

    def clear(self) -> None:
        """Forget every edge and every kind offered."""
        self.types = {}
        self._edges = {}
        self._from_parent = {}
        self._to_child = {}
        self._direct_edges = None
        # Every node's edges went, so the explorer tree is placed whole again, and a refresh compares every edge.
        self.parents_touched.forget()
        self._log = None
        self._placed(None)

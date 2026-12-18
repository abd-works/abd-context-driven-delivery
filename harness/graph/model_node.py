"""A model object that is its graph node.

Callers keep appending to the same lists. Appending records the edge.
Pass a graph the same way you pass another model.
"""

from __future__ import annotations

import inspect
from abc import ABCMeta
from contextlib import contextmanager
from typing import TYPE_CHECKING, Callable, ClassVar, Iterable, Iterator, Optional

from harness.graph.edge import Display, EdgeType
from harness.graph.graph import Graph, Node, Source
from harness.graph.saved_graph import NodeIdentity
from harness.graph.location import Location
from harness.graph.node_add import NodeAddRefused

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance

# The file a new model object names until a loader tells it which file it came from.
NO_SOURCE_FILE = "."


class _RecordedList(list):
    """A list on a model object whose every change records or drops the owner's edge of one kind to the item."""

    def __init__(self, owner: "ModelNode", kind: str) -> None:
        super().__init__()
        self.owner = owner
        self.kind = kind
        # The identity and the name of each object held, gathered when first asked after a change (``holds``, ``names``).
        self._identities: set[int] | None = None
        self._names: frozenset[str] | None = None
        owner._keeps_list(self)

    def holds(self, item: object) -> bool:
        """Whether this list holds item itself, not an object equal to it. The identities of what it holds are gathered
        once after each change, so asking it of every item of a long list reads the list once, not once for each."""
        if self._identities is None:
            self._identities = {id(held) for held in self}
        return id(item) in self._identities

    def names(self) -> frozenset[str]:
        """The name of each object it holds, gathered once after each change, as ``holds`` gathers their identities."""
        if self._names is None:
            self._names = frozenset(held.name for held in self)
        return self._names

    def __getstate__(self) -> dict:
        """What a copy of the list keeps: everything but the identities, which name objects of this process only."""
        return {**self.__dict__, "_identities": None}

    def _changed(self) -> None:
        """Forget the identities and names gathered of what it held, since it holds other objects now."""
        self._identities = None
        self._names = None

    def append(self, held: ModelNode) -> None:
        list.append(self, held)
        self._changed()
        self._record(held)

    def extend(self, incoming: Iterable[ModelNode]) -> None:
        for held in incoming:
            self.append(held)

    def insert(self, index: int, held: ModelNode) -> None:
        list.insert(self, index, held)
        self._changed()
        self._record(held)

    def pop(self, index: int = -1) -> ModelNode:
        held = list.pop(self, index)
        self._changed()
        self._drop(held)
        return held

    def remove(self, held: ModelNode) -> None:
        list.remove(self, held)
        self._changed()

    def __iadd__(self, incoming: Iterable[ModelNode]) -> "_RecordedList":
        list.__iadd__(self, incoming)
        self._changed()
        return self

    def clear(self) -> None:
        list.clear(self)
        self._changed()

    def __delitem__(self, index: int | slice) -> None:
        list.__delitem__(self, index)
        self._changed()

    def __setitem__(self, index: int | slice, held: ModelNode | Iterable[ModelNode]) -> None:
        if isinstance(index, slice):
            self.refill(list(held))
            return
        list.__setitem__(self, index, held)
        self._changed()
        self._record(held)

    def refill(self, incoming: Iterable[ModelNode]) -> None:
        """Hold exactly incoming from now on, dropping the edge to each object held before."""
        for held in list(self):
            self._drop(held)
        self.clear()
        for held in incoming:
            self.append(held)

    def _record(self, held: ModelNode) -> None:
        raise NotImplementedError

    def _drop(self, held: ModelNode) -> None:
        """Drop the owner's edge of this list's kind to held, and the belongsTo edge back from held."""
        owner = self.owner
        if not isinstance(held, ModelNode) or owner.practice is None:
            return
        index = owner.practice.reading.in_graph.edge_index
        index.drop_edges([edge for edge in index.from_parent(self.kind, owner) if edge.child is held] + [edge for edge in index.from_parent("belongsTo", held) if edge.child is owner])


class ChildMade:
    """A child a kind's own add made, not yet held, handed to the base with the list of its owner that holds its kind
    (``ModelChildren.made``): the base puts it at the place the add was given and has the owner save it once
    (``DeclaredTools.placed_add``), so no kind's add takes a place of its own."""

    def __init__(self, children: "ModelChildren", child: "ModelNode") -> None:
        self.children = children
        self.child = child

    def put(self, before: str) -> "ModelNode":
        """Hold the child just before the part of its list at the path before, or last when before is empty
        (``ModelChildren.put``); answer the child."""
        self.children.put(self.child, before)
        return self.child


class ModelChildren(_RecordedList):
    """The list of the parts an owner is made of. Appending a part makes the owner its parent and records the edge."""

    def _record(self, child: ModelNode) -> None:
        self.owner.attach(child, self.kind)

    def made(self, child: ModelNode) -> ChildMade:
        """child, a part a kind's add just made for this list, handed to the base to put in place and save (*ChildMade*)."""
        return ChildMade(self, child)

    def put(self, child: ModelNode, before: str = "") -> None:
        """Hold child, a part just added, just before the part of this list at the path before, or last when before is
        empty, as a node tool's add of a child at a place puts it, in one edit (``new_<type>``'s before). A before no
        part of this list is at is refused before child is held (*NodeAddRefused*), naming the paths it holds."""
        if not before:
            self.append(child)
            return
        place = next((at for at, part in enumerate(self) if part.read_path == before), None)
        if place is None:
            held = ", ".join(part.read_path for part in self) or "none"
            raise NodeAddRefused(self.owner, child.semantic_type(), child.name, f"it holds no {child.semantic_type().lower()} at {before!r} to go before; it holds {held}")
        self.insert(place, child)

    def reconcile(self, sources: Iterable[ModelNode], load: Callable[[ModelNode], ModelNode]) -> None:
        """Become sources, in their order, keeping the children already held: each source is translated into the child
        at the same place in the list, never the one of the same name. A source no child matches is loaded as a new child, and a child no source matches is dropped. Keeping the
        matched child keeps what only this format knows about it, such as a card's position on a diagram."""
        consumed: set[int] = set()
        reconciled = []
        for place, source in enumerate(sources):
            match = self._match(source, place, consumed)
            if match is None:
                match = load(source)
            else:
                consumed.add(id(match))
            match.translate_from(source)
            reconciled.append(match)
        self.refill(reconciled)

    def _match(self, source: ModelNode, place: int, consumed: set[int]) -> ModelNode | None:
        """The child at place in this list, source's place among the sources; none when no child is there or it is
        already matched."""
        at = self[place] if place < len(self) else None
        return at if at is not None and id(at) not in consumed else None


class ModelReferences(_RecordedList):
    """The list of model objects an owner refers to without owning them, such as the stories an increment delivers,
    which stay under their own epic. Appending records an edge of the list's display, a relationship unless the list
    names another, such as the members a class's concept gathers (``GATHERED``); the object keeps its parent."""

    def __init__(self, owner: "ModelNode", kind: str, display: Display = "relationship") -> None:
        self.display = display
        super().__init__(owner, kind)

    def _record(self, target: ModelNode) -> None:
        """Record an edge of this list's kind and display to target when the owner and target are on one graph; an
        owner that joins another graph records it there."""
        owner = self.owner
        if not isinstance(target, ModelNode) or target is owner or owner.practice is None or target.practice is None:
            return
        if target.graph is owner.graph:
            owner.graph.edges.record(EdgeType.from_kind(self.kind, self.display), owner, target)

    def record_all(self) -> None:
        """Record the edge to every object held that is on the owner's graph, as on a graph the owner has just moved
        to, or once a reader has added the owner and the objects it refers to as nodes."""
        for target in self:
            self._record(target)


class ModelWithoutPractice(TypeError):
    """A model object class no practice registered, so the graph cannot tell which practice graph it belongs to."""

    def __init__(self, model_class: type) -> None:
        super().__init__(f"{model_class.__name__} names no practice: its practice's module sets itself as the practice_class of it or a base class.")
        self.model_class = model_class


class ModelDetached(LookupError):
    """A model object no practice holds was asked for its graph. A parser's objects belong to no graph until the
    practice it reads for adopts them, so nothing builds a graph of its own for them."""

    def __init__(self, model: "ModelNode") -> None:
        super().__init__(f"{type(model).__name__} {model.name!r} belongs to no graph: no practice has adopted it")
        self.model = model


class _SyncedOnceBuilt(ABCMeta):
    """Makes a model object ready once its whole constructor has run, the subclass's included, and then records the
    schema edges its fields name: an assignment made while it is still being built rebuilds none of them. It derives
    from *ABCMeta* so a model class may also be abstract."""

    def __call__(cls, *args: object, **kwargs: object) -> ModelNode:
        model = super().__call__(*args, **kwargs)
        model._finish_building()
        return model

    @property
    def __signature__(cls) -> inspect.Signature:
        """The parameters the class's own constructor takes, which a caller that inspects the class reads: making a
        model goes through this metaclass, whose call takes anything, so without this a caller that hands a model the
        settings its constructor names, as a practice's formats do, would see none of them."""
        declared = inspect.signature(cls.__init__)
        return declared.replace(parameters=list(declared.parameters.values())[1:])


class ModelNode(Node, metaclass=_SyncedOnceBuilt):
    """Base model object for one practice. Its practice names itself on it (``practice_class``), and subclasses name the
    belongsTo pairs.

    An object made without a graph is detached: it belongs to no practice yet and records no edge. It joins a graph,
    with its whole tree, when a practice adopts it (``join``) or an owner on a graph takes it as a part; only then are
    the edges its lists hold recorded, so parsing a file into objects builds no graph. Asking a detached object for its
    graph raises ``ModelDetached``."""

    _semantic_type_name: str = "Node"
    _belongs: set[tuple[str, str]] = set()
    _schema_edge_fields: frozenset[str] = frozenset({"source", "collaborators", "dependencies", "type_hint", "return_type", "callees"})
    """Attributes whose new value can add or remove a schema edge; assigning one rebuilds the graph's schema edges."""

    practice_class: ClassVar[type | None] = None
    """The practice of this model class and of every subclass that names none of its own, such as ``Stories``. A
    practice's module sets it on its model's base class when it is imported (``StoryNode.practice_class = Stories``),
    so the model never imports its practice and the dependency runs one way, from the practice to its model."""

    @property
    def practice_kind(self) -> type:
        """The class of the practice this object's graph node belongs to: its class's ``practice_class``, or the nearest
        base class's. ``ModelWithoutPractice`` when none names one."""
        if self.practice_class is None:
            raise ModelWithoutPractice(type(self))
        return self.practice_class

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        self._child_lists: list[ModelChildren] = []
        self._reference_lists: list[ModelReferences] = []
        Node.__init__(
            self,
            None,
            NodeIdentity(type=type(self)._semantic_type_name, node_id="", name=name),
            Source(NO_SOURCE_FILE, sequential_order or 1, sequential_order or 1),
        )
        self.sequential_order = sequential_order
        self._ready = False
        if graph is not None:
            self.join(graph.practices.of(self.practice_kind))


    def _finish_building(self) -> None:
        """Mark this object built, so an assignment to a field that names a schema edge rebuilds the schema edges, and
        record the ones its constructor gave it."""
        self._ready = True
        self._sync_schema_edges()

    @property
    def graph(self) -> Graph:
        """The graph that holds this object: its practice's. ``ModelDetached`` for an object no practice holds yet,
        since a detached object belongs to no graph until a practice adopts it (``join``)."""
        if self.practice is None:
            raise ModelDetached(self)
        return self.practice.reading.graph

    @property
    def has_source_file(self) -> bool:
        """True once a loader has given this object the file it came from; until then its source only holds a placeholder."""
        return str(getattr(self.source, "file", "") or "") not in ("", NO_SOURCE_FILE)

    @property
    def node(self) -> "ModelNode":
        """This object is its graph node."""
        return self

    def semantic_type(self) -> str:
        return self._semantic_type_name

    def _keeps_list(self, listed: ModelChildren | ModelReferences) -> None:
        """Keep listed, one of this object's lists of the parts it is made of or of the objects it refers to, so the
        object records the edge to each when it joins a graph."""
        (self._child_lists if isinstance(listed, ModelChildren) else self._reference_lists).append(listed)

    def attach(self, child: ModelNode, kind: str) -> None:
        """Make child one of this object's parts, under an edge of kind: this object becomes its parent, and on a graph
        the edge is recorded, with child joining this object's practice."""
        if not isinstance(child, ModelNode) or child is self:
            return
        child.parent = self
        if self.practice is None:
            # A detached owner records its edges when its tree joins a graph.
            return
        if child.practice is not self.practice:
            child.join(self.practice)
        self._record_child_edge(child, kind)
        self._sync_schema_edges()

    def _record_child_edge(self, child: "ModelNode", kind: str) -> None:
        self.graph.edges.record(EdgeType.from_kind(kind), self, child)
        if (child.semantic_type(), self.semantic_type()) in type(self)._belongs:
            self.graph.edges.record(EdgeType.from_kind("belongsTo", "relationship"), child, self)

    def _place_in_tree(self) -> tuple[Node | None, list[Node]]:
        """The object this one is a part of and the parts that object holds in the same list, this one among them: by
        the tree its parser built while no practice holds it, else as its practice's graph places it."""
        if self.practice is not None:
            return super()._place_in_tree()
        owner = self.parent
        held = next((listed for listed in getattr(owner, "_child_lists", []) if listed.holds(self)), [self])
        return owner, list(held)

    def _is_top_of_tree(self, asked: bool) -> bool:
        """Whether the object is the top its path starts under: its practice's root, or, while no practice holds it, the
        object its parser built the tree under, such as a story map, which no path names."""
        if self.practice is not None:
            return super()._is_top_of_tree(asked)
        return not asked and self.parent is None

    def join(self, practice: PracticeGuidance) -> None:
        """Make this object and its whole tree practice's nodes, as a practice does with the objects its parser made:
        each leaves the graph it was in, carrying the edges between them, and the edges its own lists hold are recorded
        in practice's graph."""
        subtree = self.subtree()
        members = {id(node) for node in subtree}
        carried = []
        for held in {id(node.practice): node.practice for node in subtree if node.practice is not None}.values():
            index = held.reading.in_graph.edge_index
            carried.extend(index.drop_edges([edge for node in subtree for edge in index.leaving(node) if id(edge.child) in members]))
        with schema_sync_paused():
            for node in subtree:
                node._move_to(practice)
        graph = practice.reading.graph
        for edge in carried:
            graph.edges.record(edge.type, edge.parent, edge.child, edge.facts)
        for node in subtree:
            node._record_held_edges()

    def _record_held_edges(self) -> None:
        """Record the edge to each part and each reference this object's lists hold, and to each node the links it
        writes as text name."""
        for children in self._child_lists:
            for child in children:
                if isinstance(child, ModelNode) and child is not self:
                    self._record_child_edge(child, children.kind)
        for references in self._reference_lists:
            references.record_all()
        self._links_followed()

    def _move_to(self, practice: PracticeGuidance) -> None:
        if self.practice is practice:
            return
        unnamed = not self.node_id or practice.reading.in_graph.holds(self.node_id)
        node_id = practice.reading.in_graph.unused_node_id(self.type, self.name) if unnamed else self.node_id
        # add places a parsed node at its lines; a bound object keeps the source it already has, whatever its kind.
        source = self.source
        practice.reading.in_graph.add(self, node_id, Location(NO_SOURCE_FILE, 1, 1))
        self.source = source

    def subtree(self) -> list["ModelNode"]:
        found: list[ModelNode] = [self]
        for children in list(self._child_lists):
            for child in list(children):
                if isinstance(child, ModelNode):
                    found.extend(child.subtree())
        examples = getattr(self, "examples", None)
        if isinstance(examples, dict):
            for example in examples.values():
                if isinstance(example, ModelNode):
                    found.extend(example.subtree())
        return found

    def __setattr__(self, name: str, assigned: object) -> None:
        object.__setattr__(self, name, assigned)
        if name in type(self)._schema_edge_fields and getattr(self, "_ready", False):
            self._sync_schema_edges()

    @contextmanager
    def batch_schema_sync(self) -> Iterator[None]:
        """Hold schema-edge rebuilds on this object's graph until a batch of child links is finished. A detached object
        records no edge, so there is nothing to hold."""
        if self.practice is None:
            yield
            return
        with self.graph.schema_edges.held():
            yield

    def _sync_schema_edges(self) -> None:
        if _SCHEMA_SYNC_PAUSED[0] > 0:
            return
        practice = getattr(self, "practice", None)
        graph = practice.reading.graph if practice is not None else None
        if graph is not None:
            graph.schema_edges.sync()
            self._links_followed()

    def _links_followed(self) -> None:
        """Have the practice's reading follow the links this object writes as text, the relationships it reads itself
        (``PracticeNodeTypes.read_kinds``), as a read of its file does; an object that writes none follows none."""


# How many schema_sync_paused blocks are open; rebuilds resume when the outermost one closes.
_SCHEMA_SYNC_PAUSED = [0]


@contextmanager
def schema_sync_paused() -> Iterator[None]:
    """Skip schema-edge rebuilds on every graph while transient models are parsed.

    A working-copy load parses each file into model nodes only to read their facts;
    rebuilding schema edges on each append is quadratic per file and the edges are discarded.
    Blocks nest: an inner block closing leaves the outer block's pause in place.
    """
    _SCHEMA_SYNC_PAUSED[0] += 1
    try:
        yield
    finally:
        _SCHEMA_SYNC_PAUSED[0] -= 1

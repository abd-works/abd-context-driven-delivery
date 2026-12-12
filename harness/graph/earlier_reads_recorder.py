"""Spec support: what a practice's read reads of the nodes and edges of a practice it reads after, recorded while it
reads, to hold each practice to what it declares there (*EarlierReads*, ``PracticeReading.reads_of_earlier``)."""

from __future__ import annotations

import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.edge import Edge
from harness.graph.graph import Node, Source

if TYPE_CHECKING:
    from harness.graph.earlier_reads import EarlierReads
    from harness.guidance.guidance import PracticeGuidance

# The graph's own code, whose reads of a node are how the graph keeps it, such as placing it in its tree or walking up
# to the node a fact is inherited from, not what a practice reads.
_GRAPH_CODE = str(Path(__file__).resolve().parent)
# The member types whose text is their body, which the fact body_text stands for.
_BODIED_TYPES = frozenset({"Operation", "Property"})
_SEEN = object.__getattribute__


class RecordedReads:
    """What a practice read of one practice it reads after: the facts of its nodes, every fact when it read a node's
    facts whole, the kinds of its edges whose ends and whose facts it read, the kinds of file whose nodes' lines it read
    by their suffix, and the types of the nodes whose text it read."""

    def __init__(self) -> None:
        self.facts: set[str] = set()
        self.every_fact = False
        self.edge_kinds: set[str] = set()
        self.edge_fact_kinds: set[str] = set()
        self.lines_in: set[str] = set()
        self.texts_of: set[str] = set()

    def beyond(self, declared: EarlierReads) -> list[str]:
        """Each thing read that declared leaves out, in words; none when declared holds all of it. A member's text is its
        body (``body_text``); any other node's text is every fact and line of it."""
        found = [f"the fact {fact}" for fact in _left_out(self.facts, declared.facts)]
        if self.every_fact and declared.facts is not None:
            found.append("every fact of a node")
        found += [f"the ends of {kind} edges" for kind in _left_out(self.edge_kinds, declared.edge_kinds)]
        found += [f"the facts of {kind} edges" for kind in _left_out(self.edge_fact_kinds, declared.edge_fact_kinds)]
        found += [f"the lines of {suffix or 'unsuffixed'} files" for suffix in _left_out(self.lines_in, declared.lines_in)]
        for node_type in sorted(self.texts_of):
            bodied = node_type in _BODIED_TYPES and (declared.facts is None or "body_text" in declared.facts)
            if not bodied and not (declared.facts is None and declared.lines_in is None):
                found.append(f"the text of a {node_type}")
        return found


class EarlierReadsRecorder:
    """While open, records what code outside the graph's own reads of the nodes and edges each of earlier holds, the
    practices a practice reads after, by their keys (*RecordedReads*). It wraps how every node, source and edge is read,
    so it is spec support only: a read under it takes many times as long."""

    def __init__(self, earlier: list[PracticeGuidance], everything: bool = False) -> None:
        # Whether the graph's own code's reads count too, as they do for a check, whose reads through the graph's
        # helpers (an edge's targets, a node's parent) are what it reads; a reading's are how the graph keeps its nodes.
        self._everything = everything
        self._paused = False
        self.reads: dict[str, RecordedReads] = {practice.key: RecordedReads() for practice in earlier}
        self._edges: dict[int, str] = {id(edge): practice.key for practice in earlier for edge in practice.reading.in_graph.edge_index.of()}
        # The practice key and node type of each source of an earlier practice's node read while open, by its id.
        self._sources: dict[int, tuple[str, str]] = {}
        self._held: dict[tuple[type, str], object] = {}

    def __enter__(self) -> EarlierReadsRecorder:
        recorder = self
        get_fact, has_fact = Node.get_fact, Node.has_fact

        def node_attribute(node: Node, name: str) -> object:
            value = _SEEN(node, name)
            if not name.startswith("__") and recorder._recording():
                recorder._node_read(node, name, value)
            return value

        def fact_got(node: Node, key: str, default: object = None) -> object:
            if recorder._recording():
                recorder._fact_read(node, key)
            # What the graph reads to find the fact, on the node or the nearest node above it, is the fact.
            with recorder.paused():
                return get_fact(node, key, default)

        def fact_held(node: Node, key: str) -> bool:
            if recorder._recording():
                recorder._fact_read(node, key)
            with recorder.paused():
                return has_fact(node, key)

        def source_attribute(source: Source, name: str) -> object:
            value = _SEEN(source, name)
            if name in ("start_line", "end_line", "text", "_text") and recorder._recording():
                recorder._source_read(source, name)
            return value

        def edge_attribute(edge: Edge, name: str) -> object:
            value = _SEEN(edge, name)
            if name in ("parent", "child", "facts", "named_on") and recorder._recording():
                recorder._edge_read(edge, name)
            return value

        self._patch(Node, "__getattribute__", node_attribute)
        self._patch(Node, "get_fact", fact_got)
        self._patch(Node, "has_fact", fact_held)
        self._patch(Source, "__getattribute__", source_attribute)
        self._patch(Edge, "__getattribute__", edge_attribute)
        return self

    @contextmanager
    def paused(self) -> Iterator[None]:
        """Record nothing while the block runs, as while a check asks what a reading declared for apart works out."""
        held, self._paused = self._paused, True
        try:
            yield
        finally:
            self._paused = held

    def _recording(self) -> bool:
        return not self._paused and (self._everything or _outside_the_graph(3))

    def __exit__(self, *_exception: object) -> None:
        for (owner, name), held in self._held.items():
            if held is None:
                delattr(owner, name)
            else:
                setattr(owner, name, held)
        self._held.clear()

    def _patch(self, owner: type, name: str, replacement: object) -> None:
        self._held[(owner, name)] = owner.__dict__.get(name)
        setattr(owner, name, replacement)

    def _earlier_of(self, node: Node) -> RecordedReads | None:
        practice = _SEEN(node, "__dict__").get("practice")
        return self.reads.get(getattr(practice, "key", None)) if practice is not None else None

    def _node_read(self, node: Node, name: str, value: object) -> None:
        reads = self._earlier_of(node)
        if reads is None:
            return
        if name in ("facts", "data"):
            reads.every_fact = True
        elif name in type(node).graph_facts:
            reads.facts.add(name)
        elif name == "source" and isinstance(value, Source):
            self._sources[id(value)] = (_SEEN(node, "__dict__")["practice"].key, _SEEN(node, "type"))

    def _fact_read(self, node: Node, key: str) -> None:
        reads = self._earlier_of(node)
        if reads is not None:
            reads.facts.add(key)

    def _source_read(self, source: Source, name: str) -> None:
        held = self._sources.get(id(source))
        if held is None:
            return
        key, node_type = held
        if name in ("start_line", "end_line"):
            self.reads[key].lines_in.add(PurePosixPath(str(_SEEN(source, "file") or "")).suffix)
        else:
            self.reads[key].texts_of.add(node_type)

    def _edge_read(self, edge: Edge, name: str) -> None:
        key = self._edges.get(id(edge))
        if key is None:
            return
        kind = _SEEN(edge, "type").kind
        if name in ("parent", "child"):
            self.reads[key].edge_kinds.add(kind)
        else:
            self.reads[key].edge_fact_kinds.add(kind)


def _left_out(read: set[str], declared: frozenset[str] | None) -> list[str]:
    """What of read declared leaves out, in order; nothing when declared is none, which declares all of it."""
    return [] if declared is None else sorted(read - declared)


def _outside_the_graph(up: int = 2) -> bool:
    """Whether the code reading, two frames up from the wrapper that asks (up from here), is not the graph's own: a spec
    of it reads as a practice does."""
    file = sys._getframe(up).f_code.co_filename
    return not file.startswith(_GRAPH_CODE) or file.endswith("_spec.py")

"""CanvasGraph. The knowledge graph a design canvas carries in its own folder (``project/graph.js``), since a canvas
reaches nothing outside it: the graph's JSON, filtered by following its edges from what the canvas shows.

It holds the UX map's nodes and edges, the whole story map (every epic, story, scenario, step and example row, which
the explorer lists), and, from each step, the node each of its edges leads to in another practice, such as the class
a step names or invokes, with that node's own parts and examples, so a reader of the canvas follows a step to its
domain term, the term's examples and the step's realization without anything else. Every edge between two kept nodes
is kept, in the practice of its parent, as ``graph.json`` keeps it.

Each class whose card the explorer opens carries the card (``card``) and its examples table (``examples``) as facts on
its node, keyed as the steps' terms key them, by the class node's id, so the explorer finds a term's card and examples
on the node the term names. A canvas page loads its data only through scripts, as it loads the fixtures bundle, so the
file sets ``window.CanvasGraph`` to the graph's JSON document."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Iterable, Mapping, Optional

from harness.graph.node_filter import Filter
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedNode

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node

GRAPH_SCRIPT = "graph.js"
_GLOBAL = "window.CanvasGraph = "
_STORIES = "stories"
_UX = "ux"
# The edges that hold a reached node's own parts and examples, which the canvas keeps with it.
_PARTS = ("direct", "grouped")
CARD_FACT = "card"
# The path each Stories node was at when the canvas was rendered, which a comment's anchor names it by.
PATH_FACT = "path"
EXAMPLES_FACT = "examples"


class CanvasGraph:
    """The filtered graph of graph a canvas carries: the UX map read from ux_file (every UX map when none is named), the
    story map, what its steps reach, and each class's card and examples table (``cards``, ``examples``, by class key)."""

    def __init__(self, graph: Graph, ux_file: Optional[str] = None, cards: Optional[Mapping[str, object]] = None,
                 examples: Optional[Mapping[str, object]] = None) -> None:
        self.graph = graph
        self.ux_file = ux_file
        self.cards = dict(cards or {})
        self.examples = dict(examples or {})

    def document(self) -> dict:
        edges = self._every_edge()
        kept = self._kept(edges)
        by_practice: dict[str, dict] = {}
        for node in sorted(kept.values(), key=lambda node: node.node_id):
            record = SavedNode.from_node(node).record
            record["facts"] = {**record["facts"], **self._shown_on(node.node_id), **self._path_of(node)}
            by_practice.setdefault(node.practice.key, {"source_root": "", "root_facts": {}, "nodes": [], "edges": []})["nodes"].append(record)
        for edge in edges:
            if edge.parent.node_id in kept and edge.child.node_id in kept:
                by_practice[edge.parent.practice.key]["edges"].append(edge.saved.record)
        return {"version": SAVED_SHAPE_VERSION, "overlays": [], "practices": dict(sorted(by_practice.items()))}

    def script(self) -> str:
        """The script that hands a canvas page the graph: ``window.CanvasGraph`` set to its JSON document."""
        return _GLOBAL + json.dumps(self.document(), separators=(",", ":"), ensure_ascii=False) + ";\n"

    def _path_of(self, node: Node) -> dict:
        """The path a Stories node is at, which the explorer's rows write and a comment's anchor names it by."""
        return {PATH_FACT: node.path} if node.practice.key == _STORIES else {}

    def _shown_on(self, node_id: str) -> dict:
        found = {}
        if node_id in self.cards:
            found[CARD_FACT] = self.cards[node_id]
        if node_id in self.examples:
            found[EXAMPLES_FACT] = self.examples[node_id]
        return found

    def _every_edge(self) -> list[Edge]:
        return [edge for practice in self.graph.practices.opened.values() for edge in practice.reading.in_graph.edge_index.of()]

    def _kept(self, edges: list[Edge]) -> dict[str, Node]:
        """The nodes the canvas carries, by id: the UX map's, the story map's, what each step's edges reach, and each
        class with a card or examples."""
        # The UX map file drawn, as the graph's filter lists a file for a view of the graph. Every node of the practices
        # kept is carried, the UX map's own node and the File nodes among them, which no explorer tree holds, so the
        # filter's file test is taken, not the nodes it collects from the trees.
        drawn = Filter(self.graph, {"paths": [self.ux_file]}) if self.ux_file is not None else None
        ux = [node for node in self._nodes_of(_UX) if drawn is None or (node.source is not None and drawn.lists(node.source.file))]
        stories = list(self._nodes_of(_STORIES))
        kept = {node.node_id: node for node in [*ux, *stories]}
        steps = {node.node_id for node in stories if node.type in ("Given", "When", "Then", "Step")}
        reached = [edge.child for edge in edges if edge.parent.node_id in steps and edge.child.node_id not in kept]
        reached += [node for node in (self.graph.node(key) for key in [*self.cards, *self.examples]) if node is not None]
        kept.update({node.node_id: node for node in reached})
        reached_ids = {node.node_id for node in reached}
        for edge in edges:
            if edge.parent.node_id in reached_ids and (edge.type.display in _PARTS or "example" in edge.type.kind.lower()):
                kept.setdefault(edge.child.node_id, edge.child)
        return kept

    def _nodes_of(self, key: str) -> Iterable[Node]:
        practice = self.graph.practices.opened.get(key)
        return practice.reading.in_graph.nodes() if practice is not None else []


def facts_on_nodes(script: str, fact: str) -> dict:
    """Each node of a canvas's graph script that keeps fact, by its id, with the fact: what the explorer reads."""
    document = json.loads(script[len(_GLOBAL):].rstrip().rstrip(";"))
    return {node["node_id"]: node["facts"][fact] for practice in document["practices"].values()
            for node in practice["nodes"] if fact in (node.get("facts") or {})}

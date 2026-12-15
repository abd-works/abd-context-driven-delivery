"""CanvasGraph. The knowledge graph a design canvas carries in its own folder (``project/graph.js``), since a canvas
reaches nothing outside it: the graph's JSON, holding only what the canvas's pages and a comment on them read.

It holds the UX map's nodes and edges; the story map's epics, stories, scenarios, steps and example rows, each with the
path it was at (``path``), which a comment's anchor names it by, and each step with the words and keyword the canvas
showed (``text``, ``keyword``), which an answer to a comment compares with the step as it reads now; and each class
whose card the explorer opens, carrying the card (``card``) and its examples table (``examples``) as facts on its node,
keyed as the steps' terms key them, by the class node's id. Every edge between two kept nodes is kept, in the practice
of its parent, as ``graph.json`` keeps it. Nothing else of the graph goes in, no fact a read adds for its rules and no
class's members, which its card already shows: the whole graph of a project such as this one is far bigger than an
artifact publishes (32 MiB a file).

A canvas page loads its data only through scripts, as it loads the fixtures bundle, so the file sets
``window.CanvasGraph`` to the graph's JSON document."""

from __future__ import annotations

import json
from functools import cached_property
from typing import TYPE_CHECKING, Iterable, Mapping, Optional

from cdd_guidance.practices.stories.model.story_tree import STEP_TYPES, STORY_MAP_TYPES
from harness.graph.node_filter import Filter
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedNode

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node

GRAPH_SCRIPT = "graph.js"
_GLOBAL = "window.CanvasGraph = "
_STORIES = "stories"
_UX = "ux"
CARD_FACT = "card"
# The path each Stories node was at when the canvas was rendered, which a comment's anchor names it by.
PATH_FACT = "path"
EXAMPLES_FACT = "examples"
# The facts a step keeps on the canvas besides its path: the words and keyword the canvas showed it with.
_STEP_FACTS = ("text", "keyword")


class CanvasGraph:
    """The filtered graph of graph a canvas carries: the UX map read from ux_file (every UX map when none is named), the
    story map drawn, of stories alone when the canvas's scope names some (the whole map when it names none), and each
    class's card and examples table (``cards``, ``examples``, by class key)."""

    def __init__(self, graph: Graph, ux_file: Optional[str] = None, cards: Optional[Mapping[str, object]] = None,
                 examples: Optional[Mapping[str, object]] = None, stories: Iterable[Node] = ()) -> None:
        self.graph = graph
        self.ux_file = ux_file
        self.cards = dict(cards or {})
        self.examples = dict(examples or {})
        self._story_paths = {story.path for story in stories}

    def document(self) -> dict:
        edges = self._every_edge()
        kept = self._kept()
        by_practice: dict[str, dict] = {}
        for node in sorted(kept.values(), key=lambda node: node.node_id):
            record = SavedNode.from_node(node).record
            record["facts"] = {**self._facts_kept(node, record["facts"]), **self._shown_on(node.node_id), **self._path_of(node)}
            by_practice.setdefault(node.practice.key, {"source_root": "", "root_facts": {}, "nodes": [], "edges": []})["nodes"].append(record)
        for edge in edges:
            if edge.parent.node_id in kept and edge.child.node_id in kept:
                by_practice[edge.parent.practice.key]["edges"].append(edge.saved.record)
        return {"version": SAVED_SHAPE_VERSION, "overlays": [], "practices": dict(sorted(by_practice.items()))}

    def script(self) -> str:
        """The script that hands a canvas page the graph: ``window.CanvasGraph`` set to its JSON document."""
        return _GLOBAL + json.dumps(self.document(), separators=(",", ":"), ensure_ascii=False) + ";\n"

    def _facts_kept(self, node: Node, facts: dict) -> dict:
        """The facts of node the canvas reads besides its path, card and examples: every fact of a UX node, the words and
        keyword of a step, and none of any other node."""
        if node.practice.key == _UX:
            return facts
        if node.practice.key == _STORIES and node.type in STEP_TYPES:
            return {key: facts[key] for key in _STEP_FACTS if key in facts}
        return {}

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

    def _kept(self) -> dict[str, Node]:
        """The nodes the canvas carries, by id: the UX map's, the story map's epics, stories, scenarios, steps and
        examples, and each class with a card or examples."""
        # The UX map file drawn, as the graph's filter lists a file for a view of the graph. Every node of the file is
        # carried, the UX map's own node among them, which no explorer tree holds, so the filter's file test is taken,
        # not the nodes it collects from the trees.
        drawn = Filter(self.graph, {"paths": [self.ux_file]}) if self.ux_file is not None else None
        ux = [node for node in self._nodes_of(_UX) if drawn is None or (node.source is not None and drawn.lists(node.source.file))]
        stories = [node for node in self._nodes_of(_STORIES) if node.type in STORY_MAP_TYPES and self._drawn(node)]
        carded = [node for node in (self.graph.node(key) for key in [*self.cards, *self.examples]) if node is not None]
        return {node.node_id: node for node in [*ux, *stories, *carded]}

    def _drawn(self, node: Node) -> bool:
        """Whether the canvas draws node, a node of the story map: every node when no story is named, else a story
        named, a node under one, or an epic above one."""
        if not self._story_paths:
            return True
        levels = node.path.split("/")
        heads = {"/".join(levels[:depth]) for depth in range(1, len(levels) + 1)}
        return bool(heads & self._story_paths) or node.path in self._above_stories

    @cached_property
    def _above_stories(self) -> set[str]:
        """The path of each node above a story named: the epics and sub-epics that hold it."""
        return {"/".join(levels[:depth]) for levels in (path.split("/") for path in self._story_paths) for depth in range(1, len(levels))}

    def _nodes_of(self, key: str) -> Iterable[Node]:
        practice = self.graph.practices.opened.get(key)
        return practice.reading.in_graph.nodes() if practice is not None else []


def facts_on_nodes(script: str, fact: str) -> dict:
    """Each node of a canvas's graph script that keeps fact, by its id, with the fact: what the explorer reads."""
    document = json.loads(script[len(_GLOBAL):].rstrip().rstrip(";"))
    return {node["node_id"]: node["facts"][fact] for practice in document["practices"].values()
            for node in practice["nodes"] if fact in (node.get("facts") or {})}

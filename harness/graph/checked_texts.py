"""CheckedTexts. The text of the checked files a validate reads (``*.checked.json``): the nodes a graph read from some
files, with every node a rule over the whole working copy found a violation on, written from what each node was written
as last."""

from __future__ import annotations

import json
import weakref
from typing import TYPE_CHECKING

from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedFiles, SavedNode, _in_saved_order
from harness.installation.data_class import data_of

if TYPE_CHECKING:
    from typing import Iterable, Iterator

    from harness.graph.graph import Graph, Node, PracticeGuidance

# How the texts kept are named among the readers of what was touched.
_READER = "the checked files' texts"


def _encoded(value: object) -> str:
    return json.dumps(value, separators=(",", ":"))


def _with_commas(texts: Iterable[str]) -> Iterator[str]:
    """Each of texts, with a comma before each but the first."""
    for place, text in enumerate(texts):
        if place:
            yield ","
        yield text


class CheckedTexts:
    """The text of the checked files written last, for the graph, the files and the graph's count of changes then. An
    after-edit check writes its checked files after its refresh, and each fidelity's validate then asks for the same
    refresh, which the graph holds already, and writes the same files again: saving them took about a second each on
    this repository's graph (card b9cd2b3b9702). Only the last is kept, since the checks of one edit ask one after
    another; what each node was written as is kept beside it for the next (*NodeTexts*)."""

    def __init__(self) -> None:
        self._last: tuple[weakref.ref[Graph], int, frozenset[str], bool, str] | None = None
        self._nodes: weakref.WeakKeyDictionary[Graph, NodeTexts] = weakref.WeakKeyDictionary()

    def text_of(self, graph: Graph, paths: list[str], edited_only: bool = False) -> str:
        """The checked files' text for paths of graph as it is now: the text of the graph saved with only those files
        (``SavedGraph.from_graph``); for the check after an edit (edited_only), without the nodes a rule over the whole
        working copy found a violation on elsewhere (*SavedFiles*)."""
        named, revision, last = frozenset(paths), graph.build.revision, self._last
        if last is not None and last[0]() is graph and last[1] == revision and last[2] == named and last[3] == edited_only:
            return last[4]
        nodes = self._nodes.get(graph)
        if nodes is None:
            nodes = self._nodes[graph] = NodeTexts(graph)
        text = nodes.text_for(paths, edited_only)
        self._last = (weakref.ref(graph), revision, named, edited_only, text)
        return text


CHECKED_TEXTS = CheckedTexts()


class NodeTexts:
    """*NodeTexts* keeps the text each node of one graph, and its violations, were written as last, until the node is
    touched (*NodesTouched*): a check of one file writes the four thousand nodes the whole-graph rules found violations
    on beside that file's few, 13 MB on this repository, and writing each out again took a sixth of it (card
    2f5349326f11)."""

    def __init__(self, graph: Graph) -> None:
        self._graph = weakref.proxy(graph)
        # Each node written, by its ``id``, with its text and its violations'.
        self._written: dict[int, tuple[Node, str, list[str]]] = {}

    def text_for(self, paths: list[str], edited_only: bool = False) -> str:
        """The graph's text with only the nodes read from paths, and the edges and violations kept with them; of the
        check after an edit with edited_only (*SavedFiles*)."""
        graph = self._graph
        opened = graph.practices.opened
        self._forget_touched()
        files = SavedFiles(paths, edited_only)
        files.survey([practice.reading.in_graph for practice in opened.values()])
        beside = files.folders_beside(graph)
        # Joined once, at the end: the text is megabytes, and each join copies it.
        # Written in the order a save writes them (``SavedGraph.document``): what the graph says of itself first.
        roots = {name: practice.reading.in_graph.source_root for name, practice in opened.items()}
        parts = [f'{{"version":{SAVED_SHAPE_VERSION},"overlays":{_encoded(list(graph.overlays))}' + (f',"held_beside":{_encoded(beside)}' if beside else "") + f',"roots":{_encoded(roots)},"practices":{{']
        for place, (name, practice) in enumerate(opened.items()):
            parts.append(f'{"," if place else ""}{_encoded(name)}:')
            parts.extend(self._practice_parts(practice, files))
        parts.append("}}")
        return "".join(parts)

    def _forget_touched(self) -> None:
        """Forget the text of each node touched or judged since the last text, and of each node that answers its facts
        as its own (``PracticeReading.nodes_answering_facts_of``); of every node when one practice cannot name them."""
        opened = list(self._graph.practices.opened.values())
        taken = [touched.take(_READER) for practice in opened for touched in (practice.reading.in_graph.touched, practice.reading.in_graph.judged)]
        if any(nodes is None for nodes in taken):
            self._written.clear()
            return
        for node in (node for nodes in taken for node in nodes.values()):
            self._written.pop(id(node), None)
            for practice in opened:
                for answering in practice.reading.nodes_answering_facts_of(node):
                    self._written.pop(id(answering), None)

    def _practice_parts(self, practice: PracticeGuidance, files: SavedFiles) -> Iterator[str]:
        """The parts of the text of what practice keeps of files (*SavedPractice*), its nodes and edges in the order
        ``SavedPractice.from_practice`` lists them, so the text is the one a save of those files writes."""
        in_graph = practice.reading.in_graph
        nodes = sorted(files.kept_nodes(in_graph), key=lambda node: node.node_id)
        written = [self._written_of(node) for node in nodes]
        edges = sorted((edge.saved for edge in files.kept_edges(in_graph.edge_index, nodes)), key=_in_saved_order({node.node_id: node.source.file for node in nodes}))
        yield f'{{"source_root":{_encoded(in_graph.source_root)},"root_facts":{_encoded(files.kept_root_facts(in_graph))},"nodes":['
        yield from _with_commas(text for _node, text, _violations in written)
        yield '],"edges":['
        yield from _with_commas(_encoded(edge.record) for edge in edges)
        yield '],"violations":['
        yield from _with_commas(violation for _node, _text, violations in written for violation in violations)
        yield "]}"

    def _written_of(self, node: Node) -> tuple[Node, str, list[str]]:
        held = self._written.get(id(node))
        if held is None:
            held = self._written[id(node)] = (node, _encoded(SavedNode.from_node(node).record), [_encoded(data_of(violation)) for violation in node.violations])
        return held

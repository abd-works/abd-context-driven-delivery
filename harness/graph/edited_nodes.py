"""EditedNodes. The nodes a graph holds of the files its edits wrote since its kept worker last answered it, which the
graph sends the worker in place of those files to read again (card 0ac705f75cda)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, TypedDict

from harness.graph.root_facts_change import RootFactsChange, RootFactsChangeRecord
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.saved_graph import GraphChanges, GraphDocument, NodeFacts, SavedFiles, SavedGraph, SavedNode, SavedPractice
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.edge import Edge, EdgeIndex
    from harness.graph.graph import Graph, Node


class EditedNodesDocument(TypedDict):
    """The edited nodes as a build order writes them for the worker: the files, each from its practice's source root,
    the nodes and edges the graph holds of them, and how each practice's root facts changed since the worker held them."""

    files: list[str]
    state: GraphDocument
    root_facts: dict[str, RootFactsChangeRecord]


class EditedNodesOfAnotherGraph(ValueError):
    """Edited nodes sent for a graph of other practices, roots or overlays than the worker's, which no change between
    the two can say."""

    def __init__(self, files: list[str]) -> None:
        super().__init__(f"the nodes sent of {', '.join(files)} are of other practices, roots or overlays than the worker's graph holds")
        self.files = files


class EditedNodes:
    """*EditedNodes* are the nodes a graph holds of the files edits wrote, each file named from its practice's source
    root, with every edge that has an end among them (``of_graph``). A node edit such as a story's rename changes the
    graph in place, and the files it writes are its render of that change, so the graph holds what a read of them would
    give: the kept worker takes these nodes (``taken_into``) rather than reading the files again. Read again, a story
    map took the worker about 16 s of a 20-25 s check of one code file on this repository, the Stories and UX practices
    read again for it (card 0ac705f75cda). A node the edits changed has had no rule run on it, so the worker leaves its
    rules to the catch-up (``left_to_check``). Of the facts each practice keeps on its root they carry only how they
    changed since held_root_facts, the facts the worker holds (*RootFactsChange*): after a restart those facts name every
    node whose rules are not yet run, and each edit's order carried them whole, 15 MB of its 24 MB on this repository (card
    e4ac104994da)."""

    def __init__(self, files: list[str], state: SavedGraph, root_facts: dict[str, RootFactsChange]) -> None:
        self.files = list(files)
        self.state = state
        self.root_facts = dict(root_facts)

    @classmethod
    def of_graph(cls, graph: Graph, files: list[str], held_root_facts: dict[str, NodeFacts] | None = None) -> EditedNodes:
        """The nodes graph holds of files, read from them (*SavedFiles* for the check after an edit), and in each
        practice every edge that leaves or reaches one of them: a story renamed is held under another id, so the edges
        joining it to its scenarios, kept in other files, go and come with it; with held_root_facts, the root facts the
        worker holds by practice, how each practice's root facts changed since."""
        named = SavedFiles(files, edited_only=True)
        opened = graph.practices.opened
        named.survey([practice.reading.in_graph for practice in opened.values()])
        kept = {key: named.kept_nodes(practice.reading.in_graph) for key, practice in opened.items()}
        every = [node for nodes in kept.values() for node in nodes]
        practices = {}
        for key, practice in opened.items():
            in_graph = practice.reading.in_graph
            nodes = kept[key]
            practices[key] = SavedPractice.from_fields(
                key,
                in_graph.source_root,
                {},
                [SavedNode.from_node(node) for node in nodes],
                [edge.saved for edge in _edges_touching(in_graph.edge_index, every)],
                [violation for node in nodes for violation in node.violations],
            )
        return cls(files, SavedGraph(graph.overlays, practices), _root_facts_changed(graph, held_root_facts))

    @classmethod
    def of_paths(cls, graph: Graph, paths: list[Path], held_root_facts: dict[str, NodeFacts]) -> EditedNodes:
        """The nodes graph holds of paths, each named from the source root of every practice it sits under, and how its
        root facts changed since held_root_facts (``of_graph``)."""
        roots = {whole_path(practice.reading.in_graph.source_root) for practice in graph.practices.opened.values() if practice.reading.in_graph.source_root}
        files: list[str] = []
        for path in paths:
            for named in _named_from(Path(path), roots):
                if named not in files:
                    files.append(named)
        return cls.of_graph(graph, files, held_root_facts)

    def taken_into(self, graph: Graph) -> GraphChanges:
        """Have graph hold these nodes and edges in place of those it holds of the same files, as a worker's answer is
        taken (``GraphPractices.take``); the changes that took."""
        changes = GraphChanges.between(EditedNodes.of_graph(graph, self.files).state, self.state)
        if changes is None:
            raise EditedNodesOfAnotherGraph(self.files)
        for key, root_facts in self.root_facts.items():
            changes.practices[key].root_facts = root_facts
        graph.practices.take(changes)
        return changes

    def left_to_check(self, graph: Graph, changes: GraphChanges) -> None:
        """Leave the rules of each node changes changed not yet run (*RulesNotRun*), so the catch-up runs them: the edit
        that changed it ran none."""
        for key, practice_changes in changes.practices.items():
            changed = {node.node_id for node in practice_changes.nodes}
            if changed:
                RulesNotRun(graph.practices.opened[key].reading.in_graph.root).add(set(), changed)

    @property
    def document(self) -> EditedNodesDocument:
        return {"files": self.files, "state": self.state.document, "root_facts": {key: change.record for key, change in self.root_facts.items()}}

    @classmethod
    def from_document(cls, document: EditedNodesDocument) -> EditedNodes:
        root_facts = {key: RootFactsChange.from_record(record) for key, record in document["root_facts"].items()}
        return cls(list(document["files"]), SavedGraph.from_document(document["state"]), root_facts)


def _root_facts_changed(graph: Graph, held: dict[str, NodeFacts] | None) -> dict[str, RootFactsChange]:
    """How the root facts of each practice graph holds open changed since held, by practice; nothing without held."""
    changed: dict[str, RootFactsChange] = {}
    for key, practice in ([] if held is None else graph.practices.opened.items()):
        change = RootFactsChange.between(held.get(key, {}), practice.reading.in_graph.root.facts)
        if change is not None:
            changed[key] = change
    return changed


def _named_from(path: Path, roots: set[Path]) -> list[str]:
    """path as a node names its file: from each root it sits under; as it is when it is relative."""
    if not path.is_absolute():
        return [path.as_posix()]
    resolved = whole_path(path)
    return [resolved.relative_to(root).as_posix() for root in roots if resolved.is_relative_to(root)]


def _edges_touching(index: EdgeIndex, nodes: list[Node]) -> list[Edge[Node]]:
    """The edges of index that leave or reach one of nodes, neither end of a type its practice loads only when asked
    for, kind by kind, each kind's in the order its parent holds them, as a graph taking them keeps them."""
    near: dict[int, Edge[Node]] = {}
    for node in nodes:
        for edge in (*index.leaving(node), *index.reaching(node)):
            near.setdefault(id(edge), edge)
    parents = {id(edge.parent): edge.parent for edge in near.values()}
    kinds = {kind: place for place, kind in enumerate(index.kinds)}
    ordered = [edge for parent in parents.values() for edge in index.leaving(parent) if id(edge) in near and not _on_demand(edge)]
    return sorted(ordered, key=lambda edge: kinds[edge.kind])


def _on_demand(edge: Edge[Node]) -> bool:
    """Whether an end of edge is of a type its practice loads only when asked for, which no saved graph keeps."""
    return any(end.practice is not None and end.practice.reading.is_on_demand(end.type) for end in (edge.parent, edge.child))

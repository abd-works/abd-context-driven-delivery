"""AnsweredGraph. What the graph's kept worker answered last, node by node, so the changes of the refresh after it are
found among the nodes, edges and violations that refresh touched (*NodesTouched*) rather than by writing out the whole
graph and comparing every node and edge of it: the two took 1.1 s of a 2.1 s check of one file on this repository
(card 2f5349326f11)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.graph.saved_graph import GraphChanges, PracticeChanges, SavedGraph, SavedNode, SavedPractice
from harness.installation.data_class import data_of

if TYPE_CHECKING:
    from typing import Iterable, Iterator

    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node, PracticeGuidance
    from harness.graph.violation import Violation

# How the answered graph is named among the readers of what was touched.
_ANSWERED = "the worker's last answer"


class AnsweredGraph:
    """*AnsweredGraph* is the graph a kept worker holds as it was answered last (``changes``), or as an order sent it."""

    def __init__(self, graph: Graph, saved: SavedGraph) -> None:
        """graph, which holds what saved keeps: what changes in it from now on is the next answer."""
        self._graph = graph
        self._overlays = list(graph.overlays)
        self._practices = {
            key: AnsweredPractice(practice, saved.practices.get(key) or SavedPractice(key, practice.reading.in_graph.source_root))
            for key, practice in graph.practices.opened.items()
        }

    def changes(self) -> GraphChanges | None:
        """What changed in the graph since it was answered last, which is its answer from here on; none when it holds
        other practices, roots or overlays, which only the whole graph says."""
        opened = self._graph.practices.opened
        if list(self._graph.overlays) != self._overlays or opened.keys() != self._practices.keys():
            return None
        if any(practice.reading.in_graph.source_root != self._practices[key].source_root for key, practice in opened.items()):
            return None
        touched = {key: practice.reading.in_graph.touched.take(_ANSWERED) for key, practice in opened.items()}
        answering = self._answering_for(touched)
        return GraphChanges({key: answered.changes(touched[key], answering.get(key, [])) for key, answered in self._practices.items()})

    @property
    def saved(self) -> SavedGraph:
        """The graph as it was answered last, written whole."""
        return SavedGraph(self._overlays, {key: practice.saved for key, practice in self._practices.items()})

    def _answering_for(self, touched: dict[str, dict[int, Node] | None]) -> dict[str, list[Node]]:
        """By practice, each node that answers the facts of a node touched as its own
        (``PracticeReading.nodes_answering_facts_of``), such as a DDD root held as the class it is: a fact set on the
        class changes the root's too."""
        found: dict[str, list[Node]] = {}
        for key, practice in self._graph.practices.opened.items():
            reading = practice.reading
            found[key] = [node for nodes in touched.values() for each in (nodes or {}).values() for node in reading.nodes_answering_facts_of(each)]
        return found


class AnsweredPractice:
    """*AnsweredPractice* is one practice as it was answered last: its nodes and their violations by the node's id, and
    the edges leaving each node by kind, in their order."""

    def __init__(self, practice: PracticeGuidance, saved: SavedPractice) -> None:
        self._practice = practice
        self._in_graph = practice.reading.in_graph
        self.source_root = saved.source_root
        self._root_facts = saved.root_facts
        self._nodes = {node.node_id: node for node in saved.nodes}
        self._violations = saved.violations_by_node
        self._edges: dict[str, dict[str, list[Edge[str]]]] = {}
        for edge in saved.edges:
            self._edges.setdefault(edge.parent, {}).setdefault(edge.kind, []).append(edge)
        # The id each node held was answered under, by its ``id``: a node given another since is gone from under the old.
        self._id_of = {id(node): node.node_id for node in self._in_graph.nodes()}
        for touched in (self._in_graph.touched, self._in_graph.judged, self._in_graph.edge_index.parents_touched):
            touched.take(_ANSWERED)

    @property
    def saved(self) -> SavedPractice:
        """The practice as it was answered last, its nodes and edges in the order the graph, unchanged since, holds them."""
        in_graph, reading = self._in_graph, self._practice.reading
        held = [node for kind in in_graph.node_types if not reading.is_on_demand(kind) for node in in_graph.nodes(kind)]
        violations = [violation for node in held for violation in self._violations.get(node.node_id, [])]
        nodes = [self._nodes[node.node_id] for node in held]
        return SavedPractice.from_fields(self._practice.key, self.source_root, self._root_facts, nodes, list(self._edges_in_order()), violations)

    def _edges_in_order(self) -> Iterator[Edge[str]]:
        """Each edge answered last, in the order the graph holds them: those of one kind leaving a node are kept in it."""
        index = self._in_graph.edge_index
        for kind in index.kinds:
            left: dict[int, Iterator[Edge[str]]] = {}
            for edge in index.of(kind):
                if self._keeps(edge):
                    group = left.get(id(edge.parent))
                    if group is None:
                        group = left[id(edge.parent)] = iter(self._edges[edge.parent.node_id][kind])
                    yield next(group)

    def changes(self, touched: dict[int, Node] | None, answering: list[Node]) -> PracticeChanges:
        """What changed since the last answer among the nodes touched, every node when touched is none, and answering,
        the nodes that answer another's facts; kept as the answer."""
        in_graph = self._in_graph
        judged = in_graph.judged.take(_ANSWERED)
        parents = in_graph.edge_index.parents_touched.take(_ANSWERED)
        everything = [in_graph.root, *in_graph.nodes()] if None in (touched, judged, parents) else None
        gone, nodes = self._nodes_changed(everything or [*touched.values(), *answering], everything is not None)
        dropped_edges, edges = self._edges_changed(everything or list(parents.values()), everything is not None)
        violations = self._violations_changed(everything or list(judged.values()), gone, nodes)
        facts = in_graph.root.facts
        root_facts = facts if facts != self._root_facts else None
        self._root_facts = dict(facts)
        return PracticeChanges.from_fields(gone, nodes, dropped_edges, edges, violations, root_facts)

    def _nodes_changed(self, touched: Iterable[Node], is_every: bool) -> tuple[list[str], list[SavedNode]]:
        """The ids no node holds any more, and each node new or changed, in the order the practice holds them."""
        asked = set(self._nodes) if is_every else set()
        for node in touched:
            asked.update(node_id for node_id in (node.node_id, self._id_of.pop(id(node), None)) if node_id is not None)
        changed: dict[str, SavedNode] = {}
        gone: list[str] = []
        for node_id in asked:
            node = self._held(node_id)
            if node is None:
                if self._nodes.pop(node_id, None) is not None:
                    gone.append(node_id)
                continue
            self._id_of[id(node)] = node_id
            now, before = SavedNode.from_node(node), self._nodes.get(node_id)
            if before is None or before.record != now.record:
                changed[node_id] = self._nodes[node_id] = now
        kinds = {node.type for node in changed.values()}
        ordered = [node.node_id for kind in self._in_graph.node_types if kind in kinds for node in self._in_graph.nodes(kind) if node.node_id in changed]
        return gone, [changed[node_id] for node_id in ordered]

    def _held(self, node_id: str) -> Node | None:
        """The practice's node of node_id that a saved graph keeps: no root, and none of a type loaded only when asked."""
        node = self._in_graph.node(node_id)
        if node is None or node is self._in_graph.root or not self._in_graph.holds_this(node):
            return None
        return None if self._practice.reading.is_on_demand(node.type) else node

    def _edges_changed(self, parents: Iterable[Node], is_every: bool) -> tuple[list[tuple[str, str, str]], list[Edge[str]]]:
        """The keys of the edges to drop, and the edges to hold after them. A node's edges are its parts in order, such as
        a sub-epic's stories, and a graph taking the changes adds each new edge after those it kept: so when the edges of
        a kind leaving a node sit in another order than that would give, all of them are dropped and held again in the
        order they have now."""
        index = self._in_graph.edge_index
        leaving: dict[str, dict[int, Edge[Node]]] = {node_id: {} for node_id in (self._edges if is_every else ())}
        for parent in parents:
            leaving.setdefault(parent.node_id, {}).update((id(edge), edge) for edge in index.leaving(parent) if self._keeps(edge))
        dropped: list[tuple[str, str, str]] = []
        held_again: dict[int, Edge[str]] = {}
        for node_id, edges in leaving.items():
            before = self._edges.pop(node_id, {})
            now: dict[str, list[tuple[int, Edge[str]]]] = {}
            for edge in edges.values():
                now.setdefault(edge.kind, []).append((id(edge), edge.saved))
            for kind in {**before, **now}:
                group = now.get(kind, [])
                gone, again = self._group_changed(before.get(kind, []), group)
                dropped.extend(gone)
                held_again.update(again)
            if now:
                self._edges[node_id] = {kind: [saved for _, saved in group] for kind, group in now.items()}
        kinds = dict.fromkeys(edge.kind for edge in held_again.values())
        in_order = [held_again[id(edge)] for kind in index.kinds if kind in kinds for edge in index.of(kind) if id(edge) in held_again]
        return dropped, in_order

    @staticmethod
    def _group_changed(before: list[Edge[str]], now: list[tuple[int, Edge[str]]]) -> tuple[list[tuple[str, str, str]], dict[int, Edge[str]]]:
        """Of one kind's edges leaving one node: the keys to drop, and the edges to hold again by the ``id`` of each."""
        held = {edge.key: edge for edge in before}
        wanted = [saved.key for _, saved in now]
        kept = set(wanted)
        gone = [key for key in held if key not in kept]
        if wanted != [key for key in held if key in kept] + [key for key in wanted if key not in held]:
            return [*gone, *(key for key in wanted if key in held)], dict(now)
        changed = {at: saved for at, saved in now if saved.key not in held or held[saved.key].record != saved.record}
        return [*gone, *(saved.key for saved in changed.values() if saved.key in held)], changed

    def _keeps(self, edge: Edge[Node]) -> bool:
        """Whether a saved graph keeps edge: neither end is of a type loaded only when asked for."""
        return not any(end.practice is not None and end.practice.reading.is_on_demand(end.type) for end in (edge.parent, edge.child))

    def _violations_changed(self, judged: Iterable[Node], gone: list[str], nodes: list[SavedNode]) -> dict[str, list[Violation]]:
        """Each node held whose violations changed, with those it has now. A node new or changed is given its violations
        again, since a node of another type carries other rules."""
        for node_id in gone:
            self._violations.pop(node_id, None)
        hit = {node.node_id for node in nodes}
        for node_id in hit | {node.node_id for node in judged}:
            node = self._held(node_id)
            now = node.violations if node is not None else []
            if [data_of(violation) for violation in now] != [data_of(violation) for violation in self._violations.get(node_id, [])]:
                hit.add(node_id)
            if now:
                self._violations[node_id] = now
            else:
                self._violations.pop(node_id, None)
        return {node_id: self._violations.get(node_id, []) for node_id in sorted(hit) if node_id in self._nodes}

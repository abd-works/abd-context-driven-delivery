"""AnsweredGraph. What the graph's kept worker answered last, node by node, so the changes of the refresh after it are
found among the nodes, edges and violations that refresh touched (*NodesTouched*) rather than by writing out the whole
graph and comparing every node and edge of it: the two took 1.1 s of a 2.1 s check of one file on this repository
(card 2f5349326f11).

What was answered is kept as a fingerprint of each record, never as a copy of it: the graph the worker holds is the
answer, so a refresh compares each node and edge it touched, as it is now, with the fingerprint of the record answered
for it. A copy of every node's record and every edge held about 186 MB of main's graph beside the graph (card
bf5aab794c17)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from harness.graph.root_facts_change import RootFactsChange
from harness.graph.saved_graph import GraphChanges, PracticeChanges, SavedNode
from harness.installation.data_class import data_of

if TYPE_CHECKING:
    from typing import Iterable

    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node, PracticeGuidance
    from harness.graph.nodes_touched import NodeLetGo
    from harness.graph.violation import Violation

# How the answered graph is named among the readers of what was touched.
_ANSWERED = "the worker's last answer"


def _printed(record: object) -> int:
    """The fingerprint of record: a hash of the JSON a saved graph writes for it, its keys in order, so two records
    have one fingerprint only when they write the same; keys of mixed types, which no order sorts, are taken as held."""
    try:
        text = json.dumps(record, sort_keys=True, separators=(",", ":"), default=str)
    except TypeError:
        text = json.dumps(record, separators=(",", ":"), default=str)
    return hash(text)


class AnsweredGraph:
    """*AnsweredGraph* is the graph a kept worker holds as it was answered last (``changes``), or as an order sent it."""

    def __init__(self, graph: Graph) -> None:
        """graph, as it is now: what changes in it from now on is the next answer."""
        self._graph = graph
        self._overlays = list(graph.overlays)
        self._practices = {key: AnsweredPractice(practice) for key, practice in graph.practices.opened.items()}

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
    """*AnsweredPractice* is one practice as it was answered last: the fingerprint of each node's record and of its
    violations by the node's id, and, by the id of each node edges leave and by kind, the ids of the nodes they reach in
    their order with the fingerprint of each edge's type and facts."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice
        self._in_graph = in_graph = practice.reading.in_graph
        self.source_root = in_graph.source_root
        self._root_facts = dict(in_graph.root.facts)
        # The fingerprint of an edge that keeps no facts, by its type's place and display: one number shared by them all.
        self._factless: dict[tuple[int, str], int] = {}
        held = [node for kind in in_graph.node_types if not practice.reading.is_on_demand(kind) for node in in_graph.nodes(kind)]
        self._prints = {node.node_id: _printed(SavedNode.from_node(node).record) for node in held}
        self._violation_prints = {node.node_id: self._violations_printed(node.violations) for node in held if node.violations}
        grouped: dict[str, dict[str, list[Edge[Node]]]] = {}
        for edge in in_graph.edge_index.of():
            if self._keeps(edge):
                grouped.setdefault(edge.parent.node_id, {}).setdefault(edge.kind, []).append(edge)
        self._edges = {node_id: {kind: self._group_of(edges, self._edges_printed(edges)) for kind, edges in kinds.items()} for node_id, kinds in grouped.items()}
        # The id each node held was answered under, by its ``id``: a node given another since is gone from under the old.
        self._id_of = {id(node): node.node_id for node in in_graph.nodes()}
        for touched in (in_graph.touched, in_graph.judged, in_graph.edge_index.parents_touched):
            touched.take(_ANSWERED)

    def changes(self, touched: dict[int, Node] | None, answering: list[Node]) -> PracticeChanges:
        """What changed since the last answer among the nodes touched, every node when touched is none, and answering,
        the nodes that answer another's facts; kept as the answer."""
        in_graph = self._in_graph
        judged = in_graph.judged.take(_ANSWERED)
        parents = in_graph.edge_index.parents_touched.take(_ANSWERED)
        everything = [in_graph.root, *in_graph.nodes()] if None in (touched, judged, parents) else None
        asked = {id(node): node for node in everything} if everything is not None else {**touched, **{id(node): node for node in answering}}
        gone, nodes = self._nodes_changed(asked, everything is not None)
        dropped_edges, edges = self._edges_changed(everything or list(parents.values()), everything is not None)
        violations = self._violations_changed(everything or list(judged.values()), gone, nodes)
        facts = in_graph.root.facts
        root_facts = RootFactsChange.between(self._root_facts, facts)
        self._root_facts = facts
        return PracticeChanges.from_fields(gone, nodes, dropped_edges, edges, violations, root_facts)

    def _nodes_changed(self, touched: dict[int, Node | NodeLetGo], is_every: bool) -> tuple[list[str], list[SavedNode]]:
        """The ids no node holds any more, and each node new or changed, in the order the practice holds them, of
        touched, each by the ``id`` it had: a node let go of may be given as what is kept of it (*NodeLetGo*)."""
        asked = set(self._prints) if is_every else set()
        for key, node in touched.items():
            asked.update(node_id for node_id in (node.node_id, self._id_of.pop(key, None)) if node_id is not None)
        changed: dict[str, SavedNode] = {}
        gone: list[str] = []
        for node_id in asked:
            node = self._held(node_id)
            if node is None:
                if self._prints.pop(node_id, None) is not None:
                    gone.append(node_id)
                continue
            self._id_of[id(node)] = node.node_id
            now = SavedNode.from_node(node)
            printed = _printed(now.record)
            if self._prints.get(node_id) != printed:
                changed[node_id] = now
                self._prints[node.node_id] = printed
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
            now: dict[str, list[Edge[Node]]] = {}
            for edge in edges.values():
                now.setdefault(edge.kind, []).append(edge)
            printed = {kind: self._edges_printed(group) for kind, group in now.items()}
            for kind in {**before, **now}:
                gone, again = self._group_changed(kind, node_id, before.get(kind), now.get(kind, []), printed.get(kind, []))
                dropped.extend(gone)
                held_again.update(again)
            if now:
                self._edges[node_id] = {kind: self._group_of(group, printed[kind]) for kind, group in now.items()}
        kinds = dict.fromkeys(edge.kind for edge in held_again.values())
        in_order = [held_again[id(edge)] for kind in index.kinds if kind in kinds for edge in index.of(kind) if id(edge) in held_again]
        return dropped, in_order

    def _group_changed(self, kind: str, parent: str, before: tuple[tuple[str, ...], tuple[int, ...]] | None, now: list[Edge[Node]], printed: list[int]) -> tuple[list[tuple[str, str, str]], dict[int, Edge[str]]]:
        """Of one kind's edges leaving the node parent names: the keys to drop, and the edges to hold again by the ``id``
        of each; before, the ids of the nodes they reached when answered last, with each edge's fingerprint."""
        held = dict(zip(*before)) if before else {}
        wanted = [edge.child.node_id for edge in now]
        kept = set(wanted)
        gone = [(kind, parent, child) for child in held if child not in kept]
        if wanted != [child for child in held if child in kept] + [child for child in wanted if child not in held]:
            return [*gone, *((kind, parent, child) for child in wanted if child in held)], {id(edge): edge.saved for edge in now}
        changed = [edge for edge, print_now in zip(now, printed) if held.get(edge.child.node_id) != print_now]
        return [*gone, *((kind, parent, edge.child.node_id) for edge in changed if edge.child.node_id in held)], {id(edge): edge.saved for edge in changed}

    def _group_of(self, edges: list[Edge[Node]], printed: list[int]) -> tuple[tuple[str, ...], tuple[int, ...]]:
        """One kind's edges leaving one node as the answer keeps them: the ids of the nodes they reach, in order, and the
        fingerprint of each."""
        return tuple(edge.child.node_id for edge in edges), tuple(printed)

    def _edges_printed(self, edges: list[Edge[Node]]) -> list[int]:
        """The fingerprint of each of edges: of its type's place and display, and of its facts when it keeps any."""
        printed = []
        for edge in edges:
            shown = (edge.type.order, edge.type.display)
            if edge.facts:
                printed.append(hash((*shown, edge.facts_compared)))
                continue
            factless = self._factless.get(shown)
            if factless is None:
                factless = self._factless[shown] = hash((*shown, ()))
            printed.append(factless)
        return printed

    def _keeps(self, edge: Edge[Node]) -> bool:
        """Whether a saved graph keeps edge: neither end is of a type loaded only when asked for."""
        return not any(end.practice is not None and end.practice.reading.is_on_demand(end.type) for end in (edge.parent, edge.child))

    def _violations_changed(self, judged: Iterable[Node], gone: list[str], nodes: list[SavedNode]) -> dict[str, list[Violation]]:
        """Each node held whose violations changed, with those it has now. A node new or changed is given its violations
        again, since a node of another type carries other rules."""
        for node_id in gone:
            self._violation_prints.pop(node_id, None)
        hit = {node.node_id for node in nodes}
        held_now: dict[str, list[Violation]] = {}
        for node_id in hit | {node.node_id for node in judged}:
            node = self._held(node_id)
            now = held_now[node_id] = node.violations if node is not None else []
            printed = self._violations_printed(now) if now else None
            if printed != self._violation_prints.get(node_id):
                hit.add(node_id)
            if printed is None:
                self._violation_prints.pop(node_id, None)
            else:
                self._violation_prints[node_id] = printed
        return {node_id: held_now[node_id] for node_id in sorted(hit) if node_id in self._prints}

    def _violations_printed(self, violations: list[Violation]) -> int:
        """The fingerprint of a node's violations, as a saved graph writes them."""
        return _printed([data_of(violation) for violation in violations])

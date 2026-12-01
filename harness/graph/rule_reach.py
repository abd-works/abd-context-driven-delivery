"""The nodes a refresh's change reaches, whose node rules the refresh checks again: CDR 0005, build step 6
(harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node

# An edge as the reach compares it: the ids of its two nodes, its kind, and its facts as text.
EdgeKey = tuple[int, str, int, str]


class RuleReach:
    """What a node rule can read changed for these nodes, so a refresh checks their rules again and leaves every other
    node with the violations found on it before. A node rule reads its node's facts and place, and the nodes one edge
    away; a fact a node does not hold itself it reads from the nearest node above it. So the change reaches each node
    read now, each node at either end of an edge that went, came or changed its facts, which takes in the nodes one edge
    away from those dropped, before the change, and from those read now, after it, each node whose facts or place
    changed with the nodes one edge away from it, and each node below one of those that reads a changed fact from it.
    Made before a refresh forgets its files, it keeps the graph as it was, the dropped nodes among it, until the refresh
    is checked."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._nodes_before = self._nodes()
        self._records_before = {id(node): self._record(node) for node in self._nodes_before}
        self._edges_before = self._edges()
        # The edges as they were: their nodes stay alive, so no node read now takes the id of one dropped.
        self._keys_before = {self._key(edge) for edge in self._edges_before}

    def reached(self) -> set[int]:
        """The ids of the nodes the graph holds now that the change reaches."""
        edges = self._edges()
        changed = {self._key(edge) for edge in edges} ^ self._keys_before
        reached = {end for parent, _kind, child, _facts in changed for end in (parent, child)}
        moved = {id(node): node for node in self._nodes() if self._records_before.get(id(node)) != self._record(node)}
        reached |= moved.keys()
        reached |= {id(edge.parent if id(edge.child) in moved else edge.child) for edge in edges if id(edge.parent) in moved or id(edge.child) in moved}
        return reached | self._inheriting(moved, edges)

    def _inheriting(self, moved: dict[int, Node], edges: list[Edge]) -> set[int]:
        """Each node a direct edge hangs below a moved node, however deep, that reads one of the facts that changed there
        from it, since it holds no fact of that name itself."""
        children: dict[int, list[Node]] = {}
        for edge in edges:
            if edge.display == "direct":
                children.setdefault(id(edge.parent), []).append(edge.child)
        found: set[int] = set()
        waiting = [(node, self._changed_facts(node)) for node in moved.values()]
        while waiting:
            node, facts = waiting.pop()
            for child in children.get(id(node), []):
                inherited = {fact for fact in facts if not child.has_fact(fact)}
                if inherited and id(child) not in found:
                    found.add(id(child))
                    waiting.append((child, inherited))
        return found

    def _changed_facts(self, node: Node) -> set[str]:
        """The names of the facts of node that differ from those it held before the change; none for a node read now."""
        before = self._records_before.get(id(node))
        if before is None:
            return set()
        held, now = json.loads(before)[3], json.loads(self._record(node))[3]
        return {fact for fact in held.keys() | now.keys() if held.get(fact) != now.get(fact)}

    def _nodes(self) -> list[Node]:
        return [node for practice in self._graph.practices.opened.values() for node in practice.reading.in_graph.nodes()]

    def _edges(self) -> list[Edge]:
        return [edge for practice in self._graph.practices.opened.values() for edge in practice.reading.in_graph.edge_index.of()]

    def _key(self, edge: Edge) -> EdgeKey:
        return (id(edge.parent), edge.kind, id(edge.child), json.dumps(edge.facts, sort_keys=True, default=str))

    def _record(self, node: Node) -> str:
        """What a node rule reads of the node itself: its place and its facts, as text."""
        source = node.source
        return json.dumps([source.file, source.start_line, source.end_line, node.facts], sort_keys=True, default=str)

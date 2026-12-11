"""The nodes a refresh's change reaches, whose node rules the refresh checks again, and the checks over a whole practice
it runs again: CDR 0005, build step 6 (harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

from __future__ import annotations

import json
from functools import cached_property
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node
    from harness.graph.practice_rule import PracticeGraphRule
    from harness.guidance.guidance import PracticeGuidance

# An edge as the reach compares it: the ids of its two nodes, its kind, and its facts as text.
EdgeKey = tuple[int, str, int, tuple]
# What writes a node's record as text: made once, and without the check for a value holding itself, which facts read
# from files never do, since every node of the graph is written twice a refresh (card 6f44516a7acf).
_RECORD_TEXT = json.JSONEncoder(sort_keys=True, default=str, check_circular=False)


class RuleReach:
    """What a rule can read changed, so a refresh checks again only the rules the change reaches and leaves every other
    node with the violations found on it before. A node rule reads its node's facts and place, and the nodes one edge
    away; a fact a node does not hold itself it reads from the nearest node above it. So the change reaches each node
    read now, each node at either end of an edge that went, came or changed its facts, which takes in the nodes one edge
    away from those dropped, before the change, and from those read now, after it, each node whose facts or place
    changed with the nodes one edge away from it, and each node below one of those that reads a changed fact from it.
    A check over a whole practice that declares the facts it reads (``reads_facts``) is reached when one of them changed
    on a node of the practice, or a node of its types came, went or moved. Made before a refresh forgets its files, it
    keeps the graph as it was, the dropped nodes among it, until the refresh is checked, and works out what the change
    reached the first time it is asked, once the refresh has read its files."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        # Each open practice's nodes as they were.
        self._held_before = {practice: practice.reading.in_graph.nodes() for practice in graph.practices.opened.values()}
        self._records_before = {id(node): self._record(node) for nodes in self._held_before.values() for node in nodes}
        # Each open practice's edges as they were.
        self._edges_before_of = {practice: practice.reading.in_graph.edge_index.of() for practice in graph.practices.opened.values()}
        self._edges_before = [edge for edges in self._edges_before_of.values() for edge in edges]
        # Each edge's key as it was, by the edge's id: their nodes stay alive, so no node read now takes the id of one
        # dropped. Each edge is keyed once as it was and once as it is now (``_keys_now``): keying it again for each
        # question asked keyed 1.8 million edges a one-file refresh on this repository (card 2f5349326f11).
        self._key_before_of = {id(edge): self._key(edge) for edge in self._edges_before}
        self._keys_before = set(self._key_before_of.values())
        # What changed in each practice a check over the whole of it asked about.
        self._changed_in: dict[PracticeGuidance, _PracticeReach] = {}

    @cached_property
    def reached(self) -> set[int]:
        """The ids of the nodes the graph holds now that the change reaches."""
        edges = self._edges()
        reached = {end for parent, _kind, child, _facts in self._changed_keys for end in (parent, child)}
        moved = self._moved
        reached |= moved.keys()
        reached |= {id(edge.parent if id(edge.child) in moved else edge.child) for edge in edges if id(edge.parent) in moved or id(edge.child) in moved}
        return reached | self._inheriting(moved, edges)

    def changes(self, practice: PracticeGuidance) -> bool:
        """Whether the change reached what practice holds: a node of it came, went, or holds another place or other
        facts, or an edge it keeps came, went or changed its facts. A practice it did not reach holds what it held, so
        its explorer tree, placed from its nodes and edges, stays as it was."""
        now = practice.reading.in_graph.nodes()
        if {id(node) for node in now} != {id(node) for node in self._held_before.get(practice, [])}:
            return True
        moved = self._moved
        if any(id(node) in moved for node in now):
            return True
        changed = self._changed_keys
        if any(self._key_before_of[id(edge)] in changed for edge in self._edges_before_of.get(practice, [])):
            return True
        return any(self._key_now(edge) in changed for edge in practice.reading.in_graph.edge_index.of())

    def left(self, node: Node) -> bool:
        """Whether the change left node as it was: held before, in the same place, with the same facts."""
        return id(node) in self._records_before and id(node) not in self._moved

    def left_edge(self, edge: Edge) -> bool:
        """Whether the change left edge as it was: held before, between the same nodes, with the same facts."""
        key = self._key_now(edge)
        return key in self._keys_before and key not in self._changed_keys

    def reaches(self, check: PracticeGraphRule, practice: PracticeGuidance) -> bool:
        """Whether the change reaches what check reads over the whole of practice: always for a check that declares no
        facts; else when one of the facts it reads changed on a node of the practice, or a node of its types came, went or
        moved."""
        if check.reads_facts is None:
            return True
        changed = self._changed_in.get(practice)
        if changed is None:
            changed = self._changed_in[practice] = self._change_of(practice)
        return changed.reaches(check)

    def _change_of(self, practice: PracticeGuidance) -> _PracticeReach:
        """What changed in practice: the types of its nodes that came, went or moved, or now hang below another node, and
        the names of the facts that changed on its nodes, with every fact a node that came or went holds."""
        now = practice.reading.in_graph.nodes()
        held_now = {id(node) for node in now}
        came_or_went = [node for node in self._held_before.get(practice, []) if id(node) not in held_now]
        came_or_went += [node for node in now if id(node) not in self._records_before]
        hung_again = {edge.child.type for edge in self._changed_edges if edge.display == "direct"}
        changed = _PracticeReach({node.type for node in came_or_went} | hung_again, {fact for node in came_or_went for fact in node.facts})
        for node in now:
            if id(node) in self._moved and id(node) in self._records_before:
                changed.take(node, self._changed_facts(node))
        return changed

    @cached_property
    def _changed_keys(self) -> set[EdgeKey]:
        """The edges that went, came or changed their facts, as the reach compares them."""
        return set(self._keys_now.values()) ^ self._keys_before

    @cached_property
    def _keys_now(self) -> dict[int, EdgeKey]:
        """Each edge's key as it is now, once the refresh has read its files, by the edge's id."""
        return {id(edge): self._key(edge) for edge in self._edges()}

    def _key_now(self, edge: Edge) -> EdgeKey:
        known = self._keys_now.get(id(edge))
        return known if known is not None else self._key(edge)

    @cached_property
    def _changed_edges(self) -> list[Edge]:
        """The edges that went, came or changed their facts, as they were and as they are now."""
        changed = self._changed_keys
        before = [edge for edge in self._edges_before if self._key_before_of[id(edge)] in changed]
        return before + [edge for edge in self._edges() if self._key_now(edge) in changed]

    @cached_property
    def _moved(self) -> dict[int, Node]:
        """Each node the graph holds now whose place or facts are not those it held before, by its id: every node read now
        among them."""
        nodes = [node for practice in self._graph.practices.opened.values() for node in practice.reading.in_graph.nodes()]
        return {id(node): node for node in nodes if self._records_before.get(id(node)) != self._record(node)}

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

    def _edges(self) -> list[Edge]:
        return [edge for practice in self._graph.practices.opened.values() for edge in practice.reading.in_graph.edge_index.of()]

    def _key(self, edge: Edge) -> EdgeKey:
        """What tells edge apart as the reach compares edges: its ends, its kind and its facts. The facts are a tuple of
        each name with its values, since nearly every edge holds none and writing each edge's facts as text took seconds
        on a large graph (card 60058fc5eccd); a fact holding a value no tuple can hold is compared as its text."""
        return (id(edge.parent), edge.kind, id(edge.child), _facts_key(edge.facts) if edge.facts else ())

    def _record(self, node: Node) -> str:
        """What a rule reads of the node itself: its place and its facts, as text."""
        source = node.source
        return _RECORD_TEXT.encode([source.file, source.start_line, source.end_line, node.facts])


def _facts_key(facts: dict) -> tuple:
    """facts as a value that compares equal only to the same facts: each name, in order, with its values."""
    try:
        key = tuple(sorted((name, tuple(values)) for name, values in facts.items()))
        hash(key)
        return key
    except TypeError:
        return (json.dumps(facts, sort_keys=True, default=str),)


class _PracticeReach:
    """What a refresh changed in one practice, as a check over the whole of it reads: the types of the nodes that came,
    went or moved, and the names of the facts that changed."""

    def __init__(self, types: set[str], facts: set[str]) -> None:
        self.types = types
        self.facts = facts

    def take(self, node: Node, changed_facts: set[str]) -> None:
        """Count node, kept from before, whose facts of changed_facts changed, or whose place did when none did."""
        self.facts |= changed_facts
        if not changed_facts:
            self.types.add(node.type)

    def reaches(self, check: PracticeGraphRule) -> bool:
        """Whether a fact check reads changed, or a node of its types came, went or moved."""
        return bool(self.types.intersection(check.node_types) or self.facts & (check.reads_facts or frozenset()))

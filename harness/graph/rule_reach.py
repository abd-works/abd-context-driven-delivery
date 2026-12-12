"""The nodes a refresh's change reaches, whose node rules the refresh checks again, and the checks over a whole practice
it runs again: CDR 0005, build step 6 (harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

from __future__ import annotations

import itertools
import json
from functools import cached_property
from typing import TYPE_CHECKING

from harness.graph.edge import CAME, WENT

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node
    from harness.graph.practice_rule import PracticeGraphRule
    from harness.guidance.guidance import PracticeGuidance

# An edge as the reach compares it: the ids of its two nodes, its kind, and its facts as text.
EdgeKey = tuple[str, str, str, tuple]
# What writes a node's record as text: made once, and without the check for a value holding itself, which facts read
# from files never do, since every node of the graph is written twice a refresh (card 6f44516a7acf).
_RECORD_TEXT = json.JSONEncoder(sort_keys=True, default=str, check_circular=False)
# Numbers each refresh's reach, so what a reading worked out for one refresh is told from what it worked out for another.
_REFRESHES = itertools.count(1)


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
        self.number = next(_REFRESHES)
        opened = list(graph.practices.opened.values())
        # Each open practice's nodes as they were.
        self._held_before = {practice: practice.reading.in_graph.nodes() for practice in opened}
        self._records_before = {id(node): self._record(node) for nodes in self._held_before.values() for node in nodes}
        # Each open practice's edges are compared through the log its edge index keeps from now until the refresh is
        # checked, not by keying every edge before and after it (card 2f5349326f11).
        for practice in opened:
            practice.reading.in_graph.edge_index.keep_log()
        # What changed in each practice a check over the whole of it asked about.
        self._changed_in: dict[PracticeGuidance, _PracticeReach] = {}
        # Each practice's nodes read again the same as the nodes they replace (``same_again``).
        self._same_again: dict[PracticeGuidance, list[tuple[Node, Node]]] = {}
        # The names of the facts set to another value on a node each practice held before, while the refresh reads
        # (``setting_fact``).
        self._facts_set: dict[PracticeGuidance, set[str]] = {}
        # Each practice's log of edges once the refresh is checked and the logs are taken (``_changed_keys``): none for a
        # practice whose log could not keep its edges.
        self._taken_logs: dict[PracticeGuidance, list | None] = {}
        # What the refresh changed in each practice, as its checks over the whole practice weigh it (``checked_change``).
        self._checked: dict[PracticeGuidance, ChangeSoFar] = {}

    @cached_property
    def reached(self) -> set[int]:
        """The ids of the nodes the graph holds now that the change reaches."""
        reached = {id(end) for edge in self._changed_edges for end in (edge.parent, edge.child)}
        moved = self._moved
        reached |= moved.keys()
        for node in moved.values():
            reached |= {id(edge.parent if edge.child is node else edge.child) for edge in self._edges_touching(node)}
        return reached | self._inheriting(moved)

    def changes(self, practice: PracticeGuidance) -> bool:
        """Whether the change reached what practice holds: a node of it came, went, or holds another place or other
        facts, or an edge it keeps came, went or changed its facts. A practice it did not reach holds what it held, so
        its explorer tree, placed from its nodes and edges, stays as it was. The first ask ends every practice's log of
        edges, which the refresh asks once it has read its files."""
        changed_keys = self._changed_keys
        now = practice.reading.in_graph.nodes()
        if {id(node) for node in now} != {id(node) for node in self._held_before.get(practice, [])}:
            return True
        moved = self._moved
        if any(id(node) in moved for node in now):
            return True
        return bool(changed_keys) and bool(self._changed_of.get(practice, True))

    def left(self, node: Node) -> bool:
        """Whether the change left node as it was: held before, in the same place, with the same facts."""
        return id(node) in self._records_before and id(node) not in self._moved

    def left_edge(self, edge: Edge) -> bool:
        """Whether the change left edge as it was: held before, between the same nodes, with the same facts. An edge
        its practice's log never names was there before and is there still."""
        key = edge.compared_as()
        if key in self._changed_keys:
            return False
        first = self._first_change.get(key)
        return first is None or first == WENT

    def reaches(self, check: PracticeGraphRule, practice: PracticeGuidance) -> bool:
        """Whether the change reaches what check reads over the whole of practice: always for a check that declares no
        facts; else when one of the facts it reads changed on a node of the practice, or a node of its types came, went or
        moved."""
        if check.reads is not None:
            return check.changed_by(self.checked_change(practice), practice)
        if check.reads_facts is None:
            return True
        return self._change_in(practice).reaches(check)

    def checked_change(self, practice: PracticeGuidance) -> ChangeSoFar:
        """What the refresh changed in practice once every practice has read and every overlay written its facts, as a
        check that declares what it reads (``PracticeGraphRule.reads``) weighs it: worked out once."""
        change = self._checked.get(practice)
        if change is None:
            change = self._checked[practice] = self.so_far(practice)
        return change

    def setting_fact(self, node: Node, key: str, held: object, fact: object) -> None:
        """Note that node is about to hold fact under key in place of held: a fact set to another value on a node the
        graph held before the refresh, as a folder's imports are set again when one of its files is read again."""
        if id(node) in self._records_before and node.practice is not None and held != fact and self._means_another(held, fact):
            self._facts_set.setdefault(node.practice, set()).add(key)

    def _means_another(self, held: object, fact: object) -> bool:
        """Whether fact means another value than held as the graph saves and compares them, as text: a folder's imports
        set again as lists where a read made them tuples mean the same, and counting them as changed ran every reading
        that reads them again after a comment was added to a file (card 2f5349326f11)."""
        return _RECORD_TEXT.encode([held]) != _RECORD_TEXT.encode([fact])

    def so_far(self, practice: PracticeGuidance) -> ChangeSoFar:
        """What the refresh changed in practice by now, while its readings still read: each node it read again under
        the identity of one it dropped, paired with that one; the types of the nodes that came or went with no such
        pair; the names of the facts that differ between the two of a pair, or were set to another value on a node
        kept; and the kinds of its edges that came, went or changed their facts, none when its log could not keep them.
        Worked out again each time it is asked, since the readings change the practice as they go."""
        now = practice.reading.in_graph.nodes()
        held_now = {id(node) for node in now}
        records = self._records_before
        went = {(node.type, node.node_id): node for node in self._held_before.get(practice, []) if id(node) not in held_now}
        dropped_files = {node.source.file for node in went.values() if node.source.file}
        pairs: list[tuple[Node, Node]] = []
        types: set[str] = set()
        facts = set(self._facts_set.get(practice, ()))
        for node in now:
            if id(node) in records:
                continue
            before = went.pop((node.type, node.node_id), None)
            if before is None:
                types.add(node.type)
                continue
            pairs.append((before, node))
            facts |= self._facts_between(records[id(before)], self._record(node))
        types |= {node.type for node in went.values()}
        edge_kinds, joined_kinds = self._edge_kinds_so_far(practice)
        return ChangeSoFar(pairs, types, facts, edge_kinds, joined_kinds, dropped_files, refresh=self.number)

    def _log_of(self, practice: PracticeGuidance) -> list | None:
        """Practice's log of edges so far: the one its edges keep while the refresh reads, the one taken once it is
        checked; none when it could not keep them."""
        if practice in self._taken_logs:
            return self._taken_logs[practice]
        return practice.reading.in_graph.edge_index.logged_so_far()

    def _edge_kinds_so_far(self, practice: PracticeGuidance) -> tuple[set[str] | None, set[str] | None]:
        """The kinds of practice's edges that came, went or changed their facts so far, from its log as ``_changed_keys``
        reads it, and the kinds of those that came or went between other nodes, their facts left out, so an edge whose
        facts alone changed, as the lines an invokes edge keeps after a comment moved them, counts among the first and
        not the second; none for both when no log holds them."""
        log = self._log_of(practice)
        if log is None:
            return None, None
        first: dict[EdgeKey, str] = {}
        last: dict[EdgeKey, str] = {}
        joins_first: dict[tuple, str] = {}
        joins_last: dict[tuple, str] = {}
        for change, key, _edge in log:
            first.setdefault(key, change)
            last[key] = change
            join = key[:3]
            joins_first.setdefault(join, change)
            joins_last[join] = change
        changed = {key[1] for key, change in last.items() if first[key] == change}
        joined = {join[1] for join, change in joins_last.items() if joins_first[join] == change}
        return changed, joined

    def joins_between(self, practice: PracticeGuidance, other: PracticeGuidance) -> bool:
        """Whether an edge joining a node of practice and a node of other came or went so far, its facts aside, in the log
        of either one's edges; or either log could not keep its edges. An edge one practice makes to a node of the other
        that the refresh dropped goes with it, unless the dropped node's practice carries it to the node read again."""
        joins_first: dict[tuple, str] = {}
        joins_last: dict[tuple, str] = {}
        for held in (practice, other):
            log = self._log_of(held)
            if log is None:
                return True
            for change, key, edge in log:
                if {edge.parent.practice, edge.child.practice} == {practice, other}:
                    joins_first.setdefault(key[:3], change)
                    joins_last[key[:3]] = change
        return any(joins_first[join] == change for join, change in joins_last.items())

    def same_again(self, practice: PracticeGuidance) -> list[tuple[Node, Node]]:
        """Each node of practice the refresh dropped, with the node it read again under the same identity, in the same
        place and with the same facts: what a check over the whole practice that does not run again found on the one
        it found on the other."""
        self._change_in(practice)
        return self._same_again[practice]

    def _change_in(self, practice: PracticeGuidance) -> _PracticeReach:
        changed = self._changed_in.get(practice)
        if changed is None:
            changed = self._changed_in[practice] = self._change_of(practice)
        return changed

    def _change_of(self, practice: PracticeGuidance) -> _PracticeReach:
        """What changed in practice: the types of its nodes that came, went or moved, or now hang below another node, and
        the names of the facts that changed on its nodes, with every fact a node that came or went holds."""
        now = practice.reading.in_graph.nodes()
        held_now = {id(node) for node in now}
        went = {(node.type, node.node_id): node for node in self._held_before.get(practice, []) if id(node) not in held_now}
        came = [node for node in now if id(node) not in self._records_before]
        # A node read again under the identity of one the refresh dropped, in the same place with the same facts, did not
        # change: a refresh of one file reads each of its nodes again, and counting each as come and gone ran every
        # check over the whole practice that reads its types (card 2f5349326f11). One whose place or facts differ came
        # and went, as before.
        again = [(went.pop((node.type, node.node_id)), node) for node in came if (node.type, node.node_id) in went]
        same = [(before, node) for before, node in again if self._records_before[id(before)] == self._record(node)]
        self._same_again[practice] = same
        paired = {id(node) for _before, node in same}
        came_or_went = [*went.values(), *(before for before, node in again if id(node) not in paired), *(node for node in came if id(node) not in paired)]
        # The types at either end of an edge of the practice that came, went or changed its facts: a check over the whole
        # practice reads its edges as well as its nodes.
        changed_edges = self._changed_edges
        own = self._changed_of.get(practice, set())
        linked_again = {end.type for edge in changed_edges if edge.compared_as() in own for end in (edge.parent, edge.child)}
        changed = _PracticeReach({node.type for node in came_or_went} | linked_again, {fact for node in came_or_went for fact in node.facts})
        for node in now:
            if id(node) in self._moved and id(node) in self._records_before:
                changed.take(node, self._changed_facts(node))
        return changed

    @cached_property
    def _changed_keys(self) -> set[EdgeKey]:
        """The edges that went, came or changed their facts, as the reach compares them: from each practice's log, an
        edge whose first and last change are the same, since one that went and came back the same, as a link worked out
        again finds it, is where it was; every edge of a practice no log kept for, as a whole read changes them all.
        Each practice's changed keys are kept too (``_changed_of``), with the first change of each key logged."""
        changed: set[EdgeKey] = set()
        self._changed_of: dict[PracticeGuidance, set[EdgeKey]] = {}
        self._first_change: dict[EdgeKey, str] = {}
        self._logged_edges: list[Edge] = []
        for practice in self._graph.practices.opened.values():
            index = practice.reading.in_graph.edge_index
            log = self._taken_logs[practice] = index.take_log()
            if log is None:
                edges = index.of()
                own = {edge.compared_as() for edge in edges}
                self._logged_edges.extend(edges)
                self._first_change.update((key, CAME) for key in own)
            else:
                last: dict[EdgeKey, str] = {}
                for change, key, edge in log:
                    self._first_change.setdefault(key, change)
                    last[key] = change
                    self._logged_edges.append(edge)
                own = {key for key, change in last.items() if self._first_change[key] == change}
            self._changed_of[practice] = own
            changed |= own
        return changed

    @cached_property
    def _changed_edges(self) -> list[Edge]:
        """The edges that went, came or changed their facts, as they were and as they are now."""
        changed = self._changed_keys
        seen: set[int] = set()
        found: list[Edge] = []
        for edge in self._logged_edges:
            if id(edge) not in seen and edge.compared_as() in changed:
                seen.add(id(edge))
                found.append(edge)
        return found

    @cached_property
    def _moved(self) -> dict[int, Node]:
        """Each node the graph holds now whose place or facts are not those it held before, by its id: every node read now
        among them."""
        nodes = [node for practice in self._graph.practices.opened.values() for node in practice.reading.in_graph.nodes()]
        return {id(node): node for node in nodes if self._records_before.get(id(node)) != self._record(node)}

    def _edges_touching(self, node: Node) -> list[Edge]:
        """Every edge, in any open practice, leaving or reaching node."""
        found: list[Edge] = []
        for practice in self._graph.practices.opened.values():
            index = practice.reading.in_graph.edge_index
            found.extend(index.leaving(node))
            found.extend(index.reaching(node))
        return found

    def _inheriting(self, moved: dict[int, Node]) -> set[int]:
        """Each node a direct edge hangs below a moved node, however deep, that reads one of the facts that changed there
        from it, since it holds no fact of that name itself."""
        indexes = [practice.reading.in_graph.edge_index for practice in self._graph.practices.opened.values()]
        found: set[int] = set()
        waiting = [(node, self._changed_facts(node)) for node in moved.values()]
        while waiting:
            node, facts = waiting.pop()
            if not facts:
                continue
            for child in (child for index in indexes for child in index.direct_children(node)):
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
        return self._facts_between(before, self._record(node))

    def _facts_between(self, before: str, now: str) -> set[str]:
        """The names of the facts that differ between two records of a node (``_record``)."""
        held, now_held = json.loads(before)[3], json.loads(now)[3]
        return {fact for fact in held.keys() | now_held.keys() if held.get(fact) != now_held.get(fact)}

    def _record(self, node: Node) -> str:
        """What a rule reads of the node itself: its place and its facts, as text."""
        source = node.source
        return _RECORD_TEXT.encode([source.file, source.start_line, source.end_line, node.facts])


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


class ChangeSoFar:
    """What a refresh changed in one practice while its readings still read (``RuleReach.so_far``), for a reading that
    works a fact out over the whole practice to tell whether what it reads changed: each node read again with the node
    of the same identity it replaces, the types of the nodes that came or went with no such pair, the names of the facts
    that changed, the kinds of the edges that changed, none for every kind, the kinds of those that join other nodes now
    (a reading that reads no edge facts asks only these), and the files the nodes it dropped were read from."""

    def __init__(
        self,
        pairs: list[tuple[Node, Node]],
        types: set[str],
        facts: set[str],
        edge_kinds: set[str] | None,
        joined_kinds: set[str] | None,
        dropped_files: set[str],
        refresh: int = 0,
    ) -> None:
        self.pairs = pairs
        self.types = types
        self.facts = facts
        self.edge_kinds = edge_kinds
        self.dropped_files = dropped_files
        # The number of the refresh that made the change (``RuleReach.number``), so what a reading worked out for one
        # refresh is told from what it worked out for another; 0 for none.
        self.refresh = refresh
        # The kinds of the edges that came or went between other nodes, an edge whose facts alone changed left out; none
        # for every kind, as edge_kinds.
        self.joined_kinds = joined_kinds

    def reaches(self, types: frozenset[str], facts: frozenset[str], edge_kinds: frozenset[str]) -> bool:
        """Whether a node of one of types came or went, one of facts changed, or an edge of one of edge_kinds did."""
        if self.edge_kinds is None or self.edge_kinds & edge_kinds:
            return True
        return bool(self.types & types or self.facts & facts)

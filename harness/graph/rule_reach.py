"""The nodes a refresh's change reaches, whose node rules the refresh checks again, and the checks over a whole practice
it runs again: CDR 0005, build step 6 (harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

from __future__ import annotations

import itertools
import json
from collections import ChainMap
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
    A check over a whole practice that declares what it reads (``PracticeGraphRule.reads``) is reached when what the
    refresh changed in the practice reaches that (``checked_change``). Made before a refresh forgets its files, it
    keeps the graph as it was, the dropped nodes among it, until the refresh is checked, and works out what the change
    reached the first time it is asked, once the refresh has read its files."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self.number = next(_REFRESHES)
        opened = list(graph.practices.opened.values())
        # Each open practice's nodes as they were.
        self._held_before = {practice: practice.reading.in_graph.nodes() for practice in opened}
        # Each node's place as it was, by its id: its record (``_record``), its facts as text, is taken only of a node
        # whose facts a reading sets (``setting_fact``), just before it does, since every write of a fact goes through
        # the node (``Node.set_fact``, ``keep_fact``, ``forget_fact``); recording every node's facts before and after a
        # refresh took most of half a second on a graph of 100,000 nodes (card 2f5349326f11).
        # Kept by each practice from one refresh to the next (*PlacesHeld*).
        self._places_before = ChainMap(*(practice.reading.in_graph.places.before() for practice in opened))
        # Each open practice's root, by its id: no list of nodes holds it, so it has no place kept, but a reading keeps
        # facts about the practice as a whole there, such as the imports of a script in no folder, which a check over the
        # whole practice reads (card 81a03d844366).
        self._roots = {id(practice.reading.in_graph.root): practice for practice in opened if practice.reading.in_graph.is_open}
        # The record of each node held before whose facts a reading set, taken before the first of them, with the node.
        self._records_before: dict[int, str] = {}
        self._recorded: dict[PracticeGuidance, list[Node]] = {}
        # Each open practice's edges are compared through the log its edge index keeps from now until the refresh is
        # checked, not by keying every edge before and after it (card 2f5349326f11).
        # So are the nodes that came and went, through the log each practice's nodes keep (``PracticeNodes.keep_node_log``).
        for practice in opened:
            practice.reading.in_graph.edge_index.keep_log()
            practice.reading.in_graph.keep_node_log()
        # The names of the facts set to another value on a node each practice held before, while the refresh reads
        # (``setting_fact``).
        self._facts_set: dict[PracticeGuidance, set[str]] = {}
        # The nodes that answer each node's facts as their own, by its id, found the first time a fact is set on it.
        self._answers: dict[int, list[Node]] = {}
        # Each practice's log of edges once the refresh is checked and the logs are taken (``_changed_keys``): none for a
        # practice whose log could not keep its edges.
        self._taken_logs: dict[PracticeGuidance, list | None] = {}
        # Each practice's log of nodes, taken with its log of edges: none for a practice whose log could not keep them.
        self._taken_node_logs: dict[PracticeGuidance, list | None] = {}
        # What the refresh changed in each practice, as its checks over the whole practice weigh it (``checked_change``).
        self._checked: dict[PracticeGuidance, ChangeSoFar] = {}
        # How many facts a reading was about to set on any node so far (``setting_fact``), which with the graph's count
        # of changes tells whether a practice's change so far is still the one worked out last (``so_far``).
        self._facts_noted = 0
        self._so_far: dict[PracticeGuidance, tuple[tuple[int, int], ChangeSoFar]] = {}

    @cached_property
    def reached(self) -> set[int]:
        """The ids of the nodes the graph holds now that the change reaches."""
        return set(self.reached_nodes)

    @cached_property
    def reached_nodes(self) -> dict[int, Node]:
        """The nodes the change reaches (``reached``), by their ids, so a practice checks them without walking every node
        it holds to find them: walking every node of every practice took 0.19 s of an after-edit check of one file on
        this repository (card bdf717056bba). A node is among them as the change left it: a practice checks only those it
        holds still."""
        reached = {id(end): end for edge in self._changed_edges for end in (edge.parent, edge.child)}
        moved = self._moved
        reached.update(moved)
        for node in moved.values():
            for edge in self._edges_touching(node):
                other = edge.parent if edge.child is node else edge.child
                reached[id(other)] = other
        reached.update(self._inheriting(moved))
        return reached

    def changes(self, practice: PracticeGuidance) -> bool:
        """Whether the change reached what practice holds: a node of it came, went, or holds another place or other
        facts, or an edge it keeps came, went or changed its facts. A practice it did not reach holds what it held, so
        its explorer tree, placed from its nodes and edges, stays as it was. The first ask ends every practice's log of
        edges, which the refresh asks once it has read its files."""
        changed_keys = self._changed_keys
        came, went = self._came_and_went(practice)
        if came or went:
            return True
        if self._moved_of.get(practice):
            return True
        return bool(changed_keys) and bool(self._changed_of.get(practice, True))

    def _came_and_went(self, practice: PracticeGuidance) -> tuple[list[Node], list[Node]]:
        """The nodes practice holds now that it did not hold before, and those it held before that it holds no longer:
        read from its log of nodes (``PracticeNodes.keep_node_log``), a node's last change saying whether it is held,
        else from every node it holds now and held before. What a reading or a check does with them is the same in any
        order."""
        places = self._places_before
        log = self._node_log_of(practice)
        if log is None:
            now = practice.reading.in_graph.nodes()
            held_now = {id(node) for node in now}
            return [node for node in now if id(node) not in places], [node for node in self._held_before.get(practice, []) if id(node) not in held_now]
        last: dict[int, tuple[str, Node]] = {}
        for change, node in log:
            last[id(node)] = (change, node)
        came = [node for change, node in last.values() if change == CAME and id(node) not in places]
        went = [node for change, node in last.values() if change == WENT and id(node) in places]
        return came, went

    def _node_log_of(self, practice: PracticeGuidance) -> list | None:
        """Practice's log of nodes so far: the one its nodes keep while the refresh reads, the one taken once it is
        checked; none when it could not keep them."""
        if practice in self._taken_node_logs:
            return self._taken_node_logs[practice]
        return practice.reading.in_graph.node_log_so_far()

    def facts_set_on(self, node: Node) -> bool:
        """Whether a reading set a fact on node, held before the refresh, since the refresh began, or on a node whose facts
        it answers as its own (``PracticeReading.nodes_answering_facts_of``)."""
        return id(node) in self._records_before

    def facts_set_in(self, practice: PracticeGuidance) -> bool:
        """Whether a reading set a fact to another value on a node practice held before the refresh, since the refresh
        began, or on a node whose facts one of practice's answers as its own."""
        return bool(self._facts_set.get(practice))

    def facts_set_of(self, practice: PracticeGuidance) -> frozenset[str]:
        """The names of the facts a reading set to another value on a node practice held before the refresh, since the
        refresh began (``facts_set_in``)."""
        return frozenset(self._facts_set.get(practice, ()))

    def reaches(self, check: PracticeGraphRule, practice: PracticeGuidance) -> bool:
        """Whether the change reaches what check reads over the whole of practice: always for a check that declares
        nothing it reads (``PracticeGraphRule.reads``); else when what the refresh changed there reaches its declaration."""
        return check.changed_by(self.checked_change(practice), practice)

    def checked_change(self, practice: PracticeGuidance) -> ChangeSoFar:
        """What the refresh changed in practice once every practice has read and every overlay written its facts, as a
        check that declares what it reads (``PracticeGraphRule.reads``) weighs it: worked out once."""
        change = self._checked.get(practice)
        if change is None:
            change = self._checked[practice] = self.so_far(practice)
        return change

    def setting_fact(self, node: Node, key: str, held: object, fact: object) -> None:
        """Note that node is about to hold fact under key in place of held: a fact set to another value on a node the
        graph held before the refresh, as a folder's imports are set again when one of its files is read again. A fact set
        on a practice's root is counted among the facts set in that practice (``facts_set_of``), so a check over the whole
        practice that reads it runs again; the root is no node a node rule checks, so it is not recorded for the reach."""
        self._facts_noted += 1
        root_of = self._roots.get(id(node))
        if root_of is not None:
            self._count_set(root_of, key, held, fact)
            return
        if id(node) not in self._places_before:
            return
        for setting in [node, *self._answering(node)]:
            if id(setting) not in self._records_before:
                self._records_before[id(setting)] = self._record(setting)
                self._recorded.setdefault(setting.practice, []).append(setting)
            if setting.practice is not None:
                self._count_set(setting.practice, key, held, fact)

    def _count_set(self, practice: PracticeGuidance, key: str, held: object, fact: object) -> None:
        """Count key among the facts set in practice when fact means another value than held. A key counted already is
        not compared again: UX keeps each link a read finds reaching nothing on its root, one entry longer each time,
        and comparing the whole list as text at each of 1,000 settings took 0.77 s of an epic's rename (card
        c03d9fe96bb4, sample lock-c03d sample-epic-rename)."""
        counted = self._facts_set.setdefault(practice, set())
        if key not in counted and held != fact and self._means_another(held, fact):
            counted.add(key)

    def _answering(self, node: Node) -> list[Node]:
        """Each node held before that answers node's facts as its own (``PracticeReading.nodes_answering_facts_of``),
        so a fact set on node changes it too, or is copied onto it by its practice's next read: a DDD building block a
        build holds as the class it is, whose facts a refresh's read of a file it calls sets
        (graph_incremental_heavy_spec, renaming a TypeScript file). Found once for each node, from what each practice
        keeps by node: walking every edge touching each node a fact was set on took 0.2 s of a body edit's refresh on
        this repository (card 2f5349326f11)."""
        found = self._answers.get(id(node))
        if found is None:
            answering = (end for practice in self._graph.practices.opened.values() for end in practice.reading.nodes_answering_facts_of(node))
            found = self._answers[id(node)] = [end for end in dict.fromkeys(answering) if id(end) in self._places_before]
        return found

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
        The readings change the practice as they go, so it is worked out again when it is asked after the graph counted a
        change (``GraphBuild.revision``: a node held or let go of, an edge recorded or dropped, a fact set) or a fact was
        about to be set on a parsed object's field, which counts none: asked two dozen times in a refresh of one file,
        over every node of the practice each time, it took a tenth of that refresh on this repository (card
        2f5349326f11)."""
        stamp = (self._graph.build.revision, self._facts_noted)
        held = self._so_far.get(practice)
        if held is not None and held[0] == stamp:
            return held[1]
        change = self._so_far_now(practice)
        self._so_far[practice] = (stamp, change)
        return change

    def _so_far_now(self, practice: PracticeGuidance) -> ChangeSoFar:
        came, gone = self._came_and_went(practice)
        went = {(node.type, node.node_id): node for node in gone}
        dropped_files = {node.source.file for node in went.values() if node.source.file}
        pairs: list[tuple[Node, Node]] = []
        types: set[str] = set()
        facts = set(self._facts_set.get(practice, ()))
        for node in came:
            before = went.pop((node.type, node.node_id), None)
            if before is None:
                types.add(node.type)
                continue
            pairs.append((before, node))
            facts |= self._facts_between(self._record_before(before), self._record(node))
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
            self._taken_node_logs[practice] = practice.reading.in_graph.take_node_log()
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
        return {key: node for moved in self._moved_of.values() for key, node in moved.items()}

    @cached_property
    def _moved_of(self) -> dict[PracticeGuidance, dict[int, Node]]:
        """The nodes of ``_moved``, by the practice that holds them."""
        return {practice: self._moved_among(self._perhaps_moved(practice)) for practice in self._graph.practices.opened.values()}

    def _perhaps_moved(self, practice: PracticeGuidance) -> list[Node]:
        """The nodes practice holds that the refresh may have moved or given other facts: each touched since it began
        (``PlacesHeld.touched_since``), and each whose facts a reading set, on itself or on the node it answers; every
        node it holds when the touched ones were too many to keep."""
        in_graph = practice.reading.in_graph
        touched = in_graph.places.touched_since()
        if touched is None:
            return in_graph.nodes()
        recorded = [node for node in self._recorded.get(practice, []) if in_graph.holds_this(node)]
        return list({id(node): node for node in (*touched, *recorded)}.values())

    def _moved_among(self, nodes: list[Node]) -> dict[int, Node]:
        """Those of nodes that hold another place, or other facts, than they held before, by their id: each node read
        now among them."""
        places, records = self._places_before, self._records_before
        found: dict[int, Node] = {}
        for node in nodes:
            key, source = id(node), node.source
            place = places.get(key)
            if place is None or place != (source.file, source.start_line, source.end_line) or (key in records and records[key] != self._record(node)):
                found[key] = node
        return found

    def _edges_touching(self, node: Node) -> list[Edge]:
        """Every edge, in any open practice, leaving or reaching node."""
        found: list[Edge] = []
        for practice in self._graph.practices.opened.values():
            index = practice.reading.in_graph.edge_index
            found.extend(index.leaving(node))
            found.extend(index.reaching(node))
        return found

    def _inheriting(self, moved: dict[int, Node]) -> dict[int, Node]:
        """Each node a direct edge hangs below a moved node, however deep, that reads one of the facts that changed there
        from it, since it holds no fact of that name itself, by its id."""
        indexes = [practice.reading.in_graph.edge_index for practice in self._graph.practices.opened.values()]
        found: dict[int, Node] = {}
        waiting = [(node, self._changed_facts(node)) for node in moved.values()]
        while waiting:
            node, facts = waiting.pop()
            if not facts:
                continue
            for child in (child for index in indexes for child in index.direct_children(node)):
                inherited = {fact for fact in facts if not child.has_fact(fact)}
                if inherited and id(child) not in found:
                    found[id(child)] = child
                    waiting.append((child, inherited))
        return found

    def _changed_facts(self, node: Node) -> set[str]:
        """The names of the facts of node that differ from those it held before the change; none for a node read now."""
        before = self._records_before.get(id(node))
        if before is None:
            return set()
        return self._facts_between(before, self._record(node))

    def _record_before(self, node: Node) -> str:
        """Node's record as it was before the refresh: as taken before a reading first set one of its facts, else as it
        holds them now, since nothing set them."""
        record = self._records_before.get(id(node))
        return record if record is not None else self._record(node)

    def _facts_between(self, before: str, now: str) -> set[str]:
        """The names of the facts that differ between two records of a node (``_record``)."""
        held, now_held = json.loads(before)[3], json.loads(now)[3]
        return {fact for fact in held.keys() | now_held.keys() if held.get(fact) != now_held.get(fact)}

    def _record(self, node: Node) -> str:
        """What a rule reads of the node itself: its place and its facts, as text, without those only the practice's own
        reading reads (``PracticeReading.facts_of_the_reading``)."""
        source, unread = node.source, node.practice.reading.facts_of_the_reading
        facts = {name: fact for name, fact in node.facts.items() if name not in unread} if unread else node.facts
        return _RECORD_TEXT.encode([source.file, source.start_line, source.end_line, facts])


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

    def followed_by(self, later: ChangeSoFar) -> ChangeSoFar:
        """This change and later, made after it, as one change, standing for this change's refresh: an after-edit check
        reads its files in one build and runs their supplement overlays and rules in the builds after it (*RulesLeft*),
        and a reading asking what the refresh changed then is asked of both, as one build that read and ran the rules
        answered it."""
        edge_kinds = None if self.edge_kinds is None or later.edge_kinds is None else self.edge_kinds | later.edge_kinds
        joined_kinds = None if self.joined_kinds is None or later.joined_kinds is None else self.joined_kinds | later.joined_kinds
        return ChangeSoFar([*self.pairs, *later.pairs], self.types | later.types, self.facts | later.facts, edge_kinds, joined_kinds,
            self.dropped_files | later.dropped_files, refresh=self.refresh)

    def reaches(self, types: frozenset[str], facts: frozenset[str], joined_kinds: frozenset[str], edge_fact_kinds: frozenset[str] = frozenset()) -> bool:
        """Whether a node of one of types came or went, one of facts changed, an edge of one of joined_kinds came or went
        between other nodes, or an edge of one of edge_fact_kinds changed at all, its facts included. A reading that
        follows edges without reading their facts is not reached by an edge whose facts alone changed, as the lines a
        class's ``dependsOn`` edge keeps move when a statement is added above them (card 2f5349326f11)."""
        if self.edge_kinds is None or self.edge_kinds & edge_fact_kinds:
            return True
        if self.joined_kinds is None or self.joined_kinds & joined_kinds:
            return True
        return bool(self.types & types or self.facts & facts)

"""What the graph's tools answer with besides the graph's own objects: a node's place in the explorer tree, a node's
source, and the nodes a filter matches. Each is a NodeAnswer: it holds the node it describes and reads its data from
it, so an application outside Python reads the same objects the agent does. A node's rules are its own GraphRules, and each rule's
violations are Violations, so neither has a copy here. An explorer entry names each rule its node runs by its slug, with its
status and violations there, and the answer sends each rule's text once, however many nodes run it."""

from __future__ import annotations

import os
from collections import defaultdict
from functools import lru_cache
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Callable, Iterable, Iterator

from harness.graph.edge import Edge
from harness.graph.fidelities_disagree import FidelitiesDisagree, FidelityWarning
from harness.graph.file_texts import FileChangedOutside
from harness.graph.graph_rules_collection import GraphRule, GraphRulesCollection
from harness.graph.lines_reached import LinesReached, ReachedOn
from harness.graph.node_creation import NodeCreation
from harness.graph.node_metric import NodeMetric
from harness.graph.saved_graph import WRITTEN_IN_FACT
from harness.graph.unchecked_files import UncheckedFiles
from harness.graph.violation import Violation
from harness.installation.data_class import blank_data, data_field, data_of
from harness.markdown.markdown import link_words

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.graph_rebuilt import GraphRebuilt
    from harness.graph.node_filter import Filter
    from harness.guidance.guidance import PracticeGuidance
    from harness.guidance.rule import HeldViolation


class GraphLoaded:
    """What a load did: the saved graph read back, the working copies scanned, or the edited files read; and, when it
    opened the graph again, why, so that is never silent."""

    def __init__(self, message: str, rebuilt: GraphRebuilt | None = None) -> None:
        self._message = message
        self._rebuilt = rebuilt

    @property
    @data_field
    def message(self) -> str:
        if self._rebuilt is None:
            return self._message
        return f"{self._message} Opened the graph again: {self._rebuilt.reason}."

    @property
    @data_field
    def rebuilt_because(self) -> str:
        """Why the load opened the graph again; empty when it did not."""
        return "" if self._rebuilt is None else self._rebuilt.reason


class ExplorerTrees:
    """The explorer trees a view of a graph made current answers: each practice's tree, kept by the view's filter, and,
    when making the graph current read it whole again, why, so a rebuild is never silent."""

    def __init__(self, trees: list[ExplorerEntry], rebuilt: GraphRebuilt | None = None) -> None:
        self._trees = trees
        self._rebuilt = rebuilt
        self._open_node_ids: list[str] = []

    @property
    @data_field
    def trees(self) -> list[ExplorerEntry]:
        return list(self._trees)

    @property
    @data_field
    def rebuilt_because(self) -> str:
        """Why the graph was opened again before the trees were kept; empty when it was not."""
        return "" if self._rebuilt is None else self._rebuilt.reason

    @property
    @data_field
    def open_node_ids(self) -> list[str]:
        """The id of each node the page that read the trees shows open, as the session keeps its open nodes
        (*OpenNodes*), in the order opened; none for a read that names no page."""
        return list(self._open_node_ids)

    def opened(self, node_ids: list[str], branch_of: Callable[[str], ExplorerEntry | None]) -> ExplorerTrees:
        """These trees with node_ids the nodes the page shows open, each answered with the entries below it, read by
        branch_of where the trees left them out, so the page draws them open from this one answer. Only an entry open
        under entries open is read: nothing below a node shown closed."""
        self._open_node_ids = list(node_ids)
        shown_open = set(node_ids)
        self._trees = [tree.opened_below(shown_open, branch_of) for tree in self._trees]
        return self

    def totalled(self, totals: ViolationTotals) -> ExplorerTrees:
        """These trees with each entry's violation_total read from totals."""
        for tree in self._trees:
            tree.totalled(totals)
        return self


class ViolationTotals:
    """How many violations each node holds with every node under it, read from the violations a session counts (the
    person, 2026-12-16: "violations should show on graph nodes and aggregate up"): each counts on the node it was found
    on and on every node above it, so a parent shows what its whole branch breaks, and on the area of its practice's
    root that shows the entry below the root it climbs through, such as the Story Map, so an area shows what its
    entries break. A violation that names no node, or one the graph no longer holds, counts on its practice's root, so
    the root counts every violation the session counts of the practice, as the guidance panel's chip does."""

    def __init__(self, node_of: Callable[[str], Node | None], violations: Iterable[HeldViolation], root_of: Callable[[str], Node | None]) -> None:
        self._totals: dict[str, int] = defaultdict(int)
        # The area each entry straight under a practice's root sits in, by the entry's node id; none where it sits under
        # the root itself. Worked out once for each entry, since many violations climb through the same one.
        self._areas: dict[str, Node | None] = {}
        for violation in violations:
            node = node_of(violation.node_id) if violation.node_id else None
            self._count_up(node if node is not None else root_of(violation.practice))

    def of(self, node_id: str) -> int:
        """How many violations the node node_id and every node under it hold; 0 for a node that holds none."""
        return self._totals.get(node_id, 0)

    def _count_up(self, node: Node | None) -> None:
        # A node already counted stops the climb, so a parent chain that loops counts each node once.
        counted: set[str] = set()
        while node is not None and node.node_id not in counted:
            counted.add(node.node_id)
            self._totals[node.node_id] += 1
            parent = node.parent
            if parent is not None and parent.type == "Practice":
                area = self._area_of(parent, node)
                if area is not None:
                    self._totals[area.node_id] += 1
            node = parent

    def _area_of(self, root: Node, node: Node) -> Node | None:
        if node.node_id not in self._areas:
            area, _ = _RootAreas(root).holding_node(node)
            self._areas[node.node_id] = None if area is root else area
        return self._areas[node.node_id]


class GraphSaved:
    """Where a graph was saved; no path when no folder is loaded."""

    def __init__(self, path: str) -> None:
        self._path = path

    @property
    @data_field
    def path(self) -> str:
        return self._path


class FormatsSynched:
    """What a synch wrote: how many changes the active formats were written, the files it wrote and drew, each from the
    folder the graph was read from (``files_written``), the last position the log holds, and each
    change a format could not write, so it still waits there (``waiting``): the fidelity's format, the change's position
    and what failed on its last write, empty when it waits behind no failure of its own. How many changes each fidelity's
    format took (``formats_written``) says which format a count with no file named was: a change a format holds nothing
    of, as a story map's drawing holds no step, is taken with no file written (issue 288)."""

    def __init__(self, written: int, last_position: int, waiting: list[dict[str, object]] | None = None, files_written: list[str] | None = None,
                 stopped_waiting: list[str] | None = None, written_by_synch: list[str] | None = None, formats_written: dict[str, int] | None = None) -> None:
        self._written = written
        self._formats_written = dict(formats_written or {})
        self._last_position = last_position
        self._waiting = list(waiting or [])
        self._files_written = list(files_written or [])
        self._stopped_waiting = list(stopped_waiting or [])
        self._written_by_synch = list(written_by_synch or [])

    def letting_go(self, stopped_waiting: list[str], written_by_synch: list[str]) -> FormatsSynched:
        """This answer, of a discard in one format, with the files it had stop waiting and those the next synch writes."""
        return FormatsSynched(self._written, self._last_position, self._waiting, self._files_written, stopped_waiting, written_by_synch, self._formats_written)

    @property
    @data_field
    def stopped_waiting(self) -> list[str]:
        """Each file a discard in one format had stop waiting, as it is, since it holds the edit already."""
        return list(self._stopped_waiting)

    @property
    @data_field
    def written_by_synch(self) -> list[str]:
        """Each file that waited only with one that stopped waiting, which the next graph.synch writes."""
        return list(self._written_by_synch)

    @property
    @data_field
    def files_written(self) -> list[str]:
        return list(self._files_written)

    @property
    @data_field
    def waiting(self) -> list[dict[str, object]]:
        return list(self._waiting)

    @property
    @data_field
    def written(self) -> int:
        return self._written

    @property
    @data_field
    def formats_written(self) -> dict[str, int]:
        """How many changes each fidelity's format took, written or passed, by its key, such as ``stories/story_map/drawio``."""
        return dict(self._formats_written)

    @property
    @data_field
    def last_position(self) -> int:
        return self._last_position


def graph_node() -> type[Node]:
    """The graph's Node, which a node answer sends its node as. The graph module imports this one, so it is read when an
    answer is first sent, not when this module is."""
    from harness.graph.graph import Node

    return Node


class NodeAnswer:
    """A graph tool's answer about one node: the node itself, sent as every view is sent a node (``NodeData``), and what
    the answer adds about it. Every answer about a node builds on this one, so each sends its node the same way."""

    def __init__(self, node: Node) -> None:
        self._node = node

    @property
    @data_field(sent_as=graph_node)
    def node(self) -> Node:
        return self._node


class RuleOnNode:
    """One rule as an explorer entry names it on its node: its slug, its status there and its violations there. Its text
    is the same on every node that runs it, so the answer sends it once, in ``rule_texts``, rather than on each node: a
    class of three thousand operations each running thirty rules would otherwise send their texts ninety thousand times."""

    def __init__(self, rule: GraphRule) -> None:
        self._rule = rule

    @property
    @data_field
    def slug(self) -> str:
        """The rule's name, such as hide-inner-details, by which ``rule_texts`` gives its text."""
        return self._rule.slug

    @property
    @data_field
    def status(self) -> str:
        """``violating``, ``candidate``, ``prompt``, ``unchecked`` or ``passing`` on this node, as the rule's GraphRule says."""
        return self._rule.status

    @property
    @data_field
    def violations(self) -> list[Violation]:
        """What the rule found on this node."""
        return self._rule.violations


@blank_data
class ExplorerEntry(NodeAnswer):
    """One node at one place in the explorer tree, with the entries written below it there, the rules its node runs, its
    metrics and its warnings. A node sits at many places (under its home parent and under every relationship that names it) but only
    its home place lists its children and rules, and a node already on the path to this place lists none, so the place
    is not the node. An entry a relationship puts at its place carries that relationship's edge, which a view groups the
    entries beside it by."""

    def __init__(self, node: Node, children: list[ExplorerEntry] | None = None, children_left_out: int = 0, label: str = "", rules: list[GraphRule] | None = None, metrics: list[NodeMetric] | None = None, edge: Edge | None = None, is_answer: bool = False, warnings: list[FidelityWarning] | None = None, below: EntriesBelow | None = None) -> None:
        super().__init__(node)
        self._below = below if children_left_out else None
        self._warnings = list(warnings or [])
        self._is_answer = is_answer
        self._children = list(children or [])
        self._children_left_out = children_left_out
        self._label = label or node.name
        self._rules = list(rules or [])
        self._metrics = list(metrics or [])
        self._edge = edge
        self._violation_total = 0

    @property
    @data_field
    def label(self) -> str:
        """What the tree shows for the node at this place, which tells it apart from the entries beside it: a folder's
        path from the folder above it, a node another beside it shares a name with followed by its file, and a step's
        sentence with each link's text in place of the link. ``name`` stays the node's own name."""
        return self._label

    @property
    @data_field
    def children(self) -> list[ExplorerEntry]:
        """The entries below this one."""
        return list(self._children)

    @property
    @data_field
    def rules(self) -> list[RuleOnNode]:
        """The rules of its node's ``rules`` the filter shows here, each named by its slug with its status and
        violations; none at a place that is not the node's home. Their texts are in the answer's ``rule_texts``."""
        return [RuleOnNode(rule) for rule in self._rules]

    @property
    @data_field
    def outdated_rules(self) -> list[str]:
        """The slug of each of its ``rules`` whose violations here may no longer be so, as a file the rule reads beside the
        node's own changed since the whole check that found them (``GraphRule.may_be_outdated``)."""
        return [rule.slug for rule in self._rules if rule.may_be_outdated]

    @property
    @data_field
    def rule_texts(self) -> dict[str, str]:
        """Each rule this answer names, on its own entry or an entry below it, by its slug, with what the rule asks for;
        only the entry a tool answers with holds them, so each text is sent once whatever the number of nodes."""
        if not self._is_answer:
            return {}
        in_areas = (inside for entry in self._children if entry._node.is_area for inside in entry._children)
        return {rule.slug: rule.body for entry in [self, *self._children, *in_areas] for rule in entry._rules}

    @property
    @data_field
    def metrics(self) -> list[NodeMetric]:
        """Its node's metrics, the facts a limit rule of its practice reads on it, each with its value and its limit;
        none at a place that is not the node's home."""
        return list(self._metrics)

    @property
    @data_field
    def warnings(self) -> list[FidelityWarning]:
        """Its node's warnings, such as a fidelity that keeps it in a folder still named as it was before a rename
        (*FidelitiesDisagree*): shown beside its rules and metrics, and never a violation; none at a place that is not
        the node's home."""
        return list(self._warnings)

    @property
    @data_field
    def files(self) -> list[str]:
        """Each file its node is read from or written in, as a guidance selection names the files a node must be written in
        (``written_in``, *Filter*): as the node names its file, from the graph's folder, and each other place it is written
        in; none for a practice's root, an area or a group. A page keeps a tree read whole to the files the selection
        names by these alone, never reading the tree again for a stage or a files choice."""
        return _NodeFiles(self._node).named

    @property
    @data_field
    def format_groups(self) -> list[str]:
        """The format group of each of ``files``, such as markdown, code or diagram, each once, as a guidance selection
        names the formats shown (``formats``, *Filter*)."""
        return _NodeFiles(self._node).format_groups

    @property
    @data_field
    def is_unread(self) -> bool:
        """Whether a file that holds what its node holds is one the graph has not read yet (``PracticeReading.is_unread``):
        no metric, warning or child here then says only that none is known. ``graph.explorer_branch`` and
        ``graph.source`` read it."""
        return self._node.practice is not None and self._node.practice.reading.is_unread(self._node)

    @property
    @data_field
    def has_unread_links(self) -> bool:
        """Whether a file the graph has not read yet may hold the other end of a link of its node, such as a class that
        uses it (``PracticeReading.has_unread_links``): the links an answer shows may then not be all of them. Never on a
        graph read whole, nor for a story, a scenario or a step."""
        return self._node.practice is not None and self._node.practice.reading.has_unread_links(self._node)

    @property
    @data_field
    def unread_files_naming_it(self) -> int | None:
        """How many files the graph has not read yet name its node in their text, each of which may use it: a class, an
        operation or a property by its name, and a folder of code by an import (``PracticeReading.files_unread_naming``).
        A file may use a class without naming it, through what another class answers, so 0 does not say nobody else uses
        it while ``has_unread_links`` is true. None for a node of any other practice, and until the names are listed."""
        files = self._node.practice.reading.files_unread_naming(self._node) if self.has_unread_links else []
        return None if files is None else len(files)

    @property
    @data_field
    def files_changed_since_check(self) -> int:
        """At the top of a practice's tree, how many files its rules over the whole working copy read changed since the
        last whole check, so what those rules found may be out of date; 0 anywhere else, and on a graph read whole."""
        node = self._node
        if node.type != "Practice" or node.practice is None:
            return 0
        return len(node.practice.reading.graph.reads.whole_check.files_changed_since(node.practice))

    @property
    @data_field
    def edge(self) -> Edge | None:
        """The relationship edge that puts the entry at its place, from the node above it; none for a part placed
        straight under its parent."""
        return self._edge

    @property
    @data_field
    def children_left_out(self) -> int:
        """How many entries below this one an answer left out; ``graph.explorer_branch`` answers them."""
        return self._children_left_out

    @property
    @data_field
    def below(self) -> EntriesBelow | None:
        """What the entries this one left out are, every level down (*EntriesBelow*): their node types, practices and format
        groups, so a page keeping the trees it holds to what the guidance panel chose leaves out a closed entry nothing
        below can match, with no read (card 9b39e3b56078); none while it leaves none out."""
        return self._below

    def opened(self) -> ExplorerEntry:
        """This entry with the entries below it, each closed. A whole repository's tree runs to hundreds of megabytes,
        so an answer sends one level and a person opens the next."""
        return ExplorerEntry(self._node, [child.closed() for child in self._children], label=self._label, rules=self._rules, metrics=self._metrics, edge=self._edge, is_answer=True, warnings=self._warnings)

    def closed(self) -> ExplorerEntry:
        """This entry with its rules, which mark it and show when it is picked, its metrics, and the entries below it
        left out."""
        below = EntriesBelow.of_entries(self._children)
        return ExplorerEntry(self._node, children_left_out=len(self._children), label=self._label, rules=self._rules, metrics=self._metrics, edge=self._edge, warnings=self._warnings, below=below)

    def kept_by(self, wanted: Filter) -> ExplorerEntry | None:
        """This entry with only what the filter keeps below it: a node the filter matches keeps its rules, a practice's
        root always stays, and any other node stays, without its rules, only as the way to an entry kept below it."""
        entries = [kept for child in self._children if (kept := child.kept_by(wanted)) is not None]
        if self._node.type == "Practice" or wanted.matches(self._node):
            rules = self._node.rules.kept_by(wanted).shown if self._rules else []
            return ExplorerEntry(self._node, entries, label=self._label, rules=rules, metrics=self._metrics, edge=self._edge, warnings=self._warnings)
        return ExplorerEntry(self._node, entries, label=self._label, edge=self._edge) if entries else None

    def placed_by(self, edge: Edge) -> ExplorerEntry:
        """This entry as the relationship edge puts it at its place."""
        return ExplorerEntry(self._node, self._children, self._children_left_out, self._label, self._rules, self._metrics, edge, warnings=self._warnings, below=self._below)

    @property
    @data_field
    def creations(self) -> list[NodeCreation]:
        """What a person may create at this entry when it is a practice's root or an area of it, such as a new Epic in
        the Story Map, each with the node tool that makes it (``PracticeReading.explorer_creations``); none anywhere
        else, where the node's own client adds its children."""
        node = self._node
        if node.practice is None or not (node.is_area or node.type == "Practice"):
            return []
        return node.practice.reading.explorer_creations(node.name if node.is_area else "")

    @property
    @data_field
    def violation_total(self) -> int:
        """How many violations its node and every node under it hold in the graph, whether or not the entries below it
        are in this answer, so a closed parent still shows what its branch breaks; 0 until the answer is totalled."""
        return self._violation_total

    def opened_below(self, shown_open: set[str], branch_of: Callable[[str], ExplorerEntry | None]) -> ExplorerEntry:
        """This entry as a page that shows shown_open open draws it: open, with the entries below it, read by
        branch_of when this entry left them out, each of them in turn the same; closed, as it is. An entry a
        relationship places is drawn closed, since only a node's home place lists its children."""
        if self._edge is not None or self._node.node_id not in shown_open:
            return self
        entry = (branch_of(self._node.node_id) or self) if self._children_left_out else self
        entry._children = [child.opened_below(shown_open, branch_of) for child in entry._children]
        return entry

    def totalled(self, totals: ViolationTotals) -> ExplorerEntry:
        """This entry, and every entry below it, with its violation_total read from totals."""
        self._violation_total = totals.of(self._node.node_id)
        for child in self._children:
            child.totalled(totals)
        return self

    @property
    def findings(self) -> list[RuleOnNode]:
        """The rules of its ``rules`` that found something on its node, each with what it found: what a chat is sent of
        them, since the rest of a node's rules are the same on every node of its kind and say nothing about this one."""
        return [RuleOnNode(rule) for rule in self._rules if rule.violations]


class EntriesBelow:
    """What lies below a closed entry of the explorer tree, every level down: the node types, the practices and the format
    groups and, while they are few, the files of the nodes there, each once, and whether that is all of it (``is_whole``), which it is not while
    a file below is one the graph has not read yet. A page holding the trees read whole keeps a closed entry the guidance
    panel did not choose only while something below may be chosen: of a type it chose and, while ``is_whole``, in a
    format group and a file it chose. A file not read yet may hold any node type of its practice, so its practice's types count, and
    no format group is known of it."""

    # The most files below an entry it names; past it, it names none, since a sub-epic of many story tests would send
    # each of their names with every closed entry above it.
    FILES_NAMED_AT_MOST = 24

    def __init__(self) -> None:
        self._types: dict[str, None] = {}
        self._practices: dict[str, None] = {}
        self._format_groups: dict[str, None] = {}
        self._files: dict[str, None] = {}
        self._is_whole = True

    @classmethod
    def of_entries(cls, entries: Iterable[ExplorerEntry]) -> EntriesBelow | None:
        """What lies below an entry whose entries below are entries: each entry and what each of them leaves out."""
        below = cls()
        for entry in entries:
            below.holding(entry.node)
            if entry._below is not None:
                below.joined(entry._below)
            for child in entry._children:
                below.joined(EntriesBelow.of_entries([child]) or cls())
        return below

    @classmethod
    def not_read_yet(cls, practice: str, types: Iterable[str]) -> EntriesBelow:
        """What an entry holding nothing yet, which the files read on opening it fill, may hold: nodes of types in
        practice, from files not read yet, in no known format group (``GraphOverlay.types_read_on_opening``)."""
        below = cls()
        below._is_whole = False
        below._practices[practice] = None
        below._types.update(dict.fromkeys(types))
        return below

    def holding(self, node: Node, known: dict[int, _HeldBelow] | None = None) -> None:
        """Counts node as below. A walk asks it of every node below each entry of the trees, 572,000 times for the
        263,000 entries of one answer on this repository's graph, so what each node adds is worked out once a walk, in
        known, by the node's id (card bdf717056bba)."""
        held = known.get(id(node)) if known is not None else None
        if held is None:
            held = _HeldBelow(node)
            if known is not None:
                known[id(node)] = held
        if held.type is None:
            return
        self._types[held.type] = None
        if held.practice:
            self._practices[held.practice] = None
        for group in held.groups:
            self._format_groups[group] = None
        if held.groups is not _NO_GROUPS and len(self._files) <= self.FILES_NAMED_AT_MOST:
            self._files.update(held.files)

    def unread_under(self, node: Node) -> None:
        """Counts what files the graph has not read yet may hold under node: any node type of its practice, in no known
        format group."""
        self._is_whole = False
        if node.practice is None:
            return
        self._practices[node.practice.key] = None
        for node_type in node.practice.reading.in_graph.node_types:
            self._types[node_type] = None

    def joined(self, other: EntriesBelow) -> None:
        """Counts what other holds as below too."""
        self._types.update(other._types)
        self._practices.update(other._practices)
        self._format_groups.update(other._format_groups)
        if len(self._files) <= self.FILES_NAMED_AT_MOST:
            self._files.update(other._files)
        self._is_whole = self._is_whole and other._is_whole

    @property
    @data_field
    def types(self) -> list[str]:
        """The node type of each node below, each once, as the graph names it (Story, OoadClass), in name order: a walk
        gathers them in the order it finishes each node, which says nothing to a page."""
        return sorted(self._types)

    @property
    @data_field
    def practices(self) -> list[str]:
        """The practice of each node below, each once, in name order."""
        return sorted(self._practices)

    @property
    @data_field
    def format_groups(self) -> list[str]:
        """The format group of each file a node below is read from or written in, each once (markdown, code, diagram), in
        name order."""
        return sorted(self._format_groups)

    @property
    @data_field
    def files(self) -> list[str]:
        """Each file a node below is read from or written in, named as ``ExplorerEntry.files`` names them, while there are
        no more than ``FILES_NAMED_AT_MOST``; none past it, when ``are_files_named`` is false."""
        return sorted(self._files) if self.are_files_named else []

    @property
    @data_field
    def are_files_named(self) -> bool:
        """Whether ``files`` names every file below: no more of them than ``FILES_NAMED_AT_MOST``."""
        return len(self._files) <= self.FILES_NAMED_AT_MOST

    @property
    @data_field
    def is_whole(self) -> bool:
        """Whether these are all that lies below, every file there read; false while a file below is not read yet."""
        return self._is_whole


_NO_GROUPS: tuple[str, ...] = ()


class _HeldBelow:
    """What one node adds to what lies below an entry (*EntriesBelow*): its type, its practice's key, the format groups of
    its files and, asked only while an entry names its files, those files. None as its type for a group, which adds
    nothing; no format group, and no file, for a practice's root or a node read from no file."""

    __slots__ = ("type", "practice", "groups", "_node", "_files")

    def __init__(self, node: Node) -> None:
        self._node = node
        self._files: dict[str, None] | None = None
        self.type: str | None = None if node.is_group else node.type
        self.practice = node.practice.key if node.practice is not None else ""
        source = node.source
        if node.is_group or node.type == "Practice" or source is None or not source.file:
            self.groups = _NO_GROUPS
        elif node.data.get(WRITTEN_IN_FACT):
            self.groups = tuple(_NodeFiles(node).suffix_groups)
        else:
            self.groups = (group,) if (group := _group_of_file(str(source.file))) else ()

    @property
    def files(self) -> dict[str, None]:
        if self._files is None:
            self._files = dict.fromkeys(_NodeFiles(self._node).named)
        return self._files


class _NodeFiles:
    """The files one node is read from and written in, named as a node filter compares them with the files it is told a
    node must be written in (*Filter* ``_is_written_in_named``): its own file as the node names it and from the graph's
    folder, and the file of each other place it is written in; with the format group of each (*Filter*
    ``_in_chosen_format``)."""

    def __init__(self, node: Node) -> None:
        self._node = node

    @property
    def named(self) -> list[str]:
        node = self._node
        source = node.source
        if node.type == "Practice" or node.is_group or source is None or not source.file:
            return []
        files = [_posix(source.file)]
        folder = node.practice.reading.graph.folder if node.practice is not None else ""
        if folder and source.root:
            files.append(_from_folder(str(source.root), str(source.file), str(folder)))
        files.extend(_posix(place.file) for place in node.other_places)
        return [file for file in dict.fromkeys(files) if file]

    @property
    def format_groups(self) -> list[str]:
        return list(dict.fromkeys(_group_of(suffix) for file in self.named if (suffix := _suffix_of(file))))

    @property
    def suffix_groups(self) -> list[str]:
        """The format groups of ``format_groups``, told from the files' extensions alone, with no path made from the graph's
        folder: what a walk of every node below an entry asks of each."""
        node = self._node
        source = node.source
        if node.type == "Practice" or node.is_group or source is None or not source.file:
            return []
        files = [source.file, *(place.file for place in node.other_places)]
        return list(dict.fromkeys(_group_of(suffix) for file in files if file and (suffix := _suffix_of(str(file)))))


_GROUPS_BY_SUFFIX: dict[str, str] = {}


@lru_cache(maxsize=65536)
def _group_of_file(file: str) -> str:
    """The format group of the file at file, told from its extension; none for a file with none."""
    suffix = _suffix_of(file)
    return _group_of(suffix) if suffix else ""


def _suffix_of(file: str) -> str:
    """The extension of the file at file, as a pure POSIX path's suffix gives it (``.md``; none for ``.gitignore``), told
    from the text: making a path of each file of every node below each entry of the trees took a fifth of an answer of
    300 open stories (card d0a4d2f67de2)."""
    name = file.rpartition("/")[2]
    dot = name.rfind(".")
    return name[dot:] if dot > 0 and name != ".." else ""


def _group_of(suffix: str) -> str:
    """The format group of a file with suffix, such as markdown for .md, worked out once for each suffix."""
    group = _GROUPS_BY_SUFFIX.get(suffix)
    if group is None:
        from harness.markdown.format import Format

        group = _GROUPS_BY_SUFFIX[suffix] = Format.from_extension(suffix).group
    return group


@lru_cache(maxsize=65536)
def _from_folder(root: str, file: str, folder: str) -> str:
    """file, read from under root, named from folder, worked out once for each: a walk of every node below an entry asks
    it of every node, and most nodes share a file."""
    return _posix(os.path.relpath(os.path.normpath(Path(root, file)), folder))


def _posix(path: str | None) -> str:
    """path with forward slashes and no slash at either end, as a node names its file."""
    return str(path or "").replace("\\", "/").strip("/")


def answered_rules(node: Node) -> GraphRulesCollection:
    """node's rules as an answer sends them: those it holds when its rules were made, else made for the answer alone and
    kept by no one, since a node whose rules were never made holds no finding. A view that made and kept the rules of
    every node it sent or passed held 190 MB of rule objects for one Clean Engineering tree (card 1e8d651968d6)."""
    return node.rules if node.has_rules_made else GraphRulesCollection.from_node(node)


class _Placed:
    """One entry a walk places at a level it answers: the node, the place it sits at, whether that is the node's own
    home, where it lists its children, whether the filter keeps the node itself, and how many entries the filter keeps
    below it; for an entry the tree comes holding open (``PracticeReading.types_opened_with_tree``), the entries of its
    own level, placed in the same walk."""

    def __init__(self, node: Node, place: Node, at_home: bool, matched: bool) -> None:
        self.node = node
        self.place = place
        self.at_home = at_home
        self.matched = matched
        self.kept_below = 0
        # Whether files not read yet may hold an entry the filter keeps below it.
        self.may_hold = False
        # What lies below it, every level down.
        self.below: EntriesBelow | None = None
        # The entries of its own level, for an entry the tree comes holding open; None for any other.
        self.first_level: list[_Placed] | None = None

    @property
    def kept(self) -> bool:
        return self.matched or self.left_out > 0

    @property
    def left_out(self) -> int:
        """How many entries an answer leaves out below it: at least one where a file not read yet may hold one, so a
        person can open it."""
        return self.kept_below or int(self.may_hold)


class _KeptWalk:
    """One walk down the entries a node writes at its home place, and theirs at their homes, in the order the explorer
    tree writes them (``NodeTree.serialize``): a node is at its home the first time its own parent writes it and while
    it is not already on the way down to it; anywhere else it is an entry with nothing below it. For each entry it
    decides whether the filter keeps it: a node the filter matches, a practice's root, or a node with an entry kept
    below it. It places the top node's entries, counting what is kept below each, and, in the same walk, the entries of
    each placed entry the tree comes holding open (``PracticeReading.types_opened_with_tree``), every level down: walking
    each of those again on its own walked a whole repository's story map and code 185 times, 346,117 entries for one
    answer of session.graph_trees, 3.9-13 s (card bdf717056bba). What lies below each placed entry is gathered into that
    entry's own *EntriesBelow* by every node under it, and joined into the level above only where a level is placed. The
    walk keeps its own stack: a chain of home places runs deeper than Python's call stack."""

    def __init__(self, wanted: Filter, top: Node) -> None:
        self._wanted = wanted
        # Whether the filter keeps each node itself, by its id, asked once: a node an edge leads to from many others,
        # such as an operation many invoke, sits at as many places.
        self._matched: dict[int, bool] = {}
        # What each node adds to what lies below an entry, by its id, worked out once for the walk (*_HeldBelow*).
        self._held: dict[int, _HeldBelow] = {}
        self.first_level: list[_Placed] = []
        self.top_matched = self._keeps(top)
        self.top_kept_below = self._walked(top)

    def _keeps(self, node: Node) -> bool:
        matched = self._matched.get(id(node))
        if matched is None:
            matched = self._matched[id(node)] = node.type == "Practice" or self._wanted.matches(node)
        return matched

    def _walked(self, top: Node) -> int:
        """How many of top's entries the filter keeps, each of top's entries placed in ``first_level`` on the way, and
        the entries of each placed entry the tree comes holding open placed in its own. A frame is the node, its entries
        still to walk, how many of them are kept, its placing (*_Placed*, or None below the levels placed), what lies
        below it gathered (the placed entry's own, else the one of the placed entry above it), and the list it places
        its own entries in (None when it places none)."""
        seen, on_the_way = {top.node_id}, {top.node_id}
        frames: list[list] = [[top, _written_at_home(top), 0, None, None, self.first_level]]
        while True:
            frame = frames[-1]
            entered = self._entered(frame, seen, on_the_way, len(frames) == 1)
            if entered is not None:
                frames.append(entered)
                continue
            frames.pop()
            if not frames:
                return frame[2]
            node, below, placed, lies_below = frame[0], frame[2], frame[3], frame[4]
            on_the_way.discard(node.node_id)
            may_keep_below = not below and self._wanted.may_keep_below(node)
            may_hold = may_keep_below and (placed is not None or not self._keeps(node))
            if may_keep_below:
                lies_below.unread_under(node)
            is_kept = below > 0 or may_hold or self._keeps(node)
            above = frames[-1]
            if placed is not None:
                placed.kept_below, placed.may_hold, placed.below = below, may_hold, lies_below
                if is_kept and above[4] is not None:
                    above[4].holding(node, self._held)
                    above[4].joined(lies_below)
            elif is_kept:
                lies_below.holding(node, self._held)
            above[2] += is_kept

    def _entered(self, frame: list, seen: set[str], on_the_way: set[str], at_top: bool) -> list | None:
        """Count each of frame's entries the filter keeps until one is at its node's home, then the frame that walks it;
        None once frame's entries are done. Each entry of a frame that places its entries is placed in its list, and
        gathers what lies below it on its own."""
        keeps = self._keeps
        level = frame[5]
        for child, place in frame[1]:
            node_id = child.node_id
            at_home = node_id not in seen and node_id not in on_the_way and place is child.parent
            placed = None
            if level is not None:
                placed = _Placed(child, place, at_home, keeps(child))
                level.append(placed)
            if at_home:
                seen.add(node_id)
                on_the_way.add(node_id)
                if placed is None:
                    return [child, _written_at_home(child), 0, None, frame[4], None]
                if not child.is_area and child.practice is not None and child.type in child.practice.reading.types_opened_with_tree:
                    placed.first_level = []
                return [child, _written_at_home(child), 0, placed, EntriesBelow(), placed.first_level]
            if not at_top and keeps(child):
                frame[4].holding(child, self._held)
            frame[2] += keeps(child)
        return None


def _written_at_home(node: Node) -> Iterator[tuple[Node, Node]]:
    """Each node node writes under it at its home place, with the place it sits at: each child, and in place of the
    child named for a relationship kind, each node an edge of that kind leads to, under that child."""
    for child in node.children:
        if not child.is_group:
            yield child, node
            continue
        for part in child.children:
            yield part, child


class ExplorerLevel:
    """The entry a filter keeps for a node at its home place in the explorer tree, opened one level: the entries below it
    the filter keeps, each closed, with its rules, and counting the entries the filter keeps below it. It is the entry
    the node's whole tree written out and then kept by the filter opens to (``NodeTree.serialize``,
    ``ExplorerEntry.kept_by``), worked out by walking the nodes the tree writes at home (*_KeptWalk*) without making an
    entry, a label or a rule for any node it does not send: writing out Clean Engineering's whole tree on every call took
    6.5-8.7 s on this repository's graph, and a view of one file 16.5-19.5 s (card 1e8d651968d6)."""

    def __init__(self, wanted: Filter) -> None:
        self._wanted = wanted

    def opened(self, node: Node, via: Node | None = None, is_answer: bool = True) -> ExplorerEntry | None:
        """node's entry at via, its home parent, or at the top of its tree when none, opened one level as the filter
        keeps it; None when the filter keeps nothing there or below it. An area of a practice's root opens to the entries
        the root shows in it. An entry that is not a tool's answer, such as one an edit made and a view puts in the tree
        it holds (*MadeInTree*), sends no rule's text (``ExplorerEntry.rule_texts``)."""
        if node.is_area:
            return self._area_opened(node)
        walk = _KeptWalk(self._wanted, node)
        return self._level_of(node, via, walk.first_level, walk.top_matched, walk.top_kept_below, is_answer)

    def _level_of(self, node: Node, via: Node | None, first_level: list[_Placed], matched: bool, kept_below: int, is_answer: bool) -> ExplorerEntry | None:
        """node's entry opened one level, from the entries a walk placed below it."""
        if not (matched or kept_below):
            return None
        labels = _LevelLabels(node)
        below = _RootAreas(node).holding([self._closed(placed, labels) for placed in first_level if placed.kept])
        label = self.label_at(node, via)
        if not matched:
            return ExplorerEntry(node, below, label=label, is_answer=is_answer)
        return ExplorerEntry(node, below, label=label, rules=self._rules(node), metrics=node.practice.reading.metrics_of(node), is_answer=is_answer, warnings=FidelitiesDisagree(node).warnings)

    def _area_opened(self, area: Node) -> ExplorerEntry | None:
        """area's entry as its root's opened entry holds it, with the entries the filter keeps in it; None when the
        filter keeps none of them."""
        root = self.opened(area.parent) if area.parent is not None else None
        held = next((entry for entry in root.children if entry.node.node_id == area.node_id), None) if root is not None else None
        return None if held is None else ExplorerEntry(area, held.children, label=held.label, is_answer=True)

    def label_at(self, node: Node, via: Node | None = None) -> str:
        """The label node's entry reads at via, or at its home parent; its own name at the top of its tree, with how many
        of the files the filter reaches are not checked, and how many changed since the whole check, when it asks for broken rules, or not read when it asks for a name,
        a relationship or a metric (*UncheckedFiles*)."""
        place = via if via is not None else node.parent
        if place is not None:
            return PlaceLabels(place).of(node)
        unchecked = UncheckedFiles(self._wanted).counted(node.practice)
        return f"{node.name} ({unchecked})" if unchecked else node.name

    def _closed(self, placed: _Placed, labels: _LevelLabels) -> ExplorerEntry:
        node = placed.node
        if placed.first_level is not None:
            held = self._level_of(node, placed.place, placed.first_level, placed.matched, placed.kept_below, is_answer=False)
            if held is not None:
                return held
        label, edge = labels.of(placed), labels.edge_of(placed)
        if not placed.at_home:
            return ExplorerEntry(node, label=label, edge=edge)
        if not placed.matched:
            return ExplorerEntry(node, children_left_out=placed.left_out, label=label, edge=edge, below=placed.below)
        return ExplorerEntry(node, children_left_out=placed.left_out, label=label, rules=self._rules(node), metrics=node.practice.reading.metrics_of(node), edge=edge, warnings=FidelitiesDisagree(node).warnings, below=placed.below)

    def _rules(self, node: Node) -> list[GraphRule]:
        """The rules of node the filter shows at its home place; none for a practice's root or a group."""
        if node.is_group or node.type == "Practice":
            return []
        return [rule for rule in answered_rules(node).chosen(self._wanted.violations, list(self._wanted.rules)) if self._wanted.shows_rule(node, rule.slug)]


class MadeInTree:
    """A node an edit made, where the explorer tree shows it: its entry, read as the tree reads it, the id of the entry
    it sits under, its home parent's or that of the area of a practice's root holding it (the Story Map holds a new
    epic), and the id of the entry before it there, empty when it comes first. A view draws the node from it at once,
    whole, with the path and file its tools name it by, so it can be moved, renamed or removed before the tree is read
    again, which took 10-18 s on this repository's graph (card 283f5dc7c4af)."""

    def __init__(self, entry: ExplorerEntry, under: str, after: str, level: ExplorerLevel | None = None) -> None:
        self._entry = entry
        self._under = under
        self._after = after
        # The level its entry was opened by, which opens it again for the node the graph holds now (``held_now``); none
        # for a place whose entry is closed.
        self._level = level

    @classmethod
    def of(cls, node: Node, level: ExplorerLevel) -> MadeInTree | None:
        """node's place at its home parent, its entry as level keeps it; None for a practice's root, or a node the
        level keeps nothing of."""
        parent = node.parent
        entry = level.opened(node, parent, is_answer=False) if parent is not None else None
        if parent is None or entry is None:
            return None
        under, beside = _RootAreas(parent).holding_node(node)
        ids = [each.node_id for each in beside]
        place = ids.index(node.node_id) if node.node_id in ids else 0
        return cls(entry, under.node_id, ids[place - 1] if place > 0 else "", level)

    def closed(self) -> MadeInTree:
        """This place with its entry closed (``ExplorerEntry.closed``): the node's own facts, the entries below it left
        out, as an edit that changed a node answers it, never its whole branch."""
        return MadeInTree(self._entry.closed(), self._under, self._after)

    @property
    @data_field
    def entry(self) -> ExplorerEntry:
        return self._entry

    @property
    @data_field
    def under(self) -> str:
        """The node id of the entry the node sits under."""
        return self._under

    @property
    @data_field
    def after(self) -> str:
        """The node id of the entry before it there; empty when it comes first."""
        return self._after

    def held_now(self) -> MadeInTree:
        """This place as the graph holds its node now, found by its id: a later edit of the same batch may read the
        node's file again and hold a new node under that id, and the one let go of has none above it, so its path was its
        name alone (``step-1`` for ``.../open-a-board/step-1/step-1``, card 223081c30dc0); this place as it is while the
        graph still holds that node, or holds none of its id. Its entry is opened again for the node the graph holds, so
        each entry below it is the node the graph holds there now: a later rename of a moved scenario's step held the step
        under a new id, and the step let go of was answered at 'step-1' (from the review of 223081c30dc0)."""
        node = self._entry.node
        held = node.practice.reading.in_graph.node(node.node_id) if node.practice is not None else None
        if held is None or self._level is None:
            return self
        again = MadeInTree.of(held, self._level)
        return again if again is not None else self

    def for_chat(self) -> dict[str, object]:
        """This place as a chat's agent is sent it (``BatchAnswered.for_chat``): the node by its identity, the entry it
        sits under and the one before it, and only the rules that found something on it (``ExplorerEntry.findings``).
        The whole entry, every rule its node runs with each one's status, is what a view draws, about 3,000 characters
        a node, and a batch of 13 edits sent it whole filled much of a robot's context (card d2118d625561); a chat asks
        graph.return_nodes for a node's rules."""
        return {**data_of(NodeAnswer(self._entry.node)), "under": self._under, "after": self._after, "findings": data_of(self._entry.findings)}


class _RootAreas:
    """The areas a practice's root shows its entries in (``PracticeNodes.explorer_areas``), such as the Story Map
    holding the epics and the Increments holding the thin slice's increments: each area an entry of its own, in the
    order the reading names them, holding the root's entries its edge kind hangs under the root, in their order. An area
    holding none is left out, unless an overlay fills it when it is opened on a graph opened by names, as the CDD
    annotations are read only then: it is shown closed, its entries left out to read. An entry no area names stays
    straight under the root, after the areas. Entries keep
    their node, so each is the same node at the same path, joined by its identity, never by its name."""

    def __init__(self, node: Node) -> None:
        self._node = node

    def holding(self, entries: list[ExplorerEntry]) -> list[ExplorerEntry]:
        node = self._node
        areas = node.practice.reading.in_graph.explorer_areas if node.type == "Practice" and node.practice is not None else ()
        if not areas:
            return entries
        in_graph = node.practice.reading.in_graph
        placed: set[str] = set()
        held: list[ExplorerEntry] = []
        for name, kind in areas:
            ids = {edge.child.node_id for edge in node.graph.edges.from_parent(kind, node)}
            inside = [entry for entry in entries if entry.node.node_id in ids and entry.node.node_id not in placed]
            if inside:
                placed.update(entry.node.node_id for entry in inside)
                held.append(ExplorerEntry(in_graph.area(name), inside, label=name))
            elif node.graph.reads.opened_by_names and (types := in_graph.types_read_on_opening(name)):
                held.append(ExplorerEntry(in_graph.area(name), children_left_out=1, label=name, below=EntriesBelow.not_read_yet(node.practice.key, types)))
        return [*held, *(entry for entry in entries if entry.node.node_id not in placed)]

    def holding_node(self, child: Node) -> tuple[Node, list[Node]]:
        """The entry child sits under at this node, the area holding it at a practice's root that has areas, else this
        node, with the nodes beside it there, in their order."""
        node = self._node
        areas = node.practice.reading.in_graph.explorer_areas if node.type == "Practice" and node.practice is not None else ()
        for name, kind in areas:
            ids = {edge.child.node_id for edge in node.graph.edges.from_parent(kind, node)}
            if child.node_id in ids:
                return node.practice.reading.in_graph.area(name), [each for each in node.children if each.node_id in ids]
        return node, list(node.children)


class _LevelLabels:
    """The labels and edges of the entries one node writes at its home place, worked out once for each place they sit
    at: the node itself, and each child named for a relationship kind, whose entries carry their edge."""

    def __init__(self, node: Node) -> None:
        self._node = node
        # Each place's labels by node id, and the edge that puts each of its entries there by the entry's node id, by the
        # place's id; none for the node itself, whose entries sit straight under it.
        self._places: dict[int, tuple[dict[str, str], dict[str, Edge] | None]] = {}

    def of(self, placed: _Placed) -> str:
        return self._at(placed.place)[0][placed.node.node_id]

    def edge_of(self, placed: _Placed) -> Edge | None:
        """The edge that puts placed at its place, joined by the node's identity, as its label is; none at the node
        itself, or for an entry no edge of the place's kind leads to from the node."""
        edges = self._at(placed.place)[1]
        return None if edges is None else edges.get(placed.node.node_id)

    def _at(self, place: Node) -> tuple[dict[str, str], dict[str, Edge] | None]:
        held = self._places.get(id(place))
        if held is None:
            edges = None if place is self._node else {edge.child.node_id: edge for edge in self._node.graph.edges.from_parent(place.name, self._node)}
            held = self._places[id(place)] = (PlaceLabels(place).by_node_id(), edges)
        return held


class PlaceLabels:
    """The label of each entry one place in the explorer tree holds, decided together, since a label tells its entry
    apart from the entries beside it: a folder reads as its path from the place's folder, or from the practice's root
    when the place is no folder; a step's text reads with each link's words in place of the link; and entries of one
    label read with their file after them, its name, or its whole path when two files share a name."""

    def __init__(self, place: Node) -> None:
        self._place = place

    def of(self, node: Node) -> str:
        """The label of node at the place; node's own name when the place does not hold it."""
        return self.by_node_id().get(node.node_id, node.name)

    def by_node_id(self) -> dict[str, str]:
        """Each entry's label, by its node's id."""
        nodes = list({child.node_id: child for child in self._place.children}.values())
        shown = {node.node_id: self._shown(node) for node in nodes}
        sharing: dict[str, list[Node]] = defaultdict(list)
        for node in nodes:
            sharing[shown[node.node_id]].append(node)
        return {node.node_id: self._told_apart(shown[node.node_id], node, sharing[shown[node.node_id]]) for node in nodes}

    def _shown(self, node: Node) -> str:
        if not self._is_folder(node):
            return link_words(node.name)
        folder = self._file_of(node)
        above = self._file_of(self._place) if self._is_folder(self._place) else None
        return folder.relative_to(above).as_posix() if above and folder.is_relative_to(above) and folder != above else folder.as_posix()

    def _is_folder(self, node: Node) -> bool:
        return node.type in node.practice.reading.folder_types and bool(node.source.file)

    def _told_apart(self, shown: str, node: Node, sharing: list[Node]) -> str:
        if len(sharing) < 2 or not node.source.file:
            return shown
        file = self._file_of(node)
        names = [self._file_of(other).name for other in sharing if other.source.file]
        return f"{shown} ({file.name if names.count(file.name) < 2 else file.as_posix()})"

    def _file_of(self, node: Node) -> PurePosixPath:
        return PurePosixPath(node.source.file.replace("\\", "/"))


class PracticeInventory:
    """One loaded practice as the explorer's inventory shows it, read from the graph that holds it: how many nodes of
    each type it holds, how many edges, its node types, edge kinds, and rules. Its explorer tree comes from
    ``graph.explorer_trees``, as the explorer's filter leaves it: a whole repository's tree runs to hundreds of
    megabytes, which no page reads and no call sends within its ten minutes."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice

    @property
    @data_field
    def node_counts(self) -> dict[str, int]:
        """How many nodes of each type the practice holds."""
        return {type: len(self._practice.reading.in_graph.nodes(type)) for type in self._practice.reading.in_graph.node_types}

    @property
    @data_field
    def edge_count(self) -> int:
        return len(self._practice.reading.in_graph.edge_index.of())

    @property
    @data_field
    def node_types(self) -> list[str]:
        """The node types the practice holds, sorted by name."""
        return sorted(self._practice.reading.in_graph.node_types)

    @property
    @data_field
    def edge_types(self) -> list[str]:
        """The edge kinds the practice holds that a person filters by, in the order the explorer tree shows them."""
        ordered = sorted(self._practice.reading.in_graph.edge_index.types.values(), key=lambda edge_type: edge_type.order)
        return [edge_type.kind for edge_type in ordered if edge_type.is_offered]

    @property
    @data_field
    def rules(self) -> list[str]:
        """Each rule the practice runs, named ``practice.node.rule`` with the pattern that owns it in front."""
        return self._practice.reading.in_graph.rule_run.rule_labels


class Overlay:
    """The pattern overlay a folder holds."""

    def __init__(self, overlay: str) -> None:
        self._overlay = overlay

    @property
    @data_field
    def overlay(self) -> str:
        return self._overlay


class FilteredNode(NodeAnswer):
    """One node a filter matches, with the ids of the nodes above and below it, by which a view finds each, its rules
    and its metrics, the figures measured of it among them. Each rule is named by its slug, its status and its
    violations (*RuleOnNode*), and its text comes once in an answer, on the first node that names it (``rule_texts``):
    sent on every node, the texts made 630 KB of a 970 KB answer for the 68 nodes of one story's folder (card
    6016e7e26b03)."""

    def __init__(self, node: Node, ancestors: list[Node], rules: list[GraphRule], metrics: list[NodeMetric] | None = None, unchecked: str = "", not_read: str = "", rule_texts: dict[str, str] | None = None) -> None:
        super().__init__(node)
        self._unchecked = unchecked
        self._not_read = not_read
        self._metrics = list(metrics or [])
        self._ancestors = list(ancestors)
        self._rules = list(rules)
        self._rule_texts = dict(rule_texts or {})

    @property
    @data_field
    def ancestors(self) -> list[str]:
        """The ids of the nodes the explorer tree places it under, its practice's root first."""
        return [ancestor.node_id for ancestor in self._ancestors]

    @property
    @data_field
    def unchecked(self) -> str:
        """On a practice's root, answered when broken rules are asked for: the files of the practice no check has run
        the rules on (*UncheckedFiles*), where a broken rule is not shown. Empty on any other node."""
        return self._unchecked

    @property
    @data_field
    def not_read(self) -> str:
        """On a practice's root, answered when a file the graph has not read yet may hold a node asked for: how many such
        files there are, the first of them, and how to have them read. Empty on any other node."""
        return self._not_read

    @property
    @data_field
    def children(self) -> list[str]:
        """The nodes under it; none on a practice's root that comes only to say which files are not checked or not read,
        since listing them placed the practice's whole tree, and BDD's root alone listed its 1,397 specs, 111 KB of a
        filter's answer (card a4f1ebb9cc14)."""
        if self._unchecked or self._not_read:
            return []
        return [child.node_id for child in self._node.children]

    @property
    @data_field
    def rules(self) -> list[RuleOnNode]:
        """The rules of its node the filter keeps, each named by its slug with its status and violations; their texts
        are in the ``rule_texts`` of the first node of the answer that names them."""
        return [RuleOnNode(rule) for rule in self._rules]

    @property
    @data_field
    def outdated_rules(self) -> list[str]:
        """The slug of each of its ``rules`` whose violations here may no longer be so (``GraphRule.may_be_outdated``)."""
        return [rule.slug for rule in self._rules if rule.may_be_outdated]

    @property
    @data_field
    def rule_texts(self) -> dict[str, str]:
        """What each rule it is the first node of its answer to name asks for, by the rule's slug; empty when every rule
        it names came on a node before it."""
        return dict(self._rule_texts)

    @property
    @data_field
    def metrics(self) -> list[NodeMetric]:
        """Its node's metrics, each with its value and its limit, as its entry in the explorer tree sends them."""
        return list(self._metrics)


# The suffixes of a markdown file, whose lines opening with # are headings; in code they are comments.
_MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})


class HeadingFold:
    """A heading's section of a markdown node's source, which the source view folds: the anchor a link names the
    heading by, and its lines, numbered as its file's are."""

    def __init__(self, anchor: str, start_line: int, end_line: int) -> None:
        self._anchor = anchor
        self._start_line = start_line
        self._end_line = end_line

    @property
    @data_field
    def anchor(self) -> str:
        return self._anchor

    @property
    @data_field
    def start_line(self) -> int:
        return self._start_line

    @property
    @data_field
    def end_line(self) -> int:
        return self._end_line


class NodePart:
    """The whole part of its markdown file a node named by its heading alone is written in, such as an epic, a sub-epic
    or a story of a story map: from its heading up to the next heading as high or higher, as the graph keeps the file's
    sections, with its text and the heading folds in it, which the Content Viewer shows a chosen node as."""

    def __init__(self, start_line: int, end_line: int, text: str, heading_folds: list[HeadingFold]) -> None:
        self._start_line = start_line
        self._end_line = end_line
        self._text = text
        self._heading_folds = list(heading_folds)

    @property
    @data_field
    def start_line(self) -> int:
        """The line of its heading, numbered as its file's are."""
        return self._start_line

    @property
    @data_field
    def end_line(self) -> int:
        """The last line of its heading's section."""
        return self._end_line

    @property
    @data_field
    def text(self) -> str:
        """Its lines as the file holds them, without their line endings."""
        return self._text

    @property
    @data_field
    def heading_folds(self) -> list[HeadingFold]:
        """Each heading's section in it that runs past its heading, which the source view folds by."""
        return list(self._heading_folds)


class NodeSource(NodeAnswer):
    """A node's source: its file, text, and lines, and the class it belongs to when it is an operation or property. The
    node a person opens also lists every class, operation, and property the loaded graph holds, each as its own source,
    so a call in it can be opened in place."""

    def __init__(self, node: Node, owner: str = "", members: list[NodeSource] | None = None, reached: LinesReached | None = None, named: Callable[[str], str] | None = None) -> None:
        super().__init__(node)
        self._owner = owner
        self._members = list(members or [])
        self._reached = reached
        # How each file it is written in is named: as the graph names it, from its practice's folder, unless a caller
        # that knows the project names it from there (*SessionExplorer.graph_source*).
        self._named = named or (lambda file: file)

    def named_by(self, named: Callable[[str], str]) -> NodeSource:
        """This source with each file it is written in named by named, such as from the project a page lists its files
        from, so the page opens and marks the very file it lists and never guesses it by how its path ends."""
        return NodeSource(self._node, self._owner, self._members, self._reached, named)

    @property
    @data_field
    def owner(self) -> str:
        """The class an operation or property belongs to; empty for a class and for any other node."""
        return self._owner

    @property
    @data_field
    def text(self) -> str:
        """The lines of its file its source names; where they are is the node's own source."""
        return self._node.source.text

    @property
    @data_field
    def files(self) -> list[str]:
        """Each file the node is written in, one for each format: its own file first, then the file of each other
        format it is written in, such as the model document that describes a class its code declares; named from the
        practice's folder, or from the project when the session answered it (``named_by``)."""
        return [self._named(place.file) for _, place in self._node.all_places]

    @property
    @data_field
    def members(self) -> list[NodeSource]:
        return list(self._members)

    @property
    @data_field
    def reaches(self) -> list[ReachedOn]:
        """What the node's lines open in place, as the graph's edges keep them (*LinesReached*): each member it, a class
        around it or a member inside it calls, and each class they reach, on the line of its file the edge keeps
        (``named_on``), never the node itself nor one on its own lines; none for a node no practice holds."""
        reached = self._reached if self._reached is not None else LinesReached([self._node])
        return reached.of(self._node)

    @property
    @data_field
    def heading_folds(self) -> list[HeadingFold]:
        """Each heading's section of a node read from a markdown file that runs past its heading, within the node's lines,
        as the graph keeps them on the file's File node (*DocumentFiles*), so the source view folds by them; none for a
        node of any other file, where a line opening with # is a comment."""
        file_node = self._markdown_file_node
        if file_node is None:
            return []
        start, end = self._lines
        within = ((section.anchor, section.start_line, min(section.end_line, end)) for section in self._node.graph.documents.sections(file_node) if start <= section.start_line <= end)
        return [HeadingFold(anchor, first, last) for anchor, first, last in within if last > first]

    @property
    @data_field
    def whole_part(self) -> NodePart | None:
        """For a node of a markdown file whose lines start at a heading and stop before that heading's section ends, such
        as an epic, a sub-epic or a story named by its heading alone, everything below the heading up to the next as high
        or higher (*NodePart*): the section the graph keeps on the node's own File node from the same read as the node's
        lines, with its text and folds, so a view shows the part without reading headings itself. None for a node of any
        other file, one whose lines already run to its section's end, and one whose file changed by hand since the graph
        read it, whose sections the graph no longer knows."""
        file_node = self._markdown_file_node
        if file_node is None:
            return None
        start, end = self._lines
        sections = self._node.graph.documents.sections(file_node)
        own = next((section for section in sections if section.start_line == start), None)
        if own is None or own.end_line <= end:
            return None
        try:
            lines = self._node.graph.file_texts.of(Path(self._node.source.root, self._node.source.file))[own.start_line - 1:own.end_line]
        except FileChangedOutside:
            return None
        folds = [HeadingFold(section.anchor, section.start_line, section.end_line) for section in sections if own.start_line <= section.start_line and section.end_line <= own.end_line and section.end_line > section.start_line]
        return NodePart(own.start_line, own.end_line, "\n".join(line.rstrip("\r\n") for line in lines), folds)

    @property
    def _lines(self) -> tuple[int, int]:
        source = self._node.source
        return source.start_line or 1, source.end_line or source.start_line or 1

    @property
    def _markdown_file_node(self) -> Node | None:
        """The File node the graph keeps for the node's file when that file is markdown; none for any other file."""
        source = self._node.source
        if PurePosixPath(source.file or "").suffix.lower() not in _MARKDOWN_SUFFIXES:
            return None
        return self._node.graph.documents.target(Path(source.root, source.file))

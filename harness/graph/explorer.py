"""What the graph's tools answer with besides the graph's own objects: a node's place in the explorer tree, a node's
source, and the nodes a filter matches. Each is a NodeAnswer: it holds the node it describes and reads its data from
it, so an application outside Python reads the same objects the agent does. A node's rules are its own GraphRules, and each rule's
violations are Violations, so neither has a copy here. An explorer entry names each rule its node runs by its slug, with its
status and violations there, and the answer sends each rule's text once, however many nodes run it."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from harness.graph.edge import Edge
from harness.graph.fidelities_disagree import FidelityWarning
from harness.graph.graph_rules_collection import GraphRule
from harness.graph.lines_reached import LinesReached, ReachedOn
from harness.graph.node_metric import NodeMetric
from harness.graph.violation import Violation
from harness.installation.data_class import data_field
from harness.markdown.markdown import link_words

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node
    from harness.graph.graph_rebuilt import GraphRebuilt
    from harness.graph.node_filter import Filter
    from harness.guidance.guidance import PracticeGuidance


class GraphLoaded:
    """What a load did: the saved graph read back, the working copies scanned, or the edited files read; and, when it
    rebuilt the whole graph, why, so a rebuild is never silent."""

    def __init__(self, message: str, rebuilt: GraphRebuilt | None = None) -> None:
        self._message = message
        self._rebuilt = rebuilt

    @property
    @data_field
    def message(self) -> str:
        if self._rebuilt is None:
            return self._message
        return f"{self._message} Rebuilt the whole graph: {self._rebuilt.reason}."

    @property
    @data_field
    def rebuilt_because(self) -> str:
        """Why the load rebuilt the whole graph; empty when it did not."""
        return "" if self._rebuilt is None else self._rebuilt.reason


class ExplorerTrees:
    """The explorer trees a view of a graph made current answers: each practice's tree, kept by the view's filter, and,
    when making the graph current read it whole again, why, so a rebuild is never silent."""

    def __init__(self, trees: list[ExplorerEntry], rebuilt: GraphRebuilt | None = None) -> None:
        self._trees = trees
        self._rebuilt = rebuilt

    @property
    @data_field
    def trees(self) -> list[ExplorerEntry]:
        return list(self._trees)

    @property
    @data_field
    def rebuilt_because(self) -> str:
        """Why the graph was read whole again before the trees were kept; empty when it was not."""
        return "" if self._rebuilt is None else self._rebuilt.reason


class GraphSaved:
    """Where a graph was saved; no path when no folder is loaded."""

    def __init__(self, path: str) -> None:
        self._path = path

    @property
    @data_field
    def path(self) -> str:
        return self._path


class FormatsSynched:
    """What a synch wrote: how many changes the active formats were written, the last position the log holds, and each
    change a format could not write, so it still waits there (``waiting``): the fidelity's format, the change's position
    and what failed on its last write, empty when it waits behind no failure of its own."""

    def __init__(self, written: int, last_position: int, waiting: list[dict[str, object]] | None = None) -> None:
        self._written = written
        self._last_position = last_position
        self._waiting = list(waiting or [])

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
        """``violating``, ``candidate``, ``prompt`` or ``passing`` on this node, as the rule's GraphRule says."""
        return self._rule.status

    @property
    @data_field
    def violations(self) -> list[Violation]:
        """What the rule found on this node."""
        return self._rule.violations


class ExplorerEntry(NodeAnswer):
    """One node at one place in the explorer tree, with the entries written below it there, the rules its node runs, its
    metrics and its warnings. A node sits at many places (under its home parent and under every relationship that names it) but only
    its home place lists its children and rules, and a node already on the path to this place lists none, so the place
    is not the node. An entry a relationship puts at its place carries that relationship's edge, which a view groups the
    entries beside it by."""

    def __init__(self, node: Node, children: list[ExplorerEntry] | None = None, children_left_out: int = 0, label: str = "", rules: list[GraphRule] | None = None, metrics: list[NodeMetric] | None = None, edge: Edge | None = None, is_answer: bool = False, warnings: list[FidelityWarning] | None = None) -> None:
        super().__init__(node)
        self._warnings = list(warnings or [])
        self._is_answer = is_answer
        self._children = list(children or [])
        self._children_left_out = children_left_out
        self._label = label or node.name
        self._rules = list(rules or [])
        self._metrics = list(metrics or [])
        self._edge = edge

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
    def rule_texts(self) -> dict[str, str]:
        """Each rule this answer names, on its own entry or an entry below it, by its slug, with what the rule asks for;
        only the entry a tool answers with holds them, so each text is sent once whatever the number of nodes."""
        if not self._is_answer:
            return {}
        return {rule.slug: rule.body for entry in [self, *self._children] for rule in entry._rules}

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
    def edge(self) -> Edge | None:
        """The relationship edge that puts the entry at its place, from the node above it; none for a part placed
        straight under its parent."""
        return self._edge

    @property
    @data_field
    def children_left_out(self) -> int:
        """How many entries below this one an answer left out; ``graph.explorer_branch`` answers them."""
        return self._children_left_out

    def opened(self) -> ExplorerEntry:
        """This entry with the entries below it, each closed. A whole repository's tree runs to hundreds of megabytes,
        so an answer sends one level and a person opens the next."""
        return ExplorerEntry(self._node, [child.closed() for child in self._children], label=self._label, rules=self._rules, metrics=self._metrics, edge=self._edge, is_answer=True, warnings=self._warnings)

    def closed(self) -> ExplorerEntry:
        """This entry with its rules, which mark it and show when it is picked, its metrics, and the entries below it
        left out."""
        return ExplorerEntry(self._node, children_left_out=len(self._children), label=self._label, rules=self._rules, metrics=self._metrics, edge=self._edge, warnings=self._warnings)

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
        return ExplorerEntry(self._node, self._children, self._children_left_out, self._label, self._rules, self._metrics, edge, warnings=self._warnings)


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
    """One node a filter matches, with the ids of the nodes above and below it, by which a view finds each, and its
    rules."""

    def __init__(self, node: Node, ancestors: list[Node], rules: list[GraphRule]) -> None:
        super().__init__(node)
        self._ancestors = list(ancestors)
        self._rules = list(rules)

    @property
    @data_field
    def ancestors(self) -> list[str]:
        return [ancestor.node_id for ancestor in self._ancestors]

    @property
    @data_field
    def children(self) -> list[str]:
        return [child.node_id for child in self._node.children]

    @property
    @data_field
    def rules(self) -> list[GraphRule]:
        return list(self._rules)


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


class NodeSource(NodeAnswer):
    """A node's source: its file, text, and lines, and the class it belongs to when it is an operation or property. The
    node a person opens also lists every class, operation, and property the loaded graph holds, each as its own source,
    so a call in it can be opened in place."""

    def __init__(self, node: Node, owner: str = "", members: list[NodeSource] | None = None, reached: LinesReached | None = None) -> None:
        super().__init__(node)
        self._owner = owner
        self._members = list(members or [])
        self._reached = reached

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
        format it is written in, such as the model document that describes a class its code declares."""
        return [place.file for place in self._node.places.values()]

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
        source = self._node.source
        if PurePosixPath(source.file or "").suffix.lower() not in _MARKDOWN_SUFFIXES:
            return []
        documents = self._node.graph.documents
        file_node = documents.file_node(Path(source.root, source.file))
        if file_node is None:
            return []
        start, end = source.start_line or 1, source.end_line or source.start_line or 1
        within = ((section.anchor, section.start_line, min(section.end_line, end)) for section in documents.sections(file_node) if start <= section.start_line <= end)
        return [HeadingFold(anchor, first, last) for anchor, first, last in within if last > first]

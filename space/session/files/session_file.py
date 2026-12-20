"""A file of a session, as the viewer shows it: its text, the comments a person wrote on it, what a chat changed in it
for those comments, the folds its classes and members make, and the rules broken in it. Each of those sits on a Range of the file's lines, which returns the text
between them."""

from __future__ import annotations

import posixpath
from difflib import SequenceMatcher
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Literal

from harness.graph.document_links import LINK_TARGETS, LINK_WORDS, MISSING_LINKS
from harness.graph.edge import Edge
from harness.graph.explorer import GraphLoaded, NodeSource
from harness.graph.file_node import FILE_NODE_TYPE
from harness.graph.graph import Graph, Node, Source
from harness.graph.graph_rebuilt import GraphRebuilt
from harness.graph.lines_reached import LinesReached, ReachedOn
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraph, SavedGraphOutdated, SavedNode
from harness.graph.location import Location
from harness.graph.violation import FoundBy, FoundOn, Violation
from harness.graph.violation_correction import ViolationCorrection
from harness.graph.whole_check import files_left_said
from harness.installation.data_class import SourceFile, data_field

from harness.chat.comments import CommentState, FileComment
from harness.chat.file_range import LineSpan, Range
from space.session.files.file_steps import FileStep, StepCallout
from space.session.files.file_view_filter import FileViewFilter
from space.session.files.session_files import NamedPathNotFoundError
from space.session.validation.judged_findings import JudgedFindings
from space.session.validation.violation_identity import ViolationIdentity

if TYPE_CHECKING:
    from harness.graph.whole_check import BrokenInFile
    from space.session.session import Session

FoldKind = Literal["class", "block", "section"]
FileChangeKind = Literal["changed", "added", "removed"]
# How difflib names each kind of change, from the text sent to the text now.
_CHANGE_KINDS: dict[str, FileChangeKind] = {"replace": "changed", "insert": "added", "delete": "removed"}


class Fold:
    """Lines of a file the viewer can fold away: a class whole, or one of its operations or properties as a block, the
    way the graph's source view folds a node's source; or, in a markdown file, a heading's section. The viewer keeps
    which folds are open."""

    def __init__(self, range: Range, kind: FoldKind, name: str) -> None:
        self._range = range
        self._kind = kind
        self._name = name

    @property
    @data_field
    def range(self) -> Range:
        return self._range

    @property
    @data_field
    def kind(self) -> FoldKind:
        return self._kind

    @property
    @data_field
    def name(self) -> str:
        """The class, operation, or property the fold holds; for a heading's section, the anchor a link names the
        heading by (``story-delete-ticket``), so the viewer finds the heading a link names without working it out."""
        return self._name


class FileCallout:
    """A line of a file whose markdown link names another file, or a heading in it, which the viewer opens in place
    under the line, as a call opens in place in code: a story map's story opens its scenarios, and a scenario's domain
    term its class in the markdown model. A link to a file or a heading that is not there opens nothing and says what
    is missing."""

    def __init__(self, line: int, title: str, link: str, section: Range, missing: str = "") -> None:
        self._line = line
        self._title = title
        self._link = link
        self._section = section
        self._missing = missing

    @property
    @data_field
    def line(self) -> int:
        """The line, counted from 1, the link sits on."""
        return self._line

    @property
    @data_field
    def title(self) -> str:
        """The link's own words, such as the story's name or the domain term."""
        return self._title

    @property
    @data_field
    def link(self) -> str:
        """The link's target as the file writes it, such as ``../domain-model.md#cart``."""
        return self._link

    @property
    @data_field
    def section(self) -> Range:
        """The linked heading's section, or the whole of a file linked with no heading, in the file it sits in, with
        its text; no lines and no text when it is missing."""
        return self._section

    @property
    @data_field
    def missing(self) -> str:
        """What the link names that is not there, such as ``.context/domain-model.md has no heading #cartline-entity``;
        nothing when the section is there."""
        return self._missing


class FileChange:
    """Lines a chat changed in the file, as VS Code and Cursor mark an agent's change: the lines as they read now, and
    the lines they replaced. Lines the chat removed sit on the line now after them, which holds none of their text."""

    def __init__(self, kind: FileChangeKind, range: Range, removed: list[str]) -> None:
        self._kind = kind
        self._range = range
        self._removed = removed

    @property
    @data_field
    def kind(self) -> FileChangeKind:
        return self._kind

    @property
    @data_field
    def range(self) -> Range:
        return self._range

    @property
    @data_field
    def removed(self) -> list[str]:
        """The lines the change replaced or removed, as they read when the comment was sent; none for added lines."""
        return self._removed


class FileViolation:
    """A rule broken on a range of the file, with the guidance that states the rule, by its slug, such as
    ``stories-story-map``; none when the session holds no practice of the rule."""

    def __init__(self, violation: Violation, range: Range, guidance: str = "") -> None:
        self._violation = violation
        self._range = range
        self._guidance = guidance

    @property
    @data_field
    def violation(self) -> Violation:
        return self._violation

    @property
    @data_field
    def range(self) -> Range:
        return self._range

    @property
    @data_field
    def correction_comment(self) -> str:
        """What Fix this one on the Files app's banner comments on the range: how to fix it test first, the rule, and what is
        wrong, by the guidelines of the guidance that states the rule; a sent comment already names and quotes the lines."""
        return ViolationCorrection(self._violation.rule, self._violation.message, guidance=self._guidance).comment


def _holds(outer: Range, inner: Range) -> bool:
    """Whether inner's lines lie within outer's, outer being another range."""
    return outer is not inner and outer.start_line <= inner.start_line and inner.end_line <= outer.end_line


# The most lines the viewer shows of one file. The Files app's editor is as tall as its file, so the page scrolls rather
# than the editor, and it draws every line at once: a file of 90,000 lines left the page answering after 12 seconds and
# one of 360,000 crashed its tab. The longest file of this repository is under half of this.
VIEWER_SHOWS_LINES = 30_000


class FileTooLongToShowError(ValueError):
    """Raised when the viewer asks for a file longer than it shows: drawing it would freeze or crash the page, and with
    it every other open file and comment not yet sent. It carries the file, its lines and the most the viewer shows."""

    def __init__(self, path: str, lines: int, shown: int = VIEWER_SHOWS_LINES) -> None:
        self.path = path
        self.lines = lines
        self.shown = shown
        super().__init__(f"{path} has {lines:,} lines and the viewer shows at most {shown:,}: open it in an editor")


class RuleReads:
    """What a viewer reads on a file: with folds, the folds of its classes and members and no broken rule; with rules,
    the rules the file breaks read on its own; with cross_file, those only the session's whole working copy finds. Any
    of them gives the file's folds; none reads a graph."""

    def __init__(self, rules: bool = False, cross_file: bool = False, folds: bool = False) -> None:
        self.rules = rules
        self.cross_file = cross_file
        self.folds = folds

    @property
    def reads_graph(self) -> bool:
        """Whether the viewer asked for anything a graph places: folds, steps, or broken rules."""
        return self.folds or self.rules or self.cross_file


class SessionFile:
    """A file of the session, named from the project: its text, the comments on it, and, when the viewer asks, its folds
    and the rules it breaks. With rules, the file is read on its own and only its own rules run; with cross_file, the
    session's knowledge graph holds the whole working copy and adds the rules only it finds, linking files and
    practices. Either read gives the folds. A file that is not there, such as one deleted or moved since a page listed
    it, is refused with *NamedPathNotFoundError*: a viewer shown no text would take it for an empty file. A file of more than
    VIEWER_SHOWS_LINES lines is refused with *FileTooLongToShowError*. Its callouts and what its steps reach are those
    shown, the file view's filters deciding which (*FileViewFilter*); a read that sends none holds every one."""

    def __init__(self, session: Session, path: str, reads: RuleReads | None = None, shown: FileViewFilter | None = None) -> None:
        reads = reads or RuleReads()
        self._session = session
        self._shown = shown or FileViewFilter(session)
        self._reads_rules = reads.rules
        self._cross_file = reads.cross_file
        self._reads_graph = reads.reads_graph
        self._text = session.session_files.read(path)
        if not self._text.exists:
            raise NamedPathNotFoundError(path, session.checkout.root)
        lines = self._text.text.count("\n") + 1
        if lines > VIEWER_SHOWS_LINES:
            raise FileTooLongToShowError(self._text.path, lines)
        self._path = self._text.path
        self._names_of_this_file: dict[tuple[str, str | Path | None], bool] = {}

    @property
    @data_field
    def path(self) -> Annotated[str, SourceFile]:
        return self._path

    @property
    @data_field
    def text(self) -> str:
        return self._text.text

    @property
    @data_field
    def language(self) -> str:
        return self._text.language

    @property
    @data_field
    def version(self) -> str:
        """The version of the file's content as read, a hash of its bytes, as read_file answers it: what a page that shows
        the file whole hands session.graph_changes_after, which answers once the file holds another."""
        return self._text.version

    @property
    @data_field
    def rendered_form(self) -> str:
        """The form a viewer opens the file rendered in, beside its source, such as markdown; none for a file it shows
        only as source."""
        return self._text.rendered_form

    @property
    @data_field
    def comments(self) -> list[FileComment]:
        """The comments on lines of this file of the chat chosen for messages, whose comments a page shows; none while no
        chat is chosen or the one chosen is not checking in."""
        chat = self._session.sessions.fix_sending.chat
        return chat.comments.on(self._path) if chat is not None else []

    @property
    @data_field
    def changes(self) -> list[FileChange]:
        """What changed in this file: while comments on it are processed, what the chat changed for them, the file as it
        read when the first of them was sent against the file now, a change made by hand meanwhile not told apart from
        the chat's; else what is not committed, the file as its branch last committed it against the file now. None for
        a file its branch never committed or has not changed."""
        sent = next((comment.sent_text for comment in self.comments if comment.state == CommentState.PROCESSED and comment.sent_text), None)
        before = sent if sent is not None else self._committed_text
        if before is None:
            return []
        return self._changes_since(before)

    @property
    def _committed_text(self) -> str | None:
        """The text the file's branch last committed, asked of git only for a file the branch changed: the changed
        files are kept a moment for every page, so an unchanged file starts no git."""
        checkout = self._session.checkout
        path = Path(checkout.root) / self._path
        if path.resolve() not in self._session.session_files.branch_changes.files():
            return None
        return checkout.repo.working_tree.committed_text(path)

    def _changes_since(self, text: str) -> list[FileChange]:
        before, now = text.splitlines(), self.text.splitlines()
        opcodes = SequenceMatcher(None, before, now, autojunk=False).get_opcodes()
        return [FileChange(_CHANGE_KINDS[tag], self._changed_lines(j1, j2), before[i1:i2]) for tag, i1, i2, j1, j2 in opcodes if tag != "equal"]

    def _changed_lines(self, start: int, end: int) -> Range:
        """The lines now from start to end, counted from 0 and end excluded; removed lines hold none, so they sit on the
        line after them."""
        return self.range(start + 1, end if end > start else start + 1)

    @property
    @data_field
    def folds(self) -> list[Fold]:
        """A fold for each class, operation, and property read in this file, and in a markdown file for each heading's
        section, as the session's knowledge graph keeps them on the file's File node, in line order; none while the
        viewer asks for no folds and no rules."""
        if not self._reads_graph:
            return []
        kinds = self._fold_kinds
        nodes = [node for node in self._nodes() if node.type in kinds and node.end_line > node.line]
        folds = [*(Fold(self.range(node.line, node.end_line), kinds[node.type], node.name) for node in nodes), *self._section_folds()]
        return sorted(folds, key=lambda fold: (fold.range.start_line, -fold.range.end_line))

    @property
    @data_field
    def outline_fold_lines(self) -> list[int]:
        """The first lines of the members to fold as a code file opens with no node selected, so it reads as an outline of
        its classes: each operation or property folded as a block that sits directly in a class folded whole, in line
        order and each once. A module's own functions, and a block inside another block, stay open; a file that folds no
        class folds none, and so does one read with no folds."""
        folds = self.folds
        classes = [fold.range for fold in folds if fold.kind == "class"]
        blocks = [fold.range for fold in folds if fold.kind == "block"]
        members = [block for block in blocks if any(_holds(holder, block) for holder in classes) and not any(_holds(outer, block) for outer in blocks)]
        return sorted({member.start_line for member in members})

    def _section_folds(self) -> list[Fold]:
        """A fold for each heading's section of a markdown file that runs past its heading, named by its anchor, as the
        graph keeps them on its File node."""
        node = self._file_node
        if self.language != "markdown" or node is None:
            return []
        sections = self._session.graph.documents.sections(node)
        return [Fold(self.range(section.start_line, section.end_line), "section", section.anchor) for section in sections if section.end_line > section.start_line]

    @property
    def _fold_kinds(self) -> dict[str, FoldKind]:
        """The node types a file folds on, as each practice's reading names them: its classes fold whole, its operations
        and properties as a block."""
        readings = [output.guidance.reading for output in self._session.practices.every]
        members: dict[str, FoldKind] = {kind: "block" for reading in readings for kind in reading.member_types}
        return {**members, **{kind: "class" for reading in readings for kind in reading.class_types}}

    @property
    @data_field
    def steps(self) -> list[FileStep]:
        """Each step of a story test in this file that invokes or observes something the file view's filters show, in
        line order, as the session's graph links it; none while the viewer reads no rules, which never reads a graph,
        or while the graph holds no practice that reads steps. The session's graph is made current with this file read
        into it first, and with the files its steps reach, such as the code a story test imports, since a tree read
        opens a story's files only once it is opened and names no files (card 9b39e3b56078), so a step file the trees
        have not opened would answer no step and a step no call."""
        if not (self._reads_rules or self._cross_file):
            return []
        self._graph_current_with_what_steps_reach
        graph = self._session.graph
        steps = (node for practice in graph.practices.opened.values() for node in practice.reading.steps())
        nodes = [node for node in steps if node.source is not None and self._holds(node.source)]
        found = [FileStep(node.source.start_line, self._step_callouts(graph, node)) for node in nodes]
        return sorted((step for step in found if step.callouts), key=lambda step: step.line)

    @property
    @data_field
    def reaches(self) -> list[ReachedOn]:
        """What the lines of this file open in place, as the session's knowledge graph links the classes, operations and
        properties written in it (*LinesReached*): each member they call and each class they reach, on the line of the
        file the edge keeps, in line order; none while the viewer asks for no folds and no rules. With rules and no
        cross_file, the file is read on its own, as its rules are, so only what the file itself declares opens and the
        session's whole graph is never read for it; with folds alone, the session's graph reads this one file again;
        with cross_file, the session's graph is made current first, with this file read into it."""
        if not self._reads_graph:
            return []
        last_line = self.text.count("\n") + 1
        if self._reads_rules and not self._cross_file:
            return self._session.session_graph.alone.reached_in(self._alone_folder, self._located, last_line)
        if self._cross_file:
            self._graph_current_with_this_file
        else:
            self._graph_holds_this_file
        practices = self._session.graph.practices.opened.values()
        members = {kind for practice in practices for kind in (*practice.reading.class_types, *practice.reading.member_types)}
        held = [node for node in self._held_here() if node.type in members]
        reached = LinesReached(held)
        return [reach for named in dict.fromkeys(node.source.file for node in held) for reach in reached.within(named, 1, last_line)]

    def _step_callouts(self, graph: Graph, node: Node) -> list[StepCallout]:
        """A callout for each thing the step node invokes, then each it observes, on the first line its edge keeps
        (``named_on``), the step's own line when the edge keeps none; each with its source and the class it belongs to
        as its practice names it (``owner_of``)."""
        reached = [*(("call", edge) for edge in self._shown_edges(graph, "invokes", node)), *(("example", edge) for edge in self._shown_edges(graph, "observes", node))]
        return [StepCallout(kind, (edge.named_on or [node.source.start_line])[0], NodeSource(edge.child, owner=edge.child.practice.reading.owner_of(edge.child))) for kind, edge in reached]

    def _shown_edges(self, graph: Graph, kind: str, node: Node) -> list[Edge]:
        """The edges of kind from node to what the file view's filters show."""
        return [edge for edge in graph.edges.from_parent(kind, node) if edge.child.source is not None and self._shown.shows(kind, edge.child)]

    def _holds(self, source: Source) -> bool:
        """Whether source, named from its own root, sits in this file; the root is kept as the graph writes it, so a
        held graph's tens of thousands of nodes are each checked by one lookup, never by making a path (ryder-06)."""
        return self._is_this_file(source.file, source.root or None)

    @property
    @data_field
    def callouts(self) -> list[FileCallout]:
        """A callout for each link in this file to another file the file view's filters show, in line order, as the
        session's knowledge graph links the file's File node (``links`` edges): the section of the heading it names,
        or the whole file when it names none; and, from the File node's missing links, what is missing when the file or
        the heading is not there, which no filter hides, since a file not there is in no list.
        A file in another language, such as a story test whose steps link their domain terms, carries a callout only
        for a link to a file that is there, since its code can read as a link (``handlers[name](event)``)."""
        node = self._file_node
        if node is None:
            return []
        documents = self._session.graph.documents
        opened = [callout for edge in documents.links(node) for callout in self._callouts_of(edge)]
        missing = [callout for link in node.get_fact(MISSING_LINKS) or [] for callout in self._missing_callout(link)]
        return sorted([*opened, *missing], key=lambda callout: callout.line)

    @property
    def _file_node(self) -> Node | None:
        """The File node the session's knowledge graph holds for this file."""
        return self._session.graph.documents.file_node(self._located)

    def _callouts_of(self, edge: Edge) -> list[FileCallout]:
        """A callout on each line edge, a links edge, is named on, opening the heading's section the line's link names
        in the file it reaches, or the whole file; none into a file the file view's filters leave out."""
        documents = self._session.graph.documents
        target = edge.child if edge.child.type == FILE_NODE_TYPE else documents.target(Path(edge.child.source.root, edge.child.source.file))
        if target is None:
            return []
        named = self._named_from_root(Path(target.source.root, target.source.file))
        if not self._shown.shows_file(named):
            return []
        words, links = _by_line(edge.facts.get(LINK_WORDS, [])), _by_line(edge.facts.get(LINK_TARGETS, []))
        sections = {section.anchor: section for section in documents.sections(target)}
        callouts = []
        for line in edge.named_on:
            anchor = links.get(line, "").partition("#")[2]
            section = sections.get(anchor)
            lines = LineSpan(section.start_line, section.end_line) if section is not None else LineSpan(1, target.source.end_line)
            callouts.append(FileCallout(line, words.get(line, ""), links.get(line, ""), Range.of_text(named, target.source.text, lines)))
        return callouts

    def _missing_callout(self, link: dict) -> list[FileCallout]:
        """The callout of a link the File node keeps as missing, opening nothing and saying what is missing; none for a
        heading missing from a file the file view's filters leave out. A file not there is in no list, so no filter
        hides the callout that says so."""
        named = posixpath.normpath(posixpath.join(posixpath.dirname(self._path), link["link"].partition("#")[0]))
        there = self._session.graph.documents.target(Path(self._session.work_root, named)) is not None
        if there and not self._shown.shows_file(named):
            return []
        return [FileCallout(link["line"], link["words"], link["link"], Range(named, LineSpan(0, 0), ""), link["missing"])]

    def _named_from_root(self, path: Path) -> str:
        """path named from the session's root, as the file view names files."""
        resolved, root = path.resolve(), Path(self._session.work_root).resolve()
        return resolved.relative_to(root).as_posix() if resolved.is_relative_to(root) else resolved.as_posix()

    @property
    @data_field
    def violations(self) -> list[FileViolation]:
        """Each rule broken in this file, on the lines it names, one naming no line covering the first: with rules, those
        its own read finds and those a judge found in the session's latest judged reports; with cross_file, those only the whole working copy
        finds. A violation a person accepted is left out, whichever of the session's folders its read named the file
        from, as the panel's count leaves it out (*SessionGraph.violations_held*), so the two never disagree."""
        own = self._own_violations() if self._reads_rules else []
        shown = [violation for violation in self._unique([*own, *(self._cross_file_violations() if self._cross_file else [])]) if self._shown.shows_violation(violation)]
        found = self._session.accepted_violations.open_among(shown)
        return [FileViolation(violation, self.range(violation.line or 1, violation.end_line or violation.line or 1), self._guidance_stating(violation)) for violation in found]

    @property
    @data_field
    def files_left(self) -> str:
        """With cross_file, how many files a practice reads the check did not read: none of them uses this file or is used
        by it, but the rules that compare files did not see them; and, while it runs, how far the read of every file the
        Cross-file switch began is. Empty when none is left and no read runs."""
        return files_left_said(self._broken_over_all.files_left, self._session.graph.reads.every_file_said) if self._cross_file else ""

    def _guidance_stating(self, violation: Violation) -> str:
        """The slug of the guidance that states the rule violation breaks, of the session's practice that checks it;
        none for a practice the session does not hold."""
        output = next((practice for practice in self._session.practices.every if practice.name == violation.practice), None)
        return output.guidance.guidance_stating(violation.rule).slug if output is not None else ""

    def range(self, start_line: int, end_line: int) -> Range:
        """Lines start_line to end_line of this file, with the text they hold now."""
        return Range.of_text(self._path, self.text, LineSpan(start_line, end_line))

    def _nodes(self) -> list:
        """This file's nodes: with folds alone, as the session's knowledge graph holds them once it has read the file,
        none when the file holds none, since the graph saved in the work folder is a graph of hundreds of megabytes that took
        seconds to read for every file without a class; with rules, as the file's own read found them; else as the
        graph saved in the session's work folder holds them."""
        if not (self._reads_rules or self._cross_file):
            return self._in_session_graph()
        return self._in_this_file(self._alone, self._alone_folder) or self._in_this_file(self._saved_in_work_folder)

    def _in_session_graph(self) -> list[SavedNode]:
        """This file's classes and members as the session's knowledge graph holds them once it has read this file again.
        A file's own read reads every file its practices link it to, such as a story test's whole story map, so folds
        never make one."""
        self._graph_holds_this_file
        return [SavedNode.from_node(node) for node in self._held_here()]

    def node_holding(self, lines: Range) -> Node | None:
        """The innermost node the session's graph reads from this file whose lines hold lines, the graph made to hold
        this file as it is now; none when no node of any practice does, such as on plain notes."""
        self._graph_holds_this_file
        holding = [node for node in self._held_here() if node.source.start_line <= lines.start_line and lines.end_line <= node.source.end_line]
        return min(holding, key=lambda node: node.source.end_line - node.source.start_line, default=None)

    def _held_here(self) -> list[Node]:
        """Each node the session's graph holds that is read from this file, found by the files each practice's nodes
        name (*NodesByFile*), never by reading every node: a graph of the whole working copy holds tens of thousands,
        and reading each practice's every one to find the few of one file was most of a view's time (card
        2f59d5e59009)."""
        practices = self._session.graph.practices.opened.values()
        named = (node for practice in practices for node in practice.reading.in_graph.naming_lines_where(self._may_be_this_file))
        return [node for node in named if node.source is not None and self._holds(node.source)]

    def _may_be_this_file(self, named: str) -> bool:
        """Whether named, a file as a practice names it from its root, ends in this file's own name, so its nodes are
        worth comparing with this file (``_holds``)."""
        return named.replace("\\", "/").rpartition("/")[2].lower() == self._located.name.lower()

    def _own_violations(self) -> list[Violation]:
        """What reading the file on its own finds broken, and what a judge found broken in it, which no read finds."""
        alone = [violation for violation in self._alone.violations() if self._is_this_file(violation.location, self._alone_folder)]
        return [*alone, *self._judged()]

    def _judged(self) -> list[Violation]:
        """Each finding in this file of the judgment of each fidelity's latest judged report, as validate and its judge
        keep it, beside the report (*JudgedFindings*), each named from the project's top and marked over the innermost
        class or member of this file that holds its line. A judge names one line, and the viewer marks a rule the graph finds over
        the node it is found on, so a judged rule reads the same."""
        top, workpath = Path(self._session.checkout.root), Path(self._session.work_root)
        judged = [finding for report in self._latest_judged_reports() for finding in JudgedFindings(report, top, workpath).violations]
        return [self._over_its_node(finding) for finding in judged if self._is_this_file(finding.location, top)]

    def _latest_judged_reports(self) -> list:
        """The latest report each fidelity of the session's practices holds a judgment in; a newer one not judged yet
        leaves the judgment before it standing."""
        outputs = (output for practice in self._session.practices.every for output in practice.fidelities)
        latest = (next((report for report in reversed(output.validation_reports.listed()) if report.is_judged), None) for output in outputs)
        return [report for report in latest if report is not None]

    def _over_its_node(self, finding: Violation) -> Violation:
        """finding over the lines of the innermost class or member of this file holding its line, the nodes the viewer
        folds on; itself when none holds it."""
        line, kinds = finding.line, self._fold_kinds
        holding = [node for node in self._nodes() if node.type in kinds and line is not None and node.line <= line <= node.end_line]
        node = min(holding, key=lambda held: held.end_line - held.line, default=None)
        if node is None:
            return finding
        found_by = FoundBy(finding.rule, finding.practice, FoundOn(finding.node_id, finding.subject))
        return Violation(found_by, finding.message, Location(finding.location, node.line, node.end_line))

    def _cross_file_violations(self) -> list[Violation]:
        """What the whole working copy finds broken in this file that reading it alone does not."""
        alone = {self._key(violation) for violation in self._alone.violations() if self._is_this_file(violation.location, self._alone_folder)}
        return [violation for violation in self._broken_over_all.violations if self._is_this_file(violation.location) and self._key(violation) not in alone]

    def _unique(self, violations: list[Violation]) -> list[Violation]:
        """Each broken rule once, however many reads found it on the same lines."""
        seen: set[tuple] = set()
        kept = []
        for violation in violations:
            if self._key(violation) not in seen:
                seen.add(self._key(violation))
                kept.append(violation)
        return kept

    def _key(self, violation: Violation) -> tuple:
        """What tells one broken rule in this file from another, as the session's graph tells them apart for the panel's
        count (*ViolationIdentity*): the node it was found on, never its lines, when it names one, so a read made before
        the file's lines moved, such as a judged report, finds the same violation on the same node; else its
        lines. Every violation keyed here is in this file, whichever folder its read named the file from."""
        return ViolationIdentity(violation, self._located).key

    def _in_this_file(self, graph: SavedGraph | None, folder: Path | None = None) -> list:
        return [node for practice in graph.practices.values() for node in practice.nodes if self._is_this_file(node.file, folder)] if graph else []

    @property
    def _alone_folder(self) -> Path:
        """The folder the file read on its own names its nodes' files from: the project's root, so a file outside the
        session's own folder, such as a story test in the project's story_tests, is read too."""
        return Path(self._session.checkout.root).resolve()

    @cached_property
    def _alone(self) -> SavedGraph:
        return self._session.session_graph.alone.read(self._alone_folder, self._session.paths.path_named(self._path))

    @cached_property
    def _graph_holds_this_file(self) -> GraphLoaded | None:
        """The session's graph made to hold this file as it is now, once for this view of the file: as it is, when what
        the graph was read from keeps the file as it is now, else by reading this one file again, as the check after an
        edit does; none when nothing was read. Making the whole graph current instead reads the whole working copy
        whenever the graph holds less, such as after the Graph app read only the practices' folders, which takes many
        minutes on a large repository and holds every other call to the graph behind it (ryder-04)."""
        graph = self._session.graph
        if graph.manifest is not None and graph.manifest.file_key.keeps_as_is(self._located):
            return None
        return graph.refresh([str(self._located)])

    @cached_property
    def _graph_current_with_this_file(self) -> GraphRebuilt | None:
        """The session's graph made current once for this view of the file, with this file read into it: a session's
        graph opens by names, epics down to stories and modules, and reads a file only when something opens it
        (``SessionGraph.current``, card ff6d88a35590)."""
        return self._session.session_graph.current(files=[self._located])

    @cached_property
    def _graph_current_with_what_steps_reach(self) -> GraphRebuilt | None:
        """The session's graph made current once for this view of the file, with this file and the files its links lead
        to read into it (``PracticeReading.files_linked_in``), such as the code a story test imports, which its steps
        invoke and observe."""
        practices = self._session.graph.practices.opened.values()
        linked = [path for practice in practices for path in practice.reading.files_linked_in([self._located])]
        return self._session.session_graph.current(files=[self._located, *dict.fromkeys(linked)])

    @cached_property
    def _broken_over_all(self) -> BrokenInFile:
        """What the whole working copy finds broken in this file, with the session's graph made current first, so this file
        is in it as it is now."""
        self._graph_current_with_this_file
        return self._session.session_graph.broken_over_all(self._located)

    @cached_property
    def _saved_in_work_folder(self) -> SavedGraph | None:
        """The graph saved in the session's work folder, where the live graph of a session working in a folder of its own
        saves itself; none before it saved one, or one in a shape the graph no longer writes. Read only for the nodes of
        a file its own read finds none in."""
        saved = Path(self._session.work_folder) / GRAPH_FILE_NAME
        if not saved.is_file():
            return None
        try:
            return SavedGraph.from_file(saved)
        except SavedGraphOutdated:
            return None

    @cached_property
    def _located(self) -> Path:
        """This file on disk, found once: every node a read holds is compared with it."""
        return self._session.paths.path_named(self._path)

    def _is_this_file(self, named: str, folder: str | Path | None = None) -> bool:
        """Whether named, as a graph names a file (from folder, the session's root by default, or absolute), is this
        file; each name looked up once, since a read names the same few files on thousands of nodes, and on disk only
        when it ends in this file's own name, since a graph of the whole working copy names thousands of other files and
        finding each on disk takes about a second on a large repository (ryder-06)."""
        if not named:
            return False
        if (named, folder) not in self._names_of_this_file:
            path = Path(named)
            located = path if path.is_absolute() else Path(folder or self._session.work_root) / path
            self._names_of_this_file[(named, folder)] = Path(path.name) == Path(self._located.name) and located.resolve() == self._located
        return self._names_of_this_file[(named, folder)]


def _by_line(values: list[str]) -> dict[int, str]:
    """Each value an edge keeps written ``<line> <value>``, by its line."""
    return {int(line): value for line, _, value in (written.partition(" ") for written in values)}

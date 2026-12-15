"""One place a rule is broken. A graph rule records it on the node it checked, the saved graph keeps it as the same
data ``graph.return_nodes`` sends, the explorer shows it under the node's rule, and the validation report and the board
read it back from the saved graph."""

from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Annotated, TypedDict

from harness.graph.practice_rule import SCOPE_ALL, SCOPE_PATHS
from harness.graph.location import Location
from harness.installation.data_class import SourceFile, data_field

if TYPE_CHECKING:
    from harness.graph.graph import Node, Source
    from harness.graph.graph_rules_collection import GraphRule

# A judgment or scanner that cannot tie its finding to a file names this place.
UNKNOWN_LOCATION = "unknown"


class SourceLine:
    """One numbered line of the file a violation names."""

    def __init__(self, number: int, text: str) -> None:
        self._number = number
        self._text = text

    @property
    @data_field
    def number(self) -> int:
        return self._number

    @property
    @data_field
    def text(self) -> str:
        return self._text


class SourceLineData(TypedDict):
    """A SourceLine as ``data_of`` sends it."""

    number: int
    text: str


class ViolationData(TypedDict, total=False):
    """A violation as ``data_of`` sends it for ``graph.return_nodes`` and writes it in the saved graph."""

    rule: str
    message: str
    practice: str
    node_id: str
    subject: str
    location: str
    line: int | None
    end_line: int | None
    severity: str
    source: list[SourceLineData]


class FoundOn:
    """The node a violation was found on: its id and what it is (``Operation `checkout```); a finding that names no
    node leaves both out."""

    def __init__(self, node_id: str = "", subject: str = "") -> None:
        self.node_id = node_id
        self.subject = subject


NO_NODE = FoundOn()


class FoundBy:
    """What found a violation: the rule, the practice that checks it, and the node it was found on, when it names
    one."""

    def __init__(self, rule: str, practice: str = "", found_on: FoundOn = NO_NODE, requires_judge: bool = False, scope: str = SCOPE_PATHS) -> None:
        self.rule = rule
        self.practice = practice
        self.found_on = found_on
        # Whether the rule requires a judge, so what it found is a candidate for a reading, not an error.
        self.requires_judge = requires_judge
        # Where the rule runs for a validate given paths (``PracticeGraphRule.scope``).
        self.scope = scope


# What a checked rule finds is an error: a program decided it.
SEVERITY = "error"
# What a rule that requires a judge finds is a candidate: a place for a judge or a person to read, which may be fine.
CANDIDATE = "candidate"
# How many lines before and after a violation's own a reader is shown with it.
QUOTED_LINES_BEFORE = 2
QUOTED_LINES_AFTER = 4
NOWHERE = Location()


class Violation:
    """A rule broken at one place, or, for a rule that requires a judge, a candidate for a judge to read (``severity``):
    what found it (the rule, the practice that checks it, and the node it was found on),
    the message, and the file and lines (``location``). A finding that names no node, such as a draw.io scanner's or a judged
    rule's, leaves the node out; one that names no file is at ``unknown``."""

    def __init__(self, found_by: FoundBy, message: str, location: Location = NOWHERE) -> None:
        self._found_by = found_by
        self._message = (message or "").strip()
        self._location = location
        # The node's Source the lines around it are quoted from, read the first time a view asks for them; none until
        # quoted_from names it.
        self._quoted_from: Source | None = None
        self._source: list[SourceLine] | None = None

    @classmethod
    def from_data(cls, sent: ViolationData) -> Violation:
        """A violation sent as data, the way ``data_of`` writes it for ``graph.return_nodes`` and the saved graph."""
        found_on = FoundOn(str(sent.get("node_id") or ""), str(sent.get("subject") or ""))
        found_by = FoundBy(str(sent.get("rule") or ""), str(sent.get("practice") or ""), found_on, sent.get("severity") == CANDIDATE, str(sent.get("scope") or SCOPE_PATHS))
        location = Location(str(sent.get("location") or ""), sent.get("line"), sent.get("end_line"))
        return cls(found_by, str(sent.get("message") or ""), location)

    @property
    @data_field
    def rule(self) -> str:
        return self._found_by.rule

    @property
    @data_field
    def practice(self) -> str:
        return self._found_by.practice

    @property
    @data_field
    def node_id(self) -> str:
        return self._found_by.found_on.node_id

    @property
    @data_field
    def subject(self) -> str:
        """What the node the violation was found on is, such as ``Operation `checkout```; empty when it names no node."""
        return self._found_by.found_on.subject

    @property
    @data_field
    def location(self) -> Annotated[str, SourceFile]:
        return self._location.file or UNKNOWN_LOCATION

    @property
    @data_field
    def line(self) -> int | None:
        return int(self._location.line) if self._location.line else None

    @property
    @data_field
    def end_line(self) -> int | None:
        return int(self._location.end_line) if self._location.end_line else self.line

    def moved(self, held: Source, now: Source) -> Violation:
        """This violation where it stands once the node it was found on moved from held to now, as a refresh reads a node
        again below a line added above it: at the node's lines now when it stood at the node's lines, else at its lines in
        the node's file as far on as the node's first line went; itself when the node did not move, or the violation
        names lines of another file or none."""
        if self.line is None or self._location.file != (held.file or ""):
            return self
        if (self.line, self.end_line) == (held.start_line, held.end_line):
            lines = (now.start_line, now.end_line)
        else:
            shift = (now.start_line or 0) - (held.start_line or 0)
            lines = (self.line + shift, (self.end_line or self.line) + shift)
        if lines == (self.line, self.end_line):
            return self
        moved = copy.copy(self)
        moved._location = Location(self._location.file, *lines)
        return moved

    @property
    @data_field
    def message(self) -> str:
        return self._message

    @property
    @data_field
    def severity(self) -> str:
        """``candidate`` when the rule that found it requires a judge, else ``error``."""
        return CANDIDATE if self.is_candidate else SEVERITY

    @property
    def is_candidate(self) -> bool:
        """Whether a rule that requires a judge listed this for a reading, so nothing has decided it is wrong."""
        return self._found_by.requires_judge

    @property
    @data_field
    def scope(self) -> str:
        """Where the rule that found it runs for a validate given paths: ``paths`` or ``all``."""
        return self._found_by.scope

    @property
    def runs_over_all(self) -> bool:
        """Whether the rule that found it runs over the whole working copy, whatever paths a validate is given."""
        return self.scope == SCOPE_ALL

    def is_reported_for(self, paths: list[str], judge_all: bool) -> bool:
        """Whether a validate given paths (none: every place) reports it: one in those paths, as every validate does; one
        anywhere, of a rule that runs over the whole working copy; but a candidate of such a rule outside those paths only
        when the validate asks for the judged pass (judge_all), since reading every candidate in a repository is work a
        person chooses to start."""
        in_paths = not paths or self.is_under(paths)
        if self.runs_over_all:
            return in_paths or judge_all or not self.is_candidate
        return in_paths

    @property
    @data_field
    def source(self) -> list[SourceLine]:
        """The lines around the violation in the file ``quoted_from`` named, read from it the first time a view asks, so
        counting a report's violations reads no file; none for a violation never quoted."""
        if self._source is None:
            self._source = self._lines_around(self._quoted_from) if self._quoted_from is not None else []
        return list(self._source)

    @staticmethod
    def by_rule(violations: list[Violation]) -> dict[str, list[Violation]]:
        """violations under the rule each breaks, in the order they come; a violation that names no rule is ``unknown``."""
        grouped: dict[str, list[Violation]] = {}
        for violation in violations:
            grouped.setdefault(violation.rule or "unknown", []).append(violation)
        return grouped

    @property
    def described(self) -> str:
        """The message with what it was found on in front, the way a report lists it."""
        return f"{self.subject}: {self._message}" if self.subject else self._message

    def is_under(self, prefixes: list[str]) -> bool:
        """True when this violation's file is one of the path prefixes or sits under one; every file sits under ``.``, the
        top folder, as a check of the repository names it."""
        location = self.location.replace("\\", "/")
        folders = [prefix.replace("\\", "/").strip("/") for prefix in prefixes if str(prefix).strip()]
        return any(folder == "." or location == folder or location.startswith(f"{folder}/") for folder in folders)

    def quoted_from(self, location: str, source: Source) -> Violation:
        """This violation named from location, with the lines around it to be quoted from the file source names when a
        view asks for them (``source``): for a hit on a node, the node's own Source, its file under the folder its
        practice read it from; for a judged finding, which names no node, the file its judge named. A violation found on
        a node still holds that node's rule."""
        moved = copy.copy(self)
        moved._location = self._location.moved_to(location)
        moved._quoted_from = source
        moved._source = None
        return moved

    def _lines_around(self, source: Source) -> list[SourceLine]:
        """The lines around this violation's line in the file source names, as the graph read them."""
        line = self.line
        if not line:
            return []
        return [SourceLine(number, text) for number, text in source.numbered_lines(line - QUOTED_LINES_BEFORE, line + QUOTED_LINES_AFTER)]

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Violation) and self._identity == other._identity

    def __hash__(self) -> int:
        return hash(self._identity)

    @property
    def _identity(self) -> tuple:
        return (self.practice, self.rule, self.node_id, self._message, self.location, self.line, self.end_line)

    def __repr__(self) -> str:
        return f"Violation({self.rule!r}, {self.described!r} at {self.location}:{self.line})"


class Finding:
    """One thing a rule's check found: the node it found it on, what it says, and the lines it is on when they are not
    the node's own, such as a module helper only one class uses, which a class rule finds on the class but is on the
    helper's own lines. A viewer marks those lines. A checked rule may also list a finding no program can decide, such as
    two bodies that match once their names are set aside, as a candidate for a judge (candidate); a judged rule's
    findings are all candidates."""

    def __init__(self, node: Node, message: str, lines: tuple[int, int] | None = None, candidate: bool = False) -> None:
        self.node = node
        self.message = message
        self.lines = lines
        self.candidate = candidate

    def __repr__(self) -> str:
        return f"Finding({self.node.name!r}, {self.message!r})"


class NodeViolation(Violation):
    """A rule broken on a graph node: it holds the node's rule that found it (a *GraphRule*), and through that rule the
    node and its practice, so its rule, practice, node, and subject are theirs, not copies. A saved graph keeps it as
    the same data as any violation, which names them by slug, key, and id."""

    def __init__(self, found_by: GraphRule, message: str, location: Location = NOWHERE, candidate: bool = False) -> None:
        super().__init__(FoundBy(""), message, location)
        self.found_by = found_by
        # Listed for a judge by a rule a program otherwise decides.
        self._candidate = candidate

    @classmethod
    def at_node(cls, found_by: GraphRule, finding: Finding) -> NodeViolation:
        """A violation the rule found_by found on its node, on the lines finding names, else at the node's place in its
        file."""
        source = found_by.node.source
        start, end = finding.lines if finding.lines is not None else (source.start_line, source.end_line)
        return cls(found_by, finding.message, Location(source.file or "", start, end), finding.candidate)

    @property
    @data_field
    def rule(self) -> str:
        return self.found_by.slug

    @property
    @data_field
    def practice(self) -> str:
        return self.found_by.node.practice.key

    @property
    @data_field
    def node_id(self) -> str:
        return self.found_by.node.node_id

    @property
    @data_field
    def subject(self) -> str:
        node = self.found_by.node
        return f"{node.type} `{node.name}`"

    @property
    def is_candidate(self) -> bool:
        return self._candidate or self.found_by.requires_judge

    @property
    @data_field
    def scope(self) -> str:
        return self.found_by.scope

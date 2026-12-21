"""Graph. Practice graphs, nodes, edges, and the explorer tree."""

from __future__ import annotations

import inspect
import os
import re
import threading
from bisect import insort_right
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from functools import partial
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Annotated, Any, Callable, Collection, Iterable, Iterator, Optional


from harness.agent_tools import agent_tool, agent_toolset
from harness.annotations.annotation import hosted_only
from harness.annotations.name import Name
from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.installation.data_class import SourceFile, attribute_data, data_field, language_adapter
from harness.installation.files import command, skill
from harness.mcp.mcp_annotations import idempotent, long_call, mcp
from harness.graph.drawn_file import DrawnFile
from harness.graph.editable_facts import EditableFact, EditableFacts
from harness.graph.edge import CAME, GATHERED, WENT, Edge, EdgeFacts, EdgeIndex, EdgeType
from harness.graph.node_batch import BatchAnswered, BatchEdit, NodeBatch
from harness.graph.explorer import ExplorerEntry, ExplorerLevel, FilteredNode, FormatsSynched, GraphLoaded, GraphSaved, MadeInTree, NodeSource, Overlay, PlaceLabels, PracticeInventory
from harness.graph.fidelities_disagree import FidelitiesDisagree
from harness.graph.lines_reached import LinesReached
from harness.graph.file_lines import FileLines, PathKind, text_at
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, ChangeLog, FidelityFormat, FormatState, NodeChange
from harness.graph.edit_in_log import FileWrite
from harness.markdown.format import Format
from harness.graph.file_texts import FileTexts
from harness.graph.drawings_caught_up import DrawingsCaughtUp
from harness.graph.files_of_change import FilesHeldBack
from harness.graph.files_of_edit import edit_whole
from harness.graph.edits_taken_out import EditsTakenOut
from harness.graph.files_waiting import FilesWaiting
from harness.graph.render_stamps import RenderStamps
from harness.graph.moves_told import MovesTold
from harness.graph.write_failures import FailedWrite, HandEditConflict, NodeLeftAsItWas, WriteFailuresLogged, WriteFailuresTold
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.graph.graph_build import GraphBuild
import harness.graph.graph_app  # noqa: F401 - registers the Graph app with App, so the server health report lists it
from harness.graph.graph_practices import GraphPractices
from harness.graph.graph_reads import FILES_OPENED_AT_ONCE, GraphLetGo, GraphReads
from harness.graph.graph_synch import SYNCH_TURN_SECONDS, GraphSynch
from harness.graph.node_filter import Filter, FilterChoices, FilterRequest
from harness.graph.unchecked_files import UncheckedFiles
from harness.graph.violation_correction import ViolationCorrections
from harness.graph.graph_rules_collection import GraphRule, GraphRulesCollection
from harness.graph.load_scope import LoadScope
from harness.graph.location import Location
from harness.graph.pattern_overlays import GraphChecks, GraphOverlay, PatternOverlays
from harness.graph.practice_node_types import NODE_TYPE_TABLES
from harness.graph.rule_context import RuleCheckContext
from harness.graph.rules_not_run import EVERY_RULE_NOT_YET_RUN, RulesBatchNotYetRun, RulesNotRun
from harness.graph.schema_edges import SchemaEdges
from harness.graph.schema_rules import PracticeSchema, SchemaType
from harness.graph.document_files import DocumentFiles
from harness.graph.file_node import FILE_NODE_TYPE, HOLDS
from harness.graph.nodes_by_file import NodesByFile
from harness.graph.places_held import PlacesHeld
from harness.graph.nodes_by_path import NodesByPath
from harness.graph.nodes_touched import NodesTouched
from harness.graph.violated_over_all import ViolatedOverAll
from harness.graph.format_settings import FormatSettings
from harness.installation.context_config import ContextConfig
from harness.graph.saved_graph import GRAPH_FILE_NAME, WRITTEN_IN_FACT, FactValue, NodeFacts, NodeIdentity, SavedGraph, SavedGraphFile, SavedNode, SavedPractice
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.persistent_node import PersistentNode
    from harness.graph.graph_manifest import GraphManifest
    from harness.graph.graph_rebuilt import GraphRebuilt
    from harness.graph.rule_reach import RuleReach
    from harness.graph.violation import Violation
    from harness.guidance.guidance import FidelityGuidance, PracticeGuidance

class GraphFailure(Exception):
    def __init__(self, query: str, detail: str) -> None:
        super().__init__(f"{query}\n{detail}")
        self.query = query
        self.detail = detail


class PracticeNotOpenError(LookupError):
    """Raised when a node is asked for at a place in a practice the graph has not opened: the graph cannot say whether a
    node is there, so a page that shows one keeps it rather than taking it for removed."""

    def __init__(self, practice: str, path: str) -> None:
        super().__init__(f"the graph has not opened the practice {practice!r}, so it cannot say what is at {path}")
        self.practice = practice
        self.path = path


class PathHeldTwiceError(LookupError):
    """Raised when a node is asked for at a path two siblings of one name share, a fault ``duplicate_paths`` reports:
    which one is meant is never guessed, and a page that shows one keeps it rather than taking it for removed."""

    def __init__(self, practice: str, path: str) -> None:
        super().__init__(f"two {practice} nodes are at {path}, so the graph cannot say which one is meant: give each sibling a name of its own")
        self.practice = practice
        self.path = path


# The files a slice reads as markdown sections rather than code: a story map's and a scenario file's text.
MARKDOWN_SUFFIXES = frozenset({".md", ".markdown"})

# The fact a node keeps the fidelity it was read at under (``Node.read_at``).
READ_AT_FIDELITY = "read_at_fidelity"

# The operations that move a node to another place, which a replay passes in its own format once the graph holds the node
# where the move put it (``Graph._found_for``).
MOVES = frozenset({"move_under", "move_before"})
# The most nodes a practice's log of nodes held and let go of keeps (``PracticeNodes.keep_node_log``): a whole read holds
# every node again, which a reach compares by walking every node instead.
_NODES_LOGGED_AT_MOST = 200_000
# The readers of the nodes touched here (*NodesTouched*): the explorer tree, and the nodes' source order.
_EXPLORER_TREE = "explorer tree"
_SOURCE_ORDER = "source order"


class _BracketDepth:
    """How deep a run of source lines is inside parentheses, braces, and brackets, and the string it is inside, if any,
    read one line after another; brackets inside a string do not count."""

    _QUOTES = "\"'`"
    _OPENING = {"(": ("parens", 1), ")": ("parens", -1), "{": ("braces", 1), "}": ("braces", -1)}

    def __init__(self) -> None:
        self.parens = 0
        self.braces = 0
        self.brackets = 0
        self.quote = ""
        self.opened_call = False

    @property
    def closed(self) -> bool:
        return self.parens <= 0 and self.braces <= 0

    def read(self, line: str) -> None:
        self.brackets += line.count("[") - line.count("]")
        index = 0
        while index < len(line):
            index += self._read_character(line, index)

    def _read_character(self, line: str, index: int) -> int:
        """Read the character at index and answer how many characters it took: two for an escape inside a string."""
        char = line[index]
        if self.quote:
            if char == "\\":
                return 2
            self.quote = "" if char == self.quote else self.quote
        elif char in self._QUOTES:
            self.quote = char
        elif char in self._OPENING:
            name, step = self._OPENING[char]
            setattr(self, name, getattr(self, name) + step)
            self.opened_call = self.opened_call or char == "("
        return 1


def as_code_writes(text: str) -> tuple[str, ...]:
    """text as a line of a file can hold it: as it is, and as code writes it inside a string of the same quotes, each
    quote escaped (``refuses with \\"not paid\\"``). A step is found on its line by any of them."""
    return (text, text.replace('"', '\\"'), text.replace("'", "\\'"))


class Source:
    """Source text Monaco displays: file, start and end line, and text with each call marked. Its data is where it is:
    its file and its lines; its text is read from the file only when a view asks for it."""

    _file_data = attribute_data("file", Annotated[str, SourceFile])
    _start_line_data = attribute_data("start_line", int)
    _end_line_data = attribute_data("end_line", int)

    # Fixed fields, with no dictionary of its own: every node read from a file has one (card aef258b862b9).
    __slots__ = ("file", "start_line", "end_line", "root", "_text")

    def __init__(self, path: str, line_start: int, line_end: int) -> None:
        self.file = path
        self.start_line = line_start
        self.end_line = line_end
        self.root = ""
        self._text: str | None = None

    @classmethod
    def from_root(cls, root: str, location: Location) -> Source:
        """The lines location names in its file, a path from root, the folder its practice reads its source from."""
        source = cls(location.file, location.line or 0, location.end_line or 0)
        source.root = root
        return source

    @classmethod
    def whole_file(cls, relative: str, root: str) -> Source:
        """Every line of the file at relative under root; one line when it is empty or not there. The lines are counted of a
        file that is not UTF-8 too, which its practice keeps as one it cannot read and says why."""
        path = Path(root, relative) if root else None
        text = text_at(path, errors="replace") if path is not None and path.is_file() else ""
        end = text.count("\n") + (0 if not text or text.endswith("\n") else 1)
        return cls.from_root(root, Location(relative, 1, max(1, end)))

    @property
    def text(self) -> str:
        if self._text is None:
            self._text = self._read()
        return self._text

    def forget_text(self) -> None:
        """Forget the text read of the file, so the next ask reads it as the file now holds it."""
        self._text = None

    def align_to_label(self, label: str) -> None:
        """Point this slice at the call that contains the step label, through that call's close."""
        quote = label.split(" ", 1)[1] if " " in label else label
        lines = self._file_lines()
        if not quote or not lines:
            return
        written = as_code_writes(quote)
        hits = [index for index, line in enumerate(lines) if any(form in line for form in written)]
        if not hits:
            return
        chosen = min(hits, key=lambda index: (abs(index + 1 - self.start_line), index))
        self.start_line = chosen + 1
        self.end_line = self._call_end(lines, chosen)
        self._text = None

    def align_to_table_row(self, name: str) -> None:
        """Point this slice at the first row of a markdown table in its file that holds name as one of its cells, with
        or without the underline marks around it; left where it is when no row does."""
        for index, line in enumerate(self._file_lines()):
            cells = [cell.strip().strip("+").strip() for cell in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
            if name in cells:
                self.start_line = self.end_line = index + 1
                self._text = None
                return

    def widen_to_call_close(self) -> None:
        """Extend ``end_line`` through the call or block that starts on ``start_line``."""
        lines = self._file_lines()
        if not lines:
            return
        start_index = max(0, self.start_line - 1)
        closed = self._call_end(lines, start_index)
        if closed > self.end_line:
            self.end_line = closed
        self._text = None

    def align_to_example_export(self, name: str, declared_in: Path) -> None:
        """Point this slice at the fixture named ``name`` in declared_in, the file the story test imports it from, or
        the story test itself when it declares the fixture: a script's fixture function or exported constant
        (``export const DONE = {...}``), or a Python module's function or constant. Only that file is read, so an
        example is never placed at a declaration of the same name in a file the story test does not import."""
        if not self.root or not name or FileLines(declared_in).kind is not PathKind.FILE:
            return
        try:
            relative = whole_path(declared_in).relative_to(whole_path(self.root))
        except ValueError:
            return
        lines = FileLines(declared_in).lines
        python = relative.suffix.lower() == ".py"
        function = re.compile(rf"^(?:async\s+)?def\s+{re.escape(name)}\b" if python else rf"(?:export\s+)?function\s+{re.escape(name)}\b")
        constant = re.compile(rf"^{re.escape(name)}\s*(?::[^=\n]+)?=(?!=)" if python else rf"\bexport\s+const\s+{re.escape(name)}\b")
        for index, line in enumerate(lines):
            if function.search(line):
                end = self._indented_end(lines, index) if python else self._call_end(lines, index)
            elif constant.search(line):
                end = self._declaration_end(lines, index)
            else:
                continue
            self._point_at(Location(relative.as_posix(), index + 1, end))
            return

    def align_to_declaration(self, declared_in: Path, start_line: int, end_line: int) -> None:
        """Point this slice at lines start_line to end_line of declared_in, a file under its root its reader already
        read, such as the examples module a Python story test imports a fixture from; a file outside the root leaves it
        where it is, since a node names its file from its root."""
        if not self.root:
            return
        try:
            relative = whole_path(declared_in).relative_to(whole_path(self.root))
        except ValueError:
            return
        self._point_at(Location(relative.as_posix(), start_line, end_line))

    def _point_at(self, location: Location) -> None:
        """Point this slice at the lines location names, in its file under its root."""
        self.file = location.file
        self.start_line, self.end_line = location.line, location.end_line
        self._text = None

    def _declaration_end(self, lines: list[str], start: int) -> int:
        """The line a declaration ends on: the first from start where its braces, brackets and parentheses are all
        closed, so a multi-line object or list is read whole."""
        depth = _BracketDepth()
        for index in range(start, len(lines)):
            depth.read(lines[index])
            if depth.closed and depth.brackets <= 0 and not depth.quote:
                return index + 1
        return len(lines)

    def numbered_lines(self, first: int, last: int) -> list[tuple[int, str]]:
        """Lines first to last of the file this slice is in, each with its number, as a graph build read them; none when
        no file is there, such as a folder, so a quote never reads a folder's code files as one file."""
        if not self._is_file():
            return []
        lines = self._file_lines()
        return [(number, text.rstrip("\r")) for number, text in enumerate(lines[max(1, first) - 1 : last], max(1, first))]

    def _file_lines(self) -> list[str]:
        """The lines of the file this slice is in, or of every code file in its folder; a build reads each once."""
        full = self._full_path()
        return FileLines(full).lines if full is not None else []

    def _is_file(self) -> bool:
        full = self._full_path()
        return full is not None and FileLines(full).kind is PathKind.FILE

    def _directory(self) -> bool:
        full = self._full_path()
        return full is not None and FileLines(full).kind is PathKind.FOLDER

    def _full_path(self) -> Path | None:
        if not self.root or not self.file or self.file == ".":
            return None
        return Path(self.root, self.file)

    def _call_end(self, lines: list[str], start: int) -> int:
        if PurePosixPath(self.file or "").suffix.lower() in MARKDOWN_SUFFIXES:
            return self._section_end(start)
        return self._code_call_end(lines, start)

    def _section_end(self, start: int) -> int:
        """In markdown, where prose's apostrophes and links are no code: the last line of the section a heading on start
        opens, or start's own line for a step or any other line. The file's document is parsed once a build
        (``FileLines.document``), so a file of many headings is not scanned again for each node read from it."""
        section = FileLines(self._full_path()).document.section_lines(start + 1)
        return section[1] if section is not None else start + 1

    def _code_call_end(self, lines: list[str], start: int) -> int:
        """The line the call or block that opens at start closes on: the first where its parentheses and braces are
        all closed again after one has opened. A Python decorator, such as a shared story's scenario or step, closes
        its call on its own line, so it runs on through the function it decorates."""
        depth = _BracketDepth()
        for index in range(start, len(lines)):
            depth.read(lines[index])
            if depth.opened_call and depth.closed:
                return self._decorated_end(lines, index + 1) if lines[start].lstrip().startswith("@") else index + 1
        return max(self.end_line, start + 1)

    def _decorated_end(self, lines: list[str], after: int) -> int:
        """The last line of the function or class a Python decorator ending on line after (counted from 1) decorates: the
        last line indented under its def. After decorators stacked below, or no def at all, the decorator's own line."""
        found = next((index for index in range(after, len(lines)) if not lines[index].lstrip().startswith("@")), None)
        if found is None or not re.match(r"\s*(async\s+)?(def|class)\b", lines[found]):
            return after
        return self._indented_end(lines, found)

    def _indented_end(self, lines: list[str], found: int) -> int:
        """The last line, counted from 1, of the Python def or class on line found, counted from 0: the last line
        indented under it."""
        indent = len(lines[found]) - len(lines[found].lstrip())
        end = found
        for index in range(found + 1, len(lines)):
            if not lines[index].strip():
                continue
            if len(lines[index]) - len(lines[index].lstrip()) <= indent:
                break
            end = index
        return end + 1

    def _read(self) -> str:
        lines = self._file_lines()
        if not lines:
            return ""
        if self._directory():
            return "\n".join(lines)
        return "\n".join(lines[max(0, self.start_line - 1) : self.end_line])


# What a node answers for a fact its parsed object does not keep, so the object's value is read only once.
_NOT_HELD = object()
# The types of a fact no holder can change in place.
_NEVER_CHANGED_IN_PLACE = frozenset({str, int, float, bool, type(None)})



def _format_of_place(name: str) -> str:
    """The format a key of a node's written-in fact names: ``markdown`` for ``markdown`` and for ``markdown#2``, its
    second file of that format (``Node.written_at``)."""
    return name.split("#", 1)[0]

def counted(count: int, one: str, many: str) -> str:
    """`1 story`, `2 stories`: a count and what it counts, as the question before a removal names them."""
    return f"{count} {one if count == 1 else many}"


def listed(said: list[str]) -> str:
    """`a`, `a and b`, `a, b and c`: each of said, as a sentence lists them; empty for none."""
    if len(said) <= 1:
        return "".join(said)
    return f"{', '.join(said[:-1])} and {said[-1]}"


class Node:
    """children is the list populate writes on this node. Direct edges are the children. Grouped and relationship edges sit under one child named for the kind.

    A practice's parsed objects (a class, an operation, a scenario, a step) are nodes themselves: a practice reader adds
    the object it parsed to its practice graph, and rules read measurements straight from it. ``data`` holds only the
    facts the reader knows and the object does not, such as which folder a class sits in. A graph reloaded from
    ``graph.json`` holds plain nodes, whose saved facts are all in ``data``.
    """

    graph_facts: tuple[str, ...] = ()
    """The attributes of a parsed object that save with the graph, so a reloaded graph still answers ``get_fact``."""

    is_named_only = False
    """Whether the practice holds the node by the name its file's text gives it, the file not read yet, so the node says
    nothing of what it holds (``PracticeNodes.named_only``)."""

    is_group = False
    """Whether the node is a *RelationshipGroup*, which the explorer tree makes to hold the edges of one kind; never a
    node a practice read, whatever its name, so a class named OoadClass is a class."""

    is_area = False
    """Whether the node is a *RootArea*, one of the areas the explorer tree shows a practice's root in."""

    # Its data, the one shape every view is sent a node in: the fields the node keeps, under their own names. Its facts
    # are not sent with it, since a view of thousands of nodes would carry every fact of each.
    _node_id_data = attribute_data("node_id", str)
    _name_data = attribute_data("name", str)
    _type_data = attribute_data("type", str)
    _source_data = attribute_data("source", Optional[Source])

    def __init__(self, practice: PracticeGuidance, identity: NodeIdentity, source: Source | None) -> None:
        self.practice = practice
        self.type = identity["type"]
        self.node_id = identity["node_id"]
        # The path worked out last, with the count of times every path was forgotten and the schema it was worked out
        # under (``path``); none once a change to the node or a node above it forgot it (``forget_paths``).
        self._kept_path: tuple[int, PracticeSchema, str] | None = None
        # Held as is: a node just made has no path kept and nothing under it whose path to forget, and a restore makes a
        # hundred thousand (card 2f5349326f11).
        self._name = identity["name"]
        # Where it was read from; none for a node read from no source, such as a thin slice's increment.
        self.source: Source | None = source
        self.stage = ""
        self.data: NodeFacts = {}
        # The node's place in its practice's explorer tree, placed when it is first read (``children``, ``parent``).
        self._children: list[Node] = []
        self._parent: Node | None = None
        self._rules = None
        # Whether the rules that check this node ran on it (``rules_have_run``).
        self._rules_ran = False
        self.tree = NodeTree(self)

    @property
    def name(self) -> str:
        """The node's name, which its path is made of, as the path of every node under it is. A node a toolset made
        without its constructor, to list its tools, holds none, and the class after Node answers, as a toolset's name
        does (``AgentToolSetOrigin.name``)."""
        if "_name" in self.__dict__:
            return self._name
        return super().name

    @name.setter
    def name(self, name: str) -> None:
        self._name = name
        held_paths = self._held_paths()
        if held_paths is not None:
            held_paths.placed(self)

    def _held_paths(self) -> HeldPaths | None:
        """The paths of the graph that holds the node; none for a node no graph holds yet, or one a toolset made
        without its constructor, which has no practice."""
        practice = self.__dict__.get("practice")
        graph = practice.reading.graph if practice is not None else None
        return graph.paths if graph is not None else None

    @property
    def children(self) -> list[Node]:
        """The nodes the explorer tree places under the node, its practice's tree placed first when it is still to be."""
        self._trees_placed()
        return self._children

    @children.setter
    def children(self, children: list[Node]) -> None:
        self._children = children

    @property
    def parent(self) -> Node | None:
        """The node the explorer tree places the node under, its practice's tree placed first when it is still to be."""
        self._trees_placed()
        return self._parent

    @parent.setter
    def parent(self, parent: Node | None) -> None:
        self._parent = parent

    def _trees_placed(self) -> None:
        graph = self.practice.reading.graph if self.practice is not None else None
        if graph is not None:
            graph.practices.place_trees([self.practice])

    @property
    @data_field
    def type_label(self) -> str:
        """What a person reads the node's type as, which every view draws its kind by: the label its practice gives the
        type, such as Class for OoadClass, else the type's own name (``NODE_TYPE_TABLES``)."""
        return NODE_TYPE_TABLES.label_of(self.type)

    @property
    @data_field
    def removal_question(self) -> str:
        """What a page asks before it removes the node: its kind, its name and what goes with it, such as `Delete the
        scenario "Pay", with 3 steps and 1 example? Are you sure?`. Every page that removes a node asks this, so the
        Knowledge Graph, the File Explorer and the Story UI ask alike and none counts what goes for itself."""
        goes = self.removed_with
        return f'Delete the {self.removal_kind} "{self.name}"{f", with {goes}" if goes else ""}? Are you sure?'

    @property
    def removal_kind(self) -> str:
        """What the question before a removal calls the node's kind: its type label, each word apart."""
        return " ".join(Name(self.type_label).words)

    @property
    def removed_with(self) -> str:
        """What goes with the node when it is removed, in words: each kind of node the graph holds directly under it,
        counted, such as `3 classes and 1 module`; empty when none. Only the nodes directly under it are counted, never a
        file read or a walk further down, since every entry a view is sent asks it."""
        kinds = Counter(child.type_label for child in self.children if not child.is_group)
        return listed([counted(count, " ".join(Name(label).words), Name(label).many_of_kind) for label, count in kinds.items()])

    @property
    @data_field(key="practice")
    def practice_key(self) -> str:
        """The key of the practice that holds the node; empty for a node no practice holds yet."""
        return self.practice.key if self.practice is not None else ""

    @property
    def local_name(self) -> str:
        """What names the node among its siblings, by its practice's schema (``local_name_by``)."""
        return self.local_name_by(self.schema if self.practice is not None else None)

    @property
    @data_field
    def path(self) -> str:
        """The node's full identity, by its practice's schema (``path_by``): worked out once, and kept until the node
        or a node above it is renamed, let go of or moved (``HeldPaths``)."""
        held_paths = self._held_paths()
        if held_paths is None:
            return self.path_by(None if self.practice is None else self.schema)
        schema = self.schema
        kept = self._kept_path_by(schema)
        if kept is not None:
            return kept
        path = self.path_by(schema)
        self._kept_path = (held_paths.generation, schema, path)
        return path

    @property
    def path_kept(self) -> str | None:
        """The path last worked out for the node and not forgotten since, though the node may have moved; none when none
        is kept."""
        kept = self.__dict__.get("_kept_path")
        return kept[2] if kept is not None else None

    def _kept_path_by(self, schema: PracticeSchema | None) -> str | None:
        """The path kept for the node by schema, while it still holds; none when none is kept."""
        kept = self._kept_path
        if kept is None or kept[1] is not schema:
            return None
        held_paths = self._held_paths()
        return kept[2] if held_paths is not None and kept[0] == held_paths.generation else None

    def forget_paths(self) -> None:
        """Forget the path kept for the node and for every node placed under it (``EdgeIndex.placed_children``), whose
        paths start with the node's, so each is worked out again when next asked."""
        waiting, seen = [self], set()
        while waiting:
            node = waiting.pop()
            if id(node) in seen:
                continue
            seen.add(id(node))
            kept, node._kept_path = node._kept_path, None
            if node.__dict__.get("practice") is not None:
                if kept is not None:
                    node.practice.reading.in_graph.node_changed(node, kept[2])
                waiting.extend(node.graph.edges.placed_children(node))

    def local_name_by(self, schema: PracticeSchema | None) -> str:
        """What names the node among its siblings: the kebab case of its name (``place-order``), else, when schema says
        its type's nodes are named by their place (``named_by: place``), that type and its place among the parent's
        children of the same kind, counted from 1 (``step-2``), since a step's words change far more often than it
        moves. The schema says so, not the parsed object, so a graph read back from ``graph.json`` names its nodes the
        same way; with no schema every node is named by its name."""
        return self._local_name_of(self.name, schema)

    def path_named(self, name: str) -> str:
        """The node's path once it is named name, by its practice's schema: its path with its own local name the one
        name gives it (``local_name_by``), in the same folder under the same parent; its path as it is for a node named
        by its place. A rename's change keeps it, which the change log's paths follow (``NodeChange.new_path``)."""
        schema = self.schema if self.practice is not None else None
        path = self.path
        return path[: len(path) - len(self.local_name_by(schema))] + self._local_name_of(name, schema)

    def named_by_place(self) -> bool:
        """Whether the node's local name is its type and its place among its siblings (``local_name_by``), so its path
        changes when a sibling before it comes, goes or moves; a node of no practice is named by its name."""
        return self.__dict__.get("practice") is not None and self._named_by_place_in(self.schema) is not None

    def _named_by_place_in(self, schema: PracticeSchema | None) -> SchemaType | None:
        """The kind of schema declaring the node's type named by its place (``named_by: place``); none when it is named
        by its name."""
        named_by = schema.declaring(self.type, "named_by") if schema is not None else None
        return named_by if named_by is not None and named_by.field("named_by") == "place" else None

    def _local_name_of(self, name: str, schema: PracticeSchema | None) -> str:
        """What names the node among its siblings while it is named name (``local_name_by``)."""
        named_by = self._named_by_place_in(schema)
        if named_by is None:
            return Name(name).kebab
        place = next((index for index, sibling in enumerate(self._place_in_tree()[1], 1) if sibling is self), 1)
        return f"{named_by.key}-{place}"

    def path_by(self, schema: PracticeSchema | None, known: dict[int, str] | None = None) -> str:
        """The node's full identity: the local name of each node from the top of its tree down to it, joined by slashes
        (``sell-books/take-orders/place-order``), each in the folder schema names for its type (``path: increments``).
        A node a practice holds is placed by the direct edge that hangs it under its parent; a node parsed from a file
        no practice holds yet, by the tree its parser built (``_place_in_tree``), so an edit finds the graph's node for
        the part it changes by the same path. Worked out from the nearest node above it whose path is kept (``path``), so
        a node renamed or moved, which forgets the paths under it, is at its new path, and every node under it follows.
        The practice's root, and the top of a parsed tree, start the path. A parsed tree keeps no path, so a caller
        reading the paths of many of its nodes in one pass, while none moves, gives known: each path worked out is kept
        there by the node's id, and a node below one already in it starts from that path."""
        levels: list[str] = []
        node: Node | None = self
        seen: set[int] = set()
        while node is not None and id(node) not in seen and not node._is_top_of_tree(asked=node is self):
            above = None if node is self else (known or {}).get(id(node)) or (node._kept_path_by(schema) if schema is not None else None)
            if above is not None:
                levels.append(above)
                break
            seen.add(id(node))
            folder = node._folder_by(schema)
            name = node.local_name_by(schema)
            levels.append(f"{folder}/{name}" if folder else name)
            node = node._place_in_tree()[0]
        path = "/".join(reversed(levels))
        if known is not None:
            known[id(self)] = path
        return path

    def _folder_by(self, schema: PracticeSchema | None) -> str:
        """The folder the node stands in under its parent: the one schema names for its type (``path: increments``),
        then the one its practice's reading names for its own file (``PracticeReading.file_in_path``), as a class of a
        spec stands under the spec's name; empty with no schema."""
        if schema is None:
            return ""
        declaring = schema.declaring(self.type, "path")
        in_file = self.practice.reading.file_in_path(self) if self.practice is not None else ""
        folders = (declaring.folder if declaring is not None else "", in_file)
        return "/".join(folder for folder in folders if folder)

    def _place_in_tree(self) -> tuple[Node | None, list[Node]]:
        """The node this one hangs under and the children that node holds by the same kind of edge, this one among
        them: by the edge of its practice's graph that places it, its direct edge, else a grouped one, as a property is
        grouped under its class (``EdgeIndex.placing_edge``); none and only itself for a node no practice holds."""
        if self.practice is None:
            return None, [self]
        edge = self.graph.practices.part_of(self.practice).edge_index.placing_edge(self)
        if edge is None:
            return None, [self]
        return edge.parent, [held.child for held in self.graph.edges.from_parent(edge.kind, edge.parent)]

    def _is_top_of_tree(self, asked: bool) -> bool:
        """Whether the node is the top its path starts under, naming no level: its practice's root, or a model's own
        top node made on the graph, such as a story map, which hangs under nothing and is no type of the practice's
        schema, so its epics are at the paths a read of its files gives them."""
        if self.practice is None:
            return False
        if self is self.practice.reading.in_graph.root:
            return True
        return not asked and self.graph.edges.direct_edge(self) is None and self.type not in self.schema.types

    def set_fact(self, key: str, fact: FactValue) -> None:
        """Record one fact on this node for rules to read; facts save with the graph. A node that holds an equal fact
        already, as another object, is left as it is: a refresh sets most facts of the nodes it reads again or walks to
        the values they held, and noting each as a change took a tenth of a one-file check (card 2f5349326f11). The same
        object set again is noted, since its holder may have changed it in place, unless it is plain text or a number."""
        before = self.data.get(key, _NOT_HELD)
        if (before is not fact or type(fact) in _NEVER_CHANGED_IN_PLACE) and before is not _NOT_HELD and type(before) is type(fact) and before == fact:
            return
        held = self.practice is not None and self.practice.reading.in_graph is not None
        if held:
            self.graph.build.setting_fact(self, key, self.data.get(key, _NOT_HELD), fact)
        self.data[key] = fact
        if held:
            self.graph.build.facts_changed()
            self.practice.reading.in_graph.touched.note(self)
            if key in self.practice.reading.facts_naming_lines:
                self.files_changed()

    def set_facts(self, facts: NodeFacts) -> None:
        """Record each of facts on this node, as ``set_fact`` records one."""
        for key, fact in facts.items():
            self.set_fact(key, fact)

    def get_fact(self, key: str, default: FactValue = None) -> FactValue:
        """This node's fact, else the nearest ancestor's: a fact a whole file owns lives once, on the file's top node. A
        node no practice holds yet has only the ancestors its parser gave it; a held node's ancestors are those its
        practice's direct edges hang it under, read from the edges, never from the explorer tree, whose ``parent``
        places the practice's whole tree first: a node write asks for facts this way, and rebuilt the tree each time
        (#203). A held node no direct edge hangs, such as an operation's parameter, goes up to the node of its file an
        edge the explorer offers leads to it from (``belongs_to``): the parent its parser gave it is no part of the graph, so
        a node held from a saved graph has none, and the tree's parent is gone once the tree lets
        the node go (card 7c08e35f88b9)."""
        node, visited = self, set()
        while node is not None and id(node) not in visited:
            # Read once: a fact the parsed object keeps may be a property it works out each time it is read.
            held = getattr(node, key, _NOT_HELD) if key in node.graph_facts else _NOT_HELD
            if held is not _NOT_HELD:
                return held
            if key in node.data:
                return node.data[key]
            visited.add(id(node))
            node = node._parent if node.practice is None else (node.graph.edges.belongs_to(node) or node._parent)
        return default

    def keep_fact(self, key: str, fact: FactValue) -> None:
        """Record one fact on this node in place of the one it held: on its parsed object's own field when the object
        saves that fact (``graph_facts``), else among the facts the node keeps itself, so ``get_fact`` answers it
        either way."""
        if key in self.graph_facts:
            if self.practice is not None and self.practice.reading.in_graph is not None:
                self.graph.build.setting_fact(self, key, getattr(self, key, _NOT_HELD), fact)
                self.practice.reading.in_graph.touched.note(self)
            setattr(self, key, fact)
        else:
            self.set_fact(key, fact)

    def forget_fact(self, key: str) -> None:
        """No longer record the fact key among the facts the node keeps itself, so it holds the facts a node read anew
        holds."""
        if key in self.data:
            held = self.practice is not None and self.practice.reading.in_graph is not None
            if held:
                self.graph.build.setting_fact(self, key, self.data[key], _NOT_HELD)
            del self.data[key]
            if held:
                self.graph.build.facts_changed()
                self.practice.reading.in_graph.touched.note(self)

    def merge_fact(self, key: str, values: list) -> None:
        """Add values to a list fact this node keeps, each once, sorted: on its parsed object's own field when the
        object saves that fact, else among the facts the node keeps itself."""
        self.keep_fact(key, sorted(set(self.get_fact(key) or []) | set(values)))

    def has_fact(self, key: str) -> bool:
        """True when this node itself records the fact."""
        return self._holds_attribute(key) or key in self.data

    @property
    def facts(self) -> NodeFacts:
        """Every fact this node records: its saved attributes, then ``data``. This is what ``graph.json`` keeps."""
        found = {name: getattr(self, name) for name in self.graph_facts if hasattr(self, name)}
        found.update(self.data)
        return found

    def _holds_attribute(self, key: str) -> bool:
        return key in self.graph_facts and hasattr(self, key)

    @property
    def graph(self) -> Graph:
        """The graph that holds this node: its practice's."""
        return self.practice.reading.graph

    @property
    def schema(self) -> PracticeSchema:
        """This node's practice's schema, with its graph's pattern overlays applied."""
        return self.practice.reading.in_graph.rule_run.schema

    def is_one_of(self, types: tuple[str, ...]) -> bool:
        """Whether this node is of one of types, or of a type that is one of them (``PracticeSchema.types_it_is``)."""
        return not set(types).isdisjoint(self.schema.types_it_is(self.type))

    @property
    def fidelity(self) -> FidelityGuidance | None:
        """The fidelity of this node's practice that creates it, with its rules, templates, and actions; none when the
        practice's schema gives none."""
        return next(iter(self.fidelities), None)

    @property
    def fidelities(self) -> list[FidelityGuidance]:
        """The fidelity of this node's practice that creates it, then every higher fidelity of that practice."""
        names = self.schema.fidelities_for(self.type)
        return [fidelity for fidelity in self.practice.fidelities if fidelity.name in names]

    @property
    def rules(self) -> GraphRulesCollection:
        """The rules that apply to this node, from its practice and every fidelity of it, the practice it extends, and
        each pattern overlay its graph applies; each holds the violations found here and whether its check runs here."""
        if self._rules is None:
            self._rules = GraphRulesCollection.from_node(self)
            if self.practice is not None and self.practice.reading.in_graph is not None:
                self.practice.reading.in_graph.rules_made(self)
        return self._rules

    @property
    def rules_have_run(self) -> bool:
        """Whether the rules that check this node ran on it, so a rule that found nothing found it passing: on a graph
        opened by names, which reads a file with no rule run, only once a check ran them; on any other, always."""
        return self._rules_ran or self.practice is None or not self.practice.reading.graph.reads.opened_by_names

    def let_rules_go_unless_found(self) -> None:
        """Let this node's rules go when they found nothing here, as a check that ran them all leaves them: the next ask
        makes them again, and a node holding no violation reads as one whose rules were never made. Running the rules a
        catch-up had not yet run on 26 000 nodes kept about 95 MB of rule objects for good (card b0242b16771f). On a node
        they found something on, only the rules that found it stay (card b60121333034)."""
        if self._rules is None:
            return
        if self._rules.violations:
            self._rules.keep_only_failing()
            return
        self._rules = None
        if self.practice is not None and self.practice.reading.in_graph is not None:
            self.practice.reading.in_graph.rules_let_go(self)

    def rules_were_run(self) -> None:
        """Every rule that checks this node just ran on it."""
        self._rules_ran = True

    def rules_wait(self) -> None:
        """The rules that check this node are to run again: what they found is let go of, and the node is not checked."""
        self.forget_rules()
        self._rules_ran = False

    def rules_found(self, violations: list[Violation]) -> None:
        """Take violations as what the rules found on this node, in another graph that read its file with the same
        content."""
        self.forget_rules()
        for violation in violations:
            self.rules.restore(violation)
        self.rules_were_run()

    @property
    def has_rules_made(self) -> bool:
        """Whether this node's rules were made, without which no violation is on it."""
        return self._rules is not None

    @property
    def violations(self) -> list[Violation]:
        """Every violation found on this node, rule by rule; none while its rules were never made, since no rule found
        anything on it then, so a save of a large graph makes no rules only to find them empty (card 60058fc5eccd)."""
        return self._rules.violations if self._rules is not None else []

    @property
    def holds_violation_over_all(self) -> bool:
        """Whether a rule that runs over the whole working copy found a violation on this node, which a save of some
        files keeps wherever the node is; asked of every node of a graph saved, so it copies no rule's violations."""
        return self._rules is not None and self._rules.holds_violation_over_all

    def forget_found(self, slugs: set[str]) -> None:
        """Forget every violation the rules of slugs found on this node, so their checks find each again. A node whose
        rules were never made holds no violation, so none are made for it: a refresh of one file reached a few nodes,
        and making the rules of every other node of a large graph only to find them empty took seconds (#187)."""
        if self._rules is not None:
            self._rules.forget_found(slugs)

    def forget_rules(self, keeping: frozenset[str] = frozenset()) -> None:
        """Make this node's rules fresh, with no violation found yet but those the rules of keeping found here, which no
        check finds again."""
        kept = [violation for violation in self._rules.violations if violation.rule in keeping] if self._rules is not None else []
        self._rules = None
        self.violations_changed()
        for violation in kept:
            self.rules.restore(violation)

    def cut_ties(self) -> None:
        """Cut the node's ties to the other nodes of its graph, as the graph lets go of it for good: its place in the
        explorer tree with the groups the tree made under it (``NodeTree.cut_ties``), and its rules with the violations
        they found. Each tie is a cycle, a node and its place, a parent and its children, a rule and its violations, and
        a graph is frozen out of the collector's reach (*SettledHeap*), so a graph let go of stayed in the cdd server
        whole, about 750 MB of this repository's, until a whole walk of the heap; with its ties cut, reference counting
        frees the node as soon as nothing else holds it (card 31d5f328a751). A caller still holding the node reads its
        name, facts and source as before, and finds it under no node, over none, and holding no violation."""
        self.tree.cut_ties()
        if self._rules is not None:
            self._rules.cut_ties()
            self._rules = None

    def violations_changed(self) -> None:
        """Note that the violations on this node came or went, for a reader that keeps them from one refresh to the next
        (``PracticeNodes.judged``)."""
        if self.practice is not None and self.practice.reading.in_graph is not None:
            self.practice.reading.in_graph.judged.note(self)

    @property
    def source_file(self) -> str:
        """The file the node was read from, from its practice's root; empty for a node read from no source."""
        return (self.source.file if self.source is not None else "") or ""

    @property
    def file_language(self) -> str | None:
        """The format the node's file is written in (``python``, ``typescript``, ``drawio``, ...), as the format of its
        practice, else of another practice the graph holds, that reads the file's extension says; ``graph`` for a node
        read from no file of its own such as a module, or from a file no format reads; none for any other node without
        a file."""
        file = self.source_file
        if file in {"", "."}:
            return "graph" if self.type in {"Module", "Package"} else None
        return self.practice.formats.reading_with(Path(file), self.graph.practices.held.values()) or "graph"

    def read_at(self, fidelity: str) -> None:
        """Record the fidelity this node was read at, by the fidelity's name (``model``, ``code``), as a fact, so a
        saved graph keeps it. Its practice's reading calls this as it reads, deciding by what the content holds and
        never by the format it is written in: a class whose operations have no bodies is at the model fidelity in code,
        in a model document, or in a drawing. Record it on the node the test applies to, such as a class; its parts
        answer it too."""
        self.set_fact(READ_AT_FIDELITY, fidelity)

    @property
    def fidelity_read_at(self) -> str:
        """The name of the fidelity this node was read at, as its reading recorded it on the node or on the nearest
        node above it, so an operation, a property and a parameter take their class's; empty when no reading recorded
        one. ``node.fidelity`` answers another question: the fidelity that creates the node's type."""
        return str(self.get_fact(READ_AT_FIDELITY, "") or "")

    def is_read_at(self, fidelity: str) -> bool:
        """Whether this node was read at fidelity. A rule of one fidelity opens with it and leaves every other node
        out (``if not node.is_read_at("code"): return []``), since a rule of the code fidelity has nothing to judge on
        a class with no bodies. A node no reading recorded a fidelity for is read at none."""
        return self.fidelity_read_at == fidelity

    def written_at(self, location: Location) -> None:
        """Record that this node is written at location too, in another format than its own file's, or in a second file
        of a format it is written in already. One thing written in several files, such as a class a model document
        describes and code declares, is one node: it keeps the file of the format with the most detail as its source,
        and each other place as a fact (``written_in``), so the file view can show each of its files, an edit named by
        any of them finds it, its edits write every one of them, and a saved graph keeps them. The format is the one that
        reads location's file. The first place given in a format is its place in that format (``places``), which its
        reader gives the nearest file first; a place in another file of that format, such as a class carded in two model
        documents of its module, is kept beside it under the format's name and a count (``markdown#2``), one of
        ``all_places``. A place is moved when the same file gives it again, as a refresh of that file does. Its own file
        is no other place: a refresh that reads a document again finds the nodes the document alone wrote under the
        class it describes, and they stay as a fresh read leaves them."""
        if location.file == self.source_file:
            return
        written = Path(location.file)
        format_name = str(self.practice.formats.reading_with(written, self.graph.practices.held.values()) or "graph")
        held = dict(self.data.get(WRITTEN_IN_FACT) or {})
        key = next((name for name, place in held.items() if _format_of_place(name) == format_name and place and place[0] == location.file), None)
        if key is None:
            # Its own file's format is taken by its own file, so a second file of that format is that format's second.
            taken = {*held, self._own_format}
            key = format_name if format_name not in taken else next(f"{format_name}#{count}" for count in range(2, len(taken) + 3) if f"{format_name}#{count}" not in taken)
        held[key] = [location.file, location.line or 0, location.end_line or 0]
        self.set_fact(WRITTEN_IN_FACT, held)

    @property
    def _own_format(self) -> str:
        """The format of the file this node is read from, the one ``places`` gives first; empty for a node read from no
        source."""
        return "" if self.source is None else str(self.file_language or "graph")

    def not_written_in(self, file: str) -> None:
        """Take off this node's place in file, a file besides its own, once file no longer writes it, as a card whose
        line for a member was taken out or renamed; nothing when file never wrote it. A second file of the format, such
        as a class's second model document, becomes its place in that format."""
        held = dict(self.data.get(WRITTEN_IN_FACT) or {})
        kept = {name: place for name, place in held.items() if place[0] != file}
        if kept == held:
            return
        for name in [name for name in kept if "#" in name]:
            if _format_of_place(name) not in {*kept, self._own_format}:
                kept[_format_of_place(name)] = kept.pop(name)
        self.set_fact(WRITTEN_IN_FACT, kept)

    @property
    def places(self) -> dict[str, Location]:
        """Where this node is written, by format: its own file's format first, then each other format it is written in
        (``written_at``), one place each; a node read from no source, such as a thin slice's increment, has no file of
        its own. A second file of a format, such as a class's second card, is one of ``all_places``."""
        own = {} if self.source is None else {self._own_format: Location(self.source.file, self.source.start_line, self.source.end_line)}
        others = {name: Location(*place) for name, place in (self.data.get(WRITTEN_IN_FACT) or {}).items() if "#" not in name}
        return {**own, **{name: place for name, place in others.items() if name not in own}}

    @property
    def all_places(self) -> list[tuple[str, Location]]:
        """Every place this node is written in, each with its format: ``places`` first, then each second file of a
        format it is written in already, such as the second model document that cards a class (``written_at``), its own
        file's format among them."""
        own, held = self._own_format, (self.data.get(WRITTEN_IN_FACT) or {}).items()
        seconds = [(_format_of_place(name), Location(*place)) for name, place in held if place and ("#" in name or name == own)]
        return [*self.places.items(), *seconds]

    def place_in(self, file: str) -> Location | None:
        """Its place in file: the lines it is read from when that is file, else its place there in another format or a
        second file of one (``all_places``); none when file does not write it."""
        if self.source is not None and self.source.file == file:
            return Location(self.source.file, self.source.start_line, self.source.end_line)
        return next((place for _, place in self.all_places if place.file == file), None)

    @property
    def other_places(self) -> list[Location]:
        """Each place this node is written in besides its own file, as ``all_places`` lists them after its own; none for
        a node written only in its own file, which most are, found without working out its own file's format, so a save
        or a filter that asks it of every node in a large graph stays fast."""
        held = self.data.get(WRITTEN_IN_FACT)
        if not held:
            return []
        # Taken from the places it keeps, each format's first and then each second file of one, without working out its
        # own file's format: asked of every node below each entry of the trees, that took a third of an answer of 300
        # open stories (card d0a4d2f67de2).
        own = self.source_file
        firsts = [Location(*place) for name, place in held.items() if place and "#" not in name]
        seconds = [Location(*place) for name, place in held.items() if place and "#" in name]
        return [place for place in [*firsts, *seconds] if not own or place.file != own]

    @property
    def written_files(self) -> list[Path]:
        """Each file this node's lines are written in, its own first, under its practice's source root: none for a node
        read from a folder, as a module node is from its module's folder, which holds no lines of its own."""
        if self.source is None or self.practice is None:
            return []
        root = Path(self.practice.reading.in_graph.source_root)
        files = [whole_path(root / place.file) for place in [self.source, *self.other_places] if place.file]
        return [file for file in files if not file.is_dir()]

    @property
    def failed_rules(self) -> list[str]:
        return self.rules.failed_slugs

    def place(self, location: Location) -> None:
        """Put this node at the lines location names, in its file under its practice's source root. A node its
        practice's reader found by a nearby line, such as a story's step, moves onto the lines that declare it."""
        self.source = Source.from_root(self.practice.reading.in_graph.source_root, location)
        self.files_changed()

    def files_changed(self) -> None:
        """Note that this node may name lines of other files than before, read from another or written in another place,
        so an edit of one of them finds it (``PracticeNodes.naming_lines_of``). Whatever gives a node the graph holds
        another file says so."""
        if self.practice is not None and self.practice.reading.in_graph is not None:
            self.practice.reading.in_graph.files_changed(self)

    def written_span(self, lines: list[str]) -> tuple[int, int]:
        """The first and last line it is written on in lines, its file's lines: its source's. A format whose node is
        written on more lines than its reader names, such as a markdown heading with its description under it, says
        so."""
        return self.source.start_line, self.source.end_line

    @property
    @data_field
    def file_named_by_tools(self) -> str:
        """The file its node tools name it by, from the project the graph reads, which a view sends each of its edits
        with: the file it was read from, unless the kind whose tools take it names another, as a Stories increment, written
        in the thin slice, is named by its story map's (``PracticeNodes.file_named_by_tools``); empty for a node no
        practice holds, which no tool takes."""
        if self.practice is None or self.source is None:
            return ""
        return self.practice.reading.in_graph.file_named_by_tools(self)


class RelationshipGroup(Node):
    """The child the explorer tree makes under a node to hold the nodes its grouped and relationship edges of one kind
    lead to, named and typed for that kind, such as ``invokes``. It is told from a node its practice read by what it is,
    not by its name matching its type: a practice reads nodes so named too, such as a mockup's UxMap or this
    repository's class OoadClass."""

    is_group = True
    # How the edges it holds are shown: grouped, as a class's properties, or as relationships, as an operation's invokes.
    holds_display = "relationship"


class RootArea(RelationshipGroup):
    """One area the explorer tree shows a practice's root in, such as the Story Map and the Increments of Stories: the
    entries the root's direct edges of one kind hang under it, shown together under the area's name
    (``PracticeNodes.explorer_areas``). It holds no node and no edge of its own: each entry stays the root's child, at
    its own path, so an edit, a filter or a path reads it as before, and the practice holds it as a group, so an explorer
    opens it by its id."""

    is_area = True

    def _is_top_of_tree(self, asked: bool) -> bool:
        """Always, as the practice's root is: the area names no level of a path and has none of its own, so an epic
        named like it, whose path is its name's, is never taken for it."""
        return True


def _home_rank(parent: Node) -> int:
    """How well parent serves as a node's home in the explorer tree, where the node writes its children: a node first,
    then the group of a grouped edge, such as the properties of the class that declares it, then a group of
    relationships, such as an operation's invokes of it. A home that does not hang on which caller the walk met first
    stays the same however much of the tree is placed again."""
    if not parent.is_group:
        return 2
    return 1 if getattr(parent, "holds_display", "") == "grouped" else 0


class OfferedKinds:
    """The edge kinds each practice offers to the explorer tree, in the order the tree places them, worked out once for
    one walk of the tree by the practice's edge index, rather than once for every node it places (card 60058fc5eccd)."""

    def __init__(self) -> None:
        self._of: dict[int, list[EdgeType]] = {}

    def of(self, index: EdgeIndex) -> list[EdgeType]:
        known = self._of.get(id(index))
        if known is None:
            offered = (edge_type for edge_type in index.types.values() if edge_type.is_offered)
            known = self._of[id(index)] = sorted(offered, key=lambda edge_type: edge_type.order)
        return known


class NodeTree:
    """One node's place in its practice's explorer tree, which the node makes once and keeps (``node.tree``): it puts
    the node under its parent and the nodes its edges lead to under it, takes it out again for a rebuild, and writes
    the node's entry with the entries below it. The node keeps its ``parent`` and ``children``; this part keeps whether
    the node's own children are placed yet.

    Its fields are fixed (``__slots__``), and it holds no mapping of groups until its node has one: every node of a
    graph has its place, 106,000 for main's graph, and a dictionary of fields and an empty mapping each held about
    20 MB (card aef258b862b9)."""

    __slots__ = ("_node", "_populated", "_in_tree", "_placed_whole", "_holders")

    def __init__(self, node: Node) -> None:
        self._node = node
        self._populated = False
        # Whether the node sits in the explorer tree, placed since it last left: a node new to the tree comes with the
        # parent its parse attached it to, which its first placement sets aside.
        self._in_tree = False
        # Whether the whole tree under the node, its practice's root, was placed once, so a rebuild may place again only
        # the nodes whose edges changed since.
        self._placed_whole = False
        # The group each kind of the node's relationship edges sits under, by kind, as placed since the node last left
        # the tree: a class related to thousands of others finds it at once, not along its children each time.
        self._holders: dict[str, Node] | None = None

    def holder_of(self, kind: str) -> Node | None:
        """The child named for kind that the node's grouped and relationship edges of that kind sit under, as placed
        since the node last left the tree; none when it has none."""
        return self._holders.get(kind) if self._holders is not None else None

    def populate(self, parent: Node | None = None) -> None:
        """Put the node under parent in the explorer tree, then each node its edges lead to under it, depth first, in
        the order its edges sit. The walk keeps its own stack: a chain of edges, such as operations each invoking the
        next, runs deeper than Python's call stack would let a node populating its children call itself. The edge kinds
        each practice offers are put in order once for the walk (*OfferedKinds*), not once a node. A practice's tree is
        placed by the first call that reads a place in it (*GraphPractices.place_trees*), on that call's thread."""
        offered = OfferedKinds()
        pending: list[Iterator[tuple[Node, Node | None]]] = [iter([(self._node, parent)])]
        while pending:
            step = next(pending[-1], None)
            if step is None:
                pending.pop()
                continue
            node, holder = step
            if node.tree._placed_under(holder):
                pending.append(node.tree._placements(offered))

    def leave(self) -> None:
        """Take the node out of the explorer tree, so the next populate places it again from its practice's edges, and let
        go of the groups the tree made under it, which that populate makes again (``_groups_let_go``)."""
        self._groups_let_go()
        self._node._children = []
        self._node._parent = None
        self._populated = False
        self._in_tree = False
        self._holders = None

    def rebuild(self) -> None:
        """Rebuild the explorer tree under the node, its practice's root, from its practice's edges after late-bound
        nodes or overlays. Once the whole tree was placed, only the nodes whose leaving edges came, went or moved since
        are placed again, with the node above each (``_place_again``): placing all 92,000 nodes of this repository's
        Clean Engineering tree again took 2 s of every one-file refresh (card 2f5349326f11). Else, or when too many
        changed, every node of the practice leaves the tree, then the node places them again."""
        in_graph = self._node.practice.reading.in_graph
        touched = in_graph.edge_index.parents_touched.take(_EXPLORER_TREE)
        if self._placed_whole and touched is not None:
            self._place_again(touched)
            return
        for node in [self._node, *in_graph.nodes(), *in_graph.named_only()]:
            node.tree.leave()
        self.populate()
        self._placed_whole = True

    def _place_again(self, touched: dict[int, Node]) -> None:
        """Place again under the node, its practice's root, the nodes touched, whose leaving edges changed: each lets go
        of the nodes it placed, then each still held that sits in the tree places its children again, going down only
        into nodes placed for the first time. A node let go of that no placing node took again sits under another node
        that lists it, if any does."""
        in_graph = self._node.practice.reading.in_graph
        index = in_graph.edge_index
        changed = touched
        freed = [let_go for node in changed.values() for let_go in node.tree._let_go()]
        waiting = [node for node in changed.values() if node is self._node or in_graph.node(node.node_id) is node]
        placing = True
        while placing:
            placing = False
            for node in waiting:
                if not node.tree._populated and (node is self._node or node._parent is not None):
                    node.tree.populate()
                    placing = True
        for node in freed:
            if node._parent is None and in_graph.node(node.node_id) is node:
                node._parent = node.tree._home_among(index)

    def _let_go(self) -> list[Node]:
        """Take the node's children out of the tree, and the nodes its groups held, so it places them again; the nodes
        it was the place of, which have none until a node places them again."""
        node = self._node
        freed: list[Node] = []
        for child in node._children:
            if isinstance(child, RelationshipGroup) and child._parent is node:
                for held in child._children:
                    if held._parent is child:
                        held._parent = None
                        freed.append(held)
                child._children = []
            elif child._parent is node:
                child._parent = None
                freed.append(child)
        self._groups_let_go()
        node._children = []
        self._populated = False
        self._holders = None
        return freed

    def cut_ties(self) -> None:
        """Take the node out of the explorer tree for good, with the groups the tree made under it, as its graph lets go
        of it (``Node.cut_ties``): the node and its place hold each other, as a parent and its children do, so none of
        them was freed but by the collector. The place then belongs to no node."""
        node = self._node
        if node is None:
            return
        for group in self._groups_made():
            group.tree.cut_ties()
        node._children = []
        node._parent = None
        self._populated = False
        self._in_tree = False
        self._holders = None
        self._node = None

    def _groups_let_go(self) -> None:
        """Let go of the groups the tree made under the node, as the node leaves the tree, whose next placing makes new
        ones in their place: each group still held the nodes once placed under it, and it and its place hold each other,
        so a tree placed whole again left every group it made before, 72,800 of this repository's graph, to the collector
        (card 31d5f328a751). The practice no longer opens a group let go of by its id."""
        groups = self._groups_made()
        if not groups:
            return
        in_graph = self._node.practice.reading.in_graph
        for group in groups:
            in_graph.let_go_of_group(group)
            group.tree.cut_ties()

    def _groups_made(self) -> list[Node]:
        """The groups the tree made under the node, each once: those among its children it is the place of, and those its
        relationship edges' kinds sit under."""
        node = self._node
        found = {id(child): child for child in node._children if child.is_group and child._parent is node}
        for holder in (self._holders or {}).values():
            found.setdefault(id(holder), holder)
        return list(found.values())

    def _is_direct_home(self, parent: Node) -> bool:
        """Whether parent, a node placing the node beside another node that already places it, is the node its first
        direct edge hangs it under, which then is its home: an example two scenarios write sits under the one that
        holds it, whichever the walk reaches first."""
        held = self._node._parent
        if held is None or held is parent or held.is_group or parent.is_group:
            return False
        return self._node.practice.reading.in_graph.edge_index.direct_parent(self._node) is parent

    def _home_among(self, index: EdgeIndex) -> Node | None:
        """The node that lists the node among its children, or the group of one that does, for a node let go of that no
        node placing again took: a node first, then a group."""
        node = self._node
        direct = index.direct_parent(node)
        if direct is not None and any(child is node for child in direct._children):
            return direct
        found: Node | None = None
        for edge in index.reaching(node):
            parent = edge.parent
            if any(child is node for child in parent._children):
                return parent
            holder = parent.tree.holder_of(edge.kind)
            if holder is not None and (found is None or _home_rank(holder) > _home_rank(found)) and any(child is node for child in holder._children):
                found = holder
        return found

    def serialize(self, seen: set[str] | None = None, via: Node | None = None, stack: set[str] | None = None, label: str = "") -> ExplorerEntry:
        """Write the node's full child list once, on its home parent, under the label its place gives it (via, else
        its home parent; its own name at the root).

        A relationship copy is empty. A node already on the path is a stub, so a call back to this step stops.
        """
        node = self._node
        seen = set() if seen is None else seen
        stack = set() if stack is None else stack
        place = via if via is not None else node.parent
        label = label or (PlaceLabels(place).of(node) if place is not None else node.name)
        if node.node_id in stack:
            return ExplorerEntry(node, label=label)
        first_home = (via is None or via is node.parent) and node.node_id not in seen
        if not first_home:
            return ExplorerEntry(node, [], label=label)
        seen.add(node.node_id)
        return ExplorerEntry(node, self._written_at_home(seen, stack | {node.node_id}), label=label, rules=self._shown_rules(), metrics=node.practice.reading.metrics_of(node), warnings=FidelitiesDisagree(node).warnings)

    def _placed_under(self, parent: Node | None) -> bool:
        """Join parent's children, taking parent as the node's own unless it has a better one; whether the node's own
        children are still to place, which is true only the first time."""
        node = self._node
        if not self._in_tree:
            self._in_tree = True
            node._parent = None
        if parent is not None:
            parent._children.append(node)
            if node._parent is None or _home_rank(parent) > _home_rank(node._parent) or self._is_direct_home(parent):
                node._parent = parent
        if self._populated:
            return False
        self._populated = True
        return True

    def _placements(self, offered: OfferedKinds) -> Iterator[tuple[Node, Node]]:
        """Each node an edge leads to from the node, with the node it goes under: the node for a direct edge, else the
        node named for the edge's kind, made when the first such edge is placed. Edges are placed kind by kind, but for
        the parts its practice lists in source order, which are placed in the order their file writes them. A kind no
        one filters by, the belongsTo back-edge and scopes, is no part of the explorer tree. The node's edges are read
        once, by kind, and whether each follows its file's order is asked once an edge: a class of thousands of
        operations asked it four times an edge. A node no edge leaves, as most are, places nothing."""
        node = self._node
        index = node.practice.reading.in_graph.edge_index
        leaving = index.leaving_by_kind(node)
        if not leaving:
            return
        types = offered.of(index)
        marked = [[(edge, self._follows_source(edge)) for edge in leaving[edge_type.kind]] for edge_type in types if edge_type.kind in leaving]
        # The node's parts its practice lists in source order, in the order their file writes them whatever their kind:
        # a describe's states and observations, or a story's background and scenarios, read as the file has them.
        written = sorted((edge for edges in marked for edge, follows in edges if follows and edge.display == "direct"), key=self._source_position)
        gathered = self._gathered_parts(types)
        for edges in marked:
            for edge, follows in self._edges_in_source_order(edges):
                if gathered and id(edge.child) in gathered:
                    continue
                if not follows or edge.display != "direct":
                    yield edge.child, node if edge.display in ("direct", GATHERED) else self._holder_for(edge.kind)
                    continue
                # The node's parts of every kind are placed together, where the first of them comes.
                for part in written:
                    yield part.child, node
                written = []

    def _gathered_parts(self, types: list[EdgeType]) -> set[int]:
        """The ``id`` of each of the node's parts another of its parts gathers, such as a member a class's concept groups:
        the tree shows it under the part that gathers it, not straight under the node."""
        gathering = [edge_type.kind for edge_type in types if edge_type.display == GATHERED]
        if not gathering:
            return set()
        edges = self._node.graph.edges
        parts = [edge.child for edge_type in types if edge_type.display == "direct" for edge in edges.from_parent(edge_type.kind, self._node)]
        return {id(edge.child) for part in parts for kind in gathering for edge in edges.from_parent(kind, part) if edge.child is not part}

    def _holder_for(self, kind: str) -> Node:
        """The child named for kind that grouped and relationship edges of that kind sit under, made the first time."""
        node = self._node
        holder = self.holder_of(kind)
        if holder is not None and holder._parent is node:
            return holder
        holder = self._holder_named(kind)
        if holder is None:
            holder = RelationshipGroup(node.practice, NodeIdentity(type=kind, node_id=f"{node.practice.key}:{kind}:{node.node_id}", name=kind), node.source)
            edge_type = node.practice.reading.in_graph.edge_index.types.get(kind)
            holder.holds_display = edge_type.display if edge_type is not None else "relationship"
            holder._parent = node
            node._children.append(holder)
            node.practice.reading.in_graph.hold_group(holder)
        if self._holders is None:
            self._holders = {}
        self._holders[kind] = holder
        return holder

    def _edges_in_source_order(self, matched: list[tuple[Edge, bool]]) -> list[tuple[Edge, bool]]:
        """matched, edges of one kind leaving the node, each with whether it leads to a part its practice lists in
        source order, with those parts in the order their file writes them, each in a place such a part held."""
        ordered = sorted((edge for edge, follows in matched if follows), key=self._source_position)
        if not ordered:
            return matched
        cursor = 0
        placed: list[tuple[Edge, bool]] = []
        for edge, follows in matched:
            if follows:
                placed.append((ordered[cursor], True))
                cursor += 1
            else:
                placed.append((edge, False))
        return placed

    def _follows_source(self, edge: Edge) -> bool:
        return edge.child.type in edge.child.practice.reading.source_ordered_types

    def _source_position(self, edge: Edge) -> tuple:
        source = edge.child.source
        return (source.file, source.start_line, edge.child.node_id)

    def _holder_named(self, kind: str) -> Node | None:
        """The child holding the edges of kind, never a part that only shares its name, such as a class's property
        named properties, which would otherwise hold its siblings and itself."""
        return next((child for child in self._node._children if child.name == kind and child.is_group), None)

    def _written_at_home(self, seen: set[str], path: set[str]) -> list[ExplorerEntry]:
        """The entries the node writes under it at its home place: each child, and in place of the child named for a
        relationship kind, each node an edge of that kind leads to, carrying its edge."""
        node = self._node
        labels = PlaceLabels(node).by_node_id()
        written: list[ExplorerEntry] = []
        for child in node.children:
            if not child.is_group:
                written.append(child.tree.serialize(seen, node, path, labels[child.node_id]))
                continue
            related = PlaceLabels(child).by_node_id()
            edges = {edge.child.node_id: edge for edge in node.graph.edges.from_parent(child.name, node)}
            written.extend(part.tree.serialize(seen, child, path, related[part.node_id]).placed_by(edges.get(part.node_id)) for part in child.children)
        return written

    def _shown_rules(self) -> list[GraphRule]:
        """The rules of the node the filter shows at its home place; none for a practice's root or a group."""
        node = self._node
        if node.is_group or node.type == "Practice":
            return []
        return node.rules.shown


class Inventory:
    """Every open practice the graph's views show (``graph.practices.shown``) as the explorer's inventory shows it, with
    the pattern overlays applied and those available, read from the graph."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    @property
    @data_field
    def practices(self) -> dict[str, PracticeInventory]:
        shown = self._graph.practices.shown
        return {key: PracticeInventory(practice) for key, practice in self._graph.practices.opened.items() if key in shown}

    @property
    @data_field
    def overlays(self) -> list[str]:
        return list(self._graph.overlays)

    @property
    @data_field
    def available_overlays(self) -> list[str]:
        return self._graph.applied_patterns.available


class AppliedOverlays(Inventory):
    """The inventory after a change of pattern overlays, with a sentence naming the patterns now applied, and those
    asked for that are no pattern the graph's project can use, with the ones it can."""

    @property
    @data_field
    def message(self) -> str:
        overlays = self._graph.applied_patterns
        label = ", ".join(pattern.pattern for pattern in overlays.patterns) or "none"
        applied = f"Applied pattern overlays: {label}."
        if not overlays.refused:
            return applied
        usable = ", ".join(overlays.available) or "none"
        return f"{applied} Not applied: {', '.join(overlays.refused)}. The patterns this project can use: {usable}."


@hosted_only
class GraphExplorer:
    """The explorer's queries on the graph, published as the graph's own tools under the toolset name ``graph``: mixed
    into *Graph*, whose practices, nodes, and pattern overlays it reads. Each query takes the filter its call asks for
    (a *FilterRequest*) and makes a *Filter* for it, so no filter stays chosen on the server between calls."""

    practices: GraphPractices
    applied_patterns: PatternOverlays
    node: Callable[[str], "Node | None"]

    @idempotent
    @mcp
    @agent_tool
    def practice_names(self) -> list[str]:
        """Return the name of every practice the graph can load, in the order the approach walks them."""
        return list(self.practices.held)

    @idempotent
    @mcp
    @agent_tool
    def inventory(self) -> Inventory:
        """Return each loaded practice's node and edge counts, node types, and rules, with the overlays applied and those available; explorer_trees answers the trees."""
        return Inventory(self)

    @idempotent
    @mcp
    @agent_tool
    def overlay_of(self, folder: str) -> Overlay:
        """Return the pattern overlay folder holds: folder itself or the overlay root above it, which must hold practices/."""
        root = self.applied_patterns.root_of(folder)
        if not (root / "practices").is_dir():
            raise GraphFailure("overlay_of", f"Not an overlay root (missing practices/): {folder}")
        return Overlay(str(root))

    @idempotent
    @mcp
    @agent_tool
    def filter_choices(self, practices: list[str], node_types: list[str], practices_before: list[str] | None = None) -> FilterChoices:
        """Return the node types a filter offers and those it chooses, with the relationships and rules of the chosen
        ones (of every offered one when none is chosen), once practices and node types are chosen. practices_before
        names the practices chosen before a change of practice: then node_types are those chosen before, the ones the
        new practices still hold stay chosen, and every node type of each practice added is chosen."""
        return FilterChoices(self, practices, node_types, practices_before)

    @idempotent
    @long_call
    @mcp
    @agent_tool
    def source(self, node_id: str) -> NodeSource | None:
        """Return the source of the node node_id: its file, text, and lines, with each class, operation, and property its lines reach, and each those reach in turn, so calls in it can be opened in place. The node's file is read first when the graph has not read it. None for an id with no source, such as a rule's row."""
        node = self.node(node_id)
        if node is None:
            return None
        node = self._held_once_read(node, self.reads.open_own_file)
        if node is None:
            return None
        reached = LinesReached([node, *self.member_nodes()])
        return NodeSource(node, members=self._sources_of(reached.members_from([node]), reached), reached=reached)

    @idempotent
    @long_call
    @mcp
    @agent_tool
    def source_at(self, practice: str, path: str) -> NodeSource | None:
        """Return the source of the node of practice at path, as source answers it for a node's id: the practice's root at the path '', any other node at its path exactly. A page that shows a node follows it by the practice and path the change log names each changed node by, and reads it here where another chat's rename or move put it, since its old id names it as it was. None when no node of practice is there, as once the node was removed. Refused when the graph has not opened the practice (*PracticeNotOpenError*), or two siblings of one name share the path (*PathHeldTwiceError*), since neither says the node is gone."""
        opened = self.practices.opened.get(practice)
        if opened is None:
            raise PracticeNotOpenError(practice, path)
        in_graph = opened.reading.in_graph
        if in_graph.root.path == path:
            return self.source(in_graph.root.node_id)
        node = in_graph.node_at_path(path)
        if node is None and in_graph.nodes_at_path(path):
            raise PathHeldTwiceError(practice, path)
        return self.source(node.node_id) if node is not None else None

    @idempotent
    @mcp
    @agent_tool
    def editable_facts(self, node_id: str) -> list[EditableFact] | None:
        """Return each value of the node node_id a person can change, such as a story's actor, kind and notes: what it is now, whether the graph has read it, the values it can have where they are fixed, and the node tool that writes another, with the arguments to call it with. The files the node is written in are read first. Empty for a node no tool edits; none for an id the graph does not hold."""
        node = self.node(node_id)
        if node is None:
            return None
        node = self._held_once_read(node, self.reads.open_viewed)
        return None if node is None else list(EditableFacts(node))

    @idempotent
    @mcp
    @agent_tool
    def correction_prompt(self, node_id: str, rule: str) -> str:
        """Return what Correct on the Graph app's banner sends the chat about rule broken on the node node_id: how to fix it test first, the node, its file and lines, the rule, the code, and what is wrong. Empty when the node does not break rule, or the graph holds no such node."""
        node = self.node(node_id)
        broken = node.rules.of_slug(rule) if node is not None else None
        return broken.correction.prompt if broken is not None and broken.is_failing else ""

    def fix_prompt(self, filter: FilterRequest | None = None, node_id: str = "") -> str:
        """What Fix rule and Fix all send the chat: one correction for each rule broken on each node the filter keeps,
        with only violations kept, and of the node node_id alone when one is named, as Fix this one on a rule of it
        sends; then, unless one node is named, the files no check has run the rules on, for the chat to check
        (*UncheckedFiles*). Empty when the filter keeps no broken rule and every file it reaches was checked."""
        wanted = Filter(self, {**(filter or {}), "violations": True})
        roots = (practice.reading.in_graph.root for practice in self.practices.opened.values())
        kept = (found.node for found in wanted.collect(roots) if not node_id or found.node.node_id == node_id)
        corrections = ViolationCorrections([rule.correction for node in kept if node is not None for rule in wanted.failing_rules(node)]).prompt
        unchecked = [] if node_id else [UncheckedFiles(wanted).said(practice) for practice in self.practices.opened.values()]
        return "\n\n".join(said for said in [corrections, *unchecked] if said)

    def source_members(self) -> list[NodeSource]:
        """Every class, operation, and property the open practices hold, each with the class it belongs to and what its
        lines open in place."""
        members = self.member_nodes()
        return self._sources_of(members, LinesReached(members))

    def members_reached_from(self, file: Path) -> list[NodeSource]:
        """Each class, operation, and property the lines of file, an absolute path, reach, and each those reach in turn,
        as ``source_members`` gives each; file is read first when the graph has not read it."""
        self.reads.open_files([file])
        members = self.member_nodes()
        reached = LinesReached(members)
        written = [node for node in members if node.source is not None and node.source.file and whole_path(Path(node.source.root, node.source.file)) == whole_path(file)]
        return self._sources_of(reached.members_from(written), reached)

    def member_nodes(self) -> list[Node]:
        """Every class, operation, and property the open practices hold."""
        declared = list(self.practices.opened.values())
        kinds = {node_type for practice in declared for node_type in (*practice.reading.class_types, *practice.reading.member_types)}
        return [node for practice in declared for node in practice.reading.in_graph.nodes() if node.type in kinds]

    def _sources_of(self, members: list[Node], reached: LinesReached) -> list[NodeSource]:
        """The source of each of members, with the class it belongs to, an operation's or property's owner fact, and what
        its lines open among reached."""
        classes = {node_type for practice in self.practices.opened.values() for node_type in practice.reading.class_types}
        return [NodeSource(node, owner="" if node.type in classes else str(node.get_fact("owner", "") or ""), reached=reached) for node in members]

    @idempotent
    @mcp
    @agent_tool
    @skill(name="read-graph")
    def return_nodes(self, filter: FilterRequest | None = None) -> list[FilteredNode]:
        """Return matching graph nodes as JSON, with ancestors, children, and relationships.

        filter keys: practice(s), type(s), name, rules, relationships;
        violations: true returns only failing nodes with only their failing rule rows, then the root of each practice
        with files no check has run its rules on, whose ``unchecked`` names them, as a broken rule there is not shown;
        paths: source path prefixes (relative to the folder, e.g. src/orders) a node must sit under. The first files under
        them that the graph has not read yet are read, and where others are left that may hold a node asked for, the root of
        their practice comes last, whose ``not_read`` names them.
        """
        wanted = Filter(self, filter)
        self.reads.list_every_name()
        self.reads.open_files(UncheckedFiles(wanted).files_to_read()[:FILES_OPENED_AT_ONCE])
        self.reads.whole_check.look_again()
        # Only the practices the filter names are walked: walking every practice's tree for a filter of one was most of
        # a 7-11 s answer for harness/chat (card bdf717056bba).
        opened = [practice for key, practice in self.practices.opened.items() if not wanted.practices or key in wanted.practices]
        unchecked = UncheckedFiles(wanted)
        roots = [(practice.reading.in_graph.root, unchecked.said(practice), "" if wanted.violations else unchecked.not_read(practice)) for practice in opened]
        return [*wanted.collect(root for root, *_said in roots), *(FilteredNode(root, [], [], unchecked=said, not_read=not_read) for root, said, not_read in roots if said or not_read)]

    @idempotent
    @mcp
    @agent_tool
    def explorer_trees(self, filter: FilterRequest | None = None) -> list[ExplorerEntry]:
        """Return the explorer tree of each practice the filter names, or of every loaded practice the graph's views show (a session's graph shows the practices switched on) when it names none, keeping each practice's root, the nodes the filter matches with their rules, and the nodes on the way to them; a session's graph keeps only the nodes in the session's areas when it holds any (``GraphPractices.narrowed``). Each root comes with the entries below it, closed: each keeps its rules and says how many entries below it were left out (children_left_out), which explorer_branch answers. filter takes the keys return_nodes takes."""
        wanted = Filter(self, self.practices.narrowed(filter))
        if wanted.name or wanted.formats:
            # A node not read yet is kept for a format by the files its names tell, so a server that has not listed
            # them yet showed a filter of code an empty tree, saying nothing.
            self.reads.list_every_name()
        self.reads.whole_check.look_again()
        opened = self.practices.opened
        shown = self.practices.shown
        named = [opened[key] for key in wanted.practices if key in opened] if wanted.practices else [practice for key, practice in opened.items() if key in shown]
        level = ExplorerLevel(wanted)
        return [tree for practice in named if (tree := level.opened(practice.reading.in_graph.root)) is not None]

    @idempotent
    @long_call
    @mcp
    @agent_tool
    def explorer_branch(self, node_id: str, filter: FilterRequest | None = None) -> ExplorerEntry | None:
        """Return the node node_id's explorer entry as the filter keeps it, with the entries below it, closed as explorer_trees closes them, once the files that hold them are read; None for an id the graph no longer holds. filter takes the keys return_nodes takes, the same filter the tree was read with."""
        node = self.node(node_id)
        if node is None:
            return None
        node = self._held_once_read(node, self.reads.open_viewed)
        self.reads.whole_check.look_again()
        if node is None:
            return None
        level = ExplorerLevel(Filter(self, self.practices.narrowed(filter)))
        kept = level.opened(node, node.parent)
        return kept if kept is not None else ExplorerEntry(node, label=level.label_at(node, node.parent))

    def _held_once_read(self, node: Node, read: Callable[[Node], None]) -> Node | None:
        """node once read has read its files: the node of its id the graph holds after the read, or, when the read took
        it out and held its place under another id, the node now at the path node had before the read (path identity,
        never its name); none when its practice holds neither. The node the read took out has no placing edge, so it
        stands at a path of its name alone with no children, and a pane that opened it by the id it drew showed it
        empty (card c03d9fe96bb4)."""
        node_id, path = node.node_id, node.path
        in_graph = node.practice.reading.in_graph if node.practice is not None else None
        read(node)
        held = self.node(node_id)
        if held is not None or in_graph is None:
            return held
        return in_graph.root if in_graph.root.path == path else in_graph.node_at_path(path)

    def made_in_tree(self, nodes: list[Node]) -> list[MadeInTree]:
        """Where the explorer tree shows each of nodes, which an edit made, read as explorer_trees reads them with no
        filter but the session's areas; none for a node the tree keeps nothing of, nor for one below another of nodes,
        which that one's entry holds, as a member's holds its parameter: sent again on its own, a member's parameters
        and each rule's text made a batch's answer of two members over 60 KB (card 5fa4d5351c19)."""
        level = ExplorerLevel(Filter(self, self.practices.narrowed(None)))
        made = {id(node) for node in nodes}
        return [placed for node in nodes if not _below_any(node, made) and (placed := MadeInTree.of(node, level)) is not None]

    def changed_in_tree(self, node_id: str) -> list[MadeInTree]:
        """Where the explorer tree shows the node node_id now, which an edit renamed, moved or changed, read as
        made_in_tree reads a node, its entry closed (``MadeInTree.closed``); none for an id the graph no longer holds,
        or a node the tree keeps nothing of."""
        node = self.node(node_id) if node_id else None
        placed = MadeInTree.of(node, ExplorerLevel(Filter(self, self.practices.narrowed(None)))) if node is not None else None
        return [] if placed is None else [placed.closed()]


def _below_any(node: Node, held: set[int]) -> bool:
    """Whether a node above node, its home parent or one above that, is one of held, by ``id``."""
    parent = node.parent
    while parent is not None:
        if id(parent) in held:
            return True
        parent = parent.parent
    return False


class PracticeNodes:
    """One practice's part of the graph that holds it: the root node its explorer tree starts from, the folder its
    source is read from, and its nodes, which it holds itself by id, by type, and the relationship groups its explorer
    tree puts edges under. The graph makes one for each practice it holds, keeps it, and gives it to the practice
    (``practice.reading.in_graph``), so code holding a practice asks it for its nodes
    (``stories.reading.in_graph.nodes("Story")``) instead of handing the practice back to the graph on every call. It holds
    four parts of its own, each made once: its edges, indexed by kind (``edge_index``), the run of its graph rules
    (``rule_run``), what a load does to the nodes it holds (``loading``), and what it takes back from saved records
    (``restore``). Each change to the nodes it holds counts as a change to the graph's build."""

    def __init__(self, graph: Graph, practice: PracticeGuidance) -> None:
        self.graph = graph
        self.practice = practice
        self._source_root: Path | None = None
        self._reads_under: list[Path] | None = None
        self._root: Node | None = None
        self._by_id: dict[str, Node] = {}
        # The nodes by type. A type offered before any node of it is read holds none yet; the types keep the order
        # each was first offered or held, so the explorer lists them the same way in every process.
        self._by_type: dict[str, list[Node]] = {}
        # The ``id`` of each node held by type, so whether a node let go of is still held is answered at once
        # (``holds_this``), never by walking every node of its type: a refresh that dropped a few hundred nodes asked it
        # of each, about a second of an add after a hand edit of a model document (card 3f1a7a65122c).
        self._held: set[int] = set()
        # Each node held by its name only, by its ``id``, its file not read yet (``named_only``): found by id, by path, by
        # file and in the tree, and left out of the nodes by type, so nothing a read works out of them takes one whose
        # members nobody read for a class with none.
        self._named_only: dict[int, Node] = {}
        # The relationship groups the explorer tree puts edges under, such as an operation's invokes; no node of the
        # practice, so the practice's nodes and rules leave them out, but an explorer opens them by id.
        self._groups: dict[str, Node] = {}
        self.edge_index = EdgeIndex(graph.build.changed, graph.paths.placed, graph.paths.moved_among_siblings)
        # Each node held and let go of since a refresh's rule reach began the log (``keep_node_log``), in order, with
        # whether it came or went; none while no log is kept, or once the log could no longer say, as when every node is
        # forgotten.
        self._node_log: list[tuple[str, Node]] | None = None
        # The nodes whose violations came or went (``Node.violations_changed``), for each reader that follows them, each
        # one let go of kept as what a reader needs of it (*NodeLetGo*).
        self.judged = NodesTouched(self.holds_this)
        # Those of its nodes a rule over the whole working copy found a violation on.
        self.violated_over_all = ViolatedOverAll(self)
        self._by_path = NodesByPath(self)
        self._by_file = NodesByFile(self)
        # The scope and source root of the refresh ``nodes_read_now`` last answered, with the files it names as paths
        # from that root, sorted.
        self._named_now: tuple[LoadScope, Path | None, list[str]] | None = None
        # Each node whose rules were made, by its id: the only ones a violation can be on (``ruled_nodes``).
        self._ruled: dict[int, Node] = {}
        # Each node held, let go of, placed, renamed, or whose own fact changed, for each reader that keeps what it
        # worked out of the nodes: putting them in source order, and the parts that compare every operation; each one let
        # go of kept as what a reader needs of it (*NodeLetGo*).
        self.touched = NodesTouched(self.holds_this)
        # The place of each node as it was when a refresh began, kept to the next one (*PlacesHeld*).
        self.places = PlacesHeld(self)
        # The folder the practice is read from as its tools name files, by the source root and project it was worked out
        # for (``file_read_from``), and, by node type, the kind whose tools name its nodes by another file, if any.
        self._tools_folder: tuple[tuple[Path | None, str], str] | None = None
        self._kinds_naming_another_file: dict[str, type | None] = {}
        self.rule_run = PracticeRuleRun(self)
        self.loading = PracticeLoading(self)
        self.restore = PracticeRestore(self)

    ## where the practice is read from, and its root

    @property
    def source_root_path(self) -> Path | None:
        """The folder the graph reads the practice's source from; none before a load chooses one."""
        return self._source_root

    @source_root_path.setter
    def source_root_path(self, root: Path | None) -> None:
        self._source_root = None if root is None else Path(root)

    @property
    def source_root(self) -> str:
        """The folder the graph reads the practice's source from, as text; empty before a load."""
        return "" if self._source_root is None else str(self._source_root)

    @property
    def reads_under(self) -> list[Path] | None:
        """The folders the practice is set to read under, for a graph that knows no session;
        none where the practice asks its session (``PracticeReading.folders_read``)."""
        return self._reads_under

    @reads_under.setter
    def reads_under(self, folders: list[Path] | None) -> None:
        self._reads_under = None if folders is None else [Path(folder) for folder in folders]

    @property
    def root(self) -> Node:
        """The node the practice's explorer tree starts from, which holds the facts about the practice as a whole."""
        if self._root is None:
            raise GraphFailure("root", f"{self.practice.key} is not open in this graph")
        return self._root

    @property
    def explorer_areas(self) -> tuple[tuple[str, str], ...]:
        """The areas the explorer tree shows the practice's root in: the practice's own (``PracticeReading.explorer_areas``),
        then each that an overlay applied to it adds (``GraphOverlay.explorer_areas_of``), such as the CDD tool
        pattern's CDD annotations."""
        added = (area for overlay in self.graph.applied_patterns.overlays_for(self.practice) for area in overlay.explorer_areas_of(self.practice))
        return (*self.practice.reading.explorer_areas, *added)

    def types_read_on_opening(self, area: str) -> tuple[str, ...]:
        """The node types the overlays applied to the practice hang in the area called area when a view opens it on a
        graph opened by names (``GraphOverlay.types_read_on_opening``); none for an area filled only by what is read."""
        overlays = self.graph.applied_patterns.overlays_for(self.practice)
        return tuple(dict.fromkeys(node_type for overlay in overlays for node_type in overlay.types_read_on_opening(self.practice, area)))

    @property
    def is_open(self) -> bool:
        """Whether the practice is open in the graph, holding its root node."""
        return self._root is not None

    def hold_root(self, root: Node) -> None:
        """Keep root as the practice's root, held by its id but by no type, so no list of nodes holds it."""
        self._root = root
        self._by_id[root.node_id] = root
        self.graph.paths.placed(None)

    ## nodes

    def nodes(self, type: str | None = None) -> list[Node]:
        """Every node the practice holds, or only those of type, but for those held by their names only (``named_only``)."""
        if type is not None:
            return list(self._by_type.get(type, []))
        # Each taken whole first, so a view reading without the graph's reads while an edit holds a node of a new type
        # never meets the nodes changing size under it (graph_nodes_shown, card c03d9fe96bb4).
        return [node for group in tuple(self._by_type.values()) for node in tuple(group)]

    def named_only(self, type: str | None = None) -> list[Node]:
        """The nodes held by the names the text of their files gives, or only those of type: each of a file not read yet,
        whose read puts the node it makes in its place, under the same id."""
        return [node for node in tuple(self._named_only.values()) if type is None or node.type == type]

    def add_named(self, type: str, name: str, node_id: str, location: Location) -> Node:
        """The node of type called name the practice calls node_id, held by its name only at location, its file not read
        yet: the one it holds, put at location, else one made with no parsed object behind it."""
        held = self._by_id.get(node_id)
        if held is None:
            node = Node(self.practice, NodeIdentity(type=type, node_id=node_id, name=name), Source.from_root(self.source_root, location))
            node.is_named_only = True
            return self.add(node, node_id, location)
        if held.source.start_line != location.line:
            held.place(location)
        return held

    def nodes_read_now(self, type: str | None = None) -> list[Node]:
        """The nodes of type that the load or refresh in progress read: every one on a load, of the whole folder or of
        named files, which opens the practice from its root alone, so the nodes read from the documents a practice reads
        beside the files named, such as a folder's .context model documents, are among them (card 81a03d844366); only
        those read from its files on a refresh. The others were held from before. In a
        graph opened from its saved graph, they are plain nodes holding only their saved facts,
        never the objects the practice parsed. A practice that builds its own nodes from another practice's builds them
        from these, so it sees the same parsed objects however the graph was opened, and keeps the nodes it built
        before from the others."""
        scope = self.graph.scope
        if scope.edited_files is None or not self.graph.build.refreshing:
            return self.nodes(type)
        # The files named, resolved once for each refresh's scope and root, not on each of the eighteen or so asks of a
        # refresh (card 972d1a5df1db).
        if self._named_now is None or self._named_now[:2] != (scope, self._source_root):
            self._named_now = (scope, self._source_root, sorted(self.loading.from_root(whole_path(path) for path in scope.edited_files)))
        # Found by file, whatever their number, reading none of the hundred thousand nodes beside them: past 200 files
        # every node of the type was walked on each ask, 2.1 to 2.9 s a refresh (cards 2f5349326f11, 972d1a5df1db); by
        # type, as the practice holds them.
        types = {kind: place for place, kind in enumerate(self._by_type)}
        found = [node for file in self._named_now[2] for node in self._by_file.naming(file) if node.source.file == file and node is not self._root and type in (None, node.type)]
        return sorted(found, key=lambda node: types[node.type])

    def node(self, node_id: str) -> Node | None:
        """The practice's node called node_id, or the relationship group called node_id one of its nodes holds; none
        when it holds neither."""
        return self._by_id.get(node_id) or self._groups.get(node_id)

    def hold_group(self, group: Node) -> None:
        """Hold group, a relationship group one of the practice's nodes made, so an explorer opens it by its id."""
        self._groups[group.node_id] = group

    def area(self, name: str) -> Node:
        """The area of the practice's root the explorer tree shows under name (*RootArea*), made the first time and held
        so an explorer opens it by its id; made again under a root read again."""
        node_id = f"{self.practice.key}:Area:{name}"
        held = self._groups.get(node_id)
        root = self.root
        if held is None or held._parent is not root:
            held = RootArea(self.practice, NodeIdentity(type="Area", node_id=node_id, name=name), root.source)
            held._parent = root
            self.hold_group(held)
        return held

    def let_go_of_group(self, group: Node) -> None:
        """Hold group no longer, once the node that made it has left the explorer tree; a group of the same id made since
        in its place stays held."""
        if self._groups.get(group.node_id) is group:
            del self._groups[group.node_id]

    def holds(self, node_id: str) -> bool:
        """Whether the practice already holds a node called node_id."""
        return self._by_id.get(node_id) is not None

    @property
    def node_types(self) -> list[str]:
        """The node types the graph offers for the practice, those the practice offers and those it holds a node of, in
        the order each was first offered or held."""
        return list(self._by_type)

    def offer_node_types(self, types: Iterable[str]) -> None:
        """Offer these node types in the explorer's filter, before any node of them is read."""
        for node_type in types:
            self._by_type.setdefault(node_type, [])

    def add(self, node: Node, node_id: str, location: Location) -> Node:
        """Make node one of the practice's nodes, called node_id, at the lines location names in its file; the node the practice already
        calls node_id when there is one. A parsed object leaves the throwaway graph its parser built it in. It keeps the
        parent its parser gave it only when that parent is one of the practice's nodes too, such as an operation's class;
        the tree itself is built from the practice's edges, so the parent is read as the parser left it, never through
        ``Node.parent``, which places the practice's whole tree first: a code file read back after a member write adds
        one node per operation, and each add would rebuild the tree again (#203)."""
        existing = self._by_id.get(node_id)
        if existing is not None:
            return existing
        self._release_from_its_practice(node)
        node.practice = self.practice
        node.node_id = node_id
        parent = node._parent
        if parent is None or self._by_id.get(getattr(parent, "node_id", "")) is not parent:
            node.parent = None
        node.place(location)
        self.hold(node)
        node.forget_rules()
        self._contain_in_its_file(node, location)
        return node

    def _contain_in_its_file(self, node: Node, location: Location) -> None:
        """Hold the markdown file node was read from as a File node, named by the file and placed at all of it, that
        holds node: so a view asks the graph which nodes a document holds. A code file gets none, since its classes
        and modules already stand for it."""
        if node.type == FILE_NODE_TYPE or Path(location.file).suffix.lower() not in MARKDOWN_SUFFIXES:
            return
        holding = self.add_file(FILE_NODE_TYPE, location.file, Path(location.file).name)
        self.graph.edges.relate(HOLDS, holding, node)

    def file_node(self, relative: str) -> Node | None:
        """The File node of the markdown file at relative, under the practice's source root; none for a file it read
        no node from."""
        return self._by_id.get(self._file_node_id(FILE_NODE_TYPE, relative))

    def _file_node_id(self, type: str, relative: str) -> str:
        return f"{self.practice.key}:{type}:{relative}"

    def add_file(self, type: str, relative: str, name: str = "") -> Node:
        """The practice's node of type for the whole file or folder at relative, under its source root, such as a
        pattern's tier file or an aggregate's folder: the one it holds, else one made and added with no parsed object
        behind it. name defaults to the file's stem."""
        node_id = self._file_node_id(type, relative)
        held = self._by_id.get(node_id)
        if held is not None:
            return held
        source = Source.whole_file(relative, self.source_root)
        node = Node(self.practice, NodeIdentity(type=type, node_id=node_id, name=name or Path(relative).stem), source)
        return self.add(node, node_id, Location(source.file, source.start_line, source.end_line))

    def holding_mark(self) -> dict[str, int]:
        """How many nodes of each type the practice holds now, which ``held_since`` finds the nodes held after by."""
        return {kind: len(group) for kind, group in self._by_type.items()}

    def held_since(self, mark: dict[str, int]) -> list[Node]:
        """The nodes held since mark (``holding_mark``) was taken, each type's in the order they were held, read off
        the end of each type's nodes rather than by walking them all (#203). It holds while no node is dropped in
        between, as while a read records one part."""
        return [node for kind, group in self._by_type.items() for node in group[mark.get(kind, 0):]]

    def hold(self, node: Node, counted: bool = True) -> None:
        """Keep node, one of this practice's, by its type and its id; counted as a change to the graph unless the caller
        counts the many it holds as one (``PracticeRestore.nodes``)."""
        if counted:
            self.graph.build.changed()
            self.graph.paths.held()
        if node.is_named_only:
            self._named_only[id(node)] = node
        else:
            self._by_type.setdefault(node.type, []).append(node)
        self._held.add(id(node))
        self._by_id[node.node_id] = node
        if node.has_rules_made:
            self._ruled[id(node)] = node
        self.node_changed(node, node.path_kept)
        self.files_changed(node)
        self._logged_node(CAME, node)

    def keep_node_log(self) -> None:
        """Start a log of each node held and let go of, which a refresh's rule reach reads to find the nodes that came
        and went: walking every node of the practice before and after, about two dozen times a refresh, took 0.13 s of
        a one-file check on this repository (card 2f5349326f11). A log started again forgets what it held."""
        self._node_log = []

    def take_node_log(self) -> list[tuple[str, Node]] | None:
        """The log kept since ``keep_node_log``, ending it; none when no log was kept, or it could no longer say."""
        log, self._node_log = self._node_log, None
        return log

    def node_log_so_far(self) -> list[tuple[str, Node]] | None:
        """The log kept since ``keep_node_log``, still kept, as ``take_node_log`` answers it."""
        return self._node_log

    def _logged_node(self, change: str, node: Node) -> None:
        log = self._node_log
        if log is None:
            return
        log.append((change, node))
        if len(log) > _NODES_LOGGED_AT_MOST:
            self._node_log = None

    def node_at_path(self, path: str) -> Node | None:
        """The practice's node at path (``Node.path``), matched exactly: the first held of those read from each file it
        is written in; none when no node is there, or when two in one file are, since
        two siblings of one local name are a fault ``duplicate_paths`` reports, never a choice to guess."""
        held = self.nodes_at_path(path)
        files = [node.source_file for node in held]
        return held[0] if held and len(files) == len(set(files)) else None

    def nodes_at_path(self, path: str) -> list[Node]:
        """Every node of the practice at path, in the order they were held: one node as each file it is written in reads
        it, such as a story on the story map and in its scenarios file; none for a path no node is at."""
        return self._by_path.at(path)

    def naming_lines_of(self, file: str) -> list[Node]:
        """Each node of the practice that names a line of file, a path from its source root: one read from it, or placed
        in it by a fact, such as a story headed in a scenarios file (*NodesByFile*)."""
        return self._by_file.naming(file)

    def naming_lines_where(self, wanted: Callable[[str], bool]) -> list[Node]:
        """Each node of the practice that names a line of a file wanted says is one of those asked for, such as every
        file under a folder."""
        return self._by_file.naming_where(wanted)

    def files_read(self, *types: str) -> set[str]:
        """Each file a node of the practice, or one of types when some are named, is read from, as its nodes name it."""
        return self._by_file.read_from(frozenset(types) or None)

    def files_changed(self, node: Node) -> None:
        """Note that the files node names lines of may have changed (``Node.files_changed``)."""
        self._by_file.changed(node)
        self.touched.note(node)

    def rules_made(self, node: Node) -> None:
        """Keep that node's rules were made (``Node.rules``)."""
        self._ruled[id(node)] = node

    def rules_let_go(self, node: Node) -> None:
        """Keep that node's rules were let go of (``Node.let_rules_go_unless_found``), so no violation is asked of it."""
        self._ruled.pop(id(node), None)

    def ruled_nodes(self) -> list[Node]:
        """Every node the practice holds whose rules were made: every node holding a violation is one of them, and a
        refresh or a save that asked each of a hundred thousand nodes for its violations asks only these (card
        2f5349326f11)."""
        return [node for node in list(self._ruled.values()) if node is not self._root and self.holds_this(node)]

    def node_changed(self, node: Node, path: str | None) -> None:
        """Note that node was held, let go of, renamed or moved, and was at path until then, so the nodes by path look at
        it again (*NodesByPath* ``changed``). A node let go of took its violations with it, so the readers of those are
        told too, and keep what they need of it in its place, not the node they were told of while it was held: a
        reader of violations asked only by a check kept every node the hand edits after it let go of (card
        b60121333034)."""
        self._by_path.changed(node, path)
        self.touched.note(node)
        if id(node) not in self._held:
            self.judged.note(node)

    def holds_this(self, node: Node) -> bool:
        """Whether node itself, not another of its id, is among the practice's nodes."""
        return id(node) in self._held

    def in_held_order(self, groups: list[list[Node]]) -> None:
        """Put the nodes of each group, all held by the practice, in the order it holds them: by their type's place,
        then their own among that type's, one held by its name only after every other. Each type's places are worked
        out once for every group: found node by node, each walked its type's nodes, 3,897 walks of 16,000 nodes, 1.5 s of
        the 3.9 s check of one file on this repository (card 94ec19ac1b39)."""
        types = {kind: place for place, kind in enumerate(self._by_type)}
        places: dict[str, dict[int, int]] = {}

        def place_of(node: Node) -> tuple[int, int]:
            kind = None if node.is_named_only else node.type
            if kind not in places:
                held = self._named_only if kind is None else (id(each) for each in self._by_type[kind])
                places[kind] = {key: index for index, key in enumerate(held)}
            return (len(types) if kind is None else types[kind]), places[kind][id(node)]

        for group in groups:
            group.sort(key=place_of)

    def duplicate_paths(self) -> dict[str, list[Node]]:
        """Each path two or more of the practice's nodes read from one file are at, with those nodes in the order they
        were held: siblings whose names have one kebab case, which nothing can tell apart by path. One node read from
        two files is one node written twice, not a duplicate."""
        found: dict[str, list[Node]] = {}
        for path, held in self._by_path.all():
            by_file: dict[str, list[Node]] = {}
            for node in held:
                by_file.setdefault(node.source_file, []).append(node)
            twins = [node for nodes in by_file.values() if len(nodes) > 1 for node in nodes]
            if twins:
                found[path] = twins
        return found

    def release(self, node: Node) -> None:
        """Let go of node when the practice holds it, so another practice can take it; nothing when another node holds
        its id."""
        if self._by_id.get(node.node_id) is not node:
            return
        self.graph.build.changed()
        self.graph.paths.placed(node)
        del self._by_id[node.node_id]
        bucket = self._by_type.get(node.type, [])
        if node in bucket:
            bucket.remove(node)
            self._held.discard(id(node))
            self._ruled.pop(id(node), None)
            self.node_changed(node, node.path_kept)
            self.files_changed(node)
            self._logged_node(WENT, node)

    def drop(self, nodes: Iterable[Node]) -> set[int]:
        """Drop nodes, each found by its id and its type, reading no other node (#203); answer the ``id`` of each."""
        dropped = {id(node): node for node in nodes}
        if not dropped:
            return set()
        self.graph.build.changed()
        self.graph.paths.held()
        by_type: dict[str, set[int]] = {}
        for node in dropped.values():
            if self._by_id.get(node.node_id) is node:
                del self._by_id[node.node_id]
            by_type.setdefault(node.type, set()).add(id(node))
        for kind, gone in by_type.items():
            if kind in self._by_type:
                self._by_type[kind] = [node for node in self._by_type[kind] if id(node) not in gone]
        self._held.difference_update(dropped)
        for key in dropped:
            self._named_only.pop(key, None)
        for node in dropped.values():
            self._ruled.pop(id(node), None)
            self.node_changed(node, node.path_kept)
            self.files_changed(node)
            self._logged_node(WENT, node)
        return set(dropped)

    def cut_ties(self) -> None:
        """Cut the ties of the root, every node and every relationship group to the others (``Node.cut_ties``), as the
        graph lets go of them for good, so reference counting frees each as soon as nothing else holds it."""
        held = [*self.nodes(), *self.named_only(), *self._groups.values()]
        if self._root is not None:
            held.append(self._root)
        for node in held:
            node.cut_ties()

    def forget_all(self) -> None:
        """Forget the root, every node, and every relationship group."""
        self.graph.build.changed()
        self.graph.paths.placed(None)
        self._root = None
        self._by_id.clear()
        self._by_type.clear()
        self._held.clear()
        self._named_only.clear()
        self._by_path.forget()
        self._by_file.forget()
        self._ruled.clear()
        self.touched.forget()
        self.judged.forget()
        self._groups.clear()
        self._node_log = None

    def put_in_source_order(self) -> None:
        """Hold the nodes of each type in the order their files and lines give them. A refresh holds the nodes it read
        again after those it kept, so without this a rule that reports the first of two nodes, such as the original of
        two duplicate bodies, would report another node after a refresh than after a fresh build. Once they were put in
        order, only the nodes touched since are: each takes its place among the others, which keep theirs, since
        an edit that moves a file's lines moves them alike. Sorting the hundred thousand nodes of this repository's graph
        again after each refresh took longer than reading the file refreshed (card 2f5349326f11)."""
        placed = self.touched.take(_SOURCE_ORDER)
        if placed is None:
            for kind, group in self._by_type.items():
                self._by_type[kind] = sorted(group, key=self._where_it_sits)
            self._by_path.forget()
        elif placed:
            for kind in {node.type for node in placed.values()} & self._by_type.keys():
                self._by_type[kind] = self._in_source_order(self._by_type[kind], placed)
            self._by_path.put_in_order(list(placed.values()))
        else:
            return
        self.graph.paths.held()

    def _in_source_order(self, group: list[Node], placed: dict[int, Node]) -> list[Node]:
        """The nodes of group, in source order but for those of placed, each put in its place."""
        ordered = [node for node in group if id(node) not in placed]
        for node in sorted((node for node in group if id(node) in placed), key=self._where_it_sits):
            insort_right(ordered, node, key=self._where_it_sits)
        return ordered

    def _where_it_sits(self, node: Node) -> tuple:
        """Where node sits: its file, its lines, then its id, which tells apart two nodes on one line."""
        return (node.source.file or "", node.source.start_line, node.source.end_line, node.node_id)

    def _release_from_its_practice(self, node: Node) -> None:
        """Take node out of the practice that holds it, in whichever graph that is, so this practice can take it."""
        practice = getattr(node, "practice", None)
        part = practice.reading.in_graph if practice is not None else None
        if isinstance(part, PracticeNodes):
            part.release(node)

    def unused_node_id(self, type: str, name: str) -> str:
        """``practice:type:name``, numbered from 2 when the practice already holds a node of that id."""
        base = f"{self.practice.key}:{type}:{name}"
        found, index = base, 2
        while found in self._by_id:
            found = f"{base}:{index}"
            index += 1
        return found

    def file_named_by_tools(self, node: Node) -> str:
        """The file node's tools name it by, from the project: the file it was read from, under the folder the practice
        is read from, unless the kind whose tools take its type names another (*PersistentNode*'s subclass overriding
        ``file_named_by_tools``, such as *Increment*), which is then asked. Every node of an answer is sent with it, so the
        folder is found on disk once for each source root, and each type's kind once."""
        kind = self._kind_naming_another_file(node.type)
        if kind is None:
            return self.file_read_from(node)
        return (node if isinstance(node, kind) else kind.from_graph_node(node, self.practice)).file_named_by_tools

    def _folder_under_project(self) -> str:
        """The folder the practice is read from, from the project, as its tools name files; worked out once for each
        source root and project folder."""
        root, project = self._source_root, self.graph.folder
        if self._tools_folder is None or self._tools_folder[0] != (root, project):
            whole_root, whole_project = whole_path(root if root is not None else project), whole_path(project)
            under = whole_root.relative_to(whole_project).as_posix() if whole_root.is_relative_to(whole_project) else whole_root.as_posix()
            self._tools_folder = ((root, project), under)
        return self._tools_folder[1]

    def _kind_naming_another_file(self, node_type: str) -> type | None:
        """The node class whose tools take a node of node_type when it names the node by a file other than the one it
        was read from; none when no tool takes the type or its tools name the file it was read from."""
        if node_type not in self._kinds_naming_another_file:
            from harness.graph.persistent_node import PersistentNode

            own = inspect.getattr_static(PersistentNode, "file_named_by_tools")
            kinds = (kind for kind in self.practice.node_tools.toolset_classes() if kind.loads_type(node_type))
            self._kinds_naming_another_file[node_type] = next((kind for kind in kinds if inspect.getattr_static(kind, "file_named_by_tools") is not own), None)
        return self._kinds_naming_another_file[node_type]

    def file_read_from(self, node: Node) -> str:
        """The file node was read from, from the project: its source's file under the folder the practice is read from."""
        under = self._folder_under_project()
        return node.source.file if under == "." else f"{under}/{node.source.file}"

    def held_ids(self) -> dict[str, Node]:
        """Each node the practice holds now by its id, by its name only too, which ``held_since_ids`` finds the nodes
        held after by: a copy of what it finds nodes by, never a walk of the nodes. It holds each node, so none held now
        is freed and its Python ``id`` taken by a node made after."""
        return dict(self._by_id)

    def held_since_ids(self, before: dict[str, Node]) -> list[Node]:
        """The nodes held now, but for those held by their names only, under an id none held when before was taken
        (``held_ids``), in the order the practice holds them, leaving out a node held then under another id, as a
        rename or a move holds its node again (``NodeNames.call``). A node read again from its file, or read in place of
        one held by its name only, keeps its id, so it is not among them. An id held then and held no more takes nothing
        out of them: a story's rename moves its own story test to the folder of its new name, a node held under a new
        id, which an edit that let go of any id answered as no node made (from the review of 5fa4d5351c19)."""
        new_ids = self._by_id.keys() - before.keys()
        if not new_ids:
            return []
        held_then = {id(node) for node in before.values()}
        since = [node for key in new_ids if not (node := self._by_id[key]).is_named_only and id(node) not in held_then]
        self.in_held_order([since])
        return since


@dataclass
class FileDropped:
    """What dropping one file's nodes changed, kept until the file is read again (``PracticeLoading.waits_for_read``):
    the type, name and owner fact of each node it declared; the files of the nodes kept that lost an edge to one of
    them; and each such node that led the edge, by its id, with the kinds of edge it lost."""

    declared: list[tuple[str, str, object]] = field(default_factory=list)
    unlinked_files: set[str] = field(default_factory=set)
    lost_leading: dict[int, tuple[Node, set[str]]] = field(default_factory=dict)

    def taken_with(self, other: "FileDropped") -> None:
        """Hold what other dropped beside what this holds, as a file dropped twice before it is read holds both."""
        self.declared.extend(other.declared)
        self.unlinked_files |= other.unlinked_files
        for node, kinds in other.lost_leading.values():
            self.lost_leading.setdefault(id(node), (node, set()))[1].update(kinds)


@dataclass(frozen=True)
class CarriedEdge:
    """An edge of holder's that a refresh kept from a node it kept to a node it dropped, still leading to the dropped
    node, until it is led to the node read again under that node's identity; or, ``from_parent``, from a node it dropped
    to a node it kept, until it is led from the node read again under the dropped node's identity."""

    holder: PracticeGuidance
    edge: Edge
    from_parent: bool = False

    @property
    def dropped(self) -> Node:
        """The end of the edge the refresh dropped."""
        return self.edge.parent if self.from_parent else self.edge.child

    @property
    def kept(self) -> Node:
        """The end of the edge the refresh kept, which loses the edge when no node holds the dropped end's identity."""
        return self.edge.child if self.from_parent else self.edge.parent


class PracticeLoading:
    """What a load, a refresh, or a restore does to the nodes one practice holds, which its part of the graph makes
    once and keeps (``practice.reading.in_graph.loading``): open the practice on a root with its root node alone, close
    it, and drop the nodes read from files read again."""

    def __init__(self, part: PracticeNodes) -> None:
        self._part = part
        # The type and name of each node the last refresh dropped (``forget_files``), counted, since one of two nodes of
        # a name going changes what a call of that name reaches.
        self.forgotten_names: Counter[tuple[str, str]] = Counter()
        # The type, name and owner fact of each node the last refresh dropped, as the reading that held it names its
        # owner: a member's class, so a reading can tell whose member went, not only that one of that name did.
        self.forgotten_owners: list[tuple[str, str, object]] = []
        # The file of each node the last refresh kept that lost an edge to a node it dropped (``lost_edge``): what it
        # reached there is worked out again.
        self.unlinked_files: set[str] = set()
        # The kinds of edge each node the last refresh kept lost that it led to a node it dropped, by the node's id: a
        # linking pass works out again only the nodes that lost an edge of a kind it makes.
        self.lost_leading: dict[int, set[str]] = {}
        # The edges the last refresh dropped from a node it kept to a node of this practice it dropped, each to be made
        # again to the node read again under the same identity (``carry_edges``).
        self._carried: list[CarriedEdge] = []
        # What the last drop of files changed, by each file it dropped: the type, name and owner of each node it
        # declared, and each node of this practice kept that lost an edge to one of them. A file dropped and not read in
        # the same build (``waits_for_read``) keeps it until it is read again (``_forgotten_unread``).
        self._dropped_by_file: dict[str, FileDropped] = {}
        self._forgotten_unread: dict[str, FileDropped] = {}

    def open(self, root: Path | None) -> None:
        """Read the practice from root, starting from its root node alone."""
        part = self._part
        part.graph.build.changed()
        if root is not None:
            part.source_root_path = root
        if not part.is_open:
            key = part.practice.key
            part.hold_root(Node(part.practice, NodeIdentity(type="Practice", node_id=f"{key}:Practice:.:{key}", name=key), Source(".", 0, 0)))

    def close(self) -> None:
        """Forget every node and edge, so a load reads them again from nothing."""
        self._part.forget_all()
        self._part.edge_index.clear()

    def let_go(self) -> None:
        """Forget every node and edge as ``close`` does, first cutting each node's ties to the others (``cut_ties``), as
        the graph lets go of them for good: as it is let go of itself, or holds a saved graph's nodes in their place,
        each made anew from its record. A load reads the practice again with ``close``, since a practice may hold again
        the very objects it parsed before."""
        self._part.cut_ties()
        self.close()

    def forget_files(self, files: Iterable[Path]) -> set[int]:
        """Drop every node read from one of files, and every node read from a file under one of them that is no longer
        on disk, so a refresh reads those files again from nothing and holds exactly what is under a refreshed folder
        now: a file deleted or moved out of it leaves no node behind. A node the practice's reading keeps as it is
        stays, with its edges (``PracticeReading.nodes_kept``). Answer the ``id`` of each node dropped, whose
        edges every practice then drops."""
        files = list(files)
        read_from = self.from_root(files)
        root = self._root

        def is_forgotten(file: str | None) -> bool:
            return file in read_from or (root is not None and self._under_any(file or "", read_from) and not (root / (file or "")).is_file())

        kept = {id(node) for node in self._part.practice.reading.nodes_kept(files)}
        forgotten = [node for node in self._part.naming_lines_where(is_forgotten) if is_forgotten(node.source.file) and id(node) not in kept]
        # What the refresh dropped, by type and name: a call elsewhere that named one of them may join another node now,
        # as one of two members of a name joins the other once its file is deleted. A node held by its name alone, its
        # file not read yet (``add_named``), declared nothing a call could join, so its file's first read declares the
        # name anew: counted as dropped, the class read in its place was a name declared as often as before, and a call
        # naming it outright in a file read earlier, `Board.reread(board)`, stayed joined to nothing (card ae4342470feb).
        dropped_by_file: dict[str, FileDropped] = {}
        for node in forgotten:
            if not node.is_named_only:
                dropped_by_file.setdefault(node.source.file or "", FileDropped()).declared.append((node.type, node.name, node.get_fact("owner")))
        # A file dropped earlier and not read since, read now, counts what it held then as dropped now: read with nothing
        # forgotten, every class it declares was new, and each file importing graph_manifest.py was linked again whole,
        # 11 s for a comment appended to it (card bdf717056bba).
        waited = [self._forgotten_unread.pop(file) for file in [*self._forgotten_unread] if is_forgotten(file)]
        declared = [held for each in [*dropped_by_file.values(), *waited] for held in each.declared]
        self.forgotten_names = Counter((kind, name) for kind, name, _owner in declared)
        self.forgotten_owners = declared
        self.unlinked_files = {file for each in waited for file in each.unlinked_files}
        self.lost_leading = {}
        for each in waited:
            for node, kinds in each.lost_leading.values():
                self.lost_leading.setdefault(id(node), set()).update(kinds)
        self._dropped_by_file = dropped_by_file
        return self._part.drop(forgotten)

    def waits_for_read(self) -> None:
        """Keep what the last drop of files changed until each file is read again, as a graph opened from its saved file
        drops a changed file that holds no part of the hierarchy and reads it when a node of it is opened
        (``GraphBuild.forget``): that read then weighs what the file declares against what it declared before the drop,
        and links again the code that lost an edge to it, not every file naming what it declares."""
        for file, dropped in self._dropped_by_file.items():
            self._forgotten_unread.setdefault(file, FileDropped()).taken_with(dropped)
        self._dropped_by_file = {}

    def holds_any_of(self, files: Iterable[Path]) -> bool:
        """Whether the practice holds a node read from one of files, each absolute: a refresh of them would drop it."""
        read_from = self.from_root(files)
        return bool(read_from) and any(node.source.file in read_from for node in self._part.nodes())

    def lost_edge(self, node: Node, edge: Edge) -> None:
        """Keep that node, kept by the refresh, lost edge, to or from a node the refresh dropped, under the file of that
        node, for a drop that waits for its read (``waits_for_read``)."""
        dropped = self._dropped_by_file.setdefault((edge.child if edge.parent is node else edge.parent).source.file or "", FileDropped())
        if node.source.file:
            self.unlinked_files.add(node.source.file)
            dropped.unlinked_files.add(node.source.file)
        if edge.parent is node:
            self.lost_leading.setdefault(id(node), set()).add(edge.kind)
            dropped.lost_leading.setdefault(id(node), (node, set()))[1].add(edge.kind)

    def carry(self, holder: PracticeGuidance, edge: Edge, from_parent: bool = False) -> None:
        """Keep edge, one of holder's, which the refresh kept from a node it kept to a node of this practice it dropped,
        to be led to the node read again under the same identity once the practice has read its files (``carry_edges``);
        from_parent, an edge from a node of this practice it dropped to a node it kept, to be led from that node."""
        self._carried.append(CarriedEdge(holder, edge, from_parent))

    def carry_edges(self) -> None:
        """Lead each edge the refresh kept from a node it kept into a node of this practice it dropped to the node read
        again under the same identity, in its place among its parent's edges, with its facts; drop it when no node holds
        that identity now, and the node it came from loses it, so what it reaches is worked out again. One whose other
        end the practice let go of as it read went with that node, and is led nowhere. An edge carried
        from its parent's side is made again from the node read again under the parent's identity. A practice calls
        it once it has read its files and before it links them: a refresh of a much-used file dropped every edge into it,
        and linking again every file that imports it took most of six seconds on this repository (card 2f5349326f11)."""
        carried, self._carried = self._carried, []
        # The edges each index drops, in one pass of it, and the edges each makes again from a node read again.
        dropping: dict[int, tuple[EdgeIndex, list[Edge]]] = {}
        leading: dict[int, tuple[EdgeIndex, list[tuple[Edge, Node]]]] = {}
        led_from: list[tuple[EdgeIndex, Edge, Node]] = []
        for held in carried:
            edge, index, dropped = held.edge, held.holder.reading.in_graph.edge_index, held.dropped
            if not index.holds_edge(edge):
                continue
            now = self._part.node(dropped.node_id)
            found = now is not None and now is not dropped and now.type == dropped.type
            if found and not held.from_parent:
                leading.setdefault(id(index), (index, []))[1].append((edge, now))
                continue
            dropping.setdefault(id(index), (index, []))[1].append(edge)
            if found:
                led_from.append((index, edge, now))
                continue
            holder = held.kept.practice
            if holder is not None:
                holder.reading.in_graph.loading.lost_edge(held.kept, edge)
        for index, leads in leading.values():
            index.lead_all(leads)
        for index, edges in dropping.values():
            index.drop_edges(edges)
        for index, edge, now in led_from:
            index.record(edge.type, now, edge.child, edge.facts or None)
        self._holders_placed_again(carried)

    def _holders_placed_again(self, carried: list[CarriedEdge]) -> None:
        """Have the tree of each other practice that held a carried edge placed again: its node lists the node an edge
        led to under the group of the edge's kind, as a UX screen lists the stories it shows, and an edge led to the node
        read again under the same identity is no change a refresh's reach sees, so the group listed the node as first
        read, which no edge led to, and opening the screen in the Graph app failed (issue #261)."""
        holders = {held.holder.key: held.holder for held in carried if held.holder is not self._part.practice}
        if holders:
            self._part.graph.practices.rebuild_trees(list(holders.values()))

    @property
    def carries(self) -> bool:
        """Whether a refresh left edges for this practice to make again."""
        return bool(self._carried)

    def _under_any(self, file: str, folders: set[str]) -> bool:
        """Whether file, a path from the practice's source root, lies under one of folders, given from the same root."""
        return any(folder == "." or file.startswith(f"{folder}/") for folder in folders)

    def from_root(self, files: Iterable[Path]) -> set[str]:
        """Each of files under the practice's source root, as a path from that root, the way its nodes name their file."""
        root = self._root
        if root is None:
            return set()
        return {file.relative_to(root).as_posix() for file in files if file == root or root in file.parents}

    @property
    def _root(self) -> Path | None:
        """The practice's source root, which its nodes name their files from; the loaded folder when it has none."""
        held_root = self._part.source_root_path
        return whole_path(held_root) if held_root is not None else self._part.graph.scope.folder


class PracticeRuleRun:
    """The graph rules one practice runs in the graph that holds it, which its part of the graph makes once and keeps
    (``practice.reading.in_graph.rule_run``): the practice's schema with the graph's pattern overlays, made once for each set of
    overlays, which says the node types each rule applies to; the checks it runs, its own and those the overlays add;
    and the run itself, which records each violation on the node it was found on."""

    def __init__(self, part: PracticeNodes) -> None:
        self._part = part
        self._schemas: dict[tuple[GraphOverlay, ...], PracticeSchema] = {}
        self._checks: dict[tuple[GraphOverlay, ...], GraphChecks] = {}
        # What each node rule judged the practice's nodes against when it last ran (``PracticeGraphRule.judged_against``),
        # by its slug.
        self._judged_against: dict[str, object] = {}

    @property
    def schema(self) -> PracticeSchema:
        """The practice's schema, with the graph's pattern overlays and the practice's supplements applied."""
        return self.schema_with(self._part.graph.applied_patterns.overlays_for(self._part.practice))

    def schema_with(self, overlays: tuple[GraphOverlay, ...]) -> PracticeSchema:
        """The practice's schema with overlays applied, made the first time and kept here."""
        schema = self._schemas.get(overlays)
        if schema is None:
            schema = self._schemas[overlays] = PracticeSchema(self._part.practice, overlays)
        return schema

    @property
    def checks(self) -> GraphChecks:
        """The graph rules the practice checks in this graph, by slug: its own and those the graph's pattern overlays
        add to it, merged the first time for each set of overlays and kept here, since every node of the practice asks."""
        applied = self._part.graph.applied_patterns
        overlays = applied.overlays_for(self._part.practice)
        checks = self._checks.get(overlays)
        if checks is None:
            checks = self._checks[overlays] = applied.checks_of(self._part.practice)
        return checks

    @property
    def rule_labels(self) -> list[str]:
        """Each rule the practice runs, named ``practice.node.rule`` with the pattern that owns it in front."""
        schema = self.schema
        return schema.rule_labels(schema.applicable)

    def rule_labels_for(self, types: set[str]) -> set[str]:
        """The labels of the rules the practice's nodes of these types run, and of those a node of them fails."""
        schema = self.schema
        labels = {schema.rule_label(node_type, rule) for rule, rule_types in schema.applicable.items() for node_type in rule_types if node_type in types}
        failing = (node for node_type in types for node in self._part.nodes(node_type))
        labels.update(schema.rule_label(node.type, slug) for node in failing for slug in node.failed_rules)
        return labels

    def check(self, reach: RuleReach | None = None, rules_batch: RulesBatchNotYetRun = EVERY_RULE_NOT_YET_RUN) -> None:
        """Run every graph rule the practice checks, over the whole practice, then node by node, and record each
        violation on the node it was found on. A practice names the rules it checks itself (``practice.reading.checks()``),
        with those the graph's pattern overlays add; which of them apply to one node, the node says (``node.rules``).
        After a refresh, reach says what its change reached (*RuleReach*): each node it reached is checked again from
        nothing, and every other node keeps what the node rules found on it before, since nothing they read there
        changed, but for a node rule whose ``judged_against`` changed since it last ran, which runs on every node again.
        A check over the whole practice runs again only when the change reached what it reads, and finds again
        everywhere what it found; every node keeps what the others found. What the refreshes that ran no rules since
        changed (*RulesNotRun*) is checked as well, as far as rules_batch says (*RulesBatchNotYetRun*), and is then run: every rule not yet run;
        after a check after an edit, only the not yet run node rules of the nodes read from the files it read, and every other
        rule not yet run stays not yet run for the catch-up to run in the background: the first check after a restart run the rules of
        25,339 Clean Engineering nodes and 18 checks over the whole practice, and an edited_only validate of two files
        took 92 s (card 369967716e8d); or the batch the catch-up runs."""
        practice = self._part.practice
        not_run = RulesNotRun(self._part.root)
        checks = list(practice.reading.checks().values())
        if not checks:
            not_run.all_run()
            return
        practice.reading.rules_about_to_run()
        context = RuleCheckContext(practice)
        whole = [check for check in checks if check.checks_whole_practice]
        not_run_checks, not_run_nodes = self._not_run_by(not_run, EVERY_RULE_NOT_YET_RUN if reach is None else rules_batch)
        run = [check for check in whole if reach is None or check.slug in not_run_checks or reach.reaches(check, practice)]
        reached = None if reach is None else self._reached_with_not_run(reach, not_run_nodes)
        judged_against = {check.slug: check.judged_against(practice) for check in checks if check.checks_each_node}
        everywhere = {slug for slug, now in judged_against.items() if self._judged_against.get(slug) != now}
        if reach is not None:
            kept = frozenset(check.slug for check in whole) - {check.slug for check in run}
            self._forget_found(reached, {check.slug for check in run} | everywhere, kept)
            self._keep_found(reach, kept)
        for index, check in enumerate(run, start=1):
            report_progress(f"{practice.key} · rule {check.slug} · {index}/{len(run)}")
            for finding in check.check_practice(context):
                finding.node.rules.record(check, finding)
        both = {check.slug for check in run if check.checks_each_node}
        self._check_each_node(context, reached, both | everywhere)
        self._judged_against.update(judged_against)
        # Marked run only once they ran: a rule that fails leaves them not yet run for the next check to run.
        not_run.run_for(set(not_run_nodes), not_run_checks)

    def run_rules_not_yet_run(self, rules_batch: RulesBatchNotYetRun) -> None:
        """Leave not yet run what a check left not yet run (``check``): what runs run of it."""
        not_run = RulesNotRun(self._part.root)
        if not self._part.practice.reading.checks():
            not_run.all_run()
            return
        not_run_checks, not_run_nodes = self._not_run_by(not_run, rules_batch)
        not_run.run_for(set(not_run_nodes), not_run_checks)

    def _not_run_by(self, not_run: RulesNotRun, rules_batch: RulesBatchNotYetRun) -> tuple[frozenset[str], frozenset[str]]:
        """The checks over the whole practice and the nodes not yet run (not yet run) that runs runs in this practice: for a check
        after an edit, the not yet run nodes read from the files the graph's refresh names, with, in its rules stage, what
        its read left not run of this practice (*RulesLeft*)."""
        if rules_batch.runs_read:
            read = self._not_run_read_from(not_run, list(self._part.graph.scope.named or []))
            if rules_batch.practice != self._part.practice.key:
                return frozenset(), read
            return rules_batch.checks & not_run.checks, read | (rules_batch.nodes & not_run.nodes)
        return rules_batch.not_run_in(self._part.practice.key, not_run)

    def _not_run_read_from(self, not_run: RulesNotRun, files: list[Path]) -> frozenset[str]:
        """The ids of the nodes not yet run their node rules that the practice holds read from one of files: a file read again
        as a refresh with no rules read it changes nothing a refresh's reach sees, so its not yet run nodes are checked by id
        (card d21dd2050118)."""
        read = self._part.loading.from_root(files)
        not_run_nodes = not_run.nodes if read else frozenset()
        if not not_run_nodes:
            return frozenset()
        # Found by file, not by looking up each of the tens of thousands of nodes a catch-up leaves not yet run, which took a
        # check after an edit 0.2 s (card c62eddea46ce).
        return frozenset(node.node_id for file in read for node in self._part.naming_lines_of(file) if node.source_file in read and node.node_id in not_run_nodes)

    def keep_rules_not_run(self, reach: RuleReach) -> tuple[frozenset[str], frozenset[str]]:
        """After a refresh that ran no rules, keep what its change reached for the next run of the rules (*RulesNotRun*):
        each check over the whole practice that reads what it changed, and each node it reached; answer them, the slugs
        of the checks and the ids of the nodes, as the rules stage of an after-edit check runs them (*RulesLeft*). The
        nodes it read again take what every other such check found on the nodes they replace, at the lines they moved
        to, as a refresh that runs the rules gives them, since those checks would find it again."""
        practice = self._part.practice
        checks = list(practice.reading.checks().values())
        if not checks or not reach.changes(practice):
            return frozenset(), frozenset()
        whole = [check for check in checks if check.checks_whole_practice]
        reached_checks = {check.slug for check in whole if reach.reaches(check, practice)}
        self._keep_found(reach, frozenset(check.slug for check in whole) - reached_checks)
        reached_nodes = {node.node_id for node in self._held_of(reach.reached_nodes)}
        RulesNotRun(self._part.root).add(reached_checks, reached_nodes)
        return frozenset(reached_checks), frozenset(reached_nodes)

    def _reached_with_not_run(self, reach: RuleReach, not_run_nodes: frozenset[str]) -> dict[int, Node]:
        """The nodes of the practice reach reached, with each node held now of not_run_nodes, those whose node rules the
        check runs, by their ids."""
        reached = {id(node): node for node in self._held_of(reach.reached_nodes)}
        for node_id in not_run_nodes:
            node = self._part.node(node_id)
            if node is not None:
                reached[id(node)] = node
        return reached

    def _held_of(self, nodes: dict[int, Node]) -> list[Node]:
        """Those of nodes the practice holds now."""
        part = self._part
        return [node for node in nodes.values() if part.holds_this(node)]

    def _keep_found(self, reach: RuleReach, kept: frozenset[str]) -> None:
        """Give each node read again the violations the checks over the whole practice that do not run again (kept)
        found on the node it replaces, at the lines the node moved to: each such check declares what it reads
        (``PracticeGraphRule.reads``), and the change did not reach it."""
        if not kept:
            return
        for before, now in reach.checked_change(self._part.practice).pairs:
            for violation in before.violations:
                if violation.rule in kept:
                    now.rules.restore(violation.moved(before.source, now.source))

    def _forget_found(self, reached: dict[int, Node], run: set[str], kept: frozenset[str]) -> None:
        """Forget every violation on the nodes reached and the practice's root but those of the checks over the whole
        practice that do not run again (kept), and on every other node those of the checks over the whole practice that
        run again (run), so each check finds them again. With none to run again, only the nodes reached are touched."""
        self._part.root.forget_rules(kept)
        if not run:
            for node in reached.values():
                node.forget_rules(kept)
            return
        for node in self._part.ruled_nodes():
            if id(node) in reached:
                node.forget_rules(kept)
            else:
                node.forget_found(run)

    def offer_overlay_types(self, overlays: list[GraphOverlay]) -> None:
        """Offer the node and relationship types the overlays' schemas give the practice in the explorer's filter, before
        the rules run."""
        part = self._part
        schema = self.schema
        part.offer_node_types(schema.types)
        for kind in schema.overlay_relationship_kinds - set(part.edge_index.types):
            display = "direct" if any(overlay.display_of(kind) == "direct" for overlay in overlays) else "relationship"
            # A kind no edge was recorded under is listed after the ones the tree shows.
            part.edge_index.offer(EdgeType(kind, EdgeType.from_kind(kind, "relationship").order, display))

    def _check_each_node(self, context: RuleCheckContext, reached: dict[int, Node] | None, both: set[str]) -> None:
        """Run the node rules on every node, or, after a refresh, on the nodes reached, and on every other node only the
        rules of both: those that check each node as well as the whole practice, and those whose ``judged_against``
        changed, so their findings there were forgotten. A
        node another practice's class covers skips that practice's checks, which already ran on the class."""
        checked = self._part.nodes() if reached is None else list(reached.values())
        if not checked and not both:
            return
        covering = self._covering_classes()
        key = self._part.practice.key
        for index, node in enumerate(checked, start=1):
            report_progress(f"{key} · rules · {index}/{len(checked)} · {node.type} {node.name}")
            self._check_node(node, context, covering, None)
        if reached is not None and both:
            for node in self._carrying(self._part.nodes(), reached, both):
                self._check_node(node, context, covering, both)

    def _carrying(self, nodes: list[Node], reached: dict[int, Node], slugs: set[str]) -> list[Node]:
        """The nodes outside reached whose type carries a rule of slugs under the practice's schema with every overlay,
        which holds each rule a node's own schema can give it: the others run none of them, and making their rules only
        to find that took seconds on a large graph for a refresh of one file (#187)."""
        schema = self.schema
        carries: dict[str, bool] = {}
        kept = []
        for node in nodes:
            if id(node) in reached:
                continue
            if node.type not in carries:
                carries[node.type] = not slugs.isdisjoint(schema.slugs_for(node.type))
            if carries[node.type]:
                kept.append(node)
        return kept

    def _check_node(self, node: Node, context: RuleCheckContext, covering: list, only: set[str] | None) -> None:
        """Run on node each rule that runs there, or only the rules of only when given, and record what each finds; the
        node keeps its rules only when one found something (``Node.let_rules_go_unless_found``)."""
        skipped = {slug for slugs, spans in covering for slug in slugs if self._inside(node, spans)}
        rules = node.rules
        for rule in rules:
            if not rule.runs or rule.slug in skipped or (only is not None and rule.slug not in only):
                continue
            for finding in rule.check(context):
                rules.found(rule, finding)
        node.let_rules_go_unless_found()
        if only is None:
            node.rules_were_run()

    def _inside(self, node: Node, spans: dict[str, list[tuple[int, int]]]) -> bool:
        """Whether node's lines overlap one of the class spans of its file."""
        file = (node.source.file or "").replace("\\", "/")
        start, end = node.source.start_line, node.source.end_line
        return any(start <= class_end and class_start <= end for class_start, class_end in spans.get(file, ()))

    def _covering_classes(self) -> list[tuple[frozenset[str], dict[str, list[tuple[int, int]]]]]:
        """For each other open practice that checks whole classes: its check slugs, and its classes' line spans by
        file."""
        found = []
        for other in self._part.graph.practices.opened.values():
            class_type = other.reading.class_node_type
            if other is self._part.practice or not class_type:
                continue
            spans: dict[str, list[tuple[int, int]]] = {}
            for node in other.reading.in_graph.nodes(class_type):
                if node.source.file:
                    spans.setdefault(node.source.file.replace("\\", "/"), []).append((node.source.start_line, node.source.end_line))
            found.append((frozenset(other.reading.checks()), spans))
        return found


class PracticeRestore:
    """What one practice takes back from saved records, which its part of the graph makes once and keeps
    (``practice.reading.in_graph.restore``): a saved graph's practice when a graph is opened from it, or the changes of a refresh. Nodes come back first, as plain nodes holding their saved
    facts at the lines they were saved at; the edges and violations come back once every practice's nodes are back,
    since an edge may join another practice's node."""

    def __init__(self, part: PracticeNodes) -> None:
        self._part = part

    def nodes(self, saved: SavedPractice) -> None:
        """Hold the nodes saved keeps for the practice that it does not hold yet, and the facts its root kept about the
        practice as a whole."""
        part = self._part
        if saved.source_root:
            part.source_root_path = Path(saved.source_root)
        part.root.data.update(saved.root_facts)
        # Counted as one change to the graph, not two for each node: a restore holds a hundred thousand (card
        # 2f5349326f11). Counted after the last too, since a call the restore gives way to may read what it held so far.
        part.graph.build.changed()
        part.graph.paths.held()
        for kept in BACKGROUND_RUNS.through(saved.nodes):
            if not part.holds(kept.node_id):
                self._take(kept, counted=False)
        part.graph.build.changed()
        part.graph.paths.held()

    def _ends_of(self, edges: set[tuple[str, str, str]]) -> set[int]:
        """The ``id`` of each node the graph holds at either end of edges, each named by its kind and its ends' ids, so
        the edges are found by their nodes: asking each of the graph's 390,000 edges whether changes named it took a
        third of the time a check spent taking its changes (card c62eddea46ce). An end in another
        practice is found there, since an edge may join another practice's node."""
        graph = self._part.graph
        found = (self._part.node(node_id) or graph.node(node_id) for _kind, parent, child in edges for node_id in (parent, child))
        return {id(node) for node in found if node is not None}

    def _take(self, kept: SavedNode, counted: bool = True) -> None:
        """Hold the node kept describes, as a saved graph or a refresh's changes keep it: a plain node holding its saved
        facts at the lines it was saved at, or, when the practice holds a node of that id, that node made what kept says
        in place, so the edges that join it stay."""
        part = self._part
        node = part.node(kept.node_id)
        if node is None:
            node = Node(part.practice, kept.record, Source.from_root(part.source_root, kept.location))
            part.hold(node, counted)
        elif node.type != kept.type:
            part.release(node)
            node.type = kept.type
            part.hold(node)
        if node.name != kept.name:
            node.name = kept.name
        node.source = Source.from_root(part.source_root, kept.location)
        node.stage = kept.stage
        node.data = dict(kept.facts)
        part.files_changed(node)
        if counted:
            part.graph.build.changed()

    def links(self, saved: SavedPractice) -> None:
        """Record each edge saved keeps between nodes the graph holds, as it was saved and no other way: a practice that
        links its nodes to another's records the edge back itself when it wants one, so the graph holds exactly the edges
        the build that saved them held. Then give each node its saved violations in place of those it held. A run in the
        background, such as the server's warm-up, gives way to the calls beside it as it goes (``BACKGROUND_RUNS``)."""
        graph = self._part.graph
        held = graph.practices.node_finder()
        ends = [(kept.type, parent, child, kept.facts) for kept in BACKGROUND_RUNS.through(saved.edges) if (parent := held(kept.parent)) is not None and (child := held(kept.child)) is not None]
        graph.edges.record_all(ends)
        for node_id, hits in BACKGROUND_RUNS.through(saved.violations_by_node.items()):
            node = held(node_id)
            if node is not None:
                node.forget_rules()
                for violation in hits:
                    node.rules.restore(violation)


class HeldPaths:
    """What keeps the paths of a graph's nodes true (``graph.paths``). A node's path is made of the names and places of
    the nodes above it, so a node keeps its path once worked out (``Node.path``) until it or a node above it is renamed,
    let go of, or hung under a parent, which forgets the paths of that node and every node under it (``placed``). A
    change that can move any node, such as an edge dropped or moved, or the practice's root changed, forgets every
    path at once by counting a new generation. Each practice's nodes by path (*NodesByPath*) look again at
    the nodes whose paths were forgotten, and at every node after a new generation."""

    def __init__(self) -> None:
        self._revision = 0
        self._generation = 0

    @property
    def revision(self) -> int:
        """How many changes to the nodes held or their paths were counted so far: the same count later says every
        node is still at the path it was at."""
        return self._revision

    @property
    def generation(self) -> int:
        """How many times every path kept was forgotten at once: a path kept in an earlier generation is worked out
        again."""
        return self._generation

    def held(self) -> None:
        """Count a change to which nodes are held, or in what order, that moves no node: a node held or dropped."""
        self._revision += 1

    def placed(self, node: Node | None) -> None:
        """Forget the paths of node and every node under it, renamed, let go of or hung under a parent; of every node
        when node is none, as when an edge is dropped or moved, or the root changes."""
        self._revision += 1
        if node is None:
            self._generation += 1
            return
        node.forget_paths()

    def moved_among_siblings(self, node: Node) -> None:
        """Forget the paths of node and every node under it when its place among its siblings changed, as a sibling
        before it was let go of or moved, and its type is named by its place (``Node.named_by_place``): a node named by
        its name keeps its path. A refresh lets go of the edge from a module to each class of the file it reads again,
        and forgetting the path of every class after it, and of every member under them, took 0.2 s of the first body
        changed after a start on 98 files of harness/graph (card bb1570d6fada)."""
        self._revision += 1
        if node.named_by_place():
            node.forget_paths()


class GraphEdges:
    """The edges between the nodes of one graph, which the graph makes once and keeps (``graph.edges``). Each edge is
    kept on its parent's practice, and its display says where the explorer tree shows it: a direct edge hangs the
    child under the parent, a grouped edge under a child named for its kind, and a relationship edge lists the child
    there without moving it."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def link(self, kind: str, parent: Node, child: Node) -> None:
        """Record a direct edge of kind from parent to child: child is one of parent's parts."""
        self.record(EdgeType.from_kind(kind, "direct"), parent, child)

    def relate(self, kind: str, parent: Node, child: Node, facts: EdgeFacts | None = None) -> None:
        """Record a relationship edge of kind from parent to child: parent refers to child, which stays where it is. The
        edge keeps facts about the relationship, beside those it kept when it was recorded before."""
        self.record(EdgeType.from_kind(kind, "relationship"), parent, child, facts)

    def group(self, kind: str, parent: Node, child: Node) -> None:
        """Record a grouped edge of kind from parent to child, which the tree shows under a child of parent named for
        kind."""
        self.record(EdgeType.from_kind(kind, "grouped"), parent, child)

    def gather(self, kind: str, parent: Node, child: Node) -> None:
        """Record a gathered edge of kind from parent to child, two parts of one node, such as a class's concept and a
        member that serves it: the tree shows child under parent, and no longer straight under the node both belong to."""
        self.record(EdgeType.from_kind(kind, GATHERED), parent, child)

    def record(self, edge_type: EdgeType, parent: Node, child: Node, facts: EdgeFacts | None = None) -> None:
        """Record an edge of edge_type from parent to child on the parent's practice, once, keeping facts on it."""
        self._graph.practices.part_of(parent.practice).edge_index.record(edge_type, parent, child, facts)

    def record_all(self, edges: list[tuple[EdgeType, Node, Node, EdgeFacts | None]]) -> None:
        """Record each of edges, its type, parent, child and facts, as ``record`` does, in the order given, on its
        parent's practice: a restore records hundreds of thousands at once (``EdgeIndex.record_all``)."""
        by_practice: dict[int, tuple[EdgeIndex, list]] = {}
        for edge in edges:
            practice = edge[1].practice
            if id(practice) not in by_practice:
                by_practice[id(practice)] = (self._graph.practices.part_of(practice).edge_index, [])
            by_practice[id(practice)][1].append(edge)
        for index, recorded in by_practice.values():
            index.record_all(recorded)

    def from_parent(self, kind: str, parent: Node) -> list[Edge]:
        """Edges of one kind leaving parent, in recorded order; none for a node no practice of the graph holds, such as a
        scenario a format parsed that was never added to the graph, since only a node on the graph has edges."""
        if parent.practice is None:
            return []
        return self._graph.practices.part_of(parent.practice).edge_index.from_parent(kind, parent)

    def direct_parent(self, child: Node) -> Node | None:
        """The node a direct edge of the child's practice hangs the child under; available before populate sets
        ``parent``."""
        return self._graph.practices.part_of(child.practice).edge_index.direct_parent(child)

    def belongs_to(self, child: Node) -> Node | None:
        """The node child belongs to, by the edges of its practice alone (*EdgeIndex* ``belongs_to``)."""
        return self._graph.practices.part_of(child.practice).edge_index.belongs_to(child)

    def direct_children(self, parent: Node) -> list[Node]:
        """The nodes the direct edges of the parent's practice hang under parent, of every kind."""
        return self._graph.practices.part_of(parent.practice).edge_index.direct_children(parent)

    def placed_children(self, parent: Node) -> list[Node]:
        """The nodes the edges of the parent's practice may place under parent (``EdgeIndex.placed_children``)."""
        return self._graph.practices.part_of(parent.practice).edge_index.placed_children(parent)

    def direct_edge(self, child: Node) -> Edge | None:
        """The direct edge of the child's practice that hangs the child under its parent; none when none does."""
        return self._graph.practices.part_of(child.practice).edge_index.direct_edge(child)

    def nearest_of_type(self, node: Node, node_type: str) -> Node | None:
        """node when it is of node_type, else the nearest node of node_type its direct edges hang it under, as a
        control's screen; none when no node above it is of that type."""
        found: Node | None = node
        while found is not None and found.type != node_type:
            found = self.direct_parent(found)
        return found


def _built_on_in(practice: PracticeGuidance, held: list[PracticeGuidance]) -> PracticeGuidance | None:
    """The practice of held that practice builds on, whose class practice's class subclasses, when both read with the
    same kind of reading: the graph makes that reading once, for the practice built on, and practice shares it, as Agent
    BDD shares BDD's. None for a practice that builds on none of held."""
    return next(
        (other for other in held if type(other) is not type(practice) and isinstance(practice, type(other)) and other.reading_type is practice.reading_type),
        None,
    )


@language_adapter(language="typescript")
@agent_toolset
class Graph(GraphExplorer):
    """One graph. Builders fill nodes, edges, and rules. The explorer reads the tree.

    The graph holds its practices (``graph.practices``): the PracticeGuidance objects it is given, each of which knows
    this graph, so a node's practice is one of them (``node.practice``). It gives each practice its part of the graph, a
    *PracticeNodes* made once and kept, which holds the practice's nodes, edges, and root
    (``practice.reading.in_graph.nodes("Story")``); the graph aggregates those parts. A session gives its graph the session's own
    practices, the same objects its actions work with; a graph no session holds makes a set of its own from the
    catalogue; a model object made apart from any graph joins one when a graph adopts it. The graph changes only when a
    call asks: ``load_json`` opens it by names on a folder, ``load_files`` reads the files a call names, and ``refresh`` reads again exactly the
    files an action wrote. Each of its jobs is a part it makes once and keeps: its practices, the scope of the read it
    last made (``scope``, a *LoadScope* each read makes for itself), its build (``build``), the schema edges between its
    model objects (``schema_edges``), and its reads (``reads``). Its MCP operations are the one entry: its own loads and
    saves, and the explorer's queries, which *GraphExplorer* publishes under the same toolset name. The call a tool
    answers stops here."""

    def __init__(self, practices: Iterable[PracticeGuidance] | None = None) -> None:
        # The File node of any file a view opens, and the links drawn to or from a file no practice reads.
        self.documents = DocumentFiles(self)
        self.build = GraphBuild(self)
        self.paths = HeldPaths()
        held = list(PRACTICE_CATALOGUE.create_all(fidelity=None) if practices is None else practices)
        readers = [practice for practice in held if _built_on_in(practice, held) is None]
        for practice in readers:
            practice.reading.held_in(self, PracticeNodes(self, practice))
        # A practice shares after the one it builds on, so a practice built on one that shares in turn reads with the first.
        sharing = sorted((practice for practice in held if practice not in readers), key=lambda practice: len(type(practice).__mro__))
        for practice in sharing:
            practice.shares_reading_of(_built_on_in(practice, held))
        self.practices = GraphPractices(self, readers, sharing)
        # The scope of the load or refresh the graph last made: its folder, and the files it was limited to.
        self.scope = LoadScope(None)
        # The saved graph file of the folder last loaded, with that folder.
        self._saved_graph_file: tuple[Path, SavedGraphFile] | None = None
        # The folder a session's graph is saved in, the session's own folder; none for a graph no session holds, such as
        # the graph tool's, which saves in the folder it loads.
        self.kept_in: Path | None = None
        # The folder the graph's file is saved in when it is not the one it is kept in: a session's graph is saved in a
        # folder of its checkout every session there shares, while its change log stays the session's own.
        self.saved_in: Path | None = None
        # Whether a saved graph that applied every overlay asked for, and others besides, is held with its own overlays
        # rather than read whole again: true for a checkout's one graph, whose overlays are those of every session holding
        # it, fewer just after a restart than when it was saved (card 9b39e3b56078); false for a graph one session or one
        # tool holds, whose overlays are its own choice.
        self.keeps_saved_overlays = False
        # What the nodes the graph holds were read from (CDR 0005 §2), saved with them; none when that is not known,
        # as for a graph read only in part, or read whole by a load that was not made current.
        self.manifest: GraphManifest | None = None
        # The pattern overlays this graph applies, each pattern made once, and the project whose patterns they are
        # chosen among; none for a graph no project holds, which chooses among the patterns CDD ships.
        self.applied_patterns = PatternOverlays()
        self.patterns_project: Path | None = None
        # The format settings of the project last asked for, with its folder (``format_settings``).
        self._format_settings: tuple[Path, FormatSettings] | None = None
        self.schema_edges = SchemaEdges(self)
        self.edges = GraphEdges(self)
        self.reads = GraphReads(self)
        # The text of each file its nodes are written in, kept once for the nodes' line edits (ModelNode.lines).
        self.files_waiting = FilesWaiting(self)
        self.edits_taken_out = EditsTakenOut(self)
        self.file_texts = FileTexts(self._read_as_is, self._written_as_is, about_to_write=self._about_to_write, waiting=self.files_waiting)
        # A stamp of each render-format file its nodes' edits drew, such as a drawing beside a model document, never its
        # text (CDR 0006), so a drawing changed by hand since is refused rather than drawn over.
        self.render_stamps = RenderStamps(self._written_as_is, kept_in=lambda: self.kept_in, put_back=lambda put_back: self.failures_told.places_put_back(put_back), kept_by_hand=lambda kept: self.failures_told.kept_by_hand(kept))
        # Held while a synch writes the changes the formats are behind on (``synch``), so two never write one change.
        self._synching = threading.Lock()
        # How long a synch writes before it lets the edits waiting for its turn be made (*GraphSynch*).
        self.synch_turn_seconds = SYNCH_TURN_SECONDS
        # Whether an edit made now puts off building its tool's answer, as each edit of a batch but the last does
        # (NodeBatch), since its answer is not sent and a node tool answers its whole model.
        self.answers_put_off = False
        # Whether the graph is replaying its Change Log as it loads (``replayed_from_log``), inside whichever call loaded
        # it: a file changed by hand is then told and its change waits for graph.synch, never read again in that call.
        self.replaying_log = False
        # Who is told a write a format of the graph failed: the server's log, until a session's graph tells its chat.
        self.failures_told: WriteFailuresTold = WriteFailuresLogged()
        # Who is told a node's rename or move, for links kept outside the practices' files: nobody, until a session's
        # graph keeps some (*MovesTold*).
        self.moves_told: MovesTold = MovesTold()
        # The change log of every edit made on the graph's persistent nodes, made once the first edit asks for it.
        self._changes: ChangeLog | None = None

    def _read_as_is(self, path: Path) -> bool:
        """Whether the graph's read of the file at path still holds it as it is: a file it never read holds no hand edit,
        nor does a file its manifest keeps that no practice's nodes stand on (``keeps_hand_edits_of``), such as a story
        map's whiteboard, whose text now is what an edit writes on, so a server that held a graph saved before its last
        write still writes it; nor does a drawing or board written over with text that is none (*DrawnFile*), which is
        no hand edit to keep: the write then refuses it as a file that cannot be read, saying so (card 84a709f18acd)."""
        if self.manifest is None or not self.manifest.file_key.changed_since_read(path):
            return True
        if DrawnFile(path).cannot_be_read:
            return True
        return not any(practice.reading.keeps_hand_edits_of(path) for practice in self.practices.opened.values())

    def _written_as_is(self, path: Path) -> None:
        """Keep the file at path, which the graph's nodes just wrote, in the manifest as it is now, so a server that
        holds the graph saved after the write does not take the graph's own write for a hand edit, and have the graph
        saved before its file is read or the process ends (``GraphReads.changed_unsaved``): a server started after
        it then opens the graph with the write, and reads none of the files its edits wrote again."""
        self._texts_forgotten(path)
        if self.manifest is not None:
            self.manifest = self.manifest.read_again([path])
            self.reads.changed_unsaved()
            self.reads.whole_check.file_written(path)
            self.reads.written_by_edit(path)

    def _texts_forgotten(self, path: Path) -> None:
        """Have each node of every practice that names a line of the file at path, which the graph's nodes just wrote,
        read its text again when next asked (``Source.forget_text``). The edit already moved each node's lines to where
        the file now holds them (*NodeLines*), but a node kept the text its lines held when it was first asked, so a
        renamed or described node answered its old lines as its source (card 17d7688e8ff0)."""
        for practice in self.practices.opened.values():
            in_graph = practice.reading.in_graph
            if in_graph is None or not in_graph.source_root:
                continue
            try:
                file = whole_path(path).relative_to(whole_path(in_graph.source_root)).as_posix()
            except ValueError:
                continue
            for node in in_graph.naming_lines_of(file):
                if node.source is not None:
                    node.source.forget_text()

    def _about_to_write(self, path: Path, before: str | None, after: str | None, folder_made: Path | None) -> None:
        """Keep in the change log what the file at path holds before and after the write an edit is about to make of it
        (``ChangeLog.write_kept``), so an edit a server is killed in the middle of is taken back (*EditsLeftHalfway*)."""
        if self.changes.edit_made_here is not None:
            self.changes.write_kept(FileWrite(self.file_in_log(path), before, after, self.file_in_log(folder_made) if folder_made is not None else ""))

    def file_in_log(self, path: Path) -> str:
        """path as the change log names a file: from the graph's folder, so a project that was moved finds it; whole for
        one on another drive."""
        folder = self.scope.whole_folder
        try:
            return Path(os.path.relpath(path, folder)).as_posix() if folder is not None else path.as_posix()
        except ValueError:
            return path.as_posix()

    @property
    def change_log_opened(self) -> ChangeLog | None:
        """The change log once something asked for it (``changes``); none before, when nothing of it was read."""
        return self._changes

    @property
    def changes(self) -> ChangeLog:
        """The change log of every edit made on the graph's persistent nodes, in the folder the graph is kept in; kept
        in memory alone for a graph kept in no folder."""
        if self._changes is None:
            self._changes = ChangeLog(self.kept_in / CHANGE_LOG_FILE_NAME if self.kept_in is not None else None)
        return self._changes

    @property
    def active_formats(self) -> list[str]:
        """The formats active for the graph: every format chosen in the session for each fidelity of every practice the
        graph holds, read from there, never kept by the graph."""
        return list(dict.fromkeys(format for practice in self.practices.held.values() for fidelity in practice.fidelities for format in fidelity.session_output.chosen_formats))

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        """Each format chosen in the session for a fidelity of a practice the graph holds, as that fidelity writes it:
        the change log keeps a position for each, which a synch catches up and a trim keeps."""
        return [FidelityFormat.of(fidelity, format) for practice in self.practices.held.values() for fidelity in practice.fidelities for format in fidelity.session_output.chosen_formats]

    def format_state(self, written: FidelityFormat, active: bool) -> FormatState:
        """Where a fidelity's format (written) stands against the change log (``ChangeLog.state_of``), and what failed on
        its last write, or why a file of it an edit wrote waits to be written (*FilesWaiting*). A change the log passed
        while its file waits is behind still, since the file holds none of it, so a badge red for a hand edit says how
        many changes wait there."""
        state = self.changes.state_of(written, active)
        waits = [each.said for each in self.files_waiting.failures if each.format == written.format and (each.change is None or written.writes(each.change))]
        in_files = [change for change in self.files_waiting.changes_in(written.format) if written.writes(change) and self.changes.holds(written, change.position)]
        return FormatState(state.format, active, state.behind + len(in_files), state.failure or next(iter(waits), ""))

    def fidelity_formats_declaring(self, path: str, format: str) -> list[FidelityFormat]:
        """format as each fidelity of a practice the graph holds writes it, of those whose declared outputs name path in
        format: whose position in the change log says how far that file has written."""
        return [FidelityFormat.of(fidelity, format) for practice in self.practices.held.values() for fidelity in practice.fidelities if fidelity.declared.includes(path, format)]

    @active_formats.setter
    def active_formats(self, formats: list[str]) -> None:
        """Choose formats for every fidelity of every practice the graph holds that writes them, saved in the session,
        and synch each with the log."""
        fidelities = [fidelity for practice in self.practices.held.values() for fidelity in practice.fidelities]
        for fidelity, format in ((fidelity, format) for fidelity in fidelities for format in formats):
            if format in fidelity.declared.outputs and format not in fidelity.session_output.chosen_formats:
                fidelity.session_output.choose_format(format, True)
        self.synch()

    @long_call
    @mcp
    @agent_tool
    def synch(self, call: ToolCall | None = None) -> FormatsSynched:
        """Write every change each active format has not written, in the order made, such as after a failed write or a hand edit, and answer how many were written and, under files_written, each file it wrote or drew. A file changed by hand since the graph read it is read again first, so the hand edit stays and each change is written on top of it; one whose hand edit holds the waiting edits already, their words written there by hand, waits no more, as it is. One whose hand edit changed the lines the edit wrote, without its words, still waits: put the edit's words there, or discard the edit with graph.discard. A drawing changed by hand is left as it is, its changes waiting: make the hand edit in the model through the node tools, then render the drawing again, and call this again. The answer names, under waiting, each format still behind, the change it waits at and what failed there. Call it after fixing what a FailedWrite or HandEdit told the chat."""
        # The call a tool answers imports nothing of the graph, but the graph's module is read before it at start.
        from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall

        self.render_stamps.let_go_of_deleted()
        call = call or CALLS_BEING_ANSWERED.current or ToolCall()
        # A file changed by hand is read again for a change only while a call is answered, which a script's synch is not.
        with CALLS_BEING_ANSWERED.answering(call):
            return GraphSynch(self, call, self.synch_turn_seconds).answered()

    @long_call
    @mcp
    @agent_tool
    def discard(self, position: int, format: str = "", call: ToolCall | None = None) -> FormatsSynched:
        """Undo the edit that made the change at position of the change log, while it waits somewhere, such as for a file changed outside this session or a format that could not write it, as a FailedWrite or a waiting file told: every file it wrote is put back as it was before it, those that hold it too, all or none, and the changes of one batch are undone together. Refused, with nothing written, when a later edit or somebody else wrote one of its files since, naming that file. With format, such as "python", only that format stops waiting for the change, and no file is written: a file of that format changed outside this session stops waiting, as it is, only when it holds the edit's words, and is named under stopped_waiting, with the files that waited only with it, which the next graph.synch writes, under written_by_synch; one that lacks them, or was taken away, refuses the discard by its name, so put the edit's words there, or discard the edit in every format. An edit nothing waits for is undone with the node tools instead. Answers what still waits, as graph.synch does, and writes none of it: call graph.synch for that."""
        # These modules import this one, and a call is read before the graph's module at start.
        from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
        from harness.graph.change_discarded import ChangeDiscarded

        call = call or CALLS_BEING_ANSWERED.current or ToolCall()
        with CALLS_BEING_ANSWERED.answering(call):
            discarded = ChangeDiscarded(self, position)
            if not format:
                discarded.whole(call)
                return GraphSynch(self, call, None).formats_synched
            let_go = discarded.in_format(format)
        return GraphSynch(self, call, None).formats_synched.letting_go(let_go.stopped_waiting, let_go.written_by_synch)

    def synched_in_turn(self, synch: GraphSynch) -> bool:
        """Write the changes each active format has not written, as ``synch`` says, for one turn of synch, its passes
        held as a batch's are (``ChangeLog.passes_held``) and its files kept in the log as one edit's: each format's last position is kept on disk once, when the
        turn ends, never a line and a flush for every change passed (GitHub #201). A change whose write failed is
        not tried again by the synch's later passes, so its failure is told once.
        Whether nothing is left to write."""
        synch.turn_begun()
        caught_up = None
        with edit_whole(self) as edit, synch.files_noted(edit), self.changes.passes_held(lambda passed, position: None):
            # A fidelity's format waits on another's that writes the same files and is behind on an earlier change, so
            # the formats are synched again until a pass writes nothing.
            while caught_up != 0:
                caught_up = 0
                for each in synch.formats:
                    taken = self._synched(each, synch)
                    synch.took(each, taken)
                    caught_up += taken
                if synch.is_turn_over:
                    return False
        return True

    def renames_left(self) -> list[tuple[type[PersistentNode], list[NodeChange], str]]:
        """Each code format, with the renames the log keeps of one kind of node it may have files that still name as
        before one of them, and that kind (``GraphSynch``, issue #231)."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import PersistentNode

        renames: dict[tuple[str, str], list[NodeChange]] = {}
        for change in self.changes.after(0):
            if change.operation == "rename" and change.node_type in PersistentNode.kinds:
                renames.setdefault((change.practice, change.node_type), []).append(change)
        # A format whose fidelities were all chosen with its files there is owed no rename made before.
        followed: dict[tuple[str, str], int] = {}
        for each in self.active_fidelity_formats:
            if Format(each.format).is_code:
                after = self.changes.follows_after(each) or 0
                followed[each.practice, each.format] = min(after, followed.get((each.practice, each.format), after))
        found = [(PersistentNode.kinds[node_type], [change for change in changes if change.position > after], format) for (practice, node_type), changes in renames.items() for (named, format), after in followed.items() if named == practice]
        return [each for each in found if each[1]]

    @mcp
    @agent_tool
    def batch(self, edits: list[BatchEdit], call: ToolCall | None = None) -> BatchAnswered:
        """Make many node edits in one call, in order: each edit is {"tool": a node tool's published name, such as "story.rename", "epic.new_story" or "ooad-class.rename", "arguments": what that tool takes}. Each is made as its tool makes it alone, kept in the change log and written in every active format, but each file is written once, after the last edit. A failed edit stops the batch there, keeps the edits before it, and is answered by its failure. A file changed by hand while the batch ran is not written over: the hand edit is told, every other file is still written, and the file is named in files_waiting until graph.synch writes the batch's edits on top of it; a file another program holds open is named there too, and written once it can be. Answers each edit's change-log position or failure, the last edit's answer, the files and formats written, and the positions kept. Use it for more than one edit of a model, rather than one call per edit."""
        # The call a tool answers imports nothing of the graph, but the graph's module is read before it at start.
        from harness.agent_tools.tool_call import ToolCall

        return NodeBatch(self, call or ToolCall()).answered(edits)

    def files_behind_on_log(self, failed: Collection[tuple[str, int]] = ()) -> dict[str, list[Path]]:
        """The files the changes waiting on the Change Log were made in, and those that held their nodes in another
        format then (``NodeChange.held_in``), each once, by the key of their practice: each change an active format,
        has not written, but those in failed, by its key and their position. What a replay as the graph loads
        (``replayed_from_log``) and graph.synch (*GraphSynch*) make changes on, so all they need read again first."""
        behind: dict[str, dict[Path, None]] = {}
        for each in self.active_fidelity_formats:
            for change in self.changes.waiting_for(each):
                if (each.key, change.position) in failed:
                    continue
                for file in (change.file, *change.held_in.values()):
                    behind.setdefault(change.practice or each.practice, {})[self.file_on_disk(replace(change, file=file))] = None
        return {practice: list(files) for practice, files in behind.items()}

    def replayed_from_log(self) -> FormatsSynched:
        """Replay each change the Change Log keeps after the position an active format has written, in the order made,
        as a graph loads: the graph holds every change the files hold, which it read as they are, so each change is
        made on its node and written in each format that has not written it (``synch``), and none twice. A file changed
        by hand since the graph read it is not read again here: the hand edit is told and its change waits for
        graph.synch, since the replay runs inside whichever call first loads the graph, and reading a story map's drawing
        again reads every story, minutes on a large project, that call never answering meanwhile. While a
        synch is writing already, as graph.synch or a replay on another thread is, the replay writes nothing: that synch
        writes every change waiting, and two writing at once each wrote the same change (card beee8389496c). Nor while
        an edit holds the Change Log's turn: the replay would write into the writes the edit holds, and graph.synch
        writes what waits after it (card b9cd2b3b9702). In a call being answered the drawings are left for after its
        answer (``_drawings_left_after_answer``), as an edit leaves its own: the first edit after a restart drew every
        class diagram behind before it answered, over 20 s, each arrow's path found while every other call waited for
        the interpreter (GitHub #235)."""
        # The call a tool answers imports nothing of the graph, but the graph's module is read before it at start.
        from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall

        log = self.changes
        if not any(log.behind(each) for each in self.active_fidelity_formats):
            return FormatsSynched(0, log.last_position)
        turns = log.taking_turns
        if not turns.acquire(blocking=False):
            return FormatsSynched(0, log.last_position)
        try:
            if not self._synching.acquire(blocking=False):
                return FormatsSynched(0, log.last_position)
            self.replaying_log = True
            try:
                # Each change is replayed in the project the graph was read from, whose open session keeps it.
                synch = GraphSynch(self, ToolCall({}, self.scope.folder), None, leaves_drawings=CALLS_BEING_ANSWERED.current is not None)
                self.synched_in_turn(synch)
                self._drawings_left_after_answer(synch)
                return synch.formats_synched
            finally:
                self.replaying_log = False
                self._synching.release()
        finally:
            turns.release()

    def _drawings_left_after_answer(self, synch: GraphSynch) -> None:
        """Have each drawing synch, the replay as the graph loads, left behind drawn once the call it runs in is answered
        (*WritesAfterAnswer*), behind the drawings of every edit made meanwhile, each in a turn of its own, so an edit is
        made between two of them, and beside one while it renders (*DrawingsCaughtUp*). Nothing for a replay that left
        none."""
        if synch.leaves_drawings:
            drawing = GraphSynch(self, synch.call, None)
            behind = [each for each in self.active_fidelity_formats if each not in synch.formats and self.changes.behind(each)]
            WRITES_AFTER_ANSWER.of(self.changes).add_drawings_behind([partial(self._drawing_caught_up, DrawingsCaughtUp(self, each, drawing), each) for each in behind])

    def _drawing_caught_up(self, drawings: DrawingsCaughtUp, written: FidelityFormat) -> bool:
        """Draw the next of drawings, those of a fidelity's format (written), while no read of files changes the graph;
        whether another one waits."""
        with self.reads.unchanging([written.practice]):
            return drawings.draw_next()

    def _synched(self, written: FidelityFormat, synch: GraphSynch) -> int:
        """Write in a fidelity's format (written) each change it has not written, in the order made, until synch's turn is
        over; how many it has written, or passed, since. One it cannot write holds back only the later changes of its own
        file (*FilesHeldBack*). A drawing is drawn once for all of them (*DrawingsCaughtUp*)."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import DRAWN_FORMATS

        behind = self.changes.waiting_for(written)
        if written.format in DRAWN_FORMATS:
            drawings = DrawingsCaughtUp(self, written, synch)
            while not synch.is_turn_over and drawings.draw_next():
                pass
            return len(behind) - len(self.changes.waiting_for(written))
        held = FilesHeldBack(self.changes, written, lambda: self.practices.named(written.practice).reading.in_graph)
        for change in self._left_unwritten_where_shared(written, behind):
            if synch.is_turn_over:
                break
            if (written.key, change.position) in synch.failed or held.holds(change):
                held.leave(change)
                continue
            self.files_reached_by(change, written)
            with self.changes.writing(change.position):
                is_written = self._synched_change(written, change, synch)
            if is_written:
                held.written(change)
                synch.moved_on()
            else:
                held.leave(change)
        return len(behind) - len(self.changes.waiting_for(written))

    def _left_unwritten_where_shared(self, written: FidelityFormat, behind: list[NodeChange]) -> list[NodeChange]:
        """Of behind, the changes a fidelity's format (written) waits for, those no other fidelity of its practice
        writing every file of that format it declares (``_writing_its_files``) holds: those files hold the rest, which
        written passes, or takes behind an earlier one that waits, without writing them again. Python, chosen for the
        scenarios of session graph-fixes from the guidance panel with no place in the change log, went over 1,250
        changes the story tests' Python had written into the same story tests, and told a scenario removed and added
        again since as a failure (GitHub #287)."""
        sharing = self._writing_its_files(written)
        if not sharing:
            return behind
        log, left = self.changes, []
        for change in behind:
            if not any(log.holds(each, change.position) for each in sharing):
                left.append(change)
            elif left:
                log.took(written, change.position)
            else:
                log.passed(written, change.position)
        return left

    def _writing_its_files(self, written: FidelityFormat) -> list[FidelityFormat]:
        """Each other fidelity of written's practice whose files declared in written's format take in every file written
        declares in it, as the story tests' Python takes in the scenarios' Python: a change one of them holds is in
        written's files already."""
        fidelities = [fidelity for practice in self.practices.held.values() for fidelity in practice.fidelities if fidelity.practice_guidance.key == written.practice]
        own = next((fidelity for fidelity in fidelities if fidelity.name == written.fidelity), None)
        declared = set(own.declared.paths_in(written.format)) if own is not None else set()
        if not declared:
            return []
        return [FidelityFormat.of(fidelity, written.format) for fidelity in fidelities if fidelity is not own and declared <= set(fidelity.declared.paths_in(written.format))]

    def change_written_in_every_format(self, change: NodeChange, call: ToolCall) -> None:
        """Write change, kept in the log already, in each active format but the drawings that has not written it, as
        graph.synch writes a format behind on it, and none of the other changes waiting; the drawings take it from the
        next graph.synch, as they take an edit's after its answer. A hand edit found as the graph reads a file again is
        written so (*HandEdits*)."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import DRAWN_FORMATS

        synch = GraphSynch(self, call, None)
        # A format whose files another fidelity's take in passes a change that one holds (``_left_unwritten_where_shared``),
        # so it comes after the formats that write their files alone.
        formats = sorted((each for each in self.active_fidelity_formats if each.format not in DRAWN_FORMATS and each.writes(change)), key=lambda each: bool(self._writing_its_files(each)))
        for each in formats:
            if self.changes.holds(each, change.position) or not self._left_unwritten_where_shared(each, [change]):
                continue
            self.files_reached_by(change, each)
            with self.changes.writing(change.position):
                self._synched_change(each, change, synch)

    def files_reached_by(self, change: NodeChange, written: FidelityFormat) -> None:
        """On a graph opened by names, read what change reaches before a fidelity's format (written) has it written, as
        the edit that made it did: the files it was made in, then the files toward its node, by each name it has had since,
        at each place it has had since (``GraphReads.open_path``), since the edits after change may have moved its file and
        left the name in it as it was. A server that had just started replayed its log with only the
        story map read: the removal of a step was told as a failure, its scenario not found, and the rename of a story
        was passed as written, the graph holding none of the story tests it had to be written in (card d8a4494eed73)."""
        practice = change.practice or written.practice
        if not self.reads.opened_by_names or practice not in self.practices.roots_by_key:
            return
        self.reads.open_files([self.file_on_disk(replace(change, file=file)) for file in (change.file, *change.held_in.values())])
        file, held = self._held_since(change)
        self.reads.open_files([self.file_on_disk(replace(change, file=file))])
        places, names = (list(dict.fromkeys(each.rpartition("/")[at] for each in held)) for at in (0, 2))
        for each in [f"{place}/{name}".lstrip("/") for place in places for name in names]:
            self.reads.open_path(practice, each)

    def _synched_change(self, written: FidelityFormat, change: NodeChange, synch: GraphSynch) -> bool:
        """Write change in a fidelity's format (written), or pass it there when the format holds it already; whether the
        format goes on to its next change."""
        log, format = self.changes, written.format
        if log.holds(written, change.position):
            # Written since the changes waiting were listed, as a replay of an earlier change writes a later one.
            return True
        try:
            if self._written_where_left(change, format, synch.call):
                log.wrote(written, change.position)
                return True
        except GraphLetGo:
            raise
        except Exception as raised:  # noqa: BLE001 - told as the format's failed write, so the synch goes on
            return self._failed_to_write(written, change, self._failed_by(raised, change, format), synch)
        try:
            node, moved_on = self._found_for(change, synch.call)
        except LookupError as gone:
            try:
                if self._removal_held(change, format) or self._removal_written(change, format, synch.call) or self._declaration_gone(change, format) or self._removed_later(change):
                    log.wrote(written, change.position)
                    return True
                failed = self._not_found(change, format, gone, synch)
            except GraphLetGo:
                # The change waits for the graph its holder makes next, as ``_written_or_told`` has it wait.
                raise
            except Exception as raised:  # noqa: BLE001 - told as the format's failed write, so the synch goes on
                failed = self._failed_by(raised, change, format)
            return self._failed_to_write(written, change, failed, synch)
        # A change logged before changes named their practice may have been made on another practice's node.
        if written not in node.fidelity_formats_of(format) or self._held_by_own_file(node, format, change, moved_on):
            try:
                self.refuse_left_in(change, format)
            except NodeLeftAsItWas as left:
                return self._failed_to_write(written, change, FailedWrite(change, format, left.file, str(left)), synch)
            log.wrote(written, change.position)
            return True
        if not self._written_or_told(node, format, change) or log.failure_covers(format, change.position):
            synch.failed.add((written.key, change.position))
        return log.holds(written, change.position)

    def _failed_to_write(self, written: FidelityFormat, change: NodeChange, failed: FailedWrite, synch: GraphSynch) -> bool:
        """Keep and tell failed, the failed write of change in a fidelity's format (written), which waits there; false,
        since the format does not go on past it."""
        self.changes.failed(written.format, failed.said, self.file_on_disk(replace(change, file=failed.file)), change.position)
        self.failures_told.failed(failed)
        synch.failed.add((written.key, change.position))
        return False

    def _written_where_left(self, change: NodeChange, format: str, call: ToolCall) -> bool:
        """Write change in format, behind on it, where its files hold the node as it was before the changes waiting
        (``PersistentNode.written_where_left_in``); whether it was written. A kind whose path is its place among others
        waits for the file the change names to hold it, since its place is read from there. Each fidelity writing one of
        those files holds it from then, as a removal's (``_taken_in_files``)."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import PersistentNode

        kind = PersistentNode.kinds.get(change.node_type)
        if kind is None or not change.practice or not (kind.path_names_it or self._held_by_its_file(change)):
            return False
        files = kind.written_where_left_in(self, change, format, call)
        self._taken_in_files(change, format, files)
        return bool(files)

    def left_in(self, change: NodeChange, format: str, part: str = "") -> Node | None:
        """The node change was made on, or the part of it at the path part, as a file of format still holds it, at the
        path it had before change, or by its name then at a place a later change of it, or of a node above it, took it to,
        its file moved with it as it was; apart from the file its tools name it by now, which holds change; none when no file does, or
        the graph read none of them."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import PersistentNode

        kind = PersistentNode.kinds.get(change.node_type)
        if kind is None or change.practice not in self.practices.roots_by_key:
            return None
        file_now, held = self._held_since(change)
        was, in_graph = part or change.node_path, self.practices.named(change.practice).reading.in_graph
        below = was[len(change.node_path.rpartition("/")[0]):].lstrip("/")
        for node in [each for path in dict.fromkeys((was, *(f"{each.rpartition('/')[0]}/{below}".lstrip("/") for each in held))) for each in in_graph.nodes_at_path(path)]:
            files = [place.file for place in (node.source, *(place for _, place in node.all_places)) if place is not None]
            if (part or kind.loads_type(node.type)) and not {change.file, file_now} & set(files) and any(Format.from_extension(Path(file).suffix).name == format for file in files):
                return node
        return None

    def refuse_left_in(self, change: NodeChange, format: str) -> None:
        """Refuse (*NodeLeftAsItWas*) to count change, a rename, a removal or a move that gives its node, or a part of it
        such as a class's member (``PersistentNode.part_left_by``), another path, as written in format while a file of
        format still holds that node at the path it had before: an edit that found nothing to write there wrote
        nothing, and passed as written it was lost with nobody told (card d8a4494eed73). The file is read again first,
        since the graph may hold it as it was before the write."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import PersistentNode

        kind = PersistentNode.kinds.get(change.node_type)
        part = kind.part_left_by(change) if kind is not None else ""
        if not part and change.path_after(change.node_path) == change.node_path or (left := self.left_in(change, format, part)) is None:
            return
        practice = self.practices.named(change.practice)
        files = [place.file for place in (left.source, *(place for _, place in left.all_places)) if place is not None]
        self.reads.refresh([str(Path(practice.reading.in_graph.source_root) / file) for file in dict.fromkeys(files)], checks=False)
        if (left := self.left_in(change, format, part)) is not None:
            raise NodeLeftAsItWas(change, left.source.file, part)

    def _not_found(self, change: NodeChange, format: str, gone: LookupError, synch: GraphSynch) -> FailedWrite:
        """The failed write of change in format, whose node the graph no longer holds where the change and the changes
        after it put it: for a kind of node found again, its file, changed by hand, no longer holds it, as when the person
        renamed it there while the change waited, which the format says with how to clear it (*HandEditConflict*). A
        removal no format can write once its node is gone is no such conflict: nothing put back would write it; one a
        code format cannot write, whose code still names the node, says which code files it looked in and the path it
        looked for (issue #231). Nor is a
        node the replay as the graph loads did not find (``GraphSynch.is_replay_at_load``): the replay reads no file again, so it cannot
        know the file was changed by hand, and the change waits for graph.synch, which reads it again (issue #218).
        Nor is one whose file sits in a folder its path no longer leads to, which the refusal names (``astray``), with
        what moves it there, such as the scenarios of an epic renamed since."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import NodeNotReplayable

        declared_in = change.written_at.code.get(format, []) if change.operation == "remove" else []
        if declared_in and not isinstance(gone, NodeNotReplayable):
            looked_in = declared_in[0] if len(declared_in) == 1 else f"one of {', '.join(declared_in)}"
            return FailedWrite(change, format, declared_in[0], f"{looked_in} declares no {change.node_type.rpartition('.')[2]} at {change.node_path} and still names {change.node_name or change.node_path}, so look at what it declares under that name")
        if isinstance(gone, NodeNotReplayable) or change.operation == "remove" or getattr(gone, "astray", None):
            return FailedWrite(change, format, change.file, str(gone))
        if synch.is_replay_at_load:
            named = change.node_name or change.node_path
            return FailedWrite(change, format, change.file, f"the graph loaded without {named} where the change puts it, and a load reads no file again, so the change waits for graph.synch, which reads {change.file} again and writes it")
        _, file = self._where_now(change) or ("", change.file)
        return HandEditConflict(change, format, file, str(gone))

    def file_on_disk(self, change: NodeChange) -> Path:
        """The file change was made in, on disk: change names it from its practice's source root, as its nodes do, and the
        next synch reads it again from there once it is changed by hand."""
        root = self.practices.roots_by_key.get(change.practice) or self.scope.folder
        return Path(change.file) if root is None else root / change.file

    def _held_by_own_file(self, node: PersistentNode, format: str, change: NodeChange, moved_on: bool) -> bool:
        """Whether format is the format of node's own file, which the graph read, and that file holds change already, so
        the replay passes it rather than making it twice: a move the graph found node moved by (moved_on), or an
        addition whose node the file holds at the path it gives (``PersistentNode.holds_addition``), as one written
        there by hand while the addition's tool hung, which the edit would refuse as a second node of one name (issue
        #202)."""
        if format != node.lines_format:
            return False
        return (moved_on and change.operation in MOVES) or node.holds_addition(change)

    def _written_or_told(self, node: PersistentNode, format: str, change: NodeChange) -> bool:
        """Write change in format on node, replaying it in its own format, else as a format behind on it, which finishes
        the change once no format is behind (``PersistentNode.written_behind_in``); whether it went without raising. A
        write that raises is that format's failed write, told and kept in the log with the change waiting there, so the
        synch goes on with every other format, rather than the raise ending the synch with nothing written in any (card
        de297ab137fd)."""
        try:
            if format == node.lines_format:
                node.replay(change)
            else:
                node.written_behind_in(format, change)
        except GraphLetGo:
            # The graph's holder let go of it while a drawing rendered: the change waits for the graph it makes next.
            raise
        except Exception as raised:  # noqa: BLE001 - told as the format's failed write, never answered as written
            failed = self._failed_by(raised, change, format)
            self.changes.failed(format, failed.said, self.file_on_disk(replace(change, file=failed.file)), change.position)
            self.failures_told.failed(failed)
            return False
        return True

    @staticmethod
    def _failed_by(raised: Exception, change: NodeChange, format: str) -> FailedWrite:
        """The failed write of change in format that raised: of the file raised is about (``file``), such as the story
        test that was left, which the next synch reads again once it is changed by hand, told in raised's own words;
        else of the file change was made in (card 934afc5ccc2b)."""
        file = getattr(raised, "file", "")
        return FailedWrite(change, format, file, str(raised)) if file else FailedWrite(change, format, change.file, f"{type(raised).__name__}: {raised}")

    def _removal_written(self, change: NodeChange, format: str, call: ToolCall) -> bool:
        """Write change in format when it removed a node the graph no longer holds, as the node's kind writes a removal
        it replays (``PersistentNode.removal_replayed_in``); whether it was written. Each fidelity whose outputs name a
        file of format it was written in holds it from then (``_taken_in_files``)."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import PersistentNode

        kind = PersistentNode.kinds.get(change.node_type)
        written = change.operation == "remove" and kind is not None and kind.removal_replayed_in(self, change, format, call)
        if written:
            self._taken_in_files(change, format, change.written_at.code.get(format, []))
        return written

    def _declaration_gone(self, change: NodeChange, format: str) -> bool:
        """Whether change removed a node that no file of format, a code format, declares any more, as once a person or
        another tool deleted its file: the code holds the removal already, so it counts as written rather than being told
        at each start. A file that declared it still does while it holds the node's name, or a node at a path the node
        held before a rename the log keeps, as one whose new name the code was never given (issue #231)."""
        declared_in = change.written_at.code.get(format, [])
        if change.operation != "remove" or not declared_in or change.practice not in self.practices.roots_by_key:
            return False
        for path in dict.fromkeys((change.node_path, *self.changes.former_paths(change.practice, change.node_path))):
            self.reads.open_path(change.practice, path)
            if self.left_in(replace(change, node_path=path), format) is not None:
                return False
        there = [file for each in declared_in if (file := self.file_on_disk(replace(change, file=each))).is_file()]
        return not any(change.node_name and change.node_name in text_at(file, errors="replace") for file in there)

    def _taken_in_files(self, change: NodeChange, format: str, files: Iterable[str]) -> None:
        """Record that each fidelity writing one of files, those of format change was just written in, holds it
        (``ChangeLog.took``), so a synch passes it for every other fidelity writing that file rather than replaying it
        there again: a story test the scenarios and the acceptance tests fidelities both write, whose steps stand at
        the path their place gives them, had the step that moved up into the removed step's place taken out too (card
        d5c47813ab39)."""
        for each in dict.fromkeys(each for file in files for each in self.fidelity_formats_declaring(file, format)):
            self.changes.took(each, change.position)

    def _removal_held(self, change: NodeChange, format: str) -> bool:
        """Whether change removed a node the graph no longer holds, and format is the format of the file it names, which
        writes the node's own lines: the graph read that file without the node, so it holds the removal already."""
        return change.operation == "remove" and format == Format.from_extension(Path(change.file).suffix).name

    def _removal_held_by_its_file(self, change: NodeChange) -> bool:
        """Whether change removed a node and each fidelity writing the file it names, in that file's own format, has
        written it: the graph holds that file without the node, so the node at the change's path now is another one, as
        the next step moved up to a removed step's place, and the removal is written in the formats behind from where the
        change kept the node (``_removal_written``), never made again on the node standing there (card d5c47813ab39)."""
        return change.operation == "remove" and self._held_by_its_file(change)

    def _held_by_its_file(self, change: NodeChange) -> bool:
        """Whether each fidelity writing the file change names, in that file's own format, has written change."""
        holding = self.fidelity_formats_declaring(change.file, Format.from_extension(Path(change.file).suffix).name)
        return bool(holding) and all(self.changes.holds(each, change.position) for each in holding)

    def _removed_later(self, change: NodeChange) -> bool:
        """Whether a change the log keeps after change, not itself a removal, removed its node or a node above it: the
        removal takes the node out of every format, so change has nothing left to write."""
        return change.operation != "remove" and self._where_now(change) is None

    def node_changed_by(self, change: NodeChange, call: ToolCall) -> PersistentNode:
        """The node change was made on, as the graph holds it now, found for call: at the path the change names, else
        where the change itself and the renames and moves the log keeps after it put it (``_where_now``); a lookup
        failure when the graph holds none there, or the change names a kind that cannot be found again
        (*NodeNotReplayable*)."""
        return self._found_for(change, call)[0]

    def _found_for(self, change: NodeChange, call: ToolCall) -> tuple[PersistentNode, bool]:
        """The node change was made on (``node_changed_by``), and whether it was found only where the change and the
        changes after it put it (``_where_now``): a replayed move whose node stands there is held by the file the
        graph read it from, so its own format passes it rather than moving it again (cards c04b9da1bfe9, 90b9ab83915e)."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import NodeNotReplayable, PersistentNode

        kind = PersistentNode.kinds.get(change.node_type)
        if kind is None:
            raise NodeNotReplayable(change)
        if self._removal_held_by_its_file(change):
            raise LookupError(f"{change.file} holds the removal of {change.node_path} already, so the node there now is another one")
        try:
            return kind.replayed_at(change, call), False
        except LookupError:
            now = self._where_now(change)
            if now is None or now == (change.node_path, change.file):
                raise
            return kind.replayed_at(replace(change, node_path=now[0], file=now[1]), call), True

    def _where_now(self, change: NodeChange) -> tuple[str, str] | None:
        """The path the node change was made on holds now, and the file its tools name it by, as change itself and the
        changes after it leave them (``where_since``); a file that is gone, moved with its folder by an edit of a node
        above the node, is the one of its format that writes the node now, whichever edit moved it."""
        now = self.where_since(change.node_path, change.file, change.position - 1)
        if now is None or self.file_on_disk(replace(change, file=now[1])).is_file() or change.practice not in self.practices.roots_by_key:
            return now
        self.reads.open_path(change.practice, now[0])
        nodes = self.practices.named(change.practice).reading.in_graph.nodes_at_path(now[0])
        places = [place.file for node in nodes for place in (node.source, *(place for _, place in node.all_places)) if place is not None]
        return now[0], next((file for file in places if Path(file).suffix == Path(change.file).suffix), now[1])

    def _held_since(self, change: NodeChange) -> tuple[str, list[str]]:
        """The file the tools name the node change was made on by now, and each path the node held from change on, in the
        order it held them; a node change removed held those the changes after it gave the nodes above it, where a file
        that still writes it went with them."""
        held, position = [change.node_path], change.position if change.operation == "remove" else change.position - 1
        _, file = self.where_since(change.node_path, change.file, position, held) or ("", change.file)
        return file, held

    def where_since(self, path: str, file: str, position: int, held: list[str] | None = None) -> tuple[str, str] | None:
        """The path the node at path holds now, and the file its tools name it by, file when the log stood at position:
        each rename and move the log keeps after position, of the node or of a node above it, gives them in turn
        (*NodeChange* ``path_after``, and ``PersistentNode.moved_to_file`` for a move to another file); None once a
        change removed it or a node above it. One lookup for every change a replay finds again, so a story moved into
        another epic, whose old epic was then removed and whose new one was renamed and moved, is found where it stands
        now, in every format, and so is a class renamed, then moved to a file of its own. held, when given, takes each path
        one of those changes gave the node, also before one that removed it."""
        # The persistent node is a model node, whose module imports this one.
        from harness.graph.persistent_node import PersistentNode

        for each in self.changes.after(position):
            kind = PersistentNode.kinds.get(each.node_type)
            moved = kind.moved_to_file(each, self, file) if kind is not None and f"{path}/".startswith(f"{each.node_path}/") else None
            after = each.path_after(path) if moved is None else f"{moved[1]}{path[len(each.node_path):]}"
            if after is None:
                return None
            if held is not None and after != path:
                held.append(after)
            path, file = after, file if moved is None else moved[0]
        return path, file

    def for_call(self, call: ToolCall) -> Graph:
        """The graph call works on: its session's, which the server holds between calls; this graph for a call that
        works in no session."""
        session = call.session
        graph = session.graph if session is not None else None
        return graph if isinstance(graph, Graph) else self

    @property
    @data_field
    def folder(self) -> str:
        return "" if self.scope.folder is None else str(self.scope.folder)

    @property
    @data_field
    def overlays(self) -> list[str]:
        """The folders of the pattern overlays this graph applies."""
        return list(self.applied_patterns.paths)

    @overlays.setter
    def overlays(self, overlays: list[str]) -> None:
        """Apply the overlays named, each a folder or a pattern's name: the graph holds the pattern each one is, and
        asks each for the GraphOverlay it owns. A graph whose overlays change no longer holds what its manifest says it
        was read from, so it keeps none: a save then writes no manifest of other overlays beside these, which a
        restarted server would hold and read whole again on every restart, and the next ``current`` holds the saved
        graph made with these overlays, or reads the whole working copy with them."""
        applied = list(self.applied_patterns.paths)
        self.applied_patterns.apply(list(overlays))
        if self.applied_patterns.paths != applied:
            self.manifest = None

    def lay_overlays_beside(self, overlays: list[str]) -> None:
        """Apply the overlays named beside those applied already, each pattern once, so a pattern laid for one call
        takes none of the others off; overlays all applied already change nothing."""
        laid = self.overlays
        names = {Path(overlay).name for overlay in laid}
        added = [overlay for overlay in overlays if Path(overlay).name not in names]
        if added:
            self.overlays = [*laid, *added]

    def use_patterns_of(self, project: Path | str) -> None:
        """Choose this graph's overlays among the patterns the project at project works with: its own guidelines in,
        those it does not list out. The overlays applied now are applied again among them."""
        self.patterns_project = whole_path(project)
        self.applied_patterns = PatternOverlays.from_project(self.patterns_project, self.applied_patterns.paths)

    def node(self, node_id: str) -> Node | None:
        """The node called node_id, in whichever practice holds it; none when no practice does."""
        found = (practice.reading.in_graph.node(node_id) for practice in tuple(self.practices.held.values()))
        return next((node for node in found if node is not None), None)

    ## loading and refreshing: each is one of the graph's reads (``reads``)

    @idempotent
    @long_call
    @mcp
    @agent_tool
    def load_practice_roots(self, call: ToolCall | None = None) -> GraphLoaded:
        """Read each practice this graph's views show from the files under the folders its session names for it (its
        session roots: the practice's folder and every folder added to one of its fidelities), with the overlays the graph
        applies: the Graph app's whole load, with no folder or practice named by the caller. It holds the nodes
        ``load_files`` gives for the same files, each node's file named from the project's root. A session's graph holds
        every practice the session has, and shows only those switched on (``graph.practices.shown``), so a practice
        turned off offers no tree, no roots, and no filter choice. Made again, the load reads only the files changed or
        added since, and an edit made after it leaves the graph holding what it gave. A practice no session works in
        has no root, and one whose folders are not written yet has nothing to read: both are left out."""
        return self.reads.practice_roots()

    @long_call
    @mcp
    @command(name="load-files")
    @agent_tool
    def load_files(
        self,
        folder: str,
        practices: list[str],
        files: list[str],
        overlays: list[str] | None = None,
        call: ToolCall | None = None,
    ) -> GraphLoaded:
        """Build each practice from only the given files and run its rules on them.

        ``files`` are files or folders, relative to ``folder`` or absolute; a folder
        stands for the source files under it. Use it for the files being edited:
        it reads them as they are now and never touches the saved graph.
        """
        with self.reads.taken():
            root = whole_path(folder)
            self.scope = LoadScope.of_paths(root, files)
            self.practices.choose({self.practices.named(key): root for key in practices})
            self.overlays = list(overlays or [])
            return self.reads.edited_files()

    def current(self, call: ToolCall | None = None) -> GraphRebuilt | None:
        """Make a graph opened by names hold the working copy as it is now before it is read (``GraphReads.current``):
        the files it read that changed since read again, or opened by names again when what it was read from cannot be
        trusted, answering why. A graph that read only the files a call named reads nothing."""
        return self.reads.current()

    def load_json(self, folder: str | Path, call: ToolCall | None = None, practices: list[str] | None = None, files: list[Path] | None = None) -> GraphRebuilt | None:
        """Open the graph on folder the one way a graph is read (the person, 2026-12-16), unless it is open on folder
        already, then make it current: hold the graph saved in its JSON file, as ``save_json`` wrote it, when there is one
        it can use, read again the files holding the hierarchy (the story map, the bounded context map ...) that are
        newer, and forget the nodes of every other file changed since, which is read once a node of it is opened. With no
        saved graph it can use, as when the file is missing, cannot be read, is in another shape, or was read from other
        practices, roots, or overlays, it reads the files holding the hierarchy alone. The file is held as saved, with
        its rule results, whatever code saved it, so a cdd server restarted for any reason answers in seconds. With
        practices named, only the files they read are checked and read again (``GraphReads.current``); with files named
        too, only those, the files of the nodes a view shows."""
        return self.reads.load_saved(Path(folder), practices, files)

    @long_call
    @mcp
    @agent_tool
    def refresh(self, paths: list[str], call: ToolCall | None = None) -> GraphLoaded:
        """Read again exactly the files at paths, the files an action just wrote, into the graph held in memory: drop
        every node read from them, read them as they are now, link them to the other practices' nodes, and run the
        rules again. Every other node stays as it was; nothing watches the files, so a written file is in the graph
        only once refresh is called with it.
        paths: the files written, absolute or from the graph's folder (the session's root); a folder stands for the
        source files under it. A file that is gone is dropped from the graph."""
        return self.reads.refresh(paths)

    @mcp
    @agent_tool
    def save_json(self) -> GraphSaved:
        """Write the serialized graph and answer with the path written. A session's graph is written into the session's own folder (``.sessions/<session>/graph.json``), never the project's ``.context``; a graph no session holds is written into the loaded folder's ``.context``. Name the path it answers when you render from the graph, so the render draws this graph and not an older one saved elsewhere.

        Practices already on disk that are not part of this load stay in the file. The graph is saved with the manifest of the files it was read from when it knows them, so the next session that opens it reads again only the files changed since, and with the stamps of the drawings it wrote, so the next session lists each at the fidelity that rendered it and refuses a write over one changed by hand meanwhile.
        """
        if self.scope.folder is None:
            return GraphSaved("")
        position = self.changes.last_position
        saved = SavedGraph.from_graph(self).at_log_position(position).with_rendered(self.render_stamps.saved(self.scope.folder))
        # The manifest of what the graph holds.
        manifest = self.reads.manifest_held
        path = self.saved_file.save(saved if manifest is None else saved.with_manifest(manifest))
        self.trim_changes_to(position)
        return GraphSaved(str(path))

    def trim_changes_to(self, position: int) -> None:
        """Drop from the change log each change up to position, the last one a save of the graph holds, keeping every
        change a fidelity's format has not written and every position a format holds. A save here trims it (card c72051e28691). Called while the graph's reads are held, as a save is; it takes only the
        log's own lock, which nothing holds while it waits for another."""
        log = self.changes
        log.trim_to(min([position, *(log.held_by(each) for each in self.active_fidelity_formats), *log.held_positions]))

    @property
    def format_settings(self) -> FormatSettings:
        """Which format group each fidelity's nodes are read from and which formats each group is written in, from the
        project's ``.context/config.json`` (CDR 0006): the project whose patterns the graph chooses among, else the
        folder it loaded; made once for each such folder."""
        folder = self.patterns_project or self.scope.folder or Path()
        held = self._format_settings
        if held is None or held[0] != folder:
            held = self._format_settings = (folder, FormatSettings(ContextConfig(folder), folder))
        return held[1]

    @property
    def saved_file(self) -> SavedGraphFile:
        """The saved graph file of the loaded folder, made once for each folder the graph loads, in the folder it is
        saved in (``saved_in``), else the one it is kept in; a validate that checks the session's saved graph reads it
        here."""
        folder = self.scope.folder or Path()
        saved_in = self.saved_in or self.kept_in
        path = saved_in / GRAPH_FILE_NAME if saved_in is not None else None
        held = self._saved_graph_file
        if held is None or held[0] != folder:
            held = self._saved_graph_file = (folder, SavedGraphFile(folder, report_progress, path))
        return held[1]

    @long_call
    @mcp
    @agent_tool
    def set_overlays(self, overlays: list[str], call: ToolCall | None = None) -> AppliedOverlays:
        """Apply pattern overlays, folders holding practices/, and rebuild the explorer tree from the open folder; answer with the graph's inventory."""
        return AppliedOverlays(self.reads.apply_overlays(overlays))

    @contextmanager
    def synch_turn(self) -> Iterator[None]:
        """Hold the turn a synch writes in while the block runs: the edit's turn first, then the synch's. A synch writes
        the log's changes as an edit does, into the writes and passes an edit or a batch holds, and one written beside a
        batch broke the batch's writes (card b9cd2b3b9702)."""
        with self.changes.taking_turns, self._synching:
            yield

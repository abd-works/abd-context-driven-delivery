"""GraphBuild, BuildOrder and WorkerBuild. A graph's build, run in a worker process of its own for a graph held by the
cdd server.

Every chat shares the cdd server's one interpreter. A graph build is minutes of CPU-bound Python, and run in that
interpreter it slows the event loop until the server stops accepting connections, so a build a chat's call asks for
runs in a worker process: the graph writes what it holds now and what to do as a *BuildOrder*, the worker reads the
working copy into a graph of its own and runs the rules, and the graph then holds what the worker saved. The order and
the answer are both *SavedGraph* documents, the shape ``graph.json`` keeps, so the worker's answer is what the server
would have read back from a saved graph.
"""

from __future__ import annotations

import errno
import functools
import json
import logging
import os
import shutil
import threading
import time
import traceback
import weakref
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Any, NotRequired, TypedDict

from harness.agent_tools.progress import report_progress
from harness.agent_tools.thread_waits import WaitedTurn
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED
from harness.agent_tools.worker_process import KeptWorkerProcess
from harness.graph.checked_texts import CHECKED_TEXTS
from harness.graph.document_links import LINKS, DocumentLinks
from harness.graph.edited_nodes import EditedNodes, EditedNodesDocument
from harness.graph.file_lines import BuildReads, FileNotUtf8, bytes_at, long_path
from harness.graph.files_touched import FilesTouched
from harness.graph.graph_file_written import GraphFileWritten
from harness.graph.graph_manifest import GraphManifest
from harness.graph.graph_sources import GraphSources
from harness.graph.graph_temp_folders import ANSWERS_PREFIX, GRAPH_TEMP_FOLDERS
from harness.graph.idle_worker import IdleWorkerStop
from harness.graph.json_parts import JsonParts
from harness.graph.links_owed import LinksOwed
from harness.graph.load_scope import LoadScope
from harness.graph.overlays_read import OverlaysRead
from harness.graph.earlier_reads import EarlierReads
from harness.graph.rule_reach import ChangeSoFar, RuleReach
from harness.graph.rules_not_run import EVERY_RULE_NOT_YET_RUN, RulesBatchNotYetRun, RulesBatchNotYetRunDocument, RulesLeft
from harness.graph.saved_graph import GraphChanges, GraphDocument, NodeFacts, SavedGraph, SavedGraphFile, file_stamp
from harness.graph.settled_heap import SETTLED_HEAP
from harness.process.file_swap import FileSwap
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE

if TYPE_CHECKING:
    from harness.graph.edge import Edge
    from harness.graph.graph import Graph, Node
    from harness.graph.graph_practices import GraphPractices
    from harness.guidance.guidance import PracticeGuidance

_LOG = logging.getLogger(__name__)


def _caller_of_change() -> str:
    """Where a change to what the graph holds came from: the innermost frames outside the graph's own counting."""
    frames = [frame for frame in traceback.extract_stack()[:-3] if not frame.filename.endswith(("graph_build.py", "thread_waits.py"))]
    return " <- ".join(f"{Path(frame.filename).name}:{frame.lineno} {frame.name}" for frame in reversed(frames[-6:]))


# The module a worker process runs, which carries out one order.
_WORKER_MODULE = "harness.graph.graph_worker"
# How much of a failed worker's error output the failure names.
_ERROR_TAIL_CHARACTERS = 4000
# The exit code Windows gives a process ended from outside with -1, read as an unsigned number.
_ENDED_FROM_OUTSIDE = 4294967295
# The part of a worker build the server does itself, writing what its graph holds into the order and reading the
# worker's answer back into its graph, is CPU-bound Python in the interpreter every chat shares. Builds take turns at
# it, so the event loop waits for one build's turn at most, never for several builds' at once. A read that only reads
# what the graph holds takes it too, so it never reads the graph half way through taking a worker's answer. A call waiting
# for the turn holds no interpreter, so its wait counts as waiting (*WaitedTurn*, #197).
SERVER_TURN = WaitedTurn()


# The most files a refresh that runs no rules reads in the cdd server's own process while it answers a chat: reading a
# few files holds the interpreter for milliseconds, while a worker takes the whole graph and hands it back.
FILES_REFRESHED_IN_PROCESS = 20

# The fewest nodes a graph holds for the heap to be settled after it is built: a collection walking a graph the size of
# this repository's (some 11,000 story nodes) held an edit for half a second, and one of a spec's graph for nothing.
NODES_WORTH_SETTLING = 5000
# The most nodes the answers of builds carried out apart replace, since the heap was last settled whole, before it is
# settled whole again: until then only what each build made is settled (``SettledHeap.settle_new``), and the replaced
# nodes, frozen with the graph, wait to be freed.
NODES_REPLACED_WORTH_SETTLING = 20_000
# The fewest nodes a refresh in this process reads again for the heap to be settled after it: fewer leave so little
# outside the frozen graph that a collection walks it in milliseconds.
NODES_READ_AGAIN_WORTH_SETTLING = 1_000


class BuildStep(str, Enum):
    """What a build does with the graph it is given: read the working copy into it and run the rules (``read``); drop
    the nodes of the files in scope, read those files again, and run the rules (``refresh``); only run the rules on
    what it holds (``check``), as a graph read back from ``graph.json`` does; read the names alone, from the files in
    scope that hold them, and run no rule (``names``); read again, over the files in scope and dropping none of their
    nodes, the practices refreshes for edits left owing their links (``link``, *LinksOwed*), running no rule; or run the
    rules an after-edit check's read of the files in scope left not run, a step at a time, stopping before the next step
    while a call waits for the graph's reads (``rules``, *RulesLeft*).
    """

    NAMES = "names"
    READ = "read"
    REFRESH = "refresh"
    CHECK = "check"
    LINK = "link"
    RULES = "rules"


class GraphBuildFailed(RuntimeError):
    """The worker process building a graph exited with an error, or was ended from outside before it finished, as a stop
    of the cdd server for a repin or an install ends it: Windows reports that as -1 (4294967295), and a POSIX signal as a
    negative code, with nothing written to its errors, so the failure says what happened rather than a bare code."""

    def __init__(self, exit_code: int, errors: str) -> None:
        super().__init__(_failure_said(exit_code, errors))
        self.exit_code = exit_code
        self.errors = errors


class BuildOrderNotWritten(OSError):
    """The order a build gives its worker could not be written to its file, as a full disk refuses it ('[Errno 28] No
    space left on device'): the worker ran nothing, so the graph holds what it held, and the build may be tried again
    once the disk takes the order (*PutOffReads* waits for space). It keeps the error number and text the disk gave, and
    names the order file."""


class WorkerAnswerNotWritten(OSError):
    """The worker carrying out a build's order could not write its answer, as a full disk refuses it: it said so by
    exiting with ``NO_SPACE_EXIT``. The graph took nothing from it, so it holds what it held, and the build may be tried
    again once the disk has space (*PutOffReads* waits for space). It carries the lack of space (``errno.ENOSPC``) and
    names the answer the worker was to write."""


def _failure_said(exit_code: int, errors: str) -> str:
    """What a worker that did not finish says: that it was ended from outside, when it wrote no error and its code is
    one an outside end gives, else its exit code and the tail of its errors."""
    if not errors.strip() and (exit_code < 0 or exit_code == _ENDED_FROM_OUTSIDE):
        return (f"the graph build's worker process was ended before it finished (exit {exit_code}), with no error of its "
                "own, as a stop of the cdd server for a repin or an install ends it; run the call again once the server is back")
    return f"the graph build's worker process exited with {exit_code}:\n{errors[-_ERROR_TAIL_CHARACTERS:]}"


class CheckedFilesDocument(TypedDict):
    """The checked files as an order writes them for the worker."""

    paths: list[str]
    file: str
    edited_only: bool


class CheckedFiles:
    """The files a validate checks after a refresh, each a file or folder from a practice's source root, and the file
    the nodes read from them are written to, as they save: the build that refreshes the graph writes it, in the worker
    for a chat's call, so the server answering chats never serialises those nodes. For the check after an edit
    (edited_only) it holds the violations on those files' nodes alone, not every node a rule over the whole working copy
    found one on (*SavedFiles*)."""

    def __init__(self, paths: list[str], file: Path, edited_only: bool = False) -> None:
        self.paths = list(paths)
        self.file = Path(file)
        self.edited_only = edited_only

    @classmethod
    def from_document(cls, document: CheckedFilesDocument | None) -> CheckedFiles | None:
        """The checked files an order names; none when it names none."""
        return None if document is None else cls(list(document["paths"]), Path(document["file"]), bool(document.get("edited_only")))

    @property
    def document(self) -> CheckedFilesDocument:
        return {"paths": self.paths, "file": str(self.file), "edited_only": self.edited_only}

    def write(self, graph: Graph) -> None:
        """Write the nodes graph read from these files, the edges between them, and their violations: staged beside
        the file and swapped in (*FileSwap*), so a process that maps it as it reads it, as ``git diff`` does, never
        refuses the write. The text is the one written last for these files while the graph is unchanged since
        (*CheckedTexts*)."""
        FileSwap(self.file).write_text(CHECKED_TEXTS.text_of(graph, self.paths, self.edited_only))


class BuildTaskDocument(TypedDict):
    """A build's task as an order writes it for the worker."""

    step: str
    saves: bool
    checked: CheckedFilesDocument | None
    checks: bool
    warms: bool
    rules_batch: RulesBatchNotYetRunDocument


class BuildTask:
    """What one build does: its step, then whether it saves the graph it built in its folder's ``graph.json`` (saves),
    the files a validate checks, whose nodes it writes for it (checked), whether a worker process carries it out
    apart from the process that asks (apart), as for a call the cdd server answers for a chat, and whether it runs the
    rules on what it read (checks). A view that shows no violations, such as the Story UI, reads without running them,
    so the rules run again only when a person asks, as a validate does. A worker carries out its order itself, so its
    order never says apart."""

    def __init__(self, step: BuildStep, saves: bool = False, checked: CheckedFiles | None = None, apart: bool = False, checks: bool = True, stays_apart: bool = False, warms: bool = False, rules_batch: RulesBatchNotYetRun = EVERY_RULE_NOT_YET_RUN, beside_views: bool = False, links_after: bool = False, rules_left: RulesLeft | None = None) -> None:
        self.step = BuildStep(step)
        self.saves = saves
        self.checked = checked
        self.apart = apart
        self.checks = checks
        # Whether a worker carries the task out even when it reads only a few files with no rules to run, which otherwise
        # read in this process (``GraphBuild.run``): a few code files read in process link every call over the code index.
        self.stays_apart = stays_apart
        # Whether the build warms the caches a later check reads with, as a start's warm of the kept worker does
        # (``GraphReads.warm_worker``): a reading that works out only what a refresh changed works it all out instead, so
        # the answers it keeps from one refresh to the next are all there for the first check (``GraphBuild.warming``).
        self.warms = warms
        # What a refresh that runs the rules runs of what the graph's refreshes with none have not yet run (*RulesBatchNotYetRun*): every rule
        # not yet run; only those of the nodes read from the files it reads, as a check after an edit and a start's warm run,
        # since the first check after a restart run every rule a catch-up not yet run and took 92 s (card 369967716e8d); or one
        # batch of a catch-up's running in the background (card c62eddea46ce).
        self.rules_batch = rules_batch
        # Whether a read of the whole working copy goes on beside the views of the practices read first, as the read of
        # the rest after them does (*ViewsFirst*): the graph holds those practices whole for their views and their
        # edits while its worker reads, so it lets the reads go as a refresh does (``lets_reads_go``).
        self.beside_views = beside_views
        # Whether a refresh reads again only the practices its files name, as one made for an edit on a graph opened by
        # names does, the practices that read after them owing their links until the edit answered (*LinksOwed*).
        self.links_after = links_after
        # The rules a rules step runs, and how far the steps before it went (*RulesLeft*); none for any other step.
        self.rules_left = rules_left

    def reading_again(self) -> BuildTask:
        """The task that reads again, with no rules to run, the files other calls changed while this task's worker
        built: in a worker however few the files, whenever a build for this call goes to one, so a chat's call never
        reads them on a server thread, where a few code files link every call over the code index (card b1069f11a6e8)."""
        return BuildTask(BuildStep.REFRESH, apart=self.apart, checks=False, stays_apart=True, links_after=self.links_after)

    @property
    def lets_reads_go(self) -> bool:
        """Whether the graph's reads are let go of while a worker carries the task out (``GraphBuild.run``): every
        refresh lets them go, so a call reads and changes the graph meanwhile, and whoever holds the reads knows nothing
        changes the graph until it lets them go (``GraphReads.unchanging``). A read of the whole working copy and a run
        of the rules on a saved graph keep them, as the graph holds nothing whole to read until they end, but for a read
        beside the views (``beside_views``): the graph holds the practices read first whole meanwhile, and only their views
        and the edits naming only them take the reads (``GraphReads._taken_beside_views``); every other call waits for
        the rest (``GraphReads.taken``)."""
        return self.step is BuildStep.REFRESH or self.beside_views

    @classmethod
    def from_document(cls, document: BuildTaskDocument) -> BuildTask:
        checked = CheckedFiles.from_document(document.get("checked"))
        return cls(BuildStep(document["step"]), bool(document.get("saves")), checked, checks=bool(document.get("checks", True)), warms=bool(document.get("warms")), rules_batch=RulesBatchNotYetRun.from_document(document.get("rules_batch")))

    @property
    def document(self) -> BuildTaskDocument:
        checked = None if self.checked is None else self.checked.document
        return {"step": self.step.value, "saves": self.saves, "checked": checked, "checks": self.checks, "warms": self.warms, "rules_batch": self.rules_batch.document}


# The exit code a kept worker answers an order with when the answer the order starts from is gone: the worker no longer
# holds it and no file holds it any more, as when a temp folder clean-up removed the graph's answers folder (#192).
ANSWER_GONE_EXIT = 3
# The exit code a kept worker answers an order with when the disk refused one of its writes for lack of space: the server
# then waits for space and tries again instead of marking the graph stale and ending its reads in the background (card
# 7e9689727958).
NO_SPACE_EXIT = 4


class AnswerGone(FileNotFoundError):
    """The answer a worker's order starts from is held neither by the worker nor by a file: the server sends the order
    again with the graph it holds written in."""

    def __init__(self, state_file: str, why: str = "the worker no longer holds it and its file was removed") -> None:
        super().__init__(f"the answer {state_file} the order starts from is gone: {why}")
        self.state_file = state_file


# How deep an order's objects and arrays are written a part at a time: the order, the graph it holds when sent whole, a
# practice of it, and its nodes, edges and violations, each of which is then encoded on its own (*JsonParts*).
_ORDER_DEPTH = 5
# How deep an order that names its graph's file, and holds no graph, is written a part at a time: the order alone.
_NAMED_ORDER_DEPTH = 1
# How deep an order that carries edited nodes is written a part at a time: the order, the edited nodes, the graph they
# make, a practice of it, and its nodes, edges and violations, each of which is then encoded on its own.
_EDITED_ORDER_DEPTH = 6


class BuildOrderDocument(TypedDict):
    """A build order as the server writes it for the worker: the task, the scope the worker reads (its folder, the files
    it is limited to, and whether it stands on the whole working copy), the folder the graph is kept in, each chosen
    practice's source root and the folders a practice that reads only some reads under, the pattern overlays and the project whose patterns they are chosen among, the graph before the step (written in, or named by the file of the worker's last answer), the
    modules that register the practices and patterns the graph holds, the keys of the practices it holds, and the
    manifest of what the graph is read from, which the worker saves with it."""

    task: BuildTaskDocument
    folder: str
    named: list[str] | None
    over_whole: bool
    kept_in: str
    roots: dict[str, str]
    reads_under: dict[str, list[str]]
    overlays: list[str]
    patterns_project: str
    state: GraphDocument | None
    state_file: str
    state_stamp: list[int] | None
    modules: list[str]
    held: list[str]
    manifest: dict[str, object] | None
    edited: NotRequired[EditedNodesDocument | None]


class BuildOrder:
    """One build as a worker process carries it out, read from the document the server writes for it: the task, the
    scope it reads (the folder the graph loads, and the edited files a load is limited to), each chosen practice's
    source root, the pattern overlays, the graph as it is before the step, and the modules that register the practices
    and patterns the graph holds, which the worker imports so its catalogues hold the same classes.

    The graph before the step is written into the order (a *SavedGraph*), or named by the file of the worker's last
    answer, or by the graph's own saved file with its time and size, when the graph holds exactly what that file says
    (its path): the server then writes no graph of its own, and the worker answers a refresh with what it changed
    (``GraphChanges``), which is all the server reads back. An order that names a file the graph changed since by edits
    that wrote files carries the nodes the graph holds of those files (*EditedNodes*), which the worker takes before the
    step in place of reading those files again."""

    def __init__(self, document: BuildOrderDocument) -> None:
        self._document = document
        # The document the state file holds, once read (``state``).
        self._state_document: GraphDocument | None = None

    @classmethod
    def from_graph(cls, graph: Graph, task: BuildTask, before: SavedGraph | Path, saved_stamp: tuple[int, int] | None = None, edited: EditedNodes | None = None) -> BuildOrder:
        """task as a worker carries it out on what graph is set to now, from before: the graph written in, or the file
        that holds it, which is the graph's own saved file when saved_stamp names its time and size as it held the
        graph; with edited, the nodes graph holds of the files edits wrote since before, which the worker takes first."""
        scope = graph.scope
        return cls({
            "task": task.document,
            "folder": "" if scope.folder is None else str(scope.folder),
            "named": None if scope.named is None else [str(path) for path in scope.named],
            "over_whole": scope.over_whole,
            "kept_in": "" if graph.kept_in is None else str(graph.kept_in),
            "roots": {key: str(root) for key, root in graph.practices.roots_by_key.items()},
            "reads_under": {key: [str(folder) for folder in folders] for key, folders in graph.practices.folders_read_by_key.items()},
            "overlays": list(graph.overlays),
            "patterns_project": "" if graph.patterns_project is None else str(graph.patterns_project),
            "state": before.document if isinstance(before, SavedGraph) else None,
            "state_file": str(before) if isinstance(before, Path) else "",
            "state_stamp": None if saved_stamp is None or not isinstance(before, Path) else list(saved_stamp),
            "modules": sorted({type(item).__module__ for item in [*graph.practices.held.values(), *graph.applied_patterns.patterns]}),
            "held": sorted(graph.practices.held),
            "manifest": None if graph.manifest is None else graph.manifest.record,
            "edited": None if edited is None else edited.document,
        })

    @classmethod
    def from_text(cls, text: str) -> BuildOrder:
        return cls(json.loads(text))

    @property
    def task(self) -> BuildTask:
        return BuildTask.from_document(self._document["task"])

    @property
    def scope(self) -> LoadScope:
        document = self._document
        named = document.get("named")
        folder = Path(document["folder"]) if document.get("folder") else None
        return LoadScope(folder, None if named is None else [Path(path) for path in named], over_whole=bool(document.get("over_whole")))

    @property
    def kept_in(self) -> Path | None:
        """The folder the graph is kept in, a session's own folder, where the worker saves it as the server would; none
        for a graph no session holds, which saves in the folder it loads."""
        named = self._document.get("kept_in")
        return Path(named) if named else None

    @property
    def roots(self) -> dict[str, Path]:
        """Each chosen practice's source root, by the practice's key."""
        return {key: Path(root) for key, root in (self._document.get("roots") or {}).items()}

    @property
    def reads_under(self) -> dict[str, list[Path]]:
        """The folders each chosen practice that reads only some reads under, by the practice's key: the worker knows
        no session, so the order names them."""
        return {key: [Path(folder) for folder in folders] for key, folders in (self._document.get("reads_under") or {}).items()}

    @property
    def overlays(self) -> list[str]:
        return list(self._document.get("overlays") or [])

    @property
    def patterns_project(self) -> Path | None:
        """The project whose patterns the graph's overlays are chosen among; none for a graph no project holds."""
        named = self._document.get("patterns_project")
        return Path(named) if named else None

    @property
    def modules(self) -> list[str]:
        return list(self._document.get("modules") or [])

    @property
    def manifest(self) -> GraphManifest | None:
        """The manifest of what the graph is read from, which the worker saves with it: the server made it, hashing the
        files before the worker reads them. None for a graph that keeps none."""
        record = self._document.get("manifest")
        return None if record is None else GraphManifest.from_record(record)

    def held_practices(self) -> list[PracticeGuidance]:
        """The practices the worker's graph holds: one of each the graph the order was made for holds, made anew from
        the practices the order's modules registered. A graph that holds none, as a session's with every practice
        turned off does, is built by a worker's graph that holds none, never by one holding every practice."""
        held = set(self._document.get("held") or [])
        return [practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key in held] if held else []

    @property
    def held_keys(self) -> list[str]:
        """The keys of the practices the graph the order was made for holds, sorted."""
        return sorted(self._document.get("held") or [])

    @property
    def state(self) -> SavedGraph:
        """The graph before the step: the one written into the order, else the one its state file holds, made anew
        each time it is asked for, so a build that changes the graph it read leaves this one as it was. The file is
        read once, the first time, and decoded in one call, since a worker is a process of its own with no call beside
        it to give way to (twice as fast as a part at a time, *JsonPartsRead*, as the server reads a graph): the server
        may remove it once the graph has taken a newer answer. The graph's own
        saved file is read only while it holds what it held when the order was made, else the order's answer is gone
        (*AnswerGone*), and only the practices the graph holds are taken from it, since a save keeps on disk the
        practices other loads read."""
        embedded = self._document.get("state")
        if embedded is not None:
            return SavedGraph.from_document(embedded)
        file = self._document["state_file"]
        if self._state_document is None:
            self._state_document = json.loads(self._state_read(Path(file)))
        saved = SavedGraph.from_document(self._state_document, file)
        return saved.of_practices(self.held_keys) if self.names_saved_file else saved

    def held_in(self, practices: GraphPractices) -> None:
        """Have practices hold the graph before the step: the one written into the order, else the one its state file
        holds, each node and edge made as its record is read (``GraphPractices.hold_file``), so a worker's start never
        holds the whole file's records beside the graph, 1.2 GB at the peak for main's graph (card b9425cd866d9). The
        graph's own saved file is read from a copy made while it holds what it held when the order was made, else the
        order's answer is gone (*AnswerGone*); only the practices the graph holds are taken from it."""
        embedded = self._document.get("state")
        if embedded is not None:
            practices.hold(SavedGraph.from_document(embedded))
            return
        file = Path(self._document["state_file"])
        if not self.names_saved_file:
            practices.hold_file(file)
            return
        copy = file.with_name(f"{file.name}.order-{os.getpid()}")
        if not SavedGraphFile(file.parent, report_progress, file).copied_at(tuple(self._document["state_stamp"]), copy):
            raise AnswerGone(str(file), "was written again since the order was made, or another holder keeps it")
        try:
            practices.hold_file(copy)
        finally:
            copy.unlink(missing_ok=True)

    def _state_read(self, file: Path) -> bytes:
        """The bytes of the state file: of the graph's saved file only while it holds what it held when the order was
        made, by its time and size."""
        if not self.names_saved_file:
            return file.read_bytes()
        held = SavedGraphFile(file.parent, report_progress, file).bytes_at(tuple(self._document["state_stamp"]))
        if held is None:
            raise AnswerGone(str(file), "was written again since the order was made, or another holder keeps it")
        return held

    @property
    def names_saved_file(self) -> bool:
        """Whether the order starts from the graph's own saved file, as it stood for the graph when the order was made."""
        return self.state_file != "" and bool(self._document.get("state_stamp"))

    @property
    def state_file(self) -> str:
        """The file of the worker's last answer the step starts from; empty when the order holds its state itself."""
        return "" if self._document.get("state") is not None else str(self._document.get("state_file") or "")

    @property
    def edited_nodes(self) -> EditedNodes | None:
        """The nodes the graph holds of the files edits wrote since the graph the order starts from, which the worker
        takes before the step (*EditedNodes*); none when the order carries none."""
        document = self._document.get("edited")
        return None if document is None else EditedNodes.from_document(document)

    @property
    def answers_changes(self) -> bool:
        """Whether the worker answers what the step changed: for every refresh, whether the order names the worker's
        last answer or holds the whole graph. The server takes the changes in place when every node they change is a
        plain node, and holds the whole answer otherwise (*WorkerBuild* ``_take_answer``)."""
        return self.task.step is BuildStep.REFRESH

    def changes(self, built: SavedGraph) -> GraphChanges | None:
        """What the step changed in the graph it was given, when the order asks for it and the step kept the graph's
        practices, roots, and overlays."""
        return GraphChanges.between(self.state, built) if self.answers_changes else None

    @property
    def text(self) -> str:
        return json.dumps(self._document, separators=(",", ":"))

    def written_at(self, file: str | Path) -> Path:
        """Write the order as the whole of file a part at a time (*JsonParts*), down to each node and edge of the graph
        it holds when it is sent whole, so the server never holds that graph as one text: the text ``text`` holds. An
        order that names its graph's file holds no graph, so each of its parts is encoded whole: its manifest, half a
        megabyte on this repository, encoded a file at a time took 0.03 s of each batch of the rules a catch-up runs,
        where encoded whole it holds the interpreter a few milliseconds (card 0a45fcb26c4c)."""
        depth = _ORDER_DEPTH if self._document["state"] is not None else _EDITED_ORDER_DEPTH if self._document.get("edited") else _NAMED_ORDER_DEPTH
        return JsonParts(self._document, depth).written_at(file)


class SavedFileLinks:
    """Whether a graph standing on its saved file stands on a hard link to it (``HeldAnswer._stand_on_saved``): in a
    cdd server, whose builds a worker carries out from that file, but not in a graph worker, which sends no order, and
    whose answers folder the stop that ends it would leave behind, a link in it holding a whole saved graph on disk."""

    def __init__(self) -> None:
        self.made = True

    def stop_making(self) -> None:
        """Stand on the saved file itself from now on in this process, as a graph worker does."""
        self.made = False


SAVED_FILE_LINKS = SavedFileLinks()


def _one_at_a_time(method: Callable[..., Any]) -> Callable[..., Any]:
    """Run a method of *HeldAnswer* under its lock, so a thread never reads or changes its state half changed by
    another: the idle thread telling it a worker stopped (*IdleWorkerStop*) holds only the worker's turn, while edits,
    saves and reads of it hold the graph's reads (card f2e37243e29c)."""

    @functools.wraps(method)
    def under_lock(self: HeldAnswer, *arguments: Any) -> Any:
        with self._lock:
            return method(self, *arguments)

    return under_lock


class HeldAnswer:
    """The file of the last answer a worker gave one graph, or the graph's own saved file, while the graph holds exactly
    what it says. It counts every change to what the graph holds: the count when the graph took the answer, or was
    opened from or saved to its file, names the graph as it was then, and any change since makes the file stale. A
    change an edit made in place by writing files leaves the file standing for the graph once the worker takes the nodes
    the graph holds of those files (``file_with_edits``, *EditedNodes*), so the next refresh starts from it rather than from the whole graph. A worker writes its
    answers in a folder of the graph's own, removed once it holds nothing and no build waits on a file of it (``let_go``),
    and with the graph, and each answer's file is removed once the graph has taken
    it (*WorkerBuild*), so an answer stands only while the kept worker that gave it holds it in memory; once that worker
    is stopped, the graph's saved file stands when it holds what the graph holds, else the next order holds the graph
    written in (card e16432afb63d). The saved file is never removed, and stands only while it holds what it
    held then, by its time and size (``saved_stamp``), since another cdd server may save the same session's graph: it
    stands by a hard link to it in the answers folder, which keeps those bytes when another server swaps a new file in
    under the shared name, and which is removed once the graph stands on anything else (#225). A graph a cdd server
    opened for a chat's call stands on a copy of the bytes it read, in its answers folder (``copy_for_open``), which no
    other server saves again, and which is removed once an answer replaces it (#217)."""

    def __init__(self, worker: KeptWorkerProcess, root_facts_now: Callable[[], dict[str, NodeFacts]]) -> None:
        """worker, the graph's kept worker; root_facts_now, the facts each practice of the graph keeps on its root as it
        holds them now, by practice."""
        # Every read and change of the state below is made under it, one thread at a time (``_one_at_a_time``).
        self._lock = threading.RLock()
        self._root_facts_now = root_facts_now
        # The root facts of each practice as the file standing for the graph holds them, by practice.
        self._root_facts_held: dict[str, NodeFacts] = {}
        self._folder: Path | None = None
        # The files of the folder handed out (``next_file``) that their build or start has not let go of yet: the
        # folder is removed only while none is out, since a worker may yet write one there.
        self._handed: set[Path] = set()
        self._file: Path | None = None
        # The saved file's time and size when it stood for the graph, while _file is the graph's own saved file or the
        # copy it was opened from; none while _file is a worker's answer.
        self._saved_stamp: tuple[int, int] | None = None
        # Whether _file is one of the graph's own files, in its answers folder, removed once another replaces it.
        self._owned = False
        self._revision = 0
        self._taken_at = -1
        # The count up to which every change since the answer was taken came from edits writing the files in _edited.
        self._edited_at = -1
        self._edited: set[Path] = set()
        self._count = 0
        self._worker = worker
        self._generation = -1
        # The answer whose graph the kept worker holds now: the last order it carried out, which another build may give
        # it before this graph takes the answer it holds, and none once an order failed, after which it holds no graph.
        self._worker_holds: Path | None = None
        # The answers on disk the graph has replaced with newer ones, removed once no worker may be reading them.
        self._replaced: list[Path] = []
        # The graph's saved file, its time and size, and the revision it holds, as last saved; none until it is saved.
        self._saved_last: tuple[Path, tuple[int, int], int] | None = None
        # Where the first change since the answer, or since the last edit that wrote files, came from: what a build that
        # must send the worker the whole graph names, since that change is one no file read again accounts for.
        self.first_change = ""

    @_one_at_a_time
    def worker_gave(self, file: Path | None) -> None:
        """Note that the kept worker now holds the graph it answered at file, the last order it carried out; none when
        that order failed, which leaves the worker holding no graph. An answer the worker no longer holds stands for the
        graph only while its file is on disk, since a refresh's answer is held by the worker alone (#129)."""
        self._worker_holds = file

    @_one_at_a_time
    def changed(self) -> None:
        """Count a change to what the graph holds; the first change after the answer stood for the graph, or after the
        last edit that wrote files, is noted with where it came from (``first_change``)."""
        if self._edited_at == self._revision and self._file is not None:
            self.first_change = _caller_of_change()
        self._revision += 1

    @_one_at_a_time
    def changed_by(self, files: list[Path], since: int) -> None:
        """Note that the changes counted after since came from an edit that wrote files, as an edit made in place does,
        so the answer stands for the graph again once the worker takes the graph's nodes of them; when an earlier change since the answer was
        taken came from nothing so noted, it stays stale. An edit made inside it may have noted its own changes first,
        which these hold too."""
        if self._edited_at < since:
            return
        self._edited_at = self._revision
        self._edited.update(files)

    @property
    def revision(self) -> int:
        """The changes counted so far."""
        return self._revision

    @_one_at_a_time
    def drop_replaced(self) -> None:
        """Remove the answers the graph replaced, called by a build that holds the worker's turn, so no worker is
        reading one; the answer the graph holds now is kept. The list is taken before the removal starts, so an
        answer another build replaces meanwhile waits for the next build rather than being lost. The last answer
        replaced stays on disk until the next build, or until the graph's answers folder is removed."""
        replaced_answers, self._replaced = self._replaced, []
        for replaced in replaced_answers:
            if replaced != self._file:
                replaced.unlink(missing_ok=True)

    @_one_at_a_time
    def next_file(self) -> Path:
        """A file of this graph's for the next worker's answer."""
        if self._folder is None:
            self._folder = GRAPH_TEMP_FOLDERS.made(ANSWERS_PREFIX)
            weakref.finalize(self, shutil.rmtree, str(self._folder), True)
        # A temp folder clean-up can remove the folder while the server runs; make it again so the worker can write.
        self._folder.mkdir(parents=True, exist_ok=True)
        self._count += 1
        file = self._folder / f"answer-{self._count}.json"
        self._handed.add(file)
        return file

    @_one_at_a_time
    def let_go(self, file: Path) -> None:
        """Note that the build or start handed file (``next_file``) needs it no more: remove it unless it stands for the
        graph, and remove the graph's answers folder once it holds nothing and no build waits on a file of it, so the
        next file makes it again. Kept for the graph's life, the folder was removed only as the graph went, which a cdd
        server stopped from outside never runs, so every stop left one behind (card 788945c3c553)."""
        self._handed.discard(file)
        if file != self._file:
            file.unlink(missing_ok=True)
        self._remove_folder_when_unused()

    def _remove_folder_when_unused(self) -> None:
        folder = self._folder
        if folder is None or self._handed or not folder.is_dir() or any(folder.iterdir()):
            return
        # Removed as the graph's going removes it: a folder another program holds a moment longer stays until next time.
        shutil.rmtree(folder, ignore_errors=True)

    @_one_at_a_time
    def keep(self, file: Path) -> None:
        """The graph now holds what file says; the answer it held before is no longer needed, though a worker carrying
        out another build's order may still be reading it, so it is removed only once a build next takes the worker's
        turn (``drop_replaced``)."""
        self._stand_on(file, None, self._revision, owned=True)
        self._generation = self._worker.generation

    def copy_for_open(self) -> Path:
        """A file of this graph's for the copy of its saved file's bytes a start opens it from (``opened_from``)."""
        return self.next_file()

    @_one_at_a_time
    def opened_from(self, copy: Path, revision: int) -> None:
        """Note that copy, a file of this graph's (``copy_for_open``), holds the bytes of its saved file a start opened it
        from, what the graph held at revision: the next order names copy, at its time and size, so the worker reads the
        graph opened even when the server a restart replaced saves the shared file again as it stops, after this one
        opened it. Standing on the shared file, that save left the graph no file to name, and the restart's first build
        sent the worker the whole graph, written in the server's interpreter, which held calls for seconds (#217)."""
        if revision != self._revision:
            self.let_go(copy)
            return
        self._handed.discard(copy)
        self._stand_on(copy, file_stamp(copy), revision, owned=True)

    @_one_at_a_time
    def saved_as(self, file: Path, stamp: tuple[int, int] | None, revision: int) -> None:
        """Note that the graph's saved file, at stamp, its time and size, holds what the graph held at revision, as it
        does once a start opens the graph from it or the graph is saved: the next order names that file rather than
        holding the whole graph written in, which took the server's turn seconds on a large repository (card
        2f5349326f11), by a hard link to it (``_stand_on_saved``). A worker's answer that still stands, with or without
        edits since, stays standing, since the kept worker holds it in memory and reads no file for it; a revision the
        graph has gone past since stands for nothing."""
        if stamp is None or revision != self._revision:
            return
        self._saved_last = (file, stamp, revision)
        if self._saved_stamp is None and self.file_with_edits is not None:
            return
        self._stand_on_saved(file, stamp, revision)

    @_one_at_a_time
    def worker_stopped(self) -> None:
        """Note that the kept worker was stopped for having no order (*IdleWorkerStop*): an answer it held in memory,
        whose file is removed once the graph takes it, stands for nothing now, so the graph's saved file stands for the graph again while
        it holds what the graph holds, and the next worker restores the graph from it rather than from the graph written
        into its order."""
        self._worker_holds = None
        if self._kept_file is not None or not self._saved_holds_graph():
            return
        file, stamp, revision = self._saved_last
        self._stand_on_saved(file, stamp, revision)

    def _stand_on_saved(self, file: Path, stamp: tuple[int, int], revision: int) -> None:
        """Have the graph's saved file, at stamp, stand for the graph as it was at revision, by a hard link to it in the
        graph's answers folder: the cdd server a restart replaces saves the shared file again as it ends, swapping a new
        file in under its name, and the link still holds the bytes this server saved or opened, so the next order names
        the link rather than holding the whole graph written in on the server's thread (#225). Where the folder cannot
        link to the file, as on another drive, the saved file itself stands while it holds what it held."""
        if not SAVED_FILE_LINKS.made:
            self._stand_on(file, stamp, revision)
            return
        replaced = self._file if self._owned and self._saved_stamp is not None else None
        link = self.next_file()
        self._handed.discard(link)
        try:
            os.link(file, link)
        except OSError:
            self._remove_folder_when_unused()
            self._stand_on(file, stamp, revision)
        else:
            self._stand_on(link, stamp, revision, owned=True)
        if replaced is not None:
            self._drop_saved_bytes(replaced)

    def _drop_saved_bytes(self, held: Path) -> None:
        """Remove held, a file of the graph's own that holds saved bytes the graph no longer stands on, at once: a link
        keeps an older save's bytes on disk, a whole graph's size, and the graph is saved after edits far more often
        than a build removes what it replaced (``drop_replaced``). A worker still reading it, which Windows will not let
        it be removed under, leaves it to the next build."""
        try:
            held.unlink(missing_ok=True)
        except PermissionError:
            return
        if held in self._replaced:
            self._replaced.remove(held)

    @property
    @_one_at_a_time
    def saved_holds_graph(self) -> bool:
        """Whether the graph's saved file holds what the graph holds now: saved at the revision the graph is at, and
        not written again since, as another cdd server saving the same session's graph writes it. A kept worker is
        stopped only once it does (*IdleWorkerStop*), so the next worker restores the graph from that file."""
        return self._saved_holds_graph()

    def _saved_holds_graph(self) -> bool:
        saved = self._saved_last
        if saved is None:
            return False
        file, stamp, revision = saved
        return revision == self._revision and file_stamp(file) == stamp

    def _stand_on(self, file: Path, stamp: tuple[int, int] | None, revision: int, owned: bool = False) -> None:
        """Have file, a saved graph at stamp or a worker's answer when stamp is none, stand for the graph as it was at
        revision, with no edit since; a file of the graph's own it replaces (owned) is removed later (``drop_replaced``)."""
        if self._file is not None and self._owned and self._file != file:
            self._replaced.append(self._file)
        self._file = file
        self._saved_stamp = stamp
        self._owned = owned
        self._taken_at = revision
        self._edited_at = revision
        self._edited = set()
        self._root_facts_held = self._root_facts_now()

    @property
    @_one_at_a_time
    def saved_stamp(self) -> tuple[int, int] | None:
        """The saved file's time and size, when the file standing for the graph is the graph's own saved file, which a
        worker reads only while it still holds them; none for a worker's answer."""
        return self._saved_stamp if self._kept_file is not None else None

    @property
    @_one_at_a_time
    def stands_on_saved_file(self) -> bool:
        """Whether the graph holds exactly what its own saved file holds, as a start opens it, with no worker's answer
        taken since: its kept worker has been given no graph of it yet."""
        return self.saved_stamp is not None and self.file is not None

    @property
    @_one_at_a_time
    def file(self) -> Path | None:
        """The answer the graph holds, when it has not changed since it took it."""
        return self._kept_file if self._taken_at == self._revision else None

    @property
    @_one_at_a_time
    def file_with_edits(self) -> tuple[Path, list[Path]] | None:
        """The answer and the files edits wrote since the graph took it, when those edits are every change since: the
        worker holds what the graph holds once it takes the graph's nodes of those files (*EditedNodes*)."""
        if self._edited_at != self._revision or self._kept_file is None:
            return None
        return self._kept_file, sorted(self._edited)

    @property
    @_one_at_a_time
    def root_facts_held(self) -> dict[str, NodeFacts]:
        """The facts each practice keeps on its root as the file standing for the graph holds them, by practice: what the
        graph held when the file came to stand for it, so the nodes edits wrote since carry only how those facts changed
        (*EditedNodes*), not the facts whole, about 15 MB on this repository after a restart (card e4ac104994da)."""
        return self._root_facts_held

    @_one_at_a_time
    def answer_gone(self) -> None:
        """Note that the answer the graph holds is gone, held neither by the worker nor by its file, or that the saved
        file was written again since, so the next order starts from the graph itself (#192)."""
        self._file = None
        self._saved_stamp = None

    @_one_at_a_time
    def why_whole(self) -> str:
        """Why a build sends the worker the whole graph rather than this answer: no answer is kept, or the graph changed
        since by something no file read again accounts for, named with where its first such change came from."""
        if self._kept_file is None:
            return "the worker holds no answer of this graph"
        return f"the graph changed since the worker's last answer, first at {self.first_change or 'an unnamed change'}"

    @property
    def _kept_file(self) -> Path | None:
        """The answer's file while it is kept: on disk, or held in memory by the kept worker that gave it, which a
        refresh writes no file for (#129)."""
        if self._file is None:
            return None
        if self._saved_stamp is not None:
            return self._file if file_stamp(self._file) == self._saved_stamp else None
        if self._file.is_file() or (self._worker.is_alive and self._worker.generation == self._generation and self._worker_holds == self._file):
            return self._file
        return None


class ChangedMeanwhile:
    """What other calls changed in a graph while a build that let its reads go waited on its worker: the files they
    read again or edited, or that one of them read the whole working copy (whole)."""

    def __init__(self) -> None:
        self.files: list[Path] = []
        self.whole = False

    def note(self, files: list[Path] | None) -> None:
        """Note a change made from files, or from the whole working copy when none are named."""
        if files is None:
            self.whole = True
            return
        self.files.extend(files)


class WorkerBuild:
    """One order carried out by a worker process (*WorkerProcess*), which reports its progress as it goes, writes the graph it built to the answer file it is
    given, and, for a refresh the order asks it of, what it changed to a file of its own. The graph the order was made
    for holds what the worker answers."""

    def __init__(self, graph: Graph, worker: KeptWorkerProcess, worker_turn: WaitedTurn, meanwhile: ChangedMeanwhile | None = None, held: HeldAnswer | None = None) -> None:
        self._graph = graph
        self._worker = worker
        self._worker_turn = worker_turn
        # The graph's answers, told what the worker holds once it answers, before another build may give it an order.
        self._held = held
        # What other calls change while the worker builds with the reads let go of; none for a build that keeps them.
        self._meanwhile = meanwhile
        # How many nodes the answer taken replaced, when the worker answered only its changes; none when it answered the
        # whole graph, which every node is made again from.
        self.replaced: int | None = None
        # What the worker answered its step changed, decoded; none when it answered the whole graph.
        self._changes: GraphChanges | None = None
        # What the worker's save of the graph wrote, when its order saved it (*GraphFileWritten*).
        self.saved_to: GraphFileWritten | None = None

    def carry_out(self, ordered: Callable[[], BuildOrder], answer: Path) -> None:
        """Make the order and write it, run the worker on it, which writes the graph it built to answer, then have the
        graph hold that graph, or take only the changes the worker answers when it answers them; ``GraphBuildFailed``
        when the worker exits with an error, or *WorkerAnswerNotWritten* when it exits for lack of space, and then
        nothing is held and answer is gone. Making the order and holding
        the answer each take the server's turn; the worker runs while other builds take theirs. One build at a time
        has the worker (``worker_turn``), from making its order to the worker's answer.

        A build that lets the graph's reads go lets them go while the worker runs, so every other call may read and
        change the graph meanwhile, which it notes (*ChangedMeanwhile*), and takes them back before it takes the
        answer, already decoded (``_decoded``), and lets them go while it waits for another build's worker too
        (``_turn_taken``). It lets go of the worker
        before it waits for the reads, and a build holding the reads that waits for the worker never holds it, so
        neither ever waits on the other."""
        with GRAPH_TEMP_FOLDERS.build_folder() as folder:
            order_file, changes_file, errors_file, saved_note = (Path(folder) / name for name in ("order.json", "changes.json", "errors.txt", "saved.json"))
            files = [str(order_file), str(answer), str(changes_file), str(errors_file), str(saved_note)]
            exit_code = self._worker_answered(ordered, files, answer)
            if exit_code == ANSWER_GONE_EXIT and self._held is not None:
                # The answer the order named is gone, so the graph's own state goes with the order this time.
                self._held.answer_gone()
                exit_code = self._worker_answered(ordered, files, answer)
            if exit_code != 0:
                self._failed(exit_code, answer, errors_file)
            # The collector waits while the answer is taken, which makes the objects of every node it changes, and the
            # settle after the build collects what is no longer held once: collections the answer set off, each walking
            # everything made since the heap was last settled, held the cdd server's interpreter for 0.1 to 0.3 s each,
            # ten of them for one file's answer of 20,000 members, while chats' calls waited (#219).
            with SERVER_TURN, SETTLED_HEAP.paused():
                self._take_answer(answer)
            self.saved_to = GraphFileWritten.from_note(saved_note)
            # The graph and the kept worker each hold what the answer says now, so its file, 120 to 250 MB on this
            # repository, is removed at once: kept, one per graph, it filled a disk nearly full (card e16432afb63d).
            answer.unlink(missing_ok=True)

    def _failed(self, exit_code: int, answer: Path, errors_file: Path) -> None:
        """Remove what the worker wrote of answer, then raise *WorkerAnswerNotWritten* when it exited for lack of space
        (``NO_SPACE_EXIT``), else *GraphBuildFailed* with the errors it wrote."""
        answer.unlink(missing_ok=True)
        if exit_code == NO_SPACE_EXIT:
            raise WorkerAnswerNotWritten(errno.ENOSPC, os.strerror(errno.ENOSPC), str(answer))
        said = errors_file.read_text(encoding="utf-8", errors="replace") if errors_file.is_file() else "the worker process ended"
        raise GraphBuildFailed(exit_code, said)

    def _worker_answered(self, ordered: Callable[[], BuildOrder], files: list[str], answer: Path) -> int:
        """Write the order to the first of files and have the worker carry it out while this build has the worker's
        turn, the reads let go of while it runs when the build lets them go; the worker's exit code. What the worker
        holds then, the graph at answer or none, is noted before the turn is let go (``_noted``): another build may give
        the worker its order before this one takes the answer, and it must not name an answer the worker no longer holds."""
        self._turn_taken()
        try:
            if self._held is not None:
                self._held.drop_replaced()
            with SERVER_TURN:
                self._order_written(ordered(), files[0])
        except BaseException:
            self._worker_turn.release()
            raise
        if self._meanwhile is not None:
            return self._run_with_reads_let_go(files, self._meanwhile, answer)
        try:
            exit_code = self._noted(self._worker.run(files), answer)
        finally:
            self._worker_turn.release()
        self._changes = self._decoded(exit_code, files)
        return exit_code

    def _decoded(self, exit_code: int, files: list[str]) -> GraphChanges | None:
        """The changes the worker answered in the changes file of files, when it answered them. They are decoded before
        a build that lets the graph's reads go takes them back, since decoding reads nothing of the graph: it gives way
        to every other call as it goes, so decoded with the reads held, the answer that fills a worker after a restart
        kept every refresh, check and edit of the graph waiting over 40 s on this repository (GitHub #237)."""
        changes_file = Path(files[2])
        if exit_code != 0 or not changes_file.is_file():
            return None
        return GraphChanges.from_text(changes_file.read_text(encoding="utf-8"))

    def _order_written(self, order: BuildOrder, file: str) -> None:
        """Write order to file; *BuildOrderNotWritten*, with the disk's error, when the disk refuses it."""
        try:
            order.written_at(file)
        except OSError as refused:
            raise BuildOrderNotWritten(refused.errno, refused.strerror, file) from refused

    def _turn_taken(self) -> None:
        """Take the worker's turn. A build that lets the graph's reads go lets them go while it waits for another
        build's worker as well, and takes them back before it tries the turn again, so it never holds the reads while
        it waits for the worker, nor waits for the reads while it has the worker: every call waiting for the reads, such
        as a chat's node edit, waited behind each queued check's whole worker run before (card 71a2fc920b2c). A build
        that keeps the reads waits for the turn holding them, as the build that has the turn lets the turn go before it
        takes the reads back. A build run in the background, as a restart's catch-up reads, takes the turn only while no
        call waits for the graph's reads or its worker (``GraphReads.must_give_way``), so a call waits out no more than
        the build under way (card 01e03b756548)."""
        if self._meanwhile is None:
            self._worker_turn.acquire()
            return
        reads = self._graph.reads
        while reads.must_give_way or not self._worker_turn.acquire(blocking=False):
            with reads.changing.let_go():
                reads.give_way()
                self._worker_turn.acquire()
                self._worker_turn.release()

    def _run_with_reads_let_go(self, files: list[str], meanwhile: ChangedMeanwhile, answer: Path) -> int:
        """Run the worker with the graph's reads let go of, noting what other calls change meanwhile, let go of the
        worker's turn once it answers, decode what it answered (``_decoded``), then take the reads back."""
        with self._graph.build.watched(meanwhile), self._graph.reads.changing.let_go():
            try:
                exit_code = self._noted(self._worker.run(files), answer)
            finally:
                self._worker_turn.release()
            self._changes = self._decoded(exit_code, files)
            return exit_code

    def _noted(self, exit_code: int, answer: Path) -> int:
        """exit_code, with the graph's answers told what the worker holds now: the graph at answer, or none after a
        failed order, which the worker answers by holding no graph."""
        if self._held is not None:
            self._held.worker_gave(answer if exit_code == 0 else None)
        return exit_code

    def _take_answer(self, answer: Path) -> None:
        """Have the graph take the changes the worker answered, when it answered them and the graph takes them in place,
        else hold the graph it built. A refresh the server sent the whole graph for, as the first after it opened its
        saved graph, read back the whole answer, 128 MB on this repository (card b9cd2b3b9702); a node a practice
        parsed in this process keeps facts on fields of its own, so a graph holding one among those changed holds the
        whole answer, when the worker wrote it, instead (``GraphPractices.takes_in_place``)."""
        changes, self._changes = self._changes, None
        if changes is not None and (not answer.is_file() or self._graph.practices.takes_in_place(changes)):
            self._take(changes)
            return
        self._graph.practices.hold_file(answer)

    def _take(self, changes: GraphChanges) -> None:
        """Change what the open practices hold as a worker's changes say (*GraphPractices* ``take``): the graph then
        holds what the worker's whole answer says, without reading it back."""
        self.replaced = self._graph.practices.take(changes)


class GraphBuild:
    """The build of one graph, which the graph makes once and keeps (``graph.build``): a read of the working copy or of
    the files being edited, a refresh of the files an action wrote, or a run of the rules on what the graph holds, each
    a *BuildTask* its reads hand it. A task that runs apart, as one for a call the cdd server answers for a chat, is
    carried out by a worker process, and the graph then holds what the worker built: a build is minutes of CPU-bound
    Python, and in the server's interpreter it would keep the server from answering every other chat. The graph changes
    only once the worker answers, so a build that fails leaves it holding what it held. Any other task builds in its own
    process. The build keeps the file of the worker's last answer and counts every change to what the graph holds, so
    the next order names that file while the graph has not changed since."""

    def __init__(self, graph: Graph) -> None:
        self.graph = graph
        # The worker that carries out this graph's builds apart, kept between them so it holds the graph it built.
        self._worker = KeptWorkerProcess(_WORKER_MODULE)
        weakref.finalize(self, self._worker.stop)
        # One build at a time has the worker: a build that lets the graph's reads go while its worker runs lets
        # another call start a build of its own meanwhile, which waits for this turn, counted as waiting (#197).
        self._worker_turn = WaitedTurn()
        # What each build that let the reads go notes other calls change while its worker runs, and the files they
        # changed, read again once its answer is taken, since it was made from the graph before (``read_again_after_build``).
        self._watching: list[ChangedMeanwhile] = []
        self._read_again_after_build: list[Path] = []
        # The threads making an edit in place now, each one's changes noted once it ends (``editing_in_place``).
        self._editing_in_place: set[int] = set()
        self._answer = HeldAnswer(self._worker, self._root_facts_now)
        # How many builds a worker carries out for this graph now, or waits to: each while the call that asked for it
        # waits.
        self._builds_apart = 0
        self._builds_apart_guard = threading.Lock()
        # The worker stopped once it has had no order for a while, freeing the graph it holds (card c890c6a84557).
        self._idle = IdleWorkerStop(self._worker, self._worker_turn, lambda: self.running_apart, self.saved_before_stop, self._answer.worker_stopped)
        # How many nodes builds replaced since the heap was last settled whole.
        self._replaced_since_settle = 0
        # How many nodes the last refresh carried out in this process dropped, to read them again.
        self._dropped = 0
        # What the last refresh carried out in this process changed (*RuleReach*); none after any other build.
        self._reach: RuleReach | None = None
        # Whether the build under way warms the caches a later check reads with (``BuildTask.warms``).
        self._warming = False
        self._checking = False
        # How many changes to which nodes and edges the graph holds were counted, facts set on a node left out (``shape``).
        self._shape = 0
        # The overlays the last builds read, kept while the graph has not changed since (*OverlaysRead*).
        self._overlays_read = OverlaysRead()
        # The practices refreshes for edits left unread, whose links are made after the edit answers.
        self.links_owed = LinksOwed()
        # What the builds that ran no rules leave not run while an after-edit check reads its files (``rules_left_kept``).
        self._rules_left: RulesLeft | None = None
        # The rules stage a build of the rules step is running (``BuildStep.RULES``), whose read's change a reading asking
        # what the refresh changed is answered with (``change_so_far``); none outside one.
        self._rules_stage: RulesLeft | None = None
        # What the last build carried out in this process saved, when it saved the graph: a kept worker notes it for
        # the cdd server, which counts the save as its own (``_worker_saved``).
        self.saved_to: GraphFileWritten | None = None

    def wait_for_worker(self) -> None:
        """Wait, holding none of the graph's reads, until no build has the worker. A check's build lets the reads go
        while its worker runs, so a check that took the reads at once would queue a build of its own behind it; one
        that waits here first joins the checks waiting with it, and they are carried out in one build (#196). When no
        build has the worker there is nothing to wait for, and the reads stay held: a check holds the graph for its
        whole check, and letting it go here let a call waiting for the graph take it, and the check wait that call out
        (#135, card 58bd7c1e8cd8)."""
        reads, turn = self.graph.reads.changing, self._worker_turn
        if turn.acquire(blocking=False):
            turn.release()
            return
        with reads.let_go(), turn:
            pass

    @property
    def running_apart(self) -> bool:
        """Whether a worker is building for this graph now, or a build waits for its turn of the worker."""
        return self._builds_apart > 0

    @property
    def worker_waiters(self) -> frozenset[int]:
        """The threads waiting now for the turn of the graph's worker."""
        return self._worker_turn.waiters

    def stop_worker(self) -> None:
        """End the worker that holds this graph's last build, so a graph let go of frees the copy its worker holds at
        once, not when the collector happens to reach it; a build asked for later starts a new one. The idle stop is
        told, so it does not stop the worker again (*IdleWorkerStop*)."""
        self._worker.stop()
        self._idle.worker_stopped()

    def saved_before_stop(self) -> bool:
        """Whether the graph's saved file holds what the graph holds, saved by its kept worker first when it is behind,
        as the worker is about to be stopped for having no order (*IdleWorkerStop*): the next worker then restores the
        graph from that file, where the order would otherwise hold the whole graph, written in the server's interpreter
        for seconds while every chat's call waits (card a963a4743e81). A graph that does not hold the whole working copy
        has no saved file to stand on, so its worker is stopped as before. The save takes the graph's reads only when
        they are free, since a call holding them is using the graph, and then the worker's turn, in that order. A graph
        changed by something no file read again accounts for, which only the whole graph written into an order could
        save, or a save that wrote nothing, keeps its worker: the next order brings the worker up to date, and a later
        look saves and stops it. A save the disk refuses passes its *OSError* on (*IdleWorkers* logs it)."""
        reads = self.graph.reads
        if self._answer.saved_holds_graph:
            return True
        if not reads.changing.take_if_free():
            return False
        try:
            if not reads.holds_whole_read:
                return True
            return self.saved_by_worker()
        finally:
            reads.changing.release()

    def saved_by_worker(self) -> bool:
        """Have the kept worker take the nodes of the files the edits since its last answer wrote (*EditedNodes*), which
        holds the graph then, and save it to the graph's saved file, without running the rules; whether the file now
        holds what the graph holds: written by that save, with nothing changed meanwhile, which the worker's order could
        not have held. Called holding the graph's reads, as the idle stop (``saved_before_stop``) and a restart's
        catch-up (``GraphReads.save_caught_up``) do: the worker writes the whole graph in its own process, where the
        server's interpreter took 7 s for this repository's 245 MB graph (card a173d234a52f). Nothing for a graph
        changed by something no file read again accounts for, which only the whole graph written into an order could
        save."""
        if self._answer.file_with_edits is None or self._read_again_after_build:
            return False
        self.graph.scope = self.graph.scope.refreshing([])
        self.run(BuildTask(BuildStep.REFRESH, saves=True, apart=True, checks=False, stays_apart=True))
        return self._answer.saved_holds_graph

    def changed(self) -> None:
        """Count a change to what the graph holds, so the file of a worker's answer stops standing for it, and the File
        nodes of files no practice reads, whose links may reach what changed, are read again."""
        self._shape += 1
        self.facts_changed()

    def facts_changed(self) -> None:
        """Count a change to a node's facts alone, as ``changed`` counts any change, leaving the nodes and edges the graph
        holds as they were (``shape``)."""
        self._answer.changed()
        self.graph.documents.forget()

    def setting_fact(self, node: Node, key: str, held: object, fact: object) -> None:
        """Note, while a refresh's change is kept (*RuleReach*), that node is about to hold fact under key in place of
        held, so a reading that asks what the refresh changed so far (``change_so_far``) sees a fact changed on a node it
        kept."""
        reach = self._reach
        if reach is not None:
            reach.setting_fact(node, key, held, fact)

    @property
    def refreshing(self) -> bool:
        """Whether the build under way in this process is a refresh, whose reach notes what it changes (*RuleReach*)
        until the build is done."""
        return self._reach is not None

    def facts_may_be_set_on(self, node: Node) -> bool:
        """Whether the read under way may have set a fact on node, or on a node whose facts it answers as its own: always
        outside a refresh, which reads everything anew; within one, when its reach noted a fact set there (*RuleReach*
        ``facts_set_on``)."""
        return self._reach is None or self._reach.facts_set_on(node)

    def facts_set_so_far(self, practice: PracticeGuidance) -> frozenset[str]:
        """The names of the facts a reading set to another value on a node practice held before the refresh under way,
        so far (*RuleReach* ``facts_set_of``); none outside a refresh."""
        return self._reach.facts_set_of(practice) if self._reach is not None else frozenset()

    @property
    def warming(self) -> bool:
        """Whether the build under way warms the caches a later check reads with (``BuildTask.warms``): a reading that
        keeps answers from one refresh to the next, and works out only what a refresh changed, works them all out."""
        return self._warming

    @property
    def checking(self) -> bool:
        """Whether the build under way runs the rules once it has read (``BuildTask.checks``): a reading that works out
        what only a rule reads, such as the measures of every file of a module, works it out then alone."""
        return self._checking

    def change_so_far(self, practice: PracticeGuidance) -> ChangeSoFar | None:
        """What the refresh under way changed in practice so far (*ChangeSoFar*); none for a whole read, which changes
        everything."""
        if self._reach is None:
            return None
        change = self._reach.so_far(practice)
        read = None if self._rules_stage is None else self._rules_stage.changed_in(practice.key)
        return change if read is None else read.followed_by(change)

    def saved_as(self, file: Path, stamp: tuple[int, int] | None, revision: int) -> None:
        """Note that the graph's saved file, at stamp, holds what the graph held at revision (``HeldAnswer.saved_as``)."""
        self._answer.saved_as(file, stamp, revision)

    def copy_for_open(self) -> Path:
        """A file of the graph's own for the bytes of its saved file a start opens it from (``HeldAnswer.copy_for_open``)."""
        return self._answer.copy_for_open()

    def opened_from(self, copy: Path, revision: int) -> None:
        """Note that copy holds the saved bytes the graph was opened from, what it held at revision (``HeldAnswer.opened_from``)."""
        self._answer.opened_from(copy, revision)

    def let_go(self, file: Path) -> None:
        """Note that the start handed file (``copy_for_open``) needs it no more (``HeldAnswer.let_go``)."""
        self._answer.let_go(file)

    @property
    def stands_on_saved_file(self) -> bool:
        """Whether the graph holds exactly what its saved file holds, with no worker's answer taken since
        (``HeldAnswer.stands_on_saved_file``)."""
        return self._answer.stands_on_saved_file

    def changed_by(self, files: list[Path], since: int) -> None:
        """Note that the changes counted after since came from an edit that wrote files (``HeldAnswer.changed_by``)."""
        self._answer.changed_by(files, since)
        self._noted_meanwhile(files)

    @contextmanager
    def editing_in_place(self) -> Iterator[None]:
        """Note every change the block makes to the graph as made by the files of the nodes it touched (*FilesTouched*,
        ``changed_by``), however many edits it makes, each inside this again: an edit changes the nodes it touches and
        writes them in their files, so the worker's last answer stands for the graph once the worker takes the nodes of
        those files. A block that failed changed what it changed all the same, so it is noted too. Each thread's edit is
        noted on its own: a drawing written after an edit's answer lets the graph go while it renders, and the edits
        made meanwhile, left for its block to note, had the next refresh send the worker the whole graph, which held the
        graph for 8 s on this repository (GitHub #237)."""
        thread = threading.get_ident()
        if thread in self._editing_in_place:
            yield
            return
        self._editing_in_place.add(thread)
        since, touched = self.revision, FilesTouched(self.graph)
        try:
            yield
        finally:
            self._editing_in_place.discard(thread)
            files = touched.taken()
            if files is not None and self.revision != since:
                self.changed_by(files, since)

    @contextmanager
    def rules_left_kept(self) -> Iterator[RulesLeft]:
        """Keep, in the rules left answered, what each build that runs no rule leaves not run while the block runs, as an
        after-edit check's read of its files does before its rules stage runs it (``BuildStep.RULES``)."""
        left = self._rules_left = RulesLeft()
        try:
            yield left
        finally:
            self._rules_left = None

    @contextmanager
    def watched(self, meanwhile: ChangedMeanwhile) -> Iterator[None]:
        """Note in meanwhile each build and edit of the graph while the block runs."""
        self._watching.append(meanwhile)
        try:
            yield
        finally:
            self._watching.remove(meanwhile)

    def _noted_meanwhile(self, files: list[Path] | None) -> None:
        for meanwhile in list(self._watching):
            meanwhile.note(files)

    @property
    def revision(self) -> int:
        """How many changes to what the graph holds were counted so far: the same count later says nothing changed."""
        return self._answer.revision

    @property
    def shape(self) -> int:
        """How many changes to which nodes and edges the graph holds, and where, were counted so far, a fact set on a node
        left out: the same count later says every node and edge is the one it was, so what was worked out from them by
        each node's identity still holds, as what the project's ways reach (*CodeReach*) does while the TDD overlay
        records on each operation whether a test reaches it."""
        return self._shape

    def run(self, task: BuildTask, state: SavedGraph | None = None) -> None:
        """Carry task out on the graph's scope, from state when one is given, else from what the graph holds now, in
        this process: there is one graph, in the cdd server, with no helper process (card baf9af6cecfc), and a graph
        opened by names reads only the files a node opened names. A read of the whole working copy, and a refresh that
        read a good part of the graph again, settle the heap after it (*SettledHeap*), so the edits after it are never
        held by a collection walking the graph."""
        named = self.graph.scope.named
        self._noted_meanwhile(None if named is None else list(named))
        self._run_in_process(task, state)
        if task.step is BuildStep.READ:
            self.heap_settled()
        elif task.step is BuildStep.REFRESH and self._dropped >= NODES_READ_AGAIN_WORTH_SETTLING:
            self.heap_settled_unwalked(self._dropped)

    def heap_settled(self, replaced: int | None = None) -> None:
        """Settle the heap when the graph holds enough nodes that a collection walking them would hold an edit, as after
        a build or once a saved graph is held; a smaller graph, such as a spec's, is not worth the collection a settle
        makes. After a worker's answer that replaced only a few nodes (replaced), only what was made since the last
        settle is settled, since walking the whole heap again took a one-file check over a second (card 6f44516a7acf);
        the whole heap is settled once the nodes replaced since it last was pass ``NODES_REPLACED_WORTH_SETTLING``, so
        those nodes are freed."""
        if not self.worth_settling:
            return
        if replaced is not None and self._replaced_since_settle + replaced < NODES_REPLACED_WORTH_SETTLING:
            self._replaced_since_settle += replaced
            SETTLED_HEAP.settle_new()
            return
        self._replaced_since_settle = 0
        SETTLED_HEAP.settle()

    @property
    def worth_settling(self) -> bool:
        """Whether the graph holds enough nodes that a collection walking them would hold an edit, so the heap is settled
        after it is built, and once it is let go of (``SettledHeap.settle``); a spec's graph is not worth the collection."""
        return sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values()) >= NODES_WORTH_SETTLING

    def heap_settled_unwalked(self, replaced: int) -> None:
        """Settle the heap without walking it (``SettledHeap.settle_held``) once the graph holds many new nodes: after
        they were restored from a saved graph with the collector paused, where a whole settle held the cdd server's
        interpreter for over a second (#210), or after a refresh in this process read them again, which otherwise left
        them to every full collection after it, over a million objects once the map's drawings changed on disk (card
        1fe90e0e984f). replaced, the nodes the graph held in their place, count towards the next whole settle, which
        frees them; once more were replaced than are worth keeping, the heap is settled whole here. A smaller graph is
        not settled, as ``heap_settled`` leaves it."""
        if self._replaced_since_settle >= NODES_REPLACED_WORTH_SETTLING:
            self.heap_settled()
            return
        if not self.worth_settling:
            return
        self._replaced_since_settle += replaced
        SETTLED_HEAP.settle_held()

    def _reads_a_few_files(self, task: BuildTask, state: SavedGraph | None) -> bool:
        """Whether task refreshes only a few files of what the graph holds now and runs no rules: quick enough to read
        on the thread answering a chat (``FILES_REFRESHED_IN_PROCESS``)."""
        named = self.graph.scope.named
        if task.step is not BuildStep.REFRESH or task.checks or state is not None or named is None:
            return False
        return self.reads_in_process(named)

    def reads_in_process(self, files: list[Path]) -> bool:
        """Whether a refresh of files that runs no rules reads them in this process even while a chat's call is being
        answered: they are few (``FILES_REFRESHED_IN_PROCESS``), and no practice reads its whole working copy again for
        one of them, as Stories does for its story map, which takes seconds and in the server's turn would keep it from
        answering every other chat (#165)."""
        if len(files) > FILES_REFRESHED_IN_PROCESS:
            return False
        return not any(practice.reading.reads_whole_for(files) for practice in self.graph.practices.opened.values())

    def _run_apart(self, task: BuildTask, state: SavedGraph | None) -> int | None:
        """Have the worker carry task out and the graph take its answer; how many nodes the answer replaced, none when
        it was the whole graph (*WorkerBuild* ``replaced``)."""
        # No tree still to place is placed for the worker: its answer rebuilds the trees of the practices it changes,
        # and every other tree is placed as before when a node's place in it is first read (card 6f44516a7acf).
        answer = self._answer.next_file()
        meanwhile = ChangedMeanwhile() if task.lets_reads_go else None
        with self._builds_apart_guard:
            self._builds_apart += 1
        try:
            build = WorkerBuild(self.graph, self._worker, self._worker_turn, meanwhile, self._answer)
            build.carry_out(lambda: self._order(task, state), answer)
        finally:
            self._answer.let_go(answer)
            with self._builds_apart_guard:
                self._builds_apart -= 1
            self._idle.order_ended(time.monotonic())
        # Taking the answer changed what the graph holds, counted as a change: what is kept for the graph as it was, such
        # as the checked files' text (*CheckedTexts*), is not kept for it now.
        self._answer.changed()
        self._answer.keep(answer)
        if task.checks:
            self._leave_not_run_as_worker_ran(task)
        if meanwhile is not None:
            self._changed_meanwhile_kept(meanwhile)
        self._worker_saved(build.saved_to, meanwhile)
        return build.replaced

    def _worker_saved(self, written: GraphFileWritten | None, meanwhile: ChangedMeanwhile | None) -> None:
        """Count the save the worker made of the graph it answered, written, as this server's own save: the saved file
        holds what the graph holds now (``HeldAnswer.saved_as``), its time and size are those the next save here
        compares (``SavedGraphFile.written_elsewhere``), and no save of the graph is left waiting (*PutOffSave*), so the
        server never writes the whole graph again in its interpreter, holding other chats' calls, before the file is next
        read or as the process ends (card cfed10d7d049); and the change log drops the changes the file holds, up to the
        position the worker saved at, as a save here drops them (``Graph.trim_changes_to``, card c72051e28691). A save
        while other calls changed the graph, or while files changed during an earlier build wait to be read again, holds
        less than the graph does, and is not counted."""
        if written is None or (meanwhile is not None and (meanwhile.whole or meanwhile.files)) or self._read_again_after_build:
            return
        graph = self.graph
        saved_file = graph.saved_file
        if written.path != saved_file.path:
            return
        saved_file.written_elsewhere(written)
        self._answer.saved_as(written.path, written.stamp, self.revision)
        graph.reads.saving.written()
        graph.trim_changes_to(written.log_position)

    def _leave_not_run_as_worker_ran(self, task: BuildTask) -> None:
        """Leave not yet run the rules what the worker that ran them for task left not yet run: nothing when task runs every rule not yet run, since
        it started from the whole graph, with what the rules not yet run, or from its last answer with every file read since in
        this process read again, so its change took in what a refresh here that ran no rules changed (*RulesNotRun*);
        else no node rule of a node read from the files it read, as the worker run (``PracticeRuleRun.check``). An
        answer of changes leaves the root's not yet run as held, so it is run here as the worker run it."""
        for practice in self.graph.practices.opened.values():
            practice.reading.in_graph.rule_run.run_rules_not_yet_run(task.rules_batch)

    def _changed_meanwhile_kept(self, meanwhile: ChangedMeanwhile) -> None:
        """Keep what other calls changed while a build's worker ran with the reads let go, since its answer was made
        from the graph before: the files they changed are read again (``read_again_after_build``), and after a whole
        read the graph keeps no manifest, so the next current reads the whole working copy again."""
        if meanwhile.whole:
            self.graph.manifest = None
            return
        self._read_again_after_build.extend(meanwhile.files)

    def read_again_after_build(self) -> list[Path]:
        """The files other calls changed while builds that let the graph's reads go waited on their worker, each
        once, handed over once: those builds' answers were made from the graph before the change."""
        files, self._read_again_after_build = list(dict.fromkeys(self._read_again_after_build)), []
        return files

    def _run_in_process(self, task: BuildTask, state: SavedGraph | None) -> None:
        with self.graph.files_waiting.read_here(is_heard=self.graph.files_waiting.graph is self.graph), BuildReads():
            self._build(task, state)

    def carry_out(self, order: BuildOrder) -> SavedGraph:
        """Carry order out on the graph, from the graph the order sent, as a worker process does for a graph the cdd
        server holds, and answer the graph as it is then."""
        self.hold_sent(order)
        edited = order.edited_nodes
        if edited is not None:
            edited.left_to_check(self.graph, edited.taken_into(self.graph))
        self.carry_out_held(order)
        return SavedGraph.from_graph(self.graph)

    def hold_sent(self, order: BuildOrder) -> None:
        """Hold the graph order sent, before carrying the order out on it."""
        self._take_up(order)
        order.held_in(self.graph.practices)

    def carry_out_held(self, order: BuildOrder) -> None:
        """Carry order out on what the graph holds, save it and write the checked files' nodes when the order says. The
        worker writes both, so the server never serialises the graph it built a second time."""
        self._take_up(order)
        with BuildReads():
            self._build(order.task, None)

    def _take_up(self, order: BuildOrder) -> None:
        """Have the graph build what order names: its scope, practices, patterns and manifest. It places no explorer
        tree: the graph that holds a worker's answer places each tree again from it, so a tree placed here would be work
        no one reads."""
        graph = self.graph
        graph.practices.places_trees = False
        graph.scope = order.scope
        graph.kept_in = order.kept_in
        held = graph.practices.held
        graph.practices.choose({held[key]: root for key, root in order.roots.items()})
        for key, folders in order.reads_under.items():
            held[key].reading.in_graph.reads_under = folders
        if order.patterns_project is not None:
            graph.use_patterns_of(order.patterns_project)
        graph.overlays = order.overlays
        graph.manifest = order.manifest
        graph.schema_edges.syncs = False

    def _build(self, task: BuildTask, state: SavedGraph | None) -> None:
        """Carry task out in this process, from state when one is given, else from what the graph holds now."""
        if state is not None:
            self._hold(state)
        self._warming = task.warms
        self._checking = task.checks
        try:
            self._carry_out(task)
            self._warming = False
            self._finish(task)
        except UnicodeDecodeError as undecoded:
            file = self._file_holding(undecoded.object)
            if file is None:
                raise
            raise FileNotUtf8(file, undecoded) from undecoded
        finally:
            self._warming = self._checking = False
            self._reach_let_go()

    def _file_holding(self, content: bytes) -> Path | None:
        """The file this build read whose bytes are content, which a practice could not read as UTF-8: the failure
        Python raises names no file, and each practice reads its files itself. None when no file holds them."""
        named = self.graph.scope.edited_files
        files = GraphSources(self.graph).files if named is None else named
        return next((file for file in files if long_path(file).is_file() and bytes_at(file) == content), None)

    def _reach_let_go(self) -> None:
        """Let go of the reach of the refresh just built, and have each open practice settle the places it keeps
        (``PlacesHeld.settle``) and what its reading keeps for its next read (``PracticeReading.refresh_ends``), so none
        keeps the nodes the refresh let go of once it is done: kept until the next build, the reach's nodes from before
        and the places' nodes let go of kept the 26,000 nodes a refresh of 360 files replaced, and the 380,000 edges they
        reach, about 270 MB, alive in a kept worker (card d8e1a081e014), and Clean Engineering's kept operations 11,000
        to 13,000 more (card 8ec20655334b)."""
        if self._reach is None:
            return
        self._reach = None
        for practice in self.graph.practices.opened.values():
            practice.reading.in_graph.places.settle()
            practice.reading.refresh_ends()

    def _hold(self, saved: SavedGraph) -> None:
        self.graph.practices.hold(saved)

    def _finish(self, task: BuildTask) -> None:
        """Save the graph built when task saves it, and write the checked files' nodes when it checks any. The saved
        graph.json is only a copy of what the build holds, so a save the file refuses, as Windows refuses the swap while
        another process holds the file open, or another holder keeps its lock past the wait (*JsonFileBusy*), is said in
        the log and the build kept, left to be saved before the file is read or as the process ends (*PutOffSave*), so
        the next save writes it (GitHub #194, where each refused save threw away a whole build and the next call built it
        all again; card 09397f680bfb, where nothing then marked the file as behind)."""
        self.saved_to = self._saved(task)
        if task.checked is not None:
            task.checked.write(self.graph)

    def _saved(self, task: BuildTask) -> GraphFileWritten | None:
        """Save the graph when task saves it; what the save wrote, none when task saves nothing, no folder is loaded,
        or the file refused the save. A save that wrote the file leaves no save of the graph waiting (*PutOffSave*), so
        the server does not write the whole graph again before the file is next read or as it ends (card
        c72051e28691); the build holds the graph's reads, so no change comes between the save and that."""
        if not task.saves:
            return None
        report_progress("Saving the graph")
        saving = self.graph.reads.saving
        try:
            saved = self.graph.save_json()
        except OSError as refused:
            _LOG.warning("the graph built is kept, saved nowhere until the next save: %s", refused)
            saving.add()
            return None
        if not saved.path:
            return None
        saving.written()
        return self.graph.saved_file.held

    def _root_facts_now(self) -> dict[str, NodeFacts]:
        """The facts each open practice keeps on its root, as the graph holds them now, by practice."""
        return {key: practice.reading.in_graph.root.facts for key, practice in self.graph.practices.opened.items()}

    def _order(self, task: BuildTask, state: SavedGraph | None) -> BuildOrder:
        """task as a worker carries it out: from state when one is given, else from what the graph holds now, which
        is the file of the worker's last answer while the graph has not changed since it took it, so the server writes
        no graph of its own."""
        graph = self.graph
        if state is not None:
            return BuildOrder.from_graph(graph, task, state)
        if self._answer.file is not None:
            return BuildOrder.from_graph(graph, task, self._answer.file, self._answer.saved_stamp)
        edited = self._answer.file_with_edits if task.step is BuildStep.REFRESH else None
        if edited is None or any(graph.file_texts.changed_since_kept(file) for file in edited[1]):
            # A file the edits wrote that another hand changed since, such as a story map written back by hand, no
            # longer holds the edits, so the nodes the graph holds of it are not what it says, and the worker would
            # answer no change where the graph needs one: it starts from the whole graph instead.
            if task.step is BuildStep.REFRESH:
                _LOG.warning("sending the worker the whole graph for a refresh: %s", self._answer.why_whole())
            return BuildOrder.from_graph(graph, task, SavedGraph.from_graph(graph))
        # The worker takes the nodes the graph holds of the files edits wrote, which the edits changed in place, so it
        # holds what the graph holds and answers only the changes, reading none of those files again: writing the whole
        # graph into the order held the server's turn for a minute, and reading a story map again after a story's
        # rename took the worker 16 s (card 0ac705f75cda).
        answer, files = edited
        return BuildOrder.from_graph(graph, task, answer, self._answer.saved_stamp, EditedNodes.of_paths(graph, files, self._answer.root_facts_held))

    def _carry_out(self, task: BuildTask) -> None:
        """Run step on what the graph holds, in this process. A read fills the open practices from the working copy;
        a refresh first drops the nodes read from the files in scope, reads again only the practices those files can
        change, or every practice for a file that is gone (``_read_again``), then checks the node rules again only on the nodes its change reaches (*RuleReach*),
        and a rule over a whole practice everywhere when the change reaches the facts it reads, since such a rule can
        change its finding on a node no file in scope holds. A read rebuilds each practice's tree, a refresh only the
        trees of the practices its change reached. A working copy's edges are the ones its practices read; its parsed
        objects never add schema edges of their own. A check only runs the rules on what the graph holds. A tree still to
        place is placed when a reader first reads a node's place in it (``Node.parent``), never all of them first: the
        first refresh after a start placed every practice's tree, about 2 s on this repository, though it read none of
        them (card 2f5349326f11). A step that checks nothing (checks off) reads and runs no rule; a refresh runs of what the
        rules have not yet run what rules_batch says (*RulesBatchNotYetRun*). A refresh made for an edit on a graph opened
        by names (``links_after``) reads only the practices its files name, and the practices that read after them owe
        their links (*LinksOwed*), which a link step reads again over the same files, dropping nothing."""
        step = task.step
        since = self.revision
        self.changed()
        self._reach = None
        if step is BuildStep.CHECK:
            self._check()
            return
        if step is BuildStep.RULES:
            self._rules_left_run(task.rules_left, since)
            return
        self.graph.schema_edges.syncs = False
        if step in (BuildStep.NAMES, BuildStep.READ):
            # Every practice is read again, so none owes its links any more.
            self.links_owed.dropped()
        if step is BuildStep.NAMES:
            self._read_names()
            return
        reach = None
        read = None
        files = self.graph.scope.named or []
        self._overlays_read.build_began(since, reads_files=step is not BuildStep.REFRESH or bool(files))
        if step is BuildStep.REFRESH:
            reach = self._reach = RuleReach(self.graph)
            for practice in self.graph.practices.opened.values():
                practice.reading.refresh_begins(files)
            read = self._read_again(files, self._forget(files), task.links_after)
        elif step is BuildStep.LINK:
            reach = self._reach = RuleReach(self.graph)
            read = self._owed_read_again(files)
        self._read_working_copy(reach, read, task.checks, task.rules_batch)
        if read is not None:
            self.links_owed.owe([practice.key for practice in read.owed], files)
        opened = self.graph.practices.opened.values()
        self.graph.practices.rebuild_trees(None if reach is None else [practice for practice in opened if reach.changes(practice)])
        if step in (BuildStep.REFRESH, BuildStep.LINK):
            # A refresh in this process, as an edit's save of a few files runs, changed only what those files hold.
            self.changed_by(self.graph.scope.named or [], since)

    def _read_names(self) -> None:
        """Read into each open practice the names its first read holds (``PracticeReading.read_names``), each practice
        after those it reads after, then place every tree."""
        practices = self._in_reading_order()
        for practice in practices:
            practice.reading.in_graph.offer_node_types(practice.reading.node_types)
            practice.reading.read_names()
        for practice in practices:
            practice.reading.in_graph.put_in_source_order()
        self._offer_overlay_types()
        self.graph.practices.rebuild_trees(None)

    def _forget(self, files: list[Path]) -> set[PracticeGuidance]:
        """Drop the nodes read from files in every open practice, and every edge that joins one of them, so a refresh
        reads those files again from nothing; each node kept at the other end of such an edge is noted on its practice,
        whose links from it are worked out again. Answer the practices whose reading made what was dropped: each that
        dropped a node, and each whose own edges, other than the links between files (*DocumentLinks*, which links every
        practice again), lost one."""
        opened = self.graph.practices.opened.values()
        dropped: set[int] = set()
        changed: set[PracticeGuidance] = set()
        for practice in opened:
            forgotten = practice.reading.in_graph.loading.forget_files(files)
            if forgotten:
                changed.add(practice)
            dropped |= forgotten
        self._dropped = len(dropped)
        lost: list[tuple[Node, Edge]] = []
        for practice in opened:
            # An edge from a node the refresh keeps into a node of a practice that carries edges stays, to be led to the
            # node read again under its identity (``_carried``).
            kept = practice.reading.in_graph.edge_index.drop_touching_where(dropped, lambda edge: not self._carried(practice, edge, dropped))
            if any(edge.kind != LINKS and not self._made_by_a_later_reader(practice, edge, dropped) for edge in kept):
                changed.add(practice)
            lost.extend((end, edge) for edge in kept for end in (edge.parent, edge.child) if id(end) not in dropped and end.practice is not None and not self._linked_from_its_parent(practice, edge, dropped))
        for end, edge in lost:
            holder = self.graph.practices.opened.get(end.practice.key)
            if holder is not None:
                holder.reading.in_graph.loading.lost_edge(end, edge)
        return changed

    def _carried(self, practice: PracticeGuidance, edge: Edge, dropped: set[int]) -> bool:
        """Whether edge, one of practice's, leads from a node the refresh kept to a node it dropped of a practice that
        leads such edges to the node read again under the same identity (``carries_edges``), or from a node it dropped of
        such a practice to a node it kept, of a kind the kept node's side links (``linked_from_child_kinds``); if so, the
        edge stays where it is, the dropped node's practice keeps it to lead on, and the kept node loses it only when no
        node holds that identity then."""
        parent, child = edge.parent, edge.child
        if parent.practice is None or child.practice is None or (id(parent) in dropped) == (id(child) in dropped):
            return False
        if id(child) in dropped:
            if not child.practice.reading.carries_edges:
                return False
            child.practice.reading.in_graph.loading.carry(practice, edge)
            return True
        reading = parent.practice.reading
        if not reading.carries_edges or edge.kind not in reading.linked_from_child_kinds:
            return False
        reading.in_graph.loading.carry(practice, edge, from_parent=True)
        return True

    def _linked_from_its_parent(self, practice: PracticeGuidance, edge: Edge, dropped: set[int]) -> bool:
        """Whether edge, one of practice's that the refresh dropped, leads from a node it dropped to a node it kept, of a
        kind linked from the file of the edge's parent, which the refresh reads again, so the kept child's file has
        nothing to link again: a document's links (*DocumentLinks*), which the refreshed file draws again, whatever
        practices they join, or a kind practice links between its own nodes (``linked_from_parent_kinds``). A call into
        graph.py from a refreshed file linked graph.py again, about a second for each much-used file it called, and a
        story map edited by hand linked again every step of the 108 story files it links, about 3 s (card 2f5349326f11)."""
        parent, child = edge.parent, edge.child
        if id(parent) not in dropped or id(child) in dropped:
            return False
        if edge.kind == LINKS:
            return True
        return edge.kind in practice.reading.linked_from_parent_kinds and parent.practice is practice and child.practice is practice

    def _made_by_a_later_reader(self, practice: PracticeGuidance, edge: Edge, dropped: set[int]) -> bool:
        """Whether edge, one of practice's that a refresh dropped, was made by the practice of its dropped end, which
        reads after practice: a practice links its nodes to those of the practices it reads after, which are read by
        then, as Stories links an epic to the modules its steps reach, so that practice, read again, makes it again."""
        ends = [end for end in (edge.parent, edge.child) if id(end) in dropped and end.practice is not None and end.practice is not practice]
        return bool(ends) and all(type(practice) in end.practice.reading.reads_after for end in ends)

    def _read_again(self, files: list[Path], changed: set[PracticeGuidance], links_after: bool = False) -> PracticesReadAgain:
        """The open practices a refresh of files reads again, in reading order: each whose reading made what the refresh
        dropped (changed), each that may read one of files (``PracticeReading.may_read``), and each that reads after one
        of those, whose links to it are worked out again. Every other practice keeps what it holds, since its read would
        give it again: a refresh of a story map runs none of Clean Engineering's passes over every class (Ripple-3), and
        a render of a drawio file never links all its code again (#127). A file that is gone reaches the practices that
        may read a file of its name and place, as each tells by name alone (a practice that cannot tell says it may), so
        a story test deleted since a restarted server's graph was saved reads no code again (card b9893a823107); a
        practice may have read it into the facts of a node of another file, as a module's facts name the code files in
        its folder, and such a practice reads a file of that name. A folder that is gone reaches every practice, since
        what was under it is no longer there to name. With links_after, only the practices named are read, and the
        others owe their links (``PracticesReadAgain.owed``)."""
        ordered = self._in_reading_order()
        if any(not Path(path).exists() and not Path(path).suffix for path in files):
            return PracticesReadAgain(ordered, set(ordered))
        read: list[PracticeGuidance] = []
        named: set[PracticeGuidance] = set()
        for practice in ordered:
            earlier = (self.graph.practices.loaded(kind) for kind in practice.reading.reads_after)
            if practice in changed or practice.reading.may_read(files):
                named.add(practice)
                read.append(practice)
            elif any(found in read for found in earlier if found is not None):
                read.append(practice)
        return PracticesReadAgain(read, named, links_after)

    def _owed_read_again(self, files: list[Path]) -> PracticesReadAgain:
        """The practices that owe their links (*LinksOwed*), taken from it, in reading order, each read again over files,
        which a refresh read for an edit: each begins a refresh of files, as it would have in that refresh, but none of
        their nodes is dropped, since the refresh read them."""
        owed = set(self.links_owed.taken())
        read = [practice for practice in self._in_reading_order() if practice.key in owed]
        for practice in read:
            practice.reading.refresh_begins(files)
        return PracticesReadAgain(read, set(read))

    def _in_reading_order(self) -> list[PracticeGuidance]:
        """The open practices, each after the practices it reads while it reads its own."""
        opened = self.graph.practices.opened
        ordered: list[PracticeGuidance] = []

        def place(practice: PracticeGuidance) -> None:
            if practice in ordered:
                return
            for earlier_kind in practice.reading.reads_after:
                earlier = self.graph.practices.loaded(earlier_kind)
                if earlier is not None:
                    place(earlier)
            ordered.append(practice)

        for practice in list(opened.values()):
            place(practice)
        return ordered

    def _check(self, reach: RuleReach | None = None, rules_batch: RulesBatchNotYetRun = EVERY_RULE_NOT_YET_RUN) -> None:
        """Put every open practice's nodes in source order, as a fresh build reads them, and run its graph rules: a rule
        that reports the first of two nodes then reports the same node whichever build read them. After a refresh, the
        node rules run again only on the nodes its change reached, and the checks over a whole practice only when it
        reached what they read. It runs of what the rules have not yet run what rules_batch says (*RulesBatchNotYetRun*)."""
        opened = self.graph.practices.opened.values()
        for practice in opened:
            practice.reading.in_graph.put_in_source_order()
        for practice in opened:
            practice.reading.in_graph.rule_run.check(reach, rules_batch)

    def _read_working_copy(self, reach: RuleReach | None = None, read: PracticesReadAgain | None = None, checks: bool = True, rules_batch: RulesBatchNotYetRun = EVERY_RULE_NOT_YET_RUN) -> None:
        """Read every open practice from the loaded folder, each after the practices it reads while it reads its own,
        or only those of read, as a refresh names them; link them once all are read, and the markdown files they read
        to the files those link to (*DocumentLinks*); put every practice's nodes in source order, so an overlay that
        records a fact from the first of several nodes, such as a spec's subject, records the one a fresh build and a
        refresh both hold first; add the applied overlays' nodes, and when it checks the supplements' overlays, which
        record only what their rules read; then run every practice's rules, when it checks."""
        graph = self.graph
        if graph.scope.folder is None:
            return
        practices = self._in_reading_order()
        # A supplement's overlay records only what its rules read, worked out over the whole graph, so a read that runs no
        # rule, as an edit's read of its own file, leaves it for the next read that does.
        supplements = graph.applied_patterns.supplement_overlays_of(practices) if checks else []
        overlays = [*graph.applied_patterns.graph_overlays, *supplements]
        if read is None:
            for practice in practices:
                practice.reading.read()
        else:
            read.read(reach, frozenset(fact for overlay in overlays for fact in overlay.writes_facts))
        # A practice that left edges to lead on, as one whose read does not lead them itself, leads them now, so no edge
        # keeps leading to a node the refresh dropped.
        for practice in practices:
            if practice.reading.in_graph.loading.carries:
                practice.reading.in_graph.loading.carry_edges()
        DocumentLinks(graph, practices).link()
        for practice in practices:
            practice.reading.in_graph.put_in_source_order()
        for overlay in self._overlays_read.left_to_read(overlays):
            overlay.read(graph)
        self._overlays_read.read(overlays, self.revision)
        self._offer_overlay_types()
        if checks:
            self._check(reach, rules_batch)
        elif reach is not None:
            for practice in graph.practices.opened.values():
                checks_left, nodes_left = practice.reading.in_graph.rule_run.keep_rules_not_run(reach)
                if self._rules_left is not None:
                    self._rules_left.add(practice.key, checks_left, nodes_left)
                    self._rules_left.changed(practice.key, reach.so_far(practice))

    def _rules_left_run(self, left: RulesLeft, since: int) -> None:
        """Run the rules left (*RulesLeft*) a step at a time, from the step the build before stopped at: each supplement
        overlay the read did not read, since a supplement's overlay records only what its rules read, then each
        practice's rules on what the read left not run and the nodes read from the files in scope. Before each step but
        the first of the build, a call waiting for the graph's reads stops it (``GraphReads.must_give_way``), so the call
        waits out one step, not the whole check; the reads give way, and the next build takes the steps left."""
        graph = self.graph
        practices = self._in_reading_order()
        self._reach = reach = RuleReach(graph)
        # The supplements' overlays record facts over the whole graph, which every build reading files reads again.
        self._overlays_read.build_began(since, reads_files=True)
        self._rules_stage = left
        try:
            self._rules_steps_taken(practices, reach, left)
        finally:
            self._rules_stage = None
            self._reached_kept(practices, reach, left)

    def _rules_steps_taken(self, practices: list[PracticeGuidance], reach: RuleReach, left: RulesLeft) -> None:
        """Take the steps of the rules stage left, from the step the build before stopped at, stopping before each but
        the first while a call waits for the graph's reads (``_rules_left_run``)."""
        graph = self.graph
        steps = 0
        for overlay in graph.applied_patterns.supplement_overlays_of(practices)[left.overlays_read:]:
            if steps and graph.reads.must_give_way:
                return
            overlay.read(graph)
            left.overlays_read += 1
            steps += 1
        self._offer_overlay_types()
        for practice in practices:
            if left.has_run(practice.key):
                continue
            if steps and graph.reads.must_give_way:
                return
            practice.reading.in_graph.rule_run.check(reach, left.batch_of(practice.key))
            left.ran(practice.key)
            steps += 1
        left.finished = True

    def _reached_kept(self, practices: list[PracticeGuidance], reach: RuleReach, left: RulesLeft) -> None:
        """Keep in left what a build of the rules stage changed in each practice whose rules it did not run, as the
        facts a supplement overlay records, and what that change reached, for the build that runs them: a supplement's
        overlay changes the facts a rule reads, and in one build that read the files and ran the rules the reach saw it
        (*RuleReach*). Those reached are owed until then (``PracticeRuleRun.keep_rules_not_run``)."""
        for practice in practices:
            if left.has_run(practice.key):
                continue
            left.changed(practice.key, reach.so_far(practice))
            checks_left, nodes_left = practice.reading.in_graph.rule_run.keep_rules_not_run(reach)
            left.add(practice.key, checks_left, nodes_left)

    def _offer_overlay_types(self) -> None:
        """Offer the overlay schemas' node and relationship types in the filter lists before rules run."""
        for practice in self.graph.practices.opened.values():
            overlays = list(self.graph.applied_patterns.overlays_for(practice))
            if overlays:
                practice.reading.in_graph.rule_run.offer_overlay_types(overlays)


def answers_a_chat() -> bool:
    """Whether the call being answered on this thread is a chat's, which the cdd server marks as it answers it: a build
    asked for then runs in a worker process, so the server keeps answering every other chat."""
    call = CALLS_BEING_ANSWERED.current
    return call is not None and call.request.answers_a_chat


class PracticesReadAgain:
    """The open practices a refresh reads again, in reading order (``GraphBuild._read_again``), and those among them its
    files name: each whose reading made what the refresh dropped, or that may read one of its files. The others are
    read again only because they read after one of those, to work their links to it out again; such a practice keeps
    what it holds when each practice it reads after that was read again changed nothing it reads (``_left_as_it_was``):
    a comment added to a code file read Stories, DDD and BDD again over every story, term and spec, most of a second,
    to link each again as it was (card 2f5349326f11)."""

    def __init__(self, practices: list[PracticeGuidance], named: set[PracticeGuidance], links_after: bool = False) -> None:
        self.practices = practices
        self.named = named
        # Whether only the practices named are read, those it would read for their links owing them (*LinksOwed*).
        self.links_after = links_after
        # The practices this read left owing their links.
        self.owed: list[PracticeGuidance] = []

    def read(self, reach: RuleReach | None, overlay_facts: frozenset[str]) -> None:
        """Read each practice again, but one read only for those it reads after, when none of them changed; the facts
        the graph's overlays write once every practice has read (overlay_facts) are not counted as changed. When the
        links come after, a practice read only for its links is not read, and owes them, as does every practice that
        reads after one that owes them."""
        read: list[PracticeGuidance] = []
        for practice in self.practices:
            if practice in self.named:
                practice.reading.read()
                read.append(practice)
            elif reach is None or not self._left_as_it_was(practice, reach, read, overlay_facts) or self._reads_after_owed(practice):
                self._read_or_owed(practice, read)

    def _read_or_owed(self, practice: PracticeGuidance, read: list[PracticeGuidance]) -> None:
        """Read practice again for its links, or note that it owes them when the links come after."""
        if self.links_after:
            self.owed.append(practice)
            return
        practice.reading.read()
        read.append(practice)

    def _reads_after_owed(self, practice: PracticeGuidance) -> bool:
        """Whether practice reads after a practice that owes its links, so its own links to it wait with them."""
        return any(type(owing) in practice.reading.reads_after for owing in self.owed)

    def _left_as_it_was(self, practice: PracticeGuidance, reach: RuleReach, read: list[PracticeGuidance], overlay_facts: frozenset[str]) -> bool:
        """Whether the refresh changed nothing practice reads of each practice it reads after that was read again, as
        practice declares what it reads there (``PracticeReading.reads_of_earlier``, *EarlierReads*): what practice links
        to it is then what it linked, so its read would give it again. An edge between the two practices' nodes that came
        or went, as one practice links to a node of the other that the refresh dropped and no practice carries to the node
        read again, is made by practice's read, so it reads again (card 2f5349326f11)."""
        if reach.facts_set_in(practice):
            # A reading set a fact on a node of practice, or on one whose facts a node of practice answers as its own, as
            # a DDD building block a worker holds as a plain node answers its class's: practice's read renews them.
            return False
        declared = practice.reading.reads_of_earlier
        for kind in practice.reading.reads_after:
            found = practice.reading.graph.practices.loaded(kind)
            if found not in read:
                continue
            if reach.joins_between(practice, found) or (declared.get(kind) or EarlierReads.every()).changed_by(reach.so_far(found), overlay_facts):
                return False
        return True

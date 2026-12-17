"""Heavy spec: the explorer trees the Graph and Files apps read, answered on this repository's graph, held from the save
of its graph opened by names, made first in a folder of the run's own, as the cdd server restores it after a restart, each
within a second and keeping no memory after it (card 1e8d651968d6). The main clone's own save is in an older shape that
``load_json`` drops, so the spec makes a save in the shape the code reads now (*saved_by_names_in*).

The Files app's graph view of one file (session.graph_trees, calling graph.explorer_trees with the file listed) took
16.5-19.5 s on every call, most of it working out each of about 190,000 nodes' file from the folder, then writing out
the whole tree; the Graph app's Clean Engineering tree took 6.5-8.7 s on every call. With every file of this repository
listed, as the Graph app lists them, session.graph_trees took 11-27 s (card 789435d8660d): the trees now choose the
files they read among them (``GraphReads.read_for_trees``) and answer within the same second. That call is timed whole,
as the person waits on it (card e82520a21492): *SessionExplorer* ``graph_trees`` itself runs, with every file of the
working copy, tracked or not, each from the project's top (files-graph.ts ``paths``, *WorkingCopyFiles*), making the
graph current with the first files waiting read and adding up each entry's violations (``_violation_totals``), then is
asked again until no file waits. Opening a *Session* on this repository reads and writes its .sessions folder, which
other chats work in, so the call runs on *_GraphAppCall*: the *SessionExplorer* of this repository's graph, whose
session parts stand in for a session that shows every practice with no guidance narrowing and counts every violation
the graph holds, the most the trees add up (*_SessionShowingEverything*). Each view also kept a
rule object for every node and rule it passed: 190 MB for one Clean Engineering view, 930 MB for every practice's. The
trees now answer only the level they send, from what the filter keeps below it, so each answer is the same as before."""

import os
import re
import shutil
import stat
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph
from harness.graph.memory_spec_support import ProcessMemory
from harness.graph.node_filter import Filter
from harness.graph.spec_support import saved_by_names_in
from harness.installation.context_config import CONTEXT_FOLDER
from harness.installation.data_class import data_of
from harness.process.process import RunningProcess
from space.session.files.session_explorer import SessionExplorer
from space.session.files.working_copy_files import WorkingCopyFiles
from space.session.spec_support.session_graph_holding import SessionGraphHolding
from space.session.session_paths import SessionPaths
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.validation.accepted_violations import ACCEPTED_VIOLATIONS_FILE, AcceptedViolations

_REPOSITORY = Path(__file__).resolve().parents[2]
# How long one explorer answer may take: a view a person waits on.
_ANSWER_BUDGET_SECONDS = 1.0
# How much memory one answer may leave the process holding once it is let go of, in MB: the rule objects a view made
# for every node it passed kept 190 MB for Clean Engineering's tree.
_KEPT_BUDGET_MB = 20.0
# The filters the views ask with: the Files app's graph view of one code file and of the story map, the Graph app's
# Clean Engineering tree, and its tree of every practice.
_FILTERS = {
    "one code file": {"paths": ["harness/graph/graph.py"]},
    "the story map": {"paths": [".context/story-map.md"]},
    "Clean Engineering": {"practices": ["clean_engineering"]},
    "every practice": {},
}
# The view asked first, of another code file than the views time.
_FIRST_VIEW = {"paths": ["harness/graph/node_filter.py"]}
# Files the trees never read, each from the project: a story's scenarios and a module's code, read once their node
# opens (``GraphReads.read_for_trees``; the person, 2026-12-17: "open the file when you get to the lowest node").
_READ_WHEN_OPENED = [
    "story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render_practice_graph_in_practice_explorer_story.test.md",
    "harness/graph/graph.py",
]
# The most calls of the trees, with every file listed, that read the files still waiting, ten a call
# (``FILES_OPENED_AT_ONCE``), before the spec stops asking: a few thousand files of code is a few hundred calls.
_MOST_CALLS_WHILE_FILES_WAIT = 400
# The filters whose answer is compared with the whole tree kept by the filter, as the trees were answered before.
_COMPARED = ["one code file", "Clean Engineering"]

# Each run keeps the saved graph in a folder named by its process; a run stopped before it
# removed its folder leaves it, and the next run removes it once that process has ended.
_PREFIX = "cdd-explorer-trees-budget-"
_OF_A_RUN = re.compile(re.escape(_PREFIX) + r"(\d+)-")


def _removed(folder: Path) -> None:
    """Remove a run's folder whole, a file Windows marks read-only made writable first."""
    def writable_then_removed(remove, path, _error) -> None:
        os.chmod(path, stat.S_IWRITE)
        remove(path)
    shutil.rmtree(folder, onerror=writable_then_removed)


def _folders_of_ended_runs() -> list[Path]:
    ended = []
    for folder in Path(tempfile.gettempdir()).glob(_PREFIX + "*"):
        run = _OF_A_RUN.match(folder.name)
        if run and int(run.group(1)) != os.getpid() and not RunningProcess(int(run.group(1))).alive:
            ended.append(folder)
    return ended


def _without_unread_left_out(found):
    """found with the count of entries left out taken off each entry of a node not read yet."""
    if isinstance(found, list):
        return [_without_unread_left_out(each) for each in found]
    if not isinstance(found, dict):
        return found
    return {key: _without_unread_left_out(value) for key, value in found.items() if not (key == "children_left_out" and found.get("is_unread"))}


class _SessionShowingEverything:
    """The parts of a session *SessionExplorer* reads, for a session on this repository that shows every practice the
    graph shows, narrows by no guidance choice, and counts every violation the graph holds: its graph made current as
    *SessionGraph* ``current`` makes it (``Graph.load_json`` with the files a view shows), the filter of a view as
    *SessionGraph* ``viewed`` gives it with no stage, type, format or area chosen, and the violations counted as
    *GuidanceSelection* ``violations_counted`` counts them with every rule on: through *SessionGraph*
    ``violations_held`` of each practice, which asks the disk whether each violation's file is still there and leaves
    out what a person accepted in this repository's ``.context/violations-accepted.json``, as the page's count does
    (card 8712105d8c54). That *SessionGraph* holds this repository's graph (*SessionGraphHolding*) and is made on a
    session of its parts alone, as session_graph_spec's counting examples make it, so no *Session* opens and this
    repository's .sessions is not read or written."""

    def __init__(self, graph: Graph, paths: SessionPaths) -> None:
        self._graph = graph
        self._paths = paths
        session = SimpleNamespace(work_root=_REPOSITORY, checkout=SimpleNamespace(root=_REPOSITORY), paths=SimpleNamespace(resolved=lambda path: path), accepted_violations=AcceptedViolations(_REPOSITORY / CONTEXT_FOLDER / ACCEPTED_VIOLATIONS_FILE, [_REPOSITORY]))
        self._held = SessionGraphHolding(session, SimpleNamespace(working=list(graph.practices.opened)), graph)

    def current(self, call, files: list[Path]):
        return self._graph.load_json(_REPOSITORY, call, None, files)

    def viewed(self, listed: list[str], node_filter=None):
        shown = self._graph.practices.shown
        practices = [key for key in self._graph.practices.held if key in shown]
        if not listed or not practices:
            return None
        return {"practices": practices, "paths": self._paths.named_from(self._graph.folder, listed), "types": [], "formats": []}

    @property
    def violations_counted(self) -> list:
        return [violation for practice in self._graph.practices.opened for violation in self._held.violations_held(practice)]


class _GraphAppCall(SessionExplorer):
    """The *SessionExplorer* of this repository's graph, which the Graph app's call of the trees runs through whole
    (``graph_trees``), on the session parts *_SessionShowingEverything* stands in for."""

    def __init__(self, graph: Graph, paths: SessionPaths) -> None:
        self.graph = graph
        self.paths = paths
        self.session_graph = self.guidance = _SessionShowingEverything(graph, paths)


class _TreesAnswered:
    """The repository's graph restored from its save by names, with every name its files of code give listed and its
    trees placed, as the server's warm read does (``SessionGraph._warmed``), then each view's explorer trees answered:
    how long each took, the memory it left held, and its answer."""

    def __init__(self) -> None:
        for folder in _folders_of_ended_runs():
            _removed(folder)
        self.kept = Path(SPEC_FOLDERS.made(prefix=f"{_PREFIX}{os.getpid()}-"))
        try:
            saved_by_names_in(_REPOSITORY, self.kept)
            self.graph = Graph()
            self.graph.kept_in = self.kept
            self.graph.load_json(_REPOSITORY)
            self.graph.reads.list_every_name()
            self.graph.practices.place_each_tree()
            # The first view of a node after a restart asks once of every file the graph lists whether each practice
            # reads it (*FilesNotRead* ``is_read_by``, for *FilesSinceCheck*): 1.5-2.3 s of 3.1 s profiled, 0.2 s
            # when asked again; a first read the person leaves out of a call's time (mcp-fail-loud).
            data_of(self.graph.explorer_trees(_FIRST_VIEW))
            self.seconds, self.kept_mb, self.answers = {}, {}, {}
            memory = ProcessMemory()
            for view, wanted in _FILTERS.items():
                before = memory.kept()
                started = time.perf_counter()
                self.answers[view] = data_of(self.graph.explorer_trees(wanted))
                self.seconds[view] = time.perf_counter() - started
                self.kept_mb[view] = memory.kept() - before
            self.listed = WorkingCopyFiles().work_under(_REPOSITORY)
            paths = SessionPaths(SimpleNamespace(checkout=SimpleNamespace(root=_REPOSITORY), answer=None))
            self.call = _GraphAppCall(self.graph, paths)
            # The session looks each listed file up on the disk once (``SessionPaths.listed``), at the page's first call
            # with them: 2.6 s for 9,052 files, a first read the person leaves out of a call's time (mcp-fail-loud).
            paths.named_from(self.graph.folder, paths.in_project(self.listed))
            started = time.perf_counter()
            answered = self.call.graph_trees(self.listed)
            self.seconds["every file listed"] = time.perf_counter() - started
            self.answers["every file listed"], self.waiting = data_of(answered.trees), answered.files_waiting
            self.read_for_trees = self.graph.reads.read_for_trees(paths.listed(self.listed))
            self.seconds_while_files_wait = self._waiting_files_read()
            self.violations_counted = len(self.call.session_graph.violations_counted)
        except BaseException:
            _removed(self.kept)
            raise

    def _waiting_files_read(self) -> list[float]:
        """The seconds of each call of the trees, every file listed, the Graph app makes while files wait to be read, until
        none waits, a call reads none of them, or ``_MOST_CALLS_WHILE_FILES_WAIT`` calls."""
        seconds = []
        while self.waiting and len(seconds) < _MOST_CALLS_WHILE_FILES_WAIT:
            before = len(self.waiting)
            started = time.perf_counter()
            self.waiting = self.call.graph_trees(self.listed).files_waiting
            seconds.append(time.perf_counter() - started)
            if len(self.waiting) >= before:
                break
        return seconds

    def read_by_the_trees(self, files: list[str]) -> list[str]:
        """Those of files, each from the project, that the trees' read of every file listed chose to read."""
        chosen = set(self.read_for_trees)
        return [file for file in files if _REPOSITORY / file in chosen]

    def whole_trees_kept(self, view: str) -> list[dict]:
        """The answer as the whole tree of each practice written out and then kept by the filter gives it."""
        wanted = Filter(self.graph, _FILTERS[view])
        opened, shown = self.graph.practices.opened, self.graph.practices.shown
        named = [opened[key] for key in wanted.practices if key in opened] if wanted.practices else [practice for key, practice in opened.items() if key in shown]
        kept = (practice.reading.in_graph.root.tree.serialize().kept_by(wanted) for practice in named)
        return [data_of(tree.opened()) for tree in kept if tree is not None]

    def answer_compared(self, view: str) -> list[dict]:
        """The view's answer as the whole tree kept by the filter can give it: an entry of a node whose file is not read
        yet says one entry is left out below it where that file may hold one, so a person can open it
        (``_Placed.left_out``); the whole tree, written out of the nodes the graph holds, cannot know of it."""
        return _without_unread_left_out(self.answers[view])

    def leave(self) -> None:
        _removed(self.kept)


with description("this repository's explorer trees, as the Graph and Files apps ask for them"):
    with before.all:
        self.run = _TreesAnswered()

    with after.all:
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()

    with it("should answer each view within its budget"):
        expect({view: seconds for view, seconds in self.run.seconds.items() if seconds >= _ANSWER_BUDGET_SECONDS}).to(equal({}))

    with it("should ask for the trees again while files wait to be read"):
        expect(len(self.run.seconds_while_files_wait)).not_to(equal(0))

    with it("should answer each call of every file listed within its budget while files wait to be read"):
        expect([seconds for seconds in self.run.seconds_while_files_wait if seconds >= _ANSWER_BUDGET_SECONDS]).to(equal([]))

    with it("should read every file waiting, as the Graph app asks again, until none waits"):
        expect(self.run.waiting).to(equal([]))

    with it("should leave a story's scenarios and a module's code to be read when their node opens, with every file listed"):
        expect(self.run.read_by_the_trees(_READ_WHEN_OPENED)).to(equal([]))

    with it("should count the violations this repository's graph holds, as the page's count does"):
        expect(self.run.violations_counted).not_to(equal(0))

    with it("should keep no memory after each view"):
        expect({view: mb for view, mb in self.run.kept_mb.items() if mb >= _KEPT_BUDGET_MB}).to(equal({}))

    with it("should answer as the whole tree kept by the filter does"):
        differing = [view for view in _COMPARED if self.run.answer_compared(view) != _without_unread_left_out(self.run.whole_trees_kept(view))]
        expect(differing).to(equal([]))

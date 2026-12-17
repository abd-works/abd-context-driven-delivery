"""Heavy spec: the explorer trees the Graph and Files apps read, answered on this repository's graph, held from the save
of its graph opened by names, made first in a folder of the run's own, as the cdd server restores it after a restart, each
within a second and keeping no memory after it (card 1e8d651968d6). The main clone's own save is in an older shape that
``load_json`` drops, so the spec makes a save in the shape the code reads now (*saved_by_names_in*).

The Files app's graph view of one file (session.graph_trees, calling graph.explorer_trees with the file listed) took
16.5-19.5 s on every call, most of it working out each of about 190,000 nodes' file from the folder, then writing out
the whole tree; the Graph app's Clean Engineering tree took 6.5-8.7 s on every call. With every file of this repository
listed, as the Graph app lists them, session.graph_trees took 11-27 s (card 789435d8660d): the trees now choose the
files they read among them (``GraphReads.read_for_trees``) and answer within the same second. Each view also kept a rule object
for every node and rule it passed: 190 MB for one Clean Engineering view, 930 MB for every practice's. The trees now
answer only the level they send, from what the filter keeps below it, so each answer is the same as before."""

import os
import re
import shutil
import stat
import subprocess
import tempfile
import time
from pathlib import Path

from expects import be_below, equal, expect
from mamba import after, before, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph
from harness.graph.memory_spec_support import ProcessMemory
from harness.graph.node_filter import Filter
from harness.graph.spec_support import saved_by_names_in
from harness.installation.data_class import data_of
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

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
            self.listed = self._every_file_listed()
            started = time.perf_counter()
            self.read_for_trees = self.graph.reads.read_for_trees(self.listed)
            self.graph.reads.waiting_among(self.read_for_trees)
            self.answers["every file listed"] = data_of(self.graph.explorer_trees({"paths": [path.relative_to(_REPOSITORY).as_posix() for path in self.listed]}))
            self.seconds["every file listed"] = time.perf_counter() - started
        except BaseException:
            _removed(self.kept)
            raise

    def _every_file_listed(self) -> list[Path]:
        """Every file of this repository git keeps, each absolute, as the Graph app lists them with each read of its
        trees: 9,052 on 2026-12-17, when session.graph_trees took 11-27 s with them listed (card 789435d8660d)."""
        tracked = subprocess.run(["git", "ls-files"], cwd=_REPOSITORY, capture_output=True, text=True, encoding="utf-8", check=True).stdout
        return [_REPOSITORY / line for line in tracked.splitlines() if line and (_REPOSITORY / line).is_file()]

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

    with it("should leave a story's scenarios and a module's code to be read when their node opens, with every file listed"):
        expect(self.run.read_by_the_trees(_READ_WHEN_OPENED)).to(equal([]))

    with it("should keep no memory after each view"):
        expect({view: mb for view, mb in self.run.kept_mb.items() if mb >= _KEPT_BUDGET_MB}).to(equal({}))

    with it("should answer as the whole tree kept by the filter does"):
        differing = [view for view in _COMPARED if self.run.answer_compared(view) != _without_unread_left_out(self.run.whole_trees_kept(view))]
        expect(differing).to(equal([]))

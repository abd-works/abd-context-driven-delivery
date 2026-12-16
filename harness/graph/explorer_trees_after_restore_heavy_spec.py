"""Heavy spec: the explorer trees of this repository's graph, held from the save of its graph opened by names, made first
in a folder of the run's own, as the cdd server restores it after a restart, placed in the background, beside a call reading
files, then read by graph.return_nodes (#216).

graph.return_nodes, the first read of the trees after a restore, placed every practice's tree on the call's own thread:
about 8 s of Python on this repository (9.9 s profiled), which every other call of the cdd server waited behind, so the
server named whichever call had waited longest as holding its thread past 10 s. A background read now places them, giving
way to the calls beside it (``GraphPractices.place_each_tree``), after the names the files of code give
(``GraphReads.list_every_name``), as the server's warm read does, and return_nodes finds them placed. The graph opened by
names holds a few thousand nodes, so placing them takes a few hundredths of a second now."""

import os
import re
import shutil
import stat
import statistics
import tempfile
import threading
import time
from pathlib import Path

from expects import be_above, be_below, be_none, expect
from mamba import after, before, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.thread_waits import BACKGROUND_RUNS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.spec_support import saved_by_names_in
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
# Fewer nodes than the names of this repository's hierarchy alone (about 1,800: the story map's epics and stories, the
# module cards, the UX map ...), which a graph opened by names holds at the least, from its save or read: a graph holding
# fewer was not opened. A save holds the names and the nodes of the files opened before it, never the whole working copy
# (graph.load_json).
_NAMES_OF_THE_REPOSITORY = 1_000
# How long graph.return_nodes may take once the trees are placed: it took 0.26 s, against 9.9 s (profiled) placing them
# on its own thread first.
_RETURN_NODES_BUDGET_SECONDS = 1.0
# How long one round of the call beside the placement may take, at its median: a round alone takes 5 ms, and beside the
# placement 7 ms at the median and 11 ms at the longest (2026-12-13; the placement itself took 6.2 s).
_ROUND_BUDGET_SECONDS = 0.1
# How long the call beside the placement waits between two rounds, as a chat's calls come and go.
_BETWEEN_CALLS_SECONDS = 0.1
# The files the call beside the placement looks at each round, as board.overview looks at each session's files.
_FILES_A_ROUND = 1500
# The nodes of one practice, read by no search: a filter by name opens the files naming it first (*FilesNaming*), a cost
# of its own.
_FILTER = {"practices": ["stories"]}

# Each run keeps the saved graph in a folder named by its process; a run stopped before it
# removed its folder leaves it, and the next run removes it once that process has ended.
_PREFIX = "cdd-trees-after-restore-"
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


class _TreesPlacedAfterRestore:
    """The repository's graph restored from its save by names, its trees placed on a run in the background
    while a call reads files beside it, then read by graph.return_nodes."""

    def __init__(self) -> None:
        for folder in _folders_of_ended_runs():
            _removed(folder)
        self.kept = Path(SPEC_FOLDERS.made(prefix=f"{_PREFIX}{os.getpid()}-"))
        try:
            saved_by_names_in(_REPOSITORY, self.kept)
            self.graph = Graph()
            self.graph.kept_in = self.kept
            self.dropped = self.graph.load_json(_REPOSITORY)
            self.held = sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())
            # As the server's warm read does before it places the trees (``SessionGraph._warmed``).
            self.graph.reads.list_every_name()
            # Listed before the placement starts, so the first round is taken while it runs.
            self.files = sorted((_REPOSITORY / "harness").rglob("*.py"))[:_FILES_A_ROUND]
            self.rounds = self._rounds_beside(self._placing())
            # The first call after a restart lists the files not read yet, once, as a first read does.
            self.graph.return_nodes(_FILTER)
            started = time.perf_counter()
            self.graph.return_nodes(_FILTER)
            self.return_nodes_seconds = time.perf_counter() - started
        except BaseException:
            _removed(self.kept)
            raise

    def _placing(self) -> threading.Thread:
        def placed() -> None:
            with BACKGROUND_RUNS.running("warm-graph-main, placing the explorer trees"):
                self.graph.practices.place_each_tree()

        placing = threading.Thread(target=placed, name="warm-graph-main")
        placing.start()
        return placing

    def _rounds_beside(self, placing: threading.Thread) -> list[float]:
        """The seconds each round of a call looking at files took while placing ran."""
        files = self.files
        call = ToolCall({}, _REPOSITORY, ToolRequest(tool="board.overview", answers_a_chat=True))
        rounds = []
        # At least one round: the trees of a graph opened by names place in a few hundredths of a second, often before
        # the first round begins.
        while placing.is_alive() or not rounds:
            with CALLS_BEING_ANSWERED.answering(call):
                started = time.perf_counter()
                for file in files:
                    file.stat()
                rounds.append(time.perf_counter() - started)
            # A chat's calls come and go: a call begun under a second ago goes first, so calls back to back with no
            # gap between would hold the placement back for as long as they came.
            time.sleep(_BETWEEN_CALLS_SECONDS)
        placing.join()
        return rounds

    def leave(self) -> None:
        _removed(self.kept)


with description("this repository's explorer trees placed in the background after its saved graph is restored"):
    with before.all:
        self.run = _TreesPlacedAfterRestore()

    with after.all:
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()

    with it("should hold the saved graph as saved, through the one way a graph is opened, dropping it for no reason"):
        expect(self.run.dropped).to(be_none)

    with it("should hold the names of the repository's hierarchy"):
        expect(self.run.held).to(be_above(_NAMES_OF_THE_REPOSITORY))

    with it("should let a call beside the placement answer each round within its budget, at the median"):
        expect(statistics.median(self.run.rounds)).to(be_below(_ROUND_BUDGET_SECONDS))

    with it("should answer graph.return_nodes after it within its budget, placing no tree itself"):
        expect(self.run.return_nodes_seconds).to(be_below(_RETURN_NODES_BUDGET_SECONDS))

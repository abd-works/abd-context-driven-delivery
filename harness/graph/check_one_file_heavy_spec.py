"""The check after an edit of one file, on a real-size project: this repository's own working copy, held from a copy
of the main session's saved graph (about 94,000 nodes over five practices) and refreshed in a real kept worker, as
``session.check_changed_artifact`` refreshes it (GitHub #187 and #192, card e0f2a0c3ad2f).

A check refreshes the edited file's nodes and runs the rules the change reaches. On 2026-12-11 one such check of a
Python file took about 75 s in the worker: the TDD overlay walked every test file's calls (about 22 s), Stories linked
every step again (12 s), Clean Engineering read its folder and compared every file again (12 s), and the rules over the
whole practice ran again (9 s), so validate waited minutes behind a burst of edits. On 2026-12-12 the timed check took
2.9 s (card 2f5349326f11), so the budget below is that with a margin for a loaded machine: a change that makes the check
slower again fails here, and says how long the check took. The plan's budget for one file is 300 ms, and the budget here
comes down as each pass reads less."""

import os
import re
import shutil
import stat
import tempfile
import time
from pathlib import Path

from expects import be_above, be_below, be_true, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.process.process import RunningProcess
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

_REPOSITORY = Path(__file__).resolve().parents[2]
_SAVED = _REPOSITORY / ".sessions" / "main" / "graph.json"
# The first check after the worker starts sends it the whole graph; the edit checked after it is the one timed. The
# first check also reads the checked file, so the timed check reads it as it stands in the saved graph: the main
# session's saved graph can predate a change to it, and a check that catches up a class added since, with an
# ``__init__`` and a ``document`` as json_parts.py's JsonPartsRead has, relinks every file naming either, 905 files and
# 80 s, which times how stale the saved graph is rather than a check of one file (card 0691998bc64e).
_CHECKED = "harness/graph/json_parts.py"
_WARMED_WITH = ["harness/graph/saved_graph.py", _CHECKED]
_CHECK_BUDGET_SECONDS = 4.5
# The first check after a start: the worker is sent the whole graph, reads it, and its first refresh works out what
# every test file's code calls, which no saved graph keeps. On 2026-12-12 it took 42 s against the plan's 2 s for the
# first edit after a start, so this budget only keeps it from growing while that is worked on (card 2f5349326f11).
_FIRST_CHECK_BUDGET_SECONDS = 60.0
# Fewer nodes than this repository's graph holds by far (about 94,000): a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000


# Each run keeps a copy of the saved graph, about 200 MB, in a folder named by its process: a run that was stopped before
# it removed its folder, by a timeout or a closed terminal, leaves it behind, and the next run removes it once that
# process has ended, so the disk never fills with them (card ca56845f5b59).
_PREFIX = "cdd-check-one-file-"
_OF_A_RUN = re.compile(re.escape(_PREFIX) + r"(\d+)-")


def _removed(folder: Path) -> None:
    """Remove a run's folder whole: a file Windows marks read-only is made writable and removed again, since rmtree
    alone leaves it, and with it the folder."""
    def writable_then_removed(remove, path, _error) -> None:
        os.chmod(path, stat.S_IWRITE)
        remove(path)
    shutil.rmtree(folder, onerror=writable_then_removed)


def _folders_of_ended_runs() -> list[Path]:
    """The folders earlier runs left behind whose process has ended; a run still going keeps its own."""
    ended = []
    for folder in Path(tempfile.gettempdir()).glob(_PREFIX + "*"):
        run = _OF_A_RUN.match(folder.name)
        if run and int(run.group(1)) != os.getpid() and not RunningProcess(int(run.group(1))).alive:
            ended.append(folder)
    return ended


class _CheckOfOneFile:
    """The repository's graph held from a copy of its saved graph, with one file checked after the worker has the graph,
    and how long that check took."""

    def __init__(self) -> None:
        for folder in _folders_of_ended_runs():
            _removed(folder)
        self.kept = Path(tempfile.mkdtemp(prefix=f"{_PREFIX}{os.getpid()}-"))
        self.graph = Graph()
        try:
            self._timed()
        except BaseException:
            # before.all failed, so after.all has no run to leave: leave it here, or its folder stays.
            self.leave()
            raise

    def _timed(self) -> None:
        if _SAVED.is_file():
            shutil.copyfile(_SAVED, self.kept / "graph.json")
        self.graph.kept_in = self.kept
        self.graph.reads.open_saved(_REPOSITORY)
        if self.held_nodes < _NODES_OF_THE_REPOSITORY:
            # No saved graph, or one of an older shape, which is read as none: build the working copy, so the check is
            # timed on the repository's whole graph, never on an empty one.
            self.graph.reads.current(True)
        self.held = self.held_nodes
        started = time.monotonic()
        self._checked(_WARMED_WITH, "warm.json")
        self.first_seconds = time.monotonic() - started
        started = time.monotonic()
        self.checked_file = self._checked([_CHECKED], "checked.json")
        self.seconds = time.monotonic() - started

    @property
    def held_nodes(self) -> int:
        return sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())

    def _checked(self, paths: list[str], name: str) -> Path:
        checked = self.kept / name
        self.graph.reads.refreshed([str(_REPOSITORY / path) for path in paths], checked, apart=True, joins=True)
        return checked

    def leave(self) -> None:
        try:
            self.graph.build.stop_worker()
        finally:
            _removed(self.kept)


with description("the check after an edit of one file, on this repository's graph") as self:
    with before.all:
        self.run = _CheckOfOneFile()

    with after.all:
        # A before.all that failed set no run; its own failure is the one to show, not a missing attribute here.
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()

    with it("should hold the repository's whole graph as the check starts"):
        expect(self.run.held).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should write the nodes read from the checked file"):
        expect(_CHECKED in self.run.checked_file.read_text(encoding="utf-8")).to(be_true)

    with it("should take under the budget the first check after a start has, 60 seconds"):
        expect(self.run.first_seconds).to(be_below(_FIRST_CHECK_BUDGET_SECONDS))

    with it("should take under the budget a check of one file has, 4.5 seconds"):
        expect(self.run.seconds).to(be_below(_CHECK_BUDGET_SECONDS))

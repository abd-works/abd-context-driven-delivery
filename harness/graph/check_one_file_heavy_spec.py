"""The check after an edit of one file, on a real-size project: this repository's own working copy, held from a copy
of the main session's saved graph (about 94,000 nodes over five practices) and refreshed in a real kept worker, as
``session.check_changed_artifact`` refreshes it (GitHub #187 and #192, card e0f2a0c3ad2f).

A check refreshes the edited file's nodes and runs the rules the change reaches. On 2026-12-11 one such check of a
Python file took about 75 s in the worker: the TDD overlay walked every test file's calls (about 22 s), Stories linked
every step again (12 s), Clean Engineering read its folder and compared every file again (12 s), and the rules over the
whole practice ran again (9 s), so validate waited minutes behind a burst of edits. On 2026-12-12 the timed check took
2.9 s, then 2.0 to 2.4 s, then 1.1 s, then 0.6 s (card 2f5349326f11), so the budget below is that with a margin for a loaded machine: a change
that makes the check slower again fails here, and says how long the check took. The plan's budget for one file is 300 ms, and the budget here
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
# The first check after the worker starts sends it the graph's saved file; the edit checked after it is the one timed. The
# first check also reads the checked file, so the timed check reads it as it stands in the saved graph: the main
# session's saved graph can predate a change to it, and a check that catches up a class added since, with an
# ``__init__`` and a ``document`` as json_parts.py's JsonPartsRead has, relinks every file naming either, 905 files and
# 80 s, which times how stale the saved graph is rather than a check of one file (card 0691998bc64e).
_CHECKED = "harness/graph/json_parts.py"
# The first check after a start reads two of the graph's code files, these first: those the saved graph holds as they
# are on disk (``_held_as_saved``), so it times a check with the worker's caches warm. A file changed since the main
# session's graph was saved is caught up as it is checked, and the catch-up costs what the change reaches, not what a
# warm check costs: on 2026-12-12, with saved_graph.py and json_parts.py both changed since, the first check took 12.4 s
# where two files held as saved took 3.8 s (card 2f5349326f11).
_FIRST_CHECKED_FIRST = ["harness/graph/saved_graph.py", _CHECKED]
_GRAPH_CODE = "harness/graph"
_CHECK_BUDGET_SECONDS = 1.2
# The first check after a start, once the start has warmed the graph's worker (``GraphReads.warm_worker``): the worker
# was sent the graph's saved file and read again the file each practice read that was written last, so the check reads
# with its caches warm. Cold, it took 42 s on 2026-12-12, 19.4 s once the saved graph kept what every test file's code
# calls (card 62a0e1cfa506), and 12.85 s once the worker was sent the saved file (card 2f5349326f11); warmed, it took
# 3.8 s on a copy of this repository against 2.7 s for the check after it, so this budget is a warm check's with a
# margin for a loaded machine: a first check that reads cold again fails here. It took 6.2 to 6.8 s on two files whose
# folder's other files it parsed whole for their documentation, then 4.2 s once it read that alone, and 3.8 s once the
# worker answered from what the check touched (*AnsweredGraph*).
_FIRST_CHECK_BUDGET_SECONDS = 5.0
# A story test whose stories no story map holds, held under no epic by the file alone. A check of it read every story
# file again, as a whole read, 53 s in the worker on a copy of this repository and 69-84 s in the main session's; read
# alone, its stories kept under no epic, it took 0.44 s (card 2f5349326f11). The budget leaves a margin for a loaded
# machine: a check that reads every story file again fails here.
_STORY_TEST_ALONE = "story_tests/author-story-maps/view-story-map/view_story_map_story.test.md"
_STORY_TEST_BUDGET_SECONDS = 3.0
# The warm itself runs in the background as a start restores the session's graph; on a copy of this repository it took
# 24 s in the worker. A warm that reads far more than one file for each practice fails here.
_WARM_BUDGET_SECONDS = 60.0
# What Clean Engineering's root keeps of each test file's calls, in a graph saved by this code (*TestFileCalls*).
_TEST_FILE_CALLS = "test_file_calls"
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
        if not self._keeps_test_file_calls():
            self._saved_with_test_file_calls()
        self.held = self.held_nodes
        self.first_checked = self._held_as_saved()
        started = time.monotonic()
        self.graph.reads.warm_worker()
        self.warm_seconds = time.monotonic() - started
        started = time.monotonic()
        self._checked(self.first_checked, "warm.json")
        self.first_seconds = time.monotonic() - started
        # The timed check reads the checked file as the graph then holds it, so a change since the save is caught up first.
        self._checked([_CHECKED], "caught-up.json")
        # Then other files are checked, since a check of the files the last one read, as they were, reads nothing again
        # (*RefreshedFiles*): timed straight after the catch-up, the check took 0.3 s and timed nothing.
        self._checked(self.first_checked, "between.json")
        started = time.monotonic()
        self.checked_file = self._checked([_CHECKED], "checked.json")
        self.seconds = time.monotonic() - started
        started = time.monotonic()
        self._checked([_STORY_TEST_ALONE], "story-test.json")
        self.story_test_seconds = time.monotonic() - started

    def _held_as_saved(self) -> list[str]:
        """Two of the graph's code files the saved graph holds as they are on disk, those of ``_FIRST_CHECKED_FIRST``
        first, then the others by name: what the first check after a start reads."""
        key = self.graph.manifest.file_key
        others = sorted(path.relative_to(_REPOSITORY).as_posix() for path in (_REPOSITORY / _GRAPH_CODE).glob("*.py") if not path.name.endswith("_spec.py"))
        named = [*_FIRST_CHECKED_FIRST, *(path for path in others if path not in _FIRST_CHECKED_FIRST)]
        return [path for path in named if key.keeps_as_is(_REPOSITORY / path)][:2]

    def _keeps_test_file_calls(self) -> bool:
        """Whether the graph held keeps what each test file's code calls, as a graph this code saved keeps it."""
        clean = self.graph.practices.opened.get("clean_engineering")
        return clean is not None and bool(clean.reading.in_graph.root.facts.get(_TEST_FILE_CALLS))

    def _saved_with_test_file_calls(self) -> None:
        """Save the graph again once a refresh here has worked out what each test file calls, then open it as a start
        opens it: the main session's saved graph can be one a server saved before it kept them, and a first check
        timed on it would time the walk this code no longer makes after a start."""
        self.graph.reads.refreshed([str(_REPOSITORY / path) for path in _FIRST_CHECKED_FIRST], self.kept / "prepared.json", apart=False)
        self.graph.save_json()
        self.graph = Graph()
        self.graph.kept_in = self.kept
        self.graph.reads.open_saved(_REPOSITORY)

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

    with it("should find two code files the saved graph holds as they are, for the first check"):
        expect(len(self.run.first_checked)).to(be_above(1))

    with it("should warm the graph's worker after a start under its budget, 60 seconds"):
        expect(self.run.warm_seconds).to(be_below(_WARM_BUDGET_SECONDS))

    with it("should take about a warm check's time over the first check after a start, under 5 seconds"):
        expect(self.run.first_seconds).to(be_below(_FIRST_CHECK_BUDGET_SECONDS))

    with it("should take under the budget a check of one file has, 1.2 seconds"):
        expect(self.run.seconds).to(be_below(_CHECK_BUDGET_SECONDS))

    with it("should check a story test whose stories no story map holds without reading every story file, under 3 seconds"):
        expect(self.run.story_test_seconds).to(be_below(_STORY_TEST_BUDGET_SECONDS))

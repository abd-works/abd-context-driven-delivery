"""The read of every file a check at hardening, or with the Cross-file switch on, begins on a graph opened by names
(*EveryFileRead*), run on a copy of this repository's files at HEAD with every practice, while other calls come: an edit,
the check after an edit (session.check_changed_artifact), a check of a named file (validate), the read started again,
a file it read changed by hand, and the graph let go of. Each call waits at most one step of the read and its own work;
the read took this repository about four minutes and every call beside it waited (card 23b4b00b0916), and the check after
an edit waited out the whole read until it was given way to (card 2f1875cbc1c0). every_file_read_spec holds the same
calls on a shop of a few files, the read held after its first step.

The most private memory the process takes while the read runs is recorded as the measured fact of the cdd server's
memory for one repository, against its limit of 500 MB (``ServerWatch.repository_memory``): the server reads every file
of the repository the same way, in its own process. On 2026-12-14 the server held 4,340 MB with the graphs of 6 sessions
open (.context/performance/combinations.md)."""

import os
import shutil
import threading
import time
from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

from expects import be_true, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.file_lines import extended_length_form
from harness.graph.graph import Graph
from harness.graph.graph_reads import GraphReads
from harness.graph.memory_spec_support import REPOSITORY, copy_of_repository
from harness.metrics.measure_types import MEMORY
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target
from harness.process.process_memory import own_private_megabytes
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_READ_THREAD = "every-file-read"
# Checked after an edit, as session.check_changed_artifact checks the file an edit wrote, and by name, as validate does.
_CHECKED_AFTER_EDIT = "harness/graph/every_file_read.py"
_CHECKED_BY_NAME = "space/repo/repo.py"
# The steps the read has read before the calls come, so they come while it runs and holds the graph's reads.
_STEPS_BEFORE_CALLS = 2
# What a call may take of its own beside the one step it waits for: the limit of a check of one file.
_OWN_WORK_SECONDS = 5.0
# The longest the read may take before the spec stops waiting for it: about four minutes on 2026-12-14.
_READ_ENDS_WITHIN_SECONDS = 30 * 60
_MEMORY_SAMPLED_EVERY_SECONDS = 0.05
_MEMORY = Target("harness/mcp/server-watch/repository-memory", MEMORY, 500, "one-repository-of-250-mb")


class _HighestPrivateMemory:
    """The most private memory this process takes while a block runs, in MB, as the cdd server's watch reads its own
    (``own_private_megabytes``), sampled on a thread of its own."""

    def __init__(self) -> None:
        self.highest = 0.0
        self._sampling = threading.Event()

    def __enter__(self) -> "_HighestPrivateMemory":
        self._sampling.set()
        self._sampler = threading.Thread(target=self._sampled, name="memory-sampler", daemon=True)
        self._sampler.start()
        return self

    def __exit__(self, *_exception: object) -> None:
        self._sampling.clear()
        self._sampler.join()

    def _sampled(self) -> None:
        while self._sampling.is_set():
            self.highest = max(self.highest, own_private_megabytes() or 0.0)
            time.sleep(_MEMORY_SAMPLED_EVERY_SECONDS)


class _ReadOfTheRepository:
    """A copy of this repository's files at HEAD, its graph opened by names with every practice, and the read of every
    file begun on it, each step it reads timed, while the calls of a person's work come one after another; then a second
    graph of the copy whose read is let go of while it runs."""

    def __init__(self) -> None:
        self._folder = Path(SPEC_FOLDERS.made(prefix="every-file-read-"))
        self.copy = self._folder / "repository"
        # The seconds each step of a read took, files or a batch of rules, and the files of the first step that read any.
        self.steps: list[float] = []
        self.first_files: list[Path] = []
        self.waited: dict[str, float] = {}
        self.memory = _HighestPrivateMemory()
        opened, ran = GraphReads.open_files, GraphReads.run_rules_batch_not_yet_run
        self._patches = [
            patch.object(GraphReads, "open_files", lambda reads, files: self._step(lambda: opened(reads, files), files)),
            patch.object(GraphReads, "run_rules_batch_not_yet_run", lambda reads: self._step(lambda: ran(reads), [])),
        ]
        self._graphs: list[Graph] = []
        self._started: list[object] = []
        try:
            copy_of_repository(self.copy)
            for each in self._patches:
                each.start()
                self._started.append(each)
            self._read_with_calls_beside()
            self._let_go_while_reading()
        except BaseException:
            # before.all failed, so after.all has no run to remove: remove it here, or its folder stays.
            self.removed()
            raise

    def _step(self, call: Callable[[], object], files: list[Path]) -> object:
        """call, a step of a read; timed when the read of every file takes it."""
        if threading.current_thread().name != _READ_THREAD:
            return call()
        started = time.perf_counter()
        answer = call()
        self.steps.append(time.perf_counter() - started)
        if files and not self.first_files:
            self.first_files = list(files)
        return answer

    def _opened(self, kept: str) -> Graph:
        """A graph of the copy, opened by names as the cdd server opens a session's, kept in a folder of its own."""
        graph = Graph()
        graph.kept_in = self._folder / kept
        graph.kept_in.mkdir()
        graph.load_json(self.copy)
        self._graphs.append(graph)
        return graph

    def _read_with_calls_beside(self) -> None:
        graph = self._opened("kept")
        read = graph.reads.every_file_read
        with self.memory:
            read.start()
            self._steps_read(read, _STEPS_BEFORE_CALLS)
            self._called_beside(graph)
            self.ran_through_the_calls = read.is_running
            read.wait(_READ_ENDS_WITHIN_SECONDS)
        self.ended = not read.is_running and read.said == ""
        self.changed_since = graph.reads.whole_check.files_changed_since(graph.practices.held["clean_engineering"])
        graph.reads.let_go()

    def _steps_read(self, read: object, count: int) -> None:
        """Wait until the read has read count steps more, or ended."""
        until, before = time.monotonic() + _READ_ENDS_WITHIN_SECONDS, len(self.steps)
        while len(self.steps) < before + count and read.is_running and time.monotonic() < until:
            time.sleep(0.01)

    def _called_beside(self, graph: Graph) -> None:
        """The calls of a person's work, one after another, while the read runs, each timed."""
        reads = graph.reads
        self._timed("edit", lambda: self._edited(reads))
        self._timed("check after an edit", lambda: reads.refreshed([_CHECKED_AFTER_EDIT], self._folder / "edited.json", joins=True))
        self._timed("check of a named file", lambda: self._checked_by_name(reads))
        reads.every_file_read.start()
        self.reads_running = [thread.name for thread in threading.enumerate() if thread.name == _READ_THREAD]
        # A code file Clean Engineering read, where a comment is a change a person makes: the first file the read read
        # may be a document, such as the project's config, which a comment would make unreadable.
        first_code = next(Path(file) for file in self.first_files if Path(file).suffix == ".py")
        self.changed = first_code.resolve().relative_to(self.copy.resolve()).as_posix()
        (self.copy / self.changed).write_bytes((self.copy / self.changed).read_bytes() + b"\n# changed by hand\n")

    def _edited(self, reads: GraphReads) -> None:
        # Every node edit is made in this block (``persisted``, ``NodeBatch``), once no other call reads the graph.
        with reads.unchanging(["clean_engineering"]):
            pass

    def _checked_by_name(self, reads: GraphReads) -> None:
        with CALLS_BEING_ANSWERED.answering(ToolCall({}, self.copy, ToolRequest(tool="validate.validate", answers_a_chat=True))):
            reads.refreshed([_CHECKED_BY_NAME], self._folder / "checked.json", practices=["clean_engineering"])

    def _timed(self, call: str, made: Callable[[], object]) -> None:
        started = time.perf_counter()
        made()
        self.waited[call] = time.perf_counter() - started

    def gave_way_to(self, call: str) -> bool:
        """Whether call came while the read ran and waited at most its longest step and its own work."""
        return self.ran_through_the_calls and self.waited[call] <= max(self.steps) + _OWN_WORK_SECONDS

    def _let_go_while_reading(self) -> None:
        """A second graph of the copy, let go of once its read of every file has read a step."""
        graph = self._opened("let-go")
        read = graph.reads.every_file_read
        read.start()
        self._steps_read(read, 1)
        at_let_go = len(self.steps)
        graph.reads.let_go()
        read.wait(max(self.steps) + _OWN_WORK_SECONDS)
        self.steps_after_let_go = len(self.steps) - at_let_go
        self.let_go_running, self.said_once_let_go = read.is_running, read.said

    def memory_met(self) -> bool:
        """Whether the most private memory the read took keeps to the limit for one repository, recorded as the measured
        fact on the commit checked out; one figure for each commit is kept, so a second run on a commit is only judged."""
        try:
            Measurements(REPOSITORY).record(_MEMORY, self.memory.highest)
        except FactAlreadyRecorded:
            pass
        return _MEMORY.met_by(self.memory.highest)

    def removed(self) -> None:
        for graph in self._graphs:
            graph.reads.let_go()
            graph.reads.every_file_read.wait(_READ_ENDS_WITHIN_SECONDS)
        for each in self._started:
            each.stop()
        self._started = []
        shutil.rmtree(extended_length_form(str(self._folder.resolve()), 0) if os.name == "nt" else self._folder, ignore_errors=True)


with description("the read of every file in the background"):
    with context("with the files of this repository"):
        with before.all:
            self.read = _ReadOfTheRepository()

        with after.all:
            # A before.all that failed set no read; its own failure is the one to show, not a missing attribute here.
            read = getattr(self, "read", None)
            if read is not None:
                read.removed()

        with context("with an edit waiting for the reads of the graph"):
            with it("should give way to it before its next step"):
                expect(self.read.gave_way_to("edit")).to(be_true)

        with context("with the check after an edit waiting for the reads of the graph"):
            with it("should give way to it before its next step"):
                expect(self.read.gave_way_to("check after an edit")).to(be_true)

        with context("with a check of a named file waiting for the reads of the graph"):
            with it("should give way to it before its next step"):
                expect(self.read.gave_way_to("check of a named file")).to(be_true)

        with context("that is started again while it runs"):
            with it("should leave one read running"):
                expect(self.read.reads_running).to(equal([_READ_THREAD]))

        with context("with a file it read changed while it runs"):
            with it("should find the file changed since once it ends"):
                expect(self.read.changed_since).to(contain(self.read.changed))

        with context("that has ended"):
            with it("should keep the memory of the process within its target, recorded as a measured fact"):
                expect((self.read.ended, self.read.memory_met())).to(equal((True, True)))

        with context("that is let go of while it runs"):
            with it("should stop before its next step"):
                expect((self.read.let_go_running, self.read.steps_after_let_go <= 1)).to(equal((False, True)))

            with it("should say nothing failed"):
                expect(self.read.said_once_let_go).to(equal(""))

"""A graph build, and where it runs: in this process, or in a worker process while a chat's call is being answered."""

from collections.abc import Callable, Iterator
from pathlib import Path

import errno
import os
import shutil
import threading
import time
from contextlib import contextmanager
from unittest.mock import PropertyMock, patch

from mamba import after, before, context, describe, it
from expects import be_false, be_true, contain, equal, expect

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph, NodeTree
from harness.graph.graph_build import ANSWER_GONE_EXIT, FILES_REFRESHED_IN_PROCESS, NO_SPACE_EXIT, AnswerGone, BuildOrder, BuildOrderNotWritten, BuildStep, BuildTask, ChangedMeanwhile, GraphBuildFailed, HeldAnswer, WorkerAnswerNotWritten, WorkerBuild
from harness.graph.saved_graph import GraphChanges, SavedGraph, SavedPractice, file_stamp
from harness.graph.graph_reads import GraphReads
from harness.graph.load_scope import LoadScope
from harness.graph.settled_heap import SETTLED_HEAP
from harness.installation.json_file import JsonFileBusy
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _where_built(graph: Graph) -> list[str]:
    """Each place a build of graph ran, in order, with the work of each place stood in for, so the spec reads where a
    build would run without starting a worker process or reading files."""
    places: list[str] = []
    graph.build._run_apart = lambda task, state: places.append("worker")
    graph.build._run_in_process = lambda task, state: places.append("in process")
    return places


def _checking_while_read(graph: Graph, checks: bool) -> list[bool]:
    """Whether graph's build says it runs the rules, asked while a refresh that runs them as checks says reads its files,
    and once it is done; the read is stood in for, so no file is read."""
    said: list[bool] = []
    with patch.object(graph.build, "_carry_out", lambda step, checks, rules_batch: said.append(graph.build.checking)):
        graph.build._build(BuildTask(BuildStep.REFRESH, checks=checks), None)
    return [*said, graph.build.checking]


# Card 4cf85933af2c: a body changed by hand measured every file of its module, though no rule was to read the measures.
with describe("a graph build asked, while it reads, whether it then runs the rules"):
    with it("should say so of a refresh that runs them, and no longer once it is done"):
        expect(_checking_while_read(Graph(), checks=True)).to(equal([True, False]))

    with it("should say it does not of a refresh that runs none"):
        expect(_checking_while_read(Graph(), checks=False)).to(equal([False, False]))


# Defect #113: a caller that did not say its call answers a chat built the whole working copy on the cdd server's own
# thread, holding the interpreter for minutes, so every other chat's call timed out. The build now finds out for itself.
with describe("a graph build that does not ask for a worker process"):
    with before.each:
        self.graph = Graph()
        self.places = _where_built(self.graph)
        self.task = BuildTask(BuildStep.READ, apart=False)

    with context("with no call being answered on its thread"):
        with it("runs in this process"):
            self.graph.build.run(self.task)
            expect(self.places).to(equal(["in process"]))

    with context("while a chat's call is being answered on its thread"):
        with it("runs in a worker process, so the server keeps answering every other chat"):
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(self.task)
            expect(self.places).to(equal(["worker"]))

    # A save that writes a story's lines refreshes two or three files, and a worker took the whole graph to read them
    # and handed it back, which took longer than the edit. Reading a few files holds the interpreter for milliseconds.
    with context("that refreshes a few files with no rules to run, while a chat's call is being answered"):
        with it("runs in this process"):
            self.graph.scope = LoadScope.of_paths(Path.cwd(), ["a.md", "b.md"])
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(BuildTask(BuildStep.REFRESH, checks=False))
            expect(self.places).to(equal(["in process"]))

    # Card b1069f11a6e8: the files other calls changed while a validate's worker built were read again on the server's
    # thread, two code files linking every call over the code index while every other chat waited.
    with context("that reads again a few files other calls changed while its worker built, while a chat's call is being answered"):
        with it("runs in a worker process"):
            self.graph.scope = LoadScope.of_paths(Path.cwd(), ["a.py", "b.py"])
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(BuildTask(BuildStep.REFRESH).reading_again())
            expect(self.places).to(equal(["worker"]))

    with context("that reads again a few files other calls changed meanwhile, for a call made in process that answers no chat"):
        with it("runs in this process"):
            self.graph.scope = LoadScope.of_paths(Path.cwd(), ["a.py", "b.py"])
            self.graph.build.run(BuildTask(BuildStep.REFRESH).reading_again())
            expect(self.places).to(equal(["in process"]))

    with context("that refreshes more files than a call can read in a moment, while a chat's call is being answered"):
        with it("runs in a worker process"):
            self.graph.scope = LoadScope.of_paths(Path.cwd(), [f"{index}.md" for index in range(FILES_REFRESHED_IN_PROCESS + 1)])
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(BuildTask(BuildStep.REFRESH, checks=False))
            expect(self.places).to(equal(["worker"]))

    # Debug 2026-12-08 (#165): an edit read its story map again after an outside change, two files, in the server's
    # turn, and Stories read its whole working copy for them, holding the interpreter for over 60 seconds.
    with context("that refreshes a few files a practice reads with its whole working copy, while a chat's call is being answered"):
        with it("runs in a worker process"):
            self.graph.scope = LoadScope.of_paths(Path.cwd(), ["story-map.md"])
            self.graph.practices.named("stories").reading.reads_whole_for = lambda files: True
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(BuildTask(BuildStep.REFRESH, checks=False))
            expect(self.places).to(equal(["worker"]))

    with context("that refreshes a few files and runs the rules on them, while a chat's call is being answered"):
        with it("runs in a worker process, since the rules can run over the whole graph"):
            self.graph.scope = LoadScope.of_paths(Path.cwd(), ["a.md"])
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
                self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.places).to(equal(["worker"]))

    with context("while a call made in process, which answers no chat, is being answered"):
        with it("runs in this process"):
            with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=False))):
                self.graph.build.run(self.task)
            expect(self.places).to(equal(["in process"]))



class _RecordingOverlay:
    """A supplement's overlay that notes each graph it reads, and writes no fact on the practices' nodes."""

    writes_facts: frozenset[str] = frozenset()

    def __init__(self) -> None:
        self.reads = 0

    def read(self, graph: Graph) -> None:
        self.reads += 1


# Issue #165: an edit that read its story map again after an outside change ran the TDD supplement's overlay over the
# whole graph, which records what the rules read, for a refresh that runs no rule, holding the server for seconds.
with describe("a refresh of a few files that runs no rules"):
    with before.each:
        self.graph = Graph()
        self.graph.scope = LoadScope.of_paths(Path.cwd(), ["a.md"])
        self.overlay = _RecordingOverlay()
        self.graph.applied_patterns.supplement_overlays_of = lambda practices: [self.overlay]

    with it("reads no supplement's overlay, since only the rules read what it records"):
        self.graph.build.run(BuildTask(BuildStep.REFRESH, checks=False))
        expect(self.overlay.reads).to(equal(0))

    with context("that runs the rules"):
        with it("reads each supplement's overlay"):
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(1))


# Card 0a45fcb26c4c: each batch of the rules a catch-up runs is a refresh of no file in the graph's worker, and it read
# every overlay over the whole graph again, the TDD supplement's and the CDD architecture pattern's, about 0.1 s of a
# batch whose rules took 0.05 s, though nothing they read had changed.
with describe("a refresh of no file that runs the rules, as a batch of the rules not yet run is"):
    with before.each:
        self.graph = Graph()
        self.graph.scope = LoadScope(Path.cwd()).refreshing([])
        self.overlay = _RecordingOverlay()
        self.graph.applied_patterns.supplement_overlays_of = lambda practices: [self.overlay]
        self.graph.build.run(BuildTask(BuildStep.REFRESH))

    with context("with nothing changed in the graph since its overlays last read it"):
        with it("reads no overlay again, since each would record what it recorded"):
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(1))

    with context("with the graph changed since its overlays last read it"):
        with it("reads each overlay again"):
            self.graph.build.changed()
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(2))

    with context("with a file named since"):
        with it("reads each overlay again"):
            self.graph.scope = LoadScope(Path.cwd()).refreshing(["a.md"])
            self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(self.overlay.reads).to(equal(2))

    with context("after a refresh that ran no rules, which reads no supplement's overlay"):
        with it("reads the supplements' overlays"):
            fresh = Graph()
            fresh.scope = LoadScope(Path.cwd()).refreshing([])
            overlay = _RecordingOverlay()
            fresh.applied_patterns.supplement_overlays_of = lambda practices: [overlay]
            fresh.build.run(BuildTask(BuildStep.REFRESH, checks=False))
            fresh.build.run(BuildTask(BuildStep.REFRESH))
            expect(overlay.reads).to(equal(1))


class _EndedWorker:
    """A kept worker that has ended, so an answer stands only while its file is on disk."""
    is_alive = False
    generation = 0


# Debug 2026-12-08: a refresh from a chat held the cdd server's interpreter for over 60 seconds. Every story map save
# changes the graph in place, which made the worker's last answer stale, so the next refresh wrote the whole graph into
# its order and took the worker's whole graph back, both in the server's turn, instead of the few changes it made.
with describe("the file of the last answer a worker gave a graph"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.answer = HeldAnswer(_EndedWorker(), lambda: {})
        self.file = self.folder / "answer-1.json"
        self.file.write_text("{}", encoding="utf-8")
        self.answer.keep(self.file)

    with context("that the graph changed in place since, as an edit writing a file changes it"):
        with before.each:
            since = self.answer.revision
            self.answer.changed()
            self.answer.changed()
            self.answer.changed_by([self.folder / "story-map.md"], since)

        with it("stands for the graph no longer"):
            expect(self.answer.file).to(equal(None))

        with it("stands for the graph once the files the edit wrote are read again"):
            expect(self.answer.file_with_edits).to(equal((self.file, [self.folder / "story-map.md"])))

    with context("that the graph changed in a way no file it wrote accounts for"):
        with it("does not stand for the graph even with the files edits wrote read again"):
            since = self.answer.revision
            self.answer.changed()
            self.answer.changed_by([self.folder / "story-map.md"], since)
            self.answer.changed()
            expect(self.answer.file_with_edits).to(equal(None))

    # Reported 2026-12-10 from chat 95015c6b: every node edit and canvas render failed with GraphBuildFailed, the
    # worker's FileNotFoundError writing answer-17.json, because the graph's answers folder in the temp folder had
    # been removed from outside while the cdd server kept running.
    with context("whose folder was removed from outside, as a temp folder clean-up removes it"):
        with it("gives a next file the worker can write"):
            first = self.answer.next_file()
            shutil.rmtree(first.parent)
            second = self.answer.next_file()
            second.write_text("{}", encoding="utf-8")
            expect(second.read_text(encoding="utf-8")).to(equal("{}"))


class _LiveWorker:
    """A kept worker that is running, so an answer it holds stands without its file on disk, as a refresh's does."""
    is_alive = True
    generation = 0


class _AnsweringWorker(_LiveWorker):
    """A kept worker that carries out each order at once with the exit code it is given."""

    def __init__(self, exit_code: int) -> None:
        self._exit_code = exit_code

    def run(self, files: list[str]) -> int:
        return self._exit_code


def _answered_another(answer: HeldAnswer, exit_code: int) -> None:
    """Have answer's kept worker carry out another build's order, with exit_code, whose answer the graph does not
    take: as a build that let the graph's reads go waits for them before it takes its worker's answer."""
    graph = Graph()
    build = WorkerBuild(graph, _AnsweringWorker(exit_code), threading.Lock(), None, answer)
    build._take_answer = lambda answer_file: None
    folder = Path(SPEC_FOLDERS.made())
    try:
        build.carry_out(lambda: BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH), SavedGraph.from_graph(graph)), folder / "answer-2.json")
    except GraphBuildFailed:
        pass
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def _answer_on_disk(folder: Path, name: str) -> Path:
    """An answer a worker wrote in folder, named name."""
    path = folder / name
    path.write_text("{}", encoding="utf-8")
    return path


class _ReplacedUntilCleared(list):
    """The answers a graph replaced, where another build takes its answers once the removal has gone through them and
    before the list is cleared, as a build that let the reads go takes its answers on its own thread meanwhile."""

    def __init__(self, replaced: list[Path], meanwhile: Callable[[], None]) -> None:
        super().__init__(replaced)
        self._meanwhile = meanwhile

    def __iter__(self) -> Iterator[Path]:
        yield from super().__iter__()
        self._meanwhile()


# Card 1e2693a5c20b: validate failed with FileNotFoundError on answer-11.json. A worker carried out an order from it,
# and while it built, a build that had let the reads go took its own answer and removed the answer it replaced, the one
# the worker was reading.
with describe("an answer on disk that the graph replaces with a newer one"):
    with before.each:
        self.answer = HeldAnswer(_LiveWorker(), lambda: {})
        self.folder = Path(SPEC_FOLDERS.made())
        self.replaced = _answer_on_disk(self.folder, "answer-1.json")
        self.answer.keep(self.replaced)
        self.answer.keep(_answer_on_disk(self.folder, "answer-2.json"))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("stays on disk while a worker carrying out an order from it may still read it"):
        expect(self.replaced.is_file()).to(equal(True))

    with context("once another build takes the worker's turn, so no worker reads it any more"):
        with it("is removed"):
            _answered_another(self.answer, 0)
            expect(self.replaced.is_file()).to(equal(False))

    # Card 4db3b4efe744: the removal went through the list, another build replaced answers, then the list was cleared,
    # so those answers were never removed.
    with context("that another build replaces answers after, once the removal has gone through the list"):
        with before.each:
            held = self.folder / "answer-2.json"
            later = [_answer_on_disk(self.folder, "answer-3.json"), _answer_on_disk(self.folder, "answer-4.json"), held]
            self.answer._replaced = _ReplacedUntilCleared(self.answer._replaced, lambda: [self.answer.keep(answer) for answer in later])
            self.answer.drop_replaced()

        with it("has the next build remove them, all but the answer the graph holds again"):
            self.answer.drop_replaced()
            expect(sorted(answer.name for answer in self.folder.iterdir())).to(equal(["answer-2.json"]))


class _WritingWorker(_LiveWorker):
    """A kept worker that carries out each order at once, writing the graph it built, an empty one, as its answer."""

    def run(self, files: list[str]) -> int:
        Path(files[1]).write_text(SavedGraph.from_graph(Graph()).text, encoding="utf-8")
        return 0


# Card e16432afb63d: a cdd server kept each graph's last answer on disk, 121 to 244 MB each, after it had read it, and
# a restart left them behind, 840 MB on a disk that was nearly full.
with describe("a worker's answer the graph has taken"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.answer = self.folder / "answer-1.json"
        self.held = HeldAnswer(_LiveWorker(), lambda: {})
        graph = Graph()
        build = WorkerBuild(graph, _WritingWorker(), threading.Lock(), None, self.held)
        build.carry_out(lambda: BuildOrder.from_graph(graph, BuildTask(BuildStep.READ), SavedGraph.from_graph(graph)), self.answer)
        self.held.keep(self.answer)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("is removed from disk, so the space it took is free again"):
        expect(list(self.folder.iterdir())).to(equal([]))

    with it("still stands for the graph while the kept worker holds it in memory"):
        expect(self.held.file).to(equal(self.answer))


def _answered(held: HeldAnswer, answer: Path) -> None:
    """Have a build carry out an order with answer as its worker's answer, let it go and the graph keep it, as a build
    run apart from the server does (``GraphBuild._run_apart``)."""
    graph = Graph()
    build = WorkerBuild(graph, _WritingWorker(), threading.Lock(), None, held)
    try:
        build.carry_out(lambda: BuildOrder.from_graph(graph, BuildTask(BuildStep.READ), SavedGraph.from_graph(graph)), answer)
    finally:
        held.let_go(answer)
    held.keep(answer)


# Card 788945c3c553: every run of ux_render_heavy_spec left a cdd-graph-answers folder in its temporary folder. The
# folder was kept for the graph's life and removed only as the graph went, which a cdd server stopped from outside never
# runs.
with describe("the answers folder of a graph"):
    with before.each:
        self.held = HeldAnswer(_LiveWorker(), lambda: {})
        self.answer = self.held.next_file()

    with after.each:
        shutil.rmtree(self.answer.parent, ignore_errors=True)

    with context("once the graph has taken a worker's answer, with no other build waiting on a file of it"):
        with before.each:
            _answered(self.held, self.answer)

        with it("is removed"):
            expect(self.answer.parent.exists()).to(be_false)

        with it("is made again for the next build's answer"):
            following = self.held.next_file()
            following.write_text("{}", encoding="utf-8")
            expect(following.read_text(encoding="utf-8")).to(equal("{}"))

    with context("while another build waits on a file of it for its worker's answer"):
        with it("stays, so that build's worker can write its answer there"):
            waiting = self.held.next_file()
            _answered(self.held, self.answer)
            expect(waiting.parent.is_dir()).to(be_true)

    with context("holding the copy a start opened the graph from, which the answer replaced"):
        with before.each:
            self.copy = self.held.copy_for_open()
            self.copy.write_text("{}", encoding="utf-8")
            self.held.opened_from(self.copy, self.held.revision)
            _answered(self.held, self.answer)

        with it("stays while the copy may still be read by a worker"):
            expect(self.copy.is_file()).to(be_true)

        with it("is removed once the next build has removed the copy"):
            _answered(self.held, self.held.next_file())
            expect(self.answer.parent.exists()).to(be_false)

    with context("whose copy a start let go of, the graph not being opened from it"):
        with it("is removed"):
            copy = self.held.copy_for_open()
            copy.write_text("{}", encoding="utf-8")
            self.held.let_go(self.answer)
            self.held.let_go(copy)
            expect(copy.parent.exists()).to(be_false)


class _OrderRefused:
    """An order the disk refuses to write for lack of space."""

    def written_at(self, file: str | Path) -> Path:
        raise OSError(errno.ENOSPC, "No space left on device", str(file))


class _CountedWorker(_AnsweringWorker):
    """A kept worker that counts the orders it carries out."""

    def __init__(self) -> None:
        super().__init__(0)
        self.runs = 0

    def run(self, files: list[str]) -> int:
        self.runs += 1
        return super().run(files)


# Card 239bd14224e3: a worker's order write failed with 'OSError: [Errno 28] No space left on device'.
with describe("a worker's order the disk refuses to write for lack of space"):
    with before.each:
        self.worker = _CountedWorker()
        self.turn = threading.Lock()
        self.folder = Path(SPEC_FOLDERS.made())
        build = WorkerBuild(Graph(), self.worker, self.turn, None, HeldAnswer(self.worker, lambda: {}))
        try:
            build.carry_out(_OrderRefused, self.folder / "answer-1.json")
            self.failure = None
        except Exception as failure:
            self.failure = failure

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("fails as an order not written, so its build is known to have changed nothing"):
        expect(type(self.failure)).to(equal(BuildOrderNotWritten))

    with it("names the lack of space as the disk did"):
        expect(self.failure.errno).to(equal(errno.ENOSPC))

    with it("names the order file it could not write"):
        expect(Path(self.failure.filename).name).to(equal("order.json"))

    with it("runs no worker"):
        expect(self.worker.runs).to(equal(0))

    with it("lets the worker's turn go, so the next build takes it"):
        expect(self.turn.locked()).to(equal(False))


# Card 7e9689727958: a worker that ran out of space writing its answer exited with 1, which raised GraphBuildFailed,
# marked the graph stale and ended the put-off reads' thread.
with describe("a worker that could not write its answer for lack of space"):
    with before.each:
        self.turn = threading.Lock()
        self.folder = Path(SPEC_FOLDERS.made())
        self.answer = self.folder / "answer-1.json"
        self.answer.write_text("half an answer", encoding="utf-8")
        graph = Graph()
        build = WorkerBuild(graph, _AnsweringWorker(NO_SPACE_EXIT), self.turn, None, HeldAnswer(_LiveWorker(), lambda: {}))
        try:
            build.carry_out(lambda: BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH), SavedGraph.from_graph(graph)), self.answer)
            self.failure = None
        except Exception as failure:
            self.failure = failure

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("fails as an answer not written, so its build is known to have changed nothing"):
        expect(type(self.failure)).to(equal(WorkerAnswerNotWritten))

    with it("names the lack of space, so the reads in the background wait for space and try again"):
        expect(self.failure.errno).to(equal(errno.ENOSPC))

    with it("names the answer the worker could not write"):
        expect(self.failure.filename).to(equal(str(self.answer)))

    with it("removes what the worker wrote of its answer, so the space it took is free again"):
        expect(self.answer.is_file()).to(equal(False))

    with it("lets the worker's turn go, so the next build takes it"):
        expect(self.turn.locked()).to(equal(False))

    with context("whose exit is any other failure"):

        with it("fails as the worker's build failed, as before"):
            graph = Graph()
            build = WorkerBuild(graph, _AnsweringWorker(1), threading.Lock(), None, HeldAnswer(_LiveWorker(), lambda: {}))
            failure = None
            try:
                build.carry_out(lambda: BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH), SavedGraph.from_graph(graph)), self.answer)
            except Exception as failed:
                failure = failed
            expect(type(failure)).to(equal(GraphBuildFailed))


with describe("a worker's order that starts from an answer on disk"):
    with before.each:
        graph = Graph()
        self.folder = Path(SPEC_FOLDERS.made())
        self.state_file = self.folder / "answer-1.json"
        self.state_file.write_text(SavedGraph.from_graph(graph).text, encoding="utf-8")
        self.order = BuildOrder.from_text(BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH), self.state_file).text)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("whose answer is removed after the worker read it to build"):
        with it("still answers what its build changed"):
            built = self.order.state
            self.state_file.unlink()
            expect(self.order.changes(built).practices).to(equal({}))


def _saved_file_in(folder: Path, text: str = "{}") -> Path:
    """A graph's saved file in folder, holding text."""
    saved = folder / "graph.json"
    saved.write_text(text, encoding="utf-8")
    return saved


# Card 2f5349326f11: the first check after a start wrote the whole graph the server had just opened from its saved
# file into the worker's order, 2.8 s of the server's turn on this repository, and the worker read it back, when the
# saved file on disk held exactly that graph.
with describe("the graph's saved file, holding what the graph holds"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.answer = HeldAnswer(_LiveWorker(), lambda: {})
        self.saved = _saved_file_in(self.folder)
        self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
        self.link = self.answer.file

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.link.parent, ignore_errors=True)

    with it("stands for the graph, so a worker's order names it instead of holding the graph written in"):
        expect(os.path.samefile(self.answer.file, self.saved)).to(be_true)

    with it("stands by a link to it in the graph's own answers folder, which no other server saves again"):
        expect(self.answer.file.parent).not_to(equal(self.folder))

    with it("names the file's time and size, so a worker reads it only as it was saved"):
        expect(self.answer.saved_stamp).to(equal(file_stamp(self.saved)))

    # #225: the server a restart replaced saved the shared file again as it ended, and the graph standing on that file
    # had no file left to name, so its next refresh wrote the whole graph on the server's thread.
    with context("swapped for a new file by another cdd server saving the same session's graph"):
        with before.each:
            staged = self.folder / "graph.json.staged"
            staged.write_text('{"version": 0}', encoding="utf-8")
            os.replace(staged, self.saved)

        with it("still stands for the graph, by its link that keeps the bytes the graph was saved as"):
            expect(self.answer.file).to(equal(self.link))

        with it("leaves the graph's link holding what the graph was saved as"):
            expect(self.link.read_text(encoding="utf-8")).to(equal("{}"))

    with context("in a folder the graph's answers folder cannot link to, as on another drive"):
        with it("stands for the graph itself, while it holds what it was saved as"):
            with patch("os.link", side_effect=OSError(errno.EXDEV, "Not the same device")):
                self.answer.changed()
                self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
            expect(self.answer.file).to(equal(self.saved))

    with context("saved again, as the graph is after an edit"):
        with before.each:
            self.answer.changed()
            _saved_file_in(self.folder, '{"version": 0}')
            self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)

        with it("removes the link to the save before at once, so no older save's bytes stay on disk"):
            expect(self.link.is_file()).to(be_false)

        with it("stands for the graph by a new link to the file as saved again"):
            expect(os.path.samefile(self.answer.file, self.saved)).to(be_true)

    with context("that the graph changed in place since, as an edit writing a file changes it"):
        with before.each:
            since = self.answer.revision
            self.answer.changed()
            self.answer.changed_by([self.folder / "story-map.md"], since)

        with it("stands for the graph no longer"):
            expect(self.answer.file).to(equal(None))

        with it("stands for the graph once the files the edit wrote are read again"):
            expect(self.answer.file_with_edits).to(equal((self.link, [self.folder / "story-map.md"])))

    with context("written again since by another hand, as another cdd server saving the same session's graph writes it"):
        with it("stands for the graph no longer"):
            _saved_file_in(self.folder, '{"version": 0}')
            expect(self.answer.file).to(equal(None))

    with context("that a worker's answer replaced, once another build takes the worker's turn"):
        with before.each:
            self.answer.keep(_answer_on_disk(self.folder, "answer-1.json"))
            self.answer.keep(_answer_on_disk(self.folder, "answer-2.json"))
            _answered_another(self.answer, 0)

        with it("stays on disk, since the graph's own saved file is never one of the worker's answers to remove"):
            expect(self.saved.is_file()).to(equal(True))

        with it("has its link removed, as one of the graph's own files"):
            expect(self.link.is_file()).to(be_false)

    with context("whose order a worker found gone"):
        with it("stands for the graph no longer"):
            self.answer.answer_gone()
            expect([self.answer.file, self.answer.saved_stamp]).to(equal([None, None]))


# #217: right after a restart, the server it replaced saved the shared file again as it stopped, so the graph had no
# file left to name, and its first build wrote the whole graph into the worker's order in the server's interpreter.
with describe("a copy of the saved file's bytes a restarted server opened the graph from"):
    with before.each:
        self.answer = HeldAnswer(_LiveWorker(), lambda: {})
        self.copy = self.answer.copy_for_open()
        self.copy.write_text("{}", encoding="utf-8")
        self.answer.opened_from(self.copy, self.answer.revision)

    with after.each:
        shutil.rmtree(self.copy.parent, ignore_errors=True)

    with it("stands for the graph, so a worker's order names it instead of holding the graph written in"):
        expect(self.answer.file).to(equal(self.copy))

    with it("names the copy's time and size, so a worker reads it only as it was copied"):
        expect(self.answer.saved_stamp).to(equal(file_stamp(self.copy)))

    with context("that a worker's answer replaced, once another build takes the worker's turn"):
        with it("is removed, as one of the graph's own files"):
            self.answer.keep(_answer_on_disk(self.copy.parent, "answer-9.json"))
            _answered_another(self.answer, 0)
            expect(self.copy.is_file()).to(be_false)


with describe("the graph's saved file, saved while a worker's answer stands for the graph"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.answer = HeldAnswer(_LiveWorker(), lambda: {})
        self.answered = self.folder / "answer-1.json"
        self.answer.worker_gave(self.answered)
        self.answer.keep(self.answered)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("leaves the answer standing, which the kept worker holds in memory and reads no file for"):
        saved = _saved_file_in(self.folder)
        self.answer.saved_as(saved, file_stamp(saved), self.answer.revision)
        expect([self.answer.file, self.answer.saved_stamp]).to(equal([self.answered, None]))

    with context("with edits since that the next refresh reads again"):
        with it("leaves the answer and the edits standing"):
            since = self.answer.revision
            self.answer.changed()
            self.answer.changed_by([self.folder / "story-map.md"], since)
            saved = _saved_file_in(self.folder)
            self.answer.saved_as(saved, file_stamp(saved), self.answer.revision)
            expect(self.answer.file_with_edits).to(equal((self.answered, [self.folder / "story-map.md"])))

    with context("that no longer stands for the graph"):
        with it("has the saved file stand for it instead"):
            self.answer.changed()
            saved = _saved_file_in(self.folder)
            self.answer.saved_as(saved, file_stamp(saved), self.answer.revision)
            standing = self.answer.file
            stands_on_saved = os.path.samefile(standing, saved)
            shutil.rmtree(standing.parent, ignore_errors=True)
            expect(stands_on_saved).to(be_true)


with describe("the graph's saved file, saved at a count of changes the graph has gone past since"):
    with it("does not stand for the graph"):
        folder = Path(SPEC_FOLDERS.made())
        try:
            answer = HeldAnswer(_LiveWorker(), lambda: {})
            saved = _saved_file_in(folder)
            before_change = answer.revision
            answer.changed()
            answer.saved_as(saved, file_stamp(saved), before_change)
            expect(answer.file).to(equal(None))
        finally:
            shutil.rmtree(folder, ignore_errors=True)


def _practice_saved(name: str) -> SavedPractice:
    return SavedPractice.from_fields(name, "", {}, [], [], [])


with describe("a worker's order that starts from the graph's saved file"):
    with before.each:
        self.graph = Graph()
        self.folder = Path(SPEC_FOLDERS.made())
        held = sorted(self.graph.practices.held)
        # The file keeps a practice the graph does not hold, as a save keeps the practices on disk another load read.
        self.saved = self.folder / "graph.json"
        self.saved.write_text(SavedGraph([], {name: _practice_saved(name) for name in [*held, "retired"]}).text, encoding="utf-8")
        self.held = held
        self.order = BuildOrder.from_text(BuildOrder.from_graph(self.graph, BuildTask(BuildStep.REFRESH), self.saved, file_stamp(self.saved)).text)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("holds only the practices the graph holds, so the worker answers what its refresh changed"):
        expect(sorted(self.order.state.practices)).to(equal(self.held))

    with context("written again since the order was made"):
        with it("is gone, so the server sends the order again with the graph written in"):
            self.saved.write_text(SavedGraph([], {name: _practice_saved(name) for name in self.held}).text + "\n", encoding="utf-8")
            try:
                self.order.state
                gone = False
            except AnswerGone:
                gone = True
            expect(gone).to(be_true)


# Card 2fc3793687e8: graph.refresh failed with FileNotFoundError on answer-2.json while a story.move_before ran beside
# it. A build that let the reads go had its worker answer, then waited for the reads; the call holding them gave the
# worker its own order naming answer-2.json, a refresh's answer the worker held alone and no longer held.
with describe("the answer a kept worker holds alone, as it holds a refresh's, with no file on disk"):
    with before.each:
        self.answer = HeldAnswer(_LiveWorker(), lambda: {})
        self.folder = Path(SPEC_FOLDERS.made())
        self.file = self.folder / "answer-1.json"
        self.answer.worker_gave(self.file)
        self.answer.keep(self.file)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("stands for the graph while the worker holds it"):
        expect(self.answer.file).to(equal(self.file))

    with context("that the worker has since carried out another build's order, whose answer the graph has not taken"):
        with it("stands for the graph no longer, so the next order starts from the graph itself"):
            _answered_another(self.answer, 0)
            expect(self.answer.file).to(equal(None))

    with context("that the worker failed an order on since, which leaves it holding no graph"):
        with it("stands for the graph no longer"):
            _answered_another(self.answer, 1)
            expect(self.answer.file).to(equal(None))


# Reported 2026-12-02 from pml-web: a render's graph build failed with "the graph build's worker process exited with
# 4294967295:" and nothing after it. A repin had stopped the cdd server, which ended the worker from outside.
with describe("a graph build whose worker process did not finish"):
    with context("that was ended from outside, as a stop of the cdd server ends it"):
        with it("says so and that the call can run again, rather than showing a bare exit code"):
            from harness.graph.graph_build import GraphBuildFailed

            failed = GraphBuildFailed(4294967295, "")
            expect([str(failed).startswith("the graph build's worker process was ended before it finished"), "run the call again" in str(failed)]).to(equal([True, True]))

        with it("reads a signal's negative exit code the same way"):
            from harness.graph.graph_build import GraphBuildFailed

            expect(str(GraphBuildFailed(-9, "")).startswith("the graph build's worker process was ended before it finished")).to(equal(True))

    with context("that failed with an error of its own"):
        with it("shows the exit code and the worker's error"):
            from harness.graph.graph_build import GraphBuildFailed

            expect(str(GraphBuildFailed(1, "KeyError: 'Story'"))).to(equal("the graph build's worker process exited with 1:\nKeyError: 'Story'"))


def _practices_read(graph: Graph) -> list[str]:
    """The key of each practice whose read of the working copy a build runs, in order, with each read itself stood in
    for, so the spec reads which practices a refresh reads again without parsing or linking anything."""
    read: list[str] = []
    for practice in graph.practices.held.values():
        practice.reading.read = lambda key=practice.key: read.append(key)
    return read


@contextmanager
def _reading_adds_a_node(graph: Graph, key: str, read: list[str], node_type: str = "Module"):
    """While the block runs, the read of the practice called key, stood in for as ``_practices_read`` stands it in,
    holds a node it did not hold, as a read that changed what the practice holds does; the node goes once it ends."""
    practice = graph.practices.held[key]
    stood_in = practice.reading.read
    added = []

    def adding() -> None:
        stood_in()
        added.append(practice.reading.in_graph.add_file(node_type, f"src/added-{len(read)}", "added"))

    practice.reading.read = adding
    try:
        yield
    finally:
        practice.reading.read = stood_in
        practice.reading.in_graph.drop(added)


@contextmanager
def _class_read_again(graph: Graph, read: list[str], file: str, name: str):
    """While the block runs, Clean Engineering holds a class of file, which its read, stood in for as
    ``_practices_read`` stands it in, reads again under the same identity, as a comment added to the file leaves it; and
    Stories holds an example. Yields both; both go once it ends."""
    clean = graph.practices.held["clean_engineering"]
    stories = graph.practices.held["stories"].reading.in_graph
    stood_in = clean.reading.read

    def reading_again() -> None:
        stood_in()
        clean.reading.in_graph.add_file("OoadClass", file, name)

    cart = clean.reading.in_graph.add_file("OoadClass", file, name)
    example = stories.add_file("Example", "tests/cart.examples.ts", "fullCart")
    clean.reading.read = reading_again
    try:
        yield cart, example
    finally:
        clean.reading.read = stood_in
        clean.reading.in_graph.drop([node for node in clean.reading.in_graph.nodes() if node.source.file == file])
        stories.drop([example])


# Defect #127: in pml-web, a render that wrote one drawio file refreshed the session's graph, and the refresh ran every
# practice's read again. Clean Engineering reads nothing from a drawio, yet its read linked every call and statement of
# the whole working copy's code again, for over three minutes in a worker while validate calls waited on the graph.
with describe("a refresh of the files an action wrote, on a graph that holds the whole working copy"):
    with before.all:
        from pathlib import Path

        from harness.graph.load_scope import LoadScope

        self.folder = Path(SPEC_FOLDERS.made(prefix="refresh-reads-")).resolve()
        (self.folder / ".context").mkdir()
        (self.folder / ".context" / "bounded-context-map.drawio").write_text('<mxfile><diagram name="Contexts"/></mxfile>\n', encoding="utf-8")
        (self.folder / ".context" / "story-map.md").write_text("# Story Map\n", encoding="utf-8")
        (self.folder / ".context" / "story-map.drawio").write_text('<mxfile><diagram name="Story Map"/></mxfile>\n', encoding="utf-8")
        (self.folder / "src").mkdir()
        (self.folder / "src" / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
        (self.folder / "notes.txt").write_text("nothing a practice reads\n", encoding="utf-8")
        self.graph = Graph()
        self.graph.reads.open(self.folder)
        # As a load, or the saved graph held, leaves it: standing on the whole working copy.
        self.graph.scope = LoadScope(self.folder)
        self.read = _practices_read(self.graph)
        # The first refresh loads each practice's rules and schema; each example then times only its own refresh.
        self.graph.reads.refresh([str(self.folder / "notes.txt")], apart=False)

    with before.each:
        self.read.clear()

    with context("that names a drawio diagram, as a render writes one"):
        # Issue #140: a bounded-context map's drawing is no story map and no UX board, and DDD reads a drawing beside
        # its map only when asked for it, once written since, so no practice reads it again.
        with it("reads again no practice that does not read that diagram, never Clean Engineering's code"):
            self.graph.reads.refresh([str(self.folder / ".context" / "bounded-context-map.drawio")], apart=False)
            expect(self.read).to(equal([]))

    with context("that names a story map drawn as a drawio diagram, as a render writes one"):
        with it("reads again Stories, which reads it, and those that read after it, never Clean Engineering's code"):
            with _reading_adds_a_node(self.graph, "stories", self.read, "Epic"):
                self.graph.reads.refresh([str(self.folder / ".context" / "story-map.drawio")], apart=False)
            expect(self.read).to(equal(["stories", "ux"]))

    with context("that names a story map in a .context, as a render of the map reads it first"):
        # Issue #140: DDD reads no story map, so a refresh of one no longer reads DDD's documents again.
        with it("reads again the practices that read the map and those that read after them, never Clean Engineering's code or DDD's documents"):
            with _reading_adds_a_node(self.graph, "stories", self.read, "Epic"):
                self.graph.reads.refresh([str(self.folder / ".context" / "story-map.md")], apart=False)
            expect(self.read).to(equal(["stories", "ux"]))

    # Issue #165: Stories links each epic to the modules its steps reach, an edge Clean Engineering's module holds, so a
    # refresh of the map dropped it and read all of Clean Engineering's code again, though Stories makes the edge again.
    with context("that names a story map whose epic a Clean Engineering module is used by"):
        with it("reads again the practices that read the map and those that read after them, never Clean Engineering's code"):
            stories = self.graph.practices.held["stories"].reading.in_graph
            clean = self.graph.practices.held["clean_engineering"].reading.in_graph
            epic = stories.add_file("Epic", ".context/story-map.md", "Shop")
            module = clean.add_file("Module", "src", "src")
            self.graph.edges.relate("usedBy", module, epic)
            self.graph.reads.refresh([str(self.folder / ".context" / "story-map.md")], apart=False)
            expect(self.read).to(equal(["stories", "ux"]))

    # Card 2f5349326f11: a practice read again only because it reads after one that was is read to link to it again, so
    # when that one holds what it held, as after a comment added to a code file, the read would give it again.
    with context("that names a code file"):
        with context("whose read leaves Clean Engineering holding what it held"):
            with it("reads again Clean Engineering alone: no other practice may read production code, and those that read after it read nothing it changed"):
                self.graph.reads.refresh([str(self.folder / "src" / "cart.py")], apart=False)
                expect(sorted(self.read)).to(equal(["clean_engineering"]))

        # Card 2f5349326f11: graph_worker_heavy_spec found Stories left as it was while the refresh dropped the edges its
        # examples make from the class read again, so the class lost what demonstrates it.
        with context("whose read leaves Clean Engineering holding what it held, but drops an edge it holds to a node of Stories"):
            with it("reads Stories again, which makes that edge"):
                with _class_read_again(self.graph, self.read, "src/cart.py", "Cart") as (cart, example):
                    self.graph.edges.relate("shownOn", cart, example)
                    self.graph.reads.refresh([str(self.folder / "src" / "cart.py")], apart=False)
                expect(self.read).to(contain("stories"))

        with context("whose read leaves Clean Engineering holding what it held, and an example demonstrates the class read again"):
            with before.all:
                self.read.clear()
                with _class_read_again(self.graph, self.read, "src/cart.py", "Cart") as (cart, example):
                    self.graph.edges.group("demonstrates", cart, example)
                    self.graph.edges.relate("demonstratedThrough", cart, example)
                    self.graph.reads.refresh([str(self.folder / "src" / "cart.py")], apart=False)
                    clean = self.graph.practices.held["clean_engineering"].reading.in_graph
                    self.now = clean.node(cart.node_id)
                    self.led = sorted((edge.kind, edge.child.node_id) for edge in clean.edge_index.leaving(self.now) if edge.child is example)
                    self.example = example
                    self.read_then = list(self.read)

            with it("leads the edges the example makes from the class read again under the same identity"):
                expect(self.led).to(equal([("demonstratedThrough", self.example.node_id), ("demonstrates", self.example.node_id)]))

            with it("reads Stories no more, since it would make those edges again"):
                expect(self.read_then).to(equal(["clean_engineering"]))

        with context("whose read changes what Clean Engineering holds"):
            with it("reads again Clean Engineering and every practice that reads after it"):
                (self.folder / "src" / "till.py").write_text("class Till:\n    pass\n", encoding="utf-8")
                with _reading_adds_a_node(self.graph, "clean_engineering", self.read):
                    self.graph.reads.refresh([str(self.folder / "src" / "till.py")], apart=False)
                expect(sorted(self.read)).to(equal(["bdd", "clean_engineering", "ddd", "stories", "ux"]))

    with context("that names a file that is gone"):
        with it("reads every practice that may have read it again, and every practice after one whose read changed, as a module's facts name its files"):
            with _reading_adds_a_node(self.graph, "clean_engineering", self.read):
                self.graph.reads.refresh([str(self.folder / "src" / "basket.py")], apart=False)
            expect(sorted(self.read)).to(equal(["bdd", "clean_engineering", "ddd", "stories", "ux"]))

    with context("that names a file no practice reads"):
        with it("reads no practice again"):
            self.graph.reads.refresh([str(self.folder / "notes.txt")], apart=False)
            expect(self.read).to(equal([]))


class _HeldWorker:
    """A kept worker that carries out each order once it is let go, saying when it starts; each run answers 0."""

    def __init__(self) -> None:
        self.started = threading.Event()
        self.let_go = threading.Event()
        self.runs = 0

    def run(self, files: list[str]) -> int:
        self.runs += 1
        self.started.set()
        self.let_go.wait(10)
        return 0


class _ReadsTaken:
    """Whether another thread could take the graph's reads, asked while a build's worker runs."""

    def __init__(self, graph: Graph) -> None:
        self.taken = threading.Event()
        threading.Thread(target=self._taken, args=(graph,), daemon=True).start()

    def _taken(self, graph: Graph) -> None:
        ends = time.monotonic() + 2
        while not graph.reads.changing.take_if_free():
            if time.monotonic() > ends:
                return
            time.sleep(0.005)
        if True:
            self.taken.set()
            graph.build.changed_by([Path("shop/till.py")], graph.build.revision)
            graph.reads.changing.release()


class _AnsweringChanges(_HeldWorker):
    """A kept worker that answers at once that its step changed nothing, as changes, written where the order says."""

    def run(self, files: list[str]) -> int:
        Path(files[2]).write_text('{"practices": {}}', encoding="utf-8")
        return 0


def _reads_free_while_decoded(graph: Graph) -> bool:
    """Whether another call could take graph's reads while a build that lets them go decodes its worker's answer, the
    decoding held until that call took them or gave up."""
    free: list[bool] = []
    decode = GraphChanges.from_text

    def held_back(text: str) -> GraphChanges:
        free.append(_ReadsTaken(graph).taken.wait(0.05))
        return decode(text)

    with patch.object(GraphChanges, "from_text", held_back):
        _carried_out(graph, WorkerBuild(graph, _AnsweringChanges(), graph.build._worker_turn, ChangedMeanwhile())).join(10)
    return free == [True]


def _worker_build(graph: Graph, worker: _HeldWorker, lets_reads_go: bool) -> WorkerBuild:
    """A build of graph carried out by worker, whose answer is taken as nothing, noting what other calls change
    meanwhile when it lets the reads go (``meanwhile``)."""
    build = WorkerBuild(graph, worker, graph.build._worker_turn, ChangedMeanwhile() if lets_reads_go else None)
    build._take_answer = lambda answer: None
    return build


def _carried_out(graph: Graph, build: WorkerBuild) -> threading.Thread:
    def carried() -> None:
        changing = graph.reads.changing
        changing.take()
        changing.take()
        try:
            build.carry_out(lambda: BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH), SavedGraph.from_graph(graph)), Path(SPEC_FOLDERS.made()) / "answer.json")
        finally:
            changing.release()
            changing.release()
    thread = threading.Thread(target=carried, daemon=True)
    thread.start()
    return thread


# Card efe516485ccf: each after-edit check of a code file held the graph's reads through its worker's whole build, so a
# graph.refresh of ux.json waited over ten minutes behind a robot's run of edits.
with describe("a worker build of a graph"):
    with before.each:
        self.graph = Graph()
        self.worker = _HeldWorker()

    with context("that lets the graph's reads go while its worker runs"):
        with before.each:
            self.thread = _carried_out(self.graph, _worker_build(self.graph, self.worker, True))
            self.worker.started.wait(10)
            self.reads = _ReadsTaken(self.graph)
            self.taken_while_running = self.reads.taken.wait(2)
            self.worker.let_go.set()
            self.thread.join(10)

        with it("lets another call take the reads while the worker runs"):
            expect(self.taken_while_running).to(equal(True))

        with it("ends once the worker answers"):
            expect(self.thread.is_alive()).to(equal(False))

    # GitHub #237: as the worker was filled after a restart, the server took the reads back before it decoded the worker's
    # answer, giving way to every other call as it did, and a check of five files waited over 40 s for the graph.
    with context("whose worker has answered, while the answer is decoded"):
        with it("lets another call take the reads, since decoding it reads nothing of the graph"):
            expect(_reads_free_while_decoded(self.graph)).to(be_true)

    with context("that keeps the graph's reads while its worker runs"):
        with before.each:
            self.thread = _carried_out(self.graph, _worker_build(self.graph, self.worker, False))
            self.worker.started.wait(10)
            self.reads = _ReadsTaken(self.graph)
            self.taken_while_running = self.reads.taken.wait(0.05)
            self.worker.let_go.set()
            self.thread.join(10)

        with it("lets no other call take the reads while the worker runs"):
            expect(self.taken_while_running).to(equal(False))

    with context("whose graph another call changes while the worker runs with the reads let go"):
        with before.each:
            self.build = _worker_build(self.graph, self.worker, True)
            self.thread = _carried_out(self.graph, self.build)
            self.worker.started.wait(10)
            _ReadsTaken(self.graph).taken.wait(2)
            self.worker.let_go.set()
            self.thread.join(10)

        with it("notes the files the other call changed"):
            expect(self.build._meanwhile.files).to(equal([Path("shop/till.py")]))

    with context("started while another build's worker runs with the reads let go"):
        with before.each:
            first = _carried_out(self.graph, _worker_build(self.graph, self.worker, True))
            self.worker.started.wait(10)
            self.second_worker = _HeldWorker()
            self.second_worker.let_go.set()
            second = _carried_out(self.graph, _worker_build(self.graph, self.second_worker, False))
            self.ran_beside = self.second_worker.started.wait(0.05)
            self.worker.let_go.set()
            first.join(10)
            second.join(10)

        with it("waits for the worker until the first build's worker answers"):
            expect(self.ran_beside).to(equal(False))

        with it("then has the worker carry out its order"):
            expect(self.second_worker.runs).to(equal(1))

    # Card 71a2fc920b2c: a check that let the reads go while its worker ran held them while it waited for another
    # check's worker, so a chat's node edit waited behind every queued check's whole worker run.
    with context("that lets the graph's reads go, started while another build's worker runs"):
        with before.each:
            first = _carried_out(self.graph, _worker_build(self.graph, self.worker, True))
            self.worker.started.wait(10)
            self.second_worker = _HeldWorker()
            self.second_worker.let_go.set()
            second = _carried_out(self.graph, _worker_build(self.graph, self.second_worker, True))
            self.reads = _ReadsTaken(self.graph)
            self.taken_while_waiting = self.reads.taken.wait(2)
            self.ran_beside = self.second_worker.started.is_set()
            self.worker.let_go.set()
            first.join(10)
            second.join(10)

        with it("lets another call take the reads while it waits for the worker"):
            expect(self.taken_while_waiting).to(equal(True))

        with it("waits for the worker until the first build's worker answers"):
            expect(self.ran_beside).to(equal(False))

        with it("then has the worker carry out its order"):
            expect(self.second_worker.runs).to(equal(1))


class _WorkerFindingItsAnswerGone(_LiveWorker):
    """A kept worker that finds the answer its first order starts from gone, and carries out every later order, keeping
    whether each order held its graph written in."""

    def __init__(self) -> None:
        self.orders_held_state: list[bool] = []

    def run(self, files: list[str]) -> int:
        order = BuildOrder.from_text(Path(files[0]).read_text(encoding="utf-8"))
        self.orders_held_state.append(not order.state_file)
        return ANSWER_GONE_EXIT if len(self.orders_held_state) == 1 else 0


# GitHub #192: an order named an answer as the state it started from after the answer's folder had been removed, and
# validate failed with GraphBuildFailed.
with describe("a worker's build whose order starts from an answer removed before the worker read it"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        graph = Graph()
        held = HeldAnswer(_LiveWorker(), lambda: {})
        removed = self.folder / "answers" / "answer-11.json"
        held.worker_gave(removed)
        held.keep(removed)
        self.worker = _WorkerFindingItsAnswerGone()
        build = WorkerBuild(graph, self.worker, threading.Lock(), None, held)
        build._take_answer = lambda answer_file: None
        state = lambda: BuildOrder.from_graph(graph, BuildTask(BuildStep.REFRESH), held.file or SavedGraph.from_graph(graph))
        build.carry_out(state, self.folder / "answer-12.json")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should send the order again with the graph it holds written in"):
        expect(self.worker.orders_held_state).to(equal([False, True]))


class _SavesRefused:
    """A graph whose saved file refuses its first save with refusal, as Windows refuses the swap of graph.json while
    another process holds it open, or as another holder keeps its lock past the wait (*JsonFileBusy*), and takes every
    save after it; counting the tries."""

    def __init__(self, graph: Graph, refusal: OSError) -> None:
        self.tries = 0
        self._refusal = refusal
        graph.save_json = self._refused

    def _refused(self):
        self.tries += 1
        if self.tries == 1:
            raise self._refusal


def _build_failure(graph: Graph) -> OSError | None:
    """What a build of graph that saves the graph it built fails with; none when it fails for nothing."""
    try:
        graph.build._run_in_process(BuildTask(BuildStep.READ, saves=True), None)
    except OSError as failure:
        return failure
    return None


def _saved_again(graph: Graph) -> None:
    """Save graph as it is written before its file is read, it holding the whole working copy as read."""
    with patch.object(GraphReads, "holds_whole_read", new_callable=PropertyMock, return_value=True):
        graph.reads.saving.wait_until_saved()


# GitHub #194: a warm build's worker built a session's whole graph, then failed in save_json with WinError 5 on the swap
# of graph.json, so the build was thrown away and the next call that needed the graph built it all again. Card
# 09397f680bfb: kept, the build was saved nowhere until another change came, since nothing marked graph.json as behind.
with describe("a graph build that saves the graph it built"):
    with before.each:
        self.graph = Graph()
        self.graph.build._carry_out = lambda step, checks=True, rules_batch=None: None

    with context("whose save the file refuses, as Windows refuses a swap while another process holds graph.json"):
        with before.each:
            self.saves = _SavesRefused(self.graph, PermissionError(13, "Access is denied", "graph.json"))
            self.failure = _build_failure(self.graph)

        with it("should try the save"):
            expect(self.saves.tries).to(equal(1))

        with it("should keep the graph it built, the save being only a copy of it, and fail for nothing"):
            expect(self.failure).to(equal(None))

        with it("should leave the graph to be saved before its file is read, or as the process ends"):
            expect(self.graph.reads.saving.is_waiting).to(equal(True))

        with it("should write the graph at the next save, once the file lets it"):
            _saved_again(self.graph)
            expect(self.saves.tries).to(equal(2))

    with context("whose save waits past its turn on graph.json's lock, another holder keeping it"):
        with before.each:
            self.saves = _SavesRefused(self.graph, JsonFileBusy(Path("graph.json"), 0, 30.0))
            self.failure = _build_failure(self.graph)

        with it("should keep the graph it built, and fail for nothing"):
            expect(self.failure).to(equal(None))

        with it("should leave the graph to be saved before its file is read, or as the process ends"):
            expect(self.graph.reads.saving.is_waiting).to(equal(True))

        with it("should write the graph at the next save, once the lock is let go"):
            _saved_again(self.graph)
            expect(self.saves.tries).to(equal(2))


_CART = "export class Cart {\n  total() { return 1; }\n}\n"
_CART_GROWN = "export class Cart {\n  total() { return 1; }\n  count() { return 2; }\n}\n"


def _loaded(root: Path) -> Graph:
    """A graph of root's code read by Clean Engineering and DDD, in this process."""
    graph = Graph()
    graph.load_files(str(root), ["clean_engineering", "ddd"], ["src"])
    return graph


def _answered_while_decoded(graph: Graph, checked: Path) -> list[str]:
    """The calls on graph, each made on another thread, answered while a build that lets its reads go decodes its worker's
    answer, the decoding held back until they are: an edit of its class, a refresh of its file, and the check of it."""
    file = str(Path(graph.scope.folder) / "src" / "cart.ts")
    reads, decode = graph.reads, GraphChanges.from_text
    answered: list[str] = []

    def edited() -> None:
        with reads.unchanging(["clean_engineering"]):
            graph.practices.held["clean_engineering"].reading.in_graph.nodes("OoadClass")[0].set_fact("description", "Holds the books.")

    def called() -> None:
        for name, call in (("edit", edited), ("refresh", lambda: reads.refresh([file], apart=False, checks=False)), ("check", lambda: reads.refreshed([file], checked, joins=True))):
            call()
            answered.append(name)

    def held_back(text: str) -> GraphChanges:
        calls = threading.Thread(target=called, daemon=True)
        calls.start()
        calls.join(2)
        while_decoded.extend(answered)
        return decode(text)

    while_decoded: list[str] = []
    with patch.object(GraphChanges, "from_text", held_back):
        _carried_out(graph, WorkerBuild(graph, _AnsweringChanges(), graph.build._worker_turn, ChangedMeanwhile())).join(10)
    return while_decoded


# GitHub #237: each of these waited for the graph until the answer that fills the worker after a restart was decoded.
with describe("the calls on a graph whose worker's answer is being decoded"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = _loaded(self.root)

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("are answered, an edit, a refresh and a check alike"):
        expect(_answered_while_decoded(self.graph, self.root / "checked.json")).to(equal(["edit", "refresh", "check"]))


# Card 6f44516a7acf: a one-file check placed every practice's explorer tree still to place before its worker ran, then
# rebuilt the tree of the practice the answer changed again as it took the answer: about 4 s of placing Stories, BDD and
# Clean Engineering, then 2.6 s of Clean Engineering again, on this repository. Card 2f5349326f11: placing the changed
# practice's tree as the answer was taken still held the server's turn 1.7 s after a start, for a tree no one had read.
with describe("a build carried out apart, on a graph whose explorer trees are still to place"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = _loaded(self.root)
        before_change = SavedGraph.from_graph(self.graph)
        (self.root / "src" / "cart.ts").write_text(_CART_GROWN, encoding="utf-8")
        changes = GraphChanges.between(before_change, SavedGraph.from_graph(_loaded(self.root)))
        self.graph.practices.rebuild_trees()
        self.placed: list[str] = []
        populate = NodeTree.populate

        def recorded(tree, parent=None):
            self.placed.append(tree._node.practice.key)
            populate(tree, parent)

        carry_out = WorkerBuild.carry_out
        NodeTree.populate = recorded
        WorkerBuild.carry_out = lambda build, ordered, answer: build._take(changes)
        try:
            self.graph.build._run_apart(BuildTask(BuildStep.REFRESH), None)
        finally:
            NodeTree.populate = populate
            WorkerBuild.carry_out = carry_out

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should place no tree as it takes the worker's answer"):
        expect(self.placed).to(equal([]))

    with it("should hold the change in the changed practice's tree once a node's place in it is read"):
        cart = next(node for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes() if node.name == "Cart")
        expect(sorted(child.name for child in cart.children)).to(equal(["count", "total"]))


# Card 2f5349326f11: the first refresh after a cdd server started placed every practice's explorer tree, still to place
# since the graph was held from its saved file, before it read anything: about 2 s of the first edit's check on this
# repository, for trees the refresh never read.
with describe("a refresh in this process, on a graph whose explorer trees are still to place"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = _loaded(self.root)
        self.graph.practices.rebuild_trees()
        (self.root / "src" / "cart.ts").write_text(_CART_GROWN, encoding="utf-8")
        self.placed: list[str] = []
        populate = NodeTree.populate

        def recorded(tree, parent=None):
            self.placed.append(tree._node.practice.key)
            populate(tree, parent)

        NodeTree.populate = recorded
        try:
            self.graph.refresh([str(self.root / "src" / "cart.ts")])
            self.placed_while_refreshed = list(self.placed)
        finally:
            NodeTree.populate = populate

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should place no tree the refresh does not read"):
        expect(self.placed_while_refreshed).not_to(contain("ddd"))

    with it("should place each node under its parent once asked, as a graph read anew places it"):
        cart = next(node for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes() if node.name == "Cart")
        expect(sorted(child.name for child in cart.children)).to(equal(["count", "total"]))


class _Settles:
    """Each settle of the heap made while it is open: whole, of only what was made since the last, or of what is held
    without walking it."""

    def __init__(self) -> None:
        self.made: list[str] = []

    def __enter__(self) -> list[str]:
        self._patches = [
            patch.object(SETTLED_HEAP, "settle", lambda: self.made.append("whole")),
            patch.object(SETTLED_HEAP, "settle_new", lambda: self.made.append("new")),
            patch.object(SETTLED_HEAP, "settle_held", lambda: self.made.append("held")),
            patch("harness.graph.graph_build.NODES_WORTH_SETTLING", 0),
        ]
        for each in self._patches:
            each.start()
        return self.made

    def __exit__(self, *_exc) -> None:
        for each in self._patches:
            each.stop()


def _built_apart(graph: Graph, answered: Callable[[WorkerBuild], None]) -> None:
    """Have graph run a refresh apart whose worker answers as answered takes the answer."""
    carry_out = WorkerBuild.carry_out
    WorkerBuild.carry_out = lambda build, ordered, answer: answered(build)
    try:
        with CALLS_BEING_ANSWERED.answering(ToolCall({}, None, ToolRequest(answers_a_chat=True))):
            graph.build.run(BuildTask(BuildStep.REFRESH, apart=True, stays_apart=True))
    finally:
        WorkerBuild.carry_out = carry_out


# Card 6f44516a7acf: every build carried out apart gave the frozen graph back to the collector and walked it whole, 1.2 s
# of a one-file check on this repository, for the few nodes the worker's changes replaced.
with describe("the heap after a build carried out apart"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = _loaded(self.root)
        before_change = SavedGraph.from_graph(self.graph)
        (self.root / "src" / "cart.ts").write_text(_CART_GROWN, encoding="utf-8")
        self.changes = GraphChanges.between(before_change, SavedGraph.from_graph(_loaded(self.root)))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("whose worker answered only the changes of a few nodes"):
        with it("should settle only what was made since the last settle"):
            with _Settles() as made:
                _built_apart(self.graph, lambda build: build._take(self.changes))
            expect(made).to(equal(["new"]))

    with context("whose worker's changes, with those since the last whole settle, replaced more nodes than are worth keeping"):
        with it("should settle the whole heap, so the nodes they replaced are freed"):
            with _Settles() as made, patch("harness.graph.graph_build.NODES_REPLACED_WORTH_SETTLING", 1):
                _built_apart(self.graph, lambda build: build._take(self.changes))
            expect(made).to(equal(["whole"]))

    with context("whose worker answered the whole graph"):
        with it("should settle the whole heap"):
            with _Settles() as made:
                _built_apart(self.graph, lambda build: build._graph.practices.hold(SavedGraph.from_graph(self.graph)))
            expect(made).to(equal(["whole"]))


# Card 1fe90e0e984f: a refresh in the server's own process, as a view's read of drawings changed by hand, read most of the
# map again and left every object it made outside the frozen graph, for each full collection after it to walk.
with describe("the heap after a refresh in this process"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "src").mkdir()
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.graph = _loaded(self.root)
        self.graph.scope = LoadScope.of_paths(self.root, ["src/cart.ts"])

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that read a good part of the graph again"):
        with it("should settle what it holds without walking it"):
            with _Settles() as made, patch("harness.graph.graph_build.NODES_READ_AGAIN_WORTH_SETTLING", 1):
                self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(made).to(equal(["held"]))

        with context("after refreshes that replaced more nodes than are worth keeping"):
            with it("should settle the whole heap, so the nodes they replaced are freed"):
                with _Settles() as made, patch("harness.graph.graph_build.NODES_READ_AGAIN_WORTH_SETTLING", 1), patch("harness.graph.graph_build.NODES_REPLACED_WORTH_SETTLING", 1):
                    self.graph.build.run(BuildTask(BuildStep.REFRESH))
                    self.graph.build.run(BuildTask(BuildStep.REFRESH))
                expect(made).to(equal(["held", "whole"]))

    with context("that read a few nodes again"):
        with it("should settle nothing"):
            with _Settles() as made:
                self.graph.build.run(BuildTask(BuildStep.REFRESH))
            expect(made).to(equal([]))


def _checked_twice(graph: Graph, folder: Path, between: Callable[[], None], second_edited_only: bool = False) -> int:
    """How many times the graph was saved for two checks of one file, writing their checked files, with between made
    after the first; the second for the check after an edit with second_edited_only."""
    from harness.graph.checked_texts import NodeTexts
    from harness.graph.graph_build import CheckedFiles

    with patch.object(NodeTexts, "text_for", autospec=True, side_effect=NodeTexts.text_for) as written:
        CheckedFiles(["a.py"], folder / "first.json").write(graph)
        between()
        CheckedFiles(["a.py"], folder / "second.json", edited_only=second_edited_only).write(graph)
    return written.call_count


# Card b9cd2b3b9702: an after-edit check wrote its checked graph after its refresh, then each fidelity's validate
# asked for the same refresh, which the graph held already, and wrote the same checked graph again, about a second
# each on this repository's graph.
with describe("the checked files a check writes, asked for twice"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="checked-twice-"))
        self.graph = Graph()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("while the graph is unchanged"):
        with it("should save the graph once, writing the second file from the first's text"):
            made = _checked_twice(self.graph, self.folder, lambda: None)
            expect((made, (self.folder / "second.json").read_text(encoding="utf-8"))).to(equal((1, (self.folder / "first.json").read_text(encoding="utf-8"))))

    with context("after the graph changed"):
        with it("should save the graph again"):
            expect(_checked_twice(self.graph, self.folder, self.graph.build.changed)).to(equal(2))

    # Card 0ac705f75cda: the check after an edit keeps the violations on the edited files' nodes alone, so the text a
    # validate wrote for the same files, with every node a rule over the whole working copy found one on, is not its.
    with context("the second for the check after an edit"):
        with it("should save the graph again"):
            expect(_checked_twice(self.graph, self.folder, lambda: None, second_edited_only=True)).to(equal(2))

        with it("should say so in the order a worker carries out"):
            from harness.graph.graph_build import CheckedFiles

            sent = BuildTask(BuildStep.REFRESH, checked=CheckedFiles(["a.py"], self.folder / "checked.json", edited_only=True))
            expect(BuildTask.from_document(sent.document).checked.edited_only).to(equal(True))

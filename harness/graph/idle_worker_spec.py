"""A graph's kept worker stopped once it has had no order for a while, freeing the whole graph it holds, and started
again by the next order (card c890c6a84557)."""

import errno
import logging
import os
import shutil
import threading
import time
from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

from expects import be, be_true, contain, contain_exactly, equal, expect
from mamba import after, before, context, describe, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph import graph_build
from harness.graph.change_log import ChangeSource, NodeChange
from harness.graph.graph import Graph, Node
from harness.graph.graph_build import BuildStep, BuildTask, ChangedMeanwhile, GraphBuildFailed, HeldAnswer
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.graph.idle_worker import IDLE_WORKER_SECONDS, IdleWorkers, IdleWorkerStop
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.saved_graph import file_stamp
from harness.graph.spec_support import KeptWorkerSaving, kept_worker_saving
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER, WritesAfterAnswer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The moment, on the fake clock, the worker's last order ended.
_ENDED_AT = 1000.0
# How often the process's own thread looks for idle workers in these examples, and how long an example waits for a look.
_SECONDS_BETWEEN_LOOKS = 0.002
_SECONDS_A_LOOK_TAKES_AT_MOST = 0.05
# A wait between looks no example outlasts, for a watcher whose examples look themselves.
_NEVER = 3600.0


class _Worker:
    """A kept worker that runs until it is stopped, standing in for its process."""

    def __init__(self) -> None:
        self.is_alive = True
        self.generation = 1

    def stop(self) -> None:
        self.is_alive = False


class _WorkerFailingOnce(_Worker):
    """A kept worker whose first stop fails, as a process that cannot be ended for a moment does."""

    def __init__(self) -> None:
        super().__init__()
        self.stops_tried = 0

    def stop(self) -> None:
        self.stops_tried += 1
        if self.stops_tried == 1:
            raise OSError("the worker's process could not be ended")
        super().stop()


class _LogsKept(logging.Handler):
    """The messages logged while it is attached, each with its error."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(f"{record.getMessage()} {record.exc_info[1] if record.exc_info else ''}")


def _until(done) -> bool:
    """Whether done holds within the time a look takes at most, asked again until then."""
    deadline = time.monotonic() + _SECONDS_A_LOOK_TAKES_AT_MOST
    while not done():
        if time.monotonic() > deadline:
            return False
        time.sleep(_SECONDS_BETWEEN_LOOKS)
    return True


class _ToldOnceFailing:
    """The graph's answers told the worker stopped, failing the first time they are told."""

    def __init__(self) -> None:
        self.told = 0
        self.taken = []

    def __call__(self) -> None:
        self.told += 1
        if self.told == 1:
            raise OSError("the graph's answers could not be told")
        self.taken.append(True)


class _PausedBetweenChanges:
    """A pause of the thread telling the answers its worker stopped, between the changes that make the saved file stand
    for the graph: HeldAnswer's ``set`` is looked up in its module before the builtins, so the pause stands in for it on
    that thread alone, as a switch of threads there would."""

    def __init__(self) -> None:
        self.between = threading.Event()
        self.go_on = threading.Event()
        self.paused_thread: threading.Thread | None = None

    def __call__(self, *items):
        if threading.current_thread() is self.paused_thread and not self.between.is_set():
            self.between.set()
            self.go_on.wait(_SECONDS_A_LOOK_TAKES_AT_MOST)
        return set(*items)


class _SavedFirst:
    """The graph's save before its worker is stopped, standing in for the save its worker makes: each look answers
    the next of answers, whether the saved file holds what the graph holds, or raises it when it is an error, as a full
    disk does; once they run out, the file holds the graph. It notes whether the worker still ran at each save."""

    def __init__(self, worker: _Worker, *answers: bool | OSError) -> None:
        self._worker = worker
        self._answers = list(answers)
        self.worker_ran: list[bool] = []

    def __call__(self) -> bool:
        self.worker_ran.append(self._worker.is_alive)
        answer = self._answers.pop(0) if self._answers else True
        if isinstance(answer, OSError):
            raise answer
        return answer


class _Builds:
    """How many builds carry out an order on the worker or wait for their turn of it."""

    def __init__(self) -> None:
        self.apart = 0

    def running(self) -> bool:
        return self.apart > 0


with describe("a graph's kept worker watched for having no order") as self:
    with before.each:
        self.worker = _Worker()
        self.turn = threading.Lock()
        self.builds = _Builds()
        self.stopped = []
        self.saved_first = _SavedFirst(self.worker)
        # A watcher that never looks on its own, so each example looks when it says.
        self.workers = IdleWorkers(IDLE_WORKER_SECONDS, _NEVER)
        self.idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, self.saved_first, lambda: self.stopped.append(True), self.workers)
        self.idle.order_ended(_ENDED_AT)

    with after.each:
        self.workers.close()

    with context("that has had no order for the idle time"):
        with it("is stopped, freeing the graph it holds"):
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.worker.is_alive).to(equal(False))

        with it("tells the graph's answers it stopped"):
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.stopped).to(equal([True]))

        with it("is stopped only once"):
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            self.idle.stop_if_idle(_ENDED_AT + 2 * IDLE_WORKER_SECONDS)
            expect(self.stopped).to(equal([True]))

    with context("whose last order ended less than the idle time ago"):
        with it("keeps running"):
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS - 1)
            expect(self.worker.is_alive).to(equal(True))

    with context("with an order waiting for its turn of the worker"):
        with it("keeps running, so the order finds the graph it holds"):
            self.builds.apart = 1
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.worker.is_alive).to(equal(True))

    with context("with an order carrying out, holding the worker's turn"):
        with it("keeps running"):
            with self.turn:
                self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.worker.is_alive).to(equal(True))

    with context("stopped by the graph's holder before the idle time passed"):
        with it("is not stopped again once the idle time has passed"):
            self.idle.worker_stopped()
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.stopped).to(equal([]))

    with context("stopped by the graph's holder while its save before the stop runs"):
        with before.each:
            worker = self.worker

            def save_while_stopped() -> bool:
                self.idle.worker_stopped()
                worker.stop()
                raise GraphBuildFailed(-1, "")

            self.idle = IdleWorkerStop(worker, self.turn, self.builds.running, save_while_stopped, lambda: self.stopped.append(True), self.workers)
            self.idle.order_ended(_ENDED_AT)

        with it("does nothing, as the worker is already stopped"):
            expect(self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)).to(equal(False))

        with it("does not tell the graph's answers it stopped again"):
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.stopped).to(equal([]))

    with context("whose graph's answers fail to be told it stopped"):
        with it("tells them again at the next look"):
            told = _ToldOnceFailing()
            idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, self.saved_first, told, self.workers)
            idle.order_ended(_ENDED_AT)
            try:
                idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            except OSError:
                pass
            idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(told.taken).to(equal([True]))

    with context("whose graph holds edits its saved file does not"):
        with before.each:
            self.saved_first = _SavedFirst(self.worker, True)
            self.idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, self.saved_first, lambda: self.stopped.append(True), self.workers)
            self.idle.order_ended(_ENDED_AT)
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)

        with it("saves the graph while the worker still holds it"):
            expect(self.saved_first.worker_ran).to(equal([True]))

        with it("then stops the worker, so the next worker restores the graph from the saved file"):
            expect(self.worker.is_alive).to(equal(False))

    with context("whose graph could not be saved, as on a full disk"):
        with before.each:
            self.saved_first = _SavedFirst(self.worker, OSError(errno.ENOSPC, "No space left on device"))
            self.idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, self.saved_first, lambda: self.stopped.append(True), self.workers)
            self.idle.order_ended(_ENDED_AT)
            try:
                self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            except OSError as refused:
                self.refused = refused

        with it("passes the failure on, for the watcher to log"):
            expect(self.refused.errno).to(equal(errno.ENOSPC))

        with it("keeps the worker, which still holds the graph"):
            expect(self.worker.is_alive).to(equal(True))

        with it("saves the graph and stops the worker at the next look"):
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.worker.is_alive).to(equal(False))

    with context("whose graph changed by something no file read again accounts for"):
        with before.each:
            self.saved_first = _SavedFirst(self.worker, False)
            self.idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, self.saved_first, lambda: self.stopped.append(True), self.workers)
            self.idle.order_ended(_ENDED_AT)
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)

        with it("keeps the worker, so the next order needs no graph written in"):
            expect(self.worker.is_alive).to(equal(True))

        with it("is looked at again, and stopped once its graph is saved"):
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS + 1)
            expect(self.worker.is_alive).to(equal(False))

    with context("given an order after the one the idle time counted from"):
        with it("keeps running until the idle time has passed since that order"):
            self.idle.order_ended(_ENDED_AT + IDLE_WORKER_SECONDS - 1)
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.worker.is_alive).to(equal(True))


with describe("the kept workers of a process, looked at for having no order") as self:
    with before.each:
        # A watcher whose thread never looks within an example, on a clock long past every worker's last order.
        self.workers = IdleWorkers(IDLE_WORKER_SECONDS, _NEVER, lambda: _ENDED_AT + IDLE_WORKER_SECONDS)
        self.stopped = []

    with after.each:
        self.workers.close()

    def watched(self, worker: _Worker) -> IdleWorkerStop:
        idle = IdleWorkerStop(worker, threading.Lock(), lambda: False, lambda: True, lambda: self.stopped.append(worker), self.workers)
        idle.order_ended(_ENDED_AT)
        return idle

    with context("with a worker idle past the idle time"):
        with it("stops it at a look"):
            self.worker = _Worker()
            self.idle = self.watched(self.worker)
            self.workers.stop_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.worker.is_alive).to(equal(False))

    with context("with a worker whose stop fails"):
        with before.each:
            self.logs = _LogsKept()
            logging.getLogger("harness.graph.idle_worker").addHandler(self.logs)
            self.failing = _WorkerFailingOnce()
            self.idle_failing = self.watched(self.failing)

        with after.each:
            logging.getLogger("harness.graph.idle_worker").removeHandler(self.logs)

        with it("goes on to the next look"):
            self.workers.stop_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.failing.stops_tried).to(equal(1))

        with it("logs the failure with its error"):
            self.workers.stop_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.logs.messages).to(contain_exactly(contain("the worker's process could not be ended")))

        with it("tries the worker again at the next look, and stops it"):
            self.workers.stop_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            self.workers.stop_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.failing.is_alive).to(equal(False))

    with context("looking on its own thread"):
        with before.each:
            self.workers.close()
            self.workers = IdleWorkers(IDLE_WORKER_SECONDS, _SECONDS_BETWEEN_LOOKS, lambda: _ENDED_AT + IDLE_WORKER_SECONDS)

        with it("starts its thread with the first worker watched"):
            self.watched(_Worker())
            expect(self.workers.looking.is_alive()).to(be_true)

        with it("starts one thread however many workers it watches"):
            self.watched(_Worker())
            first = self.workers.looking
            self.watched(_Worker())
            expect(self.workers.looking).to(be(first))

        with it("stops each worker idle past the idle time"):
            self.worker = _Worker()
            self.idle = self.watched(self.worker)
            expect(_until(lambda: not self.worker.is_alive)).to(be_true)

        with context("with a worker whose stop fails"):
            with it("goes on looking, and stops the worker at a later look"):
                self.failing = _WorkerFailingOnce()
                self.idle_failing = self.watched(self.failing)
                expect(_until(lambda: not self.failing.is_alive)).to(be_true)

        with context("that is closed, as the server ends"):
            with before.each:
                self.idle = self.watched(_Worker())
                self.thread = self.workers.looking
                self.workers.close()

            with it("ends its thread"):
                expect(self.thread.is_alive()).to(equal(False))

            with it("starts no thread for a worker watched after"):
                self.watched(_Worker())
                expect(self.workers.looking).to(equal(None))

            with context("then opened again, as a stop that never came is called off"):
                with it("looks again on a thread of its own"):
                    self.workers.open_again()
                    expect(self.workers.looking.is_alive()).to(be_true)


with describe("the answer a graph stands on once its kept worker is stopped") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.worker = _Worker()
        self.answer = HeldAnswer(self.worker, lambda: {})
        self.saved = self.folder / "graph.json"
        self.saved.write_text("{}", encoding="utf-8")
        self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
        # The graph's answers folder, which holds the link it stands on its saved file by.
        self.answers_folder = self.answer.file.parent
        # A refresh's answer, which the worker holds in memory with no file on disk.
        refreshed = self.folder / "answer-1.json"
        self.answer.changed()
        self.answer.keep(refreshed)
        self.answer.worker_gave(refreshed)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.answers_folder, ignore_errors=True)

    with context("with a refresh's answer taken since the graph was saved"):
        with it("says its saved file is behind the graph, so the graph is saved before the worker is stopped"):
            expect(self.answer.saved_holds_graph).to(equal(False))

    with context("saved again since the worker's last answer"):
        with it("says its saved file holds the graph, so the worker is stopped with no save"):
            self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
            expect(self.answer.saved_holds_graph).to(equal(True))

    with context("saved again since, then written again by another cdd server"):
        with it("says its saved file is behind the graph"):
            self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
            self.saved.write_text('{"practices": {}}', encoding="utf-8")
            expect(self.answer.saved_holds_graph).to(equal(False))

    with context("saved since the worker's last answer, holding what the graph holds"):
        with before.each:
            self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
            self.worker.stop()
            self.answer.worker_stopped()

        with it("is the saved file, so the next worker restores the graph from it"):
            expect(os.path.samefile(self.answer.file, self.saved)).to(be_true)

    with context("saved since the worker's last answer, with an edit made while the answer is told the worker stopped"):
        with before.each:
            self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
            self.worker.stop()
            self.edited = self.folder / "cart.py"
            pause = _PausedBetweenChanges()
            telling = threading.Thread(target=self.answer.worker_stopped)
            pause.paused_thread = telling
            graph_build.set = pause
            try:
                telling.start()
                pause.between.wait(_SECONDS_A_LOOK_TAKES_AT_MOST)
                editing = threading.Thread(target=self.edit)
                editing.start()
                editing.join(_SECONDS_BETWEEN_LOOKS)
                pause.go_on.set()
                telling.join()
                editing.join()
            finally:
                del graph_build.set

        def edit(self) -> None:
            since = self.answer.revision
            self.answer.changed()
            self.answer.changed_by([self.edited], since)

        with it("is the saved file with the edited file to read again"):
            standing, edited = self.answer.file_with_edits
            expect((os.path.samefile(standing, self.saved), edited)).to(equal((True, [self.edited])))

    with context("changed since the graph was last saved"):
        with before.each:
            self.answer.changed()
            self.worker.stop()
            self.answer.worker_stopped()

        with it("is none, so the next order holds the graph written in"):
            expect(self.answer.file).to(equal(None))


def _shop_saved() -> Graph:
    """A shop's graph read whole and saved with its manifest, then edited in place by an edit that wrote its file, as
    a node tool's edit leaves it: its saved file is behind it."""
    folder = Path(SPEC_FOLDERS.made(prefix="idle-save-"))
    for name in ("cart", "till"):
        (folder / f"{name}.py").write_text(f"class {name.capitalize()}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open_saved(folder)
    graph.current()
    graph.save_json()
    return graph


def _edited(graph: Graph) -> None:
    """Count an edit that wrote cart.py, as a node tool's edit made in place counts it."""
    since = graph.build.revision
    graph.build.changed()
    graph.build.changed_by([graph.scope.folder / "cart.py"], since)


def _edited_in_place(graph: Graph, edit: Callable[[Node, Node], object]) -> None:
    """Make edit on the shop's two classes as a node tool makes one, while nothing else changes the graph."""
    in_graph = graph.practices.held["clean_engineering"].reading.in_graph
    cart, till = (next(node for node in in_graph.nodes("OoadClass") if node.name == name) for name in ("Cart", "Till"))
    reads = graph.reads
    with reads.unchanging(["clean_engineering"]):
        edit(cart, till)


def _members_read_again(cart: Node, till: Node) -> None:
    """Cart's members taken off the graph and read again from its code, as an edit of a member reads them."""
    MovedInGraph(cart.practice.reading.in_graph, cart.source.file).parts_read_again(cart, ("Operation",))


def _batch_of_two(cart: Node, till: Node) -> None:
    """Two edits of a batch that holds the graph unchanging: one whose format notes the file it wrote, and one inside its
    own hold, as each edit of a batch takes it again."""
    _edited(cart.graph)
    _edited_in_place(cart.graph, lambda cart, till: till.set_fact("description", "Takes the money."))


def _noted_meanwhile(graph: Graph, edit: Callable[[Node, Node], object]) -> list[str]:
    """The files a build whose worker runs meanwhile is told edit changed."""
    meanwhile = ChangedMeanwhile()
    build = graph.build
    with build.watched(meanwhile):
        _edited_in_place(graph, edit)
    return [file.name for file in meanwhile.files]


def _noted_beside_a_drawing(graph: Graph, edit: Callable[[Node, Node], object]) -> list[str]:
    """The files a build whose worker runs meanwhile is told edit changed, while another thread draws a drawing, its hold
    of the graph let go of while it renders (*WritesAfterAnswer* ``graph_let_go``)."""
    rendering, rendered = threading.Event(), threading.Event()

    def draw() -> bool:
        reads = graph.reads
        with reads.unchanging(["clean_engineering"]), WritesAfterAnswer.graph_let_go(graph):
            rendering.set()
            rendered.wait(5)
        return False

    drawings = WRITES_AFTER_ANSWER.of(graph.changes)
    drawings.add_drawings_behind([draw])
    rendering.wait(5)
    try:
        return _noted_meanwhile(graph, edit)
    finally:
        rendered.set()
        drawings.write_waiting()


with describe("a graph whose kept worker is about to be stopped for having no order") as self:
    with after.each:
        shutil.rmtree(self.graph.scope.folder, ignore_errors=True)

    with context("with an edit its saved file does not hold"):
        with before.each:
            self.graph = _shop_saved()
            _edited(self.graph)
            self.worker = kept_worker_saving(self.graph)
            self.saved = self.graph.build.saved_before_stop()

        with it("has its worker save the graph, reading again the file the edit wrote, with no rules run"):
            expect([(task.step, task.saves, task.checks) for task in self.worker.tasks]).to(equal([(BuildStep.REFRESH, True, False)]))

        with it("says its saved file holds the graph, so the worker is stopped"):
            expect(self.saved).to(equal(True))

        with it("stands on its saved file, so the next order names it rather than holding the graph written in"):
            expect(self.graph.build.stands_on_saved_file).to(equal(True))

    # Card 9eb5fa46b8a1: an operation added on a class's card left a change nobody noted as made by the files written, so
    # every check, refresh and save after it sent the worker the whole graph, 25 to 40 s on this repository.
    with context("changed by a node edit that names no file for the change"):
        with before.each:
            self.graph = _shop_saved()
            self.worker = kept_worker_saving(self.graph)

        with it("has its worker take the nodes of the file of a node given another fact, and save the graph"):
            _edited_in_place(self.graph, lambda cart, till: cart.set_fact("description", "Holds the books."))
            expect((self.graph.build.saved_before_stop(), len(self.worker.tasks))).to(equal((True, 1)))

        with it("has its worker take the nodes of the file of a node dropped, and save the graph"):
            _edited_in_place(self.graph, lambda cart, till: cart.practice.reading.in_graph.drop([cart]))
            expect((self.graph.build.saved_before_stop(), len(self.worker.tasks))).to(equal((True, 1)))

        with it("has its worker take the nodes of the file of a node an edge was added from, and save the graph"):
            _edited_in_place(self.graph, lambda cart, till: cart.graph.edges.relate("dependsOn", cart, till))
            expect((self.graph.build.saved_before_stop(), len(self.worker.tasks))).to(equal((True, 1)))

        with it("has its worker take the nodes of every file of a batch, one of whose edits notes its own file, and save the graph"):
            _edited_in_place(self.graph, lambda cart, till: _batch_of_two(cart, till))
            expect((self.graph.build.saved_before_stop(), len(self.worker.tasks))).to(equal((True, 1)))

        with it("has its worker save the graph when the edit read a class's members again, as a member's rename does"):
            _edited_in_place(self.graph, _members_read_again)
            expect((self.graph.build.saved_before_stop(), len(self.worker.tasks))).to(equal((True, 1)))

        with it("notes the file for a build whose worker runs meanwhile, which reads it again once its answer is taken"):
            expect(_noted_meanwhile(self.graph, lambda cart, till: cart.set_fact("description", "Holds the books."))).to(equal(["cart.py"]))

        # GitHub #237: the mark that an edit is being made was the graph's, not its thread's, so an edit made while a
        # drawing rendered went unnoted, and the next refresh sent the worker the whole graph, holding the graph 8 s.
        with it("notes the file of an edit made while another edit's drawing renders"):
            expect(_noted_beside_a_drawing(self.graph, lambda cart, till: cart.set_fact("description", "Holds the books."))).to(equal(["cart.py"]))

    with context("whose worker's save wrote nothing, as a full disk leaves the file"):
        with it("keeps its worker, to be saved at the next look"):
            self.graph = _shop_saved()
            _edited(self.graph)
            kept_worker_saving(self.graph, writes=False)
            expect(self.graph.build.saved_before_stop()).to(equal(False))

    with context("changed by something no file read again accounts for"):
        with before.each:
            self.graph = _shop_saved()
            self.graph.build.changed()
            self.worker = kept_worker_saving(self.graph)
            self.saved = self.graph.build.saved_before_stop()

        with it("keeps its worker, which the next order brings up to date"):
            expect(self.saved).to(equal(False))

        with it("gives the worker no order"):
            expect(self.worker.tasks).to(equal([]))

    with context("saved since its last change"):
        with it("says its saved file holds the graph with no order to the worker"):
            self.graph = _shop_saved()
            self.worker = kept_worker_saving(self.graph)
            self.graph.build.saved_before_stop()
            expect(self.worker.tasks).to(equal([]))


def _whole_read_saved_by_its_worker(graph: Graph, writes: bool = True, logged_after: NodeChange | None = None) -> KeptWorkerSaving:
    """Have graph's kept worker read the whole working copy and save the graph, as a load's read apart does."""
    worker = kept_worker_saving(graph, writes, logged_after)
    graph.build.run(BuildTask(BuildStep.READ, saves=True, apart=True))
    return worker


class _SavesCounted:
    """The graph's saves in this process, counted, each writing nothing."""

    def __init__(self) -> None:
        self.count = 0

    def __call__(self) -> None:
        self.count += 1


def _renamed(name: str) -> NodeChange:
    """A rename of a story to name, a change of a practice the shop's graph does not hold, so no format of it waits on
    the change and only a save of the graph keeps it in the change log."""
    return NodeChange("stories.Story", "add-book", "map.md", "rename", {"name": name}, ChangeSource.CHAT, practice="stories")


def _names_logged(graph: Graph) -> list[str]:
    """The name each change graph's change log keeps renames to, in the order made."""
    return [change.arguments["name"] for change in graph.changes.after(0)]


# Card cfed10d7d049: a save the kept worker made left the server's save waiting, so the server still wrote the whole
# graph in its own interpreter before the file was next read, or as it ended, holding other chats' calls; and the
# graph's answers never heard of a whole read the worker saved, so an idle stop had the worker save it again. Card
# c72051e28691: the worker's save counted, the server's save that trimmed the change log no longer ran, so the log kept
# every change the saved file held; and a save made in this process still left the server's save waiting.
with describe("a graph saved with an edit its saved file did not hold before") as self:
    with before.each:
        self.graph = _shop_saved()
        _edited(self.graph)
        self.graph.reads.changed_unsaved()

    with after.each:
        shutil.rmtree(self.graph.scope.folder, ignore_errors=True)

    with context("by its kept worker's read of the whole working copy, with a change in its change log the save holds"):
        with before.each:
            self.graph.changes.append(_renamed("Basket"))
            _whole_read_saved_by_its_worker(self.graph, logged_after=_renamed("Trolley"))

        with it("drops the change its save holds from its change log"):
            expect(_names_logged(self.graph)).not_to(contain("Basket"))

        with it("keeps in its change log the change made after its save"):
            expect(_names_logged(self.graph)).to(contain("Trolley"))

    with context("by a read of the whole working copy in this process"):
        with before.each:
            self.graph.build.run(BuildTask(BuildStep.READ, saves=True))

        with it("leaves no save of the graph waiting"):
            expect(self.graph.reads.saving.is_waiting).to(equal(False))

        with it("writes nothing more before its saved file is read"):
            saves = _SavesCounted()
            with patch.object(self.graph, "save_json", saves):
                self.graph.reads.saving.wait_until_saved()
            expect(saves.count).to(equal(0))

    with context("by its kept worker's read of the whole working copy"):
        with before.each:
            self.worker = _whole_read_saved_by_its_worker(self.graph)

        with it("leaves no save of the graph waiting"):
            expect(self.graph.reads.saving.is_waiting).to(equal(False))

        with it("writes nothing more before its saved file is read"):
            saves = _SavesCounted()
            with patch.object(self.graph, "save_json", saves):
                self.graph.reads.saving.wait_until_saved()
            expect(saves.count).to(equal(0))

        with it("holds its saved file's time and size as the worker's save left them"):
            expect(self.graph.saved_file.stamp_held).to(equal(file_stamp(self.graph.saved_file.path)))

        with it("says its saved file holds the graph, so an idle stop stops its worker"):
            expect(self.graph.build.saved_before_stop()).to(equal(True))

        with it("gives the worker no order to save it again before an idle stop"):
            self.graph.build.saved_before_stop()
            expect(len(self.worker.tasks)).to(equal(1))

        with context("then edited again"):
            with it("keeps a save of the graph waiting"):
                _edited(self.graph)
                self.graph.reads.changed_unsaved()
                expect(self.graph.reads.saving.is_waiting).to(equal(True))

    with context("by its kept worker's read whose save wrote nothing, as a full disk leaves the file"):
        with it("keeps the save of the graph waiting"):
            _whole_read_saved_by_its_worker(self.graph, writes=False)
            expect(self.graph.reads.saving.is_waiting).to(equal(True))

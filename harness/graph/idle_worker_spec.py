"""A graph's kept worker stopped once it has had no order for a while, freeing the whole graph it holds, and started
again by the next order (card c890c6a84557)."""

import logging
import shutil
import threading
import time
from pathlib import Path

from expects import be, be_true, contain, contain_exactly, equal, expect
from mamba import after, before, context, describe, it

from harness.graph import graph_build
from harness.graph.graph_build import HeldAnswer
from harness.graph.idle_worker import IDLE_WORKER_SECONDS, IdleWorkers, IdleWorkerStop
from harness.graph.saved_graph import file_stamp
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
        # A watcher that never looks on its own, so each example looks when it says.
        self.workers = IdleWorkers(IDLE_WORKER_SECONDS, _NEVER)
        self.idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, lambda: self.stopped.append(True), self.workers)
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

    with context("whose graph's answers fail to be told it stopped"):
        with it("tells them again at the next look"):
            told = _ToldOnceFailing()
            idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, told, self.workers)
            idle.order_ended(_ENDED_AT)
            try:
                idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            except OSError:
                pass
            idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(told.taken).to(equal([True]))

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
        idle = IdleWorkerStop(worker, threading.Lock(), lambda: False, lambda: self.stopped.append(worker), self.workers)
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
        self.answer = HeldAnswer(self.worker)
        self.saved = self.folder / "graph.json"
        self.saved.write_text("{}", encoding="utf-8")
        self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
        # A refresh's answer, which the worker holds in memory with no file on disk.
        refreshed = self.folder / "answer-1.json"
        self.answer.changed()
        self.answer.keep(refreshed)
        self.answer.worker_gave(refreshed)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("saved since the worker's last answer, holding what the graph holds"):
        with before.each:
            self.answer.saved_as(self.saved, file_stamp(self.saved), self.answer.revision)
            self.worker.stop()
            self.answer.worker_stopped()

        with it("is the saved file, so the next worker restores the graph from it"):
            expect(self.answer.file).to(equal(self.saved))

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
            expect(self.answer.file_with_edits).to(equal((self.saved, [self.edited])))

    with context("changed since the graph was last saved"):
        with before.each:
            self.answer.changed()
            self.worker.stop()
            self.answer.worker_stopped()

        with it("is none, so the next order holds the graph written in"):
            expect(self.answer.file).to(equal(None))

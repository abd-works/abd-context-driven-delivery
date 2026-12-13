"""A graph's kept worker stopped once it has had no order for a while, freeing the whole graph it holds, and started
again by the next order (card c890c6a84557)."""

import shutil
import threading
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, describe, it

from harness.graph.graph_build import HeldAnswer
from harness.graph.idle_worker import IDLE_WORKER_SECONDS, IdleWorkerStop
from harness.graph.saved_graph import file_stamp
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The moment, on the fake clock, the worker's last order ended.
_ENDED_AT = 1000.0


class _Worker:
    """A kept worker that runs until it is stopped, standing in for its process."""

    def __init__(self) -> None:
        self.is_alive = True
        self.generation = 1

    def stop(self) -> None:
        self.is_alive = False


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
        self.idle = IdleWorkerStop(self.worker, self.turn, self.builds.running, lambda: self.stopped.append(True))
        self.idle.order_ended(_ENDED_AT)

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

    with context("given an order after the one the idle time counted from"):
        with it("keeps running until the idle time has passed since that order"):
            self.idle.order_ended(_ENDED_AT + IDLE_WORKER_SECONDS - 1)
            self.idle.stop_if_idle(_ENDED_AT + IDLE_WORKER_SECONDS)
            expect(self.worker.is_alive).to(equal(True))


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

    with context("changed since the graph was last saved"):
        with before.each:
            self.answer.changed()
            self.worker.stop()
            self.answer.worker_stopped()

        with it("is none, so the next order holds the graph written in"):
            expect(self.answer.file).to(equal(None))

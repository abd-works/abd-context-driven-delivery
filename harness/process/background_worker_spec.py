"""The one thread a process runs its long work on (*BackgroundWorker*): jobs one after another, in the order they came."""

import threading

from expects import be_a, equal, expect
from mamba import before, context, description, it

from harness.process.background_worker import WORKER_THREAD, BackgroundWorker

_WAITED_AT_MOST_SECONDS = 2.0


with description("the background worker"):
    with context("given three jobs at once"):
        with before.all:
            worker = BackgroundWorker()
            self.ran: list[tuple[int, str]] = []
            go = threading.Event()
            jobs = [worker.run("first", go.wait)]
            jobs += [worker.run(f"job {at}", lambda at=at: self.ran.append((at, threading.current_thread().name))) for at in (1, 2)]
            self.waiting = worker.waiting
            go.set()
            for job in jobs:
                job.join(_WAITED_AT_MOST_SECONDS)
            self.alive = [job.is_alive() for job in jobs]

        with it("should keep the later jobs waiting while one runs"):
            expect(self.waiting).to(equal(2))

        with it("should run them one after another on its one thread"):
            expect(self.ran).to(equal([(1, WORKER_THREAD), (2, WORKER_THREAD)]))

        with it("should say each has ended"):
            expect(self.alive).to(equal([False, False, False]))

    with context("given a job that fails"):
        with before.all:
            worker = BackgroundWorker()
            failing = worker.run("failing", lambda: 1 / 0)
            failing.join(_WAITED_AT_MOST_SECONDS)
            after = worker.run("after", lambda: None)
            after.join(_WAITED_AT_MOST_SECONDS)
            self.failure, self.after_alive = failing.failure, after.is_alive()

        with it("should keep its failure on the job"):
            expect(self.failure).to(be_a(ZeroDivisionError))

        with it("should run the next job all the same"):
            expect(self.after_alive).to(equal(False))

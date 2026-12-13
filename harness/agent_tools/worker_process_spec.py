"""Specs for a worker process: while it runs, the thread that started it only waits, and holds no interpreter (#125)."""

import io
import threading
import time
from unittest.mock import patch

from expects import be_above, equal, expect
from mamba import before, description, it

from harness.agent_tools import worker_process
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.agent_tools.worker_process import KEPT_WORKER_DONE, KeptWorkerProcess, WorkerProcess, WorkerStopped

# How long the faked worker runs before it prints its line.
RUN_SECONDS = 0.01


class FakeWorker:
    """A worker process that runs a while before printing one line, then exits with 0, in place of a real process."""

    def __init__(self, *_args, **_kwargs) -> None:
        self.stdout = self._printed()

    def _printed(self):
        time.sleep(RUN_SECONDS)
        yield "Reading stories\n"

    def wait(self) -> int:
        return 0


with description("a worker process"):

    with before.each:
        self.heard = []
        thread = threading.get_ident()
        waited = THREAD_WAITS.seconds_waited(thread)
        with patch.object(worker_process.subprocess, "Popen", FakeWorker):
            with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=self.heard.append)):
                self.exit_code = WorkerProcess("harness.graph.graph_worker").run([], io.StringIO())
        self.waited = THREAD_WAITS.seconds_waited(thread) - waited

    with it("should count the time it runs as the thread waiting"):
        expect(self.waited).to(be_above(RUN_SECONDS * 0.9))

    with it("should pass each line it prints on as progress"):
        expect(self.heard).to(equal(["Reading stories"]))

    with it("should answer its exit code"):
        expect(self.exit_code).to(equal(0))


class FakeKeptWorker:
    """A kept worker process in place of a real one: it answers each order written to it with a progress line and the
    end of the order, until told to die, as a crashed worker's closed output says."""

    started = 0

    def __init__(self, *_args, **_kwargs) -> None:
        FakeKeptWorker.started += 1
        self.stdin = self
        self._lines: list[str] = []
        self.stdout = self
        self.dead = False

    def write(self, text: str) -> None:
        if "die" in text:
            self.dead = True
            return
        self._lines.extend(["Refreshing 1 files\n", f"{KEPT_WORKER_DONE}0\n"])

    def flush(self) -> None:
        pass

    def readline(self) -> str:
        return self._lines.pop(0) if self._lines and not self.dead else ""

    def poll(self):
        return 1 if self.dead else None

    def wait(self) -> int:
        return 1

    def terminate(self) -> None:
        self.dead = True


class RunningWorker(FakeWorker):
    """A worker process that runs until it is stopped, in place of a real process."""

    def __init__(self, *_args, **_kwargs) -> None:
        self.ended = threading.Event()
        self.stdout = self._printed()

    def _printed(self):
        self.ended.wait(LONG_SECONDS)
        yield from ()

    def terminate(self) -> None:
        self.ended.set()


# Long enough that a worker nobody stops outlives every example.
LONG_SECONDS = 5


class RunningKeptWorker(FakeKeptWorker):
    """A kept worker process carrying out an order until it is stopped, in place of a real one."""

    def __init__(self, *_args, **_kwargs) -> None:
        super().__init__()
        self.ended = threading.Event()

    def write(self, text: str) -> None:
        pass

    def readline(self) -> str:
        self.ended.wait(LONG_SECONDS)
        return ""

    def terminate(self) -> None:
        self.dead = True
        self.ended.set()


def _stopped_while_carrying_out(kept: KeptWorkerProcess) -> list[object]:
    """What kept answered for an order it was carrying out when every worker process was stopped with the server: the
    order's exit code, or the name of the failure it raised."""
    outcome: list[object] = []

    def carry_out() -> None:
        try:
            outcome.append(kept.run(["order-1"]))
        except WorkerStopped as stopped:
            outcome.append(type(stopped).__name__)

    with patch.object(worker_process.subprocess, "Popen", RunningKeptWorker):
        running = threading.Thread(target=carry_out, daemon=True)
        running.start()
        deadline = time.monotonic() + LONG_SECONDS
        while not kept.is_alive and time.monotonic() < deadline:
            time.sleep(0.001)
        worker_process.WORKER_PROCESSES.stop_every()
        running.join(LONG_SECONDS)
    return outcome


# The cdd server stops every worker process it started before its own process is stopped, so a restart that cut off the
# call running one leaves no build running on (issue 119).
with description("worker processes stopped with the server"):

    with before.each:
        started = []

        def started_worker(*args, **kwargs):
            started.append(RunningWorker())
            return started[-1]

        with patch.object(worker_process.subprocess, "Popen", started_worker):
            running = threading.Thread(target=lambda: WorkerProcess("harness.graph.graph_worker").run([], io.StringIO()), daemon=True)
            running.start()
            deadline = time.monotonic() + LONG_SECONDS
            while not started and time.monotonic() < deadline:
                time.sleep(0.001)
            worker_process.WORKER_PROCESSES.stop_every()
            running.join(LONG_SECONDS)
        self.worker = started[0]

    with it("should stop a worker process still running a call's work"):
        expect(self.worker.ended.is_set()).to(equal(True))

    with it("should stop a worker process kept between orders"):
        kept = KeptWorkerProcess("harness.graph.graph_worker")
        with patch.object(worker_process.subprocess, "Popen", FakeKeptWorker):
            kept.run(["order-1"])
            worker_process.WORKER_PROCESSES.stop_every()
        expect(kept.is_alive).to(equal(False))

    with it("should tell the build whose order a kept worker was carrying out that the stop ended it, not that the order failed"):
        expect(_stopped_while_carrying_out(KeptWorkerProcess("harness.graph.graph_worker"))).to(equal(["WorkerStopped"]))


with description("a kept worker process"):

    with before.each:
        FakeKeptWorker.started = 0
        self.heard = []
        self.worker = KeptWorkerProcess("harness.graph.graph_worker")
        with patch.object(worker_process.subprocess, "Popen", FakeKeptWorker):
            with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=self.heard.append)):
                self.first = self.worker.run(["order-1"])
                self.second = self.worker.run(["order-2"])
                self.generation = self.worker.generation

    with it("should carry out two orders in one process"):
        expect(FakeKeptWorker.started).to(equal(1))

    with it("should answer each order's exit code"):
        expect((self.first, self.second)).to(equal((0, 0)))

    with it("should pass each line it prints on as progress"):
        expect(self.heard).to(equal(["Refreshing 1 files", "Refreshing 1 files"]))

    with it("should answer a failure for an order whose worker died while carrying it out"):
        with patch.object(worker_process.subprocess, "Popen", FakeKeptWorker):
            expect(self.worker.run(["die"])).to(equal(1))

    with it("should start a process of a new generation once the one before died"):
        with patch.object(worker_process.subprocess, "Popen", FakeKeptWorker):
            self.worker.run(["die"])
            self.worker.run(["order-3"])
        expect((FakeKeptWorker.started, self.worker.generation)).to(equal((2, self.generation + 1)))

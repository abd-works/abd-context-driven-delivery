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
from harness.agent_tools.worker_process import WorkerProcess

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
                self.exit_code = WorkerProcess("cdd_guidance.actions.render.render_worker").run([], io.StringIO())
        self.waited = THREAD_WAITS.seconds_waited(thread) - waited

    with it("should count the time it runs as the thread waiting"):
        expect(self.waited).to(be_above(RUN_SECONDS * 0.9))

    with it("should pass each line it prints on as progress"):
        expect(self.heard).to(equal(["Reading stories"]))

    with it("should answer its exit code"):
        expect(self.exit_code).to(equal(0))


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


# The cdd server stops every worker process it started before its own process is stopped, so a restart that cut off the
# call running one leaves no build running on (issue 119).
with description("worker processes stopped with the server"):

    with before.each:
        started = []

        def started_worker(*args, **kwargs):
            started.append(RunningWorker())
            return started[-1]

        with patch.object(worker_process.subprocess, "Popen", started_worker):
            running = threading.Thread(target=lambda: WorkerProcess("cdd_guidance.actions.render.render_worker").run([], io.StringIO()), daemon=True)
            running.start()
            deadline = time.monotonic() + LONG_SECONDS
            while not started and time.monotonic() < deadline:
                time.sleep(0.001)
            worker_process.WORKER_PROCESSES.stop_every()
            running.join(LONG_SECONDS)
        self.worker = started[0]

    with it("should stop a worker process still running a call's work"):
        expect(self.worker.ended.is_set()).to(equal(True))

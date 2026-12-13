"""A cdd server restarted, as a repin or an install restarts it, while a chat's call still runs on it when the restart's
wait for its calls runs out, such as a graph build of many minutes (issue 119): the chat hears that its call was cut off
by the restart and that it can call it again, and the worker process the call started is stopped with the server, as is
a worker process the server keeps between calls. Heavy: these start a real cdd server on a free port, real worker
processes, and restart the server."""

import threading
import time
from pathlib import Path

from expects import be_false, contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.mcp_address import PROJECT_HEADER, McpAddress
from harness.mcp.spec_support import SpecServer, UserHome
from harness.process.process import RunningProcess
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
# How long the restart waits for the running calls here, in place of the person's thirty seconds.
_WAIT_SECONDS = 1
# How long the worker has to start and write its process id.
_WORKER_START_SECONDS = 60
# How long a stopped worker has to end.
_WORKER_END_SECONDS = 10
_JOIN_SECONDS = 60


def _called_on_a_thread(connection, tool: str, arguments: dict, outcome: dict) -> threading.Thread:
    """tool called on connection on a thread of its own; its answer, or the failure it met, goes into outcome."""
    def call() -> None:
        try:
            result = connection.call(tool, arguments)
            outcome["error" if result.isError else "answer"] = result.content[0].text
        except Exception as failure:  # The outcome is what the examples read, so the failure is kept there.
            outcome["failure"] = f"{type(failure).__name__}: {failure}"

    thread = threading.Thread(target=call, daemon=True)
    thread.start()
    return thread


def _worker_started(pid_file: Path) -> RunningProcess:
    deadline = time.monotonic() + _WORKER_START_SECONDS
    while time.monotonic() < deadline:
        if pid_file.exists() and pid_file.read_text(encoding="utf-8"):
            return RunningProcess(int(pid_file.read_text(encoding="utf-8")))
        time.sleep(0.1)
    raise TimeoutError(f"no worker wrote its process id to {pid_file}")


def _has_ended(worker: RunningProcess) -> bool:
    deadline = time.monotonic() + _WORKER_END_SECONDS
    while worker.alive and time.monotonic() < deadline:
        time.sleep(0.1)
    return not worker.alive


def _restarted_with_calls_running(spec, tool: str) -> None:
    """Call tool, which runs a worker process for minutes, then restart the lane while it runs, as a repin does
    (``McpDaemon.restart``), letting the server it replaces wait only ``_WAIT_SECONDS`` for its calls."""
    spec.user_home = UserHome()
    spec.user_home.enter()
    spec.server = SpecServer((_CALL_OUTCOMES,))
    spec.server.start()
    spec.server.daemon.servers.restart_wait_seconds = _WAIT_SECONDS
    spec.project = SPEC_FOLDERS.made(prefix="cut-off-project-")
    pid_file = Path(spec.project) / "worker.pid"
    spec.outcome = {}
    connection = spec.server.held_connection({PROJECT_HEADER: spec.project})
    calling = _called_on_a_thread(connection, tool, {"pid_file": str(pid_file)}, spec.outcome)
    spec.worker = _worker_started(pid_file)
    # Asked of the server behind the lane's front door, as the restart asks it once the door swapped away from it.
    behind = McpAddress(spec.server.daemon.front_door.status().back.port)
    spec.calls_left = behind.calls_left_after_waiting(_WAIT_SECONDS)
    spec.server.daemon.restart()
    calling.join(_JOIN_SECONDS)
    spec.worker_ended = _has_ended(spec.worker)


def _stopped(spec) -> None:
    if spec.worker.alive:
        spec.worker.stop(_WORKER_END_SECONDS)
    spec.server.stop()
    spec.user_home.leave()


with description("a cdd server restarted while a chat's call that runs a worker process outlives the restart's wait") as self:
    with before.all:
        _restarted_with_calls_running(self, "call-outcomes.audit_year")

    with after.all:
        _stopped(self)

    with context("with the call still running when the wait ran out"):
        with it("should have waited for that one call"):
            expect(self.calls_left).to(equal(1))

        with it("should tell the chat that its call was cut off by the restart and can be called again"):
            expect(self.outcome.get("error", repr(self.outcome))).to(contain("call it again"))

        with it("should stop the worker process the call started"):
            expect(self.worker_ended).not_to(be_false)

        with it("should answer the chat's next call once it is back"):
            expect(self.server.held_connection({PROJECT_HEADER: self.project}).call("call-outcomes.balance", {}).content[0].text).to(equal("42"))


with description("a cdd server restarted while a chat's call runs in the worker process the server keeps") as self:
    with before.all:
        _restarted_with_calls_running(self, "call-outcomes.audit_ledger")

    with after.all:
        _stopped(self)

    with context("with the call still running when the wait ran out"):
        with it("should tell the chat that its call was cut off by the restart and can be called again"):
            expect(self.outcome.get("error", repr(self.outcome))).to(contain("call it again"))

        with it("should stop the kept worker process with the server"):
            expect(self.worker_ended).not_to(be_false)

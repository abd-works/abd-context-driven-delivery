"""A cdd server restarted, as a repin or an install restarts it, while a chat's call is running on it: the restart waits
for the call, so the chat gets its answer, and a long call such as a validate is never cut off half way. Heavy: these
start a real cdd server on a free port, and restart it."""

import threading
import time

from expects import be_above, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.mcp_address import PROJECT_HEADER
from harness.mcp.spec_support import SpecServer, UserHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
# How long the call waits for month end, as the example toolset says, less a margin for the call reaching the server.
_CALL_SECONDS = 1.5
# How long after the call starts the restart is asked for: the call is then running on the server.
_RESTART_AFTER_SECONDS = 0.5
_JOIN_SECONDS = 30


def _call_in_flight(connection, outcome: dict) -> threading.Thread:
    """close_month called on connection on a thread of its own; its answer, or the failure it met, goes into outcome."""
    def call() -> None:
        try:
            outcome["answer"] = connection.call("call-outcomes.close_month", {}).content[0].text
        except Exception as failure:  # The outcome is what the examples read, so the failure is kept there.
            outcome["failure"] = f"{type(failure).__name__}: {failure}"

    thread = threading.Thread(target=call, daemon=True)
    thread.start()
    return thread


with description("a cdd server restarted while a chat's call runs on it") as self:
    with before.all:
        self.user_home = UserHome()
        self.user_home.enter()
        self.server = SpecServer((_CALL_OUTCOMES,))
        self.server.start()
        self.first_server = self.server.daemon.front_door.status().back
        self.outcome = {}
        connection = self.server.held_connection({PROJECT_HEADER: SPEC_FOLDERS.made(prefix="restart-project-")})
        calling = _call_in_flight(connection, self.outcome)
        time.sleep(_RESTART_AFTER_SECONDS)
        started = time.monotonic()
        self.server.daemon.restart()
        self.restart_seconds = time.monotonic() - started
        calling.join(_JOIN_SECONDS)

    with after.all:
        self.server.stop()
        self.user_home.leave()

    with context("with the call still running when the restart is asked for"):
        with it("should give the chat the call's answer"):
            expect(self.outcome).to(equal({"answer": "closed"}))

        with it("should restart only once the call has ended"):
            expect(self.restart_seconds).to(be_above(_CALL_SECONDS - _RESTART_AFTER_SECONDS))

        with it("should swap a server in a new process in behind the lane's front door"):
            expect(self.server.daemon.front_door.status().back.pid).not_to(equal(self.first_server.pid))

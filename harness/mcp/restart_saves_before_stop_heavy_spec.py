"""A cdd server swapped out by a restart, as a repin, an install or cdd.restart swaps it: before its process is stopped,
it runs what it does when it is stopped (``PROCESS_ENDING.when_stopping``), such as saving each session's graph as far
as it has read. The front door stops the old server's process at once, so nothing it was left to do as its process ended
ran, and a graph caught up for minutes was thrown away at every restart (card 4f01d4c31b2c). Heavy: it starts a real
cdd server on a free port and restarts it."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.mcp.mcp_address import PROJECT_HEADER
from harness.mcp.spec_support import SpecServer, UserHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
# How long the restart waits for the running calls here, in place of the person's thirty seconds.
_WAIT_SECONDS = 1


with description("a cdd server swapped out by a restart") as self:

    with before.all:
        self.user_home = UserHome()
        self.user_home.enter()
        self.server = SpecServer((_CALL_OUTCOMES,))
        self.server.start()
        self.server.daemon.servers.restart_wait_seconds = _WAIT_SECONDS
        self.project = SPEC_FOLDERS.made(prefix="saved-before-stop-")
        self.books = Path(self.project) / "books.txt"
        connection = self.server.held_connection({PROJECT_HEADER: self.project})
        connection.call("call-outcomes.close_books_when_stopped", {"books_file": str(self.books)})
        self.server.daemon.restart()

    with after.all:
        self.server.stop()
        self.user_home.leave()

    with it("should run what it does when it is stopped before its process is stopped"):
        expect(self.books.read_text(encoding="utf-8") if self.books.exists() else "not closed").to(equal("closed"))

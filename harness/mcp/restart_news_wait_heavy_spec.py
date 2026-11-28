"""A cdd server restart while a chat holds a call open waiting for news, as the chat bar's guidance read always does:
the restart does not wait for that call, so a health read made meanwhile is not held up. Heavy: a restart imports the
whole checkout again."""

import threading
import time

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

import harness.hooks  # noqa: F401 - registers the hook channel with the installer, as the server does
from harness.mcp.mcp_server import McpHost, ProjectToolsets

_NEWS_WAIT = "harness.mcp._examples.news_wait.news_wait:NewsWait"
# Far less than the twenty seconds the waiting call holds.
_RESTART_SECONDS = 10


with description("a cdd server restarted while a call waits for news") as self:
    with before.all:
        self.host = McpHost(ProjectToolsets.of_refs((_NEWS_WAIT,)))
        self.waiting = threading.Thread(target=self.host.dispatch, args=("news-wait.news_after", {"version": 1}), daemon=True)
        self.waiting.start()
        time.sleep(0.5)
        started = time.monotonic()
        self.restarted = self.host.restart()
        self.seconds = time.monotonic() - started

    with context("with the call still waiting"):
        with it("should restart"):
            expect(self.restarted["is_restarted"]).to(equal(True))

        with it("should not wait for the call"):
            expect(self.seconds).to(be_below(_RESTART_SECONDS))

        with it("should leave the call waiting"):
            expect(self.waiting.is_alive()).to(equal(True))

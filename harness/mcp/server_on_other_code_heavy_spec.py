"""A lane whose server runs other code than its home names, with real servers on a port of their own: the next start
restarts it on the named code by the ordinary restart, and a restart that fails leaves the old server answering and says
so (issue 250). Heavy: it starts a front door and several cdd servers. servers_behind_spec.py states the rest."""

import json
import os
import shutil
import sys
import threading
import time
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.mcp.mcp_address import PROJECT_HEADER
from harness.mcp.servers_behind import ServerNotRestarted
from harness.mcp.spec_support import SpecServer, UserHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CALL_OUTCOMES = "harness.mcp._examples.call_outcomes.call_outcomes:CallOutcomes"
_CHECKOUT = Path(__file__).resolve().parents[2]
# How long a call in hand runs on as the server is restarted, and how long it is given to begin.
_CALL_SECONDS = 4
_BEGIN_SECONDS = 1
# Longer ago than a record just written is left to the pin that wrote it.
_WRITTEN_A_WHILE_AGO_SECONDS = 3600


def _checkout_whose_server_does_not_start() -> Path:
    checkout = Path(SPEC_FOLDERS.made(prefix="not-starting-"))
    package = checkout / "harness" / "mcp"
    package.mkdir(parents=True)
    (package.parent / "__init__.py").write_text("", encoding="utf-8")
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "__main__.py").write_text("raise SystemExit('this commit does not start')\n", encoding="utf-8")
    return checkout


with description("a lane whose server runs other code than its home names") as self:
    with before.each:
        self.user_home = UserHome()
        self.user_home.enter()
        self.server = SpecServer((_CALL_OUTCOMES,))
        # A folder holding no code of its own, so its server runs the checkout CDD is installed from, as another folder.
        self.older = Path(SPEC_FOLDERS.made(prefix="older-code-"))
        self.not_starting = _checkout_whose_server_does_not_start()
        self.server.install()
        self.names(self.older)
        self.server.daemon.ensure()

    with after.each:
        self.server.stop()
        self.user_home.leave()
        shutil.rmtree(self.older, ignore_errors=True)
        shutil.rmtree(self.not_starting, ignore_errors=True)

    def names(self, checkout: Path) -> None:
        record = self.server.home.runtime_record
        record.write_text(json.dumps({"source": str(checkout), "mode": "checkout", "python": sys.executable, "worktree": str(checkout)}), encoding="utf-8")
        written = time.time() - _WRITTEN_A_WHILE_AGO_SECONDS
        os.utime(record, (written, written))

    def runs(self) -> Path:
        return Path(self.server.daemon.front_door.status().source)

    with context("started again with a call in hand"):
        with it("should finish that call, then run the named code"):
            chat = self.server.held_connection({PROJECT_HEADER: str(self.server.home.folder)})
            answers = []
            call = threading.Thread(target=lambda: answers.append(chat.call("call-outcomes.hold_interpreter", {"seconds": _CALL_SECONDS})))
            call.start()
            time.sleep(_BEGIN_SECONDS)
            self.names(_CHECKOUT)
            self.server.daemon.ensure()
            call.join()
            expect((answers[0].isError, self.runs())).to(equal((False, _CHECKOUT)))

    with context("when the named code's server does not start"):
        with before.each:
            self.names(self.not_starting)

        with it("should go on answering on the code it ran, and say why in the status an install prints"):
            running = self.server.daemon.ensure()
            expect((self.runs(), self.server.daemon.status(running))).to(contain(self.older.resolve()))
            expect(self.server.daemon.status(running)).to(contain("still runs the code in", "ended before it wrote its heartbeat"))

        with it("should tell the pin that asked for the restart"):
            expect(self.server.daemon.restart).to(raise_error(ServerNotRestarted, contain("was not restarted on the code in", "still runs the code in")))

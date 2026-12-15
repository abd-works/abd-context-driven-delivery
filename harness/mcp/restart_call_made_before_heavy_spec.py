"""A chat's call on a project with a session open, made before cdd.restart and made again after it (GitHub issue 153:
the Story UI's story-map.show, sent as cdd.restart ran, failed with UnknownPractice, since the session it opened held a
Stories practice of the classes the restart dropped).

cdd.restart no longer imports the code again in the process that serves (65060de0f): it starts a new server behind the
lane's front door, which answers every call from then on, so the call after the restart opens its session through the
new server's code, holding practices of the classes its tools know. A read the restart cuts off on the old server is
answered once more by the new one (front_door_heavy_spec). Heavy: a real front door and real cdd servers on a free port,
from a throwaway cdd home, restarted by the chat's own cdd.restart."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

from harness.mcp.spec_support import SpecChat, SpecServer, UserHome
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_GENERATE = "cdd_guidance.actions.generate.generate:Generate"
# How long the restart lets the server it replaces finish its calls here, in place of the person's thirty seconds.
_RESTART_WAIT_SECONDS = 1


with description("a call on a project with a session open, made before a restart and again after it") as self:
    with before.all:
        self.user_home = UserHome()
        self.user_home.enter()
        self.project = Path(SPEC_FOLDERS.made(prefix="mcp-call-before-restart-"))
        (self.project / ".git").mkdir()
        sessions = Sessions(self.project)
        sessions.opened.open(sessions.create("alpha", self.project), "")
        self.server = SpecServer((_GENERATE,))
        self.server.start()
        self.server.daemon.servers.restart_wait_seconds = _RESTART_WAIT_SECONDS
        self.chat = SpecChat(self.server, self.project)
        self.before = self.chat.answer("generate.generate", guidance="stories-story-map")
        self.server_before = self.server.daemon.front_door.status().back.pid
        self.chat.answer("cdd.restart")
        self.after = self.chat.answer("generate.generate", guidance="stories-story-map")
        self.server_after = self.server.daemon.front_door.status().back.pid

    with after.all:
        self.server.stop()
        self.user_home.leave()
        shutil.rmtree(self.project, ignore_errors=True)

    with it("should answer it after the restart from a session of the practices the restarted tools know"):
        expect(self.after).to(contain("story-map.md"))

    with it("should answer it after the restart as it did before"):
        expect(self.after).to(equal(self.before))

    with it("should answer it after the restart from a new server behind the lane's front door"):
        expect(self.server_after).not_to(equal(self.server_before))

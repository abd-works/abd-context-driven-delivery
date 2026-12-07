"""A chat's call that reaches the cdd server while it restarts: the host makes the call as it comes, from the code the
server ran until then, and holds it until the restart is done. The tools that answer it run on the code as it is now,
so the session the call opens must be one the restarted code made, holding practices of the classes those tools know.
Heavy: a restart imports the whole checkout again."""

import shutil
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, expect
from mamba import after, before, description, it

from harness.mcp.mcp_server import McpHost
from space.session import Sessions

# GitHub issue 153: the Story UI's story-map.show, sent as cdd.restart ran, failed with UnknownPractice, since the
# session it opened held a Stories practice of the class the restart dropped.
with description("a call made before a restart and answered after it, on a project with a session open") as self:
    with before.each:
        self.project = Path(tempfile.mkdtemp(prefix="mcp-call-before-restart-"))
        (self.project / ".git").mkdir()
        sessions = Sessions(self.project)
        sessions.opened.open(sessions.create("alpha", self.project), "")
        self.host = McpHost.from_refs(("cdd_guidance.actions.generate.generate:Generate",), repo=str(_REPO_ROOT), project=str(self.project))
        self.call = self.host.call_sent({"guidance": "stories-story-map"}, self.project, self.host.tool_request("generate.generate"))
        self.host.dispatch("cdd.restart", {})

    with after.each:
        shutil.rmtree(self.project, ignore_errors=True)

    with it("should answer it from a session of the practices the restarted tools know"):
        expect(self.host.answer(self.call)).to(contain("story-map.md"))

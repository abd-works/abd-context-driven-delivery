"""The story canvas rendered by a chat through a real cdd server, on the session the chat has open. The server serves
one UX practice of its own, which no session works in; the call reaches the UX practice of the chat's session. Heavy:
the spec starts a cdd server of its own, on its own port, from a throwaway ``~/.cdd``, and works on a throwaway
project, so it never reaches the person's server."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect, start_with  # noqa: E402
from mamba import after, before, description, it  # noqa: E402

from harness.mcp.spec_support import SpecChat, SpecServer  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402

_UX = "cdd_guidance.practices.ux.ux:Ux"
_SESSIONS = "space.session.sessions:Sessions"


with description("ux.render_story_canvas called by a chat through a cdd server") as self:
    with before.all:
        self.server = SpecServer((_UX, _SESSIONS))
        self.server.start()
        self.project = ThrowawayProject()
        (self.project.root / "ux").mkdir()
        (self.project.root / "ux" / "ux.json").write_text('{"name": "Shop", "screens": []}', encoding="utf-8")
        self.chat = SpecChat(self.server, self.project.root, "story-canvas-chat")
        self.chat.answer("sessions.switch", name="main")
        self.answer, self.error = self.chat.call("ux.render_story_canvas")

    with after.all:
        OPEN_PROJECTS.close_all()
        self.server.stop()

    with it("should render in the session the chat has open, so it stops on the session's missing pattern overlay"):
        expect(self.error).to(start_with("FixturesNotBuilt"))

    with it("should name the overlays of the chat's session when it stops"):
        expect(self.error).to(contain("No pattern the session overlays"))

    with it("should render nothing into the session's UX folder when it stops"):
        expect((self.project.root / "ux" / "design-canvas" / "version-1" / "project" / "canvas.json").exists()).to(equal(False))

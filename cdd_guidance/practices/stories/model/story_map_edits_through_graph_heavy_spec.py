"""A story map edit saved through the knowledge graph, called by a chat through a real cdd server as the Story UI calls
``story.rename`` and ``story.remove``: the save writes every file holding a node the edit changed, the story map, its
drawing, its thin slice and the story's scenarios file, each through the Render action's write path.

Heavy: the spec starts a cdd server of its own, on its own port, from a throwaway ``~/.cdd``, and edits a throwaway
project holding the snapshot of this repository's own story map (``fixtures/repository-story-map``), its thin slice and
one scenarios file, so it runs beside any other spec and never reaches the person's server.

Card e605f0e0bcc3 (Dash): before it, a rename on the map left the story's scenarios file and its old name behind, a
rename from the scenarios file left the map, the drawing and the thin slice behind, and a remove left the story in the
thin slice (Scout-6 and Scout-7 of the hardening round)."""
import shutil
import subprocess
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.spec_support import SpecChat, SpecServer
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject
from space.session.spec_support.copied_tree import copy_tree

_TOOLSETS = tuple(f"cdd_guidance.practices.stories.model.story_map:{name}" for name in ("StoryMap", "Epic", "Story", "Increment")) + (
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "space.session.sessions:Sessions",
)
_SNAPSHOT = Path(__file__).resolve().parent / "fixtures" / "repository-story-map"
_SUB_EPIC = "move-work-forward-from-chat-bar/work-fidelity-outputs-in-chat-bar/integrate-practice-content-editor-apps-in-chat-bar"
_SCENARIOS = f"story_tests/{_SUB_EPIC}/integrate_practice_content_editor_apps_in_chat_bar_story.test.md"
_MAP = ".context/story-map.md"
# The longest the server takes to draw the story map once a rename is answered.
_DRAWN_SECONDS = 20.0
_SESSION = ".sessions/checkout-flow/session.json"
# The tester's project of quill-02 as it was committed: a story map whose parts already carry identities, its drawing,
# drawn before the tester moved a story in the markdown alone, its thin slice, and the document one story's name links to.
_HAND_COPIED = Path(__file__).resolve().parent / "fixtures" / "hand-copied-story"


def _snapshot_project() -> ThrowawayProject:
    """A throwaway project holding the repository's story map snapshot, its thin slice and one scenarios file."""
    project = ThrowawayProject()
    for source, file in ((_SNAPSHOT / "story-map.md", _MAP), (_SNAPSHOT / "thin-slice.md", ".context/thin-slice.md"), (_SNAPSHOT / "chat-bar-scenarios.md", _SCENARIOS)):
        (project.root / file).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, project.root / file)
    return project


def _part(shown: dict, name: str) -> dict:
    """The file and path of the part called name on the map shown, which its tools name it by."""
    waiting = [*shown["epics"], *shown.get("increments", [])]
    while waiting:
        part = waiting.pop(0)
        if part.get("name") == name and part.get("read_path"):
            return {"file": shown["file"], "read_path": part["read_path"]}
        waiting.extend(child for key in ("epics", "stories", "scenarios") for child in part.get(key, []))
    raise LookupError(name)


def _written_by_then(project: ThrowawayProject, file: str, seconds: float = _DRAWN_SECONDS) -> str:
    """The text of file once the server has written it, or empty when it has not within seconds: a drawing is written
    after the edit's call is answered (*WritesAfterAnswer*), so it appears a moment after the answer."""
    path, until = project.root / file, time.monotonic() + seconds
    while not path.is_file() and time.monotonic() < until:
        time.sleep(0.1)
    return path.read_text(encoding="utf-8") if path.is_file() else ""


def _lines_naming(project: ThrowawayProject, file: str, name: str) -> list[str]:
    return [line for line in (project.root / file).read_text(encoding="utf-8").splitlines() if name in line]


with description("A story map edit called through a cdd server, saved through the knowledge graph") as self:
    with before.all:
        self.server = SpecServer(_TOOLSETS)
        self.server.start()

    with after.all:
        OPEN_PROJECTS.close_all()
        self.server.stop()

    with context("renaming a story on the story map, its drawing chosen and its scenarios file beside it"):
        with before.all:
            self.project = _snapshot_project()
            chat = SpecChat(self.server, self.project.root)
            chat.answer("sessions.switch", name="checkout-flow", create=True)
            chat.answer("fidelity-session-output.choose_format", session=_SESSION, practice="stories", fidelity="story_map", format="drawio", is_chosen=True)
            self.renamed, self.error = chat.call("story.rename", **_part(chat.answer("story-map.show", file=_MAP), "Trace Story Through Artifacts"), name="Follow Story Through Artifacts")

        with it("should answer the rename"):
            expect(self.error).to(equal(""))

        # A rename links a story that links nowhere to the scenarios file the graph holds for it (ea481c6a0).
        with it("should rename the story on the story map, linked to its scenarios file"):
            expect(_lines_naming(self.project, _MAP, "Story Through Artifacts")).to(equal([f"#### (S) Person --> [Follow Story Through Artifacts](../{_SCENARIOS}#story-follow-story-through-artifacts)"]))

        with it("should rename the story's heading in its scenarios file"):
            expect(len([line for line in _lines_naming(self.project, _SCENARIOS, "Follow Story Through Artifacts") if line.startswith("## Story: ")])).to(equal(1))

        with it("should rename the story in the thin slice"):
            expect(_lines_naming(self.project, ".context/thin-slice.md", "Story Through Artifacts")).to(equal(["- *Follow Story Through Artifacts*"]))

        with it("should draw the story under its new name"):
            expect(_written_by_then(self.project, ".context/story-map.drawio")).to(contain("Follow Story Through Artifacts"))

    with context("removing a story an increment delivers"):
        with before.all:
            self.project = _snapshot_project()
            chat = SpecChat(self.server, self.project.root)
            chat.answer("sessions.switch", name="checkout-flow", create=True)
            self.removed, self.error = chat.call("story.remove", **_part(chat.answer("story-map.show", file=_MAP), "Deploy Story UI App With Board State"))

        with it("should answer the remove"):
            expect(self.error).to(equal(""))

        with it("should take the story off the story map"):
            expect(_lines_naming(self.project, _MAP, "Deploy Story UI App With Board State")).to(equal([]))

        with it("should take the story out of the thin slice"):
            expect(_lines_naming(self.project, ".context/thin-slice.md", "Deploy Story UI App With Board State")).to(equal([]))

    # Exploratory testing, quill-02: a story copied by hand and named again is a part of its own, found by its own path.
    with context("showing a story map one of whose stories was copied by hand under a new name"):
        with before.all:
            self.project = ThrowawayProject()
            copy_tree(_HAND_COPIED, self.project.root, dirs_exist_ok=True)
            # A git repository, as the tester's project was: the graph reads again only the files changed since.
            for command in (["init", "-q"], ["add", "-A"], ["-c", "user.email=spec@cdd", "-c", "user.name=spec", "commit", "-qm", "map"]):
                subprocess.run(["git", *command], cwd=self.project.root, check=True)
            chat = SpecChat(self.server, self.project.root)
            chat.answer("fidelity-session-output.choose_format", session=".sessions/main/session.json", practice="stories", fidelity="story_map", format="drawio", is_chosen=True)
            chat.answer("story-map.show", file=_MAP)
            heading = "### (S) Customer --> Cancel Order By Hand"
            written = (self.project.root / _MAP).read_text(encoding="utf-8")
            (self.project.root / _MAP).write_text(written.replace(heading, heading + "\n" + heading.replace("By Hand", "Copy")), encoding="utf-8")
            chat.answer("story-map.show", file=_MAP)
            self.copy = _part(chat.answer("story-map.show", file=_MAP), "Cancel Order Copy")
            self.renamed, self.error = chat.call("story.rename", **self.copy, name="Cancel Part Two")

        with it("should rename the copy in the file"):
            expect(_lines_naming(self.project, _MAP, "Cancel Part Two")).to(equal(["### (S) Customer --> Cancel Part Two"]))

        with it("should rename the copy by its path"):
            expect(self.error).to(equal(""))

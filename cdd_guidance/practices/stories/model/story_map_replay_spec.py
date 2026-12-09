"""A story map whose session's Change Log keeps a new story when a cdd server starts on it: the story is made once,
whether its file already held it or not, since each format's position in the log says what it holds."""

import json
import sys
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, NodeChange  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

SESSION = "replay-new-story"
STORY_MAP = ".context/story-map.md"
STORY_MAP_TEXT = "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n"
WITH_GIFT_CARD = STORY_MAP_TEXT + "### (S) Shopper --> Add Gift Card\n"
TOOLSETS = ("space.session.sessions:Sessions", "harness.graph.graph:Graph", "cdd_guidance.practices.stories.model.story_map:StoryMap", "cdd_guidance.practices.stories.model.story_map:Epic")
NEW_STORY = NodeChange("cdd_guidance.practices.stories.model.story_map.Epic", "sell-books/fill-cart", STORY_MAP, "new_story", {"name": "Add Gift Card", "actor": "Shopper"}, position=5, node_name="Fill Cart")


def started(map_text: str, markdown_passed: int) -> tuple[Path, dict]:
    """A cdd server started on a project holding map_text, whose log keeps the new story as change 5 and markdown at
    markdown_passed, and the story map it shows."""
    root = ThrowawayProject().root
    (root / ".git").mkdir()
    session = root / ".sessions" / SESSION
    session.mkdir(parents=True)
    (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
    (root / STORY_MAP).parent.mkdir(parents=True)
    (root / STORY_MAP).write_text(map_text, encoding="utf-8")
    lines = [json.dumps({"last": 4}), NEW_STORY.line, json.dumps({"format": "markdown", "passed": markdown_passed})]
    (session / CHANGE_LOG_FILE_NAME).write_text("\n".join(lines) + "\n", encoding="utf-8")
    server = ProjectToolsets(project=root)
    server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
    server.invoke("sessions.switch", {"name": SESSION, "create": True})
    return root, json.loads(json.dumps(server.invoke("story-map.show", {"file": STORY_MAP}), default=data_of))


def stories_shown(shown: dict) -> list[str]:
    return [story["name"] for epic in shown["epics"] for sub in epic.get("epics", []) for story in sub.get("stories", [])]


with description("a story map whose Change Log keeps a new story when the server starts") as self:
    with context("that the story map's file already holds, markdown having passed it"):
        with before.all:
            self.root, self.shown = started(WITH_GIFT_CARD, 5)

        with it("should show the story once"):
            expect(stories_shown(self.shown)).to(equal(["Add Book", "Add Gift Card"]))

        with it("should leave the file holding the story once"):
            expect((self.root / STORY_MAP).read_text(encoding="utf-8")).to(equal(WITH_GIFT_CARD))

    with context("that no format wrote before the server stopped"):
        with before.all:
            self.root, self.shown = started(STORY_MAP_TEXT, 4)

        with it("should show the story once"):
            expect(stories_shown(self.shown)).to(equal(["Add Book", "Add Gift Card"]))

        with it("should write the story's heading once in the file"):
            expect((self.root / STORY_MAP).read_text(encoding="utf-8").count("Add Gift Card")).to(equal(1))

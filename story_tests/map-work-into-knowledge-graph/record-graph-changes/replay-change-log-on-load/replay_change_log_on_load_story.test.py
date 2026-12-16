from __future__ import annotations

import json
from pathlib import Path

from expects import contain, equal, expect, raise_error

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, ChangeLogUnreadable, NodeChange  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, but_, given, scenario, story, then, when  # noqa: E402

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Record Graph Changes
# Map: ../../../../.context/story-map.md
# Scenarios: replay_change_log_on_load_story.test.md#story-replay-change-log-on-load

SESSION = "replay-log"
STORY_MAP = ".context/story-map.md"
STORY_MAP_TEXT = """# (E) Sell Books
## (E) Fill Cart
### (S) Shopper --> Add Book
### (S) Shopper --> Remove Book
"""
TOOLSETS = (
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)
# The rename a chat made as change 5, kept in the log before any format wrote it, as a server stopped between keeping
# a change and writing it leaves it.
RENAME = NodeChange("cdd_guidance.practices.stories.model.story_map.Story", "sell-books/fill-cart/add-book", STORY_MAP, "rename", {"name": "Add One Book"}, position=5, node_name="Add Book")


class StoppedProject:
    """A throwaway project a cdd server stopped on: its story map, and its session's Change Log holding the changes up
    to position 4, which every format and the saved graph hold, and the changes written after them."""

    def __init__(self, kept_after: list[str]) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        self.session = self.root / ".sessions" / SESSION
        self.session.mkdir(parents=True)
        (self.session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        (self.root / STORY_MAP).parent.mkdir(parents=True)
        (self.root / STORY_MAP).write_text(STORY_MAP_TEXT, encoding="utf-8")
        held = [json.dumps({"last": 4}), json.dumps({"format": "markdown", "passed": 4})]
        self.log.write_text("\n".join([*held, *kept_after]) + "\n", encoding="utf-8")
        self.server: ProjectToolsets | None = None

    @property
    def log(self) -> Path:
        return self.session / CHANGE_LOG_FILE_NAME

    def started(self) -> dict:
        """A cdd server started on the project, opening its session, and the story map it shows, which loads the graph."""
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        return json.loads(json.dumps(self.server.invoke("story-map.show", {"file": STORY_MAP}), default=data_of))

    @property
    def kept_log(self) -> Path:
        """Where the checkout's one graph keeps its Change Log once it loads, beside its saved graph in .sessions/main:
        the log the session kept in its own folder is moved there as it is (CDR 0007 of harness/graph, section 3)."""
        return self.root / ".sessions" / "main" / CHANGE_LOG_FILE_NAME

    def lines_at(self, position: int) -> list[str]:
        """The changes the graph's log keeps at position."""
        return [line for line in self.kept_log.read_text(encoding="utf-8").splitlines() if line.strip() and json.loads(line).get("position") == position]


def story_names(shown: dict) -> list[str]:
    names, pending = [], list(shown["epics"])
    while pending:
        epic = pending.pop(0)
        names += [held["name"] for held in epic.get("stories", [])]
        pending += epic.get("epics", []) + epic.get("sub_epics", [])
    return names


# Story: Replay Change Log On Load
# Actor: Knowledge Graph
with story("Replay Change Log On Load"):
    with scenario("Changes after the saved position are replayed when the graph loads"):
        with given("the saved graph holds the changes up to position 4"):
            pass
        with and_("the Change Log holds change 5, the rename of Add Book to Add One Book"):
            self.project = StoppedProject([RENAME.line])
        with when("the Graph loads from the session's folder"):
            # Graph.load -> GraphReads.current (the files as they are now) -> Graph.replayed_from_log
            #   -> ChangeLog.after(position of each active format) -> NodeChange.replay_on(graph) -> PersistentNode.replay
            self.shown = self.project.started()
        with then("the story map holds the story Add One Book"):
            expect((story_names(self.shown), (self.project.root / STORY_MAP).read_text(encoding="utf-8"))).to(equal((["Add One Book", "Remove Book"], STORY_MAP_TEXT.replace("Add Book", "Add One Book"))))
        with and_("the Change Log still holds change 5 once, not twice"):
            expect(len(self.project.lines_at(5))).to(equal(1))

    with scenario("A log line that does not parse is refused naming the file and the position before it"):
        with given("the Change Log ends with a line cut short after change 5"):
            self.project = StoppedProject([RENAME.line, RENAME.at(6).line[:40]])
        with when("the Graph loads from the session's folder"):
            self.loading = self.project.started
        with then("the load is refused, naming change-log.jsonl and position 5"):
            expect(self.loading).to(raise_error(ChangeLogUnreadable, contain(CHANGE_LOG_FILE_NAME) & contain("after position 5")))
        with but_("no change after position 5 is replayed"):
            expect((self.project.root / STORY_MAP).read_text(encoding="utf-8")).to(equal(STORY_MAP_TEXT))

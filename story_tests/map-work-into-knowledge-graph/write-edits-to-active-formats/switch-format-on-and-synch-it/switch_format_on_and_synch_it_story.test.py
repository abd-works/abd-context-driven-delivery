from __future__ import annotations

import json
import sys
from pathlib import Path

from expects import contain, equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, but_, given, scenario, story, then, when  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from node_edit_examples import STORY_MAP, STORY_MAP_TEXT  # noqa: E402

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: switch_format_on_and_synch_it_story.test.md#story-switch-format-on-and-synch-it
#
# The domain tier of the story: the badges as story-map.show answers them, and the drawing as the tools write it. The
# markdown rows, and the same badges in a real browser, are in switch-format-on-and-synch-it.story.ui_e2e_spec.py.

SESSION = "switch-format"
SESSION_FILE = f".sessions/{SESSION}/session.json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)
STORY_MAP_DRAWING = ".context/story-map.drawio"
ADD_BOOK = "sell-books/fill-cart/add-book"
REMOVE_BOOK = "sell-books/fill-cart/remove-book"


class FormatsProject:
    """A throwaway project holding a story map and the drawing its drawio format renders of it, with markdown and drawio
    chosen for the story map's fidelity, whose tools run on a cdd server's toolsets as the Story UI calls them."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        formats = Stories().formats
        drawn = formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(STORY_MAP_TEXT))
        for path, written in ((STORY_MAP, STORY_MAP_TEXT), (STORY_MAP_DRAWING, drawn)):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        for format in ("markdown", "drawio"):
            self.choose(format, True)

    def choose(self, format: str, is_chosen: bool) -> None:
        """Switch format on or off for the story map's fidelity, as the Story UI's badge does."""
        self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "stories", "fidelity": "story_map", "format": format, "is_chosen": is_chosen})

    def call(self, tool: str, **arguments: str) -> dict:
        """tool called as the Story UI calls it."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool)))
        return json.loads(json.dumps(answered, default=data_of))

    def badge(self, format: str) -> dict:
        """The badge the Story UI shows for format, as story-map.show answers it."""
        return next(state for state in self.call("story-map.show", file=STORY_MAP)["format_states"] if state["format"] == format)

    @property
    def drawn(self) -> str:
        return (self.root / STORY_MAP_DRAWING).read_text(encoding="utf-8")

    def cells_named(self, name: str) -> int:
        """How many cells of the drawing show name: a cell that links to its node keeps its words as its label."""
        return sum(self.drawn.count(f'{words}="{name}"') for words in ("value", "label"))


# Story: Switch Format On And Synch It
# Actor: Person
with story("Switch Format On And Synch It"):
    with scenario("Switching a format on writes every change it missed"):
        with given("the drawio format is off for the story map"):
            self.project = FormatsProject()
            self.project.choose("drawio", False)
        with and_("the Change Log holds 2 changes the drawio format has not passed"):
            self.project.call("story.rename", file=STORY_MAP, read_path=ADD_BOOK, name="Add One Book")
            self.project.call("story.rename", file=STORY_MAP, read_path=REMOVE_BOOK, name="Remove One Book")
        with when("the Person switches the drawio format on in the Story UI"):
            # Person -> story-map.activate_format("drawio") -> FidelitySessionOutput.choose_format -> Graph.synch
            #   -> Graph._synched(FidelityFormat stories/story_map/drawio) -> DrawingsCaughtUp.draw_next()
            #   -> DrawnAgain.caught_up(...) -> ChangeLog.wrote(stories/story_map/drawio, position)
            self.project.call("story-map.activate_format", file=STORY_MAP, format="drawio")
        with then(".context/story-map.drawio holds both changes"):
            expect([self.project.cells_named(name) for name in ("Add One Book", "Remove One Book", "Add Book", "Remove Book")]).to(equal([1, 1, 0, 0]))
        with and_("the drawio badge shows caught up"):
            expect((self.project.badge("drawio")["active"], self.project.badge("drawio")["behind"])).to(equal((True, 0)))

    with scenario("Each format's badge shows how far it has written | whiteboard | off and 3 changes behind | grey | 3"):
        with given("the whiteboard format is off and 3 changes behind"):
            self.project = FormatsProject()
            for path, name in ((ADD_BOOK, "Add One Book"), (REMOVE_BOOK, "Remove One Book"), (f"{ADD_BOOK.rsplit('/', 1)[0]}/add-one-book", "Add Book")):
                self.project.call("story.rename", file=STORY_MAP, read_path=path, name=name)
        with when("the Person opens the story map in the Story UI"):
            # Person -> story-map.show -> StoryMap.format_states -> ChangeLog.state_of(stories/story_map/whiteboard, active)
            self.badge = self.project.badge("claude_artifact")
        with then("the whiteboard badge is grey and shows 3"):
            expect((self.badge["active"], self.badge["behind"])).to(equal((False, 3)))

    with scenario("Switching a caught-up format off keeps its place in the log"):
        with given("the drawio format is active and caught up"):
            self.project = FormatsProject()
            self.drawn = self.project.drawn
        with when("the Person switches the drawio format off"):
            self.project.choose("drawio", False)
        with and_("the Person renames Add Book to Add One Book"):
            # Person -> story.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> no fidelity of the node has drawio switched on, so nothing passes stories/story_map/drawio
            self.project.call("story.rename", file=STORY_MAP, read_path=ADD_BOOK, name="Add One Book")
        with then("the drawio badge is grey and shows 1"):
            expect((self.project.badge("drawio")["active"], self.project.badge("drawio")["behind"])).to(equal((False, 1)))
        with but_(".context/story-map.drawio is not written"):
            expect(self.project.drawn).to(equal(self.drawn))

    with scenario("A synch that fails leaves the format red with its reason"):
        with given("the drawio format is off and 2 changes behind"):
            self.project = FormatsProject()
            self.project.choose("drawio", False)
            for path, name in ((ADD_BOOK, "Add One Book"), (REMOVE_BOOK, "Remove One Book")):
                self.project.call("story.rename", file=STORY_MAP, read_path=path, name=name)
        with and_(".context/story-map.drawio cannot be written"):
            (self.project.root / STORY_MAP_DRAWING).write_text("not a drawing", encoding="utf-8")
        with when("the Person switches the drawio format on"):
            self.project.call("story-map.activate_format", file=STORY_MAP, format="drawio")
        with then("the drawio badge is red, its tooltip naming the error"):
            expect(self.project.badge("drawio")["failure"]).to(contain("cannot be read"))
        with and_("the Change Log keeps both changes"):
            expect(self.project.badge("drawio")["behind"]).to(equal(2))

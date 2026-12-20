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
# The domain tier of the story: each format's chip as the session's guidance selection answers it, which the guidance
# panel draws, and the drawing as the tools write it. The markdown rows, and the same chips in a real browser, are in
# switch-format-on-and-synch-it.story.ui_e2e_spec.py.

SESSION = "switch-format"
SESSION_FILE = f".sessions/{SESSION}/session.json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.session:Session",
    "harness.guidance.session_stages:Stage",
    "harness.guidance.practice:Practice",
    "harness.guidance.formats:Formats",
    "space.session.practices.rules_chosen:SessionRulesChosen",
    "space.session.practices.files_filter:FilesFilter",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)
STORY_MAP_DRAWING = ".context/story-map.drawio"
ADD_BOOK = "sell-books/fill-cart/add-book"
REMOVE_BOOK = "sell-books/fill-cart/remove-book"


class FormatsProject:
    """A throwaway project holding a story map and the drawing its drawio format renders of it, with the markdown and
    the diagram chosen for the story map's fidelity, whose tools run on a cdd server's toolsets as the guidance panel and
    the Story UI call them."""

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
        for label in ("markdown", "diagram"):
            self.switch(label, True)

    def switch(self, label: str, is_chosen: bool) -> None:
        """Switch the format group called label on or off, as a press on its chip in the guidance panel does."""
        if self.chip(label)["is_chosen"] != is_chosen:
            self.call("formats.enable", session=SESSION_FILE, name=label, is_enabled=is_chosen)

    def diagram_off(self) -> None:
        self.switch("diagram", False)

    def call(self, tool: str, **arguments: object) -> dict:
        """tool called as the Story UI calls it."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool)))
        return json.loads(json.dumps(answered, default=data_of))

    def chip(self, label: str) -> dict:
        """The chip the guidance panel shows for the format called label, as session.guidance_selection answers the
        session's formats: whether it is on, and how far its fidelity's format furthest behind is, with what failed."""
        formats = self.call("session.guidance_selection", session=SESSION_FILE)["formats"]
        named = [format for format in formats["every"] if format["name"] == label]
        return {"is_chosen": label in formats["enabled"], "behind": max((format["behind"] for format in named), default=0), "failure": next((format["failure"] for format in named if format["failure"]), "")}

    def press_count(self, label: str) -> dict:
        """A press on the count of the chip of the format group called label, as the guidance panel sends it."""
        return self.call("formats.synch", session=SESSION_FILE, name=label)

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
            self.project.diagram_off()
        with and_("the Change Log holds 2 changes the drawio format has not passed"):
            self.project.call("story.rename", file=STORY_MAP, read_path=ADD_BOOK, name="Add One Book")
            self.project.call("story.rename", file=STORY_MAP, read_path=REMOVE_BOOK, name="Remove One Book")
        with when("the Person presses the count on the diagram format's chip in the guidance panel"):
            # Person -> formats.synch("diagram") -> Formats.synch -> Formats.enable("diagram")
            #   -> Graph.synch -> Graph._synched(FidelityFormat stories/story_map/drawio) -> DrawingsCaughtUp.draw_next()
            #   -> DrawnAgain.caught_up(...) -> ChangeLog.wrote(stories/story_map/drawio, position)
            self.project.press_count("diagram")
        with then(".context/story-map.drawio holds both changes"):
            expect([self.project.cells_named(name) for name in ("Add One Book", "Remove One Book", "Add Book", "Remove Book")]).to(equal([1, 1, 0, 0]))
        with and_("the diagram format's chip shows no count"):
            chip = self.project.chip("diagram")
            expect((chip["is_chosen"], chip["behind"], chip["failure"])).to(equal((True, 0, "")))

    with scenario("Each format's chip shows how far it has written | diagram | off and 3 changes behind | grey | 3"):
        with given("the diagram format is off and 3 changes behind"):
            self.project = FormatsProject()
            self.project.diagram_off()
            for path, name in ((ADD_BOOK, "Add One Book"), (REMOVE_BOOK, "Remove One Book"), (f"{ADD_BOOK.rsplit('/', 1)[0]}/add-one-book", "Add Book")):
                self.project.call("story.rename", file=STORY_MAP, read_path=path, name=name)
        with when("the Person opens the guidance panel"):
            # Person -> session.guidance_selection -> GuidanceSelection.formats -> Format.behind
            #   -> Graph.format_state(stories/story_map/drawio, active) -> ChangeLog.state_of
            self.chip = self.project.chip("diagram")
        with then("the diagram format's chip shows 3, grey"):
            expect((self.chip["is_chosen"], self.chip["behind"])).to(equal((False, 3)))

    with scenario("Switching a caught-up format off keeps its place in the log"):
        with given("the drawio format is active and caught up"):
            self.project = FormatsProject()
            self.drawn = self.project.drawn
        with when("the Person switches the diagram format off in the guidance panel"):
            # Person -> formats.enable("diagram", False) -> Formats.enable
            self.project.call("formats.enable", session=SESSION_FILE, name="diagram", is_enabled=False)
        with and_("the Person renames Add Book to Add One Book"):
            # Person -> story.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> no fidelity of the node has drawio switched on, so nothing passes stories/story_map/drawio
            self.project.call("story.rename", file=STORY_MAP, read_path=ADD_BOOK, name="Add One Book")
        with then("the diagram format's chip is grey and shows *1*"):
            chip = self.project.chip("diagram")
            expect((chip["is_chosen"], chip["behind"])).to(equal((False, 1)))
        with but_(".context/story-map.drawio is not written"):
            expect(self.project.drawn).to(equal(self.drawn))

    with scenario("A synch that fails leaves the format red with its reason"):
        with given("the drawio format is off and 2 changes behind"):
            self.project = FormatsProject()
            self.project.diagram_off()
            for path, name in ((ADD_BOOK, "Add One Book"), (REMOVE_BOOK, "Remove One Book")):
                self.project.call("story.rename", file=STORY_MAP, read_path=path, name=name)
        with and_(".context/story-map.drawio cannot be written"):
            (self.project.root / STORY_MAP_DRAWING).write_text("not a drawing", encoding="utf-8")
        with when("the Person presses the count on the diagram format's chip in the guidance panel"):
            self.project.press_count("diagram")
        with then("the diagram format's chip is red, its tooltip naming the error"):
            expect(self.project.chip("diagram")["failure"]).to(contain("cannot be read"))
        with and_("the Change Log keeps both changes"):
            expect(self.project.chip("diagram")["behind"]).to(equal(2))

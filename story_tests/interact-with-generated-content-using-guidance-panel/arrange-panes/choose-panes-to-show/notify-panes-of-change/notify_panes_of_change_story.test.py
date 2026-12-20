from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests").parent))
sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import MAP, ONE_BOOK, STORY
from harness.windows.windows import CHILD, PARENT, SELECTION, Windows
from knowledge_graph_page import SESSION_NAME, KnowledgeGraphPage
from story_test import and_, background, but_, given, scenario, story, then, when
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, whose steps the board reads

# Each step makes the calls the guidance page and its panes make of the cdd server, on the Bookshop the Knowledge Graph's
# story tests share (knowledge_graph_page.py), whose story Add Book To Cart stands in for Toggle Formats. A filter reaches
# every pane as the session's guidance selection, which each page holds one call open on (session.guidance_selection_after)
# and the guidance page hands the Story UI it frames (GuidanceSelection.shows_scenarios, MapFramed); a selection reaches
# the panes that follow the parent through the windows hub (Windows.publish, since_each); an edit reaches every pane as
# the change log's news, which the guidance page holds one call open on (session.graph_changes_after) and hands the Story
# UI (FRAMED_GRAPH_CHANGES). What each pane draws of the news is its page's: the Knowledge Graph's tree is read here as the
# pane reads it (session.graph_trees), the Story UI's map as story-map.show answers it. Walked by hand on the live page
# on 2026-12-19 at 5dc622551 (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/notify-panes-of-change).

STANDS_IN = "Add Book To Cart"
RENAMED = "Choose Formats To Show"
FILE_EXPLORER = "file-explorer-1"
GRAPH = "knowledge-graph-1"


class Clock:
    """The hub's clock, which stands still: no window goes quiet."""

    def __call__(self) -> float:
        return 0.0


def stages_on(selection: dict) -> list[str]:
    return [stage["name"] for stage in selection["stages"] if stage["enabled"]]

# Epic: Choose Panes To Show
# Orders: 0.9.12.2.3

# Story: Notify Panes Of Change
# Actor: Guidance Panel
# Kind: system
# | Three changes reach the panes: a filter, a selection, and an edit to the graph.
with story("Notify Panes Of Change"):
    with scenario("Tell every pane when a filter changes"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = KnowledgeGraphPage()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [filtered to Discovery](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/filtered-to-discovery) is open, showing only Discovery work, with Stories and Clean Engineering on"):
            # The Bookshop shows Discovery and Specification; the stage chip pressed once leaves Discovery alone.
            self.page.answered("session-stage.enable", session=SESSION_NAME, stage="specification", is_enabled=False)
            self.selection = self.page.answered("session.guidance_selection", session=SESSION_NAME)
            expect(stages_on(self.selection)).to(equal(["discovery"]))
        with and_("the Story UI [pane](../../../../harness/panes/.context/panes-model.md#pane) is on"):
            # The guidance page hands the Story UI it frames whether the stages chosen show scenarios (MapFramed).
            expect(self.selection["shows_scenarios"]).to(equal(False))
        with and_("the Knowledge Graph app is on"):
            self.windows = Windows.load(self.page.root)
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
            self.hub_version = self.windows.version
            self.page.shown = self.page.tree()
            expect(self.page.under(STANDS_IN)).not_to(contain("Add one book"))
        with when("the Person turns the Specification stage on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel), changing the [session](../../../../space/session/.context/session-model.md#session)'s filter"):
            self.version = self.selection["version"]
            self.page.answered("session-stage.enable", session=SESSION_NAME, stage="specification", is_enabled=True)
            # Each page holds one call open past the version it drew; told, the Knowledge Graph reads its tree again and
            # the guidance page hands the Story UI whether scenarios now show.
            self.told = [self.page.answered("session.guidance_selection_after", session=SESSION_NAME, version=self.version) for _pane in ("Story UI", "Knowledge Graph")]
            self.page.shown = self.page.tree()
        with then("the [session](../../../../space/session/.context/session-model.md#session) tells the Story UI and the Knowledge Graph app once each that its filter changed"):
            # The press raised the version once, so each page's call past the version it drew is answered once.
            expect([each["version"] for each in self.told]).to(equal([self.version + 1, self.version + 1]))
        with and_("the Story UI and the Knowledge Graph app each show Discovery and Specification work, the two stages now on"):
            expect((stages_on(self.told[0]), self.told[0]["shows_scenarios"], "Add one book" in self.page.under(STANDS_IN))).to(equal((["discovery", "specification"], True, True)))
        with but_("the Story UI and the Knowledge Graph app send each other nothing"):
            expect(self.windows.version).to(equal(self.hub_version))
            self.page.leave()
    with scenario("Tell the following panes when the parent selects"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = KnowledgeGraphPage()
            self.windows = Windows(clock=Clock())
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on"):
            # The Bookshop's session is open with Stories on, as graph-fixes is.
            expect(self.page.answered("story-map.show", file=MAP)["epics"]).not_to(equal([]))
        with and_("the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on"):
            self.windows.join(FILE_EXPLORER, "file-explorer", "File Explorer")
        with and_("the Knowledge Graph app is on"):
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
        with and_("the Knowledge Graph app is the parent"):
            self.windows.choose_sync(GRAPH, PARENT)
        with and_("the File Explorer is synchronized with it"):
            self.windows.choose_sync(FILE_EXPLORER, CHILD)
            self.since = self.windows.version
        with when("the Person selects the story Toggle Formats in the Knowledge Graph app, the parent [pane](../../../../harness/panes/.context/panes-model.md#pane)"):
            # ChosenInPanes.chooseIn: the pane that drives says the node pressed and the lines of each file that hold it.
            self.node_id = self.page.answered("story.show", file=MAP, read_path=STORY)["node_id"]
            ranges = self.page.answered("session.graph_node_ranges", session=SESSION_NAME, node_id=self.node_id, paths=[MAP])
            self.chosen = {"nodeIds": [self.node_id], "files": [{"path": each["path"], "start": each["start_line"], "end": each["end_line"], "nodeId": self.node_id} for each in ranges]}
            self.windows.publish(GRAPH, SELECTION, json.dumps(self.chosen))
            self.told = [json.loads(message.payload) for message in self.windows.since_each({FILE_EXPLORER: self.since})[FILE_EXPLORER] if message.topic == SELECTION]
        with then("the [session](../../../../space/session/.context/session-model.md#session)'s selection holds Toggle Formats, and the session tells the File Explorer once that its selection changed"):
            expect([each["nodeIds"] for each in self.told]).to(equal([[self.node_id]]))
        with and_("the File Explorer marks `.context/story-map.md`, the file that holds Toggle Formats"):
            # The File Explorer marks each file the selection names (FilesPage, files: path).
            expect([each["path"] for each in self.told[0]["files"]]).to(equal([MAP]))
            self.page.leave()
    with scenario("Tell every pane when the graph is edited"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = KnowledgeGraphPage()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes) is open, with Stories and Clean Engineering on"):
            expect(self.page.answered("story-map.show", file=MAP)["epics"]).not_to(equal([]))
        with and_("the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, showing `.context/story-map.md`"):
            expect(self.page.text(MAP)).to(contain(STANDS_IN))
        with and_("the Story UI is on, showing the story Toggle Formats"):
            expect(self.page.story_editor()).to(contain(STANDS_IN))
        with and_("the Knowledge Graph app is on, showing the story Toggle Formats"):
            self.page.shown = self.page.tree()
            expect(self.page.names()).to(contain(STANDS_IN))
            self.position = self.page.answered("session.graph_changes_after", session=SESSION_NAME, position=-1)["position"]
        with when("the Person renames the story Toggle Formats to Choose Formats To Show in the story map"):
            self.page.answered("story.rename", file=MAP, read_path=STORY, name=RENAMED)
            # The guidance page holds one call open on the change log for its panes and hands it to the Story UI it frames,
            # the File Explorer's page one of its own; each is answered from the position it drew. Told, the Knowledge
            # Graph reads again the entries the changed paths sit in, and the Story UI its map.
            self.told = [self.page.answered("session.graph_changes_after", session=SESSION_NAME, position=self.position)["changed"] for _page in ("guidance page", "File Explorer")]
            self.page.shown = self.page.tree()
            self.story_ui = self.page.story_editor()
        with then("the [session](../../../../space/session/.context/session-model.md#session) tells the File Explorer, the Story UI and the Knowledge Graph app once each that the graph changed"):
            expect([[(each["path"], MAP in each["files"]) for each in changed] for changed in self.told]).to(equal([[(STORY, True)], [(STORY, True)]]))
        with and_("the Story UI and the Knowledge Graph app show the story as Choose Formats To Show"):
            expect((RENAMED in self.story_ui, RENAMED in self.page.names(), STANDS_IN in self.page.names())).to(equal((True, True, False)))
            self.page.leave()

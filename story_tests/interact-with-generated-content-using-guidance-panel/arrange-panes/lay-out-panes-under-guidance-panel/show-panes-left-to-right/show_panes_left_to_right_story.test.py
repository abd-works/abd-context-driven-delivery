from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect

from guidance_page_project import GuidancePageProject
from harness.installation.json_file import JsonFile
from harness.mcp.cdd_home import CddHome
from harness.panes.panes import PANE_LAYOUTS_FILE
from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Lay Out Panes Under Guidance Panel
# Orders: 0.9.12.1.2

# Story: Show Panes Left To Right
# Actor: Person
with story("Show Panes Left To Right"):
    with scenario("Show every pane the page has when nobody chose which are on"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = GuidancePageProject()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on"):
            # The page opened on graph-fixes' checkout names it in every call (GuidancePanel.openSessionOf); the panes are the repo's.
            self.page_on = Path(self.page.ask(self.page.worktree, "sessions.show")["open_session"]["root"])
            expect(self.page_on).to(equal(self.page.worktree))
        with but_("nobody has turned a [pane](../../../../harness/panes/.context/panes-model.md#pane) on or off on that repo's [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)"):
            # PaneLayout keeps each repo's panes in the CDD home's pane layouts file, by the folder of its main clone: none here.
            expect(JsonFile(CddHome().folder / PANE_LAYOUTS_FILE).read().get(str(self.page.repository))).to(equal(None))
        with when("the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)"):
            # GuidancePanel.readPanes -> PaneLayout.show
            self.shown = self.page.ask(self.page_on, "pane-layout.show")["panes"]
        with then("the Knowledge Graph app, the File Explorer, the Content Viewer and the Node Editor show below the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) from left to right"):
            expect([pane["title"] for pane in self.shown if pane["is_on"]]).to(equal(["Knowledge Graph", "File Explorer", "Content Viewer", "Node Editor"]))
        with and_("the CDD Kanban, the Story UI and the Story Explorer, whose UIs the page does not have yet, are off"):
            expect([(pane["title"], pane["is_in_app"]) for pane in self.shown if not pane["is_on"]]).to(equal([("CDD Kanban", False), ("Story UI", False), ("Story Explorer", False)]))
    with scenario("Keep each pane in its own place in the row whenever it was turned on"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = GuidancePageProject()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, with Stories and Clean Engineering on"):
            # The page opened on graph-fixes' checkout names it in every call (GuidancePanel.openSessionOf); the panes are the repo's.
            self.page_on = Path(self.page.ask(self.page.worktree, "sessions.show")["open_session"]["root"])
            expect(self.page_on).to(equal(self.page.worktree))
        with and_("the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) is on"):
            self.page.ask(self.page_on, "pane.turn_on", {"pane": "knowledge-graph", "is_on": True})
        with and_("the Content Viewer is on"):
            self.page.ask(self.page_on, "pane.turn_on", {"pane": "content-viewer", "is_on": True})
        with and_("the File Explorer is off"):
            self.page.ask(self.page_on, "pane.turn_on", {"pane": "file-explorer", "is_on": False})
        with and_("the Node Editor is off"):
            self.page.ask(self.page_on, "pane.turn_on", {"pane": "node-editor", "is_on": False})
        with when("the Person turns the File Explorer [pane](../../../../harness/panes/.context/panes-model.md#pane) on in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)"):
            # GuidancePanel.turnPaneOn -> Pane.turn_on
            self.page.ask(self.page_on, "pane.turn_on", {"pane": "file-explorer", "is_on": True})
        with then("the row shows, from left to right, the Knowledge Graph app, the File Explorer and the Content Viewer"):
            self.shown = self.page.ask(self.page_on, "pane-layout.show")["panes"]
            expect([pane["title"] for pane in self.shown if pane["is_on"]]).to(equal(["Knowledge Graph", "File Explorer", "Content Viewer"]))

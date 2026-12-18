from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import be_empty, equal, expect

from guidance_page_project import GRAPH_FIXES, PRACTICES_ON, REPO, GuidancePageProject
from story_test import and_, given, scenario, story, then, when

# Epic: Lay Out Panes Under Guidance Panel
# Orders: 0.8.12.1.1

# Story: Show Guidance Panel Across The Top
# Actor: Person
# "Open the page with the panel above every pane" is written once the master app has the board and the Story UI as panes.
# background-examples: {"graph-fixes": {"session": "session", "example": "graph-fixes", "repo": "abd-cdd", "stage": "Specification", "practices enabled": "Stories, Clean Engineering", "practices disabled": "UX, DDD, BDD", "version": "41", "group": "session"}, "three panes on": {"pane layout": "pane layout", "example": "three panes on", "panes on, left to right, with their share of the row": "Story UI 0.3, Knowledge Graph app 0.4, File Explorer 0.3", "panes off": "Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "every pane off": {"pane layout": "pane layout", "example": "every pane off", "panes on, left to right, with their share of the row": "none", "panes off": "Story UI, Knowledge Graph app, File Explorer, Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "Story UI off": {"pane layout": "pane layout", "example": "Story UI off", "panes on, left to right, with their share of the row": "Knowledge Graph app 0.4, File Explorer 0.3", "panes off": "Story UI, Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "graph and explorer halves": {"pane layout": "pane layout", "example": "graph and explorer halves", "panes on, left to right, with their share of the row": "Knowledge Graph app 0.5, File Explorer 0.5", "panes off": "Story UI, Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "explorer and viewer side by side": {"pane layout": "pane layout", "example": "explorer and viewer side by side", "panes on, left to right, with their share of the row": "Knowledge Graph app 0.6, File Explorer 0.2, Content Viewer 0.2", "panes off": "Story UI, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "viewer stacked on explorer": {"pane layout": "pane layout", "example": "viewer stacked on explorer", "panes on, left to right, with their share of the row": "Knowledge Graph app 0.6, File Explorer with Content Viewer 0.4", "panes off": "Story UI, Node Editor", "stacked": "Content Viewer below File Explorer", "parent": "none", "following the parent": "none", "group": "pane layout"}}
with story("Show Guidance Panel Across The Top"):
    with scenario("Keep the panel when every pane is off"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = GuidancePageProject()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open, at the Specification stage, with Stories and Clean Engineering enabled and UX, DDD and BDD disabled"):
            self.open_on = self.page.worktree
        with and_("every pane is off"):
            # Pane.turn_on(False), each pane the master app has the UI of
            for pane in self.page.ask(self.open_on, "pane-layout.show")["panes"]:
                if pane["is_on"]:
                    self.page.ask(self.open_on, "pane.turn_on", {"pane": pane["kind"], "is_on": False})
        with when("the Person opens the [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage)"):
            # GuidancePanel.open -> Sessions.show, PaneLayout.show, then Session.guidance_selection of the open session
            self.shown = self.page.ask(self.open_on, "sessions.show")["open_session"]
            self.panes = self.page.ask(self.open_on, "pane-layout.show")["panes"]
            self.guidance = self.page.ask(Path(self.shown["root"]), "session.guidance_selection", {"session": GRAPH_FIXES})
        with then("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) spans the top of the page with the selected repo abd-cdd, its open session graph-fixes, its stage Specification, Stories and Clean Engineering enabled, and UX, DDD and BDD disabled"):
            expect((self.shown["repo_name"], self.shown["name"])).to(equal((REPO, GRAPH_FIXES)))
            expect([stage["name"] for stage in self.guidance["stages"] if stage["is_selected"]]).to(equal(["specification"]))
            expect({practice["key"]: practice["is_selected"] for practice in self.guidance["practices"]}).to(equal(PRACTICES_ON))
        with and_("it shows the switches of all seven panes off"):
            expect([pane["is_on"] for pane in self.panes]).to(equal([False] * 7))
        with and_("the space below the panel says no pane is on"):
            # PanesView writes the words; the page is drawn in guidance-page.test.tsx
            expect([pane["title"] for pane in self.panes if pane["is_on"]]).to(be_empty)

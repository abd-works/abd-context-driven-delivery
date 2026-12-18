from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect

from guidance_page_project import GuidancePageProject
from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Choose Panes To Show
# Orders: 0.9.12.2.1

# Story: Toggle Pane On Or Off
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# background-examples: {"graph-fixes": {"session": "session", "example": "graph-fixes", "repo": "abd-cdd", "stage": "Specification", "practices enabled": "Stories, Clean Engineering", "practices disabled": "UX, DDD, BDD", "group": "session"}, "filtered to Discovery": {"session": "session", "example": "filtered to Discovery", "repo": "abd-cdd", "stage": "Discovery", "practices enabled": "Stories, Clean Engineering", "practices disabled": "UX, DDD, BDD", "group": "session"}, "Stories disabled": {"session": "session", "example": "Stories disabled", "repo": "abd-cdd", "stage": "Specification", "practices enabled": "Clean Engineering", "practices disabled": "Stories, UX, DDD, BDD", "group": "session"}, "three panes on": {"pane layout": "pane layout", "example": "three panes on", "panes on, left to right, with their share of the row": "Story UI 0.3, Knowledge Graph app 0.4, File Explorer 0.3", "panes off": "Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "every pane off": {"pane layout": "pane layout", "example": "every pane off", "panes on, left to right, with their share of the row": "none", "panes off": "Story UI, Knowledge Graph app, File Explorer, Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "graph and explorer": {"pane layout": "pane layout", "example": "graph and explorer", "panes on, left to right, with their share of the row": "Knowledge Graph app 0.5, File Explorer 0.5", "panes off": "Story UI, Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "Story UI on by hand": {"pane layout": "pane layout", "example": "Story UI on by hand", "panes on, left to right, with their share of the row": "Story UI 1.0, turned on with its switch", "panes off": "Knowledge Graph app, File Explorer, Content Viewer, Node Editor", "stacked": "none", "parent": "none", "following the parent": "none", "group": "pane layout"}, "graph leads the explorer": {"pane layout": "pane layout", "example": "graph leads the explorer", "panes on, left to right, with their share of the row": "Knowledge Graph app 0.5, File Explorer 0.5", "panes off": "Story UI, Content Viewer, Node Editor", "stacked": "none", "parent": "Knowledge Graph app", "following the parent": "File Explorer", "group": "pane layout"}}
with story("Toggle Pane On Or Off"):
    with scenario("Keep the panes another page of the repo turned off"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd in its main checkout, with every [pane](../../../../harness/panes/.context/panes-model.md#pane) whose UI the page has on"):
            self.page = GuidancePageProject()
            # GuidancePanel.readPanes -> PaneLayout.show, on the main checkout
            expect([pane["title"] for pane in self.page.ask(self.page.repository, "pane-layout.show")["panes"] if pane["is_on"]]).to(equal(["Story UI", "Knowledge Graph", "File Explorer", "Content Viewer", "Node Editor"]))
        with and_("a second [guidance page](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepage) is open on the worktree of that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/toggle-pane-on-or-off/graph-fixes), showing the same [panes](../../../../harness/panes/.context/panes-model.md#pane) on"):
            # The second page read the panes before the File Explorer was turned off, and still draws it on
            self.drawn_on_second = [pane["title"] for pane in self.page.ask(self.page.worktree, "pane-layout.show")["panes"] if pane["is_on"]]
            expect(self.drawn_on_second).to(equal(["Story UI", "Knowledge Graph", "File Explorer", "Content Viewer", "Node Editor"]))
        with and_("the File Explorer was turned off in the main checkout's page after the second page read the panes"):
            self.page.ask(self.page.repository, "pane.turn_on", {"pane": "file-explorer", "is_on": False})
        with when("the Person turns the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) off in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) of the graph-fixes page"):
            # GuidancePanel.turnPaneOn -> Pane.turn_on, from the page of graph-fixes, which still draws the File Explorer on
            self.page.ask(self.page.worktree, "pane.turn_on", {"pane": "knowledge-graph", "is_on": False})
        with then("the [pane layout](../../../../harness/panes/.context/panes-model.md#panelayout) holds both the File Explorer and the Knowledge Graph app off"):
            off = [pane["title"] for pane in self.page.ask(self.page.repository, "pane-layout.show")["panes"] if pane["is_in_app"] and not pane["is_on"]]
            expect(off).to(equal(["Knowledge Graph", "File Explorer"]))
        with and_("the guidance page of the main checkout and that of graph-fixes each open with only the Story UI, the Content Viewer and the Node Editor on"):
            expect([[pane["title"] for pane in self.page.ask(self.page.repository, "pane-layout.show")["panes"] if pane["is_on"]], [pane["title"] for pane in self.page.ask(self.page.worktree, "pane-layout.show")["panes"] if pane["is_on"]]]).to(equal([["Story UI", "Content Viewer", "Node Editor"], ["Story UI", "Content Viewer", "Node Editor"]]))

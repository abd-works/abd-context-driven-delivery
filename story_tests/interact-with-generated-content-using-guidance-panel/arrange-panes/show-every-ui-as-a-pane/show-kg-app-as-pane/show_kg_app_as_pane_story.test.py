from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect

from guidance_page_project import EPICS, GRAPH_FIXES, MAIN, GuidancePageProject
from story_test import and_, but_, given, pending, scenario, story, then, when

# Epic: Show Every UI As A Pane
# Orders: 0.8.12.0.6

# Story: Show KG App As Pane
# Actor: Person
# "Show the Knowledge Graph app under the panel with the panel's practices" is what the page draws, so its story test is
# show-kg-app-as-pane-under-the-panel.story.ui.test.tsx beside this file, written from its walk on 2026-12-19.
with story("Show KG App As Pane"):
    with scenario("Load the graph of the session the panel switches to"):
        with given("the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.page = GuidancePageProject()
        with and_("that repo's [session](../../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/show-guidance-panel-across-the-top/graph-fixes) is open"):
            self.open_on = Path(self.page.ask(self.page.worktree, "sessions.show")["open_session"]["root"])
        with and_("the Knowledge Graph app [pane](../../../../harness/panes/.context/panes-model.md#pane) is on, showing the graph of graph-fixes"):
            expect(self.page.epics_shown(self.open_on)).to(equal([EPICS[GRAPH_FIXES]]))
        with when("the Person switches to the repo's main session in the [guidance panel](../../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel)"):
            # GuidancePanel.openNamed -> Sessions.open, which answers the session opened; the page names its checkout in every later call
            self.opened = self.page.ask(self.open_on, "sessions.open", {"name": MAIN})
        with then("the Knowledge Graph app shows the graph of the main session"):
            # KnowledgeGraphPane, made anew for the session -> Graph.load_practice_roots, Graph.explorer_trees
            expect(self.page.epics_shown(Path(self.opened["root"]))).to(equal([EPICS[MAIN]]))
    with scenario("The page loads again in full when the code it is served from changes"):
        pending("The page's own Vite server decides it: show-kg-app-as-pane.story.ui.test.tsx runs it through the guidance page's Vite config")
        with given("the guidance page is open with the Knowledge Graph app as a pane, served from the worktree the cdd server serves"):
            raise NotImplementedError
        with when("the worktree moves to another commit, which changes many of the page's files at once, as a hot deploy does"):
            raise NotImplementedError
        with then("the page loads again in full once, after its files stop changing, and every pane runs the new code"):
            raise NotImplementedError
        with but_("no changed part of the page is swapped into the page while it runs, which stopped a pane whose hooks changed with 'Should have a queue'"):
            raise NotImplementedError

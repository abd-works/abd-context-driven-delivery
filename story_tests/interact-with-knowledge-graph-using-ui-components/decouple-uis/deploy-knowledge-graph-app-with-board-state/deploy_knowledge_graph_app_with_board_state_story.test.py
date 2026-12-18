from __future__ import annotations

from expects import be, equal, expect

from harness.agent_tools.tool_call import ToolCall
from space.kanban.board import Board
from space.kanban.knowledge_graph_examples import BILLING_REPORT, CHECKOUT_FLOW, epics_shown
from space.kanban.session_board_examples import SessionsProject
from space.session.sessions import Sessions
from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Decouple UIs

# Story: Deploy Knowledge Graph App With Board State
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md:587-589` | Requested (2026-11-06, non-functional): the Graph app runs on the same app server and instance as the board's state |
# | | `.context/thin-slice.md` | increment 2; non-functional, so it has no screen |
with story("Deploy Knowledge Graph App With Board State"):
    with scenario("The Graph app shares the board's state"):
        with given("++checkout-flow++ is the board's active ticket"):
            self.project = SessionsProject(mocks_git=True)
            CHECKOUT_FLOW.seed_into(self.project)
            BILLING_REPORT.seed_into(self.project)
            self.project.seed_active(CHECKOUT_FLOW.seed)
        with when("the Agent deploys the Graph app with the board's state"):
            call = ToolCall(project=self.project.root)
            self.graph = call.session.graph
            self.graph.load_practice_roots(call)
        with then("the Graph app works on the same session and graph as the board's active ticket"):
            expect(self.graph).to(be(Board.load(self.project.root).active.session.graph))
        with when("the session open in the project becomes ++billing-report++'s, which the board then shows as active"):
            Sessions.of_project(self.project.root).switch(BILLING_REPORT.name, create=True)
            call = ToolCall(project=self.project.root)
            self.graph = call.session.graph
            self.graph.load_practice_roots(call)
        with then("the board's active ticket is ++billing-report++"):
            expect(Board.load(self.project.root).active.name).to(equal(BILLING_REPORT.name))
        with and_("the graph shows ++billing-report++'s nodes on its next read, without a reload"):
            expect(epics_shown(self.graph)).to(equal([BILLING_REPORT.epic]))

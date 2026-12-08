"""Deploy Knowledge Graph App With Board State: the shared scenarios the Python tiers replay.

Scenarios: deploy_knowledge_graph_app_with_board_state_story.test.md beside this file.

Moved on 2026-12-07 from move-work-forward-on-session-board/integrate-practice-content-editor-apps-on-board/integrate-practice-content-editor-apps-on-board.story.shared.py, whose notes follow.

Integrate Practice Content Editor Apps On Board: the shared scenarios the Python tiers replay for the knowledge graph a
ticket's graph widget and the board header open.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/open-uis-and-keep-cdd-running/open-any-ui/
integrate_practice_content_editor_apps_on_board_story.test.md (Filter Knowledge Graph To Ticket Scope, Filter Knowledge
Graph To Ticket Practices, Deploy Knowledge Graph App With Board State).
Model: harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended.

A ticket's graph widget opens the Graph app on the ticket's worktree, where the ticket's session is the open one, so the
graph it loads is the ticket's session graph (`ticket.session.graph`); the board header opens it on the board's own
project. The Stories story-map row carries the Story UI editor's widget (`BoardFidelity.editor`), which opens the
row's file in the editor (`StoryMap.load`). Refactor Kanban Board To Web Domain Access replays here only its move the
agent makes, which the board's next read (`Board.show`) shows; its other two scenarios are the page's TypeScript, in
space/kanban/app/src/kanban/board/web-domain-access.spec.ts. Left to other increments: Invoke Story Explorer In Session
Context, the Graph app's refactor, and the Story UI showing only the stories the ticket's session names ("it shows ...
and it shows no other story of the map"), which the story model has no scope for yet.
"""

from __future__ import annotations

from expects import be, equal, expect
from space.kanban.knowledge_graph_examples import BILLING_REPORT, CHECKOUT_FLOW, roots_loaded
from space.kanban.story_test import SharedStories

shared_stories = SharedStories("Deploy Knowledge Graph App With Board State")
HOME_STORY = "Deploy Knowledge Graph App With Board State"


BOARD_STATE = "Deploy Knowledge Graph App With Board State"


@shared_stories.scenario(HOME_STORY, "The Graph app shares the board's state")
def _(s):
    @s.given("checkout-flow is the board's active ticket")
    def _(world):
        CHECKOUT_FLOW.seed_into(world.project)
        BILLING_REPORT.seed_into(world.project)
        world.project.seed_active(CHECKOUT_FLOW.seed)

    @s.when("the Agent deploys the Graph app with the board's state")
    def _(world):
        world.call = world.app_call()
        world.graph = world.call.session.graph
        world.graph.load_practice_roots(world.call)

    @s.then("the Graph app works on the same session and graph as the board's active ticket")
    def _(world):
        expect(world.graph).to(be(world.board().active.session.graph))

    @s.when("the session open in the project becomes billing-report's, which the board then shows as active")
    def _(world):
        world.sessions.switch(BILLING_REPORT.name, create=True)
        world.graph = world.app_call().session.graph
        world.graph.load_practice_roots(world.app_call())

    @s.then("the board's active ticket is billing-report")
    def _(world):
        expect(world.board().active.name).to(equal(BILLING_REPORT.name))

    @s.and_("the graph shows billing-report's practice roots on its next read, without a reload")
    def _(world):
        expect(roots_loaded(world.graph, world.project.root)).to(equal(BILLING_REPORT.roots))

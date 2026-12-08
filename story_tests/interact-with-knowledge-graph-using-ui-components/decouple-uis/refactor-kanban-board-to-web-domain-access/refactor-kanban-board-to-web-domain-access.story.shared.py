"""Refactor Kanban Board To Web Domain Access: the shared scenarios the Python tiers replay.

Scenarios: refactor_kanban_board_to_web_domain_access_story.test.md beside this file.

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

from expects import equal, expect
from space.kanban.knowledge_graph_examples import CHECKOUT_FLOW
from space.kanban.story_test import SharedStories

shared_stories = SharedStories("Refactor Kanban Board To Web Domain Access")
HOME_STORY = "Refactor Kanban Board To Web Domain Access"


WEB_DOMAIN_ACCESS = "Refactor Kanban Board To Web Domain Access"


IMPLEMENTATION = "Implementation"


@shared_stories.scenario(HOME_STORY, "A move the agent makes shows on the board without a copy kept in the page")
def _(s):
    @s.given("the CDD Kanban shows checkout-flow in Implementation In progress")
    def _(world):
        CHECKOUT_FLOW.seed_into(world.project)
        world.board().placement.ticket(CHECKOUT_FLOW.name).move_to(IMPLEMENTATION)

    @s.when("the Agent moves checkout-flow to Implementation Done through the ticket's tools")
    def _(world):
        world.board().placement.ticket(CHECKOUT_FLOW.name).move_to(IMPLEMENTATION, done=True)

    @s.then("the CDD Kanban shows checkout-flow in Implementation Done on its next read of the board")
    def _(world):
        shown = world.board().show().placement.ticket(CHECKOUT_FLOW.name)
        expect((shown.column.name, shown.is_done)).to(equal((IMPLEMENTATION, True)))

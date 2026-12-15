"""Show Only Chosen Practices And Patterns In Every Open UI: the shared scenarios the Python tiers replay.

Scenarios: show_only_chosen_practices_and_patterns_in_every_open_ui_story.test.md beside this file.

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

from expects import contain, equal, expect
from space.kanban.knowledge_graph_examples import BILLING_REPORT, CHECKOUT_FLOW, EVERY_PRACTICE
from space.kanban.story_test import SharedStories

shared_stories = SharedStories("Show Only Chosen Practices And Patterns In Every Open UI")
HOME_STORY = "Show Only Chosen Practices And Patterns In Every Open UI"


TICKET_PRACTICES = "Filter Knowledge Graph To Ticket Practices"


# The graph openings table: what the graph was opened from and the practice trees it shows.
OPENINGS = [
    ("billing-report's graph widget", BILLING_REPORT.name, list(BILLING_REPORT.practices)),
    ("checkout-flow's graph widget", CHECKOUT_FLOW.name, list(CHECKOUT_FLOW.practices)),
    ("the board header", "main", list(EVERY_PRACTICE)),
]


for opened_from, ticket, practice_trees in OPENINGS:

    @shared_stories.scenario(HOME_STORY, f"The graph shows only the practices of what it was opened from: {opened_from}")
    def _(s, ticket=ticket, opened_from=opened_from, practice_trees=practice_trees):
        @s.given("billing-report has Stories and DDD enabled")
        def _(world):
            BILLING_REPORT.seed_into(world.project)

        @s.and_("checkout-flow has Stories, UX and Clean Engineering enabled")
        def _(world):
            CHECKOUT_FLOW.seed_into(world.project)

        @s.when(f"the Person opens the knowledge graph from {opened_from}")
        def _(world):
            world.graph = world.board().placement.ticket(ticket).session.graph
            world.graph.load_practice_roots(world.app_call())

        @s.then(f"the graph shows the {', '.join(practice_trees)} trees")
        def _(world):
            expect(list(world.graph.inventory().practices)).to(contain(*practice_trees))

        @s.and_("it shows no tree of a practice not listed")
        def _(world):
            expect(list(world.graph.inventory().practices)).to(equal(practice_trees))

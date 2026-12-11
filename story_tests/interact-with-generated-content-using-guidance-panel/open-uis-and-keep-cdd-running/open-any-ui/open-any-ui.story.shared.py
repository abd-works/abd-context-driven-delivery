"""Open Any UI: the shared scenarios the Python tiers replay.

Scenarios: open_any_ui_story.test.md beside this file.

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
from cdd_guidance.practices.stories.model.story_map import StoryMap
from harness.installation.data_class import data_of
from space.kanban.board_app import STORY_UI_APP
from space.kanban.editor_apps_examples import PRACTICE_ROWS, SEARCH_ORDERS, row_shown
from space.kanban.knowledge_graph_examples import (
    BILLING_REPORT,
    CHECKOUT_FLOW,
    STORIES,
    STORY_MAP,
    files_read,
    roots_loaded,
)
from space.kanban.story_test import SharedStories

shared_stories = SharedStories("Open Any UI")
HOME_STORY = "Open Any UI"


TICKET_SCOPE = "Filter Knowledge Graph To Ticket Scope"


STORY_UI_ON_TICKET = "Open Story UI On Ticket Scope"


STORY_MAP_ROW = PRACTICE_ROWS[0]


@shared_stories.scenario(HOME_STORY, "The ticket's graph widget opens the graph on the ticket's practice roots")
def _(s):
    @s.given("checkout-flow's practice roots are harness/.context/stories, harness/.context/ux and harness/.context")
    def _(world):
        CHECKOUT_FLOW.seed_into(world.project)

    @s.and_("billing-report, another ticket on the same board, keeps its own story map under its practice roots billing/.context/stories and billing/.context")
    def _(world):
        BILLING_REPORT.seed_into(world.project)

    @s.when("the Person opens the knowledge graph from checkout-flow's graph widget")
    def _(world):
        world.graph = world.board().placement.ticket(CHECKOUT_FLOW.name).session.graph
        world.graph.load_practice_roots(world.app_call())

    @s.then("the Graph app opens on checkout-flow's practice roots: harness/.context/stories, harness/.context/ux and harness/.context")
    def _(world):
        expect(roots_loaded(world.graph, world.project.root)).to(equal(CHECKOUT_FLOW.roots))

    @s.and_("no folder of billing-report is loaded, so its story map is not on the graph")
    def _(world):
        expect(files_read(world.graph, world.project.root)).to(equal([f"{CHECKOUT_FLOW.roots['stories']}/story-map.md"]))


@shared_stories.scenario(HOME_STORY, "Another ticket's graph widget rescopes the open graph")
def _(s):
    @s.given("the knowledge graph is open on checkout-flow's practice roots")
    def _(world):
        CHECKOUT_FLOW.seed_into(world.project)
        BILLING_REPORT.seed_into(world.project)
        world.board().placement.ticket(CHECKOUT_FLOW.name).session.graph.load_practice_roots(world.app_call())

    @s.when("the Person opens the knowledge graph from billing-report's graph widget")
    def _(world):
        world.graph = world.board().placement.ticket(BILLING_REPORT.name).session.graph
        world.graph.load_practice_roots(world.app_call())

    @s.then("the Graph app shows billing-report's practice roots: billing/.context/stories and billing/.context")
    def _(world):
        expect(roots_loaded(world.graph, world.project.root)).to(equal(BILLING_REPORT.roots))

    @s.and_("no folder of checkout-flow is loaded, so its story map is not on the graph")
    def _(world):
        expect(files_read(world.graph, world.project.root)).to(equal([f"{BILLING_REPORT.roots['stories']}/story-map.md"]))


@shared_stories.scenario(HOME_STORY, "The story-map row's editor widget opens the Story UI editor on the ticket's stories")
def _(s):
    @s.given("checkout-flow's session names Open Story UI Side Panel From Chat Bar and Open Kanban Side Panel From Chat Bar")
    def _(world):
        CHECKOUT_FLOW.seed_into(world.project)
        world.project.seed_active(CHECKOUT_FLOW.seed)
        world.ticket = world.board().placement.ticket(CHECKOUT_FLOW.name)

    @s.and_("its Stories story map row shows .context/story-map.md")
    def _(world):
        world.row = world.ticket.work.progress_of(STORY_MAP_ROW.fidelity)
        world.file = next(entry.path for entries in world.row.files().values() for entry in entries if entry.exists)

    @s.when("the Person opens the Story UI editor from the Stories story map row's editor widget")
    def _(world):
        world.editor = row_shown(world.board(), STORY_MAP_ROW).editor
        world.opened = StoryMap.load(world.file, call=world.app_call())

    @s.then("the Story UI editor opens on .context/story-map.md")
    def _(world):
        expect((world.editor, world.opened.file)).to(equal((STORY_UI_APP, f"{CHECKOUT_FLOW.roots[STORIES]}/{STORY_MAP}")))


for row in PRACTICE_ROWS:

    @shared_stories.scenario(HOME_STORY, f"Only the Stories story-map row carries the editor widget: {row.name}")
    def _(s, row=row):
        @s.given("checkout-flow's card is open on the board")
        def _(world):
            CHECKOUT_FLOW.seed_into(world.project)
            world.ticket = world.board().placement.ticket(CHECKOUT_FLOW.name)

        @s.when(f"the Person looks at the {row.name} row")
        def _(world):
            world.editor = row_shown(world.board(), row).editor

        @s.then(f"the row shows {'the editor widget for the Story UI editor' if row.has_editor else 'no editor widget'}")
        def _(world):
            expect(world.editor).to(be(STORY_UI_APP if row.has_editor else None))


@shared_stories.scenario(HOME_STORY, "A backlog item without a session has no editor widget")
def _(s):
    @s.given("search-orders is in the Backlog")
    def _(world):
        world.project.seed_backlog_file(SEARCH_ORDERS)

    @s.but_("search-orders has no session yet")
    def _(world):
        world.item = world.board().reads.backlog_item_called(SEARCH_ORDERS.heading)

    @s.when("the Person looks at search-orders on the board")
    def _(world):
        world.shown = data_of(world.item)

    @s.then("search-orders shows no practice rows and no editor widget")
    def _(world):
        expect(sorted({"progress", "editor"} & set(world.shown))).to(equal([]))

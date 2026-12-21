"""Show Tickets On Board: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-board/see-work-on-session-board/show-tickets-on-board/show_tickets_on_board_story.test.md and story_tests/move-work-forward-on-board/see-work-on-session-board/arrange-board-and-ticket-details/arrange_board_and_ticket_details_story.test.md; Restrict Actions To Active Session is in story_tests/move-work-forward-on-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md.
Map: .context/story-map.md#e-see-work-on-session-board. Model: .context/kanban-model.md.

Steps reach the board only through the namespace a tier hands them (`world.Board`, `world.Ticket`), so the domain spec
and the cdd tools spec replay the same steps. Every Then asserts what the board returns, as the data
fields its classes mark, which the board app draws from.

Covered by the board app's TypeScript client specs in space/kanban/app, not here, because they have no Python
operation: Arrange Board And Details (all three); Arrange Side Panel (all four); Display Board "Keep the newer board
when an older read answers late", "Announce a ticket that moved", "Announce a fidelity done"; Display Board Server
Health "Say the cdd server is not connected", "Show a failing tool in a toast" and Update Board And CDD "Install the
board again", "Say why the board's install failed", whose scenarios are in
story_tests/move-work-forward-on-board/check-cdd-server-health-on-board/check_cdd_server_health_on_board_story.test.md;
Display Ticket Card "Draw the card's title, age, and fidelity segments", "Name the active ticket on the chat's status
line"; Display Ticket Details "Show the active ticket with no card pressed", "Show main when no other ticket is
opened", "Say another session must be activated to act on a locked ticket"; Expand Ticket From Empty Area "Expand one
ticket's card at a time", "Open a card on the fidelity of a pressed segment"; Open Board
"Find the board from a chat"; Restrict Actions To Active Session (all three: Active session only is the board app's
own setting); Set Stage WIP Limit "Change nothing for a limit that is not a whole number". The Thens of the scenarios
below that only the page shows (the band, the outline, the polling) are left to those specs too.
"""

from __future__ import annotations

from datetime import datetime, timezone

from expects import be_none, be_true, equal, expect

from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ux.ux import Ux
from harness.catalog_generator.catalog_practice import CatalogPractice
from harness.installation.json_file import JsonFileUnreadable
from space.kanban.board_practices import BoardPractices
from space.session.sessions import Sessions
from space.kanban.session_board_examples import (
    BROKEN,
    BROKEN_SESSION_JSON,
    BROWSE_PETS,
    CHECKOUT_FLOW,
    GENERATED_UX_MOCKUP,
    GIFT_CARDS_HELD,
    GIFT_CARDS_HELD_FILE,
    MAIN,
    OLD_SPIKE,
    PET_VISITS,
    RETURNS_AND_REFUNDS_UNHEADED,
    SEARCH_THE_CATALOG,
    SECOND_SPEC,
    SIGN_UP,
    STAMP,
    SURFACE_FIXTURE_PROJECT,
    seed_surface_fixture,
)
from space.kanban.story_test import SharedStories, active_in, column_in, expect_backlog, expect_placed, expect_refused, names_in, refusal_of, ticket_in

shared_stories = SharedStories("Display Backlog Items As Tickets")

STAGES = ("Discovery", "Specification", "Implementation", "Hardening")


@shared_stories.scenario("Display Backlog Item", "Show each idea file in the Backlog")
def _(s):
    @s.given("the repository's .sessions/_backlog/ holds search-the-catalog.md headed Search the catalog with the text An idea.")
    def _(world):
        world.idea_file = world.project.seed_backlog_file(SEARCH_THE_CATALOG)

    @s.when("the session board reads the board")
    def _(world):
        world.read = world.data_of(world.Board.load().show())

    @s.then("the Backlog column shows the backlog item Search the catalog")
    def _(world):
        expect_backlog(world.read, [SEARCH_THE_CATALOG.heading])

    @s.and_("selecting it shows its text An idea. in the details")
    def _(world):
        expect(column_in(world.read, "Backlog")["items"][0]["text"]).to(equal("An idea."))

    @s.and_("its last activity is when search-the-catalog.md last changed")
    def _(world):
        changed = datetime.fromtimestamp(world.idea_file.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        expect(column_in(world.read, "Backlog")["items"][0]["last_activity"]).to(equal(changed))


@shared_stories.scenario("Display Backlog Item", "Show a ticket kept in the Backlog under its own file")
def _(s):
    @s.given("the Backlog folder holds the folder gift-cards with its session log and gift-cards.md headed Gift cards")
    def _(world):
        world.project.seed_session(GIFT_CARDS_HELD)

    @s.and_("gift-cards.md holds the text Sell them at the till.")
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_HELD_FILE, folder=GIFT_CARDS_HELD.name)

    @s.when("the session board reads the board")
    def _(world):
        world.read = world.data_of(world.Board.load().show())

    @s.then("the Backlog column shows one backlog item Gift cards with the text Sell them at the till.")
    def _(world):
        expect([(item["title"], item["text"]) for item in column_in(world.read, "Backlog")["items"]]).to(equal([("Gift cards", "Sell them at the till.")]))

    @s.but_("no stage shows a ticket for gift-cards")
    def _(world):
        expect(ticket_in(world.read, "gift-cards")).to(be_none)


@shared_stories.scenario("Display Backlog Item", "Name an item that has no heading by its file name")
def _(s):
    @s.given("the Backlog folder holds returns-and-refunds.md with no # heading")
    def _(world):
        world.project.seed_backlog_file(RETURNS_AND_REFUNDS_UNHEADED)

    @s.when("the session board reads the board")
    def _(world):
        world.read = world.data_of(world.Board.load().show())

    @s.then("the Backlog column shows the backlog item Returns and refunds")
    def _(world):
        expect_backlog(world.read, ["Returns and refunds"])

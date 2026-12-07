"""Arrange Board And Ticket Details: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-session-board/see-work-on-session-board/show-tickets-on-board/show_tickets_on_board_story.test.md and story_tests/move-work-forward-on-session-board/see-work-on-session-board/arrange-board-and-ticket-details/arrange_board_and_ticket_details_story.test.md; Restrict Actions To Active Session is in story_tests/move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md.
Map: .context/story-map.md#e-see-work-on-session-board. Model: .context/kanban-model.md.

Steps reach the board only through the namespace a tier hands them (`world.Board`, `world.Ticket`), so the domain spec
and the cdd tools spec replay the same steps. Every Then asserts what the board returns, as the data
fields its classes mark, which the board app draws from.

Covered by the board app's TypeScript client specs in space/kanban/app, not here, because they have no Python
operation: Arrange Board And Details (all three); Arrange Side Panel (all four); Display Board "Keep the newer board
when an older read answers late", "Announce a ticket that moved", "Announce a fidelity done"; Display Board Server
Health "Say the cdd server is not connected", "Show a failing tool in a toast" and Update Board And CDD "Install the
board again", "Say why the board's install failed", whose scenarios are in
story_tests/move-work-forward-on-session-board/check-cdd-server-health-on-board/check_cdd_server_health_on_board_story.test.md;
Display Ticket Card "Draw the card's title, age, and fidelity segments", "Name the active ticket on the chat's status
line"; Display Ticket Details "Show the active ticket with no card pressed", "Show main when no other ticket is
opened", "Say another session must be activated to act on a locked ticket"; Expand Ticket From Empty Area "Expand one
ticket's card at a time", "Open a card on the fidelity of a pressed segment"; Open Board
"Find the board from a chat"; Restrict Actions To Active Session (all three: Active session only is the board app's
own setting); Set Stage WIP Limit "Change nothing for a limit that is not a whole number". The Thens of the scenarios
below that only the page shows (the band, the outline, the polling) are left to those specs too.
"""

from __future__ import annotations


from expects import be_true, equal, expect

from space.kanban.session_board_examples import (
    BACK_TO_BACKLOG,
    BILLING_REPORT,
    CHILD,
    DISCOVERY_FIDELITY_SLUGS,
    DISCOVERY_LIMIT,
    LOWERED_DISCOVERY_LIMIT,
    MOVE_ME,
    RAISED_DISCOVERY_LIMIT,
)
from space.kanban.story_test import SharedStories, column_in, next_in, progress_in

shared_stories = SharedStories("Arrange Board And Ticket Details")

STAGES = ("Discovery", "Specification", "Implementation", "Hardening")


@shared_stories.scenario("Display Ticket Details", "Show the ticket of a card pressed anywhere")  # id:st-y0wg8c id:sc-p3a9h0
def _(s):
    @s.given("the ticket billing-report is In progress in Discovery with nothing recorded")
    def _(world):
        world.project.seed_session(BILLING_REPORT)

    @s.when("the Person selects billing-report's card")
    def _(world):
        world.selected = world.data_of(world.Ticket.load(BILLING_REPORT.name))

    @s.then("the details show Billing report, root whole repository, and Discovery · in progress")
    def _(world):
        expect((world.selected["title"], world.selected["session"]["workpath"], world.selected["column"]["name"], world.selected["is_done"])).to(equal(("Billing report", "", "Discovery", False)))

    @s.and_("the details say No handoff yet and Next: stories-story-map, generate")
    def _(world):
        expect((world.selected["session"]["handoff"], world.selected["next"]["fidelity"]["slug"], next_in(world.selected)["next_action"])).to(equal(("", "stories-story-map", "generate")))

    @s.and_("the details show a tile for each enabled fidelity with its fidelity progress")
    def _(world):
        expect({slug: progress_in(world.selected, slug)["state"] for slug in DISCOVERY_FIDELITY_SLUGS}).to(equal(dict.fromkeys(DISCOVERY_FIDELITY_SLUGS, "not_started")))


@shared_stories.scenario("Display Ticket Details", "Name a split ticket by the ticket it came from")  # id:st-y0wg8c id:sc-d5k6hy
def _(s):
    @s.given("the ticket child has scope story and parent epic in its session.json")
    def _(world):
        world.project.seed_session(CHILD)

    @s.when("the Person selects child's card")
    def _(world):
        world.selected = world.data_of(world.Ticket.load(CHILD.name))

    @s.then("the details read child · story of epic")
    def _(world):
        expect((world.selected["title"], world.selected["session"]["scope"], world.selected["session"]["parent"])).to(equal(("child", "story", "epic")))


@shared_stories.scenario("Set Stage WIP Limit", "Set a stage's limit")  # id:st-0sbk95 id:sc-gkan9w
def _(s):
    @s.given("the Discovery stage has the limit 3")
    def _(world):
        world.project.seed_wip_limits({"Discovery": DISCOVERY_LIMIT})

    @s.when("the Person sets Discovery's limit to 4")
    def _(world):
        world.read = world.data_of(world.Stage.load("Discovery").set_wip_limit(limit=RAISED_DISCOVERY_LIMIT))

    @s.then("Discovery shows the limit 4")
    def _(world):
        expect(world.read["wip_limit"]).to(equal(RAISED_DISCOVERY_LIMIT))

    @s.and_("the limit is still 4 when the board is read again")
    def _(world):
        expect(column_in(world.data_of(world.Board.load().show()), "Discovery")["wip_limit"]).to(equal(RAISED_DISCOVERY_LIMIT))


@shared_stories.scenario("Set Stage WIP Limit", "Give every stage a limit of 3 until a person sets one")  # id:st-0sbk95 id:sc-ayotjs
def _(s):
    @s.given("the repository has no .sessions/_board.json")
    def _(world):
        # A new project has no board file until a person sets a limit.
        pass

    @s.when("the session board reads the board")
    def _(world):
        world.read = world.data_of(world.Board.load().show())

    @s.then("Discovery, Specification, and Implementation each show the limit 3")
    def _(world):
        expect([column_in(world.read, stage)["wip_limit"] for stage in STAGES]).to(equal([DISCOVERY_LIMIT] * len(STAGES)))


@shared_stories.scenario("Set Stage WIP Limit", "Show a stage over its limit")  # id:st-0sbk95 id:sc-lfatzj
def _(s):
    @s.given("the Discovery stage holds the tickets billing-report, move-me, and back-to-backlog")
    def _(world):
        for seed in (BILLING_REPORT, MOVE_ME, BACK_TO_BACKLOG):
            world.project.seed_session(seed)

    @s.when("the Person sets Discovery's limit to 2")
    def _(world):
        world.read = world.data_of(world.Stage.load("Discovery").set_wip_limit(limit=LOWERED_DISCOVERY_LIMIT))

    @s.then("Discovery's count shows in red, over its limit")
    def _(world):
        expect(world.read["is_over_limit"]).to(be_true)

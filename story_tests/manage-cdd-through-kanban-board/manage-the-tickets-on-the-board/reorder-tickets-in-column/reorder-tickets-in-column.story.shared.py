"""Maintain Tickets: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md.
Map: .context/story-map.md. Model: .context/kanban-model.md.

Only the stories of ticket maintain-tickets-on-board are here; the sub-epic's built stories stay in
steer-ticket-sessions.story.shared.py. Steps reach the board only through the namespace a tier hands them (`world.Ticket`,
`world.BacklogItem`, `world.Board`), so the domain spec and the cdd tools spec replay the same steps. Each When carries
its scenario's realization as comments.
"""

from __future__ import annotations

from dataclasses import replace

import json

from expects import be_none, contain, equal, expect

from space.kanban.board import TicketNotFoundError
from space.kanban.card_name import BacklogItemTakenError, TicketNameTakenError, TitleNamesNothingError
from space.kanban.session_board_examples import (
    ALMOST_SHIPPED,
    MOVED_INTO_SPECIFICATION,
    BILLING_REPORT,
    BILLING_TAG,
    CHECKOUT_FLOW,
    CHECKOUT_FLOW_TEXT,
    CONFIRM_ORDER_CHILD,
    CONFIRM_ORDER_TEXT,
    EDITED_CHECKOUT_FLOW_TEXT,
    EDITED_CONFIRM_ORDER_TEXT,
    EDITED_GIFT_CARDS_TEXT,
    GIFT_CARDS_IN_BACKLOG,
    NO_SUCH_TICKET,
    PET_VISITS,
    PET_VISITS_TEXT,
    RETURNS_AND_REFUNDS,
    SHIPPED_WORK,
    SIGN_UP,
    URGENT_TAG,
    idea_file_text,
)
from space.kanban.story_test import SharedStories, column_in, expect_backlog, expect_refused, names_in, refusal_of, ticket_in

import json
from expects import be_false, be_none, contain, equal, expect
from space.kanban.card_name import TicketNameTakenError, TitleNamesNothingError
from space.kanban.session_board_examples import (
    ALMOST_SHIPPED,
    BILLING_ROOT,
    CHECKOUT_FLOW,
    GIFT_CARDS_IDEA,
    GIFT_CARDS_IN_BACKLOG,
    NO_SUCH_TICKET,
    PET_VISITS,
    RETURNS_AND_REFUNDS,
    SHIPPED_WORK,
    SIGN_UP_HELD,
    SIGN_UP_HELD_FILE,
    VISITS_ROOT,
    generated,
)
from space.kanban.story_test import (
    SharedStories,
    column_in,
    expect_backlog,
    expect_placed,
    expect_refused,
    expect_session_folder,
    names_in,
    refusal_of,
    ticket_in,
)
from space.kanban.board import TicketNotFoundError

shared_stories = SharedStories("Reorder Tickets In Column")


def board_of(world) -> dict:
    return world.data_of(world.Board.load().show())


def idea_file(world, seed) -> str:
    """The text of the idea file in seed's session folder, <name>.md."""
    return (world.project.sessions / seed.name / f"{seed.name}.md").read_text(encoding="utf-8")


def shown_in_order(column: dict, *names: str) -> list[str]:
    """names in the order column shows them."""
    return [name for name in names_in(column) if name in names]


REFUNDS_COMMENT = "Split out the refunds"
# Seed: the chat that works on checkout-flow, checked in.
TICKET_CHAT = "checkout-chat"


def seed_checkout_flow_with_text(world) -> None:
    world.project.seed_session(CHECKOUT_FLOW)
    world.project.seed_session_file(CHECKOUT_FLOW, f"{CHECKOUT_FLOW.name}.md", idea_file_text(CHECKOUT_FLOW.title, CHECKOUT_FLOW_TEXT))


def seed_ticket_chat(world) -> None:
    world.Chat.load(TICKET_CHAT).check_in(is_busy=False)
    world.Ticket.load(CHECKOUT_FLOW.name).assign_chat(chat=TICKET_CHAT)


def checkout_flow_comments(world):
    return world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments


def comment_on_checkout_flow(world, text: str) -> dict:
    """The Person's comment on checkout-flow, kept in its session, on what the board names as its comment subject."""
    subject = ticket_in(board_of(world), CHECKOUT_FLOW.name)["prompts"]["comment_subject"]
    checkout_flow_comments(world).add_about(subject=subject["anchor"], about=subject["about"], text=text)
    return subject


def comments_on_checkout_flow(world, anchor: str) -> list[dict]:
    return world.data_of(checkout_flow_comments(world).about(subject=anchor))


def fills_to_ticket_chat(world) -> list[str]:
    newest_first = world.data_of(world.Chat.load(TICKET_CHAT).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


def tickets_on(board: dict) -> list[str]:
    return [name for column in board["columns"] for name in names_in(column)]


@shared_stories.scenario("Reorder Tickets In Column", "Keep a ticket where it was moved in its column")
def _(s):
    @s.given('the Discovery column shows the ticket pet-visits above sign-up')
    def _(world):
        world.project.seed_session(PET_VISITS)
        world.project.seed_session(SIGN_UP)

    @s.when('the Person moves sign-up above pet-visits in Discovery')
    def _(world):
        # CardPlacement.ticket("sign-up")
        #   <- sign-up
        # sign-up.move_before(pet-visits)
        #   <- Discovery with sign-up above pet-visits
        world.Ticket.load(SIGN_UP.name).move_before(world.Ticket.load(PET_VISITS.name))

    @s.then('Discovery shows sign-up above pet-visits')
    def _(world):
        discovery = column_in(board_of(world), "Discovery")
        expect(shown_in_order(discovery, SIGN_UP.name, PET_VISITS.name)).to(equal([SIGN_UP.name, PET_VISITS.name]))

    @s.and_('Discovery still shows sign-up above pet-visits when the board is read again')
    def _(world):
        discovery = column_in(board_of(world), "Discovery")
        expect(shown_in_order(discovery, SIGN_UP.name, PET_VISITS.name)).to(equal([SIGN_UP.name, PET_VISITS.name]))


@shared_stories.scenario("Reorder Tickets In Column", "Move a ticket above a ticket in another column")
def _(s):
    @s.given('the Discovery column shows the ticket pet-visits In progress')
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.and_('Hardening shows the ticket almost-shipped in its Done')
    def _(world):
        world.project.seed_session(ALMOST_SHIPPED)

    @s.when('the Person moves pet-visits above almost-shipped')
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # pet-visits.move_before(almost-shipped)
        #   -> self.moves.move_before(almost-shipped, [])
        #      -> self.moves._beside(almost-shipped)
        #   <- Hardening's Done with pet-visits above almost-shipped
        world.Ticket.load(PET_VISITS.name).move_before(world.Ticket.load(ALMOST_SHIPPED.name))

    @s.then('Hardening shows pet-visits above almost-shipped in its Done')
    def _(world):
        done = column_in(board_of(world), "Hardening")["done"]
        expect([ticket["name"] for ticket in done]).to(equal([PET_VISITS.name, ALMOST_SHIPPED.name]))

    @s.and_('Discovery no longer shows pet-visits')
    def _(world):
        expect(names_in(column_in(board_of(world), "Discovery"))).not_to(contain(PET_VISITS.name))


@shared_stories.scenario("Reorder Tickets In Column", "Close a ticket by moving it above a closed ticket")
def _(s):
    @s.given('the Discovery column shows the ticket pet-visits')
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.and_('Complete shows the closed ticket shipped-work')
    def _(world):
        world.project.seed_session(SHIPPED_WORK)

    @s.when('the Person moves pet-visits above shipped-work')
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # pet-visits.move_before(shipped-work)
        #   -> self.moves.move_before(shipped-work, [])
        #      -> self.closing([])
        #   <- Complete with pet-visits above shipped-work
        world.Ticket.load(PET_VISITS.name).move_before(world.Ticket.load(SHIPPED_WORK.name))

    @s.then('Complete shows pet-visits above shipped-work')
    def _(world):
        complete = column_in(board_of(world), "Complete")
        expect(shown_in_order(complete, PET_VISITS.name, SHIPPED_WORK.name)).to(equal([PET_VISITS.name, SHIPPED_WORK.name]))


@shared_stories.scenario("Reorder Tickets In Column", "Keep a backlog item where it was moved")
def _(s):
    @s.given('the Backlog shows the backlog item Gift cards above Returns and refunds')
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG)
        world.project.seed_backlog_file(RETURNS_AND_REFUNDS)

    @s.when('the Person moves Returns and refunds above Gift cards')
    def _(world):
        # BoardReads.backlog_item_called("Returns and refunds")
        #   <- Returns and refunds
        # Returns and refunds.move_before(Gift cards)
        #   <- the Backlog with Returns and refunds above Gift cards
        world.BacklogItem.load(RETURNS_AND_REFUNDS.heading).move_before(world.BacklogItem.load(GIFT_CARDS_IN_BACKLOG.heading))

    @s.then('the Backlog shows Returns and refunds above Gift cards')
    def _(world):
        backlog = column_in(board_of(world), "Backlog")
        expect([item["title"] for item in backlog["items"]]).to(equal([RETURNS_AND_REFUNDS.heading, GIFT_CARDS_IN_BACKLOG.heading]))

    @s.and_('the Backlog still shows Returns and refunds above Gift cards when the board is read again')
    def _(world):
        expect_backlog(board_of(world), [RETURNS_AND_REFUNDS.heading, GIFT_CARDS_IN_BACKLOG.heading])


@shared_stories.scenario("Reorder Tickets In Column", "Close a ticket above a closed ticket with what the person chose for its work, in one move")
def _(s):
    @s.given("the Discovery column shows the ticket pet-visits")
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.and_("Complete shows the closed ticket shipped-work")
    def _(world):
        world.project.seed_session(SHIPPED_WORK)

    @s.when("the Person moves pet-visits above shipped-work with Create handoff chosen in its Close dialog")
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # pet-visits.move_before(shipped-work, leaving=["handoff"])
        #   -> self.moves.move_before(shipped-work, ["handoff"])
        #      -> self.closing(["handoff"]), then the place, then one commit
        #   <- Complete with pet-visits above shipped-work
        world.Ticket.load(PET_VISITS.name).move_before(world.Ticket.load(SHIPPED_WORK.name), leaving=["handoff"])

    @s.then("Complete shows pet-visits above shipped-work")
    def _(world):
        complete = column_in(board_of(world), "Complete")
        expect(shown_in_order(complete, PET_VISITS.name, SHIPPED_WORK.name)).to(equal([PET_VISITS.name, SHIPPED_WORK.name]))

    @s.and_("pet-visits' folder in .sessions/_complete holds a handoff")
    def _(world):
        expect(len(list((world.project.sessions / "_complete" / PET_VISITS.name).glob("handoff-*.md")))).to(equal(1))


@shared_stories.scenario("Reorder Tickets In Column", "Move a ticket above an open ticket in another column, its work left as it is")
def _(s):
    @s.given("the Discovery column shows the ticket pet-visits In progress")
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.and_("Specification shows the ticket billing-report In progress")
    def _(world):
        world.project.seed_session(BILLING_REPORT.with_log(MOVED_INTO_SPECIFICATION))

    @s.when("the Person moves pet-visits above billing-report, with Create handoff named for its work")
    def _(world):
        # pet-visits.move_before(billing-report, leaving=["handoff"])
        #   -> self.moves.move_before(billing-report, ["handoff"])
        #      -> self.moves._beside(billing-report)
        #      -> Card.move_before(pet-visits, billing-report)
        #   <- Specification's In progress with pet-visits above billing-report, leaving unused
        world.Ticket.load(PET_VISITS.name).move_before(world.Ticket.load(BILLING_REPORT.name), leaving=["handoff"])

    @s.then("Specification shows pet-visits above billing-report in its In progress")
    def _(world):
        specification = column_in(board_of(world), "Specification")
        expect(shown_in_order(specification, PET_VISITS.name, BILLING_REPORT.name)).to(equal([PET_VISITS.name, BILLING_REPORT.name]))

    @s.and_("pet-visits is still open, with no handoff written")
    def _(world):
        expect(list((world.project.sessions / PET_VISITS.name).glob("handoff-*.md"))).to(equal([]))


@shared_stories.scenario("Reorder Tickets In Column", "Move a closed ticket above another closed ticket")
def _(s):
    @s.given("Complete shows the closed ticket pet-visits below the closed ticket sign-up")
    def _(world):
        world.project.seed_session(replace(PET_VISITS, folder="_complete"))
        world.project.seed_session(replace(SIGN_UP, folder="_complete"))

    @s.when("the Person moves pet-visits above sign-up")
    def _(world):
        # pet-visits.move_before(sign-up)
        #   -> self.moves.move_before(sign-up, [])
        #      -> self.moves._beside(sign-up): pet-visits is closed already
        #      -> Card.move_before(pet-visits, sign-up)
        #   <- Complete with pet-visits above sign-up
        world.Ticket.load(PET_VISITS.name).move_before(world.Ticket.load(SIGN_UP.name))

    @s.then("Complete shows pet-visits above sign-up")
    def _(world):
        complete = column_in(board_of(world), "Complete")
        expect(shown_in_order(complete, PET_VISITS.name, SIGN_UP.name)).to(equal([PET_VISITS.name, SIGN_UP.name]))

    @s.and_("pet-visits' folder stays in .sessions/_complete as it was closed")
    def _(world):
        expect((world.project.sessions / "_complete" / PET_VISITS.name / "session.json").is_file()).to(equal(True))


# --- Comment On Ticket ----------------------------------------------------------------------------------------------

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

shared_stories = SharedStories("Add Backlog Item")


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


@shared_stories.scenario("Add Backlog Item", "Refuse an idea whose title another idea's file has")
def _(s):
    @s.given("the Backlog keeps the idea Gift cards, with the text Sell gift cards.")
    def _(world):
        world.kept = world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG)

    @s.when("the Person adds an idea titled Gift cards with another text")
    def _(world):
        world.refusal = refusal_of(lambda: world.BacklogItem.create(title=GIFT_CARDS_IN_BACKLOG.heading, text=EDITED_GIFT_CARDS_TEXT))

    @s.then("the board says the Backlog already keeps an idea in .sessions/_backlog/gift-cards.md")
    def _(world):
        expect_refused(world.refusal, BacklogItemTakenError, "the Backlog already keeps an idea in .sessions/_backlog/gift-cards.md; give 'Gift cards' another title")

    @s.and_("that file still says Sell gift cards.")
    def _(world):
        expect(world.kept.read_text(encoding="utf-8")).to(contain(GIFT_CARDS_IN_BACKLOG.text))


@shared_stories.scenario("Add Backlog Item", "Refuse an idea whose title gives its file no name")
def _(s):
    @s.given("the board shows the Backlog")
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG)

    @s.when("the Person adds an idea whose title is empty, or 日本語")
    def _(world):
        world.refusals = [refusal_of(lambda title=title: world.BacklogItem.create(title=title, text="idea")) for title in ("", "日本語")]

    @s.then("the board says the title gives no name")
    def _(world):
        expect([type(refusal) for refusal in world.refusals]).to(equal([TitleNamesNothingError, TitleNamesNothingError]))

    @s.and_("no file named .md is written in the Backlog")
    def _(world):
        expect((world.project.sessions / "_backlog" / ".md").exists()).to(equal(False))


# --- Comment On Ticket ----------------------------------------------------------------------------------------------

@shared_stories.scenario("Add Backlog Item", "Add an idea to the Backlog")
def _(s):
    @s.given("the Backlog column has no backlog item titled Gift cards")
    def _(world):
        # A new project's Backlog holds no items.
        pass

    @s.when("the Person adds the backlog item Gift cards with the text Sell gift cards.")
    def _(world):
        world.BacklogItem.create(title=GIFT_CARDS_IDEA.title, text=GIFT_CARDS_IDEA.text)

    @s.then("the Backlog shows Gift cards with the text Sell gift cards.")
    def _(world):
        items = column_in(world.data_of(world.Board.load().show()), "Backlog")["items"]
        expect([(item["title"], item["text"]) for item in items]).to(equal([(GIFT_CARDS_IDEA.title, GIFT_CARDS_IDEA.text)]))

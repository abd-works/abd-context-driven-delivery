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

shared_stories = SharedStories("Maintain Tickets")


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
    """The comments of the ticket's chat, which the board's comments on checkout-flow are kept among."""
    return world.Comments.load(TICKET_CHAT)


def comment_on_checkout_flow(world, text: str) -> dict:
    """The Person's comment on checkout-flow, on what the board names as its comment subject, kept among the ticket
    chat's comments: on no node, as a ticket's comment is. The chat checked in once from the project, with
    checkout-flow open there, since a chat's comments read the session its folder has open."""
    world.project.seed_active(CHECKOUT_FLOW)
    world.Chat.load(TICKET_CHAT).check_in(is_busy=False, folder=str(world.project.root))
    subject = ticket_in(board_of(world), CHECKOUT_FLOW.name)["prompts"]["comment_subject"]
    checkout_flow_comments(world).add(practice="", path="", text=text, subject=subject["anchor"], about=subject["about"])
    return subject


def comments_on_checkout_flow(world, anchor: str) -> list[dict]:
    return world.data_of(checkout_flow_comments(world).about(subject=anchor))


def fills_to_ticket_chat(world) -> list[str]:
    newest_first = world.data_of(world.Chat.load(TICKET_CHAT).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


def tickets_on(board: dict) -> list[str]:
    return [name for column in board["columns"] for name in names_in(column)]


@shared_stories.scenario("Edit Ticket Text", "Show a ticket's text from its session file")
def _(s):
    @s.given("the ticket checkout-flow's session folder holds checkout-flow.md with the text Pay for the basket.")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session_file(CHECKOUT_FLOW, f"{CHECKOUT_FLOW.name}.md", idea_file_text(CHECKOUT_FLOW.title, CHECKOUT_FLOW_TEXT))

    @s.when('the Person opens the board')
    def _(world):
        # Board.show()
        #   -> checkout-flow.text
        #      -> self.session.text
        #   <- checkout-flow with the text Pay for the basket.
        world.board = board_of(world)

    @s.then("checkout-flow's card shows Pay for the basket.")
    def _(world):
        expect(ticket_in(world.board, CHECKOUT_FLOW.name)["text"]).to(equal(CHECKOUT_FLOW_TEXT))


@shared_stories.scenario("Edit Ticket Text", "Edit a ticket's text")
def _(s):
    @s.given("the ticket checkout-flow's card shows Pay for the basket.")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session_file(CHECKOUT_FLOW, f"{CHECKOUT_FLOW.name}.md", idea_file_text(CHECKOUT_FLOW.title, CHECKOUT_FLOW_TEXT))

    @s.when("the Person edits checkout-flow's text to Pay for the basket by card.")
    def _(world):
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # checkout-flow.edit_text("Pay for the basket by card.")
        #   -> self.session.keep_text("Pay for the basket by card.")
        #   <- checkout-flow with the text Pay for the basket by card.
        world.edited = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).edit_text(text=EDITED_CHECKOUT_FLOW_TEXT))

    @s.then("checkout-flow.md in checkout-flow's session folder holds Pay for the basket by card.")
    def _(world):
        expect(idea_file(world, CHECKOUT_FLOW)).to(equal(idea_file_text(CHECKOUT_FLOW.title, EDITED_CHECKOUT_FLOW_TEXT)))

    @s.and_("checkout-flow's card shows Pay for the basket by card.")
    def _(world):
        expect(ticket_in(board_of(world), CHECKOUT_FLOW.name)["text"]).to(equal(EDITED_CHECKOUT_FLOW_TEXT))


@shared_stories.scenario("Edit Ticket Text", "Write the text file for a ticket that has none")
def _(s):
    @s.given('the ticket pet-visits is on the board')
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.but_("pet-visits' session folder holds no pet-visits.md")
    def _(world):
        # The session seeded above holds only its session.json and log.
        pass

    @s.when("the Person edits pet-visits' text to Book a visit for a pet.")
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # pet-visits.edit_text("Book a visit for a pet.")
        #   -> self.session.keep_text("Book a visit for a pet.")
        #   <- pet-visits with the text Book a visit for a pet.
        world.Ticket.load(PET_VISITS.name).edit_text(text=PET_VISITS_TEXT)

    @s.then("pet-visits.md in pet-visits' session folder holds Book a visit for a pet.")
    def _(world):
        expect(idea_file(world, PET_VISITS)).to(contain(PET_VISITS_TEXT))

    @s.and_("pet-visits' card shows Book a visit for a pet.")
    def _(world):
        expect(ticket_in(board_of(world), PET_VISITS.name)["text"]).to(equal(PET_VISITS_TEXT))


@shared_stories.scenario("Edit Ticket Text", "Edit a backlog item's text")
def _(s):
    @s.given('the backlog item Gift cards has the text Sell gift cards.')
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG)

    @s.when("the Person edits Gift cards' text to Sell gift cards at the till.")
    def _(world):
        # BoardReads.backlog_item_called("Gift cards")
        #   <- Gift cards
        # Gift cards.edit_text("Sell gift cards at the till.")
        #   <- Gift cards with the text Sell gift cards at the till.
        world.BacklogItem.load(GIFT_CARDS_IN_BACKLOG.heading).edit_text(text=EDITED_GIFT_CARDS_TEXT)

    @s.then("Gift cards' file, .sessions/_backlog/gift-cards.md, holds Sell gift cards at the till.")
    def _(world):
        held = (world.project.sessions / "_backlog" / GIFT_CARDS_IN_BACKLOG.file_name).read_text(encoding="utf-8")
        expect(held).to(equal(idea_file_text(GIFT_CARDS_IN_BACKLOG.heading, EDITED_GIFT_CARDS_TEXT)))

    @s.and_('the Backlog shows Gift cards with the text Sell gift cards at the till.')
    def _(world):
        items = column_in(board_of(world), "Backlog")["items"]
        expect([(item["title"], item["text"]) for item in items]).to(equal([(GIFT_CARDS_IN_BACKLOG.heading, EDITED_GIFT_CARDS_TEXT)]))


@shared_stories.scenario("Edit Ticket Text", "Edit a child's text inside its parent")
def _(s):
    @s.given('the ticket checkout-flow holds its child ticket confirm-order')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)

    @s.and_("confirm-order's text is Show the order and take the payment.")
    def _(world):
        world.project.seed_session_file(CONFIRM_ORDER_CHILD, f"{CONFIRM_ORDER_CHILD.name}.md", idea_file_text(CONFIRM_ORDER_CHILD.title, CONFIRM_ORDER_TEXT))

    @s.when("the Person edits confirm-order's text inside checkout-flow's card to Show the order, then take the payment.")
    def _(world):
        # CardPlacement.ticket("confirm-order")
        #   <- confirm-order
        # confirm-order.edit_text("Show the order, then take the payment.")
        #   -> self.session.keep_text("Show the order, then take the payment.")
        #   <- confirm-order with the text Show the order, then take the payment.
        world.Ticket.load(CONFIRM_ORDER_CHILD.name).edit_text(text=EDITED_CONFIRM_ORDER_TEXT)

    @s.then("confirm-order.md in confirm-order's session folder holds Show the order, then take the payment.")
    def _(world):
        expect(idea_file(world, CONFIRM_ORDER_CHILD)).to(equal(idea_file_text(CONFIRM_ORDER_CHILD.title, EDITED_CONFIRM_ORDER_TEXT)))

    @s.and_("opening confirm-order from checkout-flow's card shows Show the order, then take the payment.")
    def _(world):
        children = ticket_in(board_of(world), CHECKOUT_FLOW.name)["children"]
        expect([(child["name"], child["text"]) for child in children]).to(equal([(CONFIRM_ORDER_CHILD.name, EDITED_CONFIRM_ORDER_TEXT)]))


@shared_stories.scenario("Delete Ticket", "Delete a ticket and its session folder")
def _(s):
    @s.given('the ticket pet-visits is on the board')
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.when('the Person deletes pet-visits')
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # pet-visits.delete()
        #   -> self.session.folder.remove()
        #   <- the board without pet-visits
        world.Ticket.load(PET_VISITS.name).delete()

    @s.then('no column shows pet-visits')
    def _(world):
        expect(ticket_in(board_of(world), PET_VISITS.name)).to(be_none)

    @s.and_('.sessions/pet-visits is gone')
    def _(world):
        expect((world.project.sessions / PET_VISITS.name).exists()).to(equal(False))


@shared_stories.scenario("Delete Ticket", "Refuse to delete a ticket the board does not have")
def _(s):
    @s.given("the board still shows no-such-ticket's card, but its session folder is gone")
    def _(world):
        world.project.seed_session(PET_VISITS)
        world.folders = sorted(path.name for path in world.project.sessions.iterdir())

    @s.when('the Person deletes no-such-ticket')
    def _(world):
        # CardPlacement.ticket("no-such-ticket")
        #   <- TicketNotFoundError: no ticket named 'no-such-ticket' on the board
        world.refusal = refusal_of(lambda: world.Ticket.load(NO_SUCH_TICKET).delete())

    @s.then("the board says no ticket named 'no-such-ticket' on the board")
    def _(world):
        expect_refused(world.refusal, TicketNotFoundError, "no ticket named 'no-such-ticket' on the board")

    @s.and_("deleting no-such-ticket removes no other ticket's session folder")
    def _(world):
        expect(sorted(path.name for path in world.project.sessions.iterdir())).to(equal(world.folders))


@shared_stories.scenario("Delete Ticket", "Delete a backlog item and its file")
def _(s):
    @s.given("the Backlog shows the backlog items Gift cards and Returns and refunds")
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG)
        world.project.seed_backlog_file(RETURNS_AND_REFUNDS)

    @s.when("the Person deletes Gift cards")
    def _(world):
        # BoardReads.backlog_item_called("Gift cards")
        #   <- Gift cards
        # Gift cards.delete()
        #   -> self._place.remove()
        #   <- the Backlog without Gift cards
        world.BacklogItem.load(GIFT_CARDS_IN_BACKLOG.heading).delete()

    @s.then("the Backlog shows Returns and refunds and not Gift cards")
    def _(world):
        expect_backlog(board_of(world), [RETURNS_AND_REFUNDS.heading])

    @s.and_(".sessions/_backlog/gift-cards.md is gone")
    def _(world):
        expect((world.project.sessions / "_backlog" / GIFT_CARDS_IN_BACKLOG.file_name).exists()).to(equal(False))


@shared_stories.scenario("Delete Ticket", "Delete a parent backlog item with its children")
def _(s):
    @s.given("the backlog item Gift cards holds its child Returns and refunds")
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG, folder="gift-cards")
        world.project.seed_backlog_file(RETURNS_AND_REFUNDS, folder="gift-cards")

    @s.when("the Person deletes Gift cards")
    def _(world):
        world.BacklogItem.load(GIFT_CARDS_IN_BACKLOG.heading).delete()

    @s.then("the Backlog shows neither Gift cards nor Returns and refunds")
    def _(world):
        expect_backlog(board_of(world), [])

    @s.and_(".sessions/_backlog/gift-cards is gone")
    def _(world):
        expect((world.project.sessions / "_backlog" / "gift-cards").exists()).to(equal(False))


@shared_stories.scenario("Delete Ticket", "Delete a child backlog item, keeping its parent")
def _(s):
    @s.given("the backlog item Gift cards holds its child Returns and refunds")
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG, folder="gift-cards")
        world.project.seed_backlog_file(RETURNS_AND_REFUNDS, folder="gift-cards")

    @s.when("the Person deletes Returns and refunds")
    def _(world):
        world.BacklogItem.load(RETURNS_AND_REFUNDS.heading).delete()

    @s.then("the Backlog shows Gift cards with no children")
    def _(world):
        items = column_in(board_of(world), "Backlog")["items"]
        expect([(item["title"], item["children"]) for item in items]).to(equal([(GIFT_CARDS_IN_BACKLOG.heading, [])]))

    @s.and_(".sessions/_backlog/gift-cards/gift-cards.md is still there")
    def _(world):
        expect((world.project.sessions / "_backlog" / "gift-cards" / GIFT_CARDS_IN_BACKLOG.file_name).is_file()).to(equal(True))


@shared_stories.scenario("Tag Ticket Session", "Tag a ticket's session")
def _(s):
    @s.given('the ticket pet-visits has no tags')
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.when("the Person tags pet-visits' session with billing")
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # pet-visits.tag("billing")
        #   -> self.session.add_tag("billing")
        #   <- pet-visits tagged billing
        world.Ticket.load(PET_VISITS.name).tag(word=BILLING_TAG)

    @s.then("pet-visits' card shows the tag billing")
    def _(world):
        expect(ticket_in(board_of(world), PET_VISITS.name)["tags"]).to(equal([BILLING_TAG]))

    @s.and_("pet-visits' session.json holds the tag billing")
    def _(world):
        saved = json.loads((world.project.sessions / PET_VISITS.name / "session.json").read_text(encoding="utf-8"))
        expect(saved["tags"]).to(equal([BILLING_TAG]))


@shared_stories.scenario("Tag Ticket Session", "Add a second tag")
def _(s):
    @s.given('the ticket pet-visits is tagged billing')
    def _(world):
        world.project.seed_session(PET_VISITS)
        world.project.seed_session_fields(PET_VISITS, tags=[BILLING_TAG])

    @s.when("the Person tags pet-visits' session with urgent")
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # pet-visits.tag("urgent")
        #   -> self.session.add_tag("urgent")
        #   <- pet-visits tagged billing and urgent
        world.Ticket.load(PET_VISITS.name).tag(word=URGENT_TAG)

    @s.then("pet-visits' card shows the tags billing and urgent")
    def _(world):
        expect(ticket_in(board_of(world), PET_VISITS.name)["tags"]).to(equal([BILLING_TAG, URGENT_TAG]))


# --- Comment On Ticket ----------------------------------------------------------------------------------------------

# Interaction: the words a person comments on checkout-flow.
@shared_stories.scenario("Comment On Ticket", "Comment on a ticket and send it to the chat")
def _(s):
    @s.given("the ticket checkout-flow's session folder holds checkout-flow.md with the text Pay for the basket.")
    def _(world):
        seed_checkout_flow_with_text(world)

    @s.and_("a chat is connected")
    def _(world):
        seed_ticket_chat(world)

    @s.when("the Person comments Split out the refunds on checkout-flow and sends it")
    def _(world):
        world.subject = comment_on_checkout_flow(world, REFUNDS_COMMENT)
        world.Comment.load(TICKET_CHAT, world.subject["anchor"]).send()

    @s.then("the chat's prompt is filled with one message, for the person to edit and send, holding the comment Split out the refunds")
    def _(world):
        world.fills = fills_to_ticket_chat(world)
        expect((len(world.fills), REFUNDS_COMMENT in world.fills[0])).to(equal((1, True)))

    @s.and_("the message names the ticket checkout-flow, its title Checkout flow, the stage it is in, its text Pay for the basket., and checkout-flow's session")
    def _(world):
        stage = ticket_in(board_of(world), CHECKOUT_FLOW.name)["column"]["name"]
        expect(world.fills[0]).to(contain(f"ticket {CHECKOUT_FLOW.name}", CHECKOUT_FLOW.title, f"in {stage}.", CHECKOUT_FLOW_TEXT, f"session=.sessions/{CHECKOUT_FLOW.name}/session.json"))

    @s.and_("checkout-flow shows the comment as sent")
    def _(world):
        expect([comment["state"] for comment in comments_on_checkout_flow(world, world.subject["anchor"])]).to(equal(["sent"]))


@shared_stories.scenario("Comment On Ticket", "Keep a comment on a ticket without sending it")
def _(s):
    @s.given("the ticket checkout-flow")
    def _(world):
        seed_checkout_flow_with_text(world)

    @s.when("the Person comments Split out the refunds on checkout-flow and only adds it")
    def _(world):
        world.subject = comment_on_checkout_flow(world, REFUNDS_COMMENT)

    @s.then("checkout-flow's session keeps the comment on checkout-flow, not sent")
    def _(world):
        kept = [(comment["text"], comment["state"]) for comment in comments_on_checkout_flow(world, world.subject["anchor"])]
        expect(kept).to(equal([(REFUNDS_COMMENT, "not_sent")]))

    @s.and_("the chat receives nothing")
    def _(world):
        expect(fills_to_ticket_chat(world)).to(equal([]))


@shared_stories.scenario("Comment On Ticket", "Send a kept comment on a ticket later")
def _(s):
    @s.given("the Person commented Split out the refunds on checkout-flow, not sent")
    def _(world):
        seed_checkout_flow_with_text(world)
        world.subject = comment_on_checkout_flow(world, REFUNDS_COMMENT)

    @s.and_("a chat is connected")
    def _(world):
        seed_ticket_chat(world)

    @s.when("the Person sends that comment")
    def _(world):
        checkout_flow_comments(world).send_all()

    @s.then("the chat's prompt is filled with one message holding the comment Split out the refunds and the ticket checkout-flow")
    def _(world):
        fills = fills_to_ticket_chat(world)
        expect((len(fills), REFUNDS_COMMENT in fills[0], f"ticket {CHECKOUT_FLOW.name}" in fills[0])).to(equal((1, True, True)))

    @s.and_("checkout-flow shows the comment as sent")
    def _(world):
        expect([comment["state"] for comment in comments_on_checkout_flow(world, world.subject["anchor"])]).to(equal(["sent"]))


@shared_stories.scenario("Comment On Ticket", "Clear a ticket's comment once the chat has worked on it")
def _(s):
    @s.given("the Person sent the comment Split out the refunds on checkout-flow to the chat")
    def _(world):
        seed_checkout_flow_with_text(world)
        seed_ticket_chat(world)
        world.subject = comment_on_checkout_flow(world, REFUNDS_COMMENT)
        world.Comment.load(TICKET_CHAT, world.subject["anchor"]).send()

    @s.and_("the chat's turn that worked on it has ended")
    def _(world):
        chat = world.Chat.load(TICKET_CHAT)
        taken = world.data_of(chat.check_in(is_busy=False))
        chat.confirm(message=taken[0]["message"], is_shown=True)
        chat.check_in(is_busy=True)
        chat.check_in(is_busy=False)

    @s.when("the Person clears the processed comments")
    def _(world):
        checkout_flow_comments(world).clear()

    @s.then("checkout-flow's session keeps no comment on checkout-flow")
    def _(world):
        expect(comments_on_checkout_flow(world, world.subject["anchor"])).to(equal([]))


@shared_stories.scenario("Archive Ticket", "Archive a ticket off the board")
def _(s):
    @s.given("the ticket pet-visits is In progress in Discovery with its story map generated")
    def _(world):
        world.project.seed_session(PET_VISITS.with_log(generated("stories", "story_map")))

    @s.when("the Person archives pet-visits")
    def _(world):
        world.Ticket.load(PET_VISITS.name).archive()

    @s.then("no column shows pet-visits")
    def _(world):
        expect(ticket_in(world.data_of(world.Board.load().show()), PET_VISITS.name)).to(be_none)

    @s.and_("its folder is in .sessions/_archive/pet-visits")
    def _(world):
        expect_session_folder(world.project.sessions, "_archive", PET_VISITS.name)


@shared_stories.scenario("Archive Ticket", "Refuse to archive a ticket the board does not have")
def _(s):
    @s.given("the board shows no ticket named no-such-ticket")
    def _(world):
        # A new project's board shows no tickets.
        pass

    @s.when("the Person archives no-such-ticket")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.load(NO_SUCH_TICKET).archive())

    @s.then("the board says no ticket named 'no-such-ticket' on the board")
    def _(world):
        expect_refused(world.refusal, TicketNotFoundError, "no ticket named 'no-such-ticket' on the board")

    @s.but_("nothing is moved to .sessions/_archive")
    def _(world):
        expect((world.project.sessions / "_archive").exists()).to(be_false)

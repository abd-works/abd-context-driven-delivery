"""Maintain Tickets: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md.
Map: .context/story-map.md. Model: .context/kanban-model.md.

Only the stories of ticket maintain-tickets-on-board are here; the sub-epic's built stories stay in
steer-ticket-sessions.story.shared.py. Steps reach the board only through the namespace a tier hands them (`world.Ticket`,
`world.BacklogItem`, `world.Board`), so the domain spec and the cdd tools spec replay the same steps. Each When carries
its scenario's realization as comments.
"""

from __future__ import annotations

import json

from expects import be_none, contain, equal, expect

from space.kanban.board import TicketNotFoundError
from space.kanban.card_name import BacklogItemTakenError, TicketNameTakenError, TitleNamesNothingError
from space.kanban.session_board_examples import (
    ALMOST_SHIPPED,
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


@shared_stories.scenario("Edit Ticket Text", "Show a ticket's text from its session file")  # id:st-oxxuwr id:sc-10oq1k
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


@shared_stories.scenario("Edit Ticket Text", "Edit a ticket's text")  # id:st-oxxuwr id:sc-cg440h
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


@shared_stories.scenario("Edit Ticket Text", "Write the text file for a ticket that has none")  # id:st-oxxuwr id:sc-9a0arx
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


@shared_stories.scenario("Edit Ticket Text", "Edit a backlog item's text")  # id:st-oxxuwr id:sc-octswq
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


@shared_stories.scenario("Edit Ticket Text", "Edit a child's text inside its parent")  # id:st-oxxuwr id:sc-cm4g46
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


@shared_stories.scenario("Reorder Tickets In Column", "Keep a ticket where it was moved in its column")  # id:st-2buejm id:sc-n9vyo3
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


@shared_stories.scenario("Reorder Tickets In Column", "Move a ticket above a ticket in another column")  # id:st-2buejm id:sc-mzhqzv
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
        #   -> self.moves.move_beside(almost-shipped)
        #   <- Hardening's Done with pet-visits above almost-shipped
        world.Ticket.load(PET_VISITS.name).move_before(world.Ticket.load(ALMOST_SHIPPED.name))

    @s.then('Hardening shows pet-visits above almost-shipped in its Done')
    def _(world):
        done = column_in(board_of(world), "Hardening")["done"]
        expect([ticket["name"] for ticket in done]).to(equal([PET_VISITS.name, ALMOST_SHIPPED.name]))

    @s.and_('Discovery no longer shows pet-visits')
    def _(world):
        expect(names_in(column_in(board_of(world), "Discovery"))).not_to(contain(PET_VISITS.name))


@shared_stories.scenario("Reorder Tickets In Column", "Close a ticket by moving it above a closed ticket")  # id:st-2buejm id:sc-gmnonj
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
        #   -> self.moves.move_beside(shipped-work)
        #   <- Complete with pet-visits above shipped-work
        world.Ticket.load(PET_VISITS.name).move_before(world.Ticket.load(SHIPPED_WORK.name))

    @s.then('Complete shows pet-visits above shipped-work')
    def _(world):
        complete = column_in(board_of(world), "Complete")
        expect(shown_in_order(complete, PET_VISITS.name, SHIPPED_WORK.name)).to(equal([PET_VISITS.name, SHIPPED_WORK.name]))


@shared_stories.scenario("Reorder Tickets In Column", "Keep a backlog item where it was moved")  # id:st-2buejm id:sc-cie07p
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


@shared_stories.scenario("Delete Ticket", "Delete a ticket and its session folder")  # id:st-xjmcav id:sc-6219ug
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


@shared_stories.scenario("Delete Ticket", "Refuse to delete a ticket the board does not have")  # id:st-xjmcav id:sc-1ao1hc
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


@shared_stories.scenario("Delete Ticket", "Delete a backlog item and its file")  # id:st-xjmcav id:sc-6r8ng0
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


@shared_stories.scenario("Delete Ticket", "Delete a parent backlog item with its children")  # id:st-xjmcav id:sc-j87uod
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


@shared_stories.scenario("Delete Ticket", "Delete a child backlog item, keeping its parent")  # id:st-xjmcav id:sc-qknrlt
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


@shared_stories.scenario("Tag Ticket Session", "Tag a ticket's session")  # id:st-crwdyo id:sc-xj9fag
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


@shared_stories.scenario("Tag Ticket Session", "Add a second tag")  # id:st-crwdyo id:sc-9aby9x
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


@shared_stories.scenario("Add Backlog Item", "Refuse an idea whose title another idea's file has")  # id:st-zop5l9 id:sc-4noll2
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


@shared_stories.scenario("Add Backlog Item", "Refuse an idea whose title gives its file no name")  # id:st-zop5l9 id:sc-1x1w10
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


@shared_stories.scenario("Start Backlog Item", "Refuse to start an idea whose name a ticket already has")  # id:st-0wl58d id:sc-b13f7b
def _(s):
    @s.given("the ticket pet-visits is on the board")
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.and_("the Backlog keeps an idea titled Pet visits")
    def _(world):
        world.kept = world.project.sessions / "_backlog" / f"{PET_VISITS.name}.md"
        world.kept.parent.mkdir(parents=True, exist_ok=True)
        world.kept.write_text(idea_file_text(PET_VISITS.title, PET_VISITS_TEXT), encoding="utf-8")

    @s.when("the Person starts that idea")
    def _(world):
        world.refusal = refusal_of(lambda: world.BacklogItem.load(PET_VISITS.title).start())

    @s.then("the board says a ticket named pet-visits already exists")
    def _(world):
        expect_refused(world.refusal, TicketNameTakenError, "a ticket named pet-visits already exists; give 'Pet visits' another title")

    @s.and_("the idea stays in the Backlog")
    def _(world):
        expect(world.kept.is_file()).to(equal(True))


# --- Comment On Ticket ----------------------------------------------------------------------------------------------

# Interaction: the words a person comments on checkout-flow.
@shared_stories.scenario("Comment On Ticket", "Comment on a ticket and send it to the chat")  # id:st-cssxmb id:sc-4c54sg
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
        checkout_flow_comments(world).send(anchor=world.subject["anchor"], chat=TICKET_CHAT)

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


@shared_stories.scenario("Comment On Ticket", "Keep a comment on a ticket without sending it")  # id:st-cssxmb id:sc-j8olro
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


@shared_stories.scenario("Comment On Ticket", "Send a kept comment on a ticket later")  # id:st-cssxmb id:sc-9b0uzm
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
        checkout_flow_comments(world).send_open(chat=TICKET_CHAT)

    @s.then("the chat's prompt is filled with one message holding the comment Split out the refunds and the ticket checkout-flow")
    def _(world):
        fills = fills_to_ticket_chat(world)
        expect((len(fills), REFUNDS_COMMENT in fills[0], f"ticket {CHECKOUT_FLOW.name}" in fills[0])).to(equal((1, True, True)))

    @s.and_("checkout-flow shows the comment as sent")
    def _(world):
        expect([comment["state"] for comment in comments_on_checkout_flow(world, world.subject["anchor"])]).to(equal(["sent"]))


@shared_stories.scenario("Comment On Ticket", "Clear a ticket's comment once the chat has worked on it")  # id:st-cssxmb id:sc-10oeit
def _(s):
    @s.given("the Person sent the comment Split out the refunds on checkout-flow to the chat")
    def _(world):
        seed_checkout_flow_with_text(world)
        seed_ticket_chat(world)
        world.subject = comment_on_checkout_flow(world, REFUNDS_COMMENT)
        checkout_flow_comments(world).send(anchor=world.subject["anchor"], chat=TICKET_CHAT)

    @s.and_("the chat's turn that worked on it has ended")
    def _(world):
        chat = world.Chat.load(TICKET_CHAT)
        taken = world.data_of(chat.check_in(is_busy=False))
        chat.confirm(message=taken[0]["message"], is_shown=True)
        chat.check_in(is_busy=True)
        chat.check_in(is_busy=False)

    @s.when("the Person clears the processed comments")
    def _(world):
        checkout_flow_comments(world).clear_processed()

    @s.then("checkout-flow's session keeps no comment on checkout-flow")
    def _(world):
        expect(comments_on_checkout_flow(world, world.subject["anchor"])).to(equal([]))

@shared_stories.scenario("Add Backlog Item", "Add an idea to the Backlog")  # id:st-zop5l9 id:sc-oma2aj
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


@shared_stories.scenario("Start Backlog Item", "Start a backlog item in a chosen folder")  # id:st-0wl58d id:sc-ijoqd5
def _(s):
    @s.given("the backlog item Gift cards is in the Backlog")
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG)

    @s.and_("the repository has the folders src/billing and src/visits")
    def _(world):
        world.project.seed_folders(BILLING_ROOT, VISITS_ROOT)

    @s.when("the Person starts Gift cards")
    def _(world):
        world.folders = world.Board.load().folders(path="")

    @s.then("the roots dialog lists the top folders of the repository")
    def _(world):
        expect(world.folders).to(equal(["src"]))

    @s.and_("Gift cards is still in the Backlog")
    def _(world):
        expect_backlog(world.data_of(world.Board.load().show()), [GIFT_CARDS_IN_BACKLOG.heading])

    @s.when("the Person chooses src/visits as its root")
    def _(world):
        world.started = world.data_of(world.BacklogItem.load(GIFT_CARDS_IN_BACKLOG.heading).start(path=VISITS_ROOT))

    @s.then("the ticket gift-cards is In progress in Discovery with root src/visits")
    def _(world):
        expect_placed(world.started, "Discovery", is_done=False)
        expect(world.started["session"]["workpath"]).to(equal(VISITS_ROOT))


@shared_stories.scenario("Start Backlog Item", "Keep the idea file with the new ticket")  # id:st-0wl58d id:sc-7ru4in
def _(s):
    @s.given("the backlog item Returns and refunds is the file .sessions/_backlog/returns-and-refunds.md")
    def _(world):
        world.idea_file = world.project.seed_backlog_file(RETURNS_AND_REFUNDS)
        world.idea_text = world.idea_file.read_text(encoding="utf-8")

    @s.when("the Person starts Returns and refunds on the whole repository")
    def _(world):
        world.started = world.data_of(world.BacklogItem.load(RETURNS_AND_REFUNDS.heading).start(scope="feature"))

    @s.then("the ticket returns-and-refunds is In progress in Discovery")
    def _(world):
        expect_placed(world.started, "Discovery", is_done=False)

    @s.and_("its session folder holds returns-and-refunds.md, text and all")
    def _(world):
        kept = world.project.sessions / "returns-and-refunds" / RETURNS_AND_REFUNDS.file_name
        expect(kept.read_text(encoding="utf-8")).to(equal(world.idea_text))

    @s.and_("its session log names the item's file")
    def _(world):
        expect((world.project.sessions / "returns-and-refunds" / "session.log").read_text(encoding="utf-8")).to(contain(str(world.idea_file)))

    @s.but_("the Backlog no longer shows Returns and refunds")
    def _(world):
        expect_backlog(world.data_of(world.Board.load().show()), [])


@shared_stories.scenario("Start Backlog Item", "Bring a ticket back from the Backlog with its work")  # id:st-0wl58d id:sc-asprpv
def _(s):
    @s.given("the ticket sign-up was moved back out of Discovery and waits in the Backlog as the backlog item Sign up")
    def _(world):
        world.project.seed_backlog_file(SIGN_UP_HELD_FILE, folder=SIGN_UP_HELD.name)

    @s.and_("its folder .sessions/_backlog/sign-up/ keeps its session log")
    def _(world):
        world.project.seed_session(SIGN_UP_HELD)

    @s.when("the Person starts Sign up")
    def _(world):
        world.started = world.data_of(world.BacklogItem.load(SIGN_UP_HELD.title).start())

    @s.then("sign-up is back on the board with its session log and session.json")
    def _(world):
        folder = world.project.sessions / SIGN_UP_HELD.name
        back = (world.started["name"], (folder / "session.log").read_text(encoding="utf-8"), (folder / "session.json").is_file())
        expect(back).to(equal((SIGN_UP_HELD.name, f"{SIGN_UP_HELD.log[0]}\n", True)))

    @s.but_("no new ticket is opened")
    def _(world):
        expect(tickets_on(world.data_of(world.Board.load().show()))).to(equal(["main", SIGN_UP_HELD.name]))


@shared_stories.scenario("Archive Ticket", "Archive a ticket off the board")  # id:st-wbe7cd id:sc-rklae4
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


@shared_stories.scenario("Archive Ticket", "Refuse to archive a ticket the board does not have")  # id:st-wbe7cd id:sc-dmtbeo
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

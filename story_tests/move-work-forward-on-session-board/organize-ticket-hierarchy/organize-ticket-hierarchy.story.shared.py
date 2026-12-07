"""Organize Ticket Hierarchy: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-session-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md.
Map: .context/story-map.md. Model: .context/kanban-model.md.

Only the stories of ticket maintain-tickets-on-board are here; the sub-epic's built stories stay in
steer-ticket-sessions.story.shared.py. Steps reach the board only through the namespace a tier hands them, so the domain
spec and the cdd tools spec replay the same steps. Each When carries its scenario's realization as comments.

Left to the board app's TypeScript specs, because only the page shows them: Display Child Tickets In Parent, Expand
Parent Ticket. Nest Child Branch And Session is set aside.
"""

from __future__ import annotations

import json

from expects import be_none, contain, equal, expect

from space.kanban.session_board_examples import (
    BILLING_REPORT,
    CHECKOUT_FLOW,
    CONFIRM_ORDER_CHILD,
    CONFIRM_ORDER_PULLED_OUT_DONE,
    GIFT_CARDS_IN_BACKLOG,
    ENTER_CARD_DETAILS,
    ENTER_CARD_DETAILS_CHILD,
    ENTER_CARD_DETAILS_IN_SPECIFICATION,
    ENTER_CARD_DETAILS_PULLED_OUT_DONE,
    PET_VISITS,
    PULLED_OUT_TITLE,
)
from space.kanban.card_name import TicketNameTakenError
from space.kanban.story_test import SharedStories, children_in, column_in, expect_placed, expect_refused, held_ticket_in, refusal_of, ticket_in
from space.kanban.ticket_tree import ParentLoopError, ParentMovesWithChildrenError

import json
from expects import be_none, contain, equal, expect
from space.kanban.card_name import TicketNameTakenError
from space.kanban.session_board_examples import (
    BILLING_REPORT,
    CHECKOUT_FLOW,
    ENTER_CARD_DETAILS,
    GIFT_CARDS_IN_BACKLOG,
    PET_VISITS,
)
from space.kanban.story_test import (
    SharedStories,
    column_in,
    expect_placed,
    expect_refused,
    refusal_of,
    ticket_in,
)

shared_stories = SharedStories("Organize Ticket Hierarchy")

# The ticket Gift cards opens as, named from its idea file.
GIFT_CARDS_TICKET = "gift-cards"


def board_of(world) -> dict:
    return world.data_of(world.Board.load().show())


def card_of(world, name: str) -> dict | None:
    """The ticket named name as a card of its own on the board; none when it shows in no column."""
    return ticket_in(board_of(world), name)


def saved_parent(world, seed) -> str:
    """The parent seed's session.json names; empty when it names none."""
    return json.loads((world.project.sessions / seed.name / "session.json").read_text(encoding="utf-8")).get("parent", "")


def backlog_titles(world) -> list[str]:
    """The titles of the items the Backlog shows, in its order."""
    return [item["title"] for item in column_in(board_of(world), "Backlog")["items"]]


@shared_stories.scenario("Add Child Ticket", "Add a child ticket by hand")  # id:st-jcqiem id:sc-d97h2v
def _(s):
    @s.given('the ticket checkout-flow is In progress in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.but_('checkout-flow has no child tickets')
    def _(world):
        # No other session is seeded.
        pass

    @s.when('the Person adds the child ticket Enter card details to checkout-flow')
    def _(world):
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # checkout-flow.add_child("Enter card details")
        #   -> self.session.hierarchy.open_child("enter-card-details", "Enter card details", scope="story")
        #   <- enter-card-details In progress in Discovery, its parent checkout-flow
        world.child = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).add_child(title=ENTER_CARD_DETAILS.title))

    @s.then('the ticket enter-card-details is In progress in Discovery with the parent checkout-flow')
    def _(world):
        expect_placed(world.child, "Discovery", is_done=False)
        expect((world.child["name"], world.child["session"]["parent"])).to(equal((ENTER_CARD_DETAILS_CHILD.name, CHECKOUT_FLOW.name)))

    @s.and_("checkout-flow's card holds enter-card-details (Display Child Tickets In Parent)")
    def _(world):
        expect(children_in(card_of(world, CHECKOUT_FLOW.name))).to(equal([ENTER_CARD_DETAILS_CHILD.name]))


@shared_stories.scenario("Add Child Ticket", "Drag a ticket onto a parent")  # id:st-jcqiem id:sc-lxo86b
def _(s):
    @s.given('the ticket pet-visits is In progress in Discovery with no parent')
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.and_('the ticket checkout-flow is In progress in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when('the Person makes pet-visits a child of checkout-flow')
    def _(world):
        # CardPlacement.ticket("pet-visits")
        #   <- pet-visits
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # pet-visits.reassign_parent(checkout-flow)
        #   -> self.session.hierarchy.set_parent(checkout-flow.session)
        #   <- pet-visits inside checkout-flow
        world.Ticket.load(PET_VISITS.name).reassign_parent(world.Ticket.load(CHECKOUT_FLOW.name))

    @s.then("checkout-flow's card holds pet-visits")
    def _(world):
        expect(children_in(card_of(world, CHECKOUT_FLOW.name))).to(equal([PET_VISITS.name]))

    @s.and_('no column shows pet-visits as a card of its own')
    def _(world):
        expect(card_of(world, PET_VISITS.name)).to(be_none)


@shared_stories.scenario("Detach Child Ticket", "Pull a child out of its parent")  # id:st-t3gk3f id:sc-62qsan
def _(s):
    @s.given('the ticket checkout-flow holds its child ticket enter-card-details in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.when('the Person pulls enter-card-details out of checkout-flow')
    def _(world):
        # CardPlacement.ticket("enter-card-details")
        #   <- enter-card-details
        # enter-card-details.pull_out()
        #   -> self.session.hierarchy.mark_pulled_out()
        #   <- enter-card-details pulled out, its parent still checkout-flow
        world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).pull_out()

    @s.then('enter-card-details shows as a card of its own beside checkout-flow, titled Checkout flow.Enter card details')
    def _(world):
        child, parent = card_of(world, ENTER_CARD_DETAILS_CHILD.name), card_of(world, CHECKOUT_FLOW.name)
        expect((child["title"], child["column"]["name"])).to(equal((PULLED_OUT_TITLE, parent["column"]["name"])))

    @s.and_('enter-card-details still has the parent checkout-flow')
    def _(world):
        expect(card_of(world, ENTER_CARD_DETAILS_CHILD.name)["session"]["parent"]).to(equal(CHECKOUT_FLOW.name))

    @s.and_("checkout-flow's card holds a dashed row for enter-card-details")
    def _(world):
        rows = [(child["name"], child["is_pulled_out"]) for child in card_of(world, CHECKOUT_FLOW.name)["children"]]
        expect(rows).to(equal([(ENTER_CARD_DETAILS_CHILD.name, True)]))


@shared_stories.scenario("Detach Child Ticket", "Move a pulled-out child like any ticket")  # id:st-t3gk3f id:sc-coy925
def _(s):
    @s.given('the ticket enter-card-details was pulled out of checkout-flow and is Done in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_PULLED_OUT_DONE)

    @s.when('the Person moves enter-card-details to Specification')
    def _(world):
        # CardPlacement.ticket("enter-card-details")
        #   <- enter-card-details
        # enter-card-details.move_next()
        #   <- enter-card-details in Specification, its parent still checkout-flow
        world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).move_next()

    @s.then('the Specification column shows enter-card-details')
    def _(world):
        expect_placed(card_of(world, ENTER_CARD_DETAILS_CHILD.name), "Specification", is_done=False)

    @s.and_('enter-card-details still has the parent checkout-flow (Place Parent At Leftmost Child Stage)')
    def _(world):
        expect(card_of(world, ENTER_CARD_DETAILS_CHILD.name)["session"]["parent"]).to(equal(CHECKOUT_FLOW.name))


@shared_stories.scenario("Reassign Ticket Parent", "Move a child to another parent")  # id:st-ksg8wj id:sc-83qdmm
def _(s):
    @s.given('the ticket enter-card-details is a child of checkout-flow')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.and_('the ticket billing-report is In progress in Discovery')
    def _(world):
        world.project.seed_session(BILLING_REPORT)

    @s.when('the Person makes billing-report the parent of enter-card-details')
    def _(world):
        # CardPlacement.ticket("enter-card-details")
        #   <- enter-card-details
        # CardPlacement.ticket("billing-report")
        #   <- billing-report
        # enter-card-details.reassign_parent(billing-report)
        #   -> self.session.hierarchy.set_parent(billing-report.session)
        #   <- enter-card-details, its parent billing-report
        world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).reassign_parent(world.Ticket.load(BILLING_REPORT.name))

    @s.then("billing-report's card holds enter-card-details")
    def _(world):
        expect(children_in(card_of(world, BILLING_REPORT.name))).to(equal([ENTER_CARD_DETAILS_CHILD.name]))

    @s.and_("checkout-flow's card no longer holds enter-card-details")
    def _(world):
        expect(children_in(card_of(world, CHECKOUT_FLOW.name))).to(equal([]))

    @s.and_("enter-card-details' session.json names billing-report as its parent")
    def _(world):
        expect(saved_parent(world, ENTER_CARD_DETAILS_CHILD)).to(equal(BILLING_REPORT.name))


@shared_stories.scenario("Reassign Ticket Parent", "Take a child off its parent")  # id:st-ksg8wj id:sc-dkah3f
def _(s):
    @s.given('the ticket enter-card-details is a child of checkout-flow')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.when('the Person takes enter-card-details off checkout-flow')
    def _(world):
        # CardPlacement.ticket("enter-card-details")
        #   <- enter-card-details
        # enter-card-details.reassign_parent(None)
        #   -> self.session.hierarchy.set_parent(None)
        #   <- enter-card-details with no parent
        world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).reassign_parent(None)

    @s.then('enter-card-details shows as a card of its own with no parent')
    def _(world):
        child = card_of(world, ENTER_CARD_DETAILS_CHILD.name)
        expect((child["title"], child["session"]["parent"])).to(equal((ENTER_CARD_DETAILS_CHILD.title, "")))

    @s.and_("checkout-flow's card holds no row for enter-card-details, dashed or not")
    def _(world):
        expect(children_in(card_of(world, CHECKOUT_FLOW.name))).to(equal([]))

    @s.and_("enter-card-details' session.json names no parent")
    def _(world):
        expect(saved_parent(world, ENTER_CARD_DETAILS_CHILD)).to(equal(""))


@shared_stories.scenario("Reassign Ticket Parent", "Start a Backlog item under a ticket")  # id:st-ksg8wj id:sc-m1bl4h
def _(s):
    @s.given('the backlog item Gift cards is in the Backlog')
    def _(world):
        world.project.seed_backlog_file(GIFT_CARDS_IN_BACKLOG)

    @s.and_('the ticket checkout-flow is In progress in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when('the Person starts Gift cards as a child of checkout-flow')
    def _(world):
        # BoardReads.backlog_item_called("Gift cards")
        #   <- Gift cards
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # Gift cards.start_under(checkout-flow)
        #   -> self.start()
        #   -> gift-cards.reassign_parent(checkout-flow)
        #   <- gift-cards In progress in Discovery, its parent checkout-flow
        world.BacklogItem.load(GIFT_CARDS_IN_BACKLOG.heading).start_under(world.Ticket.load(CHECKOUT_FLOW.name))

    @s.then("checkout-flow's card holds gift-cards")
    def _(world):
        expect(children_in(card_of(world, CHECKOUT_FLOW.name))).to(equal([GIFT_CARDS_TICKET]))

    @s.and_('the Backlog no longer shows Gift cards')
    def _(world):
        expect([item["title"] for item in column_in(board_of(world), "Backlog")["items"]]).not_to(contain(GIFT_CARDS_IN_BACKLOG.heading))


@shared_stories.scenario("Reassign Ticket Parent", "Refuse to make a ticket a child of its own child")  # id:st-ksg8wj id:sc-s45fao
def _(s):
    @s.given('the ticket checkout-flow holds its child ticket enter-card-details')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.when('the Person tries to make checkout-flow a child of enter-card-details')
    def _(world):
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # CardPlacement.ticket("enter-card-details")
        #   <- enter-card-details
        # checkout-flow.reassign_parent(enter-card-details)
        #   -> self.tree.can_be_child_of(enter-card-details)
        #   <- refused: ParentLoopError
        world.refusal = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).reassign_parent(world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name)))

    @s.then('checkout-flow keeps no parent')
    def _(world):
        expect_refused(world.refusal, ParentLoopError, "enter-card-details cannot be the parent of checkout-flow: it is checkout-flow or one of its children")
        expect(saved_parent(world, CHECKOUT_FLOW)).to(equal(""))

    @s.and_("enter-card-details' card does not offer itself as a place to drop checkout-flow")
    def _(world):
        expect(card_of(world, CHECKOUT_FLOW.name)["parent_choices"]).not_to(contain(ENTER_CARD_DETAILS_CHILD.name))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Show a parent in its earliest child's stage")  # id:st-j97a83 id:sc-je63c2
def _(s):
    @s.given('the ticket checkout-flow has the child tickets enter-card-details in Specification and confirm-order in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_IN_SPECIFICATION)
        world.project.seed_session(CONFIRM_ORDER_CHILD)

    @s.when('the board shows checkout-flow')
    def _(world):
        # Board.show()
        #   -> checkout-flow.column
        #      -> self.children
        #   <- checkout-flow in Discovery, the stage of its leftmost child
        world.parent = card_of(world, CHECKOUT_FLOW.name)

    @s.then('checkout-flow shows in the Discovery column')
    def _(world):
        expect(world.parent["column"]["name"]).to(equal("Discovery"))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Move a parent on when its last child moves on")  # id:st-j97a83 id:sc-y5808y
def _(s):
    @s.given('the ticket checkout-flow has the child tickets enter-card-details in Specification and confirm-order, pulled out of it, Done in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_IN_SPECIFICATION)
        world.project.seed_session(CONFIRM_ORDER_PULLED_OUT_DONE)

    @s.when('the Person moves confirm-order to Specification')
    def _(world):
        # CardPlacement.ticket("confirm-order")
        #   <- confirm-order
        # confirm-order.move_next()
        #   <- confirm-order in Specification
        # Board.show()
        #   -> checkout-flow.column
        #      -> self.children
        #   <- checkout-flow in Specification, the stage of its leftmost child
        world.Ticket.load(CONFIRM_ORDER_CHILD.name).move_next()

    @s.then('checkout-flow shows in the Specification column')
    def _(world):
        expect(card_of(world, CHECKOUT_FLOW.name)["column"]["name"]).to(equal("Specification"))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Refuse to move a parent by hand")  # id:st-j97a83 id:sc-zdgjy7
def _(s):
    @s.given('the ticket checkout-flow has the child ticket confirm-order in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)

    @s.when('the Person tries to move checkout-flow to Specification')
    def _(world):
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # checkout-flow.move_next()
        #   -> self.children
        #   <- checkout-flow, still in Discovery: a parent moves only with its children
        world.refusal = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).move_next())

    @s.then('checkout-flow stays in the Discovery column')
    def _(world):
        expect_refused(world.refusal, ParentMovesWithChildrenError, "checkout-flow has child tickets; a parent moves only with its children")
        expect_placed(card_of(world, CHECKOUT_FLOW.name), "Discovery", is_done=False)


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Move a parent to the Backlog with its children")  # id:st-j97a83 id:sc-jg2ib6
def _(s):
    @s.given('the ticket checkout-flow has the child ticket confirm-order in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)

    @s.when('the Person moves checkout-flow to the Backlog')
    def _(world):
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # checkout-flow.move_to("Backlog")
        #   -> confirm-order.to_backlog()
        #   -> self.to_backlog()
        #   <- the backlog item Checkout flow
        world.Ticket.load(CHECKOUT_FLOW.name).move_to(stage="Backlog")

    @s.then('the Backlog shows the backlog items Checkout flow and Confirm order')
    def _(world):
        expect(sorted(backlog_titles(world))).to(equal(sorted([CHECKOUT_FLOW.title, CONFIRM_ORDER_CHILD.title])))

    @s.and_('neither checkout-flow nor confirm-order shows in a stage')
    def _(world):
        board = board_of(world)
        expect([held_ticket_in(board, CHECKOUT_FLOW.name), held_ticket_in(board, CONFIRM_ORDER_CHILD.name)]).to(equal([None, None]))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Start a parent kept in the Backlog with its children")  # id:st-j97a83 id:sc-ft5mab
def _(s):
    @s.given('the ticket checkout-flow was moved to the Backlog with its child ticket confirm-order')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)
        world.Ticket.load(CHECKOUT_FLOW.name).move_to(stage="Backlog")

    @s.when('the Person starts Checkout flow')
    def _(world):
        # Backlog.item("Checkout flow")
        #   <- Checkout flow
        # Checkout flow.start()
        #   -> the items kept with the tickets whose parent is checkout-flow
        #   -> Confirm order.start()
        #   <- checkout-flow in Discovery
        world.BacklogItem.load(CHECKOUT_FLOW.title).start()

    @s.then('checkout-flow is back in Discovery with the child ticket confirm-order')
    def _(world):
        card = card_of(world, CHECKOUT_FLOW.name)
        expect((card["column"]["name"], children_in(card))).to(equal(("Discovery", [CONFIRM_ORDER_CHILD.name])))

    @s.and_('the Backlog shows neither Checkout flow nor Confirm order')
    def _(world):
        expect(backlog_titles(world)).to(equal([]))


@shared_stories.scenario("Add Child Ticket", "Refuse a child whose title makes the name of a ticket already there")  # id:st-jcqiem id:sc-s62ams
def _(s):
    @s.given("the ticket checkout-flow is on the board")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when("the Person adds the child ticket CHECKOUT FLOW to checkout-flow")
    def _(world):
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # checkout-flow.add_child("CHECKOUT FLOW")
        #   -> CardPlacement.free_name_for("CHECKOUT FLOW")
        #   <- TicketNameTakenError: a ticket named checkout-flow already exists
        world.refusal = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).add_child(title=CHECKOUT_FLOW.title.upper()))

    @s.then("the board says a ticket named checkout-flow already exists")
    def _(world):
        expect_refused(world.refusal, TicketNameTakenError, "a ticket named checkout-flow already exists; give 'CHECKOUT FLOW' another title")

    @s.and_("checkout-flow has no parent")
    def _(world):
        saved = json.loads((world.project.sessions / CHECKOUT_FLOW.name / "session.json").read_text(encoding="utf-8"))
        expect(saved.get("parent", "")).to(equal(""))

@shared_stories.scenario("Split Ticket Into Child Tickets", "Ask the chat to split a ticket into child tickets")  # id:st-q799sy id:sc-v8svpa
def _(s):
    # The chat connected here, and the prompt the board app fills in it, are the board app's; this scenario starts
    # where the chat opens the child ticket through ticket.create.
    @s.given("checkout-flow is the active ticket and a chat is connected")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_active(CHECKOUT_FLOW)

    @s.when("the chat opens a child ticket Enter card details with parent checkout-flow")
    def _(world):
        world.opened = world.data_of(world.Ticket.create(title=ENTER_CARD_DETAILS.title, scope=ENTER_CARD_DETAILS.scope, parent=ENTER_CARD_DETAILS.parent))

    @s.then("enter-card-details is In progress in Discovery")
    def _(world):
        expect_placed(world.opened, "Discovery", is_done=False)

    @s.and_("its details read enter-card-details · story of checkout-flow")
    def _(world):
        expect((world.opened["name"], world.opened["session"]["scope"], world.opened["session"]["parent"])).to(equal(("enter-card-details", "story", CHECKOUT_FLOW.name)))

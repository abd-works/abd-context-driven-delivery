"""Organize Ticket Hierarchy: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md.
Map: .context/story-map.md. Model: .context/kanban-model.md.

Only the stories of ticket maintain-tickets-on-board are here; the sub-epic's built stories stay in
steer-ticket-sessions.story.shared.py. Steps reach the board only through the namespace a tier hands them, so the domain
spec and the cdd tools spec replay the same steps. Each When carries its scenario's realization as comments.

Left to the board app's TypeScript specs, because only the page shows them: Display Child Tickets In Parent, Expand
Parent Ticket. Nest Child Branch And Session is set aside.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from typing import Iterator
from unittest.mock import patch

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
    STAMP,
)
from harness.installation.json_file import JsonFile
from harness.process.file_swap import FileSwap
from space.kanban.board import NotAStageError
from space.kanban.card_name import TicketNameTakenError
from space.kanban.story_test import SharedStories, children_in, column_in, expect_placed, names_in, expect_refused, held_ticket_in, refusal_of, ticket_in
from space.kanban.ticket_tree import ParentLoopError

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

# A session.json a killed writer left half written.
HALF_WRITTEN_RECORD = '{"name": "enter-card-details", "title": "Ent'

# enter-card-details pulled out of checkout-flow and moved on to Implementation.
ENTER_CARD_DETAILS_PULLED_OUT_IN_IMPLEMENTATION = replace(
    ENTER_CARD_DETAILS_CHILD.with_log(f"{STAMP} move Implementation no-chat"), fields={**ENTER_CARD_DETAILS_CHILD.fields, "pulled_out": True}
)


def record_text(world, seed) -> str:
    """The text of seed's session.json as it is on disk."""
    return (world.project.sessions / seed.name / "session.json").read_text(encoding="utf-8")


def names_in_column(world, column: str) -> list[str]:
    """Every ticket the column shows, a card of its own or held in its parent's card."""
    shown = column_in(board_of(world), column)
    cards = [*shown.get("in_progress", []), *shown.get("done", [])]
    return [name for card in cards for name in [card["name"], *[child["name"] for child in card.get("children", [])]]]


@contextmanager
def writes_refused(path: Path) -> Iterator[None]:
    """Every write of the JSON file at path refused while it holds, as when another program holds it open."""
    held_open, written = path.resolve(), JsonFile.write

    def write(file: JsonFile, json_object):
        if Path(file.path).resolve() == held_open:
            raise PermissionError(f"{file.path} is held open by another program")
        return written(file, json_object)

    with patch.object(JsonFile, "write", write):
        yield


@contextmanager
def put_backs_refused(path: Path) -> Iterator[None]:
    """Every put back of the file at path, written whole as it was (*FileSwap.write_bytes*), refused while it holds, as
    when another program takes hold of it between the write and its put back."""
    held_open, put_back = path.resolve(), FileSwap.write_bytes

    def write_bytes(swap: FileSwap, data: bytes):
        if swap._target.resolve() == held_open:
            raise PermissionError(f"{swap._target} was taken hold of by another program")
        return put_back(swap, data)

    with patch.object(FileSwap, "write_bytes", write_bytes):
        yield



@shared_stories.scenario("Add Child Ticket", "Add a child ticket by hand")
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


@shared_stories.scenario("Add Child Ticket", "Drag a ticket onto a parent")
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


@shared_stories.scenario("Detach Child Ticket", "Pull a child out of its parent")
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


@shared_stories.scenario("Detach Child Ticket", "Move a pulled-out child like any ticket")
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


@shared_stories.scenario("Detach Child Ticket", "Drag a child out of its parent into another stage in one move")
def _(s):
    @s.given("the ticket checkout-flow holds its child ticket enter-card-details in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.when("the Person drags enter-card-details out of checkout-flow's card into Specification")
    def _(world):
        # CardPlacement.ticket("enter-card-details")
        #   <- enter-card-details
        # enter-card-details.drop_in_stage("Specification", done=False, keeps_parent=True)
        #   -> self.moves.drop_in_stage(...)
        #      -> board.stage("Specification")
        #     -> lands: enter-card-details is not in Specification's In progress
        #     -> self.marks.refuse_unreadable()
        #     -> self.session.hierarchy.leaving_parent(keeps_parent=True)
        #     -> self.moves._placed_with_children(Specification, False, leaving)
        #        -> self.marks.place(Specification, IN_PROGRESS, leaving)
        #     -> self.forget_reads()
        #   <- enter-card-details In progress in Specification, pulled out, its parent still checkout-flow
        world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).drop_in_stage(stage="Specification", done=False, keeps_parent=True)

    @s.then("the Specification column shows enter-card-details as a card of its own")
    def _(world):
        expect_placed(card_of(world, ENTER_CARD_DETAILS_CHILD.name), "Specification", is_done=False)

    @s.and_("enter-card-details still has the parent checkout-flow, which keeps a dashed row for it")
    def _(world):
        child = card_of(world, ENTER_CARD_DETAILS_CHILD.name)
        rows = [(row["name"], row["is_pulled_out"]) for row in world.data_of(world.Ticket.load(CHECKOUT_FLOW.name))["children"]]
        expect((child["session"]["parent"], rows)).to(equal((CHECKOUT_FLOW.name, [(ENTER_CARD_DETAILS_CHILD.name, True)])))


@shared_stories.scenario("Detach Child Ticket", "Leave a child in its parent when the stage it is dragged into refuses it")
def _(s):
    @s.given("the ticket checkout-flow holds its child ticket enter-card-details in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.when("the Person drags enter-card-details out of checkout-flow's card into Review, a stage the board does not have")
    def _(world):
        # CardPlacement.ticket("enter-card-details")
        #   <- enter-card-details
        # enter-card-details.drop_in_stage("Review", done=False, keeps_parent=True)
        #   -> self.moves.drop_in_stage(...)
        #      -> board.stage("Review")
        #   <- NotAStageError, before anything is written
        ticket = world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name)
        world.refusal = refusal_of(lambda: ticket.drop_in_stage(stage="Review", done=False, keeps_parent=True))

    @s.then("the drag is refused, naming Review")
    def _(world):
        expect_refused(world.refusal, NotAStageError, "'Review' is not a stage a ticket can be moved into")

    @s.and_("checkout-flow's card still holds enter-card-details, not pulled out")
    def _(world):
        rows = [(child["name"], child["is_pulled_out"]) for child in card_of(world, CHECKOUT_FLOW.name)["children"]]
        expect(rows).to(equal([(ENTER_CARD_DETAILS_CHILD.name, False)]))


@shared_stories.scenario("Detach Child Ticket", "Drag a child out of its parent into another stage with no parent")
def _(s):
    @s.given("the ticket checkout-flow holds its child ticket enter-card-details in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.when("the Person drags enter-card-details out of checkout-flow's card into Specification, taking it off its parent")
    def _(world):
        # enter-card-details.drop_in_stage("Specification", done=False, keeps_parent=False)
        #   -> self.moves.drop_in_stage(...)
        #      -> self.session.hierarchy.leaving_parent(keeps_parent=False)
        #      -> self.moves._placed_with_children(Specification, False, leaving)
        #   <- enter-card-details In progress in Specification, with no parent
        world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).drop_in_stage(stage="Specification", done=False, keeps_parent=False)

    @s.then("the Specification column shows enter-card-details as a ticket of its own")
    def _(world):
        expect_placed(card_of(world, ENTER_CARD_DETAILS_CHILD.name), "Specification", is_done=False)

    @s.and_("enter-card-details has no parent, and checkout-flow's card holds no row for it")
    def _(world):
        rows = [row["name"] for row in world.data_of(world.Ticket.load(CHECKOUT_FLOW.name))["children"]]
        expect((saved_parent(world, ENTER_CARD_DETAILS_CHILD), rows)).to(equal(("", [])))


@shared_stories.scenario("Detach Child Ticket", "Drag a child out of its parent onto the list it is in already")
def _(s):
    @s.given("the ticket checkout-flow holds its child ticket enter-card-details In progress in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.when("the Person drags enter-card-details out of checkout-flow's card into Discovery's In progress")
    def _(world):
        # enter-card-details.drop_in_stage("Discovery", done=False, keeps_parent=True)
        #   -> self.moves.drop_in_stage(...)
        #      -> lands: none, it is in Discovery's In progress already
        #      -> self.session.hierarchy.mark_pulled_out()
        #   <- enter-card-details pulled out, In progress in Discovery
        world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).drop_in_stage(stage="Discovery", done=False, keeps_parent=True)

    @s.then("the Discovery column shows enter-card-details as a card of its own, In progress")
    def _(world):
        expect_placed(card_of(world, ENTER_CARD_DETAILS_CHILD.name), "Discovery", is_done=False)

    @s.and_("enter-card-details still has the parent checkout-flow, which keeps a dashed row for it")
    def _(world):
        rows = [(row["name"], row["is_pulled_out"]) for row in world.data_of(world.Ticket.load(CHECKOUT_FLOW.name))["children"]]
        expect((saved_parent(world, ENTER_CARD_DETAILS_CHILD), rows)).to(equal((CHECKOUT_FLOW.name, [(ENTER_CARD_DETAILS_CHILD.name, True)])))


@shared_stories.scenario("Detach Child Ticket", "Leave a child in its parent when its record cannot be read")
def _(s):
    @s.given("the ticket checkout-flow holds its child ticket enter-card-details in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.and_("enter-card-details' session.json was left half written")
    def _(world):
        world.project.seed_session_json_text(ENTER_CARD_DETAILS_CHILD, HALF_WRITTEN_RECORD)

    @s.when("the Person drags enter-card-details out of checkout-flow's card into Specification")
    def _(world):
        # enter-card-details.drop_in_stage("Specification", done=False, keeps_parent=True)
        #   -> self.moves.drop_in_stage(...)
        #      -> enter-card-details.marks.refuse_unreadable()
        #   <- JsonFileUnreadable, naming enter-card-details' session.json, before anything is written
        dropping = lambda: world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name).drop_in_stage(stage="Specification", done=False, keeps_parent=True)
        world.refusal = refusal_of(dropping)

    @s.then("the drag is refused, naming enter-card-details' session.json")
    def _(world):
        expect(str(world.refusal)).to(contain(ENTER_CARD_DETAILS_CHILD.name, "session.json"))

    @s.and_("enter-card-details' session.json is left as it was")
    def _(world):
        expect(record_text(world, ENTER_CARD_DETAILS_CHILD)).to(equal(HALF_WRITTEN_RECORD))


@shared_stories.scenario("Detach Child Ticket", "Leave a child in its parent when its move cannot be saved")
def _(s):
    @s.given("the ticket checkout-flow holds its child ticket enter-card-details in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.and_("enter-card-details' session.json cannot be written")
    def _(world):
        world.held_open = world.project.sessions / ENTER_CARD_DETAILS_CHILD.name / "session.json"

    @s.when("the Person drags enter-card-details out of checkout-flow's card into Specification")
    def _(world):
        # enter-card-details.drop_in_stage("Specification", done=False, keeps_parent=True)
        #   -> self.moves.drop_in_stage(...)
        #      -> self.moves._placed_with_children(Specification, False, leaving)
        #         -> self.marks.place(Specification, IN_PROGRESS, leaving)
        #   <- the write's failure, with nothing written: the child leaves the card in the same write
        ticket = world.Ticket.load(ENTER_CARD_DETAILS_CHILD.name)
        with writes_refused(world.held_open):
            world.refusal = refusal_of(lambda: ticket.drop_in_stage(stage="Specification", done=False, keeps_parent=True))

    @s.then("the drag is refused, saying why the file could not be written")
    def _(world):
        expect(str(world.refusal)).to(contain("held open by another program"))

    @s.and_("checkout-flow's card still holds enter-card-details in Discovery, not pulled out")
    def _(world):
        rows = [(child["name"], child["is_pulled_out"]) for child in card_of(world, CHECKOUT_FLOW.name)["children"]]
        expect((rows, CHECKOUT_FLOW.name in names_in_column(world, "Discovery"))).to(equal(([(ENTER_CARD_DETAILS_CHILD.name, False)], True)))


@shared_stories.scenario("Reassign Ticket Parent", "Move a child to another parent")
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


@shared_stories.scenario("Reassign Ticket Parent", "Take a child off its parent")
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


@shared_stories.scenario("Reassign Ticket Parent", "Start a Backlog item under a ticket")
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


@shared_stories.scenario("Reassign Ticket Parent", "Refuse to make a ticket a child of its own child")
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


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Show a parent in its earliest child's stage")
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


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Move a parent on when its last child moves on")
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


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Move a parent into a stage with its children")
def _(s):
    @s.given('the ticket checkout-flow has the child ticket confirm-order in Discovery')
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)

    @s.when("the Person moves checkout-flow to Specification")
    def _(world):
        # CardPlacement.ticket("checkout-flow")
        #   <- checkout-flow
        # checkout-flow.move_to("Specification")
        #   -> self.children
        #      -> confirm-order.move_to("Specification")
        #   <- checkout-flow in Specification, with confirm-order
        world.Ticket.load(CHECKOUT_FLOW.name).move_to(stage="Specification")

    @s.then("checkout-flow shows in the Specification [column](../../../space/kanban/.context/kanban-model.md#column)")
    def _(world):
        expect_placed(card_of(world, CHECKOUT_FLOW.name), "Specification", is_done=False)

    @s.then("confirm-order shows in the Specification column with it")
    def _(world):
        expect(world.data_of(world.Ticket.load(CONFIRM_ORDER_CHILD.name))["column"]["name"]).to(equal("Specification"))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Move a parent to the Backlog with its children")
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


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Start a parent kept in the Backlog with its children")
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


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "Drop a parent into a stage, leaving a child already past it where it is")
def _(s):
    @s.given("the ticket checkout-flow has the child ticket confirm-order in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)

    @s.and_("its child enter-card-details, pulled out, is in Implementation")
    def _(world):
        world.project.seed_session(ENTER_CARD_DETAILS_PULLED_OUT_IN_IMPLEMENTATION)

    @s.when("the Person drops checkout-flow into Specification")
    def _(world):
        # checkout-flow.drop_in_stage("Specification", done=False, keeps_parent=True)
        #   -> self.moves.drop_in_stage(...)
        #      -> self.moves._placed_with_children(Specification, False)
        #         -> confirm-order.marks.place(Specification, IN_PROGRESS)
        #   <- checkout-flow in Specification with confirm-order; enter-card-details left in Implementation
        world.Ticket.load(CHECKOUT_FLOW.name).drop_in_stage(stage="Specification", done=False, keeps_parent=True)

    @s.then("confirm-order shows in the Specification column")
    def _(world):
        expect(names_in_column(world, "Specification")).to(contain(CONFIRM_ORDER_CHILD.name))

    @s.and_("enter-card-details still shows in Implementation")
    def _(world):
        expect(names_in_column(world, "Implementation")).to(contain(ENTER_CARD_DETAILS_CHILD.name))

    @s.and_("checkout-flow shows in Specification, the stage of its child furthest back")
    def _(world):
        expect(names_in_column(world, "Specification")).to(contain(CHECKOUT_FLOW.name))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "A parent dropped with its children moves with all of them or none")
def _(s):
    @s.given("the ticket checkout-flow has the child ticket confirm-order in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)

    @s.and_("checkout-flow's session.json cannot be written")
    def _(world):
        world.held_open = world.project.sessions / CHECKOUT_FLOW.name / "session.json"
        world.child_before = record_text(world, CONFIRM_ORDER_CHILD)

    @s.when("the Person drops checkout-flow into Specification")
    def _(world):
        # checkout-flow.drop_in_stage("Specification", done=False, keeps_parent=True)
        #   -> self.moves.drop_in_stage(...)
        #      -> self.moves._placed_with_children(Specification, False)
        #         -> RecordChanges([confirm-order.marks.placing(...), checkout-flow.marks.placing(...)]).write()
        #   <- the write's failure; confirm-order's session.json put back as it was
        ticket = world.Ticket.load(CHECKOUT_FLOW.name)
        with writes_refused(world.held_open):
            world.refusal = refusal_of(lambda: ticket.drop_in_stage(stage="Specification", done=False, keeps_parent=True))

    @s.then("the drop is refused, saying why checkout-flow's session.json could not be written")
    def _(world):
        expect(str(world.refusal)).to(contain("held open by another program"))

    @s.and_("confirm-order's session.json is left as it was, in Discovery")
    def _(world):
        expect(record_text(world, CONFIRM_ORDER_CHILD)).to(equal(world.child_before))

    @s.and_("checkout-flow still shows in Discovery with confirm-order")
    def _(world):
        expect((CHECKOUT_FLOW.name in names_in_column(world, "Discovery"), CONFIRM_ORDER_CHILD.name in names_in_column(world, "Discovery"))).to(equal((True, True)))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "A failed family move puts back every ticket it can, and says which it could not")
def _(s):
    @s.given("the ticket checkout-flow has the child tickets confirm-order and enter-card-details in Discovery")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session(CONFIRM_ORDER_CHILD)
        world.project.seed_session(ENTER_CARD_DETAILS_CHILD)

    @s.and_("checkout-flow's session.json cannot be written")
    def _(world):
        world.held_open = world.project.sessions / CHECKOUT_FLOW.name / "session.json"
        world.child_before = record_text(world, CONFIRM_ORDER_CHILD)

    @s.and_("enter-card-details' session.json cannot be put back")
    def _(world):
        world.taken_hold_of = world.project.sessions / ENTER_CARD_DETAILS_CHILD.name / "session.json"

    @s.when("the Person drops checkout-flow into Specification")
    def _(world):
        # checkout-flow.drop_in_stage("Specification", done=False, keeps_parent=True)
        #   -> self.moves._placed_with_children(Specification, False)
        #      -> RecordChanges([confirm-order..., enter-card-details..., checkout-flow...]).write()
        #         -> enter-card-details.put_back(), confirm-order.put_back(): each tried, a failure added as a note
        #   <- the write's failure, with a note naming enter-card-details' session.json, not put back
        ticket = world.Ticket.load(CHECKOUT_FLOW.name)
        with writes_refused(world.held_open), put_backs_refused(world.taken_hold_of):
            world.refusal = refusal_of(lambda: ticket.drop_in_stage(stage="Specification", done=False, keeps_parent=True))

    @s.then("the drop is refused, saying why checkout-flow's session.json could not be written and that enter-card-details' could not be put back")
    def _(world):
        said = "\n".join([str(world.refusal), *getattr(world.refusal, "__notes__", [])])
        expect((said.splitlines()[0], "taken hold of by another program" in said)).to(
            equal((f"{world.held_open} is held open by another program", True)))

    @s.and_("confirm-order's session.json is left as it was, in Discovery")
    def _(world):
        expect(record_text(world, CONFIRM_ORDER_CHILD)).to(equal(world.child_before))


@shared_stories.scenario("Place Parent At Leftmost Child Stage", "A closed parent dropped into a stage stays closed when its move cannot be saved")
def _(s):
    @s.given("the ticket checkout-flow is closed in Complete with its closed child ticket confirm-order")
    def _(world):
        world.project.seed_session(replace(CHECKOUT_FLOW, folder="_complete"))
        world.project.seed_session(replace(CONFIRM_ORDER_CHILD, folder="_complete"))

    @s.and_("checkout-flow's session.json cannot be written once it is reopened")
    def _(world):
        world.held_open = world.project.sessions / CHECKOUT_FLOW.name / "session.json"

    @s.when("the Person drops checkout-flow into Specification")
    def _(world):
        # checkout-flow.drop_in_stage("Specification", done=False, keeps_parent=True)
        #   -> self.moves._placed_with_children(Specification, False)
        #      -> self.moves.reopened(), then RecordChanges([checkout-flow.marks.placing(...)]).write()
        #      -> on its failure, checkout-flow.session.folder.move_to_closed()
        #   <- the write's failure; checkout-flow's folder back in Complete
        ticket = world.Ticket.load(CHECKOUT_FLOW.name)
        with writes_refused(world.held_open):
            world.refusal = refusal_of(lambda: ticket.drop_in_stage(stage="Specification", done=False, keeps_parent=True))

    @s.then("the drop is refused, saying why checkout-flow's session.json could not be written")
    def _(world):
        expect(str(world.refusal)).to(contain("held open by another program"))

    @s.and_("checkout-flow still shows in Complete, and in no stage")
    def _(world):
        board = board_of(world)
        shown_in = [column["name"] for column in board["columns"] if CHECKOUT_FLOW.name in names_in(column)]
        expect(shown_in).to(equal(["Complete"]))


@shared_stories.scenario("Add Child Ticket", "Refuse a child whose title makes the name of a ticket already there")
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

@shared_stories.scenario("Split Ticket Into Child Tickets", "Ask the chat to split a ticket into child tickets")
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

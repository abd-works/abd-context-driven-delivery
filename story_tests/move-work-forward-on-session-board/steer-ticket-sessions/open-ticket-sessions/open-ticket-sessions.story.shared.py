"""Open Ticket Sessions: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-session-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md, story_tests/move-work-forward-on-session-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md, story_tests/move-work-forward-on-session-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md, story_tests/move-work-forward-on-session-board/maintain-tickets/maintain_tickets_story.test.md and story_tests/move-work-forward-on-session-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md.
Map: .context/story-map.md#e-steer-ticket-sessions. Model: .context/kanban-model.md.

Steps reach the board only through the namespace a tier hands them (`world.Ticket`, `world.BacklogItem`, `world.Board`),
so the domain spec and the cdd tools spec replay the same steps.

Covered by the board app's TypeScript client specs in space/kanban/app, not here, because they have no Python
operation: Add Backlog Item "Keep Add off with no title"; Open Ticket Session "Ask a chat to open a ticket", "Keep +
Ticket off with no chat"; Close Active Session "Close the active session from its card" (a slash command sent to the
chat); Activate Ticket "Cancel the switch"; Split Ticket Into Child Tickets "Keep Split off where nothing can take the
prompt", "Keep Split off on a closed ticket", "Keep Split off on a locked ticket", and the fill of the prompt in "Ask
the chat to split a ticket into child tickets"; Write Ticket Handoff (all three: the board app fills the chat's
prompt, and the chat's mod checks in). The Thens of the scenarios below that only the page shows (a selected card, a
dialog's choices as it opens, a toast's wording) are left to those specs too.
"""

from __future__ import annotations

import json

from expects import be_false, be_true, contain, equal, expect

from space.kanban.card_name import NAME_LENGTH_LIMIT, TicketNameTakenError, TitleNamesNothingError, TitleTooLongError
from space.kanban.session_board_examples import (
    BILLING_REPORT_ON_SRC_BILLING,
    BILLING_ROOT,
    CHECKOUT_FLOW,
    PET_VISITS,
    PET_VISITS_TICKET,
    VISITS_ROOT,
)
from space.kanban.story_test import (
    SharedStories,
    expect_active,
    expect_placed,
    expect_refused,
    next_in,
    refusal_of,
)

shared_stories = SharedStories("Open Ticket Sessions")


@shared_stories.scenario("Open Ticket Session", "Open a new ticket")  # id:st-kq6tsc id:sc-kbl85q
def _(s):
    @s.given("checkout-flow is the active ticket")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_active(CHECKOUT_FLOW)

    @s.when("the Person opens a new ticket titled Pet visits")
    def _(world):
        world.opened = world.data_of(world.Ticket.create(title=PET_VISITS_TICKET.title, scope=PET_VISITS_TICKET.scope))

    @s.then("pet-visits is In progress in Discovery, titled Pet visits")
    def _(world):
        expect_placed(world.opened, "Discovery", is_done=False)
        expect((world.opened["name"], world.opened["title"])).to(equal(("pet-visits", PET_VISITS_TICKET.title)))

    @s.and_("its next step is Generate on stories-story-map")
    def _(world):
        expect((world.opened["next"]["fidelity"]["slug"], next_in(world.opened)["next_action"])).to(equal(("stories-story-map", "generate")))

    @s.and_("checkout-flow is still the active ticket")
    def _(world):
        expect_active(world.data_of(world.Board.load().show()), CHECKOUT_FLOW.name)


@shared_stories.scenario("Open Ticket Session", "Open a ticket on a folder of the repository")  # id:st-kq6tsc id:sc-8qppy6
def _(s):
    @s.given("the repository has the folder src/billing")
    def _(world):
        world.project.seed_folders(BILLING_ROOT)

    @s.when("the Person opens a ticket titled Billing report on src/billing")
    def _(world):
        world.opened = world.data_of(world.Ticket.create(title=BILLING_REPORT_ON_SRC_BILLING.title, scope=BILLING_REPORT_ON_SRC_BILLING.scope, path=BILLING_REPORT_ON_SRC_BILLING.path))

    @s.then("billing-report's session works in src/billing")
    def _(world):
        saved = json.loads((world.project.sessions / "billing-report" / "session.json").read_text(encoding="utf-8"))
        expect(saved["workpath"]).to(equal(BILLING_ROOT))

    @s.and_("the details show its root as src/billing")
    def _(world):
        expect(world.opened["session"]["workpath"]).to(equal(BILLING_ROOT))


@shared_stories.scenario("Choose Ticket Workpath And Roots", "Choose a ticket's root")  # id:st-hbu9l7 id:sc-wep1nw
def _(s):
    @s.given("checkout-flow works on the whole repository")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.and_("the repository has src/billing and src/visits under src")
    def _(world):
        world.project.seed_folders(BILLING_ROOT, VISITS_ROOT)

    @s.when("the Person browses src for checkout-flow's root")
    def _(world):
        world.folders = world.Board.load().folders(path="src")

    @s.then("the roots dialog lists src/billing and src/visits")
    def _(world):
        expect(world.folders).to(equal([BILLING_ROOT, VISITS_ROOT]))

    @s.when("the Person chooses src/visits as checkout-flow's root")
    def _(world):
        world.chosen = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.choose_workpath(path=VISITS_ROOT))

    @s.then("checkout-flow's root reads src/visits")
    def _(world):
        expect(world.chosen["workpath"]).to(equal(VISITS_ROOT))

    @s.and_("each practice's default root sits under src/visits")
    def _(world):
        expect(all(entry["root"].startswith(VISITS_ROOT) for entry in world.chosen["practices"].values())).to(be_true)


@shared_stories.scenario("Choose Ticket Workpath And Roots", "Choose one practice's root and go back to its default")  # id:st-hbu9l7 id:sc-bhabmo
def _(s):
    @s.given("checkout-flow's Stories practice writes under its default root")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.ticket = world.Ticket.load(CHECKOUT_FLOW.name)

    @s.when("the Person chooses src/billing for checkout-flow's Stories root")
    def _(world):
        world.chosen = world.data_of(world.ticket.session.practice("stories").choose_root(path=BILLING_ROOT))

    @s.then("the Stories root reads src/billing, chosen by the Person")
    def _(world):
        expect((world.chosen["root"], world.chosen["is_root_chosen"])).to(equal((BILLING_ROOT, True)))

    @s.and_("every other practice stays on its default root")
    def _(world):
        expect([name for name, entry in world.data_of(world.ticket)["session"]["practices"].items() if entry["is_root_chosen"]]).to(equal(["stories"]))

    @s.when("the Person puts Stories back on its default root")
    def _(world):
        world.chosen = world.data_of(world.ticket.session.practice("stories").use_default_root())

    @s.then("the Stories root is the default again")
    def _(world):
        expect(world.chosen["is_root_chosen"]).to(be_false)


@shared_stories.scenario("Refuse Unusable Ticket Title", "Refuse a title that gives a ticket no name")  # id:st-arv507 id:sc-c7q71l
def _(s):
    @s.given("the board shows checkout-flow")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when("the Person opens a new ticket whose title is empty, or 日本語")
    def _(world):
        world.refusals = [refusal_of(lambda title=title: world.Ticket.create(title=title)) for title in ("", "日本語")]

    @s.then("the board says the title gives no name, naming the title")
    def _(world):
        expect([type(refusal) for refusal in world.refusals]).to(equal([TitleNamesNothingError, TitleNamesNothingError]))
        expect(str(world.refusals[1])).to(contain("日本語"))

    @s.and_("no session file is written in .sessions itself")
    def _(world):
        expect((world.project.sessions / "session.json").exists()).to(be_false)


@shared_stories.scenario("Refuse Unusable Ticket Title", "Refuse a title whose name a ticket already has")  # id:st-arv507 id:sc-1ds9ms
def _(s):
    @s.given("the ticket pet-visits is titled Pet visits")
    def _(world):
        world.project.seed_session(PET_VISITS)

    @s.when("the Person opens a new ticket titled PET VISITS")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.create(title=PET_VISITS.title.upper()))

    @s.then("the board says a ticket named pet-visits already exists")
    def _(world):
        expect_refused(world.refusal, TicketNameTakenError, "a ticket named pet-visits already exists; give 'PET VISITS' another title")

    @s.and_("pet-visits is still titled Pet visits")
    def _(world):
        saved = json.loads((world.project.sessions / PET_VISITS.name / "session.json").read_text(encoding="utf-8"))
        expect(saved["title"]).to(equal(PET_VISITS.title))

    @s.when("the Person opens a new ticket titled main")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.create(title="main"))

    @s.then("the board says a ticket named main already exists")
    def _(world):
        expect_refused(world.refusal, TicketNameTakenError, "a ticket named main already exists; give 'main' another title")


@shared_stories.scenario("Refuse Unusable Ticket Title", "Refuse a title too long for a name")  # id:st-arv507 id:sc-6b1r9n
def _(s):
    @s.given("the board shows checkout-flow")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.folders = sorted(path.name for path in world.project.sessions.iterdir())

    @s.when("the Person opens a new ticket whose title makes a name longer than 64 characters")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.create(title="word " * (NAME_LENGTH_LIMIT // 4)))

    @s.then("the board says the title makes too long a name, naming the limit")
    def _(world):
        expect(type(world.refusal)).to(equal(TitleTooLongError))
        expect(str(world.refusal)).to(contain(f"shorten it to {NAME_LENGTH_LIMIT} or fewer"))

    @s.and_("no session folder is made for it")
    def _(world):
        expect(sorted(path.name for path in world.project.sessions.iterdir())).to(equal(world.folders))

"""Open Ticket Sessions: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md, story_tests/move-work-forward-on-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md, story_tests/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md, story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md and story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md.
Map: .context/story-map.md#e-steer-ticket-sessions. Model: .context/kanban-model.md.

Steps reach the board only through the namespace a tier hands them (`world.Ticket`, `world.BacklogItem`, `world.Board`),
so the domain spec and the cdd tools spec replay the same steps.

Covered by the board app's TypeScript client specs in space/kanban/app, not here, because they have no Python
operation: Add Backlog Item "Keep Add off with no title"; Open Ticket Session "Ask a chat to open a ticket", "Keep +
Ticket off with no chat"; Close Active Session "Close the active session from its card" (a slash command sent to the
chat); Choose Ticket Workpath And Areas "Show a ticket's three areas", "Ask the ticket's chat to work out its areas",
"Add a node to an area" and "Take a node out of an area"; Open Ticket Session "Cancel the switch"; Split Ticket Into Child
Tickets "Keep Split off where nothing can take the prompt", "Keep Split off on a closed ticket", "Keep Split off on a
locked ticket", and the fill of the prompt in "Ask the chat to split a ticket into child tickets"; Write Ticket
Handoff (all three: the board app fills the chat's
prompt, and the chat's mod checks in). The Thens of the scenarios below that only the page shows (a selected card, a
dialog's choices as it opens, a toast's wording) are left to those specs too.
"""

from __future__ import annotations

import json
from pathlib import Path

from expects import be_false, contain, equal, expect

from space.kanban.card_name import NAME_LENGTH_LIMIT, TicketNameTakenError, TitleNamesNothingError, TitleTooLongError
from space.kanban.session_board_examples import (
    BILLING_REPORT,
    BILLING_REPORT_ON_SRC_BILLING,
    BILLING_ROOT,
    CHECKOUT_FLOW,
    GIFT_CARDS_IN_BACKLOG,
    PET_VISITS,
    PET_VISITS_TEXT,
    PET_VISITS_TICKET,
    RETURNS_AND_REFUNDS,
    SIGN_UP_HELD,
    SIGN_UP_HELD_FILE,
    VISITS_ROOT,
    idea_file_text,
    seed_checkout_flow_open_on_pushed_main,
)
from space.kanban.story_test import (
    SharedStories,
    expect_active,
    expect_backlog,
    expect_placed,
    expect_refused,
    names_in,
    next_in,
    refusal_of,
)

shared_stories = SharedStories("Open Ticket Sessions")


def open_billing_report_in_its_worktree(world) -> Path:
    """billing-report opened in its own worktree, on a checkout whose main is on origin."""
    seed_checkout_flow_open_on_pushed_main(world.project)
    world.project.seed_session(BILLING_REPORT)
    world.Ticket.load(BILLING_REPORT.name).activate()
    return Path(world.data_of(world.Ticket.load(BILLING_REPORT.name))["worktree"])


def tickets_on(board: dict) -> list[str]:
    """The name of every ticket board shows, column by column."""
    return [name for column in board["columns"] for name in names_in(column)]


@shared_stories.scenario("Start Backlog Item", "Open a new ticket")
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


@shared_stories.scenario("Start Backlog Item", "Open a ticket on a folder of the repository")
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

    @s.and_("the details show its workpath as src/billing")
    def _(world):
        expect(world.opened["session"]["workpath"]).to(equal(BILLING_ROOT))


@shared_stories.scenario("Choose Ticket Workpath And Areas", "Choose a ticket's workpath")
def _(s):
    @s.given("checkout-flow works on the whole [repository](../../../../space/kanban/.context/kanban-model.md#repo)")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.and_("the repository has src/billing and src/visits under src")
    def _(world):
        world.project.seed_folders(BILLING_ROOT, VISITS_ROOT)

    @s.when("the Person browses src for checkout-flow's workpath")
    def _(world):
        world.folders = world.Board.load().folders(path="src")

    @s.then("the areas dialog lists src/billing and src/visits")
    def _(world):
        expect(world.folders).to(equal([BILLING_ROOT, VISITS_ROOT]))

    @s.when("the Person chooses src/visits as checkout-flow's workpath")
    def _(world):
        world.chosen = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.choose_workpath(path=VISITS_ROOT))

    @s.then("checkout-flow's workpath reads src/visits")
    def _(world):
        expect(world.chosen["workpath"]).to(equal(VISITS_ROOT))


@shared_stories.scenario("Refuse Unusable Ticket Title", "Refuse a title that gives a ticket no name")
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


@shared_stories.scenario("Refuse Unusable Ticket Title", "Refuse a title whose name a ticket already has")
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


@shared_stories.scenario("Refuse Unusable Ticket Title", "Refuse a title too long for a name")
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


@shared_stories.scenario("Start Backlog Item", "Open a ticket in its own worktree")
def _(s):
    @s.given("the git repository has no branch billing-report")
    def _(world):
        world.project.seed_git_checkout()
        world.project.seed_session(BILLING_REPORT)

    @s.when("the Person activates billing-report")
    def _(world):
        world.Ticket.load(BILLING_REPORT.name).activate()

    @s.then("billing-report has its own worktree, on the branch billing-report")
    def _(world):
        worktree = Path(world.data_of(world.Ticket.load(BILLING_REPORT.name))["worktree"])
        expect(world.project.current_branch(worktree)).to(equal(BILLING_REPORT.name))

    @s.and_("the repository's own folder stays on main")
    def _(world):
        expect(world.project.current_branch()).to(equal("main"))

    @s.and_("main is still the session of the chat that activated it")
    def _(world):
        expect_active(world.data_of(world.Board.load().show()), "main")


@shared_stories.scenario("Start Backlog Item", "Save the session folders on main before opening")
def _(s):
    @s.given("billing-report's session folder is not yet committed")
    def _(world):
        seed_checkout_flow_open_on_pushed_main(world.project)
        world.project.seed_session(BILLING_REPORT)

    @s.when("the Person activates billing-report")
    def _(world):
        world.Ticket.load(BILLING_REPORT.name).activate()

    @s.then("main on origin holds billing-report's session folder")
    def _(world):
        expect(world.project.origin_files("main", f".sessions/{BILLING_REPORT.name}")).to(contain(f".sessions/{BILLING_REPORT.name}/session.json"))


@shared_stories.scenario("Start Backlog Item", "Open a ticket again in the worktree it has")
def _(s):
    @s.given("billing-report is open in its own worktree")
    def _(world):
        world.worktree = open_billing_report_in_its_worktree(world)

    @s.when("the Person activates billing-report again")
    def _(world):
        world.Ticket.load(BILLING_REPORT.name).activate()

    @s.then("billing-report keeps that worktree")
    def _(world):
        worktree = Path(world.data_of(world.Ticket.load(BILLING_REPORT.name))["worktree"])
        expect(worktree.resolve()).to(equal(world.worktree.resolve()))


@shared_stories.scenario("Start Backlog Item", "Refuse to start an idea whose name a ticket already has")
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



@shared_stories.scenario("Start Backlog Item", "Start a backlog item in a chosen folder")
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

    @s.then("the dialog lists the top folders of the repository")
    def _(world):
        expect(world.folders).to(equal(["src"]))

    @s.and_("Gift cards is still in the Backlog")
    def _(world):
        expect_backlog(world.data_of(world.Board.load().show()), [GIFT_CARDS_IN_BACKLOG.heading])

    @s.when("the Person chooses src/visits as its workpath")
    def _(world):
        world.started = world.data_of(world.BacklogItem.load(GIFT_CARDS_IN_BACKLOG.heading).start(path=VISITS_ROOT))

    @s.then("the ticket gift-cards is In progress in Discovery with workpath src/visits")
    def _(world):
        expect_placed(world.started, "Discovery", is_done=False)
        expect(world.started["session"]["workpath"]).to(equal(VISITS_ROOT))


@shared_stories.scenario("Start Backlog Item", "Keep the idea file with the new ticket")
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


@shared_stories.scenario("Start Backlog Item", "Bring a ticket back from the Backlog with its work")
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

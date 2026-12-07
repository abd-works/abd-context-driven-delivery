"""Steer Ticket Sessions: the shared scenarios the Python tiers replay.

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
from pathlib import Path

from expects import be_false, be_none, be_true, contain, end_with, equal, expect

from space.kanban.card_name import NAME_LENGTH_LIMIT, TicketNameTakenError, TitleNamesNothingError, TitleTooLongError
from space.kanban.session_board_examples import (
    ALMOST_SHIPPED,
    BACK_TO_BACKLOG,
    BILLING_REPORT,
    BILLING_REPORT_ON_SRC_BILLING,
    BILLING_ROOT,
    CHECKOUT_FLOW,
    CHECKOUT_FLOW_RETRY,
    EARLIER_HANDOFF,
    EARLIER_HANDOFF_TEXT,
    ENTER_CARD_DETAILS,
    GIFT_CARDS_IDEA,
    GIFT_CARDS_IN_BACKLOG,
    HANDOFF_TEXT,
    LATEST_HANDOFF,
    LEAVE_SESSION_COMMIT,
    MOVE_ME,
    NO_SUCH_TICKET,
    PET_VISITS,
    PET_VISITS_TICKET,
    READY_TO_MOVE,
    RETURNS_AND_REFUNDS,
    SECOND_SPEC,
    SHIPPED_WORK,
    SIGN_UP_HELD,
    SIGN_UP_HELD_FILE,
    VISITS_ROOT,
    generated,
    seed_checkout_flow_open_on_its_pushed_branch,
    seed_checkout_flow_open_on_main,
    seed_checkout_flow_open_on_pushed_main,
)
from space.kanban.story_test import (
    SharedStories,
    column_in,
    expect_active,
    expect_backlog,
    expect_placed,
    expect_refused,
    expect_session_folder,
    names_in,
    next_in,
    refusal_of,
    ticket_in,
)
from space.kanban.board import NotAStageError
from space.kanban.ticket_checkout import TicketBranchUnclearError
from space.session import Sessions
from space.kanban.board import TicketNotFoundError

shared_stories = SharedStories("Steer Ticket Sessions")


def tickets_on(board: dict) -> list[str]:
    return [name for column in board["columns"] for name in names_in(column)]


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


@shared_stories.scenario("Close Active Session", "Complete the active ticket with its work committed")  # id:st-c4bybx id:sc-w68lyr
def _(s):
    @s.given("checkout-flow is open in its own worktree")
    def _(world):
        world.worktree = open_checkout_flow_in_its_worktree(world)
        world.ticket = world.Ticket.load(CHECKOUT_FLOW.name)

    @s.when("the Person moves checkout-flow into Complete")
    def _(world):
        world.closing = world.data_of(world.ticket.close_choices())

    @s.then("a dialog headed Close session Checkout flow offers commit and push, none chosen")
    def _(world):
        expect((world.closing["branch"], world.closing["choices"][:3])).to(equal((CHECKOUT_FLOW.name, ["handoff", "commit", "push"])))

    @s.when("the Person confirms")
    def _(world):
        world.closed = world.data_of(world.ticket.close(leaving=["commit", "push"]))

    @s.then("checkout-flow shows in Complete and is selected")
    def _(world):
        expect(world.closed["column"]["name"]).to(equal("Complete"))

    @s.and_("a toast says Checkout flow: committed, pushed · Session Checkout flow closed")
    def _(world):
        expect(world.project.origin_log(CHECKOUT_FLOW.name)[0]).to(equal(LEAVE_SESSION_COMMIT))

    @s.and_("main is the active ticket")
    def _(world):
        expect_active(world.data_of(world.Board.load().show()), "main")


@shared_stories.scenario("Close Active Session", "Commit the closed session's folder and return to main")  # id:st-c4bybx id:sc-2rte5b
def _(s):
    @s.given("checkout-flow is open in its own worktree")
    def _(world):
        world.worktree = open_checkout_flow_in_its_worktree(world)

    @s.when("the Person closes checkout-flow, committing and pushing")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).close(leaving=["commit", "push"])

    @s.then("nothing is left uncommitted")
    def _(world):
        expect(world.project.uncommitted()).to(equal([]))

    @s.and_("the checkout is back on main")
    def _(world):
        expect(world.project.current_branch()).to(equal("main"))


@shared_stories.scenario("Protect Work When Closing Session", "Offer to commit a branch open in its worktree")  # id:st-bo1g2k id:sc-1ko6k7
def _(s):
    @s.given("checkout-flow is the active ticket, its branch open in its own worktree")
    def _(world):
        seed_checkout_flow_open_on_main(world.project)
        world.Ticket.load(CHECKOUT_FLOW.name).activate()

    @s.when("the Person closes checkout-flow")
    def _(world):
        world.choices = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).close_choices())

    @s.then("the close dialog offers a handoff, and to commit and push checkout-flow")
    def _(world):
        expect((world.choices["branch"], world.choices["choices"][:3])).to(equal((CHECKOUT_FLOW.name, ["handoff", "commit", "push"])))


@shared_stories.scenario("Close Active Session", "Close a session whose work is on main")  # id:st-c4bybx id:sc-720tj2
def _(s):
    @s.given("checkout-flow is the active ticket, its work on main")
    def _(world):
        seed_checkout_flow_open_on_pushed_main(world.project)
        world.ticket = world.Ticket.load(CHECKOUT_FLOW.name)

    @s.when("the Person closes checkout-flow")
    def _(world):
        world.leaving = world.data_of(world.ticket.work_branch())

    @s.then("the close dialog offers to commit and push main")
    def _(world):
        expect((world.leaving["name"], world.leaving["is_checked_out"])).to(equal(("main", True)))

    @s.when("the Person confirms")
    def _(world):
        world.closed = world.data_of(world.ticket.close(leaving=["commit", "push"]))

    @s.then("main on origin holds the commit checkout-flow: leave session")
    def _(world):
        expect(world.project.origin_log("main")).to(contain(LEAVE_SESSION_COMMIT))

    @s.and_("the checkout is still on main")
    def _(world):
        expect(world.project.current_branch()).to(equal("main"))

    @s.and_("checkout-flow shows in Complete")
    def _(world):
        expect(world.closed["column"]["name"]).to(equal("Complete"))


@shared_stories.scenario("Close Active Session", "Write a handoff for the session being closed")  # id:st-c4bybx id:sc-iiv0gn
def _(s):
    @s.given("checkout-flow is the active ticket, its story map held on violations")
    def _(world):
        seed_checkout_flow_open_on_main(world.project)

    @s.when("the Person closes checkout-flow with Create handoff chosen")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).close(leaving=["handoff"])

    @s.then("checkout-flow's folder in .sessions/_complete holds a handoff")
    def _(world):
        world.handoffs = sorted((world.project.sessions / "_complete" / CHECKOUT_FLOW.name).glob("handoff-*.md"))
        expect(len(world.handoffs)).to(equal(1))

    @s.and_("the handoff names stories-story-map as what comes next")
    def _(world):
        expect(world.handoffs[0].read_text(encoding="utf-8")).to(contain("stories-story-map"))


@shared_stories.scenario("Close Active Session", "Complete a ticket that has no branch of its own")  # id:st-c4bybx id:sc-wqvnm8
def _(s):
    @s.given("checkout-flow is the active ticket")
    def _(world):
        seed_checkout_flow_open_on_main(world.project)

    @s.but_("it has no branch of its own")
    def _(world):
        # The checkout seeded above has main alone.
        pass

    @s.when("the Person moves checkout-flow into Complete and confirms")
    def _(world):
        world.closed = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).close(leaving=[]))

    @s.then("checkout-flow shows in Complete")
    def _(world):
        expect(world.closed["column"]["name"]).to(equal("Complete"))

    @s.and_("its folder is in .sessions/_complete/checkout-flow")
    def _(world):
        expect_session_folder(world.project.sessions, "_complete", CHECKOUT_FLOW.name)

    # The ticket's record is kept on main, so its move into the closed sessions is committed; its work is not.
    @s.but_("checkout-flow's work is not committed")
    def _(world):
        expect(world.project.uncommitted("work.txt")).to(contain("work.txt"))


@shared_stories.scenario("Move Ticket", "Move a ticket on to the next column")  # id:st-gouvj8 id:sc-pi9yao
def _(s):
    @s.given("the ticket ready-to-move is in Discovery's Done")
    def _(world):
        world.project.seed_session(READY_TO_MOVE)

    @s.when("the Person moves ready-to-move on")
    def _(world):
        world.moved = world.data_of(world.Ticket.load(READY_TO_MOVE.name).move_next())

    @s.then("ready-to-move is In progress in Specification and selected")
    def _(world):
        expect_placed(world.moved, "Specification", is_done=False)

    @s.and_("its session log ends with move Specification")
    def _(world):
        log = (world.project.sessions / READY_TO_MOVE.name / "session.log").read_text(encoding="utf-8")
        expect(log.splitlines()[-1]).to(end_with(" move Specification"))


@shared_stories.scenario("Move Ticket", "Drag a ticket into a stage's Done whatever its work")  # id:st-gouvj8 id:sc-pck16b
def _(s):
    @s.given("the ticket move-me is In progress in Discovery with nothing done")
    def _(world):
        world.project.seed_session(MOVE_ME)

    @s.when("the Person moves move-me into Implementation's Done")
    def _(world):
        world.moved = world.data_of(world.Ticket.load(MOVE_ME.name).move_to(stage="Implementation", done=True))

    @s.then("move-me shows in Implementation's Done and is selected")
    def _(world):
        expect_placed(world.moved, "Implementation", is_done=True)


@shared_stories.scenario("Move Ticket", "Move a ticket back to the previous column")  # id:st-gouvj8 id:sc-j6c2mh
def _(s):
    @s.given("the ticket second-spec is In progress in Specification")
    def _(world):
        world.project.seed_session(SECOND_SPEC)

    @s.when("the Person moves second-spec back")
    def _(world):
        world.moved = world.data_of(world.Ticket.load(SECOND_SPEC.name).move_previous())

    @s.then("second-spec shows in Discovery's Done")
    def _(world):
        expect_placed(world.moved, "Discovery", is_done=True)


@shared_stories.scenario("Move Ticket", "Move a ticket into the Backlog with its work")  # id:st-gouvj8 id:sc-l5zsij
def _(s):
    @s.given("the ticket back-to-backlog is In progress in Discovery with its story map generated")
    def _(world):
        world.project.seed_session(BACK_TO_BACKLOG)

    @s.when("the Person moves back-to-backlog into the Backlog")
    def _(world):
        world.Ticket.load(BACK_TO_BACKLOG.name).move_to(stage="Backlog")

    @s.then("the Backlog shows the backlog item Back to backlog and it is selected")
    def _(world):
        expect_backlog(world.data_of(world.Board.load().show()), [BACK_TO_BACKLOG.title])

    @s.but_("no stage shows back-to-backlog")
    def _(world):
        expect(ticket_in(world.data_of(world.Board.load().show()), BACK_TO_BACKLOG.name)).to(be_none)


@shared_stories.scenario("Move Ticket", "Close a ticket moved on past Hardening")  # id:st-gouvj8 id:sc-i8xjbe
def _(s):
    @s.given("the ticket almost-shipped is in Hardening's Done")
    def _(world):
        world.project.seed_session(ALMOST_SHIPPED)

    @s.and_("almost-shipped is not the active ticket")
    def _(world):
        # No session is saved as open in a new project.
        pass

    @s.when("the Person moves almost-shipped on into Complete")
    def _(world):
        world.moved = world.data_of(world.Ticket.load(ALMOST_SHIPPED.name).move_next())

    @s.then("almost-shipped shows in Complete")
    def _(world):
        expect(world.moved["column"]["name"]).to(equal("Complete"))

    @s.and_("its folder is in .sessions/_complete/almost-shipped")
    def _(world):
        expect_session_folder(world.project.sessions, "_complete", ALMOST_SHIPPED.name)


@shared_stories.scenario("Move Ticket", "Reopen a ticket moved back out of Complete")  # id:st-gouvj8 id:sc-q8rzbd
def _(s):
    @s.given("the closed ticket shipped-work is in Complete")
    def _(world):
        world.project.seed_session(SHIPPED_WORK)

    @s.when("the Person moves shipped-work back")
    def _(world):
        world.moved = world.data_of(world.Ticket.load(SHIPPED_WORK.name).move_previous())

    @s.then("shipped-work shows in Hardening's Done")
    def _(world):
        expect_placed(world.moved, "Hardening", is_done=True)

    @s.and_("its folder is back in .sessions/shipped-work")
    def _(world):
        expect_session_folder(world.project.sessions, "", SHIPPED_WORK.name)


@shared_stories.scenario("Move Ticket", "Refuse a move into a column that is not a stage")  # id:st-gouvj8 id:sc-1njmji
def _(s):
    @s.given("the ticket billing-report is In progress in Discovery")
    def _(world):
        world.project.seed_session(BILLING_REPORT)
        world.ticket = world.Ticket.load(BILLING_REPORT.name)

    @s.and_("billing-report is not the active ticket")
    def _(world):
        # No session is saved as open in a new project.
        pass

    @s.when("the Person tries to move billing-report into Complete")
    def _(world):
        world.refusal = refusal_of(lambda: world.ticket.move_to(stage="Complete"))

    @s.then("Complete does not take billing-report")
    def _(world):
        expect_refused(world.refusal, NotAStageError, "'Complete' is not a stage a ticket can be moved into")

    @s.and_("billing-report stays In progress in Discovery")
    def _(world):
        expect_placed(world.data_of(world.ticket), "Discovery", is_done=False)


@shared_stories.scenario("Activate Ticket", "Open a ticket in its own worktree")  # id:st-utf848 id:sc-rmt3ug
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


@shared_stories.scenario("Activate Ticket", "Save the session folders on main before opening")  # id:st-utf848 id:sc-40ba3u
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


def open_billing_report_in_its_worktree(world) -> Path:
    """billing-report opened in its own worktree, on a checkout whose main is on origin."""
    seed_checkout_flow_open_on_pushed_main(world.project)
    world.project.seed_session(BILLING_REPORT)
    world.Ticket.load(BILLING_REPORT.name).activate()
    return Path(world.data_of(world.Ticket.load(BILLING_REPORT.name))["worktree"])


@shared_stories.scenario("Activate Ticket", "Open a ticket again in the worktree it has")  # id:st-utf848 id:sc-imwlug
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


@shared_stories.scenario("Switch Session", "Work on the ticket from a chat in its worktree")  # id:st-vpdxzc id:sc-cx7a61
def _(s):
    @s.given("billing-report is open in its own worktree")
    def _(world):
        world.worktree = open_billing_report_in_its_worktree(world)

    @s.when("a chat in that worktree asks which session it works on")
    def _(world):
        world.answer = Sessions.of_project(world.worktree).current().name

    @s.then("the answer is billing-report")
    def _(world):
        expect(world.answer).to(equal(BILLING_REPORT.name))


OUTSIDE_BRANCH = "claude/checkout-flow-cef4bc"
OTHER_OUTSIDE_BRANCH = "claude/checkout-flow-9a1b2c"


def seed_checkout_flow_on_an_outside_worktree(project) -> Path:
    """checkout-flow's work on a branch and worktree the Claude desktop app made, named as it names them, with
    checkout-flow's session recording neither."""
    seed_checkout_flow_open_on_pushed_main(project)
    folder = project.folder / "checkout-flow-cef4bc"
    project.seed_worktree(OUTSIDE_BRANCH, folder)
    return folder


def recorded_checkout(world) -> tuple[str, str]:
    fields = json.loads((world.project.sessions / CHECKOUT_FLOW.name / "session.json").read_text(encoding="utf-8"))
    return fields.get("branch", ""), str(Path(fields["worktree"]).resolve()) if fields.get("worktree") else ""


@shared_stories.scenario("Find Ticket Branch And Worktree", "Find a branch and worktree made outside CDD")  # id:st-8je3gv id:sc-5yy9bw
def _(s):
    @s.given("checkout-flow's work is on claude/checkout-flow-cef4bc, open in its own worktree")
    def _(world):
        world.worktree = seed_checkout_flow_on_an_outside_worktree(world.project)

    @s.but_("checkout-flow's session records no branch or worktree")
    def _(world):
        # The session seeded above records only its name and folders.
        pass

    @s.when("the Person activates checkout-flow")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).activate()

    @s.then("checkout-flow opens in that worktree, creating nothing")
    def _(world):
        expect((has_branch(world, CHECKOUT_FLOW.name), Path(world.data_of(world.Ticket.load(CHECKOUT_FLOW.name))["worktree"]).resolve())).to(equal((False, world.worktree.resolve())))

    @s.and_("checkout-flow's session records claude/checkout-flow-cef4bc and its worktree")
    def _(world):
        expect(recorded_checkout(world)).to(equal((OUTSIDE_BRANCH, str(world.worktree.resolve()))))


@shared_stories.scenario("Find Ticket Branch And Worktree", "Correct a branch the session records wrongly")  # id:st-8je3gv id:sc-lr96yt
def _(s):
    @s.given("checkout-flow's work is on claude/checkout-flow-cef4bc, open in its own worktree")
    def _(world):
        world.worktree = seed_checkout_flow_on_an_outside_worktree(world.project)

    @s.but_("checkout-flow's session records a branch the repository no longer has")
    def _(world):
        session = world.project.sessions / CHECKOUT_FLOW.name / "session.json"
        session.write_text(json.dumps({**json.loads(session.read_text(encoding="utf-8")), "branch": "gone-branch", "worktree": "C:/nowhere"}), encoding="utf-8")

    @s.when("the Person activates checkout-flow")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).activate()

    @s.then("checkout-flow's session records claude/checkout-flow-cef4bc and its worktree")
    def _(world):
        expect(recorded_checkout(world)).to(equal((OUTSIDE_BRANCH, str(world.worktree.resolve()))))


@shared_stories.scenario("Find Ticket Branch And Worktree", "Say which branches could be the session's rather than guess")  # id:st-8je3gv id:sc-pyt56s
def _(s):
    @s.given("the repository has the branches claude/checkout-flow-cef4bc and claude/checkout-flow-9a1b2c")
    def _(world):
        seed_checkout_flow_open_on_pushed_main(world.project)
        world.project.seed_branch(OUTSIDE_BRANCH, checked_out=False)
        world.project.seed_branch(OTHER_OUTSIDE_BRANCH, checked_out=False)

    @s.when("the Person activates checkout-flow")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).activate())

    @s.then("the Person is told both branches could be checkout-flow's")
    def _(world):
        expect_refused(world.refusal, TicketBranchUnclearError, f"{OTHER_OUTSIDE_BRANCH}, {OUTSIDE_BRANCH} could each be {CHECKOUT_FLOW.name}'s branch; record the one that is in its session")

    @s.and_("checkout-flow's session records no branch")
    def _(world):
        expect(recorded_checkout(world)[0]).to(equal(""))


@shared_stories.scenario("Find Ticket Branch And Worktree", "Leave a branch named as another ticket to that ticket")  # id:st-8je3gv id:sc-agxpfs
def _(s):
    @s.given("checkout-flow-retry is a ticket whose work is on the branch checkout-flow-retry")
    def _(world):
        seed_checkout_flow_open_on_pushed_main(world.project)
        world.project.seed_session(CHECKOUT_FLOW_RETRY)
        world.project.seed_branch(CHECKOUT_FLOW_RETRY.name, checked_out=False)

    @s.when("the Person activates checkout-flow")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).activate()

    @s.then("checkout-flow's session records its own branch checkout-flow")
    def _(world):
        expect(recorded_checkout(world)[0]).to(equal(CHECKOUT_FLOW.name))


def has_branch(world, name: str) -> bool:
    return world.project.has_branch(name)


def origin_has_branch(world, name: str) -> bool:
    return world.project.origin_has_branch(name)


def open_checkout_flow_in_its_worktree(world) -> Path:
    """checkout-flow opened in its own worktree, with work in it, on a checkout whose main is on origin; its work is in
    the worktree alone."""
    world.project.seed_git_checkout()
    world.project.seed_origin()
    world.project.seed_session(CHECKOUT_FLOW)
    world.Ticket.load(CHECKOUT_FLOW.name).activate()
    worktree = Path(world.data_of(world.Ticket.load(CHECKOUT_FLOW.name))["worktree"])
    (worktree / "worked.txt").write_text("work\n", encoding="utf-8")
    return worktree


@shared_stories.scenario("Delete Ticket Branch", "Delete the branch on closing without merging it")  # id:st-0g6a5e id:sc-hwzo2z
def _(s):
    @s.given("checkout-flow is open in its own worktree, with work in it")
    def _(world):
        world.worktree = open_checkout_flow_in_its_worktree(world)

    @s.when("the Person closes checkout-flow, committing, pushing, and deleting its branch")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).close(leaving=["commit", "push", "delete_branch"])

    @s.then("the checkout-flow branch is gone, here and on origin")
    def _(world):
        expect((has_branch(world, CHECKOUT_FLOW.name), origin_has_branch(world, CHECKOUT_FLOW.name))).to(equal((False, False)))

    @s.but_("main on origin does not hold checkout-flow's work")
    def _(world):
        expect(world.project.origin_files("main", "worked.txt")).to(equal([]))

    @s.and_("checkout-flow shows in Complete")
    def _(world):
        expect_session_folder(world.project.sessions, "_complete", CHECKOUT_FLOW.name)


@shared_stories.scenario("Delete Ticket Branch", "Delete the branch and the worktree that has it")  # id:st-0g6a5e id:sc-db64el
def _(s):
    @s.given("checkout-flow is open in its own worktree")
    def _(world):
        world.worktree = open_checkout_flow_in_its_worktree(world)

    @s.when("the Person closes checkout-flow, deleting its branch")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).close(leaving=["delete_branch"])

    @s.then("the worktree folder is gone")
    def _(world):
        expect(world.worktree.exists()).to(be_false)

    @s.and_("the checkout-flow branch is gone")
    def _(world):
        expect(has_branch(world, CHECKOUT_FLOW.name)).to(be_false)

    @s.and_("checkout-flow shows in Complete")
    def _(world):
        expect_session_folder(world.project.sessions, "_complete", CHECKOUT_FLOW.name)


@shared_stories.scenario("Delete Ticket Branch", "Delete a branch checked out nowhere")  # id:st-0g6a5e id:sc-i32ftn
def _(s):
    @s.given("checkout-flow has a branch")
    def _(world):
        seed_checkout_flow_open_on_main(world.project)
        world.project.seed_branch(CHECKOUT_FLOW.name, checked_out=False)

    @s.but_("that branch is not checked out")
    def _(world):
        # The branch seeded above was created without being checked out.
        pass

    @s.when("the Person asks what closing checkout-flow can do")
    def _(world):
        world.closing = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).close_choices())

    @s.then("closing offers to delete checkout-flow's branch")
    def _(world):
        expect((world.closing["own_branch"], world.closing["choices"])).to(equal((CHECKOUT_FLOW.name, ["handoff", "merge", "delete_branch"])))

    # Closing choice 3 of the exploratory testing: nothing checked out is checkout-flow's, so the main clone's edits are
    # never committed under its name.
    @s.but_("closing offers no commit or push of main")
    def _(world):
        expect(world.closing["branch"]).to(equal(""))

    @s.when("the Person closes checkout-flow, deleting its branch")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).close(leaving=["delete_branch"])

    @s.then("the checkout-flow branch is gone")
    def _(world):
        expect(has_branch(world, CHECKOUT_FLOW.name)).to(be_false)

    @s.and_("checkout-flow shows in Complete")
    def _(world):
        expect_session_folder(world.project.sessions, "_complete", CHECKOUT_FLOW.name)


@shared_stories.scenario("Close Active Session", "Return to main whatever is chosen")  # id:st-c4bybx id:sc-zq7p9r
def _(s):
    @s.given("checkout-flow is open in its own worktree")
    def _(world):
        world.worktree = open_checkout_flow_in_its_worktree(world)

    @s.when("the Person closes checkout-flow with nothing chosen")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).close(leaving=[])

    @s.then("the checkout is back on main")
    def _(world):
        expect(world.project.current_branch()).to(equal("main"))

    @s.and_("main is the active ticket")
    def _(world):
        expect_active(world.data_of(world.Board.load().overview()), "main")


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


@shared_stories.scenario("Display Latest Handoff", "Show the latest handoff")  # id:st-oxjw2f id:sc-13a42i
def _(s):
    @s.given("checkout-flow's session folder holds handoff-20261101T120000.md and an earlier handoff")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session_file(CHECKOUT_FLOW, EARLIER_HANDOFF, EARLIER_HANDOFF_TEXT)
        world.project.seed_session_file(CHECKOUT_FLOW, LATEST_HANDOFF, HANDOFF_TEXT)
        world.ticket = world.Ticket.load(CHECKOUT_FLOW.name)

    @s.when("the Person selects checkout-flow")
    def _(world):
        world.selected = world.data_of(world.ticket)

    @s.then("the details read Latest handoff: .sessions/checkout-flow/handoff-20261101T120000.md")
    def _(world):
        expect(world.selected["session"]["handoff"]).to(equal(f".sessions/{CHECKOUT_FLOW.name}/{LATEST_HANDOFF}"))

    @s.when("the Person opens the handoff")
    def _(world):
        world.opened = world.data_of(world.ticket.session.read_file(path=world.selected["session"]["handoff"]))

    @s.then("the Files app opens on the handoff, its text # Handoff")
    def _(world):
        expect(world.opened["text"]).to(equal(HANDOFF_TEXT))


@shared_stories.scenario("Display Latest Handoff", "Say a ticket has no handoff")  # id:st-oxjw2f id:sc-za88vx
def _(s):
    @s.given("billing-report's session folder holds no handoff")
    def _(world):
        world.project.seed_session(BILLING_REPORT)

    @s.when("the Person selects billing-report")
    def _(world):
        world.selected = world.data_of(world.Ticket.load(BILLING_REPORT.name))

    @s.then("the details say No handoff yet")
    def _(world):
        expect(world.selected["session"]["handoff"]).to(equal(""))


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

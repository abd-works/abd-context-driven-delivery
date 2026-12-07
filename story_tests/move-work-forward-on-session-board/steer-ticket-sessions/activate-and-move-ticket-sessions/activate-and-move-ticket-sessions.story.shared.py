"""Activate And Move Ticket Sessions: the shared scenarios the Python tiers replay.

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

from expects import be_none, contain, end_with, equal, expect

from space.kanban.session_board_examples import (
    ALMOST_SHIPPED,
    BACK_TO_BACKLOG,
    BILLING_REPORT,
    CHECKOUT_FLOW,
    CHECKOUT_FLOW_RETRY,
    MOVE_ME,
    READY_TO_MOVE,
    SECOND_SPEC,
    SHIPPED_WORK,
    seed_checkout_flow_open_on_pushed_main,
)
from space.kanban.story_test import (
    SharedStories,
    expect_active,
    expect_backlog,
    expect_placed,
    expect_refused,
    expect_session_folder,
    refusal_of,
    ticket_in,
)
from space.kanban.board import NotAStageError
from space.kanban.ticket_checkout import TicketBranchUnclearError

shared_stories = SharedStories("Activate And Move Ticket Sessions")


def open_billing_report_in_its_worktree(world) -> Path:
    """billing-report opened in its own worktree, on a checkout whose main is on origin."""
    seed_checkout_flow_open_on_pushed_main(world.project)
    world.project.seed_session(BILLING_REPORT)
    world.Ticket.load(BILLING_REPORT.name).activate()
    return Path(world.data_of(world.Ticket.load(BILLING_REPORT.name))["worktree"])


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


def has_branch(world, name: str) -> bool:
    return world.project.has_branch(name)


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

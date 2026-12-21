"""Activate And Move Ticket Sessions: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md, story_tests/move-work-forward-on-board/steer-ticket-sessions/activate-and-move-ticket-sessions/activate_and_move_ticket_sessions_story.test.md, story_tests/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md, story_tests/move-work-forward-on-board/maintain-tickets/maintain_tickets_story.test.md and story_tests/move-work-forward-on-board/organize-ticket-hierarchy/organize_ticket_hierarchy_story.test.md.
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

shared_stories = SharedStories("Find Ticket Branch And Worktree")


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


@shared_stories.scenario("Find Ticket Branch And Worktree", "Find a branch and worktree made outside CDD")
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


@shared_stories.scenario("Find Ticket Branch And Worktree", "Correct a branch the session records wrongly")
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


@shared_stories.scenario("Find Ticket Branch And Worktree", "Say which branches could be the session's rather than guess")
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


@shared_stories.scenario("Find Ticket Branch And Worktree", "Leave a branch named as another ticket to that ticket")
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

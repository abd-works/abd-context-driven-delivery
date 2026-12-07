"""Choose And Hand Off Session: the shared scenarios the Python tiers replay.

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

from pathlib import Path

from expects import equal, expect

from space.kanban.session_board_examples import (
    BILLING_REPORT,
    seed_checkout_flow_open_on_pushed_main,
)
from space.kanban.story_test import (
    SharedStories,
)
from space.session import Sessions

shared_stories = SharedStories("Choose And Hand Off Session")


def open_billing_report_in_its_worktree(world) -> Path:
    """billing-report opened in its own worktree, on a checkout whose main is on origin."""
    seed_checkout_flow_open_on_pushed_main(world.project)
    world.project.seed_session(BILLING_REPORT)
    world.Ticket.load(BILLING_REPORT.name).activate()
    return Path(world.data_of(world.Ticket.load(BILLING_REPORT.name))["worktree"])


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

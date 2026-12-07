"""Close And Hand Off Ticket Sessions: the shared scenarios the Python tiers replay.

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

from expects import be_false, contain, equal, expect

from space.kanban.session_board_examples import (
    BILLING_REPORT,
    CHECKOUT_FLOW,
    EARLIER_HANDOFF,
    EARLIER_HANDOFF_TEXT,
    HANDOFF_TEXT,
    LATEST_HANDOFF,
    LEAVE_SESSION_COMMIT,
    seed_checkout_flow_open_on_main,
    seed_checkout_flow_open_on_pushed_main,
)
from space.kanban.story_test import (
    SharedStories,
    expect_active,
    expect_session_folder,
)

shared_stories = SharedStories("Close And Hand Off Ticket Sessions")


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

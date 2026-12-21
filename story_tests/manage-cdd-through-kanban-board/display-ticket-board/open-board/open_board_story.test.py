from __future__ import annotations

from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Move Work Forward On Session Board
# Sub-epic: Display Ticket Board
# Map: ../../../../.context/story-map.md#s-person----open-board
# Model: ../../../../.context/kanban-model.md
# Realizations: ../../../../.context/session-board-scenario-realization.md

# Story: Open Board
# Actor: Person
with story("Open Board"):
    with scenario("Open the board on a project"):
        # Evidence: observed: board-page.ts start() and board-header-view.tsx; tests/board-surface.spec.ts 'with the board drawn'. The header counts each ticket name once.
        with given("the [board](../../../../.context/kanban-model.md#board) of project cdd-board-surface-fixture shows 9 [tickets](../../../../.context/kanban-model.md#ticket--card)"):
            pass
        with and_("its [session](../../../../.context/kanban-model.md#session) checkout-flow, titled Checkout flow, is the active [ticket](../../../../.context/kanban-model.md#ticket--card)"):
            pass
        with when("the Person opens the session board at http://127.0.0.1:8778"):
            # Board page -> Board.show()
            # Board <- data_of(Board): project, active, columns
            # Board page -> Chats.load().list()
            # Chat <- the chats whose cdd-board mod checked in lately
            pass
        with then("the header reads cdd-board-surface-fixture · 10 tickets · active: Checkout flow"):
            pass
        with and_("the session board reads the [board](../../../../.context/kanban-model.md#board) again every two seconds"):
            pass
    with scenario("Find the board from a chat"):
        # Evidence: inferred: the 'board' command handler in harness/chat-ui/pane/hooks/register.ts; no spec runs the mod.
        with given("a Claude Code chat has the cdd-board mod loaded"):
            pass
        with when("the Person asks the chat where the session board is"):
            # Person -> Claude Code command.run('board')  [External: Claude Code]
            # chat mod -> board server start when it does not answer
            # chat mod <- the board's address
            pass
        with then("the chat answers The board is at http://127.0.0.1:8778/?project=<the chat's repository folder>, and starts the board first when nothing answers on that port"):
            # board page -> every call names that repository in its X-CDD-Project header
            # board server -> the cdd connection made for that repository
            pass
    with scenario("Draw the columns of the board"):
        # Evidence: observed: kanban_spec 'should have the columns Backlog, Discovery, Specification, Implementation, and Complete, in that order', 'should have story_map, bounded_context, and ia as Discovery's work required', 'should give every stage Generate and Validate, in that order'.
        with given("a [board](../../../../.context/kanban-model.md#board) with the Stories, DDD, and UX [practices](../../../../.context/kanban-model.md#practiceguidance) chosen"):
            pass
        with when("the session board reads the [board](../../../../.context/kanban-model.md#board)"):
            # Board page -> Board.show()
            # Board -> Board.columns
            # Board <- Backlog, Stage Discovery, Stage Specification, Stage Implementation, Column Complete
            # Stage -> Stage.work_required
            # Stage <- every chosen practice's fidelities of that stage
            pass
        with then("the [columns](../../../../.context/kanban-model.md#column) read Backlog, Discovery, Specification, Implementation, and Complete, in that order"):
            pass
        with and_("each [stage](../../../../.context/kanban-model.md#stage--column) shows an In progress list and a Done list"):
            pass
        with and_("the Discovery [stage](../../../../.context/kanban-model.md#stage--column) requires story_map, bounded_context, and ia, each through Generate and Validate"):
            pass
    with scenario("Show the other tickets when one ticket's session file does not read"):
        # Evidence: tested by see-work-on-session-board.story.shared.py, replayed by the domain spec; unit: space/kanban/kanban_tools_spec.py.
        with given("the [session](../../../../.context/kanban-model.md#session) folder .sessions/broken holds a session.json that is not JSON"):
            pass
        with and_("the [ticket](../../../../.context/kanban-model.md#ticket--card) pet-visits is on the [board](../../../../.context/kanban-model.md#board)"):
            pass
        with when("the session board reads the board"):
            # Board page -> Board.show()
            # BoardReads -> Sessions.read_apart()
            pass
        with then("pet-visits shows in Discovery"):
            pass
        with and_("no column shows broken"):
            pass
        with and_("the board names .sessions/broken/session.json as a file it could not read, with what is wrong in it"):
            pass
        with when("the Person tags broken's session with billing"):
            # Person -> Ticket.tag('billing') <- JsonFileUnreadable
            pass
        with then("the board says .sessions/broken/session.json is not a readable JSON object"):
            pass
        with and_("that file is as it was"):
            pass
    with scenario("Keep the newer board when an older read answers late"):
        # Evidence: observed: board-client.spec 'Refresh Board After Tool Calls' — 'should keep the newer board when an older read answers late'; board-reader.ts refresh.
        with given("the [ticket](../../../../.context/kanban-model.md#ticket--card) move-me is In progress in the Discovery [stage](../../../../.context/kanban-model.md#stage--column)"):
            pass
        with and_("a read of the [board](../../../../.context/kanban-model.md#board) is still waiting for its answer"):
            pass
        with and_("another chat has moved move-me into Discovery's Done"):
            pass
        with when("the session board reads the [board](../../../../.context/kanban-model.md#board) again"):
            # Board page -> Board.show()
            # Board <- move-me done in Discovery
            pass
        with then("the session board shows move-me in Discovery's Done even though the older read answered last"):
            pass

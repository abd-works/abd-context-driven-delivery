from __future__ import annotations

from story_test import and_, background, but_, given, scenario, story, then, when

# Epic: Move Work Forward On Session Board
# Sub-epic: Manage Backlog
# Map: ../../../../.context/story-map.md#s-person----open-ticket-session
# Model: ../../../../.context/kanban-model.md
# Realizations: ../../../../.context/session-board-scenario-realization.md

# Story: Start Backlog Item
# Actor: Person
with story("Start Backlog Item"):
    with scenario("Open a new ticket"):
        # Evidence: observed: kanban_tools_spec 'that opens a new ticket' — 'should return the new ticket in Discovery', 'should leave the current session as it is'; kanban_spec 'should name Generate on story_map as next'.
        with given("checkout-flow is the active [ticket](../../../../.context/kanban-model.md#ticket--card)"):
            pass
        with when("the Person opens a new ticket titled Pet visits"):
            # Person -> Ticket.create('Pet visits', 'feature')
            # Ticket -> Sessions.create('pet-visits', <repo>, title, scope, parent)
            # Ticket <- Ticket pet-visits
            pass
        with then("pet-visits is In progress in Discovery, titled Pet visits"):
            pass
        with and_("its next step is Generate on stories-story-map"):
            pass
        with and_("checkout-flow is still the active ticket"):
            pass
    with scenario("Keep the idea file with the new ticket"):
        # Evidence: observed: kanban_spec 'that has been started' — 'should keep the item's file, text and all, in the new ticket's session folder', 'should open a ticket in Discovery', 'should name the item's file in the new ticket's session log'; kanban_tools_spec 'should take the item off the Backlog'.
        with given("the [backlog item](../../../.context/kanban-model.md#backlogitem--card) Returns and refunds is the file .sessions/_backlog/returns-and-refunds.md"):
            pass
        with when("the Person starts Returns and refunds on the whole repository"):
            # Person -> BacklogItem.start(scope='feature')
            # BacklogItem -> Ticket.create('Returns and refunds', 'feature', '', '')
            # BacklogItem -> TicketWork.record('backlog <path of returns-and-refunds.md>')
            # BacklogItem -> SessionFolder.keep_file(returns-and-refunds.md)
            pass
        with then("the [ticket](../../../.context/kanban-model.md#ticket--card) returns-and-refunds is In progress in Discovery"):
            pass
        with and_("its session folder holds returns-and-refunds.md, text and all"):
            pass
        with and_("its session log names the item's file"):
            pass
        with but_("the Backlog no longer shows Returns and refunds"):
            pass
    with scenario("Ask a chat to open a ticket"):
        # Evidence: observed: board-page.ts openNewTicket; tests/board-surface.spec.ts 'with no chat connected' shows + Ticket off.
        with given("a chat is connected to the session board"):
            pass
        with when("the Person asks for a new ticket from the board's header"):
            # Board page -> Chat.send('fill', 'Open a new ticket with ticket.create, titled: ')
            pass
        with then("the chat's prompt holds Open a new ticket with ticket.create, titled: for the Person to finish"):
            pass
    with scenario("Keep + Ticket off with no chat"):
        # Evidence: observed: tests/board-surface.spec.ts 'with no chat connected' shows + Ticket off.
        with given("no chat is connected to the session board"):
            pass
        with when("the session board draws its header"):
            # Board page -> ChatClient.canSend <- false
            pass
        with then("+ Ticket is off"):
            pass
    with scenario("Open a ticket on a folder of the repository"):
        # Evidence: observed: kanban_tools_spec 'that opens a ticket on a folder in the repository' — 'should save that folder as the session's workpath'; 'that opens a ticket with no folder' — 'should leave the session working on the repository'.
        with given("the [repository](../../../../.context/kanban-model.md#repo) has the folder src/billing"):
            pass
        with when("the Person opens a ticket titled Billing report on src/billing"):
            # Person -> Ticket.create('Billing report', 'feature', '', 'src/billing')
            # Ticket -> Sessions.create('billing-report', <repo>/src/billing, title, scope, parent)
            pass
        with then("billing-report's [session](../../../../.context/kanban-model.md#session) works in src/billing"):
            pass
        with and_("the details show its workpath as src/billing"):
            pass
    with scenario("Start a backlog item in a chosen folder"):
        # Evidence: observed: root-choice-client.spec 'with a backlog item a person has asked to start' — 'should browse the top of the repository for its workpath before it starts', 'should not start it yet', 'should open its ticket with that folder as its workpath', 'should stay open on the new ticket's areas'; backlog-item-client.spec 'should say so in a toast'.
        with given("the [backlog item](../../../.context/kanban-model.md#backlogitem--card) Gift cards is in the Backlog"):
            pass
        with and_("the [repository](../../../.context/kanban-model.md#repo) has the folders src/billing and src/visits"):
            pass
        with when("the Person starts Gift cards"):
            # Person -> Board.folders('')
            # Board <- the repository's top folders
            pass
        with then("the dialog lists the top folders of the repository"):
            pass
        with and_("Gift cards is still in the Backlog"):
            pass
        with when("the Person chooses src/visits as its workpath"):
            # Person -> BacklogItem.start(path='src/visits')
            # BacklogItem -> Ticket.create('Gift cards', 'feature', '', 'src/visits')
            # Ticket -> Sessions.create('gift-cards', <repo>/src/visits, title, scope, parent)
            # BacklogItem -> TicketWork.record('backlog .sessions/_backlog/gift-cards.md')
            # BacklogItem -> SessionFolder.keep_file(gift-cards.md)
            # BacklogItem <- Ticket gift-cards
            pass
        with then("the ticket gift-cards is In progress in Discovery with workpath src/visits"):
            pass
        with and_("the dialog stays open on gift-cards so its areas can be set"):
            pass
        with and_("a toast says Gift cards started in Discovery"):
            pass
    with scenario("Open a ticket in its own worktree"):
        # Evidence: requested 2026-11-10: main is the only place sessions open; another ticket is another chat and worktree.
        with given("the git [repository](../../../../.context/kanban-model.md#repo) has no branch billing-report"):
            pass
        with when("the Person activates billing-report"):
            # Person -> Ticket.activate()
            # TicketCheckout -> Branch.open_in_worktree()
            pass
        with then("billing-report has its own worktree, on the branch billing-report"):
            pass
        with and_("the repository's own folder stays on main"):
            pass
        with and_("main is still the session of the chat that activated it"):
            pass
    with scenario("Save the session folders on main before opening"):
        with given("billing-report's session folder is not yet committed"):
            pass
        with when("the Person activates billing-report"):
            # TicketCheckout -> WorkingTree.commit(.sessions), Origin.push_upstream()
            pass
        with then("main on origin holds billing-report's session folder"):
            pass
    with scenario("Open a ticket again in the worktree it has"):
        with given("billing-report is open in its own worktree"):
            pass
        with when("the Person activates billing-report again"):
            pass
        with then("billing-report keeps that worktree"):
            pass
    with scenario("Open a ticket again after its worktree folder was deleted"):
        # Evidence: tested by heavy: space/repo/worktree_heavy_spec.py 'whose folder was deleted outside CDD'; unit: space/repo/worktree_spec.py.
        with given("billing-report is open in its own worktree"):
            pass
        with but_("that worktree's folder is no longer on disk"):
            pass
        with when("the Person activates billing-report"):
            # Person -> Ticket.activate()
            # TicketCheckout -> Branch.open_in_worktree()
            # Worktrees -> Worktrees.add(folder, branch)
            pass
        with then("billing-report has its own worktree again, on the branch billing-report"):
            pass
    with scenario("Give tickets whose names start alike their own worktrees"):
        # Evidence: tested by heavy: space/repo/worktree_heavy_spec.py 'with another branch whose name starts with the same 24 characters open in its worktree'; unit: space/repo/worktree_spec.py.
        with given("customer-order-history-export-monthly is open in its own worktree"):
            pass
        with when("the Person activates customer-order-history-export-weekly"):
            # Person -> Ticket.activate()
            # Worktrees -> Worktrees.sibling_folder(branch)
            pass
        with then("customer-order-history-export-weekly has a worktree of its own, in another folder"):
            pass
    with scenario("Answer every chat that activates a ticket at the same moment"):
        # Evidence: tested by heavy: space/repo/worktree_heavy_spec.py 'that two callers open for one branch at the same moment'.
        with given("billing-report has no worktree yet"):
            pass
        with when("three chats activate billing-report at the same moment"):
            # Chat -> Ticket.activate()
            # Worktrees -> Worktrees.open(branch), one caller at a time
            pass
        with then("each is answered billing-report, in the one worktree"):
            pass
    with scenario("Bring a ticket back from the Backlog with its work"):
        # Evidence: observed: kanban_tools_spec 'that starts the item again' — 'should bring the ticket back with its work'; kanban_spec 'should bring its ticket back with the history in its session log'.
        with given("the [ticket](../../../.context/kanban-model.md#ticket--card) sign-up was moved back out of Discovery and waits in the Backlog as the [backlog item](../../../.context/kanban-model.md#backlogitem--card) Sign up"):
            pass
        with and_("its folder .sessions/_backlog/sign-up/ keeps its session log"):
            pass
        with when("the Person starts Sign up"):
            # Person -> BacklogItem.start()
            # BacklogItem -> HeldSessions.load(.sessions/_backlog/sign-up) -> SessionFolder.reopen()
            # BacklogItem <- Ticket sign-up
            pass
        with then("sign-up is back on the board with its session log and session.json"):
            pass
        with but_("no new ticket is opened"):
            pass
    with scenario("Refuse to start an idea whose name a ticket already has"):
        # Evidence: tested by maintain-tickets.story.shared.py, replayed by the domain spec.
        with given("the [ticket](../../../.context/kanban-model.md#ticket--card) pet-visits is on the board"):
            pass
        with and_("the Backlog keeps an idea titled Pet visits"):
            pass
        with when("the Person starts that idea"):
            # Person -> BacklogItem.start()
            # CardPlacement -> CardPlacement.free_name_for('Pet visits') <- TicketNameTakenError
            pass
        with then("the board says a ticket named pet-visits already exists"):
            pass
        with and_("the idea stays in the Backlog"):
            pass

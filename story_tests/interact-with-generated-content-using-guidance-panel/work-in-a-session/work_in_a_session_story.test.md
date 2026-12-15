---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Work In A Session

The guidance panel names the open session and lets the Person create, choose and hand off sessions once, for every pane under it. Switch Session and Restrict Actions To Active Session keep their scenarios here, merged on 2026-12-14 from the file of the empty sub-epic Choose And Hand Off Session; List Session Files keeps its scenarios in its own folder: [list_session_files_story.test.md](list-session-files/list_session_files_story.test.md).

### Domain terms

- [session](../../../space/session/.context/session-model.md#session) — one named piece of work in a project, kept in `.sessions/{name}/`, working on its own branch in its own worktree, or on main in the main checkout for the main session.
- [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) — a session on the board, standing in a stage.
- [chat](../../../harness/chat/.context/chat-model.md#chat) — a Claude Code chat whose cdd-board mod checks in; the guidance panel sends its messages to the chat chosen.
- ++handoff++ — a note in the session folder saying what was done and what to do next.
- ++guidance panel++ — the pane across the top of the page every CDD UI opens in, which names the open session and holds the choices every pane below it follows (`harness/guidance_panel`).

> In steps: ++example++ names a row of a table below. Italic values (*value*) are the concrete values the scenario uses.

## Examples

### sessions of the repository shop

| session | branch | worktree | stage |
| --- | --- | --- | --- |
| ++main++ | main | *C:\dev\shop* | none |
| ++checkout-flow++ | checkout-flow | *C:\dev\shop-checkout-flow* | Discovery |
| ++billing-report++ | billing-report | *C:\dev\shop-billing-report* | Specification |

## Story: Create Session

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Create Session | Requested 2026-12-07, "create also like the chat ui does"; replaces Create New Session, whose scenarios move here |
| `.context/story-map.md` before 5a3313a68, Create New Session | Observed: the ▾ beside the session name opens the session list, whose field names a new session that `ticket.create` creates; requested 2026-11-06: choose the folder the session works in |
| `harness/chat-ui/pane/hooks/chat-bar/session-client.ts` `createSession` | calls `ticket.create` with the title and the folder chosen, then opens the new ticket as one picked from the list; a refusal shows "<title> was not created" |
| `space/kanban/ticket.py` `Ticket.create`, `space/kanban/board.py` `CardPlacement.open_ticket` | a new ticket in Discovery, its record committed on main and pushed; a folder outside the repository raises *FolderOutsideRepositoryError*, a taken name *TicketNameTakenError* |
| `space/kanban/card_name.py` | *TitleNamesNothingError* and *TitleTooLongError* refuse a title before any folder, file or branch is made |
| `space/guidance_panel/.context/guidance-panel-model.md`, SessionsView | the panel's session picker carries Create, as the chat bar's session list does today |
| The person, 2026-12-10, review | the stories of this increment move behaviour that already exists into one panel; what it does today stays, read from the code |
| The person, 2026-12-10 | two chats creating one title at once is the Person's own mistake: the panel opens the one session made; a record that cannot be saved is an error like any other |

#### Scenario: Create a session from the panel

*Given* the repository shop has the [sessions](../../../space/session/.context/session-model.md#sessions) ++main++, ++checkout-flow++ and ++billing-report++  
*When* the **Person** creates a session titled *Pet visits* in the guidance panel  
*Then* the board shows the [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) *pet-visits* in Discovery  
  *And* `.sessions/pet-visits` holds its session.json, committed on main  
  *And* *pet-visits* opens as a session picked from the list does, on its own branch *pet-visits* in its own worktree

#### Scenario: Create a session that works on a chosen folder

*Given* the repository shop holds the folder *src/checkout*  
*When* the **Person** creates a session titled *Pet visits* in the guidance panel, choosing the folder *src/checkout*  
*Then* the [session](../../../space/session/.context/session-model.md#session) *pet-visits* works on *src/checkout*

#### Scenario: Refuse a folder outside the repository

*Given* the repository shop is the checkout *C:\dev\shop*  
*When* the **Person** creates a session titled *Pet visits* in the guidance panel, choosing the folder *C:\dev\elsewhere*  
*Then* the guidance panel shows *Pet visits was not created*, with the reason *'C:\dev\elsewhere' is not a folder of the repository 'C:\dev\shop'; choose one inside it*  
  *But* no session *pet-visits* is made

#### Scenario: Open the one session two chats created with the same title

*Given* lens-chat and review-chat each create a [session](../../../space/session/.context/session-model.md#session) titled *Gift Cards* at the same moment  
*When* the **Person** opens the guidance panel  
*Then* the session picker lists one session *gift-cards*  
  *And* both chats work on that one session

#### Scenario: Show an error when the new session's record cannot be saved

*Given* origin cannot be reached, so the record of a new [session](../../../space/session/.context/session-model.md#session) cannot be pushed to main  
*When* the **Person** creates the session *Gift Cards* from the guidance panel  
*Then* the guidance panel's error icon raises the error "*Gift Cards* was not created", with git's own words and the context "creating the session *Gift Cards*", as any other error

#### Scenario: Refuse a title that names a session already there

*Given* the repository shop has the [session](../../../space/session/.context/session-model.md#session) ++billing-report++  
*When* the **Person** creates a session titled *Billing report* in the guidance panel  
*Then* the guidance panel shows *Billing report was not created*, with the reason *a ticket named billing-report already exists; give 'Billing report' another title*  
  *But* ++billing-report++'s session.json is not changed

#### Scenario Outline: Refuse a title that gives no usable name

*Given* the repository shop has the [sessions](../../../space/session/.context/session-model.md#sessions) ++main++, ++checkout-flow++ and ++billing-report++  
*When* the **Person** creates a session titled {title} in the guidance panel  
*Then* the guidance panel shows that the session was not created, with the reason {reason}  
  *But* no session folder, file or branch is made

##### Examples

| title | reason |
| --- | --- |
| an empty title | *the title '' gives no name: a title needs at least one letter a to z or one digit* |
| *ペットの訪問* | *the title 'ペットの訪問' gives no name: a title needs at least one letter a to z or one digit* |
| a title whose name is 70 characters long | *the title ... makes a name of 70 characters; shorten it to 64 or fewer* |

## Story: Choose Session Workpath And Areas

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Choose Session Workpath And Areas | Requested 2026-12-10 (design canvas comment): the panel chooses where the session works, as the CDD Kanban does today; changed on 2026-12-14 by the person: "session now has a filter property remove all roots", so it chooses the workpath and the three areas (`harness/graph/.context/cdr/0007`) |
| `space/kanban/app/src/kanban/ticket/root-choice-view.tsx` | Observed, with `areas-view.tsx` beside it: the areas dialog shows the folder the session works in, with Change, then its three areas, each with Add and Take out; Change browses folders with Up, Cancel and Use; Set up with the chat asks the chat to work out the areas; Done closes it |
| `story_tests/move-work-forward-on-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md`, Choose Ticket Workpath And Areas | the scenarios brought here, with the panel as the place they run |
| `story_tests/move-work-forward-on-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md`, Work Out Session Areas From Graph | the chat works out the areas from the graph's links, set once the Person confirms; a file's path and an empty name find no node to add |
| `.context/story-map.md`, Choose Session Folders From Chat Bar | requested 2026-11-10: a session created, or switched to, with its areas not set opens the areas dialog |

#### Scenario: Choose the session's workpath

*Given* the [session](../../../space/session/.context/session-model.md#session) *pet-visits* works on the whole repository shop  
  *And* the repository shop has *src/billing* and *src/visits* under *src*  
*When* the **Person** browses *src* for *pet-visits*' workpath in the guidance panel  
*Then* the areas dialog lists *src/billing* and *src/visits*  
*When* the **Person** chooses *src/visits* as *pet-visits*' workpath  
*Then* the areas dialog shows *pet-visits*' workpath as *src/visits*  
  *And* *pet-visits*' three areas hold the same nodes as before

#### Scenario: Add a node to an area and take it out again

*Given* the [session](../../../space/session/.context/session-model.md#session) *pet-visits* holds the story *Book Visit*, at *run-clinic/book-visit*, in its areas impacted  
  *And* the knowledge graph holds the story *Send Reminder*, at *run-clinic/send-reminder*  
*When* the **Person** adds *Send Reminder* to *pet-visits*' areas impacted in the guidance panel  
*Then* the areas dialog shows *Book Visit*, then *Send Reminder* at *run-clinic/send-reminder*, under areas impacted  
  *And* the primary area of change and the areas depended on hold the same nodes as before  
*When* the **Person** takes *Send Reminder* out of the areas impacted  
*Then* the areas dialog shows only *Book Visit* under areas impacted

#### Scenario: Open the areas dialog for a session whose areas are not set

*Given* the repository shop has the [session](../../../space/session/.context/session-model.md#session) *gift-cards*, whose workpath and three areas are not set  
*When* the **Person** switches to *gift-cards* in the guidance panel  
*Then* the areas dialog opens on *gift-cards*, its workpath the whole repository and nothing yet in its three areas  
  *But* no pane shows *gift-cards*' files until the Person closes the areas dialog

#### Scenario: Have the session's chat work out the areas, then confirm them

*Given* the [session](../../../space/session/.context/session-model.md#session) *refund-order* names the Refund aggregate  
  *And* its branch changed *domain/orders/refund/refund.py* and *story_tests/manage-orders/refund-order/refund-order.story.shared.py*  
*When* the **Person** asks the session's chat to set up the areas from the guidance panel  
*Then* the chat shows *Refund* and *Refund Order* as the primary area of change, with the areas impacted and the areas depended on that the graph's links give, for the Person to confirm  
*When* the **Person** confirms them  
*Then* the areas dialog shows those nodes in *refund-order*'s three areas

#### Scenario: Find no node for a file's path or an empty name

*Given* the [session](../../../space/session/.context/session-model.md#session) *refund-order* holds the story *Return Parcel*, at *ship-orders/return-parcel*, in its areas impacted  
*When* the **Person** looks for the file *domain/orders/refund/refund.py* as a node to add to the areas impacted  
*Then* the areas dialog says *No other node has that in its name.*  
*When* the **Person** leaves the name to look for empty  
*Then* the areas dialog's *Find* cannot be pressed  
  *And* the areas impacted still hold only *Return Parcel*

## Story: Select Session Branch And Worktree

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Select Session Branch And Worktree | Requested 2026-12-07, "displays session, branch, work tree": the panel names the open session, its branch and its worktree, as the Files app's head does today (`abd-cdd-graph-fixes · graph-fixes · C:\dev\abd-cdd-graph-fixes`); replaces Display Session Card, whose scenarios move here |
| `story_tests/move-work-forward-from-chat-bar/see-work-in-chat-bar/see_work_in_chat_bar_story.test.md`, Display Session Card | List each folder once: the session card lists each folder the fidelities write to once |
| `space/guidance_panel/.context/guidance-panel-model.md`, SessionView and SessionsView | the panel draws `session · branch · worktree`; each session in the picker shows its branch |
| `.context/story-map.md`, the epic | a change to the session notifies every open pane, which reads the state again from CDD |
| The person, 2026-12-10, review | the stories of this increment move behaviour that already exists into one panel; what it does today stays, read from the code |
| The person, 2026-12-10 | a session is shown once it is started, which makes its branch and worktree; the picker lists every session not closed and every backlog item, as today; a session as a folder root not tied to git is a backlog item |

#### Scenario: Name the open session, its branch and its worktree

*Given* the [session](../../../space/session/.context/session-model.md#session) ++checkout-flow++ is open, on its branch *checkout-flow* in its worktree *C:\dev\shop-checkout-flow*  
*When* the **Person** opens the guidance panel  
*Then* the guidance panel reads *checkout-flow · checkout-flow · C:\dev\shop-checkout-flow*

#### Scenario: Name the main session on the main checkout

*Given* the [session](../../../space/session/.context/session-model.md#session) ++main++ is open, on the branch *main* in the main checkout *C:\dev\shop*  
*When* the **Person** opens the guidance panel  
*Then* the guidance panel reads *main · main · C:\dev\shop*

#### Scenario: Show each session's branch in the session picker

*Given* the repository shop has the [sessions](../../../space/session/.context/session-model.md#sessions) ++main++, ++checkout-flow++ and ++billing-report++  
*When* the **Person** opens the session picker in the guidance panel  
*Then* the picker lists ++main++ on *main*, ++checkout-flow++ on *checkout-flow* and ++billing-report++ on *billing-report*

#### Scenario: Start a session before its panes show anything

*Given* the [session](../../../space/session/.context/session-model.md#session) ++billing-report++ is not started, so it has no branch or worktree yet  
*When* the **Person** selects ++billing-report++ in the session picker  
*Then* the guidance panel offers Start for ++billing-report++  
  *But* the panes under it show nothing of ++billing-report++ yet  
*When* the **Person** starts ++billing-report++  
*Then* ++billing-report++ has the branch *billing-report* in the worktree *C:\dev\shop-billing-report*  
  *And* the guidance panel reads *billing-report · billing-report · C:\dev\shop-billing-report*

#### Scenario: List every session not closed and every backlog item in the picker

*Given* the repository shop has the [sessions](../../../space/session/.context/session-model.md#sessions) ++main++, ++checkout-flow++ and ++billing-report++, and a closed session *old-search*  
  *And* its backlog holds the item *Gift Cards*  
*When* the **Person** opens the session picker in the guidance panel  
*Then* the picker lists ++main++, ++checkout-flow++, ++billing-report++ and the backlog item *Gift Cards*  
  *But* it does not list *old-search*

#### Scenario: Name the session a chat switched to in every open panel

*Given* the guidance panel reads *checkout-flow · checkout-flow · C:\dev\shop-checkout-flow*  
*When* the **Person** switches the chat to the [session](../../../space/session/.context/session-model.md#session) ++billing-report++ from the chat bar  
*Then* within a second, with no press in the guidance panel, it reads *billing-report · billing-report · C:\dev\shop-billing-report*

#### Scenario: List each folder once

Carried from Display Session Card; Intended for the guidance panel, which has no session card yet.

*Given* the [session](../../../space/session/.context/session-model.md#session) ++checkout-flow++ is in Discovery, with its five practices all writing under *harness*  
*When* the **Person** opens the details of the open session in the guidance panel  
*Then* *harness* is listed once, beside the first fidelity  
  *And* every fidelity of Discovery is still listed

## Story: Switch Session

#### Scenario: Work on the ticket from a chat in its worktree

*Given* billing-report is open in its own worktree
*When* a chat in that worktree asks which session it works on
*Then* the answer is billing-report

#### Scenario: Start the ticket's new chat on the ticket's session

*Given* billing-report is open in its own worktree and no chat works on it
*When* the main chat starts a new chat for billing-report in that worktree
*Then* the new chat's first step is to switch to the session billing-report
*And* its chat bar shows billing-report, not main

#### Scenario: Switching a chat in a ticket's worktree always opens that ticket's session

*Given* billing-report is open in its own worktree
*When* a chat in that worktree switches session, naming no session, main, or another ticket
*Then* the session it opens is billing-report
*And* when it named another session, it is told that its worktree belongs to billing-report

#### Scenario: Refuse to switch a chat to a session nobody has

> Test: unit: space/session/current_session_spec.py 'that a chat switches to a name no session has'.

> Evidence: exploratory-testing question gizmo-10, answered 2026-11-23: a switch to an unknown name is refused unless the person asked for a new session.

*Given* the repository has the sessions main and billing-report
*When* a chat switches to billng-report
*Then* the switch is refused, naming main and billing-report as the sessions there are
*And* no session folder or card is made for billng-report
*And* the chat keeps the session it had open
*When* the chat switches to billng-report, asking for a new session
*Then* billng-report is made and is the chat's open session

#### Scenario: Make a session asked for by a name nobody has

> Test: unit: space/session/current_session_spec.py 'that asks for it to be made'.

> Evidence: `OpenSessions.switch` (space/session/open_sessions.py): with create, a name no session has is made by `Sessions.create`, which writes its session.json, and opened for the chat; the board shows every work session as a ticket (Display Ticket Card).

*Given* the [repository](../../../space/kanban/.context/kanban-model.md#repo) has the [sessions](../../../space/kanban/.context/kanban-model.md#session) main and billing-report
*When* a chat switches to pet-visits, asking for a new session (sessions.switch name=pet-visits create=true)
*Then* .sessions/pet-visits holds pet-visits' session.json
*And* the board shows pet-visits as a [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card)
*And* pet-visits is the chat's open session

## Story: Hand Off Session

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Hand Off Session | replaces Write Session Handoff, Display Latest Session Handoff and Write Ticket Handoff, whose scenarios move here |
| `.context/story-map.md` before 5a3313a68, Write Session Handoff | Observed: the ⇥ handoff icon adds the handoff request to the prompt (`chat-bar-client.ts` `runHandoff`) |
| `story_tests/move-work-forward-on-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md`, Write Ticket Handoff and Display Latest Handoff | the request in the prompt, its toast, the hold until the chat's turn ends, Handoff off with no chat; the latest handoff named in the details, No handoff yet |
| `story_tests/move-work-forward-from-chat-bar/steer-sessions/steer_sessions_story.test.md`, Display Latest Session Handoff | opening a session shows its latest handoff's next step and open violations, and offers Open handoff; none with no handoff |
| `space/session/session.py` `Session.handoff_session`, `Session.latest_handoff` | the handoff is written in the session's work folder, committed and pushed; the latest is named from the project |
| `space/guidance_panel/.context/guidance-panel-model.md`, SessionView | the panel draws Hand off beside the open session |

#### Scenario: Ask the chat to write a handoff

*Given* the [session](../../../space/session/.context/session-model.md#session) ++checkout-flow++ is open  
  *And* the [chat](../../../harness/chat/.context/chat-model.md#chat) *checkout-chat* is chosen and connected, with Send directly off  
*When* the **Person** hands off ++checkout-flow++ from the guidance panel  
*Then* *checkout-chat*'s prompt holds *Write a handoff for ticket checkout-flow with /space-session-handoff-session.*  
  *And* the guidance panel says *Queued for the prompt, for you to review*

#### Scenario: Hold the handoff until the chat's turn ends

*Given* the [chat](../../../harness/chat/.context/chat-model.md#chat) *checkout-chat* is chosen and is running a turn  
*When* the **Person** hands off ++checkout-flow++ from the guidance panel  
*Then* the guidance panel says the request goes in when this turn ends  
  *And* *checkout-chat*'s prompt receives it once the turn has ended

#### Scenario: Keep Hand off off with no chat connected

*Given* the [session](../../../space/session/.context/session-model.md#session) ++checkout-flow++ is open  
  *But* no [chat](../../../harness/chat/.context/chat-model.md#chat) is connected  
*When* the **Person** opens the guidance panel  
*Then* Hand off is off  
  *And* the guidance panel says *No chat connected: load the cdd-board mod in a chat to send commands*

#### Scenario: Show the latest handoff of the session opened

*Given* ++checkout-flow++'s session folder holds *handoff-20261106T120000.md* and the earlier *handoff-20261105T090000.md*  
*When* the **Person** opens ++checkout-flow++ in the guidance panel  
*Then* the guidance panel reads *Latest handoff: .sessions/checkout-flow/handoff-20261106T120000.md*, with that handoff's next step and open violations  
*When* the **Person** opens the handoff  
*Then* the Content Viewer shows *handoff-20261106T120000.md*, its text starting *# Handoff*

#### Scenario: Say a session has no handoff yet

*Given* ++billing-report++'s session folder holds no handoff  
*When* the **Person** opens ++billing-report++ in the guidance panel  
*Then* the guidance panel says *No handoff yet*  
  *But* it offers no handoff to open

## Story: Restrict Actions To Active Session

#### Scenario: Lock tickets that are not the active session

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on  
  *And* checkout-flow is the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card)  
*When* the session board draws billing-report's card and tiles  
*Then* billing-report's Run next, Run, practice switches, Split, and Handoff are off  
  *And* billing-report's Run next says Activate this session to run its next step  
  *And* checkout-flow's actions stay on

#### Scenario: Keep information and moves open on a locked ticket

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on  
  *And* billing-report is not the active [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card)  
*When* the Person opens billing-report's files  
*Then* the Files app opens on billing-report's files  
*When* the Person moves billing-report to Specification  
*Then* billing-report moves to Specification  
  *And* Activate stays on for billing-report

#### Scenario: Unlock every ticket

> From `story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/restrict-actions-to-active-session/restrict_actions_to_active_session_story.test.py`, generated 2026-11-16 from the story test's code.

*Given* Active session only is on  
*When* the Person turns Active session only off  
*Then* billing-report's actions are on like the active ticket's

#### Scenario Outline: Every pane shows the active session while Active session only is on

Intended (the person, 2026-12-10, "they now are rendering according to that session if session filter is on"): today Active session only locks the board's commands only.

*Given* checkout-flow is the active session, in its worktree *C:\dev\shop-checkout-flow*  
  *And* Active session only is on in the guidance panel  
*When* the Person opens the {pane}  
*Then* the {pane} shows {content} of checkout-flow

##### Examples

| pane | content |
| --- | --- |
| File Explorer | the files checkout-flow works with, read from its worktree |
| Content Viewer | the files of checkout-flow's worktree |
| Knowledge Graph app | the graph of checkout-flow's worktree |
| Story UI | the story map in checkout-flow's worktree |
| Story Explorer | the stories and scenarios in checkout-flow's worktree |
| CDD Kanban | checkout-flow's ticket, its actions on, every other ticket's locked |

#### Scenario: Every pane follows the session the Person switches to

*Given* Active session only is on, and every pane shows checkout-flow  
*When* the Person switches to the session billing-report in the guidance panel  
*Then* within a second every open pane shows billing-report, read from *C:\dev\shop-billing-report*

#### Scenario: Every pane shows the main checkout while Active session only is off

*Given* checkout-flow is the active session  
*When* the Person turns Active session only off in the guidance panel  
*Then* the File Explorer, the Content Viewer, the Knowledge Graph app, the Story UI and the Story Explorer show the main checkout *C:\dev\shop*  
  *And* the CDD Kanban's actions are on for every ticket

---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Work In A Session

The guidance panel names the open session and lets the Person create, choose and hand off sessions once, for every pane under it. The other stories of this sub-epic keep their scenarios in their own folders: [choose_and_hand_off_session_story.test.md](choose-and-hand-off-session/choose_and_hand_off_session_story.test.md) and [list_session_files_story.test.md](list-session-files/list_session_files_story.test.md).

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
| `.context/story-map.md` before 5a3313a68, Create New Session | Observed: the ▾ beside the session name opens the session list, whose field names a new session that `ticket.create` creates; requested 2026-11-06: choose the session root |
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

## Story: Choose Session Root And Practice Roots

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Choose Session Root And Practice Roots | Requested 2026-12-10 (design canvas comment): the panel chooses the session's root and each practice's root, as the CDD Kanban does today |
| `space/kanban/app/src/kanban/ticket/root-choice-view.tsx` | Observed: the roots dialog shows the Session root and, under PRACTICES, each practice's root marked chosen or default, each with Change, a chosen one with Use default; Change browses folders with Up, Cancel and Use; Set up with the chat asks the chat to propose roots; Done closes it |
| `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/open-ticket-sessions/open_ticket_sessions_story.test.md`, Choose Ticket Workpath And Roots | the scenarios brought here, with the panel as the place they run |
| `story_tests/move-work-forward-on-session-board/guide-work-through-practices-on-board/guide_work_through_practices_on_board_story.test.md`, Choose Session And Practice Roots | the chat proposes roots for the pieces the session works on, set once the Person confirms; a file or an empty path is refused as the folder a practice writes under |
| `.context/story-map.md`, Choose Session Folders From Chat Bar | requested 2026-11-10: a session created, or switched to, with its roots not set opens the roots dialog |

#### Scenario: Choose the session's root

*Given* the [session](../../../space/session/.context/session-model.md#session) *pet-visits* works on the whole repository shop  
  *And* the repository shop has *src/billing* and *src/visits* under *src*  
*When* the **Person** browses *src* for *pet-visits*' root in the guidance panel  
*Then* the roots dialog lists *src/billing* and *src/visits*  
*When* the **Person** chooses *src/visits* as *pet-visits*' root  
*Then* the roots dialog shows *pet-visits*' root as *src/visits*  
  *And* each practice's root is its default under *src/visits*

#### Scenario: Choose one practice's root and go back to its default

*Given* the [session](../../../space/session/.context/session-model.md#session) *pet-visits* works on *src/visits*  
  *And* its Stories practice writes under its default root  
*When* the **Person** chooses *story_tests/visits* as Stories' root in the guidance panel  
*Then* the roots dialog shows Stories' root as *story_tests/visits*, chosen  
  *And* every other practice stays on its default root  
*When* the **Person** puts Stories back on its default root  
*Then* the roots dialog shows Stories' root as its default again

#### Scenario: Open the roots dialog for a session whose roots are not set

*Given* the repository shop has the [session](../../../space/session/.context/session-model.md#session) *gift-cards*, whose root and practice roots are not set  
*When* the **Person** switches to *gift-cards* in the guidance panel  
*Then* the roots dialog opens on *gift-cards*, its root the whole repository and each practice on its default  
  *But* no pane shows *gift-cards*' files until the Person closes the dialog

#### Scenario: Have the session's chat propose the roots, then confirm them

*Given* the [session](../../../space/session/.context/session-model.md#session) *refund-order* names the Refund aggregate  
  *And* its branch changed *domain/orders/refund/refund.py* and *story_tests/manage-orders/refund-order/refund-order.story.shared.py*  
*When* the **Person** asks the session's chat to set up the roots from the guidance panel  
*Then* the chat shows DDD rooted at *domain/orders/refund* and Stories at *story_tests/manage-orders/refund-order* for the Person to confirm  
*When* the **Person** confirms them  
*Then* the roots dialog shows those roots, each chosen

#### Scenario: Refuse a file or an empty path as the folder a practice writes under

*Given* the [session](../../../space/session/.context/session-model.md#session) *refund-order*'s Stories practice is rooted at *story_tests/manage-orders/refund-order*  
*When* the **Person** chooses the file *domain/orders/refund/refund.py* as the folder Stories writes under  
*Then* the roots dialog refuses it, saying *domain/orders/refund/refund.py is a file*  
*When* the **Person** chooses an empty path as Stories' root  
*Then* the roots dialog refuses it, saying *an empty path names no folder*  
  *And* Stories stays rooted at *story_tests/manage-orders/refund-order*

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

## Story: Hand Off Session

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Hand Off Session | replaces Write Session Handoff, Display Latest Session Handoff and Write Ticket Handoff, whose scenarios move here |
| `.context/story-map.md` before 5a3313a68, Write Session Handoff | Observed: the ⇥ handoff icon adds the handoff request to the prompt (`chat-bar-client.ts` `runHandoff`) |
| `story_tests/move-work-forward-on-session-board/steer-ticket-sessions/close-and-hand-off-ticket-sessions/close_and_hand_off_ticket_sessions_story.test.md`, Write Ticket Handoff and Display Latest Handoff | the request in the prompt, its toast, the hold until the chat's turn ends, Handoff off with no chat; the latest handoff named in the details, No handoff yet |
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

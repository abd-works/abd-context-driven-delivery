---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Send Work To Chat

Map: [story-map.md](../../../.context/story-map.md#e-send-work-to-chat). Acceptance tests: `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show-only-chosen-stages-and-fidelities.story.shared.py`, replayed by `.story.domain.spec.py` and `.story.server.spec.py` beside it, for what the session answers; `space/guidance_panel/app/shared/files/*.spec.ts` for what only the page shows; `review-files-in-files-app.story.ui_e2e_spec.py` beside it runs the examples named ++another project++ in a real browser.

Consolidated on 2026-11-14 from the board's Review Files In Viewer scenarios (this file, moved from `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-files-in-viewer/`), the chat bar's View Fidelity Files scenarios (`story_tests/move-work-forward-from-chat-bar/guide-work-through-practices/guide_work_through_practices_story.test.md`), the Story UI's acceptance-test link (`.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`), and the graph's source view stories (`harness/graph/.context/story-map.md`, Open Node Source, Unfold Calls And Classes In Source, Open Violation In Source). Scenario names kept from those sources are unchanged, so the shared steps still find them.

### Domain terms

- [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card): one session on the board.
- [session](../../../space/kanban/.context/kanban-model.md#session): the work behind a ticket. It works in its workpath, and its files are named from there. The Files app reaches no file outside the session's roots.
- [chat](../../../space/kanban/.context/kanban-model.md#chat): a Claude Code chat whose cdd-board mod checks in. Its queue holds the messages sent to it. A message is done once the chat's turn that worked on it has ended.
- [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets): the guidance page's File Explorer and Content Viewer panes, opened beside the chat by a link that names the session, the panes to turn on, the file to open first and the chat that opened it (`space/guidance_panel/app/page-link.ts`); the guidance panel, not the link, chooses which files are listed. It never reads the board.
- [practice](../../../space/guidance_panel/.context/files-app-model.md#practicesessionoutput-spacesessionpracticespractice_session_outputpy): a lens the session works through (Stories, DDD, UX, Clean Engineering, BDD), on or off for the session, with its own colour (`practice_session_output.py`).
- file manager: the session's reader and writer of the files under its roots (`space/session/files/file_manager.py`).
- [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts): a comment a person writes on lines of a file, kept in the session's folder. It is not sent, then sent, then processed.

### Evidence

| Source | Note |
|--------|------|
| `.sessions/review-work-in-board-files/review-work-in-board-files.md`, request of 2026-11-12 | A shared Monaco viewer typed on the file manager's file shape. Edit and Save. Comments go to the chat with the selected text and the file's name. |
| `.sessions/review-work-in-board-files/file-viewer-research.md`, "Recommendation" | Comments go through the chat queue, `chat.send`. A comment is anchored as `path:Lstart-Lend`. Send all sends every open comment at once. |
| The person, 2026-11-12 | "chat process comment and changes files then viewer is updated to reflect changes and comment is at processed stage; comment --> not sent, sent, processed; a send all open comment button top left of viewer and a clear processed comments button" |
| `.context/story-map.md`, Browse Ticket Files By Practice, 2026-11-12 | "put the filter toggles on the top"; filters preset when opening the files from the chat bar; the person can toggle them; coloured by practice. |
| The person, 2026-11-14 | "the patterns should be toggles at the top; be the practice color; and allow us to toggle the practice filter here (also toggles the command bar so they stay in sync)"; the toggles are practices. |
| The person, 2026-11-14 | "clicking on drawio --> open in new tab works but orig tab also getting moved to drawio; leave it on file explorer" |
| Walk of the Files app in the browser pane, 2026-11-14 | Observed: a file opens in the source view; Add comment, its marker, edit, delete and Send all work; a sent comment lands in the chat's prompt box; a `.drawio` file opens in the draw.io viewer. |
| `harness/chat/chat.py` `send`, `check_in` | `send(kind, text)` queues a command; a chat that has not checked in raises `ChatNotConnectedError`; a shown message moves to done when the chat's turn that worked on it ends. |
| The person, 2026-11-17, fixed in 331cdab19 | The Files app opened on *pml-web* showed *src/.context/domain-model.drawio* as a blank *Page-1*: the one draw.io viewer on 8791 had been started from `~/.cdd/runtime`, and was sent the file's path from *pml-web*'s root, which it looked for under its own. |

In every scenario, the [session](../../../space/kanban/.context/kanban-model.md#session) of [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow works in *src/checkout*, in its Discovery stage, with Stories on and DDD off. Its *order.py* reads, at lines 12 to 14:

```
12 |     def place(self, cart: Cart) -> Order:
13 |         if not cart.items:
14 |             raise EmptyCartError(cart.id)
```

### Example: another project

A chat working in a repository other than the CDD checkout opens the Files app on that repository, while the Files app's server was started for the CDD checkout, and the one draw.io viewer every project shares runs from whichever project started it. A scenario's example named ++another project++ runs it that way, and everything the page shows must come from the project its link names.

| example | the Files app's server started for | the draw.io viewer started from | the page opened on |
| --- | --- | --- | --- |
| ++another project++ | the CDD checkout | a folder of its own, holding no diagram | a project other than the CDD checkout, whose checkout-flow session holds *space/kanban/ticket.py* (the class Ticket, its close and delete) and whose design-review session, working in *design*, holds *design/.context/story-map.drawio*, one page named *Checkout Story Map* with one cell, *Place Order* |

---

## Story: Choose Chat For Messages

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Choose Chat For Messages | Requested 2026-12-07, the chat bar's Chat picker: the chat every message, fix and comment from any window goes to |
| `space/guidance_panel/.context/guidance-panel-model.md`, FixSending and FixSendingView | the chat chosen is the chat that opened the page until a person chooses another; kept beside the board's file, so a choice made in one window holds in every other at once; the view is a picker of the open chats |
| `space/kanban/app/src/kanban/chat/chat-picker-view.tsx`, `chat-client.tsx` | Observed on the CDD Kanban: a busy chat is marked *(busy)*; with no chat connected the picker says so; a chat chosen that stops checking in is chosen again when it reconnects; a send with no chat chosen asks for one |

#### Scenario: Send every window's messages to the chat chosen

*Given* the [chats](../../../harness/chat/.context/chat-model.md#chat) *checkout-chat* and *billing-chat* have checked in  
  *And* the guidance panel was opened from *checkout-chat*  
*When* the **Person** chooses *billing-chat* for messages in the guidance panel  
*Then* the guidance panel shows *billing-chat* as the chat chosen  
*When* the **Person** sends a comment on *order.py* lines 12 to 14 from the Content Viewer  
*Then* *billing-chat*'s queue holds the comment  
  *But* *checkout-chat*'s queue does not

#### Scenario: Choose the chat that opened the page until the Person chooses another

*Given* the [chats](../../../harness/chat/.context/chat-model.md#chat) *checkout-chat* and *billing-chat* have checked in  
  *But* no chat was chosen for messages  
*When* the **Person** opens the guidance panel from *checkout-chat*  
*Then* the guidance panel shows *checkout-chat* as the chat chosen

#### Scenario: Hold the chat chosen in every open window

*Given* the guidance panel and the CDD Kanban are open, with *checkout-chat* chosen for messages  
*When* the **Person** chooses *billing-chat* for messages in the guidance panel  
*Then* within a second, with no press on the CDD Kanban, its chat picker shows *billing-chat*

#### Scenario: Mark a chat that is running a turn

*Given* *billing-chat* has checked in and is running a turn  
*When* the **Person** opens the chat picker in the guidance panel  
*Then* the picker lists *billing-chat (busy)*

#### Scenario: Say no chat is connected

*Given* no [chat](../../../harness/chat/.context/chat-model.md#chat) has checked in  
*When* the **Person** opens the chat picker in the guidance panel  
*Then* the guidance panel says *No chat connected: load the cdd-board mod in a chat to send commands*

#### Scenario: Choose a chat again when it reconnects

*Given* *billing-chat* is chosen for messages  
  *But* *billing-chat* has stopped checking in  
*When* the **Person** sends a comment on *order.py* lines 12 to 14 from the Content Viewer  
*Then* nothing is sent, and the guidance panel says *Pick the chat to send to in the chat list first.*  
*When* *billing-chat* checks in again  
*Then* the guidance panel shows *billing-chat* as the chat chosen

## Story: Send To Chat Directly Or To Prompt First

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Send To Chat Directly Or To Prompt First | Requested 2026-12-07, "send chat messages to user first (same as toggle fixes)": with Send fixes directly off every message a window sends waits in the chat's prompt; on, it is sent; today the switch covers fixes and comments only (`space/session/fix_sending.py` *FixSending*); replaces Fill Prompt With Fidelity Action and Send Tile Action To Chat, whose scenarios move here |
| `space/session/fix_sending.py` *FixSending* | one setting for the repository, kept in the board's file, off until a person turns it on: off sends a fill, on a command; the CDD Kanban's switch and the Files app's are the same switch |
| `.context/story-map.md` before 5a3313a68, Fill Prompt With Fidelity Action | Observed: validate, render, iterate, sketch or document puts `/actions-<action> <guidance>` in the prompt box for the person to send |
| `story_tests/move-work-forward-on-board/work-fidelity-outputs-on-board/generate-fidelity-outputs-on-board/generate_fidelity_outputs_on_board_story.test.md`, Send Tile Action To Chat | sketch, iterate and document each go as their own command; with no chat chosen nothing is sent |
| `space/kanban/app/src/kanban/chat/chat-client.tsx` `command`, `fill` | the toasts *Sent to <chat>: <text>* and *Queued for the prompt of <chat>, for you to review: <text>*, with *It goes in when this turn ends.* while the chat runs a turn |

#### Scenario: Put a message in the chat's prompt while Send directly is off

*Given* *checkout-chat* is chosen for messages  
  *And* Send directly is off, as it is until a person turns it on  
*When* the **Person** runs sketch on the story map from the guidance panel  
*Then* *checkout-chat*'s prompt holds */actions-sketch stories-story-map*, for the Person to edit and send  
  *And* the guidance panel says *Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map*

#### Scenario: Send a message straight to the chat while Send directly is on

*Given* *checkout-chat* is chosen for messages  
  *And* Send directly is on  
*When* the **Person** runs sketch on the story map from the guidance panel  
*Then* *checkout-chat* receives the command */actions-sketch stories-story-map*  
  *And* the guidance panel says *Sent to checkout-chat: /actions-sketch stories-story-map*

#### Scenario Outline: Every message a window sends follows the switch

Intended (the person, 2026-12-10, "Send directly impacts comments on content, rules, errors, everything where we send a message to the chat"): today the switch covers fixes and comments only.

*Given* *checkout-chat* is chosen for messages, with Send directly off  
*When* the **Person** sends {message} from the {window}  
*Then* *checkout-chat*'s prompt holds {message}, for the Person to edit and send  
  *But* *checkout-chat* has not received it as a command

##### Examples

| window | message |
| --- | --- |
| Content Viewer | the comment *Refuse an empty cart before placing* on *order.py* lines 12 to 14 |
| guidance panel's failure list | the fix for the failure *The push to main failed* |
| guidance panel | */actions-validate stories-story-map* |
| Story Explorer | the comment *Name the actor* on the story *Place Order* |
| File Explorer's rules | the fix of the violation *verb-noun-format* on *Place Order* |
| guidance panel's error list | the heal of the error *The Story UI did not open* |
| design canvas | the answer to the comment *Show the empty cart* on the screen *Cart* |
| CDD Kanban | the next step *Generate stories-scenarios* of the ticket checkout-flow |

#### Scenario: Turn the switch once for every window

*Given* the guidance panel, the CDD Kanban and the Content Viewer are open, with Send directly off  
*When* the **Person** turns Send directly on in the guidance panel  
*Then* the CDD Kanban's *Send fixes directly* switch shows on  
  *And* a comment sent from the Content Viewer goes straight to the chat chosen  
*When* the **Person** reloads the guidance page  
*Then* the guidance panel's Send directly switch shows on

#### Scenario: Hold a message for the prompt until the chat's turn ends

*Given* *checkout-chat* is chosen for messages and is running a turn, with Send directly off  
*When* the **Person** runs sketch on the story map from the guidance panel  
*Then* the guidance panel says *Queued for the prompt of checkout-chat, for you to review: /actions-sketch stories-story-map It goes in when this turn ends.*  
  *And* *checkout-chat*'s prompt receives it once the turn has ended

#### Scenario: Send nothing while no chat is chosen

*Given* *checkout-chat* and *billing-chat* have checked in  
  *But* no chat is chosen for messages  
*When* the **Person** runs sketch on the story map from the guidance panel  
*Then* nothing is sent  
  *And* the guidance panel says *Pick the chat to send to in the chat list first.*

## Sub-epic: Open Files In Files App

## Story: Add File Or Selection To Chat Context

Requested (2026-11-15, "on right click of file we also need an add to context option; same with selected text in file viewer; adds to chat context like Claude functionality does in file viewer"). The file or the selection goes to the chat as a fill, as a file comment does, so it waits in the chat's prompt box and goes with the person's next prompt rather than being sent on its own, as an `@` mention from Claude's own file viewer does.

#### Scenario: Add a file to the chat's context

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) was opened from the [chat](../../../space/kanban/.context/kanban-model.md#chat) *checkout-chat*, which has checked in
*And* it lists *order.py*
*When* the Person adds *order.py* to the chat's context
*Then* the *checkout-chat* queue holds a fill that reads `@src/checkout/order.py `
*And* the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt

#### Scenario: Add selected lines to the chat's context

*Given* the Files app was opened from *checkout-chat*, which has checked in
*And* it shows *order.py* with lines 12 to 14 selected
*When* the Person adds the selection to the chat's context
*Then* the *checkout-chat* queue holds a fill that reads:

```
src/checkout/order.py:12-14
> 12 |     def place(self, cart: Cart) -> Order:
> 13 |         if not cart.items:
> 14 |             raise EmptyCartError(cart.id)
```

*And* the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt

#### Scenario: Say so when the chat is not connected

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays.

*Given* the Files app was opened from *checkout-chat*
*But* *checkout-chat* has not checked in
*When* the Person adds *order.py* to the chat's context
*Then* a toast says *chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it*

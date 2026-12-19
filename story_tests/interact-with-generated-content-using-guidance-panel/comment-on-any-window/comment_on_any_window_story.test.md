---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Comment On Any Window

Map: [story-map.md](../../../.context/story-map.md#e-comment-on-any-window). Acceptance tests: `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show-only-chosen-stages-and-fidelities.story.shared.py`, replayed by `.story.domain.spec.py` and `.story.server.spec.py` beside it, for what the session answers; `panel/apps/guidance_panel/shared/files/*.spec.ts` for what only the page shows; `review-files-in-files-app.story.ui_e2e_spec.py` beside it runs the examples named ++another project++ in a real browser.

Consolidated on 2026-11-14 from the board's Review Files In Viewer scenarios (this file, moved from `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-files-in-viewer/`), the chat bar's View Fidelity Files scenarios (`story_tests/move-work-forward-from-chat-bar/guide-work-through-practices/guide_work_through_practices_story.test.md`), the Story UI's acceptance-test link (`.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`), and the graph's source view stories (`harness/graph/.context/story-map.md`, Open Node Source, Unfold Calls And Classes In Source, Open Violation In Source). Scenario names kept from those sources are unchanged, so the shared steps still find them.

### Domain terms

- [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card): one session on the board.
- [session](../../../space/kanban/.context/kanban-model.md#session): the work behind a ticket. It works in its workpath, and its files are named from there. The Files app reaches no file outside the session's roots.
- [chat](../../../space/kanban/.context/kanban-model.md#chat): a Claude Code chat whose cdd-board mod checks in. Its queue holds the messages sent to it. A message is done once the chat's turn that worked on it has ended.
- [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets): the guidance page's File Explorer and Content Viewer panes, opened beside the chat by a link that names the session, the panes to turn on, the file to open first and the chat that opened it (`panel/apps/guidance_panel/page-link.ts`); the guidance panel, not the link, chooses which files are listed. It never reads the board.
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

## Sub-epic: Open Files In Files App

## Story: Add Comment To Node Or Edge In Any Window

#### Scenario: Mark a comment beside the selection's first line

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* of checkout-flow
*And* the Person has selected lines 12 to 14
*When* the Person adds the [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *an empty cart should say which cart and why* to the selection
*Then* a comment marker shows beside line 12, not sent
*And* checkout-flow's file comments hold *order.py:L12-L14* with that comment
*And* the Person can Send File Comments To Chat with it

#### Scenario: Comment on text selected in the rendered view

Requested 2026-12-02, the person: "can comments work in rendered mode as well, e.g. select text, same exact thing?"

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows story-review's story map *review/.context/story-map.md* rendered as the page it describes
*And* the Person has selected the text from *Handle Ticket Deletion* to *Delete Ticket*, drawn from lines 6 and 7
*When* the Person adds the [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *name these as person goals* to the selection
*Then* story-review's file comments hold *review/.context/story-map.md:L6-L7* with that comment, the same comment the source view keeps for those lines
*And* a comment marker shows beside *Handle Ticket Deletion* on the rendered page, not sent
*And* the Person can open, edit, delete and send it from that marker as from the source view's
*But* text selected inside a callout opened in place offers no comment, since it shows another file's lines

#### Scenario: Keep file comments when the page reloads

*Given* checkout-flow's file comments hold *order.py:L12-L14*
*When* the Person views *order.py* again after the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) reloads
*Then* the comment marker still shows beside line 12

#### Scenario: Comment on a node in the Knowledge Graph

*Given* the Knowledge Graph shows the story *Add Book To Cart* of checkout-flow, at *sell-books/fill-cart/add-book-to-cart*  
*When* the Person adds the comment *split this by payment* to *Add Book To Cart*  
*Then* checkout-flow's comments hold *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, not sent  
  *And* the Knowledge Graph marks *Add Book To Cart* with *split this by payment*, not sent  
  *And* the guidance panel counts 1 comment not sent

#### Scenario: A node with no path takes no comment

*Given* the Knowledge Graph shows the area *Stories* of checkout-flow, which the graph gives no path  
*When* the Person right-clicks *Stories*  
*Then* the page says *Stories takes no comment: a comment is kept on a node's path, and the graph gives it none*  
*Then* checkout-flow's comments hold no comment

#### Scenario: A comment on a node removed since the pane drew it is refused

*Given* the Knowledge Graph showed the story *Remove Book From Cart* of checkout-flow, at *sell-books/fill-cart/remove-book-from-cart*, and the story has been removed since  
*When* the Person adds the comment *split this by payment* to *Remove Book From Cart*  
*Then* the page says *no node of stories is at sell-books/fill-cart/remove-book-from-cart, so the comment was not kept*  
  *And* checkout-flow's comments hold no comment

## Story: Edit And Delete Comment On Node Or Edge

#### Scenario: Open a file comment from its marker

*Given* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*
*When* the Person opens the comment at the marker beside line 12
*Then* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *an empty cart should say which cart and why* under lines 12 to 14, with its state

#### Scenario: Edit a file comment

*Given* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*, not sent
*When* the Person edits that comment to read *say which cart is empty and why*
*Then* checkout-flow's file comments hold *order.py:L12-L14* reading *say which cart is empty and why*, not sent

#### Scenario: Delete a file comment

*Given* checkout-flow's file comments hold *order.py:L12-L14*, not sent
*When* the Person deletes that comment
*Then* no comment marker shows beside line 12
*And* checkout-flow's file comments no longer hold *order.py:L12-L14*

#### Scenario: Open the session's comments in the right panel from the guidance panel's comment count

*Given* checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer and not sent, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph and processed  
*When* the Person presses the words of the guidance panel's comment count  
*Then* the right panel lists checkout-flow's comments, *order.py:L12-L14* not sent and *split this by payment* on *Add Book To Cart* processed, each with what it is on and its state

Requested (2026-12-16, the person, card 992fec96083f): "clicking a comment text --> show the comments list in the side panel". The mockup's right-panel card of the session's comments (`harness/.context/ux/design-canvas/version-6/project/screens/GuidancePage.dc.html`) is what opens.

#### Scenario: The right panel never says there are no comments before they are read

*Given* checkout-flow's comments hold *order.py:L12-L14*, not sent, and the session has not yet answered the guidance panel's ask for them  
*When* the Person presses the words of the guidance panel's comment count  
*Then* the right panel says *Reading the session's comments…*, and not *No comments yet*  
*When* the session's answer fails with *the cdd server did not answer*  
*Then* the right panel says *The session's comments were not read*, and not *No comments yet*  
  *And* the error icon holds *The session's comments were not read: the cdd server did not answer*, the reason the right panel leaves to it

## Story: Send Comments To Chat As Draft

#### Scenario: Add a comment to the chat's queue

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) was opened from the [chat](../../../space/kanban/.context/kanban-model.md#chat) *checkout-chat*, which has checked in
*And* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*, not sent
*When* the Person sends that comment to the chat
*Then* the *checkout-chat* queue holds a fill that reads:

```
src/checkout/order.py:12-14: an empty cart should say which cart and why
> 12 |     def place(self, cart: Cart) -> Order:
> 13 |         if not cart.items:
> 14 |             raise EmptyCartError(cart.id)

session=.sessions/checkout-flow/session.json
```

*And* the comment marker beside line 12 shows the comment as sent
*And* the chat can Mark File Comment Processed once it has worked on it

#### Scenario: Send every open comment at once

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) was opened from *checkout-chat*, which has checked in
*And* checkout-flow's file comments hold *order.py:L12-L14* and *order.py:L30-L31*, both not sent
*And* *order.py:L40-L41* already sent
*When* the Person sends checkout-flow's open comments from the guidance panel
*Then* the *checkout-chat* queue holds one fill naming *order.py:12-14* and *order.py:30-31*, each with its lines and comment
*And* the markers beside lines 12 and 30 show their comments as sent
*But* *order.py:L40-L41* is not sent again

#### Scenario: Send a comment straight to the chat while fixes send directly

Requested 2026-12-02, the person: "toggle the chat send mode like we have in board, e.g. send to chat box so user can edit message, or send directly to chat".

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) was opened from *checkout-chat*, which has checked in
*And* the Person turned Send directly on in the guidance panel, which is one setting for the repository
*And* checkout-flow's file comments hold *order.py:L12-L14*, not sent
*When* the Person sends that comment to the chat
*Then* the *checkout-chat* queue holds a command reading the comment's lines and words, sent to run without editing, not a fill
*And* the comment marker beside line 12 shows the comment as sent
*But* once the Person turns Send fixes directly off again, the next comment sent waits in *checkout-chat*'s prompt as a fill

#### Scenario: Keep the comment unsent when the chat is not connected

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) was opened from *checkout-chat*
*And* checkout-flow's file comments hold *order.py:L12-L14*, not sent
*But* *checkout-chat* has not checked in
*When* the Person sends the comment *order.py:L12-L14* to the chat
*Then* a toast says *chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it*
*And* the comment marker beside line 12 shows the comment as not sent

#### Scenario: Send the open comments of every pane from the guidance panel

*Given* the guidance panel was opened from *checkout-chat*, which has checked in  
  *And* checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph, both not sent  
*When* the Person sends checkout-flow's open comments from the guidance panel  
*Then* checkout-flow's comments hold *order.py:L12-L14* and the comment on *sell-books/fill-cart/add-book-to-cart* as sent to *checkout-chat*  
  *And* the Knowledge Graph marks *Add Book To Cart* with its comment as sent  
  *And* the guidance panel counts no comment not sent

## Story: Mark Comment Processed

#### Scenario: Mark a comment processed once the chat has worked on it

*Given* checkout-flow's [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *order.py:L12-L14* is sent, as a message to *checkout-chat*
*And* *checkout-chat* has shown that message and its turn is working on it
*When* *checkout-chat*'s turn ends
*Then* checkout-flow's file comments show *order.py:L12-L14* as processed
*And* the comment marker beside line 12 shows the comment as processed
*And* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) can Show Changed File After Comment

#### Scenario: Keep a comment sent while the chat still works on it

*Given* checkout-flow's [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *order.py:L12-L14* is sent, as a message to *checkout-chat*
*But* *checkout-chat*'s turn has not ended
*When* the Person views *order.py*
*Then* the comment marker beside line 12 shows the comment as sent

#### Scenario: Ask for the comments once while none is sent

*Given* checkout-flow's comments hold *order.py:L12-L14*, not sent, and none sent  
*When* the guidance panel shows checkout-flow's comments  
*Then* the page asks the cdd server for checkout-flow's comments once, and not again while none is sent

#### Scenario: Stop asking for the sent comments once the guidance page closes

*Given* checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*  
*Given* the guidance panel waits on checkout-flow's comments with one ask held open while one is sent  
*When* the Person closes the guidance page while an ask is still on its way  
*Then* the page asks the cdd server for checkout-flow's comments no more, even after that ask answers  
  *And* checkout-flow's comments stay as they were before the page closed, and nothing more is read

#### Scenario: Say when the sent comments were not read, and ask again

*Given* checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*  
*Given* the cdd server does not answer the next ask for checkout-flow's comments  
*When* the guidance panel asks for checkout-flow's comments again  
*Then* the page says *The session's comments were not read*, with the server's reason  
*Then* once the chat has processed the comment and the server answers again, the guidance panel shows it processed

## Story: Show Changed File After Comment

#### Scenario: Show the agent's change to the open file

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* of checkout-flow, read-only
*And* the chat's turn changed line 14 of *order.py* to *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*
*When* the [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *order.py:L12-L14* is marked processed
*Then* the source view shows line 14 as *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*
*And* the comment marker still shows beside line 12, processed

## Story: Clear Processed Comments

#### Scenario: Clear the processed comments, keeping the rest

*Given* checkout-flow's file comments hold *order.py:L12-L14* processed, *order.py:L30-L31* sent, and *order.py:L40-L41* not sent
*When* the Person clears checkout-flow's processed comments from the guidance panel
*Then* no comment marker shows beside line 12
*And* the markers beside lines 30 and 40 still show, sent and not sent

## Story: Show AI Changes As Diff

Intended in the Files app (`.sessions/_backlog/review-work-in-board-files.md`, "change viewer from ai change like vscode / cursor"); the session answers the changes (`SessionFile.changes`, `space/session/files/session_file.py`) and the board's files panel drew them until it was removed on 2026-11-21 (design proposal 24). What counts as the chat's change is the difference between the file as it read when the comment was sent and the file once the comment is processed.

#### Scenario: Mark the line the chat changed, with the line it replaced

*Given* checkout-flow's [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *order.py:L12-L14* was sent while line 14 read *raise EmptyCartError(cart.id)*
*And* the chat's turn changed line 14 to *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*
*When* the file comment *order.py:L12-L14* is marked processed
*Then* the source view marks line 14 as changed by the chat
*And* shows the line it replaced, *raise EmptyCartError(cart.id)*, as removed above it

#### Scenario: Mark the lines the chat added

*Given* checkout-flow's [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *order.py:L12-L14* was sent
*And* the chat's turn added two lines after line 14
*When* the file comment *order.py:L12-L14* is marked processed
*Then* the source view marks lines 15 and 16 as added by the chat
*But* marks no line before them as changed

#### Scenario: Mark nothing when the chat left the file as it was

*Given* checkout-flow's [file comment](../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts) *order.py:L12-L14* was sent
*And* the chat's turn changed no line of *order.py*
*When* the file comment *order.py:L12-L14* is marked processed
*Then* the source view marks no line of *order.py* as changed

#### Scenario: Stop marking the changes once the processed comment is cleared

*Given* the source view marks line 14 of *order.py* as changed by the chat for the processed comment *order.py:L12-L14*
*When* the Person clears checkout-flow's processed file comments
*Then* the source view marks no line of *order.py* as changed
*And* line 14 still reads *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*

## Story: Keep A Node Comment When Its Lines Move

Increment 3 sketch, 2026-12-09: comments are their own module, kept on a node by its path, on anything a pane shows.

#### Scenario: A comment on a story is kept on the story in every pane

*Given* the Story Explorer shows the story *Add Book To Cart*
*When* the Person comments *split this by payment* on it

```realization
comments.add_on_node(SelectionPath(stories, Sell Books, Add Book To Cart), "split this by payment")
```

*Then* the story carries the comment, not sent
*And* the Content Viewer shows it on the story's line of the story map
*And* the Knowledge Graph shows it on the story's node

#### Scenario: A node comment stays on its node when lines above it are added

*Given* the story *Add Book To Cart* carries the comment *split this by payment*
*And* a story was added above it, moving it down 3 lines
*When* the Content Viewer shows *.context/story-map.md*

```realization
fileComments = comments.on_file(".context/story-map.md")
```

*Then* the comment sits on the story's new line

#### Scenario: A comment on a node the graph no longer holds is refused

*Given* the story *Add Book To Cart* carries a comment
*And* the story was removed from the map
*When* the Content Viewer shows *.context/story-map.md*

```realization
fileComments = comments.on_file(".context/story-map.md")
```

*Then* the comment is listed as naming no node, with the path it was made on
*But* it sits on no line

## Story: Comment On Lines Of A Plain File

#### Scenario: A file no practice reads takes a comment on its lines

*Given* *README.md*, which no practice reads
*When* the Person comments *say how to install* on lines 4 to 6

```realization
comments.add_lines("README.md", 4, 6, "say how to install")
```

*Then* the comment sits on lines 4 to 6 of *README.md*, not sent

#### Scenario: A comment on the lines of a file a practice reads is kept on the node there

*Given* *.context/story-map.md*, which the Stories practice reads, writes the story *Add Book To Cart* on line 120
*When* the Person comments *split this by payment* on line 120

```realization
comments.add_on_node(SelectionPath(stories, Sell Books, Add Book To Cart), "split this by payment")
```

*Then* the comment is kept on the story *Add Book To Cart*
*And* it moves with the story's line

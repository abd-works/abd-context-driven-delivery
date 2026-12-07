---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Comment On Any Window

Map: [story-map.md](../../../.context/story-map.md#e-review-generated-work-in-file-viewer). Acceptance tests: `story_tests/review-generated-work-in-file-viewer/review-files-in-files-app/review-files-in-files-app.story.shared.py`, replayed by `.story.domain.spec.py` and `.story.server.spec.py` beside it, for what the session answers; `harness/files_app/app/files/*.spec.ts` for what only the page shows; `review-files-in-files-app.story.ui_e2e_spec.py` beside it runs the examples named ++another project++ in a real browser.

Consolidated on 2026-11-14 from the board's Review Files In Viewer scenarios (this file, moved from `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-files-in-viewer/`), the chat bar's View Fidelity Files scenarios (`story_tests/move-work-forward-from-chat-bar/guide-work-through-practices/guide_work_through_practices_story.test.md`), the Story UI's acceptance-test link (`.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`), and the graph's source view stories (`harness/graph/.context/story-map.md`, Open Node Source, Unfold Calls And Classes In Source, Open Violation In Source). Scenario names kept from those sources are unchanged, so the shared steps still find them.

### Domain terms

- [ticket](../../../space/kanban/.context/kanban-model.md#ticket--card): one session on the board.
- [session](../../../space/kanban/.context/kanban-model.md#session): the work behind a ticket. It works in its workpath, and its files are named from there. The Files app reaches no file outside the session's roots.
- [chat](../../../space/kanban/.context/kanban-model.md#chat): a Claude Code chat whose cdd-board mod checks in. Its queue holds the messages sent to it. A message is done once the chat's turn that worked on it has ended.
- [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets): the file viewer as an app of its own, on its own server and port, opened beside the chat by a link that names the files to show and the chat that opened it (`harness/files_app/files_app.py`). It never reads the board.
- [practice](../../../harness/files_app/.context/files-app-model.md#session-practicesessionoutput-python-spacesession): a lens the session works through (Stories, DDD, UX, Clean Engineering, BDD), on or off for the session, with its own colour (`practice_session_output.py`).
- file manager: the session's reader and writer of the files under its roots (`space/session/files/file_manager.py`).
- [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts): a comment a person writes on lines of a file, kept in the session's folder. It is not sent, then sent, then processed.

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

## Story: Add Comment To Node Or Edge In Any Window <!-- id:st-fpcp4a -->

#### Scenario: Mark a comment beside the selection's first line <!-- id:sc-aypwm2 -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows *order.py* of checkout-flow <!-- id:st-isbkil -->
*And* the Person has selected lines 12 to 14 <!-- id:st-foaj7n -->
*When* the Person adds the [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *an empty cart should say which cart and why* to the selection <!-- id:st-c95t4d -->
*Then* a comment marker shows beside line 12, not sent <!-- id:st-j90b3i -->
*And* checkout-flow's file comments hold *order.py:L12-L14* with that comment <!-- id:st-65ufqx -->
*And* the Person can Send File Comments To Chat with it <!-- id:st-wru7zb -->

#### Scenario: Comment on text selected in the rendered view <!-- id:sc-urjvtx -->

Requested 2026-12-02, the person: "can comments work in rendered mode as well, e.g. select text, same exact thing?"

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows story-review's story map *review/.context/story-map.md* rendered as the page it describes <!-- id:st-seu5e7 -->
*And* the Person has selected the text from *Handle Ticket Deletion* to *Delete Ticket*, drawn from lines 6 and 7 <!-- id:st-xr9cjj -->
*When* the Person adds the [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *name these as person goals* to the selection <!-- id:st-75w2mq -->
*Then* story-review's file comments hold *review/.context/story-map.md:L6-L7* with that comment, the same comment the source view keeps for those lines <!-- id:st-d7pda9 -->
*And* a comment marker shows beside *Handle Ticket Deletion* on the rendered page, not sent <!-- id:st-67p3ma -->
*And* the Person can open, edit, delete and send it from that marker as from the source view's <!-- id:st-qofkyz -->
*But* text selected inside a callout opened in place offers no comment, since it shows another file's lines <!-- id:st-282tq8 -->

#### Scenario: Keep file comments when the page reloads <!-- id:sc-edbzm9 -->

*Given* checkout-flow's file comments hold *order.py:L12-L14* <!-- id:st-hyfk4v -->
*When* the Person views *order.py* again after the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) reloads <!-- id:st-90mc51 -->
*Then* the comment marker still shows beside line 12 <!-- id:st-stprgo -->

## Story: Edit And Delete Comment On Node Or Edge <!-- id:st-filwwe -->

#### Scenario: Open a file comment from its marker <!-- id:sc-a670is -->

*Given* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why* <!-- id:st-ug9yap -->
*When* the Person opens the comment at the marker beside line 12 <!-- id:st-w9514k -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows *an empty cart should say which cart and why* under lines 12 to 14, with its state <!-- id:st-sx3clz -->

#### Scenario: Edit a file comment <!-- id:sc-70lm3t -->

*Given* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*, not sent <!-- id:st-v2jwru -->
*When* the Person edits that comment to read *say which cart is empty and why* <!-- id:st-phsddk -->
*Then* checkout-flow's file comments hold *order.py:L12-L14* reading *say which cart is empty and why*, not sent <!-- id:st-jbz9y1 -->

#### Scenario: Delete a file comment <!-- id:sc-snaaj7 -->

*Given* checkout-flow's file comments hold *order.py:L12-L14*, not sent <!-- id:st-whyuxp -->
*When* the Person deletes that comment <!-- id:st-c1os4c -->
*Then* no comment marker shows beside line 12 <!-- id:st-vq0cio -->
*And* checkout-flow's file comments no longer hold *order.py:L12-L14* <!-- id:st-hpu6mf -->

## Story: Send Comments To Chat As Draft <!-- id:st-f36j3p -->

#### Scenario: Add a comment to the chat's queue <!-- id:sc-90azje -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) was opened from the [chat](../../../space/kanban/.context/kanban-model.md#chat) *checkout-chat*, which has checked in <!-- id:st-n84h4l -->
*And* checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*, not sent <!-- id:st-o55hso -->
*When* the Person sends that comment to the chat <!-- id:st-eu0faj -->
*Then* the *checkout-chat* queue holds a fill that reads: <!-- id:st-jcqgnk -->

```
src/checkout/order.py:12-14: an empty cart should say which cart and why
> 12 |     def place(self, cart: Cart) -> Order:
> 13 |         if not cart.items:
> 14 |             raise EmptyCartError(cart.id)

session=.sessions/checkout-flow/session.json
```

*And* the comment marker beside line 12 shows the comment as sent <!-- id:st-nuffth -->
*And* the chat can Mark File Comment Processed once it has worked on it <!-- id:st-rcv2ao -->

#### Scenario: Send every open comment at once <!-- id:sc-ztkakv -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) was opened from *checkout-chat*, which has checked in <!-- id:st-v3kcgy -->
*And* checkout-flow's file comments hold *order.py:L12-L14* and *order.py:L30-L31*, both not sent <!-- id:st-ctqdip -->
*And* *order.py:L40-L41* already sent <!-- id:st-twowwd -->
*When* the Person sends checkout-flow's open file comments to the chat <!-- id:st-3zk908 -->
*Then* the *checkout-chat* queue holds one fill naming *order.py:12-14* and *order.py:30-31*, each with its lines and comment <!-- id:st-uy745c -->
*And* the markers beside lines 12 and 30 show their comments as sent <!-- id:st-1h8hoa -->
*But* *order.py:L40-L41* is not sent again <!-- id:st-kxy4f2 -->

#### Scenario: Send a comment straight to the chat while fixes send directly <!-- id:sc-2qfaa1 -->

Requested 2026-12-02, the person: "toggle the chat send mode like we have in board, e.g. send to chat box so user can edit message, or send directly to chat".

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) was opened from *checkout-chat*, which has checked in <!-- id:st-1ixbo1 -->
*And* the Person turned Send fixes directly on, in the Files app's head or the CDD Kanban's, which is one setting for the repository <!-- id:st-39gmgz -->
*And* checkout-flow's file comments hold *order.py:L12-L14*, not sent <!-- id:st-7a0ats -->
*When* the Person sends that comment to the chat <!-- id:st-9rs4e7 -->
*Then* the *checkout-chat* queue holds a command reading the comment's lines and words, sent to run without editing, not a fill <!-- id:st-348xrc -->
*And* the comment marker beside line 12 shows the comment as sent <!-- id:st-qh7qt8 -->
*But* once the Person turns Send fixes directly off again, the next comment sent waits in *checkout-chat*'s prompt as a fill <!-- id:st-htrnni -->

#### Scenario: Keep the comment unsent when the chat is not connected <!-- id:sc-jcqvch -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) was opened from *checkout-chat* <!-- id:st-mdkjja -->
*And* checkout-flow's file comments hold *order.py:L12-L14*, not sent <!-- id:st-ednaww -->
*But* *checkout-chat* has not checked in <!-- id:st-y7g5dg -->
*When* the Person sends the comment *order.py:L12-L14* to the chat <!-- id:st-oar0ts -->
*Then* a toast says *chat 'checkout-chat' is not connected: is the cdd-board mod loaded in it?* <!-- id:st-b6p80i -->
*And* the comment marker beside line 12 shows the comment as not sent <!-- id:st-m7qkf9 -->

## Story: Mark Comment Processed <!-- id:st-wrldrn -->

#### Scenario: Mark a comment processed once the chat has worked on it <!-- id:sc-cusfz2 -->

*Given* checkout-flow's [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *order.py:L12-L14* is sent, as a message to *checkout-chat* <!-- id:st-4gsy76 -->
*And* *checkout-chat* has shown that message and its turn is working on it <!-- id:st-bfer7h -->
*When* *checkout-chat*'s turn ends <!-- id:st-y380zm -->
*Then* checkout-flow's file comments show *order.py:L12-L14* as processed <!-- id:st-icnj1v -->
*And* the comment marker beside line 12 shows the comment as processed <!-- id:st-oixk97 -->
*And* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) can Show Changed File After Comment <!-- id:st-h8r2lo -->

#### Scenario: Keep a comment sent while the chat still works on it <!-- id:sc-b6866b -->

*Given* checkout-flow's [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *order.py:L12-L14* is sent, as a message to *checkout-chat* <!-- id:st-woqd0u -->
*But* *checkout-chat*'s turn has not ended <!-- id:st-s0q27p -->
*When* the Person views *order.py* <!-- id:st-mnvkdm -->
*Then* the comment marker beside line 12 shows the comment as sent <!-- id:st-owy6ob -->

## Story: Show Changed File After Comment <!-- id:st-atlvbw -->

#### Scenario: Show the agent's change to the open file <!-- id:sc-axfaq3 -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows *order.py* of checkout-flow, read-only <!-- id:st-q1m4we -->
*And* the chat's turn changed line 14 of *order.py* to *raise EmptyCartError(cart.id, "a cart needs one item to be placed")* <!-- id:st-bmave2 -->
*When* the [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *order.py:L12-L14* is marked processed <!-- id:st-0py15p -->
*Then* the source view shows line 14 as *raise EmptyCartError(cart.id, "a cart needs one item to be placed")* <!-- id:st-hhd835 -->
*And* the comment marker still shows beside line 12, processed <!-- id:st-o7snfh -->

## Story: Clear Processed Comments <!-- id:st-y2fzxj -->

#### Scenario: Clear the processed comments, keeping the rest <!-- id:sc-ah1pga -->

*Given* checkout-flow's file comments hold *order.py:L12-L14* processed, *order.py:L30-L31* sent, and *order.py:L40-L41* not sent <!-- id:st-fj14e1 -->
*When* the Person clears checkout-flow's processed file comments <!-- id:st-zsqoav -->
*Then* no comment marker shows beside line 12 <!-- id:st-teanvc -->
*And* the markers beside lines 30 and 40 still show, sent and not sent <!-- id:st-sony8x -->

## Story: Show AI Changes As Diff <!-- id:st-rcbyo1 -->

Intended in the Files app (`.sessions/_backlog/review-work-in-board-files.md`, "change viewer from ai change like vscode / cursor"); the session answers the changes (`SessionFile.changes`, `space/session/files/session_file.py`) and the board's files panel drew them until it was removed on 2026-11-21 (design proposal 24). What counts as the chat's change is the difference between the file as it read when the comment was sent and the file once the comment is processed.

#### Scenario: Mark the line the chat changed, with the line it replaced <!-- id:sc-xh0618 -->

*Given* checkout-flow's [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *order.py:L12-L14* was sent while line 14 read *raise EmptyCartError(cart.id)* <!-- id:st-yhah1w -->
*And* the chat's turn changed line 14 to *raise EmptyCartError(cart.id, "a cart needs one item to be placed")* <!-- id:st-xmdcsa -->
*When* the file comment *order.py:L12-L14* is marked processed <!-- id:st-vu6lag -->
*Then* the source view marks line 14 as changed by the chat <!-- id:st-pe3hsx -->
*And* shows the line it replaced, *raise EmptyCartError(cart.id)*, as removed above it <!-- id:st-bg12t0 -->

#### Scenario: Mark the lines the chat added <!-- id:sc-vhe43i -->

*Given* checkout-flow's [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *order.py:L12-L14* was sent <!-- id:st-6su0yx -->
*And* the chat's turn added two lines after line 14 <!-- id:st-qfciz9 -->
*When* the file comment *order.py:L12-L14* is marked processed <!-- id:st-jt0jlm -->
*Then* the source view marks lines 15 and 16 as added by the chat <!-- id:st-spp3pk -->
*But* marks no line before them as changed <!-- id:st-hx7de0 -->

#### Scenario: Mark nothing when the chat left the file as it was <!-- id:sc-qlsqxj -->

*Given* checkout-flow's [file comment](../../../harness/files_app/.context/files-app-model.md#filecommentsactions-filesfile-comments-actionsts) *order.py:L12-L14* was sent <!-- id:st-rc0g0a -->
*And* the chat's turn changed no line of *order.py* <!-- id:st-0lq6re -->
*When* the file comment *order.py:L12-L14* is marked processed <!-- id:st-0bj8u9 -->
*Then* the source view marks no line of *order.py* as changed <!-- id:st-oxkvjz -->

#### Scenario: Stop marking the changes once the processed comment is cleared <!-- id:sc-kvbeda -->

*Given* the source view marks line 14 of *order.py* as changed by the chat for the processed comment *order.py:L12-L14* <!-- id:st-juda1h -->
*When* the Person clears checkout-flow's processed file comments <!-- id:st-aygvly -->
*Then* the source view marks no line of *order.py* as changed <!-- id:st-1h9c0a -->
*And* line 14 still reads *raise EmptyCartError(cart.id, "a cart needs one item to be placed")* <!-- id:st-b4yjyi -->

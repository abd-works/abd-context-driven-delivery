---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

Map: [story-map.md](../../../../.context/story-map.md#e-work-in-a-session). Acceptance tests: `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show-only-chosen-stages-and-fidelities.story.shared.py`, replayed by `.story.domain.spec.py` and `.story.server.spec.py` beside it, for what the session answers; `panel/apps/guidance_panel/shared/files/*.spec.ts` for what only the page shows; `review-files-in-files-app.story.ui_e2e_spec.py` beside it runs the examples named ++another project++ in a real browser.

Consolidated on 2026-11-14 from the board's Review Files In Viewer scenarios (this file, moved from `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-files-in-viewer/`), the chat bar's View Fidelity Files scenarios (`story_tests/move-work-forward-from-chat-bar/guide-work-through-practices/guide_work_through_practices_story.test.md`), the Story UI's acceptance-test link (`.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`), and the graph's source view stories (`harness/graph/.context/story-map.md`, Open Node Source, Unfold Calls And Classes In Source, Open Violation In Source). Scenario names kept from those sources are unchanged, so the shared steps still find them.

### Domain terms

- [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card): one session on the board.
- [session](../../../../space/kanban/.context/kanban-model.md#session): the work behind a ticket. It works in its workpath, and its files are named from there. The Files app reaches no file outside the session's roots.
- [chat](../../../../space/kanban/.context/kanban-model.md#chat): a Claude Code chat whose cdd-board mod checks in. Its queue holds the messages sent to it. A message is done once the chat's turn that worked on it has ended.
- [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets): the guidance page's File Explorer and Content Viewer panes, opened beside the chat by a link that names the session, the panes to turn on, the file to open first and the chat that opened it (`panel/apps/guidance_panel/page-link.ts`); the guidance panel, not the link, chooses which files are listed. It never reads the board.
- [practice](../../../../space/guidance_panel/.context/files-app-model.md#practicesessionoutput-spacesessionpracticespractice_session_outputpy): a lens the session works through (Stories, DDD, UX, Clean Engineering, BDD), on or off for the session, with its own colour (`practice_session_output.py`).
- file manager: the session's reader and writer of the files under its roots (`space/session/files/file_manager.py`).
- [file comment](../../../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts): a comment a person writes on lines of a file, kept in the session's folder. It is not sent, then sent, then processed.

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

In every scenario, the [session](../../../../space/kanban/.context/kanban-model.md#session) of [ticket](../../../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow works in *src/checkout*, in its Discovery stage, with Stories on and DDD off. Its *order.py* reads, at lines 12 to 14:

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

## Story: List Session Files

Requested (the person, 2026-11-15), and moved to the guidance panel's three choices beside the formats (FilesShownView, space/session/practices/app/files-shown-view.tsx; GuidanceSelection.files_shown, space/session/practices/.context/practices-model.md line 100): All files lists every file in the session's folders, whatever stages, practices and formats are chosen; Session files, the start, lists the files of the stages, practices and formats chosen; Changes lists those of them changed since the last commit. Every pane follows the choice, the File Explorer listing the files and the Knowledge Graph app drawing their nodes, and it is kept in the session, so a reload keeps it. A press on the choice already made goes back to Session files.

#### Scenario: List all files, then the session's files

*Given* the guidance panel has Discovery chosen, and the session's root holds *.context/stories-story-map.md* of the story map, *specs/checkout.md* of Specification's scenarios, and *notes/plain.txt* and *src/order.py* of no fidelity
*When* the Person presses All files in the guidance panel
*Then* the File Explorer lists *stories-story-map.md*, *checkout.md*, *plain.txt* and *order.py*
*And* lists *checkout.md* though its stage is not chosen
*When* the Person presses Session files
*Then* the File Explorer lists *stories-story-map.md* alone

#### Scenario: List the files again on each press

Found on 2026-11-19 (exploratory testing, pixel-01): the files were listed once as the page opened, so a file renamed on disk kept its old name in the list until the page was loaded again. Acceptance tests: `panel/apps/guidance_panel/shared/files/files-page.spec.ts`; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the File Explorer lists *src/order.py* with All files chosen, and *order.py* was renamed *basket.py* on disk since the page opened
*When* the Person presses Session files, then All files again
*Then* the File Explorer lists *src/basket.py*
*And* lists *src/order.py* no longer as a file to open

#### Scenario: List this session's own files in a folder with no git

Reported (Nov 18 demo, 2026-11-18): in a plain folder This session listed nothing, since with no branch no file is ever changed; and the Files app opened without the sketch just written, since no fidelity declares it. The sketch holds a section for each practice, so it is every fidelity's.

*Given* the guidance page is opened on a project in a plain folder, with no git repository, whose session's root holds its story map *.context/story-map.md*, the session's sketch *.context/{session}-sketch.md*, and *notes/plain.txt* of no fidelity
*When* the Person presses Session files
*Then* the File Explorer lists *story-map.md*, the file the session's story map fidelity declares, and the session's sketch
*And* leaves out *plain.txt*

#### Scenario: List every file whatever formats are chosen

*Given* the guidance panel has Discovery chosen and the code format off
*When* the Person presses All files
*Then* the File Explorer lists every file of the session's folders, its code and pictures too

#### Scenario: Keep a published design canvas

*Given* the File Explorer lists a design canvas published at its link, unchanged, and *cart.py*, unchanged
*When* the Person presses Changes
*Then* the File Explorer lists the design canvas alone, which opens at its link

#### Scenario: List the story map files of another project

*Given* the guidance page is opened on ++another project++, its link naming design-review's stories-story-map
*When* the Person presses Session files
*Then* the File Explorer lists that project's *story-map.drawio* and *story-map.whiteboard* as the story map files on disk, not a file of the CDD checkout, since a diagram is drawn in draw.io and on a whiteboard  
  *And* marks the story map files it does not hold, such as *thin-slice.whiteboard*, as not generated yet

#### Scenario: List this session's files of the plain folder the page's link names

*Given* the guidance page is opened on ++a plain folder++, its link naming plain-work's stories-story-map
*When* the Person presses Session files
*Then* the File Explorer lists *.context/plain-work-sketch.md* and *.context/story-map.md*

#### Scenario: Start on Session files in every pane

*Given* nobody chose which files checkout-flow's panes show, and only Discovery is chosen  
*When* the Person opens the guidance page  
*Then* the guidance panel shows Session files chosen  
  *And* the File Explorer lists the story map, which Discovery writes  
  *But* not src/order.py, which it does not  
  *And* the Knowledge Graph app does not show the class Order

#### Scenario: Show all files in every pane

*Given* only Discovery is chosen, so neither pane shows src/order.py  
*When* the Person presses All files in the guidance panel  
*Then* the File Explorer lists src/order.py and the story map  
  *And* the Knowledge Graph app shows the class Order

#### Scenario: Keep the files chosen after a reload

*Given* the Person chose All files in the guidance panel  
*When* the Person loads the page again  
*Then* the guidance panel shows All files chosen

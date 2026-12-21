---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Open Files In Files Explorer

Map: [story-map.md](../../.context/story-map.md#e-explore-files-and-folders). Acceptance tests: `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.py` for what the session answers, and the `*.story.ui_e2e_spec.py` files beside it in a real browser; `panel/apps/guidance_panel/shared/files/*.spec.ts` for what only the page shows.

Consolidated on 2026-11-14 from the board's Review Files In Viewer scenarios (this file, moved from `story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/review-files-in-viewer/`), the chat bar's View Fidelity Files scenarios (`story_tests/move-work-forward-from-chat-bar/guide-work-through-practices/guide_work_through_practices_story.test.md`), the Story UI's acceptance-test link (`.../integrate_practice_content_editor_apps_in_chat_bar_story.test.md`), and the graph's source view stories (`harness/graph/.context/story-map.md`, Open Node Source, Unfold Calls And Classes In Source, Open Violation In Source). Scenario names kept from those sources are unchanged, so the shared steps still find them.

### Domain terms

- [ticket](../../space/kanban/.context/kanban-model.md#ticket--card): one session on the board.
- [session](../../space/kanban/.context/kanban-model.md#session): the work behind a ticket. It works in its workpath, and its files are named from there. The Files app reaches no file outside the session's roots.
- [chat](../../space/kanban/.context/kanban-model.md#chat): a Claude Code chat whose cdd-board mod checks in. Its queue holds the messages sent to it. A message is done once the chat's turn that worked on it has ended.
- [Files app](../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets): the guidance page's File Explorer and Content Viewer panes, opened beside the chat by a link that names the session, the panes to turn on, the file to open first and the chat that opened it (`panel/apps/guidance_panel/page-link.ts`); the guidance panel, not the link, chooses which files are listed. It never reads the board.
- file manager: the session's reader and writer of the files under its roots (`space/session/files/file_manager.py`).
- [file comment](../../space/guidance_panel/.context/files-app-model.md#filecommentsactions-sharedfilesfile-comments-actionsts): a comment a person writes on lines of a file, kept in the session's folder. It is not sent, then sent, then processed.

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

In every scenario, the [session](../../space/kanban/.context/kanban-model.md#session) of [ticket](../../space/kanban/.context/kanban-model.md#ticket--card) checkout-flow works in *src/checkout*, in its Discovery stage, with Stories on and DDD off. Its *order.py* reads, at lines 12 to 14:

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

## Story: Open Session Folder

#### Scenario: List the session's own folder

*Given* checkout-flow's session folder *.sessions/checkout-flow* holds *session.log* and a handoff
*When* the Person opens the session's folder from *checkout-chat*'s chat bar
*Then* the guidance page opens on checkout-flow's session, its [File Explorer](../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) listing *.sessions/checkout-flow* with *session.log* and the handoff

#### Scenario: Leave out what a change to session.json leaves beside it

Requested 2026-11-22. Observed (`space/session/files/session_files_spec.py`, All files). The list is built by `SessionFiles.in_roots`, which asks the session's record which files a change leaves beside it (`SessionRecord.is_left_beside`).

*Given* a change to checkout-flow's *session.json* left its lock file *session.json.lock* in *.sessions/checkout-flow*
*And* a killed writer left its staged text *session.json.4242.1.tmp* there
*When* the Person opens the session's folder from *checkout-chat*'s chat bar
*Then* the File Explorer lists *session.json* and *session.log*
*But* neither *session.json.lock* nor *session.json.4242.1.tmp* is listed
*And* a person's own file *notes.lock* in the folder is listed

#### Scenario: Leave out what a change to session.json leaves beside it from the folder tree

Requested 2026-11-22. Observed (`space/session/files/file_manager_spec.py`). The folder tree is listed by `file-manager.list`, which asks the same `SessionRecord.is_left_beside`, so the folder's file list and its tree leave out the same files.

*Given* the folder checkout-flow works in holds its session folder *.sessions/checkout-flow*
*And* a change to *session.json* left its lock file *session.json.lock* there
*And* a killed writer left its staged text *session.json.4242.1.tmp* there
*When* the Person opens *.sessions/checkout-flow* in the File Explorer's folder tree
*Then* the tree lists *session.json*
*But* neither *session.json.lock* nor *session.json.4242.1.tmp* is listed
*And* a person's own file *notes.lock* in the folder is listed

## Story: List Files

#### Scenario: Open a folder in the system's file browser

*Given* the Files app shows its files in their folders
*When* the Person right-clicks the *.context* folder and chooses to open it
*Then* the system's file browser opens on *.context*

#### Scenario: Say so when the file explorer does not open

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays.

*Given* the system's file browser does not start
*When* the Person chooses to open *story-map.md* in it
*Then* the chat that opened the Files app is told *story-map.md did not open in the file browser*, with the reason

#### Scenario: List each file once, without reading the board

*Given* the guidance panel has stories-story-map chosen, whose files are *story-map.md* and *story-map.drawio*
*When* the [File Explorer](../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) opens
*Then* it lists *story-map.md* and *story-map.drawio*, each once
*And* opens *story-map.md*, the first file that is not a diagram
*But* it reads nothing from the board

#### Scenario: List a file not generated yet, which cannot be opened

*Given* stories-story-map declares *story-map.md*, which is not on disk yet
*When* the [File Explorer](../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) opens
*Then* it lists *story-map.md* as not generated yet
*And* the Person cannot open it

#### Scenario: List a file whose name holds letters outside ASCII

Found on 2026-11-19 (exploratory testing, pixel-02): git writes such a name in quotes with octal escapes unless asked for NUL-ended entries, so the file was dropped from the list and from the branch's changed files, with no word that a file was left out. Acceptance tests: `harness/git/git_spec.py` for the reading of git's listing; `space/session/files/session_files_heavy_spec.py` and `space/repo/repo_heavy_spec.py` on a real git repository.

*Given* checkout-flow's branch committed *src/ünïcödé_日本.py* in a git project
*When* the [Files app](../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists every file under the session's root
*Then* it lists *src/ünïcödé_日本.py* by the name it has on disk
*And* the files the session's branch changed name it the same way

#### Scenario: Say so when the project folder the link names is not there

Found on 2026-11-19 (exploratory testing, pixel-04): the page said the cdd server was not connected because `python.exe` was not found, which sent the person to repair a Python and a cdd server that were both fine. Acceptance tests: `harness/installation/templates/typescript/cdd-connection.spec.ts` for the guidance page's connection; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the [Files app](../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets)'s link names a project folder that is not there, such as a ticket's worktree removed while its Files tab stayed open
*When* the Files app opens
*Then* it says the files did not list because that project folder is not there, naming the folder
*But* the page holds no word of Python or of the cdd server

#### Scenario: Say so when the session answers no list of files

*Given* the Files app lists *order.py* and *story-map.md* for checkout-flow  
*When* the Person presses This session and the session answers no list of files  
*Then* the page tells the failure on its error icon, saying the session answered no list of files

## Story: Show Files In File Explorer

Requested (the person, 2026-11-15): "add right click to file and folder -> open in explorer (windows) or whatever mac is based on os".

#### Scenario: Show a file in the system's file browser

*Given* the [Files app](../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists *story-map.md*
*When* the Person right-clicks *story-map.md*
*Then* a menu shows where the Person clicked, its one choice named for the system: *Open in Explorer* on Windows, *Reveal in Finder* on a Mac, *Open in file manager* elsewhere
*When* the Person chooses it
*Then* the system's file browser opens with *story-map.md* selected, or on its folder where the browser cannot select a file
*And* the menu closes

#### Scenario: Refuse to show a file outside the session's folders

*Given* a request to the Files server names *C:/Windows/win.ini*, outside every folder the session works in  
*When* it asks to show that file in the system's file browser  
*Then* it is refused, saying *C:/Windows/win.ini* is outside the session's roots  
  *And* no file browser starts

#### Scenario: Refuse to show a file a link leads to outside the session's folders

*Given* the folder *notes*, in the folder the session works in, is a link to a folder outside every folder the session works in, which holds *win.ini*  
  *And* a request to the Files server names *notes/win.ini*  
*When* it asks to show that file in the system's file browser  
*Then* it is refused, saying *notes/win.ini* is outside the session's roots, judged where the link leads  
  *And* no file browser starts

#### Scenario: Refuse to show a path inside a .git folder

*Given* a request to the Files server names *.git/config*, inside the .git folder of the repository the session works in  
*When* it asks to show that file in the system's file browser  
*Then* it is refused, saying *.git/config* is inside a .git folder  
  *And* no file browser starts

## Sub-epic: Filter Files In Files App

---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Open Files In Files App

Map: [story-map.md](../../../.context/story-map.md#e-open-files-in-files-app). Acceptance tests: `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show-only-chosen-stages-and-fidelities.story.shared.py`, replayed by `.story.domain.spec.py` and `.story.server.spec.py` beside it, for what the session answers; `panel/apps/guidance_panel/shared/files/*.spec.ts` for what only the page shows; `review-files-in-files-app.story.ui_e2e_spec.py` beside it runs the examples named ++another project++ in a real browser.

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

## Story: Open Stage Files From Chat Bar

#### Scenario: Open the files beside the chat, never in it

*Given* checkout-flow's Discovery stage holds the fidelities stories-story-map and ddd-bounded-context
*And* checkout-flow is assigned the chat *checkout-chat*
*When* the Person opens the stage's files from *checkout-chat*'s chat bar
*Then* the guidance page's [File Explorer and Content Viewer](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) open beside the chat on checkout-flow's session, naming *checkout-chat*
*And* its link names the session and the two panes and no fidelity, so the guidance panel's chosen stages and [practices](../../../space/guidance_panel/.context/files-app-model.md#practicesessionoutput-spacesessionpracticespractice_session_outputpy) choose which files are listed
*And* the chat bar draws no file, and no diagram is read into the chat
*And* the Person can Toggle Practice In Files App there

## Story: Open Session Folder From Chat Bar

#### Scenario: List the session's own folder

*Given* checkout-flow's session folder *.sessions/checkout-flow* holds *session.log* and a handoff
*When* the Person opens the session's folder from *checkout-chat*'s chat bar
*Then* the guidance page opens on checkout-flow's session, its [File Explorer](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) listing *.sessions/checkout-flow* with *session.log* and the handoff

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

## Story: Open File From Another Page

#### Scenario: Open the file a page sent the chat

*Given* the Story UI editor was opened from *checkout-chat* on checkout-flow's story map
*And* the story *Open Story UI* has its acceptance test at *move-work-forward-from-chat-bar/open_story_ui_story.test.py*
*When* the Person opens the acceptance-test link of *Open Story UI* there
*Then* *checkout-chat* gets an open_file naming *move-work-forward-from-chat-bar/open_story_ui_story.test.py*
*And* the guidance page opens on checkout-flow's session, its [File Explorer and Content Viewer](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) on, with *open_story_ui_story.test.py* open
*But* the Story UI editor opens no file of its own

## Story: List Files The Link Names

#### Scenario: List each file once, without reading the board

*Given* the guidance panel has stories-story-map chosen, whose files are *story-map.md* and *story-map.drawio*
*When* the [File Explorer](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) opens
*Then* it lists *story-map.md* and *story-map.drawio*, each once
*And* opens *story-map.md*, the first file that is not a diagram
*But* it reads nothing from the board

#### Scenario: List a file not generated yet, which cannot be opened

*Given* stories-story-map declares *story-map.md*, which is not on disk yet
*When* the [File Explorer](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) opens
*Then* it lists *story-map.md* as not generated yet
*And* the Person cannot open it

#### Scenario: List a file whose name holds letters outside ASCII

Found on 2026-11-19 (exploratory testing, pixel-02): git writes such a name in quotes with octal escapes unless asked for NUL-ended entries, so the file was dropped from the list and from the branch's changed files, with no word that a file was left out. Acceptance tests: `harness/git/git_spec.py` for the reading of git's listing; `space/session/files/session_files_heavy_spec.py` and `space/repo/repo_heavy_spec.py` on a real git repository.

*Given* checkout-flow's branch committed *src/ünïcödé_日本.py* in a git project
*When* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists every file under the session's root
*Then* it lists *src/ünïcödé_日本.py* by the name it has on disk
*And* the files the session's branch changed name it the same way

#### Scenario: Say so when the project folder the link names is not there

Found on 2026-11-19 (exploratory testing, pixel-04): the page said the cdd server was not connected because `python.exe` was not found, which sent the person to repair a Python and a cdd server that were both fine. Acceptance tests: `harness/installation/templates/typescript/cdd-connection.spec.ts` for the guidance page's connection; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets)'s link names a project folder that is not there, such as a ticket's worktree removed while its Files tab stayed open
*When* the Files app opens
*Then* it says the files did not list because that project folder is not there, naming the folder
*But* the page holds no word of Python or of the cdd server

#### Scenario: Say so when the session answers no list of files

*Given* the Files app lists *order.py* and *story-map.md* for checkout-flow  
*When* the Person presses This session and the session answers no list of files  
*Then* the page tells the failure on its error icon, saying the session answered no list of files

## Story: Open Diagram In Files App

Requested (the person, 2026-11-15): the app's browser pane opens no tab of its own from a page, so a diagram opened in a new tab took the Files app's place there. It opens beside the file list instead.

#### Scenario: Open a diagram beside the file list

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists *story-map.drawio*
*When* the Person opens *story-map.drawio*
*Then* the draw.io editor shows *story-map.drawio* in the Files app's file view
*And* the file list still shows beside it
*And* a ↗ link beside it opens *story-map.drawio* in the draw.io editor in a tab of its own, where the browser opens one
*And* nothing is sent to the chat

#### Scenario: Say so when the draw.io viewer does not start

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays: when a call fails, the page shows the person what failed instead of an empty view.

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists *story-map.drawio*
*But* the draw.io viewer does not start
*When* the Person opens *story-map.drawio*
*Then* the file view says *story-map.drawio did not open in the draw.io viewer*, with the reason
*And* the chat that opened the Files app is told the same

#### Scenario: Open another project's diagram from the project the Files app is opened on

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) is opened on ++another project++ and lists design-review's *story-map.drawio*  
  *And* the draw.io viewer is already running from a folder of its own, which holds no *story-map.drawio*
*When* the Person opens *story-map.drawio*
*Then* the draw.io editor shows the cell *Place Order*, from the project the Files app is opened on  
  *And* its page is named *Checkout Story Map*, not a blank *Page-1*

#### Scenario: Refuse a diagram's link to a file outside the session's folders

*Given* *story-map.drawio* holds a link to *../../Windows/win.ini*, a file outside every folder the session works in  
*When* the Person presses that link in the draw.io editor  
*Then* the tab says the link names a file outside the session's roots  
  *And* the Files app does not open, so nothing of that file is shown

#### Scenario: Refuse a diagram's link into a .git folder

*Given* *story-map.drawio* holds a link to *.git/config*, inside the .git folder of the repository the session works in  
*When* the Person presses that link in the draw.io editor  
*Then* the tab says the link names a file inside a .git folder  
  *And* the Files app does not open, so nothing of that file is shown

#### Scenario: Refuse a diagram's link through a folder link that leads outside the session's folders

*Given* the folder *notes*, in the folder the session works in, is a link to a folder outside every folder the session works in, which holds *win.ini*  
  *And* *story-map.drawio* holds a link to *notes/win.ini*  
*When* the Person presses that link in the draw.io editor  
*Then* the tab says the link names a file outside the session's roots, judged where the folder link leads  
  *And* the Files app does not open, so nothing of that file is shown

#### Scenario: Refuse to open a diagram outside the session's folders in the draw.io editor

*Given* a request to the Files server asks for the draw.io editor on *C:/Users/Public/plan.drawio*, outside every folder the session works in  
*When* the Files server answers it  
*Then* it is refused, saying *C:/Users/Public/plan.drawio* is outside the session's roots  
  *And* the draw.io viewer is not started

#### Scenario Outline: Refuse a diagram the draw.io viewer is asked for outside a session's folders or inside .git

*Given* the draw.io viewer serves the project the session works in  
*When* a request asks it to <request> *<diagram>*  
*Then* it is refused, saying *<diagram>* <refusal>  
  *And* the diagram is neither read nor written

##### Examples

| request | diagram | refusal |
| --- | --- | --- |
| open | C:/Users/Public/plan.drawio | is in no folder a session works in |
| save | C:/Users/Public/plan.drawio | is in no folder a session works in |
| open | .git/plan.drawio | is inside a .git folder |
| save | .git/plan.drawio | is inside a .git folder |

#### Scenario: Open a diagram of a session that works in a sub-folder

*Given* the session works in the sub-folder *src* of the project the Files app is opened on, and the Files app lists *src/.context/story-map.drawio*  
*When* the Person opens *src/.context/story-map.drawio*  
*Then* the draw.io editor shows *src/.context/story-map.drawio* from the project's top, the file the session checked, not a *src/src/.context/story-map.drawio* that is not there  
  *And* the session is asked for *src/.context/story-map.drawio* through the project the Files app is opened on, never through *src* as if it were a project of its own

#### Scenario: Open a diagram from a Files page opened without its project

*Given* the Files app is opened with no project in its address, so it shows the project its Files server started in, and lists *.context/story-map.drawio*  
*When* the Person opens *.context/story-map.drawio*  
*Then* the draw.io editor is asked for *.context/story-map.drawio* by its whole path in the project the Files server started in, so a viewer already running from a folder of its own still opens that file

## Story: Open File In File Browser

Requested (the person, 2026-11-15): "add right click to file and folder -> open in explorer (windows) or whatever mac is based on os".

#### Scenario: Show a file in the system's file browser

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists *story-map.md*
*When* the Person right-clicks *story-map.md*
*Then* a menu shows where the Person clicked, its one choice named for the system: *Open in Explorer* on Windows, *Reveal in Finder* on a Mac, *Open in file manager* elsewhere
*When* the Person chooses it
*Then* the system's file browser opens with *story-map.md* selected, or on its folder where the browser cannot select a file
*And* the menu closes

#### Scenario: Open a folder in the system's file browser

*Given* the Files app shows its files in their folders
*When* the Person right-clicks the *.context* folder and chooses to open it
*Then* the system's file browser opens on *.context*

#### Scenario: Say so when the file browser does not open

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays.

*Given* the system's file browser does not start
*When* the Person chooses to open *story-map.md* in it
*Then* the chat that opened the Files app is told *story-map.md did not open in the file browser*, with the reason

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

## Story: Switch File Bar Between Folders And List

Requested (the person, 2026-11-14): "expand collapse file bar with buttons to swap a folder view and file list". Only the page shows it: the session answers the same files either way.

#### Scenario: Collapse the file bar to give the open file the page

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filebar-sharedfilesfile-barts) lists *story-map.md* and *src/checkout/order.py*, with *order.py* open
*When* the Person collapses the file bar
*Then* the file bar shows only its buttons, and *order.py* takes the page's width
*When* the Person expands the file bar
*Then* the file bar lists *story-map.md* and *order.py* again

#### Scenario: Show the files in their folders, the open file's folder open

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filebar-sharedfilesfile-barts) lists *.context/story-map.md*, *src/checkout/order.py* and *src/checkout/cart.py*, with *order.py* open
*When* the Person shows the file bar as folders
*Then* the file bar shows the folders *.context* and *src/checkout*
*And* *src/checkout* is open, showing *cart.py* and *order.py*
*And* *.context* is open too, as every folder starts open
*When* the Person shows the file bar as a list
*Then* the file bar lists *story-map.md*, *order.py* and *cart.py* again, in the order the link names them

#### Scenario: Close and open a folder

Requested (the person, 2026-11-15): "keep folder the default view and not reset it every time we change a filter".

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filebar-sharedfilesfile-barts) shows its files as folders, its default, *.context* open
*When* the Person closes *.context*
*Then* *.context* shows no file
*When* a filter changes the files listed
*Then* *.context* stays closed
*When* the Person opens *.context*
*Then* *.context* shows *story-map.md*

## Sub-epic: Filter Files In Files App

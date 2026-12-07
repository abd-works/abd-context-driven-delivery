---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Open Files In Files App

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

## Story: Open Stage Files From Chat Bar <!-- id:st-0yjth4 -->

#### Scenario: Open the files beside the chat, never in it <!-- id:sc-exu7hw -->

*Given* checkout-flow's Discovery stage holds the fidelities stories-story-map and ddd-bounded-context <!-- id:st-ivm54e -->
*And* checkout-flow is assigned the chat *checkout-chat* <!-- id:st-t7lm55 -->
*When* the Person opens the stage's files from *checkout-chat*'s chat bar <!-- id:st-9nvbcd -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) opens beside the chat, naming checkout-flow and *checkout-chat* <!-- id:st-tb62oj -->
*And* its link names both fidelities, stories-story-map and ddd-bounded-context, the [practice](../../../harness/files_app/.context/files-app-model.md#session-practicesessionoutput-python-spacesession) turned off among them <!-- id:st-ti1z1h -->
*And* the chat bar draws no file, and no diagram is read into the chat <!-- id:st-oyjffm -->
*And* the Person can Toggle Practice In Files App there <!-- id:st-jdivf2 -->

## Story: Open Session Folder From Chat Bar <!-- id:st-8hrqss -->

#### Scenario: List the session's own folder <!-- id:sc-2dx0za -->

*Given* checkout-flow's session folder *.sessions/checkout-flow* holds *session.log* and a handoff <!-- id:st-q4j9kg -->
*When* the Person opens the session's folder from *checkout-chat*'s chat bar <!-- id:st-hh0yri -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) opens on *.sessions/checkout-flow*, listing *session.log* and the handoff <!-- id:st-tj493o -->

#### Scenario: Leave out what a change to session.json leaves beside it <!-- id:sc-q6b4hn -->

Requested 2026-11-22. Observed (`space/session/files/session_files_spec.py`). The list is built by `SessionFiles.in_folder`, which asks the session's record which files a change leaves beside it (`SessionRecord.is_left_beside`).

*Given* a change to checkout-flow's *session.json* left its lock file *session.json.lock* in *.sessions/checkout-flow* <!-- id:st-ra31pb -->
*And* a killed writer left its staged text *session.json.4242.1.tmp* there <!-- id:st-pleyt5 -->
*When* the Person opens the session's folder from *checkout-chat*'s chat bar <!-- id:st-7z55gt -->
*Then* the Files app lists *session.json* and *session.log* <!-- id:st-g7p4nt -->
*But* neither *session.json.lock* nor *session.json.4242.1.tmp* is listed <!-- id:st-p2ol4n -->
*And* a person's own file *notes.lock* in the folder is listed <!-- id:st-x1o3uh -->

#### Scenario: Leave out what a change to session.json leaves beside it from the folder tree <!-- id:sc-sfh4s5 -->

Requested 2026-11-22. Observed (`space/session/files/file_manager_spec.py`). The folder tree is listed by `file-manager.list`, which asks the same `SessionRecord.is_left_beside`, so the folder's file list and its tree leave out the same files.

*Given* checkout-flow's practice root holds its session folder *.sessions/checkout-flow* <!-- id:st-52xueq -->
*And* a change to *session.json* left its lock file *session.json.lock* there <!-- id:st-mmsdcg -->
*And* a killed writer left its staged text *session.json.4242.1.tmp* there <!-- id:st-pygdh3 -->
*When* the Person opens *.sessions/checkout-flow* in the Files app's folder tree <!-- id:st-7rcdqw -->
*Then* the tree lists *session.json* <!-- id:st-iw82b4 -->
*But* neither *session.json.lock* nor *session.json.4242.1.tmp* is listed <!-- id:st-br9km1 -->
*And* a person's own file *notes.lock* in the folder is listed <!-- id:st-508fbv -->

## Story: Open File From Another Page <!-- id:st-nts6bd -->

#### Scenario: Open the file a page sent the chat <!-- id:sc-jxh71o -->

*Given* the Story UI editor was opened from *checkout-chat* on checkout-flow's story map <!-- id:st-os88ry -->
*And* the story *Open Story UI* has its acceptance test at *move-work-forward-from-chat-bar/open_story_ui_story.test.py* <!-- id:st-trgoi6 -->
*When* the Person opens the acceptance-test link of *Open Story UI* there <!-- id:st-foqm0n -->
*Then* *checkout-chat* gets an open_file naming *move-work-forward-from-chat-bar/open_story_ui_story.test.py* <!-- id:st-skj2z5 -->
*And* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) opens on checkout-flow's session folder with *open_story_ui_story.test.py* open <!-- id:st-uahikv -->
*But* the Story UI editor opens no file of its own <!-- id:st-kmekks -->

## Story: List Files The Link Names <!-- id:st-jsytes -->

#### Scenario: List each file once, without reading the board <!-- id:sc-2yojvt -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets)'s link names stories-story-map, whose files are *story-map.md* and *story-map.drawio* <!-- id:st-zg6amf -->
*When* the Files app opens <!-- id:st-e4rfvv -->
*Then* it lists *story-map.md* and *story-map.drawio*, each once <!-- id:st-gdbejn -->
*And* opens *story-map.md*, the first file that is not a diagram <!-- id:st-8hja4h -->
*But* it reads nothing from the board <!-- id:st-ysoeix -->

#### Scenario: List a file not generated yet, which cannot be opened <!-- id:sc-x9anh1 -->

*Given* stories-story-map declares *story-map.md*, which is not on disk yet <!-- id:st-lbou66 -->
*When* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) opens <!-- id:st-o4sy1l -->
*Then* it lists *story-map.md* as not generated yet <!-- id:st-bxnrrq -->
*And* the Person cannot open it <!-- id:st-t9jz8v -->

#### Scenario: List a file whose name holds letters outside ASCII <!-- id:sc-s8bc2t -->

Found on 2026-11-19 (exploratory testing, pixel-02): git writes such a name in quotes with octal escapes unless asked for NUL-ended entries, so the file was dropped from the list and from the branch's changed files, with no word that a file was left out. Acceptance tests: `harness/git/git_spec.py` for the reading of git's listing; `space/session/files/session_files_heavy_spec.py` and `space/repo/repo_heavy_spec.py` on a real git repository.

*Given* checkout-flow's branch committed *src/ünïcödé_日本.py* in a git project <!-- id:st-spiq7l -->
*When* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) lists every file under the session's root <!-- id:st-ajq3xr -->
*Then* it lists *src/ünïcödé_日本.py* by the name it has on disk <!-- id:st-8miwfj -->
*And* the files the session's branch changed name it the same way <!-- id:st-hfdmvh -->

#### Scenario: Say so when the project folder the link names is not there <!-- id:sc-ei82tr -->

Found on 2026-11-19 (exploratory testing, pixel-04): the page said the cdd server was not connected because `python.exe` was not found, which sent the person to repair a Python and a cdd server that were both fine. Acceptance tests: `harness/files_app/app/files-server.spec.ts` for the Files server and `harness/files_app/app/files/cdd-connection.spec.ts` for every other page's connection; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets)'s link names a project folder that is not there, such as a ticket's worktree removed while its Files tab stayed open <!-- id:st-wr0sfi -->
*When* the Files app opens <!-- id:st-2zcj2t -->
*Then* it says the files did not list because that project folder is not there, naming the folder <!-- id:st-nvdy30 -->
*But* the page holds no word of Python or of the cdd server <!-- id:st-elgtbz -->

## Story: Open Diagram In Files App <!-- id:st-2nzfti -->

Requested (the person, 2026-11-15): the app's browser pane opens no tab of its own from a page, so a diagram opened in a new tab took the Files app's place there. It opens beside the file list instead.

#### Scenario: Open a diagram beside the file list <!-- id:sc-7vm7ia -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) lists *story-map.drawio* <!-- id:st-sly1we -->
*When* the Person opens *story-map.drawio* <!-- id:st-mhv2uk -->
*Then* the draw.io editor shows *story-map.drawio* in the Files app's file view <!-- id:st-uczv2n -->
*And* the file list still shows beside it <!-- id:st-cs3qur -->
*And* a ↗ link beside it opens *story-map.drawio* in the draw.io editor in a tab of its own, where the browser opens one <!-- id:st-xt8mwo -->
*And* nothing is sent to the chat <!-- id:st-ebkpzk -->

##### Example: another project

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) is opened on ++another project++ and lists design-review's *story-map.drawio* <!-- id:st-fjvrki -->
*And* the draw.io viewer is already running from a folder of its own, which holds no *story-map.drawio* <!-- id:st-xcraau -->
*When* the Person opens *story-map.drawio* <!-- id:st-fq2gyy -->
*Then* the draw.io editor shows the cell *Place Order*, from the project the Files app is opened on <!-- id:st-tbcqtr -->
*And* its page is named *Checkout Story Map*, not a blank *Page-1* <!-- id:st-clnm75 -->

#### Scenario: Say so when the draw.io viewer does not start <!-- id:sc-qhwnql -->

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays: when a call fails, the page shows the person what failed instead of an empty view.

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) lists *story-map.drawio* <!-- id:st-wuv9oa -->
*But* the draw.io viewer does not start <!-- id:st-3zb8h5 -->
*When* the Person opens *story-map.drawio* <!-- id:st-y6ub5r -->
*Then* the file view says *story-map.drawio did not open in the draw.io viewer*, with the reason <!-- id:st-nnj7yi -->
*And* the chat that opened the Files app is told the same <!-- id:st-4usabz -->

## Story: Open File In File Browser <!-- id:st-h850y9 -->

Requested (the person, 2026-11-15): "add right click to file and folder -> open in explorer (windows) or whatever mac is based on os".

#### Scenario: Show a file in the system's file browser <!-- id:sc-syykue -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) lists *story-map.md* <!-- id:st-uzgq55 -->
*When* the Person right-clicks *story-map.md* <!-- id:st-3jqrfc -->
*Then* a menu shows where the Person clicked, its one choice named for the system: *Open in Explorer* on Windows, *Reveal in Finder* on a Mac, *Open in file manager* elsewhere <!-- id:st-hw8zrp -->
*When* the Person chooses it <!-- id:st-uahp56 -->
*Then* the system's file browser opens with *story-map.md* selected, or on its folder where the browser cannot select a file <!-- id:st-dw2bmy -->
*And* the menu closes <!-- id:st-hc2udi -->

#### Scenario: Open a folder in the system's file browser <!-- id:sc-b9lx2m -->

*Given* the Files app shows its files in their folders <!-- id:st-lsdyhx -->
*When* the Person right-clicks the *.context* folder and chooses to open it <!-- id:st-0a5d8u -->
*Then* the system's file browser opens on *.context* <!-- id:st-o0f0jb -->

#### Scenario: Say so when the file browser does not open <!-- id:sc-tchnqz -->

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays.

*Given* the system's file browser does not start <!-- id:st-nn1ejy -->
*When* the Person chooses to open *story-map.md* in it <!-- id:st-tye50z -->
*Then* the chat that opened the Files app is told *story-map.md did not open in the file browser*, with the reason <!-- id:st-i4d9iu -->

## Story: Switch File Bar Between Folders And List <!-- id:st-agdq2m -->

Requested (the person, 2026-11-14): "expand collapse file bar with buttons to swap a folder view and file list". Only the page shows it: the session answers the same files either way.

#### Scenario: Collapse the file bar to give the open file the page <!-- id:sc-s71b4g -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filebar-filesfile-barts) lists *story-map.md* and *src/checkout/order.py*, with *order.py* open <!-- id:st-r1ewia -->
*When* the Person collapses the file bar <!-- id:st-1nd3pa -->
*Then* the file bar shows only its buttons, and *order.py* takes the page's width <!-- id:st-xwolqu -->
*When* the Person expands the file bar <!-- id:st-vffu9r -->
*Then* the file bar lists *story-map.md* and *order.py* again <!-- id:st-yb5wvb -->

#### Scenario: Show the files in their folders, the open file's folder open <!-- id:sc-rkxw6v -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filebar-filesfile-barts) lists *.context/story-map.md*, *src/checkout/order.py* and *src/checkout/cart.py*, with *order.py* open <!-- id:st-n33hvr -->
*When* the Person shows the file bar as folders <!-- id:st-oujgww -->
*Then* the file bar shows the folders *.context* and *src/checkout* <!-- id:st-ycy3zf -->
*And* *src/checkout* is open, showing *cart.py* and *order.py* <!-- id:st-q9guvo -->
*And* *.context* is open too, as every folder starts open <!-- id:st-1vjmil -->
*When* the Person shows the file bar as a list <!-- id:st-fcn4hy -->
*Then* the file bar lists *story-map.md*, *order.py* and *cart.py* again, in the order the link names them <!-- id:st-lt2j2c -->

#### Scenario: Close and open a folder <!-- id:sc-gn569q -->

Requested (the person, 2026-11-15): "keep folder the default view and not reset it every time we change a filter".

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filebar-filesfile-barts) shows its files as folders, its default, *.context* open <!-- id:st-t1w3a6 -->
*When* the Person closes *.context* <!-- id:st-ok45mt -->
*Then* *.context* shows no file <!-- id:st-ue0grw -->
*When* a filter changes the files listed <!-- id:st-ksw15e -->
*Then* *.context* stays closed <!-- id:st-9gfvq8 -->
*When* the Person opens *.context* <!-- id:st-5ubtuk -->
*Then* *.context* shows *story-map.md* <!-- id:st-eg87j4 -->

## Sub-epic: Filter Files In Files App

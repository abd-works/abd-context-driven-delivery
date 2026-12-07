---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Review Files In Files App <!-- id:ep-0dw0vn -->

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

## Story: Resize File Bar <!-- id:st-af425p -->

Requested (the person, 2026-11-15): "can allow drag resize for folder pane in file viewer". Only the page shows it, so it has no step in the Python story tiers.

#### Scenario: Drag the file bar wider <!-- id:sc-9ckbpw -->

*Given* the Files app shows its file bar at its usual width, 288 pixels <!-- id:st-9740jp -->
*When* the Person drags the line between the file bar and the open file to 420 pixels <!-- id:st-dg5tn3 -->
*Then* the file bar is 420 pixels wide <!-- id:st-osbew8 -->
*And* the next Files page this browser opens shows it 420 pixels wide <!-- id:st-32gr8i -->

#### Scenario: Stop at the narrowest and widest widths <!-- id:sc-us849t -->

*Given* the Files app shows its file bar <!-- id:st-03duv0 -->
*When* the Person drags the line to 20 pixels, then to 5000 <!-- id:st-l1otbo -->
*Then* the file bar stops at 160 pixels, then at 900 <!-- id:st-81c448 -->

## Story: List This Session Or All Session Files <!-- id:st-aam89r -->

Requested (the person, 2026-11-15): two buttons. All session files lists every file under the session's root; This session lists the files the session's branch changed against main. The stages, practices and formats selected narrow both: a file shows in a format selected, and when it belongs to a fidelity of a stage and practice selected, or to no fidelity at all. So a person can list, for example, every drawio file, or only this session's markdown and code. The session answers each file with its format and the fidelities it belongs to; the page filters.

#### Scenario: List all session files, then this session's <!-- id:sc-8785y0 -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filebar-filesfile-barts) has Discovery selected, and the session's root holds *.context/stories-story-map.md* of the story map, *specs/checkout.md* of Specification's scenarios, and *notes/plain.txt* and *src/order.py* of no fidelity, the branch having changed only *order.py* <!-- id:st-qbwgw0 -->
*When* the Person lists All session files <!-- id:st-xtnfrq -->
*Then* the file bar lists *stories-story-map.md*, *plain.txt* and *order.py* <!-- id:st-415rta -->
*And* leaves out *checkout.md*, whose stage is not selected <!-- id:st-3qxy8g -->
*When* the Person lists This session <!-- id:st-rwr3d1 -->
*Then* the file bar lists *order.py* alone <!-- id:st-kp2gkn -->

#### Scenario: List the files again on each press <!-- id:sc-4zwr7r -->

Found on 2026-11-19 (exploratory testing, pixel-01): the files were listed once as the page opened, so a file renamed on disk kept its old name in the list until the page was loaded again. Acceptance tests: `harness/files_app/app/files/files-page.spec.ts`; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the file bar lists *src/order.py*, and *order.py* was renamed *basket.py* on disk since the page opened <!-- id:st-gfizsx -->
*When* the Person lists All session files again <!-- id:st-o4ml0v -->
*Then* the file bar lists *src/basket.py* <!-- id:st-a2glv4 -->
*And* lists *src/order.py* no longer as a file to open <!-- id:st-pyzmtc -->

##### Example: another project

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) is opened on ++another project++, its link naming design-review's stories-story-map <!-- id:st-9iq04s -->
*When* the Person lists All session files <!-- id:st-3unpjs -->
*Then* the file bar lists that project's *story-map.drawio* and *story-map.whiteboard* as the story map files on disk, not a file of the CDD checkout, since a diagram is drawn in draw.io and on a whiteboard <!-- id:st-snqh21 -->
*And* marks the story map files it does not hold, such as *thin-slice.whiteboard*, as not generated yet <!-- id:st-lusg7k -->

#### Scenario: List this session's own files in a folder with no git <!-- id:sc-53hrrm -->

Reported (Nov 18 demo, 2026-11-18): in a plain folder This session listed nothing, since with no branch no file is ever changed; and the Files app opened without the sketch just written, since no fidelity declares it. The sketch holds a section for each practice, so it is every fidelity's.

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filebar-filesfile-barts) is opened on a project in a plain folder, with no git repository, whose session's root holds its story map *.context/story-map.md*, the session's sketch *.context/{session}-sketch.md*, and *notes/plain.txt* of no fidelity <!-- id:st-t6ryne -->
*When* the Person lists This session <!-- id:st-iy3fq7 -->
*Then* the file bar lists *story-map.md*, the file the session's story map fidelity declares, and the session's sketch <!-- id:st-a0rt26 -->
*And* leaves out *plain.txt* <!-- id:st-0jhvhb -->

##### Example: a plain folder

*Given* the Files app is opened on ++a plain folder++, its link naming plain-work's stories-story-map <!-- id:st-5baypo -->
*When* the Person lists This session <!-- id:st-cpaadg -->
*Then* the file bar lists *.context/plain-work-sketch.md* and *.context/story-map.md* <!-- id:st-qz0txh -->

#### Scenario: List all session files in the formats selected <!-- id:sc-pa37a5 -->

*Given* the Files app has Discovery and the markdown format selected <!-- id:st-q4cnqf -->
*When* the Person lists All session files <!-- id:st-uy6eb0 -->
*Then* the file bar lists only the Discovery markdown files <!-- id:st-l9sv9e -->

#### Scenario: Keep a published design canvas <!-- id:sc-9fb9ol -->

*Given* the Files app lists a design canvas published at its link, unchanged, and *cart.py*, unchanged <!-- id:st-qq3hx6 -->
*When* the Person lists This session <!-- id:st-pp65kw -->
*Then* the file bar lists the design canvas alone, which opens at its link <!-- id:st-mff88c -->

## Story: Toggle Practice In Files App <!-- id:st-zhhv0i -->

#### Scenario: Show each practice as a toggle in its colour <!-- id:sc-yhn7cm -->

*Given* checkout-flow works on Stories and has DDD turned off <!-- id:st-m0bx8r -->
*When* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) opens <!-- id:st-asvo1n -->
*Then* the top of the page shows a Stories toggle filled in Stories' colour, *#6BCB77* <!-- id:st-718oeg -->
*And* a DDD toggle drawn as an outline in DDD's colour, *#6C5CE7* <!-- id:st-1tkabn -->

#### Scenario: List only the files of the practices turned on <!-- id:sc-835aj5 -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets)'s link names stories-story-map and ddd-bounded-context <!-- id:st-p90sdv -->
*But* checkout-flow has DDD turned off <!-- id:st-sqthfp -->
*When* the Files app opens <!-- id:st-5ci8az -->
*Then* it lists *story-map.md* <!-- id:st-hsialr -->
*But* not *bounded-context-map.md* <!-- id:st-gy9xhj -->

#### Scenario: Turn a practice on to show its files <!-- id:sc-slzbdm -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows the DDD toggle as an outline <!-- id:st-4kstfq -->
*When* the Person turns DDD on <!-- id:st-unl83y -->
*Then* checkout-flow's session works on DDD, saved in its session.json <!-- id:st-2fncel -->
*And* the DDD toggle fills in DDD's colour <!-- id:st-glbxcu -->
*And* the Files app lists *bounded-context-map.md* beside *story-map.md* <!-- id:st-fd78b2 -->
*And* the Files app can Keep Chat Bar Practices In Sync <!-- id:st-sjtfgh -->

#### Scenario: Turn a practice off to hide its files <!-- id:sc-j2d5kv -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows the Stories toggle filled <!-- id:st-ptd0vi -->
*When* the Person turns Stories off <!-- id:st-zuxofx -->
*Then* checkout-flow's session no longer works on Stories <!-- id:st-gpqygl -->
*And* the Stories toggle shows as an outline <!-- id:st-hi84iz -->
*And* the Files app no longer lists *story-map.md* <!-- id:st-jdm0zm -->

#### Scenario: Turn a practice off before any stage is selected <!-- id:sc-ll3zgv -->

Round 3 of exploratory testing (r3-lens-05): with no stage selected yet the page listed every fidelity its link names, whatever practices were on, so a practice turned off kept its files in the list and its tree in the graph view. The page: `harness/files_app/app/files/files-page.spec.ts`.

*Given* the Files app's link names stories-story-map and ddd-bounded-context, and no stage was selected for checkout-flow yet <!-- id:st-lc8o08 -->
*When* the Person turns DDD off <!-- id:st-okc10q -->
*Then* the Files app lists *story-map.md* <!-- id:st-ilp7l6 -->
  *But* no longer *bounded-context-map.md* <!-- id:st-nwapup -->

## Story: Keep Chat Bar Practices In Sync <!-- id:st-tm21rz -->

#### Scenario: Show a practice turned on in the Files app on the chat bar <!-- id:sc-c1x3dq -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) was opened from *checkout-chat*, which has checked in <!-- id:st-ib15wz -->
*When* the Person turns DDD on in the Files app <!-- id:st-0ns026 -->
*Then* *checkout-chat*'s chat bar, waiting on [session.guidance_selection_after](../../../space/session/session.py), shows ddd-bounded-context's dot <!-- id:st-dxq3sp -->
*And* no refresh message is sent to *checkout-chat* <!-- id:st-6406sn -->

#### Scenario: Show a practice turned off on the chat bar in the Files app <!-- id:sc-s6x0yo -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows the DDD toggle filled <!-- id:st-393fy7 -->
*When* the Person turns DDD off on the chat bar <!-- id:st-y1wndr -->
*Then* within a second, with no press in the Files app, the DDD toggle shows as an outline <!-- id:st-fxmf2c -->
*And* the Files app no longer lists *bounded-context-map.md* <!-- id:st-zhovm8 -->

---

## Sub-epic: View Files In Source View

## Story: View File In Source View <!-- id:st-8smllw -->

#### Scenario: Show a code file in the viewer with its lines numbered <!-- id:sc-rusx64 -->

*Given* checkout-flow's session holds *order.py* <!-- id:st-9z97ui -->
*When* the Person views *order.py* <!-- id:st-cxoqfq -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows *order.py* in the source view as Python, with line 12 reading *def place(self, cart: Cart) -> Order:* <!-- id:st-vw5qxk -->
*And* the source view is read-only <!-- id:st-cfxu51 -->
*And* the Person can Add Comment To File Selection from there <!-- id:st-jm9ufp -->

##### Example: another project

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) is opened on ++another project++, whose checkout-flow session holds *space/kanban/ticket.py*, as the CDD checkout also does <!-- id:st-8iom63 -->
*When* the Person views *ticket.py* <!-- id:st-udq0fm -->
*Then* the source view shows that project's *ticket.py*, its first line reading *class Ticket:*, not the CDD checkout's <!-- id:st-r35phg -->

#### Scenario: Show the source before its folds

Found by Ryder (ryder-06): the folds come from the session's graph, which a session with no saved graph reads first, minutes on a large repository, and the viewer showed nothing until they came. The source needs no graph.

*Given* checkout-flow's session has no saved graph
*When* the Person views *board.py*
*Then* the source view shows *board.py* within 3 seconds, its source asked for before its folds
*And* it says it is reading the folds of *board.py* from the session's graph until they arrive, then folds the file

#### Scenario: Switch a rendered file to its source and back <!-- id:sc-tqngs3 -->

*Given* the Files app shows *README.md* rendered <!-- id:st-idgkmp -->
*When* the Person presses Source <!-- id:st-cz0fqx -->
*Then* the source view shows *README.md*'s text, its first line reading *# Checkout*, with Wrap lines beside the toggle <!-- id:st-tjqjli -->
*When* the Person presses Rendered <!-- id:st-1gb26h -->
*Then* the Files app shows *Checkout* as a heading again <!-- id:st-x9tgq8 -->

#### Scenario: Open a rendered file as source at the lines asked for <!-- id:sc-wq2avn -->

The lines of a node selected in the graph view, its comments and its broken rules are marked on the source view's lines, which a rendered page has none of.

*Given* the Person selects, in the graph view, a story of *.context/story-map.md* <!-- id:st-iem9d9 -->
*When* the Files app opens *story-map.md* at that story's lines <!-- id:st-oa84e0 -->
*Then* it opens in the source view with those lines shown, and Rendered a press away <!-- id:st-esmb4c -->

#### Scenario: Show only the source view for a file with no rendered form <!-- id:sc-7op7ow -->

*Given* checkout-flow's session holds *order.py* <!-- id:st-arb2bq -->
*When* the Person views *order.py* <!-- id:st-mha98v -->
*Then* the Files app shows it in the source view, with no Rendered or Source toggle <!-- id:st-f54ar5 -->

#### Scenario: A file from an older server lane opens without callouts <!-- id:sc-91v75k -->

Found on 2026-11-16 (debug report `debug-20261116T225500.md`): a page reaching a cdd server lane older than the page (the pinned stable lane, whose `session.file` answers no callouts) stopped with "Cannot read properties of undefined (reading 'map')".

*Given* checkout-flow's session holds *order.py*, and the cdd server the page reaches answers *order.py* with its text but without callouts, steps or violations <!-- id:st-gqejnf -->
*When* the Person views *order.py* <!-- id:st-wv59ed -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows *order.py* in the source view, with no callout and no broken rule <!-- id:st-9joxzb -->
*And* a server answer that is no file at all, such as the text of a call it cannot run, is shown and told as *order.py* not opening, and the page keeps working <!-- id:st-lsy3ih -->

#### Scenario: Say so when a listed file is gone <!-- id:sc-n1j48r -->

Found on 2026-11-19 (exploratory testing, pixel-01): a file deleted or moved on disk after the page listed it opened as one empty line in a live editor, exactly as an empty file opens, so the next save would bring it back empty. Acceptance tests: `space/session/session_graph_spec.py` and `space/session/files/file_manager_spec.py` for what the session answers; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the file bar lists *src/order.py*, and *order.py* was deleted on disk since the page listed it <!-- id:st-vck4xe -->
*When* the Person views *order.py* <!-- id:st-f94m1z -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) says *src/order.py* did not open because nothing is at that path, naming the path and the project it was read from <!-- id:st-4kg0bq -->
*And* shows no editor for it, so nothing can be saved over it <!-- id:st-3sdsoy -->

#### Scenario: Refuse a file longer than the viewer shows <!-- id:sc-0t599x -->

Found on 2026-11-19 (exploratory testing, pixel-03): the source view is as tall as its file and draws every line, so a file of 90,000 lines left the page answering after twelve seconds and one of 360,000 crashed its tab, with every open file and comment not yet sent. The viewer shows at most 30,000 lines (`VIEWER_SHOWS_LINES` in `space/session/files/session_file.py`). Acceptance tests: `space/session/session_graph_spec.py`; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the file bar lists *src/big.py*, which has 90,000 lines <!-- id:st-zq734i -->
*When* the Person views *big.py* <!-- id:st-xzif69 -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) says *src/big.py* did not open, naming its lines and the most the viewer shows <!-- id:st-6kgio4 -->
*And* the next file the Person views opens as before <!-- id:st-mw9nwu -->

## Story: Render File As A Page <!-- id:st-zygydm -->

#### Scenario: Render a markdown file as the page it describes <!-- id:sc-xz3j7k -->

Requested 2026-11-19: scenarios, story maps and domain models are read as pages, and their text is a press away. Markdown is rendered with the `marked` and `DOMPurify` the page already loads with Monaco, so nothing the file holds runs a script. Only the page draws it: `harness/files_app/app/files/file-rendering.spec.ts`.

*Given* checkout-flow's session holds *README.md*, which starts *# Checkout* <!-- id:st-57curn -->
*When* the Person views *README.md* <!-- id:st-9l7zch -->
*Then* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows *Checkout* rendered as a heading, not as *# Checkout* <!-- id:st-i4nzm6 -->
*And* its Rendered toggle is pressed and its Source toggle is not <!-- id:st-v68nn8 -->
*And* a link to a file that is not there keeps the Files app where it is, *README.md* the one open file <!-- id:st-qudk9i -->

#### Scenario: Render each format the page can draw <!-- id:sc-9vjzkg -->

*Given* checkout-flow's session holds <file>, reading <text> <!-- id:st-62v090 -->
*When* the Person views <file> <!-- id:st-yc1xvb -->
*Then* the Files app shows <rendered>, with Source a press away <!-- id:st-q5zd31 -->

| file | text | rendered |
| --- | --- | --- |
| *notes/page.html* | `<h1>Checkout</h1><script>parent.hacked = 1</script>` | the page in a frame apart from the Files app, *Checkout* as its heading, its script reaching nothing outside the frame |
| *design/cart.svg* | `<svg xmlns="http://www.w3.org/2000/svg"><circle r="4"/><script>alert(1)</script></svg>` | the drawing, its circle and no script |
| *data/cart.json* | `{"items":[1,2]}` | the object laid out two spaces to a level, *"items": [* on its second line |
| *data/broken.json* | `{"items":` | its text, and a note that it is not valid JSON |

#### Scenario: Walk a generated UX mockup in its frame <!-- id:sc-zew0bf -->

Answered by the person on 2026-11-23 (round 3 of exploratory testing, r3-pixel-08): a UX mockup is runnable greybox, so the Files app shows it as a person can walk it. Every HTML page runs its own scripts in a frame of its own, which gives it no origin, so nothing it runs reaches the Files app; the Files server serves the scripts it names from its own folder of the project, under a key the server made for the project, and the Story Demo scripts of the CDD install it names from */practices/ux/story-demo* (`harness/files_app/app/page-files.ts`, `files/page-frames.ts`).

*Given* checkout-flow's session holds *ordering.html*, a mockup the UX mockup fidelity wrote, with its Catalog, Cart and Cart - Saved screens, its Browse button going to the Cart, and its story module *stories/place_order.js* beside it, whose story lists the Product *Tiny Tales* <!-- id:st-8nn185 -->
*When* the Person views *ordering.html* <!-- id:st-fitbjd -->
*Then* the Files app shows the mockup with its Site Map Explorer listing *catalog*, *cart* and *cart-saved* <!-- id:st-st5ank -->
*When* the Person presses *Browse <all>* <!-- id:st-oshpa8 -->
*Then* the mockup shows the Cart screen <!-- id:st-m1fccd -->
*When* the Person zooms the mockup in <!-- id:st-89zy2e -->
*Then* the mockup shows at 110% <!-- id:st-eh6vga -->
*When* the Person plays the next story step <!-- id:st-bh524x -->
*Then* the Catalog's Products list *Tiny Tales* <!-- id:st-ybbmal -->
*But* nothing the mockup runs reaches the Files app <!-- id:st-uiw89i -->

#### Scenario: Show text in angle brackets that is no HTML tag <!-- id:sc-5sbx5n -->

Round 3 of exploratory testing (r3-pixel-01): a class model writes a class's stereotypes and what a collection holds in angle brackets, and the page dropped them as HTML tags it did not know. Only the page draws it: `harness/files_app/app/files/file-rendering.spec.ts`.

*Given* checkout-flow's session holds *domain-model.md*, with the heading *#### Cart <<Aggregate Root>> <<Entity>>* and the line *+ carts: Collection<Cart>* <!-- id:st-yn4to2 -->
*When* the Person views *domain-model.md* <!-- id:st-icvvun -->
*Then* the Files app shows the heading *Cart <<Aggregate Root>> <<Entity>>* and the line *carts: Collection<Cart>*, as the file writes them <!-- id:st-mvhnrr -->
*But* HTML the file holds in lower case, such as *<details>*, is still drawn as HTML <!-- id:st-yrta7l -->

#### Scenario: Show a file's front matter as its facts, under no heading <!-- id:sc-npnd53 -->

Round 3 of exploratory testing (r3-pixel-02): every generated practice file starts with front matter, which the page drew as its biggest heading.

*Given* *story-map.md* starts with the front matter *fidelity: [discovery]*, *artifact: [story-map]*, *format: md* between two *---* rules, then *# Story Map - Bookshop* <!-- id:st-vbtq3t -->
*When* the Person views *story-map.md* <!-- id:st-h2asvr -->
*Then* the Files app shows the three lines of front matter small above the page <!-- id:st-u9hbc9 -->
*And* the page's only heading reads *Story Map - Bookshop* <!-- id:st-l41dge -->

#### Scenario: Underline a scenario's domain terms and examples <!-- id:sc-z3hp6c -->

Round 3 of exploratory testing (r3-pixel-09): a scenario marks a domain term and an example with `++`, which the page printed.

*Given* a scenario file's step reads *\*Given\* the Bookshop sells ++Book++ ++Tiny Tales++* <!-- id:st-fhyhql -->
*When* the Person views it <!-- id:st-lt6txz -->
*Then* the Files app shows *Book* and *Tiny Tales* underlined, and prints no plus sign <!-- id:st-911nqp -->

#### Scenario: Keep the levels of an indented tree <!-- id:sc-67w5st -->

Round 3 of exploratory testing (r3-pixel-07): a BDD realization nests its states two spaces a level, each observation's call graph fenced under its state, and the page drew every line at the left edge.

*Given* *bookshop-bdd-realization.md* reads *a shipment*, under it *that has been created for a paid order*, and under that a fenced call graph of two lines <!-- id:st-y0c5w0 -->
*When* the Person views it <!-- id:st-gbbse6 -->
*Then* the Files app shows *that has been created for a paid order* indented two spaces under *a shipment* <!-- id:st-wery98 -->
*And* the call graph as a block indented four spaces, each of its lines on a line of its own <!-- id:st-ve4pmf -->

## Story: Follow Links And Callouts In A File <!-- id:st-u8qmhg -->

#### Scenario: Open a callout in place on a rendered page <!-- id:sc-oh2y52 -->

Answered by the person on 2026-11-20 (round 3 of exploratory testing, r3-pixel-03 to 05): the Rendered view and the Source view both show callouts, and a callout is traversable as the graph tree is. The session answers each file's callouts (`session.file`, Open Linked Sections In Place in `switch_files_app_between_files_and_graph_story.test.md`); the page draws them: `harness/files_app/app/files/rendered-callouts.spec.ts`.

*Given* the Files app shows the story map rendered, its story *Add Book To Cart* linked to its scenario file, whose Given links the domain term *Book* to the domain model <!-- id:st-bvbr7p -->
*When* the Person presses the mark at the end of *Add Book To Cart*'s line <!-- id:st-yx7ogt -->
*Then* the scenario file shows under the story's line, rendered as a page and shaded once, headed by its file and lines <!-- id:st-8llzr7 -->
*When* the Person presses the mark at the end of the Given's line, inside it <!-- id:st-zdzcw8 -->
*Then* the *Book* section of the domain model shows under the Given, one shade deeper <!-- id:st-sy22gu -->
*And* a second press on a mark closes what it opened <!-- id:st-0v08di -->

#### Scenario: Open what a step observes, then an operation it calls, in place <!-- id:sc-oaym95 -->

*Given* the Files app has read the session's graph, and shows the story map rendered with Cross-file on <!-- id:st-l1hc28 -->
*When* the Person opens *Add Book To Cart*'s scenario in place, then the example its Given observes <!-- id:st-9zqxla -->
*Then* the example's code shows under the Given, with a mark on each line that calls an operation the graph holds <!-- id:st-6yzp8u -->
*When* the Person presses one <!-- id:st-m1yjs8 -->
*Then* that operation's code shows under the line that calls it <!-- id:st-v46dhj -->

#### Scenario: Follow a link on a rendered page <!-- id:sc-lgr8hg -->

Changed by the person's answer on 2026-11-20: a link to another file was left where it was, with nothing to follow.

*Given* the Files app shows the story map rendered <!-- id:st-43i2jb -->
*When* the Person presses the link *Add Book To Cart* <!-- id:st-3kbff7 -->
*Then* the Files app opens the scenario file beside the story map, at the lines the link names <!-- id:st-qrrbyy -->
*When* the Person presses a link to a web page <!-- id:st-2zsiby -->
*Then* the web page opens in a tab of its own and the Files app stays where it is <!-- id:st-ouw0ev -->

#### Scenario: Say what is not there for a link to a heading or a file that is missing <!-- id:sc-ibqto4 -->

*Given* a scenario file links *Cart Line* to a heading the domain model does not have <!-- id:st-6hrgfb -->
*When* the Person views it, rendered or as source <!-- id:st-fui2ay -->
*Then* the line's mark shows as missing, and opened it says *.context/domain-model.md has no heading #cartline-entity* <!-- id:st-h1ohsf -->
*And* pressing the link opens no file <!-- id:st-v2dhyu -->

#### Scenario: Show the callouts the file view's filters select <!-- id:sc-horpp4 -->

Answered by the person on 2026-11-20: which callouts show follows the file view's filters, the practices chosen and the graph's connectors. Changed the same day, in the third wave: the session decides it, by the filter that narrows the graph view's trees, and the page sends its filters with the read of the file and draws what comes back. What the session answers for each filter: Filter Callouts Like The Graph in `../switch-files-app-between-files-and-graph/switch_files_app_between_files_and_graph_story.test.md`. What the page sends, and that it reads its open files again when a filter changes: `harness/files_app/app/files/file-callouts.spec.ts`, `files-page.spec.ts`.

*Given* the Files app shows a scenario file whose Given links the domain model, a file of DDD, and observes an example <!-- id:st-zq5er7 -->
*When* the Person turns DDD off <!-- id:st-qyumbk -->
*Then* the Given's line no longer carries the callout into the domain model, in the rendered view and the source view alike <!-- id:st-4thaao -->
*When* the Person leaves *observes* out of the graph view's connectors <!-- id:st-xvhosi -->
*Then* the Given's line no longer carries the example it observes <!-- id:st-m1qp4o -->

#### Scenario: Follow a link in the source view <!-- id:sc-jer9oa -->

*Given* the Files app shows the story map in the source view, *Add Book To Cart*'s line carrying its callout <!-- id:st-1mfipc -->
*When* the Person presses the link's text with Ctrl held <!-- id:st-k4v7k4 -->
*Then* the Files app opens the scenario file beside the story map, at the lines the link names <!-- id:st-avj1xy -->
*And* Go to file on the open callout does the same <!-- id:st-d0bb9z -->

#### Scenario: Open a linked file beside the file it is linked from <!-- id:sc-hi2rnb -->

Requested by the person on 2026-11-25: a scenario links each domain term to its class in a module's model file, and the story map links each story to its scenario file, so a person reads the two side by side. A linked file opens in a pane to the right of the file it was linked from; there are never more than two. The page: `harness/files_app/app/files/files-page.spec.ts` (Open Linked File Beside The File), `rendered-callouts.spec.ts` (Open A Linked File At Its Heading); the walk: `open-files-in-files-app.story.ui_e2e_spec.py`.

*Given* the Files app shows *Add Book To Cart*'s scenario file rendered, whose Given links the domain term *Book* to the domain model <!-- id:st-6dulzq -->
*When* the Person presses the link *Book* <!-- id:st-e4k5i7 -->
*Then* the domain model opens in a pane to the right of the scenario, scrolled to the heading *Book <<Entity>>* <!-- id:st-5nsl55 -->
*And* each pane scrolls, takes comments and closes on its own <!-- id:st-31cly9 -->
*When* the Person presses another link, in either pane <!-- id:st-ed58j5 -->
*Then* the file it names replaces the domain model in the right pane, and no third pane opens <!-- id:st-efww6k -->
*When* the Person closes the left pane <!-- id:st-sfq1t1 -->
*Then* the file in the right pane is the one file open, at the heading its link named <!-- id:st-g23d0p -->
*When* the Person chooses another file from the file bar while two panes show <!-- id:st-690ge4 -->
*Then* it opens in the left pane, and the right pane keeps its file <!-- id:st-l3fqgw -->

## Story: Lay Out Lines In Source View <!-- id:st-aalcem -->

#### Scenario: Scroll a long line sideways <!-- id:sc-lragos -->

Requested by the person on 2026-11-16: the source view is as tall as its file, so the page scrolls up and down and a long line ran off the page.

*Given* checkout-flow's session holds *order.py*, whose line 14 is wider than the source view <!-- id:st-o2mbig -->
*When* the Person scrolls sideways over the source view, or scrolls with shift held <!-- id:st-bff6h7 -->
*Then* the [source view](../../../harness/graph/app/source/SourceView.tsx) scrolls *order.py*'s lines sideways, and the page stays as wide as the window <!-- id:st-e8fleg -->
*And* the wheel without shift still scrolls the page up and down <!-- id:st-5hc7v1 -->

#### Scenario: Wrap long lines in the source view <!-- id:sc-z57din -->

Requested by the person on 2026-11-16.

*Given* the Files app shows *order.py* with its long lines unwrapped <!-- id:st-jmo5h1 -->
*When* the Person turns on Wrap lines <!-- id:st-k6aeqt -->
*Then* the [source view](../../../harness/graph/app/source/SourceView.tsx) wraps line 14 onto the lines below it, and grows as tall as the wrapped file <!-- id:st-2tez9g -->
*And* the Files app keeps Wrap lines on for the next file the Person opens <!-- id:st-asx1o0 -->

#### Scenario: Show the source view in Cursor's default colours with an orange cursor <!-- id:sc-fhoj7j -->

Requested 2026-11-16 by the person: "Format the viewer using ABD branding", then, on seeing it, "ugly", "use default Cursor coloring", and orange only for the selected node's line, the line number and the cursor. The code takes Cursor's default looks, Cursor Dark and Cursor Light (Cursor's theme-cursor extension); abd.works orange (`harness/catalog_generator/templates/commons/site.css`) marks only the cursor, the current line number and the selected node's line. Only the page draws it: `harness/files_app/app/files/files-theme.spec.ts`.

*Given* the Files app shows *order.py* in its dark look <!-- id:st-9bfk85 -->
*When* the Person views *order.py* <!-- id:st-13x32q -->
*Then* the source view draws *order.py* in Cursor Dark's colours, #181818 behind #F0F0F0 text, its keywords, strings and numbers in Cursor Dark's token colours <!-- id:st-fs9koj -->
  *And* the cursor and the current line number are abd.works orange <!-- id:st-gnbhyg -->
  *And* selected text sits on Cursor Dark's grey and folded lines carry no tint <!-- id:st-a94s77 -->
*When* the Person turns the dark look off <!-- id:st-pij1q5 -->
*Then* the source view draws *order.py* in Cursor Light's colours, #FCFCFC behind #141414 text, with the same orange cursor and current line number <!-- id:st-v8qm9m -->

## Story: Fold Classes And Operations <!-- id:st-xxle47 -->

Changed by the person on 2026-11-16 ("native expand collapse for class functions, heading levels in markdown etc like a real IDE"): the source view folds as Monaco folds the file's language, with or without Rules, in place of folds drawn by hand from the session's graph. Only the page folds, so these scenarios have no step in the Python story tiers; `harness/graph/app/app.test.tsx` holds them.

#### Scenario: Fold the file's class, its operations and their blocks <!-- id:sc-fli8vc -->

Inherited from the graph's Unfold Calls And Classes In Source: the Files app reuses the graph explorer's source view (`harness/graph/app/source/SourceView.tsx`).

*Given* checkout-flow's session holds *order.py*, its class *Order* on lines 5 to 41, its operation *place* on lines 12 to 14, and the *if* on line 13 <!-- id:st-7b8c85 -->
*When* the Person views *order.py* <!-- id:st-t8yrml -->
*Then* the source view offers a fold of *Order*, of *place* and of the *if*, each at its first line, as an IDE does <!-- id:st-b2i42x -->

#### Scenario: Fold a markdown file by its headings <!-- id:sc-i0ex9q -->

Changed 2026-11-30 (every-view-reads-the-knowledge-graph, refactor 3): the session answers a markdown file's heading folds (`session.file` folds of kind *section*, each named by the anchor a link names its heading by), read as every reader of markdown reads headings (`MarkdownText.sections`), and the source view folds by them in place of a heading search of its own; so this scenario has steps in the Python story tiers.

*Given* checkout-flow's session holds *README.md*, whose *# Checkout* holds *## Place an order* and *## Pay* <!-- id:st-a5z68z -->
*When* the Person views *README.md* <!-- id:st-t006do -->
*Then* the source view offers a fold of each heading over its section, *# Checkout* over both of the others <!-- id:st-a73le0 -->
*But* a heading inside a code block folds nothing <!-- id:st-o3oev2 -->

#### Scenario: Fold the file with Folds on and Rules off <!-- id:sc-n1l149 -->

Requested by the person on 2026-11-18: "Code folds is a separate toggle." Changed by the person the same day ("in the graph folds and rules are on by default"): both toggles are on by default, as the graph shows them. The board's file viewer has a Folds toggle and a Rules toggle: Folds shows the folds of the file's classes and operations, Rules its broken rules, each without the other.

*Given* checkout-flow's session holds *order.py* <!-- id:st-86xljv -->
*And* checkout-flow's graph places the class *Order* on lines 5 to 41 of *order.py*, and found *vocabulary-traces-to-source* broken on lines 12 to 14 <!-- id:st-qfd5mb -->
*When* the Person views *order.py* with Folds on and Rules off <!-- id:st-cuppjo -->
*Then* the viewer offers a fold of *Order* over lines 5 to 41, and a fold of *place* over lines 12 to 14 <!-- id:st-06ck0d -->
*And* it marks no broken rule <!-- id:st-tlinou -->

## Story: Fold With Keyboard Shortcuts <!-- id:st-srgt5q -->

Requested by the person on 2026-11-16: "Cursor-equivalent keyboard shortcuts (or VS Code, configurable in a context config json), e.g. Ctrl+K Ctrl+0, Ctrl+M etc." The project's keys sit in `.context/files-app-keybindings.json`, written as VS Code's and Cursor's keybindings.json writes them. Only the page binds keys: `harness/files_app/app/files/files-fold-keys.spec.ts`.

Changed 2026-11-16 by the person: "Expand/collapse folds keyboard shortcuts use Cursor defaults." Cursor ships VS Code's fold keys with its chord leader moved off Ctrl+K, which Cursor keeps for inline edit, to Ctrl+M on Windows and Linux (Cmd+R on a Mac): Ctrl+Shift+[ and ] fold and unfold the region, Ctrl+M Ctrl+0 folds all, Ctrl+M Ctrl+J unfolds all, Ctrl+M Ctrl+[ and ] fold and unfold recursively, Ctrl+M Ctrl+L toggles a fold, Ctrl+M Ctrl+1 to 7 fold that level. These are the keys a project with no keybindings file gets.

#### Scenario: Fold with Cursor's chords <!-- id:sc-gawsok -->

Requested 2026-11-16 by the person, in place of VS Code's Ctrl+K chords.

*Given* the project has no *.context/files-app-keybindings.json* <!-- id:st-w6j0sr -->
*When* the Person presses Ctrl+M Ctrl+0 in *order.py* <!-- id:st-i8hd3e -->
*Then* every fold of *order.py* closes <!-- id:st-s1pmz1 -->
*When* the Person presses Ctrl+M Ctrl+J <!-- id:st-elvefp -->
*Then* every fold opens again <!-- id:st-9vmsur -->
*When* the Person presses Ctrl+Shift+[ on line 12 <!-- id:st-jbqtcn -->
*Then* the fold of *place* closes <!-- id:st-xv6nqb -->

#### Scenario: Fold with the keys the project's keybindings file gives <!-- id:sc-oeck4q -->

*Given* *.context/files-app-keybindings.json* gives Ctrl+M Ctrl+M to *editor.toggleFold* <!-- id:st-mmbvbn -->
*When* the Person presses Ctrl+M Ctrl+M on line 12 of *order.py* <!-- id:st-4fuque -->
*Then* the fold of *place* closes <!-- id:st-8xziv8 -->

#### Scenario: Keep Cursor's chords when the keybindings file is wrong <!-- id:sc-4qnimt -->

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays. Changed 2026-11-16 by the person: the keys kept are Cursor's.

*Given* *.context/files-app-keybindings.json* is not a list of keys and fold commands <!-- id:st-gyp8qc -->
*When* the Files app opens <!-- id:st-s9gzro -->
*Then* a toast says the file is not used, with why <!-- id:st-af4ag2 -->
*And* Ctrl+M Ctrl+0 still folds every fold <!-- id:st-35s70d -->

## Story: Open Calls And Classes In Place <!-- id:st-qxs0rw -->

Requested by the person on 2026-11-16: "we are being too aggressive on the shading and double shading, e.g. the callout label then the actual callout content. On expand, hide the callout label and show the content; on collapse, bring it back. Only shade once." Only the page shows it: `harness/graph/app/app.test.tsx`.

#### Scenario: Label a call while it is closed <!-- id:sc-ez8meu -->

*Given* the Files app shows *order.py*, whose line 13 calls *cart.is_empty()*, after the graph view read checkout-flow's members <!-- id:st-v629qo -->
*When* the Person views *order.py* <!-- id:st-olfqyx -->
*Then* line 13 ends with the label *▸ Cart.is_empty*, and nothing of *Cart.is_empty* shows under it <!-- id:st-zor1h3 -->

#### Scenario: Open a call in place of its label, shaded once <!-- id:sc-g9tcxy -->

*Given* the Files app shows *order.py* with line 13 labelled *▸ Cart.is_empty* <!-- id:st-059lt7 -->
*When* the Person presses the label or its mark <!-- id:st-vpkm1o -->
*Then* the lines of *Cart.is_empty* show under line 13, shaded once, without the marks the graph puts after each call <!-- id:st-z34ix2 -->
*And* the label is hidden <!-- id:st-0j7cqz -->
*When* the Person presses the mark again <!-- id:st-tz4eho -->
*Then* the lines of *Cart.is_empty* close and the label comes back <!-- id:st-g8hj2x -->

#### Scenario: Open a call inside an open call one shade deeper <!-- id:sc-b2vq34 -->

*Given* the lines of *Cart.is_empty* show under line 13 of *order.py*, and they call *Cart.items* <!-- id:st-znzcaf -->
*When* the Person presses the mark beside that call <!-- id:st-28gukx -->
*Then* the lines of *Cart.items* show under it, one shade deeper <!-- id:st-xjik01 -->

#### Scenario: Open nothing a comment or a docstring names <!-- id:sc-k5cjmz -->

*Given* *order.py*'s docstring and a comment name the class *Cart* <!-- id:st-kjm98q -->
*When* the Person views *order.py* <!-- id:st-urgk4n -->
*Then* neither line carries a label or a mark <!-- id:st-yjsuu3 -->

## Story: Mark Lines A Broken Rule Names <!-- id:st-821nrl -->

#### Scenario: Mark the lines a broken rule names <!-- id:sc-7dgnzu -->

Inherited from the graph's Open Violation In Source.

*Given* checkout-flow's session holds *order.py* <!-- id:st-fkh3u8 -->
*And* checkout-flow's graph found *vocabulary-traces-to-source* broken on lines 12 to 14 of *order.py* <!-- id:st-smsuz4 -->
*When* the Person views *order.py* with Rules turned on <!-- id:st-5k8agi -->
*Then* the source view marks lines 12 to 14 with *vocabulary-traces-to-source*: *EmptyCartError should say which cart and why* <!-- id:st-97a8nz -->

#### Scenario: Browse a file with Rules off <!-- id:sc-96be6b -->

Requested (the person, 2026-11-15): Rules and Cross-file toggles at the top, off by default, so browsing files never pays for reading the graph.

*Given* checkout-flow's session holds *order.py* <!-- id:st-ujvt5c -->
*And* checkout-flow's graph found *vocabulary-traces-to-source* broken on lines 12 to 14 of *order.py* <!-- id:st-f3ehn5 -->
*When* the Person views *order.py* with Rules off <!-- id:st-t222wg -->
*Then* the source view shows *order.py* with no broken rules, folding only as its language folds <!-- id:st-y1pho2 -->

## Story: Save Edited File <!-- id:st-t4zgvp -->

#### Scenario: Save the edited text to the file on disk <!-- id:sc-c19iy7 -->

Intended in the Files app: the board's files panel did it until 2026-11-21, when that panel was removed (design proposal 24); the Files app is read-only today, so no page saves an edited file.

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) shows *order.py* of checkout-flow, read with its version <!-- id:st-i3cp63 -->
*And* the Person has edited line 14 to read *raise EmptyCartError(cart.id, "a cart needs one item to be placed")* <!-- id:st-k6b1me -->
*When* the Person saves the file with the version it was read with <!-- id:st-uqq1bt -->
*Then* *order.py* on disk reads that line 14 <!-- id:st-2jyri9 -->
*And* the source view is read-only again, showing the saved text <!-- id:st-to7jhn -->

#### Scenario: Save a file into the session's own folder, naming the session by its name <!-- id:sc-3hxdlr -->

Requested 2026-11-16: a chat in checkout-flow's worktree ran the debug skill, which writes its report as *debug/debug-{time}.md* in the session's folder with session.write_file. The tool refused the session's name, which sessions.switch had opened it by, and then refused the session's folder, which sits in the main checkout's *.sessions*, outside the worktree and its practices' folders. Only the session's own folder is added: a path outside it and outside the session's roots is still refused. Realized by `space/session/files/session_files_spec.py`.

*Given* checkout-flow works in its ticket's worktree, its session folder *.sessions/checkout-flow* in the main checkout <!-- id:st-sqol53 -->
*When* an agent saves *debug/debug-20261116T225500.md* in checkout-flow's folder with session.write_file, naming the session *checkout-flow* <!-- id:st-2t1fv2 -->
*Then* the report is on disk in *.sessions/checkout-flow/debug* <!-- id:st-yz70tf -->
*But* a file named outside the session's folder and its roots is still refused <!-- id:st-ye5k98 -->

#### Scenario: Refuse to save over the session's own session.json <!-- id:sc-xhijy0 -->

Requested 2026-11-22 (the person: the session's record has one writer). Observed (`space/session/files/session_files_spec.py`). Every change to *session.json* holds the file from its read to its write (Keep Every Change To Session Record), and a whole-file save would drop a change another chat made.

*Given* checkout-flow's session folder *.sessions/checkout-flow* holds its *session.json* <!-- id:st-0bexr2 -->
*When* an agent saves *.sessions/checkout-flow/session.json* with session.write_file <!-- id:st-ll7114 -->
*Then* the save is refused, naming *session.json* as the session's record and saying to change it with the session's tools <!-- id:st-o7w33b -->
*And* *session.json* is as it was <!-- id:st-05a70f -->
*And* the same save is refused when the path is absolute, opens with *./*, goes through a folder and back (*debug/../session.json*), is written with backslashes, or is in another case where the file system reads that as the same file <!-- id:st-k77ypu -->
*But* session.read_file still reads *session.json* <!-- id:st-ni7izw -->
*And* a file named *session.json* in another folder, such as *.sessions/checkout-flow/debug/session.json*, is saved <!-- id:st-h4o8bq -->

#### Scenario: Refuse to save over a file changed on disk since it was read <!-- id:sc-7jah5e -->

Found on 2026-11-23 (exploratory testing, pixel-06; the person's answer: refuse it and say so). session.write_file replaced a file someone changed on disk between the read and the write, and the change was lost with no word. session.read_file now answers the file's *version*, a hash of its content, and session.write_file takes it back. Acceptance tests: `space/session/files/session_files_spec.py`.

*Given* the viewer shows *order.py* of checkout-flow, read with its version <!-- id:st-llijwg -->
*And* someone else has since changed *order.py* on disk <!-- id:st-ydizq5 -->
*When* the Person saves the file with the version it was read with <!-- id:st-z9ny29 -->
*Then* the save is refused, saying *order.py* changed on disk since it was read <!-- id:st-ciqdk9 -->
*And* *order.py* on disk keeps the change someone else made <!-- id:st-2oqefj -->
*But* a save of a file not there yet, with no version, is saved <!-- id:st-ltur6a -->

#### Scenario: Refuse to read or save a file inside the repository's .git folder <!-- id:sc-8tk233 -->

Found on 2026-11-23 (exploratory testing, pixel-05; the person's answer: refuse it, naming the path). session.write_file wrote *.git/pixel-probe* and session.read_file answered the whole of *.git/config*; a hook written under *.git* runs on the person's next commit. Acceptance tests: `space/session/files/session_files_spec.py`.

*Given* checkout-flow's repository holds *.git/config* <!-- id:st-4idudm -->
*When* the Person reads *.git/config*, or saves *.git/hooks/pre-commit* <!-- id:st-q6kwds -->
*Then* each is refused, naming the path as inside a *.git* folder, which holds git's own record <!-- id:st-k10usm -->
*And* nothing is written under *.git* <!-- id:st-a499bz -->
*But* a file whose name only starts with *.git*, such as *.gitignore*, is read and saved as any other <!-- id:st-8hac9m -->

---

## Sub-epic: Review Files With Comments

## Story: Add Comment To File Selection <!-- id:st-fpcp4a -->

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

## Story: Open Edit And Delete File Comment <!-- id:st-filwwe -->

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

## Story: Send File Comments To Chat <!-- id:st-f36j3p -->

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

## Story: Mark File Comment Processed <!-- id:st-wrldrn -->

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

## Story: Clear Processed File Comments <!-- id:st-y2fzxj -->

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

## Story: Add File Or Selection To Chat Context <!-- id:st-a2t9nc -->

Requested (2026-11-15, "on right click of file we also need an add to context option; same with selected text in file viewer; adds to chat context like Claude functionality does in file viewer"). The file or the selection goes to the chat as a fill, as a file comment does, so it waits in the chat's prompt box and goes with the person's next prompt rather than being sent on its own, as an `@` mention from Claude's own file viewer does.

#### Scenario: Add a file to the chat's context <!-- id:sc-75aytp -->

*Given* the [Files app](../../../harness/files_app/.context/files-app-model.md#filespage-filesfiles-pagets) was opened from the [chat](../../../space/kanban/.context/kanban-model.md#chat) *checkout-chat*, which has checked in <!-- id:st-tfc40c -->
*And* it lists *order.py* <!-- id:st-isqfah -->
*When* the Person adds *order.py* to the chat's context <!-- id:st-o3z59y -->
*Then* the *checkout-chat* queue holds a fill that reads `@src/checkout/order.py ` <!-- id:st-b2shdv -->
*And* the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt <!-- id:st-96yg1k -->

#### Scenario: Add selected lines to the chat's context <!-- id:sc-9gm6r9 -->

*Given* the Files app was opened from *checkout-chat*, which has checked in <!-- id:st-046ta3 -->
*And* it shows *order.py* with lines 12 to 14 selected <!-- id:st-bvtjvl -->
*When* the Person adds the selection to the chat's context <!-- id:st-hau4vb -->
*Then* the *checkout-chat* queue holds a fill that reads: <!-- id:st-zyg1b6 -->

```
src/checkout/order.py:12-14
> 12 |     def place(self, cart: Cart) -> Order:
> 13 |         if not cart.items:
> 14 |             raise EmptyCartError(cart.id)
```

*And* the fill waits in *checkout-chat*'s prompt box, to go with the person's next prompt <!-- id:st-cll0ng -->

#### Scenario: Say so when the chat is not connected <!-- id:sc-m68l7u -->

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays.

*Given* the Files app was opened from *checkout-chat* <!-- id:st-z5iy81 -->
*But* *checkout-chat* has not checked in <!-- id:st-vlw3gm -->
*When* the Person adds *order.py* to the chat's context <!-- id:st-zfqav8 -->
*Then* a toast says *chat 'checkout-chat' is not connected: is the cdd-board mod loaded in it?* <!-- id:st-0jx569 -->

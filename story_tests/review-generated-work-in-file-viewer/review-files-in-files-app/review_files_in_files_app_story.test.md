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

---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Files In Source View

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

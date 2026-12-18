---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Read Files In Source View

Map: [story-map.md](../../../.context/story-map.md#e-read-files-in-source-view). Acceptance tests: `story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/show-only-chosen-stages-and-fidelities.story.shared.py`, replayed by `.story.domain.spec.py` and `.story.server.spec.py` beside it, for what the session answers; `space/guidance_panel/app/shared/files/*.spec.ts` for what only the page shows; `review-files-in-files-app.story.ui_e2e_spec.py` beside it runs the examples named ++another project++ in a real browser.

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

## Sub-epic: Open Files In Files App

## Story: View File In Source View

#### Scenario: Show a code file in the viewer with its lines numbered

*Given* checkout-flow's session holds *order.py*
*When* the Person views *order.py*
*Then* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* in the source view as Python, with line 12 reading *def place(self, cart: Cart) -> Order:*
*And* the source view is read-only
*And* the Person can Add Comment To File Selection from there

#### Scenario: Show the source before its folds

Found by Ryder (ryder-06): the folds come from the session's graph, which a session with no saved graph reads first, minutes on a large repository, and the viewer showed nothing until they came. The source needs no graph.

*Given* checkout-flow's session has no saved graph
*When* the Person views *board.py*
*Then* the source view shows *board.py* within 3 seconds, its source asked for before its folds
*And* it says it is reading the folds of *board.py* from the session's graph until they arrive, then folds the file

#### Scenario: Switch a rendered file to its source and back

*Given* the Files app shows *README.md* rendered
*When* the Person presses Source
*Then* the source view shows *README.md*'s text, its first line reading *# Checkout*, with Wrap lines beside the toggle
*When* the Person presses Rendered
*Then* the Files app shows *Checkout* as a heading again

#### Scenario: Open a rendered file as source at a violation's lines

Only the source view marks the lines a rule found broken. The whole file of a chosen node opens rendered, as every file does (the person, 2026-12-15).

*Given* the violations panel lists a broken rule on line 31 of *.context/story-map.md*
*When* the Person opens that violation
*Then* *story-map.md* opens in the source view with line 31 marked, and Rendered a press away

#### Scenario: Show only the source view for a file with no rendered form

*Given* checkout-flow's session holds *order.py*
*When* the Person views *order.py*
*Then* the Files app shows it in the source view, with no Rendered or Source toggle

#### Scenario: A file from an older server lane opens without callouts

Found on 2026-11-16 (debug report `debug-20261116T225500.md`): a page reaching a cdd server lane older than the page (the pinned stable lane, whose `session.file` answers no callouts) stopped with "Cannot read properties of undefined (reading 'map')".

*Given* checkout-flow's session holds *order.py*, and the cdd server the page reaches answers *order.py* with its text but without callouts, steps or violations
*When* the Person views *order.py*
*Then* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* in the source view, with no callout and no broken rule
*And* a server answer that is no file at all, such as the text of a call it cannot run, is shown and told as *order.py* not opening, and the page keeps working

#### Scenario: Say so when a listed file is gone

Found on 2026-11-19 (exploratory testing, pixel-01): a file deleted or moved on disk after the page listed it opened as one empty line in a live editor, exactly as an empty file opens, so the next save would bring it back empty. Acceptance tests: `space/session/session_graph_spec.py` and `space/session/files/file_manager_spec.py` for what the session answers; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the file bar lists *src/order.py*, and *order.py* was deleted on disk since the page listed it
*When* the Person views *order.py*
*Then* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) says *src/order.py* did not open because nothing is at that path, naming the path and the project it was read from
*And* shows no editor for it, so nothing can be saved over it

#### Scenario: Refuse a file longer than the viewer shows

Found on 2026-11-19 (exploratory testing, pixel-03): the source view is as tall as its file and draws every line, so a file of 90,000 lines left the page answering after twelve seconds and one of 360,000 crashed its tab, with every open file and comment not yet sent. The viewer shows at most 30,000 lines (`VIEWER_SHOWS_LINES` in `space/session/files/session_file.py`). Acceptance tests: `space/session/session_graph_spec.py`; `open-files-in-files-app.story.ui_e2e_spec.py` for the page.

*Given* the file bar lists *src/big.py*, which has 90,000 lines
*When* the Person views *big.py*
*Then* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) says *src/big.py* did not open, naming its lines and the most the viewer shows
*And* the next file the Person views opens as before

#### Scenario: Show another project's code file, not the checkout's

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) is opened on ++another project++, whose checkout-flow session holds *space/kanban/ticket.py*, as the CDD checkout also does
*When* the Person views *ticket.py*
*Then* the source view shows that project's *ticket.py*, its first line reading *class Ticket:*, not the CDD checkout's

## Story: Render File As A Page

#### Scenario: Render a markdown file as the page it describes

Requested 2026-11-19: scenarios, story maps and domain models are read as pages, and their text is a press away. Markdown is rendered with the `marked` and `DOMPurify` the page already loads with Monaco, so nothing the file holds runs a script. Only the page draws it: `space/guidance_panel/app/content-viewer/file-rendering.spec.ts`.

*Given* checkout-flow's session holds *README.md*, which starts *# Checkout*
*When* the Person views *README.md*
*Then* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *Checkout* rendered as a heading, not as *# Checkout*
*And* its Rendered toggle is pressed and its Source toggle is not
*And* a link to a file that is not there keeps the Files app where it is, *README.md* the one open file

#### Scenario: Render each format the page can draw

*Given* checkout-flow's session holds <file>, reading <text>
*When* the Person views <file>
*Then* the Files app shows <rendered>, with Source a press away

| file | text | rendered |
| --- | --- | --- |
| *notes/page.html* | `<h1>Checkout</h1><script>parent.hacked = 1</script>` | the page in a frame apart from the Files app, *Checkout* as its heading, its script reaching nothing outside the frame |
| *design/cart.svg* | `<svg xmlns="http://www.w3.org/2000/svg"><circle r="4"/><script>alert(1)</script></svg>` | the drawing, its circle and no script |
| *data/cart.json* | `{"items":[1,2]}` | the object laid out two spaces to a level, *"items": [* on its second line |
| *data/broken.json* | `{"items":` | its text, and a note that it is not valid JSON |

#### Scenario: Walk a generated UX mockup in its frame

Answered by the person on 2026-11-23 (round 3 of exploratory testing, r3-pixel-08): a UX mockup is runnable greybox, so the Files app shows it as a person can walk it. Every HTML page runs its own scripts in a frame of its own, which gives it no origin, so nothing it runs reaches the Files app; the Files server serves the scripts it names from its own folder of the project, under a key the server made for the project, and the Story Demo scripts of the CDD install it names from */practices/ux/story-demo* (`space/guidance_panel/app/server/page-files.ts`, `files/page-frames.ts`).

*Given* checkout-flow's session holds *ordering.html*, a mockup the UX mockup fidelity wrote, with its Catalog, Cart and Cart - Saved screens, its Browse button going to the Cart, and its story module *stories/place_order.js* beside it, whose story lists the Product *Tiny Tales*
*When* the Person views *ordering.html*
*Then* the Files app shows the mockup with its Site Map Explorer listing *catalog*, *cart* and *cart-saved*
*When* the Person presses *Browse <all>*
*Then* the mockup shows the Cart screen
*When* the Person zooms the mockup in
*Then* the mockup shows at 110%
*When* the Person plays the next story step
*Then* the Catalog's Products list *Tiny Tales*
*But* nothing the mockup runs reaches the Files app

#### Scenario: Show text in angle brackets that is no HTML tag

Round 3 of exploratory testing (r3-pixel-01): a class model writes a class's stereotypes and what a collection holds in angle brackets, and the page dropped them as HTML tags it did not know. Only the page draws it: `space/guidance_panel/app/content-viewer/file-rendering.spec.ts`.

*Given* checkout-flow's session holds *domain-model.md*, with the heading *#### Cart <<Aggregate Root>> <<Entity>>* and the line *+ carts: Collection<Cart>*
*When* the Person views *domain-model.md*
*Then* the Files app shows the heading *Cart <<Aggregate Root>> <<Entity>>* and the line *carts: Collection<Cart>*, as the file writes them
*But* HTML the file holds in lower case, such as *<details>*, is still drawn as HTML

#### Scenario: Show a file's front matter as its facts, under no heading

Round 3 of exploratory testing (r3-pixel-02): every generated practice file starts with front matter, which the page drew as its biggest heading.

*Given* *story-map.md* starts with the front matter *fidelity: [discovery]*, *artifact: [story-map]*, *format: md* between two *---* rules, then *# Story Map - Bookshop*
*When* the Person views *story-map.md*
*Then* the Files app shows the three lines of front matter small above the page
*And* the page's only heading reads *Story Map - Bookshop*

#### Scenario: Underline a scenario's domain terms and examples

Round 3 of exploratory testing (r3-pixel-09): a scenario marks a domain term and an example with `++`, which the page printed.

*Given* a scenario file's step reads *\*Given\* the Bookshop sells ++Book++ ++Tiny Tales++*
*When* the Person views it
*Then* the Files app shows *Book* and *Tiny Tales* underlined, and prints no plus sign

#### Scenario: Keep the levels of an indented tree

Round 3 of exploratory testing (r3-pixel-07): a BDD realization nests its states two spaces a level, each observation's call graph fenced under its state, and the page drew every line at the left edge.

*Given* *bookshop-bdd-realization.md* reads *a shipment*, under it *that has been created for a paid order*, and under that a fenced call graph of two lines
*When* the Person views it
*Then* the Files app shows *that has been created for a paid order* indented two spaces under *a shipment*
*And* the call graph as a block indented four spaces, each of its lines on a line of its own

#### Scenario: Serve a page's files only from the project its session works in

*Given* a request to the Files server names *C:/Windows* as its project, a folder no session works in  
*When* it asks where an HTML page's files are served from  
*Then* it is refused, and no file of *C:/Windows* is served

#### Scenario: Serve no page files for a session kept outside the project's .sessions folder

*Given* a request to the Files server names as its session *notes/session.json*, a session.json kept in the project but outside its .sessions folder  
*When* it asks where an HTML page's files are served from  
*Then* it is refused, saying no session *notes/session.json* is found  
  *And* no file of the project is served

## Story: Lay Out Lines In Source View

#### Scenario: Scroll a long line sideways

Requested by the person on 2026-11-16: the source view is as tall as its file, so the page scrolls up and down and a long line ran off the page.

*Given* checkout-flow's session holds *order.py*, whose line 14 is wider than the source view
*When* the Person scrolls sideways over the source view, or scrolls with shift held
*Then* the [source view](../../../panel/apps/guidance_panel/shared/source/SourceView.tsx) scrolls *order.py*'s lines sideways, and the page stays as wide as the window
*And* the wheel without shift still scrolls the page up and down

#### Scenario: Wrap long lines in the source view

Requested by the person on 2026-11-16.

*Given* the Files app shows *order.py* with its long lines unwrapped
*When* the Person turns on Wrap lines
*Then* the [source view](../../../panel/apps/guidance_panel/shared/source/SourceView.tsx) wraps line 14 onto the lines below it, and grows as tall as the wrapped file
*And* the Files app keeps Wrap lines on for the next file the Person opens

#### Scenario: Show the source view in Cursor's default colours with an orange cursor

Requested 2026-11-16 by the person: "Format the viewer using ABD branding", then, on seeing it, "ugly", "use default Cursor coloring", and orange only for the selected node's line, the line number and the cursor. The code takes Cursor's default looks, Cursor Dark and Cursor Light (Cursor's theme-cursor extension); abd.works orange (`harness/catalog_generator/templates/commons/site.css`) marks only the cursor, the current line number and the selected node's line. Only the page draws it: `space/guidance_panel/app/shared/files/files-theme.spec.ts`.

*Given* the Files app shows *order.py* in its dark look
*When* the Person views *order.py*
*Then* the source view draws *order.py* in Cursor Dark's colours, #181818 behind #F0F0F0 text, its keywords, strings and numbers in Cursor Dark's token colours
  *And* the cursor and the current line number are abd.works orange
  *And* selected text sits on Cursor Dark's grey and folded lines carry no tint
*When* the Person turns the dark look off
*Then* the source view draws *order.py* in Cursor Light's colours, #FCFCFC behind #141414 text, with the same orange cursor and current line number

## Story: Save Edited File

#### Scenario: Save the edited text to the file on disk

Intended in the Files app: the board's files panel did it until 2026-11-21, when that panel was removed (design proposal 24); the Files app is read-only today, so no page saves an edited file.

*Given* the [Files app](../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) shows *order.py* of checkout-flow, read with its version
*And* the Person has edited line 14 to read *raise EmptyCartError(cart.id, "a cart needs one item to be placed")*
*When* the Person saves the file with the version it was read with
*Then* *order.py* on disk reads that line 14
*And* the source view is read-only again, showing the saved text

#### Scenario: Save a file into the session's own folder, naming the session by its name

Requested 2026-11-16: a chat in checkout-flow's worktree ran the debug skill, which writes its report as *debug/debug-{time}.md* in the session's folder with session.write_file. The tool refused the session's name, which sessions.switch had opened it by, and then refused the session's folder, which sits in the main checkout's *.sessions*, outside the worktree and its practices' folders. Only the session's own folder is added: a path outside it and outside the session's roots is still refused. Realized by `space/session/files/session_files_spec.py`.

*Given* checkout-flow works in its ticket's worktree, its session folder *.sessions/checkout-flow* in the main checkout
*When* an agent saves *debug/debug-20261116T225500.md* in checkout-flow's folder with session.write_file, naming the session *checkout-flow*
*Then* the report is on disk in *.sessions/checkout-flow/debug*
*But* a file named outside the session's folder and its roots is still refused

#### Scenario: Refuse to save over the session's own session.json

Requested 2026-11-22 (the person: the session's record has one writer). Observed (`space/session/files/session_files_spec.py`). Every change to *session.json* holds the file from its read to its write (Keep Every Change To Session Record), and a whole-file save would drop a change another chat made.

*Given* checkout-flow's session folder *.sessions/checkout-flow* holds its *session.json*
*When* an agent saves *.sessions/checkout-flow/session.json* with session.write_file
*Then* the save is refused, naming *session.json* as the session's record and saying to change it with the session's tools
*And* *session.json* is as it was
*And* the same save is refused when the path is absolute, opens with *./*, goes through a folder and back (*debug/../session.json*), is written with backslashes, or is in another case where the file system reads that as the same file
*But* session.read_file still reads *session.json*
*And* a file named *session.json* in another folder, such as *.sessions/checkout-flow/debug/session.json*, is saved

#### Scenario: Refuse to save over a file changed on disk since it was read

Found on 2026-11-23 (exploratory testing, pixel-06; the person's answer: refuse it and say so). session.write_file replaced a file someone changed on disk between the read and the write, and the change was lost with no word. session.read_file now answers the file's *version*, a hash of its content, and session.write_file takes it back. Acceptance tests: `space/session/files/session_files_spec.py`.

*Given* the viewer shows *order.py* of checkout-flow, read with its version
*And* someone else has since changed *order.py* on disk
*When* the Person saves the file with the version it was read with
*Then* the save is refused, saying *order.py* changed on disk since it was read
*And* *order.py* on disk keeps the change someone else made
*But* a save of a file not there yet, with no version, is saved

#### Scenario: Refuse to read or save a file inside the repository's .git folder

Found on 2026-11-23 (exploratory testing, pixel-05; the person's answer: refuse it, naming the path). session.write_file wrote *.git/pixel-probe* and session.read_file answered the whole of *.git/config*; a hook written under *.git* runs on the person's next commit. Acceptance tests: `space/session/files/session_files_spec.py`.

*Given* checkout-flow's repository holds *.git/config*
*When* the Person reads *.git/config*, or saves *.git/hooks/pre-commit*
*Then* each is refused, naming the path as inside a *.git* folder, which holds git's own record
*And* nothing is written under *.git*
*But* a file whose name only starts with *.git*, such as *.gitignore*, is read and saved as any other

---

## Sub-epic: Review Files With Comments

---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Open Links In Place In Content Viewer

### Domain terms

- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++practice tree++ — one practice's nodes in the Knowledge Graph app, nested as the Graph app nests them, each practice collapsed until opened.
- ++relationship group++ — the nodes a node relates to by one kind of edge, such as the operations an operation invokes, shown as a child of the node.
- ++overlay++ — a pattern such as LERN laid over the session's practices, adding its own nodes and rules; the session holds the overlays chosen (`ticket.choose_overlays`).
- ++load step++ — the step the session's graph is on while it loads, as the Graph app shows it (`graph/query-progress.ts`).
- ++member++ — a class, operation or property the session's graph holds, with its text, from which the source view opens a call in place, in its own file or another.

> In steps: ++example++ names a row of a table below.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here is Intended (requested 2026-11-15), except Expand Practice Tree In Files App, Show Graph Load Steps In Files App's load step scenario and Open Calls Across Files In Files App, Built on the file-manager branch on 2026-11-15, not walked, and held by `space/guidance_panel/app/shared/files/files-graph.spec.ts` (the page) and `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers). Each brings in a Graph app story that is Observed in the Graph app (`.context/story-map.md`, Explore Graph In Graph App and Filter Graph In Graph App); the Files app has no Knowledge Graph app yet.

## Examples

### checkout-flow nodes

| node | type | practice | file |
| --- | --- | --- | --- |
| ++Ticket++ | class | Clean Engineering | space/kanban/ticket.py |
| ++Ticket.activate++ | operation | Clean Engineering | space/kanban/ticket.py |
| ++Ticket.close++ | operation | Clean Engineering | space/kanban/ticket.py |
| ++Ticket.delete++ | operation | Clean Engineering | space/kanban/ticket.py |
| ++Board.reread++ | operation | Clean Engineering | space/kanban/board.py |
| ++Delete Ticket++ | story | Stories | .context/story-map.md |

### checkout-flow relationships

| from | relationship | to |
| --- | --- | --- |
| ++Ticket.delete++ | invokes | ++Board.reread++ |

### checkout-flow overlays

| overlay | adds |
| --- | --- |
| ++LERN++ | its tier rules on each TypeScript node root, such as the Domain tier on Ticket in ticket.ts; LERN is constrained to TypeScript, so it adds nothing to a Python class such as Ticket in ticket.py (decided 2026-11-16 by the person) |

## Story: Open Calls Across Files In Files App

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "inner cross file code folding doesn't seem to be working; in original graph explorer folding expansion across files" |
| Graph app, Unfold Calls And Classes In Source (Observed) | `harness/graph/lines_reached.py` *LinesReached* answers each line's calls and classes (`graph.source` reaches); `source/reached-members.ts` draws them |

#### Scenario: A call to an operation in another file opens in place

*Given* the Knowledge Graph app shows checkout-flow's graph and ticket.py is open  
*When* the Person opens the call to Board.reread in Ticket.delete  
*Then* the lines of Board.reread, from board.py, show in place below the call  
  *And* ticket.py stays open where it was

#### Scenario: A class never opens itself in place

Requested 2026-11-16 by the person: "don't code fold yourself! a class doesn't fold to itself; it folds across classes or methods". The line `class AppNotRegistered(KeyError):` opened a copy of AppNotRegistered inside AppNotRegistered. Only the graph finds callouts: `harness/graph/lines_reached_spec.py`; the page draws them: `space/guidance_panel/app/shared/source/reached-members.spec.ts`.

*Given* the Files app shows ticket.py, which defines the class Ticket, and the graph is read  
*When* the Person views the line `class Ticket:` and the lines of Ticket's own operations  
*Then* no line inside Ticket opens Ticket in place  
  *But* a line inside Ticket that names the class Board still opens Board

#### Scenario: A method's call to another method of its class opens in place

Requested 2026-11-16 by the person: "I can't find a single instance of code folding where it's supposed to happen, e.g. nesting methods and other classes". A Python call on `self` (`self.close()`) was skipped, and a call to a module function by its bare name (`reread_all(board)`) was not looked for.

*Given* the Files app shows ticket.py, whose Ticket.delete calls `self.close()` and the module function `reread_all(board)`, and the graph is read  
*When* the Person views Ticket.delete  
*Then* the call `self.close()` opens Ticket.close in place below it  
  *And* the call `reread_all(board)` opens the function reread_all in place below it

#### Scenario: A call inside a folded method opens in place once the method is unfolded

Requested 2026-11-16 by the person: "I can't find a single instance of code folding where it's supposed to happen". In harness/apps/app.py, opened from the graph, AppServer.restart's line `if not self.stop():` opened AppServer.stop 0 px tall: opening the file folds every block, the `if` block's own body stayed folded once restart was unfolded, and Monaco gives no height to a view zone whose next line a fold hides. The page and Monaco's view zones: `space/guidance_panel/app/knowledge-graph/knowledge-graph-pane.test.tsx`; the real editor is checked by hand in the Files app.

*Given* the Files app shows ticket.py from the graph with Ticket.delete folded, and the graph is read  
*When* the Person unfolds Ticket.delete and opens the call `self.close()`, whose `if` block is still folded  
*Then* the lines of Ticket.close show in place below the call, at their full height  
  *And* the page grows by those lines, so it scrolls down to them

#### Scenario: Calls open in place only once the graph is read

*Given* the Knowledge Graph app was never opened on checkout-flow  
*When* the Person opens ticket.py  
*Then* its calls show as written, with no fold to open them

#### Scenario: A call in another project's file opens that project's method in place

*Given* the Files app is opened on ++another project++ and shows that project's ticket.py, whose Ticket.delete calls `self.close()`, and that project's graph is read
*When* the Person views Ticket.delete
*Then* the call `self.close()` opens that project's Ticket.close in place below it, not the CDD checkout's

## Story: Expand A Class's Concepts In Files App

### Evidence

| Source | Note |
|--------|------|
| `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md` | the explorer tree opens a class to its concepts, each to its members; the Files app's Knowledge Graph app and the Graph app both read it from `harness/graph/explorer.py` |
| the person, 2026-12-02 | "the story editor, file viewer and knowledge graph ... all need to render concepts" |

#### Scenario: A class opens to its concepts, each to the members that serve it

Requested (2026-12-02, `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`). Changed in implementation, 2026-12-02: Clean Engineering reads a class card from a model document (`{folder}/.context/*-model.md`), so the bookshop's cards sit in `bookshop-model.md`, not in `cart.md` and `line.md`; and a class's properties sit under its properties group, as they did before concepts, so ++id++ shows there.

*Given* the Files app lists the bookshop's model document `bookshop/.context/bookshop-model.md`, whose ++Cart++ writes ++id++ first, then ++lines++ and ++addLine++ under `// Lines` and ++total++ under `// Price`, and the graph is read
*When* the Person opens ++Cart++ in the Knowledge Graph app's Clean Engineering tree
*Then* ++Cart++ shows its members under no concept, ++id++ among its properties, then Lines, then Price
  *And* opening Lines shows ++lines++ and ++addLine++, and no member shows both under Lines and straight under ++Cart++

#### Scenario: A class with no concepts opens to its members as before

Requested (2026-12-02, `.sessions/group-members-by-concept-in-the-knowledge-graph/discovery-decision.md`).

*Given* the Files app lists the bookshop's model document, whose Cart holds ++Line++, which writes no concept heading, and the graph is read
*When* the Person opens ++Line++ in the Knowledge Graph app's Clean Engineering tree
*Then* ++Line++ shows its members straight under it, with no concept

## Story: Open Story Scenarios Across Files

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-16 | "story map md story has scenario file", the story's scenarios not opened beside it |

#### Scenario: Selecting a story map story opens its scenarios file too

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person selects the story Delete Ticket  
*Then* the story map opens at line 5, Delete Ticket's line  
  *And* the scenarios file opens below it at lines 3 to 9, from Delete Ticket's own heading through its scenario a ticket is deleted

#### Scenario: Selecting a story map sub-epic opens its scenarios file from its heading

Reported by the person on 2026-11-16: a selected sub-epic's lines in its scenarios file began at its first scenario, below its own heading.

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person selects the sub-epic Remove Tickets  
*Then* the scenarios file opens from its Sub-epic: Remove Tickets heading, on line 1, through its last scenario

#### Scenario: Selecting a markdown scenario spans its heading through its last step

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person selects the scenario a ticket is deleted  
*Then* the scenarios file opens at lines 5 to 9, its heading through its Then

#### Scenario: Selecting a markdown story's second scenario spans its own lines, not the examples the story declares

Round 3 of exploratory testing (r3-lens-04): the examples of a story's Examples table sit under every scenario that can use them, and a selected scenario was widened with their lines, so the second scenario was marked from the first scenario's heading and stayed folded.

*Given* the Files app shows the Stories tree of Reopen Ticket's scenarios, whose Examples table both of its scenarios use  
*When* the Person selects the scenario Refuse a ticket still open  
*Then* the scenarios file opens at lines 20 to 24, its heading through its Then  
  *But* not from the first scenario or the Examples table, which the scenario uses and does not hold

#### Scenario: Selecting a markdown step spans its own line, whatever its prose holds

Reported by the person on 2026-11-16: a scenario selected in markdown ran past its last step, because a step's apostrophe (*checkout-flow's*) was read as code's quote.

*Given* the Files app shows the Stories tree of checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person selects the When step the Person deletes the ticket's card  
*Then* the scenarios file opens at the When's own line alone

## Story: Show Rules Story Tests Break

#### Scenario: A markdown When is not asked to invoke code before a realization names it

Requested 2026-11-16 by the person: steps in markdown scenario files "would only have [invokes] if realizations are generated", so require invokes only on code-backed steps; linking markdown steps through realizations is in the Backlog.

*Given* checkout-flow's Delete Ticket scenarios in markdown, whose When the Person deletes the ticket's card names no code, and Clean Engineering read  
*When* the Person views the scenarios file with the rules the whole working copy breaks  
*Then* the When carries no finding that it invokes nothing, since only a step backed by code can name the code it invokes

#### Scenario: A When in a story test that calls none of the code it tests is flagged

*Given* Delete Ticket's Python shared story test, whose When the Person looks up the deleted ticket calls only the file's own helper ticket_left  
*When* the Person views the shared story test with its own rules  
*Then* that When carries the code-steps-invoke-code finding  
  *But* the When that calls Ticket.delete carries none

#### Scenario: A story test outside the session's folder shows the rules it breaks

Requested 2026-11-16 by the person: "fix the session to include relevant test epics and stories". file-manager works in harness, its story tests sit in the project's story_tests, and a story test read on its own for its rules read nothing: no folds, no steps, no findings.

*Given* checkout-flow works in the folder space, and Delete Ticket's Python shared story test, under story_tests outside it, has a When that calls only the file's own helper ticket_left  
*When* the Person views the shared story test with its own rules  
*Then* the story test's steps are read, and that When carries the code-steps-invoke-code finding

## Story: Open Linked Sections In Place

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-16 | "should have callout to expand and see story scenarios" |
| user request, 2026-11-16 | "scenario has domain references in its terms, callout to markdown class model if it exists" |

#### Scenario: A story map story opens its scenarios in place

*Given* checkout-flow's story map links Delete Ticket to the Story: Delete Ticket heading of its scenarios  
*When* the Person views the story map  
*Then* line 5 carries a callout to the scenarios file's lines 3 to 9, holding Delete Ticket and its scenario

#### Scenario: A scenario's domain term opens its class in the markdown model

*Given* Delete Ticket's Then links the board to the Board section of the kanban's class model  
*When* the Person views the scenarios file  
*Then* line 9 carries a callout to the model's lines 3 to 5, the Board section

#### Scenario: A link to a whole file opens the file in place

Round 3 of exploratory testing (r3-pixel-04): a story map links each story to its scenario file, naming no heading, and that link opened nothing.

*Given* Delete Ticket's Given links the ticket to space/kanban/ticket.py, naming no heading
*When* the Person views the scenarios file
*Then* line 7 carries a callout to ticket.py's lines 1 to 9, the whole file

#### Scenario: A link to a heading that holds a link opens the heading's section

A heading's anchor is made from the words it shows, so a link the heading holds counts as its words alone.

*Given* a story map's heading for Delete Ticket holds a link to its scenarios, and a markdown file links to that heading
*When* the Person views the linking file
*Then* line 1 carries a callout to the map's lines 3 to 5, the heading's section

#### Scenario: A link to a heading or a file not there says what is not there

Changed in round 3 of exploratory testing (r3-pixel-04): such a line carried no callout, so a wrong anchor looked like a line with no link.

*Given* a markdown file links to a heading its target does not have, and to a file not there
*When* the Person views it
*Then* line 3's callout says the kanban model has no heading no-such-heading, and line 4's that nowhere/gone.md is not there

#### Scenario: A story test in code opens the domain term a step links

Round 3 of exploratory testing (r3-pixel-05): a scenario written in Python or TypeScript links its domain terms inside its steps' strings, as the markdown scenario does.

*Given* a Python story test's Given links the board to the Board section of the kanban's class model, its When calls handlers[name](../../review-generated-work-in-file-viewer/open-graph-nodes-in-files-app/event), and its last line reads # Model: with the model's path
*When* the Person views the story test
*Then* the Given's line carries a callout to the model's lines 3 to 5, the Board section
  *And* its `# Model:` line, which names the kanban's class model, carries a callout to the model's lines 1 to 9, the whole file
  *And* the call's line carries none, since code that reads as a link to no file is not one

#### Scenario: A callout opens and closes from its mark beside the line

Changed by the person on 2026-11-16 ("only shade once; on expand, hide the callout label and show the content; on collapse, bring it back"): the label that names the section shows while it is closed, and the section alone, shaded once, while it is open.

*Given* the Files app shows the story map, its callouts closed, Delete Ticket's line labelled with the scenarios it opens  
*When* the Person presses the callout mark beside Delete Ticket  
*Then* Delete Ticket's scenarios show under its line, shaded once, and the label is hidden  
  *And* a second press closes them again and brings the label back

## Story: Follow Links And Callouts In A File

#### Scenario: Open a callout in place on a rendered page

Answered by the person on 2026-11-20 (round 3 of exploratory testing, r3-pixel-03 to 05): the Rendered view and the Source view both show callouts, and a callout is traversable as the graph tree is. The session answers each file's callouts (`session.file`, Open Linked Sections In Place in `switch_files_app_between_files_and_graph_story.test.md`); the page draws them: `space/guidance_panel/app/content-viewer/rendered-callouts.spec.ts`.

*Given* the Files app shows the story map rendered, its story *Add Book To Cart* linked to its scenario file, whose Given links the domain term *Book* to the domain model
*When* the Person presses the mark at the end of *Add Book To Cart*'s line
*Then* the scenario file shows under the story's line, rendered as a page and shaded once, headed by its file and lines
*When* the Person presses the mark at the end of the Given's line, inside it
*Then* the *Book* section of the domain model shows under the Given, one shade deeper
*And* a second press on a mark closes what it opened

#### Scenario: Open what a step observes, then an operation it calls, in place

*Given* the Files app has read the session's graph, and shows the story map rendered with Cross-file on
*When* the Person opens *Add Book To Cart*'s scenario in place, then the example its Given observes
*Then* the example's code shows under the Given, with a mark on each line that calls an operation the graph holds
*When* the Person presses one
*Then* that operation's code shows under the line that calls it

#### Scenario: Follow a link on a rendered page

Changed by the person's answer on 2026-11-20: a link to another file was left where it was, with nothing to follow.

*Given* the Files app shows the story map rendered
*When* the Person presses the link *Add Book To Cart*
*Then* the Files app opens the scenario file beside the story map, at the lines the link names
*When* the Person presses a link to a web page
*Then* the web page opens in a tab of its own and the Files app stays where it is

#### Scenario: Say what is not there for a link to a heading or a file that is missing

*Given* a scenario file links *Cart Line* to a heading the domain model does not have
*When* the Person views it, rendered or as source
*Then* the line's mark shows as missing, and opened it says *.context/domain-model.md has no heading #cartline-entity*
*And* pressing the link opens no file

#### Scenario: Show the callouts the file view's filters select

Answered by the person on 2026-11-20: which callouts show follows the file view's filters, the practices chosen and the graph's connectors. Changed the same day, in the third wave: the session decides it, by the filter that narrows the Knowledge Graph app's trees, and the page sends its filters with the read of the file and draws what comes back. What the session answers for each filter: Filter Callouts Like The Graph in `../switch-files-app-between-files-and-graph/switch_files_app_between_files_and_graph_story.test.md`. What the page sends, and that it reads its open files again when a filter changes: `space/guidance_panel/app/shared/files/file-callouts.spec.ts`, `files-page.spec.ts`.

*Given* the Files app shows a scenario file whose Given links the domain model, a file of DDD, and observes an example
*When* the Person turns DDD off
*Then* the Given's line no longer carries the callout into the domain model, in the rendered view and the source view alike
*When* the Person leaves *observes* out of the Knowledge Graph app's connectors
*Then* the Given's line no longer carries the example it observes

#### Scenario: Follow a link in the source view

*Given* the Files app shows the story map in the source view, *Add Book To Cart*'s line carrying its callout
*When* the Person presses the link's text with Ctrl held
*Then* the Files app opens the scenario file beside the story map, at the lines the link names
*And* Go to file on the open callout does the same

#### Scenario: Open a linked file beside the file it is linked from

Requested by the person on 2026-11-25: a scenario links each domain term to its class in a module's model file, and the story map links each story to its scenario file, so a person reads the two side by side. A linked file opens in a pane to the right of the file it was linked from; there are never more than two. The page: `space/guidance_panel/app/shared/files/files-page.spec.ts` (Open Linked File Beside The File), `rendered-callouts.spec.ts` (Open A Linked File At Its Heading); the walk: `open-files-in-files-app.story.ui_e2e_spec.py`.

*Given* the Files app shows *Add Book To Cart*'s scenario file rendered, whose Given links the domain term *Book* to the domain model
*When* the Person presses the link *Book*
*Then* the domain model opens in a pane to the right of the scenario, scrolled to the heading *Book <<Entity>>*
*And* each pane scrolls, takes comments and closes on its own
*When* the Person presses another link, in either pane
*Then* the file it names replaces the domain model in the right pane, and no third pane opens
*When* the Person closes the left pane
*Then* the file in the right pane is the one file open, at the heading its link named
*When* the Person chooses another file from the file bar while two panes show
*Then* it opens in the left pane, and the right pane keeps its file

## Story: Open Calls And Classes In Place

Requested by the person on 2026-11-16: "we are being too aggressive on the shading and double shading, e.g. the callout label then the actual callout content. On expand, hide the callout label and show the content; on collapse, bring it back. Only shade once." Only the page shows it: `space/guidance_panel/app/knowledge-graph/knowledge-graph-pane.test.tsx`.

#### Scenario: Label a call while it is closed

*Given* the Files app shows *order.py*, whose line 13 calls *cart.is_empty()*, after the Knowledge Graph app read checkout-flow's members
*When* the Person views *order.py*
*Then* line 13 ends with the label *▸ Cart.is_empty*, and nothing of *Cart.is_empty* shows under it

#### Scenario: Open a call in place of its label, shaded once

*Given* the Files app shows *order.py* with line 13 labelled *▸ Cart.is_empty*
*When* the Person presses the label or its mark
*Then* the lines of *Cart.is_empty* show under line 13, shaded once, without the marks the graph puts after each call
*And* the label is hidden
*When* the Person presses the mark again
*Then* the lines of *Cart.is_empty* close and the label comes back

#### Scenario: Open a call inside an open call one shade deeper

*Given* the lines of *Cart.is_empty* show under line 13 of *order.py*, and they call *Cart.items*
*When* the Person presses the mark beside that call
*Then* the lines of *Cart.items* show under it, one shade deeper

#### Scenario: Open nothing a comment or a docstring names

*Given* *order.py*'s docstring and a comment name the class *Cart*
*When* the Person views *order.py*
*Then* neither line carries a label or a mark

## Story: Open Any Edge In Place

Increment 3 sketch, 2026-12-09: "it needs to work properly for all edges in and across practices". Each node written on a file's lines carries one callout for each of its edges, of any kind and practice.

#### Scenario: Every edge of the node on a line opens in place

*Given* the story *Add Book To Cart* is written on its line of *.context/story-map.md*
*And* the story has scenarios in *add_book_to_cart_story.test.md*, is realized by *Cart.add*, and is shown on the *Cart* screen
*When* the Person opens *.context/story-map.md* in the Content Viewer

```realization
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the story's line carries callouts for its scenarios, *Cart.add* and the *Cart* screen
*And* each opens the node's lines in place under the line

#### Scenario: A relationship the graph's filter leaves out opens nothing

*Given* the graph's filter leaves out the realized by relationship
*When* the Content Viewer reads *.context/story-map.md* again

```realization
graph.set_filter(relationships=["scenarios", "shown on"])
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the story's line carries callouts for its scenarios and the *Cart* screen
*But* none for *Cart.add*

## Story: Follow A Callout Across Practices

#### Scenario: Following a callout selects its node for every pane

Increment 3 sketch, 2026-12-09: "the key is the above and integration with panel and other windows".

*Given* the Content Viewer is the parent pane
*And* the line of the story *Add Book To Cart* carries a callout for *Cart.add*
*And* the Class Explorer follows the parent
*When* the Person follows the callout

```realization
contentViewer.select(SelectionPath(stories, Add Book To Cart, realized by, Cart.add))
  -> session.select(path)
```

*Then* *cart.py* opens beside the story map at *Cart.add*
*And* the Class Explorer selects *Cart.add*

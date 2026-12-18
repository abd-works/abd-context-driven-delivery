---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

### Domain terms

- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++practice tree++ — one practice's nodes in the Knowledge Graph app, nested as the Graph app nests them, each practice collapsed until opened.
- ++relationship group++ — the nodes a node relates to by one kind of edge, such as the operations an operation invokes, shown as a child of the node.
- ++overlay++ — a pattern such as LERN laid over the session's practices, adding its own nodes and rules; the session holds the overlays chosen (`ticket.choose_overlays`).
- ++load step++ — the step the session's graph is on while it loads, as the Graph app shows it (`graph/query-progress.ts`).
- ++member++ — a class, operation or property the session's graph holds, with its text, from which the source view opens a call in place, in its own file or another.

> In steps: ++example++ names a row of a table below.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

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

### Domain terms

- ++Files app++ — the guidance page's File Explorer and Content Viewer panes beside the chat, which list the session's files the guidance panel chooses and show the open ones in the source view (`space/guidance_panel/app/file-explorer/`, `space/guidance_panel/app/content-viewer/`).
- ++file bar++ — the Files app's side bar: the listed files as a list or in their folders.
- ++Knowledge Graph app++ — the pane of its own on the guidance page that shows the practice trees of the session's graph, read from the session's checkout and narrowed to the session's areas and its filters, apart from the File Explorer.
- ++guidance selection++ — the stages, practices and format groups the session has selected, which the Files app's buttons and the chat bar's dots and chips show (`Session.guidance_selection`).
- ++node++ — a class, operation, story or other element the session's graph reads from a file, with the lines it covers.

> In steps: ++example++ names a row of a table below; ${field} is a column of the scenario's Examples.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#example-another-project) names it.

> Evidence: every scenario here was requested on 2026-11-15 and is Built on the file-manager branch (the Stories root, folder and scroll scenarios on 2026-11-15, from "why is story graph empty", "module would show multiple files" and "we should scroll to line of member if it's below the fold"), held by `space/guidance_panel/app/shared/files/files-graph.spec.ts` (the page), `story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/render-practice-graph-in-practice-explorer.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers), and `space/session/session_graph_spec.py` (the edges of the session's graph operations); none is walked in the browser yet.

## Examples

### checkout-flow files

| file | practice | format | changed on the branch |
| --- | --- | --- | --- |
| ++story map++ .context/story-map.md | Stories | markdown | yes |
| ++ticket code++ space/kanban/ticket.py | Clean Engineering | code | yes |
| ++board code++ space/kanban/board.py | Clean Engineering | code | no |
| ++information architecture++ harness/.context/information-architecture.drawio | UX | diagram | no |

### checkout-flow nodes

| node | type | file | lines |
| --- | --- | --- | --- |
| ++Ticket++ | class | ticket.py | 106 to 670 |
| ++Ticket.activate++ | operation | ticket.py | 460 to 465 |
| ++Ticket.close++ | operation | ticket.py | 538 to 555 |
| ++Board++ | class | board.py | 104 to 397 |
| ++Board.reread++ | operation | board.py | 286 to 289 |
| ++Delete Ticket++ | story | story-map.md | 315 to 319 |
| ++Clean Engineering++ | practice root | none | none |

## Story: Render Practice Graph In Practice Explorer

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Expand Practice Tree (Observed) | `GraphView.tsx` `TreeNode` |

#### Scenario: Each practice tree starts collapsed

*Given* checkout-flow's session reads its Stories and Clean Engineering files  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories and Clean Engineering practice trees show collapsed

#### Scenario: Opening a node shows one level of its children

Changed on 2026-11-22: the graph now records each class another class's operations create, call, or read (a `dependsOn` edge between classes), so Ticket, whose Ticket.delete is handed Board and calls Board.reread, shows a dependsOn group beside its operations, as every node shows its relationship groups (Follow Relationships Under Node In Files App). The group is one level of Ticket's children like its operations, and what it holds stays hidden until it is opened.

*Given* the Knowledge Graph app shows checkout-flow's graph with the Clean Engineering tree collapsed  
*When* the Person opens Ticket  
*Then* Ticket shows its operations, such as Ticket.activate and Ticket.close, and its dependsOn group, for the Board it depends on  
  *But* their own children stay hidden until they are opened

#### Scenario: Each node shows the mark of its kind

*Given* the Knowledge Graph app shows checkout-flow's graph with Ticket opened  
*When* the Knowledge Graph app draws the Clean Engineering tree  
*Then* Ticket shows the Graph app's class icon, a box with a line under its top, before its name  
  *And* Ticket.activate and Ticket.close show its operation icon, a pair of angle brackets, before their names  
  *But* no word naming a node's kind, such as class or operation, beside any of them

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do except for you're now selecting file(s)" |
| Graph app, Follow Relationships Under Node (Observed) | `graph.py` `Node.serialize` |

#### Scenario: An operation lists the operations it invokes

*Given* the Knowledge Graph app shows checkout-flow's graph with Ticket opened  
*When* the Person opens Ticket.delete  
*Then* Ticket.delete shows an invokes group holding Board.reread

#### Scenario: An operation lists its metrics, each with its value and its limit

Decided by the person on 2026-11-22: under a function, a class or a module the tree shows one group named metrics, beside the relationship groups, holding each fact a limit rule of Clean Engineering reads there, with its plain-English name, its value and its limit. The group shows in a project whose `.context/config.json` has a `code_measures` section. Browser test: `explore-graph-in-files-app.story.ui_e2e_spec.py`; what the group holds for each node type: `cdd_guidance/practices/clean_engineering/measures/metrics_group_spec.py`.

*Given* the Knowledge Graph app shows checkout-flow's graph with Ticket opened, in a project whose config has a `code_measures` section  
*When* the Person opens Ticket.delete and its metrics group  
*Then* the metrics group holds the lines of Ticket.delete, 5, with the limit 50  
  *And* the parameters Ticket.delete takes, 1, with the limit 3

#### Scenario: Selecting a related node opens the related node alone, in its own file

Decided by the person on 2026-11-20 (round 3 of exploratory testing, r3-lens-08): selecting a parent shows the parent in its file, where its children can be opened in place; selecting a child, including a member under a relationship group such as invokes, shows only the child, in the child's own file. The page had opened the node that holds the group instead, so a relationship could not be followed. Browser test: `explore-graph-in-files-app.story.ui_e2e_spec.py`; the page: `space/guidance_panel/app/shared/files/files-graph.spec.ts`.

*Given* Ticket.delete is selected and ticket.py is open  
*When* the Person selects Board.reread under Ticket.delete's invokes  
*Then* board.py opens at Board.reread  
  *But* ticket.py, which holds Ticket.delete, is no longer open

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "the actual file viewer is going to have a toggle that can switch from folder files and graph" |

#### Scenario Outline: The Knowledge Graph app shows the practice trees the session reads

*Given* the guidance page is open on {project}, whose checkout-flow session reads its Stories and Clean Engineering files  
*When* the Person opens the Knowledge Graph app  
*Then* the Knowledge Graph app shows the Stories and Clean Engineering practice trees  
  *And* they are the graph of {project}, whose class Ticket holds {ticket operations}

##### Examples

| example | project | ticket operations |
| --- | --- | --- |
| this checkout | the CDD checkout | Ticket.activate, Ticket.close and Ticket.delete |
| another project | ++another project++ | Ticket.close and Ticket.delete alone, not the CDD checkout's Ticket |

#### Scenario: The Stories tree holds the project's story map

*Given* the project's .context holds checkout-flow's story map  
  *And* an old story map is left in harness/.context/stories, from before maps moved to the project's .context  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories tree holds Delete Ticket, read from .context/story-map.md  
  *And* holds none of the old story map's epics

#### Scenario: The Stories tree holds a story the map holds from its story test in code alone

*Given* the session's format filter chooses only the code formats, so of checkout-flow's Stories files the session reads only Delete Ticket's and Restore Ticket's story tests  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders the story test sits in under story_tests  
  *And* Delete Ticket holds the scenario its story test holds  
  *But* no Restore Ticket, which only its story test holds and the story map does not

#### Scenario: A story map listed with a code story test keeps every epic of the map

Requested 2026-11-16: the Files app listed the project's story map with a code story test, and its Knowledge Graph app showed one epic of eleven, read from the story test alone, its stories sourced to the story test and the markdown scenarios' stories gone.

*Given* checkout-flow's story map holds Manage Tickets and Plan Releases, with Plan Releases' story Cut Release  
  *And* the session reads the story map with Delete Ticket's and Restore Ticket's story tests  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories tree holds Manage Tickets and Plan Releases, with Cut Release, read from the story map  
  *And* Delete Ticket is the story map's story, holding the scenario its story test holds  
  *And* holds no Restore Ticket, which only its story test holds, under Manage Tickets or anywhere else

#### Scenario: A story map listed in markdown and drawio is read once, from its markdown

*Given* the session reads checkout-flow's story map in markdown and in drawio  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories tree holds each story once, read from the markdown: when one thing is written in several formats, code is read before markdown and markdown before a diagram

#### Scenario: The Stories tree holds a story's scenarios listed in markdown

*Given* the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person opens the Knowledge Graph app  
*Then* Delete Ticket holds its scenario and its steps from the scenarios file

#### Scenario: A story listed only by its story map holds its scenarios

Requested 2026-11-16: "scenarios not rendering in graph". The Files app listed file-manager's story map but not its unchanged scenarios files, so every story arrived with no scenarios.

*Given* the session reads only checkout-flow's story map, .context/story-map.md  
  *But* not Delete Ticket's scenarios file under story_tests  
*When* the Person opens the Knowledge Graph app  
*Then* Delete Ticket holds its scenario and its steps, read from its scenarios file

#### Scenario: A story map listed with only markdown chosen holds no scenario only code holds

Requested 2026-12-01: "you only see things in the formats that are chosen": markdown shows the story map and its scenarios, never a scenario only a story test in code holds.

*Given* the session's format filter chooses only the markdown formats, and the session reads checkout-flow's story map and Delete Ticket's scenarios  
*When* the Person opens the Knowledge Graph app  
*Then* Delete Ticket holds the scenario its markdown holds  
  *And* none of the scenarios only its story tests in code hold

#### Scenario: A story map listed with only the diagram chosen holds the map alone

*Given* checkout-flow's story map is drawn in drawio beside its markdown  
  *And* the session's format filter chooses only the diagram formats, and the session reads the story map's drawio  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket  
  *And* holds no scenario

#### Scenario: A story map listed with code chosen holds its scenarios and its story tests

*Given* the session's format filter chooses the markdown and code formats, and the session reads checkout-flow's story map, Delete Ticket's scenarios and its story tests in code  
*When* the Person opens the Knowledge Graph app  
*Then* Delete Ticket holds the scenario its markdown holds and the scenarios only its story tests in code hold

#### Scenario: The Knowledge Graph shows what it is reading until its trees show

Asked by the person on 2026-12-16 ("need some kind of indication when a ui is loading that was weird"): after a reload the pane showed no entry and no sign for about 9 s, so loading could not be told from empty. The pane waits on the guidance panel's choice, then on the files the page lists, then on the read of its trees; each wait shows the shared load view (`LoadProgressView`) saying what it waits on. Page test: `space/guidance_panel/app/knowledge-graph/knowledge-graph-pane.test.tsx`.

*Given* the guidance page opens on checkout-flow's session, and the guidance panel has not yet answered its chosen stages, practices and formats  
*When* the Knowledge Graph pane shows  
*Then* the pane shows it waits for the guidance panel's choice  
  *And* once the panel has answered, it shows it reads the session's graph, with the time it has taken, until the Stories and Clean Engineering trees show  
  *But* the pane is never empty with no sign while it waits

#### Scenario: A tree read again for a new choice shows it is reading

*Given* the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees  
*When* the Person chooses another stage in the guidance panel  
*Then* the pane shows it reads the session's graph until the trees of the new choice show

#### Scenario: The Knowledge Graph stops waiting for a guidance panel that does not answer

From the review of card 41f445872b18 (2026-12-16): the pane said it waited for the guidance panel's choice for as long as the choice was missing, so a panel whose read failed, such as its graph filter read while the cdd server restarted, left the pane waiting for good, its own error hidden and nothing to press. 10 seconds is about as long as a person keeps their attention on a wait (Work Priority, level 3). The panel's own failure goes to the guidance panel's error icon and the chat that opened the page, never into the pane (the person, 2026-12-17: "fix errors SHOULD NOT DISPLAY IN KG OR ANY OF THE UI"). Page test: this story's `.story.ui.test.tsx`.

*Given* the guidance page opens on checkout-flow's session, and the guidance panel has not answered its chosen stages, practices and formats  
*When* 10 seconds pass with no answer from the guidance panel  
*Then* the pane stops showing it waits, and says the guidance panel has not answered its choice of stages, practices and formats  
  *And* it offers Retry, which asks the guidance panel for its choice again and shows the pane waits for it again  
  *And* when the guidance panel's last read failed, the pane draws no failure, and the failure shows on the guidance panel's error icon

#### Scenario Outline: A read of the trees that ends without trees says what happened

*Given* the Knowledge Graph pane reads checkout-flow's graph for the guidance panel's choice  
*When* the read {ends}  
*Then* the pane stops showing it reads  
  *And* it says {said}

##### Examples

| example | ends | said |
| --- | --- | --- |
| read fails | fails with the cdd server's error | nothing of the failure, which shows on the guidance panel's error icon with the server's error |
| read holds nothing | answers no tree | the session's graph holds no node of the chosen stages, practices and formats in the files the page lists |

#### Scenario: A read answered after a newer one never shows its trees

*Given* the Knowledge Graph pane reads checkout-flow's trees as it opens  
  *And* before that read answers, an edit of a node at the top of a practice has the trees read whole again  
*When* the read after the edit answers, then the read the pane opened with  
*Then* the pane shows the trees the read after the edit answered  
  *But* never the older trees the first read answered

#### Scenario: Trees read whole again after an edit stay shown while they are read

From the review of card 41f445872b18 (2026-12-16), which feared a whole read after an edit blanked the open tree behind the load view. It does not: the tree stays at the top and the load steps show under it, as the person asked on 2026-12-16 ("can we put the display log below the graph?"), so the load view stays whole rather than shrinking to one line. An entry left open is read again once the trees answer.

*Given* the Knowledge Graph pane shows checkout-flow's Stories and Clean Engineering trees  
*When* an edit of a node at the top of a practice has the trees read whole again  
*Then* the Stories and Clean Engineering trees stay shown while they are read  
  *And* the load steps show under them, with the time the read has taken, until it answers

#### Scenario: An edit while the pane shows no node of the choice asks for no trees again

*Given* the Knowledge Graph pane says the session's graph holds no node of the chosen stages, practices and formats in checkout-flow's files  
*When* a chat edits a node at the top of a practice in the session's graph  
*Then* the pane asks the cdd server for no trees again  
  *And* it still says the session's graph holds no node of the chosen stages, practices and formats

#### Scenario: The File Explorer's graph view shows it waits until its graph is read

*Given* the File Explorer shows its graph view while the page still lists checkout-flow's files  
*When* the files are listed and the graph of them is read  
*Then* the graph view says it reads the files the session lists, then that it reads the session's graph, until the Stories and Clean Engineering trees show  
  *But* it never says the graph holds no node of these files before the read answers

#### Scenario: Retry reads again only what the guidance panel is missing

From the review of card f85f9a81dfdc (card c7d58f31ef90, 2026-12-16): Retry read the whole session, the panes and where messages go again, and each press started another read of what the choice shows beside the one running. Retry reads again only what the pane still waits on (the session, its chosen stages and practices, its patterns, then what they show), one read at a time: a press while one runs waits on that one. Page test: this story's `.story.ui.test.tsx`, over the real guidance panel.

*Given* the guidance panel has read checkout-flow's chosen stages, practices and formats, but its read of what they show failed, and the pane says the panel has not answered  
*When* the Person retries twice before the guidance panel answers  
*Then* the guidance panel reads again what the chosen stages, practices and formats show, once, and reads nothing else again  
  *And* once that read answers, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees

#### Scenario: A new wait for the guidance panel gets its full 10 seconds

From the review of card f85f9a81dfdc (card c7d58f31ef90, 2026-12-16): the pane kept the mark of a wait that went overdue, so after the panel answered and the person opened another session, the new wait said at once that the panel had not answered. Each wait is timed from its own start. Page test: this story's `.story.ui.test.tsx`, over the real guidance panel.

*Given* the pane said the guidance panel had not answered, and the panel has answered checkout-flow's choice since  
*When* the Person opens another session in the guidance panel  
*Then* the pane shows it waits for the guidance panel's choice of the session opened  
  *And* it says the guidance panel has not answered only once 10 seconds more pass with no answer

#### Scenario: A failure the guidance panel has read past is not said

From the review of card c7d58f31ef90 (card 95738975cad4, 2026-12-16): the failure the pane says beside Retry was cleared only by a good read of what the choice shows, so a failed read of the stages and practices stayed said after that read answered. Each read clears the failure it said once its own answer is used; an answer dropped as older than the choice clears nothing. Page test: this story's `.story.ui.test.tsx`, over the real guidance panel.

*Given* the guidance panel's read of checkout-flow's chosen stages and practices failed, and its read of what they show waits on the cdd server  
*When* the guidance panel reads the chosen stages and practices again and they answer  
*Then* once 10 seconds pass with no answer of what they show, the pane says the guidance panel has not answered its choice of stages, practices and formats  
  *But* it does not say the failure of the read that has answered since

#### Scenario: Retry while the guidance panel reads the sessions asks for them once

From the review of card c7d58f31ef90 (card 95738975cad4, 2026-12-16): Retry with no session open read the sessions again beside the read or the open already under way, so a slow server was asked twice and the second answer could show another session over the one being opened. One read of the sessions at a time: Retry waits on the one under way. Page test: this story's `.story.ui.test.tsx`, over the real guidance panel.

*Given* the guidance page opens on checkout-flow's session, and the guidance panel's read of the sessions has not answered for 10 seconds  
*When* the Person retries  
*Then* the guidance panel waits on the read of the sessions under way and asks for the sessions no second time  
  *And* once the sessions answer, the guidance panel shows checkout-flow's session

#### Scenario: Retry reads the chosen stages and practices again when the guidance panel has none

From the review of card c7d58f31ef90 (card 95738975cad4, 2026-12-16): Retry with no stages and practices read did nothing, yet the pane started its 10 second wait again. Retry now reads them at once, or waits on the read of them under way, so one read runs at a time. Page test: this story's `.story.ui.test.tsx`, over the real guidance panel.

*Given* the guidance panel opened checkout-flow's session, but its read of the chosen stages and practices failed, and the pane says the panel has not answered  
*When* the Person retries  
*Then* the guidance panel reads checkout-flow's chosen stages and practices again at once  
  *And* once they answer, the pane reads checkout-flow's graph for the choice and shows its Stories and Clean Engineering trees

#### Scenario: The tree reads a node's file only when the node is opened

*Given* the session lists checkout-flow's ++story map++, ++Delete Ticket++'s scenarios and its ++ticket code++ and ++board code++, and its graph holds the story map and the kanban module's card  
*When* the Person opens the ++Knowledge Graph app++  
*Then* the Stories ++practice tree++ shows, with Delete Ticket's scenarios still not read  
  *And* the Clean Engineering ++practice tree++ shows, with the ticket code and the board code still not read  
*When* the Person opens the epic Manage Tickets, then its sub-epic Remove Tickets  
*Then* Remove Tickets shows ++Delete Ticket++, from the story map alone, with Delete Ticket's scenarios still not read  
*When* the Person opens ++Delete Ticket++  
*Then* Delete Ticket shows its scenario a ticket is deleted, read from its scenarios file  
  *And* the ticket code and the board code are still not read

#### Scenario: A node opens at once with every file of a large project listed

From card 789435d8660d (2026-12-17): the Knowledge Graph app sends every file the page lists with each node it opens, and again for each entry an edit reads again. On this repository (9,052 files listed) session.graph_branch took 5.5-9.9 s where the same branch with one file listed took 0.56 s, and the server log counted 139 calls of 10 s or more, every robot's edits waiting behind them. A py-spy profile put 78% of the time in looking up each listed file on the disk (Path.resolve), twice a call. 10 seconds is about as long as a person keeps their attention on a wait (Work Priority, level 3). The story test lists checkout-flow's files and 3,000 notes not on the disk, with no git; the heavy test session_graph_heavy_spec.py times the same call on a git project of 9,000 files, 4,300 of them not tracked yet (dataset a-project-of-9000-files-4300-untracked).

*Given* the session lists every file of a project of thousands of files, and the Knowledge Graph app has opened Ticket once  
  *And* it has opened Ticket again with only Ticket's code listed, noting each file it looked up on the disk  
*When* the Knowledge Graph app opens Ticket again  
*Then* Ticket shows its operations within 1 second on dataset checkout-flow-and-3000-listed-notes-not-on-disk  
  *And* none of the listed files is looked up on the disk again

#### Scenario: The Stories tree of a project with no story map holds the epics and stories of its story files

From the review of card c5129c25659d (card 789435d8660d, 2026-12-17): the trees leave a story's files to be read when the story opens, but a project with no story map takes its epics and stories from the folders and names of its story files, so those files must still give the tree its nodes. Stories names every story file for such a project (files_of_names), and the graph reads them when it opens, so the tree holds them. Domain story test: this story's .story.domain.spec.py.

*Given* checkout-flow's project holds no story map, only Delete Ticket's scenarios and its story test under story_tests/manage-tickets/remove-tickets  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories tree holds Manage Tickets, Remove Tickets and Delete Ticket, read from the folders and names of its story files  
  *And* Delete Ticket holds its scenario a ticket is deleted

#### Scenario: Files no practice reads never hold back a class's file

*Given* the page lists twelve notes in text files, which no practice reads, before checkout-flow's ticket.py, which holds Ticket, and the session's graph has read none of them  
*When* the Knowledge Graph pane reads its trees  
*Then* the read reads ticket.py, and the Clean Engineering tree shows Ticket  
  *And* the pane says no file is left not read yet, since the notes are files no practice reads

#### Scenario: A practice switched off reads no file for the trees

*Given* only Stories is switched on for checkout-flow, and the session lists its story map, its ticket code and its board code, which the graph has not read  
*When* the Person opens the Knowledge Graph app  
*Then* the Stories tree shows, and neither the ticket code nor the board code is read, since only practices switched off read them  
  *And* the pane says no file is left not read yet

#### Scenario: Coming back to the window reads no tree again

*Given* the Knowledge Graph app shows the Clean Engineering tree  
*When* the Person leaves the window and comes back to it  
*Then* the Knowledge Graph app reads none of its trees again, since only an edit moving the change log or a choice moving the guidance version changes what it shows

#### Scenario: After a restart the trees come from the saved graph

*Given* only Stories is switched on for checkout-flow, its graph was saved with its story map, and the cdd server started again since  
*When* the Person opens the Knowledge Graph app with the story map, the ticket code and the board code listed  
*Then* the Stories tree shows from the saved graph, without the graph being read whole again  
  *And* neither the ticket code nor the board code is read


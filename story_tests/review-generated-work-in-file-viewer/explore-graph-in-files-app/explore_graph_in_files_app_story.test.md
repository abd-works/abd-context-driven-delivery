---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Explore Graph In Files App <!-- id:ep-i33ekp -->

### Domain terms

- ++graph view++ — the Files app's file bar showing the practice trees of the session's graph, holding only the nodes of the files the file list would show.
- ++practice tree++ — one practice's nodes in the graph view, nested as the Graph app nests them, each practice collapsed until opened.
- ++relationship group++ — the nodes a node relates to by one kind of edge, such as the operations an operation invokes, shown as a child of the node.
- ++overlay++ — a pattern such as LERN laid over the session's practices, adding its own nodes and rules; the session holds the overlays chosen (`ticket.choose_overlays`).
- ++load step++ — the step the session's graph is on while it loads, as the Graph app shows it (`graph/query-progress.ts`).
- ++member++ — a class, operation or property the session's graph holds, with its text, from which the source view opens a call in place, in its own file or another.

> In steps: ++example++ names a row of a table below.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

> Evidence: every scenario here is Intended (requested 2026-11-15), except Expand Practice Tree In Files App, Show Graph Load Steps In Files App's load step scenario and Open Calls Across Files In Files App, Built on the file-manager branch on 2026-11-15, not walked, and held by `harness/files_app/app/files/files-graph.spec.ts` (the page) and `story_tests/review-generated-work-in-file-viewer/explore-graph-in-files-app/explore-graph-in-files-app.story.shared.py` replayed by its `.story.domain.spec.py` and `.story.server.spec.py` (the session's answers). Each brings in a Graph app story that is Observed in the Graph app (`.context/story-map.md`, Explore Graph In Graph App and Filter Graph In Graph App); the Files app has no graph view yet.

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

## Story: Expand Practice Tree In Files App <!-- id:st-7vjd68 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Expand Practice Tree (Observed) | `GraphView.tsx` `TreeNode` |

#### Scenario: Each practice tree starts collapsed <!-- id:sc-vh2cgr -->

*Given* the Files app lists checkout-flow's Stories and Clean Engineering files <!-- id:st-q3mx36 -->  
*When* the Person switches the file bar to the graph view <!-- id:st-s1i911 -->  
*Then* the Stories and Clean Engineering practice trees show collapsed <!-- id:st-xao1cj -->

#### Scenario: Opening a node shows one level of its children <!-- id:sc-s29435 -->

Changed on 2026-11-22: the graph now records each class another class's operations create, call, or read (a `dependsOn` edge between classes), so Ticket, whose Ticket.delete is handed Board and calls Board.reread, shows a dependsOn group beside its operations, as every node shows its relationship groups (Follow Relationships Under Node In Files App). The group is one level of Ticket's children like its operations, and what it holds stays hidden until it is opened.

*Given* the Files app shows checkout-flow's graph with the Clean Engineering tree collapsed <!-- id:st-4yxv74 -->  
*When* the Person opens Ticket <!-- id:st-1844zu -->  
*Then* Ticket shows its operations, such as Ticket.activate and Ticket.close, and its dependsOn group, for the Board it depends on <!-- id:st-6r0f1h -->  
  *But* their own children stay hidden until they are opened <!-- id:st-xcymor -->

#### Scenario: Each node shows the mark of its kind <!-- id:sc-qsr11d -->

*Given* the Files app shows checkout-flow's graph with Ticket opened <!-- id:st-oh5pim -->  
*When* the Files app draws the Clean Engineering tree <!-- id:st-6f52zf -->  
*Then* Ticket shows the Graph app's class mark <!-- id:st-px8fxh -->  
  *And* Ticket.activate and Ticket.close show its operation mark <!-- id:st-rhsv6c -->

## Story: Follow Relationships Under Node In Files App <!-- id:st-rjajgp -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do except for you're now selecting file(s)" |
| Graph app, Follow Relationships Under Node (Observed) | `graph.py` `Node.serialize` |

#### Scenario: An operation lists the operations it invokes <!-- id:sc-dkvhcq -->

*Given* the Files app shows checkout-flow's graph with Ticket opened <!-- id:st-v8n7xh -->  
*When* the Person opens Ticket.delete <!-- id:st-shqngp -->  
*Then* Ticket.delete shows an invokes group holding Board.reread <!-- id:st-tot3kk -->

#### Scenario: An operation lists its metrics, each with its value and its limit <!-- id:sc-0tpex3 -->

Decided by the person on 2026-11-22: under a function, a class or a module the tree shows one group named metrics, beside the relationship groups, holding each fact a limit rule of Clean Engineering reads there, with its plain-English name, its value and its limit. The group shows in a project whose `.context/config.json` has a `code_measures` section. Browser test: `explore-graph-in-files-app.story.ui_e2e_spec.py`; what the group holds for each node type: `cdd_guidance/practices/clean_engineering/measures/metrics_group_spec.py`.

*Given* the Files app shows checkout-flow's graph with Ticket opened, in a project whose config has a `code_measures` section <!-- id:st-jrf1ba -->  
*When* the Person opens Ticket.delete and its metrics group <!-- id:st-ve8xes -->  
*Then* the metrics group holds the lines of Ticket.delete, 5, with the limit 50 <!-- id:st-kly4ji -->  
  *And* the parameters Ticket.delete takes, 1, with the limit 3 <!-- id:st-bsf099 -->

#### Scenario: Selecting a related node opens the related node alone, in its own file <!-- id:sc-ryspfz -->

Decided by the person on 2026-11-20 (round 3 of exploratory testing, r3-lens-08): selecting a parent shows the parent in its file, where its children can be opened in place; selecting a child, including a member under a relationship group such as invokes, shows only the child, in the child's own file. The page had opened the node that holds the group instead, so a relationship could not be followed. Browser test: `explore-graph-in-files-app.story.ui_e2e_spec.py`; the page: `harness/files_app/app/files/files-graph.spec.ts`.

*Given* Ticket.delete is selected and ticket.py is open <!-- id:st-a170kw -->  
*When* the Person selects Board.reread under Ticket.delete's invokes <!-- id:st-tyksss -->  
*Then* board.py opens at Board.reread <!-- id:st-7xyuqo -->  
  *But* ticket.py, which holds Ticket.delete, is no longer open <!-- id:st-44pyat -->

## Story: Filter Graph By Node Type And Connector In Files App <!-- id:st-pupww7 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "graph filtered like file filter is" |
| Graph app, Filter By Node Type, Filter By Connector, Select All Or No Filter Choices (Observed) | `Graph.filter_choices`, `Filter._on_relationship`, `FilterView.tsx` |
| person's decision, 2026-11-16 | The file list stays the one file filter. A node filter is a different filter, on the graph's nodes, and it extends the file filter rather than replacing it: both apply, the node filter only narrows the nodes of the files listed and never brings back a file the list leaves out. |
| user request, 2026-11-16 | "Collapse the graph filters by default — let users expand if they want them." |

#### Scenario: The node filter starts collapsed behind one Filters toggle <!-- id:sc-fyec3d -->

> Requested 2026-11-16, not walked.

*Given* the Person never opened the graph view's filters in this browser <!-- id:st-cmoxlg -->  
*When* the Person switches the file bar to the graph view <!-- id:st-5v8nfl -->  
*Then* the graph view shows one closed Filters toggle above the practice trees <!-- id:st-5shs3n -->  
  *But* not the node type, connector and rule lists or the Violations switch, so the trees get the space <!-- id:st-k53cic -->

#### Scenario: Pressing Filters opens the node filter, and the browser remembers it <!-- id:sc-42ac2h -->

*Given* the graph view shows its Filters toggle closed <!-- id:st-z6t83l -->  
*When* the Person presses Filters <!-- id:st-nfb6w2 -->  
*Then* the node type, connector and rule lists and the Violations switch show above the trees <!-- id:st-86j7wv -->  
  *And* the graph view opens with them shown the next time this browser opens it, until the Person presses Filters again <!-- id:st-qfzkw0 -->

#### Scenario: Choosing a node type keeps only those nodes <!-- id:sc-l8j6d7 -->

*Given* the Files app shows checkout-flow's graph with Clean Engineering on <!-- id:st-sj9rhs -->  
*When* the Person filters the graph to operations <!-- id:st-dgl1rm -->  
*Then* the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread <!-- id:st-5k2nr5 -->  
  *And* the connectors and rules offered narrow to the ones operations carry <!-- id:st-11lw16 -->

#### Scenario: Choosing a connector keeps the nodes on that edge <!-- id:sc-whpnf2 -->

*Given* the Files app shows checkout-flow's graph filtered to operations <!-- id:st-f2hojy -->  
*When* the Person filters the graph to the invokes connector <!-- id:st-5odmg4 -->  
*Then* the tree holds Ticket.delete and Board.reread <!-- id:st-svfegv -->  
  *But* not Ticket.activate or Ticket.close, which invoke none of the operations listed <!-- id:st-himdmg -->

#### Scenario: A node filter narrows only the files listed <!-- id:sc-vtad9g -->

*Given* the Files app lists ticket.py but not board.py <!-- id:st-ot3qqx -->  
*When* the Person filters the graph to operations <!-- id:st-ziuc7e -->  
*Then* the Clean Engineering tree holds Ticket.activate, Ticket.close and Ticket.delete <!-- id:st-gyof62 -->  
  *But* not Board.reread, whose file the list leaves out <!-- id:st-rzvhi9 -->

#### Scenario: Changing the file list keeps the node filter <!-- id:sc-zm0ftr -->

*Given* the graph is filtered to operations and the Files app lists ticket.py alone <!-- id:st-qzuy5q -->  
*When* the Person lists board.py too <!-- id:st-oja4tf -->  
*Then* Board.reread joins the Clean Engineering tree <!-- id:st-7lbwdm -->  
  *And* the graph stays filtered to operations <!-- id:st-q3xfde -->

#### Scenario: None clears a filter list <!-- id:sc-8hmeuk -->

*Given* the graph is filtered to operations <!-- id:st-j6v8i7 -->  
*When* the Person clears the node types with None <!-- id:st-qwz9um -->  
*Then* the graph view holds every node of the files listed again <!-- id:st-sgxr8p -->

## Story: Apply Pattern Overlays In Files App <!-- id:st-kdfgq4 -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Apply Pattern Overlays; chat bar, Choose Graph Overlays | `ticket.choose_overlays`, `overlay-choices-client.ts` |

#### Scenario: The graph view shows the overlays the session chose <!-- id:sc-a1weep -->

*Given* checkout-flow's session has the LERN overlay chosen on the chat bar <!-- id:st-0lnkxg -->  
*When* the Person switches the file bar to the graph view <!-- id:st-m4o31s -->  
*Then* Ticket in ticket.ts carries LERN's Domain tier rules among its rules <!-- id:st-uxjg61 -->  
  *But* Ticket in ticket.py carries none, since LERN applies only to TypeScript <!-- id:st-tfidcy -->

#### Scenario: An overlay taken off leaves the graph view <!-- id:sc-722eyt -->

*Given* the Files app shows checkout-flow's graph with LERN applied <!-- id:st-1tv0cs -->  
*When* the Person takes LERN off the session <!-- id:st-alb91a -->  
*Then* the LERN rules on Ticket in ticket.ts leave the graph view <!-- id:st-c09guu -->  
  *And* the chat bar's LERN chip shows off <!-- id:st-jjl7ca -->

## Story: Show Graph Load Steps In Files App <!-- id:st-y4mpbb -->

### Evidence

| Source | Note |
|--------|------|
| user request, 2026-11-15 | "we basically ingest all of the stories and functionality that the Graph application can do" |
| Graph app, Show Load Steps While Loading, Copy Load Failure For Agent (Observed) | `graph/query-progress.ts`, `server.ts` `diagnosis` |

#### Scenario: The graph view shows the step the load is on <!-- id:sc-oihewe -->

*Given* checkout-flow's graph is not loaded yet <!-- id:st-qhtlap -->  
*When* the Person switches the file bar to the graph view <!-- id:st-0opx8s -->  
*Then* the graph view shows the load step the cdd server reports and how long it has run <!-- id:st-rvb0ba -->  
  *And* shows the practice trees once the load ends <!-- id:st-1i8mn6 -->

#### Scenario: A failed load shows the server's reason, ready to copy for the chat <!-- id:sc-uinx39 -->

*Given* checkout-flow's graph fails to load <!-- id:st-b7ep5a -->  
*When* the Person switches the file bar to the graph view <!-- id:st-izpd0a -->  
*Then* the graph view shows the server's reason and its traceback instead of loading forever <!-- id:st-jxq680 -->  
  *And* offers a copy of them for the chat <!-- id:st-don9qt -->

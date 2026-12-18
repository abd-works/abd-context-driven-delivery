# Grill Answers

### Graph-fixes increment: complete graph-first architecture

The new increment makes the knowledge graph the one source: every change to it is one delta, previewed, recorded and saved into a split saved graph (record-every-change-to-the-graph.md), and every view reads its links from the graph's edges (consistent-linked-model-rendering-across-formats.md). Increment 4, Draw Linked Models On The Canvas, moved to the bottom of .context/thin-slice.md (main 87ee9c5e0); its diagram-artboard stories stay there. Placement of new stories is settled by drafting and reviewing the increment file, not by asking.

### Increment 3: generated base UI code is parts

The installer (harness/installation TypeScriptViews) generates each data field and each operation control of a node as its own component, so a UI's hand-written view places only the parts it needs; today's whole-section {Object}ViewGenerated stays as one composition of those parts. Node events and typed facts and edges were not chosen (2026-12-08).

### Increment 3: base edits through a generated base client

ModelNode (harness/graph/model_node.py) is annotated so the installer writes ModelNodeClientGenerated with the base edits (rename, change a field, delete, move before, add under); every practice node's client extends it as the Python classes do (Story : CodeHeld : ModelNode), and the base edit controls are generated once.

### Increment 3: a UI's events call the domain operation only

Selecting or dragging a node calls only the domain operation through its generated client (Session.select, node.moveBefore, parent.addUnder); the page keeps nothing and every pane reads again on Session.after (cdd_architecture view-state-lives-in-the-domain).

### Increment 3: generated client and base UI code go in the practice's client/

A practice's generated client and base UI parts are written directly to its client/ folder, a peer of its domain (model/), with each app a folder inside it (client/story_editor, client/story_explorer, client/knowledge_graph, client/content_viewer); no ui/ and no base/ folder (the person, 2026-12-08: "like 2 but we don't need a ui folder, add other apps to client").

### Increment 3: the graph filter and show rules live on the session's Graph

Graph.filter (node types, relationships, overlays, today FilterSelection in the browser) and Graph.show_rules are one per session, set through the Graph's generated client, so every pane and the agent read the same. Show rules only says whether violations are drawn; RulesCollection and Rule.turn_on still choose which rules count. The practices stay on the GuidanceSelection.

### Increment 3: open nodes live on the Pane

Pane.open_nodes with open and close operations: each pane remembers its own expansion across reloads, and a parent's selection still opens the path to the selected node in the panes that follow it. Pane is on the graph-fixes branch (harness/panes), not yet on main.

### Increment 3: the Knowledge Graph draws each node's generated whole view

The Knowledge Graph Explorer draws each node with the generated whole view at the root of its practice's client/ (StoryViewGenerated from stories/client/), else ModelNodeViewGenerated; there are no hand-kept practice graph views and no client/knowledge_graph folders (the person, 2026-12-08). How the explorer finds a node type's view is still open, marked ? in the sketch.

### Increment 3: Session.selection is the parent's node and the path to it

Session.selection holds the node a person is on and the path taken to reach it: practice -> node -> edge -> node, the edge crossing practices or not. Only the parent pane sets it; it does not matter which pane clicked. A pane with sync off ignores it; a synced pane, another pane the parent, selects the node of its own practice on the path and opens it with all its children, and with filter to parent on shows only that node (the person, 2026-12-08).

### Increment 3: a following pane takes the deepest node of its practice, else clears

When several nodes on the parent's selection path are of a synced pane's practice, the pane follows the deepest, the last on the path. When none is, the pane selects nothing and closes every open node, so no connection is shown where none exists (the person, 2026-12-08).

### Increment 3: track changes in git, one commit per accepted pass

Git is the one record of change: when the person accepts a pass, it is committed once, its message ending with trailers that name the chats (Cdd-Chat), the CDD tools used (Cdd-Tool) and each context file's changed line ranges (Cdd-Change), built from the session log and git diff. An agent reads them with git log --format=%(trailers), and git revert undoes a pass whole. No per-change commits, since the viewer marks what is uncommitted; a hidden refs/cdd/changes ref is the fallback if one edit inside a pass must be reverted (the person, 2026-12-09).

### Increment 3: every action's pass is tracked, and corrections apart

A pass is one action's work. A multi-turn action's pass (sketch, iterate) is committed when the person accepts it; a single-turn action's (generate, render, satisfy, repair, document) when the next action starts, before it writes, so the viewer shows it until then. A correction ("don't do that, do this") commits the corrected pass as it was, then the fix as its own commit with Cdd-Correction (the person's words) and Cdd-Corrects (the corrected commit); every record names its action in Cdd-Action (the person, 2026-12-09).

### Increment 3: operations find what their object holds

A second pass took out information handed to operations that the domain already holds: Pane.follow reads the Session's selection itself; Pane.select decides whether a selection goes to the Session (only the parent's does); Pane.trees applies the pane's open nodes, selection and filter to parent, so no view combines them; Session.commit_pass finds the pass's files, its action and the commit it corrects (the person, 2026-12-09).

### Increment 3: corrections are recorded in git only, as their own increment

corrections.log and the git trailers were two records of the same thing; git is kept. A correction's fix is its own commit with Cdd-Correction (the person's words, passed in since nothing else holds them) and Cdd-Corrects (the corrected commit). corrections.log goes, and the learning-from-corrections rule keeps only its fix-at-the-source half. Track Changes becomes a separate increment, Track Changes In Git, when the thin slice is planned (the person, 2026-12-09).

### Increment 3: the Content Viewer is a refactor onto graph edges, the Pane and the panel

The Content Viewer works; the refactor replaces its three callout paths (SessionFile.callouts for markdown links, .steps for story test steps, .reaches via LinesReached for invokes and dependsOn) with one NodeCallout per graph edge of any kind in or across practices, filtered by Graph.filter. Its page state (files-state.ts reads, linked, moreFiles, collapsedFiles, openAnchor, graph.selected) moves to the Pane, Graph.show_rules and the Session's selection, so it follows the guidance panel and the other windows like every pane (the person, 2026-12-09).

### Increment 3: SessionFile is renamed FileGeneratedFromGraph

SessionFile (space/session/files/session_file.py) becomes FileGeneratedFromGraph: the file as the session's knowledge graph gives it, with its nodes' folds, edges and violations. Renamed with every caller, its tool and its generated SessionFileData in one pass, with no alias (the person, 2026-12-09).

### Increment 3: comments are their own module, typed by what they attach to

space/session/comments/ takes FileComments out of space/session/files as Comments (tools comments.*). The abstract Comment (text, state, sending to a chat) has three subtypes: LinesComment (today's FileComment, for files no practice reads), a new NodeComment on a graph node or edge found by its SelectionPath, and SubjectComment (violations, tickets). Any pane draws them through NodeCommentsView; whether CanvasComment shares the node lookup is open (the person, 2026-12-09).

### Increment 3: the Story Editor and Story Explorer are refactors that drop their page models

The Story UI (cdd_guidance/practices/stories/app) moves to stories/client/story_editor and drops StoryMapClient (a subclass of StoryMapClientGenerated), the *OnPage node model, StoryMapApi and its useState/localStorage view state, drawing use{Object} and Pane state instead; a card clicked selects through the Pane instead of sending the chat open_file. The Story Explorer leaves the canvas's explorer.dc.html as a pane reading the live graph, its hash/localStorage sync replaced by Session.selection and its class cards moved to the Class Explorer (the person, 2026-12-09).

### Increment 3: increments, scenarios, edits shown, and the UX Mockup pane

Increments are a second view down the increment tree, not a toggle. Whether scenarios show is the guidance panel's stage filter (Specification). shownEdits goes: once saving is fixed, an edit answers fast enough. The Story Explorer is its own pane, linked to the UX by parent and child sync. A UX Mockup pane frames the design canvas and translates sync to the canvas's JavaScript and back; better still, the generated canvas carries that sync itself. If the canvas can't be housed, it may need its own window (the person, 2026-12-09).

### Increment 3: a generic node editor in the Knowledge Graph

The Knowledge Graph gains a generic node editor: for any node, add the children and set the properties its practice's model/schema.yaml allows (NodeSchema), through ModelNode.add_child and set_property, which carry out the practice's own type-safe operations and refuse anything else. Every UI edit — Knowledge Graph, Story Editor, Story Explorer — uses these node operations, never a file write. This waits for the saving fixes and the JSON refactor of how the graph is written through MCP tools (the person, 2026-12-09).

### Increment 3: Add Child To sits on the node hierarchy

Structural edits (Add Child To, with the child types the node's schema allows; rename; remove) sit on each entry of the node hierarchy (NodeGraphView, and the Story Editor's and Story Explorer's hierarchies). The detail view, NodeEditorView, holds only the node's allowed properties (the person, 2026-12-09).

### Eval and improvement loop: what it covers

The person, 2026-12-15: one loop covers hard deterministic code (layout), deterministic tools (rules, node editing), guidance (practice markdown, robot briefs), and how guidance is delivered (always-loaded, injected, re-injected). Robot brief changes go through the loop like any guidance change. Themes to root-cause: premature completion, ignoring architecture context, slow brittle processes, ignoring UX inputs, inefficient agent and robot use (60% of 923 robot runs stopped not done; median 240k tokens), and essential guidance crowded out. See .sessions/_backlog/corrections/eval-and-improvement-analysis.md sections 7 and 7a.

### Prose rules and coded rules

The person, 2026-12-15: a prose rule is guidance text the agent reads and may ignore (.claude/rules/, practice markdown, AGENTS.md, robot briefs); a coded rule is a deterministic check (a graph-checked practice rule, a scanner, a spec, a hook, a tool's refusal). A fix goes to a coded rule or hook first, then the tool, and a prose rule only when no code can decide, paired with a coded rule where possible. See .sessions/_backlog/corrections/eval-and-improvement-analysis.md.

### What a regression case is

For deterministic code and tools (layout, coded rules, node editing), a regression is any code quality measure, performance measure, layout score or scanner violation count getting worse against the last commit, read from the per-commit measures in harness/metrics; no case is written by hand. For guidance (prose rules, briefs, prompts), a regression case is a golden output: a fixed starting input with the output the person accepted, and a new run is compared with it by code checks first, then a calibrated judge. See .sessions/_backlog/corrections/eval-and-improvement-analysis.md section 3 and MVP step 4.

### A wrong fix shows as measures getting worse, for every kind of change

Deterministic code and tools: code quality, performance, layout scores or scanner violations get worse against the last commit. Guidance: its run measures get worse (completion rate, reopens, interruptions, seconds and tokens per card), the code written under it gets worse on the same per-commit measures, or a golden output stops matching. See the section 3 table in .sessions/_backlog/corrections/eval-and-improvement-analysis.md.

### One history and one set of code measures for every kind of change

Guidance lives in the repository, so a guidance version is a commit; all three kinds keep their measures in the per-commit store (harness/metrics) and are compared with the last commit the same way. Code quality, performance and scanner violations apply to all three; for guidance they measure the code written under it. What differs is in the section 3 table of .sessions/_backlog/corrections/eval-and-improvement-analysis.md: each kind's own extra measures, the real case kept from a failure, how many runs prove a fix, and where the fix goes.

### Run records live beside the card archives

Robot run records move from ~/.claude/cdd-chats/<chat>/robot-runs.jsonl into .sessions/<session>/queue-archive/ beside the card archives, committed, so they travel with the session's branch and join across machines and robots; nothing of CDD's own is kept under ~/.claude (the person, 2026-12-16). The card id joins archive, runs, commits ("card <id>") and per-commit measures; git needs nothing more. The log is written by tools/prompt_queue/prompt_queue.py (Bot.record_run, Queue.robot_runs).

### A run record keeps a transcript digest, not the transcript

Robot transcripts are too big to commit (2,270 files, 5.8 GB, median 1.7 MB, largest 96 MB on 2026-12-16), and Claude Code deletes old ones on its own. A run record points to its transcript and keeps a digest of a few kilobytes written when the run ends: tool calls with seconds, files read and written, errors, tokens, final report. Only a golden-output case keeps its whole transcript, compressed. Card archives and run records are small: about 8.5 MB of archives and 182 KB of run lines in all so far.

### What a run is, and what error analysis reads

A run is one robot, or the lead chat, working one card from start until it stops; a card often has several (980 runs over 567 cards by 2026-12-16, up to 29 on one card). Runs are recorded and scored; error analysis reads a card with all its runs, since premature completion and retries show only across runs. Steps are lines in a run's digest; sessions group cards. The lead's own work on a card must be recorded as a run too.

### A run ends at a stop, and the stop reason is recorded

A run is every turn of a robot or the lead chat on one card until it stops: done, waiting on a decision, failed, interrupted by the person, or ran out (context, time limit, robot gone). The reason is kept as why_stopped on the run record; an interruption is the strongest correction signal and carries what the person said. The next run starts where the last stopped.

### Context use is a failure dimension of its own

Separate from guidance (how to work), context use asks whether the project's own context reaches the work: story map and scenarios, session brief requirements and constraints, module cards and decision records, existing screens, mockups and code, the knowledge graph, and the context of the person's ask (why, and what was already decided). Its categories: upstream fidelity not used downstream, brief half ignored, existing screens and code not reused, a change not carried to every place, the ask's context lost, architecture context not reached. Measured by context coverage (scenarios with linked tests, screens linked to mockups, copied blocks across UIs) and repeated corrections. See section 7 of .sessions/_backlog/corrections/eval-and-improvement-analysis.md.

### Failure categories are general, not per practice

A failure category names how work goes wrong whatever the practice; practice cases (scenarios to tests, mockup to screen) are examples of it. Context use's categories: earlier work not used, existing work not reused, a change not carried to every place, requirements and constraints not met, the context of the ask lost, decisions and design not followed. Their fixes are general too: one coded rule that every node links to its node at the fidelity before, and generate handing the agent those nodes and existing nodes of the same kind.

### One category for context not carried through the knowledge graph

"Context not carried across practices, fidelities and formats" covers every knowledge-graph case: earlier fidelity's work not used, existing work rebuilt, a change not made everywhere the graph links it, one format changed and not the others. Context use keeps three other categories that are not graph content: requirements and constraints not met, the context of the ask lost, decisions and design not followed.

### Guidance missing what the agent needs to know

A guidance quality category: the guidance never tells the agent a fact about its work, so it acts on a wrong picture. Example: the agent did not know the story tests held more detail than the scenario markdown, and wrote markdown that conflicted with them. Fix order: an alignment check reporting conflicts between a node's formats, generate reading every format before writing, then a prose line saying which formats may hold more detail. It sits beside context not carried across formats: the guidance gap is why the context was not carried.

### Failure categories are candidates until MVP 1 counts them

No category is accepted because someone named it. MVP 1 reads 20 to 50 cards without the list, names each failure, then groups the names; a category stays only if at least 3 cards in the sample show it. The symptom and the cause are tagged separately, and the cause gets its dimension only after root-causing. Section 7 of .sessions/_backlog/corrections/eval-and-improvement-analysis.md grades each candidate's evidence today and lists the overlaps to settle.

### Every interruption counts as a correction for now

MVP 1 counts every interruption by the person as a correction, with no correction-or-new-work kind (the person, 2026-12-16). It overcounts by about a third (about 65% of messages after an interruption are corrections), but the same way every week, so trends hold. Typed corrections outside an interruption are still found by the classifier.

### Interruptions are classified where the words tell, counted as corrections where they do not

Correcting the earlier answer: each interruption is labelled a correction or not from the person's next message when that message makes it clear, and only an interruption whose words cannot tell counts as a correction by default (the person, 2026-12-16). The converter (.sessions/_backlog/corrections/research/convert_runs.py) ties each interruption to the lead run and card it happened in and lists it with its words for labelling; labels are kept in interruption-labels.json beside it.

### Older correction and improvement mechanisms are retired, with no leftovers

Phase 3 of MVP 1 removes /repair and /verify_fix, corrections.log and its rule, the session-log notes, the handoff's corrections document, robot-runs.jsonl under ~/.claude and the planned Cdd-Correction commits, each in one pass with its specs, registrations, installed skills and every mention, once phase 1's replacement records. The list is in .sessions/_backlog/corrections/eval-and-improvement-analysis.md, Phase 3.


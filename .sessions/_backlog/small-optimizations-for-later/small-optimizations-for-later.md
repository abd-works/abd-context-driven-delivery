# Small optimizations for later

The person, 2026-12-15: small optimizations go here, such as tests that only just miss their limits and waits right after a server restart. "Not that we won't do it, but I want the important stuff done first." Start this only when the important work is done.

What belongs here: an overrun that stops nobody's work. What does not: anything that loses or wrongly shows a person's content, and a wait of 10 seconds or more in common use on a server that has been running a while. Those are fixed at once.

**Only after a restart, or on the first read of a repository**
- The first check of a whole repository takes about 3.5 minutes.
- board.show took 40 and 68 seconds, at worst 245, while practices were loading. It is being checked whether this happens only after a restart; if it also happens on a running server, it is fixed now and leaves this list.

**The board while a worktree is being removed**
- board.show failed with PermissionError on a story test file of a worktree another chat was removing (2026-12-15, C:\dev\abd-cdd-kanban-planning-practice, read from space/kanban/ticket.py, _has_files). Opening the board again once the worktree is gone works. Wanted: the board opens anyway and leaves out the file it cannot read.

**Rare cases of a file edited by hand, to triage later** (the person, 2026-12-15: hand edits are the exception, and AI can repair one)
- A person's comments on a domain event's properties are erased by domain-event.set_payload, and an event listed with extra words beside its name keeps its old name or consumer after a change. Domain design pushes what already works; what is left stays here.
- An old draw.io drawing saved over CDD's edits: the edits leave the drawing and nobody is told. The markdown keeps them, and rendering the drawing again should put it right (not run). tools/drawio_viewer/drawio_viewer.py line 160 writes the file without checking whether it changed since it was opened. 115 drawings could meet it; no record of it happening.
- After a hand save of a code file, domain-class.new_member on its classes is refused until graph.refresh, and the message does not say so.
- ooad-class.remove through the code file also takes out words a person just wrote in that class, without saying so. No record of it happening.
- A shared example is refused when a story test has a scenario its scenarios file lacks: 2 stories (2ddc36cd2d89).
- scenario.rename_column where an outline has two example groups with the same columns, and `{held}` in a step's own table: no outline has either (874de10e2837).
- story.write_missing_scenarios in TypeScript for a scenario with a Background of its own: no scenario has one (ff425e327432).
- A step a person reworded by hand in a scenarios file the server has not read yet, then renamed by step.rename: the new words replace theirs with nothing said. Catching it means comparing with git's copy.
- On a real server, taking out a DDD repository's last `accesses` link is accepted, where it should be refused; validate reports it later. SchemaRules.current_stage (harness/graph/schema_rules.py line 270) is 0 for an edit, so a link required from the model fidelity on is not yet due.
- The domain event tools answer with a short `read_path` (`order-taken`) the next call refuses; the refusal gives the right one. No real domain document here writes an event.
- A step renamed in a browser test written with `test.step` is not written to the test, and nobody is told. No story test here is written that way.
- Drawing a class whiteboard again behind an edit takes 33 to 41 seconds at worst, after the edit has answered. This repository keeps no class whiteboard.
- Rules a whole class keeps, in a class card's **Invariants** list, have no tool that edits one alone: 22 rules on 6 cards. Goes with the words around the nodes, below.

**Calls over their limit but under 10 seconds** (server log, 2026-12-15)
- graph.batch of 1 to 11 edits: 2 to 9 seconds, limits 1 and 3 seconds.
- ooad-class.rename of a class named in 16 files: 7.5 seconds, limit 5 seconds.
- A batch of 13 class edits takes 7 seconds, one of 5 takes 5, after the fixes of 2026-12-15 (22cbc5aa2, 7a6509146). Most of what is left: when a member gets another name, the graph reads each card and file that names the old one and then the edited card again, 2 to 4 seconds (ClassReferences.cards_read and CardCalls, Clean Engineering).

**Cases no real code holds, or one or two places do** (counted 2026-12-15)
- Moving a module neither rewrites nor names a Python import continued with a backslash, or written on the line of its `if`. None in real code.
- Renaming or editing an example of an outline tested in both Python and TypeScript leaves the TypeScript file waiting or on the old name. One real outline.

**Renaming a member whose name is used in more than 100 files**
- CodePlace.line takes about 49 seconds and Graph.reads over 75, at 410fc1ca1. An ordinary member takes 6 to 8.

**Move common graph logic out of the practices and into the knowledge graph** (the person, 2026-12-15: put on the Backlog; larger than the rest of this list)
- Remembering what things were called before an edit is common graph logic. Today the graph keeps the old name of the node edited, and asks each practice for the others (`names_before_edit` in harness/graph/persistent_node.py), which answers nothing unless the practice fills it in. A forgotten case then fails without saying so. Wanted: the graph takes the picture from before every edit itself, and a practice only says how its format writes a name.
- A file changed by hand on the same words as an edit is handled three ways: Class tools wait and tell the person once, Stories refuses, DDD refuses and names no way out. Wanted: one way, in the graph.
- The check after a write that names each line still holding the old name exists for domain events only (EventMentions, cdd_guidance/practices/ddd/model/event_mentions.py). Wanted: in the graph, for every kind.
- By a pattern search, not by reading each function, about 17% of the practices' function lines (8,700 of 50,000) handle graph nodes, places or file lines: Stories 17%, Clean Engineering 14%, DDD 31%, UX 14%, BDD 26%. Some of it belongs to the practices.
- What a first look found (2026-12-15, stopped early, at e5844e820): the faults followed to their lines sit in cases this repository holds once or never, and the common cases run were right, so faults alone do not justify a new way of writing. The reason to do this is the repeated code it would delete, which is not yet proven.
  - Cause read and reproduced: a write that finds nothing to change counts as written (`write_in`, `_rendered_in`, `_nothing_to_write_in`, `_code_renamed` in persistent_node.py, `rendered_in_code` in stories/model/story_map.py). Renaming an outline tested in Python and TypeScript leaves the TypeScript file on the old name, with nothing said; one real outline is in both.
  - Suspected only: each tool searches for where a name is used in its own way; the open graph is patched by hand after a write; a node's lines are worked out twice, by the reader and the writer.
  - To the graph: `names_before_edit` (base_class_model.py, story_map.py), the general half of stories/model/moved_in_graph.py, written_in_every.py. By their headers only: sections_in_graph.py, story_files_moved_in_graph.py, story_section_moved_in_graph.py, links_followed.py, ddd/reading/context_file_links.py.
  - To the shared code reading, by their headers only: class_references.py, code_names.py, names_left.py, member_reads.py, member_callers.py, the import part of moved_folder.py. EventMentions needs names_left.py moved first.
  - Steps: 1) the graph keeps the picture from before every edit, and `names_before_edit` goes; 2) a write answers "written", "holds nothing of this node" or "not found"; 3) the graph is updated once, after all files; 4) each written file is read back before the answer; 5) practices move over one at a time. Steps 1 and 2 can stand alone. Not worked out: how long reading back takes, the classes, how much code goes.

**Memory**
- The server holds 500 to 970 MB for each open repository, limit 500 MB.

**Unit examples just over the 100 ms limit**
- moves_under_spec, whole_check_spec, session_spec, clean_engineering_spec, validate_spec, module_tiers_spec, project_story_canvas_spec, outline_node_lines_spec (103 ms).

**Openings over 0.5 seconds** (card 300fb6bcbc31, part 6)
- Link Story To Its Acceptance Tests 0.9 s, space/kanban/board.py 0.6 to 0.8 s, load_scope.py up to 0.7 s.

Related ideas already in the Backlog: "A node edit that redraws drawings answers in under 100 ms", "A refresh or check of one file answers in under 300 ms", "ComparedFacts record in the worker takes less of a check".

**Violations and measurements kept for each file, and shown at once when the graph opens**

The person, 2026-12-15: once a graph has been read, its violations, measurements and their calculations should be kept and loaded, and only a changed file worked out again. Only a graph that is new should show them as unchecked.

- What is there today: a full check is saved in the session's `whole-check/graph.json`, and the next full check reads again only the files that changed. `WholeCheck.tell_names` (harness/graph/whole_check.py) puts what it found on the nodes of the graph the screens use, for files whose content is the same.
- What is missing: after a server restart nothing opens that saved check until something asks for a full check, so the page shows "unchecked" for files already checked. The saved check is the whole graph, 284 MB for this repository, of which the violations are only 11 MB (16,856 of them, measured 2026-12-15); the rest is nodes and links. The Graph robot looks at this after the page opens by names, and builds it then if it proves small.
- What to build: keep each file's results small and apart, by the file's content: its broken rules, warnings and measurements. Opening by names loads them and draws them on the tree and its counts; a changed file's results are dropped and worked out when the file is read.
- To work out first: rules and measurements that compare several files, such as how many classes use one, go stale when another file changes; and results must go stale when the rules themselves change.

**The words around the nodes belong to nodes: descriptions, notes and evidence on the base node**

The person, 2026-12-15, of "the prose around the nodes, which no node tool holds (module introductions, constraints, tables, evidence, member notes)": "why arent we adding these into either base node (evidence; notes is a common attribute of many nodes) or the specific nodes that need these". Until then most of that prose is changed by hand.

- Today each practice writes its own. `edit_description` is written six or more times (class and module in Clean Engineering, aggregate in DDD, story map, its parts and scenario in Stories, screen in UX). Notes are read on class members (`card_notes`) and in UX files, evidence only in Stories. A few can be edited already, each declared by its own practice with its own name: a module's constraint and seam (module.edit_field), notes and evidence in Stories, notes and invariants in UX. The base node has `edit_field` for the fields a node type declares editable (harness/graph/declared_tools.py), so a common place for this exists.
- On the base node, once, for every practice: description, notes and evidence, each read from the source, kept as facts, and written back by one tool, with each format saying only where those words stand.
- On the node types that need them: a module's introduction and constraints, and any other named section its practice's template has.
- A table: one that lists nodes, such as a module's parts, is read as those nodes; any other stays as text inside the description or notes it stands in, kept word for word.
- Words under no known heading: belong to the node above them as its notes, so nothing in a document is outside the graph.
- It goes with "Move common graph logic out of the practices and into the knowledge graph" above, and should be designed with it.

**Story tests whose steps have grown apart from their scenarios**

120 scenarios (73 browser tests, 47 Python) have a story test with more or fewer steps than the scenarios file. Found 2026-12-15 by the Story tests robot. CDD joins a step to its test line by position, so there it leaves unsure lines alone and unlinked. The lasting fix is to write those tests and scenarios with the same steps again, a few stories at a time, deciding for each which of the two is right.

**Small faults judges and robots found on 2026-12-15, each rare or with no work lost**

- Stories: after a scenario is moved or removed, its old story keeps the old number of scenarios until the file is refreshed, so the "more than seven scenarios" warning is wrong until then.
- Stories: no tool moves a step to another scenario, or an example to another table.
- Stories: when two steps of one scenario have the same words, renaming the first is refused. Nothing is written; removing the repeated step first avoids it.
- Classes: changing the kind of a relationship on a whiteboard makes a new arrow, without the side and colour a person gave the old one.
- Classes: the refusal of a dependency written `[words](#Module)` does not say which form works. 8 of 15 such classes.
- Classes: 77 properties written below the `----` line of 45 class cards are not read.
- Classes: 64 classes stand on two cards of one folder.
- Classes: fields set to an arrow function of several lines are not read, and some measures stay old after a class edit until the next refresh.
- Comments: one dependency written under two operations is taken off both by one unlink.
- Server: when the worktree the dev server served is gone, that server stays running with its graph in memory until the next install (`ServerLanes.other_lane_answering`).
- Server: a check of a folder with more than 20 files reads every changed file, for minutes.
- Tests just over 100 ms: three examples of `ux/model/claude_design/project_story_canvas_spec.py` (111 to 150 ms), one of `scenario_node_lines` (102 ms), single examples of `practice_session_output_spec`, `change_log_spec`, `session_spec` and `generate_spec` (116 to 134 ms).
- Formats: a format with no file yet, switched on in a session with a long change log, is written change by change, about 1 second each, and the first edit after a restart waits for all of them. Only JavaScript for Stories in session main is in that state, and nobody uses it. The story map is made again from the graph for each change (`StoryMap.load` in `Graph._found_for`).
- Formats: a class renamed through its Python file while markdown is off keeps waiting once markdown is on again, though both files hold the new name. `graph.discard` with `format="markdown"` clears it.
- Stories: a story is refused a rename when a file of it has a path of 260 characters or more (`story_folder_moved.py`, line 76). Four story tests are that long. Nothing is written.
- Stories: a format switched off before 15 December has no note of where it stopped, so edits missed while it was off are passed over without a word. No file holds an old name because of it today.
- Graph: the first edit of each story takes about 3 s, most of it linking its tests' steps to the code they call (`CodeFile.reach_of`).
- Class drawings: a relationship whose kind is changed on a whiteboard gets a new arrow, without the side and colour a person gave the old one; from the code, any redraw of a whiteboard resets an arrow's own settings (`Whiteboard.keep_places` keeps only places).
- Class cards: about 100 property lines in 23 files stand below the `----` line, where no graph, drawing or rule check reads them. The lines are not lost. Reading them there made 3 of 45 cards refuse a new member, so either move the lines above `----` card by card, or change the reader and have it judged.
- Class tools: on a TypeScript class with a decorator, a field with an initial value or a constructor parameter property, `new_concept` cannot write the code (the adapter rebuilds the whole class and refuses), and later edits of that .ts file wait behind it. No TypeScript file carries a concept comment yet. Fix in how the TypeScript writer edits a class's lines, line by line as member edits do (card c82c74dccd13, 2026-12-15).
- Graph: the findings file grows between whole checks (only a whole check writes it afresh), and a view now looks on disk at every file the last whole check read; neither timed (review of card b87917ef2e1a).
- Graph: 7 class drawings lag behind their cards (card 1d425694db9c). The unit tier's time budget does not count before.all setup (about 35 Stories specs build the Bookshop there).
- Stories: `example.relink` of `refersTo` keeps the cell's old words, so a cell saying Tiny Tales leads to Grand Atlas and its story tests still say Tiny Tales. No cell here links an example (Judge 2, 2026-12-15).
- Stories: `scenario.make_plain` is not refused on an outline whose Examples table has one column; it removes the Examples heading and the row is read from then on as the step's own table, without a word (text stays on disk). Reproduce: make_outline on Open the Cart, new_example {example: once}, make_plain. 1 of 73 outline tables here has one column (filter_all_uis_by_format_story.test.md line 52).
- Stories: with Python writing outline rows as scenarios and the story holding its own Examples table, `example.remove` of a row drops the story's examples and their links from the open graph until the file is read again; the files are right. Reproduce: Bookshop, Python only (RUN set-up of outline_runs_in_each_language_heavy_spec), example.remove add-some-copies/two-copies. 1 story here (drive_child_windows_from_a_parent_story.test.md).
- Graph: a file the whole check read that another program holds open counts as gone, since FilesSinceCheck treats any OSError as gone; it was so before 953a911a4. Rare on Windows, and the next check sees the file again (Judge 2, 2026-12-15).
- UX: a hand-written, shortened UX json screen (missing the schema fields) cannot unlink its last link: `screen.unlink` of the third of three scenario_keys fails with OwnLinesNotWritten, so a removal that must take that link out is refused (files and log stay whole). No real UX map here lacks the schema (Judge 1, 2026-12-15).
- Clean Engineering: the member tools (`ooad-class.remove_member` and the others) reach a class only by the file that places it, so a second card of the same class in another model file (here `graph-populate-model.md`, repeating GraphReads, Graph, GraphPractices and LoadScope that `graph-model.md` and `change-log-persistence-model.md` also write) cannot be edited: the call is refused as 'no OoadClass at …', listing only the classes the file places. Seen once, in harness/graph, where the repeated cards were taken out by hand on 2026-12-15 (card 55bc327f03e1); `ooad-class.new_member` already names such cards (`cards_left_alone`), `remove_member` does not.
- Stories: a story renamed by hand on the story map takes 6.0 to 7.3 s to reach its scenarios file and story tests (target 5 s; story.rename of the same story about 2 s), because the story test's steps are linked to the code from scratch three times: StepLinksBefore keys each step by a node id holding the story's name and by a digest of the whole story test, which the rename changes. A rare case of a file edited by hand (the person, 2026-12-20: an edge case, it does not matter; card 63d5281f8876). Two ways, if it is ever taken up: merge the scenarios file's Story into the map's node in place before the tool rename (MovedInGraph.made_under for its children, then drop it), or key StepLinksBefore by the path the change log's rename gives. References: harness/graph/hand_edits.py _renamed; cdd_guidance/practices/stories/model/step_links_before.py; card 5fa31c1a5773's last step.

# Errors folded into the card they belong to, 2026-12-15

The person: "when a bot finds an error during a task fix the error, don't create a new item". Each card below left the queue, and the card named above it now holds its work. Here are its full words and steps.

## Into 33c0429ed024: Edits and refusals slow when the graph holds old lines

### 46a855be7f67: Rules run again only on nodes a change reaches

From the Graph robot on card 628b5964ad27 (7be7493b3). harness/graph rule_reach_spec fails 2 examples with or without that change: 'a graph refreshed with one changed file it should not check the rules again on a node the change does not reach' and 'a graph held from its saved file, refreshed with one changed file it should make no rules on a node ... whose type carries no rule it runs again'. Find which commit broke them, fix the cause, and run rule_reach_spec and graph_reads_spec only. Also graph_catch_up_spec's two worker-out-of-space examples fail as before: say whether they belong to the worker code card 300fb6bcbc31 removes.

- pending: Find the commit that broke the two rule_reach_spec examples
- pending: Fix the cause so a change reruns rules only on nodes it reaches
- pending: Say whether graph_catch_up_spec's failures go with card 300fb6bcbc31
- pending: Run rule_reach_spec and graph_reads_spec once, commit and push

### f25cb58a8e04: A check on another thread sees the batch's held edit

Review fix for card 628b5964ad27 (7be7493b3). file_texts.py:132-134 write_held does nothing on a thread other than the one holding the batch, but _read_then_ruled (graph_reads.py:1570-1579) runs on whichever thread takes the joined check, so the held edit can still be off disk when _holds_checked_as_they_are reads it. Failing example first: a batch on thread A, a joined check taken by thread B, a rule that must see A's edit. Also: the reviewer's run of graph_reads_spec failed one example, unnamed; find it and make it green, or send it to the chat whose uncommitted spec edit broke it. Run graph_reads_spec only.

- pending: Find the failing graph_reads_spec example
- pending: Failing example: check on another thread misses the held edit
- pending: Make the held edit visible to that check
- pending: Run graph_reads_spec once, commit and push

### b5bb205ea342: A batch rolled back after its held edit was written

Review fix for card 628b5964ad27 (7be7493b3). write_held clears held.before (file_texts.py:137), and the new call at graph_reads.py:1595 can run in the middle of a batch, so a batch that fails after a check may roll back with less to restore. Failing example first: a batch that fails after a joined check, then rolls back, and the file holds its text from before the batch. Fix write_held if the rollback loses the text. Run graph_reads_spec only.

- pending: Failing example: rollback after write_held
- pending: Fix write_held so the rollback keeps the text
- pending: Run graph_reads_spec once, commit and push

### b7f35ff0483c: Renamed class's own file fresh in the graph

From the Class tools robot on card 971e99fb3a85 (82b954fde). After ooad-class.rename, the graph still holds the renamed class's properties at the old path (shop/ledger/entries, not shop/book/entries) and the old class name in its members' card lines ("empty(): 'Ledger'", "audit(ledger: Ledger)") until the file is read again. The path comes from NodeNames.call in harness/graph/node_names.py. Done: after a class rename the graph holds that file as a fresh read gives it, its properties under the new path. Failing example first in class_renamed_spec (compare the renamed class's own file too); run that spec and node_names' spec once.


### 7d129082d3fd: Graph drawing lost cards on redraw?

From the Graph robot on card fd5a40a82018. The node tools redrew harness/graph/.context/graph-model.drawio at 22:07 (uncommitted): it now has 102 drawing cells where HEAD has 113. Find whether the redraw dropped class cards and why; fix the drawing writer with a failing example first, then commit the drawing right. Also kanban_tools_spec 'with modules of code under its workpath it should put off reading the code the graph has not read, to decide after answering which is a domain's' fails on main, and put_off_reads_spec fails 2 examples ('gave way, read' empty; waiting still holds file-0.md): find the commit that broke each, fix, run those specs once.


### b90131da1fe3: An edit of a file changed on disk can never loop forever

Noticed by the Class tools robot on card 5a231ed08250, 2026-12-15. In a debug script that edited a file changed on disk without a graph read first, parts_read_again in harness/graph/moved_in_graph.py looped forever. It is not shown that the cdd server can reach this; if it can, one edit would hang the server for every chat. First find out whether a server call can reach it, such as an edit straight after a hand edit, or a graph.batch with a hand edit between its writes. Ask the Class tools robot for its script's steps. If it can be reached: failing example first, then the loop ends and the edit is refused or reads the file again. If it cannot: say why, and close the card.

- pending: Find whether a server call can reach the loop
- pending: If it can: failing example, then the fix
- pending: Run the touched unit specs once, commit and push
- pending: Independent judge

## Into e8ba6f4fecb3: Member rename reaches spec files and dataclass arguments

### 26ea1e78eabe: A new member's types are imported, so the file still loads

Noticed by the Class tools robot on card 5a231ed08250, 2026-12-15; read in the code, not reproduced. ooad-class.new_member writes a type into a Python file without importing it, so a file without `from __future__ import annotations` may not load until someone adds the import. Done looks like: the type's import is added with the member, as set_bases adds a base's import (base_imports.py), or the answer names the type that is not imported; an import that would make a ring of files goes under TYPE_CHECKING or is refused. Check edit_member and new_parameter for the same gap. Failing example first; if it does not reproduce, say so and close the card.

- pending: Failing example: a member typed with a class the file does not import, and the file loaded
- pending: Add the import with the member, sharing the code that adds a base's import
- pending: Run the touched unit specs once, commit and push
- pending: Independent judge

### d05cc860a82e: Class move rewrites every import of the class

Review fix for card fd950eebb615 (5aae2fc7f). python_imports.py with_name_moved and lines_read_by walk only the top-level statements: rewrite imports of the moved class found under `if TYPE_CHECKING:` blocks and inside functions, carry the TYPE_CHECKING imports the moved class reads to its new file, and rewrite every matching import of the name from the old module, not just the first. Failing examples first in python_imports_spec.py; run that spec and class_moved_spec once.


### c8dec8aca500: Class move refuses or reports what it cannot rewrite

Review fix for card fd950eebb615 (5aae2fc7f). ClassMove refuses, or names in its answer, a file that uses the class through `import old_module` / `old_module.Class` (a usage edge with no import it can rewrite), and a move that would leave the old and new files importing each other. Add the missing class_moved_spec examples: an emptied file removed, the old file importing the class back, the refusal for a class no code declares, replayed_at finding a class already moved, and one for KindTools.moves using belongsTo (node_tool_coverage.py). Failing examples first; run class_moved_spec once.


### 8cb825eafaa2: Data-bag fact stale after relinking a specification

From the Domain design robot on card 00281d57d56b (3c24fffb6). When a specification code declares is relinked to judge a value object (OrderLine), Clean Engineering's data_bags_taken fact on it stays None where a fresh read gives ['OrderLine']; reads.refresh does not work it out again (EarlierReads/FactReads in class_facts.py, likely because the edit already put the new type_hint on the graph). Any member edit that changes a parameter type to a data bag probably drifts the same way. Failing example first comparing with a fresh read; fix; run the touched specs once.


### ad7bbd50c1de: Card refusal names class paths as the graph names them

From the Class tools robot on card fd950eebb615. cdd_guidance/practices/clean_engineering/model/class_named_by_its_card_spec.py 'should refuse, naming the path of each class the card's file holds' expects 'tools/prompt-queue/queue' and gets 'tools/queue'. It fails the same way on the commit before 5aae2fc7f. Find which side is right (the spec or the path naming), fix it, and run that spec once.

- pending: Find which commit changed the class path
- pending: Decide whether the spec or the naming is wrong
- pending: Fix it and run the spec once, commit and push

### 3d9b1ed796bd: Class headings naming their file join the code's class

From the Class tools robot on card 0b5d20ce528c. ooad-model.md headings such as "## ClassCard (markdown/class_card.py)" are read as classes at practices/clean-engineering/model/class-card-markdown-class-card-py (likewise sketch-fence-markdown-class-card-py and module-meta-module-context-files-py), not joined to the code's class-card: the bracketed file is not taken off the name in that document. Done: a card heading that names its file in brackets is read as the class of its name, joined to the code's class by path identity. Failing example first. Also add the sibling-name check to ooad-class.rename_member and rename_concept (a member name is unique among one class's members), as the Screens and specs robot does for renames on card 8de08893cbec.


## Into 74c5be121f19: After a story's scenarios move, the graph still knows which file heads the sub-epic

### db42de91c1d2: Make backgrounds written into TypeScript and JavaScript story tests run

Found by the Stories robot on card 00559e4dcf67 (cca60c89e), 2026-12-15, run with Vitest. Every background the node tools write into a TypeScript or JavaScript story test fails: the tools write background(...) beside the scenarios, but the step library expects the scenarios inside it, so Vitest answers "No test found in suite Background", and the givens of an 'each' background never run. The library in templates/ts differs again: its background takes no scope and stops with "build is not a function". Done looks like: a story test with a background, as the tools write it, runs in both languages with its givens run before each scenario, and story tests already written the other way still run or are named as needing a change. The Stories robot proposes one step library per language that takes a background as the tools write it; the judge checks that design before code.

- pending: List how each step library and each story test in the repository writes a background, and write the design in a few lines
- pending: Independent judge: is one step library per language the right design, and does any existing story test break?
- pending: Failing examples first, run with Vitest, then the fix in both languages
- pending: Run the touched unit specs once, commit and push
- pending: Independent judge: do backgrounds written by the tools run before each scenario in both languages?

### 2944b1d6112c: Two stories' examples of one name in one scenarios file stay apart

Found on card d929f8c5fa3a. Two stories in one scenarios file whose own Examples tables each hold an example of the same name (Place Order's 'Tiny Tales' and Cancel Order's 'Tiny Tales') share one graph node: an example a story shares is recorded as stories:Example:{file}:{name}, naming neither story, so the second story's row joins the first story's node, keeps the first story's cells, and its story test is written the first story's row. Same kind of clash as the scenarios of card d18279df00df: name the story in the example's id when another story of the file holds an example of that name (as StoryRecording.scenario_owner does), keep every other id, and keep the ids a fresh read gives after a rename. Failing example first in story_map_edits_spec: the shelf fixture (SHELF_EXAMPLES) with story.new_example on Cancel Order of cells book Tiny Tales.

- pending: Failing examples first in story_map_edits_spec and graph_reading_spec: two stories of one file each with an example called Tiny Tales hold two nodes, each with its own row
- pending: Name the story in a shared example's id when another story of its file holds an example of that name (Example.record, StoryRecording), and on a story rename (ScenarioNames)
- pending: Run the touched specs; commit --only, push; report

### c303ed9298bd: A rename whose new id collides leaves the graph whole

Review fix for card 260305b8af37 (a34b10f0b, StoryMovedInGraph.renamed releases every affected node then holds them again). Add a failing-first example in story_map_edits_spec where the new id collides with a node outside the batch: the graph must be left unchanged, or the rename refuses cleanly before any release. Fix it. Run story_map_edits_spec once.


### 18f0eefae679: example.edit_field keeps backticks in cells

From the Domain design robot on card be16aedd4456. example.edit_field drops the backticks from file-name cells: editing only the decorators and heading cells of three rows stripped the backticks from their named and was cells, and setting field named to "`.context/domain-model.md`" on .../example-1 of the scenario 'A DDD class's stereotypes are written into its code as decorators...' in story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md still writes it plain. Failing example first: an edit keeps every other cell's text as written, and a cell given backticks keeps them. Then put the backticks back on those named cells through the fixed tool. Run the touched unit specs once.


### 8e4cc202707f: Rename examples for backgrounds, bare outline rows, story examples, storyless scenarios

Review fix for card 260305b8af37 (a34b10f0b). Add failing-first examples to story_map_edits_spec, each compared with a fresh read: a renamed scenario with a background (the id _ids_under builds by hand as Background:<file>:<story>/<scenario>/<background> must match Background.record); an outline row whose id has no holder part; a story's own examples; a scenario with no story. Fix what fails. Run story_map_edits_spec once.


## Into 7451148d4517: Own-file context edits: fresh-read checks, rollback, same-name aggregates

### a3d0a5d3ce24: Rename a bounded context that has its own file

From the Domain design robot on card 7451148d4517, 2026-12-15. bounded-context.rename refuses a context that has its own file. rename("Library") on `catalogue`, made through the node class on the bookshop example, not through MCP, answers: "OwnLinesNotWritten: markdown cannot write the rename of BoundedContext Catalogue on its own lines in catalogue/.context/bounded-context.md". Nothing is written, so nothing is lost, but the tool does not work there. Done looks like: the rename is written in the context's own file, the domain model and every link to its heading, and the graph equals a fresh read of those files; when any file cannot be written, all are left as they were. Failing example first. Work it straight after 7451148d4517.

- pending: Failing example: a context with its own file renamed, compared with a fresh read
- pending: Write the rename in the context's own file, the domain model and the links, or leave all as they were
- pending: Run the touched unit specs once, commit and push
- pending: Independent judge: can any link or file be left with the old name?

### 0993d1ce523d: An aggregate moved to another bounded context takes its code folder along

Left from card d01e04fa8975, whose question about context files was settled by 794d9f3a7 (card 64ab9e5c03e3). aggregate.move_under moves an aggregate on the documents, but the folder of its code stays under the old context, and its 'Module:' lines keep the old name. Find what the tool does today when code declares the aggregate's classes, with a failing example first on DomainOnGraph; then move the folder and rewrite its imports and Module lines, or refuse before any line is written. Share the class moving of card aca5a0f9c732. Check first that aggregate_edits_spec passes whole. Normal priority: after the review fixes.

- pending: Find what happens today, as a failing example
- pending: Move the code with the aggregate, or refuse before writing
- pending: Run aggregate_edits_spec once, commit and push

### 9193d889e7da: Kanban names DDD tactics for domain code

From the Queue robot on card 7f34eab4da5d. space/kanban/kanban_tools_spec.py:1055 'with a ticket in Discovery ... with code the session did not change it should name DDD tactics for code declaring a building block in a domain' fails on main: expected ['clean-engineering-model', 'clean-engineering-code'] to contain 'ddd-tactics'. Find the commit that broke it, fix the cause, run that spec once.


### d49a651fc63c: Specification edits: clashes, two in one aggregate, refused relink

Review fixes for card 00281d57d56b (3c24fffb6). Failing examples first in specification_edits_spec: a name clash; two specifications in one aggregate; a relink to another aggregate's class refused; a rename where the old name also appears elsewhere in the file. Say what the comparison with a fresh read covers. Run that spec once.


## Into a94db2d0b70a: Scenarios Python never received are written into their story tests

### 4a33c86e95ae: Outside-imports cache: missing examples and a safe copy

Review fix for card 0d3dae796fa1 (a9ea00a90, cdd_guidance/practices/clean_engineering/reading/receiver_causes.py). forget_reaching builds a list over _in_code while a read on another thread may add to it, which can stop the refresh with an error: copy it first (list(self._in_code)). Failing example first. Run only receiver_causes_spec.py. The card's other points were small improvements and are dropped at the person's word, 2026-12-15.

- pending: Add the two missing examples and rename the first
- pending: Copy the cache before walking it
- pending: Run receiver_causes_spec, commit, report

## Into 63db4ff36e51: Review fixes for the screen-to-screen link tools (card 786e19532d4c)

### 43baa856ae5e: Prove the new spec file refusal and answer

Review fix for card 000a78a7ea66 (ab69ae52d, cdd_guidance/practices/bdd/model/graph_reading.py spec_added, SpecNotRead). Failing examples first in spec_node_tools_spec.py near 'asked for a spec file that cannot be one': 1) a written file that holds no describe makes spec_added raise SpecNotRead whose .file is that path; 2) the example 'with a spec file added while a batch holds its writes' checks the answer is the new spec of shop/till_spec.py (its source file or its own name), not the model's name 'cart'; 3) a refused new_spec leaves no file behind. Run spec_node_tools_spec.py once.


## 33c0429ed024: its own steps before the fold

- spec.new_description over 50 s: Graph robot, card fd5a40a82018, on the old server (HEAD 7e77c542e): spec.new_description(file="harness/graph/graph_catch_up_spec.py", read_path="graph-catch-up-spec", name="a graph held as it was saved, as a commit lands on the branch its checkout has checked out") still running after more than 50 s, answering still_running every 10 s, five times. The file is 500 lines, LF. Its target is 1 s. Time this same call again after the restart.
- Batch of 2 renames over 30 s: Class tools robot, card 971e99fb3a85, old server, commit 7e77c542e: graph.batch of 2 observation.rename edits on cdd_guidance/practices/clean_engineering/model/class_renamed_spec.py (read_path class-renamed-spec/a-class-or-a-member-renamed-where-other-files-name-it/each-renamed-by-its-tool-named-by-the-class-s-card/should-leave-the-graph-holding-what-a-read-of-the-files-gives and the same under .../each-renamed-by-its-tool-named-by-the-code-that-declares-the-class/..., name "should leave the graph holding what a read of each other file gives") still running after 30 s, three still_running answers. server.log: spec.new_description of graph-catch-up-spec 105.391 s, "it waited beside session.check_changed_artifact". The over-limit notice failed: "ChatNotConnectedError: chat '' is not connected". Also item-step.edit and item-step.done once answered "PermissionError: [WinError 5] Access is denied: '...prompt-queue.json.19336.32604.tmp' -> '...prompt-queue.json'" (fixed by 60c6d24db, not yet running). After the restart: time both again; and check that a ChatNotConnectedError with an empty chat name still happens.
- new_context over 60 s; set_steps WinError 5: Queue robot, card 7f34eab4da5d, old server 19336, HEAD b3405ac7a: description.new_context {"file": "harness/graph/format_settings_spec.py", "read_path": "the formats a fidelity is read and written in", "name": "asked again for the formats a fidelity switches on"} answered still_running six times (over 60 s). item.set_steps on 7f34eab4da5d failed twice: "PermissionError: [WinError 5] Access is denied: '...prompt-queue.json.19336.53588.tmp' -> '...prompt-queue.json'" (the swap fix 60c6d24db is not running yet). Time both again after the restart.
- Again on Stories: new_context about 20 s, refusal about 20 s: Reported by the Stories robot on card d929f8c5fa3a, old server 19336, commit 3c24fffb6. description.new_context(file="cdd_guidance/practices/stories/model/story_map_edits_spec.py", read_path="story-map-edits-spec/a-story-map-edited-through-its-tools", name="holding a story whose scenarios file keeps an Examples table and whose story test carries its examples, given an example", before="story-map-edits-spec/a-story-map-edited-through-its-tools/with-a-story-and-a-step-of-its-scenarios-renamed-then-its-graph-let-go-of-by-the-session") answered still_running twice, then the node (bdd:Context ...:3702): about 20 s against 1 s. The refusal before it (read_path "a-story-map-edited-through-its-tools") took two still_running rounds before "PersistentNodeNotFound: no Description at 'a-story-map-edited-through-its-tools'": about 20 s. The spec file has 3,718 lines. The server watch filed the same call as card 3fc62b19417d (waited in GraphReads._taken_beside_views beside session.check_changed_artifact, worst 225.46 s). Same pattern as step 1 of this card: a refusal that reads before it refuses.
- Again on Stories: a batch of 14 spec edits took 10 to 20 s: Reported by the Stories robot on card d929f8c5fa3a, old server 19336. graph.batch of 14 spec edits (12 context.new_observation, 2 description.new_context) on cdd_guidance/practices/stories/model/story_map_edits_spec.py (3,718 lines) took 10 to 20 s, one still_running round, against 3 s; positions 2918 to 2931, all written. Likely the same cause as the 20 s description.new_context on that file: the spec tools on a large spec file.
- More over-target node calls to time after the restart: More over-target calls on the old server (19336), all to time again after the restart and profile with py-spy if still over: 1) Graph: ooad-class.new_member(file=harness/graph/graph_reads.py, read_path=harness/graph/graph-reads, declaration "_manifest_before_read(sources: GraphSources): GraphManifest") about 90 s, eight still_running; the same with read_path=GraphReads refused PersistentNodeNotFound after about 40 s (a refusal must answer before any read). 2) Domain design: step.rename on story_tests/map-work-into-knowledge-graph/write-edits-to-active-formats/write-node-edit-to-code/write_node_edit_to_code_story.test.md, read_path .../a-ddd-class-s-stereotypes-are-written-into-its-code-as-decorators-by-rendering-the-class-through-the-code-format-s-adapter/step-3, about 150 s and 157 s; py-spy showed it waiting in SessionGraph._made_current behind another chat's graph.batch reading the whole working copy (GraphReads.open_path > refresh > GraphBuild._read_working_copy > CallLinks.link > CodeFile.reach_of); two graph.batch of 6 example.edit_field about 30 s. 3) Class tools: spec.new_spec of section_in_both_documents_spec about 40 s; graph.batch of 2 description.new_context about 50 s only to refuse a wrong path; graph.batch of 3 ooad-class.new_member about 60 s. 4) Stories: description.new_context about 20 s; graph.batch of 14 spec edits 10-20 s.
- More node tools over target on the old server (ddd specs, ooad-class.new_member): [interruption] Reported 2026-12-14, server 19336, branch main. 1) Domain design, parent commit 2c32fcf06: graph.batch of 4 description.new_context on cdd_guidance/practices/ddd/model/entity_identity_and_kind_spec.py answered still_running at 10 s, then refused "PersistentNodeNotFound: no Description at 'the-identity-of-an-entity-and-the-kind-of-block-it-is' ... are at: entity-identity-and-kind-spec/the-identity-of-an-entity-and-the-kind-of-block-it-is" (over 10 s for a refusal); graph.batch of 7 context.new_observation on the same file (positions 3019-3025) still_running twice, done on the third call (over 20 s). 2) Class tools, between c91b3074e and 9990fd1a8: graph.batch of 6 description.new_context on cdd_guidance/practices/ddd/model/section_in_both_documents_spec.py (read_path section-in-both-documents-spec/a-bounded-context-and-an-aggregate-headed-in-both-the-domain-model-and-the-bounded-context-map) about 20 s; graph.batch of 19 context.new_observation on the same file about 60 s, still_running five times; one description.new_context refused PersistentNodeNotFound after about 30 s; ooad-class.new_member on cdd_guidance/practices/ddd/.context/ddd-model.md with wrong read_path 'ddd-reading' answered still_running five times in about 50 s and never returned its failure (server.log: "MCP tool ooad-class.new_member failed after its caller stopped waiting: PersistentNodeNotFound: no OoadClass at 'ddd-reading'"), so calling again never gives the failure; with the right path practices/ddd/reading/ddd-reading about 20 s. Because of these times Class tools wrote section_in_both_documents_heavy_spec.py by hand. Fix needed too: a call that fails after its caller stopped waiting must give that failure to the repeated call.

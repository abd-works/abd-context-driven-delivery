# Small-improvement cards taken off the prompt queue, 2026-12-15

The person asked for cards about small improvements not to be kept. Each card as it stood:

## ec42c64558ac The first refresh after the graph opens reads only what changed

```json
{
 "id": "ec42c64558ac",
 "text": "Sweep 2 whole passes 9 and 10. 9) The first refresh after the graph opens reads the text of 1,070 files: 2.1 s against 1.45 s warm. Where: harness/graph/graph.py:345 Source._read (554 files); clean_engineering/reading/code_reach.py:749 _text_still_there (516 files). Fix: read a source's text only when a node's lines are asked for. 10) The first hand refresh after a DDD node edit reads Clean Engineering and its call links again (0.43 s and 0.25 s). Fix: a domain class edited in place is recorded as read for Clean Engineering too.",
 "steps": [
  {
   "text": "Part 9 is not this robot's: graph.py Source._read is Graph's, code_reach.py _text_still_there is Class tools'",
   "state": "pending"
  },
  {
   "text": "Part 10 reproduced on main after 1935bd539 (names first, no worker) on the story tests' bookshop (domain model, order code, DDD markdown and python): a DDD node edit (domain-class.edit_description), then a hand edit of the domain model and graph refresh, four times. Not reproduced: every hand refresh of the domain model reads Clean Engineering the same way, first after a node edit or not (38 to 82 ms whole refresh; Clean Engineering parses the domain model's 8 cards each time, as the model that describes its code; call links 0.0 ms; about 4,150 Clean Engineering calls each time). Clean Engineering holds no node of the domain model, so nothing of it is left stale by the edit. The sweep's first-only cost most likely came from the worker's answer made stale by the in-place edit, which a session no longer builds in since 1935bd539. No code changed. To time on the real repository after the restart: a DDD node edit, then the same hand edit twice with a graph refresh, first against second",
   "state": "done"
  }
 ],
 "robot": "Domain design",
 "title": "The first refresh after the graph opens reads only what changed"
}
```

## 6f590c727536 Move a whole top epic's story tests under 5 s

```json
{
 "id": "6f590c727536",
 "text": "From card 9eb5fa46b8a1 step 3 (Graph robot). On today's code epic.move_story_tests of a whole top epic, 113 files, takes about 5 s (35 ms a moved file, plus about 1 s for every 300 other stories); 80% of it is reading every moved file again at its old and new place, with the story map. Move the nodes' places in the graph instead of reading 220 paths again. Repro: C:\\Users\\jeffa\\AppData\\Local\\Temp\\claude\\s\\519784365297\\scratchpad\\graph-9eb5fa46b8a1\\move_timing.py (args: number of files to move, m followed by number of other stories, profile, rename). Failing budget example first. Normal priority: rare edit, just over the limit.",
 "steps": [
  {
   "text": "Failing budget example for a 113-file move",
   "state": "pending",
   "direction": {
    "practices": [
     "performance"
    ],
    "formats": [
     "python"
    ]
   }
  },
  {
   "text": "Move nodes' places instead of reading files again",
   "state": "pending",
   "direction": {
    "practices": [
     "clean-engineering"
    ],
    "fidelities": [
     "clean-engineering-code"
    ],
    "formats": [
     "python"
    ]
   }
  }
 ],
 "robot": "Graph",
 "title": "Move a whole top epic's story tests under 5 s"
}
```

## 51350f5acefe Keep each story's files across graph reads instead of working them out again on every file opened

```json
{
 "id": "51350f5acefe",
 "text": "From the Story tests robot on card 05a75f405a6c (f8aafb7e9). PracticeReading.not_read_yet (harness/graph/practice_reading.py:277) drops all its kept answers whenever the graph reads a new file, so every open works out again which files stand behind each of the 102 stories UX links into: about 0.05 s of every file opened (cdd_guidance/practices/stories/model/graph_reading.py:449 files_behind; story_folder.py). Keep each node's files across reads; when the graph only gains files, re-check only the nodes not read yet. Failing example first. Small speed fix: bottom of the queue, Graph robot.",
 "robot": "Graph",
 "title": "Keep each story's files across graph reads instead of working them out again on every file opened"
}
```

## 8bbde42d310b Measure and cover the files-read-now change

```json
{
 "id": "8bbde42d310b",
 "text": "Review fixes for card 972d1a5df1db (462c3464a, harness/graph/graph.py nodes_read_now, graph_reads.py load, _rebuild, _manifest_before_read). 1) A heavy budget test, run after the server restart, timing a refresh of 200 or more files, a forced load followed by current, and the hashing before the read, recording measured facts through harness/metrics; set their targets in .context/performance/combinations.md. Write it and see it run once; list it for the lead. 2) Failing-first examples: a file changed between the manifest and the read is found by the next current; an unusable saved graph rebuilt with the manifest, then current reads nothing. 3) Put back in.nodes in an after hook in nodes_read_now_spec, and add relative or removed files among the named ones. Run nodes_read_now_spec and graph_current_spec once.",
 "steps": [
  {
   "text": "Examples: a file changed during the read; an unusable saved graph rebuilt",
   "state": "pending"
  },
  {
   "text": "Restore in an after hook; relative and removed files",
   "state": "pending"
  },
  {
   "text": "Heavy budget test for refresh, forced load and hashing, listed for the lead",
   "state": "pending"
  }
 ],
 "robot": "Graph",
 "title": "Measure and cover the files-read-now change"
}
```

## 8376b53921e2 Time the two renames against 1 s

```json
{
 "id": "8376b53921e2",
 "text": "Review fix for card 971e99fb3a85. Add a heavy budget test for renaming a class other files import and a member other files call, recording a measured fact through harness/metrics at the 1 s target, and update the two rename lines in .context/performance/combinations.md (now 'at most 5 s, unmeasured'). Write it and see it fail or pass once; list it for the lead to run after the server restart.",
 "robot": "Class tools",
 "title": "Time the two renames against 1 s"
}
```

## 17a64fd0080e Time scenario and story renames on a large file

```json
{
 "id": "17a64fd0080e",
 "text": "Review fix for card 260305b8af37 (a34b10f0b, cdd_guidance/practices/stories/model/moved_in_graph.py ScenarioNames.named_as_read). Add a heavy budget example for a scenario rename and a story rename on the large story-map fixture, under the 1 s target, recording a measured fact through harness/metrics, and list its combination in .context/performance/combinations.md. If it misses, profile named_as_read before changing it. Write it and see it fail or pass once; list it for the lead to run at the end.",
 "robot": "Stories",
 "title": "Time scenario and story renames on a large file"
}
```

## d11322a54917 Block and specification edits measured at their 1 s target

```json
{
 "id": "d11322a54917",
 "text": "Review fixes for cards 8cfd345b1482 (ae93b523c) and 00281d57d56b (3c24fffb6), plus be16aedd4456 (e108277ab). The specs allow 5 s where the target is 1 s, rename and relink have no timing example, and the two combinations be16aedd4456 added (set an identity; entity to value object and back) are unmeasured. Write one heavy budget spec timing these edits on the bookshop example, recording measured facts through harness/metrics, with the target stated once in its scenario and listed in .context/performance/combinations.md. Write it and see it run once; list it for the lead to run at the end.",
 "robot": "Domain design",
 "title": "Block and specification edits measured at their 1 s target"
}
```

## 7f34eab4da5d Board answers in a fraction of the time it takes now

```json
{
 "id": "7f34eab4da5d",
 "text": "Follow-up of card d81405192281; it needs no decision, so work it now. board.show still takes about 1.1 s of Python in process on this repository (2.1 s on the live server), holding the interpreter while edits wait. Profile (cProfile, scratch CDD home, 2026-12-14, after 37b5d1748): 9,225 file stat calls (0.23 s); Ticket.commands > GuidanceSelection.commands_on (0.25 s, 378 calls); Ticket.progress > FidelityProgress.from_log (0.23 s) with allowed_actions > _has_files > PracticeSessionOutput.has_named_output; BacklogItem.parent_choices > _refusal_as_parent (0.20 s, 2,041 calls); PracticeSessionOutput.chosen_formats > FormatSettings.switched_on_of (0.19 s); pathlib str/drive parsing (0.15 s). Keep each answer for what it is read from, as the queue's whole answer is, so a board call with nothing changed costs a few stats. Include the validation reports the board parses (found on card 9605c9412c55: that parse held the interpreter while a graph.batch waited). Failing example first; time board.show before and after on this checkout in process.",
 "steps": [
  {
   "text": "Profile board.show in process and list what each part reads",
   "state": "pending"
  },
  {
   "text": "Failing examples first: two board answers with nothing changed read each file once",
   "state": "pending",
   "direction": {
    "practices": [
     "bdd"
    ],
    "fidelities": [
     "bdd-development"
    ],
    "formats": [
     "python"
    ],
    "actions": [
     "generate"
    ]
   }
  },
  {
   "text": "Keep each part's answer for the versions of the files it reads",
   "state": "pending",
   "direction": {
    "practices": [
     "clean-engineering"
    ],
    "fidelities": [
     "clean-engineering-code"
    ],
    "formats": [
     "python"
    ],
    "actions": [
     "generate"
    ]
   }
  },
  {
   "text": "Run the touched kanban specs once; commit --only, push",
   "state": "pending"
  }
 ],
 "robot": "Queue",
 "title": "Board answers in a fraction of the time it takes now"
}
```

## d81405192281 Queue and board calls stop holding up every edit

```json
{
 "id": "d81405192281",
 "text": "queue.show_segment reads and parses the whole prompt-queue.json once for every robot (Bot.items > Queue.prompts > JsonFile.read, prompt_queue.py:1841/1466/1478/1970), and board.show does similar work. While they run they hold Python's interpreter lock, so every edit and check on the cdd server waits behind them. Measured: one log line takes 0.1 ms alone but 531 ms beside 6 busy threads. The Graph robot's py-spy dump on 9605c9412c55 (C:\\Users\\jeffa\\AppData\\Local\\Temp\\claude\\s\\519784365297\\scratchpad\\graph-9605-dump1.txt) shows a queue.show_segment holding the lock with three more calls waiting, and the batch of 4 that waited behind it took 20-30 s. Fix: parse the queue once per change to the file, keyed on its modification time and size, and let every robot's view read that one parse. Move board.show's heavy work off the interpreter. Write a failing spec first: N show_segment calls parse the file once. Then time a batch of 4 edits beside 6 robots polling the queue.",
 "steps": [
  {
   "text": "Measure what a queue.show_segment does: one call on this chat's queue (145 cards, 550 KB) read and parsed prompt-queue.json 97 times and took 243 ms holding the interpreter, and the band asks 7 segments, each building the whole answer again. Board calls parsed each judged report's saved graph on every ask (0.11 s of 1.1 s in process). Issue #240: description.remove waited 128.41 s beside board.show and queue.show_segment",
   "state": "done"
  },
  {
   "text": "Failing examples first: prompt_queue_spec 'a queue answered in segments to every robot polling it', judged_findings_spec 'that the board asks for them again and again', json_file_spec 'a JSON file parsed once for every reader in the process'",
   "state": "done",
   "direction": {
    "practices": [
     "bdd"
    ],
    "fidelities": [
     "bdd-development"
    ],
    "formats": [
     "python"
    ],
    "actions": [
     "generate"
    ]
   }
  },
  {
   "text": "Done in 37b5d1748: KeptJsonFile (one parse per version of the file for the whole process), WholeAnswers (each queue's whole answer kept for its file's version), KeptJudgments (a report's judged violations kept for its saved graph's version). Specs pass; pushed; failure-fix.report fixed for #240",
   "state": "done",
   "direction": {
    "practices": [
     "clean-engineering"
    ],
    "fidelities": [
     "clean-engineering-code"
    ],
    "formats": [
     "python"
    ],
    "actions": [
     "generate"
    ]
   }
  },
  {
   "text": "Measured on the live server since its restart at 04:57 UTC on 2026-12-15 (process 42296), from real calls: 2,976 queue.show_segment calls in 11 minutes, up to 89 answered within one second, so about 11 ms each at most (243 ms before). 17 graph.batch calls by the robots of 1 to 10 edits, made beside that polling, took 0.2 to 4.5 s; the batches of 4 took 0.4 to 1.8 s (20 to 30 s before). Two batches look longer in the chat (10.5 and 12.8 s), but the server began them about 10 s later and answered within about 1 s: the chat waited for its own reply to end. One board.show took 2.0 s (2.1 s before): card 7f34eab4da5d",
   "state": "done"
  },
  {
   "text": "WinError 5 on replacing prompt-queue.json: none since the restart, with over 60 queue saves. All of them were from server 19336, which ran code older than 60c6d24db (card 56f470430db5), whose cause and fix it was: a reader had the file open in a way that refuses a swap; readers now share it and the swap goes through",
   "state": "done",
   "title": "Queue saves refused with WinError 5 on the old server"
  },
  {
   "text": "Independent judge: after 37b5d1748, can any queue answer or any judged report on the board still be older than the file it is kept for, such as after two saves a few milliseconds apart or a save by another process?",
   "state": "pending"
  }
 ],
 "is_done": false,
 "robot": "Queue",
 "title": "Queue and board calls stop holding up every edit"
}
```

## 0c4918625f26 A change in the timed code marks its measured figure out of date

```json
{
 "id": "0c4918625f26",
 "text": "From the Story tests robot on card d05b37f5f4df, 2026-12-14. The Performance rule measurement-is-current looks only at the file that writes the target, the scenarios file, so any edit there marks the figure out of date and a change in the code it times does not. A target is judged by the files of the operations its scenario's steps call as well, found through the graph's links. Follow the Performance overlay.",
 "steps": [
  {
   "text": "Failing examples: a commit that changes an operation the scenario's steps call; one that changes only unrelated code",
   "state": "pending"
  },
  {
   "text": "Build it through the steps' links, within the overlay's own time",
   "state": "pending"
  },
  {
   "text": "Touched unit specs; commit --only, push, verify; name the heavy specs",
   "state": "pending"
  }
 ],
 "robot": "Story tests",
 "title": "A change in the timed code marks its measured figure out of date"
}
```

## 4ce2eea26c6a OoadClass gets move_before and remove from ordered_under

```json
{
 "id": "4ce2eea26c6a",
 "text": "Follow-up of card fe0c8d50a974 (63b429915, harness/graph/declared_tools.py ordered_under). OoadClass still writes move_before and remove out by hand (cdd_guidance/practices/clean_engineering/model/base_class_model.py 162/170). Declare ordered_under on it and delete the copies. Failing example first; run touched unit specs only. Low priority: after the cards before it.",
 "robot": "Class tools",
 "title": "OoadClass gets move_before and remove from ordered_under"
}
```

## 5c26370df706 DDD nodes get move_before and remove from ordered_under

```json
{
 "id": "5c26370df706",
 "text": "Follow-up of card fe0c8d50a974 (63b429915, harness/graph/declared_tools.py ordered_under). Aggregate still writes move_before and remove out by hand (cdd_guidance/practices/ddd/model/nodes.py 356/364). Declare ordered_under on it and delete the copies. Read BoundedContext.remove (nodes.py 1091) and DomainEvent.remove (building_blocks.py 894), which have no move_before copy, and say whether they fit. Failing example first; run touched unit specs only. Low priority: after the cards before it.",
 "robot": "Domain design",
 "title": "DDD nodes get move_before and remove from ordered_under"
}
```

## a754c377151e Stories nodes get move_before and remove from ordered_under

```json
{
 "id": "a754c377151e",
 "text": "Follow-up of card fe0c8d50a974 (63b429915, harness/graph/declared_tools.py ordered_under). The story map still writes move_before and remove out by hand (cdd_guidance/practices/stories/model/story_map.py 512/535 and 1817/1825). Declare ordered_under where the node kinds fit and delete the copies. Failing example first; run touched unit specs only. Low priority: after the cards before it.",
 "robot": "Stories",
 "title": "Stories nodes get move_before and remove from ordered_under"
}
```

## 8efda41352cd One check for both documents' edits, and one helper for document_edited

```json
{
 "id": "8efda41352cd",
 "text": "Review notes for card 6bdae159d925 (c91b3074e). 1) _written_over in cdd_guidance/practices/ddd/reading/graph_reading.py repeats NodeLines.rendered_over: expose one no-write check and call it from both. 2) Once Domain design's ContextFileLinks change in document_edited is committed, switch document_edited to the _document_edit helper. 3) SectionNode.rename filters 'others' by comparing path strings by hand: compare through one path form. 4) both_documents_spec_support.py: declare held_before in the constructor. Run section_in_both_documents_spec once. Low priority.",
 "robot": "Class tools",
 "title": "One check for both documents' edits, and one helper for document_edited"
}
```

## 8bde47bcb0c9 Prove the memory pause across two threads, and match keys either way

```json
{
 "id": "8bde47bcb0c9",
 "text": "Review fixes for cards 498e030004f5 (e7a0a4c8a, harness/graph/settled_heap.py) and 43239d6315c9 (635c1cbf7, harness/graph/node_filter.py). 1) settled_heap_spec: an example with a decode paused on one real thread and a restore starting on another (it still collects first; the collector comes back on only after both), and the reverse order. Write int(collects_first) or an if instead of adding a bool to an int; re-wrap the two long docstrings in saved_graph.py; note in settle_held's docstring that a decode must not use it. 2) node_filter.py: convert the practice key side with Name(...).snake too (~156); add negative examples in node_filter_spec (type 'description' finds no OoadClass; practice 'BDD' with type 'ooad-class' finds nothing; 'bdd' and 'clean-engineering' match). Drop the card history from the comment at 153-155. Run settled_heap_spec and node_filter_spec once. Low priority: after the cards before it.",
 "robot": "Graph",
 "title": "Prove the memory pause across two threads, and match keys either way"
}
```

## 88300d3c1b7d An example whose name holds a | is found in its table

```json
{
 "id": "88300d3c1b7d",
 "text": "Since bded4ee89 a | in a table cell is written as \\|. NodeSource's align_to_table_row (harness/graph/graph.py:203) still splits on every |, so an example whose cell holds one is not found and its place in the file stays where it was; nothing is written wrong. Read the cells the way markup.table_cells does, without harness importing the Stories practice. Failing example first. Low priority. Found by the review of bcc401f28ddf.",
 "steps": [
  {
   "text": "Failing example first, then split only on a | with no backslash before it",
   "state": "pending",
   "direction": {
    "practices": [
     "clean-engineering",
     "bdd"
    ],
    "fidelities": [
     "clean-engineering-code",
     "bdd-development"
    ],
    "formats": [
     "python"
    ],
    "actions": [
     "generate"
    ]
   }
  },
  {
   "text": "Run the touched unit spec once, commit and push",
   "state": "pending"
  }
 ],
 "robot": "Graph",
 "title": "An example whose name holds a | is found in its table"
}
```

## 015d8459ce3f Remove the old copy of the file that saves drawings

```json
{
 "id": "015d8459ce3f",
 "text": "cdd_guidance/actions/render/kept_document.py looks like an older copy of harness/guidance/kept_document.py that no code imports (reported by the Stories robot, 2026-12-15; not fully checked). Confirm nothing but its own spec uses it, including imports by name and the installer, then delete it and its spec, moving any example harness/guidance/kept_document_spec.py lacks, and correct cdd_guidance/actions/.context/module-context.md. If something uses it, say what. Low priority.",
 "robot": "Stories",
 "title": "Remove the old copy of the file that saves drawings"
}
```

## 4169567ac704 Examples for each owed-links behaviour, and a spec of LinksOwed

```json
{
 "id": "4169567ac704",
 "text": "Review fix for card 68a06042552d. Only a file's open has examples (names_first_spec.py:197-270). Add failing-first examples for: a refresh running the rules makes owed links first (graph_reads.py:1586); a call naming no practice does (732-735); a whole or names read drops what is owed (graph_build.py:1570); the background thread gives way and starts once (links_owed.py:50); a graph let go of while the thread waits ends with nothing owed (graph_reads.py:1149-1150); a second edit while links are owed keeps the first edit's files (links_owed.py:40-46); a practice reading after an owed one is owed too (graph_build.py:1814). Add links_owed_spec.py for owe, take, settle, drop. Then remove LinksOwed.wait_until_made and its event if only specs use it (links_owed.py:30-31, 69-75), and reword the BuildTask.links_after comment (graph_build.py:226) to 'until after the answer'.",
 "steps": [
  {
   "text": "[interruption] Review of 204fa5da6bd6 (44d0f8eac), pass with fixes. 1) _owed_links_made_for runs the LINK build inside _taken_beside_views or the wait loop in unchanging, while the other caller (graph_reads.py ~736) wraps it in `with self.taken()`: confirm the lock, or wrap it the same way, and add an example with a reader running at the same time. 2) _owes_links_to checks `owed.owed and owed.owes_any(...)`, taking the guard twice so the two answers can disagree: drop `owed.owed`. 3) GraphReads reaches into graph.build.links_owed and graph.practices.opened: give LinksOwed a method that answers it. 4) Add an example that puts the scope back when the LINK build raises (_build_or_mark_stale patched to raise), graph_reads.py ~1181. Failing examples first; run names_first_spec.py and graph_reads_spec.py.",
   "state": "pending",
   "title": "Review fixes for card 204fa5da6bd6"
  }
 ],
 "is_done": false,
 "robot": "Graph",
 "title": "Examples for each owed-links behaviour, and a spec of LinksOwed"
}
```

## 9ac2e1c48a04 Direct tests for the stepped check's new parts

```json
{
 "id": "9ac2e1c48a04",
 "text": "Review fix for card 1e84700583e6 (b3405ac7a). Add failing-first examples for ChangeSoFar.followed_by (None meaning all kinds, refresh taken from the earlier change, order of pairs), RulesLeft.changed and changed_in, and GraphBuild._reached_kept (a practice whose rules ran is skipped; one whose rules did not keeps its change and owed checks). Clear RulesLeft._changed when the stage ends. Add an example for an overlay read that raises mid-stage (graph left read, rules owed, _rules_stage cleared), and assert one builder at a time for _rules_stage or guard it. Run graph_reads_spec and names_first_spec only.",
 "steps": [
  {
   "text": "Independent judge: do the direct tests cover each new part of the stepped check, and would each one fail if its part broke?",
   "state": "pending"
  }
 ],
 "is_done": false,
 "robot": "Graph",
 "title": "Direct tests for the stepped check's new parts"
}
```

## 61afd130323f Wider stepped-versus-whole comparison

```json
{
 "id": "61afd130323f",
 "text": "Review fix for card 1e84700583e6 (b3405ac7a). Widen checked_stepped_and_whole to a change reaching another practice (a story or a domain class) and a removed node, and stop at each overlay; confirm in a scratch worktree at 003d555dc that it fails there. Make checked_with_second_edit_between_steps fire on the named step (first give-way after the first overlay read), not the 3rd call. In names_first_spec assert every rules entry follows the edit. Run graph_reads_spec and names_first_spec only.",
 "steps": [
  {
   "text": "Independent judge: does the wider comparison show that a stepped check finds the same violations as a whole check, on cases that could tell them apart?",
   "state": "pending"
  }
 ],
 "is_done": false,
 "robot": "Graph",
 "title": "Wider stepped-versus-whole comparison"
}
```

# Plan: one change log, formats written from it (2026-12-08)

Replaces bug-by-bug work on cards 1, 8, 9, 18, 19 (d5ecd842793c), 31 and 33 with one redesign of how the graph is saved and loaded.

## Why the bugs keep coming
Today markdown is the source. An edit goes through several steps:
1. It writes the markdown file under the edit lock.
2. It updates the graph in place under the graph lock.
3. If that fails, it puts the files back, reads them again (`read_again`) and saves again in full.
4. An after-edit check then competes for the graph lock.
5. Outside changes are refused unless the person picks keep or overwrite.
6. `graph.json` is written at some later time.

That makes two locks, three save paths and two sources of truth. Every Saving-forever bug so far was one of those paths waiting on another. Each format is also read on its own, so a refresh of one file can drop what another file held (card 18).

## Target
**One write path: edit → change log → graph in memory → answer.** The files follow.

1. **Change log (the truth for now).** Every edit is a change, such as `story.rename {path, from, to}`. Its order and source are recorded: UI, chat, or a file. The change is checked against the model in memory, then appended as one JSON line to an append-only log for each base node, which is flushed to disk. The log is plain JSONL, with no database. Then it is applied to the graph. The edit answers in milliseconds. Nothing is acknowledged before it is on disk, so no acknowledged edit is lost.
2. **Snapshot, and trimming the log.** `graph.json` becomes a snapshot plus the log position it covers. Loading reads the snapshot and replays the log after it. Files are read only when their hash differs from the one last written. The log is session state and is never committed: git holds only the files the writers produce. Once every format has written a change, that change is folded into the snapshot and trimmed from the log. Until then it stays in the log, so nothing is lost before every file holds it. A format switched off and behind keeps its changes in the log until it is caught up.
3. **Each node writes its formats (eventually consistent).** No writer class sits beside the nodes. A *PersistentNode*, the base node every practice's node class extends (a subtype of *ModelNode*), persists each base edit three ways: it appends the change to the log, it changes itself in the graph, which `graph.json` saves as it saves any node, and it writes its own lines (*NodeLines*) in every format the graph has active (`Graph.active_formats`, read from each fidelity's formats in `session.json`). The log keeps how far each format has written. A format switched off, or behind after a failed write, is caught up by replaying the changes it missed on the nodes they name.
4. **Lead format for each stage.** Your idea, kept as stated:
   - Ideation leads with diagrams (drawio, whiteboard).
   - Defining leads with markdown.
   - Reality leads with code.

   **Hand edits go through the AI chat.** No code parses a hand-edited file. When a file's hash differs from the one its writer last wrote, the writer stops writing that file and turns its badge yellow. It sends the chat the file and the edit as a diff against what it last wrote. The chat reads the edit and applies it through the MCP model tools (`story.rename`, `scenario.new_step`, and so on). Those tools go through the change log like any other edit. The writer then writes the file again from the log, and the badge turns green. This works the same for every format, code included: a hand change to code becomes changes in the model through the tools. The tools keep the model's rules, and the chat decides what an edit means, so no conflict rule is needed.
5. **Reliable and agentic, format by format.** The formats are markdown, drawio, whiteboard and **code**. Code is a format like the others: its writer writes the story tests and code skeletons from the log, through the existing code renders. A hand change to code reaches the model through the chat, as above.
   - **Each format is switched on or off on its own,** for each session, stored in `session.json`. A format that is switched on follows the log in the background. A format that is switched off keeps its position in the log and falls behind without error. Only the formats in use cost time, such as markdown alone while defining.
   - **Clicking a format catches it up now.** The band shows one badge for each format: its colour and how many changes behind it is. Clicking the badge writes every waiting change to that format at once, whether the format is switched on or not, and the badge turns green when the file matches the log.
   - **Failures, for each format.** A failed write is retried with backoff, then moved to that format's dead-letter list. The other formats keep going. The writer sends the chat one message naming the change, the format, the file and the error. The chat fixes the file or the writer code, commits, pushes or opens a PR, and replays that format's list. Each badge's colour:
     - green: caught up
     - grey: switched off and behind, with the count
     - yellow: behind or retrying
     - red: a change is in its dead-letter list
6. **What gets deleted.** These all go:
   - in-place versus `read_again`
   - the edit lock's refusals, and `take_outside_change` / `overwrite_outside_change`
   - `_repeated_when_changed`
   - the after-edit check holding the graph lock (it runs on a snapshot instead)
   - the 2 s poll that reads files

   Under the no-legacy rule, none of these stay as a fallback.

## Patterns weighed
| Option | Fit |
|---|---|
| **Append-only change log + snapshot (event sourcing, CQRS projections)** | **Chosen.** Simple, readable as JSONL. Every format file can be rebuilt from the snapshot and the log. |
| **Transactional outbox** (retry, back-off, dead-letter) | Used for the format writers: the change and its "to write" entry are saved in one step, so a write can always be retried safely. |
| SQLite (WAL) as the store | Not used: too much for a log trimmed as formats catch up. |
| CRDT (Loro, Automerge, Yjs) | Built for many writers merging offline. Our server is a single writer, so a CRDT is overkill now. Loro's tree and history fit the graph shape if many writers come later. |
| Files as the only truth (today) | What causes the races above. |

## Steps
1. Write the change types for the Stories model and route the existing story map tools through log → apply. Flow A: first run end to end on a throwaway project.
2. Snapshot and replay loading; timing tests for open and edit (card 8's tests).
3. Markdown writer on its own thread using the current render; switching each format on or off in `session.json`; the band with one badge per format, where a click catches that format up.
4. Hand edits: a writer that finds a file changed by hand stops writing it and sends the chat the diff; the chat applies it through the MCP model tools. Log trimming once every format has caught up.
5. Failed writes go to each format's own dead-letter list and then to the chat (reuse `ChatToldFailures` and `failure-fix`).
6. Drawio, whiteboard and code writers (code: story tests and skeletons through the existing code renders); lead format chosen per stage.
7. Delete the old save paths and their specs; run the whole unit tier, then the heavy and e2e specs.

## Decisions (2026-12-08)
1. The log is session state and is never committed. A change is trimmed from it once every format has caught up with it, and not before.
2. The log is JSONL, written directly. No SQLite.
3. Hand edits are read by the AI chat and applied to the model through the MCP tools. No code parses them, and no conflict rule is needed.

## Code removed with the change
These go in the same change, with their specs, under the no-legacy rule:

- `OpenedStoryMap._save_on_own_lines`, `save()` used as a fallback, `_read_saved`, `_taken_in_place`, `_refuse_unless_read_back`, and `MAP_FILE_EDITS` (the edit lock)
- `StoryMapChangedSinceShown`, `StoryMapChangedOutside`, `take_outside_change`, `overwrite_outside_change`, and `_repeated_when_changed`
- `GraphReads.changed_in_place` and the `read_again` path in `SessionGraph`
- nothing: `FileChangedOutside` stays, and *PersistentNode* turns it into a *HandEdit* sent to the chat
- `shown_unless_edited`, the 2 s poll that reads the map
- `ChangedArtifact.check` holding the graph lock; the check reads a saved snapshot

## Increments (2026-12-08)
Built and tested practice by practice, format by format; each step green (its specs and a real run) and committed before the next. A practice and format pair not yet built fails loudly as a *FailedWrite* told to the chat, and the log keeps the change until `graph.synch` can write it.

To go on the story map under Map Work Into Knowledge Graph, as a sub-epic **Keep Every Edit In Change Log**, once the story map tools answer again:
- Knowledge Graph --> Keep Node Edit In Change Log
- Knowledge Graph --> Replay Change Log On Load
- Practice Node --> Write Node Edit To Markdown
- Practice Node --> Write Node Edit To Drawio
- Practice Node --> Write Node Edit To Whiteboard
- Practice Node --> Write Node Edit To Code
- Knowledge Graph --> Tell Chat About Failed Write Or Hand Edit
- Person --> Switch Format On And Synch It
- Knowledge Graph --> Trim Change Log Once Every Format Holds It

**Increment A: Change Log And Markdown.** Keep Node Edit In Change Log, Replay Change Log On Load, Write Node Edit To Markdown, Tell Chat About Failed Write Or Hand Edit, Switch Format On And Synch It (with the Story UI's badges and its saving fixed). Practices in order: Stories, Clean Engineering, DDD, UX, BDD.

**Increment B: Drawings.** Write Node Edit To Drawio, then Write Node Edit To Whiteboard. Practices in the same order.

**Increment C: Code.** Write Node Edit To Code, then Trim Change Log Once Every Format Holds It. Practices in the same order.

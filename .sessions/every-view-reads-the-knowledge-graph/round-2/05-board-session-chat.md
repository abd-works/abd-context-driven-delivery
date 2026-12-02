# Board, session, chat bar — deviations

Round 2, read-only audit of `space/kanban/` (Python and `app/`), `space/session/` (not `files/`), `space/repo/`, `harness/chat-ui/pane/hooks/`, `harness/chat/`, `tools/prompt_queue/`, `tools/prompt_log/`, `tools/error_display/`. Nothing was run. Line numbers are from branch `every-view-reads-the-knowledge-graph`.

How the stack is wired: every Python `@data_field` class is exported by the installer as a generated TypeScript adapter (`.claude/language-adapters/typescript/space/kanban/{board,ticket,fidelity-progress,stage,backlog-item}.ts`). The board app imports those through `@cdd/...` (`space/kanban/app/tsconfig.json` paths). So **the board's TS types are straight ports of the Python payloads**. The problem is the Python payloads themselves: `Ticket`, `FidelityProgress`, `Report`, `ReportRule`, `FileEntry`, `FormatChoice` are workflow and report objects built from session logs, report markdown, saved-violation files and declared-path globs, **not** from graph nodes. The chat bar adds its own hand-written types (`harness/chat-ui/pane/types/index.d.ts`) and roll-ups on top.

## Views and payloads covered

| View / payload | Built from | Verdict |
|---|---|---|
| `board.show` / `Board` (columns, stages, practices, fidelities, WIP, order) | guidance catalogue (`PracticeGuidance`, `FidelityGuidance`), `board.json`, session records | Consistent for guidance objects; workflow data is outside the graph (see GAP-1) |
| `board.overview` (`BoardOverview`, `ColumnOverview`, `BoardPractice`, `BoardFidelity`) | same as the board | Consistent (guidance model wrapped) |
| `Ticket` (`name`, `text`, `tags`, `children`, `column`, `progress`, `stage_work`, `next`) | session.json, idea file, session log | Workflow, not graph; ticket → stories is a regex deviation (S-1) |
| `FidelityProgress` (`state`, `actions`, `has_violations`, `violation_count`, `allowed_actions`, `report_file`) | session-log words, report files, saved violations, declared globs, progress cache | **Deviates** (K-1 … K-6) |
| `fidelity_progress.report` / `ticket.violations` / `ticket.violations_of` (`Report`, `ReportRule`, `Violation`) | report markdown regexes + saved-violation JSON + file text | **Deviates** (K-7 … K-14, N-1 … N-4) |
| `fidelity_progress.files`, `ticket.fidelity_files`, `ticket.root_files` (`FileEntry`) | declared-output globs, `practice.claims`, git changes, `versions.json` | **Deviates** (K-15 … K-19) |
| `ticket.format_choices` / `choose_formats` (`FormatChoice`) | `FormatGroup` + glob file lists | **Deviates** (K-20, K-21) |
| `ticket.overlay_choices` (`OverlayChoice`) | graph's pattern registry, session.json | Consistent (icon is derived, K-22 minor) |
| `fidelity_progress.help` (`Help`) | `PracticeGuidance` / `FidelityGuidance` overview, guidance, rules | Payload consistent; both renderers re-parse its markdown (K-23, H-6) |
| `accept_violation` / `reopen_violation` (`violations-accepted.json`) | report-shown violation, file line text | **Deviates** (N-5, N-6) |
| `violation-history.jsonl` | report markdown regexes, subject regex | **Deviates** (N-7 … N-9) |
| `session.check_changed_artifact` (`ChangedArtifact`) | declared globs, `rglob` | **Deviates** (N-10) |
| `session.guidance_selection` (`GuidanceSelection`, `FormatGroup`, `PracticeSelection`, `FileListing`) | guidance model, session.json, `FileEntry.fidelities` | Mostly consistent; duplicate shapes (N-11, N-12) |
| `session.record_test_tier` (`TestTiers`) | session.json keyed by folder path | **Deviates** (N-13) |
| Session graph (`SessionGraph`, `DocumentGraph`) | `harness/graph` | Consistent |
| CDRs, handoffs, session log, idea file | glob + regex on session markdown | Workflow docs; CDRs are a graph GAP (N-14) |
| Board app TS (`src/kanban/**`) | generated adapters | Mostly consistent; own roll-ups and markdown parsing (K-24 … K-27) |
| Chat bar (`harness/chat-ui/pane/hooks/chat-bar/*`) | `board.overview`, `guidance_selection`, hand-written types | **Deviates** (H-1 … H-9) |
| board-chat, health, repo, session, error-display, shared hooks | chats, server health, repos, failures | Consistent (no guidance content) |
| `harness/chat/chat.py`, `tools/prompt_queue`, `tools/prompt_log`, `tools/error_display` | chat message files, prompt text, failure kinds | Consistent (no guidance content) |
| `space/repo/*` | git | Consistent (no guidance content) |

## Deviations

### Kanban: Python payloads (K-)

**K-1. Rule broken: Access.** Where: `space/kanban/ticket.py:1125-1143` (`FidelityProgress.from_log`), `space/session/session_log.py:125-129` (`LogLine.names`).
Now: a fidelity's progress comes from session-log text. A log line "names" a fidelity when the fidelity's `name` and the practice's key or class name are among its whitespace-split words.
Should: read the fidelity from the action record the graph or the action catalogue keeps, by fidelity identity, not by word matching. GAP-1: the graph holds no node for a fidelity's work on a ticket.

**K-2. Rule broken: Access, Proprietary data.** Where: `space/kanban/ticket.py:51,1132`.
Now: `has_violations` is true when the word `graph-rule` appears in the latest validate log line. Whether a fidelity has violations is read from a log string, not from any graph or violation object.
Should: be derived from the violations the session graph holds for the fidelity's nodes (`return_nodes({paths, violations: true})`, or the saved graph's `violations([practice])`).

**K-3. Rule broken: Access.** Where: `space/kanban/ticket.py:1220-1232` (`_has_files`), `space/session/practices/practice_session_output.py:622-634` (`has_named_output`, `has_found_output`).
Now: "has output", which gates Validate and Render (`allowed_actions`), is worked out by globbing the fidelity's declared output patterns over the session's folders.
Should: ask the graph whether it holds any node of the fidelity's practice and fidelity under the session's roots.

**K-4. Rule broken: Proprietary data.** Where: `space/kanban/progress_cache.py:227-364`, used at `ticket.py:1231,1299`.
Now: `progress-cache.json` keeps `has_output`, `violation_count` and `accepted_count` per fidelity, keyed by log-line counts, declared paths and report mtimes. This is a cache of derived data that exists only for the board.
Should: once K-2 and K-3 read from the graph, cache on the graph's own version or saved graph rather than in a board-only file. Count the violations from graph nodes.

**K-5. Rule broken: Access.** Where: `space/kanban/ticket.py:1263-1306`, `space/kanban/report.py:309-316`, `space/session/validation/validation_report.py:219-231`.
Now: `report_file`, `latest_report` and `violation_count` find the latest report by globbing `{slug}-*.md` in the reports folder and sorting by the timestamp in the file name.
Should: a validate run should be recorded as a graph-side artifact (the saved graph and its run stamp), and the board should read violations from it, not from a report-file name. GAP-2: validate runs are not first-class in the graph.

**K-6. Rule broken: Access.** Where: `space/kanban/ticket.py:1373-1379`, `space/kanban/report.py:340-349`.
Now: `_is_judged_failing` turns a passing validate into a failed one by regex-reading the judgment in the report markdown (`Judgment.from_report`).
Should: judged findings should be written as violations on nodes in the saved graph and read from there (GAP-3).

**K-7. Rule broken: Access.** Where: `space/kanban/report.py:487-500` (`_judged`), `space/session/validation/validation_judgment.py:12-19,30-77`.
Now: judged findings are rebuilt by regexes on the report markdown: `JUDGMENT_HEADING` (`## Judgment — \`file\``), `JUDGED_RULE_HEADING`, and `FINDING_LINE` (`- file:line message`). The file and line come from text the agent wrote. Findings have no `node_id`.
Should: the judge writes findings through the model, as `Violation`s on node ids in the saved graph, and the report reads them back with `SavedGraph.violations`. GAP-3.

**K-8. Rule broken: Access.** Where: `space/kanban/report.py:496-500` (`_judged_violation`).
Now: when a finding names a file only by its base name, it is matched to the judged file by comparing `Path(named).name` strings. This is a name match that rebuilds the finding → file link.
Should: use the node's `Source` file.

**K-9. Rule broken: Access.** Where: `space/kanban/report.py:502-505`, `harness/graph/violation.py:193-196` (`in_file` / `source`).
Now: a graph hit's surrounding source lines are read with `file.read_text()` from `workpath / hit.location`.
Should: use `graph.source(node_id)` (`NodeSource` / `FileLines`), which gives the node's own lines.

**K-10. Rule broken: Access.** Where: `space/kanban/report.py:466-485` (`_checked_graph`, `_hits_by_rule`).
Now: these read the saved graph, which is correct. But the saved validation graph keeps only violations and overlays (`SavedGraph.from_violations`). The rules each report "answers for" are then filtered by guidance rule slugs and by "earlier fidelity has a newer report", which is decided by file-name timestamps (`report.py:433-455`).
Should: the saved graph should keep the fidelity of each hit, or the node's fidelity, so each fidelity's rules are known without comparing report timestamps (GAP-4: violations carry a practice but not a fidelity).

**K-11. Rule broken: Proprietary data.** Where: `space/kanban/report.py:116-178,198-292`.
Now: `Report` and `ReportRule` are a board-only shape: violations regrouped under rules, with `count`, `candidate_count`, `accepted` and `accepted_count`, plus prompt strings. `identity` (`:176-178`) de-duplicates rules across fidelities by `(slug, practice, location, line, message)` tuples.
Should: send the graph's `GraphRulesCollection` (rule → violations on nodes) shape. Prompts belong on the rule or violation, keyed by node id.

**K-12. Rule broken: Render, Proprietary data.** Where: `space/kanban/report.py:61-113,164-168,253-260`.
Now: Fix and False prompts are written by pasting `location:line` and `source` line text. `fix_prompt` points the agent at the report markdown path ("found in this report: …"), so the agent re-reads report text instead of nodes.
Should: name node ids and their `Source` so the edit goes to the node's location (Edit rule).

**K-13. Rule broken: Access.** Where: `space/kanban/report.py:170-173,220-226`, `space/kanban/ticket.py:749-751,961-966`.
Now: `violations_of(path)` (the Files app's "Display violations") filters report violations by `PurePosixPath` prefix on the `location` string.
Should: use `return_nodes({paths:[path], violations:true})` on the session graph.

**K-14. Rule broken: Access.** Where: `space/kanban/ticket.py:954-959` (`TicketWork.violations`).
Now: the ticket's stage violations are the union of each fidelity's report, taken only for fidelities whose log line contained `graph-rule` (K-2). A fidelity whose log was not marked never contributes, even when the graph holds violations on its nodes.
Should: use the graph's violations for the stage's practices and fidelities.

**K-15. Rule broken: Access.** Where: `space/session/practices/practice_session_output.py:545-560,653-686` (`WrittenFiles.files`, `_declared_files`, `_found`), feeding `fidelity_progress.files` (`ticket.py:1356-1359`) and `ticket.fidelity_files` (`ticket_choices.py:44-50`).
Now: a fidelity's files are found by globbing declared output patterns, including the widened `**/.context/**` pattern (`:643-651`), then re-matching `declared.pattern.search`.
Should: list the source files of the graph's nodes of that practice and fidelity (`Node.source`, `fidelity_read_at`).

**K-16. Rule broken: Access.** Where: `space/session/practices/practice_session_output.py:671-681,699-702`.
Now: a code fidelity's files are the files git says the branch changed, filtered by extension and by `practice.is_production_code(path)` (a path rule).
Should: use the code nodes the graph read under the root (module and class nodes' sources), with the test-vs-production split taken from the TDD overlay's per-file tier facts.

**K-17. Rule broken: Access.** Where: `space/kanban/ticket_choices.py:52-68` (`root_files`, `_root_file`), `space/kanban/ticket.py:1156-1160`, `practice_session_output.py:562-582`.
Now: `FileEntry.fidelities` (which fidelities own a file) is decided by asking every fidelity whether it `holds(file)`, using the declared glob plus `practice.claims(file)`. For DDD, `claims` regex-scans the file text for stereotypes and building-block names, and walks parents for `.context/bounded-context.md` (`cdd_guidance/practices/ddd/ddd.py:80-96`).
Should: a file's fidelities are the practices and fidelities of the nodes the graph read from it.

**K-18. Rule broken: Proprietary data.** Where: `space/session/practices/practice_session_output.py:716-740` (`latest_version`, `publication_of`).
Now: the version of a published whiteboard or canvas is found by globbing `*.version-N*` siblings. The publish link is read from the file's `board` field or `versions.json`.
Should: if the link is graph content, it should be a fact on the document node. It may be plumbing; flagged as GAP-5 (published location is not a node fact).

**K-19. Rule broken: Proprietary data.** Where: `FileEntryData` (generated `fidelity-progress.ts`: `is_listed`, `is_session_work`, `hidden_by_formats`, `published_kind`, `published_name`, `fidelities`).
Now: this is a file-centric parallel schema, built per page with derived listing flags.
Should: carry graph node references (file → node ids → practice and fidelity). Listing flags are view state and could stay.

**K-20. Rule broken: Access.** Where: `space/kanban/format_choice.py:160-164` (`made`), `ticket_choices.py:73-76`.
Now: "how many fidelities have output in this format" counts glob-found files (K-15).
Should: count the graph's document nodes per fidelity and format.

**K-21. Rule broken: Proprietary data.** Where: `space/kanban/format_choice.py:119-176` vs `space/session/practices/guidance_selection.py:112-166`.
Now: one format chip has two shapes. `FormatGroup` has `label`, `offered`, `formats` and `is_selected`. `FormatChoice` has the same fields plus `made`, with `is_selected` renamed to `is_chosen`.
Should: use one shape.

**K-22. Rule broken: Render (minor).** Where: `space/kanban/overlay_choice.py:198-202`.
Now: the icon is derived as the first and last letter of the pattern name.
Should: use a display fact on the pattern guidance, if one is wanted.

**K-23. Rule broken: Proprietary data (minor).** Where: `space/kanban/board.py:795-801` (`Help._has_page`).
Now: the board's catalogued fidelity is found by name (`fidelities.called(fidelity.name)`) across two practice instances.
Should: use one practice instance per session (the session's knowledge-graph practice), so identity rather than name joins them.

### Kanban: board app TypeScript (K-)

**K-24. Rule broken: Access, Render.** Where: `space/kanban/app/src/kanban/shared/markdown-text.ts:1-63`, `board/help-text.ts:7-10`, `board/help-panel-view.tsx:58-71`.
Now: guidance overview and guidance markdown is regex-parsed in TS (`HEADING_LINE`, `LIST_LINE`, `RUN_PATTERN`, `LINK_PATTERN`, fences, tables) into an own `HelpBlock` / `TextRun` tree. The first heading is dropped by position.
Should: render from the practice's own markdown model (`harness/markdown` sections), or have Python send structured sections.

**K-25. Rule broken: Render.** Where: `space/kanban/app/src/kanban/ticket/tile-actions-client.ts:16-51`.
Now: `ChipFace`, `StepFace` and `TileBar` are own types. They derive a `standing` / `count` text from `made` and `offered`, and a validate face from `has_violations` / `violation_count`. `reportOf` (`:29-32`) picks which fidelity's report a tile opens: the first in `violations` state, else the first with a report.
Should: this is mostly presentation. The report pick is a rule that should be Python's.

**K-26. Rule broken: Render.** Where: `space/kanban/app/src/kanban/ticket/report-client.ts:70-76`.
Now: `promptsOf` pairs prompts with violations by array index (`violation_prompts[violations.indexOf(violation)]`).
Should: put the prompt on the violation, keyed by node id.

**K-27. Rule broken: Render (minor).** Where: `space/kanban/app/src/kanban/ticket/ticket-work.ts:229-231`, `report-panel-view.tsx:8`.
Now: `violatedSlugs` is recomputed from `state === 'violations'`. The report title falls back from practice to slug.
Should: this is minor presentation. List it, no action needed beyond K-2.

### Session (N-)

**N-1. Rule broken: Access.** Where: `space/session/validation/validation_report.py:127-134,196-216` (`RULE_HEADING`, `HIT_LINE`, `LINKED_LINE`, `SUBJECT`, `listed_hits`).
Now: graph hits are re-parsed out of the report markdown, including the node "subject" from text and the line from the link anchor `#Lnn`. They are used to rebuild the history (N-8). These hits have no `node_id`.
Should: read the saved graph beside each report.

**N-2. Rule broken: Access.** Where: `space/session/validation/validation_report.py:186-189`.
Now: `has_result` regex-searches the report for `^#{1,2} Judgment`.
Should: be a recorded state of the validate run.

**N-3. Rule broken: Access.** Where: `space/session/validation/validation_judgment.py:80-105` (`ReportJudgment.noise`, `NOISE_HEADING`, `NOISE_ROW`).
Now: graph hits the judge calls noise are parsed from a markdown table (`| file:line | rule | reason |`), with no node id.
Should: the judge's verdict should be recorded on the violation (node id + rule) in the saved graph.

**N-4. Rule broken: Proprietary data.** Where: `space/session/validation/validation_report.py:137-172`.
Now: the report's identity, timestamp and ordering live in the file name (`{slug}-{YYYYMMDDTHHMMSS}[_n].md`), and `is_newer_than` compares name strings.
Should: be a run record (GAP-2).

**N-5. Rule broken: Proprietary data.** Where: `space/session/validation/accepted_violations.py:332-454`.
Now: `.context/violations-accepted.json` keys an acceptance by `(rule, node_id, message)`, or for node-less findings by `(rule, file, content)`. `content` is the trimmed text of the judged line.
Should: once findings carry node ids (GAP-3), key every acceptance by `(rule, node_id)`. The file-and-content fallback exists only because judged findings bypass the graph.

**N-6. Rule broken: Access.** Where: `space/session/validation/accepted_violations.py:436-445` (`_judged_content`).
Now: reads the violation's file with `read_text()` and takes line `n`.
Should: use the node's `Source` text.

**N-7. Rule broken: Access.** Where: `space/session/validation/violation_history.py:26-29,66-69,281-290`.
Now: `HistoryHit.node` is extracted from the violation's `subject` text by the regex `` `name` ``. Judged findings are matched to hits by a backtick-name regex on the message (`JUDGED_NODE`), and by file and line.
Should: key by `node_id`, which the violation already has for graph hits.

**N-8. Rule broken: Access.** Where: `space/session/validation/violation_history.py:219-231,266-279`.
Now: `rebuild` and `_judged` rebuild the history from report markdown (N-1, K-7, N-3).
Should: read the saved graphs.

**N-9. Rule broken: Proprietary data.** Where: `space/session/validation/violation_history.py:35-191`.
Now: `violation-history.jsonl` has its own schema (`event`, `run`, `at`, `commit`, `rule`, `file`, `line`, `node`, `verdict`, `matched`), keyed by `(rule, file, node-name)`. It is not the graph's `Violation` shape.
Should: port `Violation` data (`rule`, `practice`, `node_id`, `subject`, `location`, `line`, `message`) and add run fields.

**N-10. Rule broken: Access.** Where: `space/session/validation/changed_artifact.py:505-516`.
Now: the chat bar's after-edit check decides which fidelities to validate through `fidelity.declared.includes(file)` globs, and expands a folder with `rglob("*")`.
Should: refresh the changed file in the session graph and validate the fidelities of the nodes read from it.

**N-11. Rule broken: Proprietary data (minor).** Where: `space/session/practices/guidance_selection.py:84-110` (`PracticeSelection.short_name`, `colour`).
Now: practice display fields are duplicated from `PracticeGuidance` in a second shape, alongside the board's `BoardPractice`.
Should: send one practice reference.

**N-12. Rule broken: Access.** Where: `space/session/practices/file_listing.py:56-66`.
Now: listing per root file depends on `entry.fidelities`, which comes from K-17's glob and claims logic.
Should: follow once K-17 is fixed.

**N-13. Rule broken: Proprietary data.** Where: `space/session/test_tiers.py:35-76`, `session_record.py` (`test_tiers`).
Now: module → `{tier: tool}` is kept in session.json, keyed by a folder-path string. Meanwhile the TDD overlay records each test file's tier in the graph.
Should: the module node in the graph should carry its tiers (GAP-6).

**N-14. Rule broken: Access (GAP).** Where: `space/session/decision_records.py:8,19-35`, `session.py:339-372`.
Now: CDRs are listed by globbing `.context/cdr/*.md`, numbered by a filename regex.
Should: CDRs are module context but have no graph node (GAP-7).

**S-1. Rule broken: Access.** Where: `space/session/idea_file.py:9,40-62`, `space/session/session.py:647-650`. Consumed at `harness/guidance_actions/guidance_actions.py:615-628` (the "Stories in this session" scope injected into generate and validate) and `cdd_guidance/practices/stories/model/opened_story_map.py:108`.
Now: ticket → stories in scope comes from the regex `^#+\s*Story:\s*(.+?)` on the ticket's idea markdown. These are plain names, matched to stories by name downstream.
Should: link the ticket to story nodes through a graph edge (GAP-8). Ticket ↔ increment and ticket ↔ fidelity are not graph edges either.

**S-2. Rule broken: Access (workflow, minor).** Where: `space/session/session_checkout.py:20-23` (`names_ticket`).
Now: ticket ↔ branch is found by a whole-word regex on the branch name. This is workflow, not guidance content. Noted only.

**S-3. Rule broken: Access (workflow, minor).** Where: `space/session/handoffs.py:14-16,33,62`.
Now: next steps are read from the handoff markdown by regex (`## Approach for Next Agent`, numbered steps). This is session workflow, not guidance. Noted only.

### Chat bar and hooks (H-)

**H-1. Rule broken: Proprietary data.** Where: `harness/chat-ui/pane/types/index.d.ts:92,95-96`.
Now: `FormatChoiceJson` and `OverlayChoiceJson` are hand-written copies of `FormatChoice` and `OverlayChoice`, not the generated adapters.
Should: import `FormatChoiceData` and `OverlayChoiceData` from `@cdd/space/kanban/ticket`.

**H-2. Rule broken: Render, Proprietary data.** Where: `harness/chat-ui/pane/hooks/chat-bar/chat-bar-client.ts:164-167` (`formatChoices`).
Now: `GuidanceSelection.formats` (`FormatGroup`) is reshaped into `FormatChoiceJson`. `is_selected` is renamed to `is_chosen`, and `made: 0` is fabricated.
Should: send one chip shape (K-21) and render it as sent.

**H-3. Rule broken: Render.** Where: `harness/chat-ui/pane/hooks/chat-bar/fidelity-progress-client.ts:121-157` (`PracticeDotClient`), `chat-bar-client.ts:147-153`.
Now: per-practice roll-ups computed in TS:
- the dot's state is the "least finished" fidelity by an own ranking (`STATES_BY_PROGRESS`);
- the dot's violation count is a sum;
- `violating` is the first fidelity with violations.

None of this is in the model.
Should: be a practice-level progress in Python (or in the graph), sent as data.

**H-4. Rule broken: Render.** Where: `harness/chat-ui/pane/hooks/chat-bar/fidelity-progress-client.ts:23-24,57-61`.
Now: a fidelity's display name is rebuilt from the board label: `-` and `_` become spaces, the first letter is capitalised, and a `SHORT_NAMES` table shortens some names.
Should: use the fidelity's own display name from the guidance model.

**H-5. Rule broken: Render (minor).** Where: `fidelity-progress-client.ts:16-21` (`LOOKS`) vs `space/kanban/app/src/kanban/shared/board-brand.ts` (`STATES`), and `chat-bar/stage-client.ts:7-9` (`STAGE_ICONS` keyed by stage name).
Now: two hand-kept state-look tables, and stage icons keyed by name.
Should: stage icons and state looks should be facts of the approach stages, sent once.

**H-6. Rule broken: Render, Access.** Where: `harness/chat-ui/pane/hooks/chat-bar/fidelity-help-client.ts:21-34`.
Now: `HelpData` is recomposed into a new markdown page. The overview's first heading is stripped with the regex `^#+ .*\n+`, and the page adds its own headings and `### slug` rule sections. This is a second help renderer that differs from the board's (K-24).
Should: share one help rendering from the guidance model.

**H-7. Rule broken: Access.** Where: `harness/chat-ui/pane/hooks/chat-bar/changed-artifact-client.ts:253-270`.
Now: the trigger is correct. It relies on N-10's glob-based fidelity match, and the count then rendered relies on K-2's log word.
Should: be fixed upstream (N-10, K-2).

**H-8. Rule broken: Access.** Where: `chat-bar/fidelity-files-client.ts:214-243`, `chat-bar/session-card-view.tsx:60-82`.
Now: files and violations open by fidelity slug and ticket name. The Files app then lists files from K-15's globs, and the report panel shows K-11's report. The card's folder chip is `session.practices[key].root` (`fidelity-progress-client.ts:106-108`), and the folder de-duplication is computed in TS (`chat-bar-client.ts:177-181`).
Should: be fixed upstream. Opening on nodes or a graph `Filter` would make this consistent.

**H-9. Rule broken: Render (minor).** Where: `chat-bar-client.ts:43-45,101-105,126-128`.
Now: open tickets are flattened from columns, and each column is placed relative to the session's column by index.
Should: this is presentation over `board.overview`. Acceptable, noted only.

## Gaps in the graph

| ID | Missing | Needed by |
|---|---|---|
| GAP-1 | Work state per ticket × fidelity (generated, validated, moved) | K-1, K-2 (or keep as workflow, but derive violations from the graph) |
| GAP-2 | Validate run as a record (id, time, commit, paths, fidelity) with its saved graph | K-5, N-4, N-9 |
| GAP-3 | Judged findings and judged-noise verdicts as violations on node ids in the saved graph | K-6, K-7, K-8, N-3, N-5 |
| GAP-4 | Fidelity on each violation (or on each node) | K-10, K-14 |
| GAP-5 | Published link and version of a whiteboard or canvas document as a node fact | K-18 |
| GAP-6 | Test tiers per module node | N-13 |
| GAP-7 | CDR nodes (module → decision) | N-14 |
| GAP-8 | Ticket → story / increment edges | S-1 |
| GAP-9 | Practice-level roll-up of progress | H-3 |
| GAP-10 | Display name and short name of a fidelity as a guidance fact (only `label` exists) | H-4 |

## Checked and consistent

- `space/session/session_graph.py` (`SessionGraph`, `DocumentGraph`): the one owner of the session's graph; reads go through `harness/graph`.
- `Session.choose_overlays`, `pattern_overlays`, `ticket.overlay_choices` and `choose_overlays`: use the graph's pattern registry and apply overlays to the graph.
- `ReportFile._checked_graph` and `_scanned_rules` (`report.py:466-485`): graph hits come from `SavedGraph.violations` with node ids (the access is right; see K-10 for what is missing).
- `Board`, `Stage`, `BoardOverview`, `BoardPractice`, `BoardFidelity`, `ColumnOverview`, `Help`: wrap `PracticeGuidance` and `FidelityGuidance` objects; the TS reads the generated adapters.
- Board app generated-adapter clients (`fidelity-progress-client.ts`, `ticket-practices.ts`, `column-client.ts`, `practice-client.ts`, `report-client.ts` getters): straight ports of the Python data.
- `space/kanban/app/src/session-board/cdd-routes.ts`, `board-api.ts`: generated routes, no reshaping.
- `GuidanceSelection` stages, practices and commands; `FileListing` listing flags (view state over `FileEntry`).
- Backlog (`backlog_folder.py`, `backlog_item.py`, `IdeaFile.heading` and `text`), `board.json` order and WIP, `card_name.py`, `ticket_tree.py`, `ticket_checkout.py`, `leaving_handoff.py`, `unreadable_session_file.py`: workflow records, no guidance content.
- `space/repo/*`: git plumbing.
- `harness/chat/chat.py`: chat message files.
- `tools/prompt_queue`: its regexes act on user prompt text, not guidance.
- `tools/prompt_log`: logs only.
- `tools/error_display/failure.py`: failure kinds.
- Hooks `board-chat`, `health`, `repo`, `session`, `error-display`, `shared`: no guidance content.
- `space/kanban/story_test.py` and the `*_examples.py` / `*_tiers.py` files: test support; their fixture paths are seeds, not readers.

## Counts by rule

Some IDs break two rules; each is counted under its primary rule.

| Rule | Count | IDs |
|---|---|---|
| Access | 29 (+2 workflow-only) | K-1, K-2, K-3, K-5, K-6, K-7, K-8, K-9, K-10, K-13, K-14, K-15, K-16, K-17, K-20, K-24, N-1, N-2, N-3, N-6, N-7, N-8, N-10, N-12, N-14, S-1, H-6, H-7, H-8 (S-2 and S-3 are workflow-only) |
| Render | 10 | K-12, K-22, K-25, K-26, K-27, H-2, H-3, H-4, H-5, H-9 |
| Edit | 1 | K-12 (Fix prompts send the agent to report text and `location:line`, not node `Source`) |
| Proprietary data | 12 | K-4, K-11, K-18, K-19, K-21, K-23, N-4, N-5, N-9, N-11, N-13, H-1 (H-2 also) |

# Graph app, Files app, viewers — deviations

Round 2, read end to end on branch `every-view-reads-the-knowledge-graph`, read-only. Covers `harness/graph/` (Python and `app/` TypeScript), the generated TypeScript adapters the apps import (`.claude/language-adapters/typescript/harness/graph/graph.ts`, `.../space/session/session.ts`; generated from the Python `@data_field` answer classes), `harness/files_app/`, `space/session/files/`, `harness/markdown/`, `harness/drawio/`, `harness/whiteboard/`, `harness/design_canvas/`, `tools/drawio_viewer/`. Story explorer out of scope.

**The reference schema** (what a straight port must carry):

- **Node** (`harness/graph/graph.py:316-340`): `node_id`, `name`, `type`, `practice`, `stage`, `source: Source`, `facts` (`graph_facts` attributes plus `data`, `graph.py:391-396`), `parent`, `rules`, `file_language` (`graph.py:435-444`), `places` / `written_in` (`graph.py:486-501`), `fidelity_read_at`.
- **Source** (`graph.py:108-121`): `file`, `start_line`, `end_line`, `root`, `text`.
- **Edge** (`harness/graph/edge.py`): `parent`, `child`, `kind`, `order`, `display` (`direct` / `grouped` / `relationship`), `facts: dict[str, list[str]]`.
- **Saved graph** (`saved_graph.py:51-78`): `NodeRecord {node_id, name, type, practice, file, line, end_line, stage, facts}`, `EdgeRecord`, and per-practice `violations: ViolationData[]`.
- **Filter** / **FilterRequest** (`node_filter.py:19-33,125-239`).
- **Violation** (`violation.py:45-58`, `:282-311`): `rule, practice, node_id, subject, location, line, end_line, message, severity, scope, source`.

## Views and payloads covered

| View / payload | Producer → consumer | Verdict |
|---|---|---|
| `graph.explorer_trees` / `explorer_branch` → `ExplorerEntryData` | `explorer.py:69-118`, `graph.py:811-829` → `graph/explorer-trees.ts`, `GraphView.tsx`, `files-graph.ts`, `files-graph-view.tsx` | **Reshaped**: no source, no facts, no edges. Edges are turned into made-up holder nodes, rules into made-up nodes, and the label is worked out (G-1 to G-5) |
| `graph.source` / `session.graph_members` → `NodeSourceData` | `explorer.py:245-291`, `graph.py:763-797` | **Reshaped and padded**: Source is flattened into the node, call markers are injected into `text`, `members` carries every class in the graph, `owner` is a name string, language is missing (G-6 to G-10) |
| `graph.return_nodes` → `FilteredNodeData` | `explorer.py:216-242` | **Reshaped**: ancestors and children as names only; no source, facts or edges (G-11) |
| `graph.filter_choices` → `FilterChoicesData` | `node_filter.py:36-122` | Consistent; the TS selection renames fields (G-13) |
| `graph.inventory` / `set_overlays` | `graph.py:683-721`, `explorer.py:164-201` | Consistent (counts and labels taken from the graph) |
| Rules and violations in the tree (`GraphRulesCollectionData`, `GraphRuleData`, `ViolationData`) | `graph_rules_collection.py`, `violation.py` | **Reshaped**: rules posing as nodes, Violation renames Source fields (G-3, G-4, G-12) |
| Graph app source view (`SourceView.tsx`, `call-expansion.ts`, `source-folding.ts`) | TS | **Parses on its own**: calls, classes, variable types, heading folds, decorators, language (G-14 to G-19) |
| Graph app selection, filter and labels (`graph-selection.ts`, `filter-selection.ts`, `kind-mark.tsx`, `overlay-labels.ts`) | TS | **Own types and maps** (G-12, G-13, G-20, G-21) |
| Graph-internal Source placement (`Source.align_*`, `_calls_on_line`) | `graph.py:145-313` | **Locates by text search** inside the graph itself (G-22, G-23) |
| `graph.correction_prompt` / `fix_prompt` | `violation_correction.py` | Prompt text drawn from the node and rule; a minor reshape (G-24) |
| Pattern overlay roles | `pattern_overlays.py:69-80` | Parses a markdown table in the guidance (G-25) |
| `session.file` → `SessionFileData` (text, language, rendered_form, comments, changes, folds, steps, callouts, violations) | `space/session/files/session_file.py` | **Mostly its own**: link callouts by regex, step call-site by regex, own Range / Fold / StepCallout / FileViolation shapes, language by extension (F-1 to F-10) |
| `session.graph_trees` / `graph_branch` / `graph_filter_choices` / `graph_fix_prompt` | `session_explorer.py:41-92` | Pass-throughs of the graph's own answers. Consistent apart from the inherited G-issues |
| `session.graph_node_ranges` → `RangeData[]` | `session_explorer.py:94-104`, `node_spans.py` | **Own shape plus heading search** (F-11, F-12) |
| File view filter (`FileViewFilter`) | `file_view_filter.py` | Uses the graph's `Filter`, but file-to-practice by declared glob (F-13) |
| File listing (`folder_files`, `root_files`, `fidelity_files` → `FileEntryData`) | `file_manager.py:190-300`, `file_listing.py`, `space/kanban/ticket_choices.py:44-68` | **Not from the graph**: fidelity membership by glob, format by extension (F-14, F-15) |
| Display violations (`ticket.violations_of` → `ReportData`) | `space/kanban/ticket.py:749-751,961-966`, `report.py:213-226` | **Reads report files**, in a rule-first shape (F-16) |
| Files app TS (source view, outline folds, callouts, rendered markdown, graph view, selection) | `harness/files_app/app/files/*` | **Several own parsers and shapes** (F-17 to F-28) |
| Draw.io link → Files app | `harness/files_app/app/drawio-link.ts`, `tools/drawio_viewer/drawio_viewer.py` | **Path#anchor links resolved by reading and regexing markdown** (V-1 to V-3) |
| Whiteboard element ids | `harness/whiteboard/whiteboard.py:47-85` | **Identity hashed from names** (V-4) |
| `harness/markdown` | `markdown.py` | Shared parser (part of the format conversion). Its anchor rule is copied twice in TS (V-5) |
| `harness/drawio/drawio.py`, `harness/design_canvas/*` | codecs, canvas.json, versions.json | Format and plumbing; consistent (see the last section) |

## Deviations

### Graph (harness/graph, Python and app/)

**G-1. Rule broken: Proprietary data / Render.** Where: `harness/graph/explorer.py:69-98`, `graph.py:549-566`; TS `graph.ts` `ExplorerEntryData`. What it does now: a tree entry is `{node_id, name, type, label, children, children_left_out}`. The node's `source` (`file, start_line, end_line`), `facts`, `practice`, `stage`, `file_language`, `places` and `fidelity_read_at` are all left out. Each consumer then asks again (`graph.source`, `session.graph_node_ranges`) or works the value out itself (G-14, G-19). What it should do: send the node as the graph holds it: the identity, plus `practice`, `source {file,start_line,end_line}`, `facts`, `file_language`, `places`. The explorer tree is only a nesting of those node records. **GAP**: no exported Node data type exists. `NodeRecord` (saved_graph) is the nearest, and the apps never receive it.

**G-2. Rule broken: Proprietary data.** Where: `graph.py:625-634` (`_holder_for`), `:600-613` (`_place_metrics`); filter `node_filter.py:147`; consumers `node_spans.py:132,149`, `GraphView.tsx:69-70`. What it does now: grouped and relationship edges are sent as **made-up nodes**: `type = kind`, `name = kind`, `node_id = "{practice}:{kind}:{node_id}"`. Metrics are made-up `Metric` nodes with id `"{holder}:{metric}"`. The edge's `kind`/`display`/`order`/`facts` never leave Python. Consumers spot a group by the trick `type == name`. What it should do: send edges as edges (`EdgeRecord {parent, child, kind, order, display, facts}`) next to the node records, and let the view nest them. Metrics should go as node facts. **GAP**: edge facts (for example `reached`, `through`, `edge.py:13-15`) reach no app.

**G-3. Rule broken: Proprietary data.** Where: `graph_rules_collection.py:158-177` (`type "rules"`, `node_id "{node}:rules"`), `:74-93` (`type "Rule"`, `name = slug`, `node_id "{node}:rules:{slug}"`, `children []`). What it does now: rules are dressed up as tree nodes, with made-up ids, a made-up type, and `name` repeating `slug`. TS tells them apart by duck typing: `'status' in item` (`explorer-trees.ts:7-9`), `child.type === 'rules'` (`explorer-trees.ts:37`, `files-graph.ts:49`), `child.name === 'rules'` (`explorer-trees.ts:53`), `node.type === 'Rule'` (`GraphView.tsx:69,123`). What it should do: send `rules: GraphRuleData[]` as a field of the node record (`node.rules`). The tree renders them under the node.

**G-4. Rule broken: Proprietary data.** Where: `violation.py:45-58,141-153,282-302`. What it does now: a violation names its place `location`/`line`/`end_line`, while Source names the same place `file`/`start_line`/`end_line`, NodeRecord `file`/`line`/`end_line`, and Range `path`/`start_line`/`end_line`. That is three names for one place. `subject` is a derived string (`` "Type `name`" ``) that copies `node.type`/`node.name`. What it should do: give a violation `node_id` plus a `source: {file,start_line,end_line}`, with the Source field names, and drop `subject` (the node supplies it).

**G-5. Rule broken: Render (derived label).** Where: `explorer.py:121-161` (`PlaceLabels`), `harness/markdown/markdown.py:104-110` (`link_words`). What it does now: `label` is worked out per place: markdown links are stripped from the name, folders get relative paths, and a duplicate gets `(file)` added. Nothing in the graph holds it, and TS shows it in place of `name` (`explorer-trees.ts:18-20`). This is acceptable as a display label, but it is a derived field. What it should do: either keep the display name as a node fact (`display_name` written by the reading), or have the view work it out from `name` + `source.file`. **GAP**: the graph has no display-name fact.

**G-6. Rule broken: Proprietary data / Render.** Where: `graph.py:136-157` (`Source.text` → `_insert_calls`), `:303-313` (`_calls_on_line` regex `\b([A-Za-z_]\w*(?:\.\w+)?)\s*\(`); stripped again in TS by `call-expansion.ts:53-54,185-188` (`withoutCallMarkers`), `source-of-file.ts:68`. What it does now: Python adds `/* call:op */` to source lines it found by regex, and every TS consumer removes the marker again. So the `text` payload is not the file's text. What it should do: `text` should be the file's lines exactly. Calls belong on `invokes` edges (with a call-site-line edge fact), not marked in the text.

**G-7. Rule broken: Proprietary data.** Where: `explorer.py:245-291`; `graph.ts` `NodeSourceData`. What it does now: Source is flattened into the node answer (`file, text, start_line, end_line` at top level), so `node_id/name/type` sit next to source fields. `files` is a list of file names built from `places` without each place's lines (`explorer.py:281-286`). What it should do: `{...node, source: {file,start_line,end_line,text}, places: {format: {file,start_line,end_line}}}`, the shape of Node.

**G-8. Rule broken: Proprietary data / Access.** Where: `graph.py:763-770,788-797` (`source` → `source_members()`), `session_explorer.py:106-111` (`graph_members`). What it does now: every `graph.source` answer includes **every class, operation and property in the whole graph**, each with its full text. This "catalog" exists only so TS can regex calls (G-14). What it should do: send the selected node's `invokes` / `dependsOn` / `owns` edges and their target nodes. Drop `members`.

**G-9. Rule broken: Proprietary data.** Where: `explorer.py:255-259`, `graph.py:797`, `session_file.py:329`. What it does now: `owner` is the owning class's **name** as a string (`get_fact("owner")` or `reading.owner_of`), plus a magic `"_module"` (`call-expansion.ts:197-198`). TS joins members to classes by matching names (`call-expansion.ts:110,145,193`). What it should do: send the owner as the parent node's `node_id` (the `owns` edge).

**G-10. Rule broken: Access.** Where: `SourceView.tsx:234-238` (`languageFor` by `.py`/`.md` suffix, everything else `typescript`); `file_manager.py:304-368` (`LANGUAGES`, `RENDERED_FORMS` by suffix); `FileEntry.format` (`file_manager.py:245-247`, `Format.from_extension`). What it does now: the language and format of a file are worked out from its extension in three places. The graph has `Node.file_language` (`graph.py:435-444`), which reads it through the practices' formats, and never sends it. What it should do: send `file_language` with the node and the session file. **GAP**: no tool answers a file's format from the graph for a file with no node.

**G-11. Rule broken: Proprietary data.** Where: `explorer.py:216-242`. What it does now: `FilteredNode` holds `ancestors: list[str]` and `children: list[str]`, names only, so they cannot be followed back to nodes (names are not unique). What it should do: send ancestors and children as `node_id`s, or the edges, and add `source`/`facts`.

**G-12. Rule broken: Render (own TS types).** Where: `harness/graph/app/graph/graph-selection.ts:5-51`; `source/violation-prompt.ts:5-11`; `source/SourceView.tsx:18-22`; `explorer/source-pane.ts:61-67`. What it does now: `ViolationPlace {message, startLine, endLine, correctionComment}`, `ViolationFocus {rule, places, isCandidate}`, `GraphSelection`, `FixAsked`, and `SourceRule {name, status, messages}` reshape `GraphRuleData`/`ViolationData`. They rename `line`→`startLine` and `end_line`→`endLine`, and merge every message of a rule into one place joined with `\n` (`graph-selection.ts:46`). What it should do: render straight from `GraphRuleData` and `ViolationData`.

**G-13. Rule broken: Proprietary data (small).** Where: `filter/filter-selection.ts:3-20`. What it does now: `FilterSelection` uses `node_types` where FilterRequest uses `types`, and adds `overlays`, which is not a filter key. The request is typed `Record<string, unknown>` (generated `graph.ts`, `filter?: Record<string, unknown>`). What it should do: generate a `FilterRequest` TS type from `node_filter.py:19-33` and use its field names. **GAP**: FilterRequest is a TypedDict that is never exported to TS.

**G-14. Rule broken: Access.** Where: `harness/graph/app/source/call-expansion.ts:5-283`; used by `SourceView.tsx:141-154,228-232` and, in the Files app, by `file-source-view.tsx` through SourceView. What it does now: it finds calls and class mentions with its own regexes (`MEMBER_CALL`, `BARE_CALL`, `QUOTED`, `variableTypes` binding regexes, `isSimpleProperty`). It blanks comments and strings itself (`codeOf`), resolves a receiver to a class by name, including **case-insensitive name matching** (`:131`), and matches files by suffix (`sameFile`, `:215-219`). It hard-codes `CLASS_KINDS` (`:41-51`) and `SKIP_TYPES` (`:5-39`), and works out an owner's class by which lines it covers (`ownMember`, `:107-112`). What it should do: read the `invokes` edges (`clean_engineering/reading/call_links.py`) and `dependsOn` from the selected node, each with a call-site line fact, and the class types from `reading.class_types`. **GAP**: the call-site line on `invokes`/`observes` edges, and an export of `reading.class_types`/`member_types`.

**G-15. Rule broken: Access.** Where: `source/source-folding.ts:14-59` (`HEADING`, `FENCE` regexes, `headingRanges`). What it does now: markdown heading folds are worked out from the text. What it should do: fold on the Source ranges of the nodes read from that file, which the graph already has. Monaco's own code folding is editor behaviour and is acceptable.

**G-16. Rule broken: Access (small).** Where: `source-folding.ts:61-74` (`DECORATOR_LINE`, `linesToUnfold`). What it does now: it skips decorator lines by regex to find the body to unfold. What it should do: the node's Source should hold the declaration line (or a `body_start` fact).

**G-17. Rule broken: Render.** Where: `SourceView.tsx:143-146`. What it does now: the owner of the open node is found by searching `members` for the node's id. What it should do: read it from the node's own parent or `owns` edge.

**G-18. Rule broken: Proprietary data.** Where: `source/source-callouts.ts:8-18`. What it does now: `SourceCallout {id, kind: section|call|class|example|missing, line, title, link, path, startLine, endLine, text}` is a parallel schema into which Python's StepCallout, FileCallout, NodeSource and the regex calls (G-14) are all converted. It renames `file`→`path` and `start_line`→`startLine`, and maps the edge kinds `invokes`→`call` and `observes`→`example`. What it should do: render callouts from edges (`kind` = the edge kind) and the target node's Source.

**G-19. Rule broken: Render.** Where: `explorer-trees.ts:35-39,63-70`; `files-graph.ts:196-218`. What it does now: a node's rules are found by walking the received tree for the node id (`found`), since a node has no `rules` field of its own (G-3). What it should do: read the node's `rules` field.

**G-20. Rule broken: Proprietary data (display map).** Where: `labels/kind-mark.tsx:4-29,32-79`; also `files-graph-view.tsx:36-37`. What it does now: `KIND_LABELS` hard-codes a display name for each practice node type (`OoadClass`→`Class`, `FieldGroup`→`Properties`, …), and `KNOWN_MARKS` lists them again. A new node type has to be added here by hand. What it should do: take the display label from the practice's node type table (`practice_node_types.py`, `NODE_TYPE_TABLES`) and send it with the node type. **GAP**: node types carry no display label.

**G-21. Rule broken: Access (small).** Where: `labels/overlay-labels.ts:3-16`; `FilterView.tsx:76`; `overlays.ts:81`. What it does now: an overlay is identified by the last path segment of its folder (`overlayId`) and labelled by replacing `_` in it, then matched to the catalogue's names by string. What it should do: the inventory should send each overlay's id and label (`available_overlays` as records).

**G-22. Rule broken: Access / Edit (inside the graph).** Where: `graph.py:159-172` (`align_to_label`: picks the nearest line holding the step's quoted words), `:174-182` (`align_to_table_row`: the first markdown table row holding the name), `:195-213` (`align_to_example_export`: regex `function NAME` / `export const NAME` across files). What it does now: the graph's own Source is placed by text search for a name after parsing, so a node lands on the first line that happens to match. Any edit at "the location the graph gives" inherits that guess. What it should do: each reader should record the exact location it parsed (`Location`) and never relocate by name. **GAP**: some readers (story tests, examples, table rows) do not give exact lines.

**G-23. Rule broken: Access (inside the graph).** Where: `graph.py:257-293` (`_call_end`, `_section_end`, `_code_call_end`, `_decorated_end`), `file_lines.py:69-81` (a folder's code files joined under `// path` lines). What it does now: `end_line` is widened by counting brackets and indentation in raw text, and a folder's Source text is a made-up concatenation with `// path` header lines. What it should do: take end lines from the parser that made the node. A folder node should have no text; it should send its children.

**G-24. Rule broken: Proprietary data (small).** Where: `violation_correction.py:18-36`. What it does now: `CorrectedPlace {name, type, file, start_line, end_line, excerpt}` is another copy of node + Source, with `text` renamed to `excerpt`. It is used only for prompt text. What it should do: take a Node and a Violation.

**G-25. Rule broken: Access.** Where: `pattern_overlays.py:69-80` (`roles`). What it does now: it reads a pattern's layers by scanning the markdown Overview section for a `| Layer |` table. What it should do: declare the layers as data on the pattern (or as overlay nodes in the graph).

### Files app (space/session/files, harness/files_app)

**F-1. Rule broken: Access.** Where: `space/session/files/session_file.py:36-40` (`_FILE_LINK`, `_HEADER_LINK` regexes), `:335-373` (`callouts`, `_callout`, `_lines_linked`). What it does now: it regexes every line for markdown links and for `# Map:` / `# Model:` header comments, resolves each relative path itself (`posixpath.normpath`), reads the target file, and finds the anchored heading with `MarkdownText.anchored_lines`. Link → section is rebuilt outside the graph. What it should do: callouts should be the edges the graph holds from nodes in this file (`names`, `uses`, story → scenario, term → class; `term_links.py`), each to a target node with a Source. **GAP**: there is no doc → doc `links` edge for a link that names no node, and the `Map:`/`Model:` header link is not an edge.

**F-2. Rule broken: Proprietary data.** Where: `session_file.py:83-126`; TS `FileCalloutData`. What it does now: `{line, title, link, section: Range, missing}`: the raw link text, a section Range read from the file, and a `missing` sentence. No node id. What it should do: `{edge kind, from node_id, to node_id, line}`, with the target node's Source.

**F-3. Rule broken: Access.** Where: `space/session/files/file_steps.py:25-87` (`StoryTestCode`, `_Blanked`), used at `session_file.py:315,323`. What it does now: the steps come from the graph (good), but the line a step reaches its target on is found by blanking comments and strings and regex-searching `\bNAME\b` in the step's lines (`line_naming`, `:33-38`). That is a match by name. What it should do: read a call-site line fact on the `invokes`/`observes` edge. **GAP**: the same call-site fact as G-14.

**F-4. Rule broken: Proprietary data.** Where: `file_steps.py:90-144`; TS `FileStepData`, `StepCalloutData`. What it does now: `FileStep {line, callouts}` and `StepCallout {kind: 'call'|'example', line, title, target}`. These rename the edge kinds (`invokes`→`call`, `observes`→`example`), give `title` as `"{owner}.{name}"`, and leave out the step's own `node_id`. What it should do: send the step node and its edges (`kind` = edge kind, `child` = target node).

**F-5. Rule broken: Proprietary data.** Where: `space/session/files/file_range.py:18-67`; TS `RangeData`. What it does now: `Range {path, start_line, end_line, content, anchor}` is a Source under other names (`path` for `file`, `content` for `text`), plus a derived `anchor` string (`"path:Lstart-Lend"`). It is used for folds, comments, changes, violations, node ranges and callout sections alike. What it should do: use the graph's Source field names (`file, start_line, end_line, text`). Nodes should carry their Source, and comment anchors can stay as comment identity.

**F-6. Rule broken: Proprietary data / Render.** Where: `session_file.py:43-66,284-302`. What it does now: `Fold {range, kind: 'class'|'block', name}` drops `node_id` and `type` and maps the node type to `class`/`block` through `class_types`/`member_types`. It reads `SavedNode` records rather than live nodes (`_nodes`, `:395-397`). What it should do: send the file's nodes (`node_id, type, source`) and let the view fold on them.

**F-7. Rule broken: Render (unused payload).** Where: `harness/files_app/app/files/source-of-file.ts:30` (only normalises `folds`); `files/code-outline.ts:1-50`; `file-source-view.tsx:37-47,114`. What it does now: Python sends `folds` from the graph, the page ignores them, and it **parses classes and members itself** with regexes (`PYTHON_CLASS`, `PYTHON_MEMBER`, `SCRIPT_CLASS`, `SCRIPT_NOT_MEMBER`) plus indentation, to fold members when a file opens. What it should do: fold on `file.folds` (or the file's nodes, F-6). Delete `code-outline.ts`.

**F-8. Rule broken: Proprietary data.** Where: `session_file.py:155-179`, `:375-393`; TS `FileViolationData`. What it does now: `FileViolation {violation, range, correction_comment}` repeats the violation's lines as a Range and re-reads the text. It is built from three sources and de-duplicated by `(rule, line, end_line, message)` (`:411-422`): the file read alone (`_alone`), the last validate's `graph.json`, and the whole graph (`_whole`). It matches files by resolving paths (`_is_this_file`, `:454-461`). What it should do: give the file's nodes with their `rules` (G-3), from the session graph. A saved graph is fine as a source, but it should be one graph, not three merged by a hand-made key.

**F-9. Rule broken: Access.** Where: `session_file.py:249-259` → `FileText.language` / `rendered_form` (`file_manager.py:304-368`). What it does now: language comes from a suffix map. What it should do: use `Node.file_language` (G-10).

**F-10. Rule broken: Render.** Where: `session_file.py:331-333`. What it does now: whether a step is in this file is decided by resolving `source.root/source.file` and comparing absolute paths. What it should do: the graph should answer which nodes a file holds. **GAP**: there is no `nodes_in(file)` query or File node with `contains` edges for a code file.

**F-11. Rule broken: Access.** Where: `space/session/files/node_spans.py:28-42` (`_heading_above`). What it does now: it opens the markdown file and searches the headings for one whose title after `:` equals the node's **name**, to widen the span up to it. What it should do: the reader should place the node's Source on its own heading. **GAP**: a story's or sub-epic's heading in a scenarios file is not on the node's Source.

**F-12. Rule broken: Render / Proprietary data.** Where: `node_spans.py:28-149`, `session_explorer.py:94-104` (`graph_node_ranges`). What it does now: it rebuilds the lines a node covers by calling `explorer_branch` again and walking it, joins spans per file, recognises group nodes by `type == name` (`:132,149`), and answers `Range[]` with content re-read from disk. What it should do: send the node's Source and `places`, and its children's Sources. A view that wants a union can work it out from those.

**F-13. Rule broken: Access.** Where: `file_view_filter.py:74-81` (`_is_of_a_practice`). What it does now: whether a file belongs to a practice is decided by each fidelity's declared output glob (`session_output.written.holds(file)`). What it should do: answer from the nodes the graph read from that file. **GAP**: as F-10.

**F-14. Rule broken: Access.** Where: `space/kanban/ticket_choices.py:56-68` (`root_files` → `belonging_to([... if each.holds(file)])`), `:44-50` (`fidelity_files`), `space/session/practices/file_listing.py:16-80`, `space/session/files/file_manager.py:190-300`. What it does now: the Files app's file list gets `fidelities` from fidelity globs and `format` from the extension. No node is involved. What it should do: list a file's fidelities from the nodes read from it (`node.fidelity` / `fidelity_read_at`), and its format from `file_language`. Globs should only find files to read. **GAP**: as F-10.

**F-15. Rule broken: Proprietary data.** Where: `file_manager.py:190-300`; TS `FileEntryData`. What it does now: `{path, exists, is_changed, link, published_kind, published_name, format, fidelities, is_listed, is_session_work, hidden_by_formats}` is a listing schema that only this view understands. That is acceptable for plumbing (a file list is not a node list), but `fidelities` and `format` copy graph facts (F-14).

**F-16. Rule broken: Access / Proprietary data.** Where: `space/kanban/ticket.py:749-751,961-966`, `space/kanban/report.py:198-226`; consumer `files-page-view.tsx:238-262`, `files-page.ts:269-272`; TS `ReportData`, `ReportRuleData`. What it does now: the file menu's **Display violations** reads the fidelities' **validation report files** (`Report.from_reports`), not the saved or session graph. It groups by `fidelity → rule → violations` (`ReportRuleData {fidelity:{slug}, rule:{slug,body}, count, candidate_count, violations, violation_prompts, fix_prompt}`) where the graph groups node → rules → violations. What it should do: filter the session graph with `Filter({paths:[path], violations:true})` and render node → rule → violations. **GAP**: judged findings that exist only in report markdown must become node violations in the saved graph.

**F-17. Rule broken: Render (made-up node).** Where: `harness/files_app/app/files/source-of-file.ts:9-10,39-45`. What it does now: `sourceOf` builds a fake `NodeSourceData` with `node_id = file path`, `type 'File'`, `name = basename` and `end_line = line count`. No graph node has these. What it should do: use the file's graph node (module/file node) when there is one. Otherwise pass plain text to the editor, not a fake node.

**F-18. Rule broken: Render.** Where: `source-of-file.ts:77-89`. What it does now: `rulesOf` regroups `FileViolation`s by rule name and sets `status: 'violating'` for every one, so candidates lose their status. `violationFocusOf` reshapes them into `ViolationFocus` (`range.start_line`→`startLine`). What it should do: render the GraphRuleData's own `status` and violations.

**F-19. Rule broken: Proprietary data.** Where: `source-of-file.ts:47-69` (`linkCallout`, `stepCallout`). What it does now: Python's callouts are converted into `SourceCallout` with made-up ids (`` `${path}:missing:${link}` ``, `` `${path}:${startLine}` ``), and `withoutCallMarkers` is applied to target text (G-6). What it should do: use the node ids of the edge targets (see F-2 and F-4).

**F-20. Rule broken: Access.** Where: `files/rendered-callouts.ts:16-30` (`isMarkdown` by suffix, `fileLinked` resolves `../` itself), `:66-83` (`follow`/`open`: matches a pressed `href` against callouts by link **text**, else makes up a `section` callout). What it does now: links in the rendered markdown are resolved and matched by their href string in the browser. What it should do: give each rendered link the target node id from the graph's edge (F-1) and open by that id.

**F-21. Rule broken: Access.** Where: `files/markdown-page.ts:132-149` (`anchorOf`, `headingAnchored`). What it does now: it finds the heading a link names by recomputing a GitHub slug from the drawn heading's words. This copy does **not** strip links first, unlike `harness/markdown/markdown.py:113-119` and `drawio-link.ts:12-18`, so it can disagree with Python. What it should do: scroll to the target node's Source line. Drop the anchor rule in TS.

**F-22. Rule broken: Render.** Where: `files/files-graph.ts:43-51`. What it does now: `sectionRange` makes a `RangeData` out of a `SourceCallout`, and `violationRange` makes one out of `ViolationData` (`location`→`path`, `line`→`start_line`, empty `content`, empty `anchor`). What it should do: use one Source shape (G-4, F-5).

**F-23. Rule broken: Render.** Where: `files/files-page.ts:269-272`. What it does now: `openViolation` builds a `RangeData` from a violation in the same way, by hand. What it should do: the same as F-22.

**F-24. Rule broken: Render.** Where: `files/files-graph.ts:47-49`; `files-graph-view.tsx:22-57`. What it does now: entries and rules groups are told apart by duck typing (`'children_left_out' in child`, `type === 'rules'`). What it should do: use typed node fields (G-3).

**F-25. Rule broken: Proprietary data (small).** Where: `files/files-state.ts:10-47`. What it does now: `SelectedNode {nodeId, lines: RangeData}` and `LinkedFileState {path, anchor, lines: {start,end}[], file}` are more private shapes for a node's place (`{start,end}` alongside `RangeData` alongside Source). What it should do: use a node id plus the Source.

**F-26. Rule broken: Render.** Where: `files/source-of-file.ts:71-75` (`isStoryTest` = `file.steps.length > 0`), `file-source-view.tsx:165`. What it does now: whether the file is a story test is guessed from whether it has step callouts. What it should do: read the file node's type (for example `StoryTest`/`DomainSpec`) from the graph.

**F-27. Rule broken: Access (inherited).** Where: `file-source-view.tsx:152-167` → `SourceView` → `CallCatalog` with `graph.members`. What it does now: in the Files app, every non-story-test file runs the G-14 regex call search over the whole graph's members (`files-graph.ts:127-136`). What it should do: the same as G-14.

**F-28. Rule broken: Proprietary data (duplication in generated code).** Where: `.claude/language-adapters/typescript/space/session/session.ts` redeclares `ExplorerEntryData`, `FilterChoicesData`, `NodeSourceData`, `GraphRuleData`, `ViolationData`, `SourceLineData`, `GraphRulesCollectionData`, already declared in `harness/graph/graph.ts`. Files app TS imports from both modules (`files-graph.ts:4-5`). What it does now: the shapes are the same today, but two declarations can drift apart. What it should do: have the generator import the graph's types and not copy them.

### Viewers and formats (drawio, whiteboard, markdown, design canvas)

**V-1. Rule broken: Access / Proprietary data.** Where: `harness/files_app/app/drawio-link.ts:9-34,48-51,66-70`; route `files-server.ts:121-128`. What it does now: a draw.io cell's link (`../story_tests/x.md` or `story-map.md#e-register`) is resolved against the diagram's folder, the target markdown is **read from disk in Node**, its headings are regexed (`/^#+ (.+)$/`), a GitHub slug with `-1`/`-2` numbering is computed (a second TS copy of `heading_anchor`), and the line is found. What it should do: diagram cells should carry the node id. The Files app opens the node's Source from the graph.

**V-2. Rule broken: Proprietary data.** Where: `tools/drawio_viewer/drawio_viewer.py:58-60,85-118`. What it does now: it regexes the drawio XML for `link="..."` attributes and rewrites them to Files-server URLs (writing them back on save). Cell links are file paths with heading anchors, which is a link format only this pair understands, not node identity. What it should do: link cells by `node_id`. The viewer passes the id through unchanged. (The rewrite plumbing itself is fine.)

**V-3. Rule broken: Access (other side).** Where: the producers of the drawio and whiteboard links, outside this area (`stories/model/markdown/links.py`, `clean_engineering/model/diagram/class_links.py`), which V-1 depends on. Listed here because V-1 and V-2 inherit their path#anchor format. Fix both together.

**V-4. Rule broken: Proprietary data (identity).** Where: `harness/whiteboard/whiteboard.py:47-85` (`ElementId.of`: `role.parts.sha1("/".join(names))[:length]`). What it does now: a board element's id is a hash of the node's **names** from the root. Renaming a node gives a new element, and two nodes with the same name path collide. A board element cannot be mapped back to a graph node except by name. What it should do: key elements by `node_id` (hashed if the store limits the length, `ID_PATTERN` at `:21`).

**V-5. Rule broken: Access (duplicated rule).** Where: `harness/markdown/markdown.py:113-119` (`heading_anchor`), copied in `markdown-page.ts:135` and `drawio-link.ts:12-18`. What it does now: there are three versions of the anchor rule, and the TS copies differ (F-21). What it should do: delete both TS copies once F-21 and V-1 navigate by node. Until then, take the anchor from Python.

## Gaps in the graph these fixes need

| Missing | Needed by |
|---|---|
| A Node data type exported to apps: `source`, `facts`, `practice`, `file_language`, `places`, `rules` | G-1, G-7, G-10, G-19, F-6, F-17 |
| Edges sent as edges (`EdgeRecord` with `facts`) in tree and branch answers | G-2, G-8, G-14, F-1, F-2, F-4, F-18 |
| A call-site line fact on `invokes` / `observes` edges | G-14, F-3, F-27 |
| Exact reader locations (no `align_*` relocation) | G-22, G-23, F-11 |
| A doc → doc `links` edge, and the `Map:` / `Model:` header link as an edge | F-1, F-20 |
| A File node per code or markdown file with `contains` edges, plus a `nodes_in(file)` query | F-10, F-13, F-14, F-26 |
| A display label per node type (practice node type tables) | G-20 |
| Overlay id and label records in the inventory | G-21 |
| Pattern layers as data | G-25 |
| Judged findings from report files as node violations in the saved graph | F-16 |
| A `FilterRequest` TS type | G-13 |
| Node ids on diagram and whiteboard links and elements | V-1, V-2, V-4 |

## Checked and consistent

- `graph.filter_choices` / `FilterChoices` (`node_filter.py:36-122`): straight from the graph's edge index and rule runs. The Graph app and the Files app both ask Python, and neither filters in TS (`explorer-filter.ts`, `files-graph.ts:138-173`).
- `Filter` itself: one Python filter used by `explorer_trees`, `explorer_branch`, `return_nodes`, `fix_prompt`, `session.graph_trees` / `graph_branch` / `graph_fix_prompt`, and `FileViewFilter`.
- `graph.inventory` / `set_overlays` / `PracticeInventory` (`explorer.py:164-201`): counts, node types, edge kinds and rule labels come from the graph.
- `graph.correction_prompt`, `graph.fix_prompt`, `session.graph_fix_prompt`, and `FileViolation.correction_comment`: prompt text is built in Python from the graph's rules. The pages only send it (`files-graph.ts:277-295`).
- The saved graph (`saved_graph.py`) is one shape used by the loader, validate, the board and `SessionFile._last_validate`, and it ports nodes, edges and violations. Only the field renames in G-4 and F-5 and the per-practice grouping of violations deviate.
- `session.graph_trees` / `graph_branch` / `graph_filter_choices` (`session_explorer.py`): pass-throughs that read the listed files into the session graph first.
- The steps of story tests in `SessionFile.steps` come from `reading.steps()` and `edges.from_parent("invokes"/"observes")` (`session_file.py:304-329`). Only the call-site line (F-3) and the shape (F-4) deviate.
- `SessionFile.changes` (difflib against the sent comment text), comments, `FileText` read and write: plumbing with no node in it.
- `filter-choices.json` and `filter_choices_record.py`: test fixtures recorded through a real `Graph.filter_choices`. Consistent.
- Graph app plumbing: `graph-api.ts`, `GraphClient.ts`, `graph-page.ts`, `page-folder.ts`, `graph-load.ts`, `load-status.ts`, `query-progress.ts`, `graph-failures.ts`, `server.ts`, `start.ts`, `choose_folder.py`, `graph_app.py`, `serve-port.ts`.
- Files app plumbing: `files-server.ts`, `serve.ts`, `page-files.ts`, `drawio-viewer.ts`, `file-explorer.ts`, `files-api.ts`, `files-link.ts`, `files-paths.ts`, `files-theme.ts`, `files-fold-keys.ts`, `files-notices.ts`, `failure-*`, `comment-box-view.tsx`, `editor-comments.ts`, `file-comments-actions.ts`, `chat-context.ts`, `file-menu.ts`, `format-alignment*`, `guidance-selector.ts`, `page-frames.ts`, `file-bar.ts` (a folder tree built from listed paths, with no node in it).
- `markdown-page.ts` `markdownPage` and `file-rendering.ts`: format conversion of a file for display (markdown, HTML, SVG and JSON to HTML). Acceptable. Its anchor lookup is F-21.
- `harness/markdown/markdown.py`, `front_matter.py`, `format.py`: the shared parser the readers build the graph with (format conversion).
- `harness/drawio/drawio.py`: a generic draw.io XML codec, with `CellStyle` regex on draw.io's own style strings. Format conversion.
- `harness/whiteboard/whiteboard.py`, apart from V-4: board element records, layout keeping, and the store batches. A format codec.
- `harness/design_canvas/canvas.py`, `versions.py`: `canvas.json` and `versions.json` are Claude Design's own project and publication records (layout and links), not model data. Plumbing.
- `tools/drawio_viewer/drawio_viewer.py`, apart from V-2: serving and saving the diagram file.
- The generated TS adapters (`graph.ts`, `session.ts`) port the Python answer classes field by field. The deviations are in those Python answer shapes, not in the generator, apart from F-28.

## Counts by rule

| Rule | IDs | Count |
|---|---|---|
| Access | G-10, G-14, G-15, G-16, G-21, G-22, G-23, G-25, F-1, F-3, F-9, F-11, F-13, F-14, F-16, F-20, F-21, F-27, V-1, V-3, V-5 | 21 |
| Render | G-5, G-12, G-17, G-19, F-7, F-10, F-12, F-17, F-18, F-22, F-23, F-24, F-26 | 13 |
| Edit (inherited by every edit at a node's Source) | G-22 | 1 |
| Proprietary data | G-1, G-2, G-3, G-4, G-6, G-7, G-8, G-9, G-11, G-13, G-18, G-20, G-24, F-2, F-4, F-5, F-6, F-8, F-15, F-19, F-25, F-28, V-2, V-4 | 24 |

58 deviations in all (G-1…25, F-1…28, V-1…5). Several break two rules (for example G-6, G-8, G-12, F-6, F-16); each is counted once, under its main rule.

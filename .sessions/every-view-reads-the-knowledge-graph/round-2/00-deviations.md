# Round 2 — every deviation from "one model, read through the graph"

Ticket every-view-reads-the-knowledge-graph, 2026-12-02. Round 1 (`../view-inventory.md`) only asked which views read the graph. Round 2 checks every representation, transform and UI against four rules and lists each break with `path:line`. Read from the code; nothing was run or changed. The story explorer (`ux/model/claude_design/project_story_canvas.py`, `ux/model/claude_design/class_cards.py`, `ux/story-demo/*`) is left out: the person is fixing it.

## The rules

1. **Access**: read through the knowledge graph or the practice object model that wraps it. No re-parsing files, regexing markdown or code, globbing folders, or matching by name.
2. **Render**: every output (markdown, drawio, miro, whiteboard, JSON, TypeScript UI, file viewer, graph app) is rendered from the model's objects, in the model's shape.
3. **Edit**: files are found through the graph and edited at the node's `Source`, through the model.
4. **Proprietary data**: another serialization is fine only as a straight port of the model, with the same entities, field names, nesting and relationships.

## Count by area

| File | Area | Deviations | Access | Render | Edit | Proprietary data |
|---|---|---|---|---|---|---|
| [01-stories.md](01-stories.md) | Stories practice, every format, Story UI | 28 (S-) | 13 | 5 | 3 | 7 |
| [02-clean-engineering-ddd.md](02-clean-engineering-ddd.md) | Clean Engineering, DDD, source code | 38 (C-, D-) | 22 | 10 | 2 | 13 |
| [03-ux-bdd-tdd-sketch.md](03-ux-bdd-tdd-sketch.md) | UX (outside the story explorer), BDD, Agent BDD, TDD, sketch document | 43 (U-, B-, T-, K-) | ~33 | 6 | 5 | ~19 |
| [04-graph-files-apps.md](04-graph-files-apps.md) | Graph app, Files app, session files, drawio/whiteboard/markdown viewers | 58 (G-, F-, V-) | 21 | 13 | 1 | 24 |
| [05-board-session-chat.md](05-board-session-chat.md) | Kanban board, session, repo, chat bar, prompt queue | 52 (K-, N-, H-) | 29 (+2 workflow) | 10 | 1 | 12 |
| [06-actions-catalog-patterns.md](06-actions-catalog-patterns.md) | Actions, format alignment, catalog, e2e review, patterns | 61 (A-, L-, P-; 3 withdrawn) | 34 | 4 | 9 | 14 |
| **Total** | | **280** | | | | |

Some items break two rules, so the rule columns add up to more than the deviation totals. Each file also has its own gaps table and a "Checked and consistent" list.

## Root causes behind most of the list

1. **Formats are parsed a second time, apart from the graph.** `PracticeFormats.read` / `parse` (`harness/guidance/practice_formats.py:428-523`) and `_code_of`'s `**/*{ext}` glob build each practice's model from file text, with no node ids and no `Source`. Every render, every Clean Engineering and DDD format, Stories' `StoriesFormats.read`, the drawio toolset (`drawio.py:29-64`) and the Story UI (`StoryMap.load` / `open_in_session`, `story_map.py:1427-1451`) go through it. Code edits then go through a third parser, `reshaped_code.py`'s regex `CodeOutline`. (A-, C-1, C-14, S-4, S-13)
2. **The graph holds less than the model, so views go back to the files.** Missing from the graph: increments, a StoryMap node, node descriptions, notes and front matter, epic estimate, example cell values, story/scenario `invokes`, a ticket → story link, CE class intent, invariants, collaborators and member detail, DDD context-mapping fields, UX screen `image`, the BDD `specifies` edge, a call-site line on `invokes`/`observes`, a doc → doc `links` edge, judged findings as node violations, and a File node per file. (S gaps, C-5, D-5..9, U-05, G gaps, K gaps)
3. **File → practice and fidelity by glob, not by node.** `DeclaredOutputs.includes`, `WrittenFiles.files`, `ticket_choices.py:44-62`, `changed_artifact.py:505-516`, and DDD's `claims` text scan decide which files belong to a fidelity for render, validate, generate, alignment, the board and the chat bar. (A-, K-, H-, D-15)
4. **Associations matched by name or regex.** Examples: story ↔ file (`StoryMapLinks`), class ↔ heading (`class_links.py:42-77`, first word of a heading), story ↔ test by name, ticket → stories by a `Story:` heading regex (`idea_file.py:9`), call sites by `CallCatalog` regexes, describes ↔ class by name prefix (B-03), unit ↔ heavy examples by sentence text (T-01), e2e steps keyed by `Story › Scenario › n text`, and LERN overlays by folder and `describe` titles. Whiteboard element ids are hashed from names, so a rename shows up as a new element.
5. **The graph's own locations are guesses.** `align_to_label`, `align_to_table_row` and `align_to_example_export` (G-22), CE `card_lines.py` (C-4) and the UX reading (U-01) place a node's `Source` by searching the text. So "edit at the node's Source" inherits the guess.
6. **Each view has a payload of its own.** Each of these is a shape of its own, not a port of the model:
   - `story-graph.json`: camelCase keys, `subEpics`, increments as name lists, no ids or edges (S-12).
   - `schema.yaml`: matches neither the model nor the graph (S-1).
   - Story UI TypeScript: `row` → `fields`, `delivered` → `stories`, `kind` → `story_type`; sub-epics flattened (S-2, S-3, S-7).
   - `ux.json`: `story_names` against the model's `story_keys` and the schema's `shows` (U-07).
   - drawio render state: `tabOf`, `fieldKinds`, `served.by` (U-08).
   - Story canvas JSON: single-letter keys (U-15).
   - CE JSON: camelCase, parameters flattened, not read back (C-8..11).
   - Graph and Files app payloads: `location`/`line` against `file`/`start_line`; `invokes` → `call`; edges sent as made-up holder nodes; `/* call:x */` markers injected into source text (G-, F-).
   - Chat bar: hand-written `FormatChoiceJson`, `is_selected` → `is_chosen` (H-).
   - Validation reports: markdown re-parsed by regex, a separate `violation-history.jsonl` schema, `graph-rule` lines in the session log read back as state (K-).
   - Partition indexes: YAML inside HTML comments.
7. **No shared identity across formats.** *(Corrected by the person, 2026-12-02.)* Each format being its own source is by design: formats are worked on at different times, then one is rendered onto another, and that must stay. What is missing is knowing that two instances in two formats are the same source. Today it is guessed:
   - the drawing's hidden copy of the markdown (`document_kept_in`) and `KeptDocument` merge back by line text and cell words;
   - Format Alignment compares nodes as `(type, name)` strings (P-8) after rendering one format into another (A-21);
   - whiteboard element ids are hashed from names; render merges onto an existing file match by name (U-01, U-13, U-14, B-05);
   - validate drops mirrored findings by declared path (A-10) instead of knowing they are one node.

   So a rename looks like a delete plus an add. Every format should carry each node's identity, and the graph should know which nodes across formats are one. Withdrawn as deviations: E-8, P-9 and P-16 (separate formats, `leaves_out`, Format Alignment itself). `generate_fixes_from_validate` (E-9) stays, reframed: fix the format being worked on, then render it onto the others by identity.
8. **Parallel models of the same thing.**
   - A domain class is two nodes: the CE class plus a DDD building block holding copied facts (D-10).
   - The graph's type names differ from the model's classes (D-18).
   - Two `module-context.md` parsers disagree (C-6, C-7).
   - Three TypeScript copies and one Python copy of the heading-anchor rule; the `markdown-page.ts` copy doesn't strip links, so it can disagree with Python.
   - `session.ts` redeclares the graph's types instead of importing them (F-28).
   - The catalog keeps its own copy of `STAGES` and its own regex markdown converter.

## Live bugs found on the way

- **U-05:** a screen's `image` is not a graph fact. On a saved or worker graph it is empty, so `screen-is-a-prototype` passes when it should fail.
- **U-21:** `every-scenario-has-a-state` reads `getattr(story, "scenarios")` on a graph node, which is empty on a restored graph.
- **S-9:** the Story UI's keyword selector never saves, because the model has no tool for it.
- **S-11:** every Story UI save re-renders the whole file and is refused unless the file reads back exactly as the format writes it.
- **G-:** `rulesOf` marks every rule as violating, so candidate rules lose their status.

## What checked out

- Validate's graph core (`CheckedGraph`), the shared `Filter`, the saved-graph shape, and rendering from a saved graph.
- The board's generated TypeScript types: the board's deviations sit in the Python payloads behind them.
- The prompt queue, prompt log, error display, chat and repo code.
- Most practice rules, which read graph facts: CE, DDD, BDD, LERN-BDD, TDD and the UX screen rules.
- The markdown, drawio, whiteboard and design-canvas codecs.

Each file's "Checked and consistent" list has the full detail.

## Suggested order to fix (for the person to decide)

1. **Close the graph gaps** (root cause 2) and make node `Source` exact (root cause 5). Every other fix depends on these.
2. **One model, one read.** Render and the Story UI take their model from the graph's practice readings instead of `PracticeFormats.read` (root cause 1). Retire the second and third parsers.
3. **Straight-port payloads.** Export one Node/Edge/Source type to TypeScript and make every payload a port of it (root cause 6): the Story UI, the Graph app, the Files app, `story-graph.json`, `ux.json`, CE JSON and the chat bar.
4. **File → fidelity from nodes' source files** (root cause 3), and judged findings as node violations in the saved graph.
5. **One identity across formats** (root cause 7; how it's enforced: [07-cross-format-identity.md](07-cross-format-identity.md)): every format carries each node's identity, the graph knows which nodes across formats are the same, and rendering one format onto another, Format Alignment and `KeptDocument` match by that identity, not by name or text. Merge the parallel models (root cause 8).
6. **One `Filter` behind every view,** answered from the cached graph (the round-1 refactor 7).

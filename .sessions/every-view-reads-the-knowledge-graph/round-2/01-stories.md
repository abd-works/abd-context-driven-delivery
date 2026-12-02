# Stories practice — deviations

Round 2, read from the code on branch every-view-reads-the-knowledge-graph. Nothing was run. Paths are from
`cdd_guidance/practices/stories/` unless written in full. "The graph" means what `StoriesReading.read_working_copy`
(`model/graph_reading.py:150-170`) writes through `StoryMap.record` → `StoryRecording.write`
(`model/story_recording.py:221-225`) and the link passes after it (`StoryLinks`, `TermLinks`, `RealizationLinks`,
`ExampleObservations`, `ModelledAreas`), read back through `StoryTree` (`model/story_tree.py`). The format adapters that
`StoriesReading` itself parses with (markdown, json, drawio, code) are the graph's reader; parsing inside them is not
counted as a deviation when the graph read calls it, only when a view calls it instead of the graph.

## Representations covered

| Representation / view | Where | Verdict |
|---|---|---|
| Domain model (`StoryMap`, `Epic`, `Story`, `Scenario`, `Step`, `Background`, `Example`, `Increment`) | `model/story_map.py` | Source shape; several fields never reach the graph (gaps G-1..G-7) |
| Schema | `model/schema.yaml` | Diverges from model and graph (S-1) |
| Graph reading / recording | `model/graph_reading.py`, `story_recording.py`, `story_tree.py`, `story_node_types.py` | Reader; drops increments, descriptions, estimates, example values (gaps) |
| TS data classes (generated) | `.claude/language-adapters/typescript/practices/stories/model/*.ts`, from `@data_field` in `story_map.py` | Port with renamed keys and missing fields (S-2, S-3) |
| Story UI (story map editor) | `app/story-map/*.ts(x)`, `app/main.tsx` | Reads files not graph; reshapes epics; one dead edit (S-4..S-10) |
| Story UI edit path | `story_map.py:1427-1451`, `opened_story_map.py` | Re-parses file, rewrites whole file (S-4, S-11) |
| JSON (`story-graph.json`) | `model/json/nodes.py` | Proprietary schema (S-12) |
| Markdown story map / scenarios / thin slice | `model/markdown/*.py` | Reader is fine; links and term links derived by search (S-15, S-16, S-17) |
| drawio | `model/drawio/nodes.py` | Links by glob/name; thin slice by name (S-15, S-18) |
| whiteboard | `model/whiteboard/nodes.py` | Links by glob/name; ids from names; thin slice by name (S-15, S-19) |
| miro | `model/miro/nodes.py` | Thin slice by name; first actor only (S-20) |
| Shared diagram layout | `model/diagram_story_map.py` | Thin slice columns by name (S-21) |
| sketch | `model/sketch/sketch_story_map.py` | Invents nodes, drops increment stories (S-22) |
| Python / TypeScript / JavaScript story tests | `model/python`, `model/typescript`, `model/javascript`, `code_story_map.py`, `script_story_map.py`, `brace_story*.py` | Readers; epic names invented from folder slugs (S-23) |
| Render entry (`StoriesFormats`) | `stories_formats.py` | Reads files by glob, not the graph (S-13) |
| Project story files | `model/project_story_files.py` | Story → tests, map → tests by name (S-6, S-14) |
| Rules | `rules/story_map.py`, `rules/scenarios.py`, `rules/acceptance_tests.py` | Read graph facts; one name-key match (S-24) |
| LERN overlay schema + reading | `patterns/lern_domain_driven/practices/stories/model/schema.yaml`, `patterns/lern_domain_driven/graph_overlay.py` | Schema edges never recorded; owner by name fallback (S-25, S-26) |
| LERN claude_design canvas fixtures | `patterns/lern_domain_driven/practices/stories/model/claude_design/*` | Globs files; own story::scenario index (S-27, S-28) |
| Templates, seeds, catalog examples | `templates/*`, `model/typescript/seeds/story-test.ts`, `catalog-examples/*` | Consistent (see end) |

## Deviations

### S-1 — Proprietary data (schema ≠ model ≠ graph)
- **Where:** `model/schema.yaml:1-203` against `model/story_map.py` and `model/story_node_types.py:23-29`.
- **What it does now:**
  - `storyNode` declares `text`, `order`, `id: dotPath`; the model and graph use `name`, `sequential_order` (TS
    `node` = `{file}#{path}` address, `story_map.py:252-255`), and the graph id is `stories:Story:{file}:{name}`
    (`story_map.py:1157`), not the dot path.
  - `story.background?: background` (single); the model holds a list (`Story._backgrounds`, `story_map.py:1036`) and so
    does `Scenario` (`story_map.py:857`), which the schema does not give a background at all.
  - `background.given: given` (one); `_link_background_givens` records one `given` edge per Given step
    (`graph_reading.py:186-192`).
  - `given.examples?` — no Step holds examples in the model.
  - `example.text: string` — the model's Example has `value` / `row` / `cells()` (`story_map.py:348-402`), no text.
  - `scenario.specifiedBy?: [observation]` — no `observation` type exists; `specifiedBy` is decided by
    name equality on a Story (`story_node_types.py:43-44`).
  - `story.invokes` and `scenario.invokes` ("union of invokes on the steps") are never recorded: only steps get
    `invokes` (`graph_reading.py:449-451`, `realization_links.py:60`).
  - Missing from the schema though the model has them and the graph's `child_lists` names them: `StoryMap`,
    `Increment`, `increments`, `stories` (`story_node_types.py:24`); `Story.actors`, `story_type`, `domain_terms`,
    `front_matter`, `notes`, `description`; `Epic.estimate`; `Scenario.is_outline`; `Step.keyword/phase/actor/...`.
- **What it should do:** make `schema.yaml` the model's shape: `name`, `order` → `sequential_order` (or rename the
  model field), `background: [background]` on story and scenario, `Increment` and `StoryMap` node types with
  `increments` / `stories` edges, the story facts (`actors`, `story_type`), `estimate`, `is_outline`; drop
  `given.examples`, `example.text`, `observation`; either record `invokes` on scenario/story or remove it.

### S-2 — Proprietary data (TS data keys renamed from the model)
- **Where:** `@data_field` keys in `model/story_map.py:252` (`address`→`node`), `:258` (`shown_name`→`name`), `:263`
  (`written_description`→`description`), `:396` (`row`→`fields`), `:537` (`delivered`→`stories`), `:613`
  (`written_text`→`text`), `:894` (`example_rows`→`examples`), `:1082` (`kind`→`story_type`); the generated types
  `.claude/language-adapters/typescript/practices/stories/model/{epic,example,increment,scenario,step,story,story-map}.ts`.
- **What it does now:**
  - `IncrementData.stories: string[]` is a list of addresses (`{file}#{path}`), while `Increment.stories` in the model is
    a list of `Story` objects and JSON writes it as story *names* (`json/nodes.py:142`) — three shapes for one relation.
  - `ExampleData.fields` holds `{example: name, ...cells}`, a column `example` the model's value does not have
    (`story_map.py:398-401`); JSON calls the same thing `exampleName` (`json/nodes.py:71`).
  - `StoryData.story_type` (snake) vs JSON `storyType` (camel) vs graph fact `story_type`.
  - `EpicData.epics` holds sub-epics, but the graph records them as type `SubEpic` (`graph_reading.py:76-83`,
    `Epic.recorded_type`, `story_map.py:1258`) and JSON as `subEpics`.
- **What it should do:** send the model's own attribute names (`stories` as story references by `@identity`,
  `data_field(reference=True)`, not address strings; `value`/`cells` without an invented `example` column; one spelling
  of `story_type`) and have every serialization use the same keys.

### S-3 — Render (Story UI shows a subset; model fields the UI never gets)
- **Where:** generated `StoryData`, `ScenarioData`, `StepData`, `EpicData`, `IncrementData` (fields listed above);
  `story_map.py` fields without `@data_field`.
- **What it does now:** the Story UI cannot show or edit: `Story.backgrounds` (and their steps/examples),
  `Story.actors`, `domain_terms`, `notes`, `front_matter`; `Epic.estimate`; `Scenario.is_outline`; `Step.step_type`
  /`phase`, `actor`, `linked_terms`, `call_graph` (realization); `Increment.outcome`, `slicing_notes`,
  `decision_prompt`; story-map-level `examples`; and every graph edge (`shownOn`, `names`, `invokes`, `observes`,
  `demonstrates`, `runBy`, violations).
- **What it should do:** send the model's full shape (add `@data_field` on backgrounds, actors, estimate, is_outline,
  phase, increment fields) and the node's graph edges, read from the session graph node of the same address.

### S-4 — Access (Story UI reads the file, not the graph)
- **Where:** `model/story_map.py:1427-1438` (`StoryMap.load`), `:1440-1451` (`open_in_session`),
  `model/project_story_files.py:188-195` (`opened`), `:102-122` (`story_map_of`).
- **What it does now:** `session.graph.practices.of(...)` is used only to get the practice object; the map is then
  re-parsed from the file with `story_files(root).opened(path)` → `MarkdownStoryMap.opened_from` or the code readers,
  and for a story test, merged onto a map found by walking folders (`_maps_beside`, `:245-259`) or a `Map:` regex
  line (`_MAP_LINE`, `:27`, `:252-259`). `open_in_session` picks "the first story map file" by globbing the
  fidelity's declared outputs (`story_map.session_output.written.files()`).
- **What it should do:** build the page's map from the session graph's Stories nodes (`StoryTree.sub_epics`,
  `stories_under`, `scenarios`, `steps`, `examples`, `ands`) and their facts, with the node `Source` of the story map
  node telling which file it came from; the file the page opens is the file the graph read the map from.

### S-5 — Access (Story UI scope: ticket → stories by name)
- **Where:** `model/story_map.py:1495-1501` (`scope`), `opened_story_map.py:105-108` (`session_stories` →
  `session.stories`), `Descendants.stories_named` (`story_map.py:1550-1554`).
- **What it does now:** the session's story names (read from the idea file's `Story:` headings in
  `space/session/idea_file.py`) are matched to the map's stories by exact name; first story of a duplicate name wins
  (`stories_by_name`, `:1556-1561`).
- **What it should do:** a ticket → story edge on the graph (GAP G-8), and `scope` = the story nodes it leads to.

### S-6 — Access (Story → acceptance tests by re-reading tests and matching names)
- **Where:** `story_map.py:1086-1092` (`acceptance_tests`), `opened_story_map.py:110-118`, `stories.py:140-144`,
  `project_story_files.py:48-56`.
- **What it does now:** globs every file the fidelities declare, re-parses each story test with its code reader, and
  keeps a file when `story.name in names`.
- **What it should do:** the files the graph already merged onto that Story (`CODE_FILE_FACT` on its scenarios,
  `story_map.py:61`, `:984-988`; `_files_of`, `graph_reading.py:301-305`), or a Story → story-test edge
  (`specifiedBy` once it is real, see S-1).

### S-7 — Render (Story UI reshapes the epic tree)
- **Where:** `app/story-map/story-map-nodes.ts:93-141` (`EpicOnPage.of`, `storiesUnder`), used across
  `app/story-map/story-map-views.tsx:563-565, 876-1010, 1078`.
- **What it does now:** a top epic's own stories are turned into an invented row whose id and name are the epic's
  own (`new EpicOnPage(map, epic, [], ...)`, `:104`), shown as a "sub-epic" lane (`views.tsx:877` filters it by
  `sub.id !== epic.id`); every sub-sub-epic is flattened into its first-level sub-epic's row (`storiesUnder`,
  `:139-141`), so a depth-3 sub-epic has no row, name or drop target of its own.
- **What it should do:** render `epics` → `epics` → `stories` at the depth the model holds (`Epic.epics`,
  `Epic.stories`, recorded as `SubEpic` under `decomposedInto`), with an epic's own stories drawn under the epic
  node itself, not a fake sub-epic.

### S-8 — Edit (And / But steps flattened; a new And becomes a Then)
- **Where:** `app/story-map/story-map-nodes.ts:195-209`.
- **What it does now:** `ScenarioOnPage.of` flattens `step.ands` into the scenario's step list, and `newStep('and'|'but')`
  calls `newStep('then', text)` — the new line is a top-level Then step, not an `ands` child; `reorderSteps` then moves
  And steps with `move_before` among scenario steps, which `Step.holding` does not hold
  (`story_map.py:609-610`: an And's siblings are `parent._ands`).
- **What it should do:** keep `ands` nested as `StepData.ands`, and add an And via the model's
  `Step.continue_with(keyword, text)` (`story_map.py:671-678`), exposed as a tool on the step.

### S-9 — Edit (keyword selector never saves) / GAP
- **Where:** `app/story-map/story-map-views.tsx:1406-1428` (`StepEditor`); `app/story-map/story-map-nodes.ts:229-233`.
- **What it does now:** the select changes local state only; there is no `edit_keyword` tool on `Step`, so the
  choice is lost on the next answer. An unknown keyword is shown as `given`.
- **What it should do:** a `Step.edit_keyword` tool on the model (setting `step_type` and `keyword`) or no selector.

### S-10 — Render (example table columns derived on the page)
- **Where:** `story-map-nodes.ts:200-203` (`exampleColumns`), `story-map-views.tsx:1434-1461`.
- **What it does now:** the column list is computed in TS as the union of each row's keys, with the invented
  `example` column first.
- **What it should do:** use the model's `Examples.table()` columns (`story_map.py:486-501`), sent as a data field of
  the scenario.

### S-11 — Edit (save rewrites the whole file, not the node's lines)
- **Where:** `model/opened_story_map.py:72-103`, `:120-136`.
- **What it does now:** every edit re-renders the whole map in the file's format and writes the whole file, then
  writes every chosen format beside it, then `graph.refresh`. An edit is refused unless the whole file reads back
  byte-for-byte as the format renders it (`refusal`, `:72-78`), so a hand-laid-out map cannot be edited at all.
- **What it should do:** locate the edited node by its graph `Source` (file + lines) and replace those lines through
  the model's renderer for that node; render the other formats from the refreshed graph.

### S-12 — Proprietary data (story-graph.json)
- **Where:** `model/json/nodes.py:1-33` (declared schema), `:65-79`, `:84-114`, `:137-164`, `:197-267`, `:283-306`; read
  as a map source by `project_story_files.py:97-99`.
- **What it does now (vs model / graph):**
  - camelCase `sequentialOrder`, `storyType`, `isOutline`, `stepType`, `domainTerms`, `slicingNotes`,
    `decisionPrompt` vs the model's `sequential_order`, `story_type`, `is_outline`, `phase`/`step_type`,
    `domain_terms`, `slicing_notes`, `decision_prompt`.
  - `subEpics` vs model `epics` / graph `decomposedInto` to `SubEpic`.
  - examples as `[{exampleName, ...cells}]` vs TS `fields.example` vs model `Examples` dict of `Example(value)`.
  - increments' `stories` are bare story *names* (`:142`), read back by name (`:155-159`, `stories_named`).
  - drops: every node's `description_text`, `Story.front_matter`, `notes`; `Scenario.evidence`, `source`;
    `Step.linked_terms`, `call_graph` (realization), body; `Epic.evidence`; story map `description_text`.
  - adds `actor` (single) as an alternate input for `actors` (`:226-227`).
  - has no ids, no `Source`, no graph edges.
- **What it should do:** if JSON stays, make it a straight dump of the model / graph nodes: the model's field names,
  `epics` nesting with each node's type (`Epic`/`SubEpic`), increments referencing stories by node id, every model field
  kept; or replace it with the saved `graph.json` (which already holds the Stories nodes) and drop `story-graph.json`.

### S-13 — Access (render reads files by glob, not from the graph)
- **Where:** `stories_formats.py:89-98` (`read`: `entry.rglob("*")`, `story_map_of(files)`), `:120-133`
  (`_thin_sliced_map`: `StoryMapFiles(...).nearest()` walk), `:135-149` (`_scenarios_on_their_map`:
  `rglob("*.md")`, nearest map), `:38-58` (`SpecifiedStories` keeps stories by `source.file`).
- **What it does now:** each render re-reads and re-merges the source files itself, finding the map above them by
  walking folders.
- **What it should do:** take the Story/Scenario nodes the graph read from the named paths (node `Source.file` in
  paths) and render the model objects the graph holds (the BDD practice already renders from the saved graph,
  `source_files.py:61-65`).

### S-14 — Access (story tests merged onto the map by name and folder)
- **Where:** `model/story_map.py:1586-1653` (`StoryTestScenarios.take/_same_named/_merged`, `_same_scenario`),
  `model/project_story_files.py:124-157` (`_take_stories_only_code_holds`, `_epic_along` by epic name),
  `:216-226` (`_merge_epics` by name).
- **What it does now:** a story test's stories go on every map Story of the same name; its scenarios merge into
  the markdown scenario whose words (`_words_of`, case-folded, links and marks stripped) match; epics merge by name.
  This runs inside the graph's read, so it is the reader, but the association rests on names only.
- **What it should do:** record the merge as an explicit graph edge (Story → story-test file / scenario `writtenAt`,
  which `recording.written_again` partly does, `story_recording.py:258`) so views never repeat it; see GAP G-9.

### S-15 — Access (StoryMapLinks: story → its file, epic/story → map anchor by glob and name)
- **Where:** `model/markdown/links.py:80-243`; used by drawio (`drawio/nodes.py:117-131`, `:366-375`, `:399-410`),
  whiteboard (`whiteboard/nodes.py:88-93`, `:151-160`), markdown (`markdown/nodes.py:202-226`).
- **What it does now:** globs `*_story.test.md` / `*_story.spec.md` / story tests / shared stories below the folder
  (`:95-98`), keys them by the slug of the file stem (`_by_story`, `:166-174`), else searches each file's text for the
  story's name (`story_line`, `:117`); recomputes `story-map.md#anchors` by re-deriving the heading text the markdown
  renderer would write (`(E) name`, `(S) actor --> name`, `:220-243`) and counting duplicates; `code_link` re-reads the
  target file's headings for a line (`:198-208`).
- **What it should do:** each Story / Epic node's `Source` (file, start line) from the graph for its map entry, and
  the story test / scenarios file from the Story's scenarios' `Source.file` / `CODE_FILE_FACT`.

### S-16 — Render (domain-term links re-derived from notes by regex)
- **Where:** `model/markdown/links.py:32-53` (`DomainTermLinks`), used in `markdown/nodes.py:177-186`
  (`scenarios_text`).
- **What it does now:** re-links `++term++` in each step by regex over the story's `notes` text.
- **What it should do:** write each step's links from `Step.linked_terms` / the step's `names` edges (`term_links.py`)
  and the named class node's `Source`.

### S-17 — Render / Proprietary data (markdown examples `group` column, top epic's stories dropped)
- **Where:** `model/markdown/nodes.py:113-124` (`_example_tables`: `cells.pop("group")`), `:323-337` (`heading_lines`).
- **What it does now:** a cell named `group` is taken as a table heading, not data — a convention only this format
  knows; `heading_lines` writes no line for a top epic's own stories ("A top epic's own stories have no place in
  headings").
- **What it should do:** a group is either an Example field kept as one or a modelled grouping (e.g. on the scope);
  the heading render must write every story the model holds.

### S-18 — Access (drawio thin slice and links by name)
- **Where:** `model/drawio/nodes.py:461-485` (`load_thin_slice`, `_lanes_in`: `stories_named([cell.label])`),
  `:582-586` (`_card_id` keyed by story name).
- **What it does now:** a lane's story cards are resolved to map stories by label text; card ids are built from the
  story's name.
- **What it should do:** card ids from the story node's id; lanes resolved by that id (with increments recorded on
  the graph, G-1).

### S-19 — Access / Render (whiteboard)
- **Where:** `model/whiteboard/nodes.py:37-52` (`path_names`, ids hashed from names), `:188-203` (`load_thin_slice`:
  `stories_named(names)`), `:248-250` (`_map_story`: `held.name == story.name`), `:151-160` (story file via
  `StoryMapLinks`, screens via `Story.screens` which is empty on a copy from a file-parsed map, `story_map.py:1055-1062`).
- **What it does now:** element ids change when a name changes; thin-slice cards go to the first story of the same
  name; screens show only when the canonical map came from the graph, which the render path (S-13) never gives it.
- **What it should do:** ids from node ids; stories by identity; render from the graph-held map so `shownOn` is there.

### S-20 — Access / Render (miro)
- **Where:** `model/miro/nodes.py:73-83` (`table_row`: `story_column.get(story.name)`), `:216-224`
  (`story_column` keyed by name), `:251-265` (`load_thin_slice`: `stories_named(cells[1:])`), `:95-108` (only
  `actors[0]`).
- **What it does now:** thin-slice columns and rows by story name (two stories of one name share a column); writes
  only the first actor (also drawio `:101`, whiteboard `:84`, sketch `:202`, links `:238`, markdown `:205`).
- **What it should do:** key by node id; carry `actors` as the model's list (or say the model holds one actor).

### S-21 — Access / Render (shared thin-slice layout by name)
- **Where:** `model/diagram_story_map.py:399-414` (`ThinSliceLayout`, `_by_column`).
- **What it does now:** places each increment story in a column by `held.name == story.name` over each sub-epic's
  descendants; columns are only `epic.epics or [epic]`, so an epic holding both own stories and sub-epics puts its own
  stories in "the last column" of the map (`:412`).
- **What it should do:** use the story object / node (`story.parent` chain) to find its column; add a column for an
  epic's own stories.

### S-22 — Proprietary data (sketch invents nodes, drops increments' stories)
- **Where:** `model/sketch/sketch_story_map.py:186-197` (`_take_step`: a step with no scenario opens a scenario named
  for the story; a leading Given becomes a Background named `background`), `:259-272` (a story with no epic goes under
  an invented `Stories` epic), `:274-290` and `:298-301` (increments written and read as `~> name` only; their stories
  are dropped both ways), `:199-210` (first actor only).
- **What it should do:** a sketch that cannot hold a field should not create nodes the model does not hold; either
  write increment stories (`~> name: story, story`) or say the sketch keeps no increments.

### S-23 — Proprietary data (code formats invent epic names from folders)
- **Where:** `model/code_story_map.py:600-606` (`_epic_for`), `:682-684` (`_name_from_slug`: `slug.replace("-", " ").title()`),
  `:686-698` (`_sub_epic_for`), `:592-598` (`Orders:` regex).
- **What it does now:** a story file with no `Epic:` header gives its epics names made from folder slugs in Title Case
  ("Place Order" for `place-order`), which differ from the map's names, and then the map merge by name (S-14) misses.
- **What it should do:** take the epic node (and its name) from the map the graph read; a code file names its epic
  by the map node it sits under, not a reconstructed name.

### S-24 — Access (rule matches terms to classes by name key)
- **Where:** `rules/scenarios.py:167-200` (`DomainTermsLinkToModel._class_keys`, `_key`).
- **What it does now:** decides which underlined term is a domain term by comparing a lower-cased, space-stripped name
  to class names of DDD / CE models.
- **What it should do:** acceptable as the rule's own check (an unlinked term has no edge), but it should take the
  class set from the graph's `names` targets plus class nodes, and record the match it finds as a candidate edge, so
  the "unlinked" list and `TermLinks` agree. Low severity.

### S-25 — Proprietary data (LERN overlay schema edges never recorded)
- **Where:** `patterns/lern_domain_driven/practices/stories/model/schema.yaml:1-18`; `patterns/lern_domain_driven/graph_overlay.py:41-48`, `:141-151`.
- **What it does now:** the schema declares `share` (`states: stories.story`, `links?: ddd.aggregate`), and `domain`,
  `server`, `playwright` each `executes: share`; the reading records only an `owns` edge from an epic to each tier file
  (`:149`) — no `states`, `executes` or `links` edge exists anywhere in the code (grep).
- **What it should do:** record `StoryShared` → `states` → Story, tier spec → `executes` → `StoryShared`, `StoryShared`
  → `links` → Aggregate, or remove them from the schema; and add `owns` to the schema.

### S-26 — Access (LERN overlay finds a story file's epic and screen stories by name)
- **Where:** `patterns/lern_domain_driven/graph_overlay.py:153-165` (`_parent_story_scope`: by folder prefix, else by
  the folder's name `== node.name`), `:181-192` (`_record_screen_stories`: Playwright describe text lower-cased ==
  story name → `has_screen_story`).
- **What it should do:** the folder → epic association from the epic nodes' `Source` (already the first branch);
  drop the name fallback; link a Playwright describe to its Story through the Stories reader's scenario merge (the
  screen spec is already read by `ScreenSpecFile`, `script_story_map.py:77-82`) as an edge, not a fact.

### S-27 — Access (canvas fixtures glob the story files)
- **Where:** `patterns/lern_domain_driven/practices/stories/model/claude_design/fixtures.py:42-62` (`rglob("*.story.shared.ts")`,
  `rglob("*.examples.ts")`), `story_runtime.py:182-215` (regex for exports in `story-test.ts`, `repositories.ts`).
- **What it should do:** take the shared story files and example modules from the graph (`StoryShared` nodes, the
  Example nodes' `export_names` / declaring files, `story_recording.py:293-308`); the export check from CE's code nodes.

### S-28 — Proprietary data (canvas fixtures' own story/scenario index)
- **Where:** `claude_design/canvas-fixtures.ts:18-48` (`key(story, scenario)` = `` `${story}::${scenario}` ``,
  `scenariosByStory`, the `'Background (each scenario)'` sentinel), `:78-87` (`stories()`, `scenarios()`, `examples`
  as one flat object of every module's exports — a name exported by two modules is lost), `:89-101` (`pasteFor`:
  seed pastes by screen path, a separate format).
- **What it does now:** rebuilds story → scenario → givens/whens by replaying the code, keyed by display names; the
  canvas picks stories by this list.
- **What it should do:** keep the replay (it must run code) but key it by the Story / Scenario node ids the graph
  gives, list stories and scenarios from the graph, and expose examples by Example node (`file`, `name`).

## Gaps (graph lacks what a view needs)

- **G-1 Increments are not on the graph.** `StoryRecording.write` (`story_recording.py:221-225`) records epics and
  unplaced stories only; `Increment` nodes and their `stories` edges are never added, though `child_lists` names them
  (`story_node_types.py:24`). Needed by the Story UI, every thin-slice render, JSON.
- **G-2 Descriptions.** `description_text` (every node), `Story.notes`, `front_matter` are not facts
  (`graph_facts`, `story_map.py:147`). Needed by the Story UI, markdown and JSON.
- **G-3 Epic `estimate`** is not a fact. Needed by drawio / miro / sketch.
- **G-4 Example values.** Example nodes keep `source_names`, `source_reads`, `export_names` only
  (`story_recording.py:293-308`); the row cells (`Example.value`) are not facts. Needed by the Story UI table, JSON,
  markdown tables, the canvas.
- **G-5 Story map node.** There is no `StoryMap` node with `file` and `examples`; the map-level examples are lost.
- **G-6 Step keyword is a fact but `step_type` edits have no tool** (S-9).
- **G-7 Story / scenario `invokes`** declared in the schema, never recorded (S-1).
- **G-8 Ticket → story** link (S-5).
- **G-9 Story-test ↔ map Story** is a name match inside the reader (S-14, `specifiedBy` by name in
  `story_node_types.py:43-44`); a stable edge would let views stop matching names.
- **G-10 Then → Example `observes`** is also found by the example's name in the step text
  (`modelled_areas.py:57-95`); fine as the reader, but the call-site text it matched is not kept.

## Checked and consistent

- `model/graph_reading.py` `StoriesReading`: is the reader; links steps → operations through imports and receivers
  (`:440-511`), not on name alone; records `uses`, `demonstrates`, `retrievedUsing`; read fidelities from content.
- `model/story_tree.py`: reads only edges and saved facts; `WrittenStoryNodes` resolves a link through node `Source`
  (`:123-153`).
- `model/term_links.py`, `realization_links.py`, `modelled_areas.py`, `name_facts.py`, `story_node_types.py`:
  graph-side readers writing edges / facts.
- `rules/story_map.py`, `rules/acceptance_tests.py`, most of `rules/scenarios.py`: read `get_fact` / edges only.
- `app/story-map/story-map-client.ts`, `story-map-api.ts`, `story-map-routes.ts`, `story-map-failures.ts`: every edit is
  a generated model tool (`EpicClientGenerated`, etc.); no own store, routes or parsing.
- Generated `*-views.tsx` / `*.ts` in `.claude/language-adapters/typescript/practices/stories/model/`: generated from the
  model annotations (their key renames are S-2).
- `model/markdown/*` (map_reading, scenario_file, scenario_parts, read_lines, markup, thin_slice reader), drawio /
  miro / whiteboard `parse` + `place_cells`, sketch `parse`, code readers (`code_story_map.py`, `brace_story*.py`,
  `python/*`, `typescript/*`, `javascript/*`, `script_story_map.py`, `screen_spec_file.py`, `story_file.py`): format
  conversion of their own source into the model classes, used by the graph's read. Their name-based merges are S-14,
  S-23.
- `model/diagram_story_map.py` layout geometry (`DiagramStoryNode`, `EpicColumns`, `LaidOut*`): derived from the model's
  epics and stories only (apart from S-21).
- Code writers (`story_writing.py`, `reshaped_story_file.py`, `brace_story_file.py`, `python/shared_story_file.py`): write
  from model objects.
- `model/typescript/seeds/story-test.ts`, `templates/js|ts|py/story-test.*`: step library runtime code, no model data.
- `templates/md/story-map.md`, `scenarios.md`, `thin-slice.md`, `scenario-realizations.md`, `stories-sketch.md`,
  `catalog-examples/*`: headings and fields match what the markdown reader reads (Increment: Outcome, Slicing notes,
  Decision prompt, Stories; Story / Background / Behaviors / Examples).
- `patterns/lern_domain_driven/practices/stories/rules/shared_story_rules.py`: reads facts on overlay nodes only.
- `patterns/lern_domain_driven/practices/stories/model/rules.yaml`: rule lists only.

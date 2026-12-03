# UX, BDD, TDD, Sketch — deviations

Round 2, read from the code on branch `every-view-reads-the-knowledge-graph`; nothing was run. Out of scope and not judged: `ux/model/claude_design/project_story_canvas.py`, `class_cards.py`, `ux/story-demo/*`, `.retired/`, `oss_portal_domain_driven`. `story_canvas.py`, `example_tables.py`, `canvas_explorer.py` and `explorer.dc.html` are in scope (they are the rest of `claude_design/`), even though the story explorer uses them.

Line numbers are file lines. "GAP" marks something the graph or model does not hold yet, so the fix needs a graph change first.

## Representations covered

| Representation | Where | Access | Render | Edit | Own data | Verdict |
|---|---|---|---|---|---|---|
| UX graph reading | `ux/model/graph_reading.py` | Node Source found by searching the file for the name; Story Demo control → step by text; bound field → property by name | — | — | — | **Deviates** (U-01..U-04) |
| UX model and schema | `ux/model/nodes.py`, `ux_map.py`, `schema.yaml` | — | — | Merge on render matches by name | Attributes that are not facts; schema ≠ model | **Deviates** (U-05, U-06, U-13) |
| UX JSON (`ux.json`) | `ux/model/json/nodes.py` | Links by screen name | Own record per node | — | Field names renamed, context flattened, kind tag | **Deviates** (U-07) |
| UX drawio | `ux/model/drawio/nodes.py` + `drawio_ux.mjs` | Detail box and control lines matched by name | Through a CLI state schema of its own | Merge by name | `tabOf`, `fields/fieldKinds/…`, `served.by` | **Deviates** (U-08, U-13) |
| UX whiteboard | `ux/model/whiteboard/nodes.py` | Read back by geometry (own format, ok) | Lossy; terms and concepts merged | Ids hashed from names | `Stories: a · b` text notation | **Deviates** (U-09, U-13) |
| UX HTML mockup page | `ux/model/html/nodes.py`, `explorer_tree.py`, `templates/html/mockup_shell.html` | Reads Story nodes from the graph | Explorer tree in a schema of its own | — | `ExplorerTree` JSON, `data-*` payloads, transitions JS | **Deviates** (U-10, U-11) |
| UX markdown (`ux-context.md`) | `ux/model/markdown/nodes.py` | Own format | Straight port of scope / notes / invariants | Edits by heading text and bullet equality | — | **Deviates** on edit (U-13) |
| UX Claude Design screens format | `claude_design/nodes.py` | — | One JSON document per page, with the other screens cut down to stubs | — | Partial documents; board titles from file names | **Deviates** (U-12) |
| Story canvas renderer | `claude_design/story_canvas.py`, `explorer.dc.html` | Story map object, screens by key fallback, sources by name | Single-letter JSON tree | — | Step groups, outline rows, positions derived by heuristics | **Deviates** (U-15, U-17) |
| Example tables | `claude_design/example_tables.py` | Regexes markdown tables, walks linked files, matches by name | `{t,c,v,n}` rows | — | Own row schema | **Deviates** (U-16) |
| Canvas read-back, walk, rules | `canvas_explorer.py`, `screen_walk.py`, `rules/canvas_rules.py`, `rules/canvas_source_rules.py`, `screen_artboard.py`, `screen_sources.py` | Re-parse the rendered page; folder walks; name and text search | — | — | `screen-sources.json`, `position-settings.json` | **Deviates** (U-18..U-23) |
| Prototype states, story screens, fixture screens, mockup template | `prototype_states.py`, `story_screen.py`, `fixture_screen.py`, `templates/claude_design/mockup.py` | Raw `ux.json` read; scenarios found by name | — | — | State file keyed by slug, scenario name and group index | **Deviates** (U-24, U-25) |
| Front-end view (TS/JS) | `ux/model/view/*` | Own format (code) | Straight port | Reshape matches by name | No graph node | **Deviates** (U-14) |
| LERN UX adapters | `patterns/lern_domain_driven/practices/stories/model/claude_design/*`, `graph_overlay.py` | Globs story files; scenarios keyed by describe text; story ↔ describe by name | — | — | `story::scenario` keys | **Deviates** (U-26..U-28) |
| UX rules on screen nodes | `rules/screen_rules.py` | Edges | — | — | — | Consistent |
| ShownPlaces | `ux/model/shown_places.py` | Edges | — | — | — | Consistent |
| BDD schema and model | `bdd/model/schema.yaml`, `nodes.py`, `bdd_model.py` | — | — | — | Schema fields and edges the model never has | **Deviates** (B-01) |
| BDD graph reading | `bdd/model/graph_reading.py` | Describe → class by name prefix; tool → operation by name | — | — | Imports kept as a fact of pairs | **Deviates** (B-03, B-04) |
| BDD graph format | `bdd/model/graph_bdd_model.py` | Tree from edges (ok); realization from regexed callee text | — | — | — | **Deviates** (B-02) |
| BDD markdown / sketch | `bdd_model.py`, `sketch/sketch_bdd_model.py` | Own format | Realization written from `CallGraph` text lines, not edges | — | — | **Deviates** (B-06, B-07) |
| BDD code formats (py/ts/js) | `code_spec_model.py`, `spec_reshape.py` | Own format | Straight port | Blocks matched by their name path | — | **Deviates** on edit (B-05) |
| BDD rules | `bdd/rules/*` | Facts and edges | — | — | `top_level_describes` copy | Mostly consistent (B-04) |
| LERN BDD rules | `patterns/lern_domain_driven/practices/bdd/rules/*` | Facts | — | — | — | Consistent (the overlay's issues are U-28) |
| Agent BDD | `practices/agent_bdd/*` | Composes the session's BDD; its specs are read as BDD specs | — | — | Tool-run YAML is I/O, not guidance | Consistent (N/A) |
| TDD overlay | `tdd/graph_overlay.py`, `tiers.py` | Raw text regexes; examples matched by sentence; exceptions by capitalised word | — | — | — | **Deviates** (T-01..T-04) |
| TDD module tiers | `tdd/module_tiers.py` | Folder walk for module cards | — | — | Tiers in `session.json`, not on Module nodes | **Deviates** (T-05, T-06) |
| TDD rules | `tdd/rules/__init__.py` | Facts | — | — | — | Consistent; they inherit T-01, T-02 |
| Sketch document | `practices/sketch_document/*` | Each practice re-splits the text by heading | — | — | Header and discovery front matter re-read from earlier text | **Deviates** (K-01, K-02) |

## Deviations

### UX

1. **U-01** — Rule broken: **Access** (and **Edit**, since edits use node Source). GAP.
   - Where: `ux/model/graph_reading.py:44` (`_NAME_MARKS`), `:131-151` (`_UxMapFile.place_of`), `:245-250` (`_place`).
   - Now: the UX reading gives each node its Source by searching the file's text for the node's name: first as a JSON `"name"`, a drawio `value=`, or a board `"text"`, then any line that mentions it, else the whole file. Two nodes with one name, or a name that also appears in a label, get the wrong line.
   - Should: each format adapter returns the location it parsed each node from (a JSON pointer or line, a drawio cell id, a board element id). `_RecordedMap` puts that location on the node. GAP: the `UxMap` parse API carries no locations.
2. **U-02** — Rule broken: **Access** and **Proprietary data**.
   - Where: `ux/model/graph_reading.py:351-370` (`_StoryDemoControlLinks.link`, `_steps_reading`); `ux/model/nodes.py:23-43` (`StoryStep`), `:217-226`; `json/nodes.py:96-113`.
   - Now: a Story Demo control stores copies of the step text as `{kind, label}`. The reading links control → step with `StoryTree.steps_saying(label)`, an exact text match. If only one story has that text, it links even when the control's screen does not show that story. Editing a step's text in the story map silently breaks the link.
   - Should: store the steps as `StoryLink`s (key or markdown link), as `story_keys` and `step_keys` already are, and resolve them through `WrittenStoryNodes`. The schema already says `storySteps: [step]`.
3. **U-03** — Rule broken: **Access**.
   - Where: `ux/model/graph_reading.py:376-391` (`_property_at`).
   - Now: `bound_field` (`book.title`) is linked to the Clean Engineering `Property` whose name is the last part and whose `owner` fact, with underscores removed and case-folded, equals the part before it.
   - Should: write the bound field as a link to the model member, or resolve it through the screen's `domainTerms` class and that class's member edges. Never by case-folded name.
4. **U-04** — Rule broken: **Access**.
   - Where: `ux/model/graph_reading.py:315-337` (`_DomainTermLinks._class_named`).
   - Now: a screen's domain terms are bare strings, matched to a DDD or Clean Engineering class by exact name. A name two classes share links to neither.
   - Should: write domain terms as links (file#heading), as story links are, and follow them to the class node's Source, the way `term_links.py` does for steps.
5. **U-05** — Rule broken: **Proprietary data**, and **Access** for the consumers. GAP.
   - Where: `ux/model/nodes.py:255` vs `:265-268` (`inactive_tabs`, `domain_concepts`, `image` are not in `graph_facts`); `:213` vs `:219` (`item_story_steps` is not a fact); `ux_map.py` (`story_references` and `object_references` are not facts; `graph_facts = ("scope",)`).
   - Now: these fields exist only on model objects parsed from a file. Consumers read them with `getattr` (`rules/canvas_rules.py:47,67,88`; `shown_places.py:143` `_said`). On a graph restored from a save, or built in a worker, they are empty, so `screen-is-a-prototype` passes silently when a screen has only `image`.
   - Should: add these as facts (the schema needs `image`, `inactiveTabs`, `domainConcepts`, `itemStorySteps`, `storyReferences`, `objectReferences`) and read them with `get_fact`.
6. **U-06** — Rule broken: **Proprietary data** (schema ≠ model).
   - Where: `ux/model/schema.yaml` vs `nodes.py`, `ux_map.py`. Mismatches:
     - (a) `storyDemoControl.storySteps: [step]` (an edge) vs text copies (U-02).
     - (b) `boundField: property` vs a string fact. The plain `control` in the schema has no `boundField`, but `Control.graph_facts` carries `bound_field`.
     - (c) Screen `description` and `prototype` are facts but are not in the schema.
     - (d) Map `scope` is a fact, not in the schema.
     - (e) `itemValue`, `itemLabel`, `setInput` facts: only `setInput` is in the schema.
     - (f) Schema `storyReferences` and `objectReferences` are not facts (U-05).
     - (g) Schema names (`shows`, `showsScenarios`, `showsSteps`) vs fact names (`story_keys`, `scenario_keys`, `step_keys`) vs JSON names (`story_names` …), three spellings for one association.
     - (h) `uxContext` has `notes` and `invariants` but the schema gives it no `name`, while the model names it `context`.
   - Should: one shape. The schema lists every fact the model keeps, under the model's own names.
7. **U-07** — Rule broken: **Proprietary data** (`ux.json`).
   - Where: `ux/model/json/nodes.py:38-47` (`story_names` / `scenario_names` / `step_names`); `:172-188` (`from_screen` / `to_screen`); `:251-257` and `:284-295` (context flattened to top-level `notes` / `invariants`); `:57` and `:105-113` (`"kind": "StoryDemoControl"` tag, or a guess from `story_steps`); snake_case keys (`control_type`, `chrome_of`, `nav_type`, `key_actions`, `ux_type`, `story_references`); `:73`, `:145`, `:179`, `:212` (links to screens by name).
   - Now: the JSON is the hub every other UX format round-trips through, yet it renames the served lists (`story_names` ≠ model `story_keys` ≠ schema `shows`), flattens `context`, renames the transition's `from` / `to`, adds a type tag that is no model field, and refers to screens by display name, so a rename or a duplicate name breaks every link.
   - Should: a straight port of the model: the same names (`story_keys` or the schema's `shows`, one spelling), a nested `context`, `from` / `to`, the node type as the model names it, and screen references by the map's `dotPath` id.
8. **U-08** — Rule broken: **Render** and **Proprietary data** (drawio).
   - Where: `ux/model/drawio/nodes.py:207-223` (`DrawioRegion.cli_record`), `:273-298` (`DrawioScreen.cli_record`, `_served_by_controls`), `:381-400`, `:501-519` (`_cli_state`); read-back `:237-252`, `:300-306`, `:343-354`.
   - Now: the render writes a private state schema for `drawio_ux.mjs`:
     - `tabOf` (for `chromeOf`), `col` / `row`, and `stories` / `scenarios` / `steps` (for `shows*`);
     - `terms` = `domain_terms or domain_concepts`, two fields merged (`:286`), which then read back as `domain_terms`;
     - `served: [{by: "Region › Control", kind, items}]`;
     - regions reshaped into `type: form|list|chrome` with parallel arrays `fields` / `fieldKinds` / `fieldNames` / `actions` / `actionNames`;
     - duplicates `uxLayout` and `uxArea`, plus `keyActions` and `uxType`.

     Read-back finds a screen's detail box by matching its title text to the screen name (`:241-245`) and a control's callout line by the string `Region › Control` (`:300-306`). It drops states, interactions, bound field, story steps, description, image, prototype, slug and inactive tabs (docstring `:14-16`).
   - Should: give the CLI the model's own records (the JSON port of U-07), with the layout as the only addition. Keep node ids as cell ids, so read-back follows ids rather than names.
9. **U-09** — Rule broken: **Render** and **Proprietary data** (whiteboard).
   - Where: `ux/model/whiteboard/nodes.py:149` (`domain_terms or domain_concepts`); `:79-101` (card holds name, type and served text only); `:270-275` (the read sets the transition name to its trigger); `served.py:13-56` (`Stories: a · b` notation shared with drawio).
   - Now: the board leaves out label, layout, slug, description, chromeOf, states, interactions, content types, nav components, context and scope. Terms and concepts merge. Served items travel as one text line joined by ` · `, so an item containing ` · ` splits.
   - Should: draw from the model with the model's fields (hidden data on the element when it is not shown), keep terms and concepts apart, and list served items as separate entries.
10. **U-10** — Rule broken: **Proprietary data** and **Render** (mockup page's explorer tree).
    - Where: `ux/model/explorer_tree.py:18-131`; `html/nodes.py:211`.
    - Now: Story nodes come from the graph (good), but the page carries an invented schema:
      - `{kind, name, key, children, screenName, storyName, scenarioIndex, scenarioKey, screenKeys}`;
      - `stepKind` for the `phase` fact and `label` for the `text` fact;
      - keys made of names (`story:{screen}/{story}`, `scenario:{screen}/{story}/{scenario}`, `subepic:{epic}/{sub}`);
      - the screen named by its slug;
      - scenarios addressed by position;
      - the screen's `domainTerms` copied onto every step;
      - `ands` left out (`story_tree.steps(scenario)` only, `:58`).
    - Should: carry the graph's node ids and the model's field names (`phase`, `text`, `ands`), for example the `return_nodes` JSON for the screen's stories.
11. **U-11** — Rule broken: **Proprietary data** (mockup page payloads).
    - Where: `ux/model/html/nodes.py:215-218` (`@@TRANSITIONS_JS@@` as `{from, to, trigger}` by screen name); `:63-72` (`data-goto` as a screen name, `data-trigger`, `data-effect`, only the last interaction kept); `:242-246` (`data-for-story` keys joined by `", "`, which breaks on a story name containing a comma); `:150-159` (`data-story-steps` as `{kind, label}` JSON); `:254` (stories joined by `" . "`).
    - Should: one embedded model document (already present as `ux-map-json`). Attributes carry node ids, and scripts read the document instead of parallel ad hoc attributes.
12. **U-12** — Rule broken: **Proprietary data** (Claude Design screens format).
    - Where: `ux/model/claude_design/nodes.py:81-87` (`_prototype_page`: other screens cut to `{name, slug}` stubs), `:89-98` (parse stitches `screens[0]` from each page), `:154-155` and `:174-201` (`title()` builds board and page titles from the file name, not the screen name).
    - Should: one canonical map document for the canvas (the JSON port), with each page naming its screen by id, and titles taken from the screen node.
13. **U-13** — Rule broken: **Edit**.
    - Where: `ux/model/ux_map.py:187-250` (`keep_served_by`, `keep_what_only`, `_screens_also_in`, `_keep_parts_only`, `_keep_transitions_only` by `(trigger, from, to)`, `_keep_components_only`); `markdown/nodes.py:76-108` (`_written_onto` / `_with_items` find `## Invariants` by heading text and bullets by string equality); `whiteboard/nodes.py:63-70` (element ids hashed from the chain of names); `drawio/nodes.py:484-499`.
    - Now: rendering onto an existing file merges by matching names. A renamed screen, region or control comes back as a new one beside the old. A rewritten invariant is appended as a new bullet.
    - Should: merge by node identity (the graph's id and Source for what the file already holds), editing at the location the graph gives.
14. **U-14** — Rule broken: **Edit**. GAP.
    - Where: `ux/model/view/reshaped_view.py:82-153`; `view/front_end_view.py` (component, member and prop regexes).
    - Now: rendering onto a view file matches components, members and props by name. The front-end view is not on the graph at all: there is no View node in UX and no `Screen → view` edge (LERN's DDD `View` nodes, `graph_overlay.py:266-289`, are not linked to UX screens).
    - Should: read views onto the graph (component, prop and handler nodes), link each to its Screen, and reshape at their Sources.
15. **U-15** — Rule broken: **Access**, **Render** and **Proprietary data** (story canvas renderer).
    - Where: `ux/model/claude_design/story_canvas.py`:
      - `:504-510` (`shown_on` falls back to `screen.lists(node)` key matching);
      - `:136-143`, `:382`, `:395` (`sources` keyed by story name and `Story › Scenario #n`);
      - `:255-260` (screens matched to artboards by prototype file basename);
      - `:341-356` (thumbnail links address story, scenario and step by name and text);
      - `:375-400` and `:537-551` (explorer JSON with single-letter keys `n, e, s, f, c, b, p, t, r, x, i, k, m, e, z`);
      - `:402-427` and `:607-615` (step groups derived by a heuristic, `_action_ends`, not held by the graph);
      - `:568-589` (outline rows keyed by `plain_words(example.name)`, `_PLACEHOLDER` regex);
      - `:524-529` (realization written as `call_graph.block()` text);
      - `:196-206` (class cards and example tables read from the steps' source lines).
    - Now: it builds from a copied `StoryMap` / `DiagramStoryMap`, not graph nodes, and writes a schema only the explorer page understands.
    - Should: build from the graph's Stories nodes and edges (`shownOn`, `names`, `demonstrates`, `observes`, `invokes`, node Source), and write node ids with model field names. A step group, if it is needed, becomes a modelled concept. GAP: step groups and screen positions are not in any model.
16. **U-16** — Rule broken: **Access** and **Proprietary data** (example tables).
    - Where: `ux/model/claude_design/example_tables.py:37-42`, `:64-118` (reads each step's file and follows the markdown links it finds by its own walk; `TABLE_LINE`, `_HEADING` and `_LINK` regexes; a table's class from the first model link), `:44-52` (rows named by a case-folded whole-word match against step text), `:127-129` (`{t, c, v, n}` row schema).
    - Should: Example nodes and their `demonstrates` (example → class) and `observes` (then → example) edges. GAP: example row values as facts, and examples-file tables read as Example nodes.
17. **U-17** — Rule broken: **Access** (explorer page runtime).
    - Where: `ux/model/claude_design/explorer.dc.html:356-359`, `:374-377`, `:447`, `:502-515` (`S.findIndex(s => s.n === name)`, scenario by `sc.n`, step by `line === step || line.endsWith(' ' + step)`, outline rows by name).
    - Now: navigation from screens (`go(story, scenario, step)`) is resolved by display names and step text.
    - Should: address by node id carried in the tree (U-15).
18. **U-18** — Rule broken: **Access** (reading the rendered output back).
    - Where: `ux/model/claude_design/canvas_explorer.py:14` and `:113-131` (finds `tree() {\nreturn` in the published HTML and raw-decodes the JSON), `:126-145`, `:82-103` (`_column_of` matches columns by their letters and digits only).
    - Now: the walk and a graph rule treat the rendered explorer page as the source of truth.
    - Should: read the scenarios and the screens they play from the graph (or canvas nodes on it, U-23).
19. **U-19** — Rule broken: **Access** (screen walk). GAP.
    - Where: `ux/model/claude_design/screen_walk.py:253-266` and `:297-299` (explorer scenario matched back to the story map by story name and scenario name), `:361-380` (phase re-derived from a Gherkin keyword regex on group text), `:64-104` (`StepValues` regexes quoted text, amounts, phones, codes and numbers out of the step text).
    - Should: walk the graph's Scenario and Step nodes with their `phase` facts. GAP: step argument values (quoted, amounts) as Step facts.
20. **U-20** — Rule broken: **Access** (rule `scenario-listed-once`).
    - Where: `ux/rules/canvas_rules.py:110-126`.
    - Now: counts duplicate scenario names in the re-parsed explorer HTML (U-18).
    - Should: check on the graph (Scenario nodes under a story, or canvas nodes).
21. **U-21** — Rule broken: **Access** (rule `every-scenario-has-a-state`).
    - Where: `ux/rules/canvas_rules.py:97-107` (`getattr(story, "scenarios")` on a graph node, which is empty on plain or restored nodes; keys built from names); `screen_artboard.py:91-93` (`names`: the artboard text contains the scenario name) and `:150-156` (`fixtures_name`: the fixtures bundle text contains the name).
    - Should: `StoryTree.scenarios` and edges for scenarios. A state or fixture should be a node with an edge to its Scenario (GAP), not a text search.
22. **U-22** — Rule broken: **Access** (rules `screen-is-a-prototype` and `screen-follows-scenario`).
    - Where: `ux/rules/canvas_rules.py:47`, `:67`, `:76` (`getattr(node, "prototype" / "image")`).
    - Should: `node.get_fact("prototype")`, and an `image` fact (U-05).
23. **U-23** — Rule broken: **Access** and **Proprietary data**. GAP.
    - Where: `ux/rules/canvas_rules.py:29-34` and `screen_artboard.py:132-143` (`PortedCanvas.of_map_file` walks folders up from the map file); `canvas_source_rules.py:32-40` (globs `screens/*.dc.html`), `:40-56` and `:166-183` (regex `dc-import` and links, `screen_artboard.py:17-25`), `:186-218` (`screen-sources.json`, `screen_sources.py:188-230`), `:230-286` (positions parsed out of the logic with `_returned` regex, `screen_artboard.py:112-123` and `:159-168`; `position-settings.json`).
    - Now: canvas versions, artboards, their imports and loaded files, file origins and positions are found by walking and regexing files and side JSON files.
    - Should: a reading that puts canvas version, artboard and loaded-file nodes on the graph, with `prototype` (Screen → artboard), `imports`, `loads` and `copiedFrom` edges, and positions as facts. The rules then read edges.
24. **U-24** — Rule broken: **Access** and **Proprietary data** (prototype states).
    - Where: `ux/model/claude_design/prototype_states.py:62-75` (`json.loads` of `ux.json`, bypassing `JsonUxMap` and the graph), `:77-80` (story taken from `story_names[0].split("](")[0].lstrip("[")`), `:20-56` (state file keyed by slug → `scenarios` → scenario name → list indexed by step group).
    - Should: read screens from the graph (`Screen` nodes, `shows` edges), and key states by node id. The state file format has no counterpart in the model (GAP).
25. **U-25** — Rule broken: **Proprietary data** (screen runtime contract).
    - Where: `ux/model/claude_design/story_screen.py:144-176` (`positions` keyed by scenario name, `outlineMatches` regex on `"outline: row"`, `positionsFor`), `:197-245` (`StoryScreen.story` / `positions` as names); `fixture_screen.py:51-178` (`METHODS`: `fixtures.load(story, scenario, …)`, `storyName()` / `scenarioName()`, scenario options by name), `:200-206` (`ScenarioSource(story, scenario, path)`); `templates/claude_design/mockup.py:26-42` (`story="{{Story}}"`, `positions={"{{first scenario}}": …}`).
    - Should: carry node ids (story, scenario and example nodes) between explorer, screen and fixtures, with names only for display.
26. **U-26** — Rule broken: **Access** (LERN canvas fixtures).
    - Where: `patterns/lern_domain_driven/practices/stories/model/claude_design/fixtures.py:42-46` (`rglob("*.story.shared.ts")`, `rglob("*.examples.ts")`), `:62` (stories passed by name); `canvas-fixtures.ts:31-48` and `:122-133` (scenarios keyed `` `${story}::${scenario}` `` from describe text); `ux/model/claude_design/mounted_view/canvas-runtime.js:65-79` (`canvasNavigation` path → story name).
    - Should: the story test files from each Story node's `places`, and scenarios keyed by node id, mapped to describe text only inside the bundle.
27. **U-27** — Rule broken: **Access** (minor).
    - Where: `patterns/lern_domain_driven/practices/stories/model/claude_design/story_runtime.py:120` and `:161-180` (regexes `story-test.ts` and `repositories.ts` for exports).
    - Should: ask Clean Engineering's code reading of those files for their exported members.
28. **U-28** — Rule broken: **Access** (LERN graph overlay, a reading). GAP.
    - Where: `patterns/lern_domain_driven/graph_overlay.py:153-165` (`_parent_story_scope` falls back to the epic named after the folder), `:181-191` (`_record_screen_stories`: story ↔ Playwright describe by lower-cased name), `:25` and `:266-289` (`_VIEW_EXPORT` regex), `:119-128` and `:141-151`.
    - Now: behavior files and story test files are added as separate file nodes (`BehaviorShared`, `StoryShared`, `PlaywrightSpec` …) beside the Spec nodes the BDD and Stories readings already make for the same files. A story test file is linked to an epic by folder, never to its Story. `View` nodes are never linked to UX Screens.
    - Should: put tier facts on the existing Spec and Story nodes (or link the file nodes to them), link story test files to their Stories through the Stories reading's `places`, and link `View` → `Screen`.

### BDD

29. **B-01** — Rule broken: **Proprietary data** (schema ≠ model).
    - Where: `bdd/model/schema.yaml` vs `bdd/model/nodes.py:75-123` and `graph_reading.py:45-57`.
    - Mismatches:
      - (a) The schema's `text` vs the model's `name` for description, context and observation.
      - (b) Context `kind: "that" | "with"` has no field in the model.
      - (c) Schema `description.descriptions?` (nested describes) vs a model where a nested describe becomes a Context.
      - (d) `examples?` child lists on context and observation are never made by any reader.
      - (e) Observation `demonstrates` and `specifies` (→ scenario) are never built; only `invokes` is. `edge_order` lists them (`:50`).
      - (f) The reading builds `alignsWith` only on Description, and `invokedBy` back-edges the schema does not name.
    - Should: the schema and the model agree, and the `specifies` (observation → Scenario) and `demonstrates` edges get built (GAP).
30. **B-02** — Rule broken: **Access** (graph format realization).
    - Where: `bdd/model/graph_bdd_model.py:35` (`_MEMBER_CALL`), `:92-119` (`_interactions` regexes `described.callees` strings like `Session.change_workpath(...)`, then `_code_member` finds the code member by owner and name; `model_documents.described_member(owner, name)`).
    - Now: the tree is read from edges (good), but the call graph past the first `invokes` is rebuilt from interaction text and name lookups.
    - Should: follow Clean Engineering's `invokes` edges member → member, and the model document nodes' interaction edges.
31. **B-03** — Rule broken: **Access** (BDD graph reading's own links).
    - Where: `bdd/model/graph_reading.py:243-252` (`_align`: describe text with its article stripped, matched as a prefix of the snake-cased imported class name), `:229-241` (`_tool_operations`: `Name(operation).snake` and owner `kebab` matched to members by name), `:53-57` (`BddNodeTypes.links`: `demonstrates` is true when `evidence.mentions(target.name)`).
    - Should: an explicit reference (an import or a call site the code index resolves) for each edge, not a name prefix or a mention.
32. **B-04** — Rule broken: **Proprietary data** (copied derived data).
    - Where: `bdd/model/bdd_model.py:80` (`top_level_describes` fact, a copy of the description names), read by `rules/shared_describe_subject.py:62`; `graph_reading.py:112` and `:163` (`imported_classes` kept as a fact of `[module, name]` pairs and resolved again later).
    - Should: the rule follows the Spec's `descriptions` edges. Imports become edges, or references resolved once.
33. **B-05** — Rule broken: **Edit**.
    - Where: `bdd/model/spec_reshape.py:1-14` and `:123-137` (`SpecReshape.onto` matches blocks by `BlockPath`, a tuple of names); `code_spec_model.py:192-199` (`_written` via `node_at(path)`); `bdd_model.py:139-147` (`node_at` walks by names).
    - Now: rendering a tree onto an existing spec finds each block by its chain of describe names. A renamed describe is marked lost and re-added as new.
    - Should: edit at each block's graph Source (file, line span), matching by node identity.
34. **B-06** — Rule broken: **Render**. GAP.
    - Where: `bdd/model/bdd_model.py:118-127`; `sketch/sketch_bdd_model.py:53-67`; `nodes.py:180-187` (`Observation.call_graph`, `surface_lines`).
    - Now: realization is held and written as `CallGraph` text lines (`-> Class.member(...)`) and `surface_lines` strings, a parallel structure beside the graph's `invokes` edges.
    - Should: render realization from `invokes` edges (as the graph format does for the first level).
35. **B-07** — Rule broken: **Access**. GAP.
    - Where: `bdd/model/graph_reading.py:75` (reads code specs only); `bdd/bdd.py:47-56`.
    - Now: BDD markdown trees and sketch sections are never read onto the graph, so their rules are AI-judged only and no view can show them from the graph.
    - Should: a reading for the tree and sketch formats.

### TDD

36. **T-01** — Rule broken: **Access**. GAP.
    - Where: `tdd/graph_overlay.py:82-121` (`HeavyExamples._examples_by_file`, `_subject_of`).
    - Now: "the heavy spec runs this unit example" means the case-folded `(outermost describe name, observation name)` is equal across files. `stubbed-boundary-has-heavy-coverage` (`tdd/rules/__init__.py:67-83`) reads the result.
    - Should: an edge between the unit observation and the heavy or e2e observation that runs it for real (`provedFor` / `runsFor`), made from an explicit link such as a shared example id.
37. **T-02** — Rule broken: **Access**.
    - Where: `tdd/graph_overlay.py:28` (`_CAPITALISED_WORD`), `:176-182` (`_names_in_tests`), `:143-144`.
    - Now: `named_by_a_test` is true when any capitalised word in any test file's raw text equals the exception class name.
    - Should: Clean Engineering's reference and raise edges from test code (or observation `invokes` / `expects`) to the class node.
38. **T-03** — Rule broken: **Access** (minor).
    - Where: `tdd/graph_overlay.py:25` and `:184-191` (`_is_exception` by a base name ending in `Error` / `Exception` / `Warning` when the base is not on the graph).
    - Should: the `baseClass` edge chain, with external bases as nodes.
39. **T-04** — Rule broken: **Access**.
    - Where: `tdd/graph_overlay.py:37-79` (`read` opens each spec and story file and reads all test code again, `_read_test_code`), `tiers.py:28-39` and `:74-83` (`_REAL_RESOURCE` and `_STUB` regexes over raw text).
    - Now: real-resource imports and stubs are found by regexing raw text, separate from Clean Engineering's import reading of the same files. One story file's facts are copied onto every Story node it holds.
    - Should: read from the test file node's import references and call sites on the graph, with facts on one test-file node linked to its Stories.
40. **T-05** — Rule broken: **Access**.
    - Where: `tdd/module_tiers.py:83-95` (`_module_of` walks up folders for `.context/module-context.md`), `:73-81` (`_changed_files` and `_modules_written_under` from declared output files and roots).
    - Should: Clean Engineering Module nodes and the source files of nodes in the session's scope.
41. **T-06** — Rule broken: **Proprietary data**. GAP.
    - Where: `tdd/module_tiers.py:37-44` (`session.test_tiers.record`), and `story-tested-at-each-recorded-tier`, which reads that record.
    - Now: the tiers and test tool each module uses live in `session.json` `test_tiers`, keyed by folder path, outside the graph.
    - Should: facts (or tier nodes) on the Module node.

### Sketch document

42. **K-01** — Rule broken: **Access**. GAP.
    - Where: `practices/sketch_document/sketch_outline.py:29-120`, used by `bdd/model/sketch/sketch_bdd_model.py:29-33`, `clean_engineering/model/sketch/sketch_class_model.py:326`, `ddd/model/sketch/sketch_ddd_model.py:50` and `stories/model/sketch/sketch_story_map.py:255`.
    - Now: no reading puts a sketch on the graph. Each practice re-splits the sketch text by heading lens and parses its own section. The sketch's title, sources and section structure have no model.
    - Should: a SketchDocument model (title, sources, a section per practice) read once onto the graph, with each practice's section parsed into that practice's nodes.
43. **K-02** — Rule broken: **Proprietary data** and **Render**.
    - Where: `practices/sketch_document/discovery_document.py:180-209`; `stories/model/markdown/nodes.py:522-530` (`DiscoveryDocument("story-map", "Story Map", previous or "")`); `ddd/model/markdown/nodes.py:249`.
    - Now: a discovery document's title and sources are re-parsed from the previously written file's text (as a sketch), not taken from the Story or DDD model. The front matter (`fidelity: [discovery]`, `format: md`) and the "Scope boundary" lines are written as literal boilerplate.
    - Should: title, sources and scope as fields of the model (or the SketchDocument of K-01), rendered from it.

## Gaps in the graph and model these fixes need

| Missing | For |
|---|---|
| Parse locations returned by every UX adapter | U-01, U-13 |
| Story Demo `storySteps` as story links; `boundField` and domain terms as links | U-02, U-03, U-04 |
| Facts `image`, `inactive_tabs`, `domain_concepts`, `item_story_steps`, `story_references`, `object_references`; schema aligned | U-05, U-06, U-22 |
| Canvas version, artboard, loaded-file, state and fixture nodes; `prototype`, `imports`, `loads`, `copiedFrom` edges; position facts | U-18..U-25 |
| Step groups (or screen positions per step) as a model concept | U-15, U-25 |
| Example row values as facts; examples-file tables as Example nodes | U-16 |
| Step argument values as Step facts | U-19 |
| Front-end view components on the graph, `View → Screen` edge | U-14, U-28 |
| LERN test file nodes linked to Story / Spec nodes | U-26, U-28 |
| BDD `specifies`, `demonstrates`, `examples`, context `kind`; realization as edges; a reading of tree and sketch formats | B-01, B-06, B-07 |
| Unit ↔ heavy example edge; test → exception reference edge | T-01, T-02 |
| Module test tiers as facts on Module nodes | T-06 |
| SketchDocument model on the graph | K-01, K-02 |

## Checked and consistent

- `ux/model/shown_places.py`: `ShownPlaces.of` and `shown_on` read only `shownOn`, `runBy`, `shows*` and `storySteps` edges, and `StoryTree`.
- `ux/model/graph_reading.py:206-262` (`_RecordedMap`): the edges `owns`, `from`, `to`, `destination`, `destinations` and `chromeOf` come from model links. `_ServedStoryLinks` (`:275-312`) follows each `StoryLink` target to the file and heading through `WrittenStoryNodes`, and falls back to the key only for a link written as a key.
- `ux/model/story_link.py`: a link with a target is followed to its file, never matched by key alone.
- `ux/rules/screen_rules.py`: `screen-story-budget` counts `shows` edges; `screen-names-use-domain-terms` reads the node name.
- `ux/model/json/nodes.py`: round-trips every model field, so the only issue is the naming and shape in U-07.
- `ux/model/view/view_formats.py`, `front_end_view.py`: TS ↔ JS conversion of the view's own text (format conversion).
- `ux/ux.py` `UxFolderSearch`, `UxFormats`; `claude_design/screen_files.py`, `mounted_view.py`, `borrowed_node_modules.py`, `look.py`, `screen_render.cjs`: plumbing with no guidance content.
- `bdd/model/graph_bdd_model.py:41-62`: the behavior tree is read from `descriptions` / `contexts` / `observations` edges of the restored saved graph, and the first `invokes` level from edges.
- `bdd/model/code_spec_model.py` (Python, TS and JS parse and render): format conversion of the spec's own code.
- `bdd/rules/*` (`observable-behavior`, `describe-is-plain-english`, `framework-syntax`, `layer-isolation`, `describe-is-subject-not-internal`, `state-not-when`, `one-assertion-per-test`, `no-implementation`): read one fact on one node (except B-04).
- `patterns/lern_domain_driven/practices/bdd/rules/shared_behavior_rules.py`: read the overlay's facts.
- `practices/agent_bdd/*`: composes the session's own BDD practice (`agent_bdd.py:24-28`). Its `*_agent_spec.py` files are read by the BDD reading. YAML run manifests are tool I/O, not guidance.
- `tdd/rules/__init__.py`: each rule reads one fact. `CodeUnderTest._reached` (`tdd/graph_overlay.py:146-159`) follows `invokedBy` and `invokes` edges. `tiers.tier_of` reads the file name (naming convention, not content).
- `sketch_document/sketch_outline.py`: splitting a sketch into practice sections is the sketch format's own parse (the deviation is that nothing models it, K-01).

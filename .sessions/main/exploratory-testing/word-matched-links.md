# Links between graph nodes made by matching words

Card [9c994c2b9f3c], robot Awl, 2026-12-06. Release 1.3.0 requirement 8b (`coverage-themes.md`): a node links to another only through an explicit link its source wrote (a markdown link to a heading or anchor, an identity, or an edge the graph already holds), never by comparing names, words, titles, labels, lower-cased text, substrings, regular expressions over prose, or fuzzy matching.

Read on `main` at 8e64c6d7d. `origin/hardening/graph-and-formats` (46b9590e7) is already merged into `main` (`git log main..origin/hardening/graph-and-formats` is empty), so every line below holds on Forge's branch too. No code was changed and no test was run.

**How to read this list.** Part A holds the places that link nodes, or pick the node a click, comment, step or screen refers to, by matching words; each breaks the requirement as written. Part B holds the places that resolve an identifier written in code (a call, a type hint, a fixture name) to a node by its name. A code identifier is a reference the source wrote, and the Clean Engineering rule `join-nodes-by-identity` allows a name used inside an identity (the file, the class, the language); those in Part B either guess when the identity does not say, or match the name with a regular expression over the whole text, comments and strings included. The person decides whether Part B is in scope for 1.3.0. Part C lists what was looked at and left out.

Owners are the robots of `charters.md`'s *Defect-fixing robots* table.

## Count by owner

| Owner | Part A | Part B | Total |
|---|---|---|---|
| Forge (graph-and-formats) | 20 (A1-A20) | 6 (B1-B6) | 26 |
| Tenon (story map and comments) | 5 (A21-A25) | 2 (B7-B8) | 7 |
| Lathe (design-canvas) | 12 (A26-A37) | 0 | 12 |
| Rivet (story-explorer class boxes) | 3 (A38-A40) | 0 | 3 |
| Gimlet (UX map formats) | 2 (A41-A42) | 0 | 2 |
| Anvil (space/kanban, space/session) | 0 | 0 | 0 |
| Chisel (install/release) | 0 | 0 | 0 |
| no owner (LERN pattern overlay) | 2 (A43-A44) | 0 | 2 |
| **All** | **44** | **8** | **52** |

Already known before this scan: A3 (*ExampleObservations._observed_by*, Forge, card a2a6fb7c290a) and A41 (*JsonUxMap.screen_referenced*). The third known item, *ClassCards.terms_in* choosing the class a term names most often (pike-03), is **gone on main**: `class_cards.py` now opens the class the step's own `names` edge holds (`ClassCards.links_of`, line 89). What is left of word matching in the class boxes is A38 to A40.

---

## Part A. Links made by matching words

### Forge: harness/graph and the practices' graph readings

**A1. `harness/graph/schema_edges.py:192-203`, `SchemaEdges._linked_targets`**
- Links: any two model objects joined by a schema relationship the owner's practice reads from "evidence" (`evidence_kinds`): Stories `invokes`, `observes`, `demonstrates`, `retrievedUsing`, `specifiedBy`; Clean Engineering `invokes`, `dependsOn`, `hasType`, `returnType`; BDD `invokes`, `demonstrates`.
- How it matches: every node of every target type on the graph is offered to `PracticeNodeTypes.links`, which answers by the target's name alone (A2 to A4). No file, import or identity limits the candidates, so a name shared by two classes links both. It runs whenever `schema_edges.syncs` is on, which is every graph not loaded from a working copy (format round trips, renders, in-memory models).
- Replace with: record these edges only from the edges the practices' readings make from explicit links (step term links, realizations, code reach), as a working-copy load already does; drop the evidence path.
- Specs: `harness/graph/schema_conformance_spec.py`, `harness/graph/model_node_spec.py`, the format round-trip specs (`cdd_guidance/practices/format_trip_spec.py`).

**A2. `cdd_guidance/practices/stories/model/story_node_types.py:34-45`, `StoryNodeTypes.links`**
- Links: step or example to operation (`invokes`), to example (`observes`, `demonstrates`), to property (`retrievedUsing`); scenario to scenario (`specifiedBy`).
- How it matches: `NodeEvidence.mentions/calls/reads` run `\bname\b` over the node's source text; `specifiedBy` is `owner.name.casefold() == target.name.casefold()`.
- Replace with: the edges the Stories reading already makes from term links, realization links and code reach; `specifiedBy` from an identity the scenario carries.
- Specs: through A1 (`schema_conformance_spec.py`).

**A3. `cdd_guidance/practices/stories/model/modelled_areas.py:102-126`, `ExampleObservations._observed_by` and `_names` (known, card a2a6fb7c290a)**
- Links: step to example (`observes`), with `through_givens`.
- How it matches: the example's name, or its name with underscores turned into spaces in any case, found as a whole word in the step's body or its Givens' bodies; `_ExampleWords` indexes examples by lower-cased words.
- Replace with: the example a step's code takes by identifier (its fixture import or argument), or a markdown link from the step to the example's row.
- Specs: `cdd_guidance/practices/stories/model/example_observations_spec.py`, `modelled_areas_spec.py`.

**A4. `cdd_guidance/practices/clean_engineering/reading/node_evidence.py:82-91` and `:32-47`, `CodeNodeTypes.links` and `NodeEvidence`; `cdd_guidance/practices/bdd/model/graph_reading.py:63-67`, `BddNodeTypes.links`**
- Links: operation to operation (`invokes`), class to class (`dependsOn`), member to class (`hasType`, `returnType`); BDD observation to member (`invokes`) and to example (`demonstrates`).
- How it matches: `re.search(\bname\b)` over the source text or the type hint; `dependsOn` by the target's name in the owner's collaborator names.
- Replace with: the edges `CodeRead`, `CallLinks` and the BDD reading already record by code reach in the file (*CodeFile*).
- Specs: through A1.

**A5. `harness/graph/same_nodes.py:26-31` and `:60-61`, `same_node` and `SameNodes._named`**
- Links: a node written in one format to the same node written in another (render keeps what only the file held; story test stories merged into the map; DDD described blocks to code blocks).
- How it matches: when either side carries no identity, `one.name.strip() == other.name.strip()`, and the matched node then takes the other's identity.
- Replace with: identity only; a node with no identity gets one written (`story-map.give_identities`) before it can be joined.
- Specs: `harness/graph/same_nodes_spec.py`; callers in `story_map.py`, `ddd/reading/graph_reading.py`, `stories/model/markdown/nodes.py`, `scenario_parts.py`, `project_story_files.py`.

**A6. `harness/graph/model_node.py:149-153`, `_RecordedList._match`**
- Links: a child model object of one format to the child of the same list in another (`translate_from` on a list reconcile).
- How it matches: first child of the same name, else the same place in the list.
- Replace with: identity, then place.
- Specs: `harness/graph/model_node_spec.py`.

**A7. `cdd_guidance/practices/stories/model/graph_reading.py:617-628`, `StoryCodeLinks._link_example`**
- Links: example to class (`demonstrates`, `demonstratedThrough`) and example to property (`retrievedUsing`).
- How it matches: `class_node.name in` the example's `source_names`, `prop.name in` its `source_reads`, over every class and property on the graph, with no file or import scope.
- Replace with: the classes the example's code builds or imports, resolved by the example file's own imports (*CodeFile*), as `_can_call` does for steps.
- Specs: `cdd_guidance/practices/stories/model/story_map_spec.py`, `modelled_areas_spec.py`, `harness/graph/graph_spec.py`.

**A8. `cdd_guidance/practices/stories/model/graph_reading.py:281-291`, `StoriesReading._realizations_of`**
- Links: scenario to the realization document that realizes it.
- How it matches: a line `### Scenario: <scenario name>` in a realization document near the scenario's file.
- Replace with: a link from the realization heading to the scenario's anchor, or the scenario's identity on the heading.
- Specs: none found by name; the realization behaviour is exercised in `cdd_guidance/practices/stories/model/realization_links_spec.py`.

**A9. `cdd_guidance/practices/stories/model/term_links.py:147-152`, `TermLinks._named_after`**
- Links: example to class (`demonstrates`), for an example "written straight after a linked term".
- How it matches: the words after the term link, case-folded, `startswith` the example's name with underscores as spaces.
- Replace with: a link to the example's row (or its identity) written after the term, as table headings already link (`_link_row`).
- Specs: `cdd_guidance/practices/stories/model/term_links_spec.py`.

**A10. `cdd_guidance/practices/ddd/model/nodes.py:691-702`, `DomainModel.aggregate_reached_by` and `_same_name`**
- Links: integration to the aggregate it reaches (context mappings, drawn maps, replaced documents).
- How it matches: context, aggregate and entity names compared `strip().lower()`; with no context, any aggregate of that name.
- Replace with: the markdown link the integration writes to the aggregate's heading.
- Specs: `cdd_guidance/practices/ddd/model/whiteboard/whiteboard_bounded_context_map_spec.py`, `ddd/reading/graph_reading_spec.py`. Callers: `ddd/reading/graph_reading.py:1141`, `ddd/model/drawn/drawn_map.py:153`, `ddd/model/markdown/replaced_document.py:58`.

**A11. `cdd_guidance/practices/ddd/reading/graph_reading.py:753-756` with `ddd/model/stereotypes.py:61-66`, `_link_kept_root` and `root_kept_by`**
- Links: repository to the root it keeps (`accesses`).
- How it matches: the root's name is the repository's class name with `Repository` cut off, then the nearest block of that name.
- Replace with: the type the repository's operations take or return, resolved in its file, or a link its card writes.
- Specs: `cdd_guidance/practices/ddd/reading/graph_reading_spec.py`, `ddd/model/markdown/class_cards_spec.py`, `harness/graph/graph_spec.py`, `harness/graph/graph_worker_heavy_spec.py`.

**A12. `cdd_guidance/practices/ddd/reading/graph_reading.py:758-765` and `:852-866`, `_link_foreign_roots` and `_NamedBlocks.nearest`**
- Links: entity root to another root (`associates`).
- How it matches: a `// foreign Name` comment or an integration's target name, looked up among every block of that name, nearest by file, language and folder.
- Replace with: the type the field holds, resolved in the file, or a link in the comment.
- Specs: `ddd/reading/graph_reading_spec.py`.

**A13. `cdd_guidance/practices/ddd/reading/graph_reading.py:800-817`, `_link_sides` and `_context_a_side_names`**
- Links: context mapping to its two aggregates; a side to its bounded context.
- How it matches: aggregate by `Name(name).snake` against every aggregate's snake name; context by `node.name == part`.
- Replace with: the links a context's file writes to the aggregate (already tried first via `_links.aggregate_named`, which itself looks up by name inside the link set), and nothing when there is none.
- Specs: `ddd/reading/graph_reading_spec.py`.

**A14. `cdd_guidance/practices/ddd/reading/graph_reading.py:1014-1019`, `_DescribedDomain._context_of`**
- Links: an aggregate a document describes to its bounded context (`owns`, `belongsTo`).
- How it matches: the context whose `name ==` the heading's context name.
- Replace with: the folder the document sits in, or a link to the context's heading.
- Specs: `ddd/reading/graph_reading_spec.py`.

**A15. `cdd_guidance/practices/ddd/reading/graph_reading.py:1048-1057`, `_held_aggregate`**
- Links: a document's aggregate section to the aggregate a code folder holds (they become one node).
- How it matches: `Name(node.name).snake == Name(name).snake`.
- Replace with: a link from the section to the folder, or the identity the section carries.
- Specs: `ddd/reading/graph_reading_spec.py`, `ddd/reading/ddd_model_files_spec.py`.

**A16. `cdd_guidance/practices/ddd/reading/graph_reading.py:1075-1080`, `_declared_block`**
- Links: a class card in a document to the building block code declares (one node).
- How it matches: `same_node` (A5), name when either lacks an identity.
- Replace with: identity.
- Specs: `ddd/reading/class_card_facts_spec.py`, `ddd/reading/graph_reading_spec.py`.

**A17. `cdd_guidance/practices/ddd/reading/graph_reading.py:1114-1133`, `_named_in_card` and `_relate_blocks`**
- Links: described block to described block (`dependsOn`).
- How it matches: whole words of property types, return types, callee prefixes and bases (`_TYPE_WORD`) looked up in `by_name` across every document.
- Replace with: the links the card writes on its relationships, or the class its type resolves to in its own document.
- Specs: `ddd/reading/graph_reading_spec.py`.

**A18. `cdd_guidance/practices/clean_engineering/reading/code_read.py:250-263`, `ClassDescriptions._code_of` and `_declared_under`; `:443-447` `ClassJoins._join_member`; `:460-471` `_join_concepts`; `:475-480` `_constructor_named`**
- Links: a class a model document describes to the class code declares (one node), and each described member and concept to the code's.
- How it matches: `node.name == name` under the document's folder; members by `declared.get(member.name)`; a member named like its class is taken as the constructor; concepts by name.
- Replace with: a link from the card to the code file (or the code class's identity on the card); members inside that joined class may then join by name, as `join-nodes-by-identity` allows.
- Specs: `cdd_guidance/practices/clean_engineering/reading/graph_class_model_spec.py`, `class_concepts_spec.py`, `graph_reading_spec.py`.

**A19. `cdd_guidance/practices/clean_engineering/reading/call_links.py:225-238`, `CallLinks._link_model_call`**
- Links: model-document operation to operation (`invokes`) and its class to another class (`dependsOn`, `looked up by name`).
- How it matches: the callee text `Class.operation(` split, then `operations[(owner, member)]` and `classes[owner]` across the graph by name.
- Replace with: a link the operation's card writes to the called class's heading, as Stories realizations follow term links.
- Specs: `cdd_guidance/practices/clean_engineering/reading/class_edges_spec.py`.

**A20. `cdd_guidance/practices/clean_engineering/model/diagram/class_view.py:248-261`, `ClassView._operation_arrow`**
- Links: class box to class box in a drawn class diagram (a dependency arrow).
- How it matches: `re.search(\bClassName\b)` in another class's operation signature; callee prefix resolved by `resolve_target` by name.
- Replace with: draw the `dependsOn` and `invokes` edges the graph holds.
- Specs: none found by name; the drawio class-model round-trip specs draw it.

### Tenon: story map readers, writers, identities, and board comments

**A21. `cdd_guidance/practices/stories/model/story_map.py:1838-1853` and `:1813`, `_same_scenario`, `_outline_words`, `_words_of`; `:1822-1830` `_same_named`**
- Links: a story test's scenario to the markdown scenario it writes again (merged into one), and the story test's story to the map's story.
- How it matches: scenario names compared after markup is stripped, case-folded and spaces collapsed; outlines with placeholders blanked; stories by `same_node` (name when no identity).
- Replace with: the identity the story test's scenario carries, or a link from it to the scenario's anchor.
- Specs: `cdd_guidance/practices/stories/model/outline_code_examples_spec.py`, `story_map_spec.py`.

**A22. `cdd_guidance/practices/stories/model/story_map.py:800-815`, `_paired_steps`**
- Links: a markdown step to the story-test step that is its code.
- How it matches: `_words_of(code.text) == _words_of(step.text)`, else place.
- Replace with: the step's identity, then place.
- Specs: `outline_code_examples_spec.py`, `story_map_spec.py`.

**A23. `cdd_guidance/practices/stories/model/story_labels.py:41-64` and `:119-160`, `StoryLabels.named_by`, `labelled`, `_says`, `_begins`; `story_tree.py:260-266` `nodes_labelled`**
- Links: a person's comment on a design canvas row to the story, scenario, epic, example or step it is about.
- How it matches: when the anchor is not a key, its plain words compared with each node's name or step text, a label cut short with `…` matching every node that begins with it, placeholders matching any value.
- Replace with: the canvas writes each row's node id (or identity) into the anchor, and the comment follows it.
- Specs: `cdd_guidance/actions/render/render_board_comment_spec.py`, `render_spec.py`.

**A24. `cdd_guidance/actions/render/canvas_comment.py:87-90` and `:141`, `PublishedSteps.named_by` (uses `ShownSteps`)**
- Links: a comment to the published step it is about.
- How it matches: the step's text, plain words, as A23.
- Replace with: the node id the published canvas holds for the row.
- Specs: `render_board_comment_spec.py`.

**A25. `cdd_guidance/practices/stories/model/story_tree.py:155-158`, `scenarios_named`, used by `slice_links.py:119` and `scenario_written`**
- Links: an old link's scenario to the scenario now on the graph.
- How it matches: `node.name == name`, in any file when the old file is gone.
- Replace with: the scenario's identity.
- Specs: through A33.

### Lathe: UX practice readings and the design canvas

**A26. `cdd_guidance/practices/ux/model/graph_reading.py:452-472`, `_DomainTermLinks.link` and `_class_named`**
- Links: screen to domain class (`domainTerms`, both ways).
- How it matches: each `domain_terms` word compared `node.name == term` with every DDD class, else every Clean Engineering class.
- Replace with: a markdown link from the screen's term to the class's heading, as Stories steps link terms (*ModelHeadings*).
- Specs: `cdd_guidance/practices/ux/model/graph_reading_spec.py`, `ux/model/html/html_ux_map_spec.py`.

**A27. `cdd_guidance/practices/ux/model/graph_reading.py:488-507` with `stories/model/story_tree.py:238-240`, `_StoryDemoControlLinks._steps_reading` and `StoryTree.steps_saying`**
- Links: Story Demo control to the story steps it runs (`storySteps`, `runBy`).
- How it matches: each of the control's `story_step_labels` compared `step_text == label` with every step.
- Replace with: a link (key with a target, or identity) to each step, as `_ServedStoryLinks` follows.
- Specs: `cdd_guidance/practices/ux/model/story_demo_control_spec.py`, `graph_reading_spec.py`, `json/json_ux_map_spec.py`, `cdd_guidance/actions/validate/checked_graph_spec.py`, `validate_practices_heavy_spec.py`.

**A28. `cdd_guidance/practices/ux/model/graph_reading.py:513-528`, `_StoryDemoControlLinks._property_at`**
- Links: control to the property its bound field shows (`boundField`).
- How it matches: path `book.title` split; property `name ==` last part and owner name with underscores removed and case-folded `==` the part before.
- Replace with: a link to the property's heading or its code identity.
- Specs: `story_demo_control_spec.py`, `graph_reading_spec.py`.

**A29. `cdd_guidance/practices/ux/model/story_link.py:88-94` with `stories/model/story_tree.py:242-258`, `StoryLink.found_in` and `StoryTree.key_of`, `nodes_keyed`**
- Links: screen or control to the story, scenario or step it serves (`showsStory` and the rest, `shownOn`), when the link is written as a key with no target.
- How it matches: the key is `Story name › Scenario name › step text`, built from names and compared with each node's key.
- Replace with: require a target (file and anchor) or an identity on every served link.
- Specs: `cdd_guidance/practices/ux/model/story_link_spec.py`, `graph_reading_spec.py`.

**A30. `cdd_guidance/practices/ux/model/graph_reading.py:433-438`, `_ServedStoryLinks._state_facts`**
- Links: a step's shown state to the example row it is for (row node id kept on the edge).
- How it matches: `rows[name]` by the row's name among the scenario's examples.
- Replace with: the row's identity or node id in the kept state.
- Specs: `graph_reading_spec.py`.

**A31. `cdd_guidance/practices/ux/model/claude_design/story_canvas_graph.py:70-77`, `StoryCanvasGraph.shown_on`**
- Links: a story map part on the canvas to the UX map screen object it is shown on.
- How it matches: the graph screen's name, then `screen.name == name` among the canvas's UX map screens.
- Replace with: the screen's identity or node id.
- Specs: `ux/model/graph_reading_spec.py`, `stories/model/scenario_layouts_spec.py`, `claude_design/story_canvas_spec.py`.

**A32. `cdd_guidance/practices/ux/model/claude_design/story_canvas.py:247-252`, `_stories_shown_on`**
- Links: a canvas artboard to the screens it prototypes, and so to the stories.
- How it matches: `Path(screen.prototype).name == Path(name).name`, the file's base name only.
- Replace with: the whole path the screen's `prototype` fact writes.
- Specs: `claude_design/story_canvas_spec.py`.

**A33. `cdd_guidance/practices/ux/model/slice_links.py:96-126`, `StepMatch.step_for`, `_written_with_its_words`, `_step_with_words`**
- Links: a UX map link (or a canvas comment anchor) kept under an old step id to the step now on the graph (re-linked).
- How it matches: after identity, the step "still written with its old words" in the scenario of the same name, in any file when the file moved.
- Replace with: identity alone; a link with no identity is kept stale and reported.
- Specs: `cdd_guidance/practices/ux/model/graph_slice_spec.py`, `claude_design/project_story_canvas_spec.py`.

**A34. `cdd_guidance/practices/ux/model/claude_design/screen_walk.py:315-317`, `ScreenWalk._scenario_in`**
- Links: an explorer scenario to the model scenario it walks.
- How it matches: story by name in a dict, scenario by `own.name == scenario.name`.
- Replace with: the scenario's node id, which the explorer data can carry.
- Specs: `claude_design/screen_walk_spec.py`, `screen_walk_heavy_spec.py`, `cdd_guidance/actions/render/render_spec.py`.

**A35. `cdd_guidance/practices/ux/model/claude_design/canvas_explorer.py:100-115`, `_column_of` and `_letters`**
- Links: an outline placeholder (`row.idNationality.example`) to the example table column it fills.
- How it matches: letters and digits only, lower-cased (`idNationality` is the column `ID nationality`).
- Replace with: the column the story test's own example rows name (the key the row's object uses), read with the example.
- Specs: `claude_design/screen_walk_spec.py`, `project_story_canvas_spec.py`, `choose_lines_explorer_spec.py`, `bookshop_explorer_spec.py`.

**A36. `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html:645-656`, `goToStory`**
- Links: a screen's "go to" request to the story, scenario, outline row and step group the explorer opens.
- How it matches: `s.n === name`, `sc.n === scenario`, outline rows `r.name === scenario`, and step groups whose text line `=== step` or `startsWith(step)`.
- Replace with: node ids passed by the screen (the story canvas already knows them), matched by id.
- Specs: `claude_design/story_explorer_heavy_spec.py`, `claude_design/story_canvas_spec.py`.

**A37. `cdd_guidance/practices/ux/story-demo/control.js:117-122`, `story-demo-frame.js:27-30`, `screen-tree.js:330-333`, `matchesStep`, `controlFor`, `_isCurrentStep`**
- Links: Story Demo step to the control that runs it and to the tree row shown as current.
- How it matches: `kind === kind && label === label`.
- Replace with: the step's node id on both sides.
- Specs: `cdd_guidance/practices/ux/story-demo/story-demo.spec.js`, `screen-tree.spec.js`.

### Rivet: the story explorer's class boxes and their example filtering

**A38. `cdd_guidance/practices/ux/model/claude_design/class_cards.py:131-140`, `ClassCards._linked`, shown by `explorer.dc.html:309-330` `termParts` (with `once` false)**
- Links: a class box's text to the box of each class its class works with (a clickable term).
- How it matches: the target comes from the graph's association edges, but where it opens is every case-insensitive whole-word occurrence of the class's name in the box's description and member lines.
- Replace with: link only what the class's own lines link (a member typed by the class, a description that writes a link to the class's heading), each to the edge's class.
- Specs: `claude_design/class_cards_spec.py`, `example_tables_spec.py`.

**A39. `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html:289-298` and `:603-608`, `wordsOf`, `memberName`, `inScope`**
- Links: a step (or scope) to the class members it uses, for the filter that shows only those members.
- How it matches: the lower-cased words of the steps' text, realizations and example columns, compared with the member's name lower-cased.
- Replace with: the members the steps' `invokes` and `retrievedUsing` edges reach, and the columns their example headings link (`demonstratedThrough` facts).
- Specs: `claude_design/story_explorer_heavy_spec.py`.

**A40. `cdd_guidance/practices/ux/model/claude_design/explorer.dc.html:584-593`, `examplesOf` scope filter**
- Links: a scenario or step to the example rows shown for it.
- How it matches: `table[i].t === scenario name` and `table[i].n === label` (row label).
- Replace with: the scenario's `examples` edges and the row ids the explorer data already holds.
- Specs: `claude_design/example_tables_spec.py`, `story_explorer_heavy_spec.py`.

### Gimlet: the UX map's format readers

**A41. `cdd_guidance/practices/ux/model/json/nodes.py:312-319` with `ux_map.py:395-399`, `JsonUxMap.screen_referenced` and `UxMap.find_screen` (known)**
- Links: an interaction's destination, a chrome screen, a transition's two screens and a nav component's destinations to their screens.
- How it matches: identity when the record has one, else `screen.name == name`.
- Replace with: identity only; an old `ux.json` with names is given identities once and saved.
- Specs: `cdd_guidance/practices/ux/model/json/json_ux_map_spec.py`.

**A42. `cdd_guidance/practices/ux/model/drawio/nodes.py:409-414`, `DrawioNavComponent.from_note`**
- Links: a nav component to the screens it reaches.
- How it matches: each name listed under `destinations:` in the note, `screens[name]` by name.
- Replace with: drawn edges from the note to the screen cells, or the screens' identities in the note.
- Specs: the UX drawio round trip (`format_trip_spec.py`).

### No owner: the LERN pattern's graph overlay

**A43. `cdd_guidance/patterns/lern_domain_driven/graph_overlay.py:162-174`, `_parent_story_scope`**
- Links: a story test file node to its epic (`owns`).
- How it matches: when no epic's folder holds the file, the epic whose name with `_` as `-` equals the file's folder name.
- Replace with: the folder an epic's file is in, else no parent.
- Specs: `cdd_guidance/patterns/lern_domain_driven/practices/stories/rules/screen_story_rule_spec.py`.

**A44. `cdd_guidance/patterns/lern_domain_driven/graph_overlay.py:190-200`, `_record_screen_stories` and `_story_key`**
- Links: a Playwright spec to the story it drives (recorded as the story's `has_screen_story` fact).
- How it matches: the describe's name and the story's name, lower-cased with spaces collapsed.
- Replace with: the story test's own import or link of the story (its story file or identity).
- Specs: `screen_story_rule_spec.py`.

## Part B. Code identifiers resolved by name, by guess, or by a regular expression over the whole text

**B1. Forge. `cdd_guidance/practices/clean_engineering/reading/call_links.py:176-181` with `code_file.py:181` and `:304-306`, `JOINED_BY_A_GUESS`.** Operation to operation (`invokes`) when the receiver's class is unknown and "one class in reach declares the name". The edge is marked `joined: by a guess`, but it is still made. Replace with: no edge when the receiver's class is not known. Specs: `clean_engineering/reading/class_edges_spec.py`.

**B2. Forge. `cdd_guidance/practices/stories/model/graph_reading.py:563-600`, `StoryCodeLinks._link_step`, `_of_known_receiver`, `_classes_built_for`, `_functions_called`.** Step to operation (`invokes`), epic to module (`uses`). Calls are found by regex over the step body (`_MEMBER_CALL`, `_FUNCTION_CALL`), members by `code_index.members_named(name)`, limited to files the story file imports; when several classes declare the name, the receiver's class is found by a regex for `receiver = ClassName(` in the file text. Replace with: the story file's parsed code reach (*CodeFile*), as Clean Engineering resolves calls. Specs: `stories/model/story_test_behaviours_spec.py`.

**B3. Forge. `cdd_guidance/practices/stories/model/realization_links.py:92-107`, `LinkedModel._operations_called_by`.** Step to model operation (`invokes`) from a realization's `receiver.operation(` text: operation by name inside the classes the step's term links reach, or "the one linked class that declares it". Scoped by explicit links, so closest to allowed; the fallback is a guess. Specs: `stories/model/realization_links_spec.py`.

**B4. Forge. `cdd_guidance/practices/clean_engineering/reading/code_read.py:397-412`, `ClassNodes._names_in`.** Member to class (`hasType`, `dependsOn`): class names found in a type hint by regex, resolved through the file's own declared or imported classes (`class_named`). Within identity, except that a name not a plain word is matched as a substring regex. Specs: `clean_engineering/reading/graph_reading_spec.py`, `code_file_spec.py`.

**B5. Forge. `harness/graph/graph.py:181-196`, `NodeSource.align_to_example_export`.** Example node to its fixture's lines: the first TypeScript file under the root with `function <name>` or `export const <name>`. Replace with: the file the story test imports the example from. Specs: `stories/model/story_map_spec.py` (TypeScript examples).

**B6. Forge. `cdd_guidance/practices/stories/model/step_lines.py:63-68`, `StepFile.line_naming`.** Not a link itself: the line an edge keeps as `named_on` is the first line of the step that holds `\bname\b`. Listed because every edge above shows the person that line.

**B7. Tenon. `cdd_guidance/practices/stories/model/code_story_map.py:203-208` and `:358-363`, `CodeScenario.read` and `_fill`.** Scenario and background to the examples they use: `re.search(\bname\b)` over the scenario's whole body. Replace with: the identifiers the parsed body uses. Specs: `stories/model/outline_code_examples_spec.py`, the code story map specs.

**B8. Tenon. `cdd_guidance/practices/stories/model/python/shared_story_file.py:164-167`, `_scenario`.** Scenario to examples: `\bname_used\b` over the scenario function's code text. Replace with: the names the function's AST reads. Specs: the Python shared story file specs (`python/*_spec.py`).

## Part C. Looked at and left out

- Keyword parsing (Given/When/Then, headings like `Scenario:` and `Background`), file suffixes, CLI arguments (`drawio_ux.mjs` screen names given on the command line), and fixture or test helpers.
- `harness/graph/document_links.py`: follows markdown links to headings; explicit.
- `term_links.py` `ModelHeadings` and `TermLinks._link_step`, `_link_row`: follow markdown links to headings; explicit.
- `space/kanban/**` and the board's TypeScript: tickets, columns and stages found by their names; these are board objects whose name is their key, not knowledge graph nodes. `space/session/**`: no graph node links found. `tools/**`: robot names in the prompt queue, not graph nodes.
- `cdd_guidance/practices/*/rules/**`: rules that read words to judge a node (for example `stories/rules/scenarios.py:479`) make no edge.
- `harness/guidance/kept_drawing.py:130-150`: a render keeping drawing cells decides a cell was "drawn again" when its words match another cell; it keeps or drops cells of a file, it links no nodes.
- `story_recording.py:362-375` `background_span`: finds a background's heading line by its name; it places a line, links nothing.
- `same_named` counting in `story_canvas.source_key` and `StepId` keys: names used to build a key, not to find a node.
- `cdd_guidance/patterns/oss_portal_domain_driven/**`: left out of clean engineering judging by the person's standing rule.

No failing test was seen; none was run.

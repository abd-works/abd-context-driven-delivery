# Actions, catalog, patterns — deviations

Round 2, ticket every-view-reads-the-knowledge-graph, 2026-12-02. Read from the code on branch `every-view-reads-the-knowledge-graph`; nothing was run. Line numbers are from that tree. Out of scope and not judged: the story explorer (`project_story_canvas.py`, `class_cards.py`, `ux/story-demo/*`), `.retired/`, `.sessions/`, `oss_portal_domain_driven`. The Stories/CE/DDD/UX/BDD folders inside `lern_domain_driven/practices` belong to another auditor.

Rules: **Access** (read through the graph or the practice object model that wraps it), **Render** (output rendered from model objects in the model's shape), **Edit** (edit at the node's Source, through the model), **Proprietary data** (another serialization only as a straight port).

## The root cause most deviations share

Three mechanisms sit underneath almost every finding below. Fixing them clears most of the list.

1. **File → practice/fidelity by declared-path glob, not by graph node.** `DeclaredOutputs.includes` / `file_name_beside` (`harness/guidance/declared_outputs.py:209-224`) and `WrittenFiles.files()` / `saved_beside` (`space/session/practices/practice_session_output.py:545,596`) decide which files a fidelity has, where its other formats sit, and which fidelity a file belongs to. They do this by matching path patterns and naming conventions. Render, validate, generate, format alignment, board-comment answers and the project approach page all ask these instead of asking the graph which nodes a practice/fidelity holds and where (`Node.source`).
2. **Render reparses the source files through the format adapter, not the graph.** `PracticeFormats.read` (`harness/guidance/practice_formats.py:428-432`) joins the text of the named files and `parse`s it again (`:468-476`). `_code_of` (`:516-524`) globs `**/*{ext}` under the work root. So every render builds a second model, parallel to the graph's reading of the same files. In that model, file boundaries and `Source` lines are lost.
3. **Formats are separate sources with no shared identity.** *(Corrected by the person, 2026-12-02.)* Each format of a fidelity is its own editable file, and that is by design: formats are worked on at different times, then one is rendered onto another. What is wrong is how a thing in one format is known to be the same thing in another. Today it is by name, heading text, line text, cell words or a hash of the name: the drawing's hidden copy of the markdown (`document_kept_in`, `harness/drawio/drawio.py:277`, `harness/whiteboard/whiteboard.py:696`), `KeptDocument` text and cell merges, Format Alignment's `(type, name)` node keys. So a rename looks like a delete plus an add, and two nodes that are one thing are not known to be one. Every format should carry the node's identity so the graph knows two instances are the same source.

## Coverage

| Action / generator | Find input | Read | Write | Verdict |
|---|---|---|---|---|
| render.render (files) | paths given; folder via `files_read_from` rglob | format adapter reparse (`practice_formats.read`) | declared-name placement, text/regex merge | **Deviates** (A, R, E, P) |
| render.render (saved graph) | `graph.json` path | `SavedGraph` | declared `{scope}` path | Mostly consistent (placement only) |
| render → claude_design | fidelity root `design-canvas/` | adapter | canvas version files | Consistent for placement; inherits the reparse |
| render.answer_board_comment (whiteboard) | glob `**/*.whiteboard`, read each board field | file text | instructs agent to edit the source by declared name | **Deviates** (A, E) |
| render.answer_board_comment (canvas) | glob `**/design-canvas/versions.json`; graph `StoryTree`/`ShownPlaces` | graph for nodes; own regex for file/line | instructs edit at an own-found line | **Partly deviates** (A, E) |
| render.record_board | path given | `Whiteboard` model | `Whiteboard.published_to` | Consistent |
| render worker (`render_order`, `render_worker`) | request JSON | reparses files in worker | — | Plumbing; inherits the reparse |
| validate.validate | paths given, else declared-output folder walk | **graph** (refresh, `SavedGraph`) | markdown report + session-log synopsis | **Partly deviates** (A, P) |
| validate.create_rule | — | examples/templates text | agent | Consistent (instructions) |
| generate.generate | declared paths, `written.files()` | — (agent reads) | agent writes at declared paths | **Deviates** (A, E) |
| generate.generate_fixes_from_validate | report | — | agent fixes "every format" by hand | **Deviates** (E, P) |
| satisfy.satisfy | via validate | graph (validate) | agent, every format by hand | **Deviates** (E) |
| document.document | paths given | agent reads raw files | agent writes | **Deviates** (A, E) |
| sketch.* | glob `*-sketch.*`, `*-sketch.md` | raw text; "not a graph query" | own notation file | **Deviates** (A, P) |
| grill_context.* | `os.walk` for `*context*` / `.context/` | raw files | `grill-answers.md` append | **Deviates** (A, P) |
| iterate.iterate | via grill/generate | — | — | Inherits grill/generate |
| improvement.repair / verify_fix | asset path; violation = report path | report markdown | agent | **Deviates** (A) |
| diagnose.diagnose | — | — | — | Consistent (instructions only) |
| partition.* | glob `**/.context/*-segment.md`, walk up for `*-index.md` | own regex/YAML-in-comment parse | own index/segment schema | **Deviates** (A, P) |
| context_setup.* / context_index | external corpus/app | source docs | FAISS + `meta.json`, stub docs | Mostly out of model; stub docs deviate (P, A) |
| diagnostics.session_diagnostics | temp session | session log | `diagnostics.json` | Consistent (no guidance data) |
| align.diagnose_alignment / align_formats | declared globs + `_beside` naming | **graph** reading per file, after rendering the non-leading format | Render action | **Deviates** (A, P): finds partners by name and compares nodes by `(type, name)`, not by shared identity. Keeping formats separate and aligning them is by design (root cause 3) |
| align.CalloutAlignment | files from declared globs | graph edges vs Files-app regex callouts | — | **Partly deviates** (A) |
| catalog_generator (catalog pages) | `PRACTICE_CATALOGUE`, `ACTION_CATALOGUE` | raw `.md` sections → own regex `MarkdownHtml` | HTML | **Deviates** (R, P) |
| catalog_generator (examples) | `catalog-examples/` iterdir | own regex unwrap + regex folds | HTML/Monaco | **Deviates** (A, R, P) |
| catalog_generator (project approach) | `rglob` project + `declared.includes` | — | `project-approach-examples.json` | **Deviates** (A, P) |
| catalog_generator (approach copy) | `markdown/cdd-approach.md` | own `name: value` regex | HTML | **Deviates** (P) |
| `cdd_guidance/catalog/*.html` (static pages) | — | — | hand-kept HTML | **Deviates** (P) |
| guidance_actions (`GeneratedPatterns`, `PatternsFile`) | walk up for `.context/patterns.md` | own regex list | own markdown list | **Deviates** (A, P) |
| guidance (`PracticeGuidance`, rules, schema, stages) | own package files | guidance model's own loader | — | Consistent (this *is* the practice object model) |
| guidance `FormatTrip` | example path | line-by-line text compare | — | **Deviates** (P: sanctions lossy formats) |
| e2e_review (+ report) | glob `*/*/*/results.json` | step key text `Story › Scenario › n text` | own `Scenario` type, `story-map.html` | **Deviates** (A, R, P) |
| release (`cdd_version`, `project_version`, `test_runs`) | pyproject / test outputs | — | — | Consistent (no guidance data) |
| patterns: LERN overlay | graph aggregates, then folder globs by naming convention | regex on raw TS | facts and file nodes onto graph | **Partly deviates** (A) |
| patterns: cdd_web_domain_access facts | source text | regex + `ast` | facts | **Partly deviates** (A) |
| patterns: cdd_claude_mod, mern, domain_driven_stack | — | — | — | Consistent (guidance classes only) |
| patterns: templates (`{epicSlug}/…`) | none: copied by the agent | — | agent fills names by hand | **Deviates** (R) |

## Deviations

### Actions — render

**A-1 — Access + Proprietary data.** `harness/guidance/practice_formats.py:300-307,428-432,468-476`. *Now:* `RenderRequest.from_files` → `PracticeFormats.read` joins the files' text with `document_in` and `parse`s it with the format adapter. This makes a second model of what the graph already read, with no node ids and no per-file `Source`. *Should:* render from the graph's nodes for those files: the practice reading's model (`PracticeReading` / domain classes from the graph), or `return_nodes({paths})`. Then call the target adapter's `render` on that model. Parsing a file is the graph reading's job alone. GAP: a model object rebuilt from graph nodes is not available for every practice (today only BDD renders from a saved graph, `source_files.py:61-65`).

**A-2 — Access.** `harness/guidance/practice_formats.py:516-524` (`_code_of`). *Now:* when the content is guidance, it globs `{root}/**/*{LEAF_EXTENSION}` through `session_files.find` and reads every file of that extension into the code adapter. *Should:* read the code model from the CE graph nodes of the session (classes and operations with their `Source`).

**A-3 — Access.** `harness/guidance/documents.py:34-39` (`files_read_from`), used by `cdd_guidance/actions/render/source_files.py:111-113` and `document_in`. *Now:* a folder path is rglobbed and every text file's text is joined. *Should:* the folder narrows a node filter (`paths`) on the graph.

**A-4 — Access.** `harness/guidance/practice_formats.py:556-566` (`_folder_holding`) feeds `Written.folder`. *Now:* the adapter is handed a folder and finds linked files itself, as story map → story files and class → heading do (`StoryMapLinks`, `ClassModelLinks`, already listed in round 1). *Should:* links come from node `Source` and edges (`places`, `names`).

**A-5 — Access.** `cdd_guidance/actions/render/render.py:279-286` (`_file_published_to`). *Now:* globs `**/*.whiteboard` under the work root, reads each file and compares its board field. *Should:* look up the whiteboard file whose board fact is the address. GAP: whiteboard files and their `board` field are not graph nodes or facts.

**A-6 — Access.** `cdd_guidance/actions/render/render.py:288-292` (`_fidelity_drawing`, `declared.includes`). *Now:* file → fidelity by declared glob. *Should:* the fidelity of the nodes read from that file (node practice + `fidelity_read_at`).

**E-1 — Edit.** `cdd_guidance/actions/render/render.py:235-242`. *Now:* tells the agent to "Change {folder}{source}", the markdown file named by `declared.file_name_beside(relative, "markdown")`, a name derived from the whiteboard's own name. *Should:* name the nodes drawn on the board and their `Source` file and lines from the graph.

**A-7 — Access.** `cdd_guidance/actions/render/canvas_comment.py:54-64` (`canvas_published_at`). *Now:* globs `**/design-canvas/versions.json` across the work root (skipping `node_modules`) and reads each. *Should:* the UX practice's canvas versions as nodes or facts (GAP), or at least only the UX practice roots.

**E-2 — Edit + Access.** `cdd_guidance/actions/render/canvas_comment.py:147-168,185-219` (`_written_in`, `_story_file`, `_line_holding`, `_heading_line`, `_HEADING` `:26`, `_PLACEHOLDER` `:29`). *Now:* the node comes from the graph, but the file to change is found by walking `StoryMapFiles`. The story file is matched by letters-only name equality. The line is found by regexing headings and searching step words in the file text. *Should:* `node.source.file` + `node.source.start_line`, already used by the code branch at `:170-175`. GAP, if any: markdown scenario/step nodes must carry `Source` on the markdown file (and a second `Source` when a story test writes the same node again).

**E-3 — Edit.** `cdd_guidance/actions/render/rendered_file.py:89-111` (`RenderedSections._sections`, `_file_of`). *Now:* the rendered markdown is cut at `# ` headings. Each section is saved into the existing file whose text contains the line `# {heading}`, else into the declared path the heading text fills. *Should:* render one document per model node (module), saved at that node's `Source` file, else the declared place for a new node.

**E-4 — Edit + Proprietary data.** `cdd_guidance/actions/render/rendered_code.py:50,120-182` (`_BANNER`, `_sections`, `_section_file`, `_named_for_source`, `_beside_source`). *Now:* the code render emits one text with banner comments `# === Ordering · Cart ===`. That private intermediate format carries structure, and it is regexed back to cut the text into files. The file names come from banner words through `Name(...).snake` and declared paths. *Should:* the adapter renders one piece per model node (aggregate or module) and hands back node → text. Each piece is placed at the node's `Source` file when it exists, else at the declared path filled from the node's own fields (not from parsed banner text).

**E-5 — Edit + Access.** `cdd_guidance/actions/render/reshaped_code.py:37-43,…` (`CodeOutline`, `_PYTHON_MEMBER`, `_BRACE_CLASS`, `_BRACE_OPERATION`, `_PYTHON_PROPERTY`, `_BRACE_PROPERTY`). *Now:* the existing code file is re-outlined with its own regex/indent/brace parser to find classes, members and properties. Added members are inserted, removed ones marked, by line arithmetic. *Should:* the members and their line ranges come from the CE graph nodes for that file (`Source.start_line/end_line` of class/operation/property nodes). The edit lands at those ranges through the model. The own parser is a third reading of the code, after the graph and the adapter.

**E-6 — Edit + Proprietary data.** `cdd_guidance/actions/render/kept_document.py:51-141`. *Now:* the existing markdown, drawio or whiteboard is merged with the render by text lines (`ExistingText.lines_not_in`) and by cell/element ids and *words* (`_words_of`, "a cell saying the same words under another name"). Leftovers go under a "Kept from this file" heading. *Should:* layout is the only thing a drawing legitimately owns. The diff between the file and the model should be node-level (graph reading of the existing file vs the model), and content-only lines should not exist outside the model. Matching by words is a name-match association.

**P-1 — Proprietary data (identity).** `harness/drawio/drawio.py:277`, `harness/whiteboard/whiteboard.py:696`, used at `harness/guidance/practice_formats.py:445-463` (`document_kept_in`, `_document_drawn_from`, `keeping`). *Now:* a drawing or whiteboard carries a hidden copy of the markdown it was drawn from, so a render back restores words the drawing does not show, merged back by line and cell text. *Should (corrected 2026-12-02):* keeping words a drawing does not show is fine, since each format is its own source. The kept copy and each drawn element should carry the node's identity, so a render back matches by identity, not by text.

**E-7 — Edit.** `cdd_guidance/actions/render/rendered_file.py:139-158` (`from_sources`, `placement.name_beside`, `written.saved_beside`). *Now:* the target of a render into another format is named from the source's file name by declared patterns. *Should:* for an existing representation, the file whose graph reading holds the same nodes. GAP: no "rendered as" link between a node and its representation in other formats.

**A-8 — Access.** `cdd_guidance/actions/render/source_files.py:61-65,115-122`. *Now:* a `.json` path is a "saved graph" unless the fidelity reads json. The format is chosen by extension. This is acceptable plumbing, noted because a saved-graph render is the only render path that follows the rule. It should be the default, not the json special case.

### Actions — validate

**A-9 — Access.** `cdd_guidance/actions/validate/checked_fidelity.py:54-61,91-104` (`written_folders`, `_written_at`). *Now:* with no paths, the files to check come from declared paths. A `{module}` part is expanded by `iterdir` over the folder above. *Should:* the graph's nodes of that practice and fidelity, and their source files.

**A-10 — Access (identity).** `cdd_guidance/actions/validate/checked_fidelity.py:78-89` (`_declared_files`) and `checked_graph.py:139-147` (`_in_one_format`). *Now:* "checked format" vs "other format" files are told apart by declared paths, so mirrored findings can be dropped. *Should (corrected 2026-12-02):* each format is read on its own, so a node can appear once per format. The graph should know those instances are the same node (shared identity) and report one finding against the node, not drop mirrors by path.

**A-11 — Access.** `cdd_guidance/actions/validate/report_text.py:36,213-247` (`RulePlaces`, `_RULE_BULLET`). *Now:* to link a rule's text, it re-reads each practice `.md` and regexes rule bullets for the slug and line. *Should:* `Rule` carries its own source file and line from the guidance model, which already parsed the bullets (`harness/guidance/rule.py:111-116`). GAP: `Rule` has no source line.

**P-2 — Proprietary data.** `cdd_guidance/actions/validate/report_text.py:58-210` with `validate.py:113-117` (`_saved`). *Now:* graph violations are re-serialized as markdown (`- [X] **ERROR** **[graph rule]** - [file](abs#Lline): message`). The judge appends its judgment as free markdown to the same file. The board later regexes this back (`validation_judgment.py`, round 1). *Should:* the saved `violated` graph (`checked_graph.py:204-211`) stays the record. Judged findings are written as node violations on it. The markdown is a render of that record, never read back. GAP: judged findings are not node violations.

**P-3 — Proprietary data.** `cdd_guidance/actions/validate/validate.py:182-200` (`_log_graph_validation`). *Now:* writes `graph-rule {rule} {location}:{line}` synopsis lines into the session log, which the board reads as the fidelity's validate state. *Should:* the board reads the saved checked graph and the violation history. The log line holds a reference to it, not a copy.

### Actions — generate, satisfy, document, improvement

**A-12 — Access.** `cdd_guidance/actions/generate/generate.py:83-107` (`_earlier_render`, `_existing_files`). *Now:* "has the earlier fidelity a file in this format" comes from declared-path globs (`session_output.written.files()`). *Should:* graph nodes of the earlier fidelity, by file language.

**E-8 — Withdrawn (2026-12-02).** `cdd_guidance/actions/generate/generate.py:124-129,140-145`. Writing each format at its path is by design: formats are separate sources. What still applies: changes to existing content should go to the nodes' `Source` (from `return_nodes`), not to a path pattern.

**E-9 — Edit (reframed 2026-12-02).** `cdd_guidance/actions/generate/generate.py:151-156` (`generate_fixes_from_validate`), used by Satisfy (`satisfy.py:33`). *Now:* instructs fixes by hand "in every format of the fidelity … so they still mirror each other". *Should:* fix the format being worked on, at the violation node's `Source`, then render it onto the other formats, matched by node identity.

**E-10 — Edit.** `cdd_guidance/actions/satisfy/satisfy.py:34-37`. *Now:* the closing **Fixes** list is "file path and rule slug per change". *Should:* the node id and rule (the graph violation it closed), so the fix can be checked on the graph.

**A-13 — Access + Edit.** `cdd_guidance/actions/document/document.py:26-51`. *Now:* hands the agent raw paths to "scan" and write observed state. No graph nodes are given. *Should:* refresh the graph with the paths and hand the agent `return_nodes({paths, violations:true})`. The documented state is the graph's reading, and violations are flagged from the graph.

**A-14 — Access.** `cdd_guidance/actions/improvement/improvement.py:112-130`. *Now:* `violation` is "the rule name, or a path to the violation report" (the markdown of P-2). *Should:* a node id + rule from the saved graph's violations.

### Actions — sketch, grill, iterate, partition, context setup

**A-15 — Access.** `cdd_guidance/actions/sketch/sketch.py:122`. *Now:* the instruction says "Evaluate the sketch … as an AI check — not a graph query". *Should:* sketches are read by the practices' `sketch` adapters (`stories.py:23`, `ddd.py:24`, `clean_engineering.py:75`, `bdd.py:48`), so the sketch can be read into a graph and its rules run there. GAP: no graph reading reads `*-sketch.md`, and UX has no sketch adapter.

**P-4 — Proprietary data.** `cdd_guidance/actions/sketch/templates/sketch-template.md` (default notation), `sketch.py:54-64` (`find_template` globs `templates/*-sketch.*`), `harness/guidance/guidance.py:187-196`. *Now:* the fallback notation is free "thing / sub thing / operation" lines that map to no model type. *Should:* a sketch is the practice model at low detail, in the practice's own sketch format only, read by its adapter. Drop the untyped fallback.

**A-16 — Access.** `cdd_guidance/actions/sketch/sketch.py:85-97` (`list_sketches`, glob `*-sketch.md`). Lower severity. *Should:* sketch files as nodes or documents the graph knows of (GAP).

**A-17 — Access.** `cdd_guidance/actions/grill_context/grill_context.py:40-65` (`explore_context_files`, `os.walk`). *Now:* finds any file named `*context*` or under `.context/`, as JSON `{path, kind}`. Step 2 (`:114`) has the agent read module-context, segments and sketches raw. *Should:* `graph.inventory` / `return_nodes` for the modules and contexts the plan names (CE modules read `module-context.md` as Module nodes). Raw reads only for files no practice reads.

**P-5 — Proprietary data (minor).** `cdd_guidance/actions/grill_context/grill_context.py:77-88`. *Now:* `grill-answers.md` holds free `### heading` + body insights with no link to any node. *Should:* each answer names the node(s) it decides (node ids or links the graph reads as `names`), so later renders and validates can see it.

**P-6 — Proprietary data.** `cdd_guidance/actions/partition/partition_index.py:12-87`, `segment.py:9-27,…`, `partition_guidance.md`. *Now:* the partition index (`{subject}-index.md` with a `<!-- partition-config -->` YAML-in-HTML-comment block) and segments (`<!-- expected-entries -->` markers, ALL-CAPS header heuristics) form an own inventory of the practice's primary artifacts, regex-parsed. *Should:* the index's entries are the practice's scaffold nodes (epics, contexts, modules), read by the practice's reading, each with a link to its verbatim segment. GAP: no graph node for a source segment or a node → segment edge.

**A-18 — Access.** `cdd_guidance/actions/partition/partition.py:122-125` (`segment_files`, glob `**/.context/*-segment.md`) and `partition_index.py:43-56` (`near`, walks up for `*-index.md`). *Should:* the partition's own written list, or graph documents (GAP as P-6).

**P-7 — Proprietary data.** `cdd_guidance/context_setup/context_setup.py:224-252` (`capture_from_live_app` recipe). *Now:* has the agent write `tests/stubs/stub-focus-map.md` ("not Stories story-map.md"), `acceptance-criteria.md` and `domain-glossary.md` (domain term → fields). These are parallel Stories and DDD artifacts in their own shape. The stub inventory links stubs to "BDD step phrase references" by text. *Should:* the stub focus is a Stories story map slice, the glossary is DDD terms, and stubs link to step nodes via the graph.

**A-19 — Access.** `cdd_guidance/context_setup/context_setup.py:224,247` (`domain/{aggregate}/stubs/{system}/`). *Now:* the agent picks the aggregate from its own scan. *Should:* DDD Aggregate nodes from the graph.

### Format alignment (`cdd_guidance/align`)

**A-20 — Access.** `cdd_guidance/align/format_alignment.py:335-353,415-426,481-485` (`_documents`, `_beside`, `_code_formats_missing`, `_files_of`). *Now:* a fidelity's documents and their other-format partners are found from `written.files()` and `declared.file_name_beside` / `saved_beside`, by name. *Should:* nodes by practice/fidelity, and the file each node is read from.

**A-21 — Access (identity).** `cdd_guidance/align/format_alignment.py:387-397` (`_read`). *Now:* the non-leading file is first rendered into the leading format (`render_files(leading, …)`), then that text is read into a throwaway `DocumentGraph`, so its nodes carry no identity of their own. *Should (corrected 2026-12-02):* comparing formats is by design. Each format should be read into the graph as itself, and its nodes matched to the other format's by shared identity. GAP: no graph reading reads drawio or whiteboard files.

**P-8 — Proprietary data (identity).** `cdd_guidance/align/format_alignment.py:265-305` (`GraphDifference`, `GraphReading`), with `AlignmentGap.missing_nodes/missing_edges` `:121-132`. *Now:* nodes are reduced to `(type, name)` and edges to `(kind, "Type 'name'", "Type 'name'")` strings, so a rename reads as one node missing and one extra. *Should:* compare by the node identity both formats carry, and carry node ids / `Source` so a decide pass edits at the node.

**P-9 — Withdrawn (2026-12-02).** `format_alignment.py`, `render_result.py:21-49`. Formats as separate, separately editable sources, aligned by rendering one onto another, is the intended design. What remains is identity (P-8, A-21): alignment must know which nodes are the same across formats.

**A-22 — Access.** `cdd_guidance/align/callout_alignment.py:119-124` (`_callouts_of` → `session.file(file).callouts`). *Now:* compares the Files app's own regex link callouts (round 1, `session_file.py:36-40`) to graph edges. This flags drift between two truths. *Should:* callouts are rendered from edges. Then `callout_without_edge` / `edge_without_callout` cannot occur, and only `callout_target_missing` (a broken link in text) stays.

### Catalog (`harness/catalog_generator`, `cdd_guidance/catalog`)

**R-1 — Render.** `harness/catalog_generator/catalog_generator.py:255-262,342-356` and `catalog_practice.py:231-239` (`shared_markdown`). *Now:* practice and fidelity pages render the raw markdown sections (`practice.document.slice_heading`, `fidelity.section`) through the catalog's own regex converter `MarkdownHtml` (`markdown_html.py:7-25`). Examples are spliced in by regexing the HTML for `<hN>Overview</hN>` (`:350-353`). *Should:* render from the model's objects: `FidelityGuidance` overview, scaffold, guidance, `Rule` objects (slug, body, examples), default format, stage and companion. That gives the page the model's shape, and rules link to the `Rule` model rather than a heading scrape. `AGENTS.md` (`harness/catalog_generator/AGENTS.md`) codifies "Scrape that heading for the guidance body and its `default_format`". That line should change with the code.

**R-2 — Render.** `harness/catalog_generator/catalog_generator.py:408-418,438-453` (`ActionPage._guide`, `_overview`, `UtilityPage._module_card`). *Now:* action and utility pages find `{action}.md`, `{folder}.md` and `.context/module-context.md` by path convention, walking up candidate folders. *Should:* the action's guidance from `ACTION_CATALOGUE`, and the module's purpose from the CE Module node.

**P-10 — Proprietary data.** `harness/catalog_generator/catalog_generator.py:743-751,775`. *Now:* the `configure_project_approach` docstring hard-codes a practice × stage → artifact table, which duplicates `PRACTICE_CATALOGUE` / fidelity declarations and AGENTS.md. *Should:* generate the table from `CatalogPractice.board_fidelities`.

**A-23 — Access.** `harness/catalog_generator/project_approach.py:29-47,73-84` (`ExampleClassifier.place_of`, `ProjectFiles.discovered`). *Now:* rglobs the whole project and classifies each file by `declared.includes`. *Should:* graph nodes by practice and fidelity, with their files.

**P-11 — Proprietary data.** `harness/catalog_generator/project_approach.py:19,159-166` (`.context/project-approach-examples.json`, `{project, repo_url, examples: {practice: {stage: path}}}`). *Now:* an own mapping keyed by practice key and stage name, which `_fidelity_at` turns back into fidelities by name. *Should:* derive it from the graph. If a person's choice must be kept, key it by fidelity slug and node/file the graph knows.

**A-24 — Access + Render.** `harness/catalog_generator/catalog_examples.py:51-77` (`ExampleMarkdown._unwrapped`: `_DOMAIN_TERM_IN_CODE`, `_DOMAIN_TERM`, `_OPERATION_PARENTHESES`). *Now:* re-parses the Stories `++term++` and `*(*Type*.op)*` notation with its own regex to show prose. *Should:* render the example through the Stories markdown model (terms as `names` edges / step facts).

**A-25 — Access.** `harness/catalog_generator/source_folds.py:6-21,…` (`_STEP_LINE`, `_STORY_LINE`, `_SCENARIO_LINE`, `_CLASS_LINE`, `_METHOD_LINE`, `_OPEN_TYPE_NAMES = {"Customer","AccountCredentials"}`), `catalog_examples.py:46-47,247-255` (`_ROOT_CLASS_LINE = "export class Customer"`, story map by stem), `drawio_diagram.py:37-38`. *Now:* folds and the "root class" come from regex and hard-coded class names; the story map is recognised by file stem. *Should:* folds from graph node ranges (story/scenario/step, class/operation `Source`), the root from the DDD `AggregateRoot` / `EntityRoot` node, the kind from the node type.

**P-12 — Proprietary data.** `cdd_guidance/practices/{stories,ddd,ux}/catalog-examples/*` (`story_map.md`, `scenarios.md`, `acceptance_tests.ts`, `tactics.ts`, `*.drawio`, `*.png`, `mockup.html`) and the copies in `cdd_guidance/catalog/examples/`. *Now:* hand-kept example copies, beside each practice's `_examples/`, with PNG snapshots of drawings. They are not rendered from a model and drift. *Should:* the catalog shows each fidelity's declared worked example (`FidelityExample`, `harness/guidance/format_trip.py:64-98`) rendered in each format by Render. Images are produced by the render.

**P-13 — Proprietary data.** `harness/catalog_generator/markdown/cdd-approach.md` read by `approach_copy.py:12-14,53-140` (`_SETTING` `name: value` lines, `id:`, `items:`, `example:`, `shape:`, `scope_name:`). *Now:* a second description of the stages (titles, items, example filenames, scopes), parallel to `harness/guidance/stages.py:103` (`STAGES`) and root `.context/cdd-approach.md`. *Should:* stage data on `ApproachStage`. The copy file keeps only prose, keyed by stage name.

**P-14 — Proprietary data.** `cdd_guidance/catalog/cdd-code-is-context.html`, `paradise.html`, `paradise-workflow.html`, `cdd-product-engineering.html`, `cdd-iterate-and-learn.html`, `customer-discovery.html`, `devops.html`. *Now:* no generator writes them (no reference in `harness/catalog_generator/*.py`), so they are hand-kept HTML describing practices and stages. *Should:* generate them from the catalog model, or remove them.

**P-15 — Proprietary data (minor).** `harness/catalog_generator/catalog_practice.py:79-86,105-106` (`_CARD_DEFAULTS`, `catalog_card`: family, perspective, order, blurb, stage_examples). Display metadata dict on the practice class. Acceptable as view metadata, but `name`/`label` are derived separately from the practice key/name (`Name(practice_class.__name__)`). It should use the practice model's display name.

### Guidance framework (`harness/guidance`, `harness/guidance_actions`)

**P-16 — Withdrawn (2026-12-02).** `harness/guidance/format_trip.py:1-11` and `leaves_out:`. A format may show less than another, since each format is its own source. The trip should still check by node identity, not line text.

**A-26 — Access + Proprietary data.** `harness/guidance_actions/patterns_file.py:9-77` and `generated_patterns.py:24-36`. *Now:* the patterns content was generated with are recorded in `.context/patterns.md` (`- pattern: roles` lines, regexed back by `_ENTRY`), found by walking up the folders (`nearest`). Validate's overlay rules read it (`guidance_actions.py:579-588`). *Should:* a fact on the module/folder node (applied pattern + roles), written through the graph or session, and read with the node.

**A-27 — Access.** `harness/guidance/declared_outputs.py:209-224` (`includes`, `file_name_beside`, `file_beside`) with `space/session/practices/practice_session_output.py:545,596`. These are the mechanism behind A-6, A-9, A-12, A-20 and A-23 (root cause 1). Declared paths should only say where *new* output goes. Existing membership is the graph's.

### e2e review (`harness/e2e_review`)

**A-28 — Access + Proprietary data.** `harness/e2e_review/report/run.ts:33-36` (`StepRow.key` = `Story › Scenario › <n> <step text>`), `e2e_review.py:156-160` (step named `<epic>/<sub-epic>: <key>`). *Now:* steps are identified by a composed text key from Playwright titles, not by graph step node ids. Verdicts (`PairReview`, `Review`) are stored by that key. *Should:* key by the Stories step node id (or the story test's `runBy` node), so a renamed step keeps its history and the review links into the graph.

**R-3 — Render.** `harness/e2e_review/report/report.ts:20-21,47-123` (own `Step`, `Scenario {story, scenario, steps}`, `keyParts`, `storiesOf`, `story-map.html`). *Now:* rebuilds a story → scenario → step hierarchy by splitting the key text and renders its own story-map page. *Should:* render the hierarchy from the Stories nodes and attach run results to step nodes.

**A-29 — Access.** `harness/e2e_review/e2e_review.py:338,374` (glob `*/*/*/results.json`, `*/*/{run}`). Runs found by an epic/sub-epic folder layout. Acceptable as storage, but the epic/sub-epic come from folder names, not from the Stories nodes.

### Patterns (`cdd_guidance/patterns`)

**A-30 — Access.** `cdd_guidance/patterns/lern_domain_driven/graph_overlay.py:130-139` (`_tier_folders`) and `:27` (`_TIER_FILES`), `:198-210`. *Now:* adds `Aggregate`, `NodeRoot`, `ClientRoot`, `Route` and `JsonStore` file nodes by file-name convention (`{slug}-routes.ts`, `{slug}-node.ts`, …). *Should:* use the CE TypeScript nodes the graph already reads from those files, and tag them with the tier role as a fact. GAP: CE reading does not mark files and classes by tier.

**A-31 — Access.** `cdd_guidance/patterns/lern_domain_driven/graph_overlay.py:258-290` (`_other_node_files` glob `*-node.ts`, `_views` glob `*.tsx` + `_VIEW_EXPORT` regex `export function (\w+View)`). *Should:* CE function/class nodes from those files (names and exports from the code reading), not a regex.

**A-32 — Access.** `cdd_guidance/patterns/lern_domain_driven/graph_overlay.py:153-165` (`_parent_story_scope`: epic by folder name, `parent_name … == node.name`) and `:181-190` (`_record_screen_stories`: story matched to a Playwright `describe(` title by lower-cased name). *Should:* `places` / `runBy` edges from the Stories reading of the story test (round 1 notes the reading already merges tests onto stories).

**A-33 — Access.** `cdd_guidance/patterns/lern_domain_driven/fact_files.py:17-49,79-97,260-279` and `graph_overlay.py:86-99` (`setup_text` globbing test setup files). *Now:* every tier fact (request reads, store reads, raw file IO, route registrations, thrown errors, stubs, `itBehavesLike`, web path literals, unreset instances) is a regex over raw file text, with folders globbed. *Should:* where the CE TypeScript reading already holds the structure (functions, classes, imports, calls via `invokes`), read it from nodes. The rest becomes facts the CE reading records. GAP: CE TS reading lacks import/call/statement facts these rules need.

**A-34 — Access.** `cdd_guidance/patterns/cdd_web_domain_access/access_facts.py:12-18,83-87`. The same: regexes for imports, `extends …Adapter`, adapter file names, `@language_adapter(`, and `ast.parse` of the Python source for operation return types. *Should:* CE Python/TS nodes (operations with their return type, decorators, imports). GAP as A-33.

**R-4 — Render.** `cdd_guidance/patterns/lern_domain_driven/templates/{epicSlug}/…`, `tests/{epicSlug}/{subEpicSlug}/{snake}.*.ts`, and the same in `mern_domain_driven/templates`, `cdd_claude_mod/templates/{domain}`, `cdd_web_domain_access/templates/src`. *Now:* no code consumes these trees. The agent copies them and fills `{epicSlug}`, `{subEpicSlug}` and `{snake}` by hand from names it reads. *Should:* a pattern generator that renders the tree from the Stories epics/sub-epics/stories and DDD aggregates (node names through `Name`), at the declared paths, the way Render places code.

## Gaps in the graph these fixes need

| Missing | For |
|---|---|
| Model object rebuilt from graph nodes for every practice (not just BDD) | A-1, A-2, render default |
| Whiteboard files and their `board` field as nodes/facts | A-5 |
| Design canvas versions (published link) as UX nodes/facts | A-7 |
| Markdown `Source` for scenario/step nodes even when a story test re-writes them | E-2 |
| "Rendered as" link node → representation file per format | E-7, A-20 |
| Graph readings of drawio and whiteboard | A-21 |
| `Rule` source file and line | A-11 |
| Judged findings as node violations in the saved graph | P-2, A-14 |
| Sketch files read by the graph; UX sketch adapter | A-15, A-16 |
| Source-segment node and node → segment edge | P-6, A-18 |
| Applied pattern + roles fact on module/folder nodes | A-26 |
| Tier role fact; import/call/statement facts in the CE TS/Python readings | A-30, A-33, A-34 |
| Step node id carried into Playwright step results | A-28 |

## Checked and consistent

- `render.record_board` (`render.py:298-307`): edits the whiteboard file's own board field through the `Whiteboard` model, at the path given.
- Render to a saved graph (`render.py:163-165`, `rendered_file.py:160-174`): reads `SavedGraph`, places by `scope_name`.
- `RenderedCanvas` (`rendered_canvas.py`): writes into the version folder; refuses files its adapter did not write.
- `render_result.py`: result data classes (fields only).
- `render_order.py` / `render_worker.py`: process plumbing. It inherits A-1, but adds nothing of its own.
- `CanvasComment.named`, `_kind_of`, `_label_of`, `_under`, `_code_file` and `ShownPlaces` (`canvas_comment.py:80-145,170-175`): read nodes, facts and edges from the graph.
- Validate's graph path: `CheckedGraph._built_at`, `found`, `_on_session_stories`, `_nodes_written_in_paths`, `save_at`, `accepted` (`checked_graph.py`): refresh the session graph and read `SavedGraph` violations by node.
- `validate._rule_named`, `create_rule`: guidance model.
- `diagnose.diagnose`: instructions only.
- `iterate.iterate`, `mark_iterate_round`: compose grill and generate. Their only deviations are inherited.
- `improvement.verify_fix`: instructions only.
- `partition._guidance_to_index_by`: reads the fidelity's `scaffold` from the guidance model.
- `context_index` (FAISS embed/search/ask), `context_setup.convert`, `StructureNote`, `live_app_capture` scout/smoke: external corpus and app capture, not guidance representations.
- `cdd_guidance/diagnostics/session_diagnostics.py`, `session_probe.py`: probe a temp session's log through the log reader.
- `align.CalloutAlignment._read_graph` (`callout_alignment.py:97-112`): loads files into the session graph and reads edges and `SavedNode` ranges. Only its callout input deviates (A-22).
- `CatalogPractice` (`catalog_practice.py`): built on `PRACTICE_CATALOGUE` `PracticeGuidance`, fidelities, skills from the installer, `language_of` via practice formats.
- `LifecycleAction` / `Utility` (`catalog_generator.py:63-136`): `ACTION_CATALOGUE` and the installer's toolset classes.
- `StageColumns` (`stage_columns.py`): from `STAGES`.
- `harness/guidance` core (`guidance.py`, `rule.py`, `schema.py`, `stages.py`, `practice_catalogue.py`, `action_catalogue.py`, `practice_supplement.py`, `working_set.py`): this is the practice object model loading its own package. Its globs of `templates/*-sketch.*` and `model/{format}/*.md` (`guidance.py:187-196,615-625`) assemble guidance text, not graph content.
- `harness/release/*` (`cdd_version`, `project_version`, `release`, `test_runs`, `github_cli`): versioning and test-run records, with no guidance data.
- `cdd_guidance/patterns/pattern.py`, `domain_driven_stack.py`, `mern_domain_driven.py`, `cdd_claude_mod.py`: guidance classes and the `GraphOverlay` hook.
- LERN overlay `read()` start (`graph_overlay.py:103-117`): takes aggregates from the DDD graph nodes and links with `graph.edges.record`. Only the convention and regex reads after it deviate.

## Counts

| Rule | Count | IDs |
|---|---|---|
| Access | 34 | A-1 … A-34 (A-1, A-13, A-21, A-24, A-26, A-28 also break another rule) |
| Edit | 10 | E-1 … E-10 (E-2, E-5 also Access; E-4, E-6, E-9 also Proprietary data) |
| Render | 4 | R-1 … R-4 (plus A-24 also Render) |
| Proprietary data | 16 | P-1 … P-16 (plus A-1, A-21, A-26, A-28, E-4, E-6, E-9 also Proprietary data) |
| **Total** | **64 numbered** | |

# Clean Engineering and DDD — deviations

Scope: `cdd_guidance/practices/clean_engineering/`, `cdd_guidance/practices/ddd/` (incl. `model/markdown/class_cards.py`), `cdd_guidance/practices/source_code/`, `patterns/lern_domain_driven/practices/{clean_engineering,ddd}/`, `patterns/cdd_web_domain_access/practices/ddd/`, `patterns/cdd_claude_mod/practices/ddd/`. Out of scope: the UX story explorer, `.retired/`, `oss_portal_domain_driven`, `.sessions/`.

How the area is built: the CE format models (`OoadClass`, `Module`, `Operation`, `Property`, `Parameter`) are `ModelNode`s, the same objects the graph holds. Each format subclasses them. DDD's `Aggregate` and `BoundedContext` subclass CE `Module`, and its building blocks subclass `OoadClass`. That is the right base. The deviations are in how far the graph is used: no render reads the graph, and the graph holds less than the format models do. Each view therefore re-parses files to get the missing facts, and several views reshape the model on the way out.

## Representations covered

| Representation | Where | Verdict |
|---|---|---|
| Render pipeline (every CE/DDD format) | `harness/guidance/practice_formats.py`, `clean_engineering_formats.py`, `ddd_formats.py` | **Deviates.** It parses file text and never reads the graph (C-1, C-2). |
| CE graph reading (code + `*-model.md`) | `reading/graph_reading.py`, `reading/code_read.py`, `reading/card_lines.py` | Builds the graph. It keeps a parallel model store (C-3) and places nodes by name (C-4). Many facts never reach the graph (C-5). |
| CE module card (`module-context.md`) | `model/module_context_files.py`, `model/markdown/markdown_class_model.py` | **Deviates.** Two parsers disagree (C-6), and field names differ from the model (C-7). |
| CE markdown class model / class card | `model/markdown/markdown_class_model.py`, `class_card.py` | Format adapter, consistent with the model. Not the graph (C-1). |
| CE JSON | `model/json/json_class_model.py`, `as_record` in `base_class_model.py`, `operation.py`, `property.py`, `field_types.py` | **Proprietary.** Renamed fields, reshaped and lossy (C-8 to C-11). |
| CE draw.io class/modules diagram | `model/drawio/*`, `model/diagram/*` | **Deviates.** Private arrow schema (C-12), invented arrows (C-13), links by heading name (C-14), own markdown parse (C-15), drops facts (C-16). |
| CE whiteboard | `model/whiteboard/whiteboard_class_model.py` | **Deviates.** Shares C-12 to C-14, and writes a different shape from draw.io for the same model (C-16). |
| CE sketch | `model/sketch/sketch_class_model.py` | Format adapter on the same classes. Not the graph (C-1). No extra finding. |
| CE python/typescript/javascript code | `model/python`, `typescript`, `javascript`, `code_class_model.py`, `c_family_parse.py` | Format adapters that are also the graph's code reader. Consistent. |
| CE draw.io layout scanners | `model/drawio/scanners/*` | **Deviates.** Rules over files, not the graph (C-17, GAP). |
| CE readings that re-read disk | `reading/code_file.py`, `reading/second_registries.py`, `source_code/code_reach.py` | **Deviates** (C-18 to C-20). |
| CE rules | `rules/*.py` | Read node facts. Consistent. |
| DDD model (map, contexts, aggregates, integrations, events) | `model/nodes.py`, `model/building_blocks.py`, `model/stereotypes.py` | **Deviates.** Integrations and the map are not nodes (D-1, D-2). Some relationships are inferred from names (D-3, D-4). |
| DDD graph reading | `reading/graph_reading.py` | **Deviates.** It rebuilds thinner nodes and drops most document facts (D-5 to D-9). It keeps two nodes per class (D-10) and re-parses source text (D-11, D-12). |
| DDD markdown map / domain model / `class_cards.py` | `model/markdown/nodes.py`, `class_cards.py`, `aggregate_lines.py` | Format adapters on the DDD model. They reuse CE `ClassCard`. Consistent, apart from C-1 and D-13. |
| DDD drawn map (draw.io, whiteboard) | `model/drawn/drawn_map.py`, `model/drawio/*`, `model/whiteboard/*` | **Proprietary reshape** (D-14). |
| DDD sketch | `model/sketch/*` | Format adapter. Consistent apart from C-1. |
| DDD file claim | `ddd.py` | **Deviates** (D-15). |
| `.context/bounded-context.md` | `model/nodes.py` `ContextFile` | Read into the graph, but by name and anchor (D-16). It is written by rebuilding text (D-17). |
| DDD rules; LERN tier rules; web-domain-access rules | `ddd/rules`, `patterns/*/practices/ddd/rules` | Read node facts. Consistent. Where those facts come from is outside this area. |
| `cdd_claude_mod` DDD overlay | `patterns/cdd_claude_mod/practices/ddd/model/schema.yaml` | Schema-only extension. Field names match the DDD schema (`entityRoot`, `entities`). No graph type `EntityRoot` versus model class `Entity` mismatch is restated here; see D-18. |

## Deviations

### Clean Engineering

**C-1 — Access / Render: no render reads the graph.**
- **Where:** `harness/guidance/practice_formats.py:434-451` (`render`), `:487-497` (`_object_model` → `parse(source, content)`), `:506-523` (`_model_of_code`, `_code_of`, which globs `**/*{ext}` under the session's work root); `clean_engineering_formats.py:26-31` (re-parses the code text); `ddd_formats.py:26-41`.
- **What it does now:** Every CE and DDD render (markdown, json, drawio, whiteboard, sketch, code) parses the source file's text with that format's adapter, translates it model to model (`translate_from`), then saves. When there is no content, it globs the session's code files and parses them again. The graph's nodes are never consulted. So a diagram or document rendered from `class-model.md` lacks everything the graph joined in from code: the joined class node, `dependsOn`, `invokes`, the composition, aggregation and association edges `FieldLinks` works out, and measures. A render from code lacks what the documents say.
- **What it should do:** The render source is the graph's model nodes for the files or scope asked for: `reading.in_graph.nodes("OoadClass")`, their owned members, and their edges. The target adapter `translate_from`s those nodes. Parsing text belongs only to the graph read.

**C-2 — Access: the DDD↔CE format bridge re-reads text and re-infers places.**
- **Where:** `ddd_formats.py:26-41`; `model/nodes.py:742-774` (`read_class_model`, `_place_classes`).
- **What it does now:** A code render through DDD parses code, then rebuilds contexts and aggregates. It does this from `module_path` strings (`"Sales | custom/ShoppingCart"`) and from type-name containment (`_UnplacedClasses`). It does not use the graph's `BoundedContext` → `Aggregate` → block edges.
- **What it should do:** Read placement from the graph: the `owns`/`root`/`belongsTo` edges `DddReading` already builds.

**C-3 — Access: a parallel model store beside the graph (`ModelDocuments._models`).**
- **Where:** `reading/graph_reading.py:328-385`, especially `:338`, `:360`, `:379-385`.
- **What it does now:** The CE reading keeps a private `dict[path, CleanEngineeringModel]` of every parsed `*-model.md`. `described_member(owner, name)` answers realizations from that dict by class name and member name, not from graph nodes. When the graph was loaded from `graph.json`, it re-reads every model document from disk the first time it is asked (`:382-383`).
- **What it should do:** Answer from the graph's `Operation`/`Property` nodes of the described class (`DESCRIBED_FACT`). A graph read back from its save must answer without touching the documents.

**C-4 — Access / Edit: node locations are found by searching the document for names (`CardLines`).**
- **Where:** `reading/card_lines.py:29-49, 50-55, 69-75`; used at `reading/graph_reading.py:357-359` and `ddd/reading/graph_reading.py:655, 670, 786`.
- **What it does now:** The markdown parser records no line numbers. A second regex pass looks up each class's heading by its first word (`card_of`, the deepest heading whose first word equals the name). It then places each member at the first `+ name` line in that span (`_member_line`). The node `Source` that edits and views use is therefore a name search. Two cards with one name, or a member whose name also starts another line, get the wrong lines. The heading itself is used as a fallback.
- **What it should do:** The markdown adapter records each class's and member's line span as it parses (the code parsers already do this). `CardLines` goes. The graph's `Source` is then the parse's own position.

**C-5 — GAP / Render: the graph drops most of what the model holds, so views read files to get it.**
- **Where:** `model/base_class_model.py:100-109` (`OoadClass.graph_facts`); `model/property.py:75` (`Property.graph_facts = ("owner","value_type")`), `:89` (invariants are a plain list); `model/operation.py:100-125`; `model/base_class_model.py:111-147`.
- **What it does now:** These are model fields that are not graph facts or edges:
  - class: `intent` (its description/language), `invariants`, `module_path`, `collaborators`, `dependencies` (the labelled `---<<runs>>-->` interactions with their `details`), `folded`.
  - property: `description`, `concept`, `stereotype`/`relationship.kind`, `cardinality`, `access`, `origin`, `invariants`.
  - operation: `description`, `concept`, `invariants`.
  - `Invariant`: an `OoadNode` with `_belongs` (`ooad_node.py:18-28`), but it is held in a plain list, so it never becomes a node.
  - The `dependsOn` edges come only from code reach. A dependency written in a model document is not an edge.
- **What it should do:** Add these to `graph_facts`, and make invariants and the written dependencies `ModelChildren` or edges (for example `dependsOn` with a `label` fact and the details). Class cards, diagrams and the story explorer can then read them from the graph. This is the GAP behind the class-card OWN parsing in the round-1 inventory.

**C-6 — Access / Proprietary: two parsers of `module-context.md` that disagree.**
- **Where:** `model/module_context_files.py:18-27, 107-152` (graph facts); `model/markdown/markdown_class_model.py:353-391` (format adapter).
- **What it does now:** The graph's folder facts come from `ModuleContext`'s own regexes:
  - `names_seam` matches only a `**Seam:**` bullet.
  - `names_constraint` matches a `Constraint` heading or line.
  - It keeps `card_seam_terms` and `card_dependencies` from `ModuleMeta`.

  The markdown format reads the same card with section parsers (`## Seam`, `## Dependencies` with `**Formal (modules):**`, `## Purpose`, `## Constraint`). A card that writes `## Seam` gives a format-model `seam_terms` but a graph fact `names_seam = False`. Purpose, constraint, language and seam prose never reach the graph's Module node (GAP).
- **What it should do:** Read the card once, through the markdown `Module` adapter, into the graph's Module node: `description`, `language`, `seam`, `seam_terms`, `constraint`, `dependencies`. Derive the rule facts from those fields.

**C-7 — Proprietary data: one field carries two meanings, and the graph renames fields.**
- **Where:** `model/base_class_model.py:341-356` (Module `graph_facts`: `card_seam_terms`, `card_dependencies`, `dependencies`), `:368` (`self.dependencies`), `:503-511` (`ModuleSourceFacts.load` sets `module.dependencies = import_targets(...)`); `module_context_files.py:143-152`.
- **What it does now:** `Module.dependencies` means the card's declared one-way dependencies when the module is read from a document. When it is read from code, it means the relative import targets, which overwrite the declared ones. On the graph, the card's values sit under different names (`card_seam_terms`, `card_dependencies`) from the model fields (`seam_terms`, `dependencies`).
- **What it should do:** Use one name per meaning, the same on the model and the graph. For example, `dependencies` for the declared ones and `imports` for the code's.

**C-8 — Proprietary data: JSON field names are not the model's or the graph's.**
- **Where:** `model/base_class_model.py:231-244, 399-409, 593-597`; `model/operation.py:65-66, 310-319`; `model/property.py:178-186`; `model/field_types.py:73-81`; `model/json/json_class_model.py`.
- **What it does now:** JSON writes camelCase keys: `sequentialOrder`, `modulePath`, `typeHint`, `returnType`, `seamTerms`. The model attributes and graph facts are snake_case: `type_hint`, `return_type`, `module_path`, `seam_terms`, `value_type`. `JsonModule.from_record` also accepts `seam_terms`, and accepts comma strings for `seamTerms`/`dependencies` (`json_class_model.py:79-87`), which is an alternate dialect only this view understands.
- **What it should do:** Make JSON a straight port of the model or `graph.json`: the same snake_case names and one accepted shape.

**C-9 — Proprietary data: JSON reshapes the nesting.**
- **Where:** `model/operation.py:313` (`"parameters": [parameter.save() ...]`); `base_class_model.py:241` (`relationships` on the class); `base_class_model.py:399-409` (no `modules` key).
- **What it does now:**
  - Parameters are flattened to `"name: type"` strings. The graph holds them as `Parameter` nodes (`hasParameter`), and `Parameter.as_record` itself writes `{name, typeHint}`.
  - Relationships are lifted off the properties into a class-level list, where the graph holds them as edges.
  - Nested modules (`Module.modules`) are not written at all, so a JSON round trip flattens module nesting.
- **What it should do:** Nest as the graph does: parameters as records under the operation, each relationship on its property or as an edge record, and child modules under their module.

**C-10 — Proprietary data / lossy: JSON drops model fields and does not read back what it writes.**
- **Where:** `json_class_model.py:62-73` (`JsonOoadClass.from_record`), `:23-38`.
- **What it does now:**
  - `as_record` writes `modulePath` and `dependencies`, but `from_record` reads neither, so a round trip loses them.
  - It never writes or reads class `invariants`, member `invariants`, `access`, `stereotype`, `cardinality`, `origin`, `is_static`, `callees`, module `language`, or `preamble`.
  - The operation record has no `concept` unless one is set, and `relationship.label`/`details` are written but read back only through `arrows.place`, which drops `label`/`details` for non-dependency kinds.
- **What it should do:** Make a straight, lossless port of every model field.

**C-11 — Proprietary data: JSON's second top-level shape.**
- **Where:** `json_class_model.py:118-130`.
- **What it does now:** It accepts `{"classes": [...]}` with no modules as an alternative document shape, which the model has no counterpart for. It is made into an unnamed module.
- **What it should do:** Accept one shape, the model's (`name`, `modules`).

**C-12 — Render: diagrams build their own arrow schema instead of using the graph's edges.**
- **Where:** `model/diagram/class_view.py:83-158` (`cell_ids`, `relationships: (source_cell, target_cell, kind)` triples, `arrow_labels`, `unmarked_properties`, `dependency_labels`), `:221-235`.
- **What it does now:** Each render rebuilds its relationships from property `relationship` objects, `dependencies` and `bases`. It resolves targets by name (`resolve_target`: plain name, then folded names, then first match across modules). It does not use the `baseClass`, `composition`, `aggregation`, `association`, `dependsOn` or `hasType` edges the graph already resolved by import. The same class name in two modules can resolve to the wrong card.
- **What it should do:** Draw one arrow per graph edge between the class nodes on the page, using the edge's kind and facts.

**C-13 — Render: diagrams invent arrows that are not in the model.**
- **Where:** `model/diagram/class_view.py:237-261` (`_arrows_for_unlinked_classes`, `_operation_arrow`).
- **What it does now:** A class with no arrow gets a dashed dependency arrow. The arrow comes from the first callee whose text before `.` names a class, or from a regex `\bName\b` over another operation's return type and parameter strings. That data is derived by the view and exists nowhere in the model or graph.
- **What it should do:** Draw `invokes`/`dependsOn`/`returns`/`hasParameter`→`hasType` edges from the graph. Never derive edges in the view.

**C-14 — Access: card links found by globbing and matching heading words.**
- **Where:** `model/diagram/class_links.py:42-77`; used at `drawio/drawio_class_model.py:142` and `whiteboard/whiteboard_class_model.py:753`; `class_view.py:290-296`.
- **What it does now:** It globs `*-model.md` in the output folder and reads each one. The first heading whose first word matches the class name is taken as the class's place, and the GitHub anchor is computed from the heading words. Failing that, it uses `oclass.source` if the file exists on disk.
- **What it should do:** Take the class node's `Source` (file and lines) from the graph. That includes `written_in` for a class that is both documented and coded.

**C-15 — Access: the Draw.io toolset parses markdown itself.**
- **Where:** `model/drawio/drawio.py:29-37, 54-64`.
- **What it does now:** `Drawio.create_diagram(content, path)` keeps its own `MarkdownCleanEngineeringModel` and parses the `content` text (`self.source.parse(content)`). It never touches the graph or the practice's formats. It also reads the old diagram from disk to keep positions.
- **What it should do:** Render from the graph's class nodes through `CleanEngineering.formats` (the same route as C-1).

**C-16 — Render: the two diagram formats write different shapes for one model, and both drop facts.**
- **Where:** `model/drawio/diagram_node.py:80-140` (`DrawIOClass.html`); `model/whiteboard/whiteboard_class_model.py:235-285` (`WhiteboardClass.shown_text`, `own_lines`).
- **What it does now:**
  - Whiteboard writes member invariants (`  // ...`), class invariants after a dashed line, a module tag line, and one concept section per concept mixing properties and operations.
  - Draw.io writes no invariants. It keeps properties and operations in separate compartments, each with `// concept:` comments, and records the module in the cell style.
  - Neither writes `intent`, member descriptions, `collaborators`, or a dependency's `details`.

  Reading a draw.io diagram back gives a different model from reading the whiteboard of the same model.
- **What it should do:** Both drawings write every model field they can show, in one agreed card layout. Facts that a drawing cannot hold come from the graph's node, not only from the "document kept in drawing".

**C-17 — Access (GAP): draw.io layout rules scan files, not the graph.**
- **Where:** `model/drawio/scanners/_drawio_base.py:85, 139` (`glob('*_scanner.py')`, `root.rglob('*')`); `clean_engineering.py:27-28` comment.
- **What it does now:** The layout rules walk the folder for `.drawio` files and parse the XML themselves. Drawings are not in the graph, so these rules sit outside rule runs and validate.
- **What it should do:** GAP. Read rendered drawings into the graph as a view of the class nodes, with cell geometry as facts, and run the layout rules as graph rules.

**C-18 — Access: `CodeIndex.answers.text_of` re-reads source files from disk.**
- **Where:** `reading/code_file.py:721-729`; used by `graph_reading.py:236-244`.
- **What it does now:** To work out return types and imports for files the read keeps no imports for, it reads the file at `source_root/relative` from disk again, instead of the node's `source.text`.
- **What it should do:** Use the file text the graph's nodes already hold.

**C-19 — Access: `second_registries` re-reads files from disk.**
- **Where:** `reading/second_registries.py:90-94`.
- **What it does now:** Its docstring says "which the read has already decoded", but it calls `path.read_text` on each file and regexes collections out of it.
- **What it should do:** Use the node's source text.

**C-20 — Access: `code_reach` scans the whole project by regex.**
- **Where:** `source_code/code_reach.py:158-166` (globs `instruction_files`, regex `_INSTRUCTED_CALL`), `:267-275` (`scanned_files(self._root, ...)` and a regex for registry calls over every code file), `:278-283` (re-reads lines from disk).
- **What it does now:** Reachability facts come from its own folder walk and from regexing names. It ignores the graph's file set and `invokes` edges.
- **What it should do:** Walk the files the graph holds, and read registry and instruction calls as graph facts or edges, once.

### DDD

**D-1 — Proprietary data / GAP: an integration is not a node, and it has two shapes.**
- **Where:** `model/nodes.py:73-169` (`Integration`), `:190` (`self.integrations = []`), `:130-139, 165-169`.
- **What it does now:** An integration is a plain object in a plain list on the aggregate. When it goes through a class model, it becomes a CE `Relationship(kind="dependency", label=pattern, details={context, aggregate, entity, held_by, direction, crosses, integration, sync})`, so the same fact has two schemas. On the graph only a `ContextMapping` with `local`/`remote`/`pattern` exists (D-7).
- **What it should do:** Make the integration a graph node or edge with all its fields, and give the DDD and CE shapes the same field names.

**D-2 — Access: the map root is not a node.**
- **Where:** `model/nodes.py:645-660`.
- **What it does now:** `BoundedContextMap` is a `FormatAdapter` with plain lists (`contexts`, `title`, `opening`, `description`). The map's title, opening and description never reach the graph.
- **What it should do:** Make the map (domain model / context map document) a node holding its contexts, or keep those words as facts on the practice node.

**D-3 — Access: relationship kinds are inferred from type names.**
- **Where:** `model/nodes.py:421-437` (`_infer_relationships`, `_relationship_named_by`).
- **What it does now:** It writes `composition`/`aggregation` into `prop.stereotype` from `pascal_type_names(type_hint)` and aggregate membership. The model then holds data the source never wrote. The graph's `FieldLinks` works out kinds by a different rule (who builds the part, `call_links.py:95-135`), so the two can disagree.
- **What it should do:** Take the relationship kind from the graph edge `FieldLinks` sets. Use one rule.

**D-4 — Access: two rules decide which root a repository keeps.**
- **Where:** `model/nodes.py:237-239` (any repository card in the aggregate `accesses` the root); `reading/graph_reading.py:529-532` with `stereotypes.py:58-63` (the graph's `accesses` edge by name: `CartRepository` → `Cart`); `nodes.py:808-815` (`_join_kept_root` by name, which also mutates stereotypes to `Aggregate Root`, `Entity`).
- **What it does now:** The model and the graph link a repository to its root by different rules. A repository whose name is not `{Root}Repository` is linked in the model but not on the graph. A class can also gain stereotypes it never declared.
- **What it should do:** Use one `accesses` edge, decided once in the graph read, and have the model read it. Never write inferred stereotypes onto the class.

**D-5 — GAP / Render: a described bounded context loses its words on the graph.**
- **Where:** `reading/graph_reading.py:720-726`.
- **What it does now:** The graph node is a fresh `BoundedContext(described.name, ...)` with only `owner` copied. The parsed context's `description`, `notes`, `module_name`, `module_notes` and `group_notes` are dropped.
- **What it should do:** Add the parsed context object itself (it is a `ModelNode`), or copy every field.

**D-6 — GAP / Render: a described aggregate loses its words on the graph.**
- **Where:** `reading/graph_reading.py:760`.
- **What it does now:** The graph node is `Aggregate(described.name, 1)`. It drops `description`, `group`, `consumed_events`, the root's `intent` and `invariant_objects` (bounded-context fidelity), and `integrations`.
- **What it should do:** Add the parsed aggregate, or copy every field.

**D-7 — GAP: an integration on the graph is three strings.**
- **Where:** `reading/graph_reading.py:849-860`.
- **What it does now:** It keeps `ContextMapping(" · ".join(local), " · ".join(remote), pattern)`. It drops `direction`, `crosses`, `integration`, `sync`, `held_by`, and the target entity. The sides are joined back into strings that `aggregate_names` splits again (`nodes.py:455-458`).
- **What it should do:** A mapping node with all the fields, related to its sides by edges only, with no strings to re-split.

**D-8 — GAP: described building blocks have no property nodes.**
- **Where:** `reading/graph_reading.py:784-815`.
- **What it does now:** For a class card in `domain-model.md` it adds the block and its operations (`_read_operations`), but none of its properties or parameters. A card's fields, value types and invariants are not on the graph. CE skips domain-model documents (`graph_reading.py:401-405`), so nobody adds them.
- **What it should do:** Add the described class's properties (and their `hasType` edges) as CE does for `*-model.md`.

**D-9 — GAP: a described event is rebuilt bare.**
- **Where:** `reading/graph_reading.py:875-884`.
- **What it does now:** A fresh `DomainEvent(event.name, 1)` drops the event's subject and payload (`building_blocks.py:232-260`). Consumers that are domain services (`_EventWiring._consumer`, `nodes.py:854-859`) are lost, because only aggregates are related.
- **What it should do:** Keep the parsed event, and relate service consumers too.

**D-10 — Proprietary / two models: one class is two nodes.**
- **Where:** `reading/graph_reading.py:81-172` (`BuildingBlock`, a separate `Node` wrapping the `OoadClass`, `isA` edge at `:503`), `:177`, `:506-515` (`_renew_kept_blocks` copies the class's facts into the block).
- **What it does now:** A domain class read from code is the CE `OoadClass` node plus a DDD block node with copied facts. The module docstring says "one thing is one node". After a save and reload, the copy and the class can drift until they are renewed.
- **What it should do:** Make one node: the DDD kind as a type or role on the CE class node, with the tactical facts as its facts.

**D-11 — Access: graph facts come from regexes on source text.**
- **Where:** `reading/graph_reading.py:49, 537` (`// foreign Name` regex over `block.source.text`), `:543-554` (re-parses comment lines of a block read back from a save with `Relationship.read_lines`), `:116-127` (`_ONLY_DELEGATES`, `_AMBIENT_STATE` over the body text).
- **What it does now:** For a graph loaded from save, associations and integrations are rebuilt by re-parsing comment text, because `OoadClass.dependencies` is not a graph fact (C-5).
- **What it should do:** Persist dependencies and foreign-key references as facts or edges when the code is read, and read those.

**D-12 — Access: dependency edges by word match.**
- **Where:** `reading/graph_reading.py:817-836`.
- **What it does now:** `dependsOn` edges between described blocks come from `_TYPE_WORD` word matches over type hints, return types and callee text. `by_name` keeps the last block of each name, so two aggregates with a same-named class collide.
- **What it should do:** Resolve by the described classes' `hasType`/`returns` edges, scoped to the aggregate and context.

**D-13 — Proprietary data: aggregate member lines at bounded-context fidelity are strings.**
- **Where:** `model/nodes.py:211-226, 277-297`; `model/aggregate_lines.py:22-84`.
- **What it does now:** An aggregate's members are free text under the root (`member_lines` → `InvariantObject`). They are classified by heuristics (`looks_like_operation` means one lower-case word, `_looks_like_prose` means it contains `. `, ends in `.`, or is lower case). The same line can become a member, an operation or a dropped note, depending on wording.
- **What it should do:** Use a typed member notation, as the class card has, so every format reads the same members.

**D-14 — Proprietary data / Render: the drawn map (draw.io and whiteboard) reshapes the model.**
- **Where:** `model/drawn/drawn_map.py:31-67, 99-122`.
- **What it does now:**
  - Contexts and aggregates become CE modules named by a path string (`"Sales | custom/ShoppingCart"`).
  - Each cell's `description` is overwritten with the literal `"bounded context"` / `"aggregate"` (`PURPOSE`) instead of the context's or aggregate's description.
  - The aggregate's members are put in `seam_terms`, cut to 10.
  - Integrations become one module `dependency` per target aggregate, labelled with the first pattern only. Entity, direction, crosses, integration, sync and held_by are dropped.
  - Events are not drawn.

  Reading back recovers integrations without their fields, so `take_words_from`/`ReplacedDocument` (`model/markdown/replaced_document.py`) has to merge words back from the document hidden in the drawing.
- **What it should do:** A drawn map that is a straight port: context and aggregate nodes with their own descriptions, members as members, and integrations as labelled arrows carrying their fields (or linked to the graph mapping node).

**D-15 — Access: file claims re-implement the graph's decision.**
- **Where:** `ddd.py:80-97`.
- **What it does now:** `claims(file)` reads the file text and regexes decorators and class names (`carries_a_stereotype`, `names_a_building_block`). It walks parents for `.context/bounded-context.md` and re-reads every code file in the folder. Its docstring says it decides "as DDD's graph reading decides one", but it is a second copy of that logic.
- **What it should do:** Ask the graph whether the file holds a DDD node.

**D-16 — Access: context mappings and aggregate links resolve by name and anchor.**
- **Where:** `model/nodes.py:38-47, 440-531` (`ContextFile`, `AggregateLink`, `_CONTEXT_ARROW`); `reading/graph_reading.py:324-356, 556-593` (`_LinkedAggregates`, `_link_sides` by `Name(...).snake`, `_context_a_side_names` by node name).
- **What it does now:** A `Local → Remote` line and a `- [Cart](...#cart)` link are matched to aggregates by snake-cased names and heading anchors.
- **What it should do:** This is acceptable as the graph read, but the resolved edge must then be the only source. Today `ContextMapping.local`/`remote` strings are also saved as `graph_facts` (`nodes.py:446`) and re-split by readers.

**D-17 — Edit: `bounded-context.md` is rewritten from a line regex.**
- **Where:** `model/nodes.py:503-531` (`ContextFile.naming`, `_names_an_aggregate`, `_aggregates_at`).
- **What it does now:** It removes every line that looks like an aggregate link or names an aggregate in plain words, then inserts the new list where the old lines were, or above the first mapping. It finds those places by regex over the file, not from the node `Source` lines of the context's aggregate links.
- **What it should do:** Edit at the lines the graph's `AggregateLink`/context node gives.

**D-18 — Proprietary naming: the graph's type names differ from the model's class names.**
- **Where:** `model/stereotypes.py:23-35` (graph kinds `EntityRoot`, `Entity`, ...); `model/building_blocks.py:188-268` (model types `Entity` with `is_root`, `InvariantObject`, `DomainEvent` as a `Property`); `reading/graph_reading.py:196`.
- **What it does now:**
  - The graph has an `EntityRoot` type. The model has no such class; it has `Entity.is_root`.
  - `DomainEvent` is a `Property` subclass in the model, but a class type in the graph (`class_types`).
  - `InvariantObject` exists only in the model.
- **What it should do:** Use one vocabulary. The graph node type should equal the model class's `semantic_type()`.

## Checked and consistent

- CE rules in `rules/*.py` (`operation_checks`, `class_rules`, `coupling_rules`, `module_graph_rules`, `code_measure_limits`, `cross_file_rules`, ...): they read node facts and edges only. Name regexes run on node names, not files.
- DDD rules (`ddd/rules/tactical.py`), LERN tier rules (`patterns/lern_domain_driven/practices/ddd/rules/lern_tier_rules.py`) and web-domain-access rules (`patterns/cdd_web_domain_access/practices/ddd/rules/access_rules.py`): read node facts only.
- `patterns/cdd_claude_mod/practices/ddd/model/schema.yaml`: an extend-only overlay that uses the DDD schema's names (`ddd.aggregate`, `ddd.entityRoot`, `ddd.entities`).
- `ddd/model/markdown/class_cards.py` (`CardSection`): reads and writes building-block cards through CE's `ClassCard`, onto `DomainClass` (an `OoadClass`). It is the same notation and the same objects as the CE class card.
- CE markdown, sketch and code adapters (`markdown_class_model.py`, `class_card.py`, `sketch_class_model.py`, `python/`, `typescript/`, `javascript/`, `code_class_model.py`, `c_family_parse.py`): each subclasses the canonical `OoadClass`/`Module`/`Operation`/`Property` and translates with `translate_from`. They share the model's field names and nesting. Their only deviation is C-1 (they are fed text, not the graph).
- DDD markdown and sketch adapters (`model/markdown/nodes.py`, `aggregate_lines.py`, `model/sketch/*`): format adapters on the DDD model objects, apart from C-1, D-1 and D-13.
- CE graph construction of code classes (`reading/code_read.py:295-367`): adds the parser's own objects as nodes with real `Location`s and links types by import (`_classes_named_in`). This is the model the rest should read.
- `measures/*` (`copied_blocks.py`, `measuring_tools.py`): they read files to run external measuring tools and store the results as graph facts. Tool input is the file; this is acceptable.
- `ClassView` layout code (`class_layout.py`, `module_layout.py`, `geometry.py`): pure geometry over the cards it is given. It holds no model data of its own.

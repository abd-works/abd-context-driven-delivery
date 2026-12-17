# harness/guidance

A *PracticeGuidance* is one practice: its *FidelityGuidance* fidelities, its *Rule* lists, templates, and examples, read from its markdown, and three parts made once (*PracticeFormats*, *PracticeReading*, *Schema*). *PracticeCatalogue* and *ActionCatalogue* are registries the practices and actions join when their packages are imported; *ApproachStage* is a stage of the approach. The whole model of this module, internals included, is `harness/guidance/.context/practice-guidance-model.md`; that document is canonical, and this section shows only the classes other modules use.

- **Purpose:** Let a practice be one class plus its markdown, with fidelities, rules, templates, and examples an agent can follow and a validator can check against.
- **Seam (terms):** Guidance, PracticeGuidance, FidelityGuidance, GuidanceCollection, SketchLens, DeclaredFile, PracticeFormats, RenderRequest, PracticeReading, Rule, RulesCollection, Schema, PracticeCatalogue, UnknownPractice, ActionCatalogue, Action, ApproachStage, StageScope; `STAGES`, `DISCOVERY`, `SPECIFICATION`, `IMPLEMENTATION`, `GENERATE`, `VALIDATE`, `RENDER`, `REVIEW`; `load_document`, `document_in`, `rules_in`
- **Dependencies (one-way):** harness/annotations, harness/agent_tools, harness/markdown, harness/installation, harness/hooks, harness/mcp

## Guidance : AgentToolSet

Words and rules an agent follows, read from markdown beside the class.

+ Guidance(format: str | None = None)
------
+ default_format: str
+ name: str | None
+ domain_slug: str | None
+ format: str | None
+ session: Any
+ module_dir: Path
+ markdown_scope: MarkdownScope
+ overview: str
+ guidance: str
+ << aggregation >> listed_rules: list[Rule]
+ sketch_template: str
+ schema: Schema
+ instructions: str
+ checked_rule_collections: list[RulesCollection]
+ every_rule: list[Rule]
----
+ section_text(label: str): str
+ rules(): RulesCollection
+ checked_rules(): list[Rule]
+ checked_rules_text(): str
+ templates(): str
+ rules_after_edit(payload: Any): str
+ schema_guide(): str
---<<loads the prose it needs through>>--> Markdown
---<<published as rules by>>--> Rules
---<<published as a skill by>>--> Skill
---<<published as an MCP prompt by>>--> Mcp
---<<creates>>--> Name

## PracticeGuidance : Guidance

One practice as a class plus its markdown: its identity, overview, shared rules, fidelities, templates, examples, and the set of practices it works with. It holds three parts, each made once: its formats, its part in the knowledge graph, and its schema.

+ PracticeGuidance(format: str | None = None, fidelity: str | None = None)
------
+ sketch_lens: SketchLens
+ SHORT_NAME: str
+ COLOUR: str
+ shows_every_fidelity: bool
+ formats_type: type[PracticeFormats]
+ reading_type: type[PracticeReading]
+ extends: str
+ << association >> extended: PracticeGuidance | None
+ << association >> companion: PracticeGuidance | None
+ default_workspace_folder: str
+ format_adapters: dict[str, Any]
+ << composition >> formats: PracticeFormats
+ << composition >> reading: PracticeReading
+ format: Format
+ markdown_scope: MarkdownScope
+ document: MarkdownText
+ << composition >> schema: Schema
+ set_keys: tuple[str, ...]
+ key: str
+ practice_slug: str
+ short_name: str
+ colour: str
+ fidelity_slugs: list[str]
+ guidance: str
+ instructions: str
+ checked_rule_collections: list[RulesCollection]
+ every_rule: list[Rule]
+ rules_off: set[str]
	// the slugs of its rules a person turned off in this session; the session's instance of the practice keeps them, and the session saves them with the practice's fields
+ domain_markdown_path: Path
+ scoped_markdown: str
+ outputs_asked_of: SessionOutputs | None
	// the checkout's one graph, when the sessions of one checkout share the practice: each fidelity's session_output is then the calling session's
----
+ claims(file: Path): bool
+ claims_among(files: list[Path]): list[Path]
+ rules(): RulesCollection
+ turn_rules(slugs: list[str], is_on: bool): None
	// after it, injection, validate and the graph's rules on each node leave out every rule off
	-> PracticeReading.show_rules
+ hold_set(practices: dict[str, PracticeGuidance], supplements: list[Any] | None = None): None
+ answers_to(slug: str): PracticeGuidance | FidelityGuidance | None
+ work_in(session_output: Any): None
+ generate_output(): str
+ fidelities(): GuidanceCollection
+ examples(): str
+ render(format: str, content: Any = '', source: str | None = None, previous: str = ''): dict
	-> PracticeFormats.render
---<<creates>>--> PracticeFormats
---<<creates>>--> PracticeReading
---<<creates>>--> Schema
---<<creates>>--> RenderRequest
---<<creates>>--> Format
---<<loads>>--> GuidanceCollection
---<<loads>>--> RulesCollection
---<<keeps>>--> SketchLens
---<<annotated with>>--> Identity
---<<annotated with>>--> HostedOnly

## FidelityGuidance : Guidance

One fidelity of a practice, such as the story map: its stage, its outputs, its rules, its template, and the actions that work on it.

+ FidelityGuidance(name: str = '', stage: str = '')
------
+ session_output: Any
+ judged_on: str
+ name: str
+ stage: str
+ approach_stage: ApproachStage | None
+ is_judged_on_graph: bool
+ outputs: dict[str, str | list[str]]
+ << composition >> declared: DeclaredOutputs
+ << association >> practice_guidance: PracticeGuidance | None
+ format: Format
+ current: str
	// the format group its nodes are read from and written to (CDR 0006)
+ own_format: Format
	// the first format of its current group its outputs name, else the first it writes
+ << association >> clean_engineering: FidelityGuidance | None
+ companion_instructions: str
+ slug: str
+ markdown_scope: MarkdownScope
+ module_dir: Path
+ install_folder: Path
+ scaffold: str
+ section: str
+ titled_section: str
+ examples: str
+ templates: str
+ template_file: Path | None
+ << composition >> actions: FidelityActions
+ instructions: str
+ checked_rule_collections: list[RulesCollection]
+ every_rule: list[Rule]
----
+ from_block(name: str, body: str = ''): FidelityGuidance
+ work_in(session_output: Any): None
+ schema_guide(): str
+ rules(): RulesCollection
+ generate_output(): str
+ render(format: str, content: Any = '', source: str | None = None): Rendered
+ render_files(format: str, paths: list[str] | str, source: str | None = None, previous: str = ''): Rendered
	// previous is the target file as it is now, whose layout a diagram keeps
+ guidance_parts(): list[str]
---<<reads its stage from>>--> ApproachStage
---<<runs actions through>>--> ActionCatalogue
---<<renders through the formats of>>--> PracticeGuidance
---<<creates>>--> RenderRequest
---<<creates>>--> Format
---<<creates>>--> MarkdownText
---<<creates>>--> Name
---<<holds the files it declares in>>--> DeclaredOutputs
---<<annotated with>>--> Identity

## GuidanceCollection : MarkdownCollection, Guidance

A practice's fidelities, read from its markdown, published together, with the one it is at now (`current`).

+ GuidanceCollection(entries: dict[str, Guidance] | None = None, parent: Any = None)
------
+ << association >> current: Guidance | None
----
+ child(name: str, body: str = ''): FidelityGuidance
+ called(name: str): FidelityGuidance | None
+ overview(): str
+ guidance(): str
+ rules(): RulesCollection
+ templates(): str
+ instructions(): str
---<<creates>>--> FidelityGuidance
---<<annotated with>>--> ToolSetCollectionAnnotation
---<<joins its children's properties with>>--> Collect

## SketchLens

A practice's section of a sketch: the headings that open it, lower case, such as `stories:`.

+ SketchLens(titles: tuple[str, ...])
------
+ titles: tuple[str, ...]
----
+ opens(title: str): bool

## DeclaredFile

A path a fidelity declares as its output, as a glob over the session's current root, so a session's output makes one for a declared path.

+ DeclaredFile(declared: str)
------
+ glob: str
+ names_one_path: bool
+ pattern: re.Pattern[str]
----
+ parts_of(path: str): dict[str, str]
+ named_with(parts: dict[str, str]): str

## DeclaredOutputs

The files one fidelity declares, made from its outputs: declarations only, answered from the patterns alone. Where they are in a session, and which are there, the fidelity's session output answers (`fidelity.session_output.written`).

+ DeclaredOutputs(outputs: dict[str, str | list[str]])
------
+ outputs: dict[str, str | list[str]]
----
+ includes(path: str, format: str = ''): bool
+ paths_in(format: str): list[str]
+ declared_files(format: str): list[DeclaredFile]
+ code_folders(): list[str]
+ file_beside(source: str, format: str): str
+ file_name_beside(source: str, format: str): str
	// the file a render of source into format is saved as, beside source
---<<matches with>>--> DeclaredFile

## PracticeFormats

A practice's formats, made once: each format's adapter, the format that reads a file, and the conversion of a render request into output. A practice whose formats convert in a way of their own names its own kind (`formats_type`).

+ PracticeFormats(practice: PracticeGuidance, adapters: dict[str, Any])
------
+ supported: frozenset[Format]
+ adapter_settings: dict[str, Any]
+ suffixes: frozenset[str]
----
+ check(): None
+ adapter_class(format: str): Any
+ adapter(format: str): Any
+ reading(file: Path): Format | None
+ reading_with(file: Path, others: Iterable[PracticeGuidance]): Format | None
+ for_file(file: Path): Any
+ read(paths: list[str] | str, request: RenderRequest): Any
+ render(request: RenderRequest): dict
+ parse(format: Format, content: Any): Any
+ model_for(target: Any, model: Any): Any
---<<renders>>--> RenderRequest
---<<creates>>--> Format

## RenderRequest

One render a practice's formats perform: the target format, the content and its source format, the previous output, the folder, and the fidelity it renders at.

+ RenderRequest(format: Format, content: Any, source: Format, previous: str, folder: str, fidelity: FidelityGuidance | None)
------
+ format: Format
+ content: Any
+ source: Format
+ previous: str
+ folder: str
+ << association >> fidelity: FidelityGuidance | None
+ source_format: Format
+ companion: FidelityGuidance | None
----
+ keeping_sketch_wording(): RenderRequest

## PracticeReading

A practice's part in the knowledge graph: the node types the graph treats as classes, members, or source-ordered, the practices it reads after, how it reads a working copy into its graph, and the graph rules it checks. Each practice names its kind (`reading_type`) in its `model/graph_reading.py`, so the graph never imports a practice.

+ PracticeReading(practice: PracticeGuidance)
------
+ reads_after: tuple[type[PracticeGuidance], ...]
+ node_types: tuple[str, ...]
+ class_types: tuple[str, ...]
+ member_types: tuple[str, ...]
+ class_node_type: str
+ source_ordered_types: frozenset[str]
+ anchor_types: dict[str, str]
+ rule_types: dict[str, tuple[str, ...]]
+ << association >> practice: PracticeGuidance
+ graph: Any
+ in_graph: Any
+ graph_checks: dict[str, Any]
+ package: str
----
+ held_in(graph: Any, nodes: Any): None
+ read(): None
+ show_rules(slugs_off: set[str]): None
	// the knowledge graph's rules on this practice's nodes leave out the rules off, so the graph and every window that filters by rules show only the rules that are on
+ violations_of(rules: RulesCollection): int
+ read_working_copy(): None
+ own_graph_checks(): dict[str, Any]
+ checks(): dict[str, Any]

## Rule

One rule a practice checks, by its slug, with its body. A rule is on until a person turns it off in a session; a rule turned off is not injected into the chat, not checked by validate, and not shown on the knowledge graph's nodes, because its practice keeps it off for the whole session.

- **Checking the Rule.** The Rule says what it asks for, and how to check the context against it.
- **Turning the Rule On and Off.** The Rule asks its practice to keep it on or off, and reads back whether it is.

Built (2026-12-15, card 0ef25ef78b5f): a rule is on while its collection is on and it is not turned off alone, as the session's *RulesChosen* answers (`key` is its collection's key and its slug, `stories/story_map/verb-noun-format`); `turn_on` turns it off alone or on again. A rule turned off is left out of every pane and of its collection's count; injection and validate do not skip it yet.

+ Rule(slug: str, body: str, fidelity: str | None = None, tag: str = 'base')
------
+ fidelity: str | None
+ tag: str
+ practice: str
+ pattern: str
+ shared: bool
+ slug: str
+ body: str
+ << association >> collection: RulesCollection

// Checking the Rule
+ validate(): str
+ from_bullet(text: str, fidelity: str | None = None): Rule

// Turning the Rule On and Off
+ is_on: bool
	// read from its practice, so every view of the rule in the session agrees
+ load(session: str, practice: str, fidelity: str, slug: str, call: ToolCall): Rule
	-> ToolCall.session_named
+ turn_on(is_on: bool): Rule
	// an MCP tool, rule.turn_on: one rule, by its own identity, never by a name handed to a collection
	-> PracticeGuidance.turn_rules
---<<creates>>--> Name
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## RulesCollection : MarkdownCollection

The rules of one practice or fidelity, and the paths they apply to; a practice's rules are injected into the chat when a file they apply to is edited. A person turns the whole collection on or off at once, or one Rule of it; either is kept by the collection's practice, so the practice's injection and validate skip what is off, and the knowledge graph shows only the rules that are on. The collection counts the violations its rules have on the session's graph, so a page shows the count beside the rules and opens the full report in the Violations window.

- **Listing the Rules.** The RulesCollection lists its rules, with whether each is on.
- **Turning the Rules On and Off.** The RulesCollection turns every one of its rules on or off through its practice.
- **Counting Violations.** The RulesCollection counts the violations of its rules on the session's knowledge graph.
- **Injecting the Rules.** The RulesCollection hands the rules that apply to an edited file to the agent.

Built (2026-12-15, card 0ef25ef78b5f): what is on is the session's one choice for every pane, asked of the *RulesChosen* its practice's session holds (`harness/guidance/rule.py`; `space/session/practices/rules_chosen.py` keeps it in session.json), not yet kept by the practice: `key` names the collection (`stories` for the shared rules, `stories/story_map` for a fidelity's), `is_on` and `turn_on` ask and change the choice, a collection is off until a person turns it on, and `violation_count` counts its rules' violations in the session's live graph, a rule turned off alone left out, never making a graph. Injection and validate do not skip what is off yet, and the panel turns the choice through `Session.toggle_guidance`, since `rules-collection.turn_on` is not published.

+ RulesCollection(entries: dict[str, Rule | RulesCollection] | None = None, applies_to: AppliesTo | None = None, parent: Any = None)
------
+ practice_key: str
+ fidelity_name: str
+ owner_practice: Any
+ violations_counted: list[HeldViolation]

// Listing the Rules
+ << composition >> rules: list[Rule]
	// a data field: every rule of the collection, its nested collections' rules too
+ applies_to: AppliesTo
+ prose: str
+ from_markdown(text: str, fidelity: str | None = None, parent: Any = None): RulesCollection
+ formatted(): str

// Turning the Rules On and Off
+ is_on: bool
	// on while any of its rules is on
+ load(session: str, practice: str, fidelity: str, call: ToolCall): RulesCollection
	// an empty fidelity loads the practice's shared rules
	-> ToolCall.session_named
+ turn_on(is_on: bool): RulesCollection
	// an MCP tool, rules-collection.turn_on
	-> PracticeGuidance.turn_rules

// Counting Violations
+ violation_count: int
	// the violations of the rules that are on, on the session's graph
	-> PracticeReading.violations_of
+ validate(): str
+ scan(paths: Any): Any

// Injecting the Rules
+ injection: RuleInjection
+ inject_rules(payload: HookPayload): dict[str, Any]
	// a rule turned off is never injected
---<<reads the annotation>>--> Hook
---<<calls edited_path on>>--> HookPayload
---<<creates>>--> MarkdownText
---<<loads>>--> Rule
---<<only its holder publishes it, annotated>>--> PublishedWhereHeld
---<<annotated with>>--> HostedOnly
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## Schema

The types one schema file declares, keyed by their schema key, in the order written.

+ Schema(text: str)
------
+ types: dict[str, SchemaType]
----
+ load(path: Path): Schema
+ guide(): str
+ fidelities(): dict[str, str]
+ node_fidelities(order: list[str]): dict[str, list[str]]
+ fidelity_errors(declared: list[str]): list[str]
+ rules(): dict[str, tuple[str, ...]]

## PracticeCatalogue

Every practice CDD ships, in the order the approach walks them: Stories, DDD, UX, Clean Engineering, BDD. `cdd_guidance/practices` registers their classes when it is imported; the catalogue holds classes only, so every reader makes and holds its own practices.

------
----
+ register(*practice_classes: type[PracticeGuidance]): None
+ keys(): tuple[str, ...]
+ has(key: str): bool
+ create(key: str, **arguments): PracticeGuidance
+ create_all(**arguments): list[PracticeGuidance]
	// each practice of the new set holds the practice it extends and the Clean Engineering practice of the same set
+ practice_class(key: str): type[PracticeGuidance]
---<<creates>>--> PracticeGuidance
---<<raises>>--> UnknownPractice
---<<raises>>--> PracticesNotRegistered

## UnknownPractice : KeyError

A key names no practice the catalogue holds.

+ UnknownPractice(key: str, keys: tuple[str, ...])
------
+ key: str
----

## ActionCatalogue

Every action CDD ships: `cdd_guidance/actions` registers each action folder's toolset when it is imported, and each operation a toolset publishes as a skill is one *Action*. harness/guidance_actions registers how an action runs on a fidelity with `run_actions_with`.

------
----
+ register(*toolset_classes: type): None
+ run_actions_with(runner: ActionRunner): None
+ runner(): ActionRunner
+ fidelity_actions(): tuple[Action, ...]
+ toolsets(): tuple[type, ...]
+ actions(): tuple[Action, ...]
+ names(): tuple[str, ...]
+ on_fidelities: tuple[Action, ...]
+ steps: tuple[Action, ...]
+ writing_step: Action
+ checking_step: Action
+ producing: tuple[Action, ...]
+ taking_formats: tuple[Action, ...]
+ needing_output: tuple[Action, ...]
+ has(name: str): bool
+ action(name: str): Action | None
---<<creates>>--> Action
---<<counts as actions the operations annotated>>--> Skill
---<<raises>>--> ActionsNotRegistered

## Action

One action CDD ships: an operation an action toolset installs as a skill, such as generate, repair, or validate.

+ Action(name: str, toolset_class: type)
------
+ name: str
+ toolset_class: type
+ operation
+ folder: Path
+ place: OnStage | None
----
+ run_on(fidelity: WorkedFidelity, **arguments): Any
	-> ActionRunner.run

## ApproachStage

One stage of the CDD approach: the name each fidelity's **Stage:** gives it, its title, and its scope. The actions run on a fidelity are the action catalogue's.

+ ApproachStage(name: str, scope: StageScope)
------
+ name: str
+ title: str
+ << composition >> scope: StageScope
----

## StageScope

How much of the solution a stage's work covers, drawn as a shape that narrows and deepens along the board: Discovery takes in the whole solution wide and shallow, Implementation one story narrow and deep.

+ StageScope(shape: str, name: str, reach: str)
------
+ shape: str
+ name: str
+ reach: str
+ covers: str
----
+ covering(covers: str): StageScope

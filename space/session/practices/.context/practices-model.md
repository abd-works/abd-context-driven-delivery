# space/session/practices

What each practice and fidelity has in a session, and the guidance selection a page shows: the session's core makes these and holds them.

- **Purpose:** Keep what each practice and each of its fidelities has in one session, where it writes, which files it declares and holds there, and the guidance selection a page shows and acts on.
- **Seam (terms):** Practice, Fidelity, WrittenFiles, Practices, UnknownPracticeError, GuidanceSelection, FileListing, LastFormatLeftOut
- **Dependencies (one-way):** space/session/files, space/session/validation, harness/process, harness/guidance, harness/graph, harness/agent_tools, harness/installation, harness/mcp, harness/markdown, harness/design_canvas, harness/whiteboard

## Practice

What one practice has in one session: the session's one instance of the practice, whether it is on, and the folder it writes under, the one the project's `.context/config.json` names for it under `practice_folders`, else its own default folder.

+ Practice(guidance: PracticeGuidance, session: Session)
------
+ name: str
+ << association >> session: Session
+ session_file: str
+ << composition >> guidance: PracticeGuidance
+ fields: PracticeFields
+ enabled: bool
+ << association >> rules: RulesCollection
	// the practice's shared rules, as its guidance holds them, turned on and off for this session
+ violation_count: int
	// each violation of its rules the session counts, once; no data field
+ << composition >> fidelities: list[Fidelity]
	// each fidelity of its guidance as the session has it, in the guidance's order, each held once
+ folder: Path
+ output_root: Path
----
+ load(session: str, practice: str, call: ToolCall): Practice
	-> ToolCall.session_named
	-> Session.practice
+ of_fidelity(fidelity: FidelityGuidance): Fidelity
+ change(change: Callable[[PracticeFields], object], said: str): None
+ enable(is_enabled: bool): Practice
	// called by Pane.turn_on when the pane turned on shows this practice
---<<creates>>--> Fidelity
---<<reads the configured folder from>>--> ContextConfig
---<<saves fields>>--> Session
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> NoSessionLog

## Fidelity

Where one fidelity writes in one session: its output paths by format, the files it declares there, the format it last used, and its reports folder.

+ Fidelity(practice: Practice, fidelity: FidelityGuidance)
------
+ << association >> practice: Practice
+ << association >> fidelity: FidelityGuidance
+ is_enabled: bool
+ stage: str
	// read from its guidance
+ << association >> rules: RulesCollection
	// the fidelity's own rules, the collection its guidance holds, never a copy
+ reports_folder: Path
+ root: Path
+ chosen_formats: list[str]
+ fields: FidelityFields
+ << composition >> formats: FidelityFormats
+ << composition >> validation_reports: ValidationReports
+ << composition >> written: WrittenFiles
+ drawn_from: str
+ compared_formats: list[str]
+ is_compared: bool
----
+ load(session: str, practice: str, fidelity: str, call: ToolCall): Fidelity
+ choose_format(format: str, is_chosen: bool): Fidelity
+ choose_formats(names: list[str], is_chosen: bool): Fidelity
	// refused when leaving names out would leave no format chosen; a practice switched off takes the choice too
+ record_drawn_from(group: str): None
+ follow_in_log(chosen: list[str], left_out: list[str])
---<<raises>>--> LastFormatLeftOut
---<<holds>>--> WrittenFiles

## GuidanceSelection

The guidance one session shows in every pane: the stages chosen, the practices and patterns on, and the format groups chosen. A stage and a practice together name the fidelities, so none is selected on its own. The selection is made of the objects a person turns: each StageSelection, Practice, FormatGroup, RulesCollection and Rule changes itself through its own tool, and the selection only tells its Session it changed, which moves the Session's version, the one notice every pane follows.

- **Holding the Choices.** The GuidanceSelection holds the session's stages, practices, fidelities and format groups.
- **Telling the Session.** The GuidanceSelection tells its Session at every change, so the pages waiting on the Session's version read the selection again.

+ GuidanceSelection(session: Session)
------
+ << association >> session: Session
+ leading_told: list[str]
+ violations_counted: list[HeldViolation]
+ leading_group(fidelity: FidelityGuidance, chosen: Iterable[str]): str
+ told_once(text: str, told: list[str]): str
+ violations_counted_on(practice: str): list[HeldViolation]

// Holding the Choices
+ << composition >> stages: list[StageSelection]
+ << aggregation >> practices: list[Practice]
	// the practices and the patterns, a pattern marked as one
+ violation_counts: dict[str, int]
	// each practice's Practice.violation_count by its key, sent here so an answer sending the session's practices counts nothing
+ << composition >> formats: list[FormatGroup]
+ formats_shown: list[str]
	// the format groups every pane shows, by label, once a person pressed a chip off; empty, so every format shows, until then and while no chip is on
+ node_types_shown: list[str]
	// The node types the fidelities covered write, as each practice's schema declares them: those a fidelity creates and those of a lower one, which it builds out, so Discovery shows stories without their scenarios. A type whose schema names no fidelity, such as a context mapping, shows with any of its practice's. With them, the types each pattern the session overlays adds that refine a type shown, or that refine none and that no fidelity creates (SchemaOverlays.node_types_shown_with), so a view kept to these types by name keeps an overlay's nodes, such as the cdd_tool overlay's domain module. Empty, so every type shows, while every fidelity of the practices selected is covered.
+ files_shown: str
	// which files every pane shows, one at a time: all, session (those of the stages, practices and formats chosen, the start) or changes (those changed since the last commit)
+ change_count: int
	// the files of the session's folders changed since the last commit, whatever is chosen
+ changes_mark: str
	// differs whenever those files do, so a waiting page hears of it
+ graph_filter: dict[str, list[str]]
	// the node types and format groups shown, and for changes the files changed too, as the graph's filter takes them: what every pane's view of the graph is narrowed to; none when nothing changed, so no node shows
+ fidelities: list[str]
	// those of the stages chosen and the practices on
+ covered_stages: list[str]
+ commands: dict[str, str]

//
+ are_rules_counted: bool

// Telling the Session
+ changed(): None
	-> Session.changed

//
+ formats_declaring(slug: str, path: str): list[str]
---<<saves fields>>--> Session
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## ViolationsReport

The violations report of the rules the guidance selection shows for one practice, as the right panel lists it: of one collection of rules, a practice's shared rules or one fidelity's, or of several fidelities of the practice at once, as a count in the Knowledge Graph opens them. It holds its title, each violation of the rules each collection's count counts in the files the session lists for its fidelity (every fidelity of the practice the selection covers, for its shared rules), each file read in turn through the session's own read, so the report and the counts agree, how many files it listed and read, and why each file that could not be read was not. A file listed but not there yet is not read.

+ ViolationsReport(session: Session, practice: str, fidelities: list[str])
------
+ practice: str
+ fidelities: list[str]
+ title: str
+ violations: list[Violation]
+ files_listed: int
+ files_read: int
+ problems: list[str]
----
+ read(): ViolationsReport

## StageSelection

One stage of the CDD approach in one session, such as Discovery or Specification, and whether it is chosen; choosing a stage shows the fidelities of every practice at that stage.

+ StageSelection(selection: GuidanceSelection, name: str, title: str)
------
+ << association >> selection: GuidanceSelection
+ name: str
+ title: str
+ is_selected: bool
----
+ load(session: str, stage: str, call: ToolCall): StageSelection
	-> ToolCall.session_named
+ toggle(is_selected: bool): StageSelection
	// an MCP tool, stage-selection.toggle; several stages may be chosen at once
	-> GuidanceSelection.changed
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## FormatGroup

One group of formats the selected fidelities offer, such as Markdown or Drawio, and whether it is chosen; choosing a group chooses its formats on every selected fidelity that offers them.

+ FormatGroup(selection: GuidanceSelection, label: str, offering: list[Fidelity])
------
+ << association >> selection: GuidanceSelection
+ label: str
+ offered: int
+ formats: list[str]
+ is_chosen: bool
+ is_master: bool
+ master_at: list[str]
----
+ load(session: str, label: str, call: ToolCall): FormatGroup
	-> ToolCall.session_named
+ choose(is_chosen: bool): FormatGroup
	// an MCP tool, format-group.choose; refused when it would leave a fidelity with no format chosen
	-> Fidelity.choose_formats
	-> GuidanceSelection.changed
+ make_master(): None
+ make_master_at(stages: list[str]): None
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## WrittenFiles

The files one fidelity writes in a session (`session_output.written`): where it writes each format under its root, the files it declares there, whether any is there yet, and which the session's branch changed.

+ WrittenFiles(output: Fidelity)
------
----
+ output_paths(): dict[str, list[str]]
+ saved_beside(source: Path, format: str): Path | None
	// the file DeclaredOutputs.file_beside places for source, under the root of this fidelity that holds it
+ files_to_review(): dict[str, list[FileEntry]]
+ files(): dict[str, list[FileEntry]]
	-> SessionFiles.find
+ holds(file: Path): bool
+ every_file(): list[Path]
+ has_output(): bool
+ has_named_output(): bool
+ has_found_output(): bool
+ documents(): list[dict[str, Path]]
---<<matches declared paths with>>--> DeclaredFile
---<<lists the declared files as>>--> FileEntry

## LastFormatLeftOut : ValueError

Every format chosen for a fidelity was left out, so it would write in no format.

+ LastFormatLeftOut(fidelity: FidelityGuidance, formats: list[str])
------
+ fidelity: FidelityGuidance
+ formats: list[str]
----

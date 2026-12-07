# space/session/practices

What each practice and fidelity has in a session, and the guidance selection a page shows: the session's core makes these and holds them.

- **Purpose:** Keep what each practice and each of its fidelities has in one session, where it writes, which files it declares and holds there, and the guidance selection a page shows and acts on.
- **Seam (terms):** PracticeSessionOutput, FidelitySessionOutput, WrittenFiles, ProposedRoots, SessionPractices, GuidanceSelection, FileListing, OutputRootRefused, LastFormatLeftOut
- **Dependencies (one-way):** space/session/files, space/session/validation, harness/process, harness/guidance, harness/agent_tools, harness/installation, harness/mcp, harness/markdown, harness/design_canvas, harness/whiteboard

## PracticeSessionOutput <!-- id:cl-syiwkg -->

What one practice has in one session: the session's one instance of the practice, whether it is on, and the folder it writes under.

+ PracticeSessionOutput(guidance: PracticeGuidance, session: Session)
------
+ name: str
+ << association >> session: Session
+ session_file: str
+ << composition >> guidance: PracticeGuidance
+ fidelities: GuidanceCollection
+ fields: PracticeFields
+ enabled: bool
+ << association >> rules: RulesCollection
	// the practice's shared rules, as its guidance holds them, turned on and off for this session
+ << composition >> fidelity_outputs: list[FidelitySessionOutput]
+ folder: Path
+ output_root: Path
+ root: str
+ is_root_chosen: bool
----
+ load(session: str, practice: str, call: ToolCall): PracticeSessionOutput
	-> ToolCall.session_named
	-> Session.practice
+ of_fidelity(fidelity: FidelityGuidance): FidelitySessionOutput
+ change(change: Callable[[PracticeFields], object], said: str): None
+ enable(is_enabled: bool): PracticeSessionOutput
	-> PaneLayout.show_practice
	// turning a practice on or off turns on or off the panes that show it, but never a pane the person turned on by hand or one that shows every practice
+ choose_root(path: str): PracticeSessionOutput
+ root_named(path: str): Path
	// an empty path, a path to a file, and a folder outside the project raise OutputRootRefused; a folder that is not there yet is a root the practice writes into
+ keep_root(root: Path): None
+ use_default_root(): PracticeSessionOutput
---<<creates>>--> FidelitySessionOutput
---<<reads the configured folder from>>--> ContextConfig
---<<saves fields>>--> Session
---<<raises>>--> OutputRootRefused
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> NoSessionLog

## FidelitySessionOutput <!-- id:cl-tn3knm -->

Where one fidelity writes in one session: its output paths by format, the files it declares there, the format it last used, and its reports folder.

+ FidelitySessionOutput(practice: PracticeSessionOutput, fidelity: FidelityGuidance)
------
+ << association >> practice: PracticeSessionOutput
+ << association >> fidelity: FidelityGuidance
+ is_enabled: bool
+ << association >> rules: RulesCollection
	// the fidelity's own rules, as its guidance holds them
+ reports_folder: Path
+ root: Path
+ root_paths: list[str]
+ chosen_formats: list[str]
+ fields: FidelityFields
+ << composition >> formats: FidelityFormats
+ << composition >> validation_reports: ValidationReports
+ << composition >> written: WrittenFiles
----
+ load(session: str, practice: str, fidelity: str, call: ToolCall): FidelitySessionOutput
+ select(is_selected: bool): FidelitySessionOutput
	// an MCP tool, fidelity-session-output.select: the fidelity shown in every window; selecting a fidelity of a stage not chosen chooses its stage too
	-> GuidanceSelection.changed
+ choose_root(path: str): FidelitySessionOutput
+ add_root(path: str): FidelitySessionOutput
+ keep_roots(roots: list[Path]): None
+ choose_format(format: str, is_chosen: bool): FidelitySessionOutput
+ choose_formats(names: list[str], is_chosen: bool): FidelitySessionOutput
	// refused when leaving names out would leave no format chosen; a practice switched off takes the choice too
---<<raises>>--> LastFormatLeftOut
---<<holds>>--> WrittenFiles

## GuidanceSelection <!-- id:cl-gz5r2k -->

The guidance one session shows in every pane: the stages chosen, the practices and patterns on, the fidelities selected under them, and the format groups chosen. The selection is made of the objects a person turns: each StageSelection, PracticeSessionOutput, FidelitySessionOutput, FormatGroup, RulesCollection and Rule changes itself through its own tool, and the selection only tells its Session it changed, which moves the Session's version, the one notice every pane follows.

- **Holding the Choices.** The GuidanceSelection holds the session's stages, practices, fidelities and format groups.
- **Telling the Session.** The GuidanceSelection tells its Session at every change, so the pages waiting on the Session's version read the selection again.

+ GuidanceSelection(session: Session)
------
+ << association >> session: Session

// Holding the Choices
+ << composition >> stages: list[StageSelection]
+ << aggregation >> practices: list[PracticeSessionOutput]
	// the practices and the patterns, a pattern marked as one
+ << composition >> formats: list[FormatGroup]
+ fidelities: list[str]
+ covered_stages: list[str]
+ commands: dict[str, str]

// Telling the Session
+ changed(): None
	-> Session.changed
---<<saves fields>>--> Session
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## StageSelection <!-- id:cl-sk8w3m -->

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

## FormatGroup <!-- id:cl-fg2n7d -->

One group of formats the selected fidelities offer, such as Markdown or Drawio, and whether it is chosen; choosing a group chooses its formats on every selected fidelity that offers them.

+ FormatGroup(selection: GuidanceSelection, label: str, offering: list[FidelitySessionOutput])
------
+ << association >> selection: GuidanceSelection
+ label: str
+ offered: int
+ formats: list[str]
+ is_chosen: bool
----
+ load(session: str, label: str, call: ToolCall): FormatGroup
	-> ToolCall.session_named
+ choose(is_chosen: bool): FormatGroup
	// an MCP tool, format-group.choose; refused when it would leave a fidelity with no format chosen
	-> FidelitySessionOutput.choose_formats
	-> GuidanceSelection.changed
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter

## WrittenFiles <!-- id:cl-gn2u15 -->

The files one fidelity writes in a session (`session_output.written`): where it writes each format under its root, the files it declares there, whether any is there yet, and which the session's branch changed.

+ WrittenFiles(output: FidelitySessionOutput)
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
---<<matches declared paths with>>--> DeclaredFile
---<<lists the declared files as>>--> FileEntry

## LastFormatLeftOut : ValueError <!-- id:cl-u4e1i6 -->

Every format chosen for a fidelity was left out, so it would write in no format.

+ LastFormatLeftOut(fidelity: FidelityGuidance, formats: list[str])
------
+ fidelity: FidelityGuidance
+ formats: list[str]
----

## OutputRootRefused : ValueError <!-- id:cl-exriq4 -->

A path was chosen as the root a practice or a fidelity writes under that names no folder of the project: an empty path, a file, or a folder outside the project.

+ OutputRootRefused(path: str, reason: str)
------
+ path: str
----

# space/session

A *Session* is one named piece of work in `.sessions/{name}/`; *Sessions* are all of a checkout's sessions; its *SessionLog* records each action, a *PracticeSessionOutput* is what one practice has in it, its *FileManager* lists and reads the files under the folder it works in and the folder the project's `.context/config.json` names for each practice, and its *SessionFilter* holds the three areas it narrows its checkout's one graph to.

- **Purpose:** Keep the state of one piece of work — where it works, which practices it uses and where they write, the files it works with, the log of what was done, the handoff the next agent resumes from, and the reasons behind hard-to-reverse choices — so any chat or tool can pick the work up from its folder.
- **Seam (terms):** Sessions, Session, CallSessions, SessionLog, ChatLog, LogLine, HookLog, SessionsRead, SessionFolderHeldError
- **Dependencies (one-way):** space/session/practices, space/session/files, space/session/validation, harness/process, harness/annotations, harness/agent_tools, harness/installation, harness/hooks, harness/mcp, harness/guidance, harness/graph, harness/chat, harness/git, space/work_state, space/repo

## Sessions

The work sessions of one checkout: open ones in `.sessions/{name}/`, closed ones in `.sessions/_complete/`. Which one each chat has open is its part *OpenSessions*; `main` works on the whole repository and is open when no other is.

+ Sessions(project: Path | str)
------
+ << association >> repo: Repo
+ root: Path
+ folder: Path
+ backlog_folder: Path
+ << composition >> opened: OpenSessions
+ << composition >> listing: SessionListing
+ << composition >> held: HeldSessions
+ << composition >> answers: ServedAnswers
+ << composition >> file_manager: FileManager
+ names: list[str]
	// the sessions a person can open: main, then the open work sessions
+ open_session: Session
	// the one open in this checkout for a call that names no chat, as a page's
+ << composition >> graph: CheckoutGraph
	// 1
----
+ of_project(project: Path): Sessions
	-> CallSessions.of_project
+ folder_of(name: str): Path
+ all(): list[Session]
+ read_apart(): SessionsRead
	// goes on past a session.json it cannot read, where all stops at the first
+ named(name: str): Session | None
+ with_file(session_file: str): Session
	-> HeldSessions.load
+ create(name: str, workpath: Path | None = None, title: str = '', scope: str = '', parent: str = ''): Session
+ current(call: ToolCall | None = None): Session
	-> OpenSessions.current
+ switch(name: str = '', workpath: Path | None = None, create: bool = False, call: ToolCall | None = None): str
	// a name no session has is refused with UnknownSessionError unless create is true
	-> OpenSessions.switch
+ show(): Sessions
	// an MCP tool, sessions.show
+ open(name: str): Session
	// an MCP tool, sessions.open: the page's, where switch is the chat's; answers the session called name as the checkout it works in reads it, keeping nothing for the checkout, so two pages on one checkout keep a session each
	-> CallSessions.of_project
	-> HeldSessions.load
---<<creates>>--> Name
---<<calls of_project on>>--> Repo
---<<creates>>--> Session
---<<holds>>--> SessionListing
---<<holds>>--> HeldSessions
---<<holds>>--> OpenSessions
---<<holds>>--> ServedAnswers
---<<raises>>--> SessionNotFoundError
---<<reads the answering call from>>--> ToolCall
---<<creates all practices from>>--> PracticeCatalogue
---<<lists practices as>>--> CatalogPractice
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> AgentToolAnnotation
---<<annotated with>>--> Mcp
---<<annotated with>>--> Command

## CheckoutGraph

The one knowledge graph of a checkout (CDR 0007 of harness/graph; the person, 2026-12-16: "A session with named folders / files is now a filter on the repo graph; we don't create session specific graphs anymore"). Its *Sessions*, one for each checkout, make it once and keep it; every session working on the whole checkout holds it (`SessionGraph.graph`), so a second session of the same folder adds its own objects and its filter, never a second graph.

- **Making the Graph.** Made once, with the practices of the checkout's main session, which always exists and works on the checkout's top, and opened there by names; saved, its change log kept and its drawings stamped in `.sessions/main` (`Graph.saved_in`, `Graph.kept_in`).
- **Asking the Calling Session.** What differs from one session to another is asked of the session the call being answered is for (`Sessions.current(call)`), else the session that last asked for the graph (`asked_by`), else the main session: the practices switched on (*SwitchedOn*), the areas (*NarrowedBy*) and what each fidelity has in the session, its formats chosen, folders and reports (*SessionOutputs*, which each of the main session's practices asks, `PracticeGuidance.outputs_asked_of`, so `fidelity.session_output` answers the calling session's own and a second session's choices never change main's). A view a session draws reads its own session's switches and areas (`SessionGraph.viewed`).
- **Telling the Sessions.** It is the *WriteFailuresTold* and *MovesTold* of every graph of its checkout: a failure goes to the call's chat, else the checkout's chat; a rename or move of a story is followed in the idea file of every session of the checkout.
- **Letting Go.** It keeps when any session last asked for it; the idle sweep lets it go once none has in `IDLE_GRAPH_SECONDS`, saving what its file does not hold yet, and the next ask restores it from its saved file.
- **Carrying over a Session's Log.** As it is made, a log, its stamps and last drawings kept in the work folder of a session of the checkout before there was one graph are taken in: moved as they are when `.sessions/main` keeps none, so every position stays; else written through the graph by a synch and removed. A log that still waits on a hand edit is kept, and the chat told its file.

+ CheckoutGraph(sessions: Sessions)
------
- _made_unless_forgotten(): Graph | None

// Making the Graph
+ << composition >> graph: Graph
	// 1
+ made: Graph | None
+ main: Session
	// the main session, loaded once: the graph is made with its practices, and made again once they are made again
+ folder: Path
	// .sessions/main of the checkout
+ changes: ChangeLog
+ dropped_once(): GraphRebuilt | None

// Asking the Calling Session
+ working: list[str]
+ shown_areas: dict[str, list[str]]
+ session_output_of(fidelity: FidelityGuidance): FidelitySessionOutput | None
+ asked_by(session: Session): Graph
+ overlay(): None

// Telling the Sessions
+ lay(overlays: list[str]): None
+ failed(failure: FailedWrite): None
+ hand_edit(edit: HandEdit): None
+ taken_back(said: str, chat: str): None
+ moved(practice: str, moved_to: Callable[[str], str]): None

// Letting Go
+ let_go_when_idle(now: float): None
+ forget(): None
+ let_go(): None

// Carrying over a Session's Log
- _logs_taken_in(): None

## SessionGraph

A session's knowledge graph (`session.session_graph`). A session working on the whole checkout holds its checkout's one graph (*CheckoutGraph*, `Sessions.graph`) and makes none of its own; a session working in a folder of its own (`workpath`) still makes its graph rooted there and saved in its work folder, until that folder is a filter on the checkout's graph too (CDR 0007).

- **Holding the Graph.** `graph` answers the checkout's graph, or the workpath session's own, made once; asking for it counts as an ask of the checkout's graph, which the idle sweep reads.
- **Viewing the Graph.** A view reads the practices switched on, the areas and the guidance selection of this session, never of the session a call happens to answer for (`viewed`).
- **Letting Go.** `let_go_when_idle` and `forget` of a session on the whole checkout reach the checkout graph's sweep and never drop the graph another session holds; a workpath session's own graph is let go and forgotten as before.

------
----
+ node_at(practice: str, path: str): Node | None
+ lay(overlays: list[str]): None
- _made_unless_forgotten(): Graph | None

## SessionsRead

One read of a checkout's sessions that went on past a session.json it could not read: the sessions that read, in the board's order, and the failure of each that did not, which names its file.

+ SessionsRead()
------
+ sessions: list[Session]
+ failures: list[JsonFileUnreadable]
----

## SessionListing

Which folders in a checkout's `.sessions` hold a session (`sessions.listing`): main, the open work sessions, and the closed ones, never the folders the sessions share or what a closed session left behind among the open ones.

+ SessionListing(sessions: Sessions)
------
----
+ work_folders(): list[Path]
+ is_work_session(name: str): bool
+ is_open(folder: Path): bool
+ is_left_behind(folder: Path): bool
+ open_names(): list[str]

## HeldSessions

The one *Session* a checkout's sessions hold for each session folder (`sessions.held`), made the first time it is read, so every call in a session, from any chat, works on the same object, and held under the folder it moves to.

+ HeldSessions(sessions: Sessions)
------
----
+ load(folder: Path): Session
	// one Session is held for each session folder, so every call in a session, from any chat, works on the same object
	-> Session.placed
+ at(folder: Path): Session
+ moved(session: Session, moved_from: Path): None
+ removed(session: Session): None
---<<creates>>--> Session
---<<keeps>>--> Session

## OpenSessions

Which session each chat has open in one checkout, kept by the cdd server under `~/.cdd` (*WorkState*), never in the checkout, and switching a chat to another (`open_sessions.py`).

+ OpenSessions(sessions: Sessions)
------
----
+ state(chat: str): WorkState
+ name_for(chat: str): str
+ open(session: Session, chat: str): Session
+ current(chat: str): Session
+ close(session: Session, chat: str): None
+ ticket_of_worktree(): Session | None
+ switch(name: str, workpath: Path | None, create: bool, call: ToolCall | None): SwitchedSession
---<<creates>>--> WorkState
---<<creates>>--> SwitchedSession
---<<raises>>--> SessionNameRequiredError
---<<raises>>--> UnknownSessionError

## SwitchedSession

One switch of a chat to a session: the session opened, what the modules listening for an opening told the chat, and the notes the chat must read first, worded in `space/session/SESSION-SWITCH.md`.

+ SwitchedSession(session: Session, told_on_opening: str, asked_in_ticket_worktree: str | None = None, chat_works_in: Path | None = None)
------
+ session: Session
+ told_on_opening: str
+ opened_in_worktree_of: str
+ outside_worktree: Path | None
+ areas_unset: bool
	// a ticket's session with no primary area of change yet, told to run session.set_up_areas
+ instructions: str
	-> SessionLog.instructions

## CallSessions

The sessions of every project this process serves, each made once and held while it runs. Registered with *ToolCall* when `sessions.py` is imported, so the framework opens a call's session without importing space.

+ CallSessions()
------
----
+ of_project(project: Path | str): Sessions
+ saved_in(project: Path): Session
+ open_in(call: ToolCall): Session
+ of_chat(call: ToolCall): Sessions
+ named_in(session_file: str, call: ToolCall): Session
---<<creates>>--> Sessions
---<<calls of_project on>>--> Repo
---<<registers itself as the session opener with>>--> ToolCall

## Session

One named piece of work in a project, its record (session.json, idea file) kept in the main clone's `.sessions/{name}/` and everything else it writes in its work folder, the same folder in the worktree it works in when that is not the main clone: its ticket's own, or one a server serves. It holds where it works, the practices it uses, and its title; its log, files, handoffs, decision records, and chat injections are objects of their own, made with it. It holds no chat: a line a call logs points at that call's chat.

+ Session(sessions: Sessions, record_folder: Path)
------
+ name: str
	// its record folder's name
+ is_main: bool
	// whether it is main, the default session, which never closes
+ << association >> sessions: Sessions
+ << association >> repo: Repo
+ << composition >> checkout: SessionCheckout
+ << composition >> record: SessionRecord
+ << composition >> filter: SessionFilter
	// the three areas it narrows its checkout's graph to
+ << composition >> context_config: ContextConfig
	// the config.json of its checkout, made again when it is placed in another
+ workpath: Path | None
+ record_folder: Path
+ work_folder: Path | None
+ is_closed: bool
+ is_repository: bool
+ session_file: Path
+ session_file_from_project: str
+ work_root: Path
+ << composition >> graph: Graph
	-> SessionGraph.graph
+ << composition >> session_practices: SessionPractices
+ << composition >> session_graph: SessionGraph
+ workpath_from_checkout: str
+ title: str
+ scope: str
+ parent: str
+ fields: dict
+ reports_folder: Path
+ << composition >> practices: dict[str, PracticeSessionOutput]
+ latest_handoff: str
+ << composition >> log: SessionLog
+ << composition >> session_files: SessionFiles
+ << composition >> handoffs: Handoffs | None
+ << composition >> decision_records: DecisionRecords
+ << composition >> chat_injections: ChatInjections
+ version: int
	// moved on by every change to what the panes of the GuidancePage show: the session, its guidance selection, its pane layout, its selection
+ selection: list[str]
	// the node ids the parent pane selected
----
+ changed(): None
	// raises the version and answers every page waiting in after
+ after(version: int): Session
	// an MCP tool, session.after: answers once the version passes the one a page drew, so a late read never undoes a press
+ select(node_ids: list[str]): Session
	// an MCP tool, session.select: keeps what the parent pane selected and moves the version
+ from_file(session: str, call: ToolCall): Session
	-> ToolCall.session_named
+ placed(): Session
	// derives its checkout, then its work folder, then its workpath, in that one order
	-> SessionCheckout.own_worktree
+ context_folder(module: str = ''): Path
+ path_named(named: str | Path): Path
+ document_named(content: str = '', paths: list[str] | str | None = None): str
+ from_project(path: Path | str): str
	-> Repo.path_from_top
+ update(change: Callable[[SessionFields], object], said: str): None
	// changes the fields as session.json holds them now and queues the save on main
+ extra(owner: str): OwnedFields
+ save(): None
+ hook_log(filename: str): HookLog
+ keep_file(file: Path): Path
+ move_to_closed(): Session
+ move_to_archive(): Session
+ move_to_backlog(): Session
+ reopen(): Session
	-> Sessions.moved
+ practice(name: str): PracticeSessionOutput
+ refuse_if_main(action: str): None
	// raises MainStaysOpenError for main
+ close(call: ToolCall): None
	// closes the session for the calling chat; main, the default session, raises MainStaysOpenError
	-> OpenSessions.close
---<<raises>>--> MainStaysOpenError
+ choose_workpath(path: str = ''): Session
+ show(): Session
+ add_tag(word: str): None
+ keep_text(text: str): None
+ choose_overlays(overlays: list[str]): None
+ selection: SelectionPath | None
	// the node the parent pane selected and the path taken to it (Increment 3)
+ select(path: SelectionPath): Session
	// an MCP tool, session.select, called by Pane.select on the parent; moves the version, so every pane reads again on Session.after
+ commit_pass(message: str, correction: str = ""): Commit
	// an MCP tool, session.commit_pass (Increment 3, Track Changes In Git): commits only the files this pass's tool calls and node edits wrote since the last commit, never handed them, with its ChangeRecord as trailers; correction is the person's words when the pass corrects the one before it
	-> SessionLog.calls_since_last_commit
	-> [WorkingTree](../../repo/.context/repo-model.md#workingtree).changed_ranges
	-> [WorkingTree](../../repo/.context/repo-model.md#workingtree).commit
	---<<raises>>--> [NothingToCommitError](../../repo/.context/repo-model.md#workingtree)
+ overlay_for_call(overlays: list[str]): None
- _refuse_unknown_patterns(overlays: list[str]): None
---<<mixes in>>--> SessionFileTools
---<<mixes in>>--> SessionExplorer
---<<mixes in>>--> SessionGuidanceTools
---<<mixes in>>--> SessionLogTools
---<<mixes in>>--> SessionDecisionTools
---<<creates all practices from>>--> PracticeCatalogue
---<<creates>>--> PracticeSessionOutput
---<<calls work_in on>>--> PracticeGuidance
---<<creates and opens saved>>--> Graph
---<<creates>>--> SessionLog
---<<creates>>--> HookLog
---<<raises>>--> UnknownPracticeError
---<<annotated with>>--> Identity
---<<annotated with>>--> LanguageAdapter
---<<annotated with>>--> AgentToolSetAnnotation
---<<annotated with>>--> ToolSubject
---<<annotated with>>--> Skill
---<<annotated with>>--> Command
---<<annotated with>>--> AgentInstructionsAnnotation
---<<annotated with>>--> NoSessionLog

## SelectionPath

The *SelectionPath* is the node a person is on and the path taken to reach it, starting from a practice: a practice, then each node and the edge taken to the next, as in *stories*, *Add Book To Cart*, realized by, *Cart*, or across practices, *stories*, *Add Book To Cart*, shown on, the *Cart* screen. The Session keeps the parent's selection as one, each Pane keeps its open and selected nodes as them, and a NodeComment and a NodeCallout name their node by one, so a node is found by the links taken to it, never by its name or its lines.

- **Following the Path.** The SelectionPath answers the node it ends at, and the nodes on it of one practice, which a synced pane follows.

+ SelectionPath(steps: list[str])
------
+ steps: list[str]
	// the practice, then each node and the edge taken to the next
+ node: str
	// the last node: the one selected
+ nodes_of_practice(practice: str): list[str]
	// the nodes on the path of one practice, in order, so a pane follows the last of them

## SessionFileTools

Mixed into *Session*: the published tools that list, read, and write a session's files and put a file into a chat's context, each asking its *SessionFiles*. A toolset publishes the tools its class's bases declare under its own name, so they stay `session.*`.
------
----
+ read_file(path: str = ''): FileText
	-> SessionFiles.read
+ write_file(path: str, text: str): FileText
	-> SessionFiles.write
+ file(path: str, rules: bool = False, cross_file: bool = False, folds: bool = False, follows_selection: bool = False): SessionFile
+ add_to_chat_context(chat: str, path: str, start_line: int = 0, end_line: int = 0): Chat
+ reveal_file(path: str): FolderEntry
+ diagram_link(diagram: str, link: str): LinkedFile
+ page_files_folder(): str
+ choose_folder(title: str): str
+ listed_files(fidelities: list[str]): ListedFiles

## ListedFiles

The files a page lists for the session's guidance selection and the fidelities its link names, as the Files app's Session files and Changes show them: the files of those fidelities first, then every other file under the session's workpath, each once and only those the session says a page lists; and, when the formats chosen left out a file the page would list, the formats that left it out, so the page can say why its list is empty.

+ ListedFiles(answered: list[FileEntry])
------
+ files: list[FileEntry]
+ hidden_by_formats: list[str]

## SessionGuidanceTools

Mixed into *Session*: the published tools that read and change its guidance selection, which the session holds (`session.guidance`, a *GuidanceSelection* that changes itself and raises its own version).
------
----
+ guidance_selection(): GuidanceSelection
	// the selection's parts change themselves: a stage, a practice, a fidelity, a format group, a collection of rules or one rule, each by its own tool, so the session has no toggle that takes a part and a name
+ open_report(practice: str, fidelities: list[str]): ViolationsReport

## SessionFilterTools

Mixed into *Session*: the published tools that read and edit the three areas the session narrows its checkout's one graph to (CDR 0007 of harness/graph), which the session holds (`session.filter`).
------
----
+ areas(): dict[str, dict[str, list[str]]]
	-> SessionFilter.areas
+ set_area(area: str, practice: str, paths: list[str]): dict[str, dict[str, list[str]]]
	-> SessionFilter.set
+ work_out_areas(primary_area_of_change: dict[str, list[str]]): dict[str, dict[str, list[str]]]
	-> SessionFilter.work_out
+ add_to_area(area: str, practice: str, paths: list[str]): dict[str, dict[str, list[str]]]
	-> SessionFilter.add
+ remove_from_area(area: str, practice: str, paths: list[str]): dict[str, dict[str, list[str]]]
	-> SessionFilter.remove
+ area_nodes(call: ToolCall | None = None): dict[str, list[AreaNode]]
+ matching_nodes(text: str, call: ToolCall | None = None): list[AreaNode]
+ file_nodes(path: str, call: ToolCall | None = None): list[AreaNode]
+ add_file_to_area(path: str, area: str, call: ToolCall | None = None): AreaFileAdded

## SessionFilter

The three areas one session narrows its checkout's one knowledge graph to, in the person's words: the primary area of change (the new code, or the packages, epics, sub-epics, stories, scenarios and model nodes the work changes), the areas impacted (the nodes that use it, which may change a little and are tested again) and the areas depended on (the nodes it uses). Each area holds, by practice key, the paths of its nodes, kept in session.json as `filter`, such as `{"primary_area_of_change": {"stories": ["sell-books/fill-cart"]}}`; an empty area is left out of the file. A path put in an area must be a node's of the graph now, so a name is refused; a path taken out need not be, since the node may have been renamed or removed. The graph stays whole: rules and links still run on every node.
------
+ SessionFilter(session: Session)
+ nodes: dict[str, list[AreaNode]]
+ area_files: AreaFiles
----
+ areas: dict[str, dict[str, list[str]]]
	// every area, primary area of change first; one nothing was put in holds none
+ of(area: str): dict[str, list[str]]
+ set(area: str, practice: str, paths: list[str]): dict[str, dict[str, list[str]]]
	// refuses an unknown area (UnknownAreaError) and a path no node of the practice is at (NotANodePathError)
+ add(area: str, practice: str, paths: list[str]): dict[str, dict[str, list[str]]]
	// each path once, after those held
+ work_out(primary_area_of_change: dict[str, list[str]]): dict[str, dict[str, list[str]]]
	-> GraphNodePaths.reach
	// sets the primary area as given and the other two from the graph's links, in place of what they held
+ remove(area: str, practice: str, paths: list[str]): dict[str, dict[str, list[str]]]
+ << composition >> node_paths: GraphNodePaths
+ matching(text: str): list[AreaNode]
+ read_from(path: Path): list[AreaNode]

## GraphNodePaths

The session's knowledge graph asked whether a path is a node's: the one place the filter reads the graph. The graph opens by names, so it first lists every name and reads the files the paths asked of are in, all at once; and, to work out what links reach, the files that name a class of the primary area.
------
+ GraphNodePaths(session: Session)
+ opened: OpenedPaths
----
+ missing(practice: str, paths: list[str]): list[str]
	-> GraphReads.list_every_name
	-> GraphReads.open_files
	-> PracticeNodes.nodes_at_path
+ reach(primary: dict[str, list[str]]): tuple[dict[str, list[str]], dict[str, list[str]]]
	-> PracticeReading.files_unread_naming
	-> EdgeIndex.reaching
	-> EdgeIndex.leaving
	// the nodes outside primary and its tree whose links reach it (impacted) and those its links reach (depended on); a tree edge (direct, gathered) is no link, a property belongs to its class and a parameter to its operation, a container of the primary area is not reached, and a node under another reached node is said by that node
	// a practice the graph does not hold is refused (UnknownPractice)
+ nodes_of(area: Area): list[AreaNode]
+ matching(text: str): list[AreaNode]
+ read_from(path: Path): list[AreaNode]
+ files_of(area: Area): AreaFiles

## OpenedPaths

The node paths of a session's areas whose files its graph was asked to read, each by its practice with the files read for it, so they are looked for on the disk once and not again for every list. A practice's paths are opened again once a file the graph has not read, and the practice may read, is added or changed; a path, once the graph let go of a file read for it.

------
----
+ open(graph: Graph, paths_by_practice: dict[str, list[str]], stamps: FileStamps): None

## WrittenPlaces

The files and folders nodes are written in, gathered one node at a time with everything under it: a package's folder, a class's code and model documents, a story's map, its scenarios and its tests, and, for an epic or a story, the folder named by its path once a file of one of its stories is found there.

------
+ files: set[Path]
+ folders: set[Path]
----
+ add(node: Node): None

## AreaFiles

The files and folders a session's three areas hold, each named from the project's top, which the session's file lists name, a delete may take, and a check after an edit and a validate that names no file run on. A folder holds every file under it, one written later among them: a package's, or the folder an epic's or a story's scenarios and tests sit in. While no area holds anything they are every file.

------
----
+ whole(): AreaFiles
+ holds(path: str): bool
+ within(folder: str): list[str]

## ReadFromPath

What one practice reads from a file or folder a person adds to an area, at its highest: a folder's own node, such as its package, for the files under it, else each node no other read from it is above, such as each class of a code file, the epics of a story map or the scenarios of a scenarios file. A scenarios file's heading of a story the map holds says the story only where it holds no scenario of it.

+ ReadFromPath(reading: PracticeReading, path: Path)
------
+ highest: list[Node]
----
+ is_to_read(file: Path): bool

## AreaNode

A node one of a session's areas holds, or one found to put in an area, as a person reads it: the practice it is of, its path, its name and its kind, such as Story. Its name and kind are empty when no node of the graph is at the path now, such as a story renamed or removed since.

------
+ practice: str
+ path: str
+ name: str
+ kind: str

## AreaFileAdded

What adding a file or folder to one of a session's areas did, as the Files app's file menu tells it: the nodes the file holds that were added, each once, those the area already held, and the sentence the page says, naming them by name, the first three and how many more, and the area as a person reads it. A file the knowledge graph reads nothing from adds nothing and says so.

+ AreaFileAdded(path: str, area: str, added: list[AreaNode], already_held: list[AreaNode])
------
+ said: str
## SessionLogTools

Mixed into *Session*: the published tools that mark and read its log's loops, add notes to it, and hand its work on, each asking its *SessionLog* or its *Handoffs*.
------
----
+ mark_loop(call: ToolCall): str
	-> ChatLog.next_loop
+ read_loop(number: int | None = None): str
	-> SessionLog.read_loop
+ append_log(call: ToolCall, note: str = '', loop: int | None = None, paths: list[str] | None = None): str
	-> ChatLog.append_note
+ write_handoff(content: str = '', paths: list[str] | str | None = None): str
	-> Handoffs.write
+ read_handoff_format(): str
+ handoff_session(next_focus: str = ''): str
+ debug_session(choice: str = '', details: str = ''): str

## SessionDecisionTools

Mixed into *Session*: the published tools that list and write its Context Decision Records, which its *DecisionRecords* keep.
------
----
+ read_cdr_format(): str
+ list_cdrs(): str
+ write_cdr(slug: str, content: str = '', paths: list[str] | str | None = None): str
	-> DecisionRecords.write
+ record_decisions_session(): str

## SessionLog

The log of one session: `session.log`, one timestamped line per action, tool call, note, and loop marker, each ending with a pointer to the chat that caused it, and `session.err`, the full trace of each failure a log line points at. A chat writes its lines through `by(chat)`.

+ SessionLog(session: Session)
------
+ session: Session
+ path: Path | None
+ error_path: Path | None
+ << composition >> entries: list[LogLine]
+ << composition >> injected_rules: InjectedRules
+ last_loop_number: int
+ latest_loop_with_entries: int
----
+ latest(*verbs: str, stage: str = ''): LogLine | None
+ record(line: str): None
	// a session without a folder has a log that writes nothing
+ by(chat: ChatPointer | None): ChatLog
+ append_trace(failure: BaseException, tool: str): int
+ seed_first_loop(): None
+ loop_at(number: int): Loop
+ read_loop(number: int | None = None): str
+ loop_to_note(loop: int | None): int
+ instructions(): str
---<<creates>>--> LogLine
---<<creates>>--> ChatLog
---<<stamps lines with>>--> LogTimestamp
---<<raises>>--> LoopNotFoundError
---<<reads session path of>>--> Session

## ChatLog

The lines one chat writes in a session's log, each pointing at that chat; `no-chat` when none is known.

+ ChatLog(log: SessionLog, chat: ChatPointer | None)
------
+ << association >> chat: ChatPointer
----
+ line(line: str): None
+ validation(worked: FidelitySessionOutput, violations: list[str]): None
+ action(action: str, paths: list[Path], worked: list[FidelitySessionOutput] | None = None): None
+ guidance_action(action: str, worked: list[FidelitySessionOutput]): None
+ tool(tool_name: str, paths: list[str] | None = None): None
+ note(message: str, paths: list[Path] | None = None): None
+ append_note(note: str, loop: int | None = None, paths: list[str] | None = None): str
+ failure(failure: BaseException, tool: str = ''): None
	-> SessionLog.append_trace
+ next_loop(): Loop
+ mark_loop(): int
---<<records lines in>>--> SessionLog
---<<names practice and fidelity of>>--> FidelitySessionOutput

## LogLine

One line of a session log, which writes and reads itself: `<time> <verb> <words...>`. A chat's log (*ChatLog*) makes one for each of its operations.

+ LogLine(verb: str, subject: str = '', paths: Iterable[str | Path] = (), practices: Iterable[str] = (), fidelities: Iterable[str] = (), formats: Iterable[str] = (), detail: str = '', rules: str = '', chat: ChatPointer | None = None, time: str = '')
------
+ verb: str
+ time: str
+ subject: str
	// what the verb acted on: a tool's name, a note, a loop's number, a stage
+ detail: str
	// written after the names, such as a validate's findings
+ paths: list[str]
+ practices: list[str]
+ fidelities: list[str]
+ formats: list[str]
+ rules: str
+ chat: ChatPointer | None
+ written: str
	// verb, subject, paths, practices, fidelities, formats, detail, rules, chat, each left out when empty; the log stamps the time
+ text: str
+ words: list[str]
+ stage: str
+ loop_number: int | None
----
+ read(text: str): LogLine
	// a line as the log holds it: its time, its verb, and the rest of its words as its subject
+ names(fidelity: FidelityGuidance): bool
	// by the practice's key, or, in an older validate line, its class
---<<reads practice guidance of>>--> FidelityGuidance
---<<reads name of>>--> FidelityGuidance

## HookLog

A log a hook appends to while a session is open, such as `dispatch.debug` or the prompt log, in the `logs` folder of the session's work folder.

+ HookLog(path: Path)
------
+ path: Path
----
+ append(text: str): None
+ stamped(line: str): None
---<<stamps lines with>>--> LogTimestamp

## MainStaysOpenError : ValueError

Raised when a tool would close main, the default session, or a board tool would archive, delete, or shelve it or edit its text or tags (`Session.refuse_if_main`); `session.close` and `ticket.close` give this one refusal. Keeps what was asked of main.

+ MainStaysOpenError(action: str)
------
+ action: str
----

## NoSessionWorksInError : PermissionError

A project folder holding no .sessions folder and no clone, so no session works there and none of its files is served. It names the folder.

## UnknownSessionError : LookupError

`sessions.switch` to a name no session has, without create: nothing is made or opened. Names the name asked for and the sessions there are.

+ UnknownSessionError(name: str, there: list[str])
------
+ name: str
+ there: list[str]
----

## SessionFolderHeldError : RuntimeError

A session's record folder cannot be removed because a running program holds it open. Nothing in the folder was deleted; it names the folder.

+ SessionFolderHeldError(folder: Path)
------
+ folder: Path
----

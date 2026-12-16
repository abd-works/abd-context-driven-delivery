# agent_tools — class model (model fidelity)

Markdown channel for the *AgentToolSet* primitive. The module's purpose, seam, and dependencies are in [module-context.md](module-context.md); this document holds only its classes. *AgentToolSet* is the toolset the author marks with `@agent_toolset`; its members are *AgentTool* objects — *AgentOperation* for `@agent_tool` and *AgentInstructions* for `@agent_instructions`. Writing members out to MCP, skills, commands, rules, and hooks belongs to `harness/installation`, `harness/mcp`, and `harness/hooks`. *Mark*, *Destination*, and *Name* belong to `harness/annotations`, *Markdown* to `harness/markdown`, *Session* to `space/session`, *SubAgent* (the `sub-agent.sub_agent` operation) to `tools/sub_agent`, and *AgentToolsProbe* and *AgentToolsDiagnostics* to `harness/diagnostics`; they appear here only as names this module uses.

**Out of scope:** guidance actions (`harness/guidance_actions`, Generate, Validate, …) keep their own model, including *GuidanceAgentOperation*.

---

## Language companion                                             <!-- L -->

*AgentToolSet* is the toolset a practice or tool decorates with `@agent_toolset`. Callable members are *AgentTool* subtypes: *AgentOperation* (`@agent_tool`) runs Python; *AgentInstructions* (`@agent_instructions`) expands its body into a recipe the agent follows.

Each *AgentTool* exposes `kind`, `description`, `parameters`, `response`, and `input_schema`, read from the callable, and holds the **`toolset`** that made it. Both annotations use ordinary Python `self` (the toolset).

- `@agent_toolset` merges *AgentToolSet* onto the decorated class; do not subclass *AgentToolSet* directly. The class docstring is the toolset's **description**.
- Inside an `@agent_instructions` body, `tools(...)` names operations the agent calls while following the recipe, and `instructions(...)` includes another recipe inline. A recipe that includes itself is rejected when the class is decorated.
- *ExpansionMode* on the called toolset decides whether a nested recipe expands inline (`instructions`) or is listed as a tool to call (`tool`).
- `@toolset_collection` on a class makes it a *ToolSetCollection*; on a property it annotates one of the toolset's collections, whose children are published as nested toolsets.
- `@tool_subject` annotates the class method that loads the object a tool call acts on; a loader that takes `project` is handed the checkout the call names, and one that takes `call` is handed the call itself, so the session it opens names the calling chat. `@noSessionLog` keeps a repeated read out of the session log.
- `@subAgent` on a member puts the hand-off to a background sub-agent at the start of its description.
- A toolset's `parameter_notes` are added after the description of every tool that takes that parameter.

---

## AgentToolSet                                                   <!-- Md -->

Merged onto the decorated class by `@agent_toolset`.

AgentToolSet()
------
name: str
	// snake-case class name unless set
slug: str
	Interaction:
		return Name(domain_slug or class name).kebab
description: str
	Interaction:
		return (self.__class__.__doc__ or "").strip()
reference: ToolsetReference
	// the toolset's one name, its class; written "{module}:{Class}" where installers and the hook server pass it between processes
install_folder: Path
<< composition >> operations: dict[str, AgentOperation]
	// every @agent_tool on this instance, each made once with toolset=self
<< composition >> instructions: Mapping[str, AgentInstructions]
	// every @agent_instructions on this instance, each made once with toolset=self
tools: dict[str, AgentTool]
	// instructions, then operations (an @agent_tool wins the same name), then hooks, then collection tools; made once per instance
<< composition >> class_markdown: Markdown
	// the markdown beside the class, made once; a tool's one-word description expands through it
toolset_collections: list[ToolSetCollection]
mode: ExpansionMode
	Invariant: value is "instructions" or "tool"
	// classes whose tools run only through the practice or toolset that holds them; install and the hook server skip them
parameter_notes: dict[str, str]
	// parameter name -> note added after the description of each tool that takes it; every toolset origin has one
is_served_on_mcp: bool
	// true; a fidelity made apart from any practice says false, so the cdd server skips it
----
instruction(name: str): AgentInstructions
	// the @agent_instructions member called name; a recipe names its members by name in its source
published_name(tool: AgentTool): str
	// "{slug}.{name}"; a fidelity its practice holds publishes its own instructions under its slug alone
installed_as(tool: AgentTool): InstalledName
	// in its install folder, named by the tool; a guidance names its own instructions after itself, a fidelity after its slug in its practice's folder
listed_parts(): list[AgentToolSet]
	// the parts the file of its own tool lists, each with the call to its own tool; none, and a guidance's child toolsets
instructions_type(name: str): type[AgentInstructions]
	// AgentInstructions; a guidance publishes its own instructions member as a GuidanceInstructions
tools_published_to(destination: DestinationKind | None): list[AgentTool]
	// none when destination's publisher was never imported
	-> AgentTool.is_published_to
child_toolsets(): Iterator[AgentToolSet]
made(**context): AgentToolSet
	// this toolset, already made, so a reader that makes toolsets from their references takes a made one the same way
for_call(call: ToolCall): AgentToolSet
	// this toolset as the call works on it; self unless the toolset keeps state of one call (a guidance action)
session_for(call: ToolCall): Session | None
	// the session this toolset's tools log the call in
	-> call.session
validate(): None
	Invariant: a recipe body names callable operations only through tools(...) and nested recipes only through instructions(...)
	Invariant: nested instructions(...) may not form a cycle
	// also runs at @agent_toolset decorate time, on the class
	// raises AgentToolValidationError

## AgentTool                                                      <!-- Md -->

One member of a toolset an agent can see and call.

AgentTool(name: str, callable: Callable, toolset: AgentToolSet)
------
name: str
callable: Callable
toolset: AgentToolSet
	Invariant: the toolset instance that made this member
slug: str
	// the toolset's slug
deploy_name: str
	// the name a destination's annotation gives for its installed file, such as a @command's name, else name
	-> annotation_kinds.deploy_name_of(callable)
mcp_name: str
	-> toolset.published_name(self)
kind: str
	// "tool", "instructions", or "none"
docstring: str
description: str
	// the docstring expanded once through the toolset's class_markdown
listed_description: str
	// what the MCP tool list says: its description; a GuidanceInstructions lists its opening paragraph
served_body: str
	// what its installed file says above the call to it: its docstring, unless "overview" names the section the server returns
parameters: dict[str, str]
response: str | None
<< composition >> parameter_schema: ParameterSchema
	// made once from callable
input_schema: dict
	-> parameter_schema.json_schema
destinations: tuple[DestinationKind, ...]
	// where install publishes this tool, in the order the destinations were defined
	-> annotation_kinds.destinations_of(callable)
----
is_published_to(destination: DestinationKind | None): bool
	// never when destination's publisher was never imported
	-> destination.publishes(callable)
invoke_line(): str
	// the "Use MCP tool:" line a skill or command ends with
invoke(arguments: dict | None = None, *, project: Path | None = None): Any
	-> answer(ToolCall(arguments, project))
answer(call: ToolCall): Any
	// runs on the toolset made for the call; a callable annotated as taking the project is handed call.project
	-> _on(toolset.for_call(call)).log_session_invocation(call)
	-> parameter_schema.coerced
	// then call the callable
	// raises CallNamesNoProject when the callable takes the project and the call names none
_on(toolset: AgentToolSet): AgentTool
	// this tool on a toolset of the same class made for one call
log_session_invocation(call: ToolCall): None
	// skipped for ping calls and @noSessionLog members, and for a call that works in no session
	-> toolset.session_for(call).log.tool

## AgentOperation : AgentTool                                     <!-- Md -->

AgentOperation(name: str, callable: Callable, toolset: AgentToolSet)
------
	Invariant: kind == "tool"
----

## ToolCall                                                      <!-- Md -->

One call of a tool: the arguments its caller sent, the folder of the project the calling chat works on, and that chat. A tool reads its project, its chat, and the session open there from its own call, because one cdd server answers every chat.

ToolCall(arguments: dict | None = None, project: Path | None = None, chat: ChatPointer | None = None)
------
arguments: dict
project: Path | None
chat: ChatPointer | None
session: Session | None
	// the session saved as open in the project's checkout, read once for this call; none when the call names no project or no opener is registered
	-> SessionOpening.open_in(self)
reporter: Callable[[str], None] | None
	// whoever listens to the call's progress, such as the MCP host's notifications; none for a call made in process, which reports nowhere
----
report_progress(message: str): None
	// tells reporter; nothing when no one listens. The function report_progress(message) reports to CALLS_BEING_ANSWERED.current, and a call
	// answered inside another that has no reporter of its own reports to the other's
sent(arguments: dict | None, project: Path | None): ToolCall
	// the chat named in the arguments is taken out and kept as the call's chat
	-> ChatPointer.taken_from
session_named(session_file: str): Session
	// the session a board command names by its session.json
	-> SessionOpening.named_in(session_file, self)
as_sent(): dict
	// the call as one lane's server hands it to the other's: tool, arguments, project, chat
from_sent(sent: dict, mcp_host: AnsweringMcpHost): ToolCall
	// the call another lane handed this one, which mcp_host answers for the chat that sent it

## SessionOpening                                                <!-- Md -->

How the process's calls open their sessions: the one *SessionOpener* space/session registers when it is imported, so this module never imports space. The process keeps one, `SESSION_OPENING`.

SessionOpening()
------
opener: SessionOpener | None
----
open_with(opener: SessionOpener): None
	// space/session registers its opener when it is imported
saved_in(project: Path): Session | None
	// the session saved as open in project's checkout, for work that serves no call, such as a hook event or a probe
	-> SessionOpener.saved_in(project)
open_in(call: ToolCall): Session | None
	-> SessionOpener.open_in(call)
named_in(session_file: str, call: ToolCall): Session
	-> SessionOpener.named_in(session_file, call)
	// raises SessionsNotLoaded when no opener is registered

## SessionOpener                                                 <!-- Md -->

How a call finds the sessions it works in. A protocol: the module that keeps sessions (`space/session`) implements it.

SessionOpener
------
----
saved_in(project: Path): Session
open_in(call: ToolCall): Session
named_in(session_file: str, call: ToolCall): Session

## ChatPointer                                                   <!-- Md -->

The chat a tool call came from: its id, its transcript file, and the transcript lines the call covers. Every session.log line a call writes ends with it, so `read_loop` can put the chat's words back under the line.

ChatPointer(chat_id: str, transcript: Path | None = None, lines: str | None = "")
------
id: str
transcript: Path | None
lines: str
	// a range such as "1-40"
is_missing: bool
	// true for the no-chat pointer
line_range: tuple[int, int]
----
of(chat_id: str, transcript: str | Path | None, lines: str = ""): ChatPointer | None
taken_from(arguments: dict | None): tuple[ChatPointer | None, dict]
	// the chat named in a call's arguments, and the arguments left for the tool
from_claude_chat(chat_id: str): ChatPointer | None
in_log_line(line: str): ChatPointer | None
transcript_text(): list[str]

## AgentInstructions : AgentTool                                  <!-- Md -->

AgentInstructions(name: str, callable: Callable, toolset: AgentToolSet, defining_class: type | None = None)
------
	Invariant: kind == "instructions" unless the callable is also annotated @agent_tool
defining_class: type | None
	// the class defining a parent class's recipe another defers to; none for the toolset's own
prompt: tuple[str, ...]
tools: list[str]
	// deferred operation names from tools(...), merged with those of every nested instructions(...); read-only
<< composition >> recipe_source: RecipeSource
	// parsed once from callable; every expansion of this recipe reads it
----
for_callable(callable: Callable, toolset: AgentToolSet): AgentInstructions
	-> toolset.instruction(callable name)
expand(arguments: dict): ExpansionResult
	// raises RecipeLineFailed when a recipe line raises
answer(call: ToolCall): str
	// the instructions an agent follows for this call, expanded by the toolset made for it, with the session context of a guidance action appended
	-> _on(toolset.for_call(call)).log_session_invocation(call)
	-> expand
members_of(target: RecipeTarget): ToolsetMembers
member_of(target: AgentToolSet, member: str): AgentInstructions
	-> target.instruction(member)
provider_of(owner: RecipeTarget, provider_name: str): Any
parent_recipe(): AgentInstructions | None
	// the same-named recipe on the nearest class above defining_class, holding the class that defines it, for a recipe
	// that defers to its parent

## InstalledName                                                  <!-- Md -->

Where install puts the files of one tool of a toolset, and what it names them; the toolset answers it (`installed_as`), so an installation names no practice or fidelity.

InstalledName(folder: Path, stem: str | None = None, is_own: bool = False)
------
folder: Path
	// the folder the toolset's files go in, as the toolset knows it
stem: str | None
	// the name its files are named by within folder; none for a toolset named by its own folder
is_own: bool
	// the toolset's own tool, named after the toolset alone

## RecipeExpansion                                                <!-- Md -->

One expansion of one recipe for one call's arguments; made per expansion, so two calls never share what it collects.

RecipeExpansion(instructions: AgentInstructions, arguments: dict | None, expanding: frozenset)
------
prompt: tuple[str, ...]
tools: list[str]
result: str
	// what the recipe's return gave for this call; a recipe that only defers to its parent gives its own return, else its parent's
----
run(): RecipeExpansion
	// raises RecipeLineFailed for a line that raises, RecipeCallsItself for a recipe that expands back into itself

## RecipeSource                                                   <!-- Md -->

What a recipe's source says, read without running it. @agent_instructions holds one on the function it annotates as its module loads, and every expansion reads that one, so an instruction runs from the source its server loaded whatever is written to its file later.

RecipeSource(recipe: Callable)
------
module: ast.Module
	// parsed once
function_def: ast.FunctionDef
only_defers_to_parent: bool
returned: ast.Return | None
	// the first return, which an expansion evaluates for the call's result line
----
member_on_self(node): str | None
provider_member(node, roots): tuple[str, str] | None
loop_providers(): set[str]

## RecipeFiles

The lines of each Python file that declares a recipe, as the file was when its module was loaded, read once for each version of the file. A running server keeps the code it loaded, so it keeps that code's text too: an edit of the file would make its line numbers point at another function.

## RecipePlaceholders                                             <!-- Md -->

RecipePlaceholders(arguments: dict, parameter_names: set[str], toolset: RecipeTarget | None = None)
------
----
filled(template: str): str
	// {{name}} from arguments, {{self.attribute}} from the toolset
	// the arguments are the call's with each optional parameter's default (ParameterSchema.with_defaults), so a call
	// that sends only the required arguments fills every placeholder

## ExpandedRecipe (protocol)                                      <!-- Md -->

What a *RecipeExpansion* asks of the operation it expands: its toolset, callable, recipe source, parameter schema,
parent recipe, and the members and providers its lines name. *AgentInstructions* answers it, so recipe.py imports no
toolset class.

## ToolsetMembers                                                 <!-- Md -->

The members of one toolset class and which of them its annotations make tools. The class holds them (`ToolsetMembers.of(owner)` keeps them on the class itself), so each class is walked once and no process-wide table is kept.

ToolsetMembers(owner: type)
------
annotated: list[tuple[str, ClassMember]]
tool_names: set[str]
instruction_names: frozenset[str]
<< composition >> declared: DeclaredMembers
	// every member the class declares, walked once
<< composition >> subject_loader: ToolSubjectLoader
	// the class's @tool_subject loader, read once
----
of(owner: type): ToolsetMembers
	// the members owner holds, made and kept on owner the first time they are asked for

## DeclaredMembers                                                <!-- Md -->

Every function, class or static method, and property getter one class declares, walked once.

DeclaredMembers(owner: type)
------
every: list[tuple[str, ClassMember]]
----
as_declared(name: str): object
	// the attribute as the nearest class in the class order defines it
callable_on(instance, name, member): Callable

## ToolsetReference                                               <!-- Md -->

The one name of a toolset: its class, by its module and its own name. It is text, `{module}:{Class}`, only where it crosses a process (configuration, a `hook-handlers.json`, a skill's shell command), and is parsed back there.

ToolsetReference(module_name: str, class_name: str, toolset_class: type | None = None)
------
toolset_class: type
	// the class it was made from, else imported from its module
	// raises TypeError for a class that is not an @agent_toolset
----
of(toolset_class: type): ToolsetReference
parsed(text: str): ToolsetReference
	// raises ValueError for text that names no class
made(**context): AgentToolSet
	// the toolset, made with the constructor's arguments a configuration gives
	-> ToolsetMembers.of(toolset_class).subject_loader.made(context)

## ToolsetValidator                                               <!-- Md -->

ToolsetValidator(toolset_class: type)
------
----
validate(): None
	// raises AgentToolValidationError

## ToolSubjectLoader                                              <!-- Md -->

ToolSubjectLoader(toolset_class: type)
------
loader: Callable | None
	// the @tool_subject classmethod, found once, given the call's project or the call itself when it takes them
----
on_subject(operation): Callable
	// the operation as the tool that first loads its subject with the class loader (an _OperationOnSubject)
made(context: dict): AgentToolSet
	// a toolset of the class; a class with a loader is made without its constructor
given_the_call(operation: Callable): Callable
	// project and call left out of the signature; the tool hands them over from the ToolCall it serves (TakesFromCall)

## ExpansionMode                                                  <!-- Md -->

ExpansionMode(value: str)
------
value: str
	Invariant: value in ("instructions", "tool")
----

## ExpansionResult                                                <!-- Md -->

ExpansionResult(instructions: str, tools: list[str], result: str)
------
instructions: str
tools: list[str]
result: str
----

## ToolSetCollection                                              <!-- Md -->

Named child toolsets, iterated in entry order. The collection itself may have tools.

ToolSetCollection(entries: dict | None = None, parent: Any = None)
------
entries: dict[str, AgentToolSet]
parent: Any
name: str
slug: str
reference: ToolsetReference
tools: dict[str, AgentTool]
	// tools declared on the collection, not on its entries
----
attach(instance: Any, name: str | None = None): None

## Collect                                                        <!-- Md -->

`@collect` on a collection property: the same-named property gathered across the collection's children, joined as text or wrapped in the return type.

Collect(operation: Callable): property
------
----
of(collection: Any, name: str, return_type: Any): Any

## ParameterSchema                                                <!-- Md -->

The parameters a caller passes to one callable, read from its type hints, so the schema MCP publishes and the arguments it hands on agree.

ParameterSchema(callable: Callable)
------
json_schema: dict
----
coerced(arguments: Mapping): dict
	// text sent for a Path parameter becomes a Path

## AgentToolValidationError : Exception                           <!-- Md -->

AgentToolValidationError(message: str, recipe: Callable, lineno: int | None = None)
------
class_name: str
action_name: str
lineno: int | None
----

## CallNamesNoProject : Exception                               <!-- Md -->

A tool that acts on a project's objects was called without naming the project.

CallNamesNoProject(tool: str)
------
tool: str
----

## RecipeLineFailed : Exception                                   <!-- Md -->

A line of an `@agent_instructions` recipe raised while the recipe was expanded.

RecipeLineFailed(recipe: Callable, line: ast.AST, cause: BaseException)
------
recipe_name: str
line_source: str
path: str
lineno: int
----

---

## RecipeSourceNotRead

The function at a recipe's lines of its file is not the recipe, or the file is gone: the call is refused, naming the operation and the file, and never answered with another function's steps or with none.

## Deploy boundary (installation)                                 <!-- Mu -->

| Concern | Owner | Reads from this module |
| ------- | ----- | ---------------------- |
| Skill, command, and rules markdown | `SkillInstallation`, `CommandInstallation`, `RulesInstallation` (each a `FileInstallation`) | live toolset: `description`, `tools_published_to(destination)`; `AgentTool.is_published_to`, `AgentTool.invoke_line`; `AgentInstructions.expand` |
| MCP enrollment | `McpInstallation.write` (records each operation), `ProjectToolsets` (enrolls it at start) | each member's `mcp_name`, `kind`, `description`, `parameters` |
| Runtime call | `ProjectToolsets` | `AgentTool.invoke(arguments, project=...)`, the project of the runtime the call's project names |
| Hooks | `HookInstallation`, `HookDaemon`, `HookServer` | `tools_published_to(Hook)`, `AgentTool.is_published_to(Hook)`, `Hook.name_given(tool.callable)` for the event, `@hosted_only` |

## MissingFromServedCode : Exception

A failure meaning a call named something the code its server runs does not have: a tool it does not publish, or an app no module of it registers. The cdd server answers such a failure with the code each lane runs and what to do (harness/mcp's ServedCodeLacks), since it comes from a caller built from other code than the server runs, or, when both lanes lack it, says it is missing from both (MissingFromBothLanes). A file damaged on disk is not one: reloading or restarting does not mend it, so it keeps its own failure, naming the file and line.

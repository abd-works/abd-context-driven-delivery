# Session validated with the cdd_tool overlay

What the graph rules find on `space/session` with the cdd_tool overlay applied, the schema violations listed apart from
the rule violations, each matched against the open points and the 16 differences of
[session-as-loaded.md](session-as-loaded.md). Neither the schemas nor `session.yaml` were changed to make any of them go
away. Card 264895ac17ed, 2026-12-18, read again once annotations became nodes.

**How it was read.** The 118 Python files of `space/session` (its code and its unit specs, without the heavy specs) and
its `.context/module-context.md` were copied into a folder of their own and read whole by Clean Engineering at the code
fidelity, with Stories open and the cdd_tool overlay applied, then the rules were run: the same reading and the same
checks a validate runs on a session's graph. The read took 4.1 seconds, the overlay 0.02 and the rules 0.24. It is not
yet the `validate` call itself: the graph-fixes session has not chosen the cdd_tool overlay, and the cdd server does not
serve these commits until the next install. That call is still to run.

**What the overlay typed:** 3 domain modules (`space.session`, `space.session.files`, `space.session.practices`), 7
domain classes (`Session`, `Sessions`, `FixSending`, `FileComments`, `FileManager`, `PracticeSessionOutput`,
`FidelitySessionOutput`), 7 shared bases, 79 agentic operations, 4 agentic instructions, 37 data fields, 83 MCP tools,
9 skills, 6 commands and 12 CDD annotations, linked by 337 `annotations` links. Clean Engineering read 26 annotation
nodes, linked by 1,095 `annotatedWith` edges. Reading the whole folder brings in `SessionExplorer`, so difference 1 is
gone.

**Two `@agent_tool` here.** `harness` is outside this read, so a use through the package
(`from harness.agent_tools import agent_tool`, 59 uses) names `harness.agent_tools.agent_tool`, and a use from the file
that declares it (`from harness.agent_tools.agent_tools import agent_tool`, 20 uses) names
`harness.agent_tools.agent_tools.agent_tool`: two annotation nodes and two CDD annotations of one spelling. A read that
holds `harness`, as the load of [session-as-loaded.md](session-as-loaded.md) and a read of the whole repository do,
follows the package's `from .agent_tools import *` and holds one (difference 15; `annotation_links_spec`, "passed on by
a star import of its package").

## Schema violations after card 70268cfcb72f: 74

Card 70268cfcb72f, 2026-12-18, typed the installers, the generated TypeScript of each domain class annotated
`@language_adapter(language="typescript")` and the hand-written TypeScript that imports it, and the person had
`publishedBy` taken out of the five published types. To count what each did, the same files were read three times,
with only the code and the schema changed between them:

**How it was read.** The 118 Python files of `space/session` read before, without the heavy specs, its
`.context/module-context.md`, and 17 more files: `harness/installation/{installer,destination,files,language_adapter,data_class}.py`,
`harness/mcp/{mcp_server,mcp_annotations}.py`, `harness/hooks/{hook_installation,hooks}.py`,
`harness/annotations/annotation.py`, `harness/agent_tools/agent_tools.py`, their packages' `__init__.py`, and
`panel/apps/guidance_panel/`'s `guidance-panel.ts`, `guidance-page.tsx`, `server.ts` and `server/files-routes.ts`: 135
files, copied into a folder of their own and read whole by Clean Engineering at the code fidelity with Stories open and
the cdd_tool overlay applied, then `conforms-to-schema` run. The rules were not run again.

| Read | Code | Schema | Schema violations | Read time | Overlay's own read |
|---|---|---|---|---|---|
| Before | before the card (ab3641f40) | with `publishedBy` | 109 | 5.85 s | 0.006 s |
| The line taken out | before the card | without `publishedBy` | 8 | 5.92 s | 0.006 s |
| After | the card's (afabc9aaa) | without `publishedBy` | 74 | 5.89 s | 0.015 s |

**Which part of the change is which.** All of the drop from 109 is the removed line: 101 `publishedBy` findings (83 MCP
tools, 9 skills, 9 commands) go with it, leaving the 8 `testedBy`. The links the card made, each installer's `publishes`,
`reads` and `generates`, the generated side's links and the app's, remove none of those 101, since what they say is now
said from the installer's side, which no published type requires. They add 66 findings instead, all on nodes the
overlay types for the first time, so each is either a link the code really lacks or a line of the schema no code can
meet. The read takes the same time; the overlay's own read grows by 0.009 s, well within the second the card allows.

| Count | Finding | Which point |
|---|---|---|
| 39 | A generated node has no `refines` relationship to a Clean Engineering node: 7 models, 7 adapters, 7 clients, 4 edits, 7 view states, 7 views | Open point 6 of [session-as-loaded.md](session-as-loaded.md): the schema and the code disagree |
| 10 | `CddInstaller` has no `reads` relationship to `CddAnnotation`: every installer but `McpInstallation`, `SkillInstallation` and `CommandInstallation` | Open point 9 of session-as-loaded.md: the schema and the code disagree |
| 7 | `CddGeneratedAdapter` has no `through` relationship to `CddBaseComponent` | Difference 5: the base components are not typed |
| 7 | `CddGeneratedView` has no `composes` relationship to `CddBaseComponent` | Difference 5 |
| 1 | `CddAppServer` has no `through` relationship to `CddBaseComponent` | Difference 5 |
| 1 | `CddAppServer` has no `instantiates` relationship to an adapter | Open point 7 of session-as-loaded.md: the schema and the code disagree |
| 1 | `CddApp` `panel.apps.guidance_panel` has no `page` relationship to `CddAppPage` | Difference 6: a real finding, `GuidancePage` draws no generated view |
| 8 | `CddDomainClass` has no `testedBy` relationship to `CddDomainStory`: the seven of before and `Installer` | Difference 4 |

**What the overlay typed:** 4 domain modules, 8 domain classes (`Installer` beside the seven of before), 7 shared bases,
82 agentic operations, 4 agentic instructions, 37 data fields, 83 MCP tools, 9 skills, 9 commands and 11 CDD
annotations; 13 installers; 7 each of generated models, adapters, routes, clients, view states and views, and 4
generated edits, one for each of the seven domain classes annotated `@language_adapter(language="typescript")`, edits
only for the four with an identity; 1 app with its root and its server. `@agent_tool` is one annotation here, since
`harness` is in the read.

## Schema violations before card 70268cfcb72f: 117

On 2026-12-18 the person had `publishedBy` taken out of the published types, after this run, as `readBy` came out of
`cddAnnotation` before it: the first three lines of the table below are no longer reported. The figures are left as
they were measured.

What `conforms-to-schema` finds: a node that lacks a relationship its schema type requires, leads to too few or too many
nodes by one, or leads by one to a node of a type the schema does not name. Before annotations were nodes it found 225;
the 120 "has no annotations relationship" are gone, and 12 "has no readBy" are new.

| Count | Finding | Which point or difference |
|---|---|---|
| 83 | `CddMcpTool` has no `publishedBy` relationship to `CddInstaller`, which the cdd_tool pattern schema requires | Difference 2 |
| 9 | `CddSkill` has no `publishedBy` relationship to `CddInstaller` | Difference 2, for the skills of difference 7 |
| 6 | `CddCommand` has no `publishedBy` relationship to `CddInstaller` | Difference 2 |
| 12 | `CddAnnotation` has no `readBy` relationship to `CddInstaller`: each of the 12, `@agent_tool` twice | Difference 2; for `@idempotent`, `@noSessionLog`, `@long_call` and `@waits_for_news` also difference 12, since no installer reads them |
| 7 | `CddDomainClass` has no `testedBy` relationship to `CddDomainStory`: all seven domain classes | Difference 4 |

`readBy` was taken out of `cddAnnotation` on 2026-12-18, after this run: no load ever made the link, so the line
reported every annotation and said nothing about any of them. The 12 are no longer reported, which leaves 105 by
subtraction; validate has not been run again since.

The checks of a count outside a written cardinality and of a link to a node of a type the schema does not name find
nothing here: every base class of the seven domain classes is a shared base, every `annotations` link leads to a
`CddAnnotation`, and every `refines` leads to the one Clean Engineering node of the type the schema names. Clean
Engineering's own schema lets a class have any number of base classes, so `Session`'s seven no longer count.

## Rule violations: 628

What the Clean Engineering rules find on the same nodes, the same 628 as before annotations were nodes: no rule reads an
annotation node yet. They are found on the Clean Engineering classes and operations; none is found on a node of the
overlay, though its `is:` type carries the same rules (open point 3). The rules marked "compares files" compare these
files with the rest of the repository, which this read did not hold: their counts here are high, and only a validate on
the session's whole graph gives the true ones.

| Count | Rule | |
|---|---|---|
| 241 | `check-use-the-graph-cannot-see` | compares files |
| 125 | `operation-has-a-proving-test` | compares files; the story tests are outside this read |
| 57 | `put-logic-on-the-owning-resource` | compares files |
| 38 | `delete-unused-operations` | compares files |
| 27 | `use-typed-signatures` | |
| 25 | `make-module-only-operations-private` | compares files |
| 20 | `hold-state-on-the-object-not-in-parameters` | compares files |
| 19 | `limit-operation-parameters` | |
| 18 | `prefer-class-operations` | |
| 15 | `keep-classes-single-responsibility` | |
| 12 | `seam-names-current-code` | compares files |
| 8 | `declared-exception-raised-by-a-test` | compares files |
| 6 | `prefer-instance-operations` | |
| 4 | `use-explicit-dependencies` | |
| 3 | `use-intention-revealing-names` | |
| 2 | `avoid-vague-parameter-names` | |
| 2 | `keep-operations-small-focused` | |
| 1 each | `do-not-invent-parallel-object-models`, `simplify-control-flow`, `keep-operations-single-responsibility`, `use-exceptions-properly`, `never-swallow-exceptions`, `errors-out-of-existence` | |

By file, `session.py` holds 105, `practices/guidance_selection.py` 45, `practices/practice_session_output.py` 41,
`files/file_comments.py` 34, `session_record.py` and `sessions.py` 33 each.

The rules the cdd_tool schema lists on its types (`domain-lives-in-python`, `tool-stays-thin`,
`calls-answer-in-ten-seconds`, `report-progress-on-long-calls`, and the others) have no check yet, so the graph finds
none of them; card 70268cfcb72f writes them.

## The open points and the differences, as validate finds them

| | What | Found by validate |
|---|---|---|
| Open point 1 | Built-in and standard-library decorators keep annotation nodes | No: they have no overlay node, and no rule finds anything on an annotation node |
| Open point 2 | A project decorator declared with `def` gets no annotation node | No: none of `space/session`'s decorators is one |
| Open point 3 | Rule findings land on the Clean Engineering node only | Yes: 628 rule violations, none on an overlay node |
| Open point 4 | `readBy` on annotations no installer reads | Closed: `readBy` is out of the schema |
| 1 | `SessionExplorer` missing | Gone: the whole folder was read |
| 2 | No `publishedBy`, no `readBy` | Closed: both are out of the schema; the 98 `publishedBy` violations this run found are no longer reported |
| 3 | No installed command file | No: a path is no relationship |
| 4 | No `testedBy` | Yes: 7 schema violations |
| 5 | No `generates` | No: `[0..*]` requires none, and its `where:` constraint (generates is empty unless languageAdapter is given) is not checked |
| 6 | No app, no Stories or UX part | No: nothing requires a link from the Python side to them |
| 7 | Nine skills the example lacks | No violation; their `publishedBy`, in the 9 above, is out of the schema |
| 8 | Four agentic instructions the example lacks | No violation; each links to its CDD annotations |
| 9 | Five CDD annotations the example draws none of | No violation |
| 10 | `returns` the example does not write | No: `returns` is `[0..1]` |
| 11 | No `kind` on a CDD annotation | No: the schema check judges only relationships, and `kind` is a value |
| 12 | No installer reads four annotations | Closed: `readBy` is out of the schema |
| 13 | A data field links only to `@data_field` | No: `[1..*]` is met by `@data_field` |
| 14 | Where a CDD annotation sits | No: a path is no relationship |
| 15 | Two `@agent_tool` in this read | No violation since `readBy` left the schema |
| 16 | `longCall` on no operation of the example | No: `longCall?:` is optional |

## The where: constraints, unnamed

The three schemas write 77 `where:` constraints, and none has a name. The schema reader skips them, so no check reads
any. They are listed here for the person to see before any is named or built on.

**Clean Engineering** (`practices/clean_engineering/model/schema.yaml`), 47 constraints

| Type | Line | Constraint |
|---|---|---|
| `cddDomainModule` (typed on space/session today) | [51](../practices/clean_engineering/model/schema.yaml#L51) | moduleContext is its .context/module-context.md, from the working copy's root, none when it has none |
| `cddDomainClass` (typed on space/session today) | [69](../practices/clean_engineering/model/schema.yaml#L69) | it holds the state, every rule and every decision of one domain object |
| `cddDomainClass` (typed on space/session today) | [70](../practices/clean_engineering/model/schema.yaml#L70) | toolset is the name every tool of it starts with, the class's name in kebab case, such as session or backlog-item; the toolset is the class as it is published, not a class of its own |
| `cddDomainClass` (typed on space/session today) | [72](../practices/clean_engineering/model/schema.yaml#L72) | languageAdapter is the language its @language_adapter names, such as typescript; none for a class no other language reads |
| `cddDomainClass` (typed on space/session today) | [73](../practices/clean_engineering/model/schema.yaml#L73) | identity lists what names one object, as @identity writes it, such as session_file |
| `cddDomainClass` (typed on space/session today) | [74](../practices/clean_engineering/model/schema.yaml#L74) | generates is empty unless languageAdapter is given |
| `cddSharedBase` (typed on space/session today) | [86](../practices/clean_engineering/model/schema.yaml#L86) | it publishes no tool under its own name; each cddDomainClass that extends it publishes its operations under that class's toolset, as SessionLogTools gives Session its mark_loop and append_log tools |
| `cddDataField` (typed on space/session today) | [100](../practices/clean_engineering/model/schema.yaml#L100) | key is the name the data carries it by when @data_field(key=...) gives one |
| `cddDataField` (typed on space/session today) | [101](../practices/clean_engineering/model/schema.yaml#L101) | sourceFile is true for a field typed Annotated[str, SourceFile], which every view opens the same way |
| `cddAgenticOperation` (typed on space/session today) | [116](../practices/clean_engineering/model/schema.yaml#L116) | annotations lists each annotation written on it, such as @mcp, @agent_tool, @edits, @long_call; what each use wrote, its arguments and keywords, stays in the annotations fact of the operation Clean Engineering read |
| `cddAgenticOperation` (typed on space/session today) | [117](../practices/clean_engineering/model/schema.yaml#L117) | an operation annotated @agent_tool and not @mcp is served by no server; without @agent_tool it is plain Python |
| `cddAgenticOperation` (typed on space/session today) | [118](../practices/clean_engineering/model/schema.yaml#L118) | changes is each data field @edits names; an operation that names none is offered as a form |
| `cddAgenticInstructions` (typed on space/session today) | [133](../practices/clean_engineering/model/schema.yaml#L133) | it answers text the agent is handed to follow, not a domain object |
| `cddMcpTool` (typed on space/session today) | [145](../practices/clean_engineering/model/schema.yaml#L145) | name is the toolset, a dot, then the operation's name, such as session.choose_workpath |
| `cddMcpTool` (typed on space/session today) | [146](../practices/clean_engineering/model/schema.yaml#L146) | it is the one entry to the operation, the same for a chat, a skill, a slash command, a hook and an app |
| `cddGeneratedModel` | [198](../practices/clean_engineering/model/schema.yaml#L198) | it holds the class's data fields typed for TypeScript, and no decision |
| `cddGeneratedRoutes` | [225](../practices/clean_engineering/model/schema.yaml#L225) | each path is /{toolset}/<identity>/<verb in kebab case>, such as /session/:session/choose-workpath |
| `cddGeneratedClient` | [242](../practices/clean_engineering/model/schema.yaml#L242) | each operation posts to the route of the same verb and answers what the MCP tool answers |
| `cddGeneratedClient` | [243](../practices/clean_engineering/model/schema.yaml#L243) | it holds the data that comes back and tells its listeners when it changes |
| `cddGeneratedViewState` | [265](../practices/clean_engineering/model/schema.yaml#L265) | it gives a view the client's state and draws the view again when an operation answers |
| `cddGeneratedView` | [282](../practices/clean_engineering/model/schema.yaml#L282) | it reads the domain object first, once, then draws each data field and offers each operation |
| `cddHandWrittenAdapter` | [299](../practices/clean_engineering/model/schema.yaml#L299) | it holds server logic the generator cannot produce and several apps need, written once |
| `cddHandWrittenAdapter` | [300](../practices/clean_engineering/model/schema.yaml#L300) | an app server instantiates it in place of the generated adapter it extends |
| `cddHandWrittenAdapter` | [301](../practices/clean_engineering/model/schema.yaml#L301) | the server story (stories overlay) is the unit test of this class |
| `cddHandWrittenClient` | [315](../practices/clean_engineering/model/schema.yaml#L315) | it holds UI logic the generator cannot produce and several apps need, written once |
| `cddHandWrittenClient` | [316](../practices/clean_engineering/model/schema.yaml#L316) | it has a baseClass, a wraps, or both |
| `cddHandWrittenClient` | [317](../practices/clean_engineering/model/schema.yaml#L317) | an app instantiates it in place of the generated client it sub-types or wraps |
| `cddHandWrittenView` | [331](../practices/clean_engineering/model/schema.yaml#L331) | it holds drawing the generator cannot produce and several apps need, written once |
| `cddHandWrittenView` | [332](../practices/clean_engineering/model/schema.yaml#L332) | an app draws it in place of the generated view it wraps |
| `cddBaseComponent` | [350](../practices/clean_engineering/model/schema.yaml#L350) | installedAs is the name a generated or hand-written file imports it by, such as @cdd/cdd-connection |
| `cddBaseComponent` | [351](../practices/clean_engineering/model/schema.yaml#L351) | the templates that declare them are cdd-connection, cdd-shared, cdd-views, cdd-files, cdd-browser-api and cdd-page-failures |
| `cddBaseComponent` | [352](../practices/clean_engineering/model/schema.yaml#L352) | filledIn lists what the installer fills in at install, such as the checkout's folder and the Python interpreter in cdd-connection; a base component with none is the same in every install |
| `cddApp` | [369](../practices/clean_engineering/model/schema.yaml#L369) | it holds a page and where the page's panes sit |
| `cddApp` | [370](../practices/clean_engineering/model/schema.yaml#L370) | an app opened on its own holds one server; an app shown only as a pane of another app holds none, and its routes are served by the server of the app that shows it |
| `cddApp` | [371](../practices/clean_engineering/model/schema.yaml#L371) | it holds no state of a domain object and decides nothing about one |
| `cddAppRoot` | [385](../practices/clean_engineering/model/schema.yaml#L385) | it instantiates one client object for each domain object the app shows and hands each to the page |
| `cddAppRoot` | [386](../practices/clean_engineering/model/schema.yaml#L386) | it holds no state of a domain object: what it shows it reads from a client |
| `cddAppRoot` | [387](../practices/clean_engineering/model/schema.yaml#L387) | it names no MCP tool and no route |
| `cddAppPage` | [403](../practices/clean_engineering/model/schema.yaml#L403) | it is handed each client by the app root and passes it as client to the view it draws in a pane |
| `cddAppPage` | [404](../practices/clean_engineering/model/schema.yaml#L404) | it calls no operation that reads a domain object, since the view reads |
| `cddAppPage` | [405](../practices/clean_engineering/model/schema.yaml#L405) | it keeps no copy of a domain object's data |
| `cddAppPage` | [406](../practices/clean_engineering/model/schema.yaml#L406) | it names no MCP tool and no route |
| `cddAppServer` | [425](../practices/clean_engineering/model/schema.yaml#L425) | one per app that is opened on its own, never one shared across such apps |
| `cddAppServer` | [426](../practices/clean_engineering/model/schema.yaml#L426) | it serves the generated routes of every domain object its app and the app's panes show |
| `cddAppServer` | [427](../practices/clean_engineering/model/schema.yaml#L427) | it answers each route by running it with the CddConnection of the request's project |
| `cddAppServer` | [428](../practices/clean_engineering/model/schema.yaml#L428) | it writes no route of its own for a domain object and names no MCP tool |
| `cddAnnotation` (typed on space/session today) | [446](../practices/clean_engineering/model/schema.yaml#L446) | spelled is how code writes it, such as @agent_tool |

**Stories** (`practices/stories/model/schema.yaml`), 20 constraints

| Type | Line | Constraint |
|---|---|---|
| `cddToolStory` | [41](../practices/stories/model/schema.yaml#L41) | each test is the other end of that test's states, so a story has at most one of each |
| `cddToolStory` | [42](../practices/stories/model/schema.yaml#L42) | sharedStory is there exactly when clientStory, serverStory or e2eStory is |
| `cddToolStory` | [43](../practices/stories/model/schema.yaml#L43) | e2eStory is there whenever sharedStory is |
| `cddSharedStory` | [54](../practices/stories/model/schema.yaml#L54) | it writes each scenario's Given, When and Then once, against a driver each tier supplies |
| `cddSharedStory` | [55](../practices/stories/model/schema.yaml#L55) | it names no route, no tool and no selector; those belong to the tier that executes it |
| `cddSharedStory` | [56](../practices/stories/model/schema.yaml#L56) | no Python story executes it |
| `cddDomainStory` | [75](../practices/stories/model/schema.yaml#L75) | it runs the agentic operations directly on the cddDomainClass, with no cdd server, no MCP call and no browser |
| `cddDomainStory` | [76](../practices/stories/model/schema.yaml#L76) | it is the tool's unit test, and stubs only what makes an example slower than the unit budget |
| `cddDomainStory` | [77](../practices/stories/model/schema.yaml#L77) | provenBy is required when stubs is not empty: a heavy story that fails names the domain story that passed on a stub, so the stub is corrected and the unit test then fails for the same reason |
| `cddHeavyStory` | [91](../practices/stories/model/schema.yaml#L91) | it goes MCP tool to Python on a real cdd server, a real repository and the real file system, on a throwaway project |
| `cddHeavyStory` | [92](../practices/stories/model/schema.yaml#L92) | every heavy story has its domain story; a heavy story with none has nothing to trace a failure back to |
| `cddHeavyStory` | [93](../practices/stories/model/schema.yaml#L93) | with the e2e story, it is one of the two tiers that connect everything together; every other tier tests one object |
| `cddClientStory` | [107](../practices/stories/model/schema.yaml#L107) | written only when a generated client or view is extended by a hand-written sub-type; what is generated as it stands is tested once, with the generator, and needs no story of its own |
| `cddClientStory` | [109](../practices/stories/model/schema.yaml#L109) | it runs in the browser's language with the api faked, so no server runs |
| `cddServerStory` | [121](../practices/stories/model/schema.yaml#L121) | written only when the generated routes or adapter is extended by a hand-written sub-type; with no sub-type there is no server story |
| `cddServerStory` | [123](../practices/stories/model/schema.yaml#L123) | it runs that sub-type's own object, with the cdd connection faked; it is never a heavy test. The one heavy story is the Python cddHeavyStory, MCP tool to Python on a real server, repository and file system |
| `cddServerStory` | [125](../practices/stories/model/schema.yaml#L125) | the clean_engineering overlay names no hand-written server sub-type yet; it needs one for this to point at |
| `cddE2eStory` | [136](../practices/stories/model/schema.yaml#L136) | it drives the opened app as a person would, on a real cdd server and a throwaway project, nothing faked |
| `cddE2eStory` | [137](../practices/stories/model/schema.yaml#L137) | with the heavy story, it is one of the two tiers that connect everything together: the app's page, the generated client, routes and adapter, the MCP tools and the Python |
| `cddPythonScenario` | [149](../practices/stories/model/schema.yaml#L149) | in a domain story it invokes operations and data fields; in a heavy story it invokes MCP tools |

**UX** (`practices/ux/model/schema.yaml`), 10 constraints

| Type | Line | Constraint |
|---|---|---|
| `cddAppScreen` | [24](../practices/ux/model/schema.yaml#L24) | it is one unique combination of generated or hand-written views, as the base screen is one combination of views |
| `cddAppScreen` | [25](../practices/ux/model/schema.yaml#L25) | nothing on it is drawn by the app's page itself except where its views sit |
| `cddViewRegion` | [35](../practices/ux/model/schema.yaml#L35) | one region shows one domain object, the one its view's client reads |
| `cddViewRegion` | [36](../practices/ux/model/schema.yaml#L36) | a hand-written view is named only when one wraps the generated view; otherwise the generated view is |
| `cddFieldControl` | [46](../practices/ux/model/schema.yaml#L46) | the data field belongs to the domain class the region's view was generated from |
| `cddFieldControl` | [47](../practices/ux/model/schema.yaml#L47) | it shows the field as the client read it; the page works nothing out |
| `cddOperationControl` | [57](../practices/ux/model/schema.yaml#L57) | it offers one agentic operation of the domain class the region's view was generated from |
| `cddOperationInteraction` | [66](../practices/ux/model/schema.yaml#L66) | its When is carried out by one agentic operation, reached through the generated client; the page decides nothing |
| `cddOperationInteraction` | [67](../practices/ux/model/schema.yaml#L67) | each Then shows a data field the operation's answer holds |
| `cddOperationInteraction` | [68](../practices/ux/model/schema.yaml#L68) | the scenario its pair comes from is a scenario of a cddToolStory the screen shows |

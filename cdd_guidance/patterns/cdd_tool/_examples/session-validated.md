# Session validated with the cdd_tool overlay

What the graph rules find on `space/session` with the cdd_tool overlay applied, the schema violations listed apart from
the rule violations, each matched against the three open schema points and the 15 differences of
[session-as-loaded.md](session-as-loaded.md). Neither the schemas nor `session.yaml` were changed to make any of them go
away. Card 264895ac17ed, 2026-12-18.

**How it was read.** The 118 Python files of `space/session` (its code and its unit specs, without the heavy specs)
were copied into a folder of their own and read whole by Clean Engineering at the code fidelity, with Stories open and
the cdd_tool overlay applied, then the rules were run: the same reading and the same checks a validate runs on a
session's graph. It took 4.3 seconds. It is not yet the `validate` call itself: the graph-fixes session has not chosen
the cdd_tool overlay, and the cdd server does not serve these commits until the next install. That call is still to run.

**What the overlay typed:** 3 domain modules (`space.session`, `space.session.files`, `space.session.practices`), 7
domain classes (`Session`, `Sessions`, `FixSending`, `FileComments`, `FileManager`, `PracticeSessionOutput`,
`FidelitySessionOutput`), 7 shared bases, 79 agentic operations, 4 agentic instructions, 37 data fields, 83 MCP tools,
9 skills and 6 commands. Reading the whole folder brings in `SessionExplorer`, so difference 1 is gone.

## Schema violations: 226

What `conforms-to-schema` finds: a node that lacks a relationship its schema type requires, leads to too few or too many
nodes by one, or leads by one to a node of a type the schema does not name.

| Count | Finding | Which point or difference |
|---|---|---|
| 83 | `CddMcpTool` has no `publishedBy` relationship to `CddInstaller`, which the cdd_tool pattern schema requires | Difference 2 |
| 9 | `CddSkill` has no `publishedBy` relationship to `CddInstaller` | Difference 2, for the skills of difference 7 |
| 6 | `CddCommand` has no `publishedBy` relationship to `CddInstaller` | Difference 2 |
| 79 | `CddAgenticOperation` has no `annotations` relationship to `CddAnnotation` | Open point 2, difference 12 |
| 37 | `CddDataField` has no `annotations` relationship to `CddAnnotation` | Open point 2, difference 12 |
| 4 | `CddAgenticInstructions` has no `annotations` relationship to `CddAnnotation` | Open point 2, difference 12, for the instructions of difference 8 |
| 7 | `CddDomainClass` has no `testedBy` relationship to `CddDomainStory`: all seven domain classes | Difference 4 |
| 1 | `OoadClass 'Session'` leads by `baseClass` to 7 nodes (its seven shared bases), and the clean_engineering practice schema lets it lead to one | None: Clean Engineering's own schema, not the overlay's. A Python class may have several base classes; this is reported on every class that has two |

The checks added on this card, a count outside a written cardinality and a link to a node of a type the schema does not
name (a narrowed attribute among them), find nothing here: every base class of the seven domain classes is a shared
base, and every link the overlay records leads to a type the schema names.

## Rule violations: 628

What the Clean Engineering rules find on the same nodes. They are found on the Clean Engineering classes and operations;
none is found on a node of the overlay, though its `is:` type carries the same rules. The rules marked "compares files"
compare these files with the rest of the repository, which this read did not hold: their counts here are high, and only
a validate on the session's whole graph gives the true ones.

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
| Open point 1 | The MCP tool's `path?: string` read as a folder | No. It is no violation: each of the 83 tools' paths holds a level `string`, such as `space-session-files/file-comments/on/string/file-comments-on` |
| Open point 2 | `annotations` a link to `cddAnnotation`, which no load reads | Yes: 120 schema violations |
| Open point 3 | `refines` in neither the schema nor the example | No: the schema check judges only the relationships a schema names |
| 1 | `SessionExplorer` missing | Gone: the whole folder was read |
| 2 | No `publishedBy` | Yes: 98 schema violations |
| 3 | No installed command file | No: a path is no relationship |
| 4 | No `testedBy` | Yes: 7 schema violations |
| 5 | No `generates` | No: `[0..*]` requires none, and its `where:` constraint (generates is empty unless languageAdapter is given) is not checked |
| 6 | No app, no Stories or UX part | No: nothing requires a link from the Python side to them |
| 7 | Nine skills the example lacks | No violation; their `publishedBy` is in the 9 above |
| 8 | Four agentic instructions the example lacks | No violation; their `annotations` is in the 4 above |
| 9 | `parameters` and `returnType` stay on the Clean Engineering operation | No: `returns` is `[0..1]` |
| 10 | Id and path differ from the example's | No: a check of the example, not of the schema |
| 11 | No path fact | No: a path is no relationship |
| 12 | `annotations` kept as words | Yes, as open point 2 |
| 13 | The `refines` edge | No, as open point 3 |
| 14 | The `string` level in MCP tool paths | No, as open point 1 |
| 15 | `longCall` on no operation of the example | No: `longCall?:` is optional |

## The where: constraints, unnamed

The three schemas write 77 `where:` constraints, and none has a name. The schema reader skips them, so no check reads
any. They are listed here for the person to see before any is named or built on.

**Clean Engineering** (`practices/clean_engineering/model/schema.yaml`), 47 constraints

| Type | Line | Constraint |
|---|---|---|
| `cddDomainModule` (typed on space/session today) | [47](../practices/clean_engineering/model/schema.yaml#L47) | moduleContext is its .context/module-context.md, from the working copy's root, none when it has none |
| `cddDomainClass` (typed on space/session today) | [64](../practices/clean_engineering/model/schema.yaml#L64) | it holds the state, every rule and every decision of one domain object |
| `cddDomainClass` (typed on space/session today) | [65](../practices/clean_engineering/model/schema.yaml#L65) | toolset is the name every tool of it starts with, the class's name in kebab case, such as session or backlog-item; the toolset is the class as it is published, not a class of its own |
| `cddDomainClass` (typed on space/session today) | [67](../practices/clean_engineering/model/schema.yaml#L67) | languageAdapter is the language its @language_adapter names, such as typescript; none for a class no other language reads |
| `cddDomainClass` (typed on space/session today) | [68](../practices/clean_engineering/model/schema.yaml#L68) | identity lists what names one object, as @identity writes it, such as session_file |
| `cddDomainClass` (typed on space/session today) | [69](../practices/clean_engineering/model/schema.yaml#L69) | generates is empty unless languageAdapter is given |
| `cddSharedBase` (typed on space/session today) | [80](../practices/clean_engineering/model/schema.yaml#L80) | it publishes no tool under its own name; each cddDomainClass that extends it publishes its operations under that class's toolset, as SessionLogTools gives Session its mark_loop and append_log tools |
| `cddDataField` (typed on space/session today) | [93](../practices/clean_engineering/model/schema.yaml#L93) | key is the name the data carries it by when @data_field(key=...) gives one |
| `cddDataField` (typed on space/session today) | [94](../practices/clean_engineering/model/schema.yaml#L94) | sourceFile is true for a field typed Annotated[str, SourceFile], which every view opens the same way |
| `cddAgenticOperation` (typed on space/session today) | [108](../practices/clean_engineering/model/schema.yaml#L108) | annotations lists each annotation written on it, such as @mcp, @agent_tool, @edits, @long_call |
| `cddAgenticOperation` (typed on space/session today) | [109](../practices/clean_engineering/model/schema.yaml#L109) | an operation annotated @agent_tool and not @mcp is served by no server; without @agent_tool it is plain Python |
| `cddAgenticOperation` (typed on space/session today) | [110](../practices/clean_engineering/model/schema.yaml#L110) | changes is each data field @edits names; an operation that names none is offered as a form |
| `cddAgenticInstructions` (typed on space/session today) | [124](../practices/clean_engineering/model/schema.yaml#L124) | it answers text the agent is handed to follow, not a domain object |
| `cddMcpTool` (typed on space/session today) | [137](../practices/clean_engineering/model/schema.yaml#L137) | name is the toolset, a dot, then the operation's name, such as session.choose_workpath |
| `cddMcpTool` (typed on space/session today) | [138](../practices/clean_engineering/model/schema.yaml#L138) | it is the one entry to the operation, the same for a chat, a skill, a slash command, a hook and an app |
| `cddGeneratedModel` | [189](../practices/clean_engineering/model/schema.yaml#L189) | it holds the class's data fields typed for TypeScript, and no decision |
| `cddGeneratedRoutes` | [215](../practices/clean_engineering/model/schema.yaml#L215) | each path is /{toolset}/<identity>/<verb in kebab case>, such as /session/:session/choose-workpath |
| `cddGeneratedClient` | [231](../practices/clean_engineering/model/schema.yaml#L231) | each operation posts to the route of the same verb and answers what the MCP tool answers |
| `cddGeneratedClient` | [232](../practices/clean_engineering/model/schema.yaml#L232) | it holds the data that comes back and tells its listeners when it changes |
| `cddGeneratedViewState` | [252](../practices/clean_engineering/model/schema.yaml#L252) | it gives a view the client's state and draws the view again when an operation answers |
| `cddGeneratedView` | [268](../practices/clean_engineering/model/schema.yaml#L268) | it reads the domain object first, once, then draws each data field and offers each operation |
| `cddHandWrittenAdapter` | [284](../practices/clean_engineering/model/schema.yaml#L284) | it holds server logic the generator cannot produce and several apps need, written once |
| `cddHandWrittenAdapter` | [285](../practices/clean_engineering/model/schema.yaml#L285) | an app server instantiates it in place of the generated adapter it extends |
| `cddHandWrittenAdapter` | [286](../practices/clean_engineering/model/schema.yaml#L286) | the server story (stories overlay) is the unit test of this class |
| `cddHandWrittenClient` | [299](../practices/clean_engineering/model/schema.yaml#L299) | it holds UI logic the generator cannot produce and several apps need, written once |
| `cddHandWrittenClient` | [300](../practices/clean_engineering/model/schema.yaml#L300) | it has a baseClass, a wraps, or both |
| `cddHandWrittenClient` | [301](../practices/clean_engineering/model/schema.yaml#L301) | an app instantiates it in place of the generated client it sub-types or wraps |
| `cddHandWrittenView` | [314](../practices/clean_engineering/model/schema.yaml#L314) | it holds drawing the generator cannot produce and several apps need, written once |
| `cddHandWrittenView` | [315](../practices/clean_engineering/model/schema.yaml#L315) | an app draws it in place of the generated view it wraps |
| `cddBaseComponent` | [332](../practices/clean_engineering/model/schema.yaml#L332) | installedAs is the name a generated or hand-written file imports it by, such as @cdd/cdd-connection |
| `cddBaseComponent` | [333](../practices/clean_engineering/model/schema.yaml#L333) | the templates that declare them are cdd-connection, cdd-shared, cdd-views, cdd-files, cdd-browser-api and cdd-page-failures |
| `cddBaseComponent` | [334](../practices/clean_engineering/model/schema.yaml#L334) | filledIn lists what the installer fills in at install, such as the checkout's folder and the Python interpreter in cdd-connection; a base component with none is the same in every install |
| `cddApp` | [350](../practices/clean_engineering/model/schema.yaml#L350) | it holds a page and where the page's panes sit |
| `cddApp` | [351](../practices/clean_engineering/model/schema.yaml#L351) | an app opened on its own holds one server; an app shown only as a pane of another app holds none, and its routes are served by the server of the app that shows it |
| `cddApp` | [352](../practices/clean_engineering/model/schema.yaml#L352) | it holds no state of a domain object and decides nothing about one |
| `cddAppRoot` | [365](../practices/clean_engineering/model/schema.yaml#L365) | it instantiates one client object for each domain object the app shows and hands each to the page |
| `cddAppRoot` | [366](../practices/clean_engineering/model/schema.yaml#L366) | it holds no state of a domain object: what it shows it reads from a client |
| `cddAppRoot` | [367](../practices/clean_engineering/model/schema.yaml#L367) | it names no MCP tool and no route |
| `cddAppPage` | [382](../practices/clean_engineering/model/schema.yaml#L382) | it is handed each client by the app root and passes it as client to the view it draws in a pane |
| `cddAppPage` | [383](../practices/clean_engineering/model/schema.yaml#L383) | it calls no operation that reads a domain object, since the view reads |
| `cddAppPage` | [384](../practices/clean_engineering/model/schema.yaml#L384) | it keeps no copy of a domain object's data |
| `cddAppPage` | [385](../practices/clean_engineering/model/schema.yaml#L385) | it names no MCP tool and no route |
| `cddAppServer` | [403](../practices/clean_engineering/model/schema.yaml#L403) | one per app that is opened on its own, never one shared across such apps |
| `cddAppServer` | [404](../practices/clean_engineering/model/schema.yaml#L404) | it serves the generated routes of every domain object its app and the app's panes show |
| `cddAppServer` | [405](../practices/clean_engineering/model/schema.yaml#L405) | it answers each route by running it with the CddConnection of the request's project |
| `cddAppServer` | [406](../practices/clean_engineering/model/schema.yaml#L406) | it writes no route of its own for a domain object and names no MCP tool |
| `cddAnnotation` | [421](../practices/clean_engineering/model/schema.yaml#L421) | spelled is how code writes it, such as @agent_tool |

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


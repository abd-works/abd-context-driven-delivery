# harness/apps

The CDD web apps a person opens beside the chat: each module that owns an app makes it once and registers it with *App*, the one registry, and `app.open` installs and readies it.

- **Purpose:** Give every module that owns a web app one way to register it, install it, and say where it answers, apart from the module that diagnoses installs.
- **Seam (terms):** App, Apps (`APPS`), AppPackage, AppPage, AppServer, NodeScript, Npm, AppSources, PortProbe, AppServerStarts, AppStatus, AppNotStarted, AppNotRegistered, PackageNotInstalled; the MCP operations `app.open` and `app.install`
- **Dependencies (one-way):** harness/agent_tools, harness/installation, harness/mcp, harness/process

## App

One CDD web app a person opens beside the chat (Kanban, Graph, Story UI), and the one registry of them. The module that owns each app makes it once and registers it: the Graph app in harness/graph, from `GRAPH_APP_PORTS`; the CDD Kanban and the Story UI editor in space/kanban.

+ App(label: str, package: AppPackage, page: AppPage)
------
+ label: str
+ package: AppPackage
+ status: AppStatus
+ port: int | None
+ url: str
+ server: AppServer
----
+ register(): App
+ registered(): list[App]
+ load(app: str, project: Path | str): App
+ open(call: ToolCall): App
+ install(): App
---<<raises>>--> AppNotRegistered
---<<raises>>--> AppNotStarted
---<<aggregation>>--> AppServer
---<<annotated with>>--> LanguageAdapter

## AppServer

The server an app answers from, which whoever opens the app starts as an orphan process through OrphanStart, apart from the cdd server's process tree, so it keeps answering when its lane replaces that cdd server: the folder it runs in, the command that starts it (node on its script, through tsx for TypeScript), and the ports it tries in turn. Its folder is read from its lane's runtime record each time, so a server an install starts again after a pin runs in the new build, never in the one the pin is deleting. A server found answering on its port is kept only when *AppServerStarts* says it was started in that folder; one left in a build its lane has left, or one nobody wrote down starting, is stopped and started again there.

+ AppServer(folder: Path, script: str, ports: tuple[int, ...])
------
+ folder: str
+ command: list[str]
+ port: int | None
----
+ start(): int
+ stop(): bool
+ restart(): bool
---<<uses>>--> AppServerStarts

## AppServerStarts

Which folder each app server CDD started runs from, and the process it started, by the server's first port, kept in its lane's home (app-servers.json), so whoever opens an app next can tell a server running in the folder it would start it in from one left in a build its lane has since left, or one nobody recorded starting.

+ AppServerStarts(file: JsonFile)
------
----
+ started(port: int, process: RunningProcess, folder: str): None
+ folder_of(port: int, process: RunningProcess): str | None

## AppPackage

The npm package an app installs from, which installs itself: its folder, `package.json`, the sources its install reads, and npm. It keeps the fingerprint of what each install read beside what that install wrote, so an install with nothing changed takes no npm.

+ AppPackage(folder: Path, imports: tuple[Path, ...] = (), npm: Npm | None = None)
------
+ is_installed: bool
+ is_current: bool
----
+ install(label: str): None
---<<raises>>--> PackageNotInstalled

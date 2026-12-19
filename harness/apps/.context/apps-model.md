# harness/apps

The CDD web apps a person opens beside the chat: each module that owns an app makes it once and registers it with *App*, the one registry, and `app.open` installs and readies it.

- **Purpose:** Give every module that owns a web app one way to register it, install it, and say where it answers, apart from the module that diagnoses installs.
- **Seam (terms):** App, Apps (`APPS`), AppPackage, AppPage, AppServer, NodeScript, Npm, AppSources, PortProbe, AppServerStarts, AppServerStartsUnreadable, AppSourcesUnreadable, AppServerBusy, AppStatus, AppNotStarted, AppNotRegistered, PackageNotInstalled; the MCP operations `app.open` and `app.install`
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
+ left_running: str | None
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

The server an app answers from, which whoever opens the app starts as an orphan process through OrphanStart, apart from the cdd server's process tree, so it keeps answering when its lane replaces that cdd server: the folder it runs in, the command that starts it (node on its script, through tsx for TypeScript), and the ports it tries in turn. Its folder is read from its lane's runtime record each time, so a server an install starts again after a pin runs in the new build, never in the one the pin is deleting. Each start, stop and restart holds its port (`AppServerStarts.held`) from the probe to the record of what it started, so two chats opening one app at once start one server. A server found answering on its port is kept unless *AppServerStarts* says it was started in another folder, such as a build its lane has left, or nobody wrote it down and it runs this app's own script from one of the app's own folders (the one it starts it in, the checkout's, or the same folder in a build of its lane), read from the process's working folder or the script's whole path on its command line, each side read through its links to its real path, so a linked folder or a short name such as JEFFA~1 matches; a script named only relatively by a process whose working folder the system does not say is left running, with a log line naming its port, process and command line, since it may be another project's; a script below its folder, as the board's packages/session-board/serve.ts is, is compared whole, and a quoted part of the command line, such as a folder with a space in it, is read whole; then it is stopped and started again there. A server of a script of the same name in another project's folder, such as another checkout's Graph app on start.ts, is that project's. Another program nobody wrote down is somebody else's, and is left running and logged.

+ AppServer(folder: Path, script: str, ports: tuple[int, ...])
------
+ folder: str
+ command: list[str]
+ port: int | None
+ left_running: str | None
----
+ start(): int
+ stop(): bool
+ restart(): bool
---<<uses>>--> AppServerStarts

## ServerFound

What a server answering on an app server's port is to it (ServerFinding: replace, keep, another program's, or unknown since its folder cannot be read), and the process listening there; AppServer asks it without changing anything, and its start acts on it.

## ServerFinding

What a server answering on an app server's port is to it: one to replace with its own, one to keep, another program's, or one whose folder cannot be read, so whose it is is not known.

## AppServerStarts

Which folder each app server CDD started runs from, and the process it started, by the server's first port, kept in its lane's home (app-servers.json), so whoever opens an app next can tell a server running in the folder it would start it in from one left in a build its lane has since left, or one nobody recorded starting.

+ AppServerStarts(home: Path)
------
----
+ held(port: int, server: str): Iterator[None]
+ started(port: int, process: RunningProcess, folder: str): None
+ folder_of(port: int, process: RunningProcess): str | None
---<<raises>>--> AppServerStartsUnreadable
---<<raises>>--> AppServerBusy

## AppServerBusy

Another opener of the app server on a port held it past the wait (HOLD_SECONDS), so this one neither probed nor started it; says which server, by its command and folder, and which port. It is the LockFileHeld of harness/process, which named only the holder's process id.

## AppPackage

The npm package an app installs from, which installs itself: its folder, `package.json`, the sources its install reads, and npm. It keeps the fingerprint of what each install read beside what that install wrote, so an install with nothing changed takes no npm.

+ AppPackage(folder: Path, imports: tuple[Path, ...] = (), npm: Npm | None = None)
------
+ is_installed: bool
+ is_current: bool
----
+ install(label: str): None
---<<raises>>--> PackageNotInstalled

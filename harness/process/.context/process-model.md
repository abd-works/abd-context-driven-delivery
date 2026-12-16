# harness/process

*LaunchedProcess* is one process CDD keeps under a name, started through the per-user launcher (*OutsideJobLauncher*) outside every chat's Windows job and stopped only as the process it started, *BackgroundStart* and *PythonInterpreter* say how to start one without a console window, *RunningProcess* asks about and ends one by its id, *ExclusivePort* is the one port a server may hold, *CappedLogFile* keeps a log a server or the session writes under a size, so it cannot fill the disk, *LockFile* is a file the operating system locks for one holder at a time, and *ServerDaemon* is the one model of a long-running server that the hook daemon and the cdd server both are.

- **Purpose:** Start, name, and stop the processes the framework keeps, the same way on Windows and elsewhere.
- **Seam (terms):** LaunchedProcess, OutsideJobLauncher, ProcessPriority, OutsideJobStartFailed, PidFileUnreadable, BackgroundStart, OrphanStart, OrphanNotStarted, PythonInterpreter, ExclusivePort, RunningProcess, ProcessNotStopped, StarterBoundJob, JobNotMade, CappedLogFile, LockFile, LockFileHeld, ServerDaemon, RunningServer, ServerDidNotStart, ServerPortHeldByAnother
- **Dependencies (one-way):** *(none)*

## LaunchedProcess

One process CDD keeps under a name, such as a lane's cdd server, its front door, or a test run (`launcher.py`). It starts through the launcher, and its own pid file names the process it started by its id and start time; a stop ends that process and no other.

+ LaunchedProcess(name: str, pid_file: Path, launcher: OutsideJobLauncher | None = None)
------
+ name: str
+ running: RunningProcess | None
	// the process it started, while that still runs; raises PidFileUnreadable when its pid file holds something else
+ started_with: ProcessStart | None
	// what it last started its process with, as its pid file keeps it; raises PidFileUnreadable when the file holds something else
----
+ start(command: list[str], folder: Path, environment: dict[str, str], log_path: Path): RunningProcess
	// raises OutsideJobStartFailed, saying what failed and how to fix it
+ start_again(previous: ProcessStart): RunningProcess
	// starts it as previous started it, with this process's own environment and the changes previous made to its starter's
+ stop(wait_seconds: float): None
---<<starts through>>--> OutsideJobLauncher
---<<keeps in its pid file>>--> ProcessStart

## ProcessStart

What a launched process was started with, kept in its pid file so a restart whose new code does not start can start the process it replaced again (`launcher.py`): the command, the folder it ran in, the log its output went to, and its environment as the changes the start made to the starter's own (*EnvironmentChanges*), never the whole environment.

------
+ command: list[str]
+ folder: Path
+ << composition >> environment_changes: EnvironmentChanges
+ log_path: Path

## EnvironmentChanges

What a start's environment set or changed on top of the environment of the process that started it, and the names it left out of it: all of a start's environment a pid file keeps (`launcher.py`). The starter's own variables, such as a chat's messaging token and its account and organisation ids, stay out of the file, since it is plain text and outlives the process; a start again takes them from its own environment.

------
+ variables: dict[str, str]
+ left_out: tuple[str, ...]
----
+ {static} from_environment(environment: Mapping[str, str], inherited: Mapping[str, str]): EnvironmentChanges
+ {static} from_fields(fields: dict): EnvironmentChanges
+ fields(): dict
+ applied_to(inherited: Mapping[str, str]): dict[str, str]

## ChatEnvironment

The variables Claude Code gives the one chat it runs, such as its messaging token, its session's id and the ids of the account and organisation it works for, as every name that starts with CLAUDE or ANTHROPIC_ but CLAUDE_CONFIG_DIR, the person's own settings folder (`claude_chat_process.py`). A process CDD starts for every chat, such as the cdd server and its front door, runs without them (`left_out_of`), so it never holds one chat's token or ids, and a Claude Code it starts in turn is not taken for that chat's own.

------
----
+ is_the_chats(name: str): bool
+ left_out_of(environment: Mapping[str, str]): dict[str, str]

## OutsideJobLauncher

The per-user CDD launcher (`launcher.py`). A starter no Windows job holds starts the process itself; a starter inside a job, as every chat is, has a scheduled task Task Scheduler runs outside every job start it from a request file in `~/.cdd-launcher`, and waits up to 10 seconds for the answer. The task and its copy of `outside_job_launcher.py` are made by the installer or the first start, and made again where they differ from this code's. The task asks for priority 4, that of a program a person starts: without one Windows gives what it starts 7, behind every other program for the processor, the disk and memory, and on 2026-12-15 the cdd server stood still for 81 seconds that way.

+ OutsideJobLauncher(folder: Path, task_name: str, python: str | None = None)
------
+ folder: Path
+ task_name: str
----
+ for_this_user(): OutsideJobLauncher
+ ensure(): None
+ start(command: list[str], folder: Path, environment: dict[str, str], log_path: Path): RunningProcess
	// raises OutsideJobStartFailed, saying what failed and how to fix it
+ remove(): None
---<<starts with>>--> BackgroundStart

## ProcessPriority

How Windows ranks a running process beside the other programs (`process_priority.py`): its processor class, disk priority and memory priority. The cdd server logs what it waits behind other programs for as it starts, and a restart starts a front door below normal priority again.

+ processor: int
+ disk: int
+ memory: int
------
+ below_normal: list[str]
----
+ normal(): ProcessPriority
+ of(pid: int): ProcessPriority | None

## BackgroundStart

The creation flags and window settings that start a background process with no console window, past the process that started it.

------
+ creationflags: int
+ startupinfo: subprocess.STARTUPINFO | None

## RunningProcess

A process by its id, to ask whether it is still running and which ports it listens on, and to end it, such as the server an address file names.

+ RunningProcess(pid: int)
------
+ pid: int
+ alive: bool
+ started_at: datetime | None
	// when the process started, as the operating system keeps it; the system gives an ended process's id to a later one, so the id together with this time names one process
+ listening_ports: list[int]
+ command_line: str
+ working_folder: str
----
+ stop(wait_seconds: float): None
	// never signals an id of 0 or this process's own id, so a blank or stale address file cannot end the process that reads it
---<<raises>>--> ProcessNotStopped

## ProcessNotStopped : Exception

A process was asked to stop and is still running.

+ ProcessNotStopped(pid: int, cause: BaseException | None = None)
------
+ pid: int
+ cause: BaseException | None
----

## StarterBoundJob

The processes a starter holds to its own life: each process it takes in, and every process those start, is ended by Windows when the starter ends, however it ends, so no child goes on working in a folder the next starter believes is free. Outside Windows it holds nothing.

+ StarterBoundJob()
------
----
+ take_in(process: subprocess.Popen): None
---<<raises>>--> JobNotMade

## JobNotMade : Exception

Windows refused the job object, or refused to put a process in it.

+ JobNotMade(step: str, pid: int = 0)
------
+ step: str
+ pid: int
----

## ExclusivePort

The one port a long-running server of this computer may listen on, claimed by an exclusive bind: two servers cannot both hold one port, and no lock file can promise that once its holder is killed without cleanup.

+ ExclusivePort(host: str, port: int)
------
+ host: str
+ port: int
----
+ claim(): socket.socket | None
+ holder(): RunningProcess | None
---<<names its holder as>>--> RunningProcess

## PythonInterpreter

One Python on this computer.

+ PythonInterpreter(executable: str | Path | None = None)
------
+ executable: Path
+ windowless: str
+ console: str
----

## CappedLogFile

A log file that, once it reaches its size (4 MB), moves its lines to the previous file beside it (`server.log.1`), replacing an older one, so the next line starts a new file. The session log, the hook server's log, and the cdd server's output each keep one.

+ CappedLogFile(path: Path, limit_bytes: int = LOG_SIZE_LIMIT_BYTES)
------
+ path: Path
+ limit_bytes: int
+ previous: Path
+ is_full: bool
----
+ roll_when_full(): bool
	// a log another process holds open cannot be moved on Windows, so it rolls at the next write or start that finds it free
+ last_lines(count: int): str

## LockFile

A file the operating system locks for the one holder that claimed it, naming that holder's process at its start: the install lock of an IDE folder, the lock beside a JSON file several processes change, the start lock of a server, and the claim on the record of test runs. The operating system gives the lock back when its holder's process ends, however it ends.

+ LockFile(path: Path, wait_seconds: float)
------
+ path: Path
+ wait_seconds: float
+ is_held: bool
+ holder: int
----
+ held(): Iterator[None]
+ claim(): None
	// waits while another holder has the file, then refuses; one holder may claim again, and the file is free once its first claim is given back
+ try_claim(): bool
	// takes the file at once, or answers False without waiting while another holder has it
+ release(): None
---<<raises>>--> LockFileHeld

## LockFileHeld : TimeoutError

Another holder kept a lock file for longer than a claim waits for it.

+ LockFileHeld(path: Path, holder: int, waited_seconds: float)
------
+ path: Path
+ holder: int
+ waited_seconds: float
----
+ message(): str

## ServerDaemon

A server that keeps running past the command that started it, on the one port it may hold, with its output in a capped log file: the hook daemon of a checkout and the one cdd server. One start at a time, through a start lock beside the log.

+ ServerDaemon(port: ExclusivePort, log: CappedLogFile)          abstract
------
+ port: int
+ << composition >> log: CappedLogFile
+ << composition >> process: LaunchedProcess
----
+ running(): RunningServer | None          abstract
+ is_running(): bool
+ ensure(): RunningServer
	// starts the server when none answers and waits until it answers, else raises ServerDidNotStart with the log's last lines
+ stop(): None
	// stops the process that answers, else the one it started; never another program's process holding the port
+ restart(): RunningServer
+ spawn(): RunningProcess
---<<starts through>>--> LaunchedProcess
---<<one start at a time through>>--> LockFile
---<<raises>>--> ServerDidNotStart
---<<raises>>--> ServerPortHeldByAnother

## RunningServer

A long-running server that answered when asked: its process, the folder it serves code from, the stamp of the code it loaded, and the projects its chats have worked on.

+ RunningServer(process: RunningProcess, serves: Path | None = None, code: str = "", projects: tuple[str, ...] = ())
------
+ << composition >> process: RunningProcess
+ pid: int
+ serves: Path | None
+ code: str
+ projects: tuple[str, ...]
----
+ is_serving(folder: Path): bool

## ServerDidNotStart : Exception

A server was started but did not answer within its wait: why says which server, and what it did meanwhile.

+ ServerDidNotStart(daemon: ServerDaemon, why: str, log_tail: str)
------
+ daemon: ServerDaemon
----

## ServedAnswers

The answers the process gives from one checkout's sessions (`answer_reads.py`): none until *CallSessions* begins one.

+ ServedAnswers()
------
+ current: int | None
----
+ begin(): None

## LogTimestamp

The time a session log line, a hook log entry, or a toast is stamped with: a moment in UTC, to the second, such as `2026-11-07T17:30:05Z`, so every log's lines sort and compare alike.

+ LogTimestamp(moment: datetime)
------
+ moment: datetime
----
+ now(): LogTimestamp
+ read(text: str): LogTimestamp

## OrphanStart

How a server is started as an orphan process, one whose parent has ended: a short-lived Python starts it and exits at once, so the process that asked for it is not its parent, and ending that process's whole tree, as a lane's cdd server is ended when it is replaced, leaves the server running.

+ OrphanStart(python: str | None = None, run: Callable[..., subprocess.CompletedProcess] = subprocess.run)
------
----
+ start(command: list[str], folder: Path): RunningProcess

"""One call of a tool: the arguments its caller sent, the project it works on, and the chat it came from."""

from __future__ import annotations

import json
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Iterator, Protocol

from harness.agent_tools.chat_pointer import ChatPointer
from harness.process.whole_path import whole_path

# The arguments of a tool call that name a file or folder it works on, in every IDE's tools and CDD's own; ``paths``
# names several.
_PATH_ARGUMENTS = ("path", "file_path", "target_notebook", "target_directory", "working_directory", "transcript_path", "agent_transcript_path")
_PATHS_ARGUMENT = "paths"
# The argument naming the folder the calling chat works in now. Claude Code fills in the X-CDD-Project header once, when
# the chat connects, so the header goes stale when the chat later moves to another folder, branch, or worktree.
CHAT_FOLDER_ARGUMENT = "chat_folder"
# The chat id a call names when the server cannot name its chat.
_NO_CHAT = "unknown"


class CallSession(Protocol):
    """The session a call works in, as agent_tools and mcp use it: they log each tool a call ran in it, and each
    failure. space/session's *Session* answers it; each framework module that reads more of a session declares what it
    reads in a protocol of its own that extends this one (*HookSession*, *WorkedSession*)."""

    def log_tool(self, call: ToolCall, tool: str) -> None:
        """Log that call ran tool, with the paths it named, as a line pointing at the call's chat."""

    def log_failure(self, call: ToolCall, failure: BaseException) -> None:
        """Log that call failed with failure, its trace kept beside the session's log."""


@dataclass(frozen=True)
class OpenGraph:
    """A knowledge graph this process holds for a session: the main clone of the repository it reads, the session's name,
    and what counts the nodes it holds now."""

    repository: Path
    session: str
    count_nodes: Callable[[], int]


class SessionOpener(Protocol):
    """How a call finds the sessions it works in. The framework keeps no sessions of its own: the module that does
    registers its opener with ``SESSION_OPENING.open_with`` when it is imported, so the framework never imports it."""

    def saved_in(self, project: Path) -> CallSession | None:
        """The session saved as open in project's checkout, read for one caller that serves no call, such as a hook
        event or a diagnostics probe."""

    def open_in(self, call: ToolCall) -> CallSession | None:
        """The session saved as open in the call's project."""

    def named_in(self, session_file: str, call: ToolCall) -> CallSession | None:
        """The session whose session.json is session_file, a path from the call's project or an absolute one."""

    def warm_open_in(self, call: ToolCall) -> None:
        """Start making the graph of the session the call's chat has open in its project current in the background, so
        the first view or edit after a restart finds it read, or its read under way. Every other session's graph is made
        when a call first asks for it."""

    def graphs_open(self) -> list[OpenGraph]:
        """Each graph held now for a session, of every checkout this process works in."""


class AnsweringMcpHost(Protocol):
    """The MCP host answering a call the cdd server serves, which a diagnostics tool probes: the server of the checkout
    it serves from, and each tool it runs by its published name. The host is harness/mcp, which depends on this module,
    so a call names only what it asks of the host."""

    @property
    def checkout_toolsets(self) -> Any: ...

    def dispatch(self, name: str, arguments: dict[str, object] | None = None, project: Path | None = None) -> object: ...


class SessionsNotLoaded(LookupError):
    """A call named a session, and no module that keeps sessions has registered how to open one in this process."""

    def __init__(self, session_file: str) -> None:
        super().__init__(f"cannot open {session_file!r}: no sessions are registered with SESSION_OPENING in this process")
        self.session_file = session_file


@dataclass(frozen=True)
class ToolRequest:
    """The request a call answers: the chat that sent it and, for a call the cdd server answers, the tool it names by its
    published name, the MCP host answering it, and whether that host answers it for a chat. A call made in process, by
    a spec or a script, answers an empty request: no tool, no host, and no chat unless it names one.

    Every chat shares the server's one interpreter, so work a call that answers a chat starts that would hold the
    interpreter for minutes, such as a graph build, runs in a worker process; a call made in process does that work in
    its own process."""

    chat: ChatPointer | None = None
    tool: str = ""
    mcp_host: AnsweringMcpHost | None = None
    answers_a_chat: bool = False
    from_a_view: bool = False
    """Whether a view sent the call, such as the Story editor through the board server, rather than a chat's agent: an
    edit it makes is a person's edit on a view, still answered for the chat the view serves."""

    def sent_by(self, chat: ChatPointer | None) -> ToolRequest:
        """This request as chat sent it; the chat it names already when chat is none."""
        return self if chat is None else replace(self, chat=chat)


class CallsBeingAnswered:
    """The call a tool is answering on each thread, kept only so ``report_progress`` deep under a tool reaches the chat
    that asked without each layer passing a reporter on. Nothing reads a session or a chat from it: a board, a session,
    and a chat are handed the call that asked. The process keeps one (``CALLS_BEING_ANSWERED``): the MCP host and an
    in-process answer mark the call they run."""

    def __init__(self) -> None:
        self._answering: ContextVar[ToolCall | None] = ContextVar("answering_call", default=None)
        # When each thread answering a call began its outermost one, by the thread, so a run in the background gives
        # way to the calls running beside it (``BackgroundRuns``, #211).
        self._began: dict[int, float] = {}
        # When the last outermost call ended (``time.monotonic``), so a run in the background waits for a quiet moment
        # before it holds the interpreter in one piece (``BackgroundRuns.may_walk_heap``, #219).
        self._last_ended = float("-inf")
        # What each thread does once its outermost call is answered (``once_answered``), by the thread.
        self._following: dict[int, list[Callable[[], None]]] = {}
        self._guard = threading.Lock()

    @property
    def current(self) -> ToolCall | None:
        """The call a tool is answering now on this thread; none outside a call."""
        return self._answering.get()

    @property
    def threads_answering(self) -> dict[int, float]:
        """Each thread answering a call now, with when it began its outermost one (``time.monotonic``)."""
        with self._guard:
            return dict(self._began)

    @property
    def last_ended(self) -> float:
        """When the last call answered on any thread ended (``time.monotonic``); minus infinity before any has."""
        with self._guard:
            return self._last_ended

    def once_answered(self, follow: Callable[[], None]) -> None:
        """Do follow once the outermost call this thread is answering has been, or at once when it answers none, so what
        follows an edit never starts while the edit's tool is still at work."""
        thread = threading.get_ident()
        with self._guard:
            if thread in self._began:
                self._following.setdefault(thread, []).append(follow)
                return
        follow()

    @contextmanager
    def answering(self, call: ToolCall) -> Iterator[ToolCall]:
        """Mark call as the one being answered on this thread while its tool runs. A call made inside another that no
        one listens to of its own reports its progress to whoever listens to the other."""
        outer = self._answering.get()
        if outer is not None and call.reporter is None:
            call.reporter = outer.reporter
        thread = threading.get_ident()
        with self._guard:
            outermost = thread not in self._began
            if outermost:
                self._began[thread] = time.monotonic()
        token = self._answering.set(call)
        try:
            yield call
        finally:
            self._answering.reset(token)
            if outermost:
                with self._guard:
                    self._began.pop(thread, None)
                    self._last_ended = time.monotonic()
                    following = self._following.pop(thread, [])
                for follow in following:
                    follow()


CALLS_BEING_ANSWERED = CallsBeingAnswered()


class SessionOpening:
    """How the process's calls open their sessions: the one *SessionOpener* the module that keeps sessions
    (space/session) registers when it is imported (``SESSION_OPENING.open_with(opener)``), so the framework opens a
    call's session without importing it. The process keeps one (``SESSION_OPENING``); where no opener is registered,
    a call works in no session."""

    def __init__(self) -> None:
        self._opener: SessionOpener | None = None

    def open_with(self, opener: SessionOpener) -> None:
        """Have every call find its sessions through opener."""
        self._opener = opener

    def saved_in(self, project: Path | str) -> CallSession | None:
        """The session saved as open in the ``.sessions/session.json`` of the checkout holding project, main when none
        is, for work on a project that serves no call, such as the agent BDD harness or a diagnostics probe; none when
        no sessions are registered. It is read again on each ask, so a switch or a close made through MCP is seen at
        once."""
        return self._opener.saved_in(Path(project).resolve()) if self._opener is not None else None

    def open_in(self, call: ToolCall) -> CallSession | None:
        """The session saved as open in the call's project; none when no sessions are registered."""
        return self._opener.open_in(call) if self._opener is not None else None

    def named_in(self, session_file: str, call: ToolCall) -> CallSession | None:
        """The session whose session.json is session_file, for call."""
        if self._opener is None:
            raise SessionsNotLoaded(session_file)
        return self._opener.named_in(session_file, call)

    def warm_open_in(self, call: ToolCall) -> None:
        """Start making the graph of the session the call's chat has open in its project current in the background, as a
        cdd server does for the checkout it serves when it starts, for main's; nothing when no sessions are registered."""
        if self._opener is not None:
            self._opener.warm_open_in(call)

    def graphs_open(self) -> list[OpenGraph]:
        """Each graph this process holds now for a session; none when no sessions are registered."""
        return self._opener.graphs_open() if self._opener is not None else []


SESSION_OPENING = SessionOpening()


class ToolCall:
    """One call of a tool as its caller made it: the arguments it sent, the folder of the project the calling chat
    works on, and the request it answers (``request``): the chat it came from, and for a call the cdd server answers,
    the tool it names and the MCP host answering it. One cdd server answers every chat, so a tool reads its project, its
    chat, and the session open there from its own call; read from whatever the process worked on last, a call from one
    chat would act on another chat's project. A call that names no project, such as one a spec makes in process, works
    in no session."""

    def __init__(
        self,
        arguments: dict[str, Any] | None = None,
        project: Path | str | None = None,
        request: ToolRequest = ToolRequest(),
        reporter: Callable[[str], None] | None = None,
    ) -> None:
        self.arguments = dict(arguments or {})
        # Asked in one call that keeps the interpreter: every chat's call is made on the loop all answers wait for (card 94ec19ac1b39).
        self.project = whole_path(project) if project is not None else None
        self.request = request
        self.reporter = reporter
        """Whoever listens to the call's progress, such as the MCP host sending it to the chat as notifications; none
        for a call no one listens to, whose reports go nowhere."""
        self.last_progress = ""
        """What the call's tool last said it is doing, kept whether or not anyone listens, so a call waiting for this
        one, as for the graph it is reading, tells its own caller what it waits on."""
        self.edited: object | None = None
        """The node an edit tool changed for this call, which a chat is sent in place of the whole model the tool
        answers (``PersistentNode.for_chat``); none for a call that edited no node."""
        self.files_not_written: list[str] = []
        """Each file the call's edits changed whose text waits to be written, as its answer says it, with why."""
        self._session: CallSession | None = None
        # The session the call names, as a board command names its ticket's (``session_named``), which it works for.
        self._named_session: CallSession | None = None
        self._made_while_loading: dict[str, Any] | None = None

    @contextmanager
    def loading_objects(self) -> Iterator[None]:
        """While the tool loads the objects its call names, before it acts on any: what one loader makes for the call is
        kept for the loaders after it (``made_once_while_loading``), so two objects named in one file, as a move names
        the story moved and the story it goes before, open that file once. Nothing is kept once they are loaded, since the
        tool may then change what was made."""
        self._made_while_loading = {}
        try:
            yield
        finally:
            self._made_while_loading = None

    def made_once_while_loading(self, key: str, make: Callable[[], Any]) -> Any:
        """What make makes for key: made once while the call loads its objects, and answered again to each loader that
        asks by the same key; made anew at any other time."""
        if self._made_while_loading is None:
            return make()
        if key not in self._made_while_loading:
            self._made_while_loading[key] = make()
        return self._made_while_loading[key]

    def report_progress(self, message: str) -> None:
        """Tell whoever listens to this call what its tool is doing now, and keep it as its last progress; nothing is
        told when no one listens."""
        self.last_progress = message
        if self.reporter is not None:
            self.reporter(message)

    @classmethod
    def sent(cls, arguments: dict[str, Any] | None, project: Path | str | None, request: ToolRequest = ToolRequest()) -> ToolCall:
        """A call as a chat sent it: the chat its arguments name is taken out of them and kept as the request's chat, so
        the tool is handed only its own arguments; the chat the request itself names is the call's chat when the
        arguments name none. A ``chat_folder`` argument names the folder the chat works in now, and is the call's
        project in place of project, so its sessions are read from that folder's checkout."""
        chat, remaining = ChatPointer.taken_from(arguments)
        chat_folder = str(remaining.pop(CHAT_FOLDER_ARGUMENT, "") or "").strip()
        return cls(remaining, chat_folder or project, request.sent_by(chat))

    @classmethod
    def from_sent(cls, sent: dict[str, Any], mcp_host: AnsweringMcpHost) -> ToolCall:
        """The call one lane's server handed this one, which mcp_host answers for the chat that sent it: the tool, its
        arguments, its project, and its chat, as the sending lane wrote them (``as_sent``)."""
        chat = ChatPointer.from_request(str(sent.get("chat") or ""))
        request = ToolRequest(chat, str(sent.get("tool") or ""), mcp_host, answers_a_chat=True, from_a_view=bool(sent.get("from_a_view")))
        return cls.sent(dict(sent.get("arguments") or {}), str(sent.get("project") or "") or None, request)

    def as_sent(self) -> dict[str, Any]:
        """This call as one lane's server hands it to the other's, as JSON: the tool, its arguments, its project, its
        chat, and whether a view sent it (``from_sent`` reads it back), so the other lane answers a view the whole model."""
        return {"tool": self.request.tool, "arguments": dict(self.arguments), "project": str(self.project or ""), "chat": self.chat_id, "from_a_view": self.request.from_a_view}

    @property
    def chat_id(self) -> str:
        """The id of the chat the call came from; empty when it names none."""
        chat = self.request.chat.id if self.request.chat is not None else ""
        return "" if chat == _NO_CHAT else chat

    @property
    def identity(self) -> str:
        """Two calls with the same identity ask for the same work: the same tool, on the same project, with the same
        arguments, from the same chat."""
        return json.dumps([self.request.tool, str(self.project), self.arguments, self.chat_id], sort_keys=True, default=str)

    @property
    def named_paths(self) -> list[str]:
        """The files and folders the call's arguments name, each once, as the caller wrote them: the one place a tool
        call's input is read for its paths, so the session log, the hook server, and the hooks that log or toast a call
        all read the same ones."""
        listed = self.arguments.get(_PATHS_ARGUMENT)
        values = [self.arguments.get(key) for key in _PATH_ARGUMENTS] + (listed if isinstance(listed, list) else [])
        return list(dict.fromkeys(str(value).strip() for value in values if isinstance(value, str) and value.strip()))

    @property
    def session(self) -> CallSession | None:
        """The session saved as open in the ``.sessions/session.json`` of the checkout holding the project, main when
        none is, read once for this call; none when the call names no project or no sessions are registered. Every call
        in a session works on the one object its sessions hold for it; the lines a call logs point at this call's
        chat."""
        if self.project is None:
            return None
        if self._session is None:
            self._session = SESSION_OPENING.open_in(self)
        return self._session

    def session_named(self, session_file: str) -> CallSession | None:
        """The session whose session.json is session_file, a path from the project or an absolute one, for this call.
        A board command names its ticket's session this way, because it runs in whichever chat it is sent to, so the
        call then works for that session (``session_worked_for``)."""
        named = SESSION_OPENING.named_in(session_file, self)
        self.works_for(named)
        return named

    def works_for(self, session: CallSession | None) -> None:
        """Have this call work for session, which it names or whose object it loads, such as a ticket's: what differs by
        session is then session's (``session_worked_for``). None leaves it working for the one it did."""
        if session is not None:
            self._named_session = session

    @property
    def session_worked_for(self) -> CallSession | None:
        """The session this call works for: the one it names (``session_named``), as a board command run in any chat
        names its ticket's, else the session its chat has open (``session``). What differs by session, such as the
        formats chosen and the reports kept, is that session's."""
        return self._named_session if self._named_session is not None else self.session

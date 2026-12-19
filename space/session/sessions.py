"""Sessions - the work sessions of one checkout, kept in its ``.sessions`` folder, and which of them is open."""

from __future__ import annotations

import os
import threading
import time
from functools import cached_property
from pathlib import Path

from harness.installation.data_class import data_field, language_adapter
from harness.installation.json_file import HeldJsonFile, JsonFile, JsonFileUnreadable
from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import SESSION_OPENING, OpenGraph, ToolCall
from harness.installation.files import command
from harness.mcp.mcp_annotations import idempotent, long_call, mcp
from harness.annotations.name import Name
from harness.chat.chat import Chats
from space.repo.repo import Repo
from space.session.files.file_manager import FileManager
from space.session.fix_sending import BOARD_FILE, FixSending
from space.session.session_saves import SERVED_SAVES, SessionSaves
from harness.process.answer_reads import HeldForAnswer, ServedAnswers
from space.session.open_sessions import OpenSessions, UnknownSessionError
from space.session.session import MAIN_SESSION_NAME, Session, SessionNotFoundError
from space.session.session_record import SESSION_FILE, SessionFields
from space.session.checkout_graph import CheckoutGraph
from space.session.branch_owners import BranchOwners, SessionClaims, WithheldBranches
from space.session.checkout_worktrees import CheckoutWorktrees
from space.session.resolved_folders import RESOLVED_FOLDERS
from space.work_state import COMPLETE_FOLDER, SESSIONS_FOLDER, WorkState

BACKLOG_FOLDER = "_backlog"
# Folders in `.sessions` whose names start with this are the ones the sessions share, such as the backlog.
_SHARED_FOLDER_MARK = "_"
# How often the held sessions are checked for a graph nobody asks for any more.
SECONDS_BETWEEN_IDLE_SWEEPS = 60


@language_adapter(language="typescript")
@agent_toolset
class Sessions:
    """The work sessions of one checkout: open ones in ``.sessions/{name}/``, closed ones in ``.sessions/_complete/``.
    Which one each chat has open is its part *OpenSessions* (``sessions.opened``); ``main`` works on the whole
    repository and is open when no other is. Whether the process is giving an answer from them, which their sessions
    hold what they read for, is its part *ServedAnswers* (``sessions.answers``).

    One *Session* is kept here for each session folder, made the first time it is read and read again from its folder
    on each ask, so every call in a session, from any chat, works on the same object, which holds that session's graph
    and its one instance of each practice. A call's chat is the call's own: the lines it logs go through
    ``session.log.by(chat)``."""

    def __init__(self, project: Path | str) -> None:
        # The checkout holding the project, made once: every session this loads works in it.
        self.repo = Repo.of_project(project)
        self.root = self.repo.root
        # The worktrees and branches each session's checkout is found among, listed once and read again after a moment.
        self.worktrees = CheckoutWorktrees(self)
        # Which folders in ``.sessions`` hold a session, and the one Session held for each.
        self.listing = SessionListing(self)
        self.held = HeldSessions(self)
        # The answer the process gives from these sessions, while it serves calls from them (*CallSessions*).
        self.answers = ServedAnswers()
        # Which session each chat has open in this checkout, and switching a chat to another.
        self.opened = OpenSessions(self)
        # The checkout's one knowledge graph, which every session working on the whole checkout holds (CDR 0007).
        self._graph = CheckoutGraph(self)

    @classmethod
    @tool_subject
    def of_project(cls, project: Path) -> Sessions:
        """The sessions of project, the project the running call names, as this process holds them between calls."""
        return SERVED_SESSIONS.of_project(project)

    @cached_property
    def file_manager(self) -> FileManager:
        """Lists, finds, and reads the files anywhere in this checkout, named from its top; made once."""
        return FileManager(self.root, (self.root,))

    @property
    def folder(self) -> Path:
        """The `.sessions` folder that holds the sessions and what they share on the board: the repository's own, in its
        main clone, whichever checkout these sessions serve. A ticket's record stays on main, and its worktree's branch
        carries only the work."""
        return self.repo.main_clone.root / SESSIONS_FOLDER

    @property
    @data_field
    def names(self) -> list[str]:
        """The sessions a person can open: main, then the open work sessions in name order."""
        return [MAIN_SESSION_NAME, *self.listing.open_names()]

    @property
    @data_field
    def open_session(self) -> Session:
        """The session open in this checkout for a call that names no chat, as a page's first read before it opens one of
        its own: the ticket whose own worktree this is, else the one a call naming no chat switched to here, else main."""
        return self.opened.current("")

    @property
    def board_file(self) -> Path:
        """The file in the sessions' folder that keeps what they share on the board."""
        return self.folder / BOARD_FILE

    @cached_property
    def fix_sending(self) -> FixSending:
        """Where every app of the repository sends its messages: the chat chosen for them and whether each goes straight
        to it or into its prompt; made once, reading the board's file on every ask."""
        return FixSending(self.board_file, Chats.load())

    @property
    def saves(self) -> SessionSaves:
        """The commits that keep the sessions' records on main, shared with every checkout of the repository."""
        return SERVED_SAVES.of(self.repo.main_clone, self.folder)

    @property
    def backlog_folder(self) -> Path:
        """Where sessions wait before work starts, and where a session moved back is held."""
        return self.folder / BACKLOG_FOLDER

    @property
    def closed_folder(self) -> Path:
        """Where closed sessions are kept, each in its own folder under its name."""
        return self.folder / COMPLETE_FOLDER

    def folder_of(self, name: str) -> Path:
        """The folder of the session called name, in the repository's own ``.sessions``."""
        return self.folder / name

    def all(self) -> list[Session]:
        """Every session the board shows: main first, the default session that works on the whole repository, then the
        work sessions, open ones before closed; never the folders the sessions share."""
        return [self.held.load(folder) for folder in self._shown_folders()]

    def _shown_folders(self) -> list[Path]:
        return [self.folder_of(MAIN_SESSION_NAME), *self.listing.work_folders()]

    def read_apart(self) -> SessionsRead:
        """Every session ``all`` lists whose session.json reads, with the failure of each one that does not, such as a
        file cut off half way: a reader that shows many sessions, such as the board, shows the rest and names the file,
        where ``all`` stops at the first."""
        read = SessionsRead()
        for folder in self._shown_folders():
            try:
                read.sessions.append(self.held.load(folder))
            except JsonFileUnreadable as failure:
                read.failures.append(failure)
        return read

    def named(self, name: str) -> Session | None:
        """The session called name: the main session, or a work session, open before closed; none when there is none.
        Only that session's folder is read, so a tool that names one session does not load every other."""
        found = self.folder_named(name)
        return self.held.load(found) if found is not None else None

    def folder_named(self, name: str) -> Path | None:
        """The record folder of the session called name: main's, or a work session's, open before closed; none when
        there is none."""
        if name == MAIN_SESSION_NAME:
            return self.folder_of(name)
        if not self.listing.is_work_session(name):
            return None
        open_folder = self.folder / name
        candidates = (open_folder, self.closed_folder / name) if self.listing.is_open(open_folder) else (self.closed_folder / name,)
        return next((folder for folder in candidates if folder.is_dir()), None)

    def with_file(self, session_file: str) -> Session:
        """The session whose session.json is session_file, a path from this checkout's top or an absolute one, read
        without opening it. A board command names its ticket's session this way, because it runs in whichever chat it
        is sent to, and that chat's open session can be another. The main session always exists, as ``named`` and
        ``switch`` treat it, so its own session.json path finds it before anything has written that file. A bare name,
        such as ``checkout-flow``, finds the session ``named`` finds, as ``switch`` opens it by that name. A path from
        the top is read in the main clone, whose ``.sessions`` keeps every session, so a page opened on a ticket's
        worktree finds the same sessions as one opened on the main clone."""
        if self._is_bare_name(session_file):
            return self._by_name(session_file)
        named = Path(session_file)
        found = named if named.is_absolute() else self.folder.parent / named
        is_main = found.name == SESSION_FILE and found.parent.resolve() == self.folder_of(MAIN_SESSION_NAME).resolve()
        if not session_file or not (found.is_file() or is_main):
            raise SessionNotFoundError(session_file)
        return self.held.load(found.parent)

    def _is_bare_name(self, session_file: str) -> bool:
        return bool(session_file) and Path(session_file).name == session_file and session_file != SESSION_FILE

    def _by_name(self, name: str) -> Session:
        found = self.named(name)
        if found is None:
            raise SessionNotFoundError(name)
        return found

    def create(self, name: str, workpath: Path | None = None, *, title: str = "", scope: str = "", parent: str = "") -> Session:
        """A new session called name, its name, title, scope, and parent written once in its ``session.json``. workpath
        is kept only when it is a folder chosen other than this checkout, since the root is otherwise derived; a relative
        workpath is read from this checkout, never from the folder the process runs in, which for the cdd server is its
        own runtime. It is not opened, because a session made for later, such as a board ticket, is not the one being
        worked on."""
        session = self.held.at(self.folder / Name(name).title_slug)
        chosen = (self.root / workpath).resolve() if workpath is not None else None
        kept = self.repo.path_from_top(chosen) if chosen is not None and chosen != self.root else ""
        given = {key: value for key, value in (("name", session.name), ("title", title), ("scope", scope), ("parent", parent), ("workpath", kept)) if value}

        def made(fields: SessionFields) -> None:
            for key, value in given.items():
                setattr(fields, key, value)

        session.record.update(made, ", ".join(f"{key} {value}" for key, value in given.items()))
        session.placed()
        session.log.seed_first_loop()
        return session

    @idempotent
    @noSessionLog
    @mcp
    @command(name="current-session")
    @agent_tool
    def current(self, call: ToolCall | None = None) -> Session:
        """The open session of this chat; the main session, which works on the whole repository, when none is named."""
        return self.opened.current(call.chat_id if call is not None else "")

    @long_call
    @mcp
    @command(name="switch-session")
    @agent_tool
    def switch(self, name: str = "", workpath: Path | None = None, create: bool = False, call: ToolCall | None = None) -> str:
        """Open the session called ``name`` for this chat. Returns how to keep its log.

        ``name`` defaults to the session this chat has open, then to its open ``branch``.
        A name no session has is refused, naming the sessions there are, so a misspelt name never makes a session and a
        card on the board nobody asked for; pass ``create`` true only when the person asked for a new session, and it
        makes the session's folder.
        ``workpath`` is a folder a new session works in; without one its root is derived: its worktree, else the checkout.
        A switch writes nothing in the checkout and does not touch branches or worktrees: when the session has its own
        worktree and the call's chat works elsewhere, the answer opens by saying to start a chat in that worktree.
        A chat in a ticket's own worktree always opens that ticket's session, whatever name it asks for, because the
        worktree holds only that ticket's work; the answer says so when it asked for another."""
        return self.opened.switch(name, workpath, create, call).instructions

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> Sessions:
        """The sessions a person can open, by name, and the one open in this checkout, as a page draws them."""
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def open(self, name: str) -> Session:
        """Open the session called ``name`` in the page that asks: answer it as the checkout it works in reads it, its own
        worktree, else the repository's main clone. The page keeps the session by its name and names that checkout in
        every call it makes next, so each of them works on this session. Nothing is kept for the checkout or any chat, so
        two pages on one checkout keep a session each: a chat opens one with ``sessions.switch``. A name no open session
        has is refused, naming those there are."""
        if name not in self.names:
            raise UnknownSessionError(name, self.names)
        worktree = self.held.load(self.folder_of(name)).placed().checkout.own_worktree
        there = SERVED_SESSIONS.of_project(worktree.root if worktree is not None else self.repo.main_clone.root)
        return there.held.load(there.folder_of(name))

    @property
    def graph(self) -> CheckoutGraph:
        """The checkout's one knowledge graph (*CheckoutGraph*), made with the sessions and kept: every session working on
        the whole checkout holds it, so a second session adds its own objects and its filter, never a graph."""
        return self._graph


class SessionsRead:
    """*SessionsRead* is one read of a checkout's sessions that went on past a session.json it could not read: the
    sessions that read, in the board's order, and the failure of each that did not, which names its file."""

    def __init__(self) -> None:
        self.sessions: list[Session] = []
        self.failures: list[JsonFileUnreadable] = []


class SessionListing:
    """Which folders in a checkout's ``.sessions`` hold a session: main, the open work sessions, and the closed ones,
    never the folders the sessions share or what a closed session left behind among the open ones. The open sessions'
    folders are listed once for each answer, however many tickets ask for them: a board reads every ticket's branch, and
    each branch read asks which sessions are open."""

    def __init__(self, sessions: Sessions) -> None:
        self._sessions = sessions
        # The open sessions' folders, listed once for each answer that asks.
        self._open_folders = HeldForAnswer[list[Path]]()
        # Which session each branch belongs to, worked out once for each answer that asks.
        self._branch_owners = HeldForAnswer[BranchOwners]()
        # Each work session's session.json, read again only once it changes, by the session's folder.
        self._records: dict[Path, HeldJsonFile] = {}
        # The board's threads read the records at once, so the held records are let go and added to under one lock.
        self._records_lock = threading.Lock()
        # The branches given to no session, each logged once while its cause stands.
        self._withheld = WithheldBranches()

    def work_folders(self) -> list[Path]:
        return self._open() + self._closed()

    def is_work_session(self, name: str) -> bool:
        return bool(name) and name != MAIN_SESSION_NAME and not name.startswith(_SHARED_FOLDER_MARK)

    def is_open(self, folder: Path) -> bool:
        return folder.is_dir() and self.is_work_session(folder.name) and not self.is_left_behind(folder)

    def is_left_behind(self, folder: Path) -> bool:
        """Whether folder, among the open sessions, is only what a closed or deleted session of its name left there,
        such as a progress cache written before its move or a folder Windows would not let go of: it holds no
        session.json, and the session is kept among the closed ones or the folder holds no file at all. The board would
        otherwise list that session twice, or a deleted one again."""
        if (folder / SESSION_FILE).is_file():
            return False
        return (self._sessions.closed_folder / folder.name).is_dir() or not any(inner.is_file() for inner in folder.rglob("*"))

    def open_names(self) -> list[str]:
        """The names of the open work sessions in the repository's own .sessions."""
        return [folder.name for folder in self._open()]

    def branch_owners(self) -> BranchOwners:
        """Which work session, open or closed, each branch belongs to, from the sessions' names and what their records
        name, read from their session.json files alone: a session made to read its record would find its own branch,
        which asks this again. A closed session whose close kept its worktree still owns its branch."""
        return self._branch_owners.get(self._sessions.answers.current, self._read_branch_owners)

    def forget(self) -> None:
        """List the open sessions again at the next ask: a session's folder was just moved or removed."""
        self._open_folders.drop()
        self._branch_owners.drop()

    def _read_branch_owners(self) -> BranchOwners:
        open_folders = self._open()
        closed_folders = self._closed()
        # Records of folders no longer listed, such as one moved by a close, are let go.
        listed = set(open_folders) | set(closed_folders)
        with self._records_lock:
            self._records = {folder: record for folder, record in self._records.items() if folder in listed}
        return BranchOwners(self._claims_of(open_folders), self._claims_of(closed_folders), self._withheld)

    def _claims_of(self, folders: list[Path]) -> SessionClaims:
        """The names of the sessions in folders, the branch and worktree each one's record names, and each folder whose
        record nobody can read, with what failed."""
        claims: dict[str, list[str]] = {}
        worktrees: dict[str, str] = {}
        unreadable: dict[Path, str] = {}
        for folder in folders:
            try:
                fields = SessionFields(self._record_of(folder).read())
            except JsonFileUnreadable as failure:
                unreadable[folder] = str(failure)
                continue
            if fields.branch:
                claims.setdefault(fields.branch, []).append(folder.name)
            if str(fields.worktree or "").strip():
                worktrees[folder.name] = str(fields.worktree).strip()
        records = {folder.name: folder / SESSION_FILE for folder in folders}
        return SessionClaims((folder.name for folder in folders), claims, worktrees, unreadable, records)

    def _record_of(self, folder: Path) -> HeldJsonFile:
        with self._records_lock:
            record = self._records.get(folder)
            if record is None:
                record = self._records[folder] = HeldJsonFile(JsonFile(folder / SESSION_FILE))
            return record

    def _open(self) -> list[Path]:
        """The open sessions' folders, in name order, listed once for the answer being given."""
        return list(self._open_folders.get(self._sessions.answers.current, self._listed_open))

    def _closed(self) -> list[Path]:
        """The closed sessions' folders, in name order: listed in one pass, which tells each folder from a file with no
        further question to the disk for each (#222)."""
        try:
            with os.scandir(self._sessions.closed_folder) as entries:
                return sorted(Path(entry.path) for entry in entries if entry.is_dir())
        except OSError:
            return []

    def _listed_open(self) -> list[Path]:
        if not self._sessions.folder.is_dir():
            return []
        return [folder for folder in sorted(self._sessions.folder.iterdir()) if self.is_open(folder)]


class HeldSessions:
    """The one *Session* a checkout's sessions hold for each record folder, made the first time it is read, so every
    call in a session, from any chat, works on the same object, and held under the record folder it moves to."""

    def __init__(self, sessions: Sessions) -> None:
        self._sessions = sessions
        self._held: dict[Path, Session] = {}
        self._held_lock = threading.Lock()
        # When the held sessions' idle graphs were last let go of.
        self._swept_at = time.monotonic()

    def load(self, folder: Path) -> Session:
        """The session whose record folder is folder, read without opening it: the one object these sessions hold for
        that folder, placed where it works now, so a worktree opened or a workpath chosen since is seen."""
        return self.at(Path(folder)).placed()

    def at(self, folder: Path) -> Session:
        """The one Session held for the record folder folder, made the first time it is asked for, its work kept beside
        its record until it is placed."""
        key = RESOLVED_FOLDERS.of(folder)
        with self._held_lock:
            held = self._held.get(key)
            if held is None:
                held = self._held[key] = Session(self._sessions, folder)
        self._let_go_of_idle_graphs(key)
        return held

    def _let_go_of_idle_graphs(self, asked: Path) -> None:
        """Let go of the graph of each session held but the one asked for at asked that nobody has asked for in a while,
        at most once a minute, so a server that has worked in many sessions holds only the graphs still in use."""
        now = time.monotonic()
        if now - self._swept_at < SECONDS_BETWEEN_IDLE_SWEEPS:
            return
        self._swept_at = now
        with self._held_lock:
            others = [session for path, session in self._held.items() if path != asked]
        for session in others:
            session.session_graph.let_go_when_idle(now)

    def moved(self, session: Session, moved_from: Path) -> None:
        """Hold session under the record folder it moved to, such as ``.sessions/_complete/alpha``, so reading it there
        finds the same object."""
        with self._held_lock:
            self._held.pop(Path(moved_from).resolve(), None)
            self._held[session.record_folder.resolve()] = session
        self._sessions.listing.forget()

    def let_go(self) -> None:
        """Let go of every session held (``SessionGraph.let_go``): its graph reads nothing more and its workers end."""
        with self._held_lock:
            held = list(self._held.values())
        for session in held:
            session.session_graph.let_go()

    def graphs_open(self) -> list[OpenGraph]:
        """Each graph a session held made and has not let go of, once: the checkout's one graph under the main session's
        name, whichever sessions hold it."""
        with self._held_lock:
            held = list(self._held.values())
        repository = self._sessions.repo.main_clone.root
        counted: dict[int, OpenGraph] = {}
        for session in held:
            graph, count = session.session_graph.made, session.session_graph.node_counter
            if graph is not None and count is not None and id(graph) not in counted:
                name = MAIN_SESSION_NAME if session.session_graph.checkout_graph is not None else session.name
                counted[id(graph)] = OpenGraph(repository, name, count)
        return list(counted.values())

    def holding(self, graph: CheckoutGraph) -> list[Session]:
        """The sessions held that hold graph, their checkout's one graph."""
        with self._held_lock:
            held = list(self._held.values())
        return [session for session in held if session.session_graph.checkout_graph is graph]

    def removed(self, session: Session) -> None:
        """Hold session no more, its folders deleted."""
        with self._held_lock:
            self._held.pop(session.record_folder.resolve(), None)
        self._sessions.listing.forget()


class CallSessions:
    """The sessions of every project this process serves, each made once and held while it runs, so every call in a
    session works on the session's one graph and one instance of each practice, which those sessions keep. Through them
    a tool call finds the sessions it works in: the session open in the call's project, or the one a board command names
    by its session.json; and the session open in a project for work that serves no call, such as a hook event. Each is
    the one object its sessions hold for its folder; the lines a call logs point at the call's chat through
    ``session.log.by(call.request.chat)``. Registered with ``SESSION_OPENING`` when this module is imported,
    so the framework opens a session without importing space."""

    def __init__(self) -> None:
        self._of_project: dict[Path, Sessions] = {}
        self._lock = threading.Lock()

    def of_project(self, project: Path | str) -> Sessions:
        """The sessions of the checkout holding project, made the first time this process works in it. They are held by
        the checkout's top, as its one Repo is, so a call naming a folder inside the checkout, or a session.json with no
        project, reaches the same sessions, and through them the one Session of each folder."""
        repo = Repo.of_project(project)
        with self._lock:
            held = self._of_project.get(repo.root)
            if held is None:
                held = self._of_project[repo.root] = Sessions(repo.root)
        # Each call, and each hook event, finds its sessions here, so each begins an answer of its own.
        held.answers.begin()
        return held

    def forget_under(self, folder: Path) -> None:
        """Let go of the sessions of every checkout inside folder, such as a spec's throwaway project once it is removed,
        so their graphs and practices are not kept for as long as the process runs; a later call in a project there
        makes its sessions again. Each session is let go of (``HeldSessions.let_go``), so its graph reads nothing more of a
        folder being removed."""
        top = folder.resolve()
        with self._lock:
            forgotten = [self._of_project.pop(root) for root in [root for root in self._of_project if root.is_relative_to(top)]]
        for sessions in forgotten:
            sessions.held.let_go()

    def saved_in(self, project: Path) -> Session:
        return self.of_project(project).current()

    def open_in(self, call: ToolCall) -> Session:
        """The session the call's chat has open, read from the checkout the chat works in: a chat whose ticket is open
        in its own worktree keeps that session's details in the worktree's ``.sessions``."""
        return self.of_project(call.project).current(call)

    def warm_open_in(self, call: ToolCall) -> None:
        """Start making the graph of the session the call's chat has open in its checkout current, on a thread of its own
        (``SessionGraph.warm``): main's, for the cdd server's start, which names no chat. Every other session's graph
        is made when a call first asks for it: warming the session of every chat working there held about 1,700 MB on
        2026-12-14 that nothing had asked for in 25 minutes (card 03161d30b750)."""
        self.open_in(call).session_graph.warm(call)

    def graphs_open(self) -> list[OpenGraph]:
        with self._lock:
            projects = list(self._of_project.values())
        return [graph for sessions in projects for graph in sessions.held.graphs_open()]

    def named_in(self, session_file: str, call: ToolCall) -> Session:
        project = call.project if call.project is not None else Path(session_file).resolve().parent
        return self.of_project(project).with_file(session_file)


# The sessions this process serves, held for as long as it runs.
SERVED_SESSIONS = CallSessions()
SESSION_OPENING.open_with(SERVED_SESSIONS)

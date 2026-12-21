"""The two Python tiers the Session Board's shared scenarios replay on.

The domain tier hands a scenario's steps the domain classes themselves: `Board`, `Ticket`, `BacklogItem`, the project's
`Sessions` as this process holds them, and the `Validate` and `Generate` actions, on a throwaway project.

The server tier hands them the same operations reached through the cdd server, the way an agent or the board app
reaches them: every call goes to `ProjectToolsets.invoke` by its published name, with JSON in and
JSON out, on a server started with the board's toolsets on the throwaway project. `BoardTools`, `TicketTools`, and
`BacklogItemTools` are the Python form of the language adapter the board app reaches the same tools through
(`@language_adapter` on Board, Ticket, and BacklogItem): one method per tool, named as the tool is.
"""

from __future__ import annotations

from types import SimpleNamespace

import functools
import json
import os
import shutil
from pathlib import Path
from typing import Any

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

from cdd_guidance.actions.generate.generate import Generate  # noqa: E402
from space.kanban.backlog_item import BacklogItem  # noqa: E402
from space.kanban.board import BacklogItemNotFoundError, Board, FidelityNotFoundError, Stage, TicketNotFoundError  # noqa: E402
from space.kanban.session_board_examples import SURFACE_FIXTURE_PROJECT, SessionsProject  # noqa: E402
from space.kanban.story_test import held_ticket_in, progress_in  # noqa: E402
from space.kanban.ticket import Ticket  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from harness.chat.chat import Chat  # noqa: E402
from harness.chat.comments import Comment, Comments  # noqa: E402
from space.session.fix_sending import FixSending  # noqa: E402
from space.session import Session, Sessions  # noqa: E402
from cdd_guidance.actions.validate.validate import Validate  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

TOOLSETS = (
    "space.kanban.board:Board",
    "space.kanban.board:Stage",
    "space.kanban.ticket:Ticket",
    "space.kanban.ticket:FidelityProgress",
    "space.session.session:Session",
    "space.session.sessions:Sessions",
    "harness.guidance.practice:Practice",
    "harness.graph.pattern_overlays:PatternOverlays",
    "harness.graph.pattern_overlays:PatternOverlay",
    "harness.chat.comments:Comments",
    "harness.chat.comments:Comment",
    "harness.chat.chat:Chat",
    "space.kanban.backlog_item:BacklogItem",
    "cdd_guidance.actions.validate.validate:Validate",
    "cdd_guidance.actions.generate.generate:Generate",
)


class DomainTier:
    """The board's domain on a throwaway project, with nothing between a step and the domain."""

    name = "domain"

    def open(self) -> SimpleNamespace:
        # Our Repo, Branch, and Worktrees are mocked, so no scenario here starts git; the heavy specs and the board app's
        # page specs prove real git.
        project = SessionsProject(SURFACE_FIXTURE_PROJECT, mocks_git=True)
        on_project = {name: OnProject(domain_class, project.root) for name, domain_class in (("Board", Board), ("Stage", Stage), ("Ticket", Ticket), ("BacklogItem", BacklogItem), ("FixSending", FixSending))}
        # The cdd server makes each action for the session open in the call's project, among the sessions this process
        # holds for the project, which the board reads too; so does this tier.
        sessions = Sessions.of_project(project.root)
        return SimpleNamespace(
            project=project,
            chats=ThrowawayChats(),
            **on_project,
            Chat=Chat,
            Comments=Comments,
            Comment=Comment,
            PatternOverlays=SimpleNamespace(load=lambda session: sessions.named(session).pattern_overlays),
            PatternOverlay=SimpleNamespace(load=lambda session, name: sessions.named(session).pattern_overlays[name]),
            sessions=sessions,
            Validate=lambda: Validate(sessions.current()),
            Generate=lambda: Generate(sessions.current()),
            data_of=data_of,
        )

    def close(self, world: SimpleNamespace) -> None:
        world.chats.close()
        world.project.close()


class ThrowawayChats:
    """A folder of chats of its own for one scenario, named by CDD_CHATS_FOLDER while it runs, with Claude Code's
    settings folder inside it, named by CLAUDE_CONFIG_DIR, so a scenario's chats are never the person's: a chat looks for
    its transcript in Claude Code's projects folder, which on the person's machine holds every chat they have had."""

    # Each variable the scenario's chats are read through, and the folder under the throwaway one it names.
    _NAMED = {"CDD_CHATS_FOLDER": ".", "CLAUDE_CONFIG_DIR": "claude"}

    def __init__(self) -> None:
        self._folder = Path(SPEC_FOLDERS.made(prefix="chats-"))
        self._before = {name: os.environ.get(name) for name in self._NAMED}
        for name, below in self._NAMED.items():
            os.environ[name] = str((self._folder / below).resolve())

    def close(self) -> None:
        for name, before in self._before.items():
            if before is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = before
        shutil.rmtree(self._folder, ignore_errors=True)


class OnProject:
    """A board class whose loader and class tools are handed the throwaway project, as the cdd server hands each tool
    call the project the call names; every other member is the class's own."""

    _GIVEN_THE_PROJECT = ("load", "create")

    def __init__(self, domain_class: type, project: Path) -> None:
        self._domain_class = domain_class
        self._project = project

    def __call__(self, *arguments: Any) -> Any:
        return self._domain_class(*arguments)

    def __getattr__(self, member: str) -> Any:
        found = getattr(self._domain_class, member)
        return functools.partial(found, project=self._project) if member in self._GIVEN_THE_PROJECT else found


class ServerTier:
    """The board's operations through the cdd server started on a throwaway project."""

    name = "cdd tools"

    def open(self) -> SimpleNamespace:
        # The cdd server runs in this process, so it works on the same mocked Repo, Branch, and Worktrees as the domain
        # tier and starts no git; the heavy specs and the board app's page specs prove real git.
        project = SessionsProject(SURFACE_FIXTURE_PROJECT, mocks_git=True)
        chats = ThrowawayChats()
        cdd = CddTools(project)
        return SimpleNamespace(
            project=project,
            chats=chats,
            Chat=ChatTools(cdd),
            Comments=CommentsTools(cdd),
            Comment=CommentTools(cdd),
            PatternOverlays=PatternOverlaysTools(cdd),
            PatternOverlay=PatternOverlayTools(cdd),
            Board=BoardTools(cdd),
            Stage=StageTools(cdd),
            Ticket=TicketTools(cdd),
            BacklogItem=BacklogItemTools(cdd),
            Validate=lambda: ActionPrompts(cdd, "validate"),
            Generate=lambda: ActionPrompts(cdd, "generate"),
            data_of=_server_data_of,
        )

    def close(self, world: SimpleNamespace) -> None:
        world.chats.close()
        world.project.close()


class CddTools:
    """The cdd server on the project, called as the MCP host calls it: a tool or prompt by name, JSON in and out.

    It keeps the board it last fetched with board.show and fetches it again only after a tool that can change the
    board, since each fetch sends and encodes the whole board. One place keeps it for every handle, so a change made
    through one handle is seen by the next read through any other."""

    # The tools that change nothing the board shows: the reads, and the comments' reads, which the board does not show.
    # Every other tool, listed here or not, can change the board.
    _LEAVE_BOARD_AS_IT_WAS = frozenset(
        {
            "board.show",
            "board.folders",
            "board.help",
            "board.overview",
            "chat.messages",
            "fidelity-progress.files",
            "fidelity-progress.help",
            "comments.on",
            "comments.show",
            "comments.about",
            "ticket.show",
            "ticket.close_choices",
            "ticket.format_choices",
            "pattern-overlays.show",
            "ticket.fidelity_files",
            "ticket.files_under_workpath",
            *(
                f"session.{read}"
                for read in (
                    "show",
                    "file",
                    "read_file",
                    "all_files",
                    "guidance_selection",
                    "guidance_selection_after",
                    "read_loop",
                    "read_handoff_format",
                    "read_cdr_format",
                    "list_cdrs",
                    "graph_trees",
                    "graph_branch",
                    "graph_members",
                    "graph_filter_choices",
                    "graph_node_ranges",
                    "graph_fix_prompt",
                )
            ),
        }
    )

    def __init__(self, project: SessionsProject) -> None:
        self._server = ProjectToolsets(project=project.root)
        self._server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self._board: str | None = None

    def call(self, tool: str, **arguments: Any) -> Any:
        if tool not in self._LEAVE_BOARD_AS_IT_WAS:
            self._board = None
        answered = self._server.invoke(tool, arguments)
        return json.loads(json.dumps(answered, default=data_of))

    def board(self) -> dict:
        """The board as board.show sends it, kept as JSON text so each read gets its own copy to change freely."""
        if self._board is None:
            self._board = json.dumps(self._server.invoke("board.show", {}), default=data_of)
        return json.loads(self._board)

    def prompt(self, name: str, **arguments: Any) -> Any:
        self._board = None
        return self._server.invoke(name, arguments)


class BoardTools:
    """The board tools: board.show, and every other board tool by its name, such as board.help(practice=...)."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self) -> BoardTools:
        """The board of the project the cdd server was started on."""
        return self

    def show(self) -> BoardTools:
        return self

    def data(self) -> dict:
        return self._cdd.board()

    def folders(self, path: str = "") -> list[str]:
        return self._cdd.call("board.folders", path=path)

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: _handle_of(self._cdd, self._cdd.call(f"board.{operation}", **arguments))


class StageTools:
    """The stage tools: each takes the stage by its name, such as Discovery."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, stage: str) -> StageHandle:
        return StageHandle(self._cdd, stage)


class StageHandle:
    """One stage by name. Each operation is the stage tool of its name, called with the stage's name."""

    def __init__(self, cdd: CddTools, name: str) -> None:
        self._cdd = cdd
        self.name = name

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: self._cdd.call(f"stage.{operation}", stage=self.name, **arguments)


class TicketTools:
    """The ticket tools that open or name a ticket: ticket.create, and the ticket every other ticket tool takes."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, ticket: str) -> TicketHandle:
        return TicketHandle(self._cdd, ticket)

    def create(self, title: str, scope: str = "feature", parent: str = "", path: str = "") -> TicketHandle:
        opened = self._cdd.call("ticket.create", title=title, scope=scope, parent=parent, path=path)
        return TicketHandle(self._cdd, opened["name"])


class TicketHandle:
    """One ticket by name. Each operation is the ticket tool of its name, called with the ticket's name; an answer that
    is a ticket or a backlog item comes back as its handle, as the domain answers with the ticket or item itself."""

    def __init__(self, cdd: CddTools, name: str) -> None:
        self._cdd = cdd
        self.name = name

    def data(self) -> dict:
        found = held_ticket_in(self._cdd.board(), self.name)
        if found is None:
            raise TicketNotFoundError(self.name)
        return found

    def move_before(self, other: TicketHandle) -> TicketHandle:
        """``ticket.move_before``, naming the other ticket as the tool names any ticket."""
        return _handle_of(self._cdd, self._cdd.call("ticket.move_before", ticket=self.name, other=other.name))

    def reassign_parent(self, parent: TicketHandle | None) -> TicketHandle:
        """``ticket.reassign_parent``, naming the parent as the tool names any ticket, and none as no name."""
        answered = self._cdd.call("ticket.reassign_parent", ticket=self.name, parent=parent.name if parent is not None else "")
        return _handle_of(self._cdd, answered)

    @property
    def session(self) -> SessionHandle:
        return SessionHandle(self._cdd, self)

    @property
    def work(self) -> TicketHandle:
        """Its work, as the domain's ``Ticket.work`` answers it: a fidelity's progress on it is that progress's tools."""
        return TicketHandle(self._cdd, self.name)

    def progress_of(self, slug: str) -> FidelityProgressHandle:
        if slug not in [progress["fidelity"]["slug"] for progress in self.data()["progress"]]:
            raise FidelityNotFoundError(slug, f"ticket {self.name!r}")
        return FidelityProgressHandle(self._cdd, self, slug)

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)

        def called(**arguments: Any) -> Any:
            return _handle_of(self._cdd, self._cdd.call(f"ticket.{operation}", ticket=self.name, **arguments))

        return called


class FidelityProgressHandle:
    """One fidelity's progress on a ticket. Each operation is the fidelity-progress tool of its name, called with the
    ticket's name and the fidelity's slug."""

    def __init__(self, cdd: CddTools, ticket: TicketHandle, slug: str) -> None:
        self._cdd = cdd
        self._ticket = ticket
        self.slug = slug

    def data(self) -> dict:
        return progress_in(self._ticket.data(), self.slug)

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)

        def called(**arguments: Any) -> Any:
            answered = self._cdd.call(f"fidelity-progress.{operation}", ticket=self._ticket.name, fidelity=self.slug, **arguments)
            return _handle_of(self._cdd, answered)

        return called


class SessionHandle:
    """A ticket's session. Each operation is the session tool of its name, called with the session's file; its
    practices are each practice's tools, called with the session's file and the practice's name."""

    def __init__(self, cdd: CddTools, ticket: TicketHandle) -> None:
        self._cdd = cdd
        self._ticket = ticket

    def data(self) -> dict:
        return self._ticket.data()["session"]

    def call(self, tool: str, operation: str, **arguments: Any) -> Any:
        """The tool's operation called with the session's file."""
        return self._cdd.call(f"{tool}.{operation}", session=self.data()["session_file"], **arguments)

    @property
    def practices(self) -> PracticesHandle:
        return PracticesHandle(self)

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: _handle_of(self._cdd, self.call("session", operation, **arguments))


class PracticesHandle:
    """A ticket's session's practices: every one the session sends, and one found by its key."""

    def __init__(self, session: SessionHandle) -> None:
        self._session = session

    @property
    def every(self) -> list[PracticeHandle]:
        return [PracticeHandle(self._session, sent["name"]) for sent in self._session.data()["practices"]["every"]]

    def __getitem__(self, key: str) -> PracticeHandle:
        return PracticeHandle(self._session, key)


class PracticeHandle:
    """One practice in a ticket's session: its practice tools, such as enable."""

    def __init__(self, session: SessionHandle, name: str) -> None:
        self._session = session
        self.name = name

    def data(self) -> dict:
        return next(sent for sent in self._session.data()["practices"]["every"] if sent["name"] == self.name)

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)

        def called(**arguments: Any) -> Any:
            self._session.call("practice", operation, practice=self.name, **arguments)
            return self

        return called


class ChatTools:
    """The chat tools: each takes the chat by its id."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, chat: str) -> ChatHandle:
        return ChatHandle(self._cdd, chat)


class ChatHandle:
    """One chat by id. Each operation is the chat tool of its name, called with the chat's id."""

    def __init__(self, cdd: CddTools, chat: str) -> None:
        self._cdd = cdd
        self.id = chat

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: self._cdd.call(f"chat.{operation}", chat=self.id, **arguments)


class BacklogItemTools:
    """The backlog item tools: backlog-item.add, and the item backlog-item.start takes by its title."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, backlog_item: str) -> BacklogItemHandle:
        return BacklogItemHandle(self._cdd, backlog_item)

    def create(self, title: str, text: str = "") -> BacklogItemHandle:
        added = self._cdd.call("backlog-item.create", title=title, text=text)
        return BacklogItemHandle(self._cdd, added["title"])


class BacklogItemHandle:
    def __init__(self, cdd: CddTools, title: str) -> None:
        self._cdd = cdd
        self.title = title

    def start(self, scope: str = "feature", path: str = "") -> TicketHandle:
        started = self._cdd.call("backlog-item.start", backlog_item=self.title, scope=scope, path=path)
        return TicketHandle(self._cdd, started["name"])

    def edit_text(self, text: str) -> BacklogItemHandle:
        return _handle_of(self._cdd, self._cdd.call("backlog-item.edit_text", backlog_item=self.title, text=text))

    def start_under(self, parent: TicketHandle) -> TicketHandle:
        """``backlog-item.start_under``, naming the parent as the tool names any ticket."""
        return _handle_of(self._cdd, self._cdd.call("backlog-item.start_under", backlog_item=self.title, parent=parent.name))

    def delete(self) -> None:
        """``backlog-item.delete``, naming the item by its title as the tool names any backlog item."""
        self._cdd.call("backlog-item.delete", backlog_item=self.title)

    def move_before(self, other: BacklogItemHandle) -> BacklogItemHandle:
        """``backlog-item.move_before``, naming the other item by its title as the tool names any backlog item."""
        return _handle_of(self._cdd, self._cdd.call("backlog-item.move_before", backlog_item=self.title, other=other.title))

    def data(self) -> dict:
        backlog = next(column for column in self._cdd.board()["columns"] if column["name"] == "Backlog")
        found = next((item for item in backlog["items"] if item["title"] == self.title), None)
        if found is None:
            raise BacklogItemNotFoundError(self.title)
        return found


class ActionPrompts:
    """A guidance action's prompts, such as validate.validate, called by the action's own method names."""

    def __init__(self, cdd: CddTools, action: str) -> None:
        self._cdd = cdd
        self._action = action

    def __getattr__(self, prompt: str) -> Any:
        if prompt.startswith("_"):
            raise AttributeError(prompt)
        return lambda **arguments: self._cdd.prompt(f"{self._action}.{prompt}", **arguments)


def _server_data_of(value: Any) -> Any:
    """What a step reads: a handle's data as the server sends it now, and any other answer, already JSON, as it is."""
    handles = (BoardTools, TicketHandle, BacklogItemHandle, FidelityProgressHandle, SessionHandle, PracticeHandle)
    return value.data() if isinstance(value, handles) else value


def _handle_of(cdd: CddTools, answered: Any) -> Any:
    if isinstance(answered, dict) and {"ticket", "fidelity", "state"} <= set(answered):
        return FidelityProgressHandle(cdd, TicketHandle(cdd, answered["ticket"]["name"]), answered["fidelity"]["slug"])
    if isinstance(answered, dict) and {"name", "column"} <= set(answered):
        return TicketHandle(cdd, answered["name"])
    if isinstance(answered, dict) and {"title", "path", "text"} <= set(answered):
        return BacklogItemHandle(cdd, answered["title"])
    return answered


class CommentsTools:
    """The comments tools: each takes the chat whose comments they are by its id."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, chat: str) -> CommentsHandle:
        return CommentsHandle(self._cdd, chat)


class CommentsHandle:
    """One chat's comments. Each operation is the comments tool of its name, called with the chat's id."""

    def __init__(self, cdd: CddTools, chat: str) -> None:
        self._cdd = cdd
        self.chat_id = chat

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: self._cdd.call(f"comments.{operation}", chat=self.chat_id, **arguments)


class PatternOverlaysTools:
    """The pattern-overlays tools: each takes the session whose overlays they are by its session.json."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, session: str) -> PatternOverlaysHandle:
        return PatternOverlaysHandle(self._cdd, session)


class PatternOverlaysHandle:
    """One session's pattern overlays, by its name. Each operation is the pattern-overlays tool of its name, called with
    the session's session.json."""

    def __init__(self, cdd: CddTools, session: str) -> None:
        self._cdd = cdd
        self.session_file = f".sessions/{session}/session.json"

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: self._cdd.call(f"pattern-overlays.{operation}", session=self.session_file, **arguments)


class PatternOverlayTools:
    """The pattern-overlay tools: each takes the session by its session.json and the pattern by its name."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, session: str, name: str) -> PatternOverlayHandle:
        return PatternOverlayHandle(self._cdd, session, name)


class PatternOverlayHandle:
    """One pattern a session can lay on its graph, by the session's name and the pattern's. Each operation is the
    pattern-overlay tool of its name, called with the session's session.json and the pattern's name."""

    def __init__(self, cdd: CddTools, session: str, name: str) -> None:
        self._cdd = cdd
        self.session_file = f".sessions/{session}/session.json"
        self.name = name

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: self._cdd.call(f"pattern-overlay.{operation}", session=self.session_file, name=self.name, **arguments)


class CommentTools:
    """The comment tools: each takes the chat by its id and the comment by its anchor."""

    def __init__(self, cdd: CddTools) -> None:
        self._cdd = cdd

    def load(self, chat: str, anchor: str) -> CommentHandle:
        return CommentHandle(self._cdd, chat, anchor)


class CommentHandle:
    """One comment of a chat, by its anchor. Each operation is the comment tool of its name, called with the chat's id
    and the comment's anchor."""

    def __init__(self, cdd: CddTools, chat: str, anchor: str) -> None:
        self._cdd = cdd
        self.chat_id = chat
        self.anchor = anchor

    def __getattr__(self, operation: str) -> Any:
        if operation.startswith("_"):
            raise AttributeError(operation)
        return lambda **arguments: self._cdd.call(f"comment.{operation}", chat=self.chat_id, anchor=self.anchor, **arguments)

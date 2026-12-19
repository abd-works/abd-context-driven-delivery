"""The session kanban: a board of columns, the stages work moves through, and the backlog."""

from __future__ import annotations

import threading
import time
from abc import ABC, abstractmethod
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall
from harness.catalog_generator.catalog_examples import CatalogFidelity
from harness.chat.chat import Chat, Chats
from harness.apps.app import App
from harness.guidance.guidance import FidelityGuidance, PracticeGuidance
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.json_file import JsonFile
from harness.mcp.mcp_annotations import idempotent, long_call, mcp, waits_for_news
from harness.guidance.action_catalogue import ACTION_CATALOGUE
from harness.guidance.stages import STAGES, ApproachStage, StageScope
from space.kanban.backlog_folder import BacklogFolder
from space.kanban.board_sources import BoardSources
from space.kanban.card_name import CardName, TicketNameTakenError
from space.kanban.unreadable_session_file import UnreadableSessionFile
from space.session.session_saves import SaveFailure
from space.kanban.board_practices import BOARD_PRACTICES, BoardPractices
from space.session.sessions import Sessions, SessionsRead

if TYPE_CHECKING:
    from harness.catalog_generator.catalog_practice import CatalogPractice
    from space.kanban.backlog_item import BacklogItem
    from space.kanban.ticket import Ticket
    from space.repo.repo import Branch, Repo
    from space.session import Session
    from space.session.practices.practice_session_output import FidelitySessionOutput

BACKLOG_COLUMN = "Backlog"
COMPLETE_COLUMN = "Complete"
# How many tickets a stage holds before its count shows as over its limit, until a person sets another.
DEFAULT_WIP_LIMIT = 3
# The file in `.sessions` that holds what the sessions share on the board, such as each stage's work-in-progress limit.
# Where the catalog is published; the catalog generator names each page in it.
FORGE = "https://forge.abdworks.net/abd-context-driven-delivery"
# How long a page's waiting read of the board waits for a change before answering it unchanged, and how often it looks
# again for a change another process makes, such as a chat's tool writing a ticket's log.
BOARD_WAIT_SECONDS = 25.0
BOARD_CHECK_SECONDS = 1.0
# Wakes every waiting read of a board when a Kanban tool in this process writes, so a page shows it at once rather than
# at the next look.
_BOARD_CHANGED = threading.Condition()


def board_changed() -> None:
    """Wake every read waiting on a board: a Kanban tool in this process has written what a board is read from."""
    with _BOARD_CHANGED:
        _BOARD_CHANGED.notify_all()


class ColumnNotFoundError(LookupError):
    """Raised when a caller names a column the board does not have. It names the column."""

    def __init__(self, column: str) -> None:
        self.column = column
        super().__init__(f"no column named {column!r} on the board")


class NotAStageError(ValueError):
    """Raised when a caller names a column that is not a stage, such as the Backlog or Complete, where a stage is wanted:
    a ticket moved into it, or a WIP limit set on it. It names the column."""

    def __init__(self, stage: str) -> None:
        self.stage = stage
        super().__init__(f"{stage!r} is not a stage a ticket can be moved into")


class FidelityNotFoundError(LookupError):
    """Raised when a caller names a fidelity, such as stories-story-map, that a ticket or practice does not have. It
    names the fidelity and the ticket or practice searched, so a caller can say which request was refused."""

    def __init__(self, fidelity: str, within: str) -> None:
        self.fidelity = fidelity
        self.within = within
        super().__init__(f"no fidelity named {fidelity!r} on {within}")


class TicketNotFoundError(LookupError):
    """Raised when a tool names a ticket the board does not show. It names the ticket."""

    def __init__(self, ticket: str) -> None:
        self.ticket = ticket
        super().__init__(f"no ticket named {ticket!r} on the board")


class BacklogItemNotFoundError(LookupError):
    """Raised when a tool names a backlog item the board does not show. It names the item's title."""

    def __init__(self, backlog_item: str) -> None:
        self.backlog_item = backlog_item
        super().__init__(f"no backlog item titled {backlog_item!r} on the board")


class FolderOutsideRepositoryError(ValueError):
    """Raised when a new ticket's session is to work on a folder outside the repository. A session's workpath is a
    folder of its repository, so its files are committed on the ticket's branch. It names the folder and the repository."""

    def __init__(self, folder: str, repository: str) -> None:
        self.folder = folder
        self.repository = repository
        super().__init__(f"{folder!r} is not a folder of the repository {repository!r}; choose one inside it")


class CardNotInColumnError(ValueError):
    """Raised when a card is to be placed before or after another, and either is not a card of its own in the column.
    It names the card and the column."""

    def __init__(self, card: str, column: str) -> None:
        self.card = card
        self.column = column
        super().__init__(f"{card!r} is not a card of its own in {column}")


@language_adapter(language="typescript")
@agent_toolset
class Board:
    """Show every work session as a ticket on a kanban: Backlog, Discovery, Specification, Implementation, Hardening, and Complete."""

    # The board is read after every cdd call and every prompt, so its tools stay out of the session log.
    # Every ticket is in exactly one column; the board stores no ticket state.


    def __init__(self, sessions: Sessions, practices: BoardPractices | None = None, call: ToolCall | None = None) -> None:
        # The sessions of the board's repository, as this process holds them: each one a ticket, and which is open.
        self._sessions = sessions
        # The call the board is read for, whose chat it shows the open session of and opens new chats beside; none for
        # a board read outside a call, which shows the checkout folder's own open session.
        self.call = call
        self._repo = sessions.repo
        # The catalog's view of each practice the board works through, which names its pages and its fidelities' skills,
        # held for the checkout by its sessions, since a board is made for every call. Its stages and tickets ask it.
        # A board that works through fewer practices than CDD has is handed its own.
        self.catalogued_practices = practices if practices is not None else BOARD_PRACTICES.of(sessions)
        self._stages = [Stage(stage, self) for stage in STAGES]
        self._columns: list[Column] = [Backlog(self), *self._stages, Complete(self)]
        self.shared = BoardFile(self)
        self.placement = CardPlacement(self)
        # What the board read as when a wait last looked, so the version it answers is the one taken before its read.
        self._version: int | None = None

    @classmethod
    @tool_subject
    def load(cls, project: Path | str, call: ToolCall | None = None) -> Board:
        """The board of project, with every practice chosen, read for call; a tool call is handed the project the call
        names, the folder the calling chat works in, and the call itself. Every checkout's board lists the repository's
        own ``.sessions``."""
        return cls(Sessions.of_project(project), call=call)

    @property
    def chat(self) -> str:
        """The id of the chat the board is read for; empty for a call that names none, or a read outside a call."""
        return self.call.chat_id if self.call is not None else ""

    @property
    def repo(self) -> Repo:
        return self._repo

    @property
    def sessions(self) -> Sessions:
        return self._sessions

    @property
    @data_field
    def unsaved(self) -> SaveFailure | None:
        """The latest save of the tickets' records on main that git refused, such as a push origin would not take,
        naming each change not yet saved; none while every save went through. The changes are on disk, so the board
        works on them, and save_again commits and pushes them."""
        return self.sessions.saves.failure

    @property
    @data_field
    def unreadable(self) -> list[UnreadableSessionFile]:
        """Each ticket's session.json the board could not read, such as one cut off half way, with what is wrong in
        it; none while every one reads. Such a ticket is on no column until its file is repaired, every other ticket
        shows as it is, and the file is never written over."""
        return self.reads.unreadable

    @property
    @data_field
    def project(self) -> str:
        return self._repo.root.name

    @property
    def sources(self) -> BoardSources:
        """What the board is read from, which says what it reads as without reading the board."""
        return BoardSources(self)

    @property
    @data_field
    def version(self) -> int:
        """What the board reads as, as one number that changes whenever what it is read from does: each ticket's record
        and log, the board's file, the Backlog's ideas, the chats connected and the session the board's chat has open."""
        if self._version is None:
            self._version = self.sources.version()
        return self._version

    @property
    def reads(self) -> BoardReads:
        """What this read of the board has found so far: a change made through the board starts a new read."""
        return self.placement.reads

    @property
    def worktrees(self) -> dict[Branch, Repo]:
        """Each branch's worktree, listed once per board read rather than once per ticket: the board is read after every
        call. A project that is no clone has none."""
        return self.reads.worktrees

    @property
    def practices(self) -> list[PracticeGuidance]:
        """The practices every ticket works through, in the order the board shows them."""
        return [catalogued.practice for catalogued in self.catalogued_practices.catalogued]

    @property
    @data_field(key="practices")
    def shown_practices(self) -> list[BoardPractice]:
        """The practices as the board draws them, each by its key with its short name, colour, and editor: a practice's
        guidance text runs to tens of thousands of characters and only its help reads it, so the board, read every two
        seconds, never sends it."""
        return [BoardPractice(practice) for practice in self.practices]

    @property
    @data_field
    def columns(self) -> list[Column]:
        return list(self._columns)

    @property
    def stages(self) -> list[Stage]:
        """The columns work moves through, Discovery to Hardening, in order."""
        return list(self._stages)

    def stage(self, name: str) -> Stage:
        """The stage called name, such as Discovery, in any capitals, as a person or an agent types it; refuses any
        other column with ``NotAStageError``."""
        found = next((stage for stage in self._stages if stage.name.casefold() == name.casefold()), None)
        if found is None:
            raise NotAStageError(name)
        return found

    @property
    @data_field
    def fidelities(self) -> list[BoardFidelity]:
        """Every fidelity of the board's practices with its practice, its label, and its skill's slash command, as the
        catalog names them, so a tile shows them without taking the fidelity's slug apart. The board sends each
        fidelity once, here."""
        return [BoardFidelity(catalogued, shown) for catalogued in self.catalogued_practices.catalogued for shown in catalogued.shown_fidelities]

    @property
    def chats(self) -> list[Chat]:
        """The chats connected now, listed once per board read, so each ticket finds the one working on it."""
        return self.reads.chats

    @property
    def tickets(self) -> list[Ticket]:
        """Every session's ticket, made once per board read: each column, and each ticket's own reads, ask for them."""
        return self.reads.tickets

    @property
    def backlog_items(self) -> list[BacklogItem]:
        return self.reads.backlog_items

    @property
    def backlog_folder(self) -> BacklogFolder:
        """The Backlog's folder, which answers which of its files are ideas and where each lies."""
        return BacklogFolder(self._sessions.backlog_folder)

    @property
    def cards(self) -> list[Card]:
        return [*self.tickets, *self.backlog_items]

    @property
    @data_field(reference=True)
    def open_tickets(self) -> list[Ticket]:
        """The tickets a person can switch to, in the board's column order: each in a stage, so neither a backlog item
        nor a closed ticket. Sent by their names, since their columns send them."""
        return [card for stage in self._stages for card in stage.cards]

    @property
    @data_field(reference=True)
    def active(self) -> Ticket | None:
        """The ticket of the session the board's chat has open, main's own ticket while main is. Sent by its name, since
        its column sends it whole; `board.overview` sends it whole to a reader that draws only the active session."""
        return self.placement.ticket(self.reads.active_name)

    def column(self, name: str) -> Column:
        found = next((column for column in self._columns if column.name == name), None)
        if found is None:
            raise ColumnNotFoundError(name)
        return found

    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> Board:
        """Return the session board: Backlog, Discovery, Specification, Implementation, Hardening, and Complete, with every ticket's progress through Generate and Validate, and the active ticket by its name; each practice by its key, colour, and short name, its guidance text read through board.help."""
        return self

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def show_after(self, version: int, wait_seconds: float = BOARD_WAIT_SECONDS) -> Board:
        """Return the session board, as board.show does, once it reads other than at version, as the page last read it: at once when it already does, else as soon as a Kanban tool writes in this server, else when a look each BOARD_CHECK_SECONDS finds a ticket's record or log, the board's file, an idea or the chats changed by another process, else after wait_seconds with it unchanged. Each look compares modification times and sizes, and reads no file whole and builds no board. A page holds one such call open in place of reading the board on a timer. The thread holds no interpreter while it waits."""
        deadline = time.monotonic() + wait_seconds
        while (read := self.sources.version()) == version and time.monotonic() < deadline:
            with THREAD_WAITS.waiting(), _BOARD_CHANGED:
                _BOARD_CHANGED.wait(min(BOARD_CHECK_SECONDS, max(0.0, deadline - time.monotonic())))
        self._version = read
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def save_again(self) -> SaveFailure | None:
        """Commit and push again the tickets' changes whose save on main git refused, as the board's Save again does; the save runs on the saving thread, so it answers the failure still recorded, and the board read after it shows whether the save went through."""
        self.sessions.saves.retry()
        return self.unsaved

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def overview(self) -> BoardOverview:
        """Return the board as a reader that draws the active session sees it, such as the chat bar: the active ticket whole, every column with its tickets by name, the stages' actions and required fidelities by slug, and the practices' colours. It stays small however many tickets the board holds, because only the active ticket sends its progress."""
        return BoardOverview(self)

    @mcp
    @agent_tool
    @noSessionLog
    def folders(self, path: str = "") -> list[str]:
        """List the folders inside path, a folder in the repository (its top when empty), as paths from the project, for a person choosing a workpath. Installed packages, caches, and hidden folders hold no one's work, so they are left out, apart from .context, which holds a module's models and maps and can be a practice root."""
        return self.sessions.file_manager.list(path).folder_paths

    @mcp
    @agent_tool
    @noSessionLog
    def help(self, practice: str) -> Help:
        """Return the overview, guidance, and shared rules of the board's practice named practice, such as stories or clean_engineering, with its page on the forge. A fidelity's help comes from its progress on a ticket: fidelity-progress.help."""
        return Help.on_practice(self.catalogued_practices.keyed(practice))


class CardKinds:
    """The kinds of card a board places: ticket.py and backlog_item.py build on this module, so the kanban package hands
    their classes over when it is imported, and this module imports neither back. One for the process."""

    def __init__(self) -> None:
        self.ticket_kind: type[Ticket] | None = None
        self.backlog_item_kind: type[BacklogItem] | None = None

    def place(self, ticket_kind: type[Ticket], backlog_item_kind: type[BacklogItem]) -> None:
        """Make every board place its sessions as tickets of ticket_kind and its ideas as items of backlog_item_kind."""
        self.ticket_kind = ticket_kind
        self.backlog_item_kind = backlog_item_kind


CARD_KINDS = CardKinds()


class CardPlacement:
    """The cards one board places: a ticket for each session and an item for each idea in its Backlog, of the kinds
    the kanban package handed over (``CARD_KINDS``)."""

    def __init__(self, board: Board) -> None:
        self._board = board
        self.reads = BoardReads(board)

    def reread(self) -> None:
        """Forget the tickets, backlog items, worktrees, and chats read so far, so the next read sees a change made since,
        and wake every page waiting on the board, since that change is news to them too."""
        self.reads = BoardReads(self._board)
        board_changed()

    def ticket(self, name: str) -> Ticket | None:
        """The ticket called name, open before closed, read from its own session folder: a tool names one ticket, so
        the board reads no other session to find it. Main, the default session, is a ticket like any other."""
        session = self._board.sessions.named(name)
        return self.make_ticket(session) if session is not None else None

    def ticket_called(self, name: str) -> Ticket:
        """The ticket called name, as ``ticket`` reads it; raises ``TicketNotFoundError`` when the board has none."""
        found = self.ticket(name)
        if found is None:
            raise TicketNotFoundError(name)
        return found

    def open_ticket(self, title: str, scope: str, path: str = "") -> Ticket:
        """A new ticket titled title in Discovery, its session working on path, a folder in the repository given from its
        top or in full (its top when empty). A folder outside the repository raises ``FolderOutsideRepositoryError``; a
        title that gives no name, one too long, or the name of a session already there is refused by ``CardName`` or
        ``TicketNameTakenError`` before any folder is made."""
        root = self._board.repo.root.resolve()
        workpath = (root / path).resolve() if path else root
        if not workpath.is_relative_to(root):
            raise FolderOutsideRepositoryError(path, str(root))
        return self.ticket_of(self._board.sessions.create(self.free_name_for(title), workpath, title=title, scope=scope))

    def free_name_for(self, title: str) -> str:
        """The name a new ticket titled title gets, refused while a session has it, main or one open or closed: opening
        it again would write the new title over that session's record."""
        name = CardName(title).for_new_card()
        sessions = self._board.sessions
        if sessions.named(name) is not None or sessions.folder_of(name).exists():
            raise TicketNameTakenError(title, name)
        return name

    def make_ticket(self, session: Session) -> Ticket:
        """The ticket the board places for session, as it reads it now."""
        return CARD_KINDS.ticket_kind(session, self._board)

    def make_backlog_item(self, path: Path) -> BacklogItem:
        """The backlog item the board places for the idea kept in path, a file in the Backlog folder."""
        return CARD_KINDS.backlog_item_kind(path, self._board)

    def ticket_of(self, session: Session) -> Ticket:
        """The ticket of session, which was just opened, moved between folders, closed, or reopened: the board forgets
        the cards it has read, so its next read sees the change."""
        self.reread()
        return self.make_ticket(session)

    def backlog_item_of(self, ticket: Ticket) -> BacklogItem:
        """The item ticket becomes in the Backlog once its session's folder has moved there: the board forgets the cards
        it has read, so its next read sees the item."""
        self.reread()
        return CARD_KINDS.backlog_item_kind.from_ticket(ticket)


class BoardFile:
    """What a repository's sessions share on its board, kept in ``.sessions/_board.json``: each stage's WIP limit and the
    order a person placed each column's cards in. Read once per board read. The same file keeps where every app's
    messages go, space/session's *FixSending*, which writes its own fields beside these."""

    def __init__(self, board: Board) -> None:
        self._board = board

    @property
    def _file(self) -> Path:
        """The file that holds what this repository's sessions share on the board."""
        return self._board.sessions.board_file

    @cached_property
    def _held(self) -> dict:
        return JsonFile(self._file).read()

    def wip_limit(self, stage: Stage) -> int:
        """How many tickets stage holds before its count shows as over its limit: the one a person set, else the default."""
        return self._held.get("wip_limits", {}).get(stage.name, DEFAULT_WIP_LIMIT)

    def set_wip_limit(self, stage: Stage, limit: int) -> None:
        """Keep stage's limit beside the other stages' limits and whatever else the sessions share there."""
        self._keep(wip_limits={**self._held.get("wip_limits", {}), stage.name: limit})

    def order_in(self, column: Column) -> list[str]:
        """The keys of column's cards in the order a person last placed them; none before they have placed any."""
        return list(self._held.get("order", {}).get(column.name, []))

    def keep_order(self, column: Column, keys: list[str]) -> None:
        """Keep column's cards in the order keys gives them, beside whatever else the file holds."""
        self._keep(order={**self._held.get("order", {}), column.name: list(keys)})

    def _keep(self, **values: object) -> None:
        """Write values into the file, keeping whatever else it holds now, read again so a choice another window kept
        since this board read it, such as the chat chosen for messages, is not written back to what it was."""
        held = JsonFile(self._file).read()
        held.update(values)
        JsonFile(self._file).write(held)
        self.__dict__["_held"] = held
        board_changed()


class BoardReads:
    """What one read of a board finds: its tickets, its backlog items, its worktrees, and the chats connected, each read
    once when first asked for. The board replaces it whole when it reads again."""

    def __init__(self, board: Board) -> None:
        self._board = board

    @cached_property
    def sessions(self) -> list[Session]:
        """Every session whose session.json reads; one that does not is among ``unreadable`` instead, so a single
        damaged file never takes every other ticket off the board."""
        return self._read_apart.sessions

    @cached_property
    def unreadable(self) -> list[UnreadableSessionFile]:
        return [UnreadableSessionFile(self._board.repo, failure) for failure in self._read_apart.failures]

    @cached_property
    def _read_apart(self) -> SessionsRead:
        return self._board.sessions.read_apart()

    @cached_property
    def tickets(self) -> list[Ticket]:
        board = self._board
        return [board.placement.make_ticket(session) for session in self.sessions]

    @cached_property
    def children(self) -> dict[str, list[Ticket]]:
        """Every ticket that has a parent, under its parent's name."""
        held: dict[str, list[Ticket]] = {}
        for ticket in self.tickets:
            if ticket.session.parent:
                held.setdefault(ticket.session.parent, []).append(ticket)
        return held

    @cached_property
    def backlog_items(self) -> list[BacklogItem]:
        board = self._board
        return [board.placement.make_backlog_item(path) for path in board.backlog_folder.idea_files()]

    @cached_property
    def chats(self) -> list[Chat]:
        return Chats.load().list()

    @cached_property
    def active_name(self) -> str:
        """The name of the session the board's chat has open, main's while main is: asked once per board read, since
        every ticket asks whether it is the active one."""
        return self._board.sessions.opened.name_for(self._board.chat)

    @cached_property
    def _chats_by_open_session(self) -> dict[str, Chat]:
        """Each connected chat working in the repository's own folder under the session it has open there, which the cdd
        server keeps by the chat's id, the first in the list where two have one open; read once per board read, rather
        than once for every ticket that looks for its chat."""
        sessions = self._board.sessions
        root = sessions.root.resolve()
        held: dict[str, Chat] = {}
        for chat in self.chats:
            if chat.folder and Path(chat.folder).resolve().is_relative_to(root):
                held.setdefault(sessions.opened.name_for(chat.id), chat)
        return held

    def chat_with_session_open(self, session: str) -> Chat | None:
        """The first chat connected now, working in the repository's own folder, that has session open."""
        return self._chats_by_open_session.get(session)

    def backlog_item_called(self, title: str) -> BacklogItem:
        """The backlog item titled title, of those this read found; raises ``BacklogItemNotFoundError`` when the board
        has none."""
        found = next((item for item in self.backlog_items if item.title == title), None)
        if found is None:
            raise BacklogItemNotFoundError(title)
        return found

    def children_of(self, ticket: Ticket) -> list[Ticket]:
        """The tickets whose session names ticket's as its parent, found once per board read."""
        return self.children.get(ticket.name, [])

    @cached_property
    def worktrees(self) -> dict[Branch, Repo]:
        return self._board.repo.worktrees.by_branch


@identity("name")
class Column:
    """*Column* is one place on the board: Backlog, a stage, or Complete."""

    def __init__(self, name: str, kind: str, board: Board) -> None:
        self._name = name
        self._kind = kind
        self._board = board

    @property
    @data_field
    def name(self) -> str:
        return self._name

    @property
    @data_field
    def kind(self) -> str:
        """backlog, stage, or complete, so a reader of the board knows which fields the column sends."""
        return self._kind

    @property
    def cards(self) -> list[Card]:
        """The cards of its own in this column, in the order a person placed them; any not placed yet follow, in the
        order the board reads them. A child stacked inside its parent's card is not a card of its own."""
        own = [card for card in self._board.cards if card.column is self and not card.is_stacked]
        placed = self._board.shared.order_in(self)
        return sorted(own, key=lambda card: placed.index(card.key) if card.key in placed else len(placed))

    def place_before(self, card: Card, other: Card) -> Column:
        """Put card just above other in this column, and keep that order."""
        return self._place(card, other, 0)

    def place_after(self, card: Card, other: Card) -> Column:
        """Put card just below other in this column, and keep that order."""
        return self._place(card, other, 1)

    def _place(self, card: Card, other: Card, past_other: int) -> Column:
        keys = [shown.key for shown in self.cards]
        for named in (card, other):
            if named.key not in keys:
                raise CardNotInColumnError(named.key, self.name)
        if card.key == other.key:
            return self
        keys.remove(card.key)
        keys.insert(keys.index(other.key) + past_other, card.key)
        self._board.shared.keep_order(self, keys)
        return self


class Backlog(Column):
    """*Backlog* is the first column: the ideas a person has added to the backlog folder."""

    def __init__(self, board: Board) -> None:
        super().__init__(BACKLOG_COLUMN, "backlog", board)

    @property
    @data_field
    def items(self) -> list[BacklogItem]:
        return list(self.cards)


class Complete(Column):
    """*Complete* is the last column: the tickets whose sessions are closed."""

    def __init__(self, board: Board) -> None:
        super().__init__(COMPLETE_COLUMN, "complete", board)

    @property
    @data_field
    def tickets(self) -> list[Ticket]:
        """Every closed ticket, each as a summary (*TicketSummary*): Complete keeps every ticket ever closed, and sent
        whole they made up most of the board's answer. Opening one reads its progress through ticket.show."""
        return [ticket.in_summary() for ticket in self.cards]


@language_adapter(language="typescript")
@agent_toolset
class Stage(Column):
    """Show one stage of the board, the tickets at work in it, and how many it takes before it is over its limit."""

    # It is a column made for one stage of the approach, which says its scope and the actions run on a fidelity in it.
    # Every chosen practice's fidelity for the stage goes through its steps. Its WIP limit is kept by the board, in
    # the board's file, `.sessions/_board.json`, beside the other stages' limits.

    def __init__(self, approach: ApproachStage, board: Board) -> None:
        super().__init__(approach.title, "stage", board)
        self._approach = approach

    @classmethod
    @tool_subject
    def load(cls, stage: str, *, project: Path | str, call: ToolCall | None = None) -> Stage:
        """The stage named stage, such as Discovery, on the board of project, read for call."""
        return Board.load(project, call).stage(stage)

    @property
    def steps(self) -> list[str]:
        """What every fidelity goes through in this stage, in order: generate, then validate."""
        return [action.name for action in ACTION_CATALOGUE.steps]

    @property
    @data_field
    def scope(self) -> StageScope:
        """How much of the solution the stage's work covers, which the board draws as its shape."""
        return self._approach.scope

    @property
    @data_field
    def actions(self) -> list[str]:
        """Every action a person can run on a fidelity in this stage: its steps first, then the others."""
        return [action.name for action in ACTION_CATALOGUE.on_fidelities]

    @property
    @data_field
    def producing_actions(self) -> list[str]:
        """The actions that write a fidelity's files, which an action bar offers with formats."""
        return [action.name for action in ACTION_CATALOGUE.producing]


    @property
    @data_field(reference=True)
    def work_required(self) -> list[FidelityGuidance]:
        """Every fidelity of every chosen practice whose stage is this stage, in practice order; each sent by its slug,
        since its guidance text is read through its help."""
        return [fidelity for practice in self._board.practices for fidelity in practice.fidelities if self.requires(fidelity)]

    def requires(self, fidelity: FidelityGuidance) -> bool:
        """Whether fidelity's work is done in this stage, whichever session holds it: it is a fidelity of a practice the
        board works through, and its approach stage is this stage's."""
        return fidelity.approach_stage is self._approach and self._board.catalogued_practices.works_through(type(fidelity.practice_guidance))

    @property
    def next_stage(self) -> Stage | None:
        columns = self._board.columns
        following = columns[columns.index(self) + 1]
        return following if isinstance(following, Stage) else None

    @property
    def previous_stage(self) -> Stage | None:
        columns = self._board.columns
        earlier = columns[columns.index(self) - 1]
        return earlier if isinstance(earlier, Stage) else None

    @property
    @data_field
    def wip_limit(self) -> int:
        return self._board.shared.wip_limit(self)

    @property
    @data_field
    def ticket_count(self) -> int:
        """How many tickets the stage's head shows: every card in it but main's, which is no ticket of its own and draws
        no card. Its limit is compared with this number."""
        return len([ticket for ticket in self.cards if not ticket.is_main])

    @property
    @data_field
    def is_over_limit(self) -> bool:
        return self.ticket_count > self.wip_limit

    @property
    @data_field
    def in_progress(self) -> list[Ticket]:
        return [ticket for ticket in self.cards if not ticket.is_done]

    @property
    @data_field
    def done(self) -> list[Ticket]:
        return [ticket for ticket in self.cards if ticket.is_done]

    @mcp
    @agent_tool
    @noSessionLog
    def set_wip_limit(self, limit: int) -> Stage:
        """Set how many tickets this stage holds before its count shows as over its limit."""
        self._board.shared.set_wip_limit(self, limit)
        return self


class Card(ABC):
    """*Card* is anything on the board that a person moves: a ticket or a backlog item."""

    def __init__(self, board: Board) -> None:
        self._board = board

    @property
    def board(self) -> Board:
        return self._board

    @property
    @data_field
    @abstractmethod
    def title(self) -> str: ...

    @property
    @abstractmethod
    def column(self) -> Column: ...

    @property
    @data_field
    @abstractmethod
    def last_activity(self) -> str: ...

    @property
    @abstractmethod
    def key(self) -> str:
        """What names the card among the others in its column, by which the board keeps its place there."""

    @property
    def is_stacked(self) -> bool:
        """Whether it shows inside another card rather than as a card of its own: only a ticket's child does."""
        return False

    def move_before(self, other: Card) -> Card:
        """A person's move of this card just above other in their column: the column keeps that order, committed on
        main and pushed."""
        column = self.column.place_before(self, other)
        self._board.sessions.saves.later(f"sessions: move {self.key} before {other.key} in {column.name}")
        return self

    def move_after(self, other: Card) -> Card:
        """A person's move of this card just below other in their column: the column keeps that order, committed on
        main and pushed."""
        column = self.column.place_after(self, other)
        self._board.sessions.saves.later(f"sessions: move {self.key} after {other.key} in {column.name}")
        return self


class RequiredFidelity:
    """A fidelity one of the board's stages requires, with that stage and what the fidelity has in a ticket's session
    (``output``): its files, its formats and its reports there. The sessions of one checkout share the fidelity, whose
    own ``session_output`` answers the session a call works for, so a board that shows every ticket in one call reads
    each ticket's from the output it holds."""

    def __init__(self, stage: Stage, fidelity: FidelityGuidance, output: FidelitySessionOutput) -> None:
        self.stage = stage
        self.fidelity = fidelity
        self.output = output

    @property
    def is_enabled(self) -> bool:
        """Whether the ticket's session works on this fidelity's practice."""
        return self.output.is_enabled


class Help:
    """Help on a practice or one of its fidelities: the guidance itself, which sends its own overview, guidance, and
    rules, with the fidelity's stage and its page on the forge."""

    def __init__(self, practice: PracticeGuidance, catalogued: CatalogPractice, required: RequiredFidelity | None = None) -> None:
        self._practice = practice
        self._fidelity = required.fidelity if required is not None else None
        self._stage = required.stage if required is not None else None
        # The catalog's view of the practice, which names every page on the forge: the one the board holds.
        self._catalogued = catalogued

    @classmethod
    def on_practice(cls, catalogued: CatalogPractice) -> Help:
        """Help on the practice catalogued shows: its overview, guidance, and shared rules, with its page on the forge."""
        return cls(catalogued.practice, catalogued)

    @property
    @data_field
    def practice(self) -> PracticeGuidance:
        """The practice this help is about, or whose fidelity it is about."""
        return self._practice

    @property
    @data_field
    def fidelity(self) -> FidelityGuidance | None:
        """The fidelity this help is about; none on a practice's help."""
        return self._fidelity

    @property
    @data_field(reference=True)
    def stage(self) -> Stage | None:
        """The stage the fidelity belongs to, such as Discovery; none on a practice's help."""
        return self._stage

    @property
    @data_field
    def href(self) -> str:
        """Its page on the forge, as the catalog generator names it: a fidelity's own page, or its practice's page for
        a fidelity the catalog has no page for."""
        catalogued = self._catalogued
        return f"{FORGE}/{catalogued.fidelity_href(self._fidelity) if self._has_page else catalogued.href}"

    @property
    def _has_page(self) -> bool:
        """Whether the catalog shows the fidelity. The catalog's view is of the board's instance of the practice, and a
        ticket's fidelity is its session's instance, so it is found by its name in the practice, which is the same in
        both, as ``practice.fidelities.called`` finds a fidelity a person names."""
        fidelity = self._fidelity
        catalogued = self._catalogued
        return fidelity is not None and catalogued.practice.fidelities.called(fidelity.name) in catalogued.fidelities


class BoardFidelity:
    """A fidelity as a board tile names it: its label and the slash command of the skill the installer publishes for it,
    both answered by the catalog's view of its practice, so the page shows them and works out neither."""

    def __init__(self, catalogued: CatalogPractice, shown: CatalogFidelity) -> None:
        self._catalogued = catalogued
        self._shown = shown

    @property
    @data_field(reference=True)
    def fidelity(self) -> FidelityGuidance:
        """The fidelity, sent by its slug, which its tile and its progress name it by."""
        return self._shown.fidelity

    @property
    @data_field(reference=True)
    def practice(self) -> PracticeGuidance:
        """The practice it belongs to, sent by its key, so a reader holding the fidelity finds its practice."""
        return self._catalogued.practice

    @property
    @data_field
    def label(self) -> str:
        """Its name on a tile, such as story-map, or information-architecture for UX's ia."""
        return self._shown.label

    @property
    @data_field
    def title(self) -> str:
        """The fidelity's title, which its guidance gives (``FidelityGuidance.title``)."""
        return self._shown.fidelity.title

    @property
    @data_field
    def short_title(self) -> str:
        """The fidelity's title for a view with little room (``FidelityGuidance.short_title``)."""
        return self._shown.fidelity.short_title

    @property
    @data_field
    def skill(self) -> str:
        """The slash command of its skill, such as /practices-stories-stories-story-map."""
        return f"/{self._catalogued.skills.skill_of(self._shown.fidelity)}"

    @property
    @data_field
    def editor(self) -> App | None:
        """The app the small editor widget on this fidelity's row of every ticket opens: its practice's editor on the
        practice's first fidelity (the Stories story map), none on every other fidelity."""
        practice = self._catalogued.practice
        return practice.editor if self._shown.fidelity is next(iter(practice.fidelities), None) else None


class BoardOverview:
    """*BoardOverview* is the board as a reader that draws the active session sees it, such as the chat bar, which reads
    it every turn through MCP, whose answers are cut off past their size limit. Only the active ticket is sent whole;
    every other ticket is named in its column, so the overview grows by a name for each ticket."""

    def __init__(self, board: Board) -> None:
        self._board = board

    @property
    @data_field
    def project(self) -> str:
        return self._board.project

    @property
    @data_field
    def is_clone(self) -> bool:
        """Whether the project is a git repository. A plain folder has no branches, so its tickets get no worktree
        and no chat of their own: only its main session works there."""
        return self._board.repo.is_clone

    @property
    @data_field
    def folder(self) -> str:
        """The project's folder on disk, which a chat in a plain folder shows in place of a repository and a session."""
        return str(self._board.repo.root)

    @property
    @data_field
    def practices(self) -> list[BoardPractice]:
        """The board's practices, each with the colour and short name its fidelities are drawn in."""
        return self._board.shown_practices

    @property
    @data_field
    def fidelities(self) -> list[BoardFidelity]:
        return self._board.fidelities

    @property
    @data_field
    def columns(self) -> list[ColumnOverview]:
        return [ColumnOverview(column) for column in self._board.columns]

    @property
    @data_field
    def active(self) -> Ticket | None:
        """The ticket of the session saved as open, sent whole with its children by name; none while main is."""
        active = self._board.active
        return active.in_overview() if active is not None else None


class BoardPractice:
    """A practice as the board draws it: its colour and short name, sent with the practice's key, without its
    guidance text, which its help reads."""

    def __init__(self, practice: PracticeGuidance) -> None:
        self._practice = practice

    @property
    @data_field(reference=True)
    def practice(self) -> PracticeGuidance:
        return self._practice

    @property
    @data_field
    def short_name(self) -> str:
        return self._practice.short_name

    @property
    @data_field
    def colour(self) -> str:
        return self._practice.colour

    @property
    @data_field
    def editor(self) -> App | None:
        """The app that edits the practice's files, which a file of the practice opens in from the chat bar's file viewer:
        the Story UI editor for Stories; none for a practice no app edits."""
        return self._practice.editor


class ColumnOverview:
    """A column as the overview sends it: its name and kind; a stage's scope, actions, and required fidelities by slug;
    and the open tickets in it by name. Backlog and Complete hold no open ticket and run no action."""

    def __init__(self, column: Column) -> None:
        self._column = column
        self._stage = column if isinstance(column, Stage) else None

    @property
    @data_field
    def name(self) -> str:
        return self._column.name

    @property
    @data_field
    def kind(self) -> str:
        return self._column.kind

    @property
    @data_field
    def scope(self) -> StageScope | None:
        return self._stage.scope if self._stage is not None else None

    @property
    @data_field
    def actions(self) -> list[str]:
        return self._stage.actions if self._stage is not None else []

    @property
    @data_field(reference=True)
    def work_required(self) -> list[FidelityGuidance]:
        return self._stage.work_required if self._stage is not None else []

    @property
    @data_field(reference=True)
    def tickets(self) -> list[Ticket]:
        """The open tickets in the column, by name: a stage's cards; none in Backlog or Complete."""
        return list(self._stage.cards) if self._stage is not None else []

    @property
    @data_field
    def items(self) -> list[BacklogItemOverview]:
        """The Backlog's own items in the order the board keeps, each by its title with its children by theirs, which the
        session list offers to start; none in a stage or Complete."""
        if not isinstance(self._column, Backlog):
            return []
        return [BacklogItemOverview(item) for item in self._column.items]


class BacklogItemOverview:
    """A backlog item as the overview sends it: its title and its children's titles, without its idea's text, since the
    chat bar reads the overview every turn and the Backlog's text can run past an MCP answer's size limit."""

    def __init__(self, item: BacklogItem) -> None:
        self._item = item

    @property
    @data_field
    def title(self) -> str:
        return self._item.title

    @property
    @data_field(reference=True)
    def children(self) -> list[BacklogItem]:
        """The items its folder keeps with it, each by its title."""
        return self._item.children

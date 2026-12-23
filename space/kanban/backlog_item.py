"""A backlog item: an idea a person has added to the backlog folder as one markdown file."""

from __future__ import annotations

import os
from datetime import datetime
from functools import cached_property
from pathlib import Path

from harness.agent_tools import agent_toolset
from harness.annotations.annotation import hosted_only
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.files import command
from space.kanban.board import BACKLOG_COLUMN, BacklogItemNotFoundError, Board, Card, Column, board_changed
from space.kanban.card_name import BacklogItemTakenError, CardName, TicketNameTakenError
# Imported for real, not only for type checking: the backlog-item.start_under tool reads its parent's type to load the
# ticket the call names.
from space.kanban.ticket import Ticket
from space.session.bot_tag import bot_of
from space.session.idea_file import IdeaFile
from harness.process.log_timestamp import LogTimestamp
from space.session.session_log import LogLine
from harness.mcp.mcp_annotations import long_call, mcp


class BacklogNestingError(ValueError):
    """Raised when a backlog item cannot be made another's child: the Backlog nests one level, in plain idea folders."""

    def __init__(self, child: str, parent: str, reason: str) -> None:
        super().__init__(f"{child} cannot be a child of {parent}: {reason}")


@hosted_only
class BacklogOrderTools:
    """A backlog item's published moves within the Backlog's order: just above or just below another item, as dragging it
    there does. The Backlog keeps that order, in .sessions/_board.json."""

    @mcp
    @agent_tool
    @noSessionLog
    def move_before(self, other: BacklogItem) -> BacklogItem:
        """Move the backlog item just above other in the Backlog, as dragging it there does; the Backlog keeps that order, in .sessions/_board.json. Committed on main and pushed."""
        super().move_before(other)
        return self.in_answer()

    @mcp
    @agent_tool
    @noSessionLog
    def move_after(self, other: BacklogItem) -> BacklogItem:
        """Move the backlog item just below other in the Backlog, as dragging it onto other's bottom edge does; the Backlog keeps that order, in .sessions/_board.json. Committed on main and pushed."""
        super().move_after(other)
        return self.in_answer()


@identity("title")
@language_adapter(language="typescript")
@agent_toolset
class BacklogItem(BacklogOrderTools, Card):
    """Hold an idea not yet started. Starting it opens a ticket for it."""

    def __init__(self, path: Path, board: Board) -> None:
        super().__init__(board)
        # Where the idea's file lies in the Backlog, which moves it.
        self._place = board.backlog_folder.place_of(path)
        # The heading read from the item's file, kept with that file: a board read asks each item's title once for
        # every other item's parent choices, and only creating an item writes a heading.
        self._heading: tuple[Path, str] | None = None

    @classmethod
    @tool_subject
    def load(cls, backlog_item: str, *, project: Path | str, call: ToolCall | None = None) -> BacklogItem:
        """The backlog item titled backlog_item on the board of project, read for call."""
        return Board.load(project, call).reads.backlog_item_called(backlog_item)

    @classmethod
    @mcp
    @command(name="backlog")
    @agent_tool
    @noSessionLog
    def create(cls, title: str, text: str = "", *, project: Path | str) -> BacklogItem:
        """Add an idea to the Backlog, as the + on the board's Backlog column does: one markdown file, with title as its heading and text under it, committed on main and pushed. A title that gives no file name, or the name of an idea already in the Backlog, a parent's child included, is refused, so no idea is written over. Run as the backlog slash command, the words after the command are the title, and any further lines its text."""
        board = Board.load(project)
        file = board.sessions.backlog_folder / f"{CardName(title).for_new_card()}.md"
        # An idea's file is its only copy, kept as that file, inside a folder of its name once it has children, or in its
        # parent's folder as a child; every backlog-item tool names an item by its title, so a name is taken wherever it lies.
        kept = [idea for idea in board.backlog_folder.idea_files() if idea.stem == file.stem]
        if kept or file.with_suffix("").exists():
            raise BacklogItemTakenError(title, board.repo.path_from_top(kept[0] if kept else file))
        item = cls(file, board)
        item._idea.write(title, text)
        board.sessions.saves.later(f"sessions: add {title} to the Backlog")
        return item.in_answer()

    @classmethod
    def from_ticket(cls, ticket: Ticket) -> BacklogItem:
        """The item a ticket moved back into the Backlog becomes: its own folder, history and all, with its idea file
        inside, made holding its title when the ticket never had one, and naming the bot the ticket was given to."""
        board = ticket.board
        item = cls(board.sessions.backlog_folder / ticket.name / f"{ticket.name}.md", board)
        # A ticket that never had an idea file gets one holding its title, so it shows in the Backlog.
        if not item._idea.exists():
            item._idea.write(ticket.title, "")
        item._idea.set_bot(bot_of(ticket.tags))
        return item

    @property
    def path(self) -> Path:
        return self._path

    @property
    @data_field(key="path")
    def path_from_project(self) -> str:
        return self._board.repo.path_from_top(self._path)

    @property
    def title(self) -> str:
        """The item's first `# ` heading, or its file name in words, which is all an item another call started since
        still has."""
        return self._read_heading() or self._path.stem.replace("-", " ").replace("_", " ").capitalize()

    def _read_heading(self) -> str:
        """The heading of the item's file, read once for the file it lies in; empty when it has none yet."""
        file = self._place.file
        if self._heading is not None and self._heading[0] == file:
            return self._heading[1]
        heading = self._idea.heading
        if heading:
            self._heading = (file, heading)
        return heading

    @property
    def key(self) -> str:
        return self.title

    @property
    @data_field(reference=True)
    def column(self) -> Column:
        """The Backlog, sent by its name, which with the item's title is where the board shows it."""
        return self._board.column(BACKLOG_COLUMN)

    @property
    @data_field
    def ticket(self) -> str:
        """The name of the ticket whose folder the item holds, a ticket moved back with its work; empty for an idea that
        has never been a ticket."""
        return self._place.ticket_folder.name if self._holds_ticket else ""

    @property
    @data_field
    def parent(self) -> str:
        """The title of the item whose folder keeps this one's file, as its child; empty for an item of its own."""
        parent_file = self._place.parent_file
        return self._board.placement.make_backlog_item(parent_file).title if parent_file is not None else ""

    @property
    @data_field
    def is_stacked(self) -> bool:
        """Whether it shows inside its parent's card rather than as a card of its own: a child does."""
        return self._place.parent_file is not None

    @property
    @data_field
    def children(self) -> list[BacklogItem]:
        """The items whose files its folder keeps beside its own: stacked inside its card, and started with it as its
        children. Sent whole, since a stacked child shows in no column."""
        if not self._place.is_in_own_folder or self._holds_ticket:
            return []
        return [item for item in self._board.backlog_items if item.path.parent == self._path.parent and item.path != self._path]

    @property
    @data_field
    def parent_choices(self) -> list[str]:
        """The titles of the items a person can drop it on to make it their child: any it is not already the child of,
        and that nest_under would not refuse."""
        if self.children or self._holds_ticket:
            return []
        parent = self.parent
        return [title for item in self._board.backlog_items if (title := item.title) != parent and not self._refusal_as_parent(item)]

    @property
    @data_field
    def text(self) -> str:
        """The file's content after its heading."""
        return self._idea.text

    @property
    @data_field
    def tags(self) -> list[str]:
        """The words the `Tags:` line of its text lists, which the ticket it starts is tagged with."""
        return self._idea.tags

    @property
    def last_activity(self) -> str:
        """When the item's file last changed; a backlog item has no session log to read."""
        return str(LogTimestamp(datetime.fromtimestamp(self._path.stat().st_mtime).astimezone()))

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def start(self, scope: str = "feature", path: str = "") -> Ticket:
        """Start the backlog item titled backlog_item: open a ticket for it in Discovery, or bring back the ticket that was moved here, with its work. Its file goes into the ticket's session folder, text and all, and the change is committed on main and pushed. Its children start with it, each as a story ticket that is its child, and it answers the ticket as the overview sends it, its text left out and its children by name. scope is feature, story, or slice; path is the folder in the repository its session works on. Then run ticket.activate to open the ticket's own worktree, and do its work in a chat started there (start_session with cwd set to the ticket's worktree), not in this chat."""
        self._refuse_a_half_start()
        children = self.children
        ticket = self._ticket_brought_back(self._place.ticket_folder) if self._place.holds_ticket else self._ticket_opened(scope, path)
        # An item kept inside its folder went back with the folder; a file beside it or on its own moves in now.
        if self._path.exists():
            ticket.session.folder.keep_file(self._path)
        for child in children:
            child.start("story", path).reassign_parent(ticket)
        for kept_child in self._kept_children_of(ticket):
            kept_child.start()
        self._place.remove_emptied_folder()
        self._board.placement.reread()
        return ticket.in_answer()

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def start_under(self, parent: Ticket) -> Ticket:
        """Start the backlog item titled backlog_item as a child of parent, as dropping it on parent's card does: its ticket opens in Discovery, or comes back with its work, and takes parent as its parent. A closed parent takes no child, so it is refused with ClosedTicketTakesNoChildError before the item starts. Committed on main and pushed."""
        parent.tree.refuse_a_new_child()
        return self.start().reassign_parent(parent)

    @mcp
    @agent_tool
    @noSessionLog
    def edit_text(self, text: str) -> BacklogItem:
        """Write text as the backlog item's idea, under its heading in its file, which keeps its title. Committed on main and pushed."""
        self._idea.rewrite_text(text)
        self._board.sessions.saves.later(f"sessions: edit {self.title}'s text in the Backlog")
        return self.in_answer()

    @mcp
    @agent_tool
    @noSessionLog
    def tag(self, word: str) -> BacklogItem:
        """Tag the backlog item titled backlog_item with word, such as bot:Patterns, on the Tags: line of its text, which it gets when it has none. The ticket it starts keeps its tags. Committed on main and pushed."""
        self._idea.add_tag(word)
        self._board.sessions.saves.later(f"sessions: tag {self.title} in the Backlog")
        return self.in_answer()

    @mcp
    @agent_tool
    @noSessionLog
    def set_bot(self, bot: str = "") -> BacklogItem:
        """Give the backlog item titled backlog_item to bot, such as Patterns, as dragging its card into that bot's lane does: bot:Patterns takes the place of every bot tag on the Tags: line of its text, and its other tags stay; an empty bot leaves it with none. The ticket it starts keeps its bot. Committed on main and pushed."""
        self._idea.set_bot(bot)
        self._board.sessions.saves.later(f"sessions: give {self.title} in the Backlog to {bot or 'no bot'}")
        return self.in_answer()

    @mcp
    @agent_tool
    @noSessionLog
    def delete(self) -> None:
        """Delete the backlog item titled backlog_item, as Delete on its selected card does: its markdown file goes, or, for an item kept in a folder of its own name (a parent with its children, or a ticket moved back with its work), that whole folder. A child's file goes alone, and its parent stays. A file or folder a running program holds open refuses the delete with everything still in place. Committed on main and pushed."""
        title = self.title
        self._place.remove()
        self._moved(f"sessions: delete {title} from the Backlog")

    @mcp
    @agent_tool
    @noSessionLog
    def nest_under(self, parent: BacklogItem) -> BacklogItem:
        """Make the backlog item titled backlog_item a child of parent, as dragging it onto parent's card in the Backlog does: its file moves into parent's folder, beside the file of parent's own name that holds parent's text; a parent kept as one file becomes that folder first. The Backlog nests one level: an item with children of its own cannot become a child, a child cannot take one, and neither can an item kept with a ticket's work. Committed on main and pushed."""
        if parent.path != self._path and parent.path.parent == self._path.parent and parent._place.is_in_own_folder:
            return self.in_answer()
        self._refuse_nesting_under(parent)
        self._place.move_under(parent._place)
        self._moved(f"sessions: nest {self.title} under {parent.title} in the Backlog")
        return self.in_answer()

    @mcp
    @agent_tool
    @noSessionLog
    def leave_parent(self) -> BacklogItem:
        """Take the backlog item titled backlog_item out of its parent, as dragging it out of its parent's card onto the Backlog does: its file moves back to the Backlog folder, an item of its own again. Committed on main and pushed."""
        if self._place.parent_file is not None:
            self._place.move_out()
            self._moved(f"sessions: take {self.title} out of its parent in the Backlog")
        return self.in_answer()

    def in_answer(self) -> AnsweredBacklogItem:
        """This item as every published tool that answers with it does: its text left out and its children by title, since
        an idea can hold a plan of tens of thousands of characters, which took the answer past MCP's size limit, so the
        agent that called the tool could not read what came of it. `board.show` sends the text. Every page waiting on
        the board is woken, since the tool changed it."""
        board_changed()
        return AnsweredBacklogItem(self._path, self._board)

    # Its file as it lies now, which a move can have taken elsewhere.
    @property
    def _path(self) -> Path:
        return self._place.file

    # The idea the item holds: its heading is the item's title, and the text under it its text.
    @property
    def _idea(self) -> IdeaFile:
        return IdeaFile(self._place.file)

    def _refuse_nesting_under(self, parent: BacklogItem) -> None:
        reason = self._nesting_refusal(parent)
        if reason:
            raise BacklogNestingError(self.title, parent.title, reason)

    def _nesting_refusal(self, parent: BacklogItem) -> str:
        """Why this item cannot become parent's child; empty when it can. The Backlog nests one level, in plain idea
        folders."""
        return (
            "it has children of its own" if parent.path != self._path and self.children
            else "it is kept with a ticket's work" if self._place.holds_ticket and parent.path != self._path and not parent.is_stacked
            else self._refusal_as_parent(parent)
        )

    def _refusal_as_parent(self, parent: BacklogItem) -> str:
        """Why parent itself cannot take this item as its child, whatever this item holds; empty when it can. Kept apart
        from what this item holds, so the parent choices ask that once rather than once for every item."""
        return (
            "it is the same item" if parent.path == self._path
            else parent._refusal_of_any_child
            or (f"{parent.title}'s folder already keeps a file called {self._path.name}" if os.path.normcase(self._path.name) in parent._kept_names or self._path.stem == parent._place.ticket_folder.name else "")
        )

    @cached_property
    def _refusal_of_any_child(self) -> str:
        """Why it takes no child at all, whichever item it is; empty when it can take one. Worked out once for each
        reading of the item: every other item of the Backlog asks it while choosing where it may be dropped."""
        return "it is a child itself" if self.is_stacked else "it is kept with a ticket's work" if self._holds_ticket else ""

    @cached_property
    def _holds_ticket(self) -> bool:
        """Whether its folder keeps a ticket's work, looked for once for each reading of the item, since the board sends
        its ticket, children and parent choices, and every other item of the Backlog asks it while choosing where it may
        be dropped. A start or a move reads its place again (*IdeaPlace.holds_ticket*)."""
        return self._place.holds_ticket

    @cached_property
    def _kept_names(self) -> frozenset[str]:
        """The name of each file and folder the folder a ticket's work would be kept in already holds, as the file
        system compares names, listed once for each reading of the item rather than looked for once for every other
        item of the Backlog, which made the parent choices of 49 items look on disk about 4,000 times a board read."""
        try:
            return frozenset(os.path.normcase(name) for name in os.listdir(self._place.ticket_folder))
        except (FileNotFoundError, NotADirectoryError):
            return frozenset()

    def _refuse_a_half_start(self) -> None:
        """A parent starts whole or not at all: before any ticket opens, it and each of its children must still be in
        the Backlog, and each ticket it would open must have a name no session has and no other of them takes."""
        starting = [self, *self.children]
        names = [item._name_opened for item in starting]
        for item, name in zip(starting, names):
            if name and names.count(name) > 1:
                raise TicketNameTakenError(item.title, name)

    @property
    def _name_opened(self) -> str:
        """The name of the ticket starting it opens, refused while a session has it; empty for an item that brings its
        ticket back. An item another call started since this one was read is no longer in the Backlog, and is refused."""
        if not self._path.exists():
            raise BacklogItemNotFoundError(self.title)
        return "" if self._place.holds_ticket else self._board.placement.free_name_for(self.title)

    # Its file moved: the board reads its cards again, and the move is committed on main and pushed.
    def _moved(self, saved_as: str) -> None:
        self._board.placement.reread()
        self._board.sessions.saves.later(saved_as)

    def _kept_children_of(self, ticket: Ticket) -> list[BacklogItem]:
        """The Backlog's items kept with the work of a ticket that names ticket as its parent: the children that went
        to the Backlog with it, which come back with it."""
        held = self._board.sessions.held
        kept = [item for item in self._board.backlog_items if item._place.holds_ticket]
        return [item for item in kept if held.load(item._place.ticket_folder).hierarchy.parent == ticket.name]

    def _ticket_brought_back(self, kept_folder: Path) -> Ticket:
        """The ticket kept_folder holds, back among the open sessions, given to the bot the item names now."""
        bot = bot_of(self.tags)
        ticket = self._board.placement.ticket_of(self._board.sessions.held.load(kept_folder).folder.reopen())
        ticket.session.set_bot(bot)
        return ticket

    def _ticket_opened(self, scope: str, path: str) -> Ticket:
        ticket = self._board.placement.open_ticket(self.title, scope, path)
        ticket.work.record(LogLine("backlog", paths=[self._path]))
        for word in self.tags:
            ticket.session.add_tag(word)
        return ticket


class AnsweredBacklogItem(BacklogItem):
    """*AnsweredBacklogItem* is a backlog item as a tool answers with it: whole, so the board page can draw and select it
    from the answer, but for its text and its children, each sent by its title alone (`BacklogItem.in_answer`)."""

    @property
    @data_field
    def text(self) -> str:
        """Empty: an idea can hold a plan of tens of thousands of characters, which took the answer past MCP's size limit.
        `board.show` sends it."""
        return ""

    @property
    @data_field(reference=True)
    def children(self) -> list[BacklogItem]:
        """The items its folder keeps with it, each by its title."""
        return super().children

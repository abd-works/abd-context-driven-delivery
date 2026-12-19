"""*Windows*: the hub every open window of one project stays in step through.

Each UI, the File Explorer, the Content Viewer, the Knowledge Graph app and a practice explorer, runs on its own page,
often on its own server and port, so the browser gives them no channel of their own. Each joins its project's *Windows*
on the cdd server, says what a person selected or filtered in it (``publish``), and asks what it should follow since it
last asked (``since_each``, one ask for every window of a page). Which window follows which is decided here, never by a page: each window is synchronized as
the parent, which drives the others, as a child, which follows the parent's selections, or is off, neither driving nor
following (the person, 2026-12-16: "synch is parent, child or off thats it"). Every window that is not off follows
every filter and every node opened or closed of another that is not off, since both are global across the windows.
"""
from __future__ import annotations

import secrets
import threading
import time
from pathlib import Path
from typing import Callable

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import data_field, language_adapter
from harness.mcp.mcp_annotations import graph_free, idempotent, long_call, mcp, waits_for_news

# A window that has not asked for two minutes is closed, such as a tab a person shut without its leave reaching the
# hub; a browser slows the timers of a tab out of view to about one a minute, so a shorter wait would drop a window
# a person only looked away from: it drops from the list, and a parent that closed hands the parent to the child open
# longest, so no window follows nobody.
WINDOW_CLOSED_AFTER_SECONDS = 120.0
# How often a page's ask held open (since_each) looks again while no window says anything, for a window closed for not
# asking, which no call tells the hub of.
NEWS_CHECK_SECONDS = 1.0
# How many messages a project keeps for windows that ask late; a window further behind starts from the newest.
KEPT_MESSAGES = 500
# The topics a window publishes. A selection is followed from the parent alone; a filter, and the nodes a person opened
# and closed in a window (opened), from any window, so a node opened or folded in one pane is opened or folded in every
# pane synced with it, both ways (card 1a0d457442ba). The stages, practices and formats selected need none: they are the
# session's guidance selection, which every window follows.
SELECTION = "selection"
FILTER = "filter"
OPENED = "opened"
TOPICS = (SELECTION, FILTER, OPENED)
# What the hub tells a window when the windows changed since it last read them, or when it holds no such window, as
# after the cdd server started again: the window joins again to read them. No window publishes it.
WINDOWS_CHANGED = "windows"
# How a window is synchronized with the others. One window at most is the parent: the first to join, or the one a person
# chose since; every other window joins as a child.
PARENT = "parent"
CHILD = "child"
OFF = "off"
SYNCS = (PARENT, CHILD, OFF)
# The kinds of UI that open as windows of their own and follow each other.
WINDOW_KINDS = ("file-explorer", "content-viewer", "knowledge-graph", "node-editor", "practice-explorer", "story-ui")
# How many hex digits follow the kind in an id the hub gives a window, as knowledge-graph-3f9a1c.
_ID_DIGITS = 6


class UnknownWindowKindError(ValueError):
    """A window of a kind no UI is asked for an id or joined, which names it and the kinds there are."""

    def __init__(self, kind: str) -> None:
        super().__init__(f"No UI opens as a window of the kind {kind}: the kinds are {', '.join(WINDOW_KINDS)}")
        self.kind = kind


class UnknownTopicError(ValueError):
    """A window published a topic no window follows, which names it and the topics there are."""

    def __init__(self, topic: str) -> None:
        super().__init__(f"No window follows the topic {topic}: the topics are {', '.join(TOPICS)}")
        self.topic = topic


class UnknownSyncError(ValueError):
    """A window was given a sync other than parent, child or off, which names it and the syncs there are."""

    def __init__(self, sync: str) -> None:
        super().__init__(f"No window is synchronized as {sync}: a window is {', '.join(SYNCS)}")
        self.sync = sync


class WindowNotOpenError(LookupError):
    """A sync was chosen for a window that is not open, which names it and the windows open."""

    def __init__(self, window: str, open_windows: list[str]) -> None:
        super().__init__(f"No open window is called {window}: the windows open are {', '.join(open_windows) or 'none'}")
        self.window = window


class OpenWindow:
    """One window a person has open: its id, the kind of UI it is, what its title says, how it is synchronized, and when
    it last asked."""

    def __init__(self, window: str, kind: str, title: str, sync: str, seen: float) -> None:
        self._window = window
        self._kind = kind
        self._title = title
        self.sync = sync
        self.seen = seen
        # Whether a person made this window a child or turned it off since it joined: such a window never takes the
        # parent by a hand-over, only by a person's choice. A window a person made the parent, or one made a child
        # because another was made the parent, may take it again.
        self._is_chosen = False
        # Whether a person made this window the parent, rather than its joining first or a hand-over: such a parent
        # keeps the parent when a window of the kind the layout leads with joins.
        self.is_parent_by_choice = False
        # The version of the windows as this window last read them, by joining: it is told when they change past it.
        self.read_at = 0

    @property
    @data_field
    def window(self) -> str:
        return self._window

    @property
    @data_field
    def kind(self) -> str:
        """One of WINDOW_KINDS: file-explorer, content-viewer, knowledge-graph, node-editor, practice-explorer or story-ui."""
        return self._kind

    @property
    @data_field
    def title(self) -> str:
        return self._title

    @property
    @data_field
    def sync(self) -> str:
        """parent, which drives the others; child, which follows the parent; or off, neither driving nor following."""
        return self._sync

    @sync.setter
    def sync(self, sync: str) -> None:
        self._sync = sync

    @property
    @data_field
    def next_sync(self) -> str:
        """The sync a press on the window's toggle chooses next: child after parent, off after child, parent after off."""
        return SYNCS[(SYNCS.index(self._sync) + 1) % len(SYNCS)]

    def joined_again(self, kind: str, title: str, seen: float) -> None:
        """Say the window is still open, as the kind and title it joined with now, keeping its sync."""
        self._kind = kind
        self._title = title
        self.seen = seen

    def chosen_as(self, sync: str) -> None:
        """Synchronize the window as a person chose: one made a child or turned off keeps the parent only a person gives
        it; one made the parent may take it again by a hand-over once another is made the parent."""
        self.sync = sync
        self._is_chosen = sync != PARENT
        self.is_parent_by_choice = sync == PARENT

    def can_inherit(self) -> bool:
        """Whether a hand-over may make this window the parent: a child that joined as one, never a window a person
        made a child or turned off."""
        return self.sync == CHILD and not self._is_chosen

    def made_child(self) -> None:
        """The parent made a child because a person made another window the parent: no person chose this for it, so it
        may take the parent again by a hand-over."""
        self.sync = CHILD
        self._is_chosen = False
        self.is_parent_by_choice = False

    def copied(self) -> OpenWindow:
        """The window as it is now, apart from the hub, so a caller reading the windows cannot change them."""
        copy = OpenWindow(self._window, self._kind, self._title, self._sync, self.seen)
        copy._is_chosen = self._is_chosen
        copy.is_parent_by_choice = self.is_parent_by_choice
        copy.read_at = self.read_at
        return copy


class WindowMessage:
    """What one window said a person did in it: a selection or a filter, with its payload as the page wrote it (JSON), numbered in the order the project's windows said it."""

    def __init__(self, version: int, window: str, kind: str, topic: str, payload: str, sync: str = CHILD) -> None:
        self._version = version
        self._window = window
        self._kind = kind
        self._topic = topic
        self._payload = payload
        self.sync = sync

    @property
    @data_field
    def version(self) -> int:
        return self._version

    @property
    @data_field
    def window(self) -> str:
        return self._window

    @property
    @data_field
    def kind(self) -> str:
        return self._kind

    @property
    @data_field
    def topic(self) -> str:
        return self._topic

    @property
    @data_field
    def payload(self) -> str:
        return self._payload

    @property
    @data_field
    def tells_windows_changed(self) -> bool:
        """Whether this is the hub's notice that the windows changed since the asking window joined, or that the hub holds
        no such window, so the window joins again to read them; a page reads this and never the topic's word."""
        return self._topic == WINDOWS_CHANGED


@language_adapter(language="typescript")
@agent_toolset
class Windows:
    """The open windows of one project, each the parent that drives the others, a child that follows it, or off, and
    what each said a person did, numbered, for the windows that follow it."""

    def __init__(self, clock=time.monotonic, leading_kind: Callable[[], str] = lambda: "") -> None:
        self._clock = clock
        # The kind of the pane the guidance page's layout makes the parent, read as the hub gives the parent without a
        # person's press here: a window of that kind joining takes it, and a hand-over gives it to one first, so the
        # parent the person chose stays the parent after a cdd server restart, whichever window joins first.
        self._leading_kind = leading_kind
        self._lock = threading.Lock()
        # Wakes every page's ask held open (since_each) when a window says something or the windows change.
        self._news = threading.Condition(self._lock)
        self._windows: dict[str, OpenWindow] = {}
        self._messages: list[WindowMessage] = []
        self._version = 0
        # The version at the last change of the windows themselves: one joined, left or was synchronized anew.
        self._windows_changed_at = 0
        # The parent that closed or left, and when: a page reloaded leaves then joins again, and takes the parent back
        # while no person made another window the parent meanwhile. A page's windows leave one after another as it
        # unloads, each handed the parent by the one before, so the first to leave is kept for as long as a window stays
        # open without asking, and only a parent leaving after that is kept in its place (card 6ca69e300aec).
        self._left_parent = ""
        self._left_at = 0.0

    @classmethod
    @tool_subject
    def load(cls, project: Path | str, call: ToolCall | None = None) -> Windows:
        """The windows of project, the one hub the cdd server keeps for it while it runs."""
        return OPEN_WINDOWS.of(project)

    @property
    @data_field
    def version(self) -> int:
        """The number of the latest message or change of the windows: a window passes it to since_each to read only what
        came after it, and a page draws no answer older than the one it drew last."""
        return self._version

    @property
    @data_field
    def kinds(self) -> list[str]:
        """The kinds of UI that open as windows of their own and follow each other."""
        return list(WINDOW_KINDS)

    @graph_free
    @mcp
    @agent_tool
    @noSessionLog
    def new_window_id(self, kind: str) -> str:
        """An id for a window of kind opening in a tab that has not opened it before: the kind and six hex digits, such
        as knowledge-graph-3f9a1c, that no open window has. The tab keeps it while it is open, so a reload joins as the
        same window and the hub does not count it twice. A kind no UI is is refused (*UnknownWindowKindError*)."""
        _known(kind)
        with self._lock:
            taken = set(self._open())
        while True:
            made = f"{kind}-{secrets.token_hex(_ID_DIGITS // 2)}"
            if made not in taken:
                return made

    @property
    @data_field
    def windows(self) -> list[OpenWindow]:
        """The windows open, in the order they joined, as copies: the hub alone changes them."""
        with self._lock:
            return [each.copied() for each in self._open().values()]

    @graph_free
    @mcp
    @agent_tool
    @noSessionLog
    def join(self, window: str, kind: str, title: str) -> Windows:
        """Open window, a UI of kind (file-explorer, content-viewer, knowledge-graph, node-editor, practice-explorer or story-ui),
        titled title,
        among the project's windows, or say it is still open, keeping its sync. A window that opens while no window is
        the parent opens as the parent, so one window drives the others from the start; the parent that left joins as
        the parent again, as a page reloaded does, while no person made another window the parent since it left; a window of
        the kind the layout makes the parent takes the parent from one of another kind that no person made the parent,
        as from the window that joined first after a restart; any other opens as a child. A kind no UI is is refused (*UnknownWindowKindError*). Answers the windows as they are now."""
        _known(kind)
        leading = self._leading_kind()
        with self._lock:
            opened = self._open()
            kept = opened.get(window)
            if kept is not None:
                kept.joined_again(kind, title, self._clock())
            else:
                kept = opened[window] = OpenWindow(window, kind, title, self._sync_on_joining(window, kind, leading), self._clock())
                self._changed()
            kept.read_at = self._windows_changed_at
            return self

    @graph_free
    @mcp
    @agent_tool
    @noSessionLog
    def leave(self, window: str) -> Windows:
        """Close window: it drops from the list, and a parent that closed hands the parent to the child open longest."""
        with self._lock:
            self._forget(window)
            self._open()
            return self

    @graph_free
    @mcp
    @agent_tool
    @noSessionLog
    def publish(self, window: str, topic: str, payload: str) -> Windows:
        """Say what a person did in window: a selection, a filter or the nodes opened and closed (topic), with its payload as JSON. Answers the windows with the message's number as their version."""
        if topic not in TOPICS:
            raise UnknownTopicError(topic)
        with self._lock:
            sender = self._windows.get(window)
            if sender is not None:
                sender.seen = self._clock()
            self._version += 1
            self._messages.append(WindowMessage(self._version, window, sender.kind if sender else "", topic, payload, sender.sync if sender else OFF))
            del self._messages[:-KEPT_MESSAGES]
            self._news.notify_all()
            return self

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def since_each(self, versions: dict[str, int], wait_seconds: float = 0.0) -> dict[str, list[WindowMessage]]:
        """What each window of versions follows of what the other windows said after the version it gives: nothing while
        it is off; a child, each selection of the parent; and a window that is not off, every filter and every change of
        the nodes opened of another that is not off. Last, once the windows changed since a window last joined, or when no such window is open, as after the
        cdd server started again, a WINDOWS_CHANGED message, so it joins again to read them, and only then. One ask for
        every window of a page, held open up to wait_seconds while none of them has anything to follow: answered as soon
        as another window says something, joins, leaves or is synchronized anew, else with nothing once the wait runs
        out; a look each NEWS_CHECK_SECONDS finds a window closed for not asking. A page held one such ask in place of
        asking once a second, about 65 asks a minute from an idle page (card 0515f1bd9a44). Asking keeps each window open.
        The thread holds no interpreter while it waits."""
        deadline = time.monotonic() + wait_seconds
        with self._news:
            answers = self._followed_by_each(versions)
            while not any(answers.values()) and (left := deadline - time.monotonic()) > 0:
                with THREAD_WAITS.waiting():
                    self._news.wait(min(NEWS_CHECK_SECONDS, left))
                answers = self._followed_by_each(versions)
            return answers

    def _followed_by_each(self, versions: dict[str, int]) -> dict[str, list[WindowMessage]]:
        return {window: self._followed_by(window, version) for window, version in versions.items()}

    def _followed_by(self, window: str, version: int) -> list[WindowMessage]:
        asking = self._windows.get(window)
        if asking is not None:
            asking.seen = self._clock()
        if asking is None or window not in self._open():
            return [self._windows_changed()]
        followed = [] if asking.sync == OFF else [message for message in self._messages if message.version > version and self._follows(asking, message)]
        return followed + [self._windows_changed()] if asking.read_at < self._windows_changed_at else followed

    @graph_free
    @mcp
    @agent_tool
    @noSessionLog
    def choose_sync(self, window: str, sync: str) -> Windows:
        """Synchronize window as parent, child or off. A window made the parent drives the others, and the window that
        was the parent becomes a child of it; a parent made a child or off hands the parent to the child open longest
        beside it. A window that is not open, and a sync that is none of the three, are refused."""
        if sync not in SYNCS:
            raise UnknownSyncError(sync)
        with self._lock:
            chosen = self._open().get(window)
            if chosen is None:
                raise WindowNotOpenError(window, list(self._open()))
            former = self._parent_window()
            if sync == PARENT:
                self._left_parent = ""
                if former is not None:
                    former.made_child()
            chosen.chosen_as(sync)
            if former is chosen and sync != PARENT:
                self._hand_parent_on()
            self._changed()
            return self

    def _follows(self, asking: OpenWindow, message: WindowMessage) -> bool:
        """Whether asking follows message, by how its sender was synchronized when it said it: a selection made before
        a window became the parent, or anything said while it was off, is never followed afterwards."""
        if message.window == asking.window or message.sync == OFF:
            return False
        if message.topic != SELECTION:
            return True
        return message.sync == PARENT and asking.sync == CHILD

    def _sync_on_joining(self, window: str, kind: str, leading: str) -> str:
        parent = self._parent_window()
        if parent is None:
            return PARENT
        is_reload = window == self._left_parent and self._left_lately() and not parent.is_parent_by_choice
        takes_lead = kind == leading and parent.kind != leading and not parent.is_parent_by_choice
        if not is_reload and not takes_lead:
            return CHILD
        parent.made_child()
        self._left_parent = ""
        return PARENT

    def lead(self) -> None:
        """The layout made another pane the parent (pane.make_parent): the window of that kind open longest becomes the
        parent, as a person's press makes it, unless the parent is of that kind already; with no window of it open, or
        no pane the parent, the parent stays as it is."""
        leading = self._leading_kind()
        with self._lock:
            parent = self._parent_window()
            if not leading or (parent is not None and parent.kind == leading):
                return
            heir = next((each for each in self._open().values() if each.kind == leading), None)
            if heir is None:
                return
            if parent is not None:
                parent.made_child()
            self._left_parent = ""
            heir.chosen_as(PARENT)
            self._changed()

    def _forget(self, window: str) -> None:
        """Drop window from the windows open; a parent among them hands the parent on."""
        closed = self._windows.pop(window, None)
        if closed is None:
            return
        self._changed()
        if closed.sync != PARENT:
            return
        if not self._left_lately():
            self._left_parent, self._left_at = window, self._clock()
        self._hand_parent_on()

    def _left_lately(self) -> bool:
        """Whether a parent left no longer ago than a window stays open without asking, as the windows of a page
        reloaded do one after another."""
        return bool(self._left_parent) and self._clock() - self._left_at <= WINDOW_CLOSED_AFTER_SECONDS

    def _hand_parent_on(self) -> None:
        """Make the child open longest that may inherit the parent, when no window is, one of the kind the layout makes the
        parent first: the windows keep the order they joined in. Called only when the parent leaves, goes quiet or is made a child or off, never on a read, so a
        window a person made a child stays one while no window may take the parent."""
        if any(each.sync == PARENT for each in self._windows.values()):
            return
        leading = self._leading_kind()
        heirs = [each for each in self._windows.values() if each.can_inherit()]
        heir = next((each for each in heirs if each.kind == leading), None) or next(iter(heirs), None)
        if heir is not None:
            heir.sync = PARENT

    def _parent_window(self) -> OpenWindow | None:
        return next((each for each in self._open().values() if each.sync == PARENT), None)

    def _open(self) -> dict[str, OpenWindow]:
        """The windows that asked lately; the others closed and are forgotten, and a parent among them hands the parent
        on."""
        now = self._clock()
        for closed in [name for name, each in self._windows.items() if now - each.seen > WINDOW_CLOSED_AFTER_SECONDS]:
            self._forget(closed)
        return self._windows

    def _changed(self) -> None:
        """A window joined, left or was synchronized anew: the version grows, so a page drops an answer that left the
        hub before the change and arrives after it, and every window that read them before is told they changed."""
        self._version += 1
        self._windows_changed_at = self._version
        self._news.notify_all()

    def _windows_changed(self) -> WindowMessage:
        """The message that tells a window the windows changed since it read them."""
        return WindowMessage(self._windows_changed_at, "", "", WINDOWS_CHANGED, "", PARENT)


def _known(kind: str) -> None:
    """Refuse kind unless a UI opens as a window of it."""
    if kind not in WINDOW_KINDS:
        raise UnknownWindowKindError(kind)


class OpenProjects:
    """The hub of each project the cdd server answers windows for, made the first time a window of it asks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hubs: dict[Path, Windows] = {}
        self._leading_kind_of: Callable[[Path], str] = lambda project: ""

    def lead_by(self, leading_kind_of: Callable[[Path], str]) -> None:
        """Read the kind of pane that leads each project's windows with leading_kind_of, as the guidance page's layout
        (harness/panes) gives it: the layout registers it, so the hub imports nothing of the panes."""
        self._leading_kind_of = leading_kind_of

    def of(self, project: Path | str) -> Windows:
        folder = Path(project).resolve()
        with self._lock:
            hub = self._hubs.get(folder)
            if hub is None:
                hub = self._hubs[folder] = Windows(leading_kind=lambda: self._leading_kind_of(folder))
            return hub

    def opened(self) -> dict[Path, Windows]:
        """The hub of each project a window asked for, by its folder."""
        with self._lock:
            return dict(self._hubs)


OPEN_WINDOWS = OpenProjects()

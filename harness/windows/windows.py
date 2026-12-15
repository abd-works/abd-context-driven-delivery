"""*Windows*: the hub every open window of one project stays in step through.

Each UI, the File Explorer, the Content Viewer, the Knowledge Graph app and a practice explorer, runs on its own page,
often on its own server and port, so the browser gives them no channel of their own. Each joins its project's *Windows*
on the cdd server, says what a person selected or filtered in it (``publish``), and asks what it should follow since it
last asked (``since``). Which window follows which is decided here, never by a page: while synchronization is on, a
window follows the selections of the parent window a person chose to drive the others, or of every other window when
none is chosen; and every window follows every filter, since a filter is global across the windows. While it is off,
each window works on its own.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.installation.data_class import data_field, language_adapter
from harness.mcp.mcp_annotations import mcp

# A window that has not asked for two minutes is closed, such as a tab a person shut without its leave reaching the
# hub; a browser slows the timers of a tab out of view to about one a minute, so a shorter wait would drop a window
# a person only looked away from: it drops from the list, and a parent
# that closed drives nothing, so the others follow each other again.
WINDOW_CLOSED_AFTER_SECONDS = 120.0
# How many messages a project keeps for windows that ask late; a window further behind starts from the newest.
KEPT_MESSAGES = 500
# The topics a window publishes. A selection is followed from the parent alone; a filter from any window. The stages,
# practices and formats selected need none: they are the session's guidance selection, which every window follows.
SELECTION = "selection"
FILTER = "filter"
TOPICS = (SELECTION, FILTER)


class UnknownTopicError(ValueError):
    """A window published a topic no window follows, which names it and the topics there are."""

    def __init__(self, topic: str) -> None:
        super().__init__(f"No window follows the topic {topic}: the topics are {', '.join(TOPICS)}")
        self.topic = topic


class WindowNotOpenError(LookupError):
    """A parent was chosen that is not an open window, which names it and the windows open."""

    def __init__(self, window: str, open_windows: list[str]) -> None:
        super().__init__(f"No open window is called {window}: the windows open are {', '.join(open_windows) or 'none'}")
        self.window = window


class OpenWindow:
    """One window a person has open: its id, the kind of UI it is, what its title says, and when it last asked."""

    def __init__(self, window: str, kind: str, title: str, seen: float) -> None:
        self._window = window
        self._kind = kind
        self._title = title
        self.seen = seen

    @property
    @data_field
    def window(self) -> str:
        return self._window

    @property
    @data_field
    def kind(self) -> str:
        """file-explorer, content-viewer, knowledge-graph or practice-explorer."""
        return self._kind

    @property
    @data_field
    def title(self) -> str:
        return self._title


class WindowMessage:
    """What one window said a person did in it: a selection or a filter, with its payload as the page wrote it (JSON), numbered in the order the project's windows said it."""

    def __init__(self, version: int, window: str, kind: str, topic: str, payload: str) -> None:
        self._version = version
        self._window = window
        self._kind = kind
        self._topic = topic
        self._payload = payload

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


@language_adapter(language="typescript")
@agent_toolset
class Windows:
    """The open windows of one project, whether they are synchronized, the parent window that drives the others, and
    what each said a person did, numbered, for every other window to follow."""

    def __init__(self, clock=time.monotonic) -> None:
        self._clock = clock
        self._lock = threading.Lock()
        self._windows: dict[str, OpenWindow] = {}
        self._messages: list[WindowMessage] = []
        self._version = 0
        self._is_on = True
        self._parent = ""

    @classmethod
    @tool_subject
    def load(cls, project: Path | str, call: ToolCall | None = None) -> Windows:
        """The windows of project, the one hub the cdd server keeps for it while it runs."""
        return OPEN_WINDOWS.of(project)

    @property
    @data_field
    def is_on(self) -> bool:
        """Whether the windows follow each other; on until a person turns it off."""
        return self._is_on

    @property
    @data_field
    def parent(self) -> str:
        """The window a person chose to drive the others' selection; empty while every window drives the others."""
        return self._parent if self._parent in self._open() else ""

    @property
    @data_field
    def version(self) -> int:
        """The number of the latest message, which a window passes to since to read only what came after it."""
        return self._version

    @property
    @data_field
    def windows(self) -> list[OpenWindow]:
        """The windows open, in the order they joined."""
        return list(self._open().values())

    @mcp
    @agent_tool
    @noSessionLog
    def join(self, window: str, kind: str, title: str) -> Windows:
        """Open window, a UI of kind (file-explorer, content-viewer, knowledge-graph or practice-explorer) titled title,
        among the project's windows, or say it is still open. Answers the windows as they are now."""
        with self._lock:
            self._windows[window] = OpenWindow(window, kind, title, self._clock())
            return self

    @mcp
    @agent_tool
    @noSessionLog
    def leave(self, window: str) -> Windows:
        """Close window: it drops from the list, and a parent that closed drives nothing."""
        with self._lock:
            self._windows.pop(window, None)
            return self

    @mcp
    @agent_tool
    @noSessionLog
    def turn(self, is_on: bool) -> Windows:
        """Turn synchronization on or off for every window of the project."""
        with self._lock:
            self._is_on = is_on
            return self

    @mcp
    @agent_tool
    @noSessionLog
    def choose_parent(self, window: str) -> Windows:
        """Choose window to drive the others' selection; an empty window drives none, so every window drives the
        others. A window that is not open is refused."""
        with self._lock:
            if window and window not in self._open():
                raise WindowNotOpenError(window, list(self._open()))
            self._parent = window
            return self

    @mcp
    @agent_tool
    @noSessionLog
    def publish(self, window: str, topic: str, payload: str) -> Windows:
        """Say what a person did in window: a selection or a filter (topic), with its payload as JSON. Answers the windows with the message's number as their version."""
        if topic not in TOPICS:
            raise UnknownTopicError(topic)
        with self._lock:
            sender = self._windows.get(window)
            if sender is not None:
                sender.seen = self._clock()
            self._version += 1
            self._messages.append(WindowMessage(self._version, window, sender.kind if sender else "", topic, payload))
            del self._messages[:-KEPT_MESSAGES]
            return self

    @mcp
    @agent_tool
    @noSessionLog
    def since(self, window: str, version: int) -> list[WindowMessage]:
        """What window follows of what the other windows said after version: nothing while synchronization is off;
        a selection only from the parent while one drives, and never by the parent itself; every filter from any other
        window. Asking keeps window open."""
        with self._lock:
            asking = self._windows.get(window)
            if asking is not None:
                asking.seen = self._clock()
            if not self._is_on:
                return []
            return [message for message in self._messages if message.version > version and self._follows(window, message)]

    def _follows(self, window: str, message: WindowMessage) -> bool:
        if message.window == window:
            return False
        if message.topic != SELECTION:
            return True
        parent = self.parent
        return not parent or (message.window == parent and window != parent)

    def _open(self) -> dict[str, OpenWindow]:
        """The windows that asked lately; the others closed and are forgotten."""
        now = self._clock()
        for closed in [name for name, each in self._windows.items() if now - each.seen > WINDOW_CLOSED_AFTER_SECONDS]:
            del self._windows[closed]
        return self._windows


class OpenProjects:
    """The hub of each project the cdd server answers windows for, made the first time a window of it asks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._hubs: dict[Path, Windows] = {}

    def of(self, project: Path | str) -> Windows:
        folder = Path(project).resolve()
        with self._lock:
            return self._hubs.setdefault(folder, Windows())


OPEN_WINDOWS = OpenProjects()

"""ShownMaps - the story map the Story UI's poll answers: never one made before an edit the graph holds now, even while
another edit holds the graph's turn (the person, 2026-12-16: "I deleted Start Session; it reloaded and Start Session is
still there")."""

import json
import shutil
import threading
import time

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.stories.model.story_map import Epic, StoryMap
from space.session.spec_support.throwaway_project import ThrowawayProject

_MAP_FILE = ".context/story-map.md"
# Start Session is an empty epic heading, as on this repository's own story map.
_STORY_MAP = (
    "# (E) Sell Books\n"
    "\n"
    "## (E) Take Orders\n"
    "\n"
    "### (S) Customer --> Gift Order\n"
    "\n"
    "# (E) Start Session\n"
    "# (E) Work In Session\n"
    "\n"
    "## (E) Select Repo\n"
    "\n"
    "### (S) Person --> Choose Repos Folder\n"
)
# How long the other edit holds the graph's turn: as long as an edit of a node takes, well inside the poll's wait.
_EDIT_SECONDS = 0.05
# How long an edit runs that takes longer than the Story UI's two seconds between polls, shortened for the spec.
_LONG_SECONDS = 0.3
# How soon a poll answers that waits for nothing.
_AT_ONCE_SECONDS = 0.1


class _Project:
    """A throwaway project whose open session holds the story map."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "orders"
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": "orders"}), encoding="utf-8")
        (self.root / _MAP_FILE).parent.mkdir(parents=True)
        (self.root / _MAP_FILE).write_text(_STORY_MAP, encoding="utf-8")
        self.call = ToolCall({}, self.root)

    def polled(self) -> list[str]:
        """The epics the Story UI's poll answers now."""
        return [epic.name for epic in StoryMap.open_in_session(call=self.call).epics]

    def edit_held_a_moment(self, seconds: float = _EDIT_SECONDS) -> threading.Thread:
        """Another edit, holding the graph's turn for seconds from the time this answers."""
        return self._held_a_moment(self.call.session.graph.changes.taking_turns, seconds)

    def read_held_a_moment(self, seconds: float) -> threading.Thread:
        """Another call reading files into the graph, holding its reads for seconds from the time this answers."""
        return self._held_a_moment(self.call.session.graph.reads.changing, seconds)

    def _held_a_moment(self, lock, seconds: float) -> threading.Thread:
        holding = threading.Event()

        def edit() -> None:
            with lock:
                holding.set()
                time.sleep(seconds)

        editing = threading.Thread(target=edit)
        editing.start()
        holding.wait(5)
        return editing

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


with description("the story map the Story UI polls"):
    with context("shown, then an empty epic removed through its tools"):
        with before.all:
            self.project = _Project()
            self.project.polled()
            Epic.load(_MAP_FILE, "start-session", call=self.project.call).remove()
            self.shown = self.project.polled()

        with after.all:
            self.project.removed()

        with it("should no longer show the epic"):
            expect(self.shown).to(equal(["Sell Books", "Work In Session"]))

    with context("shown, then an epic removed while another edit holds the graph's turn"):
        with before.all:
            self.project = _Project()
            self.project.polled()
            Epic.load(_MAP_FILE, "start-session", call=self.project.call).remove()
            editing = self.project.edit_held_a_moment()
            started = time.monotonic()
            self.shown = self.project.polled()
            self.took = time.monotonic() - started
            editing.join()

        with after.all:
            self.project.removed()

        with it("should show the removal once that edit lets go of the turn, not the map shown before it"):
            expect(self.shown).to(equal(["Sell Books", "Work In Session"]))

        with it("should wait no longer than that edit"):
            expect(self.took).to(be_below(1))

    with context("shown, then an epic removed while another edit holds the graph's turn longer than one poll waits for the next"):
        with before.all:
            self.project = _Project()
            self.project.polled()
            Epic.load(_MAP_FILE, "start-session", call=self.project.call).remove()
            editing = self.project.edit_held_a_moment(_LONG_SECONDS)
            self.shown = self.project.polled()
            editing.join()

        with after.all:
            self.project.removed()

        with it("should show the removal once that edit lets go of the turn, never the map shown before it"):
            expect(self.shown).to(equal(["Sell Books", "Work In Session"]))

    with context("shown, then an epic removed while another call reads files into the graph"):
        with before.all:
            self.project = _Project()
            self.project.polled()
            Epic.load(_MAP_FILE, "start-session", call=self.project.call).remove()
            reading = self.project.read_held_a_moment(_EDIT_SECONDS * 4)
            self.shown = self.project.polled()
            reading.join()

        with after.all:
            self.project.removed()

        with it("should show the removal, not the map shown before it"):
            expect(self.shown).to(equal(["Sell Books", "Work In Session"]))

    with context("shown, then polled again with nothing changed while another edit holds the graph's turn"):
        with before.all:
            self.project = _Project()
            self.first = self.project.polled()
            editing = self.project.edit_held_a_moment(_LONG_SECONDS)
            started = time.monotonic()
            self.shown = self.project.polled()
            self.took = time.monotonic() - started
            editing.join()

        with after.all:
            self.project.removed()

        with it("should show the same map"):
            expect(self.shown).to(equal(self.first))

        with it("should answer at once, without waiting for that edit"):
            expect(self.took).to(be_below(_AT_ONCE_SECONDS))

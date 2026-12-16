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

    def edit_held_a_moment(self) -> threading.Thread:
        """Another edit, holding the graph's turn for _EDIT_SECONDS from the time this answers."""
        turns = self.call.session.graph.changes.taking_turns
        holding = threading.Event()

        def edit() -> None:
            with turns:
                holding.set()
                time.sleep(_EDIT_SECONDS)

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

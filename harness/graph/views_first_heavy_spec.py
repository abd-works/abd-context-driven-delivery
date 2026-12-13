"""The views a session opens on, shown before the rest of the graph is read, on a real-size project: a copy of this
repository's files at HEAD with no saved graph, made current for a chat's call that names Stories, as the story editor
names it, then for one that names UX, then for the design canvas's, which draws Stories and UX and the classes its steps name once
the graph holds them, then for one that names no practice, which waits for the whole read.

With no saved graph to hold, the whole read of this repository took 152-194 s before any view showed (card
bc66e38cdd21). Read alone, with no rules, Stories and UX took 15.9 s, every practice 155.8 s and the rules 10.7 s after
them, so the time is the reading of Clean Engineering and BDD. The practices whose reading says it is read first are read
first, and the rest of the graph, with its rules, after the call answers (card 6f6d1e9fadaa). The budget is the card's
20 s; the nodes each view shows are the nodes the whole read holds, by identity."""

import os
import shutil
import threading
import time
from pathlib import Path

from expects import be_above, be_below, be_true, equal, expect
from mamba import after, before, description, it

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.file_lines import extended_length_form
from harness.graph.graph import Graph
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.graph.memory_spec_support import copy_of_repository
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.stories.model.story_map import Story
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FROM_A_CHAT = ToolRequest(answers_a_chat=True)
# The card's budget for the story editor, the board and the design canvas to show with no saved graph.
_VIEWS_BUDGET_SECONDS = 20.0
# A view of a practice read first, asked for while the rest is read, answers from what the graph holds.
_VIEW_BESIDE_THE_REST_SECONDS = 1.0
# An edit of a node of a practice read first, made while the rest is read, answers in about this long.
_EDIT_BESIDE_THE_REST_SECONDS = 2.0
# How long the read of the rest may take before the design canvas is called back to draw the classes: the whole read
# took 152-194 s.
_REST_READ_SECONDS = 600.0
# A story of this repository's map that the node edit renames, and the words its new name adds; the map names it once.
_STORY_RENAMED = "Define Guideline Schema"
_NAME_ADDED = " Beside The Rest"
_STORY_MAP_FILE = ".context/story-map.md"
# Fewer nodes than this repository's graph holds by far: a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000


def _ids_of(graph: Graph, key: str) -> set[str]:
    return {node.node_id for node in graph.practices.opened[key].reading.in_graph.nodes()}


class _ViewsOfTheRepository:
    """A copy of this repository's files at HEAD with no saved graph, made current for a chat's view of Stories, then
    of UX while the rest is read, then for a call naming no practice; what each held and how long each took."""

    def __init__(self) -> None:
        self._folder = Path(SPEC_FOLDERS.made(prefix="views-first-"))
        self.copy = self._folder / "repository"
        self.graph = Graph()
        try:
            copy_of_repository(self.copy)
            kept = self._folder / "kept"
            kept.mkdir()
            self.graph.kept_in = kept
            self.graph.reads.open_saved(self.copy)
            self._viewed()
            self._read_whole()
        except BaseException:
            # before.all failed, so after.all has no run to leave: leave it here, or its folder stays.
            self.leave()
            raise

    def _viewed(self) -> None:
        reads = self.graph.reads
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=_FROM_A_CHAT)):
            started = time.monotonic()
            reads.current(True, ["stories"], [self.copy / ".context" / "story-map.md"])
            self.stories_seconds = time.monotonic() - started
            self.stories_first = _ids_of(self.graph, "stories")
            started = time.monotonic()
            reads.current(True, ["ux"], [self.copy / "harness" / ".context" / "ux" / "ux.json"])
            self.ux_seconds = time.monotonic() - started
            self.ux_first = _ids_of(self.graph, "ux")
            started = time.monotonic()
            reads.current(True, drawn=["stories", "ux"])
            self.canvas_seconds = time.monotonic() - started
            self.canvas_drawn_first = reads.shows_first(["stories", "ux"])
            self._canvas_called_back = threading.Event()
            reads.after_rest(self._canvas_called_back.set)
            self.whole_while_viewed = reads.holds_whole_read
            self._story_renamed()

    def _story_renamed(self) -> None:
        """A node edit made while the rest is read: the story's rename, as its node tool makes it on the story the graph
        holds, answered at once and no more than the edit's own time after the views."""
        stories = self.graph.practices.named("stories")
        node = next(node for node in stories.reading.in_graph.nodes("Story") if _STORY_RENAMED in node.name)
        self.renamed_to = node.name + _NAME_ADDED
        story = Story.from_graph_node(node, stories, _STORY_MAP_FILE)
        started = time.monotonic()
        story.rename(self.renamed_to)
        self.edit_seconds = time.monotonic() - started
        self.edited_while_the_rest_was_read = not self.graph.reads.holds_whole_read

    def _read_whole(self) -> None:
        self.graph.reads.current(True)
        self.canvas_called_back = self._canvas_called_back.wait(_REST_READ_SECONDS)
        self.whole_after = self.graph.reads.holds_whole_read
        self.held = sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())
        self.stories_whole = _ids_of(self.graph, "stories")
        self.ux_whole = _ids_of(self.graph, "ux")
        self.saved = self.graph.saved_file.path.is_file()
        WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()
        self.story_names_after = [node.name for node in self.graph.practices.opened["stories"].reading.in_graph.nodes("Story") if _STORY_RENAMED in node.name]
        self.story_map_after = (self.copy / _STORY_MAP_FILE).read_text(encoding="utf-8")

    def leave(self) -> None:
        try:
            self.graph.build.stop_worker()
        finally:
            shutil.rmtree(extended_length_form(str(self._folder.resolve()), 0) if os.name == "nt" else self._folder, ignore_errors=True)


with description("a chat's view of Stories on this repository with no saved graph") as self:
    with before.all:
        self.run = _ViewsOfTheRepository()

    with after.all:
        # A before.all that failed set no run; its own failure is the one to show, not a missing attribute here.
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()

    with it("should show the story map within the card's budget, 20 s"):
        expect(self.run.stories_seconds).to(be_below(_VIEWS_BUDGET_SECONDS))

    with it("should show UX at once while the rest of the graph is read"):
        expect(self.run.ux_seconds).to(be_below(_VIEW_BESIDE_THE_REST_SECONDS))

    with it("should draw the design canvas from Stories and UX at once while the rest is read"):
        expect(self.run.canvas_seconds).to(be_below(_VIEW_BESIDE_THE_REST_SECONDS))

    with it("should tell the design canvas the classes its steps name are still being read"):
        expect(self.run.canvas_drawn_first).to(be_true)

    with it("should call the design canvas back once the rest is read, to draw the classes"):
        expect(self.run.canvas_called_back).to(be_true)

    with it("should not hold the whole working copy while the rest is read"):
        expect(self.run.whole_while_viewed).to(equal(False))

    with it("should hold the repository's whole graph once a call naming no practice has waited for it"):
        expect(self.run.whole_after).to(be_true)
        expect(self.run.held).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should have shown each Stories node under the identity the whole read gives it"):
        expect(self.run.stories_first).to(equal(self.run.stories_whole))

    with it("should have shown each UX node under the identity the whole read gives it"):
        expect(self.run.ux_first).to(equal(self.run.ux_whole))

    with it("should save the whole graph read"):
        expect(self.run.saved).to(be_true)

    with it("should answer a story's rename at once while the rest of the graph is read"):
        expect(self.run.edited_while_the_rest_was_read).to(be_true)
        expect(self.run.edit_seconds).to(be_below(_EDIT_BESIDE_THE_REST_SECONDS))

    with it("should hold the renamed story once, under its new name, in the graph the whole read holds"):
        expect(self.run.story_names_after).to(equal([self.run.renamed_to]))

    with it("should hold the renamed story once, under its new name, in the story map"):
        expect(self.run.story_map_after.count(_STORY_RENAMED + _NAME_ADDED)).to(equal(1))
        expect(self.run.story_map_after.count(_STORY_RENAMED)).to(equal(1))

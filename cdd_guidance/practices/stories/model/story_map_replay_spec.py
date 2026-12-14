"""A story map whose session's Change Log keeps a new story when a cdd server starts on it: the story is made once,
whether its file already held it or not, since each format's position in the log says what it holds."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.change_log import CHANGE_LOG_FILE_NAME, NodeChange  # noqa: E402
from harness.graph.persistent_node import PersistentNode  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.session_graph import SessionGraph  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402

SESSION = "replay-new-story"
STORY_MAP = ".context/story-map.md"
STORY_MAP_TEXT = "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n"
WITH_GIFT_CARD = STORY_MAP_TEXT + "### (S) Shopper --> Add Gift Card\n"
TOOLSETS = ("space.session.sessions:Sessions", "harness.graph.graph:Graph", "cdd_guidance.practices.stories.model.story_map:StoryMap", "cdd_guidance.practices.stories.model.story_map:Epic")
NEW_STORY = NodeChange("cdd_guidance.practices.stories.model.story_map.Epic", "sell-books/fill-cart", STORY_MAP, "new_story", {"name": "Add Gift Card", "actor": "Shopper"}, position=5, node_name="Fill Cart")


def started(map_text: str, markdown_passed: int) -> tuple[Path, dict]:
    """A cdd server started on a project holding map_text, whose log keeps the new story as change 5 and markdown at
    markdown_passed, and the story map it shows."""
    root, server = started_server(map_text, markdown_passed)
    return root, json.loads(json.dumps(server.invoke("story-map.show", {"file": STORY_MAP}), default=data_of))


def started_server(map_text: str, markdown_passed: int, *changes: NodeChange, drawn_passed: int | None = None) -> tuple[Path, ProjectToolsets]:
    """A cdd server started on a project holding map_text, whose log keeps changes, the new story as change 5 unless
    named, and markdown at markdown_passed, with the session open and nothing loaded yet; with drawn_passed, the story map
    is drawn in draw.io too, which has passed that position."""
    root = ThrowawayProject().root
    (root / ".git").mkdir()
    session = root / ".sessions" / SESSION
    session.mkdir(parents=True)
    formats = {"practices": {"stories": {"fidelities": {"story_map": {"formats": ["markdown", "drawio"]}}}}} if drawn_passed is not None else {}
    (session / "session.json").write_text(json.dumps({"name": SESSION, **formats}), encoding="utf-8")
    (root / STORY_MAP).parent.mkdir(parents=True)
    (root / STORY_MAP).write_text(map_text, encoding="utf-8")
    lines = [json.dumps({"last": 4}), *(change.line for change in changes or (NEW_STORY,)), json.dumps({"format": "markdown", "passed": markdown_passed})]
    lines += [] if drawn_passed is None else [json.dumps({"format": "drawio", "passed": drawn_passed})]
    (session / CHANGE_LOG_FILE_NAME).write_text("\n".join(lines) + "\n", encoding="utf-8")
    server = ProjectToolsets(project=root)
    server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
    server.invoke("sessions.switch", {"name": SESSION, "create": True})
    return root, server


def stories_shown(shown: dict) -> list[str]:
    return [story["name"] for epic in shown["epics"] for sub in epic.get("epics", []) for story in sub.get("stories", [])]


with description("a story map whose Change Log keeps a new story when the server starts") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that the story map's file already holds, markdown having passed it"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.root, self.shown = started(WITH_GIFT_CARD, 5)

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should show the story once"):
            expect(stories_shown(self.shown)).to(equal(["Add Book", "Add Gift Card"]))

        with it("should leave the file holding the story once"):
            expect((self.root / STORY_MAP).read_text(encoding="utf-8")).to(equal(WITH_GIFT_CARD))

    with context("that no format wrote before the server stopped"):
        with before.all:
            self.root, self.shown = started(STORY_MAP_TEXT, 4)

        with it("should show the story once"):
            expect(stories_shown(self.shown)).to(equal(["Add Book", "Add Gift Card"]))

        with it("should write the story's heading once in the file"):
            expect((self.root / STORY_MAP).read_text(encoding="utf-8").count("Add Gift Card")).to(equal(1))

    # Card ed516792316e (issue #181, theme 1): after a restart the replay's own write of a file was taken for a hand
    # edit by the next change of that file, which waited in the log until graph.synch.
    with context("that no format wrote before the server stopped, with the map edited again once the replay wrote it"):
        with before.all:
            self.root, server = started_server(STORY_MAP_TEXT, 4)
            server.invoke("story-map.show", {"file": STORY_MAP})
            server.invoke("epic.new_story", {"file": STORY_MAP, "read_path": "sell-books/fill-cart", "name": "Add Voucher", "actor": "Shopper"})
            self.text = (self.root / STORY_MAP).read_text(encoding="utf-8")

        with it("should write the edit after the replayed story, each story once"):
            expect([line for line in self.text.splitlines() if line.startswith("### ")]).to(equal(["### (S) Shopper --> Add Book", "### (S) Shopper --> Add Gift Card", "### (S) Shopper --> Add Voucher"]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


class GraphTakeFailed(Exception):
    """A failure the graph meets as it takes an edit, as a UX link it could not make again failed (NoStepPair)."""


def _failing_take(session_graph, files, change):
    """SessionGraph.changed_in_place failing, as the graph failed taking a step's new And."""
    raise GraphTakeFailed("the graph could not take the edit")


# Card ed516792316e (issue #181): the graph failed as it took a step's new And after the scenarios file was written, so
# the file held the And though markdown never passed it, and each restart's replay of the change log wrote it again.
with description("a story map whose Change Log keeps a new story the graph fails on as the replay makes it") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that graph.synch writes again"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.root, server = started_server(STORY_MAP_TEXT, 4)
            # A synch tells a write that raises as its format's failed write and goes on (card de297ab137fd).
            with patch.object(SessionGraph, "changed_in_place", _failing_take):
                server.invoke("story-map.show", {"file": STORY_MAP})
            self.after_failure = (self.root / STORY_MAP).read_text(encoding="utf-8")
            server.invoke("graph.synch", {})
            self.synched = (self.root / STORY_MAP).read_text(encoding="utf-8")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should leave the file as it was once the replay failed"):
            expect(self.after_failure).to(equal(STORY_MAP_TEXT))

        with it("should write the story once when synched"):
            expect(self.synched.count("Add Gift Card")).to(equal(1))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


# Card c04b9da1bfe9: a synch stopped by a restart had written an epic's move under another epic into the story map but
# not passed it, so every replay looked for the epic where it was before the move, failed, and kept markdown and every
# later edit waiting, while graph.synch answered that it wrote nothing and named no failure.
SHIP_BOOKS = "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n# (E) Ship Books\n"
FILL_CART_MOVED = "# (E) Sell Books\n# (E) Ship Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n"
MOVE_UNDER = NodeChange("cdd_guidance.practices.stories.model.story_map.Epic", "sell-books/fill-cart", STORY_MAP, "move_under", {"parent": "ship-books"}, position=5, node_name="Fill Cart")
GONE_EPIC = NodeChange("cdd_guidance.practices.stories.model.story_map.Epic", "sell-books/pack-books", STORY_MAP, "move_under", {"parent": "ship-books"}, position=5, node_name="Pack Books")

with description("a story map whose Change Log keeps an epic's move under another epic when the server starts") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that the story map's file already holds, though markdown has not passed it"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.root, server = started_server(FILL_CART_MOVED, 4, MOVE_UNDER)
            server.invoke("story-map.show", {"file": STORY_MAP})
            self.synched = json.loads(json.dumps(server.invoke("graph.synch", {}), default=data_of))

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should leave the file as it holds the move"):
            expect((self.root / STORY_MAP).read_text(encoding="utf-8")).to(equal(FILL_CART_MOVED))

        with it("should leave no format waiting"):
            expect(self.synched["waiting"]).to(equal([]))

    with context("whose epic the story map no longer holds anywhere"):
        with before.all:
            self.root, server = started_server(SHIP_BOOKS, 4, GONE_EPIC)
            self.synched = json.loads(json.dumps(server.invoke("graph.synch", {}), default=data_of))

        with it("should name the change markdown waits at and why, when synched"):
            waiting = self.synched["waiting"][0]
            expect([waiting["format"], waiting["position"], "pack-books" in waiting["failure"]]).to(equal(["stories/story_map/markdown", 5, True]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


EPIC = "cdd_guidance.practices.stories.model.story_map.Epic"
STORY = "cdd_guidance.practices.stories.model.story_map.Story"
WRAP_MOVED = "# (E) Sell Books\n## (E) Pay\n### (S) Shopper --> Pay By Card\n## (E) Fill Cart\n### (S) Shopper --> Wrap Book\n### (S) Shopper --> Add Book\n## (E) Gift Wrap\n"
FILL_BASKET = "# (E) Sell Books\n## (E) Fill Basket\n### (S) Shopper --> Wrap Book\n### (S) Shopper --> Add Book\n## (E) Pay\n### (S) Shopper --> Pay By Card\n"
MOVED_AWAY = (
    NodeChange(STORY, "sell-books/gift-wrap/wrap-book", STORY_MAP, "move_before", {"other": "sell-books/fill-cart/add-book"}, position=5, node_name="Wrap Book"),
    NodeChange(EPIC, "sell-books/gift-wrap", STORY_MAP, "remove", {}, position=6, node_name="Gift Wrap"),
    NodeChange(EPIC, "sell-books/fill-cart", STORY_MAP, "rename", {"name": "Fill Basket"}, position=7, node_name="Fill Cart"),
    NodeChange(EPIC, "sell-books/fill-basket", STORY_MAP, "move_before", {"other": "sell-books/pay"}, position=8, node_name="Fill Basket"),
)

# Card 90b9ab83915e: a story moved before a story of another epic, whose old epic was then removed and whose new epic was
# renamed and moved, failed for ever in every format as the server replayed it, found at neither the path it moved from
# nor any path the renames alone gave it.
with description("a story map whose Change Log keeps a story's move into another epic, that epic then renamed and moved, when the server starts") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that the story map's file already holds, though markdown has not passed it"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.root, server = started_server(FILL_BASKET, 4, *MOVED_AWAY)
            server.invoke("story-map.show", {"file": STORY_MAP})
            self.synched = json.loads(json.dumps(server.invoke("graph.synch", {}), default=data_of))

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should leave the file as it holds every change"):
            expect((self.root / STORY_MAP).read_text(encoding="utf-8")).to(equal(FILL_BASKET))

        with it("should leave no format waiting"):
            expect(self.synched["waiting"]).to(equal([]))

    with context("whose story's move the drawing beside it has not written"):
        with before.all:
            self.root, server = started_server(WRAP_MOVED, 5, MOVED_AWAY[0], drawn_passed=4)
            server.invoke("story-map.show", {"file": STORY_MAP})
            self.synched = json.loads(json.dumps(server.invoke("graph.synch", {}), default=data_of))

        with it("should draw the story map with the story in its new epic"):
            drawing = (self.root / ".context" / "story-map.drawio").read_text(encoding="utf-8")
            expect(["Wrap Book" in drawing, "Fill Cart" in drawing]).to(equal([True, True]))

        with it("should leave no format waiting"):
            expect(self.synched["waiting"]).to(equal([]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


def _drawn_raising(node, format, change):
    """A drawing's write that raises, as the drawio adapter raised replaying a rename it could not pair."""
    if format == "drawio":
        raise ValueError("the drawing cannot be paired")
    return _WRITE_IN(node, format, change)


_WRITE_IN = PersistentNode.write_in

# Card de297ab137fd: a drawing's write that raised during graph.synch ended the synch, so no format wrote anything.
with description("a story map whose Change Log keeps a new story when the server starts, its drawing's write raising") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("that graph.synch writes"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.root, server = started_server(STORY_MAP_TEXT, 4, drawn_passed=4)
            with patch.object(PersistentNode, "write_in", _drawn_raising):
                server.invoke("story-map.show", {"file": STORY_MAP})
                self.synched = json.loads(json.dumps(server.invoke("graph.synch", {}), default=data_of))

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should write the story in the story map's own file"):
            expect((self.root / STORY_MAP).read_text(encoding="utf-8")).to(equal(WITH_GIFT_CARD))

        with it("should name the change the drawing waits at and what it raised"):
            waiting = self.synched["waiting"][0]
            expect([waiting["format"], waiting["position"], "ValueError: the drawing cannot be paired" in waiting["failure"]]).to(equal(["stories/story_map/drawio", 5, True]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
